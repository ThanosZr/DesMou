# T006-A iteration 05 — R49 re-check, OPT-030 long session, complex PDF fidelity, OPT-001 probe (2026-11-27)

Model: Opus (SOL/Opus alternate per chat; same rules, roadmap and gates). One task, no subagents. Branch `lab-desmou-0.6.0-shell`, package **0.5.0** (no bump). No main, upstream (`ece-ntua-exam-solutions/Problems-Solutions`) or `ThanosZr/power-control-lab` writes; PCL used as a pattern only.

## Verified base and history rewrite (D069)

Live before changes: repository private, main `0f77d8c06d4b4d646ff83aba944a49a44c3ed593`, branch HEAD `d631c1cc9dbe0b6d4317c299ab63c27d9dee7410` (tree `e4dc01f2c5e2071b83fde71821f51f1339abcd9b`), CI at d631c1c green (Foundation 45958063037, Portable 45958063059, Browser 45958063052). At the owner's explicit request the two iteration 04 commits were re-created under the owner's Git identity, without co-author or session trailers and unsigned, like the other branch commits, and the branch was force-pushed with a lease on d631c1c (main untouched):

| old | new | tree (unchanged) |
|---|---|---|
| 0ba21c569372f4f12d7e515416ebea07184e7e24 | 6c459709754389dbe81f311f2649e4595abadfaa | 406d8896a2653ccdb6628e50d5de522fb01ce135 |
| d631c1cc9dbe0b6d4317c299ab63c27d9dee7410 | 9f831830c169fa3334c2380a1661d0d629e7d54a | e4dc01f2c5e2071b83fde71821f51f1339abcd9b |

CI at 9f83183 (same tree as d631c1c): Foundation 45990610478 success, Browser 45990610383 success, Portable 45990610564 **failure** on Windows only, step "Placement v4 and aux windows": after ⇲ the PDF view returned to the main window without a raster (`data-pdf-ready` stayed null for 40 s). Same tree passed at d631c1c, so this was an intermittent defect, now reproduced and fixed (section 3). New commits of this iteration use the same owner identity.

## 1. R49 manual results and the "/#popout tab" report

No results of `DESMOU_R49_MANUAL_TEST_SCRIPT.md` were received; every physical case (M1–M16, Windows/macOS, two monitors, DPI, focus) stays **OPEN**. Added M0 (re-check of the report with the exact commit) and a results log template to the script.

Automated re-check (not a substitute for M0): the report matches the old root cause, a top-level `function open()` that replaced `window.open`, so a detach created a workspace tab labelled with the URL. `tests/test_web_globals_js.js` loads every script in index.html/viewhost.html order into a bare V8 context where ~110 Window members are sentinels and fails if any declaration replaces or lexically shadows one (980 checks). It found one more: `function status()` in app.js replaced `window.status`, renamed to `appStatus` (17 call sites, app.js only). It also asserts no served script contains `popout`. `tools/windows_e2e.py` (Linux/Windows/macOS) checks in real Chromium that 25 native Window methods stay native and that loading `/#popout:…` gives no tab, no window, no session and an erased fragment.

## 2. OPT-030 long session (tools/window_soak.py, tools/process_tree.py)

`tools/process_tree.py`: cross-platform psutil sampler (Linux, Windows, macOS). Walks the descendants of given PIDs and classifies each process by role from its name and Chromium switches (browser, renderer, renderer:extension, gpu, utility:<service>, zygote, crashpad, pdf_worker, python, driver). Reports per-role counts and RSS, USS (Linux/Windows), PSS (Linux) and Windows private bytes, plus a background peak sampler. It reports only roles and sizes, never command lines or paths. This is the Windows process-tree RSS sampler from the A4 register. `tools/pdf_stress.py` now uses it on all three OSes: Windows/macOS run the production portable worker with one session compile and report peak worker count, the largest single worker and the peak worker-tree RSS (`resource` peaks only where they exist).

