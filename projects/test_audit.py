#!/usr/bin/env python3
"""Check of audit.py: python3 test_audit.py."""
import datetime
import json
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
            "head": "a" * 40, "commit": "c" * 40, "base": "b" * 40, "files": [], "anyway": None, **changes}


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

    def test_review_after_the_merge_closes_the_gap_only_by_the_checklist_and_stays_visible(self):
        late = review(start=at(50), end=at(55))
        self.assertEqual(level(mr(), review(start=at(50), end=at(55), checklists=set())), audit.BAD)
        self.assertEqual(level(mr(), late), audit.NOTE)
        self.assertIn("до слияния: не было", audit.judge_review(mr(), [late], "develop")[1])

    def test_later_review_that_does_not_name_the_branch_does_not_close_the_gap(self):
        for brief in ("Release with Shop-7", "Review feature/Shop-9_menu, base cccccccc"):
            self.assertEqual(level(mr(), review(brief=brief, start=at(50), end=at(55))), audit.BAD)

    def test_review_without_the_checklist_is_flagged(self):
        self.assertEqual(level(mr(), review(checklists=set())), audit.WARN)

    def test_side_nobody_reviewed_is_flagged(self):
        self.assertEqual(level(mr(sides={"frontend": 61, "backend": 200}), review()), audit.WARN)

    def test_review_of_an_earlier_task_that_only_names_this_one_does_not_count(self):
        earlier = review(brief="Review feature/Shop-3_menu; Shop-7 comes next", start=at(1), end=at(5))
        self.assertEqual(level(mr(), earlier), audit.BAD)


