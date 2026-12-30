#!/usr/bin/env python3
"""usage: audit.py [--since 2026-12-22T21:00 | --hours 16 | --again] [--mr N]... [--html FILE] [--open]   (inside the repository, GitLab)

Was each merged MR done by the standard? Every column comes from a source of its own, never from the agent's report:
review   the transcripts review subagents leave in ~/.claude/projects (which MR, by the checklist or not, lines added after)
reference   the same transcripts of `comparer` subagents, their line "Compared: … | … | seen at normal size: N, only enlarged: N",
         when the header of the task file names a picture to look like ("Reference: <path>"); only <key>.md is read, not the
         file of a series item without a task of its own
CI       the last pipeline of the MR
stand, production   the host's deployments: a successful one that contains the merge commit
task     ~/.workflow/services/task-state.py KEY..., when it exists: a JSON list of {key, title, url, column, estimate, comments: [{at, text}]}
anyway   merge_gate.py: why a merge went through with something missing; shown beside the review
file     the task file ~/.workflow/tasks/<project>/<key>.md: exists, "Not verified" is empty

An open MR given with --mr is checked for what a merge needs: review and CI.
Prints a line per MR and exits 1 when something is missing; --html also writes the page for the user, and --again
repeats the range of the page already there. A review after the merge closes the gap and stays visible as a late one.
Test: python3 test_audit.py.
"""
import argparse
import datetime
import html
import json
import os
import re
import subprocess
import sys
import webbrowser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HOME = Path.home()
TRANSCRIPTS = HOME / ".claude" / "projects"
TASKS = HOME / ".workflow" / "tasks"
TASK_STATE = HOME / ".workflow" / "services" / "task-state.py"
ANYWAY = HOME / ".workflow" / "log" / "merge-anyway.jsonl"
SMALL = 60
ROLES = {"reviewer": "review", "verifier": "review", "comparer": "look"}
REFERENCE = re.compile(r"\bReference: *([^·\n]*)")
NO_REFERENCE = re.compile(r"\W*((none|no|нет)(?=[\s,.;:()]|$)|$)", re.I)
COUNT = r"(?:[^:|\n]*:)?\D{0,6}(\d+)"
COMPARED = re.compile(rf"^[\W\d]*Compared\W+([^|\n]+)\|[^\n]*?normal size{COUNT}[^\n]*?enlarged{COUNT}", re.M)
KEY = re.compile(r"\b[A-Z][A-Za-z]*\d*-\d+\b")
NOT_COUNTED = re.compile(r"\.(md|lock|snap|har|svg|png|jpe?g|webp|mp4)$|(^|/)(package-lock\.json|dist|build|__snapshots__)(/|$)")
TEST_FILE = re.compile(r"(^|/)tests?/|[._-](test|spec)\.|Test\.php$", re.I)
UNFINISHED = re.compile(r"progress|в работе|к выполнению|backlog|to ?do", re.I)
SIDES = {"frontend": "фронт", "backend": "бэкенд"}
SIDE_FILES = {"frontend": re.compile(r"\.(svelte|vue|jsx|tsx|s?css|sass|less)$"), "backend": re.compile(r"\.(php|sql)$")}
OK, NOTE, WARN, BAD, NONE = "ok", "note", "warn", "bad", "none"
SIGN = {OK: "✓", NOTE: "·", WARN: "!", BAD: "✗", NONE: "–"}
COLUMNS = [("review", "Ревью"), ("reference", "Сверка с образцом"), ("ci", "CI"), ("tests", "Тесты"), ("stand", "Стенд"),
           ("production", "Прод"), ("task", "Задача"), ("file", "Файл задачи")]


def moment(text):
    parsed = datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))
    return parsed if parsed.tzinfo else parsed.astimezone()


def api(path):
    out = subprocess.run(["glab", "api", path], capture_output=True, text=True)
    if out.returncode:
        raise RuntimeError(f"glab api {path}: {(out.stderr or out.stdout).strip()[:300]}")
    return json.loads(out.stdout)


def text_of(content):
    if isinstance(content, str):
        return content
    return "\n".join(part.get("text", "") for part in content or [] if part.get("type") == "text")


