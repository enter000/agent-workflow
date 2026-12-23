#!/usr/bin/env python3
"""Check of series.py: python3 test_series.py."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

HOOK = Path(__file__).with_name("series.py")
RUNNING = [{"id": "b1", "status": "running"}]


class Series(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.state = self.home / "queue.md"
        self.state.write_text("items")

    def run_hook(self, *args, payload=None):
        env = {**os.environ, "HOME": str(self.home), "CLAUDE_CODE_SESSION_ID": "s1"}
        return subprocess.run(["python3", str(HOOK), *args], input=json.dumps(payload or {}), capture_output=True,
                              text=True, env=env)

    def stop(self, message, background=RUNNING, session="s1", **extra):
        out = self.run_hook(payload={"session_id": session, "last_assistant_message": message,
                                     "background_tasks": background, **extra}).stdout
        return json.loads(out)["decision"] if out.strip() else None

    def test_question_in_a_series_is_sent_back(self):
        self.run_hook("on", str(self.state))
        self.assertEqual(self.stop("Пачка на стенде.\n\nВыложить её на прод?"), "block")
        self.assertEqual(self.stop("Закрыть старый MR. Да? Если нет, заведу задачу.", stop_hook_active=True), "block")

    def test_waiting_for_background_work_passes(self):
        self.run_hook("on", str(self.state))
        self.assertIsNone(self.stop("Жду CI. Спросил в задаче «какой срок?», https://example.com/a?b=1"))

    def test_standing_still_is_sent_back(self):
        self.run_hook("on", str(self.state))
        self.assertEqual(self.stop("Задача закрыта.", background=[]), "block")

    def test_only_the_session_of_the_series_and_only_until_off(self):
        self.assertIsNone(self.stop("Брать задачу?"))
        self.run_hook("on", str(self.state))
        self.assertIsNone(self.stop("Брать задачу?", session="s2"))
        self.run_hook("off")
        self.assertIsNone(self.stop("Брать задачу?", background=[]))

    def test_on_needs_an_existing_state_file(self):
        self.assertNotEqual(self.run_hook("on", str(self.home / "none.md")).returncode, 0)


if __name__ == "__main__":
    unittest.main()
