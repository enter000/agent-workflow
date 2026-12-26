---
name: task-gaps
description: "Write a task up from what was sent (a digest instead of a bare link) and check what it still owes before it is estimated or built: who decides, the dates and the page after them, where people's data goes, the legal words and rights, visit counting, materials, launch, a final design. Each question goes once to the person who can answer it, and the estimate splits into what is known and what each open answer adds. Use before the estimate of a new page, landing, section, form or campaign. Triggers: «оформи задачу», «создай задачу» or «заведи задачу» for a page, form, mailing or campaign, «проверь задачу», «готова ли задача», «чего не хватает в задаче», «что спросить до старта»; «проверь, что ответили» once answers come."
---

Needs `../../projects/find-card.sh`, `../design-gaps/SKILL.md`, `../task/SKILL.md`, `../../services/`; paths are relative to this skill's folder.

A **gap** is something the work will need from a person that no source gives yet. Found now, it costs that person one line; found in the middle of the build, it costs a wait or a second build. Its **price** is which of the two, and of what.

It is for a new page, landing, section, site, mailing or campaign, and for any form that takes people's data. Any other task gets step 1 alone when its description is empty or little more than a link; with a description that stands on its own it goes without this skill: say so in one line and return to `../task/SKILL.md`.

Nothing is built and nothing is posted here: the result is a list for the user.

## 1. Sources and statement

Run `../../projects/find-card.sh` from the project folder. Read, in this order:

1. **The task**: description, history, comments, attachments, the parent and the linked tasks; the team chat when the card names one. Not filed yet: the words, links and files the user gave.
2. **The spec**, the brief and the estimate the client saw. A document is read with its formatting: a colour, a highlight or a strikethrough can hold the decision, and a plain-text export drops it.
3. **The design**: `../design-gaps/SKILL.md`, steps 1 to 4. Its gaps join this list under one numbering, **draw** and **texts** included; what both skills ask about (the counter, the end date, the shared-link picture) stands here once. Walked already and the design has not changed since: take its file.
4. **A prototype or a reference**: what it shows and the design does not (motion, texts, states). Whether it counts, and for what, is one question to the person who gave it.
5. **What exists**: the live product's form, consent, banner and counter; the last page of the same kind, its live address and its last commits: what was added at the last minute there is missing here too.

Then the **statement**, `~/.workflow/tasks/<project>/<id>-statement.md`, in the card's language: the task as somebody needs it who was not on the call and has not read the chat. Its sections, each only when there is something to say: what to do, for whom and why; what is in it, part by part, with what a person does there and what happens in answer; what is left out; materials; dates; who is responsible for what; done when, as two to five checks a person makes without a developer.

- Every link and file has a line of its own: what is inside, what to take from it, whether it is final. What the work depends on (parts, conditions, numbers, promises to people) is retold in the statement; long texts stay in the document.
- The sources are compared: two variants promised and one text given, a date or a gift that differs between the document and the prototype, a link that leads back to the same task. Each contradiction is a gap.
- It holds what a source says. What no source says is a gap.

Done when each source is read or named to the user as missing, and every link and file of the task has its line in the statement.

## 2. Walk

`~/.workflow/tasks/<project>/<id>-gaps.md`, in English, its gap lines in the language of the answer. One row for every point of the lists below, a semicolon ends a point: the answer with its source, a gap's number, or "not here" with the reason. "Probably" is a gap.

- **People**: who decides the content, the look, the legal side and the publication, a name for each; who answers for each while they are away; the one place where questions and answers live.
- **Dates**: when it is published; until what day and hour it works, in which time zone; what every screen says and does after that, its buttons, form and shared-link preview included.
- **Data**, for each field a person fills in: where it goes and in which country it is stored; who reads it, who answers the person and how; how long it is kept; a repeated or a fake entry; what the person sees and gets after sending.
- **Law**, settled before the designer draws the form: the words of the consent, every link it must hold, where its tick stands; the documents by their exact titles, and whether each opens as a page or as a popup; the rights to everything shown: a video, a logo, a character, a work whose design someone else made, a photo of a person; what the law wants marked or kept out (an advertisement, an age, a prize draw, alcohol).
- **Visits**: counted or not; who creates the counter and gives its code; the banner that asks first; how the team's own visits stay out.
- **Afterwards**: what the manager changes without a developer, and where.
- **Materials**, each file opened at full size: the final texts; the source quality of videos and pictures, and who holds the originals; the shared-link picture and its text; the tab icon; every weight of the font the design uses.
- **Launch**: the address and who creates it; who publishes; what another system has to release first, and who releases it; who checks the result, on which devices.
- **Design**: the comment in the task where the designer calls it final; which frames hold where the file keeps several versions of a screen.

Done when every point has its row.

## 3. Sieve

Every candidate goes through the sources once more, then gets a kind:

- **default**: an ordinary answer exists, and another one costs a line or two of work whenever it comes. You name it, and it is built so unless someone objects;
- **decide**: another answer means building something twice or breaking a law, or the page cannot be published without it. More than ten: look at each again, a proposal that is right nine times out of ten is a **default**;
- **draw** and **texts**, as `design-gaps` sorts them.

A **decide** gap carries four things: the person, from the card's "People", else by role from the task (its author, the lawyer), and the user puts a name to the role in step 5; the question; the answer you recommend, so that a "yes" is enough; the price.

Done when every gap has its kind, and every **decide** its four things.

## 4. Estimate

The `estimate` skill, where there is one, gives the hours of the part no open gap touches. Under them, a line for each **decide** that adds work: what its answer adds, or "no hours until the answer"; the ones that only make you wait share one line. Then what the hours leave out: motion nobody has described, waiting for people, changes to the design after it was called final.

Done when somebody who reads only the hours also reads what they leave out.

## 5. Answer

To the user, in the card's language, numbered through:

1. The verdict in one line: ready; ready except for the named parts; not ready, and whose answer it waits for. Under it, the statement's path.
2. **Decide**, grouped by person, the highest price first: what people will see, your proposal, the price. A person gets one message with all their questions, **draw** the designer, **texts** whoever wrote them; the legal ones go out before the designer draws what depends on them. The messages themselves are written when they go out.
3. **Default**: the count, and up to five the user may object to.
4. The estimate in the form of step 4.
5. The sources you did not have.

In a task that runs without the user (`../task/SKILL.md`, "Without the user") the messages and the statement go out at once, and the answer lists what went where. Otherwise one question: send the messages and put the statement into the task? The statement goes into the description, under the author's own words, which stay; the messages go out per the card's "Questions" and "People", through the `editor` role, the designer's part per `../design-gaps/SKILL.md`, step 5.

## 6. Until every gap is closed

- **Start**: a part no open gap touches starts at once. A part with an open **decide** starts by your proposal in a task that runs without the user, else on the user's word, once the user has read its price. Each open gap is a line in Questions of the task file; reminders per `../task/SKILL.md`, step 5.
- **Answers**: each goes to its row with a link. What it opens goes through steps 2 and 3 and joins that person's next message.
- **The design after "final"**: its layer dump of that day, saved by `design-gaps`, is what gets built. Compare it with a fresh dump before each part is started and before its MR. A difference goes to the user first: what changed, whose word it follows, what it costs. Something already built is redone as a task of its own, with its own estimate, once the designer has called the new version final.

Done when every gap has an answer, a default, or the user's word to go on without it.
