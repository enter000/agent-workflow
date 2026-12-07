# The data slice: data integrity — races, atomicity, batches, queues, cache

Besides the files in scope, open: the model, all callers of the changed logic, the cron schedule for background
commands. Schema, indexes, migrations and query speed are the db slice.

The slice's main question: what happens if a request arrives **twice at the same time**, **fails halfway** or
gets **empty input**. These are the three most common errors, including among strong authors.

## Races and atomicity

1. "Check, then write" over shared state (status, stock, balance, "already exists", limit): the row
   is locked (`SELECT … FOR UPDATE`) in the same transaction, or the write is a conditional `UPDATE … WHERE
   status = …` with a check of the number of affected rows, or a unique index holds the invariant. Otherwise a double
   click or two buyers: one lot is sold twice, money is charged twice.
2. Find-or-create and "exists? → insert" are backed by a unique index and handling of the uniqueness violation
   error. Otherwise duplicates on a repeated request, a cron restart, a race.
3. Counters and stock change atomically in the DB (`x = x + 1`, `$inc`), not by "read, add,
   save" in code. Insufficient stock is an error, not a silent clamp to zero. Otherwise increments
   are lost and overselling goes unnoticed.
4. A multi-step write (parent and children, delete and insert, a batch) is in one transaction that
   rolls back on any error, including programmer errors (wrong type, access to null), not
   only expected exceptions. Otherwise a half-written state.
5. All checks run before the first delete or overwrite. Otherwise a validation error has already deleted data.
6. An external call (HTTP, payment, SMS, file storage) is outside an open transaction; on rollback its effect
   is compensated. Replacing a file: write the new one → switch the reference in the DB → delete the old one. Otherwise a
   storage failure loses the original forever.
7. Events, emails and background jobs go out after the commit and only on a real state transition.
   A webhook and a cron sync change the status conditionally. Otherwise double emails and postings on a repeated webhook or
   a race with cron.

## Logic over data

8. An empty list in an `IN`/`NOT IN` filter of a broad or deleting query: ORMs handle an
   empty list differently, some turn the condition into "always true", and the delete wipes the table. Empty
   input — early return.
9. A missing record is checked explicitly (`=== null`). Query objects, collections and empty arrays in many
   languages are truthy in `if` — emptiness is checked with a method or the length. Otherwise an error on a nonexistent id or
   a branch that never runs.
10. Batches: size, range (whether the bounds are inclusive) and the continue condition are consistent; the file header
    is skipped once, not in every batch; a loop that changes the filter field goes by an id cursor, not
    by offset. Otherwise only the first batch or every second one is silently processed, rows are lost.
11. Money is integer kopecks or a decimal string, not a floating-point number. Conversion to kopecks is by
    rounding, not by dropping the fractional part. Otherwise 19.99 turns into 1998 kopecks.
12. Dates: the direction of the window (minus days or plus days) is covered by a test with a fresh and an old record; parsing
    a date with an incomplete format does not fill in the current day; the time zone is set explicitly. Otherwise the selection
    gets everything or nonexistent dates are written.

## Cron, background commands, queues

13. The command name in the schedule matches the real command; a regular heavy run does not overlap
    with itself. Otherwise the job silently does not run, or two runs write duplicates.
14. A destructive command is bounded: options like "older than N months" are checked against a reasonable minimum;
    a "delete everything not in the export" sync aborts on empty, partial or erroneous input;
    cleanup does not run before a successful load. Otherwise one typo or an empty file wipes data.
15. A queued job is idempotent (deduplication or a state check), its retries and
    delay are bounded; a permanent error removes the job, a temporary one postpones it. Otherwise endless retries or
    a lost send.
16. An error inside a batch loop is not silently swallowed: it is logged with the record id, and the command's result
    reflects the failure. Otherwise half the import is gone without a trace.

## Cache and process state

17. A write that changes cached data resets the cache (or atomically changes the key version).
    The key includes everything the result depends on: the user, filters, page. Otherwise the user
    sees someone else's or stale data.
18. A cache, lock or counter in process memory works only within one process. The server is usually
    run in several processes or instances, so shared state goes in the DB or Redis. Otherwise
    the limit or lock works only in half the requests.
