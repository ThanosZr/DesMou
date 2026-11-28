# R49 / R41 manual desktop acceptance — Windows and macOS, two monitors

Status: all cases **OPEN** until a person runs them on real hardware and records results. Automated Xvfb/headless evidence does not replace these. Use synthetic or authorized material only; do not record private notes, paths or account data in results.

## Setup (record in the result table)

1. Machine, OS version and build, CPU architecture (macOS: Intel or Apple silicon), browser and version (`chrome://version`), DesMou branch `lab-desmou-0.6.0-shell` and **exact commit** (`git rev-parse HEAD`).
2. Two physical monitors: resolution and scaling of each (e.g. 2560×1440 @125 % and 1920×1080 @100 %), arrangement (secondary **left of** primary to get negative coordinates; repeat once with it **above**).
3. Fresh start: `python run.py` (default single-realm windows). Optional comparison: `DESMOU_NATIVE_WINDOWS=1 python run.py` (legacy host, flagged).
4. Load the local cache (or Refresh public sources if online), open a course with a PDF (synthetic fixture from `tools/synthetic_cache.py` or an authorized file).

## Cases

| # | Action | Expected | Result / notes |
|---|---|---|---|
| M0 | Re-check of the earlier report ("a new tab with a truncated loopback `/#popout` URL"): with the exact commit, open a PDF, press ⧉ and also drag its tab outside | A separate window titled "DesMou — Document · …" (no tab strip, no address bar); **no** workspace tab whose title is a URL; nothing containing `popout` anywhere. Record the commit you tested and, if you can, the commit of the original report | |
| M1 | Drag the PDF tab (or ⠿) outside the DesMou window and release on the desktop | A new OS window titled "DesMou — Document · …" appears at the release point; no tab strip, no address bar; the main window keeps working | |
| M2 | Move that window to the second monitor, resize it, maximize with ⛶, restore | Moves/resizes freely; ⛶ fills the monitor's work area and restores | |
| M3 | Drag a tab from the second-monitor window back onto the **left edge** of the main window | Dashed zones and a highlight show while dragging; the view docks left with the same page/zoom | |
| M4 | Open two separate windows (⧉ and ▾ → Separate window); drag a tab from one onto the other's title bar | View becomes a tab there; the emptied window closes | |
| M5 | Start a drag outside the window, press **Esc** before releasing | Nothing moves; no window opens | |
| M6 | Close a separate window with the OS close button | Its views return to their default positions; filters and page/zoom kept | |
| M7 | Planner → Notes: type text, do **not** save; move the planner to a separate window; type more; ⇲ back | Text intact everywhere; "unsaved" protection still prompts on close/exit | |
| M8 | Second window on the left monitor (negative x). Save a layout preset. Exit DesMou and restart | Restart shows a dashed "Saved separate window" frame; ↗ reopens it on the same monitor (or clamped onto the current one if not permitted) | |
| M9 | Unplug or disable the second monitor while a window is on it; then reopen a saved window | No window is lost off-screen; it is clamped onto an available display | |
| M10 | Different DPI: move a window between 100 % and 125–150 % monitors | Text/PDF stays sharp after the move; hit-testing of drop zones still matches the pointer | |
| M11 | Focus: Windows / open views menu → click a view in another window | That window comes to the front (record if the OS refuses focus stealing) | |
| M12 | ▾ → Second screen (first without, then with "window management" permission if the browser offers it) | Without permission: opens beside the app with a hint; with permission: opens on the other monitor | |
| M13 | Ctrl/⌘+K in a separate window | Search opens in the main window | |
| M14 | Start a PDF render, immediately close its view in a separate window | No orphan `pdf_worker`/`pdf_wasm_worker` process remains (Task Manager / Activity Monitor) | |
| M15 | Exit DesMou from the main window with separate windows open | All DesMou windows close; no browser process of the DesMou profile remains | |
| M16 | Popup blocking: if the browser blocks a window (e.g. drag held > 5 s) | Message "Window unavailable; view retained in dock"; the view stays where it was. A window that opens but does not load shows "Window did not load; view returned to its default position" instead: record which message appeared | |

Record: pass/fail, timings if visible, screenshots without personal data, and any OS-specific limitation (e.g. macOS full-screen Spaces, Windows Snap). Report results in `DESMOU_T006_ACCEPTANCE_CHECKLIST.md` with the exact commit; do not mark R49 physical gates PASS without them.

## Results log (append one block per run; do not edit earlier blocks)

Iteration 05 (27/11/2026): no physical results had been received, so every case above stays OPEN. Automated evidence added for M0 only (not a substitute for the manual run): the old `#popout` child-realm path does not exist in any served script; a static Node check fails if any script declaration replaces a Window member such as `open` (the root cause of the report) and found and fixed one more such declaration (`status` in app.js, now `appStatus`); the cross-platform headless test confirms in real Chromium that native Window methods stay native and that loading `/#popout:…` creates no tab, no window and no session.

Iteration 06 (27/11/2026): again no physical results were received (Git, project documents and repository issues checked), so every case stays OPEN. Automated Windows CI evidence (not a substitute): with trusted clicks on ⧉, 0 of the failed separate windows were popup-blocked; they were windows whose document loaded but whose ready ping was lost, and PDF fetches refused at the server's listen backlog (fixed, D072). For M4 and M16 please record the exact message shown and whether the view stayed docked or returned to its default position.

Iteration 07 (27/11/2026, base 20201f3): no physical results were received (Git, the project documents and the repository issues checked again), so M0–M16 stay OPEN. Automated evidence at 20201f3 (not a substitute): Windows CI soak 8/8 cells with 0 blocked windows, 0 load timeouts, 0 readiness rescues and 0 PDF failures. When you run the script, record for M4/M16 the exact text ("Window unavailable; view retained in dock" or "Window did not load; view returned to its default position") and, for long sessions on a real machine, the DesMou memory in Task Manager / Activity Monitor before and after (iteration 07 attributes the long-session growth by process: the DesMou page renderer about 50–60 KB per window opened and closed, and in one local run Chromium's own WebUI omnibox-popup renderer; see `DESMOU_T006_WORK_ITERATION_07.md`).

Iteration 08 (28/11/2026, base cdd76e4): no physical results were received (Git, the project documents, the repository issues and the project's earlier chats checked), so M0–M16 stay OPEN. Change that affects the run: DesMou now starts through a one-time launch ticket (D080), so the browser command line carries `#boot:` and a ticket instead of the session. Nothing changes in the cases above. If you test on a machine with a second standard account, you can also run `python tools/launch_ticket_probe.py` from that second account while DesMou runs, and record its output. It prints only kinds, lengths and status codes. Expected: `boot`, 403 as a session, and on Windows/macOS either `command_line_denied` or 403/a stopped DesMou as a claim.

Iteration 09 (28/11/2026, base 4cb4f7e): no physical results were received (Git, the project documents, the repository issues (0, open or closed) and the project's earlier chats checked), so M0–M16 stay OPEN. Nothing in the cases above changed: iteration 09 changes no window, docking or startup behaviour of a normal launch (`DESMOU_SMOKE_DATA_ROOT` is read only by `run.py --smoke-browser`, D085).

```
Date / tester:
Commit (git rev-parse HEAD):
OS + build, CPU (Intel / Apple silicon / x64 / ARM64):
Browser + version (chrome://version):
Displays (resolution @ scaling, arrangement):
Command (python run.py / DESMOU_NATIVE_WINDOWS=1 python run.py):
M0..M16: PASS / FAIL / N/A + notes (no personal data, paths or screenshots with private content)
```
