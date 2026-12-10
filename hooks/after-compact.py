#!/usr/bin/env python3
"""SessionStart hook for source "compact": points the model at the last state file named in this session.

A state file says "after any compaction" (the latest mentioned wins); without one, the latest existing task file
~/.workflow/tasks/<project>/<id>.md, then the latest handoff document.
Test: python3 test_after_compact.py.
"""
import json
import os
import re
import sys

STATE_FILE = re.compile(r"(?:~|/Users/[\w.-]+)/(?:\.claude/plans|\.workflow/tasks/[\w.-]+)/[\w.-]+\.md"
                        r"|/[\w./-]*handoff[\w.-]*\.md")


MARKER = "after any compaction"


def read(path):
    try:
        return open(os.path.expanduser(path), encoding="utf-8", errors="ignore").read()
    except (OSError, TypeError):
        return None


def last_state_file(transcript_path):
    paths = list(dict.fromkeys(reversed(STATE_FILE.findall(read(transcript_path) or ""))))
    marked = [p for p in paths if MARKER in (read(p) or "")]
    tasks = [p for p in paths if "/.workflow/tasks/" in p and read(p) is not None]
    handoffs = [p for p in paths if "handoff" in p and read(p) is not None]
    return (marked or tasks or handoffs or [None])[0]


def main():
    hook = json.load(sys.stdin)
    path = last_state_file(hook.get("transcript_path"))
    if not path:
        return
    context = (f"The context was just compacted. Before anything else, read {path}: it holds this work's decisions, "
               "what is done and what is pending. Continue from it, not from memory of the summary alone.")
    print(context)


if __name__ == "__main__":
    main()
