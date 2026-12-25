# <Project>

<!-- An empty field or "no" skips its step. The card's folder name is up to you: the project is found by Remote, which must stay in backticks. -->

- **Remote:** `<group/project from git remote get-url origin without .git; no remote: full path to the repository folder>`
- **Services:** <files from services/: gitlab or github, figma…; the tracker: path to its local file, e.g. `~/.workflow/services/<tracker>.md`>
- **Language:** <language of comments and questions>; MR descriptions in <language>; commits and MR titles in English

## Tracker

<project: id, task link format; branch name and commit prefix, or "the hook adds the prefix">

## Design

<files: the main one, the one for MCP; what to read it with; which to link to>

## Risks

<where a mistake costs most or is expensive to fix: each area (lead forms, payments, sign-in, personal data, analytics events, imports, SEO) with its files or routes and what a mistake there does; "none" for a project with no such area>

## Checks

Check command: <one command that runs every check below and exits 0 only when the branch adds no problem; optional>

<commands, or the section of AGENTS.md / CLAUDE.md>

<optional, for an internal tool: "one reviewer" (no subagent per slice), who confirms its findings, and which browser checks are enough>

## Browsers

<supported browsers with floor versions and where they come from (analytics, the client); the real phones step 3 of pretest takes>

## Worktree

<how to prepare one: install command, local settings to copy, dev server port; permanent local files in the main folder that belong to no task; where worktrees live; whether the main folder may leave the default branch>

## Local backend

<how to start the backend locally and load test data; where it takes its code from (the main folder or the worktree); "none: <why>">

## MR

<default target; assignee; reviewer or "none"; who reads the description; its sections for a task and for an issue>

## Comment

<whom to mention: name, id; content>

## Questions

<where a question goes when no source settles it, and to whom: the task, the design file; no chats>

## People

<who decides or does what outside the code: name, tracker id, the subjects (content, analytics, legal, design, releases); who is mentioned only for some of them. The agent writes to them in the task by itself>

## Columns

<column ids and when each applies; the no-QA label and the column after QA, for a task where nothing changes for people; Hold, if the board has one: where a merged task waits for the deploy; the waiting column (Feedback), if the board has one: where a task waits for someone's answer>

## Issues

<GitLab or GitHub issues from QA or another team: board link; side labels (ours, theirs, both) and other labels; columns; what happens after our MR merges; files next to this card with the other side's repository, people, reply formulas and templates>

## Merge

<who merges: the user or the agent on the user's word (the default), or the reviewer (then the chain ends at the open MR); what to check afterwards>

## Stands

<addresses, branch behind each, how a merge reaches each and how to tell it is there (a CI job, the served bundle, the commit on the server); the agent logs in to test accounts itself: where the credentials are>

## Release

<how a checked batch reaches production: the steps, the proof, the rollback, who gives the word; "none: <who releases and when>" when a batch ends on the stand>

Batch: <how many tasks go to production together, e.g. 10; "no limit" when the work ends on the stand>

## Extra steps

<what and after which step>

## Findings

<where a finding outside the current task goes: project, list id; bug vs improvement: title prefix and labels; assignee and due date, or none and who approves; what a fix also affects and what the task should say about it>

## Gotchas
