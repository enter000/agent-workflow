#!/usr/bin/env python3
"""PostToolUse hook on Bash and Read: the main session that read a part of a checking skill hears that it has to load it.

`pretest` and `ship-task` say near their ends what "matches" means and what holds a merge. A part of the file hides that, and
only a skill loaded as a skill comes back after a compaction. One note per session and skill, when the file was cut (sed, head,
tail, cut, awk, or Read with a range) and the skill is not loaded. Work on the skills themselves, in their repository or by a
git command, gets none.
Test: python3 test_whole_skill.py.
"""
import json
import re
import sys
from pathlib import Path

SKILL_FILE = re.compile(r"\b(pretest|ship-task)/SKILL\.md")
CUT = re.compile(r"\b(?:sed(?!(?: -\w+)* -\w*i)|head|tail|cut|awk)\b")
GIT = re.compile(r"\bgit\b")
SEPARATE_COMMANDS = re.compile(r"&&|\|\||;|\n")
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1.*?^\s*\2\s*$", re.S | re.M)
QUOTED = re.compile(r"'[^']*'|\"(?:\\.|[^\"\\])*\"", re.S)
NOTE = (
    "You saw a part of `{name}`. Load the `{name}` skill with the Skill tool before you go on: its last lines say what counts "
    "as checked and what holds a merge, and only a loaded skill comes back after a compaction."
)


def read_in_part(hook):
    call = hook.get("tool_input") or {}
    if hook.get("tool_name") == "Read":
        file = SKILL_FILE.search(call.get("file_path") or "")
        return file.group(1) if file and (call.get("offset") or call.get("limit")) else None
    one_line_quotes = QUOTED.sub(lambda text: re.sub(r"[;&|\n]", " ", text.group()), HEREDOC.sub("", call.get("command") or ""))
    for command in SEPARATE_COMMANDS.split(one_line_quotes):
        file = SKILL_FILE.search(command)
        if file and CUT.search(command) and not GIT.search(command):
            return file.group(1)
    return None


def in_the_skills_repository(folder):
    return any((place / "skills" / "pretest" / "SKILL.md").is_file() for place in (folder, *folder.parents))


def loaded_or_told(name, transcript):
    settled = re.compile(rf"Base directory for this skill: [^\"\\]*/skills/{name}\b|You saw a part of `{name}`".encode())
    with open(transcript, "rb") as record:
        return any(settled.search(line) for line in record)


def main():
    hook = json.load(sys.stdin)
    name = None if hook.get("agent_id") else read_in_part(hook)
    if name and not in_the_skills_repository(Path(hook["cwd"])) and not loaded_or_told(name, hook["transcript_path"]):
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": NOTE.format(name=name)}}))


if __name__ == "__main__":
    main()
