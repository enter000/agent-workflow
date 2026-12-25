#!/usr/bin/env python3
"""Check of phones.py: python3 test_phones.py."""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("phones.py")
AT_ONCE = ("--minutes", "0")


class Phones(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = Path(folder.name) / "phones.json"
        self.sessions = Path(folder.name) / "sessions"
        self.sessions.mkdir()

    def environment(self, pid):
        return {**os.environ, "PHONES_STORE": str(self.store), "PHONES_SESSIONS": str(self.sessions), "CLAUDE_PID": str(pid)}

    def phones(self, *words, pid=os.getpid()):
        return subprocess.run([sys.executable, SCRIPT, *words], env=self.environment(pid), capture_output=True, text=True)

    def take(self, *wants, pid=os.getpid()):
        return self.phones("take", *wants, "--for", "a check", *AT_ONCE, pid=pid)

    def age(self, number, seconds):
        state = json.loads(self.store.read_text())
        next(ticket for ticket in state["tickets"] if ticket["id"] == number)["seen"] -= seconds
        self.store.write_text(json.dumps(state))

    def test_the_second_one_waits_and_sees_which_session_holds_the_phone(self):
        (self.sessions / f"{os.getpid()}.json").write_text(json.dumps({"name": "Catalogue", "status": "idle"}))
        self.assertIn("Yours: browserstack, ticket 1", self.take("browserstack").stdout)
        second = self.take("browserstack")
        self.assertEqual(second.returncode, 3)
        self.assertIn("1: holds browserstack for 0 min, session «Catalogue» (idle), a check", second.stdout)

    def test_giving_back_shows_who_is_left(self):
        self.take("browserstack")
        self.take("browserstack")
        self.assertIn("2: waits for browserstack", self.phones("free", "1").stdout)
        self.assertIn("Every phone is free, nobody waits.", self.phones("free", "2").stdout)

    def test_the_first_free_of_the_named_ones_is_given(self):
        given = [self.take("embody", "browserstack").stdout.split(",")[0] for _ in range(3)]
        self.assertEqual(given, ["Yours: embody", "Yours: embody", "Yours: browserstack"])

    def test_a_freed_phone_goes_to_the_one_who_waited_first(self):
        for _ in range(3):
            self.take("browserstack")
        self.phones("free", "1")
        self.assertEqual(self.phones("wait", "3", *AT_ONCE).returncode, 3)
        self.assertIn("Yours: browserstack, ticket 2", self.phones("wait", "2", *AT_ONCE).stdout)

    def test_a_waiting_one_does_not_hold_back_a_check_for_another_phone(self):
        self.take("browserstack")
        self.take("browserstack")
        self.assertIn("Yours: embody", self.take("embody").stdout)

    def test_a_running_wait_ends_when_the_phone_is_given_back(self):
        self.take("browserstack")
        waiting = subprocess.Popen(
            [sys.executable, SCRIPT, "take", "browserstack", "--for", "a check", "--minutes", "1"],
            env=self.environment(os.getpid()), stdout=subprocess.PIPE, text=True,
        )
        time.sleep(1)
        self.phones("free", "1")
        self.assertIn("Yours: browserstack, ticket 2", waiting.communicate(timeout=20)[0])

    def test_a_ticket_ends_with_its_session(self):
        gone = subprocess.Popen([sys.executable, "-c", ""])
        gone.wait()
        self.take("browserstack", pid=gone.pid)
        self.assertIn("Yours: browserstack", self.take("browserstack").stdout)

    def test_a_phone_is_held_two_hours_at_most(self):
        self.take("browserstack")
        self.age(1, 2 * 3600 - 60)
        self.assertEqual(self.take("browserstack").returncode, 3)
        self.age(1, 120)
        self.assertIn("Yours: browserstack", self.phones("wait", "2", *AT_ONCE).stdout)

    def test_a_place_in_the_line_nobody_waits_on_is_lost(self):
        self.take("browserstack")
        self.take("browserstack")
        self.age(2, 6 * 60)
        self.phones("free", "1")
        self.assertIn("Yours: browserstack, ticket 3", self.take("browserstack").stdout)
        self.assertIn("No ticket 2", self.phones("wait", "2", *AT_ONCE).stderr)

    def test_twenty_at_once_get_one_phone(self):
        words = [sys.executable, SCRIPT, "take", "browserstack", "--for", "a check", *AT_ONCE]
        crowd = [subprocess.Popen(words, env=self.environment(os.getpid()), stdout=subprocess.PIPE, text=True) for _ in range(20)]
        self.assertEqual(sum("Yours" in one.communicate()[0] for one in crowd), 1)


if __name__ == "__main__":
    unittest.main()
