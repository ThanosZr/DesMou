# T006-A3/A4, R49 handoff and initial R50 discovery candidate (2026-11-27)

Base: `8ca08c122b3b8620ed99e6c0b96f25545b951717`, tree `26a82efd78e09820e0746689df9cc301893768e0`. Private ThanosZr/M-DesMou and actual branch equivalence verified. Direct clone required unavailable authentication; all 139 UTF-8 remote blobs were reconstructed through the authorized connector and the local Git tree exactly matched the base. All eight requested CI jobs confirmed success with exact checkout SHA, 139 files/0 privacy rejections; Foundation 45936879630 (4/4, 130 tests each), Browser 45936879581 (1/1), Portable WASM 45936879613 (3/3). No main/upstream write, deployment, new account, source archive import or release bump.

## Exact-base evidence and interpretation

| Metric | Linux | macOS ARM64 | Windows |
|---|---:|---:|---:|
| 12 real browser page-to-decoded-double-RAF p95 (ms) | 150.10 | 498.00 | 417.30 |
| Direct cancellation to real child reap (ms) | 16.29 | 54.53 | 22.40 |
| UI cancellation to recovery (ms) | 397.98 | 502.66 | 396.70 |
| Six cold authenticated raster HTTP p95 (ms) | 101.90 | 905.48 | 3884.10 |
| 24 warm authenticated raster HTTP p95 (ms) | 2.14 | 1.00 | 2.35 |
| WASM fresh compile + raster median (ms) | 3827.84 | 1266.40 | 3361.21 |
| WASM already-compiled fresh-store raster median (ms) | 37.64 | 27.96 | 30.61 |

Portable WASM all three probes returned identical rasters and passed boundary probes; Windows/macOS real integrated backend/browser, Linux native renderer/browser, both worker slots reclaimed; all three prototype popup steps passed. Linux X11 identified distinct app-mode OS child window and reaped it without closing main. No physical drag, multi-monitor, DPI or native macOS/Windows identity certified.

Linux 20/20 app-window fresh starts: process-to-ready p50 685.16/p95 766.16/max 11218.06 ms. Spawn-to-usable p50 632.95/p95 713.97/max 11162.12 ms. First start dominates max; spawn-to-first-document 10066.33 ms (90% of spawn-to-usable), document-to-last-asset admission 465.83 ms, last-asset-to-ready 329.81 ms, ready-to-usable 300.15 ms. Normal 19 samples remain under 767 ms process-to-ready. This localizes the outlier to before initial document admission but does not establish whether Chromium startup, OS I/O, runner scheduling or other factors caused it. Do not hide max or widen deadlines. Repeated same-runner cold/warm profiling remains open.

Linux stress, 100 requests / 32 distinct synthetic files / two workers: render p50 108.47, p95 122.12, max 138.22 ms; queue p95 5187.25 ms; e2e p95 5294.78 ms; ten cancellation submissions p95 31.76 ms; parent/child peak RSS 16408/32828 KiB. Queue dominates burst latency; do not drop valid requests or increase the two-slot budget without measured correctness improvements. Cross-runner results not controlled speedup measurements.

## Candidate implementation (same branch)

- R49: `NativeWindows.request_return` adds an authenticated main-to-owner request. Child flushes its final filters/page/zoom/geometry through existing scoped return endpoint; server atomically revokes owner/claim and marks closed, then main reclaims and closes host. Drag/drop carries validated opaque transfer ID; destination held in main while acknowledgement pending. If no acknowledgement, show failure/keep view separate, not premature forced close. Child state updates coalesce to one in-flight request and retry latest on failure, avoid unbounded promise and overlapping poll buildup. Planner/editor remains docked (no dirty-state safety claim). Explicit close/crash may recover last acknowledged state only; remains part of physical acceptance.
- R50 initial shell slice: `web/discovery.js` provides a bilingual keyboard-accessible modal on Ctrl+K, local course/alias and schedule observation search, four bundled help topics, kind filtering, capped query and displayed result count. Typed routes re-resolve opaque course/observation IDs and snapshot revision; stale/unknown targets fail closed. Exam observation navigates to real course and year/period filter, not an invented exam paper. No private planner records in result scope, network calls, arbitrary URLs/commands or new runtime. Help documents study workflow, planned two-review Git contribution, private planner and PDF. Full artifact/tools/document index, FTS, source provenance/ranking, contextual study progress, Navigator and community adapters are later phased requirements (R50–R55); this is not their full implementation. Both user bot ZIPs remain indicative references and are not copied, executed or connected.

## Local tests and limits

- Linux Python 3.12.14: 131/131 Python tests, compileall, JS syntax, 20 portable JS cases, PDF/DOM contract passed. Registry tests use real authenticated loopback plus mocked host; 100 mock lifecycle cycles, four-window maximum and final state transfer, explicitly not 100 actual OS detach cycles.
- Node `tests/test_discovery_js.js`: accents/aliases, distinct same-title course IDs, typed exam routing, stale and absent IDs, private field exclusion, guide offline and unknown kind denial. 200 synthetic courses / 5000 exam observations / 25 queries, capped 60 results, local p50 7.13/p95 16.93/max 24.78 ms (query logic only, not paint). No speedup comparison. Add realistic browser route-to-paint and mixed-job tests; optional FTS/semantic work remains deferred.
- Actual Linux local `python -m tools.pdf_stress`: 100 requests/32 documents, service p50 94.84/p95 121.70/max 124.04 ms; queue p95 4643.51 ms, e2e p95 4734.51 ms; cancellation p95 31.18 ms; parent/child peak RSS 13184/110132 KiB. Different environment than CI; no controlled improvement claimed.
- Local headed Chromium unavailable (wrapper missing underlying binary, no DISPLAY/Xvfb; Playwright Chromium binary absent), Wasmtime not installed. CI adds real native child return acknowledgement to existing headed Linux smoke and actual discovery browser routes. Await exact new CI; physical tests remain OPEN and require appropriate multi-display desktops. No false completion of T006-A or next T006-B/C/D/E. Keep 0.5.0.

Next: certify exact new branch HEAD; run physical Windows/macOS/Linux drag-out, re-dock, focus/Escape, monitor geometry/clamp and startup; active PDF cancellation on native close/re-dock and editor/planner dirty transfer; complex PDF fidelity and multi-window stress. Keep all detailed gates in DESMOU_T006_ACCEPTANCE_CHECKLIST.md. After real A3/A4/R49 exit, continue T006-B/C/D, then subsequent authorized tasks and R50–R55 as specified. No external Discord/Forum/AI provider connection or Mplas write without separate approval.
## Exact first iteration candidate and keyboard correction
Candidate `05e7777985843c314292af50d3e9f36dc9808c0f`, tree `523346922bca24b960524ff64d40cb93fa03c51a`: Foundation 45938969709 4/4, privacy 142/0; Linux Browser 45938969604 failed in the new docking keyboard acceptance because the populated search input consumed Escape and left the modal open. Actual catalogue/planner/discovery route and restart succeeded with 300 courses / 1815 observations. Explicitly handle Escape at the dialog boundary before the browser's native search-clear default; keep the existing regression assertion. Re-run all required workflows on corrected HEAD. Portable 45938969636 incomplete at this correction checkpoint. No gate waived.
