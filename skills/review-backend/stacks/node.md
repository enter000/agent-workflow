# Stack: Node.js (express, mongoose)

How to recognize: `package.json` with a server framework (`express`, `@nestjs/core`, `fastify`, `koa`).
Written for express 4 + mongoose 5–6 + TypeScript; for Prisma, TypeORM and NestJS, extend it on the first
such project.

## Scope and checks

- The backend directory is the one with the `package.json` with the framework (often `backend/`, code in `src/`).
  Exclude: `node_modules/`, `dist/`, `build/`, lock files, vendored `*.min.js`.
- Checks — from `scripts` in `package.json`, on the changed files: `npx tsc --noEmit -p <dir>` (from
  its output — only the changed files), `npx eslint <files>`, tests `npx jest <files>` or `npm test --
  <path>`. No `node_modules` — you do not install them, you write "not run".
- Debug output in the diff: `grep -nE '^\+.*(console\.(log|debug)|debugger)'`.
- Dependency audit: `npm audit --omit=dev`.

## Maps

Express has no built-in route list — routes are collected from the router file (`router/index.ts`,
`app.use`). Indexes — `db.<collection>.getIndexes()` in mongosh or `Model.schema.indexes()`; the schema —
the `models/` files.

## Endpoint probe run

A temporary supertest test against `app` without `listen` — only if the project already has jest, supertest and
a separate test database. External services — via `jest.mock`; the development and stage databases are not touched. After
the run, you copy the file to the session's temporary folder and delete it. No supertest or test database — "not
run".

## Traps by slice

### tests

- Endpoint tests — via supertest (`request(app).post(...)`); search by the route path. A refusal — `.expect(401)`
  / `403` / `400`; a write — reading from the database after the call.

### data

- **Async errors.** Express 4 does not catch a promise rejection from an `async` handler: the request hangs, the error
  goes to unhandled rejection. Every handler is in `try/catch` or in a wrapper that passes the error
  to `next`. An unhandled rejection on Node 15+ crashes the whole process.
- **Promises without `await`.** A write without `await` loses its error and may not finish before the response.
  `Promise.all` starts everything at once and does not cancel the neighbours on an error: the first insert has already gone through, the second
  failed — a half-written state. A synchronous `throw` while building the array for `Promise.all` leaves
  an already started promise unattended.
- **Startup.** The DB connection is awaited (`await`) before `app.listen`, and on failure the process exits. mongoose does not
  reconnect by itself after a failed first connection.
- **MongoDB transactions** work only on a replica set; `session` is passed to every operation,
  parallel operations inside one transaction are not supported. The first atomicity tool on
  Mongo is one operation on one document: `findOneAndUpdate` with a condition, `$inc`, `$push`, `$addToSet`;
  otherwise — compensation (delete exactly what was inserted).
- **References without foreign keys.** There is no cascade: deleting a document leaves dangling references, and `populate`
  silently drops references to deleted documents from an array — data disappears from responses without a trace.
  For what is referenced — a hide flag instead of deletion.
- **Filters.** `undefined` in a filter goes as `null` and matches documents without this field; fields
  that are not in the schema are not dropped from a filter by mongoose 5–6 (`strictQuery`).
- `findByIdAndUpdate` returns the document **before** the change without `{ new: true }` and skips schema
  validators without `runValidators: true`. `deleteOne` on a nonexistent id succeeds; a malformed id is a `CastError`,
  it has to be turned into 400/404, not 500.
- mongoose 5: `doc.populate()` without `execPopulate()` does nothing; in 6+ it returns a promise.
- **In-process schedulers** (`node-schedule`, `node-cron`, `setInterval`) run in every
  instance: in a cluster of N processes the job runs N times.

### db

- **Indexes** are declared in the schema (`schema.index({ a: 1, b: -1 })`, `index: true`); in production `autoIndex`
  is usually off, and the index has to be created separately — check how the project rolls them out.
- **`unique: true` in the schema** is an index that is built at startup, not a check: with existing
  duplicates it is silently not created. A violation comes as a driver error with code `11000` — it has to be caught.
- **Pagination** — in the database: `.sort({ _id: 1 }).skip().limit()` and `countDocuments()`; deep pages —
  `find({ _id: { $gt: lastId } })`. `find()` of the whole collection and `slice` in memory grow together with the data.
- **Lists** — `.lean()` and `.select()` with the needed fields. `populate` makes a separate query per
  path, not per document, but a nested `populate` in a loop is N+1 again.
- **Query plan** — `Model.find(…).explain("executionStats")` or `explain()` in mongosh: `COLLSCAN` on
  a large collection — there is no index for the filter. For Prisma and TypeORM — `EXPLAIN` on the SQL from the query log.

### access

- **The input type is not guaranteed.** `req.query` and `req.body` arrive as arrays and objects (`?a[]=1`,
  `?a[$ne]=x`, a JSON object instead of a string); the `Request<…>` generics in TypeScript check nothing at
  runtime. Validation with a schema (zod, joi, express-validator) before the logic; strings are converted explicitly.
- **Operator injection in Mongo:** an object from the request in a filter (`{ "password": { "$ne": "" } }`) — login
  without a password and selecting everything. Filter values — only primitives after validation.
- **The whole `req.body`** into `new Model(...)`, `create` or update — the client sends `_id`, `__v`,
  `$unset`, `$rename`. Take only the needed fields.
- **Errors.** A global error handler is needed (a middleware with four arguments) that returns
  known errors as 4xx and hides the details of the others. A raw error object in the response (`res.json({ e })`)
  reveals the database structure; without `NODE_ENV=production` express prints the stack.
- **Sessions** (express-session): `saveUninitialized: false`, `resave: false`; cookie `httpOnly`,
  `secure` (behind a proxy — `app.set("trust proxy", 1)`), `sameSite`; `req.session.regenerate` on login,
  `destroy` on logout; in the passport session — only the user id, not the whole document with the password hash.
  An API without a session responds 401, not with a redirect to the login page.
- **CORS** — `cors({ origin: [own domains], credentials: true })`, without reflecting any origin and without
  `localhost` in the production configuration. Forms on a cookie session with the `urlencoded` parser — CSRF protection;
  GET changes nothing.
- **Limits.** `express.json({ limit })` and limits on array and string length in validation; express has no rate
  limit — `express-rate-limit`, and behind a proxy it sees the real IP only with `trust proxy`.
  Login responds the same way to "no such email" and "wrong password".
- **Headers** — `helmet`, `app.disable("x-powered-by")`.
- **multer** — `limits` on size and count, `fileFilter` by type, the file name is generated by the server (not
  the extension from `originalname`), the directory does not depend on the request; uploads are not served as static files from
  the site's domain.
- **Secrets and environment.** `.env` does not get into the image (`.dockerignore`); the ports of the DB and admin panels (mongo-express)
  in `docker-compose` are not published outside or are bound to `127.0.0.1`; `.env` examples have placeholders.

### contract

- `res.json(doc)` returns the whole mongoose document, with `__v` and the password hash, if the field is not excluded
  (`select: false` in the schema, `.select("-password")`, a `toJSON` transform). It is better to build the response explicitly.
- The response type on the frontend and on the backend has one source (a shared types package or a schema both are derived from);
  two separately written interfaces diverge silently.

### structure

- `tsconfig` with `strict`; types at the boundary (input, response) are derived from the validation schema, not written
  by hand separately from it.
