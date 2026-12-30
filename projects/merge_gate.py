#!/usr/bin/env python3
"""A `glab` that checks a merge request before an agent merges it, so that the check cannot be forgotten.

Put it before the real one: ln -s <this repository>/projects/merge_gate.py ~/.local/bin/glab
Every call goes on to the real glab. Before a merge (`glab mr merge`, the API's .../merge, from a script too) in an agent's
session, inside a project with a card, audit.py looks at the user's own MR:
into any other branch    the review (by the checklist, nothing big changed after it) and the task file
from develop into master  every column of every MR that the release brings; the comparison with a picture is shown, not demanded
and at anyone's MR, in a project with a develop branch (services/turns.md):
into master               the release is this session's by the line of devices.py
into develop              no other session is releasing
Something is missing: the merge does not start, and the last line says what to do.
MERGE_ANYWAY="<why>" before the command lets it through, on the user's word or for a false alarm; the reason goes to
~/.workflow/log/merge-anyway.jsonl and onto the audit's page. Test: python3 test_merge_gate.py.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.realpath(__file__))
MERGE_PATH = re.compile(r"^/?projects/([^/]+)/merge_requests/(\d+)/merge/?(?:\?.*)?$")
WITH_VALUE = {"-m", "--message", "--squash-message", "--sha", "-R", "--repo"}
PRODUCTION, STAND = ("master", "main"), "develop"
SHOWN_ONLY = {"reference"}


def merge_asked(args):
    if "--help" in args or "-h" in args:
        return None
    if args[:1] == ["api"]:
        found = next(filter(None, map(MERGE_PATH.match, args[1:])), None)
        return found and {"project": found[1], "mr": found[2]}
    words, project, rest = [], None, iter(args)
    for word in rest:
        name, _, value = word.partition("=")
        if name in WITH_VALUE:
            value = value or next(rest, "")
            project = value if name in ("-R", "--repo") else project
        elif not word.startswith("-"):
            words.append(word)
    if words[:2] not in (["mr", "merge"], ["mr", "accept"]):
        return None
    return {"project": project, "mr": words[2].lstrip("!") if len(words) > 2 else ""}


def real_glab():
    for folder in os.environ["PATH"].split(os.pathsep):
        path = os.path.join(folder, "glab")
        if os.access(path, os.X_OK) and os.path.realpath(path) != os.path.realpath(__file__):
            return path
    sys.exit("glab: the real one is not in PATH")


def missing(asked):
    """What the merge lacks: a list of lines, empty when it may go on."""
    import datetime
    import json
    import subprocess
    from urllib.parse import unquote
    sys.path.insert(0, HERE)
    import audit

    card = subprocess.run([os.path.join(HERE, "find-card.sh")], capture_output=True, text=True).stdout
    if not card.strip() or card.startswith("no card"):
        return [], None
    here = audit.api("projects/:id")
    named = unquote(asked["project"] or ":id")
    if named not in (":id", ":fullpath", str(here["id"])) and not named.removesuffix(".git").endswith(here["path_with_namespace"]):
        return [f"the MR is in {named}, this folder is {here['path_with_namespace']}: run the merge from the project's folder"], None
    iid = asked["mr"]
    if not iid.isdigit():
        seen = subprocess.run([real_glab(), "mr", "view", *([iid] if iid else []), "-F", "json"], capture_output=True, text=True)
        iid = json.loads(seen.stdout)["iid"]
    request = audit.api(f"projects/:id/merge_requests/{iid}")
    audit.git("fetch", "-q", "origin")
    source, target = request["source_branch"], request["target_branch"]
    turn = []
    if not audit.git("rev-parse", "-q", "--verify", f"origin/{STAND}").returncode:
        turn = list(turn_gaps(target, release_holder(os.path.basename(os.path.dirname(card.strip())))))
    me = audit.api("user")["username"]
    if request["author"]["username"] != me:
        return turn, request["web_url"]
    now = datetime.datetime.now().astimezone()
    days_ago = lambda days: now - datetime.timedelta(days=days)
    if target in PRODUCTION and source == STAND:
        coming = set(audit.git("rev-list", f"origin/{target}..origin/{source}").stdout.split())
        brought = [m["iid"] for m in audit.merged_requests(days_ago(30), me, source)
                   if coming & {m["merge_commit_sha"], m["squash_commit_sha"], m["sha"]}]
        return turn + list(release_gaps(audit.judged(brought, days_ago(3), source))), request["web_url"]
    return turn + list(merge_gaps(audit.judged([int(iid)], days_ago(3), target))), request["web_url"]


def release_holder(project):
    sys.path.insert(0, os.path.join(HERE, "..", "services"))
    import devices
    return devices.holder(f"{project}:release")


def turn_gaps(target, holder):
    mine, ticket = holder or (False, None)
    if ticket and not mine and target in (*PRODUCTION, STAND):
        yield f"another session is releasing this project, ticket {ticket}: wait for your turn by services/turns.md"
    elif not ticket and target in PRODUCTION:
        yield "a release without its turn: services/devices.py take release --for '<what goes out>', by services/turns.md"


def merge_gaps(rows):
    for mr, checks in rows:
        for name in ("review", "file") if mr["keys"] else ("review",):
            level, text = checks[name]
            if level in ("bad", "warn"):
                yield f"!{mr['iid']} {name}: {text}"


def release_gaps(rows):
    for mr, checks in rows:
        if not mr["anyway"]:
            for name, (level, text) in checks.items():
                if level in ("bad", "warn") and name not in SHOWN_ONLY:
                    yield f"!{mr['iid']} {name}: {text}"


def let_through(reason, url):
    import datetime
    import json
    sys.path.insert(0, HERE)
    import audit
    audit.ANYWAY.parent.mkdir(parents=True, exist_ok=True)
    with audit.ANYWAY.open("a", encoding="utf-8") as log:
        log.write(json.dumps({"url": url, "reason": reason, "at": datetime.datetime.now().isoformat(timespec="minutes")},
                             ensure_ascii=False) + "\n")


def main():
    args = sys.argv[1:]
    asked = merge_asked(args) if os.environ.get("CLAUDECODE") else None
    if asked:
        try:
            gaps, url = missing(asked)
        except Exception as error:
            gaps, url = [f"the check itself failed: {type(error).__name__}: {str(error)[:200]}"], None
        reason = os.environ.get("MERGE_ANYWAY", "").strip()
        if gaps and not reason:
            sys.exit("MERGE STOPPED, " + "; ".join(gaps) + "\nDo what is missing (`task` skill: ship-task, step 7) and merge again. "
                     "Only on the user's word or for a false alarm: MERGE_ANYWAY=\"<why>\" before the command; the user sees the reason.")
        if gaps:
            let_through(f"{reason} ({'; '.join(gaps)})", url)
    glab = real_glab()
    os.execv(glab, [glab, *args])


if __name__ == "__main__":
    main()
