#!/usr/bin/env python3
"""Check of pace.py: python3 test_pace.py."""
import json
import os
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pace

NOW = datetime(2026, 12, 25, 8, 10, tzinfo=timezone(timedelta(hours=4)))


class Pace(unittest.TestCase):
    def test_a_usual_item_still_fits(self):
        self.assertIn("START another", pace.plan("11:00", NOW, 40, 60)[1])

    def test_near_the_end_only_a_short_one_fits_and_then_nothing(self):
        self.assertIn("only an item of up to 25 min", pace.plan("11:00", NOW.replace(hour=9), 50, 60)[1])
        self.assertIn("START nothing", pace.plan("11:00", NOW.replace(hour=9, minute=40), 40, 60)[1])

    def test_hours_are_counted_back(self):
        self.assertIn("last merge 09:45, release 10:00, report 10:40", pace.plan("11:00", NOW, 40, 60)[0])

    def test_an_hour_already_past_is_tomorrow(self):
        self.assertIn("26.12", pace.plan("08:00", NOW, 40, 60)[0])

    def test_time_of_a_lead_ends_at_its_first_report(self):
        home = Path(tempfile.mkdtemp())
        folder = home / "p" / "s" / "subagents"
        folder.mkdir(parents=True)
        report = {"message": {"content": [{"type": "tool_use", "name": "SubagentHandback"}]}}
        rows = [{"timestamp": "2026-12-25T01:00:00Z"}, {"timestamp": "2026-12-25T01:30:00Z", **report}, {"timestamp": "2026-12-25T09:00:00Z"}]
        (folder / "a.jsonl").write_text("\n".join(map(json.dumps, rows)))
        (folder / "a.meta.json").write_text(json.dumps({"agentType": "general-purpose", "description": "Item 1", "spawnDepth": 1}))
        (folder / "b.jsonl").write_text(json.dumps(rows[0]))
        (folder / "b.meta.json").write_text(json.dumps({"agentType": "general-purpose", "description": "Item 2", "spawnDepth": 1}))
        out = subprocess.run(["python3", pace.__file__, "--session", "s"], capture_output=True, text=True,
                             env={**os.environ, "PACE_PROJECTS": str(home)}).stdout
        self.assertIn("Finished leads: 1, usual 30 min", out)
        self.assertIn("min: Item 2", out)


if __name__ == "__main__":
    unittest.main()
