# ActiveCollab (MCP `activecollab`)

A write is done when a read-back shows it: after a comment, a new task, a move, an estimate or time, `get_details_by_id` on the task, and the comment with its pictures in place, the column, the estimate or the time are there as intended. Only then it is reported.

The task id is the number after `/tasks/` in the link or `<id>` in `?modal=Task-<id>-<project>`; the tools take the same id. A short `#4` is a number inside the project: find it with `filter_tasks` in the card's project.

## Read a task

- `get_details_by_id`: description, column, assignee, attachments, predecessors.
- `list_comments`: every page, newest first.
- `get_history_of_changes`: design links replaced in the description.
- Attachments and images open after `authorize_file_urls`.
- Answers are heavy (a task is about 8k characters, five comments about 13k) and take no field filter. Surveying more than three tasks is a subagent's job: it reads them and returns a summary.

Done when the description, every comment page, the history and every attachment are read.

## Comment

`create_comment(entity_type: task)`, HTML body.

- Mention: `<span class="new_mention" data-user-id="<id>">Name Surname</span>`. With `class="mention"` the markup stays unprocessed and the person is not subscribed to the task, so no notification (verified on the subscriptions of 63 tasks).
- Edit your comment: `update_comment`, replaces the whole body.
- `start` on `<ol>` is stripped: write continuous numbering by hand with `<br>`.
- Images: JPEG or PNG, WebP gets no preview. Keep them small: crop to the element, JPEG at about 50% quality; the base64 of each file runs through the context. Codes from `prepare_file_upload` go to `uploaded_file_codes`. It answers "not available on this account": send the text, then attach in the browser (claude-in-chrome): task → Edit on the comment → `file_upload` with local paths → Update Comment; check `attachments_count` in `list_comments`. `upload_files` is the last resort: base64 runs through the context, one file per call, `files = {"files": {"filename", "contents", "mime_type"}}`.
- A task's description (`text` of `create_task`, `update_task`) takes HTML as well: `<p>` renders as paragraphs (checked 27.11.2026).

## Create

`create_task(project_id, task_list_id, name, labels, text)`; labels only existing ones, `text` in HTML (`<p>`). A picture on the task itself: `prepare_file_upload` → `uploaded_file_codes`; "not available on this account" → in the browser (claude-in-chrome): open the `permalink`, `find` the file input of the Attachments block («Add an attachment», not the comment editor's), `file_upload` with the local path; check that `attachments` in `get_details_by_id` is not empty.

## Estimate

`set_assignee_estimate` sets only the assignee's estimate: with `total_estimate` 0 the task shows no estimate. Check `total_estimate` and `unassigned_estimate` in the answer; when the total is 0, set it in the browser (task → ESTIMATE → Add → Set). A person's ActiveCollab id: `filter_teams`.

## Move

`update_task(task_id, task_list_id)`; column ids are in the card. Closing a task (`mark_as_completed`) is not part of the chain, a copy or an empty task included.
