# Figma

Which file is the main one, which to link to and what to read it with: the card's "Design". When a comment to the designer is due: the user's own rules, if any, and the card's "Questions".

- The file is open to MCP: Figma MCP. It is not: claude-in-chrome, select the layer, read sizes, fonts and colours in the Properties panel with `get_page_text`.
- MCP without `nodeId` shows only some of the file's pages; the browser shows the rest.
- A large design goes block by block: `get_metadata` of the top level, then the blocks' nodes; save a large answer to a file and read it in parts. In a metadata dump find sections by their visible texts (headings, button labels), not by frame names: those are generated.
- "The design has / lacks X" rests on the layer tree, a node screenshot and the visibility of layers and variants together. They disagree and you found no cause: a question.
- A swatch label or layer name that disagrees with the fill or the bound variable: build the fill or the variable; the wrong label is a line among your decisions, not a question.
- node-id without MCP: Cmd+F → "All pages" or layer search, click the layer, the id is in the address's `node-id`. Many node-ids: Cmd+F with scope «All pages», type the text, then in a script click each `[role=option]` of the «Search results» list and read `node-id` from the address and the size from Copy Size.
- Rasters from `get_design_context` can come squashed: take `download_assets` of the instance node, the largest of `rawImages`, and compare proportions with `export`. `download_assets` ignores the crop of an image fill: export the frame that holds it. `get_screenshot` does not scale above 1x: for 2x take `download_assets` with scale 2.
- Library icons that `get_design_context` returns as star placeholders: call it on the parent instance (a toolbar, a block) first, its assets carry the real SVGs.
- `use_figma` needs a Full seat, even for a read-only script. `get_screenshot` does not take an instance's nested layer (`I…;…`): with a Full seat, `use_figma`, `exportAsync` PNG SCALE 4 and `base64Encode`, one small node at a time, since the answer is cut at ~20 KB.
- Link to an element's layer, not to the page.

## Comments

Figma MCP cannot write comments.

- From the user's logged-in tab, without a REST token: `fetch` to the internal API, not typing into the UI (it sends garbage). List `GET /api/file/<key>/comments`; create `POST /api/file/<key>/comments` with the header `X-Csrf-Bypass: yes` and `client_meta {node_id, node_offset}`; edit with PUT on `…/comments/<id>`; reply in a thread with POST on `…/comments/<root id>`, never `parent_id`. A mention object is copied from an existing comment. Comments are never deleted: rewrite a wrong one with PUT.
- With a REST token, for bulk pinned comments: `POST /v1/files/<key>/comments` with `client_meta {node_id, node_offset}`; pause after about 35 requests (429). @-mentions do not work through this API: add one comment with the mention by hand in the browser.
