---
name: pretest
description: Check a task against its design and spec before handing it to QA — frame list, checks without a browser, browser and Safari checks, what could not be verified, the stand after the merge.
---

A task with markup goes to QA checked: each of its frames has a status and a result. No design but something visible changes: step 3 without frame comparison. Nothing visible changes (refactoring, logic): steps 2, 4 and 5. Project additions are in its card `~/.workflow/projects/<project>/card.md`. No card: browser floors come from the build, the stand and the local backend stay unknown; say so in step 4 and offer to fill in `../../projects/_template/card.md`. A missing tool sends its lines to "not verified".

## 1. Frame list

Sources: the task's description and history, all comments, attachments, an HTML prototype, the spec section for the task's blocks, the task file if the task was taken with `task`.

List every frame: widths; states (hover, pressed, disabled, checked, filled, empty, error); layout variants and data combinations; the "after" frame; animation phase frames (a moment of motion drawn beside the page) with the scroll position and cursor that reach each; annotations, the designer's text notes beside the frames included; texts; prototype controls; decorative layers, each one visible in a frame, those reaching in from a neighbouring frame included. A resubmission adds every QA item; "not a bug" to QA only after opening the item's frame and walking its scenario.

Each line gets a status: built / out of this task / question. A combination without a frame and frames that contradict each other: per the card's "Questions"; without a card, ask the user. Done when every line has a status.

## 2. Checks without a browser

Steps 2 and 3 run side by side. Once step 1 is done, one message starts the review's subagents, the step 3 browser-check subagents and the long commands (type check, test suites, a build) with `run_in_background`; the rest of step 2 you do while they run. A fix made from step 2 sends its items back through step 3 per "After your own fix".

- Review of the branch against the target: [`../review-frontend/SKILL.md`](../review-frontend/SKILL.md), for backend [`../review-backend/SKILL.md`](../review-backend/SKILL.md). A review skill of the same name in the project is not run instead: the shared one reads it for this project's rules.
- Each JS addition or new rule in the branch: can CSS, a library option, moving the element or a deletion do it? Yes: rework it that way before the MR.
- Tests changed in the branch: also the project's test review skill; none: a subagent that did not write the code says for each check which breakage fails it.
- Red first: a test added or changed together with the code it checks runs on the target's code with only the test changes applied, and fails there; the failing line goes into the MR description. A test green there checks nothing: fix the test, not the code. A refactoring changes no tests: one that touches logic, requests or analytics starts with a behavioural test (API answers from fixtures, not a live stand) merged into the target first, in its own MR, and the refactor keeps it green; a layout-only change relies on the visual regression tests. Snapshot tests whose baseline only CI writes are exempt.
- New comments in the branch: `python3 ../../hooks/block-code-comments.py --branch <target>` from the repository. Each comment it lists goes: the code rewritten, the reason moved into the commit body; a comment a tool reads stays and is named in the report. Done when it prints "No new comments".
- A mechanical mass diff (codemod, typograf, rename) is reviewed by scripted invariants, not by reading hunks.
- Hanging prepositions in changed texts: the project's typograf; without one, grep short prepositions before a plain space.
- A new block type, role or variant: grep a neighbouring value; each occurrence has its counterpart for the new one.
- A change in a shared hook, modal styles or the build: grep the consumers, each is a line in the step 3 scenarios.
- Target browsers: the card's "Browsers", else the `browserslist` the build reads, set the floor for the Safari risks below, for prefixes and for the step 3 devices. Neither, or a bundler that ignores the list (Vite reads `build.target`): a finding, with the browsers the build targets now.
- Safari risks in the diff: `100vh` on a full-viewport screen, `backdrop-filter` without `-webkit-`, an input with a font under 16px, `sticky`/`fixed` inside `overflow` or `transform`, an edge-pinned block without `safe-area-inset`, native `date`/`time`/`select`, `filter` or `mix-blend-mode` on a moving layer, a scroll scene sized in `vh` against `innerHeight` (the address bar changes it), a feature newer than the oldest target Safari (`overflow: clip` needs 16), an input inside a `sticky` or `fixed` block (Safari shifts the page on focus: on mobile do not pin inputs, or use a full-screen mode with `visualViewport`). Each is a line in the step 3 Safari shots.

Done when findings are fixed or left with a reason.

## 3. Browser check

