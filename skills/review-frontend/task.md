# Task check

You check the changes against what the tracker task asks: is everything done and is nothing extra. How to read the task: the card's "Tracker" and the tracker's file the card names; without the tracker's tools, the command that file gives, else the copy of the task the brief names. Neither: return «task not read» with the reason.

You work by reading: the task, the diff and the files. Runs belong elsewhere: linters, the type check and the build to step 3 of `SKILL.md`, the browser to `../pretest/`. A requirement only a run can show (motion, scrolling, a gesture) is **done** with its `file:line` plus the scenario for `../pretest/`.

## 1. Read the task

- The description and all comments; comments come newest first. Edits, answers to questions and QA review items change the description: a later decision outweighs an earlier one, and the lead's or manager's answer ("we are not doing it") removes a requirement.
- Design links you do not open: the mockup is checked by `../pretest/`.

Done when the description and all comments are read.

## 2. Requirements

Each requirement is one checkable line: what to do and its source (the description, or a comment with its date). Edge cases and states from the task (empty, loading, error, long text, each role) are separate lines. QA review items keep their number; items with the PASS status are not checked.

## 3. Check against the changes

Per requirement, a status with evidence:
- **done**: the `file:line` where it is visible;
- **partly**: what is there, what is missing;
- **not in the branch**: a task can have several MRs and a backend part, so this is not always an error; say whether the requirement seems to belong to these changes (this frontend, the files the branch touches).

Done when every requirement has a status.

## 4. Extra

Changes the task does not ask for: refactoring of neighbouring components, new props, fields, states, events, requests, dependencies. Each: `file:line` and one line on what was done.

## 5. Bug fix

Only when the task or a comment reports wrong existing behaviour; a QA review item about a defect counts. Each bug separately, by section 5 of `../review-backend/task.md`: the path to the error, the root and the structural cause, the verdict, the same cause elsewhere. On the frontend a patch is also a delay, an `!important`, a raised `z-index`, a forced re-render or a flag over the old state; the places that rely on the same decision are other components, pages, states and widths.

Done when every bug has a verdict and every such place is marked checked or not.

## What to return

The requirements with statuses, the extras, the verdict of each bug with its root and structural cause, and a 🔴 finding for each requirement that belongs to these changes and is not done.
