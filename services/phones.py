#!/usr/bin/env python3
"""One line for the real phones that all sessions of this computer share.

phones.py                                          who holds a phone, who waits
phones.py take embody browserstack --for '<task>'  a ticket for the first free of the named ones, else a place in the line
phones.py wait <ticket>                            waits on with the same ticket after `take` or `wait` ran out of time
phones.py free <ticket>                            gives the phone back or leaves the line
`take` and `wait` return as soon as the phone is yours, or after --minutes (9) with code 3.
A ticket ends with its session's process, LONGEST after the phone was given, or SILENCE after its last wait.
Test: python3 test_phones.py.
"""
import argparse
import fcntl
import json
import os
import sys
import time
from contextlib import contextmanager
from pathlib import Path

STORE = Path(os.environ.get("PHONES_STORE", Path.home() / ".workflow" / "phones.json"))
SESSIONS = Path(os.environ.get("PHONES_SESSIONS", Path.home() / ".claude" / "sessions"))
PLACES = {"embody": 2, "browserstack": 1}
LONGEST = 2 * 3600
SILENCE = 5 * 60
LOOK_EVERY = 3
STILL_BUSY = 3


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
    return now - ticket["seen"] < (LONGEST if ticket["phone"] else SILENCE)


def turns(tickets):
    left = dict(PLACES)
    for ticket in tickets:
        if ticket["phone"]:
            left[ticket["phone"]] -= 1
    given = {}
    for ticket in tickets:
        phone = next((name for name in ticket["wants"] if left[name] > 0), None)
        if not ticket["phone"] and phone:
            left[phone] -= 1
            given[ticket["id"]] = phone
    return given


def session(pid):
    about = SESSIONS / f"{pid}.json"
    return json.loads(about.read_text(encoding="utf-8")) if about.is_file() else {}


def describe(ticket, now):
    about = session(ticket["pid"])
    minutes = int(now - ticket["since"]) // 60
    does = f"holds {ticket['phone']}" if ticket["phone"] else f"waits for {' or '.join(ticket['wants'])}"
    who = f"session «{about.get('name', 'unnamed')}» ({about.get('status', 'state unknown')})"
    return f"{ticket['id']}: {does} for {minutes} min, {who}, {ticket['for']}"


def show(tickets, now):
    if not tickets:
        return "Every phone is free, nobody waits."
    return "\n".join(describe(ticket, now) for ticket in tickets)


def find(state, number):
    return next((ticket for ticket in state["tickets"] if ticket["id"] == number), None)


def enter(wants, purpose):
    now = time.time()
    with line() as state:
        state["last"] += 1
        pid = int(os.environ.get("CLAUDE_PID", 0))
        ticket = {"id": state["last"], "wants": wants, "for": purpose, "phone": None, "pid": pid, "since": now, "seen": now}
        state["tickets"].append(ticket)
        return ticket["id"]


def step(number):
    now = time.time()
    with line() as state:
        ticket = find(state, number)
        if ticket and not ticket["phone"]:
            ticket["seen"] = now
            ticket["phone"] = turns(state["tickets"]).get(number)
            ticket["since"] = now if ticket["phone"] else ticket["since"]
        others = [other for other in state["tickets"] if other["id"] != number]
        return ticket, show(others, now)


def wait(number, minutes):
    until = time.time() + minutes * 60
    told = False
    while True:
        ticket, others = step(number)
        if not ticket:
            sys.exit(f"No ticket {number}: it was given back or has run out. Take a new one.")
        if ticket["phone"]:
            print(f"Yours: {ticket['phone']}, ticket {number}. After the last step: phones.py free {number}")
            return 0
        if not told:
            print(f"In the line, ticket {number}. The others:\n{others}", flush=True)
            told = True
        if time.time() >= until:
            print(f"Still busy. Ticket {number} keeps its place for {SILENCE // 60} min: phones.py wait {number}")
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
    take.add_argument("wants", nargs="+", choices=PLACES)
    take.add_argument("--for", dest="purpose", required=True)
    again = commands.add_parser("wait")
    back = commands.add_parser("free")
    for command in (again, back):
        command.add_argument("ticket", type=int)
    for command in (take, again):
        command.add_argument("--minutes", type=float, default=9)
    given = parser.parse_args()
    if given.command == "take":
        return wait(enter(given.wants, given.purpose), given.minutes)
    if given.command == "wait":
        return wait(given.ticket, given.minutes)
    if given.command == "free":
        return free(given.ticket)
    with line() as state:
        print(show(state["tickets"], time.time()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
