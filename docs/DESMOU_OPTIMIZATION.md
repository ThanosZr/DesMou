# DesMou · Optimization & independent review register · v0.4

All entries are OPEN hypotheses/design review candidates, not measured bottlenecks. SOL/Opus/Fable indicates suggested reviewer only; use available model and user authorization. No automatic switch/subagent. Performance improvements must preserve correctness, privacy and maintainability. Each task adds concrete actual file/symbol and SHA once implemented, plus benchmark command, dataset, environment and before/after results. If no candidate found, record scope reviewed and why. Do not defer correctness/security bugs as optional optimization.

| ID / task | Candidate | Measurement / invariant | Suggested review |
|---|---|---|---|
| OPT-001 T002 | Chromium app startup, backend readiness, profile and lazy init | Cold/warm first usable window, peak RSS, no orphan process, secure fallback | SOL |
| OPT-002 T002 | Scheduler queue/concurrency, coalescing, cancellation and fairness | p95 UI latency under mixed jobs, queue wait, cancellation and shutdown; terminal states exact | SOL/Opus |
| OPT-003 T003 | Unicode normalization, indexed search, result virtualization | p95 query for 200/2k/20k records, exact remote paths and no false merge | SOL |
| OPT-004 T004 | SQLite transactions/indexes, cache budget, single writer, backup | query/write latency, disk/RAM, crash/restore integrity | Opus |
| OPT-005 T005 | Incremental GitHub sync, conditional requests, dedup, retries and concurrency | request count/bytes and sync p95, hash correctness, no overwrites, rate limits | SOL/Opus |
| OPT-006 T006 | Dock/resize/tab lifecycle, incremental DOM, lazy panels, render invalidation | p95 event-to-paint, long tasks, repeated tabs memory; no focus/state loss | Opus/Fable |
| OPT-007 T007 | Markdown/PDF preview, page virtualization, cache and source map | render p95, memory/CPU, accurate equations and navigation | SOL/Opus |
| OPT-008 T007 | LaTeX compiler incremental passes/BibTeX, per-document state, cancellation, cache | cold/warm compile on fixed TeX fixture; same valid PDF semantic content, no stale outputs; audit Compiler._compile/_run/stop/source_stamp from source | Opus/Fable |
| OPT-009 T007 | Optional OCR model lazy-load, crop and batch, CPU/GPU selection only when justified | accuracy on authorized/synthetic samples, throughput/memory; no false accuracy claims | Fable/Opus |
| OPT-010 T009/T010 | PR outbox idempotency, conflict handling and trusted review enforcement | latency and failure/retry cases; no unauthorized write or approval bypass | Opus/Fable |
| OPT-011 T011 | Forum integration origin isolation, bookmarks and network lifecycle | no local privileged API exposure, lawful and permitted integration, clear fallback | Opus |
| OPT-012 T012 | End-to-end memory leak, worker/resource contention and long sessions | mixed workload traces, peak/steady RAM, p95 response, no deadlock | Fable/Opus |
| OPT-013 T012/T014 | Dependency footprint, CI sharding/cache and package size | startup/package size, build time, every test exactly once; offline assets complete | SOL/Opus |

## Entry template
ID / status OPEN-MEASURED-PROPOSED-IMPLEMENTED-VERIFIED-DEFERRED; task / branch / exact SHA; actual path & symbol; observed issue vs hypothesis; benchmark command and dataset; machine/runtime; baseline/target; proposed change and reviewer; correctness/security regressions; before/after evidence; disposition and reason. Append new entries or update status with dated record. T012 reviews outstanding entries but earlier tasks address regressions immediately.
## S003 extension scaling
Additional candidate: registry search/index, lazy module imports and isolated optional runtime launches. Measure cold startup with 10/100/1000 synthetic entries, warm launch, concurrent modules, peak RAM and teardown. Invariants: no implicit execution/download, same registry data/permissions, offline core unaffected. Suggested SOL/Opus review; no baseline measured yet.

## OPT-014 · T002 · OPEN hypothesis
Planned desmou/workers scheduler submit/reply/recovery and desmou/api launcher readiness: PCL reference pool does not explicitly bound queue length or compare reply ID to the active job; do not copy. Benchmark synthetic mixed interactive/background jobs at 10/100/1000 admissions, p95 queue wait/cancel, peak RSS and clean shutdown. Invariants: bounded queue, exact job/revision match, one terminal state, no orphan process. SOL/Opus review; no measurements yet. T001 namespaces only; no runtime bottleneck claimed.

