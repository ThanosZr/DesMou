# T006-A iteration 09 — OPT-030 attach path, review fixes R-04/R-07/R-13/R-14/R-19, contribution relay (R58) (2026-11-28)

Model: Opus (SOL/Opus alternate per chat; same rules, roadmap and gates). One task, no subagents. Branch `lab-desmou-0.6.0-shell`, package **0.5.0** (no bump). No main, upstream (`ece-ntua-exam-solutions/Problems-Solutions`) or `ThanosZr/power-control-lab` writes. Commits use the owner identity, unsigned, without co-author or session trailers (D069).

## Verified base

Live before changes: repository private, main `0f77d8c06d4b4d646ff83aba944a49a44c3ed593`, branch HEAD `4cb4f7ea14377d3e4c1b8af45d9da03de0c320f8` (tree `e9e60cfc3736c5a34641cf4ea0de7d3de15a8e3d`), as in the iteration 08 handoff. All six workflows are `workflow_dispatch` only; `4cb4f7e` has 0 runs; the repository has 0 issues.

Iteration commits:
- `861cb27`: review fixes R-04/R-07/R-13/R-14/R-19, the relay source (`relay/desmou-submit/`), CI steps
- the commit with this report, the OPT-030 evidence summary and the documentation

## 0. CI: PENDING (D079)

No workflow was run. It is 28/11/2026, before the 1/12 reset of the private repository's included Actions allowance, which November had already used up (D078). Expected cost of the certification on the final HEAD after 1/12: about $1 (Foundation, Portable WASM and Desktop browser; the new root step of R-19 adds a few seconds to the two Linux Foundation jobs), plus about $0.5 for `memory-attribution.yml` if wanted. 0 runs exist for any commit after `20201f3`.

## 1. Physical M0–M16 and probes

No results were received: none in Git, the project documents, the repository issues (0) or the project's earlier chats; no `tools/launch_ticket_probe.py` output from a second account on Windows/macOS either. Every case stays **OPEN**; the results log in `DESMOU_R49_MANUAL_TEST_SCRIPT.md` has an iteration 09 entry.

## 2. Review fixes

### R-04: decoder-side checks of the scan streams

`tests/test_pdf_scan.py` now checks the encoders from the decoder side, with decoders that share no code with `tools/pdf_scan_fixture.py`:
- `MQDecoder`, written from T.88 Annex E (INITDEC, BYTEIN with the 0xFF bit-stuffing rule, DECODE with the conditional exchange, RENORMD) with its own copy of Table E.1, reads the 30 bytes of the Annex H.2 test sequence back to the 32 input bytes.
- A generic-region template 0 decoder (Figure 3 context of 16 pixels, AT pixels from the region segment) decodes the arithmetic JBIG2 page (480×640) to the source bitmap, every pixel, after walking the segment headers itself.
- With libtiff through Pillow (the browser CI jobs install Pillow 12.3.0; skipped where it is absent, as in Foundation): the CCITT G4 page (2480×3508), the MMR payload of the JBIG2 page (1240×1754) and a 2624-pixel-wide ladder that uses every terminating code (1–63) and every make-up code (64–1728 and the extended 1792–2560) of both colours, each wrapped in a minimal TIFF (Compression 4, WhiteIsZero), decode to the source bitmap.

The pdfium pixel check stays as the separate placement check. Mutation check (scratch copies of the fixture, one change each): swapping the black make-up codes of 128 and 192, swapping the VR2 and VL2 codes, or a wrong white make-up code for 1728 makes the libtiff tests fail (3, 2 and 1 failures), and shifting one row of the template 0 context makes the generic-region decoder test fail; the encoder-side tests of iteration 07 missed three of the four.

### R-13: dump processes outside the harness tree

`tools/memory_infra.py` labels a dump PID that is not in the browser process tree `unmatched:<trace name>`, never reads `/proc/<pid>/smaps` for it, and `window_soak` records `unmatched_processes` per sample. A matched PID keeps its switch-based role (`renderer:top_chrome` etc.). Checked in the killed soak of R-07 below (0 unmatched in every sample); the §3 runs used the base tool of their worktrees and did not record it.

### R-07: incremental soak output

`tools/window_soak.py` rewrites `--out` atomically (`.part` + `os.replace`) after cycle 0, after every sample and after every cell; while a cell runs the report carries `running_cell` with its samples so far, and a failed cell keeps them (`samples_before_failure`). Checked: a 60-cycle 2x4 soak with `--memory-infra` killed with SIGKILL after its third sample left a valid report with `running_cell` and the three samples (each with `unmatched_processes: 0`), and no `.part` file.

