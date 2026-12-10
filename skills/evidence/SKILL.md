---
name: evidence
description: "Evidence before telling another team that a point is theirs: whether our part reached their build, where the element is on their side, who made it and in which MR, what we asked for, whether it was done differently on purpose; regressions. Triggers: «чья это ошибка», «это у них?», «проверь по их коду», an issue that says «снова» or «опять»."
---

Needs `../../projects/find-card.sh`, the host file (`../../services/gitlab.md` or `github.md`, as the card's "Services" names), `../issue/`; paths are relative to this skill's folder.

A point is theirs only with evidence: their line at a fixed SHA, the commit and MR that made it, a quote of what we asked. Without it, it is a hypothesis, and the blame falls on a developer who did as told or as their acceptance reviewer required. Their review may be silent: check every «у вас не так» against the history, not a single snapshot of the file. Their repository, people and the commands for each step: the files next to the card, named in the card's "Issues".

## Steps

For each point about to be called theirs:

1. Fresh history and the SHA of the branch their stand is built from.
2. Whether our part reached their build: our selectors at that SHA. Not there: the point waits for their deployment and is no claim.
3. Where it is on their side: path and lines.
4. Who and when: SHA, author, their MR.
5. What we wrote: a quote with a link (our MR, the block README, our reply in an issue), or "there was no instruction".
6. Whether on purpose: their acceptance reviewer's commit or a written rule.

The verdict, each with its evidence:

| Verdict | Evidence |
|---|---|
| waits for their deployment | our selector is not in their build at the stand's SHA |
| theirs, not per the instruction | their line + our quote, the author and the MR |
| theirs, but the instruction was incomplete | their line + what ours lacked |
| theirs, on purpose | a quote from the reviewer's commit or a rule; the user decides whom to ask |
| ours | our file; the fix per `../issue/SKILL.md`, step 4 |

A regression ("again", "is back"; «снова», «опять», «вернулся»): find the change that brought it back, its author and MR, and whether it followed our earlier advice.

Done when every point has a verdict and its evidence. Seeing the point on the stand yourself stays step 2.2 of `../issue/SKILL.md`.

## Telling it

A mismatch with someone else's work is told in four parts, in plain words: what was done and by whom, why (a guess marked as a guess), what follows from it, what to do; then whose error at which step and what the user decides. An issue to them follows the same parts, headed in the card's "Language": Where, What happens now, Why it happened, Why it is bad, What I did, What to do; the template and the evidence block are next to the card.

No instruction was given to them earlier: drop the template's "What I wrote" part and say the oversight was ours.