def read_report(meta):
    rows = [json.loads(line) for line in meta.with_name(meta.name.replace(".meta.json", ".jsonl")).open() if line.strip()]
    talk = [row for row in rows if row.get("type") in ("user", "assistant")]
    if not talk:
        return None
    calls = [part for row in talk if row["type"] == "assistant" for part in row["message"]["content"]
             if part.get("type") == "tool_use"]
    handed = [part["input"].get("message", "") for part in calls if part["name"] == "SubagentHandback"]
    report = "\n".join(handed) or text_of(talk[-1]["message"]["content"])
    opened = " ".join(json.dumps(part["input"]) for part in calls if part["name"] in ("Read", "Bash"))
    return {"brief": text_of(talk[0]["message"]["content"]), "report": report,
            "checklists": set(re.findall(r"skills/review-(frontend|backend)(?![\w-])", opened)),
            "start": moment(talk[0]["timestamp"]), "end": moment(talk[-1]["timestamp"])}


def read_comparison(meta):
    """None as well for a transcript another session is still writing: a column that is only shown stops nothing."""
    try:
        return read_report(meta)
    except (OSError, ValueError):
        return None


def reports_since(since):
    found = {"review": [], "look": []}
    for meta in TRANSCRIPTS.glob("*/*/subagents/**/*.meta.json"):
        if meta.stat().st_mtime < since.timestamp():
            continue
        kind = ROLES.get(json.loads(meta.read_text()).get("agentType", "").split(":")[-1])
        report = {"review": read_report, "look": read_comparison}[kind](meta) if kind else None
        if report and report["report"]:
            found[kind].append(report)
    return found


def reviews_of(mr, reviews):
    first_commit = min((at for _, at in mr["commits"]), default=mr["created"])
    branch, commits = mr["branch"].split("_")[0] + "_", [sha[:8] for sha, _ in mr["commits"]]

    def about(review):
        text = review["brief"] + review["report"]
        if mr["merged"] and review["start"] > mr["merged"]:
            return branch in review["brief"]
        by_key = any(re.search(re.escape(key) + r"(?!\d)", review["brief"]) for key in mr["keys"])
        return any(mark in text for mark in (branch, *commits)) or (by_key and review["end"] >= first_commit)

    return [r for r in reviews if about(r)]


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True)


def patch(base, head, files):
    rows = git("diff", "--unified=0", "--no-prefix", base, head, "--", *files).stdout.splitlines()
    return Counter(row for row in rows if row[:1] in "+-" and row[:3] not in ("+++", "---"))


def changed_since(mr, reviews, trunk):
    """Lines by which the MR's own patch differs from the closest one among the commits its reviews name."""
    if git("cat-file", "-e", mr["head"]).returncode:
        return None
    after, differences = patch(mr["base"], mr["head"], mr["files"]), []
    for sha in {sha for r in reviews for sha in re.findall(r"\b[0-9a-f]{8,40}\b", r["brief"] + r["report"])}:
        if git("cat-file", "-e", f"{sha}^{{commit}}").returncode or contains(trunk, sha):
            continue
        before = patch(git("merge-base", sha, trunk).stdout.strip(), sha, mr["files"])
        differences.append(sum(((before - after) + (after - before)).values()))
    return min(differences, default=None)


def judge_review(mr, reviews, target):
    mine = reviews_of(mr, reviews)
    level, text = judge_before_merge(mr, [r for r in mine if not mr["merged"] or r["end"] <= mr["merged"]], target)
    later = [r for r in mine if mr["merged"] and r["end"] > mr["merged"]]
    checklists = set().union(*(r["checklists"] for r in later))
    if level in (OK, NOTE) or not checklists or unseen(mr, checklists):
        return level, text
    sides = ", ".join(SIDES[side] for side in sorted(checklists))
    return NOTE, f"перепроверено {max(r['end'] for r in later).astimezone():%d.%m %H:%M}, {sides}; до слияния: {text}"


def unseen(mr, checklists):
    return [f"{SIDES[side]} не смотрели: {lines} строк" for side, lines in mr["sides"].items()
            if side not in checklists and lines > SMALL]


