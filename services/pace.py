#!/usr/bin/env python3
"""How long the leads of this series really take, and how big an item still fits before a deadline.

pace.py                               finished leads (usual and longest), running leads with their minutes and last actions
pace.py --until 11:00 [--release 40]  also the hours counted back from the deadline and the biggest estimate that still fits
A lead is a general-purpose subagent the hub started; its time runs from its brief to its first report.
Test: python3 test_pace.py.
"""
import argparse
import json
import os
import statistics
from collections import deque
from datetime import datetime, timedelta
from pathlib import Path

PROJECTS = Path(os.environ.get("PACE_PROJECTS", Path.home() / ".claude" / "projects"))
REPORT_BEFORE = 20
MERGE_BEFORE_RELEASE = 15
SPARE = 1.5
SMALLEST_ITEM = 10
SHORTEST_LEAD = 5
LAST_ACTIONS = 3
SAY_WHAT_THEY_DO = ("Bash", "Agent")
SILENCE_WORTH_SAYING = 15


def minutes(start, end):
    return round((end - start).total_seconds() / 60)


def calls(row):
    content = (row.get("message") or {}).get("content") if row.get("type") == "assistant" else None
    return [part for part in content or [] if isinstance(part, dict) and part.get("type") == "tool_use"]


def said(row):
    inputs = [call.get("input") or {} for call in calls(row) if call.get("name") in SAY_WHAT_THEY_DO]
    return [given["description"] for given in inputs if given.get("description")]


def reports(row):
    return any(call.get("name") == "SubagentHandback" for call in calls(row))


def lead(meta):
    about = json.loads(meta.read_text(encoding="utf-8"))
    if about.get("agentType") != "general-purpose" or about.get("spawnDepth", 1) > 1:
        return None
    transcript = meta.with_name(meta.name.replace(".meta.json", ".jsonl"))
    if not transcript.is_file():
        return None
    start = end = seen = None
    actions = deque(maxlen=LAST_ACTIONS)
    with transcript.open(encoding="utf-8") as lines:
        for line in lines:
            row = json.loads(line)
            if not row.get("timestamp"):
                continue
            moment = datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00")).astimezone()
            if row.get("type") == "user":
                start = start or moment
            seen = moment
            actions.extend(said(row))
            if reports(row):
                end = moment
                break
    return start and {"name": about.get("description") or meta.stem, "start": start, "end": end, "seen": seen, "actions": list(actions)}


def progress(one, now):
    silent = minutes(one["seen"], now)
    silence = f" (silent for {silent} min)" if silent >= SILENCE_WORTH_SAYING else ""
    last = f". Last actions: {'; '.join(one['actions'])}" if one["actions"] else ""
    return f"Running {minutes(one['start'], now)} min{silence}: {one['name']}{last}"


def deadline(text, now):
    hour, minute = map(int, text.split(":"))
    end = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    return end if end > now else end + timedelta(days=1)


def plan(until, now, release):
    end = deadline(until, now)
    report = end - timedelta(minutes=REPORT_BEFORE)
    going_out = report - timedelta(minutes=release)
    merge = going_out - timedelta(minutes=MERGE_BEFORE_RELEASE)
    left = minutes(now, merge)
    biggest = int(left / SPARE)
    fits = f"START items estimated at up to {biggest} min" if biggest >= SMALLEST_ITEM else "START nothing"
    return [f"Deadline {end:%d.%m %H:%M}: last merge {merge:%H:%M}, release {going_out:%H:%M}, report {report:%H:%M}",
            f"Until the last merge {left} min: {fits}"]


def main():
    ask = argparse.ArgumentParser()
    ask.add_argument("--session", default=os.environ.get("CLAUDE_CODE_SESSION_ID"))
    ask.add_argument("--until")
    ask.add_argument("--release", type=int, default=30)
    args = ask.parse_args()
    now = datetime.now().astimezone()
    leads = [found for meta in PROJECTS.glob(f"*/{args.session}/subagents/*.meta.json") if (found := lead(meta))]
    done = [minutes(one["start"], one["end"]) for one in leads if one["end"]]
    done = [took for took in done if took >= SHORTEST_LEAD]
    usual = f", usual {round(statistics.median(done))} min, longest {max(done)} min" if done else ""
    print(f"Now {now:%d.%m %H:%M}. Finished leads: {len(done)}{usual}")
    for one in sorted((one for one in leads if not one["end"]), key=lambda one: one["start"]):
        print(progress(one, now))
    if args.until:
        print("\n".join(plan(args.until, now, args.release)))


if __name__ == "__main__":
    main()
