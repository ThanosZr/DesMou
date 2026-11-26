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
