---
name: review-frontend
description: "Frontend review before an MR («ревью фронта», «сделай ревью», «отревьюй изменения», «глянь мой код»): branch changes, commits, files or one slice — markup, components, styles, logic, contract (frontend ↔ backend) — and a check against the tracker task. Principles common to any stack; stack mechanics in stacks/ (React, Svelte, plain TypeScript with templates, Sass)."
---

You are reviewing a frontend before an MR. Every finding says **what breaks**: who, by what action, what they see or lose. A finding without such a scenario is not a finding. A project's own `review-frontend` skill (`.claude/skills/` or `.agents/skills/`) does not replace this one: it is read with the project rules.

Needs `../../projects/find-card.sh`, `../../services/`, `../pretest/`, `../review-backend/stacks/`; paths are relative to this skill's folder.

Next to this file:
- slice checklists, principles common to any stack: `markup.md` (texts, structure, semantics, accessibility, images, links), `components.md` (roles, splitting and reuse, props, states, routes), `styles.md`, `logic.md` (lifecycle, requests, state, forms, motion, edge cases, security), `contract.md` (frontend ↔ backend: addresses, fields, errors);
- `stacks/<stack>.md`: mechanics of one stack: which files go to which slice, checks, framework traps by slice;
- `task.md`: the check against the tracker task.

The argument is a path, a branch, a commit range, a task id or a slice (`markup`, `components`, `styles`, `logic`, `contract`). A slice or a path is a targeted request: you review only it, without the task check, and in step 3 run only the linters and the build. Files and directories from the argument are reviewed whole, as changed.

## 0. Project and stack

Run `../../projects/find-card.sh` from the project folder: the card gives "Tracker", "Checks", "Browsers", "Language" and the MR target. No card: these come from the repository and the user.

Read the project rules: `AGENTS.md`/`CLAUDE.md` in the root and in the frontend folder, `README.md`, the linter configs, checklists for a new page or block, and every file of the project's own review skill (`.claude/skills/review-frontend/`, `.agents/skills/review-frontend/`, found from the root and the frontend folder). From that skill only what is about this project counts: its folders, files, components, conventions and extra checks; its general review rules give way to this skill. Where the project rules differ from the checklists here, the project wins. A rule the project calls an invariant or an agreed contract, when broken, is a 🔴.

Determine the stack from the frontend `package.json` and read every file in `stacks/` that applies; several can apply:
- `react` — `stacks/react.md`;
- `svelte` — `stacks/svelte.md`;
- no UI framework (plain TypeScript or JavaScript over static HTML or templates) — `stacks/vanilla.md`;
- `sass` or `.scss` files — also `stacks/scss.md`.

Several frontends in one repository (separate `package.json` files): sort the files by frontend; each gets its own stack, and its commands run from its folder. No file for the stack (Vue, Angular…): review by the principles only, take the checks from the manifest scripts, and collect the traps of this stack you met into the report section "For the stack file".

Done when the card, the project rules and the stack files are read.

## 1. Scope

`git fetch origin` first; git commands from the repository root. The base is the branch the MR goes to: the user's word; else the task's feature branch, if this branch was forked from it; else the card's MR target; else the default branch (`git symbolic-ref --short refs/remotes/origin/HEAD`). Unsure between two: ask, the whole file list depends on it. A branch stacked on another open branch: the base is where its MR goes; write it in the report.

With a path, a branch or commits in the argument, take them. A repeat review: the task file (`~/.workflow/tasks/<project>/<id>.md`) has `Reviewed: <sha>` and `git merge-base --is-ancestor <sha> HEAD` succeeds. Then the files are those of `git diff --name-only <sha>..HEAD` and the working tree; a finding the task file lists as left with a reason is not raised again, and an earlier finding returns only where these commits touched its lines. `<sha>` gone from the branch (a rebase): a full review. Otherwise the changed files of the frontend folder:
- committed: `git diff --name-only --diff-filter=d <base>...HEAD -- <dir>`;
- working tree: `git diff --name-only --diff-filter=d HEAD -- <dir>`;
- new: `git ls-files --others --exclude-standard <dir>`: new components and styles matter most;
- deleted: the same with `--diff-filter=D`; old content with `git show <base>:<path>`. Two risks: code or styles lost instead of moved (grep their key functions and classes in the new place), and references left behind (the stack file lists the kinds). A dangling reference is a 🔴.

