# The db slice: schema, migrations, queries and their speed

Besides the files in scope, open: the migrations or schema of every affected table and collection (all indexes on
it, not only from the diff), the model, the places the changed query is called from, and the frontend code or routes
that trigger it — to understand how often it runs.

The slice's main question: how many queries the endpoint makes and what happens to each of them when the table
has a hundred times more rows and there are ten times more users. On a test database of ten rows
a slow query is not visible, so speed is checked by reading: is there an index for the condition and the sort.

## Schema and migrations

1. A migration that is already in the main branch is not edited — the change goes in a new migration. Otherwise
   environments drift apart.
2. A required field in an existing table — with a default or in three steps: optional → fill in
   batches → required. Otherwise the migration fails on production with live data.
3. A reference to another table (`*_id`) — with an index (and a foreign key, if the project uses them); an invariant
   "one per …" — a unique index. Otherwise slow selects and duplicates that the code considers impossible.
4. A migration's rollback mirrors its application. Data filling in a migration — with direct queries, not with application
   logic that will change later. Otherwise rollback or a clean install breaks.
5. A field with vague business rules is optional; a field that the record's content depends on
   (`type`) goes right after `id`. A new field is not filled with a guessed value for the sake of being required: it
   will go to production as truth. Numbers and dates are stored in their own types, not as strings.
6. An index or a column change on a large live table does not block writes for long: the index is built
   without a lock (`CONCURRENTLY` in PostgreSQL), a heavy change is split into steps. Otherwise the site is down
   while the migration runs.

## Queries and indexes

7. **N+1.** Related data that is read in a loop or in a list response is loaded in advance with one
   query per relation, not with a separate query per item. The same for any query inside a loop:
   collect the ids and ask once. Otherwise a list of 50 rows makes 51 queries.
8. Every `WHERE` condition and sort of a new or changed query has an index. A composite index
   — in the order "exact conditions first, then range or sort". `LIKE '%x%'`, `lower(col)` and
   any function of a column do not use a regular index — a full-text, trigram or
   functional index is needed. A filter on a field inside JSON — with its own index (GIN in PostgreSQL). Otherwise
   a full table scan on every query.
9. Every index earns its writes. A non-unique index that repeats the left columns of another (`(a)` next to
   `(a, b)`) is a 🟢 to drop: the longer one serves the same queries; it stays when a hot query needs the smaller one.
   Existing indexes come from the schema or from all migrations in order, dropped ones included. A query that always
   picks the same small part of a table known to be large (`status = 'pending'`) gets a partial index on that part,
   where the database has them (PostgreSQL). Otherwise every insert and update pays for an index no query needs.
10. User input gets into a query only as a parameter, not by string concatenation. Otherwise SQL injection.
11. A list selects only the needed columns and always with a limit. A search filter (OpenSearch, Meili)
    refers to a field that exists in the index mapping, with a suitable type (`keyword` for exact
    match), and the test passes the filter itself. Otherwise heavy responses, or the filter silently returns nothing.

## Hot paths and pagination

12. An endpoint that the frontend polls on a timer or calls on every page (counters, polling for
    new messages, the header) costs "users × frequency". Each of its queries goes by an index, without
    aggregates over the whole table; expensive things are in a cache or a precomputed field. Otherwise the database drowns at
    the first surge of users.
13. Pagination is in the database, with a stable sort (by a unique field). Deep pages and an infinite
    feed — with a cursor (`where id < last_id`), not a large `OFFSET`. An exact `count(*)` of a large table
    — not on every request. Otherwise far pages take seconds to load, and items repeat or
    disappear between pages.
14. Heavy reads (reports, aggregates over many tables) — a view or a materialized
    view that is refreshed without blocking reads (`REFRESH … CONCURRENTLY`). Otherwise the report
    takes the database down for everyone.

## Checking with the query plan

15. For a new query to a large table — the execution plan on the local database (the command is in the stack file).
    There is little data locally, and the planner will choose a full scan; so you look at **whether** an index
    can be used: with sequential scans disabled, the plan must switch to the index. It does not switch —
    there is no index for the query.
