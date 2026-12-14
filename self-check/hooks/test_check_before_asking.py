#!/usr/bin/env python3
"""Check of check-before-asking.py: python3 test_check_before_asking.py."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

HOOK = Path(__file__).with_name("check-before-asking.py")
LOG = Path(tempfile.mkdtemp()) / "log.jsonl"


def run(message, active=False, field="decision", claude_flags=None):
    """claude_flags runs the hook under a process named claude with these flags, as Claude Code runs it."""
    payload = {"hook_event_name": "Stop", "stop_hook_active": active, "last_assistant_message": message,
               "session_id": "s1", "cwd": "/w/project"}
    env = {**os.environ, "CHECK_BEFORE_ASKING_LOG": str(LOG)}
    command = ["python3", str(HOOK)]
    if claude_flags is not None:
        fake_claude = Path(tempfile.mkdtemp()) / "claude"
        fake_claude.symlink_to("/bin/bash")
        command = [str(fake_claude), "-c", f'python3 "{HOOK}"; :', *claude_flags]
    out = subprocess.run(command, input=json.dumps(payload), capture_output=True, text=True,
                         check=True, env=env).stdout
    return json.loads(out)[field] if out.strip() else None


def log_records():
    return [json.loads(line) for line in LOG.read_text().splitlines()] if LOG.exists() else []


class CheckBeforeAsking(unittest.TestCase):
    def setUp(self):
        LOG.unlink(missing_ok=True)

    def test_not_checked_blocks(self):
        self.assertEqual(run("Сверка готова. Safari не проверял: нет симулятора."), "block")

    def test_question_round_blocks(self):
        self.assertEqual(run("Вопросы:\n1. Отступ 40 или 44?\n2. Шрифт 16?"), "block")

    def test_english_not_verified_blocks(self):
        self.assertEqual(run("Done. Mobile layout not verified."), "block")

    def test_continuation_passes(self):
        self.assertIsNone(run("Safari не проверял.", active=True))

    def test_plain_reply_passes(self):
        self.assertIsNone(run("MR !134 открыт, коммент в задаче, колонка To test."))

    def test_question_inside_code_passes(self):
        self.assertIsNone(run("Готово:\n```\n1. what? \n```"))

    def test_quoted_label_passes(self):
        self.assertIsNone(run("Неснятое состояние идёт в «не проверено», а не в \"matches\"."))

    def test_missing_message_passes(self):
        self.assertIsNone(run(None))

    def test_question_mark_inside_link_passes(self):
        self.assertIsNone(run("- Кнопка: https://www.figma.com/design/abc/x?node-id=1-2\n"
                              "- Задача: [SHOP-4](https://tracker.example.com/projects/SHOP/tasks/SHOP-4?tab=comments)"))

    def test_question_mark_inside_quote_passes(self):
        self.assertIsNone(run("- `workflow:evidence`: «Дошла ли наша часть до их сборки?»"))

    def test_question_with_quote_blocks(self):
        self.assertEqual(run("1. Оставить подпись «Как дела?» как есть?"), "block")

    def test_print_mode_passes(self):
        self.assertIsNone(run("1. Влить MR !142 в develop?", claude_flags=["-p"]))

    def test_interactive_session_blocks(self):
        self.assertEqual(run("1. Влить MR !142 в develop?", claude_flags=[]), "block")

    def test_question_after_link_blocks(self):
        self.assertEqual(run("1. Отступ как в https://www.figma.com/design/abc/x?node-id=1-2 — 40 или 44?"), "block")
        self.assertEqual(run("1. Берём макет https://www.figma.com/design/abc/x?"), "block")

    def test_reason_keeps_irreversible_step(self):
        self.assertIn("cannot be taken back", run("1. Влить MR !142 в develop?", field="reason"))

    def test_reason_quotes_what_it_caught(self):
        reason = run("Сделал вёрстку. Safari не проверял.\n\n1. Влить MR !142 в develop?", field="reason")
        self.assertIn("Safari не проверял", reason)
        self.assertIn("1. Влить MR !142 в develop?", reason)

    def test_passive_not_checked_blocks(self):
        self.assertEqual(run("Целиком на бэкенд-задаче схема не проверялась."), "block")

    def test_nothing_touched_passes(self):
        self.assertIsNone(run("В Tower Survivors я ничего не открывал и не менял."))

    def test_other_people_not_opening_passes(self):
        self.assertIsNone(run("Эти 20 не дошли до конца: не открыли письмо или закрыли вкладку."))

    def test_firing_and_reply_after_are_logged(self):
        run("Safari не проверял.")
        run("Проверил в симуляторе, пункт снимаю.", active=True)
        fired, after = log_records()
        self.assertEqual((fired["event"], fired["session"], fired["cwd"]), ("fired", "s1", "/w/project"))
        self.assertIn("Safari не проверял", fired["triggers"][0])
        self.assertEqual((after["event"], after["text"]), ("after", "Проверил в симуляторе, пункт снимаю."))

    def test_plain_reply_is_not_logged(self):
        run("MR !134 открыт.")
        self.assertEqual(log_records(), [])

    def test_week_without_review_nudges_once_a_day(self):
        LOG.write_text(json.dumps({"time": "2026-11-01T10:00:00+04:00", "event": "fired"}) + "\n")
        self.assertIn("разбери самопроверки", run("Safari не проверял.", field="reason"))
        self.assertNotIn("разбери самопроверки", run("Safari не проверял.", field="reason"))

    def test_recent_review_does_not_nudge(self):
        LOG.write_text(json.dumps({"time": "2026-11-01T10:00:00+04:00", "event": "fired"}) + "\n"
                       + json.dumps({"time": "2099-01-01T10:00:00+04:00", "event": "review"}) + "\n")
        self.assertNotIn("разбери самопроверки", run("Safari не проверял.", field="reason"))


if __name__ == "__main__":
    unittest.main()
