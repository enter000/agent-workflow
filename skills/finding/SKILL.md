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

## 2. Class, priority and check

Bug or improvement per the card; prefix and labels from it.

Priority by the harm on production today: the backlog is worked from the top, and a finding left at the tracker's default says nothing about when to take it.

- **high**: people on a main path (the menu, the main sections, a form; on a phone too) cannot do what they came for; data, requests, access or security are at risk; search engines get a whole section empty or wrong;
- **medium**: people meet it off the main path or have a way round it; a check or a deploy that fails at random and stops the team;
- **low**: nobody outside the team meets it today: refactoring, logs, an address nothing links to, a case that needs data that does not exist yet.

Between two levels take the lower. Levels above high are the user's. Data or requests being lost right now: one line to the user at once, before the task is filed.

Check, by what the fix changes for people. QA cannot walk through every task at an agent's pace, so their time goes where a person has to look (user 23.12.2026):

- **proof**: nothing changes for people (refactoring, tests, CI). The task names what will prove it: the test, the comparison before and after, the run;
- **QA**: the look or the behaviour changes. The task names the page and the two to four things to see there; the pictures before and after join it at shipping;
- **checklist**: applications and other data people send, personal data, money, sign-in, analytics, refactoring included. QA checks it, together with the related tasks, by one checklist for all of them; the task names its line in it: the action and the expected result.

Between two take the later one.

Done when the prefix, the labels, the priority and the check are chosen, and the priority has its reason: who meets it and where.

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

Title: `<prefix> <route or block>: <what is wrong>`. Description: 1–3 paragraphs in the card's language and the user's voice — where and what, the cause, what the fix affects: facts with numbers, why it hurts, a solution offered as an option ("one option is …"), and as the last line how the fix will be checked, from step 2; no hour estimates, no directives, no unexplained links. Each technical term keeps its exact name (header, middleware, route) and gets plain words beside it for a teammate outside the topic: what is checked, by what, and where ("network check" becomes "network check: only internal network addresses get in, checked in the Laravel code"). The draft goes through the humanizer per the global rules.

Done when the text is final, its last line names the check, and every technical term in it says what it checks and where. Nobody is asked before filing: the worst case is a bug that does not reproduce, and a missed one costs more (user, 15.12.2026: «лучше завести, чем не завести»).

## 6. Create

Per the tracker's file: create the task where the card says, with the labels and the priority (a tracker without a priority field: the card's priority label, else only the report names it); the picture goes onto the task itself. The fix needs a person's decision or hands: the comment to them goes out in this step and the task goes to the waiting column, both per `../task/SKILL.md`, step 5; a description that only says a decision is needed reaches nobody (one such task sat four days, 22.12.2026). Then a line in the current task's file `~/.workflow/tasks/<project>/<id>.md`: the finding and the new task's number.

Done when the task has its prefix, labels, priority, evidence (a picture for a finding about the look), and its comment to the person who decides, when it needs one, and the user got one line per filed task in the next report, high ones first: link, priority and its reason, what is wrong, who wrote that place.

Later changes to the task go in comments: the history is read from them.
