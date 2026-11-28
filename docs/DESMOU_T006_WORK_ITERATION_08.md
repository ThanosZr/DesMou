# T006-A iteration 08 — launch ticket instead of the session on the command line (D080), aux document lifecycle (OPT-030) (2026-11-28)

Model: Opus (SOL/Opus alternate per chat; same rules, roadmap and gates). One task, no subagents. Branch `lab-desmou-0.6.0-shell`, package **0.5.0** (no bump). No main, upstream (`ece-ntua-exam-solutions/Problems-Solutions`) or `ThanosZr/power-control-lab` writes. Commits use the owner identity, unsigned, without co-author or session trailers (D069).

## Verified base

Live before changes: repository private, main `0f77d8c06d4b4d646ff83aba944a49a44c3ed593`, branch HEAD `cdd76e4a8a5f3580987edd8cac7bb140a1673f5f` (tree `571803b2f8773aa3723f418f7392496a7c96929a`), as in the iteration 07 handoff. All six workflows are `workflow_dispatch` only; `cdd76e4` has 0 runs.

Iteration commits:
- `b3180fe`: D080 code, tests and tools
- the commit with the OPT-030 probe and evidence summary, the fixes from the independent review (portable job step order, Type 1 charstrings, soak instrumentation, per-route child-scope tests), this report and the documentation

## 0. CI: PENDING (D079)

No workflow was run. It is 28/11/2026, before the 1/12 reset of the private repository's included Actions allowance, which November had already used up ($14.40 of $12, D078). A run now would not start. Expected cost of the certification on the final HEAD after 1/12: about $1 (Foundation, Portable WASM and Desktop browser), plus about $0.5 for `memory-attribution.yml` if wanted. 0 runs exist for `b3180fe`.

## 1. Physical M0–M16

No results were received: none in Git, the project documents, the repository issues or the project's earlier chats. Every case stays **OPEN**; the results log in `DESMOU_R49_MANUAL_TEST_SCRIPT.md` has an iteration 08 entry.

## 2. Security: the session secret was readable by other local accounts (D080)

### Finding

The launcher started Chromium with `--app=http://127.0.0.1:PORT/#<session secret>:<lang>`. The page took the secret from the fragment and removed it from the address bar, but the secret stayed in the browser's command line for the whole session. On Linux every account can read any process's command line from `/proc/<pid>/cmdline` (unless `/proc` is mounted with `hidepid`), and every local account can connect to the loopback port.

Reproduced at `cdd76e4` in this environment:
- DesMou ran under one account.
- A second, unprivileged account (uid 30033) read the browser's command line, took the port and the 43-character secret, and sent `GET /api/planner` with it: **200** with the private planner. The same request with a wrong value: 403.

So, on a shared Linux machine such as a university lab, another logged-in user could read or change the private planner and layout, or stop DesMou, for as long as it ran. The NativeApp windows behind `DESMOU_NATIVE_WINDOWS=1` already used a one-time ticket, but their claim had no owner check and their ticket could be raced the same way.

### Fix (b3180fe)

- **One-time launch ticket.**
  - The command line carries only `#boot:<ticket>:<lang>`: 256 random bits, valid for 30 s (the launcher waits at most 20 s for readiness).
  - The page sends it once to `POST /api/session-claim` and receives the session secret in the response body. The secret now exists only in the page's memory and the server.
  - The claim also stands for `/api/ready`, so startup keeps one round trip (a first version with a separate claim before `/api/ready` added about 70 ms to `last_asset_to_ready`, §2 measurements).
- **Owner check on Linux** (`desmou/api/peer.py`).
  - A claim is accepted only from a loopback socket that belongs to the same account.
  - Linux lists the owner uid of every TCP socket in `/proc/net/tcp` and `/proc/net/tcp6`; the server finds the row whose local end is the client's address and port and whose remote end is the server socket, and compares the uid.
  - Only addresses, ports and uids are read. If the lookup fails or finds no row, the claim is refused.
  - The same check now guards the NativeApp `/api/window-claim`.
