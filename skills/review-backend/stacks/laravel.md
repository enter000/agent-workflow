# Stack: Laravel

How to recognize: `php/composer.json` (or `composer.json` in the root) with `laravel/framework`.

## Scope and checks

- The backend directory is the one with `composer.json`: `php/` or the root. Exclude: `vendor/`, `composer.lock`, `storage/`, `_ide_helper*`, the built
  frontend in `public/` and `resources/views`.
- Wrappers in the repository root, when the project has them, go into Docker: `./phpstan` or `./stan` (phpstan), `./psalm`, `./test`
  (phpunit); the `test-*` targets in `Makefile`. The wrappers call `docker-compose` (v1); if it is not there — `docker exec
  <fpm-container> php /app/vendor/bin/…`, the paths `php/…` inside the container become `/app/…`.
- Static analysis: `./phpstan analyse <files>` or `./psalm <files>`. Files passed explicitly are analyzed
  even if they are outside the config's `paths`; CI runs only `paths` — note a directory outside them (often `core/`)
  in the report.
- Tests: grep by the route path and the controller name in the tests directory (`tests/` under the backend directory); `core/`, `Shared/`, `Base*` affected —
  the whole suite. No test database — the project's command that creates one, if it has one (`./artisan db:test` in some projects).
- Debug output in the diff: `grep -nE '^\+.*\b(dd|dump|var_dump|ray)\('`.
- Dependency audit: `./composer audit` (a wrapper in the root) or `docker exec <fpm-container> composer
  audit -d /app`.
- Schema linter: if the project has the `db:verifier` command — `./artisan db:verifier --db-name
  test_db --action check` after migrations; errors of the error and critical levels are findings of the db slice.

## Maps

Instead of reading route, model and migration files — framework commands, via `docker exec
<fpm-container> php /app/artisan …` (or `./artisan …`):

- `route:list --json` (to narrow — `--path=api/v1/orders`) — all routes with controller and middleware, including
  `auth` and `throttle`;
- `model:show "App\Models\Order"` — columns, casts, appended fields (`appended`), relations;
- `db:table orders` — columns, indexes, foreign keys with the on-delete action; `db:show` — all tables.

`db:table` shows the schema of the local database: if the branch's migrations are not applied, check against the migration
files.

## Endpoint probe run

A temporary test that calls the endpoint once with normal data:

- the file `ReviewProbeTest.php` in the tests directory; the class extends the project's base HTTP test class (`Tests\TestCase` or its own subclass) and uses `DatabaseTransactions` so that the test database stays as it
  was. The user and data — with the project's factories, as in the neighbouring tests (factories, `actingAs()` or the project's own helper);
- you do not touch external services: in `phpunit.xml` and `.env` mail is `array`, SMS is `fake`, the queue is
  `sync`. Where it is not so — `Mail::fake()`, `Http::fake()`, `Queue::fake()` in the test. Requests only to the
  local container, never to stage or production;
- run: `docker exec <fpm-container> php /app/vendor/bin/phpunit /app/tests/ReviewProbeTest.php`;
- file upload: `UploadedFile::fake()` does not pass `is_uploaded_file()`, so in the scaffold with `Storable` the file in
  the test is silently not saved. Check saving by calling the save method directly and write this in the report;
- after: copy the file to the session's temporary folder (a ready test for the backend developer) and delete it from the tests directory.

## Command/query scaffold

Only for projects whose handlers extend `BaseCommand` or a `core` package's command class; other projects skip this section. Read which one the project's handlers extend.

- Business logic — in `Commands`/`Command` handlers, reads — in `Queries`; Eloquent `save()`/`update()`/
  `delete()` — only inside a handler; no handler — create one. A service calls handlers, it does not write by itself.
- Validation: with `BaseCommand` the rules are checked when the command is created. With `core`
  a handler's `rules()` works only if `handle()` calls
  `$this->validate($command)` — rules that are declared and not called do occur, check every handler.
