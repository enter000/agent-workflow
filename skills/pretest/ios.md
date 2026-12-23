# iOS simulator

Mobile Safari from Xcode. When `xcode-select` points at Command Line Tools, `simctl` is found only with `DEVELOPER_DIR`.

```sh
export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer
xcrun simctl list devices available            # closest width to the frame
xcrun simctl boot "iPhone 13 mini"             # 375px; "iPhone 13" 390, "iPhone 13 Pro Max" 428
xcrun simctl bootstatus booted -b
for d in $(xcrun simctl list devices booted | grep -oE '[0-9A-F-]{36}'); do   # silent: every boot sets the volume back to 60
  plutil -replace sim_volume -integer 0 ~/Library/Developer/CoreSimulator/Devices/$d/data/var/run/simulatoraudio/audiosettings.plist
done
xcrun simctl openurl booted "http://localhost:<port>/<route>#<id>"
xcrun simctl io booted screenshot <file>.png   # the whole phone screen at 3x
xcrun simctl shutdown booted                   # at the end of step 3
```

- The simulator plays through the Mac's speakers with no window to mute: set its volume to 0 right after every boot, before the first page. `muted` and `volume` of the page stay as they are, so a sound button can still be checked.
- The simulator's Safari opens the Mac's `localhost` as is.
- A block below the first screen: a `#id` anchor in the URL.
- One simulator serves all sessions: `openurl` and the shot back to back. `boot` on a running one fails mentioning `Booted`; carry on.
- The simulator is older than users' phones: check a difference caused by a feature newer than its Safari against the project's `browserslist` before fixing it.

## Taps and swipes

`safaridriver` does not attach to an iOS 15 simulator. Taps come from a small Swift helper you write on `CGEvent` (click, drag in 16 ms steps) and build with `xcrun swiftc` and the `DEVELOPER_DIR` above; it needs the macOS Accessibility permission, which only the user grants. Use it when only a touch can verify the item; the user leaves the mouse and keyboard alone meanwhile, so warn them and wait for the answer.

- Before every action: `tell application "Simulator" to activate`; otherwise the click lands in the window on top.
- Phone coordinates are the Simulator window plus its frame; verify with a `screencapture` of the window.
- On-screen keyboard: menu I/O → Keyboard → Toggle Software Keyboard; ⌘K does nothing.
- A drag turned into text selection: reload with `openurl`.

## Page errors, mocked data, scrolling

The simulator's Safari has no console here and cannot have its requests mocked. Put [`tools/mock-proxy.js`](tools/mock-proxy.js) between it and the dev server: `node tools/mock-proxy.js <proxy port> <dev server port> '<url substring>=<json file>' ...` and open `http://localhost:<proxy port>/<route>` in the simulator.

- A request whose URL contains a substring gets that file; everything else goes to the dev server unchanged.
- `?__log=1` on the page URL: window errors, unhandled rejections and `console.error` (the app's error boundary logs there) arrive in the proxy's stdout as `[LOG]` lines with the stack. An error screen in Safari is diagnosed this way without the Web Inspector.
- `?__scroll=<css selector>`: the page scrolls to the element once it appears, which reaches a block below the first screen without taps.
- Chrome works through the same proxy, so both browsers see the same data.
