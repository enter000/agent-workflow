# BrowserStack

Real phones in BrowserStack Live, driven with claude-in-chrome in the user's browser, where Live is signed in. Not signed in: the items go to "not verified" with "sign in to BrowserStack Live".

- A local build reaches the phone through the BrowserStack Local app, installed and signed in once by the user: `open -g /Applications/BrowserStackLocal.app`. On the phone `http://localhost:<port>/…` opens as `bs-local.com`. At the end: `osascript -e 'quit app "BrowserStackLocal"'`.
- Session: `live.browserstack.com/dashboard` → iOS or Android → click the device → the browser icon that appears in its row. Parameters in the dashboard URL do not start one.
- Address: click the phone's address bar, type, Enter. A page through the tunnel takes ~20 s; a shot with only the header and footer is a page still loading. Characters typed with Shift (`:`, `(`, `"`) are lost on the way to the remote device: the colon before a port goes in from the phone's on-screen keyboard, symbols layout.
- Checks are by eye: the motion and its smoothness, a still or wrong value, the layout, a tap and back; a series of shots shows a sequence. Exact timings (when an animation starts, when it lands) are set in code and match in every browser: they are measured once, locally, in Chrome or the iOS simulator. A measurement on a remote device is for a device where the eye sees a pause or a jerk. A scroll-linked animation is also scrolled on the real iPhone while the page's main thread is blocked for a few seconds (a busy loop from the console): one that freezes is driven by JS and will stutter for QA.
- Shots: `zoom` on the phone's region with `save_to_disk`; the same region for the old and the new build.
- Devices from the project's `browserslist`: an iPhone on the oldest iOS it allows and one on the newest; Android when the diff touches swipes, drag or a slider. Prefix risks of step 2 (`backdrop-filter`) show on iOS below 18.
- One session at a time; it takes a tab in the user's browser and the plan's minutes. End it with "Stop Session" in the left menu, then close the tab.
