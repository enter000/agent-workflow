#!/usr/bin/env python3
"""One line for what all sessions of this computer share: the real devices, a project's release and its shared parts.

devices.py                                   the clouds listed in LISTED, who holds a device, who waits
devices.py take [<cloud> ...] --for '<task>'  a ticket for the first free of the named clouds (none named: of all), else a
                                             place in the line
devices.py take release|shared --for '<what>' the same for the project of the current folder: one session at a time releases it,
                                             one changes what its other branches stand on
devices.py wait <ticket>                     waits on with the same ticket after `take` or `wait` ran out of time
devices.py free <ticket>                     gives the device back or leaves the line
`take` and `wait` return as soon as it is yours, or after --minutes (9) with code 3.
A ticket ends with its session's process, LONGEST (`shared`: LONGEST_SHARED) after it was given, or SILENCE after its last wait.
LISTED has a table row per cloud, the preferred one first: | name | devices at once | ...
Test: python3 test_devices.py.
"""
import argparse
import fcntl
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

STORE = Path(os.environ.get("DEVICES_STORE", Path.home() / ".workflow" / "devices-line.json"))
LISTED = Path(os.environ.get("DEVICES_LIST", Path.home() / ".workflow" / "services" / "devices.md"))
SESSIONS = Path(os.environ.get("DEVICES_SESSIONS", Path.home() / ".claude" / "sessions"))
FIND_CARD = Path(__file__).resolve().parents[1] / "projects" / "find-card.sh"
PROJECT_PARTS = ("release", "shared")
CLOUD_ROW = re.compile(r"^\|\s*([\w-]+)\s*\|\s*(\d+)\s*\|", re.MULTILINE)
LONGEST = 2 * 3600
LONGEST_SHARED = 12 * 3600
SILENCE = 5 * 60
LOOK_EVERY = 3
STILL_BUSY = 3


def clouds():
    rows = CLOUD_ROW.findall(LISTED.read_text(encoding="utf-8")) if LISTED.is_file() else []
    return {name: int(devices) for name, devices in rows}


def devices_wanted(named):
    listed = clouds()
    if not listed:
        sys.exit(f"No device clouds: {LISTED} needs a table row for each, | name | devices at once | ...")
    unknown = [name for name in named if name not in listed]
    if unknown:
        sys.exit(f"Not listed in {LISTED}: {', '.join(unknown)}. Listed: {', '.join(listed)}.")
    return named or list(listed)


def part_of_project(part):
    card = subprocess.run([FIND_CARD], capture_output=True, text=True).stdout.strip()
    if not card or card.startswith("no card"):
        sys.exit(f"`{part}` belongs to a project: run it from the folder of one that has a card.")
    return f"{Path(card).parent.name}:{part}"


def is_project_part(place):
    return ":" in place


