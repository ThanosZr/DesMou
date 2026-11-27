# DESMOU T006-A3/A4 — outstanding acceptance register
Updated 2026-11-27. User requested tests be retained while development continues.
Use exact branch HEAD/tree, test command, CI job/run, OS/architecture/browser/runtime and raw metrics in evidence. Mark PASS only after execution. A skipped/unavailable test remains OPEN. Preserve S004–S007, no release bump, no main/upstream change or T006-B/C/D until the existing acceptance policy is met.

## Verified historical evidence (not certification of a later HEAD)
- 74d5fcba4d44651c86c2dbeefb56babbc7fe6412: Foundation 45930283047, Linux Browser 45930283042, portable 45930283026 all successful; portable real backend/GUI passed on macOS and Windows.
- f3593daa0e944e47e25387c037e94e4d9549449a: Foundation 45930482156 4/4 success; 125 tracked files/0 rejected. Browser 45930482168 and portable 45930482099 failed only at Detached window acceptance (first popup timeout on Linux/macOS/Windows); actual PDF browser steps passed. Startup/stress steps after failed popup in Linux run did not execute.
- PDF page-to-decoded-double-RAF p95 at f3593daa: Linux 172.80 ms, macOS 1656.70 ms, Windows 5157.90 ms (12 samples each; different CI runners). Direct cancel-to-reap: 52.65/88.96/65.16 ms respectively; UI recovery 403.46/2123.68/5064.49 ms. Both slots reclaimed, no long tasks. Windows aggregate RSS unavailable in current ps sampler. No speedup claim or security certification.

## Automated regression and security gates
- [ ] Foundation full CI on exact HEAD (Linux/Windows Python 3.11/3.12); local syntax/targeted unit and JS tests where available; privacy checker on exact committed tree, review changed paths.
- [ ] Actual Linux browser: public source, planner, layout, static PDF, independent documents, restart, malformed/missing/unapproved/unauthenticated references, native sandbox denial, cancellation and mixed scheduler.
- [ ] Windows/macOS actual portable worker: both digest pins, explicit asset/notice install, runtime version, guest import denial, memory/fuel/output limits, corrupt/missing asset and runtime fail-closed, no WASI/native fallback, malformed/encrypted/oversized PDFs, actual color/text/font/image fidelity, process timeout and reap, multiple active requests and stale response rejection.
- [ ] R49 real Chromium popup E2E on all three platforms: native window.open remains unshadowed; detach course and PDF, main registry, two independent view IDs, page/zoom and filters, re-dock from child and main, abrupt child close, popup denial, invalid/expired nonce and wrong-source message denial, no credentials in URL/history/layout/logs, no foreign requests or JS errors. Validate v2/v3 persistence and restart fallback.
- [ ] Repeat detach/reattach/close with active PDF work; global worker limit, cancellation, main shutdown and orphan process/window check. Multiple simultaneous catalogue reads and cache revision consistency. Conflict/recovery tests (lost child, main reload, delayed/duplicate messages, invalid state, max windows and max views).
- [ ] Backend authority/security review: one engine and private store; explicitly scoped child capability, revocation, stable owner per view, authenticated handoff and cleanup; no child layout writes or shutdown authority. Current parent-authoritative prototype passes same session in memory; not yet scoped or independently certified.
- [ ] Planner/editor detach with revision and pending-job ownership, unsaved note/draft preservation, conflict handling, confirmation and crash recovery. Until implemented, keep docked; no silent loss.

## Physical desktop acceptance (manual or appropriate headed runner)
- [ ] Actual application-mode main and native/desktop child windows on Windows, macOS (including ARM64), Linux: verify separate OS windows, not just browser tabs, correct title, resize/move, keyboard focus/activation from Window menu, close controls, main exit cleanup; log OS-specific limitations. Headless popup proof alone is insufficient.
- [ ] Two or more physical displays: drag across monitors, negative coordinates, different DPI/scaling, maximize/restore, unplug second monitor, geometry clamp and safe fallback; measure focus and first paint. Verify Windows/macOS/Linux where available.
- [ ] Automatic saved detached placement restoration after restart where supported; popup/OS restriction must have visible docked fallback and explicit reopen. No silent data loss. Current candidate only restores docked views with reopen hints.
- [ ] User-facing cross-platform installation smoke from clean checkout with dependencies, asset and notices, offline relaunch without runtime download, default app window with private temporary profile. No distribution before licence/notice/provenance and runtime dependency review.
- [ ] Keyboard accessibility, Greek/English, screen scaling, simple default layout, optional panels hidden. Later SOL visual redesign is separate; do not conflate appearance with functional acceptance.

## A4 performance and optimization
- [ ] 20 fresh-profile startup samples including spawn/document/assets/ready/usable, raw max and phase distributions on exact HEAD, compare repeated same runner; diagnose outliers without inventing cause. Real desktop startup on Windows/macOS.
- [ ] 100 requests, 32 synthetic PDFs, two workers, service vs queue vs end-to-end, cancellation latency, RSS/heap (Windows portable process-tree sampler needed), repeated view/window lifecycles, 1/4/8 views across 1/2/4 windows, 100 detach cycles, p95 event-to-paint, long tasks, retained objects/listeners, orphan count.
- [ ] OPT-025: Wasmtime compile/import/raster/PNG breakdown, warm vs cold and representative complex files; evaluate safe compile amortization/cache without untrusted native serialized code or weakening sandbox. Windows p95 around five seconds is an optimization priority, not an acceptable speedup claim.
- [ ] OPT-030: window registry/handoff and layout writes, test focus and geometry, shared worker backpressure, stale updates; review limits of 4 popups / 32 views.
- [ ] Record measured evidence and explicit decisions for all OPEN items; update DESMOU_TESTING.md, DESMOU_T006_A4_PARTIAL.md, DESMOU_OPTIMIZATION.md and version register. Do not mark v0.6.0 complete on partial or queued CI.

This register supplements, not replaces, prior requirements and testing documents. Development may continue on the current isolated branch while manual tests are pending; no test is waived by recording it.
