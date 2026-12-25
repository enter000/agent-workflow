# Series

A series is a task whose items ship separately, each on its own branch and MR: the pages of a refactor, the blocks of a redesign, the stages of a feature. The session that runs it is the hub: it passes work on, and a fresh subagent, the lead, does each item. What links the items (where shared code goes, naming, what an item leaves alone) lives in the task file, so every fresh subagent reads it and no compaction loses it.

## Hub

The hub holds the list, the order and the user's answers. Agents with a clean context do the rest, a small item, the backlog and the release included (user 25.12.2026). Its context has to last the whole series: on the night of 24–25.12.2026 a hub that read, searched and released by itself was compacted twice.

| Role | Does | Starts |
|---|---|---|
| hub: the main chat | the state file, which item starts, `lanes.py`, `audit.py`, the user's questions | leads and one-off agents |
| lead: one per item | the whole item by `SKILL.md`, from its task mark to its comment | helpers, at most three at a time |
| helper: `reviewer`, `verifier`, `browser`, `editor`, a search | one job, one report | nothing; the review skill of `reviewer` runs its own |

Handed over to a one-off agent, each with a brief as short as a lead's: reading the backlog and laying the batch out in the state file ("Batch", step 1); the release, the look at production and the closing of its tasks ("Batch", steps 4–5). A question of the user's that needs the code, the tracker or a log goes to the lead of that item by `SendMessage`, a finished lead included, for its context is still there; no such lead: to a new agent. The hub passes the answer on in a few lines.

`python3 ../../hooks/series.py on <state file> --hub` before the first item. It works as in `SKILL.md`, "Without the user", and it also refuses the hub project files and the browser; its agents are not touched. `series.py stop` the moment the user stops the series (step 4). `series.py off` when nothing else can start and at the end; the questions go to the user once, together, after that.

The role belongs to the state file, not to the chat. A session that carried one task becomes a hub by the command above, and a hub returns to one task by `series.py on <task file>`: the last call wins, and the task in hand is finished or becomes an item first. A new chat, after `/clear` too, knows nothing of the series: «продолжай очередь» there means the newest `queue-*.md` of the project's tasks folder, or the task file with a `## Series`; read it, look up what its running items reached (branch, MR, their own files), and give the command again.

## Without the user

The four lines of `SKILL.md`, "Without the user", decide here too, with two differences:

- starting the series is the user's word for all of it (user 23.12.2026): every item's branch, MR, merge into the target, comment and column, the next item, the next batch and, where the card has a "Release", each batch's release;
- an item that line 1 puts aside becomes `blocked: <question>`, and the next one starts. Decisions stay in the item's own file; the hub reads that section of each file for the final report.

A stop is a stop only in so many words (step 4).

## 1. Plan

The task file (step 2 of `SKILL.md`) gets two sections:

- `## Series`: one line per item: its name, its files, `after: <item>` when it builds on what that item makes, its status (`todo`, `in work`, `MR !N`, `merged`, `paused: <reason>`, `blocked: <question>`, `skipped`);
- `## Rules`: what every item follows: where shared code goes, names, what is out of scope, how far an item goes.

The items come from the user's list, the task, or a report the task produced (a duplicate finder's output, an audit). The hub reads only what names the items: the list, page paths, routes, sizes; a list longer than that is laid out by a one-off agent. An item's files are the page, block, route or server module it changes, found by searching the code for the names in the item. Files every item adds a few lines to (shared styles, docs, a list of types or routes) are left out. An item's code, tests and mockup are read by that item's lead. Done when every item has a line, Rules holds every convention known so far, and the user got the list as one stage line; then go on to step 2 without waiting.

### How many at once

`python3 ../../services/lanes.py '<the card's check command>'`, run from the main folder before the first item starts, prints `Room: N` and the seconds the check took. N is how many items run side by side in this series; it comes from this measurement of the computer, not from your estimate. The script leaves half of the computer to the user and never prints more than three. No check command in the card: the project's test, lint and build commands joined. `Room: 0`: one item at a time.

An item may start when fewer than N are running and no running item shares a file with it or is named in its `after:`. Several may: the one that most others wait for. Before each start next to a running item, run the script again with those seconds as the second argument: `Room: 0` now means the computer is out of room, overheated or 1.5 times slower than before the series, and the item waits for the next report. Nothing is running: the next item starts without asking the script.

### Deadline

"До 11 утра" is a deadline: the next such hour by the local clock. By then everything started has shipped or is put aside, nothing runs and the report is on the screen (user 25.12.2026).

`python3 ../../services/pace.py --until 11:00 --release <minutes the earlier releases took>` counts the hours back from it: the report, the release, the last merge. Write them under `## Deadline` in the state file. A card without a "Release": `--release` is the deploy to the stand.

Run it again before every start: it names the biggest estimate that still fits, and that number decides, not your feeling of time. The items left in the list get their estimates in one go (`estimate` skill, "One task", steps 1-3) as soon as the deadline is named, and are written next to them. Every item that fits is started, the biggest first, as many side by side as the computer takes; the last ones to start are the smallest.

