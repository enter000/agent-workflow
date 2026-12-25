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
    def test_the_biggest_item_that_fits_leaves_half_as_much_to_spare(self):
        self.assertIn("Until the last merge 95 min: START items estimated at up to 63 min", pace.plan("11:00", NOW, 40)[1])
        self.assertIn("up to 30 min", pace.plan("11:00", NOW.replace(hour=9, minute=0), 40)[1])

    def test_nothing_starts_when_even_a_small_one_does_not_fit(self):
        self.assertIn("START nothing", pace.plan("11:00", NOW.replace(hour=9, minute=35), 40)[1])

    def test_hours_are_counted_back(self):
        self.assertIn("last merge 09:45, release 10:00, report 10:40", pace.plan("11:00", NOW, 40)[0])

    def test_an_hour_already_past_is_tomorrow(self):
        self.assertIn("26.12", pace.plan("08:00", NOW, 40)[0])

    def test_time_of_a_lead_ends_at_its_first_report(self):
        home = Path(tempfile.mkdtemp())
        folder = home / "p" / "s" / "subagents"
        folder.mkdir(parents=True)
        report = {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": "SubagentHandback"}]}}
        rows = [{"timestamp": "2026-12-25T00:50:00Z", "type": "attachment"},
                {"timestamp": "2026-12-25T01:00:00Z", "type": "user", "message": {"content": "brief"}},
                {"timestamp": "2026-12-25T01:00:01Z", "type": "api-request-shape", "tools": [{"name": "SubagentHandback"}]},
                {"timestamp": "2026-12-25T01:30:00Z", **report}, {"timestamp": "2026-12-25T09:00:00Z", "type": "user"}]
        (folder / "a.jsonl").write_text("\n".join(map(json.dumps, rows)))
        (folder / "a.meta.json").write_text(json.dumps({"agentType": "general-purpose", "description": "Item 1", "spawnDepth": 1}))
        (folder / "b.jsonl").write_text(json.dumps(rows[1]))
        (folder / "b.meta.json").write_text(json.dumps({"agentType": "general-purpose", "description": "Item 2", "spawnDepth": 1}))
        (folder / "c.meta.json").write_text(json.dumps({"agentType": "general-purpose", "description": "Item without a transcript"}))
        out = subprocess.run(["python3", pace.__file__, "--session", "s"], capture_output=True, text=True,
                             env={**os.environ, "PACE_PROJECTS": str(home)}).stdout
        self.assertIn("Finished leads: 1, usual 30 min", out)
        self.assertIn("min: Item 2", out)


if __name__ == "__main__":
    unittest.main()