`tools/window_soak.py`: for every feasible cell of 1/2/4 separate windows × 1/4/8 views (2×1 and 4×1 do not exist because a window holds at least one view), the soak runs 100 cycles. Each cycle opens W windows through the production `dockPlace(id, "window")` entry point, one CDP user gesture per window, then spreads the views as tabs, waits until every window is attached and its active view is rendered, checks that every page has its own browser window id (a tab would share one) and that W+1 pages exist, and returns all views. The return path rotates ⇲ default / ↺ reset / OS close (pagehide). After each return it checks that no page, host, OS window (X11 xwininfo; Windows EnumWindows) or PDF worker is left. Samples at cycles 0, 1, 10, 25, 50, 75, 100, plus one while the windows are open, run after GC and a critical memory-pressure notification, with the same reference view mounted. Each sample records per-role processes and memory, JS heap, `Memory.getDOMCounters` (documents, nodes, JS listeners), workspace bookkeeping, long tasks and free PDF slots. A probe repeats base / one window / return / 10 cycles with Chromium's spare renderer disabled (test-only switch). The headed production `--app` command runs everywhere (macOS CI adds a test-only mock keychain). CI: Linux and Windows run all 7 cells, macOS runs 1x1, 2x4 and 4x8.

### Defects found and fixed (heap-snapshot retainer paths, Chromium 153 local)

1. **Detached PDF panels retained across window moves.** Path: main `HTMLDocument` → `MediaQueryMatcher` → `HTMLImageElement::ViewportChangeListener` → the panel's `<img>` → `pdf-viewport` → panel. An `<img>` that lived in another document stays registered with the main document's matcher after removal. Before the fix, a 4x4 run grew by about 86 DOM nodes and 16 listeners per cycle (two PDF panels per cycle). Fix: `panel.cleanup` removes the `<img>` from the panel, so only that empty element can be retained.
2. **Unread `/api/pdf-cancel` keepalive responses.** Each one kept its fetch loader, body stream and reader alive in the renderer: 43 sets in 60 cycles of 4x8. Fix: release the body (`r.body?.cancel()`).
3. **Pending `decode()` kept unmounted panels alive.** After a move and unmount, Chromium can keep an image decode request pending forever as a "pending activity", which holds the suspended `load()` and with it the panel (sporadic +43 nodes / +8 listeners). Fix: race `decode()` with a promise that settles on unmount.
4. **Move during decode left a blank view** (the Windows CI failure at 9f83183). Adopting an `<img>` into another document rejects its pending `decode()` with EncodingError and reloads the same blob URL. This was verified in Chromium: the first decode rejects, a retry resolves. The viewer reported "Preview unavailable". Fix: retry the decode while the request is current (a non-moved failure is retried once and still reported). Real regression in `windows_e2e`: the view is moved back synchronously right after the real `decode()` starts. Old code: `data-pdf-ready` None, the exact CI signature. New code: `2:150` and "Cached page ready". The `test_pdf_js.js` contract covers retry and failure.

### Local evidence (Linux x86_64, Xvfb 1920×1200, Chrome for Testing 153 headed --app, 2 vCPU shared with other work, so timings are indicative only)

Final local run (all fixes, 100 cycles per cell): steady state from cycle 1 to 100 shows 0 JS listeners, documents back to 1 and nodes +0…+19 in every cell; process count constant at 11; heap +0.2–0.37 MB. Detach p50 / p95: 1x1 164 / 217 ms, 4x8 756 / 884 ms.

Earlier local run, after fixes 1–3, 100 cycles per cell, closed-state samples:
- Orphans after the last cycle: 0 pages, 0 hosts, 0 OS windows and 0 PDF workers in every cell. Both PDF slots were free.
- Documents return to 1 in every cell. Retainer probe (1x8, 60 cycles): no detached panel; listeners flat at 179; nodes +6.
- Browser-tree PSS after purge, cycle 10 / 50 / 100: 4x4 619 / 607 / 597 MB, 4x8 618 / 605 / 584 MB, 1x1 528 / 524 / 529 MB. The first-cycle rise (40–140 MB, mostly renderer and browser process) plateaus; no unbounded growth.
- JS heap after GC: 1.15 → 1.6 MB over 100 cycles. The snapshot diff shows only bounded performance-timeline buffers, V8 code and DevTools network bookkeeping (a harness artifact: Playwright enables the Network domain).
- Detach of all windows, p50 / p95: 1x1 159 / 195 ms, 2x4 351 / 401 ms, 4x4 627 / 731 ms, 4x8 734 / 862 ms. Return: 38–171 ms p50. The 4x4/4x8 cells had 11 long tasks over 100 cycles.

