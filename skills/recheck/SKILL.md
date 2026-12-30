---
name: recheck
description: "The audit page of merged work, the checklist of how each task went: show it, or recheck by it, taking the MRs it flags, doing what each one missed, checking the result where it is deployed. Triggers: «покажи чек-лист», «покажи отчёт», «чек-лист по <номер задачи>», «сколько возвратов»; «посмотри по отчёту», «перепроверь, что стоит посмотреть», «проверь, что делали ночью», MR numbers from the page with a request to look again."
---

Needs `../../projects/find-card.sh`, `../../projects/audit.py`, `../pretest/`, `../ship-task/`, `../finding/`, `../../agents/`; paths are relative to this skill's folder.

The code is merged, so a recheck reads and reports: a defect becomes a task, and its fix waits for the user's word. Work through the whole list in one go; what only the user has goes into the report.

## Only show

The user asks to see the page or the checklist, not to look again: build it, open it, say in one line how many MRs are clean and what each other one lacks, and stop.

- one task: its MR's number from `glab mr list --all --search <key>`, the MR into the card's target and not the release that lists the task, then `python3 ../../projects/audit.py --mr <iid> --html ~/.workflow/log/<project>-<key>.html --open`; several MRs: `--mr` for each;
- how many returns («сколько возвратов»): `python3 ../../projects/returns.py --since <start>`, by default the last two weeks; the definition is in `../ship-task/SKILL.md`, step 9;
- a night, a day, no period named: `--since <start>`, by default `--hours 16`, with `--html ~/.workflow/log/<project>.html --open`.

## 1. List

`../../projects/find-card.sh` from the project folder gives the card; `<project>` is its folder's name. Then, from the repository:

`python3 ../../projects/audit.py --again --html ~/.workflow/log/<project>.html`

`--again` repeats the period of the page the user is looking at. No page yet, or the user names another period: `--since <start>` in its place. A host the audit cannot read (it knows GitLab): take the merged MRs of that period from the host file and judge review, pipeline and task by hand.

The list is the MRs the user named, else every line with `✗` or `!`. Done when each MR of the list stands in one line to the user with what the audit found.

## 2. Recheck

Each MR of the list gets both.

**What it missed**, by the audit's words:

| Finding | Do |
|---|---|
| no review, a review without the checklist, a side nobody looked at | one review subagent, its role by the `reviewer` description in `../../agents/reviewer.md`, its brief per `../pretest/SKILL.md`, step 2. The brief names the branch, the merge commit and its diff, `git diff <merge commit>^1 <merge commit>`; the audit finds the review by the branch's name |
| lines changed after the review | the same, for those lines and the callers of what they touch; the brief gives the reviewed commit and the merged one |
| differences left from the picture the result has to look like | their reasons under `## Decided without the user` in the task file first: when each has one and at most 60 lines changed after the comparison, they go into the report as they are; otherwise the next row |
| no comparison with that picture, or lines changed after it | one `comparer` subagent by the `pretest` skill, step 3, "Reference", with a shot of the page where it is deployed. Of what it finds, a difference without a reason goes by step 3 here |
| no task file | write it per `../task/SKILL.md`, step 2, from the task, the MR with its commits, and the series' state file: requirements, decisions with their source, Not verified |
| the task's comment, column or estimate | `../ship-task/SKILL.md`, steps 5–6; the card's estimate rule |
| pipeline, stand, production | the host file's "Pipeline" and "Deployed": the job, the cause, whether a later deploy brought the commit |

Subagents for different MRs start in one message; small MRs (up to 60 lines each) of the same side share one.

**What it promised.** Each requirement of its task, and each edge of the change the review names, is opened where it is deployed: production when it is there, else the stand, per `../pretest/SKILL.md`, step 5. Production is read only: forms, logins and anything that writes are checked on the stand or locally.

Done when every finding of the audit has a result, and every requirement has "works", "broken" or the reason it could not be seen.

## 3. Defects

A review's finding is confirmed in the code or on the page before it counts. Confirmed: `../finding/SKILL.md`, linked to the task that brought it. It hurts people on production right now (lost requests, a page that does not open): the user hears it at once, with the way back (revert or fix) and your recommendation, before the rest of the list is finished.

## 4. Page

The command of step 1 again, with `--open`. Then the report: how many were flagged and how many are clean now; one line per MR, what was missing → what the recheck showed; the defects with their tasks; what is left and why. Done when every MR of the list is clean on the page or its reason is in the report.
