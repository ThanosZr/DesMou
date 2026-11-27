# T006-A iteration 06 — Windows separate windows, portable worker diagnostics, 500-cycle session (2026-11-27)

Model: Opus (SOL/Opus alternate per chat; same rules, roadmap and gates). One task, no subagents. Branch `lab-desmou-0.6.0-shell`, package **0.5.0** (no bump). No main, upstream (`ece-ntua-exam-solutions/Problems-Solutions`) or `ThanosZr/power-control-lab` writes. Commits use the owner identity, unsigned, without co-author or session trailers (D069).

## Verified base

Live before changes: repository private, main `0f77d8c06d4b4d646ff83aba944a49a44c3ed593`, branch HEAD `8c1b7810a01d6bb57c209fcd5701613760130cb9` (tree `191dddc77a08b5ea6d64adefdaf31c2768b125b5`), as in the iteration 05 handoff. CI at 8c1b781:
- Foundation 46003518570: success.
- Portable 46003518571: success.
- Browser 46003518517: failure in `window-soak (windows-latest)` only.
  - 1x1, 1x4, 2x4 and 1x8 passed.
  - 4x4 timed out at "views attached and rendered".
  - 2x8 and 4x8 ended with "Window unavailable".

Iteration commits:
- `765e342` (diagnosis)
- `8294471` (worker diagnostics, readiness check; **failed the tracked privacy scan**, see §5)
- `40f57d6` (privacy fix)
- `861f200` (listen backlog)
- the documentation commit that adds this file

## 1. Physical M0–M16

No results were received: none in Git, the project documents or the repository issues. Every physical case stays **OPEN**; see the results log in `DESMOU_R49_MANUAL_TEST_SCRIPT.md`. M16 now has two distinct messages, which the tester should record exactly:
- "Window unavailable; view retained in dock" means `window.open` gave no window (popup blocking).
- "Window did not load; view returned to its default position" means a window was created but did not load.

## 2. Windows: why the 3rd/4th (and sometimes 2nd) separate window "did not open"

### What iteration 05 concluded, and why it was wrong

Iteration 05 read "Window unavailable" as popup blocking, that is `window.open` returning null. The same text was also shown by `auxTimeout`: the window was created, but its document did not report ready within 10 s. The 8c1b781 log already ruled out popup blocking:
- The soak's poll "view placed in a separate window" succeeded for every window. It can only succeed after `window.open` has returned a window.
- The failure came 20 s later, with that host gone and the extra page closed, which is what `auxTimeout` does.

### Instrumentation (765e342)

`web/windows.js` records the cause, in memory only and without URLs or content:
- `blocked`: no window returned.
- `load_timeout`: created, not ready.

It also probes the window's document (kind, readyState, visibility, `#aux-root`, the `/viewhost.js` resource-timing status, stylesheet count, the "no opener" text) and shows a distinct status for a window that did not load.

The server counts connections it closes because all 8 request slots are busy (`shed_connections`).

`tools/window_soak.py` adds:
- cycle and window numbers in failures;
- the main window's visibility and focus at every click;
- each window's open-to-ready time;
- per-window visibility, focus and geometry, document view states and screen size;
- test-only arms: `--arm no_occlusion` (`--disable-backgrounding-occluded-windows --disable-features=CalculateNativeWinOcclusion`) and `--layout cascade` (the harness offsets each new window by 40 px);
- `--continue`.

### Windows CI evidence (Windows Server 2025 runner, installed Chrome, screen 1024×720 available)

| Run / commit | Cells passing 100 cycles | Failures (cause recorded) |
|---|---|---|
| 46003518517 / 8c1b781 | 1x1, 1x4, 2x4, 1x8 | 4x4 attach/render; 2x8, 4x8 "Window unavailable" (cause not recorded then) |
| 46010898703 / 765e342 | 1x1, 1x4, 1x8, **2x8, 4x8** | 2x4 cycle 99: `load_timeout`. The window had loaded `/viewhost.html` completely and was visible, with `#aux-root` present; its ready ping never came. 4x4 cycle 17: a PDF view ended "unavailable". |
| 46016230221 / 40f57d6 | 1x1, 1x4, **2x4**, 1x8, 2x8, 4x8 | 4x4 cycle 49: PDF view `error: network` (the fetch was rejected), with no server-side render failure and no shed connection. The readiness check (§3) attached 3 loaded windows whose ping was missing (4x8) and 1 more (4x4). |
| 46019744061 / 861f200 (backlog 64) | **all 7 cells** + probe | none. 0 blocked, 0 load timeouts, **0 readiness rescues**, 0 PDF failures, 0 shed, 0 orphans; open-to-ready p50 108–157 ms (40f57d6: 188–257 ms), max 268–1516 ms (40f57d6: up to 2171 ms); detach p50/p95 213/283 ms (1x1) to 1056/2344 ms (4x8) |