### +1 / +2 Chromium processes explained

Per-role sampling shows that the extra processes are renderers. With default switches, the base has 3 renderers (plus 2 component-extension renderers). After an aux-window cycle a 4th renderer appeared in some runs (iteration 04 also saw "+1 after cycles"). With `--disable-features=SpareRendererForSitePerProcess` the base has 2 renderers and no extra process appears in any phase. The aux window itself shares the opener's renderer: the count does not change while it is open. The extra process is Chromium's speculative spare renderer, kept warm for the next navigation and bounded (never more than one in 100-cycle runs). It is not a DesMou process or leak, and the product command is unchanged. The CI "+2 while one window is open" on Chrome 158 is attributed by role in the CI evidence once available.

### CI evidence (fc990ea and 184617d; same window code, harness fixes in between)

**Linux, Chrome 158 headed, ubuntu-24.04, run 45995900946 (all 7 cells, 100 cycles):**
- Orphans: 0 everywhere; both PDF slots free.
- Steady state from cycle 1 to 100: 0 listeners and documents +0 in every cell; nodes +1…+133 with no listeners (empty `<img>` elements, see the limitations); process count unchanged or −1 (spare renderer).
- Browser PSS after purge: +16…+34 MB over 99 cycles (about 0.16–0.35 MB per cycle). Characterising this native growth needs a longer run: OPEN.
- Detach all, p50 / p95: 1x1 82 / 113 ms, 1x4 101 / 131 ms, 2x4 161 / 189 ms, 4x4 302 / 335 ms, 1x8 134 / 204 ms, 2x8 199 / 227 ms, 4x8 364 / 422 ms (max 1234 ms).

**macOS arm64 runner, cells 1x1, 2x4 and 4x8, same run:**
- Orphans 0; each separate view group has its own browser window (2/3/5 distinct window ids).
- Steady state: 0 listeners; nodes +1/+25/+91; RSS +25/+52/+68 MB (macOS gives RSS only).
- Detach p50 / p95: 82 / 103, 173 / 240 and 429 / 491 ms.
- Spare renderer: the base has 2 renderers with default switches and 1 with the spare renderer disabled. No process delta in any phase.

**Windows Server 2025 runner:**
- 1x1 and 1x4 passed: orphans 0 including EnumWindows; steady state 0 listeners, nodes +1/+7, USS +15/+21 MB, private +14/+18 MB; detach p50 214 / 264 ms.
- At the third cell's new session the app did not report "Local cache loaded" within 30 s, and the run failed. At 126c907 the first session failed earlier, reading `DevToolsActivePort` while the browser still held it open (Windows sharing violation, PermissionError). The read now retries until the 30 s endpoint deadline. At 8349427 the third cell (2x4, the first with two windows per cycle) failed again, this time inside a cycle: the two separate windows were not open after 20 s. Both Windows failures fall at the third cell, about 200 window creations into the run. Leading hypothesis (not proven): a cumulative resource limit of the runner's non-interactive desktop, since Linux and macOS pass every cell. The Windows step now runs one process per cell, continues after a failed cell and fails at the end. A failure now records each host's state, its readiness, the pages and the OS windows.

