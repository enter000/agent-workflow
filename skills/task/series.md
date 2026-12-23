# Series

A series is a task whose items ship separately, each on its own branch and MR: the pages of a refactor, the blocks of a redesign, the stages of a feature. The session that runs it is the hub: it keeps the plan and the reports, and a fresh subagent does each item. What links the items (where shared code goes, naming, what an item leaves alone) lives in the task file, so every fresh subagent reads it and no compaction loses it.

## Without the user

Starting a series is the user's word for all of it (user 23.12.2026): every item's branch, MR, merge into the target, comment and column, the next item, the next batch and, where the card has a "Release", each batch's release. The user is probably away, so where this file, `SKILL.md` or `../ship-task/SKILL.md` says to ask the user or to wait for them, the first line that fits applies:

1. Only the user has it: an access, an action by hand, money, deleting or rewriting production data, closing or deleting someone else's work, a release of software installed on people's computers, what the card keeps for the user by name. The item is put aside the way step 4 puts aside a paused one: branch pushed, draft MR, a note in its tracker task with what is needed from the user. Its status is `blocked: <question>`, and the next one starts. The missing answer is waited for, not worked around, and nothing of the item goes to the target or to production (user 23.12.2026).
2. The rules, the card or the user's earlier words settle it, a merge and a release included: do it. A touched area of the card's "Risks" does not hold the merge, unless the card keeps that kind of change for the user (line 1): its review goes by `../../agents/reviewer.md`, and the item's line names the area.
3. It is a choice you have a recommendation for: take it and write it under `## Decided without the user` in the state file, not under Decisions: the choice, the reason, how to undo it.
4. It is a question to someone else: `SKILL.md`, step 5.

The hub runs `python3 ../../hooks/series.py on <state file>` before the first item: from then on a turn that asks the user something, or ends with nothing running in the background, is sent back. It runs `series.py off` when nothing else can start, on the user's stop and at the end; the questions go to the user once, together, after that. A question or a remark from the user in the middle gets its answer while the work goes on; a stop is a stop only in so many words (step 4).

### One task

«Сделай автономно <task>» is the same word for one task (user 23.12.2026), up to the target and the stand: production waits for the user's own word. The session does the task itself by `SKILL.md`, and the four lines above decide wherever it would ask:

- the state file is the task file: `series.py on <task file>` as soon as step 2 of `SKILL.md` has written it;
- a behaviour example marked `guess` is line 3, or line 1 where the card keeps such a choice for the user: by line 3 build your recommendation and replace the mark with `decided <date>`;
- line 1 puts the task aside, with everything done that does not need the answer;
- `series.py off` once `../ship-task/SKILL.md` has nothing left to do without the user (the comment, the column and the timer included), or the task is put aside. Then its page, `python3 ../../projects/audit.py --mr <iid> --html ~/.workflow/log/<project>-<key>.html --open` (GitLab), and the report, with the list from `## Decided without the user` and the question if there is one.

## 1. Plan

The task file (step 2 of `SKILL.md`) gets two sections:

- `## Series`: one line per item: its name, its files, `after: <item>` when it builds on what that item makes, its status (`todo`, `in work`, `MR !N`, `merged`, `paused: <reason>`, `blocked: <question>`, `skipped`);
- `## Rules`: what every item follows: where shared code goes, names, what is out of scope, how far an item goes.

The items come from the user's list, the task, or a report the task produced (a duplicate finder's output, an audit). The hub reads only what names the items: the list, page paths, routes, sizes. An item's files are the page, block, route or server module it changes, found by searching the code for the names in the item. Files every item adds a few lines to (shared styles, docs, a list of types or routes) are left out. An item's code, tests and mockup are read by that item's subagent, so the hub's context lasts the whole series. Done when every item has a line, Rules holds every convention known so far, and the user got the list as one stage line; then go on to step 2 without waiting.

### How many at once

`python3 ../../services/lanes.py '<the card's check command>'`, run from the main folder before the first item starts, prints `Room: N` and the seconds the check took. N is how many items run side by side in this series; it comes from this measurement of the computer, not from your estimate. The script leaves half of the computer to the user and never prints more than three. No check command in the card: the project's test, lint and build commands joined. `Room: 0`: one item at a time.

An item may start when fewer than N are running and no running item shares a file with it or is named in its `after:`. Several may: the one that most others wait for. Before each start next to a running item, run the script again with those seconds as the second argument: `Room: 0` now means the computer is out of room, overheated or 1.5 times slower than before the series, and the item waits for the next report. Nothing is running: the next item starts without asking the script.

A test that fails while another item runs and passes alone: the rest of the series goes one item at a time.

Done when N and the seconds are in the task file and the user got one line: how many run at once, which start now, which wait and for what.

## 2. Item

The hub writes no item's code itself, a small one included: its context has to last the whole series. One `general-purpose` subagent per item, on the session's model, in the background; which and how many run at once is in "How many at once" above. Its brief, in English:

- the task file's path, the item's line and the whole Rules section;
- work by `SKILL.md`, steps 3–8, and `../ship-task/SKILL.md` for this item alone: its own branch from `origin/<target>`, its own MR; ship-task steps 5–6 (tracker comment, column) only when the item is its own tracker task;
- an item that is its own tracker task: its timer first, then its estimate field when it is empty, both as in step 2 of `SKILL.md`; for any other item the hub keeps the series task's timer running;
- the items running beside it, with their files: leave those files alone, take a dev server port of your own; the target moved while you worked: take it in and run the check command again before the merge;
- the section "Without the user" above, in full: the user has answered already, so its lines decide. A question under its line 1: finish what does not need the answer, put the item aside as that line says, and return the question;
- run the review and browser-check subagents the steps call for;
- when a stage ends (tests on the old code, the code, a review, the browser check, the MR) 20 minutes or more after the start or your last message: one line by `SendMessage` to `main`: what is finished, what runs now, what is left;
- return at most 12 lines: MR link and whether it is merged, what was done in three lines, new conventions for later items, decisions taken without the user, questions, Not verified.