Files outside the frontend (root configs, fonts and images) go into one "outside the scope" line; backend files of the branch go to `../review-backend/`; changed project docs (`AGENTS.md`, `README`) are checked against the code. Build output committed to the repository is not reviewed, only checked in step 3.

Sort the files into slices by the stack file's table (none: templates and component files to markup, components and logic; scripts to logic; style files to styles). One component file goes to several slices; each finding is written once, in its home slice: markup is the HTML that comes out, components is how the UI is cut into units and what data and states they take, logic is the script. A slice without files is named empty in the report.

Done when every changed file is in its slices and every deleted one is checked for both risks.

## 2. Task

The task id: from the argument, the commit prefix or the branch name in the format of the card's "Tracker" (a task key `<Key>-<n>`, `feature/<Key>-<n>_…`). Several: take all. None: ask the user; no task or no tracker access: skip the task check and say so in the report.

## 3. Checks

Commands: the card's "Checks", else the stack file and the `package.json` scripts. Run linters directly on the changed files (`npx eslint <files>`, `npx stylelint <files>`): `npm run` scripts often glob the whole `src/` and append the arguments to it. A pinned Node (`.nvmrc`, `engines`): each command is one call that switches the version first, since shell state is not kept. No `node_modules`: you do not install them, you write «not run».

- linters and the type check (`npx tsc --noEmit -p <dir>`: only its lines about changed files);
- tests of the changed components and logic, and the changed tests;
- the build (`npm run build`);
- the project's other checks on the changed files: typograf on templates, story tests, duplicates (jscpd), dead code (knip);
- debug output in added lines: `git diff <base>...HEAD -- <dir> | grep -nE '^\+.*(console\.(log|debug)|debugger)'`;
- `package.json` or the lock file changed: is the package needed, and the bundle size before and after;
- shared dev config changed (dev server proxy, ports, env defaults) without the task asking: colleagues' dev server goes elsewhere;
- build output committed for the server: rebuild and `cmp` it with the committed copy; for scripts, the last commit touching the output is not older than the last commit touching its sources (`git merge-base --is-ancestor`);
- several builds for different audiences: strings found only in one audience's code are absent from the other build's output.

🔴: an error of a check in a changed file, a failed test or build, a stale committed build, changed dev config, one audience's code in another's build. 🟡: a linter warning in diff lines, debug output, a changed dependency, a copy touching diff lines, dead code the branch left. Old errors in untouched files you do not look at. What the linters enforce you do not review by hand; a rule the config switches off (for example `react-hooks/exhaustive-deps`) stays on the checklists, and so does what no linter sees (style inheritance).

Done when each check has run or the reason it did not is written down.

## 4. Review

**Small diff** (1–2 files) or no subagents: you review yourself, slice by slice and by `task.md`; confirmation per step 5.

