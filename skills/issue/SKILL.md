---
name: issue
description: "Work through GitLab or GitHub issues filed by QA or another team: find the new ones, confirm each point on the stand, decide whose fix it is, label and reply, fix ours, switch the labels after the merge. Triggers: «разбери issues», «новые issues», «что в issues», a link to an issues board."
---

Needs `../../projects/find-card.sh`, the host file (`../../services/gitlab.md` or `github.md`, as the card's "Services" names), `../../services/chrome-devtools.md`, `../evidence/`, `../task/`, `../ship-task/`; paths are relative to this skill's folder.

Run `../../projects/find-card.sh` from the project folder and read the card: "Issues" (board, labels, columns, what follows the merge, the files next to the card it names), "Stands", "Tracker", "Design". No "Issues" section: work by the host file's "Issue", and ask the user for the board and the side labels.

An issue is a channel shared with the other side and the tester. Its reader does not look at our code: an issue says what is wrong and what to do; technical details of the fix go to the MR. Text for people is in the card's language; up to three writes at a time (each label, reply and new issue is one) go out without asking, more go out after the user's word on their list; all of them after humanizer where the user's own rules ask for it. Time tracking for issues, if the card's "Extra steps" has it, goes to the task named there.

## 1. New issues

New issues are open ones without a side label and old ones with comments after our last reply; read each with its comments. Report the board by its columns as the user sees them, and say which issues in other columns got new comments; re-read the board right before the report.

## 2. Analyze

For each point of an issue:

1. Look at every screenshot of the point first: it shows the page, the width and the state to reproduce. When the text names another page than the screenshot shows, the screenshot wins and the reply names the mismatch.
2. A point is confirmed only when you saw it yourself on the stand its author used and took a screenshot; one that did not reproduce gets a screenshot too. Code analysis without the stand is a hypothesis and is not shown to the user. Stands, the login and where frames go: the card's "Stands"; tabs and screenshots: `../../services/chrome-devtools.md`.
3. Compare our layout with the design per the card's "Design".
4. Before deciding a point is ours, read the other side's implementation: the block template, the handler of our event, the server code that fills the field (where they are: the files the card's "Issues" names). A value or an element the server computes, corrects or renders is theirs to fix; never hide or recompute it with our JS.
5. Before deciding, find past issues and commits about the same block (the host file's "Issue"). When the new behaviour differs from what an older issue described or decided, the reply to the new issue says, in the card's "Language", "related to #N: there it was X, now it is Y", the old one gets "the behaviour changed in #M", and the reply links #N as the host file's "Issue" says. An issue that says the problem is back ("again", "is back"; «снова», «опять», «вернулся») is a regression: `../evidence/SKILL.md`.
6. Decide: ours, theirs or data. Theirs only with evidence: `../evidence/SKILL.md`.

Done when every point has a screenshot from the stand, a side, a cause, a fix, and past issues on the same block (numbers or "none").

## 3. Labels and replies

Show the analysis as a stage line (per point: screenshot, side, cause, fix) and go on: set the side labels and reply in each issue without waiting; more than three writes in all: the stage line lists each issue's label and reply and waits for the user's word. Reply formulas, the request list and the templates: the files next to the card. A guess about the cause goes on its own last line, marked as a guess.

A CSS rule proposed to someone else is probed on the stand before sending, at every breakpoint the card's "Issues" lists, without and with it: clipped rows and sliders, the content edge against the header logo, no horizontal scroll, click-opened states, every page the selector matches. The reply names the widths and shows "now" and "with the rule".

Done when every new issue has a side label and a reply.

## 4. Our fix

Our part goes through `../task/SKILL.md` from step 3, on the branch the card's "Tracker" gives issue fixes, one commit per issue with `Refs #N`; then `../ship-task/SKILL.md`.

## 5. After the merge

Once the MR with `Refs #N` is merged, switch each issue's labels per the card's "Issues" and reply in each issue. An issue closed by the merge (`Closes`): reopen it; only the tester closes.

Done when every issue of the MR has its labels switched and a reply.