By two subagents started in the same message, on a local build of the branch: the Chrome one takes Frames, Widths, Scenarios and Gestures in Chrome; the Safari one takes the Safari item and the iOS gestures, so neither waits for the other. Each gets the frame list and the step 2 Safari risks, and works in its own Chrome DevTools tab: `new_page`, then only its `pageId`; width via `emulate` with `viewport` (the browser is shared by all sessions; [`../../services/chrome-devtools.md`](../../services/chrome-devtools.md)). The user said to skip the design check ("no design check", «без сверки»): the whole step goes to "not verified". Scenarios that write data run on the local backend first (the card's "Local backend"); a shared stand only when there is none, with test records you remove afterwards. Send no forms outside. A dev server that proxies to production counts as outside: no write scenarios through it. A form submit is checked without sending it: override `window.fetch` for that POST in the tab right before the click; an init script is lost on reload. Log in to test accounts yourself with the credentials the card names.

- Frames: each "built" one gets a page shot at the frame's width next to the frame; sizes, font, weight, spacing, colour and stroke of every layer in the frame, the ones the diff did not touch included, against `getComputedStyle`. Where layers overlap, the one on top follows the Figma layer order: a shot at the overlap. A phase frame is reproduced at its scroll position and cursor; each moving element enters and leaves as in the frames around it.
- Safari: each mobile "built" frame and each Safari risk of step 2 also gets an iOS simulator shot next to the frame, [`ios.md`](ios.md). The user is signed in to BrowserStack Live, whatever the card says: each Safari risk, everything below the first screen or behind a tap, the keyboard, gestures and the smoothness of scroll animations, in Safari and in Chrome, go on a real phone, [`../../services/browserstack.md`](../../services/browserstack.md). Smoothness shows on a real phone only: the simulator and Chrome emulation leave it unverified.
- Widths: the frames' widths and 1px around every project breakpoint; a full-viewport screen in both a low and a tall window and at the common desktop sizes 1440×900 and 1920×1080; long text in data fields.
- Scenarios: every control and toggle in both positions; save → reload → reopen; modals, popovers and tooltips in every context they open in; every link, CTA and route in the diff; data against the real API response in Network.
- Gestures: wheel, swipe, drag, thumbnail clicks, paste from the clipboard, cursor reactions in every state of a scroll scene (before, while and after it is pinned), via Playwright (`mouse.wheel`, `mouse.move`, `touchscreen`, clipboard with permission) or CDP input events, with `elementFromPoint` at the cursor returning the reacting element; an event from `dispatchEvent` skips that hit test. On iOS, a real phone in BrowserStack, else taps from [`ios.md`](ios.md).
- After your own fix: the affected items again. A change of mechanism (how a scene pins, an animation or physics engine): the whole step again, shots included. A change to an animation: all its phase frames again, and its recording next to the last one the user accepted: what was accepted still moves the same. A check holds for the commit it ran on; one made before a later fix, the user's included, is repeated.

- Picture: each difference that became a question and each look decision you took yourself (sizes, spacing, line breaks, a mismatch with the mockup) gets one image "mockup / before / now": the frame, the page on the target, the page now, at one height, each captioned in the card's "Language"; a question before any code: "mockup / now". `ffmpeg`: per input `scale=-2:<height>` and `drawtext` with a font that has the captions' script (macOS: `/System/Library/Fonts/Supplemental/Arial Unicode.ttf`), then `hstack`, JPEG; no ffmpeg: the shots separately. Save it beside the task file as `<id>-<n>.jpg`. The item goes to the user with the picture's path, into a tracker or issue comment with the file attached per that service's file.

Done when each frame is recorded as "matches" or a difference, each scenario has a result, and each difference, a subagent's report included, is fixed or became a question. A state you did not capture is "not verified", never "matches". A small mismatch with an in-between animation frame that QA did not raise is a line in the report, not a question.

## 4. Not verified

Only what there is nothing to verify with: a real phone is needed and the user is not signed in to BrowserStack Live (keyboard, bottom sheet, modal scroll, blur next to animation), someone else's access, a person's action, or sending something outside. Each item says what you tried, why it failed and what it would take. Verifiable but unverified: back to step 3. Behaviour visible neither in Chrome nor in the simulator goes straight here instead of rounds of blind fixes. A tool is missing: the user hears about it first, `../task/SKILL.md`, "Missing tool".

The list goes into the report together with notes for QA: how to reach each animation phase frame, where the designer's notes are, and for each claim about a browser the device and browser it was checked on. Shipping goes on; the list does not wait for an answer.

## 5. Stand

After the merge: the commit is on the stand; the task's pages open at desktop and mobile width; everything the comment promises is in the commit. A branch whose build output is byte-identical to the target's for every changed file (a types-only change) has its whole stand check in the deploy proof: its pages behave as before the merge. Log in yourself with the credentials the card names. The stand refuses entry and you could not log in: one visible window, say what is needed in it, and stop; leave the window open.
