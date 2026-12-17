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
- Measured (Linux, Chrome for Testing 158, three runs of the bench on this machine; nodes 29 601, in the page 52): index and the layout of the closed catalogue 29–37 ms; every branch opened (every branch built, the layout of 29 601 rows, one window painted) 73–83 ms; a paint of a window 1.7–1.8 ms on average, 2.5–2.8 ms at most; closing one branch 24 ms. On the CI's runners (D339, the same bench, nodes 29 601, in the page 52): Chromium on Ubuntu 24.1 ms / 77.9 ms / 1.5 ms mean (1.7 max) / 24.7 ms; Firefox on Ubuntu 30 / 99 / 3.25 (4) / 31 ms; WebKit on Ubuntu 38 / 118 / 1.75 (2) / 28 ms; WebKit on macOS 26 / 56 / 1.55 (3) / 25 ms (the same job's other attempt: 66 / 156 / 2.85 (5) / 53 ms). The columns are: index and layout of the closed catalogue / every branch open / a paint of a window / closing a branch.
- Invariants: an id is one node (a path listed twice is one paper); every node of the tree is reachable by the keys alone; the map reads only the lists already loaded (no request, nothing leaves the computer); the cards on its nodes are D5's, built from the same data.
- Status: MEASURED (this machine and the CI's four engines); no comparison with a map that puts every row in the page was made, so no improvement is claimed over one.

## OPT-059 · The search in the chat (06/12/2026, D356; plan C step 1)
- Module/symbols: `desmou/community/chat.py` — `fold_text`, `search_terms`, `Chat.search`; `desmou/api/chat.py` — `ChatAPI.search`, the route `/api/chat/search`.
- What could cost: a search that folds every message's text (the accents taken off, the case folded) at every keystroke: about 10 µs a message, so 560 ms for 50 000 messages in a first version; a sort of all the hits for a word that is in every message.
- Kept small by construction: the folded text is kept on the message at the first search that reads it (never at the first fold of the log, so a person who does not search pays nothing, and OPT-047's numbers do not move) and dropped by an edit (`_msg_edit`); the channels' lists are merged newest first (`heapq.merge`) and the search stops at the one hit after `limit`, so a word that is in many messages reads a few; an author's folded pseudonym once per search, never kept (a name can change). The search is a read of the fold in memory: no event, no file written.
- Reproduce: `python -m tools.chat_benchmark --sizes 1000,10000,50000` (the `search_ms` of its JSON, p50 and max of 5 folds of the same log: `rare_cold` = a number that is in a few messages, asked first after the fold, so it reads every message and keeps each one's folded text; `rare_warm` = the same again; `common`, `three_words` = words in every message). The results' rules (accents and case, every word, the author's name, what is left out) are asserted in `tests/test_chat_search.py` with a second pseudonym, Elena.
- Measured (Linux x86_64, 2 CPUs, Python 3.13, p50 of 5, ms): 1 000 messages: `rare_cold` 7.2, `rare_warm` 0.74, `common` 0.10, `three_words` 0.10; 10 000: 77 / 8.8 / 0.16 / 0.12; 50 000: 381 (max 620) / 42 (max 71) / 0.15 / 0.12. Before the cache and the early stop, the same query cost 8.6 / 89 / 560 ms at 1 000 / 10 000 / 50 000 messages every time (a first version, the same bench), so the measured gain for a repeated search of a rare word is about 13× at 50 000 messages, and for a word that is in many messages more than a thousand-fold; the first search of a rare word after opening the chat is not faster than the first version (it does the same work once and keeps the result). The log's bound is 100 000 events: the bench's append stops at it, so 100 000 was not measured; the cost of the first rare search is linear in the number of messages in these three sizes (about 7.6 ms per thousand).
- Invariants: only what `page` would show is found (a deleted message, a blocked pseudonym's message, a channel a blocked pseudonym made are not); every word of the query is in the text or in the author's pseudonym (accents and case ignored, a part of a word is enough); newest first; at most 100 hits a request; the fold's state is not changed by a search.
- Status: MEASURED on this machine only (the CI does not run the bench); no claim for other machines. Candidate, not done: build the folded texts in a background thread after the first chat request, if a first search of 380 ms at 50 000 messages is felt.

## OPT-060 · «What's new»: the feed's questions (06/12/2026, D360–D362; plan D)
- Module/symbols: `desmou/community/chat.py` — `Chat.feed`, `Chat._news`; `desmou/api/chat.py` — `ChatAPI.feed`; `desmou/api/feed.py` — `new_files`, `FeedAPI.files`, `FeedAPI.state`, the routes `/api/feed/state` and `/api/feed/seen`; `web/feed.js` — the poll (`feedLoad`, every 20 s while the window is visible, and once after a change of the chat, with at most one question in a burst).
- What could cost: (1) the replies and mentions, and the unread messages per followed course, asked again every 20 s; (2) the files the last sync added: two manifests of the public cache (about 30 000 entries each) read and compared at every question; (3) the wire: the answer is repeated at every poll.
- Kept small by construction: the chat's part is a read of the fold in memory (no event, no file written); the replies and mentions are the newest first of the visible channels merged with `heapq.merge` and stopped at `limit`, **but a message older than 30 days is skipped, not a stop** (the log's order is the fold's, not the clock a peer wrote, so a stop at the first old message would be wrong): a log with few replies and mentions is read whole at every question, which is the «quiet» case below; the groups only for the courses the person follows (the page sends them; `None` is every course), at most 3 messages of a group; the files' difference compares blob SHAs only (no blob is read, a rename is not new, a changed file is), is kept for the pair `(since, current)` so the next questions cost nothing, and is capped at 500 listed files (the rest is counted); a person who never looked (no mark) gets only the id of the snapshot, so nothing old is ever news.
- Reproduce: `python -m tools.feed_benchmark --sizes 1000,10000,50000 --entries 5000,30000` (p50 and max of 5 in temporary folders). The log: messages over 200 course channels, exam threads and two general channels, none read, so every followed channel has a group (the worst case for the groups). «Busy»: every 9th message replies to the person and every 13th names them (the question stops early at 100 rows); «quiet»: about one in 5 000 does (the question reads the whole log). The cache: paths as the exam repository holds them, a sync that adds 40 files, renames 5 and changes 5, and the worst case of a person whose last look was the empty first snapshot. The rules (what is for the person, the groups, the marks, the difference, the routes) are asserted in `tests/test_chat_feed.py` with a second pseudonym, Elena; the page's model in `tests/test_feed_js.js`.
- Measured (Linux x86_64, 2 CPUs Intel Xeon 2.10 GHz, Python 3.13.18, p50 of 5, ms), 1 000 / 10 000 / 50 000 messages. **The chat's part.** The log's fold, which the chat itself pays at its first request (OPT-047), not the feed: 26–39 / 242–273 / 1 294–1 459. The first feed question after it, every course asked: busy 6.5 / 15 / 86, quiet 3.4 / 16 / 117. A later question for a person who follows 8 courses: **busy 1.5 / 1.3 / 4.5, quiet 0.8 / 5.4 / 34** (answer busy 47 / 62 / 62 KB, quiet 11 / 12 / 20 KB). A later question when every one of the 200 courses is followed: busy 6.4 / 11 / 87 (answer 281 / 317 / 319 KB), quiet 3.4 / 14 / 108. **The files**, 5 000 / 30 000 entries: the two manifests read from the cache 14 / 92, the comparison 2.6 / 15, the first question (both together, a new `FeedAPI`) 18 / 117, a later question for the same pair 0.22 / 0.21, a person who never looked 0.2 / 0.2; the worst case (every entry differs from the person's last snapshot) 13 / 88 with 500 files listed and 5 040 / 30 040 counted (72 KB). The answer for the usual case (45 new files) is 6.8 KB.
- Invariants: the feed makes no event and writes only the person's private mark (`private/feed.json`, forward only for the position of the log); a message is for the person only if it replies to theirs or names their handle, never their own, never a deleted or hidden one, never one of a blocked pseudonym; «new» is the position in the log (arrival) and «unread» the channel's read mark: two different marks, a message can be one and not the other; a cache that does not exist is not created by the question; a damaged or unknown snapshot says nothing new and the next mark repairs it.
- Status: MEASURED on this machine only (the CI does not run the bench); no claim for other machines and no comparison with an earlier version (there was none). The 20 s interval is a choice, not a result: at 50 000 messages a poll of a person who follows 8 courses costs 4.5 ms (busy) to 34 ms (quiet) on this machine, one who follows all 200 about 90–110 ms, and the log is walked whole in the quiet case. **A consequence to know:** the first feed question folds the chat's log (the `cold_fold_ms` above, 26 ms at 1 000 messages and 1.7 s at 50 000 on this machine, in a request thread), so the chat's first-fold cost moves from the first opening of the chat to the first draw of the home; a copy that never used the chat pays nothing (no log, no question answered). Candidates, not done, and not needed by these numbers at a log of this size: the first question delayed to idle time;  an index of the messages that reply or contain «@» so that the question does not read the log whole; answering «unchanged» when the log's position, the read marks and the snapshot are as the page last saw them (saves the 12–62 KB and the question at every idle poll); a smaller `limit` for the badge (the home needs three rows). If a person on a slower machine or with a larger log feels the quiet case, the first one to do is the index.

## OPT-061 · The home hero's living scene (08/12/2026, D390; D370 task 4)
- Module/symbols: `tools/brand_scene.py` — `Scene.loop`, `HERO_FADE_HZ`, `HERO_MOVE_HZ`, `hero_layers`, `build_hero`; `web/sky.js` — `mountSky` (`show`, `go`, `stop`, the observer); `web/sky.css` — `.sky-scene`, `.sky-layer`; the files `web/brand/desmou/hero-miami-{sky,city,street,still}.svg`.
- What could cost: the hero is the startup scene in three SVG layers (sky, city, street) that move on their own and lean with the pointer. A layer is an `<img>` of an SVG, and the browser paints the whole picture again at every instant in which anything inside it has changed. A first build gave each of the ~150 loops (stars, windows, reflections, lamps, palms, beams, the sun's breathing, the haze, the car) its own duration and phase, so the three layers were painted at every frame (60 times a second each).
- Kept small by construction: (1) the layers are in the page only while the hero is on screen (`IntersectionObserver`), the page is visible, motion is not reduced and the home is not static; otherwise they are taken out and the still twin (no animation at all) is all there is: a hero nobody sees costs nothing; (2) **every loop steps on one grid** (`Scene.loop`): durations and delays are whole ticks of 1/10 s (1/20 s for the haze that drifts across the sky), the steps are `steps(n)` of that grid, so all loops of a layer change the picture at the same instants and the layer is painted 10 times a second (20 in the sky), not 60; the windows' lights are jumps (`step-end`), the shooting star is stepped in its short interval; (3) the car, which crosses ~550 scene px a second, is the one smooth motion (`linear`), for the 4 s of each 25 s it is on the picture; (4) no script, no filter, no blur in any file, each file under 64 KB (13 / 38 / 18 / 44 KB); the three layers are made by one generator from one random sequence, so the still twin shows the same windows.
- Reproduce: `python -m tools.hero_cost --repeat 3` (CPU seconds of every browser process over a 10 s window after 7 s of settling, 1280×800; `--variant static|reduced|only-sky|only-city|only-street`); the canvas sky of the earlier commit: `git archive 8f7997d | tar -x -C /tmp/old && python -m tools.hero_cost --tree /tmp/old`. Unit: `tests/test_brand_scene.py` (every hero loop is on the grid; the files are what the generator writes); browser: `python -m tools.sky_e2e` (the layers are above the still twin, the hero's pixels differ from one moment to the next, the pointer moves the layers, reduced motion and the static home hold still, nothing is fetched from elsewhere).
- Measured (Linux x86_64, 2 CPUs Intel Xeon 2.30 GHz, headless Chrome for Testing 158.0.8127.107 drawing in software, so **relative only**; CPU seconds of all processes in a 10 s window, three runs each): the canvas sky of `8f7997d` (the one this replaces) **4.70 / 4.60 / 4.53** (renderer 3.1, GPU process 1.5); the first build of the hero, every loop on its own phase, **8.51 / 8.51 / 8.77** (renderer 5.4, GPU process 3.1; one layer alone 4.1–5.3, so a fixed cost per animated image plus ~2 s per layer); **the hero as certified, every loop on the grid, 3.43 / 3.75 / 3.35** (renderer 2.0, GPU process 1.4–1.6): 60 % less than the first build (medians 8.51 → 3.43) and 25 % less than the canvas sky it replaces (median 4.60), in this environment; reduced motion **0.02 / 0.01 / 0.01** and the static home **0.00** (one run) against **0.01** (two runs) for the canvas sky's static home: the still twin costs nothing once painted. In one core's terms the moving hero is about 35 % of a core here (the canvas sky was 46 %).
- A fault found on the way (measured, not guessed): the first build looked alive in the code and still in the browser: the observer started the layers before the still twin was added, the still twin was appended after them and covered them (0.00 % of the hero's pixels changed between frames 0.6 s apart; with the twin taken out 2.1–2.5 % did). `show` now puts the twin first; `sky_e2e` asserts the order and that the pictures differ.
- Invariants: no request outside the program's own server (the four files are in the server's allowlist); reduce motion and the static home show the still twin only; the hero's still twin and its layers draw the same picture (one random sequence); the intro's files (`scene-miami*.svg`) are byte-identical to D385's (the hero's random numbers are separate); a layer is never painted while the hero is off screen or the page hidden.
- Status: MEASURED on this machine only, in software drawing (the CI runs `sky_e2e` on Chromium, Firefox and WebKit but not the cost bench); no claim for a computer with a GPU or for the other engines, where `sky_e2e` is the only check; the steps' smoothness (10 Hz fades, 20 Hz haze) is a choice judged by eye on screenshots, not a measurement. Candidates, not done: the same hero drawn on a canvas by script (the old way: its cost was higher here), fewer simultaneous loops, a lower rate while the pointer is still.
- Correction 08/12/2026 (D403): D392 redrew the car that `car()` draws for both scenes, so the intro's files (`scene-miami*.svg`) are **no longer** D385's bytes; the invariant that holds is that the hero's random sequence is separate and the intro has no endless loop (`tests/test_brand_scene.py::test_the_intro_files_are_not_touched_by_the_hero`, whose comment still names D385).

## OPT-062 · Reading what other people published (08/12/2026, D401; found by the review D403)
- Modules: `desmou/api/workflow.py` `WorkflowAPI.published`, `published_open`, `pulls`; `desmou/workflow/github.py` `Client.listing`, `_call` (`MAX_RESPONSE`); `desmou/api/pdf_http.py` `pdf_bytes`; `web/workflow.js` `wfPublishedCard`, `wfReviewCard` (both load by themselves when the GitHub view is drawn).
- Hypotheses (not measured): (1) **request budget**: one opening of the view costs 2 calls for the published list (the repository, then the whole recursive tree every time; only the parsing is cached by tree id) and 1 + the roles file + 1 per open pull request (`MAX_PULLS` 30) for «Για έλεγχο»; without a sign-in GitHub documents 60 an hour per address, shared behind one address; (2) **the tree's size**: the whole tree is downloaded on every press even when it did not change; (3) **every page of a published PDF** first misses the private store, whose miss lists the whole Inbox (`Inbox.pdf` → `list()`) under the Inbox's lock, before the public cache is read; (4) **size ceiling**: `_call` stops at 16 MiB of base64 JSON, so a blob over about 12 MiB fails («response too large»), below the 32 MiB that `published_open` states.
- Reproducible benchmark to write before any change: the number of GitHub requests per opening of the view, counted by `tools/fake_github.py` (MOCK) with 0, 5 and 30 open pull requests, signed in and not; the time of `pdf_bytes` for a published PDF with an Inbox of 0, 100 and 1000 files (this machine only, relative). GitHub's own answers (304 to an ETag, the real limit) are settled only on github.com.
- Candidates: conditional requests (`If-None-Match`) for the repository and the tree; «Για έλεγχο» loaded on request; the public cache asked before the Inbox's listing (the same bytes: both are addressed by SHA-256); `published_open`'s limit made the client's real ceiling, or the blob read with a larger bound of its own.
- Invariants: the page never talks to GitHub; a published PDF never reaches the private store or a record; a file is opened only by a path of the last list and checked against its blob id.
- Status: HYPOTHESIS (review only, D403); finding (4) confirmed by a throwaway probe against the MOCK (11 MiB opened; 13 and 20 MiB refused), nothing measured for (1)–(3).
- Update 08/12/2026 (D404, changed; counted against the MOCK, not timed): (1) the published list costs **2 calls on the first press of a session and 1 after** (the default branch is kept; `tests/test_workflow_published.py::test_one_call_per_press_after_the_first` counts the fake's requests); «Για έλεγχο» still loads by itself **once per page load** (the page's flag, not per opening of the view: D403 (b)'s «a few openings an hour» overstated it), 1 + the roles file + 1 per open pull request; GitHub's own count is read from every answer, shown in the view's bar, and once it says none is left DesMou does not ask before the reset. Conditional requests were **not** built: GitHub documents that a 304 does not count for *authenticated* requests, and a reading without a sign-in is the case that needed it. (2) the whole tree is still downloaded per press (its size on github.com not measured). (3) the public cache is asked first; not timed. (4) the limit is the 10 MiB of a submission, inside the client's bounded answer (tested), a larger file opened on GitHub's page.

## OPT-063 · The solutions repository on the course pages: GitHub calls per reading (09/12/2026, D407)
- **Module:** `desmou/api/workflow.py` `WorkflowAPI.board_state`, `desmou/workflow/board.py`; page `web/workflow.js` `wfBoardTab`, `wfBoardWatch`.
- **Cost model (counted against the MOCK GitHub, `tests/test_workflow_board.py`; GitHub's own answers are the same calls by the REST documentation, not measured on github.com):** drawing a course page or its grid: **0 calls** (the board kept in `<root>/community/board.json`); a quiet refresh: **2 calls** (the tree of the default branch, the list of pull requests, 1 per 100); a pull request whose head, `updated_at` or state changed: **+2** (reviews, files) and **+3** the first time its base commit is met (the roles file's three names, kept by commit, up to 32); a first reading of a repository with N submission pull requests over B base commits: 2 + 2N + 3B. Without a sign-in GitHub allows 60 an hour per network address: the reading stops when fewer than 8 are left (kept for opening files) and at most 60 pull requests are read per refresh; the rest are said to be waiting and read on the next press.
- **Correctness invariants:** nothing is shown approved that GitHub's records do not prove (the stamp only for the newest merged pull request whose approved head brought the same path with the same blob id); a kept entry is reused only while GitHub lists the same head, update time and state; what is kept is read back checked; the page never calls GitHub.
- **Not measured:** the first `service.catalogue(manifest)` per public snapshot that names the courses (cached by snapshot id) on a real snapshot; the board's size for a large repository (bounded at 8 MiB on disk, kept in memory beyond that). **Candidates:** D402 G3 (the Worker as an edge cache) takes the 60-an-hour limit and the per-pull-request calls off the person's network; conditional requests for the authenticated case (D404).

## Profiles and posts for chosen friends — OPT-064 (09/12/2026, D413, D414, D416)
- **Modules:** `desmou/community/posts.py` (`pack`, `seal_pieces`, `open_piece`, `unpack`), `desmou/api/posts.py` (`posts_create`, `_posts_fetch`), `desmou/community/pm_lan.py` (`exchange`, `Outbox`).
- **Measured** (this computer, Linux x86_64, Python 3.13.18, plain-Python ChaCha20-Poly1305 and Ed25519; 5 runs): a post at the 1 MiB bound (4 000 characters and four pictures of 253 KB each, a container of 1 015 713 bytes, **63 pieces** of 21 993-byte envelopes) seals in **1.04 s p50 (1.10 s max)** and opens, joined and checked, in **1.05 s p50 (1.08 s max)**. A text post is one piece: milliseconds. Over the LAN on loopback (`tools/posts_lan_e2e.py`, rounds every 0.4 s): the answer to an invitation reached the inviter in **458 ms**, a post the other page in **607 ms**.
- **Bottleneck:** sealing a large post runs in the request (the private routes' one slot), so for about a second other private routes wait (they answer 429 after 2 s, and the page tries again). **Candidates:** seal in a bounded worker and answer at once with «pending»; the `cryptography` wheel where installed (identical bytes, measured first, design §3 of the private chat); pieces fetched per round in bounded batches on a slow network.
- **Correctness invariants:** a piece opens only under its post's key, id, index and count; the container's SHA-256 and the author's signature are checked before anything is kept; a picture is kept and sent only without EXIF, XMP, IPTC or text (the page re-encodes, the backend strips, a receiver refuses one that carries them); the LAN outbox answers only what this copy wrote; nothing is pushed into a copy.
- **Not measured:** many friends (n keys are n small envelopes); a full outbox (4 000 envelopes) answered to many peers; two computers on a real Wi-Fi.

## The Ocean Drive scene's shader build — OPT-065 (10/12/2026, D435, D436, D437)
- **Module and symbols:** `web/ocean.js` (`oceanMount`, `oceanBegin`, `oceanEnd`, `oceanBuilt`, the GLSL of `OCEAN_GLSL.lights` and `OCEAN_GLSL.image`: `map`, `normalAt`, `march`, `softShadow`, `ambOcc`, `lampsOn`, `shade`).
- **Bottleneck:** the first build of the scene's programs on the owner's RTX 5060 Laptop under Windows (Chromium's ANGLE → Direct3D 11, `KHR_parallel_shader_compile` present): **43,825 ms**; a second build of the same sources in the same process 1,047 ms. Under SwiftShader (CI, no parallel extension) the whole build takes about 215 ms, which is why no test saw it. Before D435 the build held the page, and DesMou's launcher closed the window at 20 s.
- **Benchmark (reproducible):** in the Claude desktop app's browser pane on the owner's computer, open https://example.com, load `web/ocean.js` of a given commit from raw.githubusercontent.com as a script, `oceanMount(box, {probe:false, tier:5, assets:false})`, poll `info().building` and read `info().buildMs` (D436 (1)).
- **Cause:** the Direct3D compiler inlines every function. `map()` (the whole world) is reached from about 36 places: 2 marches; 2 × 6 in `normalAt`; and in each of the 2 `shade` calls, 4 in the unrolled `ambOcc`, 1 moon shadow and 6 lamp shadows in the unrolled `lampsOn`.
- **Candidates (not applied: the engine is to be replaced, D437):** loops that the compiler cannot unroll (a start index from a uniform); a tetrahedral `normalAt` in a loop (1 copy instead of 6); a reflection's `shade` with no shadow and occlusion code; at best about 7 copies (an estimate, not measured). **The structural answer** is rasterised geometry with many small shaders, built with `compileAsync` (D437, target under 3 s to the first frame on the same card).
- **Correctness invariants (D435):** the mount asks neither `LINK_STATUS` nor `COMPILE_STATUS`; the canvas stays hidden until its first frame; without the parallel extension the build is read only after the page's `load`; DesMou's session claim never waits for the card.
- **Measured result of D435:** the page opens at once on the owner's computer (22:22 screenshot); the scene appeared later in the hero (22:30 screenshot).

## The scene engine's libraries — OPT-066 (10/12/2026, D440; P0 of `docs/DESMOU_SCENE_ENGINE_PLAN.md`)
- **Module and symbols:** `desmou/scene_engine.py` (`derive`, `SceneEngine.install`, `SceneEngine.file`), `desmou/api/scene_engine_http.py`; checks `tools/scene_engine_e2e.py`, `tools/scene_engine_check.js`.
- **Sizes (measured from the checked tarballs with `python -m tools.pin_scene_engine`, gzip -9):** group `core` (three.js + postprocessing, what the Navigator's globe needs) **11 files, 2,975,800 B, 627,112 B gzip**: `three.core.js` 1,474,799 (290,581), `three.module.js` 658,900 (129,584), postprocessing `index.js` 636,918 (158,738), the addons 203,244; group `physics` (Rapier, the scene only) **47 files, 3,853,721 B, 1,295,042 B gzip**, of which the `.wasm` 3,105,893 (1,174,800). Downloads: 5,470,734 B (core) and 1,470,336 B (physics). three.js 0.187 ships no minified build: the kept files are as published; a minified subset (about 540 KB, plan §4) would need a build tool and is a candidate, not done.
- **Measured here** (Linux x86_64, Chromium of Playwright 1.63 headless; WebGL on ANGLE over Mesa's llvmpipe, software; **relative only, no claim about a card**): `tools.scene_engine_e2e` test scene (a 300 m ground, 1,500 instanced boxes and 200 emissive spheres, PBR, a 2048 shadow map, fog; postprocessing: bloom, AgX tone mapping, SMAA, vignette on a half-float target): the four module imports 98–118 ms; `compileAsync` 23–51 ms (no `KHR_parallel_shader_compile` here); first frame 128–138 ms; then 23 draw calls, 80,821 triangles and 11 programs per frame; frame times with `gl.finish()` p50 0.7–1.4 ms, p95 1.5–7 ms (two runs; Chromium's `finish` across its GPU process is not a GPU timer, so these are not frame costs; the harness of P0.6 reads `EXT_disjoint_timer_query_webgl2` where present). Node 22.23.5: Rapier's `.wasm` instantiated through the shim in 11–15 ms; a car of four ray-cast wheels at 120 Hz for 3 s, twice: 9.881 m forward, the same positions bit for bit.
- **Correctness invariants:** nothing fetched before the person's action; every tarball checked by size and npm integrity, every derived file by its pinned SHA-256 before a group is put in place, every read re-checked; only `/scene-lib/` serves them, no session, the same Host/Origin checks; the page's policy unchanged (the e2e records `securitypolicyviolation` events: none); Rapier is not loaded in a page until its worker's policy is decided (D440).
- **Not measured yet:** the owner's card (the build of the same test scene in the pane, D436 (1)), the globe's scene, Firefox and WebKit (the CI's engines run the e2e in Chromium only, as `ocean_e2e`).
- **Status:** MEASURED here; no optimization claimed.
- **Update 11/12/2026 (D441), the same machine, relative only:** through the render-backend interface (`web/scene/rb/three.js`), a scene of a 60 m ground, nine instanced spheres, three emissive ones, a shadow-casting sun and the passes bloom, tone mapping, vignette and SMAA: `compile()` (with SMAA's tables decoded) 35 ms, 21 draw calls and 13 programs per frame. Rapier in its worker in Chromium: the module instantiated in 11–20 ms; the drive 9.881 m, as in Node. No frame cost is claimed.

## The scene engine's harness and the globe — OPT-067 (11/12/2026, D444, D445; P0.6 of `docs/DESMOU_SCENE_ENGINE_PLAN.md`)
- **Module and symbols:** `web/scene/harness.js` (`harnessScene`, `harnessTier`, `harnessGlobe`, `harnessRun`, `HARNESS_TIERS`), `web/scene/core.js` (`coreMount`), `web/scene/globe.js` (`globeMount`); the dialog in `web/globe.js` (`globeHarnessOpen`); checks `tools/scene_harness_e2e.py`, `tools/globe_e2e.py`, `tests/test_scene_globe_js.js`.
- **Benchmark (reproducible):** Settings ▸ Ανοιχτές προβολές ▸ «⏱ Μέτρηση της κάρτας γραφικών», or `python -m tools.scene_harness_e2e [--tarballs DIR]` (24 frames per tier; the page's default is 120). The test scene is procedural and the same on every computer (a fixed seed); its numbers per tier follow plan §3 (palms, shadow map, lamps with shadows, bloom levels, AA, render scale) on a 1920×1080 drawing buffer. High runs first, cold. A frame is timed to a 1×1 `readPixels` after `frame()` (wall-clock, waits for the card).
- **Measured here, 11/12/2026** (Linux x86_64, Chromium of Playwright 1.63 headless, ANGLE over Mesa's llvmpipe 20.1.2, **software: relative only, no claim about a card**), 24 frames per tier:

  | Tier | First frame (ms) | Build (ms) | Frame p50 / p95 (ms) | Draws | Triangles | Programs |
  |---|---|---|---|---|---|---|
  | Low | 356 | 108 | 145.2 / 176.6 | 32 | 125,774 | 11 |
  | Medium | 646 | 93 | 398.5 / 468.0 | 56 | 312,822 | 13 |
  | High (first, cold) | 1,246 | 190 | 659.7 / 735.5 | 78 | 792,508 | 13 |
  | Ultra | 1,791 | 135 | 1,197.1 / 1,431.3 | 118 | 2,223,876 | 13 |
  | Globe (40 anchors, 120 views) | 138 | 75 | 31.5 / 43.8 | 10 | 103,713 | — |

  An earlier run of 120 frames per tier on the same machine: High 2,675 ms to the first frame (build 317), Ultra 3,387 (build 104), the globe 108. The build stays a few hundred ms because the programs are few (11–13, the kinds × the defines, the lesson of OPT-065); most of the time to the first frame on a software renderer is the first frame itself (shadow maps of the sun and the lamps, SMAA). Triangles include the shadow passes (each spot light with a shadow draws the scene again).
- **Correctness invariants:** only the contract is called by the scene and the globe (the scan of `tests/test_scene_rb_js.js`); the harness's copy is the shown result (`scene_harness_e2e` reads the clipboard back); nothing is sent; no policy violation.
- **Not measured yet:** **the owner's RTX 5060** (P0's gate: High's first frame under 3 s, its p95 within 16.7 ms), which only his run gives; Firefox and WebKit (Chromium only, as the other engine checks).
- **Status:** MEASURED here on software; the card's run pending (his).
- **Update 11/12/2026 (D449), the same machine, relative only:** the harness's sun is cascaded per tier (1/2/3/4 over 60/100/150/250 m) and `compile()` now draws one frame itself (so "build" includes it): Low ready 974 ms (build 239), Medium 2,008 (378), High 3,746 (695), Ultra 4,964 (923); p50 202 / 473 / 833 / 1,359 ms; 32 / 66 / 98 / 148 draws; 9–11 programs; the globe 101 ms. More draws and triangles than before at High and Ultra: each cascade draws the shadow casters again.

## The Ocean Drive scene on the engine, P1 — OPT-068 (11/12/2026, D446)
- **Module and symbols:** `web/scene/scene.js` (`sceneMount`), `web/scene/parts/ocean-parts.js` (`assetsPart`, `qualityPart`, `lodPart`, `groundPart`), `web/scene/parts/layout.js`; the backend's instanced models (`web/scene/rb/three.js` `instances`); checks `tools/scene_p1_e2e.py`, `tests/test_scene_p1_js.js`.
- **Measured here, 11/12/2026** (Chromium of Playwright 1.63 headless, ANGLE over Mesa's llvmpipe, **software: relative only**), in the startup picture at 1280×720: Low (0.6, 768×432): build 888–1,057 ms (the 19 files read and checked, ten models parsed, the programs built), first frame 240–260 ms, ready 1.1–1.3 s; 31 palms and 25 parked cars drawn (the far ones hidden at the Low LOD bias 0.5); High asked at run time: 1280×720, 63 palms and 52 cars, no new build; Ultra chosen: ready 899 ms (the browser's caches warm), 89 palms and 74 cars.
- **Correctness invariants:** nothing of the engine is loaded unless the scene and the new engine are chosen and both the core and the scene's files are installed (the e2e watches the requests); every file checked by size and SHA-256 before use; the same seed gives the same places; a tier change makes no backend resource.
- **Not measured yet:** the owner's card (the harness of OPT-067 first, then this scene); the textures' upload time on a card; Firefox and WebKit.
- **Status:** MEASURED here on software.

## The Ocean Drive scene's sky, light, ground and water, P2 — OPT-069 (11/12/2026, D449)
- **Module and symbols:** `web/scene/parts/sky-parts.js` (`skyPart`, `lightingPart`, `lampsPart`, `waterPart`), `web/scene/parts/timecycle.js`, `web/scene/rb/three.js` (`compile`, `draw`, `refreshSky`, `reflect`, `applySun`), `web/scene/rb/three-glsl.js`, `web/scene/rb/hdr.js`; checks `tools/scene_p2_e2e.py`, `tests/test_scene_p2_js.js`.
- **Programs before the first frame (a change, measured):** P1's first frame built 5 programs (3 shadow-depth variants, 2 image passes) after `compileAsync`, which knows neither, and `compileAsync` built the scene's programs for the screen while the frames draw into the composer's buffer (another variant). Now `compile()` builds them for the composer's buffer and draws one frame itself: on SwiftShader at Low, before 12 built in `compile()` and 17 after the first frame; after 17 and 17; the first frame fell from 1,872–2,773 ms to 33–51 ms (the time moved into the build, not saved: the card's driver builds the same programs). On a card the benefit is that the page's first frame no longer stalls on a build (the lesson of OPT-065).
- **Measured here** (Chromium of Playwright 1.63 headless, ANGLE over Mesa's llvmpipe, **software: relative only**), `python -m tools.scene_p2_e2e` at 640×360:

  | Tier | Build (ms) | First frame (ms) | Programs | Frame (ms, the page's own loop) |
  |---|---|---|---|---|
  | Low (1 cascade 1024, 2 lamps, no planar, 1k) | 3,457 | 37 | 17 | 325 |
  | Medium (2 × 2048, 2 lamps with shadows, 1k) | 6,684 | 36 | 19 | 884 |
  | High (3 × 2048, 4 shadowed lamps, planar ½, 2k) | 6,642 | 42 | 19 | 1,444 |
  | Ultra (4 × 4096, 8 shadowed lamps, planar full, 4k) | 23,726 | 45 | 19 | 2,470 |

  The build includes reading, checking and decoding the files: the three HDRIs (each 2048 × 1024 RGBE read and turned into half floats: 60–95 ms in Node on this machine, `web/scene/rb/hdr.js`), the textures at the tier's size (Ultra's six 4k JPEGs dominate its build here), the lamp's three GLBs, the PMREM of the sky. The key times at Low (the sky's mean luminance, 0–255): dawn 116, day 170, dusk 147, night 4, 16:15 (between day and dusk) 182.
- **Correctness invariants:** only the contract is called by the parts (the scan of `tests/test_scene_rb_js.js`); the same hour gives the same light; a run-time tier step builds no program and makes no light (the cascades stay; their reach follows the tier); the sky's light is prefiltered once per step of the hour, not per frame (0.25/0.1/0.05/0.05 h by tier); every file checked by size and SHA-256 before use; the page's policy unchanged (the e2e records no violation).
- **Candidates (not done, not measured):** decode the HDRIs in a worker (about 0.25 s of the main thread at a start); KTX2/Basis textures instead of JPEG (Ultra's 4k decode and upload); a split environment (the day's HDRI for diffuse light only).
- **Not measured yet:** the owner's card (the harness of OPT-067 first, then this scene: P2's gate asks the frame ms per tier within budget on his card); Firefox and WebKit.
- **Status:** MEASURED here on software.


## The Ocean Drive scene's final image and city, P3 and P4 — OPT-070 (11/12/2026, D451)
- **Module and symbols:** `web/scene/rb/three-post.js` (`postChain`: the TAA, exposure, grade and lens of ours, the library's bloom, tone mapping, SMAA, FXAA), `web/scene/rb/three.js` (`drawn`, `lut`, `compile`, `draw`), `web/scene/core.js` (the parts' update before `compile()`, each part's update time), `web/scene/parts/ocean-parts.js` (`lodPart`, `assetsPart`), `web/scene/parts/post-parts.js`, `web/scene/parts/city-parts.js`; checks `tools/scene_p3_e2e.py`, `tools/scene_p2_e2e.py`, `tests/test_scene_p3_js.js`.
- **Bottleneck found and removed: instances at scale 0 were drawn.** Every set of a level of detail was made at its capacity (one slot per object of the road) and the levels not shown held their objects at scale 0; the GPU still ran every vertex of every slot, in the view, in every cascade, in each shadowed spot light and in the planar reflection. The worst: the street lamp's 30,610-triangle LOD0, once per lamp of the road (62). Now `drawn(instances, n)` (contract v3) draws only the first n, and each level packs the instances it shows first. **Measured, the same view** (High, 640×360, the drive fixed at 40 s, 13:00, ANGLE over llvmpipe), with `drawn` made a no-op and as built: **26,552,402 → 3,014,967 triangles a frame (−89 %), 479 → 399 draws.** The same packing for the traffic and the windows.
- **A second waste removed:** each model's picture was decoded and uploaded once per model that names it (the car kit's 64 × 64 colour map six times, the palms' 1k picture four times): now once per picture (the record backend's count of textures in `tests/test_scene_p3_js.js`).
- **A stall removed:** at Ultra one shadow program of an instanced set (instancing without alpha test) was built by the page's first frame (31 built in `compile()`, 32 after the first frame): `compile()`'s own frame drew the sets where the parts' `init` left them. The core now runs every part's update once before `compile()`: 32 and 32, none late (P2's gate checks every tier, P3's gate that no switch or tier step builds one).
- **Measured here** (Chromium of Playwright 1.63 headless, ANGLE over Mesa's llvmpipe, **software: relative only**), 640×360, `python -m tools.scene_p2_e2e` (now at a fixed moment of the drive) with P3's passes and P4's city on:

  | Tier | Build (ms) | First frame (ms) | Programs | Frame (ms, the page's loop) | OPT-069 (P2, before) |
  |---|---|---|---|---|---|
  | Low (FXAA) | 3,659 | 5 | 31 | 113 | 325 |
  | Medium (SMAA) | 4,523 | 12 | 31 | 411 | 884 |
  | High (TAA) | 6,996 | 20 | 31 | 645 | 1,444 |
  | Ultra (TAA + SMAA) | 11,921 | 16 | 32 | 1,462 | 2,470 |

  The views differ (OPT-069 measured a moving drive, without the city), so the columns compare loads, not one change; the per-frame cost fell although P3 adds six full-screen passes and P4 about 16,000 triangles of hotels, 1,339 windows and 13 cars. `tools/scene_p3_e2e.py` at High: build 7,821 ms, 31 programs, a frame of 620 ms, 402 draws, 2,908,975 triangles. The anti-aliasing on this view, as the high-frequency energy of the picture (the standard deviation of a Laplacian, the lens off): TAA 33.5 → 22.1, SMAA 23.5 → 19.7, FXAA 19.0 → 14.6.
- **Correctness invariants:** the parts call only the contract; every program built before the first frame, none by a layer's switch or a tier step (each pass made once, the tier's anti-aliasing on and the others off, an off pass skipped or an opacity); the TAA's history reset on a cut (a tier, a resize, the pass switched on); the exposure measured on the card, never read back; the same hour gives the same grade (the tables' bytes the same every time).
- **Candidates (not done, not measured):** motion vectors for the cars (the TAA now reprojects by the camera only); the bloom's mip chain at a lower resolution on Low; GPU-driven LOD selection; ambient occlusion (plan §3) with its cost per tier; the owner's card for all of it.
- **Not measured yet:** the owner's card (the harness of OPT-067, then this scene); Firefox and WebKit.
- **Status:** MEASURED here on software.

### Ocean Drive home and interactive drive · D452

The default home uses native video decoding and a static image. It loads the film only with motion enabled, pauses it out of view, and pauses it while the 3D drive is open. The 3D drive draws on demand when idle, limits pixel ratio to 1.5 and groups static box geometry into instances by material and shadow state. The reference browser check uses SwiftShader and establishes functionality. It supplies no hardware FPS estimate.

### 7th Street façade and fleet cost · D453

Each photo relief uses one geometry with two material groups. The procedural sedan and crossover share template geometries across cars, and the wheel and lamp pairs use instancing. Construction on the pinned Three.js r187 gives 1,878 triangles per procedural car including its instanced details. Each render includes the current traffic positions. A stopped camera caps ambient redraws, and reduced motion or a hidden view suspends ambient rendering. The wet-road mirror refreshes more slowly while the camera is stationary. Measure the same day and night camera views on a physical GPU before claiming a frame-rate result.

### 7th Street vehicle physics · D454

Rapier runs only while the driver chooses Vehicle physics. Its existing pinned group is installed by that action. The renderer keeps at most one worker request in flight. The worker steps at 120 Hz, with at most 100 ms of elapsed time carried between requests. Reset discards replies from earlier generations. The existing traffic limits use the physical chassis dimensions while the mode is active.

The local checks use the pinned Rapier 0.21.0 package. The model stopped from 50 km/h in 10.56 m on its flat test surface, pitched down by 1.52°, stayed within 0.20 m of the lane centre in the lane-following test and produced identical samples at 30 and 120 input updates per second. These are simulation results. Physical GPU frame times are unmeasured.

## OPT-071 · Markdown submission preview (12/12/2026, D455)

`desmou/workflow/package.py` bounds email matching by address component length and starts at a local-part boundary. The former pattern searched the same long run of ordinary text from each character. The preview still flags email addresses before the solver consents, and the package fingerprint covers every exact file.

On local Windows with Python 3.13.9, the minimum of three `timeit.repeat` runs of `EMAIL.search('x' * n)` was 84.574 → 0.095 ms at 8,192 bytes and 332.753 → 0.177 ms at 16,384 bytes. The base pattern was taken from `7b0a94402840712090fb7dcdd66b989d4c597a06`. Reproduce in each revision by importing `EMAIL` from `desmou.workflow.package` and using `number=1, repeat=3`. This measures the email scan on synthetic ASCII text. The workflow tests cover the warning and the 1 MiB Markdown limit.

## OPT-072 · 7th Street and Navigator · D458–D460

The GLB wheel buffers are split once per scene and shared by clones. The street reflection uses one 64-pixel cube probe per preset. Road reflections use a 512 × 256 target. Only Cockpit draws the 256 × 68 rear view, at most once per 120 ms. The two driven headlights are shared across camera choices. The traffic contribution uses a fixed array in the road shader. The background keeps its existing 30 Hz cap and hidden-view pause.

Reproduce with `python -m tools.ocean_drive_e2e --screenshots OUTPUT` and `node tools/scene_engine_check.js ENGINE_PATH`. Require the actual wheel contact error under 8 mm across the tested poses, no foreign page requests and the first frame before the progress bar completes. Physical GPU frame time, peak memory and the cost of the new passes remain unmeasured.

Navigator's explicit channel search uses a single bounded local query (100 characters, 12 displayed matches) and fetches older pages only on a jump. Check `python -m tools.chat_search_e2e` and `python -m tools.chat_e2e` for the older message, blocked pseudonyms and private questions with zero chat writes.

## OPT-073 · Moving hands and body panels · D461

`web/ocean-drive/coachwork.js` combines fixed parts by material within each moving group. Wheel clones share geometry. The pose update reuses vectors and the dial textures are painted once. A single rear pass at 448 × 72 replaces the 256 × 68 pass at the same 120 ms minimum interval. Only Cockpit requests it. No arm update runs while the driver's body is hidden.

Local Chromium with SwiftShader, 1152 × 640, one roadster and ground plane, no shadow pass. Read `renderer.info.render` immediately after drawing the car at the origin with a 32° camera at (4.4, 1.98, −4.7) looking at (0, .71, 0). The exterior draw count fell from 158 to 76. Triangles increased from 20,350 to 97,854. For a sedan under the same conditions the counts went from 22 to 20 draws and 2,894 to 21,212 triangles. This is a geometry trade-off. Whole-street performance and peak memory on physical hardware remain open.

Recheck with `python -m tools.ocean_drive_e2e --screenshots OUTPUT`. Measure 35 steering poses in car space with suspension active, fixed segment lengths, wrist attachment and reset. Keep all tyre contacts within 8 mm. Before adding more detail, compare frame times with and without a lower-detail distant traffic mesh on a physical GPU.

## OPT-074 · Full human and scene assembly · D463–D464

The baseline is 0.43.0 `c6bf810116604bd37c902b9326b929a95f58ab85`. The candidate uses the same cameras, light setup, viewport and software renderer in `tools/human_model_e2e.py`. Raw observations: [0.43](evidence/opt074_model_043.json), [0.44](evidence/opt074_model_044.json). Models are at near detail. The comparison is not a physical-GPU qualification.

| Model | Vertices 0.43 / 0.44 | Triangles 0.43 / 0.44 | Potential draws 0.43 / 0.44 | Unique geometry buffers, MiB 0.43 / 0.44 |
|---|---:|---:|---:|---:|
| Human (old upper body / new standing whole body) | 19,645 / 55,963 | 30,532 / 99,704 | 27 / 31 | 0.36 / 2.84 |
| Roadster with cockpit and driver | 65,071 / 110,465 | 97,850 / 182,566 | 74 / 78 | 1.47 / 4.18 |
| Coupe | 79,985 / 79,985 | 83,182 / 83,182 | 17 / 17 | 2.31 / 2.31 |
| Sedan | 14,611 / 16,915 | 21,210 / 25,386 | 19 / 19 | 0.39 / 0.47 |
| Crossover | 14,811 / 17,115 | 21,330 / 25,506 | 19 / 19 | 0.39 / 0.48 |

Potential draws count visible material groups before frustum culling or shadow/mirror passes. Vertex/triangle counts include submitted copies; geometry bytes deduplicate shared buffers. Imported meshes and authored primitives have different part granularities. The new human records 131 authored parts, 31 meshes and 19 bones; the roadster records 534 parts/78 meshes. The old code did not record authored-part counts, so the baseline value is null. The complete standing human bounding box is about 0.498 × 1.625 × 0.347 m. The head's two original 2048-square textures add an estimated 42.67 MiB as RGBA with mipmaps; this is a storage estimate, not measured VRAM.

The roadster remains at full detail. Traffic uses its distant shell at 65 m horizontal distance, facades use their photo planes at 75 m along the route, and palms select near/far instances at 70 m along the route. Static selections update after 2 m of progress. Benches compile 18 authored parts into two material buffers shared across five placements. Nearby palms and photographic facades retain their authored appearance.

The whole street at the controlled road camera has 535 / 563 resident meshes, 527,904 / 443,106 visible vertices and 525,384 / 437,345 visible triangles. Unique geometry storage rises 5.31 → 8.31 MiB. Estimated resident RGBA/mipmap texture storage rises 56.85 → 99.51 MiB. Moving to north 130 m selects 357,408 visible triangles and 397 potential material draws. These are geometry selections, not rendered pixel counts.


### Bounded software timing observations

Chromium 158, ANGLE/SwiftShader; studio 1000 × 1000, whole street 960 × 540, pixel ratio 1, same cameras and 1024-square shadow map. Five warm-up frames followed by ten timed render calls with `gl.finish()`. The table gives CPU-observed synchronous render-call cost on the shared host; it is not end-to-end frame latency, FPS or hardware GPU time. P95 is the largest of only ten samples. Large outliers, garbage collection and shared-host scheduling prevent a general speedup claim.

| Render | Actual draws 0.43 / 0.44 | Median ms 0.43 / 0.44 | Sample p95 ms 0.43 / 0.44 |
|---|---:|---:|---:|
| Human | 28 / 63 | 0.7 / 1.1 | 2.6 / 2.5 |
| Coupe | 32 / 32 | 0.8 / 0.8 | 0.8 / 0.9 |
| Sedan | 33 / 33 | 0.7 / 0.6 | 2.7 / 1.0 |
| Crossover | 34 / 34 | 0.8 / 0.8 | 1.4 / 1.2 |
| Roadster + floor + shadow | 96 / 131 | 3.9 / 1.2 | 30.6 / 1.6 |
| Whole street + shadows | 593 / 522 | 5.2 / 3.5 | 7.6 / 27.5 |

The controlled whole-street render submits 817,154 / 761,835 triangles and 593 / 522 calls, about 12% fewer calls. Available JavaScript heap at that observation is 34.78 / 53.41 MiB. Heap is a process observation affected by collection; renderer geometry/texture counts include previously rendered objects and are not per-model memory attribution. Neither peak process memory nor physical VRAM was measured. The added anatomical detail has a real memory cost.

Reproduce against the frozen baseline with `PYTHONPATH=. python /path/to/candidate/tools/human_model_e2e.py --legacy --scene --screenshots OUTPUT` from its worktree; run `python -m tools.human_model_e2e --scene --screenshots OUTPUT` in the candidate. `--core` can copy a previously installed engine cache; the normal installer still validates its pinned bytes. `--browser` selects an available Chromium. Production rendering and simulation are exercised separately by `tools.ocean_drive_e2e`.

The study view requests no external page resource. Notes remain local, each API mutation uses an optimistic revision check, and figure URLs/PDF work/install polling are cleaned up on close. A read-only local history is capped at 24 displayed source revisions. No performance claim is made for a large real-user history or the live GitHub workflow.

## OPT-075 · 0.45 active street

[0.45 review and measurements](DESMOU_STREET_045.md) and [raw frame samples](evidence/opt075_street.json). 723 intervals over four tiers on an RTX 5060 Laptop GPU. High median 14.8 ms, p95 22.1 ms, p99 33.8 ms. Added skinning, moving suspension, higher-detail fleet and wave shading cost real work. LOD and pixel caps reduce draw volume and shading load. Startup still requests 15,931,950 decoded resource bytes on every tier. First-frame JS heap, model byte estimates and triangle counters have different scopes. This run cannot be compared directly to OPT-074 software rendering.

## OPT-076 · Coastal drive

[Intervals by tier](evidence/opt076_ibiza.json) and [method, results and residual costs](DESMOU_IBIZA_046.md). High p50/p95/p99 measured 13.4/14.6/15.8 ms during the opening drive on one RTX 5060 Laptop. Its first frame took 5.97 s. The three-second startup target remains open. Single launches and different routes preclude a controlled speedup comparison.


## OPT-077 · Pearl surfaces, seated village actors and local notebook

See [0.49](DESMOU_PEARL_DETAIL_049.md). Fixed furniture and façade parts are batched by material. Cloth and finish detail fades below pixel size. Café actors update at 24/12 Hz, are hidden beyond 55 m and use the existing scene scheduler. Reflection probes replace one target per lighting preset at 40 m route cells, disposing the old GPU target after materials switch; Ultra uses 128 pixels and other tiers 64. Pose culling reduces distant draw work, while all authored actors still have an initialization and memory cost. Physical-GPU startup, cell-transition frame times and memory remain open. No FPS or speedup claim is made from the shared host's SwiftShader observations.

The study notebook uses the existing SQLite current-record/revision store, with a 64-record keyset page, at most 25 results and three 240-character snippets. Queries are bounded to 160 characters. Empty pages retain the next cursor. There is no startup rebuild, dependency, persistent search index or network fetch. This bounds response work and resident result size, not the total number of database rows SQLite might examine. Larger real histories and representative-student time-to-result remain to be measured.

## OPT-078 · S007 · Document search and private study history (14/12/2026)

- In `web/docs.js`, `docsFindChange` invalidates old results and `docsFindRun` issues both private requests together. A slow source delays the first combined paint because the code uses `Promise.allSettled`. The two failure states are independent. Server functions are `desmou/search/index.py` `LocalIndex.search` and `desmou/workflow/study.py` `search`. Measured on `ae1cdf1c27589ef77219b21380dd4020b04e1209`.
- From the root of that checkout, run `python -X utf8 path/to/study_history_0511.py` from the 0.51.1 verification archive. Windows, Python 3.12.14, 64 synthetic documents and 512 study revisions across 128 problems. Five warmups and 50 alternating samples for each case. The first page had 16 documents and 16 study matches. Scanning eight pages found all 128 matching revisions, including the first one. Retrieving the oldest unique hit across eight pages took 142.2/239.8 ms p50/p95.
- Same data and backend work. Serial document and note reads took 124.8/247.3 ms p50/p95, concurrent reads on two threads took 98.7/137.8 ms. Documents alone took 101.3/186.4 ms and one notes page alone took 17.8/54.8 ms. These are local backend measurements. The earlier product did not offer the combined query. Browser, network, typing debounce (250 ms), human pagination and rendering time are excluded. Test with a student before drawing conclusions about usability.
- Keep source-revision identity, rejection of stale writes and late search results, private-only scopes, no attempt text in any result or copy, 20 documents, at most 25 note matches per page, and forward progress through empty pages. The script uses temporary synthetic records and fails on a returned attempt marker. Review the first paint after an artificial delay of one store if a real user experiences latency. Status measured locally, full UI timing open.

## OPT-079 · S007 · First private result in the browser

Run `python -m tools.study_paint` with local Chrome, Node and Playwright. A temporary synthetic collection holds 64 documents and 512 revisions across 128 problems. The test uses five warmups, then 30 Enter searches. It excludes the 250 ms typing debounce. All values below are local p50/p95 milliseconds in Chrome 159.0.8154.58.

| Build | First DOM hit | Two animation callbacks after hit | Both groups |
| --- | --- | --- | --- |
| 0.51.1 | 53.6 / 57.2 | 62.7 / 63.4 | 53.6 / 57.2 |
| Brisa | 15.9 / 18.0 | 30.5 / 36.9 | 53.9 / 60.3 |

Two callbacks estimate an opportunity for display. A separate delayed-document check confirmed that keyboard focus stayed on the note with under 2 px movement. Under load another run measured 36.1 / 76.8 ms to first hit and 147.9 / 249.9 to both. The gain concerns initial availability. Both groups still depend on the slower store and system load. No telemetry or persistent index was added. Real student timing remains open.

## OPT-081 · S007 · Search during TeX detection

A second window could hit HTTP 429 for Documents while a cold compiler probe occupied its slot. Reproduce the contention with `tests.test_documents.HTTP.test_listing_while_probing_tex`. The probe now has a separate bounded slot. The result list can render and preserve focus without waiting for optional tools.

Run `python -m tools.study_paint` with local Chrome 159, Node and Playwright. Under the OPT-079 fixture, 5 warmups and 30 samples, p50/p95 in ms were 15.6/17.4 for first DOM hit, 32.3/37.6 for two callbacks and 52.7/58.8 for both groups. Focus remained on the note when the other group arrived. This is a local observation with run-to-run variance. Use `python -m tools.study_windows` for conflicting drafts, stale copy rejection and private content checks. Repeat with a larger corpus and an independent operator.

## OPT-082 · Local PDF identity check for a large scan

CommunityFiles.listed_pdf previously read an entire matching file, then copied it with the Git header to check the blob. CommunityFiles._matches now updates SHA-256 and Git SHA-1 in the same 128 KiB loop, checks the PDF header, requires every expected byte and rejects a trailing byte. The renderer still validates the full cached content. No size, access or identity check was relaxed.

Local Windows x64, Python 3.12.14. One public cache entry, tools.pdf_scan_fixture.long_scan(), 768 pages and 10,096,245 bytes. For each implementation use a fresh temporary directory, keep the same generated document once and call listed_pdf with its Git blob, exact size and 10 MiB limit. After 5 warmups, time 30 verified hits with perf_counter, sort and take the median and 29th sample. Measure one more lookup under tracemalloc for the Python peak. Run the synthetic integrity check with python -m unittest tests.test_study.Study.test_large_scan_cache_and_limit.

| Implementation | Median ms | p95 ms | Peak traced bytes |
| --- | ---: | ---: | ---: |
| 0.54.0 | 17.76 | 20.01 | 20,193,637 |
| 0.55.0 | 14.09 | 17.32 | 272,354 |

The measurements cover just the local lookup. They exclude the download, rendering, browser and operating system buffers. Recheck timing on a physical low-memory device.

## OPT-083 · Reading the draft list without retaining note bodies

Run `python -m tools.study_drafts_bench` on a source checkout. Windows x64, Python 3.12.14, 32 synthetic studies, each with a 12,000-character answer and 32 notes of 4,000 characters. The first page contains 16 current records. Compare full records mapped to metadata with the equivalent projection in Library.page. Both sort only sequence numbers before loading the selected rows. Five warmups, 30 reads, median and 29th sample in milliseconds. One extra read per method under tracemalloc.

| Read | Median ms | p95 ms | Peak traced bytes |
| --- | ---: | ---: | ---: |
| Full page then metadata | 12.21 | 20.42 | 2,655,086 |
| Project one row at a time | 12.78 | 14.78 | 441,072 |

Metadata, ordering and cursor matched. The projection reduced peak Python allocations, with a slightly higher median in this run. SQLite buffers, OS file caches and browser memory are outside the measurement. One 4,648,960-byte backup and verified restore took 977.8 and 2,224.5 ms respectively. All restored study heads matched. See [recovery checks](DESMOU_RECOVERY_056.md).

## OPT-084 · Study revision history

Run python -m tools.study_drafts_bench. Windows x64, Python 3.12.14, the same synthetic load and sampling method as OPT-083. All 32 studies share one path and differ in source SHA. Both methods return identical summaries for the first 24 revisions and an overflow flag.

| History method | Median ms | p95 ms | Peak traced bytes |
| --- | ---: | ---: | ---: |
| Full list and stable sort | 32.72 | 47.50 | 4,899,738 |
| Stream and keep 25 summaries | 27.41 | 41.09 | 441,000 |

Peak Python allocations fell by 91%. Timing varied. An earlier run with a mode=ro connection measured 35.57/78.55 ms for the full list and 37.39/90.06 ms for streaming. The final implementation uses query_only on a normal connection. This preserves WAL cleanup after the last reader closes, checked by tests.test_search.Index.test_bounds_validation_and_memory_only. No consistent speedup is claimed. Both implementations still decode every current study. The memory figures exclude SQLite, browser and OS buffers. Search also projects a page into bounded snippets as it reads. Its timing was not measured here. [Reproduction and limitations](DESMOU_ACCESS_057.md).

## OPT-085 · Video responses

desmou.api.server.Handler.ocean_media and reply_headers now send at most 256 KiB per write from the selected range. The earlier handler allocated the whole response. python -m tools.flight_memory on Windows x64 with Python 3.12.14 requested bytes=0- of the same 9,087,113-byte bundled MP4. The client read 64 KiB blocks and checked HTTP 206, Content-Range and SHA-256. After one warm-up, peak traced Python allocations including the client were 9,184,894 / 9,183,195 / 9,248,760 bytes on 0.57 and 694,004 / 693,892 / 694,332 bytes on 0.58. The median fell by about 92%. This is a local allocation measurement. It excludes OS and browser memory. No speed claim. Full, partial, suffix and invalid ranges are covered by tests/test_flight_hd.py.

## OPT-086 · First page of study history

Run `python -m tools.study_drafts_bench` with the OPT-083 data. Compare the former study/read response and the new study/history projection in desmou.workflow.study.history. Both include the same 24 study IDs in the same order. Measurements include local reading and compact JSON serialization in Python 3.12.14 on Windows x64, five warmups, 30 timed reads and one additional traced read.

| Response | JSON bytes | Median ms | p95 ms | Peak traced bytes |
| --- | ---: | ---: | ---: | ---: |
| Full current study with history | 144,997 | 11.23 | 12.16 | 590,397 |
| Metadata with continuation | 5,436 | 11.41 | 13.84 | 593,929 |

The serialized body shrank by 96.3% on this fixture. Timing and allocation figures do not establish an improvement. The server still decodes every current study per page. Python tracing excludes SQLite, HTTP, browser and OS buffers. Future review should measure real large collections before considering an index. Preserve exact scope, stable ties, deletion handling and separate disclosure in any alternative.

## OPT-087 · Conflict reads without history

Run `python -m tools.study_drafts_bench`. Windows x64, Python 3.12.14, 32 synthetic versions as in OPT-086, five warmups, 30 reads including compact JSON encoding, one additional traced read. `WorkflowAPI.study_read` selects the same current text as the full response, without scanning other studies.

| Response | JSON bytes | Median ms | p95 ms | Peak traced bytes |
| --- | ---: | ---: | ---: | ---: |
| Full read and history | 144,997 | 30.91 | 43.85 | 590,397 |
| One note, 4,000 characters | 4,061 | 5.97 | 7.57 | 287,551 |
| One attempt, 12,000 characters | 12,061 | 6.03 | 7.94 | 287,551 |

These are single local reads on a synthetic fixture. Applying the saved version requires a second field read. The database still decodes the entire selected head. Excludes HTTP, frontend, SQLite native allocations and OS buffers. Other tests ran concurrently and timings varied substantially. An earlier full read p95 reached 2,239 ms. No end-to-end speed claim.

## OPT-088 · Closed documents in a mixed 4×8 workspace

At 1c499d032685e75ef5060c9315109a1776eefbab the Ubuntu job [stopped after reporting return 400](https://github.com/ThanosZr/DesMou/actions/runs/49683366895/job/153047929852). Its 100-cycle 4×8 run had already grown by 396 documents and 154,636,940 JS heap bytes from sample 1. The [0.60 job](https://github.com/ThanosZr/DesMou/actions/runs/49674825166/job/153021637118) completed 500 cycles but grew by 1,996 documents, 775,348,872 JS heap bytes and 5,382,172 KiB browser PSS from sample 1. These log measurements predate the fix. No OOM or exact stuck call was established.

Local diagnostic on Windows, headless Chrome with Node Playwright, synthetic cache and precomputed images of the two test PDFs. The probe used the view setup and attachment/return predicates from tools/window_soak.py, visible detach buttons, distinct browser window IDs and the same three return methods. It collected DOM counters after GC and critical memory pressure. The original observation reached sample 25 before a later attachment timeout. A four-cycle heap inspection found 16 retained popup documents, eight after releasing annotation and discussion views, and zero after moving the PDF shortcut subscription as well. No heap snapshots are distributed.

| Mixed session | Cycle | Documents | DOM nodes | JS listeners |
| --- | ---: | ---: | ---: | ---: |
| Before | 1 | 9 | 5,885 | 1,053 |
| Before | 25 | 105 | 54,758 | 9,197 |
| With registry and shortcut cleanup | 1 | 5 | 2,589 | 431 |
| With registry and shortcut cleanup | 25 | 5 | 2,590 | 431 |
| With registry and shortcut cleanup | 400 | 5 | 2,605 | 431 |
| With registry and shortcut cleanup | 500 | 5 | 2,605 | 431 |

The 4×8 probe took 651.9 s. The separate 1×1 probe took 136.3 s. Both ended with zero page errors and zero foreign requests. Subsequent coverage after extending cleanup to the other course tabs and PDF drag/resize handlers used six cycles in each of the seven layouts. Different loads and renderer configurations preclude a speed comparison or a Linux PSS estimate.

For the authoritative run on Linux with the workflow dependencies, run `xvfb-run -a -s "-screen 0 1920x1200x24" python -m tools.window_soak --cycles 100 --cells all --probe --out soak-report.json` then the same command with `--cycles 500 --cells 1x1,4x8 --out soak-long-500.json` instead of the 100-cycle arguments. Compare the closed samples at cycles 1, 100, 400 and 500, the detached counts and the long trend. Retain the native renderer, OS window and worker checks. Local browser diagnostics never replace this run.

## OPT-089 · Projecting history metadata at the SQLite boundary

Measured with `python -m tools.study_drafts_bench` on Windows x64, Python 3.12.14 and SQLite 3.53.1. Same local fixture as OPT-087, 32 studies with 32 notes of 4,000 characters and one draft of 12,000 characters each. Five warmups, 30 reads including compact JSON encoding and a separate tracemalloc peak. The reference decodes the anchor and streams decoded records through the fallback. The new reader uses `Library.study_summaries` with the anchor ID and the same `study.history` page logic. Both pages compare equal including revisions and continuation.

| First page of 24 | JSON bytes | Median ms | p95 ms | Peak traced bytes |
| --- | ---: | ---: | ---: | ---: |
| Decoded anchor and rows | 5,436 | 29.31 | 43.76 | 597,571 |
| Projected anchor and rows | 5,436 | 18.86 | 23.67 | 21,526 |

Peak traced Python allocations fell by 96.4% on this fixture. This excludes native SQLite buffers, HTTP, renderer and OS allocations. Every current study is still scanned. Do not extrapolate these timings to other machines or to popup memory. Tests cover a concurrent writer, stable ties, deleted boundaries and the fallback.

The corrected 0.61 [Ubuntu soak](https://github.com/ThanosZr/DesMou/actions/runs/49721415959/job/153165647460) completed both 500-cycle layouts. In 4×8, cycle 1 to 500 changes were zero documents, zero listeners, 1,144,584 JS heap bytes and 297,502 KiB browser PSS. Investigate native memory separately. No changes to the soak budget or thresholds.

## OPT-090 · Draft metadata in the recent study reader

Run `python -m tools.study_drafts_bench` on Windows x64, Python 3.12.14 and SQLite 3.53.1. Same synthetic dataset as OPT-089, 32 studies each with 32 long notes and a 12,000-character answer. The first 16 entries and continuation compare equal. Five warmups, 30 reads and one additional traced read.

| Draft page | Median ms | p95 ms | Peak traced Python bytes |
| --- | ---: | ---: | ---: |
| 0.62 streamed projection | 7.31 | 10.07 | 441,776 |
| 0.63 SQLite metadata | 9.50 | 11.80 | 16,531 |

Peak Python allocations fell 96.3% on this fixture. Median time rose 2.19 ms. The projection trades CPU time for lower Python allocation and a shared reader. It excludes HTTP, SQLite native buffers, renderer and OS memory. Review sparse collections and CPU cost before indexing. Keep the JSON-free fallback and privacy checks.

## OPT-091 · Linux renderer growth and the chat redraw

At [0.62 Ubuntu](https://github.com/ThanosZr/DesMou/actions/runs/49727615287/job/153196800485), the 4×8 run completed 500 cycles. Closed renderer PSS at cycles 100, 200, 300, 400 and 500 was 187419, 229636, 280990, 321962 and 387475 KiB. The renderer slope was 49243.8 KiB per 100 cycles, about 84% of the browser slope of 58588.7 KiB. JS heap rose 85071.6 bytes per 100 cycles with a flat listener count and 12 browser processes throughout. PSS includes the JS heap. This does not isolate a native allocator.

Use the unchanged OPT-088 long command. At closed Linux samples from cycle 100, `tools.window_soak` additionally groups page renderer PSS from smaps into anonymous, shared mappings, code and other. The sampler excludes extensions, omits incomplete counts and records missing points. Slopes require three usable samples. Mapping categories do not identify an allocator. No raw names, paths, command lines or PIDs are emitted.

The [0.62 WebKit timeout](https://github.com/ThanosZr/DesMou/actions/runs/49727615287/job/153185815407) followed the hover in run_cards. A local Chrome test released the actual read response over the hovered author. The author was detached 5/5 before and 0/5 after the change. The card appeared in both cases. In a separate replay Chrome retargeted the pointer 5/5. Check full_redraw_probe in each engine and keep the original assertions. A replay cannot determine the sequence in the historical run.

## OPT-092 · Matched course and PDF window sessions

The [0.63 Linux 4×8 mixed run](https://github.com/ThanosZr/DesMou/actions/runs/49737457934/job/153217883664) completed 500 cycles in 498.3 s. From cycle 1 the browser gained 312,141 KiB PSS. At the five closed samples from 100 to 500 the slope was 58,168.7 KiB per 100 cycles, including 49,182.8 in renderers and 48,539.6 in their anonymous mappings. Two different window counts or a comparison across releases cannot separate the contribution of PDF views.

Run `xvfb-run -a -s "-screen 0 1920x1200x24" python -m tools.window_content` on Linux. A separate Browser job runs the same command without altering the existing mixed sessions. Open eight course views, then eight PDF views, four windows per session. Use fresh processes and profiles with the same installed Chrome, data, display, 500 cycles, three return paths, closed-state reference activation, GC, memory pressure and settling. Verify actual view kinds, lifecycle and the closed schedule. Keep the two incremental reports. A run with missing measurements omits the corresponding comparison.

The paired report uses closed samples at cycles 100, 200, 300, 400 and 500. Positive documents_minus_courses means faster growth with PDFs. The slope uses paired differences in KiB per 100 cycles. Both layouts exercise window creation, tab adoption, layout and rendering. Content also changes the active reference view. Order, time and host load can affect results. A single pair cannot prove causality, a leak, an allocator or a fix.

## OPT-093 · Reversed order and viewer lifecycle

At [0.64 Linux](https://github.com/ThanosZr/DesMou/actions/runs/49846042724/job/153592201533), OPT-092 completed both 500-cycle sessions in Chrome 158.0.8127.88. Courses took 533.1 s and documents 601.6 s. The closed samples at cycles 100, 200, 300, 400 and 500 had 12 processes throughout.

| PSS slope in KiB per 100 cycles | Courses first | PDFs second | PDFs minus courses |
| --- | ---: | ---: | ---: |
| All Chrome processes | 44289.3 | 72936.3 | 28647.0 |
| Page renderers | 38072.6 | 58727.4 | 20654.8 |
| Anonymous mappings within those renderers | 37706.0 | 58438.0 | 20732.0 |
| Browser main process | 2602.0 | 11976.0 | 9374.0 |

The JS heap slopes were 61732 and 68066 bytes per 100 cycles respectively. Anonymous memory overlaps renderer totals and includes JS. No increase in documents or listeners from cycle 1 to 500. No residual windows, hosts, pages or workers. The [separate mixed run](https://github.com/ThanosZr/DesMou/actions/runs/49846042724/job/153592201213) gained 234124 KiB with a slope of 39048.9 KiB per 100 cycles. This is not a controlled comparison with the previous release.

Run both commands on Linux X11. Each pair uses one host, display and browser version, with fresh profiles for its two sessions.

```text
xvfb-run -a -s "-screen 0 1920x1200x24" python -m tools.window_content --reverse
xvfb-run -a -s "-screen 0 1920x1200x24" python -m tools.window_content --reverse --tabs-only
```

The first job preserves the four-window 4×8 lifecycle and all three return paths. In the second job `tools.window_soak.tab_lap` activates eight tabs in one group without creating auxiliary windows. Each lap ends on the initial tab. Require 4000 remounts per session, including 4000 decoded pages for documents. Use the same closed schedule, settling, GC, pressure and trend calculation. Keep missing PSS unavailable. The signed difference always subtracts courses from documents. The controls differ in the number and order of mount operations and run on separate workers. They test whether growth occurs without auxiliary windows. Subtracting their slopes does not estimate an isolated allocator or popup cost.

## OPT-094 · Repeated raster requests and viewer lifetime

### Parent evidence from OPT-093

On 0.65.0 at `81df375cb1055856841f2fcc7a1fe024d6d86e47`, Chrome 158.0.8127.88 on Ubuntu X11 ran documents before courses. Each arm ran 500 cycles. Fit a line to the closed samples at cycles 100, 200, 300, 400 and 500. There were 12 browser processes at each point. Values below are PSS slopes in KiB per 100 cycles.

| Session | Scope | PDF | Courses | PDF minus courses |
| --- | --- | ---: | ---: | ---: |
| [4×8](https://github.com/ThanosZr/DesMou/actions/runs/49910661843/job/153822656869) | Whole tree | 73876.5 | 32063.6 | 41812.9 |
| 4×8 | Renderers | 59363.5 | 26786.1 | 32577.4 |
| 4×8 | Anonymous renderer mappings | 59260.0 | 26561.6 | 32698.4 |
| 4×8 | Main browser process | 12017.9 | 2609.5 | 9408.4 |
| [8 tabs](https://github.com/ThanosZr/DesMou/actions/runs/49910661843/job/153822656726) | Whole tree | 21898.7 | 1928.8 | 19969.9 |
| 8 tabs | Renderers | 6137.0 | 2025.7 | 4111.3 |
| 8 tabs | Anonymous renderer mappings | 9622.1 | 2116.4 | 7505.7 |
| 8 tabs | Main browser process | 14973.4 | 5.7 | 14967.7 |

4×8 took 608.8 and 518.5 s respectively. The single window took 77.7 and 24.0 s. JS heap slopes in bytes per 100 cycles were 72487.2 and 60143.6 for 4×8, 20847.2 and 25514.4 for tabs. Anonymous mappings overlap renderer PSS, which already includes JS. The positive 4×8 difference persisted in the reverse order. A positive gap also occurred without secondary windows. The two jobs ran on different machines and performed different work. Do not interpret the difference between their slopes as a window cost.

The [mixed 4×8 session](https://github.com/ThanosZr/DesMou/actions/runs/49910661843/job/153822656508) took 572.4 s. The browser tree gained 317401 KiB from cycle 1 to 500, JS heap 1171544 bytes, DOM nodes 61, documents and listeners zero. Slopes were 60751.9 KiB for the tree and 50020.0 for renderers. All five sessions ended without orphaned windows, hosts, pages or PDF workers. Functional acceptance leaves the memory trend unresolved.

A separate earlier Windows experiment with two synthetic rasters used fresh and reused object URLs in A, B, B, A order with hash checks on all 4001 responses per run. Private bytes in KiB per 100 cycles rose in all four runs. Main process slopes were 10416.8, 9140.8, 9180.8 and 9968.8. Renderer slopes were 42285.6, 39490.4, 36042.0 and 42812.4. URL reuse alone did not remove the trend.

### Local controls for 0.66

Use a fresh headless Chrome 159.0.8154.59 process on Windows per session. In a disposable profile seed the synthetic cache and open eight manual tabs on the **same** PDF. Restrict the local raster adapter to the generated fixture. Keep one page and one zoom. Start after the initial ready image. For each of 500 laps perform eight operations, then check the attached registries and browser page count. At sample points perform GC, send critical memory pressure, wait 500 ms and collect again. Use the same five-point slope on PrivateMemorySize64 in KiB for the main process and the sum of three renderers. These numbers measure a different quantity from Linux PSS.

- In the remount case use `tools.window_soak.TAB_LAP_JS` to replace the active tab and wait for each decode. In the retry case keep the viewer and invoke its Retry control eight times, waiting for the same ready state each time.
- For HTTP use the normal local preview request. For replay, return a fresh Response over the first PNG with its headers in the test browser. Hash all returned PNGs and require identical SHA-256. In the warm case share one URL for that raster, still awaiting image.decode(). This measures URL reuse. The browser may reuse pixels internally.
- For separate image controls leave the active viewer alone after setup. Read the same response, verify its hash, create a URL and revoke it each time. Compare skipping image creation with assigning the URL to a detached image and awaiting decode, at a target minimum of 12 ms per operation. The latter includes image element handling and work performed by the browser. The probes run outside the shipping app and CI.

| One run per control | Main KiB/100 | Renderer KiB/100 | Seconds | Final DOM nodes |
| --- | ---: | ---: | ---: | ---: |
| Remount, HTTP | 9174.0 | 40775.6 | 134.2 | 2205 |
| Retry, HTTP | 8027.2 | 40540.4 | 164.8 | 2205 |
| Remount, replay | 3863.6 | 46192.8 | 70.7 | 2205 |
| Retry, replay | 2477.6 | 40517.6 | 62.8 | 2205 |
| Remount, replay, warm URL | 3154.8 | 39120.4 | 68.9 | 2205 |
| Retry, replay, warm URL | 2191.2 | 33611.6 | 66.5 | 2205 |
| Detached control, bytes and URL only | −315.2 | −348.0 | 70.0 | 2205 |
| Detached control, new image per decode | −322.0 | 5080.0 | 73.9 | 26205 |
| Detached control, reuse the image | −396.0 | 901.2 | 76.5 | 2211 |

Each completed run read 4001 identical PNG blobs including setup. The normal viewer completed 4001 decodes. Exactly one URL remained for display at the last sample. New URLs incurred 4000 revocations. The two HTTP arms encountered 18 and 79 rate-limit responses respectively, handled by the existing viewer. Two incomplete retry sessions stopped after cycles 460 and 140 had started. The second reported a network error. Exclude both from fits. All completed arms ended with three documents and 368 listeners. No page errors or external HTTP requests were observed.

Replay lowered main-process slopes in these runs. Renderer growth persisted even in a single mounted viewer reusing a URL. The separate detached test accumulated 4800 nodes per 100 cycles when creating fresh images. With one reused detached image the count stayed at 2211 throughout the five samples. The normal viewer did not exhibit that growth. Dynamic pacing, throttling, system load and single observations limit inference. These results identify neither a specific leak nor a production fix. Next compare a single in-document image with the same detached control and then add the normal annotations, text tools and redraw calls in isolation. Keep cancellation, real decode, exact content, window adoption, keyboard and cleanup checks in the normal viewer. No change to production PDF behavior or any CI deadline.

### OPT-094 · Follow-up at 0.67

[Part 3](DESMOU_OPTIMIZATION_03.md) continues this entry with the verified 0.66 Linux sessions, the eight local image controls and the viewer component measurements.
