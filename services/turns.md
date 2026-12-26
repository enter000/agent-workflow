# Turns: a project's release and its shared parts

Two sessions in one project collide in two places, and each place has a line, one session at a time. The line is kept by `devices.py`, run from the project's folder: it knows the project by its card.

| Turn | Take it before | Give it back after |
|---|---|---|
| `release` | the release's MR into the production branch, a hotfix's too; while the user's word for the release is still missing, no turn is taken | production is proved by the card's "Release", or the release is called off |
| `shared` | the first edit of what every other branch of the project stands on: an upgrade of the language, the framework or many packages, Docker, CI, the settings of the stand or a server | the change is merged and runs on the stand, or is dropped |

One new package a task needs is not `shared`.

1. `python3 <this folder>/devices.py take release --for 'ABC-12: the new forms'`, or `take shared`. In the foreground with a `timeout` of 600000, or in the background with `--minutes 120`.
2. "Yours: <project>:release, ticket <n>": go on. `shared` only: `../projects/sessions-here.sh` lists the project's other sessions; send each one message (below): what changes, which files, when their branches take it in. After the merge, a second one: it is in, merge the target before more work.
3. `devices.py free <n>`, after a failure too. Done when its answer no longer lists your ticket.

A release ticket lasts two hours, a `shared` one twelve; both end when the session is closed.

## Busy

The answer names the session that holds the turn, whether it is busy or idle, for how long and for what.

- Tell the user in one line whose turn it is and what of yours waits.
- One message to that session: what you have ready, on which commit, whether it is checked. For a release, propose the order: yours after theirs, or one common release when yours is already in the target and checked. The sessions settle the order themselves; whether tasks go to production at all stays the user's word.
- Go on with work that needs no turn, and wait on in the background: the turn comes through the line. "Still busy": `devices.py wait <n>`.
- Held by an idle session, or a release for more than 40 minutes: ask it "Is ticket <n> still in use? If not: `devices.py free <n>`." Another session's ticket is given back by that session only.

While a release is on, `projects/merge_gate.py`, where it is linked as `glab`, stops the other sessions' merges into `develop` and the production branch, and a release that has no turn.

## A message to another session

`SendMessage` to the name the line or `sessions-here.sh` prints. It stands on its own: which project and task, what changes for the reader, what to do, whether an answer is needed. A pause or a stop of someone's work is passed on only from the user, with their words quoted.
