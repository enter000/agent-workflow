---
name: finding
description: "File a finding outside the current task — a bug or an improvement noticed along the way — as a tracker task, without asking first, and report it after. Triggers: «заведи баг», «заведи задачу на это», «в бэклог», findings from a subagent or a review."
---

Needs `../../projects/find-card.sh`, `../../projects/_template/card.md`, `../../services/`; paths are relative to this skill's folder.

A finding is something noticed while working on something else: broken layout, a race in the code, a duplicate, an outdated technique. It gets fixed in a task of its own once approved; the card's "Findings" says where that task goes and how it is marked.

## 1. Card

Run `../../projects/find-card.sh` from the project folder; read the card's "Findings" and the tracker's file in `../../services/`.

No card or no "Findings": ask the user, numbered, each with a recommended answer:

1. where findings go: tracker project, list or column;
2. how a bug (something is broken) is told apart from an improvement (works, could be better): title prefix, labels;
3. assignee and due date, or none and who approves;
4. what a fix affects besides the page (snapshot tests, other projects) and what the task should say about it;
5. language of the task text.

Write the answers into "Findings". No card: create `~/.workflow/projects/<name>/card.md` from the template with Remote, Services, Language and Findings, and tell the user the other sections are empty — other workflow skills skip the step of an empty section.

Done when the card has "Findings".

## 2. Class

Bug or improvement per the card; prefix and labels from it.

Done when the prefix and labels are chosen.

## 3. Duplicate

Search the open tasks of the card's project by two or three words of the finding (block, page, route), plus the newest list. A task about the same fault exists: no new task, it goes into the report. A task about the same place but another fault: a new task.

Done when the search is done and each finding is either a new task or named with its existing one.

## 4. Facts

- where: routes, widths, stand — or, for the backend and CI, the endpoint, command, test name, pipeline and job;
- what is wrong — as a user or a teammate meets it, one sentence (for a flaky test: how often, on which branch, what passes elsewhere);
- the cause — found in the code and retold in plain words; file paths only in steps the card's "Findings" asks for. It holds for every case (every failed job, every report), not a sample; checked on fewer, the text says "probably";
- what the fix also affects, per the card;
- evidence — for a finding about the look a picture: the user's screenshot or your own (`computer` → `screenshot`, `save_to_disk: true`); otherwise a job link and the error lines from its log, quoted;
- who wrote that place (`git blame`) — to the user in the answer.

Done when every item has an answer or "not relevant".

## 5. Draft

Title: `<prefix> <route or block>: <what is wrong>`. Description: 1–3 paragraphs in the card's language and the user's voice — where and what, the cause, what the fix affects: facts with numbers, why it hurts, a solution offered as an option ("one option is …"); no hour estimates, no directives, no unexplained links. Each technical term keeps its exact name (header, middleware, route) and gets plain words beside it for a teammate outside the topic: what is checked, by what, and where ("network check" becomes "network check: only internal network addresses get in, checked in the Laravel code"). The draft goes through the humanizer per the global rules.

Done when the text is final and every technical term in it says what it checks and where. Nobody is asked before filing: the worst case is a bug that does not reproduce, and a missed one costs more (user, 15.12.2026: «лучше завести, чем не завести»).

## 6. Create

Per the tracker's file: create the task where the card says, with the labels; the picture goes onto the task itself. Then a line in the current task's file `~/.workflow/tasks/<project>/<id>.md`: the finding and the new task's number.

Done when the task has its prefix, labels, evidence (a picture for a finding about the look), and the user got one line per filed task in the next report: link, what is wrong, who wrote that place.

Later changes to the task go in comments: the history is read from them.