While it runs, the hub answers the user and passes each stage line on as one line: the item, the minutes it has run, the stage, and about how long is left, judged by the earlier items of the series. Without it the user sits through 40–70 silent minutes and has to ask (user 22.12.2026). Done when the report is back.

## 3. Report

The hub writes the report into the task file: the item's status, new conventions into Rules, decisions into `## Decided without the user`, questions into Questions. One line to the user: item, MR, merged or waiting, which item starts next and about how long it takes. A word from the user ("стоп", "пропусти", "выноси иначе") goes into the item lines or Rules before the next item starts. `python3 ../../projects/audit.py --mr <iid>` (GitLab), run by the hub: the report is the subagent's word, the audit reads the host, the tracker and the review transcripts. A step it finds missing goes back to the same subagent. Done when the task file matches the report and the user's last word, and the audit exits 0 or its finding is in the item's line with a reason.

## 4. Next

After each report, start every `todo` item that "How many at once" allows, each from a fresh `origin/<target>`, so it sees the code earlier items moved. An MR still waiting for the user, a `paused` or a `blocked` item holds its files like a running one: only items that touch none of them start; when none is left, the series pauses with one line saying what it waits for. Go back to step 2.

An item that cannot be merged cleanly (a red check whose cause is in the item, a review finding without a safe fix, a merge call "would not merge") does not stop the series: the user is probably away while it runs (user 23.12.2026). The item's subagent commits what is done, pushes the branch to origin, leaves the MR a draft with auto-merge off, and writes in the item's tracker task why it is paused and what is needed to go on (no task of its own: in the MR); the task file gets the state, what was tried and the next step. The task leaves In progress for the board's hold column, or for the waiting column when it waits for a person's answer (`SKILL.md`, step 5). The item becomes `paused: <reason>` and the next one starts.

A stop from the user ("останавливаемся после следующего", "стоп"): the items already running finish (merge, stand, comment, column); nothing else starts, neither the next item nor follow-up work agreed earlier in the series (a speed-up, a tooling task), until the user gives a new task (user 15.12.2026). Once those items have shipped, the series is closed, and so it is when its last item ships: the hub moves the facts a later task needs (servers, routes, conventions) into the project card, deletes its state file, and tells the user in one line; the items left stay in the tracker, and the next work is taken from there (user 17.12.2026).

## 5. End

Every item is `merged`, `paused`, `blocked` or `skipped`. `python3 ../../projects/audit.py --since <start of the series> --html ~/.workflow/log/<project>.html --open` opens the page where the user sees, per MR, what was done by the standard and what was not. A final stage line gives its count, names each MR that is not clean with the reason, and lists the items with their MRs, the reasons of the paused ones, what was decided without the user and the open questions. When the series is one tracker task, its comment and column go once, per `../ship-task/SKILL.md`, steps 5–6, after the last merge is on the stand.

## Queue

A queue is a series of separate tracker tasks the user named once: by keys («очередь на сегодня», then the keys) or as the backlog («бери по приоритету»). Naming a task there is the go-ahead for it: assignee, column, branch, code. It runs by steps 1–5 in batches (below), with these differences:

- the state file is `~/.workflow/tasks/<project>/queue-<YYYY-MM-DD>.md`; each item has its own task file and timer;
- named by keys: the items keep the user's order, only the user adds to it, and a finding filed along the way waits in the tracker. Named as the backlog: highest priority first, and a finding joins the next batch by its priority;
- it holds this project's tasks: a task of another project is named to the user at the start, with the folder to run it in;
- the In progress column holds only what is being worked on: an item goes merge, stand, comment, column before its place is taken by the next one;
- an item that needs the user becomes `blocked: <question>`, one that cannot be merged cleanly becomes `paused: <reason>` (step 4), and the next one starts. The questions reach the user together, up to five, once nothing else can start.

### Batch

A batch goes the whole way before the next one is picked: to production where the card has a "Release", else to the stand. Tasks that stop on the stand pile up there until the user remembers to ask for a release (user 22.12.2026).

1. **Pick.** Read the answers to the questions asked earlier, in the waiting column too (`SKILL.md`, step 5): an answer brings its task back. Then take up to ten open tasks from the top of the queue. Tasks about the same place or the same files make one item: one branch, one MR, a comment and a column for each task. A task that waits for another person's decision gets its question now (`SKILL.md`, step 5) and stays out until the answer. Done when every task looked at is in the batch or has its reason beside it.
2. **Show.** One list to the user: per task, what people will see; who was asked and what; what stays out. The list informs and the work starts at once: the release came with the start of the queue. An item with a migration that rewrites or drops data becomes `blocked` before its merge into the target, or the next release would carry it to production.
3. **Items**, by steps 2–4 above.
4. **Release**, once every item is checked on the stand or out of the batch, by the card's "Release". `git log origin/<production branch>..origin/<target>` first: a commit from outside the batch is named to the user in the line that announces the release, and a fault seen on the stand is fixed or reverted. Nothing is merged into the target from that list until the release is proved.
5. **Close.** Open each task's place on production, then its comment, time and column by the card. Report: what is on production, who was asked and who answered, what stayed out and why. Then pick the next batch.

A fault that loses requests or data right now does not wait for its batch: on the user's word it is released alone.

Done when no open task of the queue is left outside `paused`, `blocked` or `skipped`, every batch is closed, and the user got one list: what is on production or on the stand, and what waits for whom and why.
