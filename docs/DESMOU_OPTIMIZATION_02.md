# DesMou · Optimization & independent review register, part 2 (append-only; part 1: `DESMOU_OPTIMIZATION.md`, OPT-001–OPT-052)

Part 1 reached the size limit of rule 11 (each document under 25 000 tokens); new entries start here (USER D248 (11)). The rules of part 1 hold: every entry names its module and symbols, its benchmark command and dataset, the machine, before/after numbers, its invariants and its status; nothing is called faster without a measurement.

## Grouping the open views by course — OPT-053 the course of a view (30/11/2026, D251, D254)
- Module/symbols: `web/docking.js` `dockCourseOf`, `dockKeyOf`, `dockArrange` (called by `dockNormalize` on every placement change and render), `dockArtifactIndex` (the catalogue's path → course, a `WeakMap` per `data.artifacts` array, rebuilt when the array's length changes), `dockHead`/`dockChip`/`dockOpenList` (keys during render).
- Benchmark: `node tools/grouping_bench.js [--json]` (the real `docking.js` + `windows.js` in a synthetic DOM; 300 courses; catalogues of 2 000, 20 000 and 100 000 files; 31 open views: home, 12 course pages, 10 PDFs, 8 editors; 300 samples each). This session's Linux container, x86_64, 2 CPUs, Node 22.23.5.
- Observation: a PDF's course was found by scanning the catalogue for its path, for every view, at every arrangement: by course, `dockNormalize` p50/p95 0.16/0.25 ms (2 000 files), 0.99/3.3 ms (20 000), 7.4/13.9 ms (100 000); by hand (no arrangement) 0.005–0.012 ms. A render computes the keys several times more (chips, counts, the sidebar list).
- Change: the index of paths, built once per catalogue array at the first key. After, three runs: `dockNormalize` by course p50 0.017–0.031 ms, p95 0.034–0.082 ms at every size; all views' keys p50 0.008–0.014 ms; the index itself 0.3 ms (2 000), 6–7 ms (20 000), 30–37 ms (100 000) once per catalogue.
- Invariants: the same keys as the scan (the first row of a path wins, as `find` did); a catalogue read again is a new array and is indexed again; an array changed in place is indexed again by its length (the contract's case); no key from where a view was opened (a restored layout groups alike); by hand nothing is arranged.
- Not measured: the real catalogue on the owner's computers; the browser's paint of the chips and of the «Ανοιχτά» list with many courses (function checked by `tools/grouping_e2e.py`, not timed); the index build inside the first render after the catalogue loads (≈30 ms at 100 000 files) could move to idle time if a real catalogue is that large.
- Status: implemented and measured here (IMPLEMENTED, MEASURED locally).

## DesMou's own window — OPT-054 its start, and the CI's first read of Chrome (02/12/2026, D258–D260)
- Module/symbols: `desmou/api/launcher.py` `launch` (host `window`), `desmou/api/embedded.py` `Window`; the page's bootstrap (`web/app.js`: ready → catalogue → two frames → `/api/bootstrap-ready`). Measured with `DESMOU_STARTUP_PROFILE=1 python -m desmou --window --smoke-browser` (`launch_phases_ms`).
- This session (Linux, WebKitGTK 2.52, Xvfb): `spawn_to_usable` ≈1.76 s.
- CI, job `own window`, `spawn_to_usable_ms`, first start on a fresh runner / a second start right after (runs 46910823264, 46913839829, 46916063195, 46922420529, 46927877998): Windows (WebView2) 9 402, 13 518, 10 922, 10 011, 10 163 / 1 561, 2 339; Linux (WebKitGTK) 8 306, 4 425, 4 321, 6 253, 7 508 / 1 182, 1 553, and the automatic choice 1 283, 1 331, 1 213, 1 137, 1 543; macOS (WKWebView) 7 808, 5 209, 7 756, 9 450, 8 473 / 9 192, 4 486.
- Observations: on Windows the first start is spawn-to-document (9.6 of 10.9 s: WebView2 and .NET starting for the first time on that runner); the second start is 1.6 s. On macOS the second start still took 9.2 s and 4.5 s; in the run with 9.2 s, ready-to-usable was 4.1 s (first) and 6.1 s (second), against 0.14–1.4 s for the Chromium app window on the same kind of runner (Package workflow, run 46922420631). The page waits there for two animation frames before it reports usable; WKWebView slowing the frames of a window that is not visible (the runner has no screen) is a hypothesis, not established. A person's Mac is not measured.
- The CI's first read of Chrome (OPT-001): the Foundation smoke's Chromium start reached 19 s at `e3f0856` and passed the 20 s limit at `08c167c`; `ci.yml` now reads `/opt/google/chrome` once before the smoke (458 MiB in 6 099 / 7 424 ms), and the smoke then confirmed readiness in about 1.7 / 0.8 s; at `99a67fa` the read took 4 823 / 13 702 ms and the smoke passed both times. The `live-browser` job reads it once before its Forum window step too (8 094 ms; the download then reached the Inbox in 1 004 ms). The limit and the launcher are unchanged.
- Invariants: the readiness limit (20 s) and the bootstrap's paint wait (5 s) unchanged; the same ticket, session claim and CSP in every host.
- Not done: a change to the own window's start (nothing to change before a person's Mac is measured); WebView2 missing on an old Windows.
- Status: MEASURED in the CI and locally; no optimization claimed.

