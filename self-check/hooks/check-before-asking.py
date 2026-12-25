#!/usr/bin/env python3
"""Stop hook: a reply with questions to the user or "not checked" items gets one self-check pass before the turn ends.

Blocks once: on the continuation stop_hook_active is true and the hook lets the turn end.
Stays silent under `claude -p`: there the reply after the self-check would replace the answer the caller reads.
Each firing and the reply after it go to the log (CHECK_BEFORE_ASKING_LOG, default ~/.claude/check-before-asking.jsonl,
outside the script's folder, which a plugin update replaces); review_check_before_asking.py reads it.
Test: python3 test_check_before_asking.py.
"""
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

NOT_CHECKED = re.compile(
    r"(?i)(?<!ничего )\bне\s+(проверял|проверил|проверено|проверена|проверены|проверялся|проверялась|проверялось|проверялись|посмотрел|смотрел|открывал|открыл|сверял|сверил|запускал|запустил)\b"
    r"|\bnot\s+(checked|verified)\b|\bdidn'?t\s+(check|look|verify)\b"
)
QUESTION_ROUND = re.compile(r"(?m)^\s*(\d+[.)]|[-*])\s.*\?|^#+\s*Вопрос|^\*\*Вопрос")
CODE_BLOCK = re.compile(r"```.*?```", re.S)
QUOTED = re.compile(r"«[^»\n]*»|\"[^\"\n]*\"|`[^`\n]*`")
URL = re.compile(r"https?://\S*[^\s?]")
PRINT_FLAGS = {"-p", "--print"}
LOG = Path(os.environ.get("CHECK_BEFORE_ASKING_LOG", Path.home() / ".claude" / "check-before-asking.jsonl"))
REVIEW_EVERY = timedelta(days=7)

REASON = (
    "Self-check before this reply stands. For every question to the user and every \"not checked\" / «не проверял» item "
    "in your last message, open each source that could settle it yourself (the task with its history and comments, "
    "the design, the spec, the code, the stand, a local run, logs) and do the check now. Keep only what only the user "
    "has: a preference or a business decision no source settles, an access, an action by hand, or the word for a step "
    "that goes outside and cannot be taken back (a merge, a deletion, a publication). Then reply; the user may open "
    "the chat hours later and read nothing but this reply. After a report on finished work: the whole report again, "
    "corrected. Otherwise briefly what changed (answers you found, items now checked, questions withdrawn; nothing: "
    "one line saying so), with every question that remains in full."
)
CAUGHT = " This check fired on: {}."
MAX_CAUGHT = 5
NUDGE = " Also end the reply with this line to the user: «Самопроверки не разбирались с {since}: скажи «разбери самопроверки»»."


def triggers(message):
    text = CODE_BLOCK.sub("", message or "")
    unquoted = QUOTED.sub("", text)
    asking = URL.sub("", QUOTED.sub(lambda m: m.group(0).replace("?", ""), text))
    found = [unquoted[max(m.start() - 60, 0):m.end() + 40] for m in NOT_CHECKED.finditer(unquoted)]
    found += [m.group(0).strip()[:160] for m in QUESTION_ROUND.finditer(asking)]
    return [" ".join(t.split()) for t in found]


def claude_argv():
    """The command line of the claude process this hook runs under, None when there is none."""
    pid = os.getppid()
    for _ in range(4):
        try:
            ppid, *argv = subprocess.run(["ps", "-o", "ppid=,args=", "-p", str(pid)], capture_output=True,
                                         text=True).stdout.split()
        except (OSError, ValueError):
            return None
        if argv and Path(argv[0]).name == "claude":
            return argv
        pid = int(ppid)
    return None


def read_log():
    try:
        return [json.loads(line) for line in LOG.read_text(encoding="utf-8").splitlines() if line.strip()]
    except (OSError, ValueError):
        return []


def write_log(record):
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a", encoding="utf-8") as log:
            log.write(json.dumps(record, ensure_ascii=False) + "\n")
    except OSError:
        pass


def review_due(records, now):
    """The date the unreviewed firings start from, when a week has passed without a review and today has no nudge yet."""
    reviews = [r["time"] for r in records if r.get("event") == "review"]
    since = reviews[-1] if reviews else next((r["time"] for r in records if r.get("event") == "fired"), None)
    nudged_today = any(r.get("event") == "nudge" and r["time"][:10] == now[:10] for r in records)
    if since and not nudged_today and datetime.fromisoformat(now) - datetime.fromisoformat(since) >= REVIEW_EVERY:
        return since[:10]
    return None


def main():
    hook = json.load(sys.stdin)
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    base = {"time": now, "session": hook.get("session_id"), "cwd": hook.get("cwd")}
    message = hook.get("last_assistant_message")
    if hook.get("stop_hook_active"):
        write_log({**base, "event": "after", "text": (message or "")[:600]})
        return
    found = triggers(message)
    if not found or PRINT_FLAGS & set(claude_argv() or []):
        return
    since = review_due(read_log(), now)
    write_log({**base, "event": "fired", "triggers": found})
    reason = REASON + CAUGHT.format("; ".join(f"«{t}»" for t in found[:MAX_CAUGHT]))
    if since:
        write_log({**base, "event": "nudge"})
        reason += NUDGE.format(since=since)
    print(json.dumps({"decision": "block", "reason": reason}))


if __name__ == "__main__":
    main()