### R-14: data root of the startup benchmark (D085)

`run.py --smoke-browser` reads `DESMOU_SMOKE_DATA_ROOT` (an existing absolute directory) as its data root; a normal launch ignores it. `tools/startup_benchmark.py` (and `startup_cold_probe`, which uses it) now gives every sample a fresh root through it on Linux, Windows and macOS and no longer overrides `XDG_DATA_HOME`/`LOCALAPPDATA`: on Windows that override hid a per-user Chrome from the browser discovery, and on macOS the samples read and wrote the account's private data root. `fresh_data_roots` is now true on every platform. Checked locally: `--smoke-browser` with and without the variable passes, a relative value exits 2 with its message, and `startup_benchmark --batches 1 --samples 5` passes (p50 846 ms, indicative). Not checked on Windows/macOS (CI).

### R-19: the other-account claim of D080 runs on CI

The Foundation workflow has a last Linux step that runs `tests.test_launch_ticket` as root (`sudo -E env "PATH=$PATH"`), so `test_another_local_account_cannot_claim` runs on the runner instead of being skipped. Checked locally the way the runner works: as an unprivileged account with passwordless sudo, the plain unit run skips the test (1 skip) and the step runs it (7 tests, OK).

### Other review items

| ID | Status in iteration 09 |
|---|---|
| R-04, R-07, R-13, R-14, R-19 | **Fixed** (above) |
| R-21 | Design recorded, not implemented: **D086** (Windows `GetExtendedTcpTable` → owning PID → token user SID; macOS libproc socket info of the account's own processes; refuse on any failure). Not implemented because a wrong lookup would refuse every claim and DesMou would not start on that platform, and no Windows/macOS run is possible before the 1/12 CI reset |
| R-22 | Done in iteration 08 (D080 in the decisions, testing and checklist documents) |
| R-20 | OPEN (trade-off): `launchSession` retries the claim on a network error; if a processed claim's response were lost, the retry is a replay and DesMou stops with the security message. Same account only on Linux; not changed here |
| R-18 | OPEN, waiting for the user's decision on crash-safe private planner drafts |
| N-05 | OPEN (one manual check of `--browser` tab mode history) |
| N-01, N-03 | OPEN (harmless) |

## 3. OPT-030: the attach path of a separate window

Question from iteration 08 (D082): per separate window opened and closed, the page renderer keeps about 20 KB of Oilpan capacity (blink_gc) and 5.6 KB of live Blink objects that come with DesMou's attach and the first view, apart from Chromium's own 8.3 / 1.3 KB per window. Which step of `auxAttach()` (web/windows.js) carries it?

Protocol (local Linux x86_64, 2 vCPU, Chrome for Testing 153 headed under Xvfb): `python -m tools.window_soak --cells 4x4|4x8 --cycles 300 --views courses --memory-infra`, 4 separate windows per cycle with one (4x4) or two (4x8) course views each, closed-state samples after GC and a critical pressure purge at cycles 100/200/300 (slopes per 100 cycles from 3 points, review R-08). Each variant is a local worktree of `4cb4f7e` with one change in `auxAttach()`, never committed:
- v1 `no_listeners`: without the keydown, focus, resize, blur, pointermove and pointerdown listeners (pagehide kept, so the close still returns the views).
- v2 `no_geometry_write`: without the attach-time `auxSaveGeometry(host)` (which leads to `dockChanged` and a layout write).
- v3 `targeted_render`: instead of the full `render()` (every group of every window, the main window's toolbar, empty-dock notice and focus restoration), only `dockRenderGroup` for the new window's active view, then `windowsRenderTitles()` and `windowMenuUpdate()`.
- v4 `all`: v1 + v2 + v3.

The first batch ran the base first and last (drift check: +11.6 then +11.5); the second batch repeated v3 at 4x4 and ran 4x8 for base (twice), v3 (twice) and v4. Every run passed: 0 failed cells, 0 orphan pages/hosts/PDF workers/OS windows, 0 PDF failures, 0 failed memory dumps, DOM nodes and listeners flat, 2 processes in the role `renderer` in every sample (R-06). Slopes in MB per 100 cycles (KiB/1000, as in iteration 08):

| Cell | Run | Page renderer blink_gc | live Blink objects | renderer malloc | browser malloc | total PSS | aux open → ready p50 | detach all p50 / p95 | orphans | failed dumps |
|---|---|---|---|---|---|---|---|---|---|---|
| 4x4 | v0_base-1 | +11.6 | +2.74 | +5.0 | +20.4 | +34.3 | 153 ms | 1004 / 1143 ms | 0 | 0 |
| 4x4 | v0_base-2 | +11.5 | +2.74 | +6.2 | +19.3 | +49.4 | 163 ms | 1054 / 1196 ms | 0 | 0 |
| 4x4 | v1_no_listeners-1 | +11.6 | +2.74 | +5.1 | +20.5 | +36.7 | 163 ms | 1055 / 1328 ms | 0 | 0 |
| 4x4 | v2_no_geometry_write-1 | +11.6 | +2.73 | +3.8 | +18.4 | +34.4 | 179 ms | 1148 / 1350 ms | 0 | 0 |
| 4x4 | v3_targeted_render-1 | +9.9 | +2.31 | +8.0 | +19.1 | +41.0 | 163 ms | 1038 / 1234 ms | 0 | 0 |
| 4x4 | v3_targeted_render-2 | +9.7 | +2.33 | +6.2 | +19.3 | +45.3 | 157 ms | 989 / 1104 ms | 0 | 0 |
| 4x4 | v4_all-1 | +10.0 | +2.33 | +3.8 | +17.0 | +30.6 | 171 ms | 1076 / 1240 ms | 0 | 0 |
| 4x8 | v0_base-1 | +13.4 | +3.24 | +1.9 | +22.9 | +47.9 | 160 ms | 1141 / 1305 ms | 0 | 0 |
| 4x8 | v0_base-2 | +13.3 | +3.25 | +7.0 | +21.6 | +45.6 | 161 ms | 1158 / 1306 ms | 0 | 0 |
| 4x8 | v3_targeted_render-1 | +12.0 | +2.84 | +7.6 | +20.3 | +35.2 | 159 ms | 1122 / 1276 ms | 0 | 0 |
| 4x8 | v3_targeted_render-2 | +12.1 | +2.83 | +5.4 | +21.1 | +48.5 | 156 ms | 1102 / 1229 ms | 0 | 0 |
| 4x8 | v4_all-1 | +11.9 | +2.84 | +5.0 | +20.4 | +48.7 | 160 ms | 1111 / 1280 ms | 0 | 0 |

Findings:
- Only the full `render()` at attach costs measurably. Targeted render: blink_gc −1.7 MB per 100 cycles at 4x4 (about −4.3 KB per window, −15%) and −1.3 MB at 4x8 (about −3.3 KB, −10%); live Blink objects −0.42 and −0.41 MB (about −1.0 KB per window). The repeats agree within 0.2 MB; the base runs reproduce iteration 08 (C1 +11.4 at 4x4, A1/A2 +13.2/+13.4 at 4x8).
- The six listeners and the attach-time geometry write: no measurable effect (+11.6 against +11.5/+11.6). v4 equals v3.
- No measurable change in aux open → ready (p50 153–179 ms in all runs), detach-all, renderer or browser malloc, or total PSS: their run-to-run spread (for example total PSS +34 and +49 MB in two base runs) is larger than any difference.
- So of DesMou's about 20 KB per window (4x4), about 4 KB is the full re-render at attach and about 16 KB comes with the view itself in the new document (its moved DOM rendered there), not with the attach bookkeeping. Proposed as **D087** (targeted render at attach), **not applied**: it changes window behaviour, so like D076/D081 it needs the same-runner CI before/after on Windows/macOS. Correctness of the variant locally: `aux_windows_e2e` (headed: drag-out/back, Esc, pagehide, unsaved planner draft, popup denial, no credential in the aux URL or storage), `windows_e2e` (saved-window reopen, popup-denied fallback, moved-not-copied) and `browser_e2e` pass.

Evidence: `docs/evidence/opt030_iteration09.json` (numbers only: slopes, series, process counts, latencies of every run). Next measurement: what the view costs in the new document (an arm that moves an empty panel versus the course view, and re-creating versus adopting the view's DOM), and the D076/D081/D087 before/after on CI's current Chrome (`memory-attribution.yml`).

## 4. Contribution without a GitHub account (R58, D088)

USER question in this chat: can someone without a GitHub account upload? After the options were set out (package to a maintainer as in R37, a relay service, the forum, a shared token), the user chose a relay on Cloudflare Workers. Recorded as **R58** (PROPOSED, plan only) and **D088** (USER). A write token shipped inside DesMou was rejected: anyone could extract it and write or spam in the account's name, whatever its branch restrictions (a fine-grained token cannot be limited to one branch). The relay component `desmou-submit` (Cloudflare Worker) was built and tested locally, first delivered to the user as an archive and then, at the user's request (07:49, D089), committed under `relay/desmou-submit/`; it is not deployed and nothing in DesMou imports or calls it. To keep the privacy gate meaningful for it, `relay` became an allowed root with the same rules and `node_modules`/`.wrangler` denied names (tested), the configuration is `wrangler.json` and the tests build their throw-away key's PEM armour at run time; Foundation runs its 6 tests (`node --test`, no install, no network). Its design: strict validation of a `desmou-submission-v1` package, rate limit per client address, a GitHub App installation token limited to one sandbox repository, one branch and one pull request per submission, never a merge, no author identity recorded. Open decisions before any user sees it are listed in R58.

## 5. A3/A4 status

- Backend authority/security review: unchanged from iteration 08; the Windows/macOS owner check is a design (D086), the cross-account readability of the command line there is unmeasured.
- Windows/macOS real desktop startup, scan classes on the portable worker, Windows soak on the final HEAD: defined in CI, not run (§0).
- Planner/editor ownership beyond the single-realm move: OPEN (R-18 waits for the user).
- OPT-030: §3; D076 and D081 still proposed, not applied (they need the same-runner CI before/after on Windows/macOS).

## 6. Tests and commands

Local, Linux x86_64, Chrome for Testing 153 headed under Xvfb; headless suites use Playwright's headless shell 158.
- `python -m unittest discover -s tests`: Python 3.13.18 (with psutil, Pillow 12.3.0 and libtiff, pypdfium2, Playwright; as root, so the cross-account test runs): **195 tests, 2 skipped, OK** (185 at the base; new: `test_pdf_scan.py` +5, `test_memory_infra.py` +3, `test_foundation.py` +2). Python 3.12.3 and 3.11.18 without those packages (as in Foundation): **195, 17 skipped, OK** each.
- `tests.test_launch_ticket` as an unprivileged account with passwordless sudo, the way the new CI step works: plain run 1 skip; with `sudo -E env "PATH=$PATH"` 7 tests OK, the other-account claim included.
- JS: `node --check` of the 8 web scripts; discovery (200 courses / 5000 exams, p95 6.6 ms), PDF viewer, web globals (980 checks), portable (20 cases), workspace (61 assertions): pass.
- Relay: `node --test` in `relay/desmou-submit/` (Node 22.23.5): 6 tests pass; it uses only APIs present in Node 20 (`engines >=20`); it was not run on Node 20 here.
- `python run.py --status`, `--version`, `--status --lang el`, `python -m desmou --version`, `compileall`: pass. `xvfb-run -a python run.py --smoke-browser`: pass (also with `DESMOU_SMOKE_DATA_ROOT`; a relative value exits 2).
- `xvfb-run -a python -m tools.startup_benchmark --batches 1 --samples 5`: pass (§2).
- OPT-030 (§3): 12 soak runs of 300 cycles, all passed; the v3 variant also passed `aux_windows_e2e`, `windows_e2e` and `browser_e2e`.
- R-07 integration: a soak killed mid-run kept its samples (§2). R-04 mutation check (§2).
- Privacy: `tools/privacy_check.py --staged` before each commit (exit 0), `--tracked` after (results in the handoff).

## 7. Questions for the user

- R57: does "year" mean the year of study (semesters 1–2 → 1st year, and so on) or the academic year / year of the exam? And is R57 placed in T006-B (UX) or T007?
- R-18: should planner drafts be saved crash-safe in the private store (local only, classified private)?
- R58: where the relay's code is kept, the sandbox repository, moderation, and the license of submissions (CC-BY-SA-4.0 proposed).

## Limitations / OPEN

- **CI PENDING** (§0): the exact-HEAD certification is one manual run of the three acceptance workflows after the 1/12 reset (about $1). Until then everything here is local evidence.
- D080 on Windows/macOS: no owner check of the TCP peer (D086 design only); command-line readability by another account unverified.
- Physical M0–M16: no results.
- OPT-030: see §3; D076, D081 and D087 proposed, not applied.
- Intermittent Windows portable failure: not recurred; OPEN.
- Planner/editor ownership beyond the single-realm move: OPEN.
- No T006-B.