Diagnosis arms at 765e342 (10 cycles each of 2x4, 4x4, 2x8 and 4x8 under stacked default, cascade and no_occlusion): **all 12 passed**.

Common to every failure record:
- `blocked` 0 and `shed_connections` 0.
- Every stacked window (all at 58,0, 944×681) reported `visibilityState` "visible", and the main window was visible and focused at every click (`main_hidden_at_click` 0).

Refuted:
- **popup blocking** (0 blocked windows in 1500+ trusted-click opens per run);
- **native window occlusion** (all windows visible; no arm difference);
- **server request-slot shedding** (0).

### Root cause (measured): listen backlog

`desmou/api/server.py` replies with `Connection: close`, so every browser request is a new TCP connection. One separate window loads 7 resources while its views fetch rasters, and Chromium opens up to 6 connections per socket group: the PDF fetches use `credentials: 'omit'`, which is a second group. `ThreadingHTTPServer` inherits socketserver's listen backlog of **5**. A burst that arrives while the single accept loop is busy overflows it:
- Windows refuses the extra connections. The browser sees a network error, and the server never sees the request.
- Linux drops the SYN and retries it after about 1 s.

This explains both failure signatures and why they occur only on Windows:
- a window whose `/viewhost.js` never ran (no ping);
- a PDF fetch rejected as a network error with no server-side trace.

Deterministic local evidence: 32 connections opened against a listening server whose accept loop is not running. With backlog 5, **6/32** connect (the rest wait for SYN retries and time out, 26 s in total). With backlog 64, **32/32** connect in under 0.01 s.

Fix (D072): `Server.request_queue_size = 64`. Pending connections hold no thread; the 8 request slots still bound concurrent work, and the server still listens on loopback only.

Regression test `tests/test_server_backlog.py` (Foundation CI, Linux and Windows): it fails with backlog 5 and passes with 64. At 861f200 it passed on Windows Python 3.11/3.12 and Linux (Foundation 46019744119: 157 tests, 9 skipped). `tools/backlog_probe.py` (informational, soak job on all three OS) prints the outcome class per backlog: locally 6 connected and 26 `TimeoutError` with backlog 5, 32 connected with 64.

Before/after on the Windows soak: with backlog 5 every run had 1–2 failed cells and up to 4 readiness rescues. With backlog 64 (861f200) all cells passed with no rescue and no network-level failure, and open-to-ready times dropped.

`WSAECONNABORTED` (10053) when the browser closes a cancelled raster connection was being counted as a render failure (1x4 3, 1x8 12, 4x8 1 at 40f57d6). It is now treated as a client disconnect.

**Effect on real users:** the same backlog applies on a real Windows desktop. Opening a separate window while documents render can, rarely, fail:
- the window does not load (now rescued, §3);
- or a view shows "Preview unavailable" until Retry;
- or a stylesheet is missing.

The physical M4/M16 check remains OPEN.

## 3. Readiness check of separate windows (D071)

The main realm owns the same-origin aux document, so it no longer depends only on the page's ping:
- While a window opens, `auxCheck` looks at the document every 200 ms, up to 10 s.
- If the document is `/viewhost.html`, has `#aux-root` and is `readyState === "complete"`, the window is attached. At "complete" the deferred script has either run (and its ping would already have attached the window) or failed.
- The ping remains the fast path.
- Each rescue is recorded (`auxFailures.ready_fallback`, `last_fallback`).

The rescued windows at 40f57d6 had 5/5 stylesheets, the script resource entry without a status, and no "no opener" text, which is consistent with a lost script request. With the backlog fix the check should rarely trigger.