An item that runs out of time costs little: it is put aside and the next series goes on from its branch, while an idle morning is lost (night of 25.12.2026: 34 items took 25.2 h against 24.6 h estimated, 29 of them no more than 1.5 of their estimate; both series still stopped starting items two hours before the deadline and were done an hour and a half early).

An item not ready at the last merge is put aside as a paused one (step 4). The hub may be waiting for a lead with no eye on the clock, so it sets itself two one-shot alarms with `CronCreate`, at the last merge and at the report, each naming the state file and `## Deadline`; the work ends earlier: `CronDelete` both. The user gets one line: until when it works, when the last item starts, and that two alarms in this chat remind the agent to wind up.

A test that fails while another item runs and passes alone: the rest of the series goes one item at a time.

Done when N and the seconds are in the task file and the user got one line: how many run at once, which start now, which wait and for what.

## 2. Item

One `general-purpose` subagent per item, the lead, on the session's model, in the background; which and how many run at once is in "How many at once" above. Its brief, in English, is these lines and nothing retold from the files:

- the item: its tracker task or its line in the state file, and the state file's path, whose `## Rules` it follows;
- "Work by `<path>/skills/task/series.md`, section "Lead", first";
- the items running beside it, with their files;
- what the user said about this item that no file holds.

The call's `description` is what the user reads in the list of running agents: the item's number and what changes for people, in the user's language, up to 80 characters («PROJ-12: новая шапка и форма заявки на последнем экране»).

An item of several pages or blocks, or a lead that was compacted before its code was finished, goes to two leads in turn: the first writes the code (steps 1–6 of `SKILL.md`) and leaves everything the second needs in the item's file, a fresh one checks and ships it.

### Lead

- You carry one item whole: `SKILL.md`, steps 2–8, and `../ship-task/SKILL.md`, on its own branch from `origin/<target>`, with its own MR. "Without the user" there decides for you; `series.py` is the hub's. Steps 5–6 of ship-task (tracker comment, column), the task mark and the estimate field only when the item is its own tracker task; for any other item the hub keeps the series task's mark on.
- Your record is the item's task file; without a tracker task of its own, `~/.workflow/tasks/<project>/<series id>-<item>.md`. Everything the user or a later agent may ask about goes there: decisions, questions, checks, Not verified.
- Leave the files of the items running beside you alone and take a dev server port of your own. The target moved while you worked: take it in and run the check command again before the merge.
- Start the helpers the steps call for, at most three at a time; another lead is never one of them.
- The `description` of every Bash and Agent call is in the user's language and says what it does for the item («Проверяю форму в Safari»): the list of running agents shows the last one under your name.
- Keep stages in your item's file. `SendMessage` to `main` before your report only when another item waits for what you have just merged: each message wakes the hub and stays in its context.
- Return three lines: the MR link and whether it is merged; the question for the user, or none; the convention later items must follow, or none.

While it runs, the hub waits for the report and answers the user. The user follows the leads in the list of running agents (`hooks/agent-rows.tsx`): the task, its minutes, the last command. An agent that makes no tool call for 15 minutes gets its row marked, and the hub one message with what to do about it; until then nothing about a running lead enters the hub's context (user 25.12.2026: stage messages from three leads woke it four times in half an hour). Asked how it goes: `pace.py` (above, "Deadline") gives each lead's minutes, last commands and silence, and the earlier leads' times for what is left. Done when the three lines are back.

## 3. Report

The hub writes the item's status, the new convention (into Rules) and the question into the state file. One line to the user: item, MR, merged or waiting, which item starts next and about how long it takes. A word from the user ("стоп", "пропусти", "выноси иначе") goes into the item lines or Rules before the next item starts. `python3 ../../projects/audit.py --mr <iid>` (GitLab), run by the hub: the report is the lead's word, the audit reads the host, the tracker and the review transcripts. A step it finds missing goes back to the same lead. Done when the state file matches the report and the user's last word, and the audit exits 0 or its finding is in the item's line with a reason.

## 4. Next

After each report, start every `todo` item that "How many at once" allows, each from a fresh `origin/<target>`, so it sees the code earlier items moved. An MR still waiting for the user, a `paused` or a `blocked` item holds its files like a running one: only items that touch none of them start; when none is left, the series pauses with one line saying what it waits for. Go back to step 2.

An item that cannot be merged cleanly (a red check whose cause is in the item, a review finding without a safe fix, a merge call "would not merge") does not stop the series: the user is probably away while it runs (user 23.12.2026). The item's lead commits what is done, pushes the branch to origin, leaves the MR a draft with auto-merge off, and writes in the item's tracker task why it is paused and what is needed to go on (no task of its own: in the MR); the task file gets the state, what was tried and the next step. The task leaves In progress for the board's hold column, or for the waiting column when it waits for a person's answer (`SKILL.md`, step 5). The item becomes `paused: <reason>` and the next one starts.

