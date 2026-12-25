# TestMu Embody

Real phones the agent drives itself through the `embody` MCP server: no browser in between, a list of the elements on the screen with every shot, a step in 4-6 s. The first choice for a phone check; BrowserStack Live ([`browserstack.md`](browserstack.md)) keeps what is listed at the end. No `mcp__embody__*` tools: the session is older than the connection (restart it) or the user has to sign in (`/mcp` → `embody` → Authenticate).

- The Starter plan (`plan_status`): 1,000 credits a month, unused ones carry over, 8 credits a minute of a real phone, 1 of the iOS simulator, a session up to 2 hours. `credits_balance` before and after a check, the remainder goes into the report. Out of credits: BrowserStack, and tell the user; no `buy_credits` or `subscribe_plan` without the user's word.
- Two devices at once for all sessions together: a session holds one at a time, so that another one can work beside it. `lease_create` refuses the third (`CONCURRENCY_LIMIT_REACHED`), nobody's check is cut off: wait or take BrowserStack.
- Models: iPhone XR to 17 Pro Max and Air, iPads, iOS 14-27; Android 9-18, foldables and tablets included. `lease_get` shows only a part of them: the full list with versions is in `Candidates` of the refusal to a model outside the plan (`device: "iPhone 18 Pro"`), which costs nothing.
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
- The newest models: iPhone 18, Galaxy S26 Ultra (`NOT_IN_PLAN`).
- Embody is busy or out of credits.
