---
name: design-gaps
description: "Go through a design before any code and name the screens, states and motion it lacks, so the designer draws them up front. Triggers: «посмотри макеты», «глянь дизайн», «чего не хватает в макетах», «какие состояния не нарисованы», a design link with a request to look and no task to build; «проверь, что дорисовали» after the designer's round."
---

Needs `../../projects/find-card.sh`, `../../services/figma.md`; paths are relative to this skill's folder.

A **gap** is a situation a real user reaches that no frame shows. A gap found now costs the designer one frame; found in code, it costs a question, a wait or an invented screen that comes back from the client. So the pass is exhaustive, and what goes to people is short.

Nothing is built and nothing is posted here: the result is a list for the user.

## 1. Sources

Run `../../projects/find-card.sh` from the project folder; the card gives the design file, the tracker and the people. No card: the link is enough. Read, in this order:

1. **The design**, per `../../services/figma.md`: the page list, the kit, then every frame of the part you were asked about, as a picture ("Many frames at once" there). A state found only on a drafts page is not drawn: name the draft in the gap's line.
2. **The designer's words**: text notes beside the frames and the file's comments, resolved ones included. An answered question is not a gap; one still open there goes into the list with its link.
3. **The spec**: the task, its comments and attachments, the spec document, the estimate the client saw. What it promises and no frame shows is a gap at once.
4. **What exists**, for a redesign or a new part of a live product: its code, starting with the routes, the server's refusal messages, the statuses, and the returned fields that may be empty. Without code, the live site.

Done when each source is read or named to the user as missing: without the spec or the code the pass finds fewer gaps.

## 2. Matrix

`~/.workflow/tasks/<project>/design-gaps-<part>.md`, in English, its gap lines in the language of the answer (step 5). In it and beside it:

- a table, one row per screen, its states and both widths together; a modal is a screen. A screen that the spec, the code or a button of another frame leads to but nobody drew gets a row too. Columns: Data, Actions, Fields, Statuses, Size;
- one list for each group of step 3 that sees many screens at once: Kit, Motion, Pictures, Rich text, Whole site, Visits, Live product, Between frames, Names;
- the layer dump of every page you read, saved beside it as `design-gaps-<part>.<page id>.xml`: step 6 finds by it what was added;
- every entity with a status (an order, a request, an event): its full list of statuses from the spec or the code, the roles that see it, the screens it shows on.

## 3. Walk

Put every screen through every situation of the five column groups, then do the lists. A cell names each situation that applies, with the frame that answers it or a gap's number; the ones that cannot happen there are left out.

More than about 40 rows: `workflow:browser` subagents side by side, each with its sections, this step, the frame list and the spec's text, returning filled rows. Statuses and the lists stay yours.

Per screen:

- **Data**, for every block that shows some: nothing yet; one; many (scroll, "show more", order); several alike, and how the user tells them apart; the longest real value (name, select option, heading on the narrowest phone); an optional field left empty; loading; failed to load; gone or not yours, opened by a direct link.
- **Actions**, for every button, link, icon, arrow and card: where it leads, with that frame; in progress; done; failed, by each reason that needs another next step from the user (try again, change something, wait, too late); before something irreversible; locked: how it looks, and what a tap on it says.
- **Fields**: empty, filled, disabled, error with its real text; the open list; the "Other" option; a file: chosen, uploading, too large, of a wrong type, several; a code that expired or is asked for again; an optional block filled halfway.
- **Statuses**: each status of each entity shown here, for each role; two entities in different statuses at once; before the start, after the end, once editing is closed, the texts included; an old link from an email or a notification opened after the status changed.
- **Size**: the second width; between the two, a tablet; wider and taller than the largest frame (background, characters); content longer than the window, and what sticks on scroll; a banner, a toast or the phone keyboard over the content.

Across screens:

- **Kit**: hover, focus, pressed and disabled for every variant the frames use.
- **Motion**: everything that moves by itself, appears, or stands differently in two neighbouring frames: what starts it (the page opens, a scroll, a tap), where it goes, how it ends; what a phone gets where the desktop answers to the pointer. A prototype or a reference that shows the motion answers for it. A usual transition of a modal, a menu or a slide is a **default**. The motion the page is made for (a character, a change of scenes, an opening envelope) is a **draw**: one sentence of the designer or a link to an example is enough.
- **Pictures**, each one with words in it, at full size and on every width it is drawn for: the words are read letter by letter. Generated pictures break letters, and a new export can break another word.
- **Rich text**, for articles and legal pages: lists, links, subheadings, tables, an intro paragraph.
- **Whole site**: 404, a server error, the page loader, signed out, no access, emails and messages the flow sends, the shared-link picture. Asked about a part: only what its screens lead to.
- **Visits**, for a new site or a landing, one page included: they are counted unless the spec or the manager has said no. That makes two gaps, each standing on its own:
  - the cookie banner: first visit on both widths, what it covers, agreed, refused. **Default** when the live product's banner suits the page's look, else **draw**;
  - the counter: **decide**, the manager says who creates it and gives its code.

  Both go out in the same round: folded into the question "do we count visits?", the banner once never reached the designer. In a live product, the banner on each page it covers.
