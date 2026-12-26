# Pachca (MCP `pachca`)

The agent sends nothing to Pachca: no messages, thread replies, reactions or scheduled drafts. Reading chats, threads and messages is fine.

- Before a draft, read the last messages with this person or in this chat, and note three things for yourself: what they should do or understand after reading, what they already know, which words they may not know. The draft answers the first, leaves out the second and explains the third in plain words. After a remark on the draft, show the whole text again, not the changed part.
- A new scope needs a new token from Automations → API, which the user enters in a separate terminal.
- A message in the user's name is a draft they send themselves: by default the text in the answer, ready to paste; a draft in Pachca (`create_draft`) when they ask for one there. Never `send_message`, not even on «отправь»: it puts an app badge on the avatar that names the agent's program, and no setting hides it (dev.pachca.com, «Как выглядят сообщения»). Put a draft in the chat and say it waits for their click: sent from the app, it has no badge (user's correction 22.12.2026). Never a draft with `schedule`: it goes out by itself.
- Pachca does not render `-` or `1.` lists: one item per line with a blank line between, paragraphs up to four lines, paths and labels in inline code.
- Text the user pastes by hand: links as bare URLs. The input field keeps `[text](url)` as typed, brackets and all.
- A reply to a message belongs in its thread, not as a quote in the chat: a draft goes to that thread (`entity_type: thread`), and text handed over in the answer names the thread.

## Reading for a task

1. Search messages for the task key, and for its number in an earlier tracker when it has one.
2. Skip build messages from bots. Around each message a person wrote, read the thread, or the chat of that hour when there is no thread.
3. A requirement or a decision found there becomes a line in the task file with the link to the message. Where it contradicts the task's description or comments, the later one counts, and the user is told which one that is.

Nothing found is the usual result: go on.
