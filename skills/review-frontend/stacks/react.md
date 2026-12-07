# Stack: React

How to recognize: `react` in the frontend `package.json`. With TypeScript or plain JavaScript, any bundler.

## Slices and checks

| Files | Slices |
| --- | --- |
| `.tsx`, `.jsx` | markup, components, logic |
| `.ts`, `.js`, tests | logic |
| style files | styles |

- The type check only with TypeScript. Tests: `npx jest <files>` or `npx vitest run <files>`, by what `package.json` has.
- `react-hooks/exhaustive-deps` off in the eslint config: dependencies are checked by hand.
- References to a deleted file: `import`, lazy `import()`, route entries, style imports, tests and snapshots.

## markup

- A grouping wrapper becomes `<></>`.
- `{count && …}` with a number renders `0`: `count > 0 &&`.
- Raw HTML insertion is `dangerouslySetInnerHTML`.

## components

- A list without a stable `key`, or `key={index}` when the order or content changes.
- New objects and functions created in render and passed to memoized children: `useMemo`/`useCallback`. Memoization without such a consumer is no reason.

## logic

- Rules of hooks: no hook in a condition or a loop, no early `return` before hooks.
- Dependencies of `useEffect`, `useMemo`, `useCallback`: a missing one keeps stale data after a prop or filter change, an extra one reruns for nothing.
- An effect that starts something returns its cleanup (the table in `logic.md`); a `setTimeout`/`setInterval` id lives in a `useRef` and is cleared there.
- An effect that fetches ignores the response after its cleanup (a local `alive` flag or `AbortController`).
- Logic worth reusing goes into a custom hook in the project's hooks folder.
- Derived data via `useEffect` + `setState`: compute it in render or `useMemo`.
- Stores (Zustand, Recoil, Redux): a selector for the needed slice (`useStore(s => s.x)`), not the whole store; `set` with a new object. A `File` object in a store is a finding: it does not serialize; it lives in React state or Context.
- react-hook-form: a schema with its resolver (zod, yup); one field is either controlled or uncontrolled. A zod `.default()` on a schema field breaks the resolver's typing: defaults go in `defaultValues`.
- Data libraries (SWR, React Query): components that need the same data share one key; `refreshInterval` is justified and stops in a hidden tab.
