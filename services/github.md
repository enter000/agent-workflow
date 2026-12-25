# GitHub (`gh`)

Run `gh` inside the project's repository: `{owner}/{repo}` in `gh api` paths is filled from its `origin`. A pull request (PR) here is what the skills call an MR. Logging in is `gh auth login`, run by the user; a token never goes into a request body or a comment.

## Open a PR

Write the description to a file:

```bash
gh pr create --base <target> --head <branch> --title "<title>" --body-file <file> [--assignee <login>] [--reviewer <login>]
```

Draft, opened for its checks while yours go on: `--draft`, the task link as the body. Ready: `gh pr ready <number>`; until then it cannot be merged.

The URL it prints ends in the PR number. `gh pr create` sometimes answers "Something went wrong" or 500 while the compare page works: run it again later, as is.

Squash and branch removal are repository settings, not flags on the PR. Verify with `gh api repos/{owner}/{repo} --jq '{allow_squash_merge, allow_merge_commit, delete_branch_on_merge, squash_merge_commit_title}'`: squash allowed, merge commits off, `delete_branch_on_merge` true. Then the PR: `gh pr view <N> --json baseRefName,assignees,reviewRequests,mergeable`. Logins: `gh api repos/{owner}/{repo}/collaborators --jq '.[].login'`. Edit the description with `gh pr edit <N> --body-file <file>`.

The squash commit's title on the target follows `squash_merge_commit_title`: `PR_TITLE` takes the PR title; `COMMIT_OR_PR_TITLE` takes the commit title when the PR has one commit and the PR title otherwise. Write the title it takes as the project's commits are written.

Links in the description:
- file: `https://github.com/{owner}/{repo}/blob/<commit sha>/<path>`, since the branch is deleted after the merge;
- file in the PR diff: `…/pull/<N>/files#diff-<sha256 of the path>`, `printf %s <path> | shasum -a 256`.

A commit hash in any text for people is a link: `https://github.com/{owner}/{repo}/commit/<sha>`; the commit page names the PR that brought it.

## The PR behind a commit

`gh api repos/{owner}/{repo}/commits/<sha>/pulls`: the PRs that brought it (`merged_at` set on the merged one). A squash leaves only the PR title on the target branch: the branch's own commits are in `gh pr view <N> --json commits`, threads per "Read review threads".

## Check the target

- `git ls-remote --heads origin <branch>` is empty: no branch, take the next source.
- `gh pr list --head <branch> --state merged --json number,headRefOid` is empty: alive.
- A merged PR exists and its `headRefOid` equals the branch's sha on the server: fully merged, take the next source.
- A merged PR exists and the shas differ: work goes on in it; ask.

`git merge-base` does not help: after a squash a merged branch looks unmerged. The default branch needs no check.

## Read review threads

```bash
gh api graphql -f query='query($o:String!,$r:String!,$n:Int!){repository(owner:$o,name:$r){pullRequest(number:$n){reviewThreads(first:100){nodes{isResolved path line comments(first:50){nodes{databaseId author{login} body}}}}}}}' -f o=<owner> -f r=<repo> -F n=<N>
```

A note on a line: `gh api repos/{owner}/{repo}/pulls/<N>/comments -f body=… -f commit_id=<PR head sha> -f path=<path> -F line=<line> -f side=RIGHT`; the line is an added or changed one.

The PR author never resolves a review thread: reply in it with the fixing commit, `gh api repos/{owner}/{repo}/pulls/<N>/comments/<databaseId of the thread's first comment>/replies -f body=…`; the one who opened it resolves.

## Merge

```bash
gh pr merge <N> --squash
```

Leave out `--delete-branch`, which also deletes the local branch: the server branch goes by `delete_branch_on_merge`, the local one and its worktree by the sweep, after it checks that nothing would be lost. With required checks still running, add `--auto`. Done when, after `git fetch --prune`, `git log origin/<target>` has one squash commit with the PR number in its title and the branch is gone from the server (`delete_branch_on_merge` false: `git push origin --delete <branch>`).

## Sweep

`python3 sweep.py` (next to this file), run inside the repository: the same script and rules as GitLab's sweep (`gitlab.md`, "Sweep"), with PRs looked up through `gh`.

## Checks

PR: `gh pr checks <N>` (`--watch` waits). Runs of a branch: `gh run list --branch <branch> --json databaseId,headSha,conclusion,workflowName`; the failed steps' log: `gh run view <id> --log-failed`.

## Deployed

For a deploy run by a workflow (the card names it): `gh run list --workflow <file> --branch <target> --json databaseId,headSha,conclusion,createdAt,url`. The latest successful run whose `headSha` contains the merge commit (`git merge-base --is-ancestor <merge commit> <headSha>`) proves it; its `url` is the deploy link. Failed runs created after the merge are the failed deploys since. A deploy run from a computer has no record here: the card's own way to tell.

## Issue

- Find: `gh issue list --state all --search '<text>'`, which also matches comments. Read: `gh issue view <N> --comments`.
- Past issues about the same block: the PRs of our commits on it (`git log -- <block folder>`, the number in each title) with the issues they name, and `gh issue list --state all --search`.
- Create: `gh issue create --title … --body-file <file> --label …`. Labels: `gh label list`, `gh issue edit <N> --add-label … --remove-label …`.
- Answer: `gh issue comment <N> --body-file <file>`. Link to another: name `#N` in the answer; GitHub shows the mention on both sides.
- Screenshot: `gh` cannot upload one; the user attaches it in the browser.
- `Closes #N` in the PR description closes the issue on merge to the default branch; any other mention (`Refs #N`, `Part of #N`) keeps it open. Closed by mistake: `gh issue reopen <N>`.
