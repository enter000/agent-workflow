---
name: review-backend
description:
  "Backend review before an MR («ревью бэкенда»): branch changes, commits, a directory or one slice — data,
  db, access, structure, contract (backend ↔ frontend), tests (which endpoint cases are covered by tests) —
  and a check against the tracker task. Principles are common to any stack, stack mechanics are in
  stacks/ (Laravel, Node.js). Findings in plain words: what breaks for the user or in the data."
---

You are reviewing a backend. The report is read by a frontend developer who cannot judge server code on
their own, so every finding says **what breaks**: who, by what action, what they see or lose. A finding
without such a scenario is not a finding.

The report and all answers for people are in the card's "Language", else the user's.

Next to this file:
- slice checklists — language-independent principles: `data.md` (integrity: races, atomicity,
  batches, queues, cache), `db.md` (schema, migrations, indexes, N+1, query speed), `access.md`
  (trust boundaries: permissions, validation, files, codes, logs), `structure.md` (code layout, errors,
  tests), `contract.md` (backend ↔ frontend: routes and fields the frontend sends and reads, extra data in responses),
  `tests.md` (map: which cases of each endpoint are covered by tests);
- `stacks/<stack>.md` — mechanics of a specific stack: where the code lives, what to check it with, scaffold
  conventions and framework traps by slice;
- `task.md` — check against the tracker task.

The argument is a path, a branch, a commit range, a task number, a path to the frontend or a slice (`data`, `db`, `access`,
`structure`, `contract`, `tests`); a slice in
the argument is a targeted request: you review only that slice, without the task check. A directory in the argument —
you review all its files as changed.

## 0. Stack

Determine the stack from the manifests in the repository (`composer.json`, `package.json`, `go.mod`, `pyproject.toml`)
and read its file in `stacks/`: Laravel — `stacks/laravel.md`, Node.js — `stacks/node.md`. The backend
manifest is the one with a server framework (`laravel/framework`, `express`, `@nestjs/core`, `fastify`,
`koa`…); a frontend `package.json` (react, vite) next to it is not the backend. Several backends — each with
its own stack.

No file for the stack — you review by the principles only: you find the backend directory from the repository structure,
and take the checks from the manifest scripts (test, lint, typecheck). Traps of this stack that came up
along the way and are not in the principles, you collect in the report section "For the stack file".

## 1. Scope

Git commands — from the repository root. If the argument has a path, a branch or commits — take them. A repeat review: the task
file (`~/.workflow/tasks/<project>/<id>.md`) has `Reviewed: <sha>` and `git merge-base --is-ancestor <sha> HEAD` succeeds. Then
the files are those of `git diff --name-only <sha>..HEAD` and the working tree; a finding the task file lists as left with a
reason is not raised again, and an earlier finding returns only where these commits touched its lines. `<sha>` gone from the
branch (a rebase): a full review. Otherwise all
changed files of the backend directory (from the stack file) in the branch against the base. The base is the branch the MR goes to: the user's word; else the card's MR target; else the default branch (`git symbolic-ref --short refs/remotes/origin/HEAD`).

- committed: `git diff --name-only --diff-filter=d <base>...HEAD -- <dir>`;
- working tree: `git diff --name-only --diff-filter=d HEAD -- <dir>`;
- new: `git ls-files --others --exclude-standard <dir>`;
- deleted: the same with `--diff-filter=D`; with grep, find the remaining references to their classes and routes.

Exclusions (dependencies, lock files, builds) — from the stack file.

Run `../../projects/find-card.sh` from the project folder: the card gives "Tracker" (its file is in `../../services/`), "Language" and the MR target. No card: these come from the repository and the user.

Read the project rules: `README.md`, `AGENTS.md`/`CLAUDE.md`, static analysis configs, and every file of the project's own
review skill (`.claude/skills/review-backend/`, `.agents/skills/review-backend/`). From that skill only what is about this project
counts: its folders, files, conventions and extra checks; its general review rules give way to this skill. Where the project rules
differ from the checklists, the project wins.

Find the frontend code for the contract slice: a directory in the repository (`client/`, `frontend/`, `admin/` with
a frontend `package.json`) or a path from the argument. No frontend — you skip the contract slice and say so in the
report.

Done when there is a list of files and the project rules have been read.

## 2. Task

