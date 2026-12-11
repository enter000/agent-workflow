# self-check

A Stop hook for Claude Code. When the agent ends a turn with questions to the user or with items it "did not check", the hook sends it back once to check them itself. The agent opens every source that could settle each item: the task with its history and comments, the design, the spec, the code, the stand, a local run, logs. The user then gets only what no source settles. A log keeps each firing next to the reply that followed it, so a weekly review shows what the self-check changed and where the agent's instructions need a sharper rule.

## How it works

1. **Trigger.** When a turn ends, `hooks/check-before-asking.py` reads the agent's last message and looks for two things:
   - a "not checked" phrase: «не проверял», «не проверено», «не смотрел», «не открывал», «не сверял», «не запускал» and their forms, or "not checked", "not verified", "didn't check / look / verify". «ничего не проверял» does not count;
   - a round of questions: a numbered or bulleted line with a `?`, or a heading or bold line that starts with «Вопрос».

   Code blocks, quoted text («…», "…", `` `…` ``) and question marks inside URLs are ignored, so a quoted question or a link with a query string does not fire it.
2. **One block.** If something is found, the hook blocks the end of the turn (`"decision": "block"`). Its reason tells the agent to check every question and every "not checked" item now. The agent keeps only what only the user has: a preference or a business decision no source settles, an access, an action by hand, or the word for a step that cannot be taken back (a merge, a deletion, a publication). Then it replies briefly with what changed. The reason quotes up to five of the fragments that fired the hook, so the agent sees what caught it.
3. **Then it lets go.** On the continuation Claude Code sets `stop_hook_active`. The hook writes the new reply to the log and lets the turn end, so it never blocks twice in a row.
4. **Silent in scripts.** Under `claude -p` / `--print` the hook does nothing: there the reply after the self-check would replace the answer the calling script reads.
5. **Weekly nudge.** If a week has passed since the last review (or since the first firing) and there was no nudge today, the block reason also asks the agent to end its reply with «Самопроверки не разбирались с <date>: скажи «разбери самопроверки»».

## The log

`~/.claude/check-before-asking.jsonl`, or the path in `CHECK_BEFORE_ASKING_LOG`. It sits outside the plugin folder because a plugin update replaces that folder. One JSON line per event:

| `event` | Written when | Holds |
|---|---|---|
| `fired` | the hook blocked a turn | `triggers`: the fragments that fired it |
| `after` | the reply after the self-check | `text`: its first 600 characters |
| `nudge` | the weekly line was added | — |
| `review` | a review was marked done | — |

Each line also has `time`, `session` and `cwd`.

## The review

`hooks/review_check_before_asking.py`:

```
python3 review_check_before_asking.py                firings since the last review: count per day, each with its triggers and the reply after it
python3 review_check_before_asking.py --all          the same over the whole log
python3 review_check_before_asking.py --corrections  the user's messages since the last review, each after the end of the agent's reply before it, written to a temp file
python3 review_check_before_asking.py --done         mark the review done; the weekly nudge counts from here
```

`--corrections` reads the session transcripts in `~/.claude/projects/`. It catches what the hook cannot see: replies where the user had to correct the agent although it asked nothing.

The review itself is a procedure for the agent. The plugin cannot add standing instructions, so to run it on «разбери самопроверки», put it in `~/.claude/CLAUDE.md`:

1. Run `review_check_before_asking.py`: the firings since the last review and what each self-check changed.
2. Run it with `--corrections`. A subagent reads the file and returns the messages where the user corrected the agent's work (did something other than asked, missed what the user had said, had to redo it), each with its quote and project. A question, a new request or an answer to the agent's question is not a correction.
3. Group the firings where the self-check changed something, and the corrections, by the kind of miss: a check the agent could have run, a source that held the answer, a claim a run overturned, a request done otherwise than asked. Count cases per kind per day and compare with the previous review.
4. For each kind that repeats, find the step of a skill, a CLAUDE.md rule or a project instruction where the miss is made, and draft a sharper completion criterion for that step. A kind still frequent after such an edit needs a change to another step, not a reworded line.
5. Show the user the list «miss — how many times — step — new wording» and make the edits after their «да».
6. Run the script with `--done`.

The author also counts, per task, the messages where the user had to steer the agent, the share of tasks returned from QA and the cost per task, and keeps that line week to week. That step depends on a tracking source of one's own and is not part of the plugin.

## Install

As a plugin, without the rest of `agent-workflow`:

```
/plugin marketplace add enter000/agent-workflow
/plugin install self-check@agent-workflow
```

By hand: copy `hooks/` anywhere and add a Stop hook to `~/.claude/settings.json`:

```json
"hooks": {
  "Stop": [
    { "hooks": [ { "type": "command", "command": "python3 /path/to/hooks/check-before-asking.py", "timeout": 10 } ] }
  ]
}
```

Use one of the two, not both: with both installed, every firing is logged twice.

It needs `python3` and `ps`; it was built and tested on macOS. The patterns are Russian and English; for another language, extend `NOT_CHECKED` and `QUESTION_ROUND` in the hook.

## Tests

```
python3 hooks/test_check_before_asking.py
python3 hooks/test_review_check_before_asking.py
```