def judge_before_merge(mr, finished, target):
    if not finished:
        if mr["lines"] <= SMALL:
            return NOTE, f"маленькая правка, {mr['lines']} строк: отдельное ревью не положено"
        return BAD, f"не было, {mr['lines']} строк"
    times = f"×{len(finished)}" if len(finished) > 1 else ""
    checklists = set().union(*(r["checklists"] for r in finished))
    if not checklists:
        return WARN, f"было{times}, но без чек-листа"
    if unseen(mr, checklists):
        return WARN, "; ".join(unseen(mr, checklists))
    late = changed_since(mr, finished, f"origin/{target}")
    done = f"по чек-листу{times}: " + ", ".join(SIDES[side] for side in sorted(checklists))
    if late is None:
        return OK, done
    return (WARN if late > SMALL else OK), done + (f"; после него изменено {late} строк" if late else "")


def last_comparisons(looks):
    """For each picture the last subagent that compared it, with its two counts of differences."""
    last = {}
    for look in sorted(looks, key=lambda look: look["end"]):
        for picture, seen, enlarged in COMPARED.findall(look["report"]):
            last[Path(picture.strip("`*' ")).name] = look, int(seen), int(enlarged)
    return list(last.values())


def judge_reference(mr, looks):
    headers = [path.read_text(errors="ignore").split("\n## ")[0] for path in task_files(mr)]
    named = [match.group(1) for header in headers for match in [REFERENCE.search(header)] if match]
    if all(NO_REFERENCE.match(picture) for picture in named):
        return NONE, ""
    compared = last_comparisons(reviews_of(mr, looks))
    if not compared:
        return (NOTE if mr["lines"] <= SMALL else WARN), f"образец есть, сверки не было, {mr['lines']} строк"
    seen, enlarged = (sum(counts) for counts in list(zip(*compared))[1:])
    end = max(look["end"] for look, _, _ in compared)
    after_merge = bool(mr["merged"]) and end > mr["merged"]
    late = [changed_since(mr, [look], mr["base"]) for look, _, _ in compared if not mr["merged"] or look["end"] <= mr["merged"]]
    lines, unknown = max((count for count in late if count), default=0), None in late
    text = (f"сверено {'после слияния ' if after_merge else ''}{end.astimezone():%d.%m %H:%M}: "
            f"заметных отличий {seen}, мелких {enlarged}")
    if lines or unknown:
        text += f"; после сверки изменено {lines} строк" if lines else "; не видно, менялось ли что-то после сверки"
    return (WARN if seen or lines > SMALL else NOTE if after_merge or unknown else OK), text


def judge_ci(mr):
    status = mr["pipeline"]
    return {"success": (OK, "зелёный"), None: (BAD, "не запускался")}.get(status, (BAD if mr["merged"] else WARN, status))


def judge_tests(mr):
    return (OK, f"файлов: {mr['tests']}") if mr["tests"] else (NOTE, "не менялись")


def contains(deployed, commit):
    return git("merge-base", "--is-ancestor", commit, deployed).returncode == 0


def judge_deploy(mr, shas, missing):
    if not shas:
        return NONE, "нет выкладок"
    if any(contains(sha, mr["commit"]) for sha in shas):
        return OK, "выложено"
    return missing, "ещё нет"


def judge_task(mr, tasks):
    known = [tasks[key] for key in mr["keys"] if key in tasks]
    if not known:
        return NONE, "трекер не прочитан"
    problems = []
    for task in known:
        name = f"{task['key']}: " if len(known) > 1 else ""
        first_commit = min((at for _, at in mr["commits"]), default=mr["created"])
        if not any(f"merge_requests/{mr['iid']}" in c["text"] or moment(c["at"]) >= first_commit for c in task["comments"]):
            problems.append(name + "нет комментария")
        if UNFINISHED.search(task["column"] or ""):
            problems.append(name + f"стоит в «{task['column']}»")
        if not task["estimate"]:
            problems.append(name + "нет оценки")
    columns = ", ".join(dict.fromkeys(task["column"] or "?" for task in known))
    if not problems:
        return OK, columns
    return (NOTE if all(p.endswith("нет оценки") for p in problems) else WARN), "; ".join(problems)


def task_files(mr):
    return [path for key in mr["keys"] for path in list(TASKS.glob(f"*/{key}.md"))[:1]]