At 4e946a5 (run 45999997977), one process per cell:
- 1x1 and 1x4 passed; 2x4, 4x4, 1x8, 2x8 and 4x8 failed, each in a fresh process, so the failure is **not cumulative** and the desktop-heap hypothesis is dropped.
- Diagnostics: the windows that did open were `open`/`complete`, and the next `window.open` returned null ("Window unavailable; view retained in dock"), i.e. Chrome's popup blocking.
- Cause: after a separate window takes the focus, the CDP gesture on the unfocused main page no longer permits a popup on Windows. A user's click always focuses the main window first. The soak now brings the main window to the front before each open, as a click does (local 2x4 and 4x8 pass). The product's visible fallback behaved as designed: no view was lost, and it stayed docked with the message.
- Physical Windows behaviour when opening from an unfocused main window is a manual check: case M16 of the script.
- At 2e0131f (run 46001806532), bringing the main window to the front made 1x1, 1x4 and 1x8 pass, but the second and later opens of a cycle were still blocked (2x4, 4x4, 2x8, 4x8).
- The soak now opens every window the way a user does: it activates the view's tab and does a trusted click on its visible ⧉ control. Locally 1x1, 2x4 and 4x8 pass. Detach timings from this version include Playwright's click actionability checks (local p50 284 / 620 / 1337 ms), so they are not comparable with the earlier CDP-gesture numbers.
- If Windows still blocks the later opens with real clicks, it is recorded as OPEN in the handoff. In that case the next step is to test whether a ⧉ click in the main window, while other separate windows are open, is blocked on a real Windows desktop (manual M4/M16). Fc990ea had failed earlier for every OS on a harness bug (`app page absent`, the sync API does not see new pages without event pumping, now fixed).
- The soak now waits 60 s, records what the window showed, retries one start visibly (`failed_session_start`), reports each session's launch-to-ready time and uploads the full report as an artifact.

Headed Linux X11 `aux_windows_e2e` at 184617d failed once with `TargetClosedError` on `mouse.up()`: the drop emptied and closed the source window before Playwright acknowledged the release. This is the same harness case as `click_closing`; that drag now tolerates only this error and the next assertions check the effect. It passed 3/3 locally.

## 3. A3/A4 complex representative PDF (tools/pdf_complex_fixture.py, tools/pdf_complex_e2e.py)

Generated deterministically in pure Python at test time; no committed binary, third-party font or document. The file is a 5-page PDF 1.5 with a compressed cross-reference stream and an object stream:
- Page 1: an embedded TrueType program used both as a symbolic simple font and as a Type0/CIDFontType2 Identity-H font with a Greek ToUnicode; an embedded CFF/Type1C program; non-embedded Helvetica, Times-Roman and Courier.
- Page 2: baseline JPEG (YCbCr 4:4:4), Flate RGB with a soft mask, CCITT Group 4, Indexed, 16-bit gray, DeviceCMYK.
- Page 3: axial shading, constant alpha and overlap, even-odd fill, a clipped Bezier circle, a dashed stroke.
- Page 4: `/Rotate 90`.
- Page 5: one Form XObject translated, scaled and rotated.

The fonts were validated locally with fontTools, the JPEG with Pillow and the file with pikepdf. Checks cover 44 interior pixel points, 4 ink regions (fonts that depend on substitution, dash), CMYK hue and the rotated layout.

Local results:
- Linux sandboxed native worker: all 5 pages pass, 122–170 ms per page.
- Pinned WASM PDFium in-process: all 5 pages pass, 46–61 ms per page after the session compile.
- Native vs WASM: pixel-identical on all 5 pages (pypdfium2 5.14 locally; CI pins 5.8.0).
- Text layer: `ΑΩΔ` via ToUnicode, plus the base-14 strings.

CI at fc990ea (portable run 45994913827; browser jobs at fc990ea and 184617d), all five pages passed everywhere:

| | Production renderer | In-process WASM |
|---|---|---|
| Linux, native sandboxed worker (pypdfium2 5.8.0) | 68–79 ms per page | compile 2850 ms; 28–40 ms per page; pixel-identical to native (0 pixels differ by more than 32, mean difference 0.0) on every page |
| Windows Server 2025, portable WASM worker | first page 6332 ms (session compile included), then 314–324 ms | compile 5698 ms; 44–57 ms per page |
| macOS arm64, portable WASM worker | first page 1757 ms (compile included), then 121–133 ms | compile 1099 ms; 22–26 ms per page |

