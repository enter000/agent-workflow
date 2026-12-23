#!/usr/bin/env python3
"""Keeps a series, or one task given with «автономно», going while the user is away.

series.py on <state file>   this session works without the user from now on
series.py off               the work is over, or only the user can move it on
series.py                   the Stop hook: while the mark is on, a turn that asks the user something, or that ends with
                            nothing running in the background, is sent back
The mark is ~/.workflow/series/<session id>; it holds the state file's path. A loop is cut by Claude Code itself: after
eight blocks in a row without a tool call it ends the turn.
Test: python3 test_series.py.
"""
import json
import os
import re
import sys
from pathlib import Path

MARKS = Path.home() / ".workflow" / "series"
NOT_A_QUESTION = re.compile(r"```.*?```|`[^`\n]*`|«[^»\n]*»|\"[^\"\n]*\"|https?://\S+", re.S)
RULES = (
    "The user is away and has already said yes to the whole of this work (`task` skill, series.md, \"Without the user\"). "
    "Do now, in this same turn: what the rules, the card or the user's earlier words settle, do it; a choice you have a "
    "recommendation for, take it and write it under \"Decided without the user\" in {state}; what only the user has, "
    "mark that item `blocked: <question>` there. Then go on: the next step, or the next item. Nothing can go on without the "
    "user, or it is finished: run `python3 {script} off`, then report, and only then ask."
)


def question(message):
    text = NOT_A_QUESTION.sub("", message or "")
    return next((line.strip()[-200:] for line in text.splitlines() if "?" in line), None)


def reason_to_go_on(hook, state):
    asked = question(hook.get("last_assistant_message"))
    rules = RULES.format(state=state, script=Path(__file__).resolve())
    if asked:
        return f"You are working without the user, and this reply asks the user: «{asked}». {rules}"
    if hook.get("background_tasks") == []:
        return f"You are working without the user, but the turn ends with nothing running in the background, so the work stands still. {rules}"
    return None


def stop_hook():
    hook = json.load(sys.stdin)
    mark = MARKS / str(hook.get("session_id"))
    if not mark.is_file():
        return
    reason = reason_to_go_on(hook, mark.read_text(encoding="utf-8").strip())
    if reason:
        print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))


def main():
    command = sys.argv[1:]
    if not command:
        return stop_hook()
    mark = MARKS / os.environ["CLAUDE_CODE_SESSION_ID"]
    if command[0] == "on" and len(command) == 2 and Path(command[1]).expanduser().is_file():
        MARKS.mkdir(parents=True, exist_ok=True)
        mark.write_text(command[1], encoding="utf-8")
        print(f"series on: {command[1]}")
    elif command == ["off"]:
        mark.unlink(missing_ok=True)
        print("series off")
    else:
        sys.exit("usage: series.py on <existing state file> | off")


if __name__ == "__main__":
    main()
