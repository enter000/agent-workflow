# Real devices: a device cloud and the line for it

A device cloud rents real phones, some also computers with their browsers. Which ones there are here says `~/.workflow/services/devices.md`, outside git; read it first. No such file: no real devices, and a check that needs one goes to "not verified". It holds a table the script reads, the preferred cloud first, and below it what concerns the account (the plan, what is left of it, who may buy):

| Cloud | Devices at once | Guide | Takes |
|---|---|---|---|
| its name in the line | 2 | the file on how to drive it | which checks, and what only this one can do |

All sessions of this computer share these devices, and a cloud may end the running check when one device too many is started (26.12.2026: two sessions cut each other off within two minutes). So a device is started only by the agent that holds a ticket for it.

## When

- While the code is being written: Chrome at the phone width on `localhost`. A Safari doubt goes to a real iPhone at once.
- Before the MR and on the stand after the merge: as `pretest` step 3 says.

## A turn

1. Prepare everything that needs no device: the build, the link, the list of devices and steps, the sign-in.
2. Take a ticket; `--for` says the task and what is checked:

   `python3 <this folder>/devices.py take --for 'ABC-12: the form on iOS 15'`

   It gives the first free cloud of the table. A check only some of them can do names those: `take <cloud> [<cloud>] --for …`.

   Run it in the background with `--minutes 120` and go on with work that needs no device; it ends when a device is yours. No such work left: in the foreground with a `timeout` of 600000, and again with `devices.py wait <ticket>` while it says "Still busy". You no longer need the device: `devices.py free <ticket>` leaves the line.
3. "Yours: <cloud>": start the device there and nowhere else, by the cloud's guide.
4. Do all the steps in one go, several devices one after another on the same ticket. A bug to fix ends the turn: give the ticket back, fix, take a new one.
5. After the last step, also after a failure: end the device's session, then `devices.py free <ticket>`. Done when its answer no longer lists your ticket.

One agent holds one device. A ticket lasts two hours; it ends by itself when its session is closed.

## The line does not move

`devices.py` without arguments lists who holds and who waits: the session's name, whether it is busy or idle, for how many minutes, for what. A subagent's ticket stands under the name of its main chat.

- The holder's session is idle, or has held the device for more than 40 minutes: `SendMessage` to the session by that name: "Is ticket <n> (<its text>) still in use? If not: end the device's session, then `devices.py free <n>`." Go on waiting; the device comes to you through the line, no answer is needed.
- Another session's device and ticket are ended by that session only.

## Taken without a ticket

The ticket is yours and the cloud still says it is busy: the user is on it by hand, or a session has not read this file. Keep the ticket and look again every 10 minutes. Still busy at the third look: free the ticket, and the check goes to "not verified" with what the cloud showed.

A check of yours that broke off in the middle is no result: repeat it.
