# GitLab (`glab`)

Run `glab` inside the project's repository: outside a git folder it goes to gitlab.com and reports a false Unauthenticated. A self-hosted GitLab that does not answer or times out may let in only some IP addresses: check the VPN before anything else. `:id` in `glab api "projects/:id/…"` is typed literally.

Never put a token into a request body or a comment: a PAT once went public in an MR that way. Logging in is `glab auth login --token`, run by the user.

## Open an MR

Write the description to a file:

```bash
glab mr create --source-branch <branch> --target-branch <target> \
  --title "<title>" --description "$(cat <file>)" --assignee <login> [--reviewer <login>] \
  --squash-before-merge --remove-source-branch --yes
```

Draft, opened for its pipeline while the checks go on: the same command with `--draft`, the task link as the description and no `--reviewer`. Ready: `glab mr update <iid> --ready`; until then GitLab does not merge it.

Squash and branch removal are set on the MR because the reviewer may be the one merging, and GitLab's default is off. The shell refuses the file substitution: put the command in a script. The MR number is in the printed URL.

Generated files (snapshots) collapse in the MR diff through `gitlab-generated` in `.gitattributes` only from GitLab 16.11 (16.8 behind a flag): check `glab api version` first.

Verify `glab api "projects/:id/merge_requests/<iid>"`: `assignees`, `reviewers`, `squash` = true, `force_remove_source_branch` = true, `merge_status` = `can_be_merged`. A person did not apply: `glab mr update <iid> --reviewer <login>` and `--assignee <login>`; the flag replaces the whole list. Edit the description with `glab mr update <iid> --description`.

Login by surname: `glab api "users?search=<start of the surname in Latin>"` without the ending, which covers transliterations. Zero or several matches: show them and ask.

Links in the description:
- file: `<host>/<project>/-/blob/<commit sha>/<path>`, since the branch is deleted after the merge;
- the link works: `glab api "projects/:id/repository/files/<path with %2F>?ref=<sha>"`;
- file in the MR diff: `…/merge_requests/<iid>/diffs#<sha1 of the path>`, `printf %s <path> | shasum`; the number is known once the MR exists.

A commit hash in any text for people (issue, MR, comment) is a link with the repository named; it opens the MR that brought it: `<repo>/-/merge_requests/<iid>/diffs?commit_id=<full sha>`, the MR from `glab api "projects/:id/repository/commits/<sha>/merge_requests"`.

## The MR behind a commit

`glab api "projects/:id/repository/commits/<sha>/merge_requests"`: the MR whose `squash_commit_sha` or `merge_commit_sha` is `<sha>`; release MRs that only carried it come too. A squash leaves one commit on the target branch, its subject given at the merge or the MR title: the branch's commit bodies are in `…/merge_requests/<iid>/commits`, threads in `…/discussions`.

## Check the target

- `git ls-remote --heads origin <branch>` is empty: no branch, take the next source.
- `glab api "projects/:id/merge_requests?state=merged&source_branch=<branch>"` is empty: alive.
- A merged MR exists and its `sha` equals the branch's sha on the server: fully merged, take the next source.
- A merged MR exists and the shas differ: work goes on in it; ask.

`git merge-base` does not help: after a squash a merged branch looks unmerged. The default branch needs no check.

## Read review threads

`glab api "projects/:id/merge_requests/<iid>/discussions"`: threads with file and line, `resolved` on each.

A note on a line: `POST projects/:id/merge_requests/<iid>/discussions` with `position`: `base_sha`, `start_sha`, `head_sha` from `diff_refs`, `new_path`, `new_line`; the line is an added or changed one.

The MR author never resolves a review thread: reply in it with the fixing commit (`POST …/discussions/<id>/notes`); the one who opened it resolves.

## Merge

```bash
glab mr merge <iid> --squash --remove-source-branch --yes \
  --squash-message '<subject as the project writes its commits>' \
  --message "Merge branch '<branch>' into '<target>'"
```

Both messages always: without them GitLab puts the MR title, which may be in another language, into the squash commit and the merge commit, and no commit hook sees it. A merge without a squash (a release) takes `--message` alone. The API call below takes the same two as `-f squash_commit_message=…` and `-f merge_commit_message=…`.

Auto-merge is on by default: with a running pipeline the MR merges after it. GitLab 15.8 answers that with 405 while the pipeline runs; on such a server set auto-merge with `glab api -X PUT "projects/:id/merge_requests/<iid>/merge" -f merge_when_pipeline_succeeds=true` (squash and branch removal come from the MR; checked 27.11.2026). Done when, after `git fetch --prune`, `git log origin/<target>` has one squash commit with the subject you gave and the branch is gone from the server. Then the local one: `git rev-parse <branch>` equals the merged MR's `sha`, so `git branch -D <branch>` (after a squash `-d` does not see it as merged). Not equal: the branch holds something the MR does not; keep it and say so.

## Sweep

`python3 sweep.py` (next to this file), run inside the repository, lists every worktree under it and every local branch with the reason to remove or keep it; `--apply` removes the removable. A branch is over when its MR is merged and the MR holds all its commits, whatever the task's column: a return from QA starts a new branch. Kept with a reason: open MR, commits outside the MR, a worktree no merged MR covers, uncommitted or hand-written ignored files, a live session or process in the folder.

## Pipeline

MR: `glab api "projects/:id/merge_requests/<iid>/pipelines"`, the first is the latest. Commit: `glab api "projects/:id/pipelines?sha=<sha>"`. Then `…/pipelines/<pid>/jobs`, log `…/jobs/<jid>/trace`, artifact `…/jobs/<jid>/artifacts`. Download artifacts in the background; a 404 means expired or never uploaded, `artifacts_expire_at` tells which.

## Deployed

Whether a merge reached the stand through a CI deploy job (checked on GitLab 15.8, 10.12.2026):

1. The merge commit: the MR's `merge_commit_sha`, or `squash_commit_sha` when the first is null.
2. Deploy jobs: `glab api "projects/:id/jobs?scope[]=success&scope[]=failed&per_page=100"`, kept with `ref` equal to the target and the card's deploy job `name` (`deploy develop` when the card names none); add `&page=2…` until a page reaches jobs finished before the MR's `merged_at`.
3. The latest successful one by `finished_at`: `glab api "projects/:id/repository/merge_base?refs[]=<merge commit>&refs[]=<its commit.id>"` returns the merge commit: deployed, and that job's `web_url` is the deploy link.
4. Failed ones finished after `merged_at` are the failed deploys since the merge.

## Issue

- Find: `glab issue list --per-page 100`, by words `glab issue list --all --search '<text>'`. Read: `glab issue view <N> --comments`.
- Past issues about the same block: our commits (`git log --grep 'Refs #' -- <block folder>`), titles and descriptions (`glab issue list --all --search`), and comments, which that search skips: `glab api "projects/:id/search?scope=notes&search=<text>"`.
- Create: `glab issue create --title … --description … --label …`. Labels: `glab label list`, `glab issue update <N> --label … --unlabel …`.
- Answer: `glab issue note <N> -m …`. Link to another: `/relate #N` as the answer's last line; the link appears on both sides.
- Screenshot: `glab api projects/:id/uploads --form file=@<file>`, the returned `markdown` inside `<details><summary>…</summary>`.
- `Refs #N` in a commit and MR keeps the issue open, `Closes #N` closes it on merge to the default branch. Closed by mistake: `glab issue reopen <N>`.
- GitLab 15 does not serve `/uploads/…` by token (302 to login): open them in the browser where the user is logged in.