- **Replay is fail-closed.**
  - A second use of a consumed launch ticket stops DesMou, with the message "its one-time launch ticket was used twice …". If another process won the race it loses the session at once; if it replays after the window, DesMou stops instead of running with a leaked ticket.
  - On Linux a claim from another account is refused by the owner check before the replay logic, so another account cannot stop DesMou this way.
  - A second claim of a NativeApp window ticket revokes that window (its token is cleared and the main window reclaims it).
- **What stays:**
  - A plain `#<session>:<lang>` fragment is still read by the page, for test harnesses that navigate over DevTools (Playwright `page.goto`). No command line carries it.
  - The harnesses that start Chromium with `--app` like the launcher (`aux_windows_e2e`, `window_soak`, `native_window_smoke`) now use the ticket path, so they test what ships.
- **Not covered (OPEN):**
  - On Windows and macOS the owner of a TCP peer is not looked up.
  - Whether another standard account can read the browser command line there is not verified here. `tools/launch_ticket_probe.py`, run from a second account, reports it without printing any token (§2 tools).

### Evidence (local, Linux x86_64, Python 3.13, Chrome for Testing 153 under Xvfb)

Second-account check, the same procedure before and after:

| Build | Fragment on the command line | Token as a session | Token as a claim | DesMou |
|---|---|---|---|---|
| `cdd76e4` | `session_in_url`, 43 chars | **200** (`/api/planner`, `/api/status`) | — | keeps running |
| `b3180fe` | `boot`, 64 chars (already used) | 403 | 403 (owner check) | keeps running |

Tests (`tests/test_launch_ticket.py`, 7 tests; `tests/test_native_windows.py` +1):
- one claim, then a replay stops the service; an unknown ticket, the session used as a ticket, or a non-empty body are refused without stopping;
- an expired ticket and a superseded unused ticket are refused without stopping;
- **a claim from a second account**: as root on Linux the test runs the claim in a child process with uid/gid 65534 (`nobody`): 403 for the launch ticket and for a NativeApp window ticket, the server does not stop, and the window still claims afterwards. Mutation check: with the owner check disabled, the same test fails with `200 != 403`. The test is skipped where it cannot switch accounts (non-root, e.g. GitHub runners);
- owner of a real loopback connection; `/proc/net/tcp` and IPv4-mapped `tcp6` rows; a missing or unreadable table refuses on Linux; other platforms are not checked;
- the probe tool's URL classification.

Cost of the owner lookup: p50 181 µs, p95 231 µs per claim (2000 samples; claims only). This container has no `/proc/net/tcp6` (IPv6 off), which the lookup handles.

Startup, production `run.py --smoke-browser`, 20 fresh starts per batch, base and new run alternately (A/B/A/B):

| Batch | spawn → usable p50 / p95 | last asset → ready p50 / p95 | ready → usable p50 |
|---|---|---|---|
| base `cdd76e4`, 1 | 708.6 / 842.9 ms | 65.5 / 103.0 ms | 164.8 ms |
| new, 1 | 697.1 / 781.0 ms | 67.9 / 108.7 ms | 152.4 ms |
| base `cdd76e4`, 2 | 731.0 / 798.3 ms | 61.8 / 83.8 ms | 157.1 ms |
| new, 2 | 676.1 / 820.3 ms | 61.2 / 87.2 ms | 156.2 ms |

No startup cost is measurable; no speedup is claimed either. The first version, with a separate claim before `/api/ready`, measured `last_asset_to_ready` p50 135.2/142.8 ms against 58.7–67.0 ms (2 × 20, not interleaved), which is why the claim now stands for `/api/ready`.

### Tools

`tools/launch_ticket_probe.py`, for a person with a second standard account on Windows, macOS or Linux: run from that account while DesMou runs. It lists Chromium-family processes, counts the command lines it cannot read, and for each DesMou launch URL it finds tries the token once as a session and once as a claim. It prints only kinds, lengths and status codes; from the same account it sends nothing (that would be a real replay). Locally from the second account: `cdd76e4` → `session_in_url`, 200; `b3180fe` → `boot`, 403, 403.

