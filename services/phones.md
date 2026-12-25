# Real phones: which one, and the line for it

Every session of this computer shares three phones: two in TestMu Embody ([`embody.md`](embody.md)), one in BrowserStack Live ([`browserstack.md`](browserstack.md)). BrowserStack gives one phone to the whole account: a second one started there ends the check another session is running (26.12.2026, 00:53: two sessions cut each other off within two minutes). So a phone is started only by the agent that holds a ticket for it.

## Which one

Embody first: it is faster and has two. Only BrowserStack has:

- smoothness by eye: Embody gives shots and a recording of 10 frames a second, a short stutter does not show;
- Windows with its browsers;
- the newest models: iPhone 18, Galaxy S26 Ultra (`NOT_IN_PLAN` in Embody);
- a build the card forbids to show outside: Embody opens it through a public address.

Embody out of credits: BrowserStack too, and the user hears about it.

## A turn

1. Prepare everything that needs no phone: the build, the link, the list of devices and steps. BrowserStack's sign-in shows on its dashboard, which starts no phone by itself.
2. Take a ticket. Name each provider the check fits, the preferred one first; `--for` says the task and what is checked:

   `python3 <this folder>/phones.py take embody browserstack --for 'ABC-12: the form on iOS 15'`

   Run it in the background with `--minutes 120` and go on with work that needs no phone; it ends when the phone is yours. No such work left: in the foreground with a `timeout` of 600000, and again with `phones.py wait <ticket>` while it says "Still busy". You no longer need the phone: `phones.py free <ticket>` leaves the line.
3. "Yours: embody" or "Yours: browserstack": start the phone there and nowhere else. A lease in Embody gets the `--for` text as its `name`.
4. Do all the steps in one go, several devices one after another on the same ticket. A bug to fix ends the turn: give the ticket back, fix, take a new one.
5. After the last step, also after a failure: end the phone ("Stop Session" or `lease_release`), then `phones.py free <ticket>`. Done when its answer no longer lists your ticket.

One agent holds one phone. A ticket lasts two hours; it ends by itself when its session is closed.

## The line does not move

`phones.py` without arguments lists who holds and who waits: the session's name, whether it is busy or idle, for how many minutes, for what. A subagent's ticket stands under the name of its main chat.

- The holder's session is idle, or has held the phone for more than 40 minutes: `SendMessage` to the session by that name: "Is ticket <n> (<its text>) still in use? If not: end the phone, then `phones.py free <n>`." Go on waiting; the phone comes to you through the line, no answer is needed.
- Another session's phone and ticket are ended by that session only.

## Taken without a ticket

The ticket is yours and the provider still says it is busy: the user is on it by hand, or a session has not read this file.

- BrowserStack shows "You already have a session running": decline its offer, since accepting ends that check. Keep the ticket and look again in 10 minutes.
- Embody refuses with `CONCURRENCY_LIMIT_REACHED`: `lease_get` without a lease names what is running.
- Still busy after three looks: free the ticket. The check goes to "not verified" with what the provider showed.

A check of yours that broke off in the middle is no result: repeat it.
