---
name: ship-task
description: "Ship a finished task: push, MR, task comment, column, and the merge on the user's word. Runs after `task` by itself. Triggers: \"ship the task\", \"merge\", «сдай», «заливай», «сделай MR», «создай мр», «создай реквест», «оформи МР и отпишись в задаче», «закоммить и создай реквест», «вливай»."
---

Needs `../../projects/find-card.sh`, `../../services/`, `../pretest/`, `../issue/`; paths are relative to this skill's folder.

First find the card with `../../projects/find-card.sh` from the project folder. `no card`, or a card without an "MR" section: stop before anything goes outside, ask the user where to ship and offer to fill in `../../projects/_template/card.md`. Otherwise read the card and the `../../services/` files it names. An empty card field or "no" skips its step. No remote: nowhere to ship, so do steps 1, 2 and 7 and report what is committed.

Runs after `task` by itself, or when the user asks to ship. Steps 1–4 and 7 go in one go; step 8 follows on the user's word, or once the reviewer has merged. Steps 5–6 wait for the merge and its deploy when QA tests on a stand built from the target (the card's "Stands"), otherwise they go right after step 4. The user asked only for the MR («сделай MR»): steps 1–4 and 7. «залей МР», «влей МР», a colleague's words included, mean the merge, not opening an MR; the merge still waits for the user's word. Free-text instructions after the trigger override only the action steps (MR, comment, people, texts); step 1 and the questions about unrelated files always run. Each finished step: one line to the user.

Skip what is done: commit exists, branch pushed, MR open, comment posted after the latest return from QA. New commits on a pushed branch are pushed, and the MR description follows them. Apart from resolving a conflict, shipping edits no project files: before the push a needed edit goes back to step 6 of `../task/SKILL.md` and through step 1 here; after the push it goes into the answer. Only these stop you: unrelated files, a red check not caused by this branch, unclear target, a conflict where the right side is not evident.

The work is already in the target (task file: no branch needed): skip steps 1–4, stage in the task file: "shipped"; the comment links the MRs that did it.

Text for people is in the card's language.

## 1. Readiness

Target: from the task file `~/.workflow/tasks/<project>/<id>.md`, `issue-<N>` for an issue. No file: the id comes from the branch name per the card's "Tracker" (`feature/<id>_*`, `feature/<Key>-<n>_*`); create the file per step 2 of `../task/SKILL.md`, target per its "Target". The current commit is not checked (Checked is missing, commits after it touch more than `*.md`, or the working tree has changes): `../pretest/SKILL.md`, steps 1–4. The card's "Checks" and "Extra steps" run every time.

A lint or check error counts only if the branch introduced it: compare with the target's version of the file.

Done when checks are green and review findings are fixed or left with a reason.

## 2. Commits

Folder and branch equal the task file's; no task file: the table of "Folder and branch" in `../task/SKILL.md`. HEAD is the target or the default branch: first a branch per that section, `git switch -c` carries uncommitted changes along. Run git as `git -C <folder>`, steps 2–4 chained with `&&`.

The task's files are the diff against `origin/<target>` plus the working tree. Unrelated files: ask. Uncommitted: `git add` by list, message by the project's rules, one commit per change. `git show --stat` of each new commit lists only the task's files.

## 3. Push

`git fetch origin --prune`. The target is alive, per the host file. `git merge-tree --write-tree --name-only HEAD origin/<target>` reports conflicts: branch not pushed, rebase onto `origin/<target>`; pushed, merge `origin/<target>`; then "Checks" and steps 2–3 of `pretest` for the affected files. `git push -u origin <branch>`. The push fails: the task file's stage line says "push failed: <reason>" and the user gets that line; no answer from the host: its file's network note.

## 4. MR

Per the host file; squash and branch removal are set on the MR itself. Title, description, assignee and reviewer: the card's "MR". Without a template the description is the task link, what is done, what to check. Done when the MR's people and flags are verified by a request and the description's links open; stage in the task file: "shipped".

## 5. Comment

An issue has no comment or column before the merge: skip steps 5 and 6.

Content and mentions: the card's "Comment"; markup: the tracker file. One to three lines: what is done and the MR link; decisions and questions as a numbered list, a line each, a look item with its picture attached (`../pretest/SKILL.md`, step 3); `pretest`'s notes for QA, a line each. A return is answered by QA item numbers: "5 — fixed", "6 — waiting for the design". Leave out retelling of the task and the MR. `humanizer` available: run the text through it as a separate call, with the author's style sample if there is one. Send right away.

## 6. Column

Per the card's "Columns".

## 7. Answer

Links to the MR and the comment, target, column, or that the comment and the column wait for the merge; the decisions you made yourself, shown as in `../task/SKILL.md`, step 8; "Review: ran" or "Review: skipped — <reason>"; check results; Not verified; the areas of the card's "Risks" the branch touches, each with its changed files, for the user to read before the merge, or "Risks: none touched".

## 8. Merge

On the user's word, per the card's "Merge", with the host file's command. Conflicts appeared since: resolve as in step 3 and say so. Someone else merged it: only what follows the merge. The main folder is on the task's branch and clean: switch it to the target, pull, delete the local branch. Stop the task's dev server and run the host file's sweep with `--apply`. Follow the deploy job with the host file's "Pipeline" requests until it ends. Steps 5–6 waited for the merge: run them once the job succeeded, or now when there is no deploy job; otherwise post no "merged" comment. An MR with `Refs #N` and a card with "Issues": labels and replies per `../issue/SKILL.md`, step 5. Then `../pretest/SKILL.md`, step 5. No deploy job, the job failed, or no login to the stand: stage in the task file "merged, stand not checked: <reason>", that line to the user, and stop. Done when the target has the task as one commit, the task's dev server is stopped, the host file's sweep with `--apply` removed its worktree and branch, and the stand is checked; stage in the task file: "merged".
