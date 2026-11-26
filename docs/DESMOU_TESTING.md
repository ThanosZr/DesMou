# DesMou · Testing, security gates and performance · v0.4

## Certification
Every task defines feature acceptance and regression scope. Record exact commands, platform/runtime/dependencies, source SHA, test count pass/fail/skip, actual outputs and CI run link/SHA. Final remote HEAD must match tested code. No fabricated execution. Unit tests are not real integration; distinguish mocks, local live read, sandbox write, UI automation and human acceptance. If environment cannot launch browser/perform network access, record BLOCKED for that gate. No required job silently skipped. Initial CI small (lint/static checks, unit/integration fixture, UI smoke when introduced, privacy gate); grow as features land. No tests that need real credentials in fork PR. Use read-only token permissions except explicitly scoped protected release workflows; avoid publishing private artifacts or environment dumps.

## Test matrix (expand each task)
| Area | Required scenarios |
|---|---|
| Catalogue | Mixed Greek/Latin `o/ο`, `K/Κ`; NFC/NFD, case, duplicate courses, exact path, unexpected names, empty .gitkeep, renamed files, missing years/periods, large tree and truncated API response. |
| Storage | Save/open offline, concurrent write, disk full, interrupted atomic save, corrupt DB, schema migration/rollback, backup/restore, private vs cache deletion, read-only FS, Windows paths. |
| Sync | No Internet, timeout, 403/429, stale ETag, partial/corrupt file, checksum mismatch, cancel, resume, changed remote HEAD, deletion, duplicate downloads, retries and bounded parallelism. |
| Documents | Greek/English, long formulas, matrices, tables, images, source mapping, PDF page navigation, large/malformed PDF, non-UTF8 import, autosave/undo, rendering sanitization, no silent LaTeX truncation, metadata preview. |
| Workflow | Self review, same user twice, stale approval, unauthorized role, concurrent edits, blocking comment, review invalidation, coordinator gate, rollback/supersede, fake metadata from fork, withdrawn solution. |
| Auth/PR | Unauthenticated read, denied permissions, expired token, no git/gh path, cancel before send, exact outgoing diff, conflict, duplicate submission retry, offline outbox, explicit consent, secret redaction. |
| Local security | Loopback only, Host/Origin/CSRF/DNS rebinding, path traversal/symlinks, untrusted HTML, external tracking, oversized/decompression bomb, shell injection, malicious file type, token storage/logs, untrusted PR secrets. |
| UI | First launch, tabs/panels, keyboard, resize, EL/EN, dark/light, screen reader semantics, rapid search/filter, jobs progress/cancel, idle/repeated session, no browser errors. |
| Handover | Non-developer coordinator creates task, reviews assignment, publishes in sandbox, recovers failure, updates app, backup/restore, revokes credentials. |

## Privacy/licensing gate
T001 bootstrap: manually inspect staged diff/allowlist, scan secrets and suspicious binary/private filenames, no imported ZIP or real PDFs. T002 implement executable checker with fixtures that demonstrate detection and rejection of known leaks; document limits. Every subsequent push run actual checker against diff and planned outbound content; no false assurance. Include checks for personal identifiers, emails, token patterns, accidental `.env`, sqlite/outbox/backup, screenshots and private inputs; review rights for files and assets. For public sharing check PDF author/EXIF/embedded files, visible names, output logs and Git identity. Automated scrubbing not proof of anonymity; user confirms preview. Human review of sensitive content supplements scan. No sending private values to public CI. No publish of private project without separate explicit authorization.