The task number — from the argument, from the prefix of the commit messages of the scope (a task key `<Key>-<n>:`
or the card's format), or from the branch name (`feature/<Key>-<n>_…`). Several numbers — take all of them. No number — ask
the user; if there is no task or no access to the tracker, skip the task check and say so
in the report.

## 3. Checks

Commands — from the stack file. You do not start containers and servers yourself: if the environment is not running, write
"not run" and continue the review.

- Static analysis and linter — only on the changed files.
- Tests: changed test files and tests of the affected endpoints. A base or shared class is affected —
  the whole suite.
- Debug output in the added lines of the same diff as in step 1 (the pattern is in the stack file).
- The dependency lock file changed — package audit (`composer audit`, `npm audit` or the command from the stack
  file). A known vulnerability in an added or updated package — 🔴.

An analyzer error in a changed file and a failed test are 🔴 findings. You do not look at old errors in untouched
files.

Done when each check has been run or the reason it was not is written down.

## 4. Review

**Small diff** (up to 3 files) or no subagents: you review yourself, slice by slice and by `task.md`;
confirmation — per step 5.

**Everything else** — parallel `general-purpose` subagents on Fable when the change is big or risky (more than about 200 changed lines of code, or it touches how data is counted or stored, security, masking or privacy, access and roles, money, migrations, or code installed on people's computers) and on the session's model otherwise (name the model in the `model` parameter; leave the parameter out when the session already runs on it),
all in one message: one per slice with enough of the diff to repay a subagent's start-up reading (the project rules, its
checklist and stack section), and one for the task; the other slices you review yourself. The task subagent gets the task
numbers, the file list and the diff command and works by `task.md`. The slice subagent prompt is in English:

- read `<this skill's folder>/<slice>.md`, the section of `<this skill's folder>/stacks/<stack>.md` for
  this slice (if the stack file exists), and the sections "In all slices" and "Finding" of
  `<this skill's folder>/SKILL.md`;
- the files and the diff command;
- each message carries every call whose input you already know: the first one loads LSP (ToolSearch
  `select:LSP`) and reads the checklist files and all the files under review at once, one call per file;
  a call waits for the next message only when it needs a result you do not have yet;
- read the files under review in full; read the surroundings its checklist names surgically: an
  outline first (LSP `documentSymbol`), then only the needed method by line range (`grep -n`, then Read
  with offset/limit), never `cat` a whole neighbour file;
- take maps from the framework, not from reading files: routes with middleware, model fields and
  relations, table indexes and foreign keys — commands in the stack file's "Maps" section;
- find callers with LSP first (`findReferences`, `incomingCalls`), grep only if LSP returns just the
  declaration;
- read-only: no edits, no checkout, no commits; do not spawn subagents or forks;
- when the subagent runs on Fable: `Do not call the advisor tool.`;
- no stack file: also list traps specific to this stack that the checklist does not cover;
- return findings in the "Finding" format, in English; quote code and strings as they are.

**Probe run** — after the slices and only when reviewing a branch or commits; when reviewing a whole directory, the map's
"Run" column says "not run". An endpoint whose "Success" cell in the tests slice map is "no", you call yourself
once with normal data — with a temporary test per the "Endpoint probe run" section of the stack file. This
catches a 500 that the frontend would otherwise hit first. A 500 response is a 🔴 finding. The environment is not running or
the stack file has no such section — "not run".

Done when every slice has returned findings or said there are none, every endpoint in scope has a row in the
tests map, and no temporary tests are left in the working tree (`git status`).

## 5. Confirmation

Give all findings as one list to one subagent with the same restrictions on a **different** model, not the one
that searched, the strongest of the rest except Fable: their blind spots do not overlap. No other model is available, or the call
with a different model failed (no access) — repeat it on the searching model and write in the report that the same model did the confirmation. This applies to a small diff too, if subagents are
available; without them, check yourself in a second pass.

For each finding: reread the code around it, walk the call chain and give a verdict — **confirmed**, **rejected** (why) or **rephrase** (how). Confirmed — only if the
scenario is real: the route is available to this user, input with such data passes validation, the proposed
fix does not break callers, the named class and method exist. The likelihood fits the "When" situation;
a different one is a **rephrase**. Rejected ones do not go into the report.

Done when every finding has a verdict.

## In all slices

- You walk the whole chain: the route and its middleware → controller → logic (handler, service) → model →
  table schema. You check a finding against real input, not "in theory".
- Who calls a method and where a class is defined — via LSP (`findReferences`, `incomingCalls`,
  `goToDefinition`): it finds exactly this method, while grep for a common name (`handle`, `find`) drags in
  dozens of others. LSP returned only the declaration itself or "index not built" — the server has not indexed
  the project: search with grep in the backend directory, without `vendor`/`node_modules`.
- Old code the branch did not touch — only if the branch made the problem reachable or worse. Otherwise
  into a separate section "Outside the diff" and only 🔴 (leak, data loss, access to someone else's data).
- You compare with a neighbour of the same type: a new handler — with a neighbouring handler, a test — with a neighbouring test.
  A difference from the neighbours without a reason is a 🟡 finding.
- A decision explained in the project rules, a README, a commit body of the branch (`git log --format=%B <base>..HEAD`) or the task file's Decisions is the norm. A workaround, a constant or an unusual order with its reason in none of them is a 🟢 "reason missing": it goes into the commit body.
- A new comment in the diff is a finding: the reason belongs in the commit body, the explanation in names, functions and constants. A comment a tool reads (linter and type-checker directives, apidoc), a reason next to a skipped or masked check in a test file and the kinds the project rules ask for pass. A stub (`TODO`, `placeholder`) and commented-out code are findings.
- The branch rewrites or deletes old lines the task does not explain: their reason first, looked up as `../task/SKILL.md` step 6 says (commit, MR, task). A removed workaround whose reason still holds is rated by what comes back.

## Finding

```
<severity> <likelihood> <file:line> — what breaks (who, by what action, what they see or lose). When: the real situation that sets it off. Fix: what to do.
```

In plain words, without jargon: "two buyers buy the same lot at the same moment", not "TOCTOU".
A term you cannot do without, you explain in the same line. One defect in several places is one finding: its line lists
every `file:line`, or the pattern and the count when there are more than five.

- 🔴 — loss or corruption of data, access to someone else's data, leak of secrets and personal data, a 500 or a process
  crash on normal input, an analyzer error, a failed test;
- 🟡 — a race in a rare scenario, a difference from the project rules and the neighbours;
- 🟢 — minor issues.

Severity is decided by whom the request harms, not by whether the frontend has a button for it: anyone can call
an endpoint directly. Harms only the one who sent it (a 500 on obviously malformed input, for that same sender) —
one step lower. Other people, data, money — as is.

A 🔴 names the concrete input or situation that breaks the code as it is in the branch. Code that is safe only
thanks to an invariant elsewhere (a type, a validation, a convention nothing enforces) is 🟡, with that invariant
named. Besides failed checks, a review usually has zero to three 🔴; more means each one is held against this
bar again.

Likelihood is how likely the trigger is, separate from how bad the harm is:

- **likely** — normal use or the next ordinary change hits it;
- **possible** — needs a specific but realistic input, use or change;
- **unlikely** — needs an unusual combination, or someone working around the existing guards.

"When" names the situation that sets it off (input users really send, a feature the project is heading to, a
second writer of the same table) and says whether it is normal use, a likely next step or far-fetched. «When
someone adds X» is complete only with how likely adding X is and why.

Cases without tests go into the tests slice map; you do not write them as separate findings. The other edges — empty
lists, batch boundaries, races — are what the slices look for; the fix of every 🔴 names the test that catches its scenario.

## Report

Findings go by descending severity, within one severity "likely" first. With a task file, the review of a branch writes
`Reviewed: <HEAD sha>` there and, once the user or the fix round has settled them, the findings left with a reason. Small
diff — the list of findings and a summary in 1–2 lines. Full review:

```
# Backend review

## Scope
- Stack: … (stack file: yes / no) | Base: … | Files: … | Project rules: README / AGENTS.md / CLAUDE.md
- Task: <id> or "none" (why) | Frontend: <path> or "none — contract skipped"
- Static analysis and linter on the changed files: clean / errors / not run (why)
- Tests: which ran — passed / failed / not run

## 🔴 Critical
## 🟡 Important
## 🟢 Minor
## Outside the diff

## Endpoint tests
| Endpoint | Success | Invalid input | Untested refusals | Repeat | Run |
|---|---|---|---|---|---|
| POST /order | OrderTest.php:40 | no | out of stock | no | — |
| PUT /order/{id}/status | no | no | someone else's order; invalid status | — | 500 → 🔴 1 |

## Task
- requirements: done / partly done / contradicts / not in the branch, with file:line
- bug "…": cause removed / patch (standing in for which design change) / can't tell, in one line
- questions on ambiguous requirements
- extra: …

## For the stack file   ← only without a stack file

## Summary
[2–3 lines: can it go to the MR and what to fix first]
```

A finding returned by two slices is written once.