## 3. OPT-030: lifecycle of the separate-window document

Iteration 07 found that most of the page renderer's long-session growth comes with opening and closing a separate window, without PDF views (about 46 KB per window, mostly Oilpan heap capacity). The numbers of every run below are in `docs/evidence/opt030_iteration08.json`. Two experiments here, all local (Chrome for Testing 153, 2 vCPU, headed under Xvfb, closed-state samples after GC and a critical pressure purge, slopes per 100 cycles from cycle 100, one run each unless stated).

### Hypothesis 1, rejected: re-parsing the window's stylesheets

Every response of the server, the static assets included, has `Cache-Control: no-store`. So each separate window fetches `/viewhost.html`, five stylesheets (16 KB) and one script again, and parses them again. Variant B (worktree only, not committed) served every static asset except `/` as `private, max-age=86400, immutable`.

| 4x8 × 300, course views | A1 current (`b3180fe`) | B1 cacheable assets |
|---|---|---|
| Page renderer PSS | +15.4 MB | +14.4 MB |
| blink_gc (series at 100/200/300) | +13.2 MB (22.6/36.0/48.9) | +12.7 MB (22.3/35.5/47.7) |
| live blink_objects | +3.2 MB | +3.3 MB |
| Browser process PSS (malloc) | +17.3 MB (+19.9) | +19.0 MB (+20.0) |
| Total browser PSS | +37.3 MB | +38.6 MB |
| aux open → ready p50 / p95 | 148 / 204 ms | 118 / 168 ms |
| Detach all p50 / p95 | 1075 / 1286 ms | 1003 / 1159 ms |
| Wall time | 421 s | 394 s |

The memory slope does not change, so the stylesheets are not the cause. Caching makes each window open faster (fewer requests: also less pressure on the Windows listen backlog of D072); see §3 repeat below. Proposed as D081, not applied.

### Control arm: Chromium's own cost of a window (new tool)

`tools/aux_lifecycle_probe.py` keeps the same session state (8 course views open in the main window, never moved) and only opens empty separate windows the way the product does: a trusted click runs `window.open('/viewhost.html')`, the page loads with its six sub-resources and pings the main workspace, and the main workspace closes it because no view waits for it. Four windows per cycle, 300 cycles, 1200 windows, 0 blocked.

| Per 100 cycles (400 windows) | Product cycle A1 (4x8) | Empty windows E1 | Share of the product cycle |
|---|---|---|---|
| Page renderer PSS | +15.4 MB (38.6 KB/window) | +7.6 MB (19 KB/window) | about half |
| Page renderer blink_gc | +13.2 MB (33 KB/window) | +3.3 MB (8.3 KB/window) | 25 % |
| Page renderer live blink_objects | +3.2 MB (8.1 KB/window) | +0.53 MB (1.3 KB/window) | 16 % |
| Browser process malloc | +19.9 MB (50 KB/window) | +6.5 MB (16 KB/window) | 33 % |
| `renderer:top_chrome` (sampler PSS) | flat (105/110/102 MB) | +20.7 MB (76/88/118 MB; repeat 70/101/92) | — |

Reading:
- Chromium's window creation and document load account for about a quarter of the page renderer's Oilpan growth and a sixth of its live Blink objects. **About 75 % of the Oilpan growth and 84 % of the live Blink object growth come with what the window does in DesMou**: attaching the window, moving two views into it and back, rendering them there.
- It stays bounded by the reported sizes of Chromium's instrumented heaps (D083; no DesMou retention in the DOM, listeners or the JS heap, as in iteration 07), but it now has a DesMou-side handle: the per-window attach and view moves.
- In the first empty-window run, Chromium's WebUI omnibox-popup renderer (`renderer:top_chrome`) grew by 42 MB over 200 cycles (76/88/118 MB); in the repeat it read 70/101/92 MB, and in the product runs 105/110/102 and 129/104/105 MB. So it fluctuates by tens of MB without DesMou views in those windows, and one run is not a trend; this is the intermittent top-chrome behaviour of iteration 07. D076 would remove that process.

### Check of review R-06: the second renderer process

