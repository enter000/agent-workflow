#!/usr/bin/env python3
"""Check of merge_gate.py: python3 test_merge_gate.py."""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import merge_gate

GATE = Path(merge_gate.__file__).resolve()


def mr(**changes):
    return {"iid": 7, "keys": ["Shop-7"], "anyway": None, **changes}


class Merges(unittest.TestCase):
    def test_sees_a_merge_in_every_form_the_agent_uses(self):
        for command in ("mr merge 7 --squash --yes --squash-message x --message y", "mr merge --message 12 7", "mr accept !7",
                        "api -X PUT projects/:id/merge_requests/7/merge -f squash=true",
                        "api --hostname git.example.com -X PUT projects/:id/merge_requests/7/merge?squash=true"):
            self.assertEqual(merge_gate.merge_asked(command.split())["mr"], "7", command)
        self.assertEqual(merge_gate.merge_asked("mr merge 7 -R acme/shop".split())["project"], "acme/shop")
        self.assertEqual(merge_gate.merge_asked(["mr", "merge", "--yes"])["mr"], "")

    def test_leaves_every_other_call_alone(self):
        for command in ("mr view 7", "mr merge --help", "mr list --search merge", "api projects/:id/merge_requests/7",
                        "api projects/:id/merge_requests/7/merge_ref", "ci status", ""):
            self.assertIsNone(merge_gate.merge_asked(command.split()), command)

    def test_a_merge_needs_a_review_and_a_task_file_only_when_there_is_a_task(self):
        checks = {"review": ("bad", "none"), "file": ("warn", "none"), "ci": ("warn", "running")}
        self.assertEqual(len(list(merge_gate.merge_gaps([(mr(), checks)]))), 2)
        self.assertEqual(len(list(merge_gate.merge_gaps([(mr(keys=[]), checks)]))), 1)

    def test_a_release_needs_every_column_except_for_what_was_let_through(self):
        checks = {"review": ("ok", ""), "reference": ("warn", "not compared"), "task": ("warn", "no comment"), "stand": ("bad", "not there")}
        self.assertEqual(len(list(merge_gate.release_gaps([(mr(), checks)]))), 2)
        self.assertEqual(list(merge_gate.release_gaps([(mr(anyway="the user said so"), checks)])), [])

    def test_a_release_needs_its_turn_and_holds_back_the_others(self):
        mine, theirs = (True, "3: holds shop:release"), (False, "3: holds shop:release")
        said = lambda target, holder: " ".join(merge_gate.turn_gaps(target, holder))
        self.assertIn("take release", said("master", None))
        for target in ("master", "develop"):
            self.assertEqual(said(target, mine), "")
            self.assertIn("another session is releasing", said(target, theirs))
        for target, holder in (("develop", None), ("feature/shop-7", theirs)):
            self.assertEqual(said(target, holder), "")

    def test_hands_the_call_to_the_real_glab_and_outside_an_agent_a_merge_too(self):
        with tempfile.TemporaryDirectory() as folder:
            for name, target in (("first", GATE), ("second", None)):
                Path(folder, name).mkdir()
                if target:
                    Path(folder, name, "glab").symlink_to(target)
            real = Path(folder, "second", "glab")
            real.write_text('#!/bin/sh\necho "real $*"\n')
            real.chmod(0o755)
            env = {key: value for key, value in os.environ.items() if key != "CLAUDECODE"}
            env["PATH"] = f"{folder}/first:{folder}/second:{env['PATH']}"
            for command, agent in (("mr view 7", {"CLAUDECODE": "1"}), ("mr merge 7", {})):
                out = subprocess.run(["glab", *command.split()], env={**env, **agent}, capture_output=True, text=True)
                self.assertEqual(out.stdout, f"real {command}\n", out.stderr)


if __name__ == "__main__":
    unittest.main()
