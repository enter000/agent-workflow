# The components slice

How the UI is cut into units and what data and states each takes: roles, splitting and reuse, props, states, routes. The HTML that comes out is the markup slice, hooks and data flow the logic slice.

Surroundings, surgically: the parent, the project's UI kit, a neighbour of the same type.

Items by descending importance.

## 1. Roles

When users with different rights share one frontend:
- an element meant for one role sits behind the role check in a shared component; otherwise — 🔴;
- what a role must not see, the server does not send: hiding it in the frontend leaves it in DevTools;
- a separate build per audience: shared files import from one audience's files only types (`import type`); an ordinary import carries that code into the other build — 🔴;
- a link to a view the role does not have opens a page that exists for it, not an empty one.

## 2. Splitting and reuse

- A component with several responsibilities, duplicated markup or logic worth extracting, a data array written inline in the markup — findings.
- A bare heading or text tag (`<h1>`–`<h6>`, `<p>`, `<span>`) with a custom class where the UI kit has a component (`Title`, `Description`, `Button`, `Modal`…): find the kit component and how the neighbours call a similar variant (LSP `findReferences` on the component: grep for a prop misses props on their own lines). Compute the custom class's values (font size, line height, weight by breakpoint) and the variant's, and write both sets side by side in the finding. Different values: keep the class on top of the kit component or add a variant; the bare tag goes either way.

## 3. Props and types

- Props typed without `any` and without `as` without a reason; defaults and optional props explicit. Without TypeScript: JSDoc where the neighbours have it, defaults in destructuring.
- Props passed down through levels that do not use them: the project's store or context instead.

## 4. States, stories and docs

- A list whose order or content changes has a stable key from the data, not the index.
- A component that shows text from the CMS or the API, truncates, wraps or counts has a state with a long text and with extreme values.
- A project with stories or mocks: each component state has its story and back; each mock image exists.
- A block README (data fields with nested ones, states, behaviour, events) matches the code both ways: a field or state present in one and missing in the other is a finding.

## 5. Routes and new pages

- A project checklist for a new page, block type or route (`AGENTS.md` and the like): each item gets a line, done (`file:line`) / not in the branch / does not apply (why). A frontend item not done — 🔴; a backend item missing is a line in the report.
- A new SPA route also reaches the server's route list when the server enumerates SPA paths. Missing — 🔴: a direct visit to the URL gives 404.