## S004 — Review candidates (OPEN; no implementation or measurement yet)
| ID | Task / proposed symbol | Benchmark / invariants | Suggested reviewer |
|---|---|---|---|
| OPT-015 | T003/T004 catalogue/planner canonical mapping & storage | 200/2k/20k courses and 100/1k/10k tasks; query/write p95 and peak RAM; no false identity merges, preserve public vs private provenance | SOL/Opus |
| OPT-016 | T006-B portable projection/validation/migration (proposed desmou/portable) | 0.1/1/5 MiB synthetic JSON, Python/JS golden corpus, p95/peak RSS, bounded input and cancellation; omitted fields never exported/deleted, atomic import | SOL/Opus |
| OPT-017 | T006-C shared mobile runtime/build (proposed web/mobile/common) | actual Android/iOS cold/warm load, p95 interaction/scroll, JS heap, single HTML size, asset cache; identical schema semantics, zero private outbound, no unsafe rendering | Opus/Fable |
| OPT-018 | T006-C IndexedDB/service worker update lifecycle | 100 repeat import/reopen/update/delete cycles, quota/eviction, recovery; no private cache/telemetry, preserve last-good data, origin isolation | Opus/Fable |
| OPT-019 | T006-E revision-based merge and conflict UI | 1k/10k entities, sparse/dense concurrent edits, time/memory, deterministic merge; no silent overwrite, partial export/tombstone correctness and rollback | SOL/Opus/Fable |
| OPT-020 | T006-B/D publication and share capability adapters | export preview latency, large malicious input, actual OS launch/fallback, network trace; no implicit send or credential exposure, exact outgoing bytes | Opus/Fable |
T002 existing OPT-001/002/014 remain open: candidate launcher.launch real browser readiness, scheduler._sweep/_trim/status scanning and resource lifecycle, API session/reload, 16 KiB limit and future streaming; security/correctness regressions are fixes not deferred optimization. No source runtime optimization claimed by S004.

## T002 continuation · concrete review candidates
OPT-001: launcher.launch / command — investigate readiness diagnostics, full browser process-tree teardown and isolated profile cleanup; use normal sandbox on Windows/Linux, cold/warm real window handshake with process RSS and zero leaked processes (Opus/Fable). Local launch blocked; no speedup claim. OPT-002/014: Scheduler._sweep, _trim, status and close — measure 10/100/1000 mixed admissions, p95 lock wait and cancel, terminal/revision invariants, resource lifecycle; current 100 sequential synthetic baseline in T002_FOUNDATION (SOL/Opus). web/app.js poll and start — profile polling overhead and rapid repeated start/failure handling; preserve latest revision, no token leakage or hidden requests (Opus/Fable). These are review hypotheses, not completed optimizations. Correctness and security fixes must not be deferred as optimization.

## T003 candidates (2026-11-26)

See [T003 evidence and review targets](DESMOU_T003_CATALOGUE.md): catalogue sort/dedup, linear normalized search, streaming Atlas provenance, JS parser allocations and differential fuzz. These are review candidates, not measured improvements.

## S005 calendar export review
OPT-021 (T006-B/C): future pure ICS serialization and shared event projection, benchmark 10/100/1000 synthetic sittings, p95 export/peak memory and file size; preserve RFC escaping/folding, deterministic UID, timezone, scope, alarms and no outbound personal data. Opus/Fable review after implementation; no measured bottleneck or speedup yet.

## T003 recovery review (26/11/2026)
OPT-003/015: Catalogue.__init__, Catalogue.search (desmou/catalogue/model.py) — synthetic 200/2k/20k observation sets, repeated normalized queries and peak allocations; compare indexing alternatives without changing source-key IDs or quarantine. OPT-016: web/portable-v1.js parse/loads vs desmou/portable loads/dumps — 0.1/1/5 MiB, 10k entities, malformed corpus and Python/JS differential fuzz; keep byte/depth bounds, duplicate/unsafe-key rejection and scope semantics. OPT-022: exam_atlas and _csv (desmou/catalogue/adapters.py), pinned schedule replay/streaming, time and peak memory; preserve unknown times and source-cell evidence, distinct sittings. OPT-006 S006: T006 docking layout validation, lazy panels and render invalidation; benchmark 100 open/close/resize cycles, p95 event-to-paint and memory, preserve focus and dirty documents. Opus/Fable review candidates, no measured speedups. API status version inconsistency corrected and regression-tested, not deferred as optimization.

