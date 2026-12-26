#!/usr/bin/env python3
"""Check of devices.py: python3 test_devices.py."""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("devices.py")
AT_ONCE = ("--minutes", "0")


class Devices(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.store = Path(folder.name) / "line.json"
        self.sessions = Path(folder.name) / "sessions"
        self.sessions.mkdir()
        self.listed = Path(folder.name) / "devices.md"
        self.listed.write_text("| Cloud | Devices at once | Takes |\n|---|---|---|\n| quick | 2 | all |\n| single | 1 | the rest |\n")

    def environment(self, pid):
        return {
            **os.environ, "DEVICES_STORE": str(self.store), "DEVICES_SESSIONS": str(self.sessions),
            "DEVICES_LIST": str(self.listed), "CLAUDE_PID": str(pid), "WORKFLOW_HOME": str(self.sessions.parent),
        }

    def devices(self, *words, pid=os.getpid(), cwd=None):
        return subprocess.run([sys.executable, SCRIPT, *words], env=self.environment(pid), capture_output=True, text=True, cwd=cwd)

    def project(self, name):
        folder = self.sessions.parent / f"code-{name}"
        card = self.sessions.parent / "projects" / name / "card.md"
        card.parent.mkdir(parents=True)
        card.write_text(f"**Remote:** `team/{name}`\n")
        subprocess.run(["git", "init", "-q", folder], check=True)
        subprocess.run(["git", "-C", folder, "remote", "add", "origin", f"git@example.com:team/{name}.git"], check=True)
        return folder

    def take_part(self, part, folder):
        return self.devices("take", part, "--for", "a release", *AT_ONCE, cwd=folder)

    def take(self, *wants, pid=os.getpid()):
        return self.devices("take", *wants, "--for", "a check", *AT_ONCE, pid=pid)

    def age(self, number, seconds):
        state = json.loads(self.store.read_text())
        next(ticket for ticket in state["tickets"] if ticket["id"] == number)["seen"] -= seconds
        self.store.write_text(json.dumps(state))

    def test_the_second_one_waits_and_sees_which_session_holds_the_device(self):
        (self.sessions / f"{os.getpid()}.json").write_text(json.dumps({"name": "Catalogue", "status": "idle"}))
        self.assertIn("Yours: single, ticket 1", self.take("single").stdout)
        second = self.take("single")
        self.assertEqual(second.returncode, 3)
        self.assertIn("1: holds single for 0 min, session «Catalogue» (idle), a check", second.stdout)

    def test_giving_back_shows_who_is_left(self):
        self.take("single")
        self.take("single")
        self.assertIn("2: waits for single", self.devices("free", "1").stdout)
        self.assertIn("Everything is free, nobody waits.", self.devices("free", "2").stdout)

    def test_the_first_free_of_the_named_ones_is_given(self):
        given = [self.take("single", "quick").stdout.split(",")[0] for _ in range(3)]
        self.assertEqual(given, ["Yours: single", "Yours: quick", "Yours: quick"])

    def test_no_cloud_named_means_any_in_the_order_of_the_list(self):
        given = [self.take().stdout.split(",")[0] for _ in range(3)]
        self.assertEqual(given, ["Yours: quick", "Yours: quick", "Yours: single"])

    def test_an_unknown_cloud_is_refused_with_the_listed_ones(self):
        self.assertIn("other. Listed: quick, single.", self.take("other").stderr)

    def test_no_list_says_what_to_write(self):
        self.listed.unlink()
        self.assertIn("needs a table row for each", self.take().stderr)

    def test_a_freed_device_goes_to_the_one_who_waited_first(self):
        for _ in range(3):
            self.take("single")
        self.devices("free", "1")
        self.assertEqual(self.devices("wait", "3", *AT_ONCE).returncode, 3)
        self.assertIn("Yours: single, ticket 2", self.devices("wait", "2", *AT_ONCE).stdout)

    def test_a_waiting_one_does_not_hold_back_a_check_for_another_device(self):
        self.take("single")
        self.take("single")
        self.assertIn("Yours: quick", self.take("quick").stdout)

    def test_a_running_wait_ends_when_the_device_is_given_back(self):
        self.take("single")
        waiting = subprocess.Popen(
            [sys.executable, SCRIPT, "take", "single", "--for", "a check", "--minutes", "1"],
            env=self.environment(os.getpid()), stdout=subprocess.PIPE, text=True,
        )
        time.sleep(1)
        self.devices("free", "1")
        self.assertIn("Yours: single, ticket 2", waiting.communicate(timeout=20)[0])

    def test_a_ticket_ends_with_its_session(self):
        gone = subprocess.Popen([sys.executable, "-c", ""])
        gone.wait()
        self.take("single", pid=gone.pid)
        self.assertIn("Yours: single", self.take("single").stdout)

    def test_a_device_is_held_two_hours_at_most(self):
        self.take("single")
        self.age(1, 2 * 3600 - 60)
        self.assertEqual(self.take("single").returncode, 3)
        self.age(1, 120)
        self.assertIn("Yours: single", self.devices("wait", "2", *AT_ONCE).stdout)

    def test_a_place_in_the_line_nobody_waits_on_is_lost(self):
        self.take("single")
        self.take("single")
        self.age(2, 6 * 60)
        self.devices("free", "1")
        self.assertIn("Yours: single, ticket 3", self.take("single").stdout)
        self.assertIn("No ticket 2", self.devices("wait", "2", *AT_ONCE).stderr)

    def test_a_project_is_released_by_one_at_a_time_and_the_others_do_not_wait_for_it(self):
        shop, blog = self.project("shop"), self.project("blog")
        self.assertIn("Yours: shop:release, ticket 1", self.take_part("release", shop).stdout)
        second = self.take_part("release", shop)
        self.assertEqual(second.returncode, 3)
        self.assertIn("1: holds shop:release", second.stdout)
        self.assertIn("Yours: blog:release", self.take_part("release", blog).stdout)
        self.assertIn("Yours: shop:shared", self.take_part("shared", shop).stdout)
        self.devices("free", "1")
        self.assertIn("Yours: shop:release", self.devices("wait", "2", *AT_ONCE).stdout)

    def test_the_line_of_a_project_needs_its_card_and_no_list_of_devices(self):
        self.listed.unlink()
        self.assertIn("Yours: shop:release", self.take_part("release", self.project("shop")).stdout)
        self.assertIn("belongs to a project", self.take_part("release", self.sessions).stderr)

    def test_shared_parts_are_held_longer_than_a_release(self):
        shop = self.project("shop")
        for part in ("shared", "release"):
            self.take_part(part, shop)
        for number in (1, 2):
            self.age(number, 3 * 3600)
        self.assertEqual(self.take_part("shared", shop).returncode, 3)
        self.assertEqual(self.take_part("release", shop).returncode, 0)

    def test_a_waiting_one_is_shown_only_the_line_it_stands_in(self):
        self.take("quick")
        self.take("single")
        self.assertNotIn("quick", self.take("single").stdout)

    def test_twenty_at_once_get_one_device(self):
        words = [sys.executable, SCRIPT, "take", "single", "--for", "a check", *AT_ONCE]
        crowd = [subprocess.Popen(words, env=self.environment(os.getpid()), stdout=subprocess.PIPE, text=True) for _ in range(20)]
        self.assertEqual(sum("Yours" in one.communicate()[0] for one in crowd), 1)


if __name__ == "__main__":
    unittest.main()