def judge_file(mr):
    present = task_files(mr)
    if not present:
        return WARN, "нет: решения и проверки не записаны"
    left = []
    for path in present:
        section = re.search(r"^## Not verified[^\n]*\n(.*?)(?=^## |\Z)", path.read_text(errors="ignore"), re.S | re.M)
        body = section.group(1).strip() if section else ""
        if body and not re.match(r"(?i)[-*\s]*(none|nothing|нет|—|-)?\W*$|[-*\s]*(none|nothing)\b", body):
            left.append(" ".join(body.split())[:300])
    return (NOTE, "не проверено: " + " / ".join(left)) if left else (OK, "есть")


def changed_lines(diff):
    return len(re.findall(r"^[+-]", diff["diff"], re.M))


def load_mr(iid):
    base = f"projects/:id/merge_requests/{iid}"
    mr, commits, diffs = api(base), api(f"{base}/commits?per_page=100"), api(f"{base}/changes")["changes"]
    counted = [d for d in diffs if not NOT_COUNTED.search(d["new_path"])]
    squash = git("log", "-1", "--format=%B", mr["squash_commit_sha"]).stdout if mr.get("squash_commit_sha") else ""
    own = KEY.findall(f"{mr['title']} {squash} {mr['source_branch'].replace('_', ' ')}")
    prefix = own[0].split("-")[0] if own else ""
    keys = [key for key in dict.fromkeys(own + KEY.findall(" ".join(c["title"] for c in commits)))
            if key.split("-")[0] == prefix]
    return {
        "iid": iid, "title": (squash.strip().split("\n")[0] or mr["title"]), "url": mr["web_url"],
        "branch": mr["source_branch"], "keys": keys,
        "created": moment(mr["created_at"]), "merged": moment(mr["merged_at"]) if mr["merged_at"] else None,
        "commit": mr["merge_commit_sha"] or mr["squash_commit_sha"] or mr["sha"],
        "commits": [(c["id"], moment(c["created_at"])) for c in commits],
        "head": mr["sha"], "base": mr["diff_refs"]["base_sha"], "files": [d["new_path"] for d in counted],
        "lines": sum(map(changed_lines, counted)),
        "sides": {side: sum(changed_lines(d) for d in counted if ending.search(d["new_path"]) and not TEST_FILE.search(d["new_path"]))
                  for side, ending in SIDE_FILES.items()},
        "tests": sum(bool(TEST_FILE.search(d["new_path"])) for d in diffs),
        "pipeline": (mr.get("head_pipeline") or {}).get("status"), "anyway": let_through(mr["web_url"]),
    }


def merged_requests(since, author, target):
    stamp = since.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    found, page_number = [], 0
    while len(found) == 100 * page_number:
        page_number += 1
        found += api(f"projects/:id/merge_requests?state=merged&author_username={author}&target_branch={target}"
                     f"&updated_after={stamp}&per_page=100&page={page_number}")
    return [m for m in found if moment(m["merged_at"]) >= since]


def merged_since(since, author, target):
    return sorted(m["iid"] for m in merged_requests(since, author, target))


def let_through(url):
    rows = [json.loads(line) for line in ANYWAY.read_text(encoding="utf-8").splitlines()] if ANYWAY.exists() else []
    return next((row["reason"] for row in reversed(rows) if row["url"] == url), None)


def deployed(target):
    rows = api("projects/:id/deployments?status=success&order_by=id&sort=desc&per_page=100")
    stand = [r["sha"] for r in rows if r["ref"] == target]
    production = [r["sha"] for r in rows if r["ref"] in ("master", "main") and r["ref"] != target]
    return stand[:3], production[:3]


def task_states(keys):
    if not TASK_STATE.exists() or not keys:
        return {}
    out = subprocess.run([sys.executable, str(TASK_STATE), *keys], capture_output=True, text=True)
    if out.returncode:
        print(f"tracker not read: {out.stderr.strip()[:200]}", file=sys.stderr)
        return {}
    return {task["key"]: task for task in json.loads(out.stdout)}