JS contract coverage:
- blocked vs load timeout;
- the view returns and the window closes;
- an inaccessible document is reported without its address;
- a loaded window is attached without its ping.

## 4. Portable worker diagnostic mode (D073) and the intermittent Windows render failure

`DESMOU_PDF_DIAGNOSTICS=1`, set in the environment the parent builds, makes `desmou/api/pdf_wasm_worker.py` write **one** JSON line to stderr on failure. The line contains:
- the stage: runtime, artifact, arguments, compiled_input, input, compile, then the existing timing markers import, engine, instantiate, guest, png, and output;
- an allowlisted exception class;
- the wasmtime `TrapCode` (for example `OUT_OF_FUEL`);
- `errno`/`winerror`;
- a slug, only for the fixed messages of trusted host code (for example `pdf_rejected`).

It never contains exception text, paths, document bytes or guest output. Without the variable the worker is silent as before. The parent reads at most 512 bytes from a parent-owned temporary file and validates the shape strictly; anything else becomes `{"record": "invalid"}`.

Exceptions carry the categories:
- `RenderFailure(OSError)` with `diagnostic`: worker_exit / invalid_output / compile_exit / compile_output, return code, worker record;
- `RenderTimeout(OSError)`.

The HTTP contract is unchanged (still 503, same messages). The server counts redacted failure keys (at most 32); they are never sent.

**Unchanged:** the sandbox, WASM imports, memory and fuel limits, deadlines, the Linux seccomp worker and the HTTP contract.

`render(portable=True)` is a developer override that can only select the WASM worker. `portable=False` is rejected, so native parsing outside the Linux seccomp worker is impossible.

`tools/pdf_stress.py` runs in diagnostic mode and records each failure's category, plus the category of an immediate retry. It has `--portable` (Linux reproduction) and `--requests`.

Results:
- Local Linux, portable worker, 300 requests, 2 workers: **0 failures**; render p50/p95 193/242 ms, queue p95 28.2 s, cancellation p95 24.9 ms, largest worker 96 MB, 0 orphans.
- Windows CI at 40f57d6 (portable run 46016230241): **0/100** (gating) and **0/500** (new informational diagnostic burst); render p50/p95 471/510 ms (max 4427 ms in the 500 burst); cancellation p95 47/125 ms; largest worker 89 MB.
- History of the intermittent failure: 1 of 100 once (8349427), 0 in about 1300 Windows renders since then. Cause still unknown; the next occurrence will carry its category. OPEN.

The 4x4 soak failures in §2 were network-level, not worker failures (no server-side failure recorded).

## 5. Privacy gate incident (8294471)

Before that commit I ran the checker with `--tracked`, which scans HEAD, so it checked the previous commit. The pushed commit contained a synthetic test string shaped like a Windows user-profile path, which matches the "local home" rule. It is not a real path or person.

The same happened once more at `279aff1`, the first documentation commit: this paragraph quoted the string, and `| tail -1` hid the checker's exit code from the `&&` chain. The paragraph was rewritten in the next commit.

The gate now runs without a pipe, so a rejection stops the commit.

All three workflows failed at their privacy step for 8294471; they are not evidence. `40f57d6` replaced the string. Since then the gate runs `--staged` before each commit and `--tracked` after it.

No history rewrite: a force push was not authorized, and the string is synthetic.

## 6. OPT-030: 500-cycle session (native renderer memory)

`tools/window_soak.py`:
- samples every 100th cycle after 100;
- reports `long_trend`: least-squares slope per 100 cycles from cycle 100 on, total and by process role (PSS, else USS, else RSS), plus DOM nodes, listeners and heap.

The Linux CI job now also runs 500 cycles of 1x1 and 4x8.

| Run | Cell | Browser-tree PSS after purge at cycles 100/200/300/400/500 (MB) | Slope /100 cycles |
|---|---|---|---|
| CI Linux, Chrome 158, run 46016230221 (40f57d6) | 1x1 | 517 / 544 / 543 / 545 / 545 | +5.8 MB (plateau from 200) |
| same | 4x8 | 587 / 632 / 661 / 688 / 706 | +29.4 MB (renderer +21.2) |
| local Linux, Chrome for Testing 153, run 1 | 1x1 | 537 / 532 / 538 / 561 / 567 | +8.9 MB |
| local, run 1 | 4x8 | 659 / 657 / 732 / **1941** / **2717** | renderer 263 → 2090 MB |
| local, run 2 | 4x8 | 611 / 667 / **1320** / **3489** / **4289** | renderer 225 → 3488 MB |

