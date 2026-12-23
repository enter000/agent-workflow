#!/usr/bin/env python3
"""Check of audit.py: python3 test_audit.py."""
import datetime
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

import audit


def at(minute):
    return datetime.datetime(2026, 1, 1, 12, minute, tzinfo=datetime.timezone.utc)


def mr(**changes):
    return {"iid": 7, "branch": "feature/Shop-7_cart", "keys": ["Shop-7"], "commits": [("a" * 40, at(10))],
            "created": at(10), "merged": at(40), "lines": 200, "sides": {"frontend": 0, "backend": 200},
            "head": "a" * 40, "base": "b" * 40, "files": [], **changes}


def review(**changes):
    return {"brief": "Review feature/Shop-7_cart", "report": "No findings", "checklists": {"backend"},
            "start": at(20), "end": at(30), **changes}


def level(merge_request, *reviews):
    return audit.judge_review(merge_request, list(reviews), "develop")[0]


class Review(unittest.TestCase):
    def test_reviewed_by_the_checklist_passes(self):
        self.assertEqual(level(mr(), review()), audit.OK)

    def test_no_review_fails_only_above_the_small_change_limit(self):
        self.assertEqual(level(mr(lines=60)), audit.NOTE)
        self.assertEqual(level(mr(lines=61)), audit.BAD)

    def test_review_finished_after_the_merge_fails(self):
        self.assertEqual(level(mr(), review(end=at(41))), audit.BAD)

    def test_review_without_the_checklist_is_flagged(self):
        self.assertEqual(level(mr(), review(checklists=set())), audit.WARN)

    def test_side_nobody_reviewed_is_flagged(self):
        self.assertEqual(level(mr(sides={"frontend": 61, "backend": 200}), review()), audit.WARN)

    def test_review_of_an_earlier_task_that_only_names_this_one_does_not_count(self):
        earlier = review(brief="Review feature/Shop-3_menu; Shop-7 comes next", start=at(1), end=at(5))
        self.assertEqual(level(mr(), earlier), audit.BAD)

    def test_lines_added_after_the_reviewed_commit_are_counted(self):
        with tempfile.TemporaryDirectory() as folder:
            start = os.getcwd()
            os.chdir(folder)
            try:
                def commit(text):
                    Path("cart.php").write_text(text)
                    subprocess.run(["git", "add", "."], check=True)
                    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "x"], check=True)
                    return audit.git("rev-parse", "HEAD").stdout.strip()
                subprocess.run(["git", "init", "-q"], check=True)
                base = commit("start\n")
                subprocess.run(["git", "update-ref", "refs/remotes/origin/develop", base], check=True)
                seen = commit("start\nreviewed\n")
                head = commit("start\nreviewed\n" + "late\n" * 61)
                merged = mr(base=base, head=head, files=["cart.php"])
                self.assertEqual(audit.changed_since(merged, [review(report=f"Reviewed {seen}")], "develop"), 61)
            finally:
                os.chdir(start)


class Task(unittest.TestCase):
    def state(self, **changes):
        task = {"key": "Shop-7", "column": "To test", "estimate": 30,
                "comments": [{"at": "2026-01-01T12:50:00Z", "text": "done"}], **changes}
        return audit.judge_task(mr(), {"Shop-7": task})[0]

    def test_commented_and_moved_task_passes(self):
        self.assertEqual(self.state(), audit.OK)

    def test_task_without_a_comment_or_left_in_progress_is_flagged(self):
        self.assertEqual(self.state(comments=[{"at": "2026-01-01T11:00:00Z", "text": "please fix"}]), audit.WARN)
        self.assertEqual(self.state(column="In progress"), audit.WARN)


if __name__ == "__main__":
    unittest.main()
