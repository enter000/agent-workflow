#!/usr/bin/env python3
"""Check of review_check_before_asking.py: python3 test_review_check_before_asking.py."""
import importlib.util
import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

spec = importlib.util.spec_from_file_location("review", Path(__file__).with_name("review_check_before_asking.py"))
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)


def assistant(text, time):
    return {"type": "assistant", "timestamp": time, "message": {"content": [{"type": "text", "text": text}]}}


def user(content, time, **flags):
    return {"type": "user", "timestamp": time, "message": {"content": content}, **flags}


class UserTurns(unittest.TestCase):
    def test_keeps_only_own_messages_after_since(self):
        root = Path(tempfile.mkdtemp())
        (root / "-w-project").mkdir()
        records = [
            assistant("Старый ответ", "2026-12-01T10:00:00Z"),
            user("старое сообщение", "2026-12-01T10:01:00Z"),
            assistant("Сделал вёрстку в треде", "2026-12-09T10:00:00Z"),
            user("This session is being continued", "2026-12-09T10:01:00Z", isCompactSummary=True),
            user("Caveat", "2026-12-09T10:02:00Z", isMeta=True),
            user([{"type": "tool_result", "content": "ok"}], "2026-12-09T10:03:00Z", toolUseResult={}),
            user("<bash-input>ls</bash-input>", "2026-12-09T10:04:00Z"),
            user([{"type": "text", "text": "В моём сообщении, алло"}], "2026-12-09T10:05:00Z"),
        ]
        (root / "-w-project" / "s.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in records))
        turns = review.user_turns(root, datetime.fromisoformat("2026-12-05T00:00:00+04:00"))
        self.assertEqual([(t["text"], t["reply"], t["project"]) for t in turns],
                         [("В моём сообщении, алло", "Сделал вёрстку в треде", "-w-project")])


if __name__ == "__main__":
    unittest.main()
