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

    def refused(self, tool, file=None, **extra):
        out = self.run_hook(payload={"session_id": "s1", "hook_event_name": "PreToolUse", "tool_name": tool,
                                     "tool_input": {"file_path": file} if file else {}, **extra}).stdout
        return bool(out.strip()) and json.loads(out)["hookSpecificOutput"]["permissionDecision"] == "deny"

    def test_hub_leaves_project_files_and_the_browser_to_its_subagents(self):
        self.run_hook("on", str(self.state), "--hub")
        self.assertTrue(self.refused("Edit", "/Users/x/project/a.ts"))
        self.assertTrue(self.refused("mcp__claude-in-chrome__navigate"))
        self.assertFalse(self.refused("Edit", "/Users/x/project/a.ts", agent_id="a1"))
        self.assertFalse(self.refused("Edit", str(self.home / ".workflow" / "tasks" / "queue.md")))
        self.assertEqual(self.stop("Выложить её на прод?"), "block")

    def test_one_task_is_done_by_the_session_itself(self):
        self.run_hook("on", str(self.state))
        self.assertFalse(self.refused("Edit", "/Users/x/project/a.ts"))

    def test_a_session_changes_its_role_with_the_last_call(self):
        self.run_hook("on", str(self.state))
        self.run_hook("on", str(self.state), "--hub")
        self.assertTrue(self.refused("Edit", "/Users/x/project/a.ts"))
        self.run_hook("on", str(self.state))
        self.assertFalse(self.refused("Edit", "/Users/x/project/a.ts"))

    def test_stop_lets_running_items_finish_and_starts_nothing_new(self):
        self.run_hook("on", str(self.state), "--hub")
        self.assertFalse(self.refused("Agent"))
        self.run_hook("stop")
        self.assertTrue(self.refused("Agent"))
        self.assertFalse(self.refused("SendMessage"))
        self.assertFalse(self.refused("Agent", agent_id="a1"))
        self.assertTrue(self.refused("Edit", "/Users/x/project/a.ts"))
        self.assertIsNone(self.stop("Доделываю две задачи. Выложить готовые на прод?"))
        self.assertEqual(self.stop("Обе задачи закрыты.", background=[]), "block")
        self.run_hook("on", str(self.state), "--hub")
        self.assertFalse(self.refused("Agent"))

    def test_on_needs_an_existing_state_file(self):
        self.assertNotEqual(self.run_hook("on", str(self.home / "none.md")).returncode, 0)


if __name__ == "__main__":
    unittest.main()
