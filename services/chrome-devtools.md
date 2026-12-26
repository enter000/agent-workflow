# Browsers: Chrome DevTools and claude-in-chrome

The agent's browser is a separate test Chrome that starts windowless on first use (MCP `chrome-devtools`); never launch the user's regular Chrome. A manual login needs a visible window: how to get one depends on how the `chrome-devtools` MCP server is started on this machine (its headless option). It starts with `--mute-audio`: nobody can mute a windowless browser. A browser you start yourself is silent too, and it leaves the computer's sound output closed: an opened output pulls the user's wireless headphones to this computer even when nothing is heard (26.12.2026, about once a minute for a whole check). The parts are in `../skills/pretest/tools/silence.mjs`. Chrome and Chromium: `args: QUIET_CHROMIUM` in every `launch`. The flags also keep Chrome out of macOS's "Now Playing", which pulls the headphones by itself when a film with a sound track plays. The Chrome of the `chrome-devtools` MCP has `--mute-audio` alone, so a page with a film is opened there with its media blocked (`new_page` on `about:blank`, `mock_network` with `resourceType: media` and `abort: true`, then `navigate_page` to the page), and the film itself goes through a script. The check, macOS: `/usr/bin/log show --last 5m --style compact --predicate 'process == "mediaremoted" AND eventMessage CONTAINS "isPlaying changed to true"'` prints no line of the run's browser. Playwright's WebKit has no such flag, and a muted element there may still open the output: abort the media requests (`isMedia`) before the first page. A film whose motion has to be seen in Safari goes to a real phone, or plays here under `context.addInitScript(silence)`, one run at a time.

## Chrome DevTools

- The browser is shared by all sessions. One tab per test profile: `new_page` with `isolatedContext` = the profile, then only its `pageId`; a context logs out neither other profiles nor the user. Width: `emulate` with `viewport`.
- Files the tools read and write (`filePath`, `sourcePath`) sit in the project folder or in a folder the server was started with: `--filesystemRoot <folder>`, once for the scratchpad's parent and once for `~/.workflow/tasks`. "Not within any of the configured workspace roots": that folder has no flag in the server's launch command.
- `set_logpoints` prints a running script's variables with no edit and no rebuild, on a stand too: `<script URL or source path>:<line> <expression>`, read in `list_console_messages`. It comes before a temporary `console.log`.
- A style that differs from the mockup: `get_css_styles` names the rule that won and the value behind its variable.
- A page here runs `requestAnimationFrame` at full rate without a window: time animations here; sample state with `evaluate_script` logs rather than screenshots; reload after a resize so ScrollTrigger recomputes.

## claude-in-chrome

The user's own Chrome, with their logins.

- A tab in the background freezes `requestAnimationFrame` (`document.hidden` is true): 3D scenes and tweens stop.
- A `javascript_tool` script keeps running after its 45 s timeout and may click later: one or two actions per call, waits up to 15 s, reload the page after a timeout.