Portable stress (`pdf_stress`, 100 requests, 2 workers, process-tree sampler):
- Windows: session compile 6253 ms; render p50 / p95 479 / 573 ms; queue p95 22.9 s; cancellation 47 ms (Windows monotonic clock resolution about 15.6 ms); peak 2 workers, largest worker 90.5 MB, worker tree 157 MB; parent peak working set 133 MB.
- macOS: session compile 1501 ms; render 134 / 168 ms; cancellation p95 38.6 ms; largest render worker 101 MB, worker tree 195 MB; `ru_maxrss` of children 495 MB, which includes the session compile child before sampling started: compile memory is an OPT-025 item.
- Orphan workers after cancellation: 0.
- At 4e946a5, Windows had 0 of 100 failures, render p95 1003 ms; cancellation p95 860 ms against 47 ms at fc990ea, so runner variance is large and no conclusion is drawn. macOS had 0 of 100 failures, render p95 165 ms, cancellation p95 39.5 ms.
- At 8349427, one Windows render of the 100-request burst failed with "PDF renderer unavailable or rejected document"; fc990ea had 0 of 100. The inputs are the same fixed fixtures, so the failure is intermittent. The cause is unknown because the worker deliberately exits silently with code 1. The stress tool now records each failure (index, page, zoom, time, immediate retry result), finishes the run and then fails. OPEN: an intermittent portable worker failure under a two-worker burst on Windows; a diagnostic worker mode with redacted exception categories is proposed.

`windows_e2e` on Windows and macOS at fc990ea: `/#popout` inert and move during decode recovered.

## 4. OPT-001 first-start outlier (tools/startup_cold_probe.py), deadline unchanged (20 s)

