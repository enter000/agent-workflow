# Series

A series is a task whose items ship separately, each on its own branch and MR: the pages of a refactor, the blocks of a redesign, the stages of a feature. The session that runs it is the hub: it keeps the plan and the reports, and a fresh subagent does each item. What links the items (where shared code goes, naming, what an item leaves alone) lives in the task file, so every fresh subagent reads it and no compaction loses it.

## 1. Plan

The task file (step 2 of `SKILL.md`) gets two sections:

- `## Series`: one line per item: its name, its files, `after: <item>` when it builds on what that item makes, its status (`todo`, `in work`, `MR !N`, `merged`, `blocked: <question>`, `skipped`);
- `## Rules`: what every item follows: where shared code goes, names, what is out of scope, how far an item goes.

The items come from the user's list, the task, or a report the task produced (a duplicate finder's output, an audit). The hub reads only what names the items: the list, page paths, routes, sizes. An item's files are the page, block, route or server module it changes, found by searching the code for the names in the item. Files every item adds a few lines to (shared styles, docs, a list of types or routes) are left out. An item's code, tests and mockup are read by that item's subagent, so the hub's context lasts the whole series. Done when every item has a line, Rules holds every convention known so far, and the user got the list as one stage line; then go on to step 2 without waiting.

### How many at once

`python3 ../../services/lanes.py '<the card's check command>'`, run from the main folder before the first item starts, prints `Room: N` and the seconds the check took. N is how many items run side by side in this series; it comes from this measurement of the computer, not from your estimate. The script leaves half of the computer to the user and never prints more than three. No check command in the card: the project's test, lint and build commands joined. `Room: 0`: one item at a time.

An item may start when fewer than N are running and no running item shares a file with it or is named in its `after:`. Several may: the one that most others wait for. Before each start next to a running item, run the script again with those seconds as the second argument: `Room: 0` now means the computer is out of room, overheated or 1.5 times slower than before the series, and the item waits for the next report. Nothing is running: the next item starts without asking the script.

A test that fails while another item runs and passes alone: the rest of the series goes one item at a time.

Done when N and the seconds are in the task file and the user got one line: how many run at once, which start now, which wait and for what.

## 2. Item

One `general-purpose` subagent per item, on the session's model, in the background; which and how many run at once is in "How many at once" above. Its brief, in English:

- the task file's path, the item's line and the whole Rules section;
- work by `SKILL.md`, steps 3–8, and `../ship-task/SKILL.md` for this item alone: its own branch from `origin/<target>`, its own MR; ship-task steps 5–6 (tracker comment, column) only when the item is its own tracker task;
- an item that is its own tracker task: its timer first, as at the start of step 2 of `SKILL.md`; for any other item the hub keeps the series task's timer running;
- the items running beside it, with their files: leave those files alone, take a dev server port of your own; the target moved while you worked: take it in and run the check command again before the merge;
- a question only the user can answer: stop before the step that needs it, finish what does not, and return the question;
- run the review and browser-check subagents the steps call for;
- when a stage ends (tests on the old code, the code, a review, the browser check, the MR) 20 minutes or more after the start or your last message: one line by `SendMessage` to `main`: what is finished, what runs now, what is left;
- return at most 12 lines: MR link and whether it is merged, what was done in three lines, new conventions for later items, questions, Not verified.

While it runs, the hub answers the user and passes each stage line on as one line: the item, the minutes it has run, the stage, and about how long is left, judged by the earlier items of the series. Without it the user sits through 40–70 silent minutes and has to ask (user 22.12.2026). Done when the report is back.

## 3. Report

The hub writes the report into the task file: the item's status, new conventions into Rules, questions into Questions. One line to the user: item, MR, merged or waiting, which item starts next and about how long it takes, the question if any. A word from the user ("стоп", "пропусти", "выноси иначе") goes into the item lines or Rules before the next item starts. Done when the task file matches the report and the user's last word.

## 4. Next

After each report, start every `todo` item that "How many at once" allows, each from a fresh `origin/<target>`, so it sees the code earlier items moved. An MR still waiting for the user or a `blocked` item holds its files like a running one: only items that touch none of them start; when none is left, the series pauses with one line saying what it waits for. Go back to step 2.

A stop from the user ("останавливаемся после следующего", "стоп"): the items already running finish (merge, stand, comment, column); nothing else starts, neither the next item nor follow-up work agreed earlier in the series (a speed-up, a tooling task), until the user gives a new task (user 15.12.2026). Once those items have shipped, the series is closed, and so it is when its last item ships: the hub moves the facts a later task needs (servers, routes, conventions) into the project card, deletes its state file, and tells the user in one line; the items left stay in the tracker, and the next work is taken from there (user 17.12.2026).

## 5. End

Every item is `merged`, `blocked` or `skipped`. A final stage line lists the items with their MRs and open questions. When the series is one tracker task, its comment and column go once, per `../ship-task/SKILL.md`, steps 5–6, after the last merge is on the stand.

## Queue

A queue is a series of separate tracker tasks the user named once («очередь на сегодня», then the keys). Naming a task there is the go-ahead for it: assignee, column, branch, code. It runs by steps 1–5, with these differences:

- the state file is `~/.workflow/tasks/<project>/queue-<YYYY-MM-DD>.md`; the items keep the user's order, and each has its own task file and timer;
- it holds this project's tasks: a task of another project is named to the user at the start, with the folder to run it in;
- only the user adds to it: a finding filed along the way waits in the tracker;
- an item that needs the user becomes `blocked: <question>` or stays an open MR, and the next one starts. The questions reach the user together, up to five, once nothing else can start.

Done when every item is on the stand, `blocked`, `skipped` or an open MR, and the user got one list: what is on the stand, and what waits for them and why.