A stop from the user ("останавливаемся после следующего", "стоп", "останавливаем всё"): `series.py stop` first, before the answer; from then on the hook refuses a new lead, after a compaction too. The items already running finish (merge, stand, comment, column); nothing else starts, neither the next item, nor a release, nor follow-up work agreed earlier in the series (a speed-up, a tooling task), until the user gives a new task (user 15.12.2026). The answer names the items still finishing; what then waits on the stand for a release goes into the last report, as a question.

Only words like "бросай прямо сейчас", "прерви их" cut the running items short. The hub sends each lead by `SendMessage`: finish the command you are in, commit, push the branch, leave the MR a draft, write the state and the next step into your file, return. A merge, a release or a migration under way is carried to its end. `TaskStop` is for a lead that does not answer: its worktree and commits stay, and a later `SendMessage` continues it with its whole history. Such an item is `paused: stopped by the user`. Once those items have shipped, the series is closed, and so it is when its last item ships: the hub moves the facts a later task needs (servers, routes, conventions) into the project card, deletes its state file, and tells the user in one line; the items left stay in the tracker, and the next work is taken from there (user 17.12.2026).

## 5. End

Every item is `merged`, `paused`, `blocked` or `skipped`. `python3 ../../projects/audit.py --since <start of the series> --html ~/.workflow/log/<project>.html --open` opens the page where the user sees, per MR, what was done by the standard and what was not. The final report is the last message of the series, for someone who has just opened the computer and remembers none of it (user 25.12.2026). What it says is checked before it is sent. In this order:

1. **Done**: how many tasks are on production or on the stand, the main ones in plain words, each MR the page does not call clean with the reason;
2. **Did not work out**: each paused or blocked task, why, where it stands now; what was left in the queue as a number;
3. **Asked**: who was asked what, with the link to the comment;
4. **Needed from the user**: only what line 1 of "Without the user" leaves, up to five, each one written in its task already; here one line each, with what people will see, the recommendation and the link. Nothing needed: say so;
5. **Decided without the user**: the choices people will see (`sed -n '/^## Decided without the user/,/^## /p'` over the items' files), the rest by a link to the files.

When the series is one tracker task, its comment and column go once, per `../ship-task/SKILL.md`, steps 5–6, after the last merge is on the stand.

## Queue

A queue is a series of separate tracker tasks the user named once: by keys («очередь на сегодня», then the keys) or as the backlog («бери по приоритету»). Naming a task there is the go-ahead for it: assignee, column, branch, code. It runs by steps 1–5 in batches (below), with these differences:

- the state file is `~/.workflow/tasks/<project>/queue-<YYYY-MM-DD>.md`; each item has its own task file and task mark;
- named by keys: the items keep the user's order, only the user adds to it, and a finding filed along the way waits in the tracker. Named as the backlog: highest priority first, and a finding joins the next batch by its priority;
- it holds this project's tasks: a task of another project is named to the user at the start, with the folder to run it in;
- the In progress column holds only what is being worked on: an item goes merge, stand, comment, column before its place is taken by the next one;
- an item that needs the user becomes `blocked: <question>`, one that cannot be merged cleanly becomes `paused: <reason>` (step 4), and the next one starts. The questions reach the user together, up to five, once nothing else can start.

### Batch

A batch goes the whole way before the next one is picked: to production where the card has a "Release", else to the stand. Tasks that stop on the stand pile up there until the user remembers to ask for a release (user 22.12.2026). A card with `Batch: no limit` has no release to wait for: its queue runs on, the next task starts as soon as "How many at once" has room, and the tasks are read and closed in tens.

1. **Pick.** Read the answers to the questions asked earlier, in the waiting column too (`SKILL.md`, step 5): an answer brings its task back. Then take open tasks from the top of the queue, as many as the card's "Release", "Batch", says; no line there: ten. Tasks about the same place or the same files make one item: one branch, one MR, a comment and a column for each task. A task that waits for another person's decision gets its question now (`SKILL.md`, step 5) and stays out until the answer. Done when every task looked at is in the batch or has its reason beside it.
2. **Show.** One list to the user: per task, what people will see; who was asked and what; what stays out. The list informs and the work starts at once: the release came with the start of the queue. An item with a migration that rewrites or drops data becomes `blocked` before its merge into the target, or the next release would carry it to production.
3. **Items**, by steps 2–4 above.
4. **Release**, once every item is checked on the stand or out of the batch, by the card's "Release". `git log origin/<production branch>..origin/<target>` first: a commit from outside the batch is named to the user in the line that announces the release, and a fault seen on the stand is fixed or reverted. Nothing is merged into the target from that list until the release is proved.
5. **Close.** Open each task's place on production, then its comment, time and column by the card. Report: what is on production, who was asked and who answered, what stayed out and why. Then pick the next batch.

A fault that loses requests or data right now does not wait for its batch: on the user's word it is released alone.

Done when no open task of the queue is left outside `paused`, `blocked` or `skipped`, every batch is closed, and the user got one list: what is on production or on the stand, and what waits for whom and why.
