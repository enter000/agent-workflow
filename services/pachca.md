# Pachca (MCP `pachca`)

The agent sends nothing to Pachca: no messages, thread replies, reactions or scheduled drafts. Reading chats, threads and messages is fine.

- A new scope needs a new token from Automations → API, which the user enters in a separate terminal.
- A message in the user's name is a draft they send themselves: by default the text in the answer, ready to paste; a draft in Pachca (`create_draft`) when they ask for one there. Never `send_message`: it also puts an app badge on the avatar. Never a draft with `schedule`: it goes out by itself.
- Pachca does not render `-` or `1.` lists: one item per line with a blank line between, paragraphs up to four lines, paths and labels in inline code.
- A reply to a message belongs in its thread, not as a quote in the chat: a draft goes to that thread (`entity_type: thread`), and text handed over in the answer names the thread.
