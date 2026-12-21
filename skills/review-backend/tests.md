# The tests slice: which endpoint cases are covered by tests

You build a map: for each endpoint in scope — which of its cases are checked by a test. You do not write or
run tests, you only search.

Endpoints — from the framework's route map (the "Maps" section of the stack file): those whose controller, logic or
validation rules are in the file list. A directory in the argument — all endpoints.

## Cases

Cases are set by the endpoint's code, not by everything imaginable. Walk the chain route → middleware → controller → logic and
write out:

1. **Success** (column "Success") — a call with normal data.
2. **Invalid input** (column "Invalid input") — one case per endpoint: proves that validation fires at all. If the rules
   are declared but not called, that is a finding of the access slice; here only the mark "no".
3. **Refusals** (column "Untested refusals") — every check by which the code itself refuses: owner or participant, business rule,
   invalid status, limit. As many cases as there are such checks.
4. **Repeat** (column "Repeat") — if the endpoint creates, sends or charges something: a second identical call.

## How to find a test

Search for calls of the endpoint in the tests directory by the route path and by the call helpers from the stack file. A test
counts for a case only if it checks its result: status and response fields for success, the refusal code or text
for a refusal, the record or its absence in the DB for a repeat. A call without checking the result and a stub
like `assertTrue(true)` — "no"; an expected value the test takes from the code under test or from a copy of its formula —
also "no": it repeats the code's error and stays green. A "someone else's resource" refusal counts for a test made on behalf of another user.

A refusal by a business rule, an owner check or a status check that stands after a write in the chain also needs a
check in the DB: the data is as the refusal should leave it, nothing half-written. A test with the code or text alone
leaves such a refusal in "Untested refusals" with the note "DB not checked".

A commented-out test is also "no", with a note: in which commit it was commented out (`git log -S`
on a line from it) and whether it checks behaviour that still exists. An outdated test is not uncommented, it is
rewritten for the new behaviour.

## Who runs the tests

Find the CI job that runs this test directory: the CI config, then its last run on the target branch. The line above the
table names the job, its result and how many tests it ran. No job or zero tests in the run: the line says that nobody runs
these tests, so the table holds only for a manual run. A job allowed to fail: the line says that its red stops nothing.

## What to return

The line about who runs the tests, then a table, one row per endpoint, the test's `file:line` or "no":

```
| Endpoint | Success | Invalid input | Untested refusals | Repeat |
```

In "Untested refusals" — a short name of each uncovered check and its `file:line` in the code; all
covered — "—". "Repeat" not needed — "—". Checks shared by a group of routes (guest → 401, nonexistent
id, global rate limit) — a footnote once per group, not in every row. This slice does not write findings in
the "Finding" format.
