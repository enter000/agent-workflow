# Acme Shop

<!-- A filled card for a made-up project. Copy the template, not this file: every value here is invented. -->

- **Remote:** `acme/shop`
- **Services:** gitlab, figma, chrome-devtools, browserstack; tracker: `~/.workflow/services/tracker.md`
- **Language:** English for people (task comments, questions, MR descriptions); commits and MR titles in English

## Tracker

Tracker project `SHOP`, task link `https://tracker.example.com/projects/SHOP/tasks/SHOP-<n>`. Branch `feature/SHOP-<n>_<short-name>` from the target; commit prefix `SHOP-<n>: `.

## Design

Main file: `https://www.figma.com/design/AbC123/Acme-Shop`, read with Figma MCP; link the frame's node in questions. The UI kit is the "Kit" page of the same file.

## Risks

- Checkout and payment: `web/src/checkout/`, `/api/orders`: a mistake loses orders or charges twice.
- Sign-in and the account: `web/src/auth/`: a mistake locks users out or shows someone else's data.
- Analytics events: `web/src/analytics/`: a lost event breaks the client's ad reports, and nobody notices for weeks.

## Checks

`npm run lint`, `npm run typecheck`, `npm test` from `web/`; the build is `npm run build`.

## Browsers

Last two versions of Chrome, Safari, Firefox; iOS Safari 16+, Android Chrome (the client's analytics, 2025). Real phones in step 3 of pretest: iPhone 13 (iOS 16) and Galaxy S22.

## Worktree

`npm ci` in `web/`; copy `web/.env.local` from the main folder; dev server on port 5173. Worktrees in `../shop-worktrees/<id>`. The main folder stays on `develop`.

## Local backend

`docker compose up -d` in the root, then `make seed` for test data; the backend runs from the folder it was started in.

## MR

Target `develop`; assignee: the developer; reviewer `@lead-dev`. The description is read by the reviewer and QA: what changed, how to check it, screenshots for visual changes.

## Comment

Mention the manager `@pm-anna` (tracker user 7): what is done, the MR link, questions as a numbered list.

## Questions

Questions on the task go in the task's comments to `@pm-anna`; questions on the mockup go as Figma comments to `@designer-li`, pinned to the element.

## Columns

Ready for test: column 3, after the merge to `develop` is deployed to the dev stand. Waiting for that deploy: column 5 (Hold). Returned by QA: column 2.

## Issues

no

## Merge

The developer merges on their word, after the reviewer's approval. Afterwards: check the page on the dev stand.

## Stands

`https://dev.shop.example.com` from `develop`, rebuilt on every merge by the `deploy develop` CI job. Test accounts: `qa-buyer@example.com` and `qa-admin@example.com`, passwords in the team password manager under "Acme dev".

## Extra steps

no

## Findings

Tracker project `SHOP`, column "Backlog". Bug: title prefix `[Bug]`, label "bug"; improvement: `[Idea]`, label "improvement". No assignee or due date: `@pm-anna` approves.

## Gotchas

- The product images come from a CDN that blocks `localhost`: use the dev stand's image URLs in the local `.env.local`.
