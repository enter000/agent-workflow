# Stack: Sass

How to recognize: `sass` in `package.json` or `.scss` files. Applies together with a framework stack.

## styles

- A new partial is included the way its neighbours are: `@use`/`@import` in the folder's `_index.scss`, the folder in the main stylesheet. Not included — 🔴. References to a deleted partial: the same `@use`/`@import` lines.
- An element is a top-level selector, `.block__el {}`; a nested `&__el` is a finding: grep cannot find the full class name.
- A modifier: one form per file, the one the project rules or the neighbours use; nested `&--mod` mixed with flat `.block--mod` in one file is a finding. No rule and no neighbours: nested in the rule of what it changes, its own via `&--mod`, a block modifier that changes an element via `.block--mod &` inside the element's rule.
- States and pseudo-elements nest: `&:hover`, `&::before`.
- A project mixin, placeholder or function (breakpoints, pseudo-elements, layers, font-size conversion) beats repeating its code. A mixin with an argument for one breakpoint (a smaller minimum font size on phones) gets that argument when called inside that breakpoint.
