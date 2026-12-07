# Stack: Svelte

How to recognize: `svelte` in the frontend `package.json`. Written for Svelte 3–4; Svelte 5 runes change reactivity: extend this file on the first such project.

## Slices and checks

| Files | Slices |
| --- | --- |
| `.svelte` | markup and components (template), logic (`<script>`) |
| `.js`, `.ts`, config JSON | logic |
| style files | styles |

- Lint: `npx eslint <.svelte and .js files>` with the Svelte plugin. The build prints Svelte warnings (`A11y`, an unused CSS selector, an unused export): one in a changed file — 🟡.
- Svelte 3 often has no language server: find users of a component, a store key or a class with grep.
- References to a deleted file: `import`, style imports, classes.

## markup

- Raw HTML insertion is `{@html …}`.
- Window and body events through `<svelte:window on:…>` and `<svelte:body>`: Svelte removes them by itself.

## components

- A keyed list: `{#each items as item (item.id)}` when the order or content changes.
- Internal links through the router's link action or component (`use:link`, `<Link>`) or `navigate`.
- A `<style>` block in a component when the project builds its CSS only from global style files: it does not reach the production CSS — a finding.

## logic

- Whatever `onMount` starts stops in `onDestroy` or in the function `onMount` returns. `onMount(async () => …)` returning a cleanup — 🔴: Svelte gets a promise and never calls the cleanup.
- A timer or subscription started in the `<script>` body or in `$:` instead of `onMount` restarts without stopping the previous one.
- Arrays and objects update the markup only by assignment: after `push`, `splice` or a field write comes `items = items` or a new array. A mutation without assignment — 🔴: the screen does not update.
- A `$:` block reruns only on variables named in it; a dependency hidden inside a called function is not tracked: pass it as an argument.
- `$store` works only at the top level of a component; in `.js` it is `get(store)`, or `subscribe` with its unsubscribe.
- A prop that carries changing state is not copied into a `let` once: the derived value goes through `$:`.
