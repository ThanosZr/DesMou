# DesMou · T001 baseline evidence · 26/11/2026

## Git scope
Private `ThanosZr/M-DesMou`, read/push/admin permissions confirmed via GitHub. Initial main commit `ee01a668e633cbac6faa15280d4edec543a5a2e9`, tree `46ae1f147cf70d4df1471f0e9df46b654d11fe9c`, only empty `readme.md`. Target `lab-desmou-0.1.0-baseline`; no writes to main/reference repos. Final remote SHA and CI evidence in handoff, not self-referential commit.

## Upstream observation (read-only)
`ece-ntua-exam-solutions/Problems-Solutions` main commit `9bea57bf6ed1a4a4772afa76c979449bb9ca0575`, tree `b54c6cd21ef9eb394a46ce46821d03a51914fc48` (corrects historical mislabel). Complete recursive tree, not truncated: 438 entries, 280 trees, 158 blobs. 7 semesters, 39 course folders, 78 course-year folders (2025/2026), 156 period folders (78 `KΑΝ`, 78 `ΕΠΑΝ`), 157 zero-byte .gitkeep files (one extra at 6ο_Εξάμηνο root), README, zero PDFs. README describes thema.pdf and lysi.pdf; absent at this revision. Secondary repo same commit/tree. Preserve raw paths and mixed Latin/Greek characters; no inferred approvals or fabricated content. `fixtures/upstream_snapshot.json` records aggregate metadata, not an imported dataset; `fixtures/synthetic_tree.json` is invented test input, not actual exam content. Full parser deferred to T003.

## Source review
PCL remote main `7ec7a374109dd6c0d77e44e34c3a2ce77e4c546b`: appwin.py discovery and isolated profile, run.py loopback ThreadingHTTPServer/slots, pool.js one job per worker and lazy pool, sim_worker.js request ID/lazy Pyodide, live_worker.js epoch and shared-buffer updates, winframe.js requestAnimationFrame drag/resize, dock.js layout/state, codemap.py, test_shards.py and CI. No source copied. PCL pool has bounded worker count but queue length not explicitly bounded; reply uses busy worker rather than matching message ID, replacement after failure warrants review. DesMou should independently implement queue admission, ID/revision validation, recovery, deadline/cancel and no CDN dependency. Launcher needs actual readiness and lifecycle test, not merely successful Popen. Do not import PCL solver or shared-buffer busy patterns by default.

LaTeX main `1d9012af5b38a74912de7bbb457df0c6ead85eb9`; README rechecked; native compiler previously inspected, detailed audit at T007. Markdown Studio ZIP hash matches SOURCES; 81 archive entries, github_auth.py/github_pr.py and historical test report present; no extraction/import. PCL ZIP absent in current attachments; remote source used. No source runtime tests in T001.

| Source | Main commit | Review / next gate |
|---|---|---|
| semmy-flow-map | 5b4e3de233a2b0c30397832efd525bf411c1ca9d | README/root: course/flow/ECTS planner, TS/Vite; T016 data audit |
| ece-ntua-exam-atlas | eee371e1497c42802c67fc6efa0df7ade3bbf2fa | README/root: static schedule visualizer, data and validation; T016 |
| shmmy-drive-hub | b92ea8d9b5633c250e4c0eac976615ad351eff67 | README/root: Drive catalogue, dist, validation, issue approval; T017 rights |
| yd-starter-lab | c0f4212de3354627c95605124c3290432c2337bb | README/root: simulated wiring/dynamics, public vs full quiz, offline standalone; T018 licence |
| thesis-template-typst | 924bfa1115e3eb89f7941e9d7dc5f9332c41d209 | README/root: thesis/proposal, Typst CLI, LFS assets; T019 licence |
| tesseract-v3 | 212e53796976c5e772bc124601e6b2f0de94e157 | README/root: 4D geometry, React CDN, PDF; T019 offline/rights |
| various-tools | b747d5e0091d1a816e13a506b68ada0d7806ee46 | README/root: ReaderCapture version branches; eligible uses only, T019 |
| industrial-electronics-virtual-lab | unavailable | 404, not evidence of nonexistence; source required before integration |

Forum URL and original guide/bot source not supplied for this turn, deferred to T008/T011. Inventory is not full rights or functionality audit; no imported runtimes or assets. Source repositories untouched.

## Scope / certification gate
Standard-library Python bootstrap, reserved engine packages, CLI version/status, source metadata and synthetic fixtures, unit tests and four-job Linux/Windows Python 3.11/3.12 CI. Python support matrix provisional until CI. No GUI, scheduler, network, auth, parser, editor, database or integrations claimed. No redistribution licence selected. T001 manual privacy/rights review; T002 executable checker. Final handoff must confirm exact remote tree/HEAD and four green CI jobs, or T001 remains pending. No T002 before certification.
