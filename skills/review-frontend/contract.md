# The contract slice: frontend ↔ backend

Only when the diff touches work with the API: the API layer (the addresses file, the wrapper over fetch), hooks and components that call requests, response types, a request body built from a form. Otherwise the slice is empty.

Backend in the same repository: read its routes, request validation and response building (whole-model serialization with hidden and appended fields and loaded relations), and its API description. Maps of routes and model fields come from the framework's commands in `../review-backend/stacks/<stack>.md`, section "Maps". Backend elsewhere: its API description; neither available: say so in the report.

The slice's question: does what the frontend sends and reads match what the backend accepts and returns. Start with the map: each changed call (method and path) ↔ its backend route, the fields the frontend sends, the fields it reads.

1. Every changed call goes to a route that exists, with the same method and prefix. Otherwise 404 or 405 and the button silently does nothing — 🔴.
2. Every field the frontend reads, the backend returns under the same name and depth in every response that reaches this code. Otherwise an empty spot on screen — 🔴.
3. Every body field, the backend accepts under the same name (its validation rules). Otherwise data is silently not saved — 🔴.
4. The frontend's response type describes the real response: nullable where the backend returns `null`, a number where it sends a number, the date format that arrives. The frontend survives `null`, an empty array and a missing relation.
5. An error is shown from the field where the backend puts it (per-field validation details, a business refusal with its text, possibly with HTTP 200). Otherwise the user does not see what went wrong.
6. A response from which the frontend reads two or three fields while the backend sends the whole model with relations — 🟡 for the backend: load and weight. Someone else's personal data in a response (another user's email, phone, address) that the frontend does not show — 🔴: visible in DevTools.

## What to return

The map (method and path; where the frontend calls it; the fields it sends and reads; the fields the backend returns beyond those), then findings in the "Finding" format.
