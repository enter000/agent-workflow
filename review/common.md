# What both reviews share

Read by `review-frontend` and `review-backend` beside their `SKILL.md`; "the side" is the frontend or the backend being reviewed. Paths are relative to this file.

## Project

Run `../projects/find-card.sh` from the project folder: the card gives "Tracker" (its file is in `../services/`), "Checks", "Browsers", "Language" and the MR target. No card: these come from the repository and the user.

The project's own review skill of the same name (`.claude/skills/`, `.agents/skills/`, found from the root and the side's folder) is read whole with the project rules. Only what is about this project counts there: its folders, files, components, conventions and extra checks; its general review rules give way to this skill. Where the project rules differ from the checklists here, the project wins.

## Files

`git fetch origin` first; git commands from the repository root. The base is the branch the MR goes to: the user's word; else the task's feature branch, if this branch was forked from it; else the card's MR target; else the default branch (`git symbolic-ref --short refs/remotes/origin/HEAD`). Unsure between two: ask, the whole file list depends on it. A branch stacked on another open branch: the base is where its MR goes; write it in the report.

With a path, a branch or commits in the argument, take them. A repeat review: the task file (`~/.workflow/tasks/<project>/<id>.md`) has `Reviewed: <sha>` and `git merge-base --is-ancestor <sha> HEAD` succeeds. Then the files are those of `git diff --name-only <sha>..HEAD` and the working tree; a finding the task file lists as left with a reason is not raised again, and an earlier finding returns only where these commits touched its lines. `<sha>` gone from the branch (a rebase): a full review. Otherwise the changed files of the side's folder:

- committed: `git diff --name-only --diff-filter=d <base>...HEAD -- <dir>`;
- working tree: `git diff --name-only --diff-filter=d HEAD -- <dir>`;
- new: `git ls-files --others --exclude-standard <dir>`;
- deleted: the same with `--diff-filter=D`; old content with `git show <base>:<path>`.

## Task id

From the argument, the commit prefix or the branch name in the format of the card's "Tracker" (a task key `<Key>-<n>`, `feature/<Key>-<n>_…`). Several: take all. None: ask the user; no task or no tracker access: skip the task check and say so in the report.

## Who reviews

The roles `reviewer` and `verifier` are this plugin's agents, `../agents/<role>.md`: the file holds the role's model, effort, tools and standing rules, its description says which change it takes. A role absent from your agent types: a general-purpose subagent on that file's model, its brief starting with reading the file.

A small diff (the skill gives its size), no subagents, or a card whose "Checks" asks for one reviewer: you review every slice yourself and work by the skill's `task.md`; confirmation per step 5, unless the card says who confirms.

Otherwise parallel subagents of the role that takes this change, all in one message: one per slice big enough to repay a subagent's start-up reading (the project rules, its checklist and stack section), and one for the task; the small slices you review yourself. The task subagent gets the task ids, the card path, the skill folder, the file list and the diff command, and works by `<skill dir>/task.md`. The role has no tracker tools: its brief also names the copy of the task you were given, or, when you do have those tools and the tracker's file has no shell command to read a task, a copy you write first, word for word.

A slice subagent's brief is in English; the skill lists its lines.

## In every slice

- The reference is a neighbour of the same type: a page against a page, a block against a block, a handler against a handler, a style module against a module, a test against a test. A difference without a reason is a 🟡.
- A decision explained in the project rules, a README, a commit body of the branch (`git log --format=%B <base>..HEAD`) or the task file's Decisions is the norm. A workaround, a constant or an unusual order with its reason in none of them is a 🟢 "reason missing": it goes into the commit body.
- A new comment in the diff is a finding: the reason belongs in the commit body, the explanation in names, functions and constants. A comment a tool reads (linter and type-checker directives, apidoc), a reason next to a skipped or masked check in a test file and the kinds the project rules ask for pass. A stub (`TODO`, `placeholder`) and commented-out code are findings.
- The branch rewrites or deletes old lines the task does not explain: their reason first, looked up as `../skills/task/SKILL.md` step 6 says (commit, MR, task). A removed workaround whose reason still holds is rated by what comes back.
- One defect in several places is one finding: its line lists every `file:line`, or the pattern and the count when there are more than five. A finding returned by two slices is written once.
