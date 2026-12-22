#!/usr/bin/env python3
import argparse
import re
import subprocess
from pathlib import Path


def git(*args, cwd=None):
    result = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)
    return result.stdout.strip() if result.returncode == 0 else ""


def memory_of(repository):
    main_folder = git("worktree", "list", "--porcelain", cwd=repository).splitlines()[0].split(" ", 1)[1]
    return Path.home() / ".claude/projects" / re.sub(r"[^A-Za-z0-9]", "-", main_folder) / "memory"


def commit_checked_at(text, ref, repository):
    line = re.search(r"^\s*checked:\s*(.+)$", text, re.M)
    if not line:
        return ""
    for sha in re.findall(r"\b[0-9a-f]{7,40}\b", line.group(1)):
        commit = git("rev-parse", "--verify", "--quiet", f"{sha}^{{commit}}", cwd=repository)
        if commit:
            return commit
    date = re.search(r"\d{4}-\d\d-\d\d", line.group(1))
    return git("rev-list", "-1", f"--before={date.group(0)} 00:00", ref, cwd=repository) if date else ""


def files_named(text, tree):
    named = set()
    for path in set(re.findall(r"[\w@./\[\]-]+\.[A-Za-z]{1,6}\b", text)):
        matches = [file for file in tree if file == path or file.endswith("/" + path)]
        if len(matches) == 1:
            named.add(matches[0])
    return named


def stale_notes(memory, ref, repository):
    trees, changes = {}, {}
    for note in sorted(memory.glob("*.md")):
        if note.name == "MEMORY.md":
            continue
        text = note.read_text(errors="ignore")
        base = commit_checked_at(text, ref, repository)
        if not base:
            yield f"{note.name}: no usable `checked`"
            continue
        if base not in trees:
            trees[base] = git("ls-tree", "-r", "--name-only", base, cwd=repository).splitlines()
            rows = git("diff", "--name-status", "--no-renames", base, ref, cwd=repository).splitlines()
            changes[base] = {path: status for status, path in (row.split("\t", 1) for row in rows)}
        touched = sorted(files_named(text, trees[base]) & changes[base].keys())
        if touched:
            files = ", ".join(path + (" (deleted)" if changes[base][path] == "D" else "") for path in touched)
            yield f"{note.name}: changed since the check: {files}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="List the project's memory notes whose code changed since their `checked` commit or date. "
        "A note that names no file of the repository is never listed."
    )
    parser.add_argument("ref", help="what the notes are compared with, such as origin/develop")
    parser.add_argument("--memory", type=Path, help="the memory folder, by default the one of this repository")
    options = parser.parse_args()
    here = Path.cwd()
    if not git("rev-parse", "--verify", "--quiet", options.ref, cwd=here):
        parser.error(f"no such ref: {options.ref}")
    for line in stale_notes(options.memory or memory_of(here), options.ref, here):
        print(line)