## OPT-055 · The row star and the left menu's buttons (05/12/2026, U1 D288, U2 D303)
- Module: `web/settings.js` (`settingsCourseRow`, `settingsFavoriteButton`, `settingsMenuVisibility`), `web/coursemap.js` (`cmCourseItem`, `cmFavoriteCount`).
- What could cost: each course row now has two buttons, so the list's DOM doubles; a star's click saves the settings and redraws the list; the large map is redrawn after a star.
- Measured (local, Chromium 158 headless, the synthetic seeded snapshot of `tools/coursemap_e2e.py`): a star's click to the saved setting 60–122 ms over three runs; a map cell to its list 63–89 ms (unchanged range from before U1). `tools/settings_e2e.py`'s list-refresh benchmark (200 courses, 5 000 exams) passed its own bounds.
- Invariants: one setting for every star (course page, list, map, every window); the focus kept on the redrawn star; no network.
- Not done: a benchmark with thousands of courses (the catalogue has a few hundred); a virtualized list (D301 asks for it in the solutions' lists, with S5).
- Status: MEASURED locally; no optimization claimed.

## OPT-056 · The flow of the solutions' lists (05/12/2026, D301; planned with S5)
- The owner's requirement: «πρόσεχε πόσους workers βάζει πότε πρέπει να ανήγουν καινούργια παράθυρα μη σε βγάζει από εκεί που είσαι».
- Plan: lists render what is seen (virtualized), previews render lazily in place, at most the jobs service's bounded workers, a preview's work cancelled when the person moves on; no window opened by itself.
- To measure with S5: p50/p95 of opening a preview in place, workers alive during a scroll, peak memory with 500 solutions.
- Status: PLANNED.


## OPT-057 · «Νέα»'s sidebar, the explanations and the statistics (05/12/2026, D326, D327)
- What could cost: the sidebar redraws the whole list on every filter or fold; a tooltip and a card listen to pointer events in every window; the statistics fetch a course file from the infrastructure.
- Kept small by construction: a folded group builds no rows (with the default folding, the first semester's rows only, instead of every course); one tooltip element and one card per window, shown after a delay and never while the pointer moves on; the infrastructure's state kept 60 s; a course file asked with `If-None-Match` (304 reuses the kept copy) and read once per opening of the tab; the SVGs drawn only for the chosen exam and the trend.
- Measured: not yet as a benchmark; `tools/shell_e2e.py` runs the whole flow (52 courses of the synthetic snapshot, 21 exams of a course) in Chromium in about 20 s with no slow step reported. To measure: `browse()` in «Νέα» and «Κλασική» with 500 synthetic courses; the statistics tab from click to histogram with 200 exams.
- Invariants: no request from the page outside DesMou's own server; no distribution of a group under 10; the figures equal Python's `statistics` on the same grades (`tests/test_gradestats.py`).
- Status: DESIGNED; no optimization claimed.


## OPT-058 · The map of connections (06/12/2026, D7, D338)
- Module/symbols: `web/connections.js` — `connIndex`, `connSessions`, `connKids`, `connLayout`, `connWindow`, `connPaint`.
- What could cost: a map of a whole catalogue with every branch open is thousands of rows (200 courses × 36 exam sessions × 108 papers = 29 601 nodes with the courses' channels); a session's name found by scanning every list; a layout per scroll event; every row in the page.
- Kept small by construction: one pass over the lists by course (`connIndex`), and a branch asks that index, never the whole catalogue; a branch is built only when it is first opened (the whole catalogue closed is 201 nodes); a session's name from its own rows (the grid's helper `shellExamLabel` scans three lists per call, so it is not used); the layout once per opening or closing of a branch, O(n), a parent at the middle of its children; on a scroll only the rows within a window of the view (±420 px) are in the page, keyed by node id and reused, the links of the window drawn as one `<path>`; the row with the keyboard focus stays in the page wherever the view is scrolled; `aria-level`, `aria-posinset` and `aria-setsize` keep the tree readable for a screen reader although most rows are not in the page.
- Reproduce: `python -m tools.shell_e2e` (the `map_bench` of its JSON: in a page of its own, `data` becomes 200 courses with 21 600 papers, then `connDraw`, `connExpandAll`, 20 `connPaint` at steps of the scroll, one `connToggle`, each timed with `performance.now()`); the counts and the window are asserted in `tests/test_connections_js.js` (29 401 nodes without channels: the window of a 700 px view never holds 70 rows).
- Measured (Linux, Chrome for Testing 158, three runs of the bench on this machine; nodes 29 601, in the page 52): index and the layout of the closed catalogue 29–37 ms; every branch opened (every branch built, the layout of 29 601 rows, one window painted) 73–83 ms; a paint of a window 1.7–1.8 ms on average, 2.5–2.8 ms at most; closing one branch 24 ms. The runner's numbers are in the record after the CI of D7 (D339).
- Invariants: an id is one node (a path listed twice is one paper); every node of the tree is reachable by the keys alone; the map reads only the lists already loaded (no request, nothing leaves the computer); the cards on its nodes are D5's, built from the same data.
- Status: MEASURED (this machine); no comparison with a map that puts every row in the page was made, so no improvement is claimed over one.