class Repository(unittest.TestCase):
    """A git repository in a folder of its own; `develop` on the server stands on its first commit."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(folder.name)
        subprocess.run(["git", "init", "-q"], check=True)
        self.base = self.commit("start\n")
        self.develop_stands_on(self.base)

    def commit(self, text):
        Path("cart.php").write_text(text)
        subprocess.run(["git", "add", "cart.php"], check=True)
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-qm", "x"], check=True)
        return audit.git("rev-parse", "HEAD").stdout.strip()

    def develop_stands_on(self, commit):
        subprocess.run(["git", "update-ref", "refs/remotes/origin/develop", commit], check=True)


class LateLines(Repository):
    def test_lines_added_after_the_reviewed_commit_are_counted(self):
        seen = self.commit("start\nreviewed\n")
        merged = mr(base=self.base, head=self.commit("start\nreviewed\n" + "late\n" * 61), files=["cart.php"])
        self.assertEqual(audit.changed_since(merged, [review(report=f"Reviewed {seen}")], "origin/develop"), 61)


class Reference(Repository):
    def setUp(self):
        super().setUp()
        for name in ("TASKS", "TRANSCRIPTS"):
            self.addCleanup(setattr, audit, name, getattr(audit, name))
            setattr(audit, name, Path(name.lower()).resolve())
        self.file = audit.TASKS / "shop" / "Shop-7.md"
        self.file.parent.mkdir(parents=True)
        self.header("/shots/photo.jpg")
        self.head = self.commit("start\nscene\n")

    def header(self, reference):
        self.file.write_text(f"# Shop-7 Cart\nTarget: develop · Checked: no · Reference: {reference}\n\n## Decisions\nReference: a mood board\n")

    def look(self, seen=0, small=3, picture="/shots/photo.jpg", commit=None, **changes):
        line = f"Compared: {picture} | {commit or self.head} | seen at normal size: {seen}, only enlarged: {small}"
        return review(brief="Shop-7: compare the cart with its photo", report=f"{line}\n1. Handle: ...", **changes)

    def merge_request(self, **changes):
        return mr(**{"base": self.base, "head": self.head, "files": ["cart.php"], "pipeline": "success", "tests": 1, **changes})

    def judged(self, *looks, **changes):
        return audit.judge_reference(self.merge_request(**changes), list(looks))

    def test_task_without_a_picture_to_match_has_nothing_to_compare(self):
        for nothing in ("none", "нет", "—", "", "none (Figma frames)"):
            self.header(nothing)
            self.assertEqual(self.judged(), (audit.NONE, ""))
        self.file.write_text("# Shop-7 Cart\nTarget: develop\n\n## Decisions\nReference: a mood board\n")
        self.assertEqual(self.judged(), (audit.NONE, ""))

    def test_missing_comparison_is_flagged_except_on_a_small_change(self):
        self.assertEqual(self.judged()[0], audit.WARN)
        self.assertEqual(self.judged(lines=60)[0], audit.NOTE)
        without_the_line = review(brief="Shop-7: phones", report="Compared the cart, it matches")
        self.assertEqual(self.judged(without_the_line)[0], audit.WARN)

    def test_differences_a_person_would_see_are_flagged_and_counted(self):
        self.assertEqual(self.judged(self.look())[0], audit.OK)
        level, text = self.judged(self.look(seen=12, small=4))
        self.assertEqual(level, audit.WARN)
        self.assertIn("заметных отличий 12, мелких 4", text)

    def test_a_folder_that_begins_like_none_is_a_picture(self):
        self.header("no-background/photo.jpg")
        self.assertEqual(self.judged()[0], audit.WARN)

    def test_the_verdict_is_read_in_the_forms_an_agent_gives_it(self):
        for verdict in ("**Compared:** `/shots/photo.jpg` | dddddddd | seen at normal size: **2**, only enlarged: **5**",
                        "1. Compared: /shots/photo.jpg | dddddddd | seen at normal size: 2, only enlarged: 5",
                        "Compared: /shots/photo.jpg | dddddddd | seen at normal size (1440 px): 2, only enlarged (3x): 5",
                        "Compared: /shots/photo.jpg | dddddddd | seen at normal size 2, only enlarged 5"):
            self.assertIn("заметных отличий 2, мелких 5", self.judged(review(brief="Shop-7", report=verdict))[1], verdict)

    def test_the_last_comparison_decides(self):
        first, last = self.look(seen=12, end=at(25)), self.look(end=at(35))
        self.assertEqual(self.judged(last, first)[0], audit.OK)

    def test_each_picture_counts_by_its_own_last_comparison(self):
        three, row = self.look(seen=2, small=1), self.look(seen=3, small=1, picture="`/shots/row.png`", end=at(31))
        self.assertIn("заметных отличий 5, мелких 2", self.judged(three, row)[1])
        both = review(brief="Shop-7", report=three["report"] + "\n" + row["report"])
        self.assertIn("заметных отличий 5, мелких 2", self.judged(both)[1])
        self.assertIn("заметных отличий 3, мелких 4", self.judged(both, self.look(end=at(35)))[1])

    def test_lines_changed_after_the_comparison_are_flagged_after_the_merge_too(self):
        head = self.commit("start\nscene\n" + "late\n" * 61)
        for develop in (self.base, head):
            self.develop_stands_on(develop)
            level, text = self.judged(self.look(), head=head)
            self.assertEqual(level, audit.WARN)
            self.assertIn("изменено 61 строк", text)

    def test_comparison_on_an_unknown_commit_does_not_pass_as_clean(self):
        level, text = self.judged(self.look(commit="working tree"))
        self.assertEqual(level, audit.NOTE)
        self.assertIn("не видно", text)

    def test_comparison_after_the_merge_counts_stays_visible_and_has_no_late_lines(self):
        with_other_tasks = self.commit("start\nscene\n" + "another task\n" * 61)
        late = self.look(start=at(50), end=at(55), commit=with_other_tasks)
        late["brief"] += ", feature/Shop-7_cart"
        level, text = self.judged(late)
        self.assertEqual(level, audit.NOTE)
        self.assertIn("после слияния", text)
        self.assertNotIn("изменено", text)

    def subagent(self, name, role, report):
        folder = audit.TRANSCRIPTS / "project" / "session" / "subagents"
        folder.mkdir(parents=True, exist_ok=True)
        rows = [{"type": "user", "timestamp": "2026-01-01T12:20:00Z", "message": {"content": "feature/Shop-7_cart"}},
                {"type": "assistant", "timestamp": "2026-01-01T12:30:00Z", "message": {"content": [{"type": "text", "text": report}]}}]
        (folder / f"{name}.meta.json").write_text(json.dumps({"agentType": role}))
        (folder / f"{name}.jsonl").write_text("\n".join(map(json.dumps, rows)))
        return folder / f"{name}.jsonl"

    def test_each_role_is_collected_and_reaches_its_column(self):
        for role, report in (("reviewer", "No findings"), ("verifier", "Confirmed"), ("comparer", self.look(seen=7)["report"]), ("browser", self.look(seen=9)["report"])):
            self.subagent(role, f"workflow:{role}", report)
        self.subagent("other", "general-purpose", self.look(seen=9)["report"])
        reports = audit.reports_since(at(0))
        self.assertEqual({kind: len(found) for kind, found in reports.items()}, {"review": 2, "look": 1})
        checks = audit.judge(self.merge_request(), reports, {}, [], [], "develop")
        self.assertIn("заметных отличий 7", checks["reference"][1])
        self.assertIn("было×2", checks["review"][1])

    def test_a_comparison_that_cannot_be_read_yet_stops_nothing(self):
        half_written = self.subagent("half", "workflow:comparer", self.look()["report"])
        half_written.write_text(half_written.read_text()[:-9])
        self.subagent("gone", "workflow:comparer", "").unlink()
        self.assertEqual(audit.reports_since(at(0)), {"review": [], "look": []})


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
