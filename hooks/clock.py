#!/usr/bin/env python3
"""UserPromptSubmit and PostToolUse hook: gives the agent a clock, which it does not have by itself.

Every message of the user comes with the local time and how long ago the chat last moved. In the middle of a long turn
the time comes again once EVERY minutes have passed since the last stamp. A subagent has a clock of its own.
Test: python3 test_clock.py.
"""
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

MARKS = Path(os.environ.get("CLOCK_MARKS", Path.home() / ".workflow" / "clock"))
EVERY = 15 * 60
WORTH_SAYING = 5 * 60
KEEP = 3 * 24 * 3600


def spell(seconds):
    hours, minutes = divmod(int(seconds) // 60, 60)
    return f"{hours} h {minutes:02d} min" if hours else f"{minutes} min"


def stamp(event, mark, now):
    past = now - mark.stat().st_mtime if mark.is_file() else None
    if event == "PostToolUse" and past is not None and past < EVERY:
        return None
    mark.parent.mkdir(parents=True, exist_ok=True)
    mark.touch()
    os.utime(mark, (now, now))
    gap = f", {spell(past)} since the last stamp" if past is not None and past >= WORTH_SAYING else ""
    return f"Clock: {datetime.fromtimestamp(now).astimezone():%a %d.%m.%Y %H:%M %z}{gap}."


def sweep(now):
    for old in MARKS.glob("*"):
        if now - old.stat().st_mtime > KEEP:
            old.unlink(missing_ok=True)


def main():
    hook = json.load(sys.stdin)
    event, now = hook.get("hook_event_name"), time.time()
    text = stamp(event, MARKS / f"{hook.get('session_id')}-{hook.get('agent_id') or 'main'}", now)
    if text:
        print(json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}}))
    if event == "UserPromptSubmit":
        sweep(now)


if __name__ == "__main__":
    main()
