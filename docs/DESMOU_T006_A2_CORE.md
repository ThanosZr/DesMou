# T006-A2 — internal planner core checkpoint (partial)

Base A1: 0f77d8c06d4b4d646ff83aba944a49a44c3ed593, tree 5960477e769669e64e6970ae9e223f9a36ba1037, foundation run 45848633868 (four successful jobs, 72 Python tests and 74 privacy-scanned files per job; actual Chromium readiness in both Linux jobs). Main remains that A1 commit. This extends the existing T006-A plan; no new roadmap or version bump.

## Implemented scope

`desmou/library/planner.py` is a private domain service over the existing revisioned Library, not a second database. Course and exam selections derive their identity and evidence from the validated catalogue objects; personal exam overrides do not modify source evidence. A stale selection can be deselected offline. Schedule projection shows unknown times, current/changed/missing observations, same-day and consecutive-day warnings without double-counting observations of the same exam family. Cold-start recommendations use actual artifacts of selected courses only; no synthetic catalogue in production, no invented ratings or availability. Generic edits delegate to the existing strict record schema and expected-revision checks. No new network calls, dependencies or publication path.

## Evidence and limits

Local targeted pure projection tests: `python -m unittest discover -s tests -p test_planner_projection.py -v` (8 tests). Local direct clone failed with DNS error; the existing complete private repository and browser application could not be checked out in this runtime. `tests/test_planner_storage.py` adds two real SQLite integration tests to the existing full CI suite; not executed locally in the isolated projection checkout. Actual repository privacy checker (blob 7d25b4757bbd96c8c4d1df33c48185086f94bb1a) run on the outbound files; no private material, third-party code or production data copied. Exact checkpoint HEAD/CI evidence belongs in handoff.

This is not complete A2: the authenticated local planner API, usable EL/EN planner GUI, live validated-cache selection and whole-app persistence checks remain. A3 and A4 remain open. Do not bump package version from 0.5.0 or begin T006-B/C/D, Mobile Lite, calendar, Forum, deployment or main merge until T006-A is certified.

## Optimization register supplement (OPEN, not measured)

- OPT-015/026: `planner.course_value`, `exam_value`, `recommendations`: profile actual validated cache and synthetic 300/2k/20k courses/artifacts; index observations by stable ID, measure p50/p95 and peak allocation, preserve source evidence and deterministic order, unknown ratings and empty results. Course source-list limit (100) is explicit; review a bounded evidence selection policy before broad production integration. No silent truncation. Opus/Fable.
- OPT-006/025: PCL reference main 24afaa7cac399ce3b57578041fa2e58fc4ca4eaa, read-only `web/studio/dock.js` and `winframe.js`: pure layout model separate from DOM; move existing panel nodes rather than duplicate listeners; coalesce pointer resize with animation frames; validate restored layout. DesMou should retain independent view IDs, page/zoom, keyboard alternatives and no stale resources. Benchmark 100 open/close/resize cycles, p95 input-to-paint and retained memory. No PCL code copied; no speedup claimed. Opus/Fable.
