# DesMou · PCL engine & GUI reference map · v0.4

Source: uploaded `power-control-lab-main.zip`, not verified as current remote main. SHA-256: b6124c16537931ec22509b9526a3d1143d7e415d608244e590afadde8e53d44d. Read-only selective source inspection, not full audit or benchmark. PCL PolyForm Noncommercial 1.0.0; patterns only pending licence approval.

| PCL source | Observed pattern | DesMou mapping / limit |
|---|---|---|
| engine/appwin.py, run.py, tests/test_appwin.py | stdlib detection Windows/macOS/PATH, Chromium --app, profile, browser fallback, local HTTP | desmou launcher with separate profile, readiness/auth/shutdown; no bundled Chromium at first |
| web/studio/pool.js | bounded worker count up to 8, queue, one job/worker, ordered Promise.all, failure/stop handling | shared scheduler, lazy bounded CPU/IO pools with priority, actual resource budget, no literal fixed 8; review request correlation, fairness, recovery |
| web/studio/sim_worker.js | `{id,q}` → `{id,out/error}`, lazy Pyodide only if needed | typed envelopes, revisions, explicit errors, lazy heavy deps; no Pyodide needed initially |
| web/studio/live_worker.js, live.js | separate live computation/render, epoch, batched updates, shared buffers and Atomics | revision/epoch guard, coalesced updates, render-only UI; no busy spin/shared memory unless proven necessary |
| web/studio/study_worker.js, scenario_worker.js, split_worker.js, console_worker.js | distinct background tasks by workload | logical job kinds in shared scheduler; not permanent process per tool |
| web/studio/winframe.js, dock.js, panels.js | app panels, window layout and docking | internal tabs/docks, focus, resize, lazy mounting, state restoration, no external origin privileges |
| tests/ui/perf_flow.js, speed_flow.js, dock_flow.js, window_flow.js | repeatable UI scenarios | latency baseline under real workloads, windows/docks regression; inspect full flow at T006 |
| docs/ARCHITECTURE.md, tools/codemap.py, tools/api_surface.py | source map and public API regression check | generated map + versioned API contracts, check in CI |
| tools/test_shards.py, .github/workflows/ci.yml | quick checks, 6 test shards, completeness check, UI and packaging | minimal early CI; shard only when measurement warrants; no missing/duplicated tests |

Priority: T002 launcher and job runtime; T004 storage; T005 sync; T006 workspace; T007 compile/PDF; T012 audit. PCL GUI performance targets or solver benchmarks are not DesMou results. No runtime port before licence/security review. Review latest relevant source at each task if needed; do not expand scope to PCL changes.

## T001 live reference
Remote PCL main 7ec7a374109dd6c0d77e44e34c3a2ce77e4c546b; selected launcher, server, pool/workers, dock/winframe, codemap, test sharding and CI read. See DESMOU_T001_BASELINE.md for observed patterns and limitations. No source copied, no performance measurements.

## Iteration 04 live reference (read-only)
`ThanosZr/power-control-lab` main `5313b9029607985183dac39165202bdfae60177e`: `web/studio/dock.js` (pure group model with places main/left/right/bottom/float/screen, anchors, edge/centre/title drop zones, named layouts, second-screen window), `winframe.js` (8-direction resize, move by title, maximize by double click), `screen.js` (second-screen window that hands itself to the page; polls the opener every 250 ms). DesMou reimplemented the interaction pattern in its own code (layout v4, D064); no PCL source copied (PolyForm Noncommercial 1.0.0). Differences: DesMou persists layouts in its private revisioned store, validates them server-side, opens real OS windows by drag-out, and replaces the 250 ms hello polling with a one-shot ready call.
