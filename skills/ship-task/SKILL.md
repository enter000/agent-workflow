---
name: ship-task
description: "Ship a finished task: push, MR, task comment, column, and the merge: by the agent after a \"would merge\" call where the card allows it, else on the user's word. Runs after `task` by itself. Triggers: \"ship the task\", \"merge\", «сдай», «заливай», «сделай MR», «создай мр», «создай реквест», «оформи МР и отпишись в задаче», «закоммить и создай реквест», «вливай»."
---

Needs `../../projects/find-card.sh`, `../../services/`, `../pretest/`, `../issue/`; paths are relative to this skill's folder.

First find the card with `../../projects/find-card.sh` from the project folder. `no card`, or a card without an "MR" section: stop before anything goes outside, ask the user where to ship and offer to fill in `../../projects/_template/card.md`. Otherwise read the card and the `../../services/` files it names. An empty card field or "no" skips its step. No remote: nowhere to ship, so do steps 1, 2 and 7 and report what is committed.

Runs after `task` by itself, or when the user asks to ship. Steps 1–4 and 7 go in one go; step 8 follows at once after a "would merge" call when the card's "Merge" lets the agent merge alone, else on the user's word, or once the reviewer has merged. Steps 5–6 wait for step 9 when QA tests on a stand built from the target (the card's "Stands"): the comment and the To test column go out once the merge is on that stand, whatever the card's "Columns" says about timing. Without such a stand they go right after step 4. The user asked only for the MR («сделай MR»): steps 1–4 and 7, and the merge waits for the user's word. «залей МР», «влей МР» mean the merge, not opening an MR: from the user they are the word for it, after a colleague's the merge still waits for the user. Free-text instructions after the trigger override only the action steps (MR, comment, people, texts); step 1 and the questions about unrelated files always run. Each finished step: one line to the user.

Skip what is done: commit exists, branch pushed, MR open and no longer a draft, comment posted after the latest return from QA; stage "deploying": step 9. New commits on a pushed branch are pushed, and the MR description follows them. Apart from resolving a conflict, shipping edits no project files: before the merge a needed edit goes back to step 6 of `../task/SKILL.md` and through step 1 here, on a pushed branch too; after the merge it goes into the answer. Only these stop you: unrelated files, a red check not caused by this branch, unclear target, a conflict where the right side is not evident.

The work is already in the target (task file: no branch needed): skip steps 1–4, stage in the task file: "shipped"; the comment links the MRs that did it.

Text for people is in the card's language. MR titles are in English in every project. The MR description is in the language the card's "Language" names for it; not named there: English on GitHub, the language of text for people on any other host.

## 1. Readiness

Target: from the task file `~/.workflow/tasks/<project>/<id>.md`, `issue-<N>` for an issue. No file: the id comes from the branch name per the card's "Tracker" (`feature/<Key>-<n>_*`); create the file per step 2 of `../task/SKILL.md`, target per its "Target". The current commit is not checked (Checked is missing, commits after it touch more than `*.md`, or the working tree has changes): `../pretest/SKILL.md`, steps 1–4. The card's "Extra steps" run every time, and of its "Checks" what the pipeline does not run.

A lint or check error counts only if the branch introduced it: compare with the target's version of the file. The card's "Checks" names a check command: it runs before every push, on the commit being pushed; a failure is fixed and the command run again. Done when it exits 0.

Done when checks are green and review findings are fixed or left with a reason.

## 2. Commits

Folder and branch equal the task file's; no task file: the table of "Folder and branch" in `../task/SKILL.md`. HEAD is the target or the default branch: first a branch per that section, `git switch -c` carries uncommitted changes along. Run git as `git -C <folder>`, steps 2–4 chained with `&&`.

The task's files are the diff against `origin/<target>` plus the working tree. Unrelated files: ask. Uncommitted: `git add` by list, message by the project's rules, one commit per change. `git show --stat` of each new commit lists only the task's files.

## 3. Push

`git fetch origin --prune`. The target is alive, per the host file. `git merge-tree --write-tree --name-only HEAD origin/<target>` reports conflicts: branch not pushed, rebase onto `origin/<target>`; pushed, merge `origin/<target>`; then "Checks" and steps 2–3 of `pretest` for the affected files. `git push -u origin <branch>`. The push fails: the task file's stage line says "push failed: <reason>" and the user gets that line; no answer from the host: its file's network note.

## 4. MR

Per the host file, with squash and branch removal set as it says. The draft `pretest` opened becomes this MR: give it its description and people, then take the draft mark off. Title, description, assignee and reviewer: the card's "MR". Without a template the description is the task link, what is done, what to check. With any template it also carries the task file's "Changed checks" lines, when there are some. Done when the MR's people and flags are verified by a request and the description's links open; stage in the task file: "shipped".

## 5. Comment

An issue has no comment or column before the merge: skip steps 5 and 6.

Content and mentions: the card's "Comment"; markup: the tracker file. One to three lines: what is done and the MR link; decisions and questions as a numbered list, a line each, a look item with its picture attached (`../pretest/SKILL.md`, step 3); `pretest`'s notes for QA, a line each. A change to something static a person sees (a block's layout or look, a divider, an icon or control in the admin editor) adds, for each changed place, one picture «было / стало»: the place before the change (the stand or the target before the merge, or the task's own screenshot of the problem) and after it on the stand after the deploy, cropped to the block, side by side at one height, each half captioned «было» / «стало», built as in `../pretest/SKILL.md`, step 3, "Picture", and embedded in the comment per the tracker file. A change with no static look (behaviour, link handling, animation) gets none (user 17.12.2026: «когда что-то как бы статичное изменилось, можно и скрин приложить», «Не, можешь типа было, стало»). A return is answered by QA item numbers: "5 — fixed", "6 — waiting for the design". A line whose reader is a manager says what they will see or have to do, where, and why; technical detail stays only when they act on it. Leave out retelling of the task and the MR. `humanizer` available: one `editor` subagent (`../../agents/editor.md`) gets the text, where it goes and the path of the author's style sample if there is one. Send right away.

## 6. Column

Who checks is decided before the comment of step 5, by what the merged diff changes for people (the classes of `../finding/SKILL.md`, step 2, "Check"; a class written in the task beforehand was a forecast):

- **proof**, and that proof ran green on the merged code: the task gets the card's no-QA label beside the labels it has, goes to the column after QA, and the comment names the proof («без QA, внешне ничего не меняется: …»). The label shows on the board, without opening the task, that nobody has to test it (user 23.12.2026). Nothing of it reaches production either (a guide, a skill, tests, CI): there is nothing to release, so after the comment and the label the task is completed instead of moved, per the tracker file (user 23.12.2026);
- **QA**, **checklist**, a doubt between classes, a proof that did not run, a return from QA, or a card without a no-QA label: the QA column, without the label.

The card's "Columns" names a column for what the agent has checked on the stand itself: that column wins over the QA one, and the comment says what was checked. The column's id: the card's "Columns". The task's estimate field is still empty: fill it first, per the tracker file's "Estimate". A column or status that completes the task: the task's time is sent first, per the tracker file.

## 7. Answer

Read the MR's last pipeline first, where the host runs one: green, running or red. Red: open the failed job's log. The cause is in this branch: back to step 6 of `../task/SKILL.md`, then step 1 here. It is not: the answer names the job and the cause.

Links to the MR and the comment, target, column, or that the comment and the column wait for the deploy; the decisions you made yourself, shown as in `../task/SKILL.md`, step 8; "Review: ran — <the header line of the report, `Stack: … | Base: …`, one per review skill>", "Review: own, small change" or "Review: skipped — <reason>", the same line in the task file; check results; the "Changed checks" lines, or "no existing test weakened"; Not verified; the areas of the card's "Risks" the branch touches, each with its changed files, for the user to read before the merge, or "Risks: none touched". `python3 ../../projects/audit.py --mr <iid>` (GitLab) checks the review and the pipeline from their own traces; what it names as missing is done before the call. Where `../../projects/merge_gate.py` stands in front of `glab`, the merge command runs that check itself, a release over every MR it brings, and stops with `MERGE STOPPED` and the missing step: do the step and merge again. `MERGE_ANYWAY="<why>"` before the command is for the user's word or a false alarm you have confirmed; the reason lands on the page the user reads. Then the merge call: «влил бы» or «не влил бы — <reason>», and the same as a line `Merge call: would merge | would not merge — <reason>` in the task file. "Would merge" only when the checks are green, the review line is "own, small change" or has the header of `review-frontend` for changed frontend code and of `review-backend` for changed backend code (a brief that left the skill out gave a review with no header, 22.12.2026: run it again with the skill; scripts and CI files alone: "ran — no skill for <files>"), review findings are fixed, no open question holds it (one about law, money or people's data does; one you built your recommendation for and asked in the task does not), Not verified is empty, every "Changed checks" line has a source, the branch holds no change the card keeps for the user (a touched area of "Risks" alone is not one: `../task/SKILL.md`, "Without the user") and QA has not returned the task twice. "Would merge" goes straight on to step 8 when the card's "Merge" lets the agent merge alone; otherwise, and on "would not merge", the merge waits for the user, and the answer ends with that question. The question opens with one line: what people will see or get once it is merged, worded for a reader who no longer remembers the task. QA returns of the tasks merged alone are later compared with the earlier rate.

## 8. Merge

After a "would merge" call where the card's "Merge" lets the agent merge alone (only into `develop`, a feature branch or another target that section names, an MR without a reviewer), else on the user's word; per the card's "Merge", with the host file's command. Into the production branch: in your turn for the release, [`../../services/turns.md`](../../services/turns.md). Merged alone: one line to the user, «влил сам». Conflicts appeared since: resolve as in step 3 and say so. Someone else merged it: only what follows the merge. The main folder is on the task's branch and clean: switch it to the target, pull, delete the local branch. Stop the task's dev server and run the host file's sweep with `--apply`. An MR with `Refs #N` and a card with "Issues": labels and replies per `../issue/SKILL.md`, step 5. Steps 5–6 wait for the deploy: move the task to the card's Hold column (the card names none: the task stays where it is), stage in the task file "deploying", and go on to step 9. Otherwise stage in the task file: "merged". Done when the target has the task as one commit, the task's dev server is stopped, and the host file's sweep with `--apply` removed its worktree and branch.

## 9. Deploy

The task is on the stand when the stand runs the merge commit or a later commit that contains it. Proof, any one is enough: the card's own way to tell (a served bundle, the commit checked out on the server); for a CI deploy job, the host file's "Deployed". Neither applies: stage in the task file "deploying, no proof: <what is missing>", that line to the user, and stop. The merge's own pipeline proves nothing either way: a red deploy is often followed by a later commit's deploy that brings the task, and a job hanging in running may already have put the build out.

Check once right away. Not there yet: one background shell command does the waiting (Bash with `run_in_background`, started from the main folder: a process inside the worktree keeps it from the sweep). It checks every 5 minutes (user 16.12.2026: with 30 minutes the task sat in Hold long after the deploy) and exits on a result: on the stand; a failed deploy since the merge that it was not told about; 24 hours since the merge. A failed request waits for the next check.

- On the stand: `../pretest/SKILL.md`, step 5, then steps 5–6: the comment carries the deploy's link (job or log), the column is the one step 6 gives. No login to the stand: stage in the task file "deploying, stand not checked: <reason>", that line to the user, and stop.
- The task repaired something broken: a **return** is a fault that a merged MR brought and that was found after its merge, by QA or by ourselves, on the stand or on production (user 23.12.2026: much ships without QA now). `python3 ../../projects/returns.py <iid>` (GitLab) names the MRs whose lines this one corrected; find the one that brought the fault, which may be an older one or none, and record it: `returns.py <iid> <source iid> --found QA|stand|production "<what people saw>"`. A planned next step, a changed wish and a fault older than the MR are not returns.
- A failed deploy: PushNotification with its link, then the command again, told about that deploy.
- 24 hours: PushNotification; the task stays where step 8 put it, stage in the task file "deploying, none in 24 h", that line to the user.

While it waits, the answer says where the task waits for the deploy (Hold, or the column step 8 left it in) and that the check runs only while this session is open; a new session resumes from stage "deploying". Done when the stand is checked, the comment is posted and the task is in the column of step 6; stage in the task file: "merged".

## 10. Task mark

Stage "merged" (step 8 or 9) ends the work on the task: `~/.timetrack/tt.py note <id> '<what was done>'`, then `open -g "timetrack://stop?task=<id>"`, per the `tt` skill: it takes the task's mark off the session. Done when `grep -l '"<id>"' ~/.timetrack/sessions/*.json` no longer names this session's file.