@contextmanager
def line():
    STORE.parent.mkdir(parents=True, exist_ok=True)
    with STORE.with_suffix(".lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        state = json.loads(STORE.read_text(encoding="utf-8")) if STORE.is_file() else {"last": 0, "tickets": []}
        state["tickets"] = [ticket for ticket in state["tickets"] if valid(ticket, time.time())]
        yield state
        fresh = STORE.with_suffix(".new")
        fresh.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
        fresh.replace(STORE)


def running(pid):
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def valid(ticket, now):
    if ticket["pid"] and not running(ticket["pid"]):
        return False
    return now - ticket["seen"] < (longest(ticket["cloud"]) if ticket["cloud"] else SILENCE)


def longest(place):
    return LONGEST_SHARED if place.endswith(":shared") else LONGEST


def turns(tickets):
    left = Counter(clouds())
    left.update({place for ticket in tickets for place in ticket["wants"] if is_project_part(place)})
    for ticket in tickets:
        if ticket["cloud"]:
            left[ticket["cloud"]] -= 1
    given = {}
    for ticket in tickets:
        cloud = next((name for name in ticket["wants"] if left[name] > 0), None)
        if not ticket["cloud"] and cloud:
            left[cloud] -= 1
            given[ticket["id"]] = cloud
    return given


def session(pid):
    about = SESSIONS / f"{pid}.json"
    return json.loads(about.read_text(encoding="utf-8")) if about.is_file() else {}


def describe(ticket, now):
    about = session(ticket["pid"])
    minutes = int(now - ticket["since"]) // 60
    does = f"holds {ticket['cloud']}" if ticket["cloud"] else f"waits for {' or '.join(ticket['wants'])}"
    who = f"session «{about.get('name', 'unnamed')}» ({about.get('status', 'state unknown')})"
    return f"{ticket['id']}: {does} for {minutes} min, {who}, {ticket['for']}"


def show(tickets, now):
    if not tickets:
        return "Everything is free, nobody waits."
    return "\n".join(describe(ticket, now) for ticket in tickets)


def find(state, number):
    return next((ticket for ticket in state["tickets"] if ticket["id"] == number), None)


def my_session():
    return int(os.environ.get("CLAUDE_PID", 0))


def holder(place):
    """Who holds it: whether it is this session, and the ticket in words; None when it is free."""
    with line() as state:
        ticket = next((ticket for ticket in state["tickets"] if ticket["cloud"] == place), None)
    return ticket and (ticket["pid"] == my_session(), describe(ticket, time.time()))


def enter(named, purpose):
    now = time.time()
    wants = [part_of_project(named[0])] if named and named[0] in PROJECT_PARTS else devices_wanted(named)
    with line() as state:
        state["last"] += 1
        ticket = {"id": state["last"], "wants": wants, "for": purpose, "cloud": None, "pid": my_session(), "since": now, "seen": now}
        state["tickets"].append(ticket)
        return ticket["id"]


def step(number):
    now = time.time()
    with line() as state:
        ticket = find(state, number)
        if ticket and not ticket["cloud"]:
            ticket["seen"] = now
            ticket["cloud"] = turns(state["tickets"]).get(number)
            ticket["since"] = now if ticket["cloud"] else ticket["since"]
        others = [other for other in state["tickets"] if ticket and other is not ticket and set(other["wants"]) & set(ticket["wants"])]
        return ticket, show(others, now)


def wait(number, minutes):
    until = time.time() + minutes * 60
    told = False
    while True:
        ticket, others = step(number)
        if not ticket:
            sys.exit(f"No ticket {number}: it was given back or has run out. Take a new one.")
        if ticket["cloud"]:
            print(f"Yours: {ticket['cloud']}, ticket {number}. After the last step: devices.py free {number}")
            return 0
        if not told:
            print(f"In the line, ticket {number}. The others:\n{others}", flush=True)
            told = True
        if time.time() >= until:
            print(f"Still busy. Ticket {number} keeps its place for {SILENCE // 60} min: devices.py wait {number}")
            return STILL_BUSY
        time.sleep(min(LOOK_EVERY, max(0, until - time.time())))


def free(number):
    with line() as state:
        ticket = find(state, number)
        state["tickets"] = [other for other in state["tickets"] if other is not ticket]
        others = show(state["tickets"], time.time())
    print(f"Ticket {number} is given back." if ticket else f"No ticket {number}: nothing to give back.")
    print(others)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command")
    take = commands.add_parser("take")
    take.add_argument("wanted", nargs="*")
    take.add_argument("--for", dest="purpose", required=True)
    again = commands.add_parser("wait")
    back = commands.add_parser("free")
    for command in (again, back):
        command.add_argument("ticket", type=int)
    for command in (take, again):
        command.add_argument("--minutes", type=float, default=9)
    given = parser.parse_args()
    if given.command == "take":
        return wait(enter(given.wanted, given.purpose), given.minutes)
    if given.command == "wait":
        return wait(given.ticket, given.minutes)
    if given.command == "free":
        return free(given.ticket)
    print("Clouds: " + ", ".join(f"{name} ({devices} at once)" for name, devices in clouds().items()))
    with line() as state:
        print(show(state["tickets"], time.time()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
