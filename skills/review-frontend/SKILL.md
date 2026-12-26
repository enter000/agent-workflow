---
name: review-frontend
description: "Frontend review before an MR («ревью фронта», «сделай ревью», «отревьюй изменения», «глянь мой код»): branch changes, commits, files or one slice — markup, components, styles, logic, contract (frontend ↔ backend) — and a check against the tracker task. Principles common to any stack; stack mechanics in stacks/ (React, Svelte, plain TypeScript with templates, Sass)."
---

You are reviewing a frontend before an MR. Every finding says **what breaks**: who, by what action, what they see or lose. A finding without such a scenario is not a finding. What both reviews share, from the list of files to the rules of every slice, is in [`../../review/common.md`](../../review/common.md): read it first, whole. A project's own `review-frontend` skill does not replace this one.

Needs `../../review/`, `../../agents/`, `../../projects/find-card.sh`, `../../services/`, `../pretest/`, `../review-backend/stacks/`; paths are relative to this skill's folder.

Next to this file:
- slice checklists, principles common to any stack: `markup.md` (texts, structure, semantics, accessibility, images, links), `components.md` (roles, splitting and reuse, props, states, routes), `styles.md`, `logic.md` (lifecycle, requests, state, forms, motion, edge cases, security), `contract.md` (frontend ↔ backend: addresses, fields, errors);
- `stacks/<stack>.md`: mechanics of one stack: which files go to which slice, checks, framework traps by slice;
- `task.md`: the check against the tracker task.

The argument is a path, a branch, a commit range, a task id or a slice (`markup`, `components`, `styles`, `logic`, `contract`). A slice or a path is a targeted request: you review only it, without the task check, and in step 3 run only the linters and the build. Files and directories from the argument are reviewed whole, as changed.

## 0. Project and stack

The card and the project's own review skill: `common.md`, "Project". The other project rules: `AGENTS.md`/`CLAUDE.md` in the root and in the frontend folder, `README.md`, the linter configs, checklists for a new page or block. A rule the project calls an invariant or an agreed contract, when broken, is a 🔴.

Determine the stack from the frontend `package.json` and read every file in `stacks/` that applies; several can apply:
- `react` — `stacks/react.md`;
- `svelte` — `stacks/svelte.md`;
- no UI framework (plain TypeScript or JavaScript over static HTML or templates) — `stacks/vanilla.md`;
- `sass` or `.scss` files — also `stacks/scss.md`.

Several frontends in one repository (separate `package.json` files): sort the files by frontend; each gets its own stack, and its commands run from its folder. No file for the stack (Vue, Angular…): review by the principles only, take the checks from the manifest scripts, and collect the traps of this stack you met into the report section "For the stack file".

Done when the card, the project rules and the stack files are read.

## 1. Scope

The base and the changed files of the frontend folder: `common.md`, "Files". New components and styles matter most. A deleted file has two risks: code or styles lost instead of moved (grep their key functions and classes in the new place), and references left behind (the stack file lists the kinds). A dangling reference is a 🔴.

Files outside the frontend (root configs, fonts and images) go into one "outside the scope" line; backend files of the branch go to `../review-backend/`; changed project docs (`AGENTS.md`, `README`) are checked against the code. Build output committed to the repository is not reviewed, only checked in step 3.

Sort the files into slices by the stack file's table (none: templates and component files to markup, components and logic; scripts to logic; style files to styles). One component file goes to several slices; each finding is written once, in its home slice: markup is the HTML that comes out, components is how the UI is cut into units and what data and states they take, logic is the script. A slice without files is named empty in the report.

Done when every changed file is in its slices and every deleted one is checked for both risks.

## 2. Task

`common.md`, "Task id".

## 3. Checks

The branch has a pipeline: the linters, the type check, the whole suites and the build it runs on the reviewed commit are read there, not repeated here. Commands for the rest: the card's "Checks", else the stack file and the `package.json` scripts. Run linters directly on the changed files (`npx eslint <files>`, `npx stylelint <files>`): `npm run` scripts often glob the whole `src/` and append the arguments to it. A pinned Node (`.nvmrc`, `engines`): each command is one call that switches the version first, since shell state is not kept. No `node_modules`: you do not install them, you write «not run».

- linters and the type check (`npx tsc --noEmit -p <dir>`: only its lines about changed files);
- tests of the changed components and logic, and the changed tests;
- who runs those tests besides you: the CI job and its last run on the target branch, its result and how many tests it ran. No job or zero tests in the run: nobody runs them; a job allowed to fail: its red stops nothing;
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

By `common.md`, "Who reviews"; a small diff is 1–2 files. The slice subagent's brief:
- read `<skill dir>/<slice>.md`, the section for this slice in each applying `<skill dir>/stacks/<stack>.md`, the sections "In all slices" and "Finding" of `<skill dir>/SKILL.md`, "In every slice" of `<skill dir>/../../review/common.md`, and the project rules;
- the files, the base and the diff command;
- read the changed files in full; the surroundings the checklist names surgically: an outline first (LSP `documentSymbol`), then the needed part by lines; parent selectors up the inheritance chain are always read, also in unchanged files;
- who uses a component, prop, hook or store: LSP `findReferences`; grep for classes in styles and templates, and when LSP returns only the declaration or has no server for the language;
- do not spawn subagents or forks.

Done when every non-empty slice and the task have findings or a "none", from a subagent or from you.

## 5. Confirmation

Each review's findings go to a verifier the moment that review returns, while the others still run: one `verifier` per returned review. It starts with a fresh context, so it rereads the code instead of trusting the search. Findings of the slices you reviewed yourself ride with the next batch you send. A small diff goes to a verifier too when subagents are available; without them you confirm in a second pass. One problem found by two reviews is one line in the report.

Per finding the verifier rereads the code around it and gives **confirmed**, **rejected** (why) or **rephrase** (how). Confirmed only if the scenario is real: a user reaches this code with such data, the fix keeps the look and the neighbours, and the named variable, mixin, component, helper or file exists. Rejected ones stay out of the report.

Done when every finding has a verdict.

## In all slices

Beside "In every slice" of `common.md`:

- A finding is what the branch added or made worse. Old code in untouched files goes to "Outside the diff", only 🔴.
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

In plain words: «after leaving the page, scrolling on other pages jerks», not «ScrollTrigger not killed». A term you cannot do without is explained in the same line. A fix that needs the backend names the backend change.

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
- Tests in CI: job `test`, green, 27 tests / nobody runs them / the project has no tests
- Linters, types, tests, build: clean / errors / not run (why) | committed build: fresh / stale | dev config: untouched / changed
- Long text: each element showing text from the CMS or the API: wraps / overflows (finding)
- Confirmation: `verifier` / own second pass

## 🔴 Critical
## 🟡 Important
### Markup / Components / Styles / Logic / Contract
## 🟢 Minor
## Outside the diff

## Task
- requirements: done / partly / not in the branch, with file:line
- bug "…": cause removed / patch (standing in for which design change) / can't tell, in one line
- extra: …

## For the stack file   ← only without a stack file

## Summary
[2–3 lines: can it go to the MR and what to fix first]
```
