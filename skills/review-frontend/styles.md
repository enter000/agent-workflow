# The styles slice

Where the styles live (next to the component, a mirrored styles tree, one global file) and the token, font and mixin files: from the project rules and the neighbours. Sass mechanics are in `stacks/scss.md`. What stylelint checks you do not review by hand.

Surroundings, always read: the parent selectors and wrapper components up the inheritance chain, also in unchanged files; the token and mixin files; the file that includes this one.

Items by descending importance.

## 1. Reaching the build

- A new style file is included the way its neighbours are (the folder's index, the page's stylesheet). Not included — 🔴: the styles silently stay off the site. A style placed where the production build does not collect it is a finding.
- A class from the styles is used in markup and a class from markup is described in the styles: grep both ways. A class the branch renamed or deleted breaks no other page: grep the old name.

## 2. Extra properties

Before the finding, read the parent selector and walk the inheritance chain. An extra property:
- is inherited (`color`, `font-*`, `line-height`, `letter-spacing`, `text-align`, `cursor`, `visibility`) with the parent's value, from the same block or the global base;
- repeats a neighbouring class, a modifier, a grouped selector, or a mixin or placeholder already included;
- is overridden by the cascade, equals the default, or repeats in a media query where it does not change; a later media block also does not override what an earlier one needs.

`<button>` inherits neither `font-family` nor `color` (browser styles). Explicit font and colour on a button are the norm; a text button whose class sets neither, nor `font: inherit; color: inherit`, with no project reset doing it, renders in the system font and black — 🟡.

## 3. Self-contained blocks

- A block's styles depend on its own classes. A selector through a parent or a neighbouring block (`.header .search`) and reliance on the font size or colour of the block it sits in are findings; the global base (`html`, `body`, `:root`) is fine to inherit.
- Layout and sizes of `<img>` and `<input>` come from their own classes. Tag selectors only for base resets in a block root, inside a wrapper of CMS text, and `svg`/`img` inside icons.
- Styles keyed to attributes or classes someone else adds (a CMS, integrators) are findings.

## 4. Tokens and helpers

- A colour or font family written literally where a token exists is a finding; no suitable token: propose adding one. A semi-transparent overlay or shadow literal is the norm when the neighbours do the same. A new token almost equal to an existing one (`#323233` next to `#333`): use the existing one.
- A raw `@media` where the project has a breakpoint mixin; a pseudo-element started by hand (`content: ''` + `position: absolute`) where it has a mixin for that; page columns with own offsets where it has layout helpers — findings.
- A repeated magic number becomes a local variable or custom property.
- Grep every variable, mixin and placeholder you propose: it exists.

## 5. Naming and structure

- Class names follow the project's scheme (BEM `block__element--modifier` unless the rules say otherwise); classes belong to the component's block.
- Nesting deeper than three levels, binding to a tag instead of a class, extra specificity, `!important` without a reason — findings.
- `position: absolute` on what goes in the flow (text after text, cards in a row, neighbouring sections) is a finding; the fix is flex or grid. Decor, glows, badges, overlays, elements over a photo and pinned popovers are the norm. Positioning against an assumed height of an element whose height depends on its text is a finding.
- Syntax the project's stylelint or Sass version cannot parse (container queries on an old stylelint) is a finding.

## 6. Widths and sizes

- From the mobile frame to the widest one the block rebuilds without breaks: the breakpoints cover the widths in between. At 390 px the page has no horizontal scroll: a wide table scrolls inside its wrapper, a grid wraps.
- Fonts in `rem` while heights, offsets and coordinates are in `px`, with a root font size that changes by breakpoint: check the widths where it changes. Text outgrowing its box — 🔴.
- A full-viewport screen (`100vh`): check a low window (660 px) and a phone; the content fits, or the block grows with it.

## 7. Long text

Text from the CMS or the API can be long or have no spaces. For each element showing it:
- a flex child with text, without `min-width: 0` and `overflow-wrap: anywhere`, does not shrink and pushes its parent;
- `white-space: nowrap` only together with `overflow: hidden; text-overflow: ellipsis`, a bounded width and a way to see the full text;
- a fixed `width`/`height` on a container whose height depends on the line count is a finding.

One field often shows in several places (a title in the hero and in a popover): each place needs it. The finding names a scenario («a 40-character name without spaces»); the result goes into the report's "Long text" line.

## 8. Themes

A project with several themes: text or background as a constant where the neighbours take the theme variable — 🟡, naming the theme where the text merges with the background. A new colour is a token with a value for each theme. A block with its own fixed background sets both background and text as constants: the norm.

## 9. Browsers

- Target browsers: the card's "Browsers", else `browserslist`, else the list in the project rules. A new property or value missing in one of them, without which the layout breaks, is a finding naming the browser; a progressive enhancement is the norm.
- Prefixes follow the build. With autoprefixer or Lightning CSS in the build, a hand-written prefix — 🟡. Without one, a property that needs a prefix in a target browser carries it by hand, on the line above the standard one.

## 10. Animation

- Animate `transform` and `opacity`. `top`, `left`, `width`, `height` or `filter: blur()` animated on a large or moving layer — 🟡: the page jerks on phones. A loading bar or a pulsing dot does not shift the layout.
- `will-change` only on what moves now.
- **Layer swap**: an element passes from in front of its neighbour to behind it, or back (a carousel's picture over the card in the centre and under it at the side). `z-index`, `visibility` and the DOM order have no in-between values, so a swap made while the two overlap cuts the element off, or pops it out, in one frame — 🟡; a delay to the middle of the move (`z-index 0s 0.3s`) only picks the frame. Two ways are smooth:
  - the path takes the element clear of the neighbour's edge (a lift by a separate `translate` animation on top of the move), the swap falls there, the element comes back;
  - no room to get clear, or the way there covers a text: a copy stays behind the neighbour at full opacity, and the one in front fades in or out over it.
- Motion tied to scroll or the cursor is off under `prefers-reduced-motion: reduce`, and the content then stays in place and readable.
