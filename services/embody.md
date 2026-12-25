# TestMu Embody

Real phones the agent drives itself through the `embody` MCP server: no browser in between, a list of the elements on the screen with every shot, a step in 4-6 s. The first choice for a phone check; BrowserStack Live ([`browserstack.md`](browserstack.md)) keeps what is listed at the end. No `mcp__embody__*` tools: the session is older than the connection (restart it) or the user has to sign in (`/mcp` → `embody` → Authenticate).

- Free plan: one device at a time, 30 minutes a session, 8 credits a minute of a real phone, 1 of the iOS simulator; the credits are given once. `credits_balance` before and after a check, the remainder goes into the report. Out of credits: BrowserStack, and tell the user; nothing is bought without the user's word.
- One device for all sessions: `lease_create` refuses the second (`CONCURRENCY_LIMIT_REACHED`), nobody's check is cut off. Wait or take BrowserStack.
- Prepare the build, the link and the steps first, then `lease_create` (`real-ios` or `real-android`, `device`, `os_version`, `ttl_seconds`); `lease_release` right after the last step, also after a failure.
- Open a page: `act` `launch` `com.apple.mobilesafari` or `com.android.chrome` in a call of its own, then in the next one `tap` on the address field (Safari: `id=TabBarItemTitle`), `type` the address, `key` enter. Then `wait_for` with a text of the page instead of a pause.
- A tap by `text=` / `label=`; a button without a name by x,y of the last `look`. A shot right after a tap may catch a page still loading: look again before calling it a bug.
- A blank page for more than 15 s: open any other site. It is blank too: the phone is faulty, release it and take another.
- A stand behind basic auth: Safari shows its window, the fields are in the element list; the password goes in with `sensitive: true`, from where the card says it is kept.

## A local build

A real phone there does not open `localhost`; the build gets a temporary address:

`node <this repository>/skills/pretest/tools/expose.mjs <port> </path> [allowed host ...]`, in the background. It prints one link with a one-time key; without the key the address answers 403. It needs `cloudflared` on the PATH.

- Outside hosts are blocked by CSP, so the counters of the client stay clean; name the hosts the page needs (maps, fonts) as arguments, `*.example.com` works.
- Requests reach the local server as they are, forms included: a build whose API is a real one gets test data only.
- The address lives while the command runs: stop it right after the check. The traffic goes through Cloudflare and TestMu: a build the card forbids to show outside goes to BrowserStack.
- Hot reload does not pass (no websocket): serve a build, or reload the page.

## What stays in BrowserStack

- Smoothness by eye: Embody gives shots and a recording of 10 frames a second, a short stutter does not show.
- iOS 26 and newer, iPhone 17 and newer, real iPads: not on the free plan. A look at layout on iOS 26-27 without a real phone: `ios-simulator`.
- Embody is busy or out of credits.
