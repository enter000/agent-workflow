#!/usr/bin/env python3
"""Check of whole-skill.py: python3 test_whole_skill.py."""
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

HOOK = Path(__file__).with_name("whole-skill.py")
PRETEST = "/home/dev/.claude/skills/workflow/skills/pretest/SKILL.md"
SHIP_TASK = PRETEST.replace("pretest", "ship-task")


class WholeSkill(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.project = Path(folder.name) / "shop"
        self.project.mkdir()
        self.transcript = Path(folder.name) / "session.jsonl"
        self.transcript.write_text("")

    def note(self, tool="Bash", cwd=None, **call):
        extra = {"agent_id": call.pop("agent_id")} if "agent_id" in call else {}
        hook = {"session_id": "s", "hook_event_name": "PostToolUse", "cwd": str(cwd or self.project),
                "transcript_path": str(self.transcript), "tool_name": tool, "tool_input": call, **extra}
        done = subprocess.run(["python3", str(HOOK)], input=json.dumps(hook), capture_output=True, text=True)
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return json.loads(done.stdout)["hookSpecificOutput"]["additionalContext"] if done.stdout else None

    def test_a_part_of_a_checking_skill_brings_the_note(self):
        for command, name in ((f"cat {PRETEST} | sed -n 1,60p | cut -c1-900", "pretest"),
                              (f"cd /shop && head -40 {SHIP_TASK}", "ship-task"),
                              (f"sed -n '1,20p;40,60p' {PRETEST}", "pretest"),
                              (f"sed -n 1,60p '{PRETEST}'", "pretest"),
                              (f"bash -c 'head -40 {PRETEST}'", "pretest")):
            self.assertIn(f"Load the `{name}` skill", self.note(command=command) or "", command)
        self.assertIn("Load the `pretest` skill", self.note("Read", file_path=PRETEST, limit=40))

    def test_the_whole_file_a_search_and_other_files_bring_none(self):
        for command in (f"cat {PRETEST}", f"grep -n Reference {PRETEST}", f"cat {PRETEST}; ls | head -3",
                        "sed -n 1,20p /shop/README.md", f"git show HEAD:{PRETEST} | head -20"):
            self.assertIsNone(self.note(command=command), command)
        self.assertIsNone(self.note("Read", file_path=PRETEST))
        self.assertIsNone(self.note("Read", file_path="/shop/README.md", limit=40))

    def test_text_that_only_names_the_file_and_an_edit_bring_none(self):
        for command in (f"git commit -m 'Shorten the skill\n\nThe head of {PRETEST} is new'",
                        f"cat > /shop/note.md <<'EOF'\nthe head of {PRETEST} is new\nEOF",
                        f"sed -i '' 's/a/b/' {PRETEST}", f"sed -E -i 's/a/b/' {PRETEST}"):
            self.assertIsNone(self.note(command=command), command)

    def test_a_loaded_skill_and_a_note_already_given_bring_none(self):
        part = f"head -40 {PRETEST}"
        loaded = {"message": {"content": f"Base directory for this skill: {PRETEST.removesuffix('/SKILL.md')}\n\nA task with markup"}}
        self.transcript.write_text(json.dumps(loaded) + "\n")
        self.assertIsNone(self.note(command=part))
        self.assertIsNotNone(self.note(command=f"head -40 {SHIP_TASK}"))
        self.transcript.write_text(json.dumps({"attachment": {"content": [self.note(command=f"head -4 {SHIP_TASK}")]}}) + "\n")
        self.assertIsNone(self.note(command=f"head -40 {SHIP_TASK}"))

    def test_a_subagent_and_work_on_the_skills_bring_none(self):
        self.assertIsNone(self.note(command=f"head -40 {PRETEST}", agent_id="a1"))
        self.assertIsNone(self.note(command=f"head -40 {PRETEST}", cwd=HOOK.parent))


if __name__ == "__main__":
    unittest.main()
