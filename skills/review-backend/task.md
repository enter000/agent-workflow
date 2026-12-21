# Task check

You check the changes against what the tracker task asks for: is everything done, is there
nothing extra, and does the code not contradict the decisions from the task. The code does not know who may see and do what —
only the task knows that, so this is where errors that are not visible from the code are caught.

## 1. Read the task

- How to read it: the card's "Tracker" and the tracker's file the card names; without the tracker's tools, the command that file gives, else the copy of the task the brief names. Neither: return «task not read» with the reason.
- The description and all comments, page by page until the pages run out. Comments go from newest to
  oldest. Edits, answers to questions and test-review items change the description: a later decision outweighs an
  earlier one, an answer from the lead or manager ("we are not doing it") removes a requirement.
- You do not open Figma links: the frontend developer checks the mockup.

Done when the description and all comments have been read.

## 2. Make the list of requirements

Each requirement is one checkable line: what to do and the source (the description or a comment with its date).
As separate lines, write out what matters most for the backend and is lost most often:

- **who**: which roles and whose resources — who can do the action, who sees which fields (contacts, address,
  personal data), who gets a refusal;
- **what exactly**: fields and their source (which id, which value — "the task needs `source_id`, not
  `vacancy_id`"), conditions ("show it if the city has vacancies"), limits and time limits;
- **edges**: empty state, a repeated action, cancellation, errors and their texts for the user;
- **contract with the frontend**: response format, field names, error codes, if the task or the comments
  specify them.

Test-review items — with the item number; you do not check items with the PASS status.

## 3. Check against the changes

For each requirement — a status with evidence:

- **done** — the `file:line` where it is visible;
- **partly done** — what is there, what is missing;
- **contradicts** — the code does otherwise than decided in the task (`file:line` and a quote of the decision);
- **not in the branch** — a task can have several MRs, and some requirements are on the frontend, so this is not always
  an error: say whether the requirement seems to belong to these changes.

A requirement that can be read two ways is not a finding but a question: what is unclear and how it is done
now.

Done when every requirement in the list has a status.

## 4. Extra

Changes the task does not ask for: new fields in responses, endpoints, rules, refactoring of neighbouring
code. Each — `file:line` and one line on what was done. A new field with personal data in a response
that the task does not ask for is an access finding, not just extra.

## 5. Bug fix

Only when the task or a comment reports wrong existing behaviour; a test-review item about a defect counts. Each
bug separately:

1. **Path to the error.** One concrete example, from the starting state and the input to the wrong result, step
   by step, with real names and values from the code; the step where it goes wrong with `file:line`. A step you
   cannot trace in the code is marked as a guess.
2. **Where the fix intervenes.** The same example with the fix: the step that now goes differently.
3. **Root cause and structural cause.** The root cause is what went wrong in this run. The structural cause is
   why the design let it happen: ask «why could the code do that at all?» until the answer is a decision about
   where state lives, who owns an action, or what a function assumes about its input and callers.
4. **Verdict.** **cause removed** — the design changed so the failure can no longer happen. **patch** —
   a flag, a guard, a check, a retry or a wait keeps the old design working; name the design change it stands in
   for and whether that change is out of proportion to the bug. **can't tell** — which evidence is missing. A
   second patch for the same structural cause, in this branch or in the code around it, means the design no
   longer holds: a 🟡 finding.
5. **Same cause elsewhere.** Other endpoints, callers and inputs that rely on the same decision: for each, can
   the same failure happen there, and was it checked. A reachable one is a finding.

Done when every bug has a verdict and every place relying on the same decision is marked checked or not.

## What to return

The list of requirements with statuses, questions on ambiguous requirements, the list of extras, the verdict of
each bug with its root and structural cause, and 🔴 findings for requirements that belong to these changes and
are not done or are done the opposite way.