- The `Storable` trait in most copies accepts a string as a file path (read the project's copy): `is_file` →
  copy to disk → `unlink`. Any string from the user that reaches it without the `file` rule means
  reading and deleting server files.
- Responses — `Core\Ui\Response` / `Shared\Ui`: `success`, `results`, `meta`; a refusal by a business rule —
  `AppLogicException` (HTTP 200, `success:false`, text for the user). `Exceptions/Handler`
  matches classes **exactly**: a subclass of `AppLogicException`, and `ModelNotFoundException`
  itself, go out as 500 when they are not listed in `$httpStatus`.
- Business rules — with `ensure*` guard methods with an early return.
- Shared models and enums — in `Shared`/`SharedModels`; contexts (`App`, `Dashboard`) do not import from each
  other.
- An id from a sequence before the insert: `Model::nextId()`.
- Endpoints are documented with `OpenApi\Attributes` attributes or apidoc.
- `declare(strict_types=1)` — where the project requires it (its `CLAUDE.md`) or the neighbouring files have it.

## Traps by slice

### data

- A lock — `->lockForUpdate()` inside `DB::transaction(fn () => …)`. A manual `beginTransaction`
  is rolled back in `catch (Throwable)`: `catch (Exception)` does not catch `TypeError`, and the transaction stays
  open in the worker.
- An atomic counter — `increment()`/`decrement()`; `$x = $x++` changes nothing.
- `whereNotIn(col, [])` compiles to `1 = 1`: `->delete()` after it wipes the table.
- Builder and Collection are always truthy in `if` — `->exists()`, `->isEmpty()`, `->first() === null`.
- A loop that changes the filter field — `chunkById`, not `chunk`. maatwebsite/excel with `WithChunkReading`:
  row keys in each chunk start from zero, `if ($key === 0) continue` loses a row per chunk — the header
  via `WithHeadingRow`/`WithStartRow`.
- Kopecks — `(int) round($x * 100)`; `Carbon::createFromFormat("m", …)` fills in the current day.
- Events and jobs after the commit — `afterCommit()` / `DB::afterCommit()`.
- Cron: the name in `schedule()` = `$signature`; a regular heavy run — `withoutOverlapping()`.
- Jobs: `ShouldBeUnique` + `uniqueId()`, `$tries`/`backoff()`; a permanent error — `delete()`/`fail()`,
  a temporary one — `release()` without a repeated `throw`.
- A job's `$timeout` (without it, the worker's `--timeout`, 60 seconds by default) is several seconds shorter than
  `retry_after` of the connection the job runs on; in `config/queue.php` each connection has its own. Otherwise the
  queue hands the job out again while the first run is still going: with the default single try it is recorded as
  failed though it is running, with more tries it runs twice.
- Cache key version — `Cache::increment`, not get+put.

### db

- N+1 — `with()` (with column selection: `with("sender:id,phone")`), relation counts — `withCount()`, not
  loading the whole relation for the sake of `count()`. `Model::preventLazyLoading(! app()->isProduction())` in
  `AppServiceProvider` turns N+1 into failing tests; if it is not there — a 🟢 recommendation in the report.
- Migrations: a type change — `->change()`; NOT NULL on a live table — `nullable()` → `chunkById` →
  `->nullable(false)->change()`; filling — via the query builder, not via handlers. `foreignId()->
  constrained()` in PostgreSQL creates a foreign key but not an index — the index separately (`->index()`).
  An index without a lock — `DB::statement("CREATE INDEX CONCURRENTLY …")` in a migration with
  `public $withinTransaction = false;`.
- Cursor pagination — `cursorPaginate()`; full text — `tsvector` or `whereFullText`; a GIN index on JSONB — via `DB::statement`.
- Database views — where the project keeps them as SQL files with a command that applies them, a new view
  without such a file will not reach other environments.
- Query plan: the query's SQL — `->toSql()` and `->getBindings()` (or the query log in a test), then on the
  test database — `docker exec <postgres-container> psql -U <user> -d test_db -c "SET
  enable_seqscan = off; EXPLAIN <query>"`; the user and the database are in the backend's `.env`. `Seq Scan` even when it is
  disabled — there is no index for the query.

### access

- Route groups with `auth:…` and `role:…`; `throttle:N,1,<key>` — the third parameter sets a separate counter.
- Hiding fields — `$hidden`, `setVisible()`; writing from the request — `$fillable` or the command's fields.
- Files: `file`/`image` + `mimes` + `max`, in the code — `instanceof UploadedFile`. The public disk is served by
  nginx as static files, including `.svg`.
- Codes — `random_int`, not `rand`. `routes/testing.php` and factories — under `app()->environment("local",
  "testing")`. HTTP client — `Http::timeout()`.
- Classics: Blade outputs `{{ }}`, while `{!! !!}` is only for trusted HTML; `unserialize()`,
  `exec`/`shell_exec`/`Process` and `Http::get()` with data from the request — a finding; a redirect via
  `redirect()->to($request->…)` — only by an allowlist; exceptions in `VerifyCsrfToken::$except` and
  `config/cors.php` — deliberate.

### contract

- The command/query scaffold's response is `Core\Ui\Response`/`Shared\Ui` with a model or collection inside: the model
  is serialized whole (`toArray()`: all columns except `$hidden`, plus `$appends` and loaded relations).
  What goes to the frontend is decided by `$hidden`, `setVisible()`/`makeHidden()` and `with()`, not by the response itself.
- API description — `OpenApi\Attributes` attributes on controllers and commands or
  apidoc comments; routes — `src/*/Ui/route.php` and `routes/*.php`.

### structure

- Strings with Cyrillic — `Str::`/`mb_*`, not `substr`/`strlen`.

### tests

- Tests are usually functional HTTP tests. Call helpers are Laravel's (`getJson`, `postJson`…) or the project's
  own wrappers in its base test class (read it); search by them and by the route path.
- A test with `#[Depends]` gets data from the previous one: if the first fails, the dependent ones do not fail but are
  skipped. In the phpunit output, count skipped ones (`S`, "Skipped") as not passed.
- An access refusal — `assertForbidden()`/`assertStatus(403)`; a refusal by a business rule in the command/query scaffold —
  HTTP 200 and `assertJsonPath("success", false)`; a write — `assertDatabaseHas`/`Missing` or reading the model
  after the call.
