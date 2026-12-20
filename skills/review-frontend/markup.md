# The markup slice

The HTML that comes out: texts, structure, semantics, accessibility, images, links. Component design is the components slice, the script is the logic slice; framework syntax is in the stack file.

Surroundings, surgically: the parent component or template, the styles of its classes, a neighbour of the same type.

Items by descending importance.

## 1. Texts and raw HTML

- Raw HTML insertion (the stack file names it) takes only content the project treats as trusted HTML: CMS text an editor writes, a field the block README describes as HTML. A value from a form, the URL or another user — 🔴: a foreign script runs in the visitor's browser.
- A multilingual project: each interface string goes through its translation function, and the key exists in every dictionary. Missing — 🟡: the other language shows the source text; unless the task says the page has one language.
- Short prepositions and conjunctions in visible text are joined to the next word with a non-breaking space: the project's typograf, else by hand. Existing non-breaking spaces are deliberate: an edit that drops them is a finding.
- The neighbours' word for the same concept; a new word for an old concept — 🟡. A number with a noun goes through the project's plural helper, not hand-written endings.
- Empty, loading and no-data states each have a clear text, not an empty spot.

## 2. Structure

- An extra wrapper: wraps a single child without semantics, layout or styles; exists only to group (the framework's fragment instead); repeats its parent (`<div>` in `<div>` with no difference); exists only to carry a class the child can take. For each: «before» → «after» and why. A ref target, an event boundary, a layout container and a JS hook are the norm.
- The `style` attribute only for values the code computes or the backend sends (a custom property, coordinates, a colour from the admin). A constant there is a finding: its place is the styles.
- Different markup for phone and desktop chosen by JS (window width, a resize hook) where a media query is enough — a finding. JS detection is the norm when behaviour or data change, not the look.
- One `<h1>` per page.

## 3. Semantics and accessibility

- An action is a `<button>` with `type`, a transition an `<a>`, a list `<ul>`/`<li>`, a part of the page `<section>`, navigation `<nav>`. Interaction on a `<div>` or `<span>` is a finding, and so is a `<button>` without a handler. A clickable table row or bar is also reachable through a button or link inside it.
- `alt` on images (empty on decoration), `aria-label` on icon buttons, a `label` tied to its field, `aria-expanded`/`aria-controls` on disclosures, `aria-pressed`/`aria-current` on the selected chip or tab as the neighbours do.
- A state shown only by a class is mirrored in `aria-*`. A meaning carried only by colour (a bar, a heatmap cell) also has a label or a `title` with the number.
- Decorative layers over links and buttons are hidden from screen readers (`alt=""`, `aria-hidden="true"`) and take no clicks (`pointer-events: none`).

## 4. Images and static files

- An asset path goes through the project's mechanism (a bundler import, a base-path constant), in markup and in CSS `url()` alike, and the file exists. A path that resolves only on the dev server — 🔴: 404 on the site.
- Weight: `ls -la` on new files. Photos as WebP; a file over 300 KB — 🟡 with its size. An icon comes from the project's icon set or include, not a pasted copy of the SVG.
- Images in the flow have sizes or `aspect-ratio`, so the page does not jump while loading. Open each new image and check its proportions.
- On a page the server renders from templates, an image on the first screen loads eagerly, without `loading="lazy"`: Safari starts a lazy image only after the stylesheets have loaded, about half a second late on a phone.

## 5. Links

- In an SPA a transition goes through the router's link or navigate function; a plain `<a href="/…">` — 🟡: the whole page reloads.
- An external link with `target="_blank"` carries `rel="noopener noreferrer"`.
- An anchor's target exists, and a fixed header does not cover its start.
