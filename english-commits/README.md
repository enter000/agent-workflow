# english-commits

Keeps the commit messages and merge request titles a coding agent writes in English. When the agent runs one of the commands below with Cyrillic in either, the command does not run, and the agent is told which text to rewrite before it tries again. Nothing has to be asked for in the prompt.

The title matters because of the squash: GitLab and GitHub can turn it into the commit message in the target branch. The description may stay in any language.

## What it stops

- `git commit`, `git merge` with Cyrillic in the message: `-m`, `--message`, `--trailer`, a heredoc, a pipe, or a variable set in the same command
- `glab mr create`, `glab mr update`, `gh pr create`, `gh pr edit` with Cyrillic in the title
- `git push -o merge_request.title=…` with Cyrillic in the title
- `glab mr merge`, `gh pr merge` with Cyrillic in the commit message they are given
- `glab api`, `gh api` calls that set such a title or commit message on a merge request through `-f`, `-F`, `--field`, `--raw-field`

One Cyrillic word is enough, a button name quoted in an English message included: the agent has to translate it.

Cyrillic in file names, in the author's name (`--author`, `user.name`), in descriptions, comments and issues passes.

## What it does not see

- commits and merge requests made by hand, outside the agent, or through an MCP server
- a message read from a file (`git commit -F message.txt`), or a command inside a script file the agent writes and then runs
- a message put together indirectly: a loop variable, a function argument, a variable inside a heredoc, the output of a group of commands
- a title in the URL or the JSON body of an API call (`glab api --input`), in a GraphQL query or in a `curl` request
- a merge request opened earlier with a title that is not in English
- other languages: it looks for Cyrillic only

## Install

Claude Code. It needs `node` in `PATH`: without it nothing is checked, and Claude Code shows a hook error after each command.

```
/plugin marketplace add enter000/agent-workflow
/plugin install english-commits@agent-workflow
```

OpenCode 2, or 1.18.29 and newer. Written from its plugin documentation and covered by tests, not yet tried in a live session. Restart OpenCode after the install:

```
mkdir -p ~/.config/opencode/plugins
curl -fsSL https://raw.githubusercontent.com/enter000/agent-workflow/main/english-commits/english-commits.js -o ~/.config/opencode/plugins/english-commits.js
```

## Tests

`node --test` in this folder.
