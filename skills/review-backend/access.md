# The access slice: permissions, validation, files, codes, logs

Besides the files in scope, open: the route definitions with groups and middleware, the controller and its base class
(helpers like "get the current user's resource"), permission checks, the input description and its validation,
rate limit settings.

The slice's main question: what an **outsider** — another authorized user or an anonymous one with
curl — will do with this endpoint by substituting someone else's id, a string instead of a file, or hammering it with requests.

## Access

1. Every id from the path and the request body is checked against the current user: owner, participant, client —
   right in the query (a filter by owner) or by an explicit check before the action. Ids of nested entities from
   the request body belong to the parent that is being edited. Otherwise any authorized user reads and
   changes someone else's data by substituting a number in the URL.
2. A new route is in a group with the required authentication and role. If a group was extended to a new role,
   each route in it is allowed for this role deliberately. Otherwise the endpoint is open to all roles of the group.
3. A new endpoint has a refusal test: another user gets 403 or 404, an anonymous one gets 401. Tests
   only for the success scenario will not catch an access hole.
4. The response has nothing extra: another participant's phone and email, internal flags, password hashes. The response
   is built explicitly or the fields are hidden in the model. Otherwise a leak of personal data through the API.
5. Fields from the request are written to the model by an allowlist, not all at once. Otherwise the user adds
   `role` or `balance` for themselves.

## Process logic

6. Values that money, bonuses, permissions and status depend on (price, discount, quantity, number of correct
   answers, role, check result) are computed by the server itself, not taken from the request. Negative, zero and
   huge numbers are rejected. Process steps cannot be called out of order, skipped or repeated:
   "complete" before "pay", applying a promo code twice, cancelling something already sent. Otherwise a user
   with curl credits themselves bonuses, buys for a negative price and goes through the scenario bypassing the rules.

## Validation

7. Validation is actually wired to the endpoint and runs before the logic. Rules that are declared but not
   called are 🔴: they look like protection and do not protect.
8. The rules match the code: what is optional in the rules is handled in the code as absent, the type
   in a rule is the one the code and the column expect. Otherwise normal input gives a 500.

## Files

9. A file field is checked for type and size, and the saving code accepts only an uploaded file. A string
   instead of a file, passed to code that checks for a file at a path, copies or deletes it, is
   🔴: an outsider reads and deletes server files (`.env` with passwords).
10. Serving a file: a permission check on the file itself (the file belongs to a resource the user has access to),
   private storage, the path is taken from the DB, not from the request. Files that users upload are not
   served from the site's domain as executable (SVG, HTML). Otherwise downloading someone else's attachments or session theft
   through an uploaded script.

## Codes, limits, secrets

11. One-time codes (SMS, email): a cryptographically secure generator, a lifetime, a counter of wrong attempts per number
    or email, a pause between sends, the code expires after use, one normalized key for
    creation, check and cleanup. Otherwise a 4-digit code is brute-forced, and SMS are sent without end.
12. Public forms, login, sending SMS and emails — under a rate limit. The global limit is not disabled. Otherwise
    spam, money spent on SMS and disk spent on uploads.
13. Logs have no confirmation codes, passwords, tokens or personal data: phone, email, card number,
    message text. Keys and passwords are not in the repository, including `.env` examples. Otherwise anyone with
    access to the logs or the repository logs in to someone else's account.
14. External HTTP: a timeout is set, TLS verification is on, the token is not in the URL, an unsuccessful and a non-JSON response
    is handled. A webhook verifies the signature. Otherwise a hung worker, a crash or a token leak.
15. Test routes, factories and mocks of external services are not available on production (an environment check). Otherwise
    anyone resets or fakes data through a maintenance address.

## Classic vulnerabilities

16. The server does not go to a URL from the request without a host allowlist. Otherwise an outsider makes the server
    call the internal network (Redis, cloud metadata) and return the response (SSRF).
17. Input does not get into a shell command, `eval`, a file path or a class name. A path from input — only a name
    from an allowlist, without `..` and `/`. Otherwise command execution on the server or reading any files.
18. Data from the request is not turned into language objects (`unserialize`, YAML with tags, pickle) — only
    JSON. Otherwise execution of someone else's code on the server.
19. Output in server templates is escaped; a redirect — only to the site's own addresses. Otherwise a script in someone else's
    browser (XSS) and phishing through a link of the site.
20. A session in a cookie — with the `HttpOnly`, `Secure`, `SameSite` flags; forms on a cookie session — with protection against
    CSRF; CORS allows only the site's own domains, without `*` together with cookies. Otherwise actions on behalf of the
    user from someone else's site.
21. A query to a document DB does not accept an object from the body where a string is expected: `{"password":
    {"$ne": ""}}` in MongoDB. Otherwise login without a password and selecting everything.
22. The size of the request body and uploads is limited; regular expressions on user input — without
    nested repetitions of the form `(a+)+`. Otherwise one request eats memory or disk, or hangs the server.
