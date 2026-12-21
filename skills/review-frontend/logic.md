# The logic slice

The script: lifecycle, requests, state, forms, motion, edge cases, security. Framework mechanics are in the stack file; types and style are already checked by `tsc` and the linter.

Surroundings, surgically: the called helpers, hooks and stores, the API routes file, the parent component, a neighbour with the same mechanics.

Items by descending importance.

## 1. Lifecycle and leaks

Pages mount and unmount without a reload, and markup gets replaced. Whatever a component or block starts, it stops when it unmounts or its node goes. For each start in the diff, find its stop:

| Started | Stop |
| --- | --- |
| `addEventListener` | `removeEventListener` with the same function |
| `setTimeout`, `setInterval` | `clearTimeout`, `clearInterval` |
| a `requestAnimationFrame` loop | `cancelAnimationFrame` and a stop flag |
| `IntersectionObserver`, `ResizeObserver`, `MutationObserver` | `disconnect()` |
| GSAP tweens, timelines, `ScrollTrigger`, ticker callbacks | `gsap.context()` or `gsap.matchMedia()` and `revert()`; `gsap.ticker.remove` |
| a manual store subscription | the returned unsubscribe |
| a third-party widget instance | its `destroy()` |
| a global side effect (scroll lock, a class on `body`, a counter) | its undo, on unmount too |

No stop — 🔴: after leaving the page the processor stays busy, other pages scroll wrong or react twice. A listener on what lives as long as the page (the app root) is the norm.

## 2. Requests and stale data

- A new request goes through the project's API helper with its address from the routes file, not a string; errors are handled the way the neighbours do (look first), with loading and error states. An empty `catch {}` or an unhandled rejection is a finding.
- A stale response does not overwrite newer state: after an unmount, a slug or filter change (an `alive` flag, `AbortController`, the data library's key).
- The request key changes with everything that changes the response: a missing parameter shows someone else's data, an extra one reloads for nothing.
- While a new response loads the previous one stays: the component survives a field it does not have yet and shows "loading", not "no data".
- Polling: its rate is justified and it stops in a hidden tab; each poll is a request from every open page. A button that sends a request is blocked until the answer, or a double click makes a duplicate. One request is not fired in parallel from several components of a page: they share one cache key or store.

## 3. State

- Local state where several components need the data, or a shared store for a local flag — findings.
- Derived data through an effect that sets state instead of a computation in render or a selector; a mutation instead of a new object; a subscription to the whole store when a slice is enough.
- State kept in the URL is read and written both ways: a link with it opens the same view.
- A heavy calculation over the whole response is memoized on the data, not redone each render.

## 4. Forms

- A validation schema in place, field errors shown.
- A repeat submit is blocked while the request runs; a server or network error is shown, and the form is usable again.
- The fields sent carry the names the server's validation accepts (check its rule file) and the CSRF token the project uses. A field the server does not take is silently dropped — 🔴 when user data is lost.
- During the review no real form goes to a stand or the site.

## 5. Motion on scroll and cursor

- A `scroll`, `pointermove` or `resize` handler does not read and write layout on every event: the work goes through `requestAnimationFrame` or a scrubbed scroll trigger. Layout reads (`getBoundingClientRect`) are not interleaved with style writes in one frame; a per-frame callback allocates no arrays or objects and runs no `querySelector`.
- A heavy loop runs only while its block is on screen and stops when everything has stopped.
- Motion turns on under `(prefers-reduced-motion: no-preference)`, cursor reactions under `(hover: hover) and (pointer: fine)`; without them the block stays readable and works.
- Sizes the animation depends on are recomputed on `resize` and after images load.
- A pinned scroll section survives the site's scroll lock and page transitions: after going to another page and back, the pin is in place.
- Inline styles from the script only for per-frame values (`transform`, `opacity`); everything else is a class.

## 6. Edge cases and figures

- `null`, `undefined`, an empty array, a missing relation; index access without a check; division by a size that can be zero (`clientWidth` before layout); `Math.max()` of an empty list.
- Off-by-one, inverted conditions, a forgotten `await`; `any`, unsafe `as` and `!`.
- A wrong figure on screen — 🔴. An unknown value shows a dash, not a zero.
- Focus: every way of closing a list, menu or dialog (choosing an item, Escape, a click outside) returns focus to its button if it was inside; a hidden node keeps no focus.

## 7. Security

- A token or personal data in a new `localStorage` key or a console log — a finding.
- Everything in build env variables (`VITE_*`, `process.env.*`) goes into the bundle, visible to anyone: a service key with write rights — 🔴.
- A redirect to an address from a URL parameter goes only to the project's own paths.

## 8. Build-time code

- Development-only code does not reach the production bundle: after the build, a grep for its name in the built script finds nothing.
- Build mode and env are read the way the bundler provides them (`import.meta.env` in Vite) or through the project's helper; a bare `process.env` in browser code exists only where the bundler defines it, elsewhere — 🔴.

## 9. Tests and mocks

- A test checks behaviour, not the mocks, and its expected value is written out («1 200 ₽»), not taken from the code under test or a copy of its formula — 🟡.
- A new calculation without a test, in a project with tests — 🟡.
- Mock data lives in one module shaped like the future API response, not spread through the markup.