- **Live product**: the shared header, footer, menu and forms only where the frame differs from them; each route a link in the code leads to, each modal and message without a frame; each element of today's page that the frame lost: removed on purpose or forgotten.
- **Between frames**: contradictions that change what gets built: a field on one width only, a date, a price, a name, the form of address, a button present in one state and gone in its neighbour. A layer swap: an element in front of a card in one state and behind it in the next, with no frame of how it gets there; always a **default**, one of the two smooth ways in `../review-frontend/styles.md`, section 10. Spacing, shades and sizes stay out: the developer picks one (`../../services/figma.md`, "Questions to the designer").

- **Names**: frames that share one name, a copy that kept the name of the screen it was made from, a name that says something else than the frame shows ("question 2" on the first question). Together they are one **draw** line, the last one: a name says what the frame shows and for which width, since the developer finds new states by it. Default names of layers are no gap.

Done when, for every row, each block, action, field and entity on the picture has its situations in the cells, and every list is walked.

## 4. Sieve

Every candidate passes three checks; one that fails is dropped, with the reason in the file:

1. **Reachable**: name the path in one sentence ("sent a 60 MB file", "opened the chat list before the first chat"). No path from the spec, the code or plain use of the screen: drop.
2. **Not drawn**: look in the kit, the neighbouring sections, the other width and the comments, by the pictures: the layer dump leaves out the texts inside components.
3. **Not a repeat**: one component or one pattern is one gap with all its places.

What is left gets a kind, the first that fits:

| Kind | When | Who |
|---|---|---|
| **default** | a drawn pattern fits (the file's error modal, its loader, a neighbouring list's empty state), or the live product or the platform already behaves so, its look is drawn, and no frame or spec line says otherwise. A dead end is never a default, even a live one: a locked control whose reason the screen does not show, an endless loader, a timer stuck at zero | nobody: you name the pattern with its link, and it is built so unless someone objects |
| **texts** | only the wording is open: a placeholder such as "Error" or lorem ipsum, dates, names, prices, the form of address that disagree | the manager (several: the one the texts come from), as one item with your variants |
| **decide** | a wrong guess changes a screen, a flow or a rule: what happens, who sees it, where a button leads | the manager; a contradiction in the look alone, the designer |
| **draw** | what happens is clear, and the look does not follow from anything drawn | the designer |

Order **decide** and **draw** by the price of guessing wrong: a whole flow, then a state every user meets, then a rare one. A gap that exists only under one answer to a **decide** says so: "needed only if 1 is yes".

Done when every gap stands in the file with its number, path, kind and a link to the layer it belongs to.

## 5. Answer

To the user, in the card's language, without a card in theirs, numbered through:

1. One line: how many screens (rows) were walked, how many gaps of each kind, and whether work can start: yes, or yes except for the screens where a wrong guess on a **decide** or **draw** means building them again.
2. **Decide**, then **draw**, in the order of step 4, a line each: [the screen](link to the layer) — when the user gets there — what is missing; for **decide**, also your proposal.
3. **Texts**: one item, a line per text: where it disagrees → your variant.
4. **Default**: the count, and up to five the user may object to: situation → pattern with its link. The ones that hang on a **decide** come first. The rest are in the file.
5. The sources you did not have.

Plain words, no layer names, no px. More than about 25 lines of **decide** and **draw**: the first 15 here, the rest in the file in the same words, with the count.

In a task that runs without the user (`../task/SKILL.md`, "Without the user") it goes to the designer and the manager at once, and the answer lists the links. Otherwise one question: post it to the designer and the manager? The comments go out per `../../services/figma.md`, "Questions to the designer" and "Comments": one comment per screen, pinned to its frame, its gaps numbered inside; the manager's part per the card's "Questions". The texts go through the `editor` role first.

## 6. After the designer's round

Asked to check what was added:

1. **What changed**: compare the saved dump with a fresh one by a script: new ids, inside old frames too, and changed names. Then look at the frames the gaps point to: a redrawn picture keeps its id. Read the replies and the new comments.
2. **A state for every gap** of **decide**, **draw** and **texts**: drawn (its frame); answered (the reply); in part (what is left: the phone width, the date); waits for us (the reply asks something back); still open. A default changes only when a reply overturns it. A reply that disagrees with the frames: the later one holds, and the user hears of it.
3. **New gaps**: what was added, frames and replies alike, goes through steps 3 and 4: a new modal brings its own error and its own phone width. The numbers go on from the last one.

The answer: the counts by state, then what is open, in part or waits for us, and the new gaps, in the form of step 5, its question included. The fresh dump replaces the saved one.

Done when no gap is without a state.
