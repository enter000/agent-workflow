# Series

A series is a task whose items ship separately, each on its own branch and MR: the pages of a refactor, the blocks of a redesign, the stages of a feature. The session that runs it is the hub: it keeps the plan and the reports, and a fresh subagent does each item. What links the items (where shared code goes, naming, what an item leaves alone) lives in the task file, so every fresh subagent reads it and no compaction loses it.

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

One `general-purpose` subagent per item, on the session's model, in the background; which and how many run at once is in "How many at once" above. Its brief, in English:

- the task file's path, the item's line and the whole Rules section;
- work by `SKILL.md`, steps 3–8, and `../ship-task/SKILL.md` for this item alone: its own branch from `origin/<target>`, its own MR; ship-task steps 5–6 (tracker comment, column) only when the item is its own tracker task;
- an item that is its own tracker task: its timer first, then its estimate field when it is empty, both as in step 2 of `SKILL.md`; for any other item the hub keeps the series task's timer running;
- the items running beside it, with their files: leave those files alone, take a dev server port of your own; the target moved while you worked: take it in and run the check command again before the merge;
- a question only the user can answer: stop before the step that needs it, finish what does not, and return the question;
- run the review and browser-check subagents the steps call for;
- when a stage ends (tests on the old code, the code, a review, the browser check, the MR) 20 minutes or more after the start or your last message: one line by `SendMessage` to `main`: what is finished, what runs now, what is left;
- return at most 12 lines: MR link and whether it is merged, what was done in three lines, new conventions for later items, questions, Not verified.

While it runs, the hub answers the user and passes each stage line on as one line: the item, the minutes it has run, the stage, and about how long is left, judged by the earlier items of the series. Without it the user sits through 40–70 silent minutes and has to ask (user 22.12.2026). Done when the report is back.

## 3. Report

The hub writes the report into the task file: the item's status, new conventions into Rules, questions into Questions. One line to the user: item, MR, merged or waiting, which item starts next and about how long it takes, the question if any. A word from the user ("стоп", "пропусти", "выноси иначе") goes into the item lines or Rules before the next item starts. `python3 ../../projects/audit.py --mr <iid>` (GitLab), run by the hub: the report is the subagent's word, the audit reads the host, the tracker and the review transcripts. A step it finds missing goes back to the same subagent. Done when the task file matches the report and the user's last word, and the audit exits 0 or its finding is in the item's line with a reason.

## 4. Next

After each report, start every `todo` item that "How many at once" allows, each from a fresh `origin/<target>`, so it sees the code earlier items moved. An MR still waiting for the user, a `paused` or a `blocked` item holds its files like a running one: only items that touch none of them start; when none is left, the series pauses with one line saying what it waits for. Go back to step 2.

An item that cannot be merged cleanly (a red check whose cause is in the item, a review finding without a safe fix, a merge call "would not merge") does not stop the series: the user is probably away while it runs (user 23.12.2026). The item's subagent commits what is done, pushes the branch to origin, leaves the MR a draft with auto-merge off, and writes in the item's tracker task why it is paused and what is needed to go on (no task of its own: in the MR); the task file gets the state, what was tried and the next step. The task leaves In progress for the board's hold column, or for the waiting column when it waits for a person's answer (`SKILL.md`, step 5). The item becomes `paused: <reason>` and the next one starts.

A stop from the user ("останавливаемся после следующего", "стоп"): the items already running finish (merge, stand, comment, column); nothing else starts, neither the next item nor follow-up work agreed earlier in the series (a speed-up, a tooling task), until the user gives a new task (user 15.12.2026). Once those items have shipped, the series is closed, and so it is when its last item ships: the hub moves the facts a later task needs (servers, routes, conventions) into the project card, deletes its state file, and tells the user in one line; the items left stay in the tracker, and the next work is taken from there (user 17.12.2026).

## 5. End

Every item is `merged`, `paused`, `blocked` or `skipped`. `python3 ../../projects/audit.py --since <start of the series> --html ~/.workflow/log/<project>.html --open` opens the page where the user sees, per MR, what was done by the standard and what was not. A final stage line gives its count, names each MR that is not clean with the reason, and lists the items with their MRs, the reasons of the paused ones and open questions. When the series is one tracker task, its comment and column go once, per `../ship-task/SKILL.md`, steps 5–6, after the last merge is on the stand.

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
2. **Show.** One list to the user: per task, what people will see; who was asked and what; what stays out. With a "Release" in the card it ends with one question: take this batch to production once it is checked on the stand? The work starts at once, only the release needs the yes. The yes covers the release and the closing of the listed tasks. A separate yes is needed for a task added later that the user did not name, a migration that rewrites or drops data, and an item whose merge call is "would not merge".
3. **Items**, by steps 2–4 above.
4. **Release**, once every item is checked on the stand or out of the batch, by the card's "Release". `git log origin/<production branch>..origin/<target>` first: a commit from outside the batch is named to the user in the line that announces the release, and a fault seen on the stand is fixed or reverted. Nothing is merged into the target from that list until the release is proved. No yes yet: ask again, start the next batch, and the release takes both.
5. **Close.** Open each task's place on production, then its comment, time and column by the card. Report: what is on production, who was asked and who answered, what stayed out and why. Then pick the next batch.

A fault that loses requests or data right now does not wait for its batch: on the user's word it is released alone.

Done when no open task of the queue is left outside `paused`, `blocked` or `skipped`, every batch is closed, and the user got one list: what is on production or on the stand, and what waits for whom and why.
