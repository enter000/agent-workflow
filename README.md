# agent-workflow

Skills that carry a frontend or full-stack development task from a tracker link to a merged merge request: read the task and the mockup, write the code, check the result against the design before QA, push, open the MR, merge after the checks where the project card allows it, otherwise only on the developer's word, and comment in the tracker once the merge is on the stand.

The skills hold the flow that is the same in every project. What differs between projects (tracker ids, branch names, reviewers, stands (the test servers QA checks on), test accounts, who merges) lives in a local **project card** that the skills read. A task link is enough to start: the chain runs by itself up to the open MR and asks the developer only what no source settles.

Built for one setup and tested on it: GitLab, Figma and Chrome on macOS, with the tracker described in a local services file. The review skills (`review-frontend`, `review-backend`) work on their own in any git repository. GitHub works too, through `services/github.md`.

## Skills

| Skill | What it does |
|---|---|
| `task` | Takes a task into work or resumes one, from a tracker link or number, a GitLab issue, or plain requirements text: project card, task file, target branch, worktree, questions, code, check, showing. A series of items runs side by side, as many as `services/lanes.py` finds this computer has room for (three at most). A queue, several tracker tasks named once, runs the same way without a go-ahead for each, in batches whose size the card sets (ten by default): each batch is checked on the stand and, where the card describes a release, goes to production, naming the queue being the yes. The main chat only passes work on: every item, the backlog and the release go to agents with a clean context. No stops for you in between: choices are made by recommendation and listed at the end, unless you ask to decide together. |
| `task-gaps` | Writes a task up from what was sent, with a digest instead of a bare link, and checks what a new page, landing, form or campaign still owes before it is estimated: who decides, the dates and the page after them, where people's data goes, legal words and rights, visits, materials, launch, a final design. One message per person with all their questions, and an estimate split into what is known and what each open answer adds. |
| `design-gaps` | Goes through a design before any code and names the screens, states and motion it lacks (empty, loading, failed, locked, several at once, between widths), sorted into what the designer draws, what the manager decides and what is built by a pattern already drawn; after the designer's round, checks what was added. |
| `pretest` | Checks a task against its design and spec before QA: frame list, checks without a browser, browser and Safari checks, what could not be verified, the stand after the merge. A photo or a still the page has to look like is compared zone by zone by an agent that did not build it. A small change outside the risky areas goes light, without other subagents. |
| `ship-task` | Ships a finished task: push, MR, the merge (by the agent after a "would merge" call where the card allows it, else on the developer's word), then the tracker comment and the column once the merge is on the stand: To test, or past QA with a label when nothing changes for people. Runs after `task` by itself. |
| `review-frontend` | Frontend review of a branch before an MR: task, markup, components, styles, logic, the frontend ↔ backend contract; stack mechanics in `stacks/` (React, Svelte, plain TypeScript with templates, Sass). A project's own copy of the skill is read for that project's rules; the general rules come from this one. |
| `review-backend` | Backend review of a branch before an MR: data, database, access, structure, the backend ↔ frontend contract, tests; stack mechanics in `stacks/` (Laravel, Node.js). What it shares with `review-frontend` is in [`review/common.md`](review/common.md). |
| `issue` | Works through GitLab issues filed by QA or another team: confirms each point on the stand, decides whose fix it is, labels and replies, fixes ours. |
| `evidence` | Collects evidence before telling another team that a problem is on their side. |
| `recheck` | Shows the audit's page for a night or for one task, and goes back over work already merged: takes the audit's page, does what each flagged MR missed (the review, the check of the result, the task file) and rebuilds the page. |
| `finding` | Files a bug or an improvement noticed outside the current task as a tracker task, without asking first, and reports it after. |

[`prompts/`](prompts) is a plugin for people who work in ChatGPT and write no code, with two skills: [`task-brief`](prompts/skills/task-brief/SKILL.md) turns a few words and a link into a written-up task with questions, [`mockup-check`](prompts/skills/mockup-check/SKILL.md) checks a mockup before it goes to development. They answer in the language of the person. Install: download [`task-handoff.zip`](https://github.com/enter000/agent-workflow/raw/main/prompts/task-handoff.zip), then on chatgpt.com Plugins > Add > Upload plugin archive, Add plugin, Connect; start a message with `@Task handoff`. The upload is a copy: a new version is uploaded again. For the ChatGPT desktop app: `npx skills add https://github.com/enter000/agent-workflow/tree/main/prompts -g -a codex -y`. After a change to a skill raise `version` in `plugin.json` and run `zip -X -r task-handoff.zip plugin.json skills` in `prompts/`.

Trigger phrases are in English and Russian, the author's working language; a request in another language is matched by meaning.

Hooks that come with the `workflow` plugin (the Python ones need `python3`):

- `hooks/block-code-comments.py`: after each file the agent writes or edits, and after each commit it makes from the shell, a new code comment stops the agent until it rewrites the code instead (a clearer name, a function, a constant) and puts the reason in the commit message. Comments a tool reads (linter and type-checker directives, `make help` texts and the like) pass, and so does a reason next to a skipped or masked check in a test file. A team that writes comments disables the plugin's hooks or forks without this one.
  `pretest` runs the same check over a whole branch (`python3 hooks/block-code-comments.py --branch <target>`) for edits made outside the agent.
- `hooks/after-compact.py`: right after a context compaction, it has the agent reread the task file.
- `hooks/series.py`: keeps a task or a series going while you are away. The agent switches it on for its own session when it starts and off when nothing can go on without you; in between, a reply that asks you something or stops with nothing running is sent back. In a series it also keeps the main chat out of project files and the browser: that work belongs to its agents. After your «стоп» it refuses new items while the running ones finish. Starting a series is your word for its merges and, where the project card has a "Release", for its releases (one task stops at the stand); what stays yours is listed in `skills/task/SKILL.md`, "Without the user".
- `hooks/clock.py`: gives the agent the time with every message of yours and once in fifteen minutes of a long turn; by itself it has no clock. `services/pace.py` counts from the transcripts how long the items of a series really took, and how big an item still fits before the hour you named.
- `hooks/whole-skill.py`: when the main chat has read a part of `pretest` or `ship-task` from the file, one note tells it to load the skill: what counts as checked and what holds a merge stands near the end.
- `hooks/agent-rows.tsx`: each row in the list of running agents says what the task is, how long it has run and what the agent does now, at no cost to the context. An agent that makes no tool call for fifteen minutes gets its row marked, and the main agent one message to look into it.

`projects/audit.py` (GitLab, run inside the repository) answers "was every merged MR done by the standard?" without asking the agent: the review from the review subagents' own transcripts (by the checklist or not, lines changed after it), the comparison with a picture the page has to look like, the pipeline, the deployments to the stand and production, the tracker task through a script of yours, the task file. It prints what is missing and writes a page with `--html` (in Russian).

`projects/merge_gate.py` makes that check impossible to forget: linked as `glab` in a folder that comes before the real one in PATH (`ln -s "$PWD/projects/merge_gate.py" ~/.local/bin/glab`), it lets every call through, but in an agent's session a merge without its review or task file does not start, nor a release with an unfinished MR in it, nor any merge into `develop` or production while another session is releasing the project.

`projects/returns.py` (GitLab) counts the merged MRs that brought a fault somebody found after the merge, QA or yourselves. The agent records each one when it ships the fix; git blame names the candidates.

`evals/` holds situations with one right answer each: what the agent settles alone in a series, what it leaves to you, which phrase opens which skill. `claude plugin eval . --ablation none --allow-tools "Read(/$PWD/**)"` runs them in fresh sessions (they count against your plan) and names every rule the agent read differently; run it after changing the skills' texts.

One command comes with it too, on the agent's PATH while the plugin is enabled (it needs `python3`):

- `bin/env-read`: `env-read [file…]` prints `.env` files with secret values shown as `<hidden, N chars>`, so the agent reads hosts, ports, URLs and flags without seeing the keys. Hidden: values under a secret's name (`KEY`, `TOKEN`, `SECRET`, `PASSWORD`…), known key formats, long random strings, and inside a URL its password and key-like parts. Local placeholders (`secret`, `root`, `null`) and values equal to `.env.example` print as they are. It reads only files named `.env*` or `*.env`. A plugin cannot grant permissions or add standing instructions, so two lines are yours to add. In `~/.claude/settings.json`, the command without a prompt and plain reads of env files denied:

  ```json
  "permissions": {
    "allow": ["Bash(env-read)", "Bash(env-read *)"],
    "deny": ["Read(**/.env)", "Read(**/.env.local)", "Read(**/.env.*.local)"]
  }
  ```

  In `~/.claude/CLAUDE.md`: «Read a `.env` file with `env-read <file>…`, piped to `grep` for one variable. A hidden value the work needs is a question to me.» The deny rules stop `cat` and `grep` on a named env file; a recursive search over a folder or a script that opens the file still reads it.

## Roles

The skills hand part of the work to five agents and call them by role. A role's model, effort and tools are set in one place, its file in [`agents/`](agents):

| Role | What it does |
|---|---|
| `reviewer` | Reviews a big or risky change, or one slice of it. Its description says what counts as big or risky. |
| `verifier` | Confirms the review's findings in a fresh context; reviews the changes that are neither big nor risky, small ones aside. |
| `browser` | Checks a build in the browser, a simulator or a real phone against the frames and scenarios. |
| `comparer` | Compares the build with a photo or a still it has to look like, zone by zone, and returns every difference with a captioned sheet. |
| `editor` | Runs texts in the developer's name through the humanizer. |

The code is written by your own session, at the model and effort you set there.

Each role lists only the tools it needs, so it starts with far less context than a general-purpose subagent, which inherits every connector. Your browser or Figma server has another name than in `agents/browser.md`: add it there, in your fork of the repository. The tracker's tools are on no list, since every tracker names them its own way: `reviewer` and `verifier` read the task with the shell command your tracker file gives, else from a copy the brief names.

On another coding agent (Codex, Cursor, OpenCode), create five agents with the same names, your own models and the text of these files; each tool has its own format for them. The rest of the plugin is written for Claude Code.

## Install

In Claude Code:

```
/plugin marketplace add enter000/agent-workflow
/plugin install workflow@agent-workflow
```

The skills then appear as `workflow:task`, `workflow:pretest` and so on. Paste a task link and the agent picks up `task`.

Only the two review skills, without the rest of the chain: `/plugin install review@agent-workflow` after the same `marketplace add`. Install one of the two plugins: `workflow` already contains the reviews.

The self-check comes as a plugin of its own and is not part of `workflow`: `/plugin install self-check@agent-workflow`. Before a reply with questions to the user or "not checked" items ends the turn, it has the agent check them itself once; a log and a weekly review show what that changed. How it works and the review are in [`self-check/README.md`](self-check/README.md).

Commit messages and merge request titles in English come as a plugin of their own too: `/plugin install english-commits@agent-workflow`. A `git`, `glab` or `gh` command with Cyrillic in either does not run, and the agent rewrites the text. It also works in OpenCode: [`english-commits/README.md`](english-commits/README.md).

## Quick start: reviews with no setup

The two review skills need no card and no services. In any git repository, on a branch with changes, ask "review my branch": `review-frontend` or `review-backend` (picked by the diff) reviews it against the branch it will merge into and reports findings by severity, each with who is affected and the fix (the backend review also rates how likely it is). Without a task id or tracker access the check against the task is skipped; the backend review may add a temporary test to call an endpoint once and removes it afterwards. The full chain, from a task link to the MR, needs a project card and the tools below.

## What the chain needs

| Tool | What for | Used by |
|---|---|---|
| Your tracker's MCP server, described in a local services file (see Services) | tasks, comments, columns | `task`, `ship-task`, `finding`, the task check of both reviews |
| [`glab`](https://gitlab.com/gitlab-org/cli) | MRs, issues, pipelines, the branch sweep | `task`, `ship-task`, `issue`, `evidence` |
| [`gh`](https://cli.github.com) | the same on GitHub: PRs, issues, checks, the branch sweep | `task`, `ship-task`, `issue`, `evidence` |
| [Figma MCP server](https://developers.figma.com/docs/figma-mcp-server/) | reading the mockup | `task`, `pretest`, `design-gaps` |
| [Chrome DevTools MCP server](https://github.com/ChromeDevTools/chrome-devtools-mcp) | the browser check of a local build | `pretest`, `issue` |
| [Claude in Chrome](https://code.claude.com/docs/en/chrome) | the developer's signed-in browser: Figma pages MCP cannot open, Figma comments, a device cloud that works in the browser | `pretest`, `design-gaps`, questions to the designer |
| `python3` | the plugin's Python hooks (the clock, no new code comments, the task file reread after a compaction, a series that does not stop to ask, a checking skill read whole) and `env-read` | `hooks/`, `bin/` |
| [Modern Web Guidance](https://github.com/GoogleChrome/modern-web-guidance), its guides as local files | building an overlay, a carousel, a form or an animation on the platform instead of own JS | optional, `task`, `pretest` |
| [`ffmpeg`](https://ffmpeg.org) | the captioned "mockup / before / now" picture | optional |
| A Figma [access token](https://developers.figma.com/docs/rest-api/authentication/) in `FIGMA_TOKEN` or the macOS keychain item `figma-token`, and Node 22+ | comparing a page with its frame by numbers, [`design-diff.mjs`](skills/pretest/tools/design-diff.mjs) | optional, `pretest` |
| [Playwright](https://playwright.dev) with its Chromium and WebKit, in the project's `node_modules` or linked as `~/.workflow/playwright` | one run over every page and width in both engines, with shots and the errors found (`skills/pretest/tools/walk.mjs`) |
| Xcode with an iOS simulator | Mobile Safari checks | optional, `pretest` |
| A device cloud, one or several, listed in `~/.workflow/services/devices.md` ([`services/devices.md`](services/devices.md) shows the table); guides are there for [BrowserStack Live](https://www.browserstack.com/live) and [TestMu Embody](https://www.testmuai.com/) | real phones; `services/devices.py` keeps one line for them, so that two sessions do not end each other's check | optional, `pretest` |

## Project cards

A card is a Markdown file at `~/.workflow/projects/<any name>/card.md`, outside the repository and outside git. Start from [`projects/_template/card.md`](projects/_template/card.md); [`projects/_example/card.md`](projects/_example/card.md) is a filled one for a made-up project. The skills find the card of the current folder with [`projects/find-card.sh`](projects/find-card.sh), which matches the card's `Remote` line against `git remote get-url origin`. An empty field or "no" skips its step. A folder without a card still works: the agent asks for the few facts it cannot read from the repository and stops before anything that goes outside.

Task files (stage, decisions, questions, what was not verified) are kept in `~/.workflow/tasks/<project>/<id>.md`, so a new session or a context compaction continues where the last one stopped. Right after a compaction the plugin's hook [`hooks/after-compact.py`](hooks/after-compact.py) has the agent reread the task file named last in the session; a file containing the words "after any compaction" (a long work's state file) wins over it.

## Services

How each external tool is used, in [`services/`](services): GitLab and GitHub (MRs or PRs, issues, pipelines, and `sweep.py`, which removes merged worktrees and branches on either), Figma, Chrome DevTools, Modern Web Guidance, device clouds (BrowserStack, TestMu Embody, and `devices.py`, the line for real phones), turns for a project's release and shared parts between sessions ([`services/turns.md`](services/turns.md), the same `devices.py`), mutation testing (Infection, Stryker), Pachca (chat; the agent only drafts messages there). A card lists the services its project uses.

The tracker has no file here: write `~/.workflow/services/<tracker>.md` (how to read a task, with a shell command for it if there is one, comment with a mention, create a task, move it to a column, log time; a write counts as done when a read-back shows it) and give its path in the card's **Services**.

Another code host: fork the repository, add `services/<name>.md` modelled on `gitlab.md` or `github.md`, list it in the card's **Services**, change the skills where they name GitLab directly (task ids in commits, branch names), and install the plugin from your fork. The `issue` skill has been run on GitLab only.

## Optional tools

- [humanizer](https://github.com/blader/humanizer): tracker comments in the developer's name go through it when installed (the `editor` role).
- [Martian Explainer](https://github.com/evilmartians/martian-explainer) (`/mex`): when installed, the decisions the agent made without a source are shown there for review; otherwise as a text list.
- `ffmpeg`: builds the captioned "mockup / before / now" picture that goes with each visual question or decision; without it the shots go separately.

A tool a step needs is missing: the agent says so once, with what it uses instead, and asks whether to install it. "Without it" is kept in `~/.workflow/tools.md`, and the agent does not ask again.

## What the agent does without asking

- With a project card, at shipping: pushes the branch, opens the MR, posts the tracker comment and moves the task's column. In `issue`: sets labels and replies in each GitLab issue. A comment to the designer in Figma, when the mockup stays unclear after reading it all, goes through the internal API of the developer's signed-in browser tab. Without a card, shipping stops before the push and `issue` asks the developer for the board and labels first.
- At every task start, `sweep.py --apply` deletes local worktrees and branches whose commits are all in a merged MR (a PR on GitHub) or already in the main branch (`develop` when it exists), including ones the plugin did not create; a local branch that is only behind `develop` goes too, its commits stay. Uncommitted files and folders another session works in are kept, and so is anything it cannot confirm with GitLab or GitHub.
- A full review runs a subagent per slice big enough to repay its start-up reading (up to seven; the reviewing agent reads small slices itself) and a confirmation pass in a fresh context; on a large diff that is the most expensive step. A card whose "Checks" asks for one reviewer runs it without the subagents per slice.
- The merge waits for the developer's word, unless the project card lets the agent merge alone: then it merges into `develop` or a feature branch, never `main` or `master`, an MR without a reviewer, after a "would merge" call (checks green, review findings fixed, no open question that holds it, Not verified empty, no risk area touched that the card keeps for the developer, fewer than two QA returns).

## Limits

- Tested on Claude Code. Other agents are not tested.
- `projects/sessions-here.sh` and the worktree sweep read Claude Code's session files in `~/.claude/sessions` to avoid touching a folder another session is working in.
- `projects/stale-notes.py` reads the project's memory notes in Claude Code's folder `~/.claude/projects`, and only those that name a file and carry a `checked:` line with a date or a commit.

## License

[MIT](LICENSE)