d631c1c batch evidence: batch 1 sample 1 took 17 530 ms, of which 16 511 ms was spawn-to-document. The other 39 samples took 679–1594 ms. This is the same shape as earlier batches (first sample 4.4–11.2 s). On the runner, the startup benchmark is the first launch of the system Chrome (earlier steps use Playwright's bundled Chromium). The probe runs that production smoke start four times:
- A: first start as found;
- B: warm;
- C: after `sync; echo 3 > /proc/sys/vm/drop_caches` (passwordless sudo on CI);
- D: warm again.

For each start it records the phases, the MiB read from block devices during the start, the page-cache residency (mincore) of the browser installation's files ≥ 1 MiB, and the user fontconfig cache state. Only sizes and timings are printed.

Locally (busy machine), C read 38.9 MiB and took 4.3 s against 2.7 s warm; B and D read 0 MiB. Locally this only shows that a cold cache adds disk reads and time; it does not establish the CI cause. The CI probe runs before the 2×20 benchmark, so the benchmark now measures starts after the probe; the cold first start is measured explicitly by A and C. No timeout, retry or security change.

CI, two runs (Chrome 158, ubuntu-24.04; the browser files are about 430 MiB in 28 files ≥ 1 MiB):

| Run | A first start | B warm | C after cache drop | D warm |
|---|---|---|---|---|
| fc990ea | 13 862 ms (spawn-to-document 9804) | 816 ms | 2174 ms (spawn-to-document 1511) | 746 ms |
| 184617d | 4286 ms (spawn-to-document 3919) | 923 ms | 1833 ms (spawn-to-document 1290) | 798 ms |

- Disk reads: A read 350 / 347 MiB with 0 % of the files resident; C read 338 / 338 MiB with 0 % resident; B and D read at most 0.8 MiB.
- Fontconfig: the per-user cache did not exist before A and was created during A (20 files).
- Reading: a cold page cache with the same reads costs about 1.0–1.4 s (C − D), so it does not explain A's 3.5–13 s extra.
- 126c907 (third run) added samples E and F:

  | | Ready | spawn-to-document | ready-to-usable |
  |---|---|---|---|
  | A | 6559 ms | 1589 ms | 4643 ms |
  | B | 971 ms | | |
  | C | 1879 ms | | |
  | D | 952 ms | | |
  | E (empty per-user cache directory) | 1135 ms | | |
  | F (same directory again) | 999 ms | | |

  E rebuilt the per-user fontconfig cache (20 files) and read 117 MiB of fonts from disk, yet cost only about 140 ms more than F. **The fontconfig hypothesis is refuted.**
- Across the three runs, A's excess appears in whichever phase first touches new files: spawn-to-document +9.4 s / +3.4 s, or ready-to-usable +3.3 s / +4.4 s (first rendering). It reads the same ~350 MiB as C.
- New hypothesis: on a fresh cloud runner, blocks of the disk image are fetched on first read, below the page cache, so first reads are slow but later reads are fast even after a page-cache drop. The probe now times a plain read of ~256 MiB of large files unrelated to the browser, once before A and once after the drop.
- **Result at 8349427 (run 45998951486):**
  - Unrelated files (6 files, 260.5 MiB, never used by the browser): first read 12.7 s = 20.5 MiB/s; the same blocks after a page-cache drop 1.0 s = 260 MiB/s, about 13 times faster.
  - A: 12 584 ms (spawn-to-document 10 292 ms) for 347 MiB.
  - C: 1940 ms for 339 MiB of the same files.
  - E: 1522 ms; F: 862 ms.
  - A's 347 MiB at the measured first-touch rate (~20–30 MiB/s) accounts for its 10–13 s.
- **Conclusion (OPT-001, measured):** the CI first-start outlier is the first read of the browser's ~350 MiB on a freshly provisioned runner disk, a property of the runner storage below the page cache. It is not DesMou code, page-cache state or fontconfig. It also explains why the excess moved between phases: it lands wherever the files are first touched.
- A user's very first launch from a cold disk can pay a similar one-time cost that DesMou cannot remove; normal and page-cache-cold starts stay at 0.75–2 s. No product change; the 20 s deadline is unchanged. Real Windows/macOS desktop first starts stay OPEN.
- The 2×20 benchmark after the probe: p95 829 / 785 ms with max 842 / 1639 ms at fc990ea, and p95 920 / 1690 ms with max 1045 / 1729 ms at 184617d. No start was near the 20 s deadline.

## 5. Tests and commands (local, this candidate)

- `python -m unittest discover -s tests`: **148/148**. New: `test_process_tree.py` (2), `test_pdf_complex.py` (7; native tests skip without pypdfium2).
- JS: `test_web_globals_js.js` 980 checks; `test_pdf_js.js` adds image release, cancel-body release, decode retry and failure; discovery, portable and workspace suites unchanged and passing.
- Browser tools: `tools.browser_e2e`, `tools.windows_e2e` (incl. `/#popout` and move-during-decode), `xvfb-run tools.aux_windows_e2e` all pass. `tools.pdf_complex_e2e --wasm` passes. `tools.pdf_stress` passes (cross-platform version). `xvfb-run tools.startup_cold_probe` measured. `xvfb-run tools.window_soak --cycles 100 --probe` passed (all cells).
- Harness hardening: `xwininfo` may fail with BadWindow when a window disappears during the tree query, which killed one local soak. `aux_windows_e2e` and `window_soak` retry it.

## Limitations / OPEN

- Physical two-monitor, DPI, negative coordinates, unplugged display, OS focus, second-screen permission and the user's M0 re-check: OPEN.
- Windows/macOS soak evidence is from CI runners, not from physical desktops.
- The remaining retention is about one empty element per affected `<img>` (nodes without listeners). It is Chromium-side, grows only with moves, and amounted to at most 133 nodes in 100 CI cycles.
- Native renderer/GPU memory grows +0.16–0.35 MB per cycle after purge on Linux CI: OPEN, needs a 500-cycle run.
- Windows CI soak cells with a second open per cycle were blocked as popups after focus moved (harness now focuses the main window first; final-HEAD result in the handoff), and one Windows portable render in 100 failed once (0/100 in the two other runs): OPEN, with diagnostics added.
- Latent `xwininfo` BadWindow race also hit `native_window_smoke` at 4e946a5; it now retries like the other X11 tools.
- The fidelity fixture is synthetic: real exam scans (JBIG2, large CCITT, Type1 PFB, CJK) are not covered.
- Spare-renderer attribution is by experiment, not by Chromium internals.
- Exact-HEAD CI for this candidate is recorded in the follow-up evidence commit and the handoff.