def judge(mr, reports, tasks, stand, production, target):
    checks = {"review": judge_review(mr, reports["review"], target), "reference": judge_reference(mr, reports["look"]),
              "ci": judge_ci(mr), "tests": judge_tests(mr), "file": judge_file(mr)}
    if mr["anyway"]:
        level, text = checks["review"]
        checks["review"] = level, f"{text}; влито с пометкой: {mr['anyway']}"
    if mr["merged"]:
        checks |= {"stand": judge_deploy(mr, stand, BAD), "production": judge_deploy(mr, production, NOTE),
                   "task": judge_task(mr, tasks)}
    return checks


def worst(checks):
    levels = [level for level, _ in checks.values()]
    return next((level for level in (BAD, WARN) if level in levels), OK)


def page(project, since, rows, chosen=False):
    counts = {level: sum(worst(checks) == level for _, checks in rows) for level in (OK, WARN, BAD)}
    tasks = len({key for mr, _ in rows for key in mr["keys"]})
    body = []
    for mr, checks in sorted(rows, key=lambda r: ((BAD, WARN, OK).index(worst(r[1])), -r[0]["iid"])):
        cells = "".join(
            f'<td class="{checks.get(name, (NONE, ""))[0]}"><b>{SIGN[checks.get(name, (NONE, ""))[0]]}</b> '
            f'{html.escape(checks.get(name, (NONE, ""))[1])}</td>' for name, _ in COLUMNS)
        body.append(f'<tr class="{worst(checks)}"><th><a href="{mr["url"]}">!{mr["iid"]}</a> '
                    f'<span>{html.escape(mr["title"])}</span></th>{cells}</tr>')
    head = "".join(f"<th>{title}</th>" for _, title in COLUMNS)
    template = Path(__file__).with_name("audit.html").read_text(encoding="utf-8")
    fields = {"project": html.escape(project), "range": "Выбранные MR" if chosen else f"Слито с {since.astimezone():%d.%m %H:%M}",
              "since_iso": since.isoformat(), "now": datetime.datetime.now().strftime("%d.%m %H:%M"), "mrs": len(rows), "tasks": tasks,
              "ok": counts[OK], "warn": counts[WARN], "bad": counts[BAD], "head": head, "rows": "\n".join(body)}
    return re.sub(r"\{\{(\w+)\}\}", lambda m: str(fields[m.group(1)]), template)


def judged(iids, since, target):
    with ThreadPoolExecutor(8) as pool:
        mrs = list(pool.map(load_mr, iids))
        oldest = min([since, *(at for mr in mrs for _, at in mr["commits"])])
        reports, places = pool.submit(reports_since, oldest), pool.submit(deployed, target)
        tasks = pool.submit(task_states, sorted({key for mr in mrs for key in mr["keys"]}))
        stand, production = places.result()
        return list(zip(mrs, pool.map(lambda mr: judge(mr, reports.result(), tasks.result(), stand, production, target), mrs)))


def main():
    options = argparse.ArgumentParser(usage=__doc__)
    options.add_argument("--since")
    options.add_argument("--hours", type=float, default=16)
    options.add_argument("--again", action="store_true")
    options.add_argument("--mr", type=int, action="append")
    options.add_argument("--target", default="develop")
    options.add_argument("--html", type=Path)
    options.add_argument("--open", action="store_true")
    args = options.parse_args()
    since = moment(args.since) if args.since else datetime.datetime.now().astimezone() - datetime.timedelta(hours=args.hours)
    if args.again:
        since = moment(re.search(r'data-since="([^"]+)"', args.html.read_text(encoding="utf-8")).group(1))
    git("fetch", "-q", "origin")
    rows = judged(args.mr or merged_since(since, api("user")["username"], args.target), since, args.target)
    for mr, checks in rows:
        problems = [f"{name}: {text}" for name, (level, text) in checks.items() if level in (BAD, WARN)]
        print(f"{SIGN[worst(checks)]} !{mr['iid']} {mr['title'][:80]}" + "".join(f"\n    {p}" for p in problems))
    if args.html:
        args.html.parent.mkdir(parents=True, exist_ok=True)
        args.html.write_text(page(api("projects/:id")["path_with_namespace"], since, rows, bool(args.mr)), encoding="utf-8")
        print(args.html)
        if args.open:
            webbrowser.open(args.html.as_uri())
    return any(worst(checks) != OK for _, checks in rows)


if __name__ == "__main__":
    sys.exit(main())
