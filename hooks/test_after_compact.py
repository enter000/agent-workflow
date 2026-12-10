#!/usr/bin/env python3
"""Check of after-compact.py: python3 test_after_compact.py."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

HOOK = Path(__file__).with_name("after-compact.py")


def run(transcript_lines, extra_files=(), marked=(), home=False):
    with tempfile.TemporaryDirectory() as d:
        for name in extra_files:
            Path(d, name).parent.mkdir(parents=True, exist_ok=True)
            Path(d, name).write_text("state")
        for name in marked:
            Path(d, name).parent.mkdir(parents=True, exist_ok=True)
            Path(d, name).write_text("Read this first after any compaction.")
        lines = [l.replace("{dir}", d) for l in transcript_lines]
        t = Path(d, "t.jsonl")
        t.write_text("\n".join(json.dumps({"message": l}) for l in lines))
        env = {**os.environ, "HOME": d} if home else None
        out = subprocess.run(["python3", str(HOOK)], input=json.dumps({"source": "compact", "transcript_path": str(t)}),
                             capture_output=True, text=True, check=True, env=env).stdout
        return out.replace(d, "{dir}") if out.strip() else None


class AfterCompact(unittest.TestCase):
    def test_last_existing_handoff_wins(self):
        ctx = run(["see {dir}/handoff-a.md", "now {dir}/handoff-b.md", "old {dir}/handoff-gone.md"],
                  extra_files=("handoff-a.md", "handoff-b.md"))
        self.assertIn("{dir}/handoff-b.md", ctx)

    def test_marked_plan_found(self):
        ctx = run(["plan ~/.claude/plans/2026-12-07-plan.md"], marked=(".claude/plans/2026-12-07-plan.md",), home=True)
        self.assertIn("~/.claude/plans/2026-12-07-plan.md", ctx)

    def test_marked_state_file_beats_later_report(self):
        ctx = run(["state {dir}/handoff-state.md", "report {dir}/handoff-report.md"],
                  extra_files=("handoff-report.md",), marked=("handoff-state.md",))
        self.assertIn("{dir}/handoff-state.md", ctx)

    def test_last_existing_task_file_beats_handoff(self):
        ctx = run(["handoff {dir}/handoff-a.md", "task ~/.workflow/tasks/proj/1.md", "task ~/.workflow/tasks/proj/2.md",
                   "gone ~/.workflow/tasks/proj/3.md"],
                  extra_files=("handoff-a.md", ".workflow/tasks/proj/1.md", ".workflow/tasks/proj/2.md"), home=True)
        self.assertIn("~/.workflow/tasks/proj/2.md", ctx)

    def test_no_state_file_silent(self):
        self.assertIsNone(run(["nothing here"]))


if __name__ == "__main__":
    unittest.main()
