import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name("stale-notes.py")


class StaleNotesTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.repository = Path(self.temporary.name, "repository")
        self.memory = Path(self.temporary.name, "memory")
        self.repository.mkdir()
        self.memory.mkdir()
        self.git("init", "-q", "-b", "main")
        for name in ("changed.ts", "removed.ts", "same.ts"):
            Path(self.repository, "src").mkdir(exist_ok=True)
            Path(self.repository, "src", name).write_text("one\n")
        self.checked = self.commit("2026-01-10T12:00:00")
        Path(self.repository, "src/changed.ts").write_text("two\n")
        Path(self.repository, "src/removed.ts").unlink()
        self.commit("2026-01-20T12:00:00")

    def git(self, *args, date="2026-01-01T12:00:00"):
        environment = {
            "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin",
            "HOME": self.temporary.name,
            "GIT_AUTHOR_DATE": date,
            "GIT_COMMITTER_DATE": date,
        }
        command = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args]
        return subprocess.run(command, cwd=self.repository, env=environment, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self, date):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "change", date=date)
        return self.git("rev-parse", "HEAD")

    def listed(self, body, checked):
        Path(self.memory, "note.md").write_text(f"---\nmetadata:\n  checked: {checked}\n---\n{body}\n")
        command = [sys.executable, str(SCRIPT), "main", "--memory", str(self.memory)]
        return subprocess.run(command, cwd=self.repository, check=True, capture_output=True, text=True).stdout.strip()

    def test_lists_a_note_whose_file_changed_since_the_commit(self):
        self.assertIn("src/changed.ts", self.listed("`src/changed.ts:12` sets it", f"2026-01-25, main {self.checked[:9]}"))

    def test_marks_a_deleted_file(self):
        self.assertIn("src/removed.ts (deleted)", self.listed("see removed.ts", self.checked[:9]))

    def test_uses_the_date_without_a_commit(self):
        self.assertIn("src/changed.ts", self.listed("changed.ts", "2026-01-15"))
        self.assertEqual("", self.listed("changed.ts", "2026-01-25"))

    def test_stays_silent_when_the_named_files_are_the_same(self):
        self.assertEqual("", self.listed("src/same.ts and elsewhere/unknown.ts", self.checked[:9]))

    def test_lists_a_note_without_a_check(self):
        self.assertIn("no usable `checked`", self.listed("src/same.ts", "never"))


if __name__ == "__main__":
    unittest.main()