## Performance (proposed initial targets to calibrate at T002/T006)
Record hardware, OS, dataset size, warm/cold cache, sampling count, versions. Synthetic datasets: 200/2,000/20,000 catalogue rows and 10/100/1,000 local docs, small/large PDF fixtures. Measure startup, p50/p95 keystroke-to-results, tab switch, scroll frame time, job cancel response, PDF page render, memory and sync throughput. Candidate goals warm indexed search p95 <=100 ms, common UI actions p95 <=100 ms, no synchronous network/disk on UI thread; benchmark first, revise with evidence. Test cancellation under simultaneous sync/render, memory stability after repeated open/close and recoverable process crashes. Do not claim 1,000 scenarios unless counted and actually executed; use parameterized/property-based tests where useful. Keep performance regression limits relative to declared baseline; avoid flaky wall-time gates on noisy shared CI.
## S001 πρόσθετα σενάρια
| Περιοχή | Acceptance |
|---|---|
| Launcher | Windows/Linux/macOS discovery fixtures, paths με spaces, missing browser, launch failure, isolated profile, `--app` flags, readiness timeout, clean shutdown. Πραγματικό window smoke σε υποστηριζόμενο περιβάλλον· mock μόνο δεν αρκεί. |
| Workspace | Εσωτερικές καρτέλες και focus, πολλαπλά dirty docs, undo/redo, save, restore layout, context help, offline assets, safe external links. |
| Git-free | Fresh environment χωρίς git/gh, public read και authenticated submission/PR στο εγκεκριμένο sandbox, permissions denied, no secret exposure, explicit preview. |
| Forum | Tab navigation/course mapping, offline bookmarks, allowed embed ή ασφαλές fallback, authentication origin isolation, unauthorized posting blocked, no local API access from remote origin. |
| LaTeX | Tests μετά repo audit: real feature parity subset, compile/render diagnostics, cancel, offline resources, sandbox, malicious source/asset handling, export, editor roundtrip. |
| Help | Οδηγοί διαθέσιμοι offline και EL/EN, links από εργαλεία, non-developer user completes key flows. |
## S002 extra gates
| Area | Tests |
|---|---|
| Scheduler | Queue overflow/admission, duplicate IDs, multiple clients, bounded concurrency, fair priority, timeout, cancel queued/running, child process-tree stop, stale revisions, exactly-once terminal state, worker crash/restart, close while busy, SQLite writer conflict, no leaked handles. Simultaneous compile/sync/editor/search. |
| Performance | Cold/warm startup, p50/p95 UI input and tab switch with jobs running, long task count, memory after 100 repeated open/close/compile/cancel cycles (proposed fixture size), queue and cache sizes, CPU usage. Compare same machine/workload and retain raw evidence. |
| LaTeX | Actual XeLaTeX, pdfLaTeX, LuaLaTeX where installed; Greek/English, multi-file, BibTeX, missing package/compiler, syntax diagnostics, switching engine/stale aux, repeated unchanged/changed source, user cancel/timeouts, preserve last valid PDF, concurrent documents, optional B/W and GS behavior, no silent source deletion. Source tests are historical baseline; new integration tests independent. |
| TeX trust boundary | Untrusted auto-compile denied, shell-escape disabled, deny access to external files/symlinks and network by sandbox, sandbox missing -> deny untrusted compile, malicious expansion/time/resource limits, no secrets in logs or untrusted CI. |

Optimization audit: every item records reproduction, source revision, env, baseline, target/hypothesis, measured result and regression evidence. No arbitrary test-count promises; sharding only after suite warrants it, verify discovery coverage and no duplicated/missing cases.
## S003 — Registry/extension gates
Validate manifest IDs, URLs, bilingual help, status and course mapping, stale/unavailable links and offline launch/error states. Verify no startup import/launch/download of optional modules, no remote script execution, no local token leakage on external origin, explicit permissions for file/data handoff. Test at least one actual representative adapter per integration; link-only entries marked accordingly. Benchmark cold/warm startup with many registry entries and opening/closing optional tools; measure resource cleanup and concurrent worker load. Per-tool tests/licenses and dependency matrix before bundling; never mark planned modules as passing runtime tests.

## T001 executed baseline
Linux Python 3.13.5: python -m unittest discover -s tests -v (8 passed), python -m compileall -q desmou run.py tests (pass), CLI smoke (4 passed). Tests verify metadata/version, entrypoint, Greek CLI, invalid argument, reserved namespaces, fixture consistency and docs. They do not certify parser, UI, security or integration. CI matrix Linux/Windows Python 3.11/3.12 requires all four jobs green at final remote HEAD. Bootstrap review is not the executable T002 privacy gate.
