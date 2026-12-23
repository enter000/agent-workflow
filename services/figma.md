# Figma

Which file is the main one, which to link to and what to read it with: the card's "Design". When a comment to the designer is due: "Questions to the designer" below and the card's "Questions".

- The file is open to MCP: Figma MCP. It is not: claude-in-chrome, select the layer, read sizes, fonts and colours in the Properties panel with `get_page_text`.
- A REST token (`FIGMA_TOKEN` or the macOS keychain item `figma-token`) reads files MCP refuses: `GET /v1/files/<key>/nodes?ids=<node>` returns every layer with its sizes, fonts and fills. `../skills/pretest/tools/design-diff.mjs` compares a page with a frame through it and keeps each frame in `~/.cache/design-diff/`, because a View seat gets only a few such requests a month; `--fresh` after the designer changed the frame.
- MCP without `nodeId` shows only some of the file's pages; the browser shows the rest.
- A large design goes block by block: `get_metadata` of the top level, then the blocks' nodes; save a large answer to a file and read it in parts. In a metadata dump find sections by their visible texts (headings, button labels), not by frame names: those are generated.
- Many frames at once: one `get_screenshot` per section with `maxDimension` at the section's longer side (32768 at most; a wider section comes scaled down, its subsections at full size), then `ffmpeg` `crop` by the coordinates of the metadata dump. A section's picture has a 40 px margin on each side: add it to every crop. Groups and frames that lie on the page outside any section are taken one by one, without a margin. Content may run past the frame's height: crop to the section's edge. Texts inside component instances are missing from the dump, only the picture shows them.
- "The design has / lacks X" rests on the layer tree, a node screenshot and the visibility of layers and variants together. They disagree and you found no cause: a question.
- A swatch label or layer name that disagrees with the fill or the bound variable: build the fill or the variable; the wrong label is a line among your decisions, not a question.
- node-id without MCP: Cmd+F → "All pages" or layer search, click the layer, the id is in the address's `node-id`. Many node-ids: Cmd+F with scope «All pages», type the text, then in a script click each `[role=option]` of the «Search results» list and read `node-id` from the address and the size from Copy Size.
- Rasters from `get_design_context` can come squashed: take `download_assets` of the instance node, the largest of `rawImages`, and compare proportions with `export`. `download_assets` ignores the crop of an image fill: export the frame that holds it. `get_screenshot` does not scale above 1x: for 2x take `download_assets` with scale 2.
- Library icons that `get_design_context` returns as star placeholders: call it on the parent instance (a toolbar, a block) first, its assets carry the real SVGs.
- `use_figma` needs a Full seat, even for a read-only script. `get_screenshot` does not take an instance's nested layer (`I…;…`): with a Full seat, `use_figma`, `exportAsync` PNG SCALE 4 and `base64Encode`, one small node at a time, since the answer is cut at ~20 KB.
- Link to an element's layer, not to the page.
- A separate frame of a block next to the page (all items expanded, say) is the source of content and states; the block's look comes from the page frame. They disagree and the rest of the design does not settle it: a question.
- The mobile design says «как на десктопе» (as on desktop): build mobile from the desktop frame.
- Typos in the design's texts are fixed in the code without a question or a report line.
- Photos are exported at 3–4x the display size, never above the source; a source under 3x is used as is, and the user hears that the originals are needed. Photos go out as lossy WebP (`cwebp -m 6 -q 85`), flat graphics and cutouts lossless, SVG through svgo with `removeViewBox: false` and the background rect removed, people as transparent cutouts over the CSS background. Existing lossy files are not re-encoded.
- Redrawn illustrations («замени картинки»): a plain file swap, the new layer exported at the old file's pixel size and format over the old file, no code or layout touched. A look at the page is the whole check; the new framing visibly breaks the page against the design: show the user «макет / сейчас» before changing code.

## Questions to the designer

- Only when the design stays unclear after reading all of it (every frame, the kit, the designer's notes) and the spec: no frame for a state, unclear behaviour, missing content. A minor mismatch inside the design (a shade, spacing, desktop against mobile, one field against its neighbours) is no question: pick a variant, build it, and name it among the decisions of the shipping comment as «нашёл различие, взял X».
- The mockup is kept up to date in what a screen consists of: a block, a link, a state or a modal that came after it from someone else (legal, the manager, the client), or a changed order, goes to the designer as a request to add it to the frames, at both widths, even when it can be built from what is drawn. A reworded text alone goes to nobody: it changes in the build. The build does not wait: make it from the drawn patterns, then match it to the new frames.
- A comment pinned next to the element in question, the designer @-mentioned, no greeting, straight to the point; pages named by route (`/vacancies/:id`), not by title.

## Comments

Figma MCP cannot write comments.

- From the user's logged-in tab, without a REST token: `fetch` to the internal API, not typing into the UI (it sends garbage). List `GET /api/file/<key>/comments`; create `POST /api/file/<key>/comments` with the header `X-Csrf-Bypass: yes` and `client_meta {node_id, node_offset}`; edit with PUT on `…/comments/<id>`; reply in a thread with POST on `…/comments/<root id>`, never `parent_id`. A mention object is copied from an existing comment. Comments are never deleted: rewrite a wrong one with PUT.
- With a REST token, for bulk pinned comments: `POST /v1/files/<key>/comments` with `client_meta {node_id, node_offset}`; pause after about 35 requests (429). @-mentions do not work through this API: add one comment with the mention by hand in the browser.