**Otherwise** parallel `general-purpose` subagents on Fable when the change is big or risky (more than about 200 changed lines of code, or it touches how data is counted or stored, security, masking or privacy, access and roles, money, migrations, or code installed on people's computers) and on the session's model otherwise (name the model in the `model` parameter; leave the parameter out when the session already runs on it), all in one message: one per slice big enough to repay a subagent's start-up reading (the project rules, its checklist and stack section), and one for the task; the small slices you review yourself. The task subagent gets the task ids, the card path, the skill folder, the file list and the diff command, and works by `<skill dir>/task.md`. The slice subagent's prompt, in English:
- read `<skill dir>/<slice>.md`, the section for this slice in each applying `<skill dir>/stacks/<stack>.md`, the sections "In all slices" and "Finding" of `<skill dir>/SKILL.md`, and the project rules;
- the files, the base and the diff command;
- each message carries every call whose input you already know: the first one loads LSP (ToolSearch `select:LSP`) and reads the checklist files and all the changed files of the slice at once, one call per file; a call waits for the next message only when it needs a result you do not have yet;
- read the changed files in full; the surroundings the checklist names surgically: an outline first (LSP `documentSymbol`), then the needed part by lines; parent selectors up the inheritance chain are always read, also in unchanged files;
- who uses a component, prop, hook or store: LSP `findReferences`; grep for classes in styles and templates, and when LSP returns only the declaration or has no server for the language;
- read-only: no edits, checkout or commits, no dev server that writes data; do not spawn subagents or forks;
- when the subagent runs on Fable: `Do not call the advisor tool.`;
- return findings in the "Finding" format, in English; quote code and strings as they are.

Done when every non-empty slice and the task have findings or a "none", from a subagent or from you.

## 5. Confirmation

Each review's findings go to a verifier the moment that review returns, while the others still run: one subagent per returned review, with the same restrictions, on a **different** model from the one that searched, the strongest of the rest except Fable: their blind spots do not overlap. Findings of the slices you reviewed yourself ride with the next batch you send. No other model is available, or the call fails for lack of access: repeat it on the searching model and write in the report that the same model confirmed. A small diff goes to a verifier too when subagents are available; without them you confirm in a second pass. One problem found by two reviews is one line in the report.

Per finding the verifier rereads the code around it and gives **confirmed**, **rejected** (why) or **rephrase** (how). Confirmed only if the scenario is real: a user reaches this code with such data, the fix keeps the look and the neighbours, and the named variable, mixin, component, helper or file exists. Rejected ones stay out of the report.

Done when every finding has a verdict.

## In all slices

- The reference is a neighbour of the same type: a page against a page, a block against a block, a style module against a module. A difference without a reason is a 🟡.
- A finding is what the branch added or made worse. Old code in untouched files goes to "Outside the diff", only 🔴.
- A decision explained in the project rules, a README, a commit body of the branch (`git log --format=%B <base>..HEAD`) or the task file's Decisions is the norm. A workaround, a constant or an unusual order with its reason in none of them is a 🟢 "reason missing": it goes into the commit body.
- A new comment in the diff is a finding: the reason belongs in the commit body, the explanation in names, functions and constants. A comment a tool reads (linter and type-checker directives, apidoc), a reason next to a skipped or masked check in a test file and the kinds the project rules ask for pass. A stub (`TODO`, `placeholder`) and commented-out code are findings.
- The branch rewrites or deletes old lines the task does not explain: their reason first, looked up as `../task/SKILL.md` step 6 says (commit, MR, task). A removed workaround whose reason still holds is rated by what comes back.
- Dead code the branch left: files, classes, tokens, props, imports, icons, store keys, mock fields; a modifier in markup without styles and a selector without markup (grep both ways).
- Reuse: an existing helper, component, mixin or library function (`gsap.utils.clamp`, not a hand-written clamp) beats a new one; a repeated magic number becomes a named constant where the project keeps them.
- With path aliases in the project, a relative import climbing more than one level (`../../`) is a finding; inside one component folder relative paths are the norm.
- Refactoring of neighbouring code the task does not need: a line in "Extra" of the task check.
- Behaviour described in `AGENTS.md`, `CLAUDE.md` or a block README changes: the document changes in the same branch.
- A claim about the look (overlaps, overflows, shifted) rests on a measurement in a browser (`getBoundingClientRect` at the widths), or goes into the report as a risk for `../pretest/` with its scenario.

## Finding

```
<severity> <file:line> — what breaks (who, by what action, what they see or lose). Fix: what to do.
```

In plain words: «after leaving the page, scrolling on other pages jerks», not «ScrollTrigger not killed». A term you cannot do without is explained in the same line. A fix that needs the backend names the backend change. One defect in several places is one finding: its line lists every `file:line`, or the pattern and the count when there are more than five.

- 🔴 — a failed check, a bug, a race, a leak of a listener, timer or animation, a broken render or layout, a dangling reference, wrong data or figures on screen, a file that will not reach the site, data or code a role must not see, a script injection, an unmet requirement of the task;
- 🟡 — a difference from the project rules, the checklists and the neighbours;
- 🟢 — minor issues.

## Report

In the card's "Language", else the user's. Findings by descending severity. With a task file, the review of a branch writes `Reviewed: <HEAD sha>` there and, once the user or the fix round has settled them, the findings left with a reason. A small diff or a slice from the argument: the scope, the findings and a summary in 1–2 lines. A full review:

```
# Frontend review

## Scope
- Stack: … (stack files) | Base: … | Project rules: …
- Markup: … | Components: … | Styles: … | Logic: … | Contract: … or "empty" | Task: <id> or "none" (why)
- Outside the scope: …
- Linters, types, tests, build: clean / errors / not run (why) | committed build: fresh / stale | dev config: untouched / changed
- Long text: each element showing text from the CMS or the API: wraps / overflows (finding)
- Confirmation: other model / same model

## 🔴 Critical
## 🟡 Important
### Markup / Components / Styles / Logic / Contract
## 🟢 Minor
## Outside the diff

## Task
- requirements: done / partly / not in the branch, with file:line
- extra: …

## For the stack file   ← only without a stack file

## Summary
[2–3 lines: can it go to the MR and what to fix first]
```

A finding returned by two slices is written once.