## S007 review candidates (OPEN)
OPT-023 T006-A/T012: proposed home parallax renderer (one frame loop, layered transforms, cached bounds, no per-pointer DOM rebuild). Benchmark 30-second pointer traces at 1080p/1440p and 100 mount/unmount cycles, motion on/off, concurrent search/jobs; p95 frame time, dropped frames, CPU/GPU memory and idle wakeups. Aim at 60 FPS on measured reference machine; preserve accessibility, no listeners/frame leaks, no hidden animation, static fallback. Opus/Fable review after SOL implementation. OPT-024 T006/T011: multi-source search and problem/topic index, 200/2k/20k synthetic records, p95 input-to-result and peak RAM, cancellations; preserve provenance, access permissions, exact problem identities and offline local results. No measured improvement claimed.

OPT-025 (T006-A/T007/T012, OPEN): multi-document viewer cache and lifecycle; 1/4/8 synthetic documents, 100 open/close/resize cycles, p95 page/zoom latency, peak RAM, worker count, retained handles. Shared immutable cache, lazy views, no dirty data loss, independent view state. Opus/Fable review after implementation. OPT-026 (T006/T008/T012, OPEN): local course-filtered explainable recommendation ranking, 200/2k/20k items, p95 query, peak RAM, stable deterministic ordering; preserve rating confidence, verified status, privacy and cold-start fallback. No measured improvement yet.

## T005 review candidates
OPT-005/027/028: see DESMOU_T005_SYNC.md for concrete transport, cache, scheduler commit and catalogue reconstruction symbols, workload, metrics and invariants. OPEN, suggested Opus/Fable; no measured performance change.

## T006-A internal A1 review
See DESMOU_T006_A.md for concrete OPT-006/023/025/028 file/symbol, workload, metric and invariants. Opus/Fable review candidates only; no startup, memory or latency claims because browser acceptance is blocked locally. Fix correctness/security issues before optimization.


## T006-A3 PDF viewer concrete optimization candidates
See DESMOU_T006_A3_PDF_CORE.md and DESMOU_T006_A3_VIEWER.md for measured raster baseline, OPT-025 actual symbols, workload, invariants and Opus/Fable review. No measured speedup or release claim.

## T006-A4 measured evidence and targeted review (2026-11-27)
Source b404edcb024c4d30f6951c2be01c387708d12500, browser run 45914341294, job 140229844963, Linux x86_64 / Python 3.12.16 / Chromium 134.0.6998.35. OPT-001: 20 fresh-profile starts p50 611.36 ms, nearest-rank p95 772.29 ms, max 4442.59 ms (first sample); remaining 19 all below 800 ms. Prior five-sample p95 17796.57 ms was the maximum, so do not infer a 23x speedup or attribute cause. launcher.launch now proposes opt-in smoke-only timing of discovery, Server construction, thread, profile, spawn, authenticated ready and teardown; no session fragment, profile path or user data. The existing ready handshake precedes dockLoadState/readCache in web/app.js; distinguish process readiness from first usable workspace. Compare cold host vs repeated fresh profiles, raw phase distributions and first-sample tail on same runner; no optimization claimed until measured. Opus/Fable: inspect browser startup/cache and teardown phases, not security flags or shared profiles.
OPT-025: actual 100 renders of 32 two-page synthetic PDFs with two workers, service p50 133.20 ms/p95 151.93 ms/max 167.89 ms; 10 cancellation samples from submission p50 51.61 ms/p95 51.85 ms (20 ms trigger); individual child peak RSS 32828 KiB. Browser 12 page/decode/paint samples p50 166.65 ms/p95 177.50 ms, zero long tasks, heap 3511004 to 3533652 bytes, Chromium peak aggregate RSS 498468 KiB, concurrent demo succeeded. Dock 100 cycles p95 33.50 ms. Stress measures service only, not admission queue or aggregate concurrent RSS; candidate adds raw service, queue/end-to-end distributions and parent RSS. Opus/Fable: profile pdf_preview.render process spawn/import/raster/PNG encoding separately, and PublicCache.get/hash; compare repeat/unique page patterns, complex fonts/images, and bounded cache only after measurement. Keep immutable pinned bytes, fail-closed isolation, pixel/input/output limits, no raw PDF HTTP, independent state and stale rejection.
OPT-025 cancellation candidate: pdf_requests.PDFRequests bounded session-local ID/event registry, pdf_http.serve_pdf/cancel_pdf and web/pdf_viewer.js cancelRequest. Check explicit cancel-before-start, duplicate IDs, capacity, worker reap, slot release and rapid navigation; actual Chromium fault injection pauses a real child (SIGSTOP) to test cancellation, not a natural latency benchmark. Compare measured UI and direct-route results only after CI. Linux seccomp retained; Windows/macOS sandbox remains a correctness/security gate, not an optional optimization. No unsandboxed fallback or version bump.
