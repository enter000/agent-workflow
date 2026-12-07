# Browsers: Chrome DevTools and claude-in-chrome

The agent's browser is a separate test Chrome that starts windowless on first use (MCP `chrome-devtools`); never launch the user's regular Chrome. A manual login needs a visible window: how to get one depends on how the `chrome-devtools` MCP server is started on this machine (its headless option).

## Chrome DevTools

- The browser is shared by all sessions. One tab per test profile: `new_page` with `isolatedContext` = the profile, then only its `pageId`; a context logs out neither other profiles nor the user. Width: `emulate` with `viewport`.
- `take_screenshot` and `take_snapshot` with `filePath` write only into allowed folders, not the scratchpad, and `take_screenshot` appends `.jpeg`.
- A page here runs `requestAnimationFrame` at full rate without a window: time animations here; sample state with `evaluate_script` logs rather than screenshots; reload after a resize so ScrollTrigger recomputes.

## claude-in-chrome

The user's own Chrome, with their logins.

- A tab in the background freezes `requestAnimationFrame` (`document.hidden` is true): 3D scenes and tweens stop.
- A `javascript_tool` script keeps running after its 45 s timeout and may click later: one or two actions per call, waits up to 15 s, reload the page after a timeout.
