#!/usr/bin/env python3
"""Self-check log since the last review: firings per day and each firing with the reply after it.

python3 review_check_before_asking.py          firings since the last review
python3 review_check_before_asking.py --all    the whole log
python3 review_check_before_asking.py --done   mark the review done
python3 review_check_before_asking.py --corrections   write the user's messages since the last review, each after
                                                      the end of the agent's reply before it, to a file for a reader
"""
import collections
import importlib.util
import json
import sys
import tempfile
from datetime import datetime
from pathlib import Path

spec = importlib.util.spec_from_file_location("hook", Path(__file__).with_name("check-before-asking.py"))
hook = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hook)


def pairs(records):
    """Each firing with the first reply after it in the same session."""
    open_firing, result = {}, []
    for r in records:
        if r.get("event") == "fired":
            open_firing[r.get("session")] = len(result)
            result.append((r, None))
        elif r.get("event") == "after" and r.get("session") in open_firing:
            i = open_firing.pop(r.get("session"))
            result[i] = (result[i][0], r)
    return result


PROJECTS = Path.home() / ".claude" / "projects"
REPLY_TAIL = 300
MESSAGE_HEAD = 600


def text_of(content):
    if isinstance(content, str):
        return content.strip()
    return " ".join(c.get("text", "") for c in content or [] if isinstance(c, dict) and c.get("type") == "text").strip()


def user_turns(root, since):
    """The user's own messages after `since`, each with the tail of the agent's reply before it, oldest first."""
    turns = []
    for session in root.glob("*/*.jsonl"):
        if datetime.fromtimestamp(session.stat().st_mtime).astimezone() < since:
            continue
        reply = ""
        for line in session.read_text(encoding="utf-8", errors="ignore").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            content = (r.get("message") or {}).get("content")
            if r.get("type") == "assistant":
                reply = text_of(content if isinstance(content, list) else []) or reply
                continue
            if r.get("type") != "user" or r.get("isMeta") or r.get("isCompactSummary") or "toolUseResult" in r:
                continue
            text = text_of(content)
            stamp = r.get("timestamp")
            if not text or text.startswith("<") or not reply or not stamp:
                continue
            when = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
            if when > since:
                turns.append({"time": when.astimezone(), "project": session.parent.name, "reply": reply, "text": text})
    return sorted(turns, key=lambda t: t["time"])


def write_corrections(records, root=PROJECTS):
    reviews = [r["time"] for r in records if r.get("event") == "review"]
    since = reviews[-1] if reviews else next((r["time"] for r in records if r.get("event") == "fired"), None)
    since = datetime.fromisoformat(since) if since else datetime.now().astimezone()
    turns = user_turns(root, since)
    out = Path(tempfile.gettempdir()) / f"user-messages-since-{since:%Y-%m-%d}.md"
    with out.open("w", encoding="utf-8") as f:
        for t in turns:
            f.write(f"## {t['time']:%Y-%m-%d %H:%M} {t['project']}\n"
                    f"Agent: …{' '.join(t['reply'].split())[-REPLY_TAIL:]}\n"
                    f"User: {' '.join(t['text'].split())[:MESSAGE_HEAD]}\n\n")
    print(f"{len(turns)} messages since {since:%Y-%m-%d %H:%M}: {out}")


def main():
    records = hook.read_log()
    if "--corrections" in sys.argv:
        write_corrections(records)
        return
    if "--done" in sys.argv:
        hook.write_log({"time": datetime.now().astimezone().isoformat(timespec="seconds"), "event": "review"})
        return
    if "--all" not in sys.argv:
        last = max((i for i, r in enumerate(records) if r.get("event") == "review"), default=-1)
        records = records[last + 1:]
    found = pairs(records)
    per_day = collections.Counter(f["time"][:10] for f, _ in found)
    print("Firings per day:", ", ".join(f"{day} {n}" for day, n in sorted(per_day.items())) or "none")
    for n, (fired, after) in enumerate(found, 1):
        project = Path(fired.get("cwd") or "?").name
        print(f"\n{n}. {fired['time'][:16]} {project}")
        for t in fired.get("triggers", []):
            print(f"   trigger: {t}")
        print(f"   after: {' '.join((after or {}).get('text', '—').split())[:400]}")


if __name__ == "__main__":
    main()
