# TestMu Embody

Real phones the agent drives itself through the `embody` MCP server: no browser in between, a list of the elements on the screen with every shot, a step in 4-6 s. The ticket to take before `lease_create`: [`devices.md`](devices.md). No `mcp__embody__*` tools: the session is older than the connection (restart it) or the user has to sign in (`/mcp` → `embody` → Authenticate).

- 8 credits a minute of a real phone, 1 of the iOS simulator. `credits_balance` before and after a check, the remainder goes into the report; no `buy_credits` or `subscribe_plan` without the user's word.
- The plan sets the devices at once, for all sessions together. `lease_create` refuses the one above it (`CONCURRENCY_LIMIT_REACHED`), nobody's check is cut off; `lease_get` without a lease names what runs, so a lease gets the ticket's text as its `name`.
- Not here: smoothness by eye (shots and a recording of 10 frames a second, a short stutter does not show); Windows, in any plan; some of the newest models (`NOT_IN_PLAN`).
- Models: iPhone XR to 17 Pro Max and Air, iPads, iOS 14-27; Android 9-18, foldables and tablets included. `lease_get` without a lease lists them with versions.
- With the ticket: `lease_create` (`real-ios` or `real-android`, `device`, `os_version`, `ttl_seconds`); `lease_release` right after the last step, also after a failure, then the ticket back.
- Open a page: `act` `launch` `com.apple.mobilesafari` or `com.android.chrome` in a call of its own, then in the next one `tap` on the address field (Safari: `id=TabBarItemTitle`), `type` the address, `key` enter. Then `wait_for` with a text of the page instead of a pause.
- A tap by `text=` / `label=`; a button without a name by x,y of the last `look`. A shot right after a tap may catch a page still loading: look again before calling it a bug.
- A blank page for more than 15 s: open any other site. It is blank too: the phone is faulty, release it and take another.
- A stand behind basic auth: Safari shows its window, the fields are in the element list; the password goes in with `sensitive: true`, from where the card says it is kept.

## Real or virtual

- A real iPhone is ready in 2 s, a local build goes from the link to three screens in 49 s (26.12.2026).
- Virtual phones are no shortcut: `ios-simulator` took almost 4 minutes to start (26.12.2026, iOS 27.1) and opened as a foldable, so name the `device`. It is worth it for a long session, 1 credit a minute against 8. The Mac's own simulator ([`../skills/pretest/ios.md`](../skills/pretest/ios.md)) starts in 15 s and opens `localhost`, but its iOS may be years old.

## Browsers

- Android: Chrome `com.android.chrome`, Yandex Browser `com.yandex.browser`, Firefox `org.mozilla.firefox`, Edge `com.microsoft.emmx`, Opera `com.opera.browser`, Samsung Internet `com.sec.android.app.sbrowser` are installed (checked on a Galaxy S24; Yandex on a Pixel 9 too). Yandex: close its two windows (`id=permission_deny_button`, `id=bro_popup_cross_icon`), then the address goes into `id=suggest_omnibox_query_edit` after a tap on `text=#search or site`.
- An Android phone may come lying on its side even with `orientation: portrait`: `device_control` `rotate` `portrait` after the browser is open.
- iPhone: Safari and Chrome `com.google.chrome.ios`; no Yandex, Firefox or Edge.
- Mac (`macos-tahoe`, 1 credit a minute): Safari only. Yandex Browser goes in from its site in half a minute, no admin rights: `curl` the dmg from `https://browser.yandex.ru/download?os=mac&full=1`, `hdiutil attach`, copy to `~/Applications`, open; the window appears after a click on its Dock icon.
- Linux (`ubuntu`, 0.2 credits a minute): Chrome.

## A local build

A real phone there does not open `localhost`; the build gets a temporary address:

`node <this repository>/skills/pretest/tools/expose.mjs <port> </path> [allowed host ...]`, in the background. It prints one link with a one-time key; without the key the address answers 403. It needs `cloudflared` on the PATH.

- Outside hosts are blocked by CSP, so the counters of the client stay clean; name the hosts the page needs (maps, fonts) as arguments, `*.example.com` works.
- Requests reach the local server as they are, forms included: a build whose API is a real one gets test data only.
- The address lives while the command runs: stop it right after the check. The traffic goes through Cloudflare and TestMu.
- Hot reload does not pass (no websocket): serve a build, or reload the page.
