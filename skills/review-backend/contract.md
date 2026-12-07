# The contract slice: backend ↔ frontend

The slice works only if the frontend code is available: it is in the same repository (`client/`, `frontend/`,
`admin/`) or its path is passed in the argument. Otherwise the slice is skipped with a note in the report.

Besides the files in scope, open: the backend routes, response building (response classes, resources, model serialization —
hidden and appended fields, relations that are always loaded), the API description (OpenApi, apidoc); on the frontend
— the API layer (the file with request addresses, the wrapper over fetch or axios), response types, hooks and components
that read the response. The frontend map is built without reading components in full:
- all calls — the API addresses file (`Api/routes.ts` and the like), it is small and read in full;
- who calls an address — LSP `findReferences` on its key in that file, leads to a hook or component;
- which fields are read from the response — `findReferences` on a field of the response type; a response without a type (`any`) — grep by
  the field name in the frontend code; a large component — first the outline (`documentSymbol`), then the needed
  part by lines.

The slice's main question: does what the backend accepts and returns match what the frontend sends and reads.
You start with the map: each frontend call (method and path) ↔ backend route; for each — which fields the frontend
sends and which it reads.

## Broken

1. The frontend calls a route that does not exist on the backend, or with a different method or prefix. Otherwise the button silently
   does not work: 404 or 405.
2. The frontend reads a field the backend does not return — under another name, at another nesting depth, or
   only in some responses. Or it sends a field the backend does not accept or names differently. Otherwise an empty
   spot on the screen or data silently not saved.
3. Type and emptiness: the backend can return `null`, an empty array, a number as a string or a date in another format where
   the frontend expects a value (`.map` over `null`, comparing `"1" === 1`). Otherwise a white screen on
   part of the data.
4. Errors: the frontend expects a code or field the backend does not return (expects 401 but gets a redirect or 500;
   reads `message`, while the text is in `error`). Otherwise the user does not see what went wrong.

## Extra

5. Personal data the frontend does not show: email, phone, address, full name of another user,
   hashes, tokens, internal flags. Someone else's — 🔴, the user's own — 🟡. Otherwise a leak via DevTools.
6. Fields and relations the frontend does not read — especially in lists and on endpoints the frontend polls
   on a timer. Otherwise extra database queries and the weight of every response, multiplied by all users.
7. A whole model in the response (serialization of the entire model with all relations) instead of an explicitly built response.
   Otherwise everything added to the model later goes to the frontend by itself.

## Documentation

8. The API description matches the routes and real responses: no routes described but not wired;
   no wired routes without a description; examples have the same shape as the real response. Otherwise the frontend follows the
   documentation and breaks.

## What to return

The map (method and path; where it is called on the frontend; which fields the frontend reads; which fields the backend returns beyond
that), then findings in the "Finding" format.
