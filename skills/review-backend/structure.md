# The structure slice: code layout, errors, types, tests

Besides the files in scope, open: the project rules (`README`, `AGENTS.md`, `CLAUDE.md`), a neighbouring file of the same
type for comparison, the global error handler and the base response classes.

## Code layout

1. Logic lives where the project keeps it (handlers, services, use cases), the controller only takes the
   input, calls the logic and returns the response, and DB writes happen only from the places where the project allows them.
   Otherwise the logic cannot be found or tested, and the write rules spread across controllers.
2. No excess architecture: a simple update of a resource's fields is one `PUT` with the fields, not a separate
   endpoint per action (`/complete`, `/uncomplete`). An admin action is reversible.
3. Placement: what several parts of the application need goes in the shared layer; the parts do not import from
   each other bypassing it. Code moved from another project does not carry its names and modules.
4. Reuse: if the needed method or query already exists — extend it, do not add a second one. Code
   the branch made unnecessary is deleted in the same branch. A maintenance or one-off operation is a console
   command, not a route.
5. A new field reaches all the places where its neighbours live: API responses in all parts of the application,
   anonymization and export, tests. Otherwise the frontend and exports get partial data.

## Errors and responses

6. Responses follow the project's contract. An error the user can fix (invalid input, a refusal by a
   business rule) is a 4xx or a business response with text for the user, not a 500. A new error class is
   registered in the global handler. Otherwise the user sees "something went wrong" and monitoring sees false
   alerts.
7. No catching an error without a log and without rethrowing: a swallowed error is a lost record without a trace. The log
   writes the real message and context (entity, id), not a made-up cause such as "timeout".
8. Status lists are complete, without duplicates; every state transition is covered.

## Types and strings

9. New functions have argument and return types; a function does not return "may be empty" where
   it promised a value. Statuses and types are the project's enums, not string literals. Strings for exact
   comparison have no extra spaces and are in one case; Cyrillic is cut and measured with functions that
   understand Unicode.

## Tests and documentation

10. Existing tests check real behaviour: the response and its fields, side effects — via the DB state. A test without
    assertions or a stub like `assertTrue(true)` is a finding. A deleted test — only with a reason in the
    commit. Which cases are missing is collected by the tests slice.
11. If the project documents the API (OpenApi, apidoc), a new or changed endpoint is documented. Otherwise the frontend
    guesses the format.

## Hygiene

12. The diff has no debug output, commented-out code, debug exceptions, TODOs without a task.
13. The commit message describes the whole diff; unrelated changes go in separate commits. Deleting a table
    or an endpoint is not hidden in "fixes".
