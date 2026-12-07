# Stack: plain TypeScript or JavaScript

How to recognize: no UI framework in the frontend `package.json`, often Vite or another bundler. The markup lives in static HTML or template files (Nunjucks, Twig, Handlebars), sometimes handed over to backend integrators who port it into server templates.

## Slices and checks

| Files | Slices |
| --- | --- |
| HTML and templates | markup, components |
| mocks, stories, block READMEs, icons, mock images | components |
| `.ts`, `.js` | logic |
| style files | styles |

- Checks: the build (`tsc` and the bundler), template snapshots, the typograf and story tests where the project has them.
- References to a deleted file: `src=` and includes in HTML and templates, `url()` in CSS, `import`, component registry entries, snapshots.

## markup

- A JS hook is a data attribute (with the project's prefix); a styling class used as a hook is a finding. Data attributes the script reads are not removed or renamed without the script.

## components: markup ported into server templates

- The template only outputs fields, branches on their presence and value, and loops over lists. Computing, formatting, pluralising or sorting data in the template is a finding. The norm: interface text picked by a field value (a status label), marking the selected item, a view limit the README states.
- Attributes the server needs (`name`, form actions) come from data fields the README describes, not strings written in the template.
- Data arrives ready for output: prices and dates as strings.
- Raw HTML output (`| safe`, `{{{ }}}`) only on a field the README describes as HTML.
- The JS contract agreed with the integrators (events, init functions, attributes) is in the project rules: any deviation — 🔴.

## logic

- Simple actions (accordion, tabs, copy, modal) use one delegated handler on `document`, set once at start. A handler on a specific node or in a lazily loaded part is a finding: markup replaced by AJAX is left without it.
- A component that needs its node (slider, zoom) is registered and initialised from the root it gets; a repeated init on the same node does nothing; an async init awaits all its parts, and its caller awaits it.
- Nodes are found from the event or the block root. `document.querySelector` for one instance's node is a finding: a page can hold several. A node reference saved at start goes stale when AJAX replaces the markup.
- Timers, observers and subscriptions live with their node, or are cleaned when it goes or the mode changes.
- `event.target` passes `instanceof Element` before `closest`; `null` from `querySelector` and `closest` is handled, not hidden with `!` where the element may be missing.
