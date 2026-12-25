#!/usr/bin/env python3
"""Keeps a task, or a series of them, going without the user, and the hub of a series out of the items' work.

series.py on <task file>          this session carries one task alone from now on
series.py on <state file> --hub   this session is the hub of a series: it starts leads and passes answers on
series.py stop                    the user stopped the series: running items finish, no new one can start
series.py off                     the work is over, or only the user can move it on
series.py                         the Stop and PreToolUse hook. While the mark is on, a turn that asks the user something,
                                  or that ends with nothing running in the background, is sent back. In a hub, a file
                                  edit outside its own notes and any browser tool are refused; its subagents are free
The mark is ~/.workflow/series/<session id>; it holds the state file's path and, for a hub, "hub" or "stopping". A loop is cut
by Claude Code itself: after eight blocks in a row without a tool call it ends the turn.
Test: python3 test_series.py.
"""
import json
import os
import re
import sys
from pathlib import Path

MARKS = Path.home() / ".workflow" / "series"
LEAD = "general-purpose"
NOT_A_QUESTION = re.compile(r"```.*?```|`[^`\n]*`|«[^»\n]*»|\"[^\"\n]*\"|https?://\S+", re.S)
RULES = (
    "The user handed this work over and has already said yes to the whole of it (`task` skill, \"Without the user\"). "
    "Do now, in this same turn: what the rules, the card or the user's earlier words settle, do it; a choice you have a "
    "recommendation for, take it and write it under \"Decided without the user\" in {state}; what only the user has, "
    "mark that item `blocked: <question>` there. Then go on: the next step, or the next item. Nothing can go on without the "
    "user, or it is finished: run `python3 {script} off`, then report, and only then ask."
)

HUB_FILES = tuple(str(Path(folder).expanduser()) + "/" for folder in ("~/.workflow", "~/.claude", "/tmp", "/private/tmp"))
HUB_RULE = (
    "You are the hub of a series ({state}): you start leads and pass answers on. {tool} belongs to a lead: hand this over "
    "to the running lead of the item (SendMessage) or to a new subagent (`task` skill, series.md, \"Hub\")."
)
STOP_RULE = (
    "The user stopped this series ({state}): no new item starts. Let the running leads finish and answer them by SendMessage; "
    "a search for the user goes to an Explore agent. When the user says to go on: `python3 {script} on {state} --hub`."
)
STOP_DONE = (
    "The user stopped this series and nothing is running any more: run `python3 {script} off`, then report what shipped, what "
    "waits on the stand for a release, and what was not started ({state})."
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


def is_new_lead(hook):
    return hook.get("tool_name") in ("Agent", "Task") and hook.get("tool_input", {}).get("subagent_type", LEAD) == LEAD


def refusal(hook, role):
    if hook.get("tool_name") in ("Agent", "Task"):
        return STOP_RULE if role == "stopping" and is_new_lead(hook) else None
    return HUB_RULE if is_lead_work(hook) else None


def is_lead_work(hook):
    if hook.get("tool_name", "").startswith("mcp__"):
        return True
    file = hook.get("tool_input", {}).get("file_path") or hook.get("tool_input", {}).get("notebook_path")
    return bool(file) and not str(Path(file).expanduser()).startswith(HUB_FILES)


def refuse_tool(hook, state, rule):
    reason = rule.format(state=state, tool=hook.get("tool_name"), script=Path(__file__).resolve())
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                             "permissionDecisionReason": reason}}, ensure_ascii=False))


def run_hook():
    hook = json.load(sys.stdin)
    mark = MARKS / str(hook.get("session_id"))
    if not mark.is_file():
        return
    state, role = (mark.read_text(encoding="utf-8").strip().splitlines() + [None])[:2]
    if hook.get("hook_event_name") == "PreToolUse":
        rule = refusal(hook, role) if role and not hook.get("agent_id") else None
        if rule:
            refuse_tool(hook, state, rule)
        return
    if role == "stopping":
        nothing_runs = hook.get("background_tasks") == []
        reason = STOP_DONE.format(state=state, script=Path(__file__).resolve()) if nothing_runs else None
    else:
        reason = reason_to_go_on(hook, state)
    if reason:
        print(json.dumps({"decision": "block", "reason": reason}, ensure_ascii=False))


def main():
    command = sys.argv[1:]
    if not command:
        return run_hook()
    mark = MARKS / os.environ["CLAUDE_CODE_SESSION_ID"]
    if command[0] == "on" and command[2:] in ([], ["--hub"]) and command[1:] and Path(command[1]).expanduser().is_file():
        MARKS.mkdir(parents=True, exist_ok=True)
        mark.write_text("\n".join([command[1], *(["hub"] if command[2:] else [])]), encoding="utf-8")
        print(f"series on: {command[1]}")
    elif command == ["stop"] and mark.is_file():
        mark.write_text("\n".join([mark.read_text(encoding="utf-8").splitlines()[0], "stopping"]), encoding="utf-8")
        print("series stopping: running items finish, nothing new starts")
    elif command == ["off"]:
        mark.unlink(missing_ok=True)
        print("series off")
    else:
        sys.exit("usage: series.py on <existing state file> [--hub] | stop | off")


if __name__ == "__main__":
    main()