The role `renderer` holds 2 processes in every sample above. The same product and empty-window arms with the test-only `no_spare` arm (`--disable-features=SpareRendererForSitePerProcess`; `arm_effective` true, one renderer in every sample):

| Per 100 cycles | A1 / A2 (2 renderers) | A no_spare (1) | E1 (2 renderers) | E no_spare (1) |
|---|---|---|---|---|
| Renderer blink_gc | +13.2 / +13.4 MB | +13.0 MB | +3.3 MB | +3.2 MB |
| Renderer live blink_objects | +3.24 / +3.25 MB | +3.24 MB | +0.53 MB | +0.54 MB |
| Renderer PSS | +15.4 / +16.6 MB | +17.8 MB | +7.6 MB | +7.1 MB |
| Browser processes | 12 | 11 | 12 | 11 |

The single page renderer shows the same Oilpan and live-object slopes, so the second renderer (presumably Chromium's spare renderer) carries none of this growth, and the per-window figures below are those of the DesMou page renderer.

### Attach versus view moves (D082)

A third run, 4x4 × 300 with course views (C1: four windows with one view each), separates the window's attach from the number of views moved into it:

| Per 100 cycles | E1 empty windows | C1 4x4 (1 view per window) | A1 4x8 (2 views per window) |
|---|---|---|---|
| Page renderer blink_gc | +3.3 MB | +11.4 MB | +13.2 MB |
| Page renderer live blink_objects | +0.53 MB | +2.76 MB | +3.24 MB |
| Page renderer malloc | +2.4 MB | +5.0 MB | +2.5 MB |
| Page renderer PSS | +7.6 MB | +14.7 MB | +15.4 MB |
| Browser process malloc | +6.5 MB | +18.3 MB | +19.9 MB |
| aux open → ready p50 | — | 154 ms | 148 ms |

Per window opened and closed, page renderer (blink_gc / live Blink objects):
- Chromium's window and document (E1): about 8.3 KB / 1.3 KB;
- **DesMou's attach plus rendering the window's first view: about 20 KB / 5.6 KB** (C1 − E1);
- each further view moved into the window and back: about 4.5 KB / 1.2 KB ((A1 − C1) / one more view per window).

So the largest part is per window, not per view: the attach in `auxAttach()` (a new dock section, seven listeners, a geometry write through `dockChanged()`, a full `render()`) together with the first style, layout and paint of a view in a new document. The live Blink object types are still not identifiable on Chromium 153 (no per-type entries in its detailed dump). A mitigation has to act per window: either do less in a new window document, or not create one per detach (keeping a closed window's document for the next one is a UX change). That stays a hypothesis without a before/after; no change is proposed yet.

### Repeat of A and B (latency of the cacheable-assets variant)

Same protocol, second run of each arm (A2 from the branch, B2 from the variant worktree):

| 4x8 × 300, course views | A1 | A2 | B1 | B2 |
|---|---|---|---|---|
| Renderer blink_gc per 100 cycles | +13.2 MB | +13.4 MB | +12.7 MB | +12.9 MB |
| Renderer live blink_objects | +3.24 MB | +3.25 MB | +3.29 MB | +3.30 MB |
| Renderer PSS | +15.4 MB | +16.6 MB | +14.4 MB | +17.1 MB |
| Browser process malloc | +19.9 MB | +19.7 MB | +20.0 MB | +22.0 MB |
| aux open → ready p50 / p95 | 148 / 204 ms | 137 / 193 ms | 118 / 168 ms | 118 / 172 ms |
| Detach all p50 / p95 | 1075 / 1286 ms | 1002 / 1228 ms | 1003 / 1159 ms | 998 / 1191 ms |

The memory slopes repeat within about 0.2 MB (blink_gc, live objects) and do not depend on caching. With cacheable sub-resources a separate window is ready 19–30 ms sooner at p50 (118/118 vs 148/137 ms) in both repeats; the detach-all difference (998–1003 vs 1002–1075 ms) is not consistent enough to claim. D081 stays PROPOSED: the same-runner CI before/after on Windows/macOS decides.

## 4. A3/A4 status

- Backend authority/security review (checklist item): the NativeApp scoped capability was reviewed in code and by test.
  - It holds: the child token reaches only `window-state`, `window-return`, `window-open`, `pdf-preview` and `pdf-cancel` (POST) and `catalogue` and `window-self` (GET); a document window renders only its own `ref` (403 otherwise); cancel IDs are namespaced per window (`scoped_key`); there are no layout, planner or shutdown writes; the token is revoked on return, close, host exit and now on a ticket replay.
  - Gap found and fixed: the launch credential on the command line (D080, main window and NativeApp ticket).
  - Still OPEN: an independent review, the Windows/macOS owner check (not implemented) and the cross-account readability of the command line there.
- Windows/macOS real desktop startup, scan classes on the portable worker, Windows soak on the final HEAD: defined in CI, not run (§0).
- Planner/editor ownership beyond the single-realm move: unchanged, OPEN (the headed aux test still shows the unsaved planner draft preserved across a move).
- Non-embedded CJK notice (D077): T007.

## 5. Tests and commands (local, Linux x86_64, Python 3.13, Chrome for Testing 153 headed under Xvfb; headless suites use Playwright's headless shell 158)

- `python -m unittest discover -s tests`: **185 tests, 2 skipped, OK** (173 at the base; new: `test_launch_ticket.py` 7, `test_native_windows.py` +2 (ticket replay, every route with a window token), `test_pdf_scan.py` +1 (Type 1 operand counts), `test_memory_infra.py` +2 (failed dump left out, arm effect)). The cross-account test ran (as root) and is mutation-checked.
- `python -m tools.pdf_complex_e2e --fixture scan` (native, after the Type 1 change): checks passed, pages 2–3 pixel-exact, page 1 block error max 0.0284.
- JS suites: discovery, PDF, portable, web globals (980 checks), workspace (61 assertions) pass.
- `python -m tools.browser_e2e`, `raster_cache_e2e`, `sky_e2e`, `windows_e2e`, `docking_e2e`, `pdf_e2e`: pass.
- `xvfb-run -a -s "-screen 0 1920x1200x24" python -m tools.native_window_smoke` (scoped claim with the owner check, distinct OS window, child reaped) and `python -m tools.aux_windows_e2e` (main window through the launch ticket; drag-out/back, Esc, pagehide, unsaved planner draft, popup denial, no credential in the aux URL or storage): pass. They first failed only because `xwininfo` was missing in this container; `x11-utils` was installed, as the CI workflow does.
- `xvfb-run ... python -m tools.window_soak --cycles 20 --cells 1x1,2x4,4x8 --probe`: pass, 0 failed cells, 0 PDF failures.
- `xvfb-run ... python -m tools.startup_benchmark --batches 1 --samples 20`, base and new alternately, twice each (§2).
- OPT-030: `python -m tools.window_soak --cells 4x8 --cycles 300 --views courses --memory-infra` (A1, A2; B1, B2 in a worktree with the variant; with `--arm no_spare` for the R-06 check), `--cells 4x4` (C1), `python -m tools.aux_lifecycle_probe --cycles 300 --memory-infra` (E1, and with `--arm no_spare`). All passed: 0 failed cells, 0 orphans, 0 PDF failures, 0 blocked windows.
- Second-account check: `tools/launch_ticket_probe.py` run as another account against `cdd76e4` and `b3180fe` (§2).
- Privacy: `tools/privacy_check.py --staged` before each commit (exit 0), `--tracked` after (174/0 at b3180fe).

## 6. Independent review of iteration 07 (parallel read-only chat)

At the user's request a second chat reviewed iteration 07 (`7063650`, `cdd76e4` against `20201f3`) read-only, without commits or CI, and wrote its findings to the project doc `claude/DESMOU_ITERATION_08_INDEPENDENT_REVIEW_2026-11-28.md` (28/11/2026). No finding was High. Its local runs at `cdd76e4` (173 tests on Python 3.11, 3.12 and 3.13, JS suites, `--smoke-browser`, the scan fixture with the CI pins) agree with iteration 07. Status of each finding in this iteration:

| ID | Severity | Subject | Status in iteration 08 |
|---|---|---|---|
| R-15 | Medium (pre-existing) | Session secret and window ticket on Chromium's command line | **Fixed: D080** (found independently here, b3180fe) |
| R-01 | Medium | Portable job: informational steps before gating steps within the 12-minute limit | **Fixed**: both informational steps run after every gating step, with their own limits (burst 3 min, measured 79 s; startup 6 min); trigger, job limit and cost unchanged |
| R-03 | Medium | Type 1 charstrings with several pairs per `rlineto` | **Fixed**: one pair per `rlineto`, plus a test that decrypts and parses every Type 1 charstring; N-02 (no Type 2 shortint in Type 1) fixed with it. Native scan fidelity passes; the WASM path runs in CI |
| R-05 | Medium | "Inside the heaps" is not proven by a remainder ≤ 0 | **Reworded** (D083): "bounded by the reported heap sizes"; effective sizes from ownership edges OPEN |
| R-06 | Medium | Role `renderer` is 2 processes | **Confirmed** in this iteration's data (2 in every sample); D083; checked with the `no_spare` arm (§3) |
| R-07 | Medium | No raw or summary evidence kept | Partly: a numbers-only summary of every run of §3 (slopes, series, process counts, latencies) is committed at `docs/evidence/opt030_iteration08.json`; incremental soak output OPEN |
| R-08 | Low | Slopes from 3 points of one run | Partly: A and B repeated (§3); E and C single runs; noted |
| R-09, N-04 | Low, Nit | Arithmetic of iteration 07 | **Corrected** (D083, iteration 07 corrections) |
| R-10 | Low | Timer vs window count for the extra processes | **Reworded** (D083): hypothesis until the idle probe |
| R-11 | Low | `no_webui_omnibox` arm could be silently ignored | **Fixed**: `arm_effective` per run (no top-chrome renderer / one renderer); an ineffective arm is recorded as a failed cell with its data kept, and the run exits 1 |
| R-12 | Low | One failed dump discards the whole memory trend | **Fixed**: the trend uses the samples that have a dump and lists the failed ones (`memory_infra_failed_samples`) |
| R-16 | Low | Child-scope negative tests per route | **Fixed**: table-driven test of every GET/POST route with a course and a document window token (403), own-document PDF scope and `window-open` as a request to the main window |
| R-02 | Low | D079 holds only on this branch | **Clarified** (D084) |
| R-17 | Low | Checklist "keep docked" vs D064 | **Reworded** in the checklist (iteration 08 entry) |
| R-04 | Low | No committed decoder-side check of the T.6/JBIG2 streams | OPEN |
| R-13, R-14 | Low | smaps outside the harness tree; startup benchmark data root on macOS / per-user Chrome on Windows | OPEN |
| R-18 | Low/Medium | No crash recovery of planner drafts; untested close/pending/confirm/reload cases | OPEN (user decision on crash-safe private drafts) |
| N-01, N-03 | Nit | Subr 3 is a plain `return`; free xref entries not linked | OPEN (harmless) |

The review also relayed a user request from that chat, verified in its transcript: show the course list configured by year, only favourites, and so on. It is recorded as **R57** in `DESMOU_REQUIREMENTS.md` (plan only; open question whether "year" means year of study or academic year).

## Limitations / OPEN

- **CI PENDING** (§0): the exact-HEAD certification is one manual run of the three acceptance workflows after the 1/12 reset (about $1). Until then everything here is local evidence.
- D080 on Windows/macOS: no owner check of the TCP peer; command-line readability by another account unverified (`tools/launch_ticket_probe.py`).
- Physical M0–M16: no results.
- OPT-030: D076 and D081 proposed, not applied (they need the same-runner CI before/after on Windows/macOS); the per-window attach cost (D082) has no mitigation yet; the top-chrome growth is intermittent.
- Intermittent Windows portable failure: not recurred; OPEN.
- Planner/editor ownership beyond the single-realm move: OPEN.
