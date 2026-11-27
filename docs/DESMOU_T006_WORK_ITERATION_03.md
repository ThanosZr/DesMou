# T006-A3/A4, R49 and R50 — Iteration 03 (2026-11-27)

Base b7c0a75fa361ea5e617d4d644189e7d2cdbd4dc0 / tree 20c57f0a9fb42dcce88917512d1423300499547f. Private repository and branch match; reconstructed all 142 UTF-8 blobs through authorized GitHub connector and verified the exact tree. Foundation 45939183061 4/4, Browser 45939183123 success on attempt 2, Portable WASM 45939183119 3/3. Checked all eight job conclusions and checkout SHA; privacy 142/0. Foundation ran 131 discovered tests per job (platform-specific skips). No main/upstream writes, release bump, account linking or deployment.

## Verified base measurements

| Metric | Linux | macOS | Windows |
|---|---:|---:|---:|
| 12 browser PDF page-to-decoded-double-RAF p95 (ms) | 150.00 | 526.60 | 332.90 |
| Direct cancel to reap (ms) | 16.12 | 31.54 | 30.23 |
| UI cancellation to recovery (ms) | 398.04 | 490.02 | 398.97 |
| Six cold authenticated HTTP p95 (ms) | 84.76 | 1421.18 | 3651.20 |
| 24 warm authenticated HTTP p95 (ms) | 1.08 | 1.37 | 3.55 |

Linux native X11 distinct app-mode window, scoped claim, owner-return acknowledgement 500.92 ms and reap/main retention passed. Browser actual catalogue and planner/discovery, PDF and popup passed. This is not physical drag/multi-display evidence. All portable probes passed.

20 Linux app starts: process-to-ready p50 662.79, p95 2234.15, max 5147.62 ms. The worst sample was iteration **2**, not iteration 1: spawn-to-document 4094.52 ms, ready-to-usable 964.87 ms, spawn-to-usable 5096.81 ms. Iteration 1 = 2234.15 ms. The prior assumption of an exclusively first-start outlier is not supported; initial document admission largely dominates, but runner scheduling, OS/browser initialization and I/O are not separated. Repeat two 20-sample fresh-profile batches on the same runner, retaining every phase, without changing any deadline.

Linux 100 raster /32 files /2 workers: render p50 106.40/p95 111.88/max 137.84 ms; queue p95 4957.33 ms; end-to-end p95 5063.56 ms; cancellation p95 31.71 ms; parent/child peaks 16240/32824 KiB. Queue accumulation is still the dominant burst cost.

## Candidate

- R50: revision-bound opaque artifact identity from source, path and blob. Distinguish same-content different-path files. Public catalogue-only lazy normalized index, rebuilt for a new projection/revision, no persistent index or startup/background scan. Group courses, schedule observations, listed files and bundled guides; reserve result space for each matching type with 60-row maximum, show source, match reason, and no implied scientific approval. Resolve current IDs, reject missing/stale, open pinned PDF through existing authenticated cache preview; non-PDF opens real course/year/period and focuses the file. No implicit download, arbitrary URL or command; no private planner records. Scope expansion to problem/solution revisions, local document content, actual tool registry, FTS/semantic and community data remains phased.
- User clarification 27/11: the supplied Exetastiki screenshot illustrates desired information (course exam matrix, missing sessions, topic counts, per-problem study progress, verification distinction), NOT the desired UI/UX. Keep original DesMou visual identity. Forum is an additional required first-class learning context, tied to course/problem/solution references; add a bilingual course contextual link to the bundled Forum guide now, explicitly marked connection pending. Actual approved Forum navigation/API/RSS/adapter belongs to T011/R54, with no invented URL, posts, counts or permissions. Discussion never substitutes for Git revision-specific two-review/coordinator approval. Do not copy screenshot assets or competitor layout.
- Native app child: load public catalogue before first view mount; avoid redundant initial render, cancellation and remount at bootstrap. New Linux X11 actual child check exercises return and host-close with a live paused raster subprocess, verifies reap and both slots available, and preserves main. This is automated headed runner evidence only when CI executes.
- A3 fidelity: original synthetic PDF with vector, embedded Type3 glyph and RGB image; check seven interior color pixels, dimensions and page count. Linux actual sandboxed renderer passed locally; WASM portable probe added, not yet certified. This does not cover representative real-world complex PDFs/fonts.
- A4: two repeated 20-start fresh-profile batches under unchanged deadline and existing CI; add browser route-to-decoded-paint measure on actual discovery of pinned synthetic PDF. Preserve exact CI, two-worker bound, existing independent view tests and previous acceptance register.

## Local evidence and limitations

Linux Python 3.12.14: 133/133 Python tests passed, compileall, JS syntax, PDF, portable (20) and workspace (16) JS contracts, discovery contract. Real synthetic stress: render p50 107.40/p95 129.25/max 159.06 ms, queue p95 5290.38 ms, e2e p95 5397.09 ms, cancellation p95 37.77 ms, parent/child peak 13184/22784 KiB; cache HTTP cold/warm p95 108.59/1.68 ms, pin/auth/deletion and bytes passed. These are separate environments from prior CI; no speedup inferred. Same local synthetic 200 courses/5000 exams: final index first query 22.43 ms; 25 warm query p50 3.34/p95 4.20/max 5.46 ms (query only; repeated runs, not controlled baseline). No browser binary, DISPLAY/Xvfb or Wasmtime locally; real headed/portable tests run in CI.

Keep R49 physical multi-monitor/DPI/drag/Escape/focus and installation tests OPEN; no actual dirty editor/planner transfer yet (remain docked). Keep 1/2/4-window long-session stress, representative complex PDF, real Windows/macOS native app window certification and startup open. Do not move to T006-B/C/D or bump 0.5.0 before A gates. S004–S007 and R50–R55 stay intact. No Discord/Forum connection or upstream write without the separate permissions already required.
