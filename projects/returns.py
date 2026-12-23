#!/usr/bin/env python3
"""usage, inside the repository (GitLab):
returns.py <fix>                                                    the MRs whose lines this MR corrected, by git blame
returns.py <fix> <source> --found QA|stand|production "<what>"      <source> brought the fault that <fix> repairs
returns.py --since 2026-12-15                                       how many merged MRs brought a fault, and which

A return is a fault a merged MR brought and somebody found after the merge: QA or we ourselves, on the stand or on
production. Blame names candidates only: a planned next step corrects the same lines too.
The log is ~/.workflow/log/returns.jsonl. Test: python3 test_returns.py.
"""
import argparse
import datetime
import json
import re
import sys
from collections import Counter
from pathlib import Path

from audit import NOT_COUNTED, TEST_FILE, api, git, merged_since, moment

LOG = Path.home() / ".workflow" / "log" / "returns.jsonl"
PLACES = ("QA", "stand", "production")


def corrected_lines(diff):
    path = None
    for line in diff.splitlines():
        if line.startswith("--- "):
            path = line[6:] if line.startswith("--- a/") else None
        hunk = re.match(r"@@ -(\d+)(?:,(\d+))? ", line)
        if hunk and path and not NOT_COUNTED.search(path) and not TEST_FILE.search(path):
            start, count = int(hunk[1]), int(hunk[2] or 1)
            yield path, max(start, 1), start + count - 1 if count else start + 1


def candidates(commit):
    commits = Counter()
    for path, first, last in corrected_lines(git("diff", "-U0", "-w", f"{commit}^1", commit).stdout):
        blamed = git("blame", "-w", "-s", "-l", f"-L{first},{last}", f"{commit}^1", "--", path).stdout
        commits.update(line.split()[0].lstrip("^") for line in blamed.splitlines())
    found = Counter()
    titles = {}
    for sha, lines in commits.most_common(12):
        for mr in api(f"projects/:id/repository/commits/{sha}/merge_requests"):
            if mr["state"] == "merged" and mr["target_branch"] not in ("master", "main"):
                found[mr["iid"]] += lines
                titles[mr["iid"]] = f"{mr['merged_at'][:10]} {mr['title']}"
    return [(iid, lines, titles[iid]) for iid, lines in found.most_common(5)]


def read(log):
    return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []


def record(log, entry):
    same = ("project", "fix", "source")
    kept = [row for row in read(log) if any(row[key] != entry[key] for key in same)]
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in [*kept, entry]), encoding="utf-8")


def summary(rows, project, merged):
    ours = [row for row in rows if row["project"] == project and row["source"] in merged]
    sources = {row["source"] for row in ours}
    share = round(100 * len(sources) / len(merged)) if merged else 0
    places = Counter(row["found"] for row in ours)
    head = f"{project}: merged {len(merged)}, brought a fault {len(sources)} ({share}%); found by " + ", ".join(
        f"{place} {places[place]}" for place in PLACES)
    return [head, *(f"!{row['source']} <- !{row['fix']} [{row['found']}] {row['what']}" for row in ours)]


def main():
    options = argparse.ArgumentParser(usage=__doc__)
    options.add_argument("fix", type=int, nargs="?")
    options.add_argument("source", type=int, nargs="?")
    options.add_argument("what", nargs="?")
    options.add_argument("--found", choices=PLACES)
    options.add_argument("--since")
    options.add_argument("--target", default="develop")
    args = options.parse_args()
    project = api("projects/:id")["path_with_namespace"]
    if args.since:
        merged = set(merged_since(moment(args.since), api("user")["username"], args.target))
        print("\n".join(summary(read(LOG), project, merged)))
    elif args.source and args.found and args.what:
        record(LOG, {"project": project, "fix": args.fix, "source": args.source, "found": args.found, "what": args.what,
                     "at": datetime.date.today().isoformat()})
        print(f"!{args.source} brought the fault that !{args.fix} repairs")
    elif args.fix and not args.source:
        git("fetch", "-q", "origin")
        mr = api(f"projects/:id/merge_requests/{args.fix}")
        for iid, lines, title in candidates(mr["merge_commit_sha"] or mr["squash_commit_sha"]):
            print(f"!{iid} ({lines} lines) {title}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
