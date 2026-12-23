#!/usr/bin/env python3
"""Check of returns.py: python3 test_returns.py."""
import tempfile
import unittest
from pathlib import Path

import returns

DIFF = """--- a/src/form.js
+++ b/src/form.js
@@ -10,2 +10 @@
-a
-b
+c
@@ -30,0 +29,2 @@
+d
+e
--- a/test/form.test.js
+++ b/test/form.test.js
@@ -1 +1 @@
-x
+y
--- /dev/null
+++ b/src/new.js
@@ -0,0 +1 @@
+z
"""


def row(**changes):
    return {"project": "acme/shop", "fix": 9, "source": 7, "found": "production", "what": "the form loses a file", **changes}


class Returns(unittest.TestCase):
    def test_takes_changed_lines_and_the_neighbours_of_added_ones_but_no_tests_or_new_files(self):
        self.assertEqual(list(returns.corrected_lines(DIFF)), [("src/form.js", 10, 11), ("src/form.js", 30, 31)])

    def test_the_same_return_recorded_twice_counts_once(self):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "log" / "returns.jsonl"
            returns.record(log, row())
            returns.record(log, row(found="QA"))
            returns.record(log, row(source=6))
            self.assertEqual([(r["source"], r["found"]) for r in returns.read(log)], [(7, "QA"), (6, "production")])

    def test_counts_each_faulty_mr_once_and_only_those_of_the_project_and_period(self):
        rows = [row(), row(fix=10, found="QA"), row(source=1), row(project="acme/other")]
        head = returns.summary(rows, "acme/shop", {5, 6, 7, 8})[0]
        self.assertEqual(head, "acme/shop: merged 4, brought a fault 1 (25%); found by QA 1, stand 0, production 1")


if __name__ == "__main__":
    unittest.main()