On every run: JS heap +28–62 KB per 100 cycles, DOM nodes flat, listeners 0, documents back to 1, no orphan windows or workers. CI 4x8: process count 12 → 14 after cycle 200 (not attributed yet).

memory-infra (local, Chrome 153, 4x8), renderer allocators at cycles 0/150/300/380/450:
- **blink_gc** 3.3 / 34 / 58 / 70 / 81 MB;
- blink_objects 1.3 → 17.8 MB;
- malloc 33–56 MB, cc 13–19 MB, v8 4–6 MB and skia, all flat.

In 60 cycles the blink_gc heap rose 3.3 → 18.5 MB, but its allocated objects only 1.3 → 3.6 MB. Counted object types stayed flat (Document 1, Frame 1, LayoutObject 352 → 342, Node 587 → 637). So this part is heap capacity and fragmentation in Oilpan, not retained documents or windows.

Combined PSS plus memory-infra run (local, 4x8):

| Cycle | Renderer PSS | Attributed to Chromium allocators |
|---|---|---|
| 0 | 148 MB | 82 MB |
| 200 | 268 MB | 144 MB |
| 320 | **1432 MB** | **180 MB** |

The local multi-GB growth is therefore almost entirely **outside** Chromium's instrumented allocators: neither malloc, PartitionAlloc, Oilpan, V8, cc, Skia nor shared memory accounts for it.

Reading:
- Steady-state growth on CI (Chrome 158) is about 0.3 MB per 4x8 cycle (4 windows, 8 views moved). That is about 75 KB per separate window opened and closed, with no plateau yet at 500 cycles.
- The local Chrome 153 runs show a superlinear renderer growth after about 200–300 cycles. It was reproduced in three runs, is absent on CI, and Chromium's memory dumps do not attribute it to any allocator.
- No DesMou object retention was found: DOM, listeners, documents and the JS heap are flat. The cause is in Chromium native memory, not established.

OPEN: attribute the CI growth by allocator on Chrome 158, and check whether moving `<img>`/panels between documents is the trigger by comparing course-only views with PDF views.

## 7. Tests and commands (local, Linux x86_64, Python 3.13, Chrome for Testing 153 headed under Xvfb)

- `python -m unittest discover -s tests`: **157/157**. New:
  - `test_pdf_diagnostics.py` (8: record shape and redaction, stages, categories, server keys, override; real worker silent by default and redacted record in diagnostic mode; `RenderFailure` category through the compiled path);
  - `test_server_backlog.py` (1; fails at backlog 5).
- JS:
  - `test_workspace_js.js` 61 assertions (was 46), covering blocked, load timeout, inaccessible probe and the readiness check;
  - web globals 980 checks; PDF, discovery and portable suites pass.
- Browser tools:
  - `tools.browser_e2e`, `tools.windows_e2e` (asserts that a denied popup is recorded as blocked) and `tools.raster_cache_e2e` pass;
  - `xvfb-run tools.window_soak` 2x8/4x8 short runs, 500-cycle 1x1/4x8 runs and the arm/cascade options pass.
- Privacy: `tools/privacy_check.py --staged` before and `--tracked` after each commit. Final: 0 rejected (count in the handoff).

## Limitations / OPEN

- Physical M0–M16 (no results), Windows/macOS real-desktop startup and real exam-scan fidelity classes (JBIG2, large CCITT, Type1 PFB, CJK): OPEN.
- Backlog fix: proven by the deterministic socket test and by the Windows soak before/after (861f200 green, 0 rescues). It is one CI run on a runner, not a physical-desktop result. The window readiness check is defence in depth, not a substitute for the cause.
- Intermittent Windows portable worker failure: not recurred in about 1300 renders; categories now recorded. OPEN.
- Native renderer memory growth over long sessions (§6): OPEN, Chromium-side cause not established, no product mitigation yet.
- Planner/editor ownership beyond the single-realm move and the backend scoped-capability review for the flagged NativeApp path: unchanged, OPEN.
