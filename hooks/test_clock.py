#!/usr/bin/env python3
"""Check of clock.py: python3 test_clock.py."""
import json
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

HOOK = Path(__file__).with_name("clock.py")


class Clock(unittest.TestCase):
    def setUp(self):
        self.marks = Path(tempfile.mkdtemp())

    def text(self, event, **extra):
        out = subprocess.run(["python3", str(HOOK)], input=json.dumps({"session_id": "s", "hook_event_name": event, **extra}),
                             capture_output=True, text=True, env={**os.environ, "CLOCK_MARKS": str(self.marks)}).stdout
        return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out.strip() else None

    def age(self, name, minutes):
        then = time.time() - minutes * 60
        os.utime(self.marks / name, (then, then))

    def test_every_message_has_the_time_and_a_long_gap(self):
        self.assertIn(time.strftime("%d.%m.%Y"), self.text("UserPromptSubmit"))
        self.assertNotIn("since", self.text("UserPromptSubmit"))
        self.age("s-main", 190)
        self.assertIn("3 h 10 min since", self.text("UserPromptSubmit"))

    def test_a_long_turn_is_stamped_once_in_a_while(self):
        self.text("UserPromptSubmit")
        self.assertIsNone(self.text("PostToolUse"))
        self.age("s-main", 16)
        self.assertIn("16 min", self.text("PostToolUse"))
        self.assertIsNone(self.text("PostToolUse"))

    def test_a_subagent_has_its_own_clock(self):
        self.text("UserPromptSubmit")
        self.assertIsNotNone(self.text("PostToolUse", agent_id="a1"))
        self.assertIsNone(self.text("PostToolUse", agent_id="a1"))

    def test_old_marks_are_swept(self):
        self.text("PostToolUse", agent_id="old")
        self.age("s-old", 5 * 24 * 60)
        self.text("UserPromptSubmit")
        self.assertFalse((self.marks / "s-old").exists())


if __name__ == "__main__":
    unittest.main()
