# Developer utilities

Reserved for privacy checks, codemap and benchmarks. Student-facing tools belong in desmou/extensions/. T001 uses a manual bootstrap review; the executable privacy gate is due in T002.

`inbox_e2e.py` (iteration 11, R56): `python -m tools.inbox_e2e` (headless, offline) and `xvfb-run -a python -m tools.inbox_e2e --part forum-window` (real Chromium Forum window download into the Inbox from a local test page; run as a normal account, Chromium refuses its sandbox as root).

`doctools_e2e.py` (T007 slice 3, D114–D117): `python -m tools.doctools_e2e [--assets <root>/cache/assets]` (headless; the page makes no foreign request; KaTeX is copied from an installed cache or installed once from the pinned registries; the LaTeX compile runs only where TeX is installed). Equation and table builders, edit at the cursor with undo, cover page in the preview, record and print, LaTeX titlepage compile, a separate window, the Navigator.

`edittools_e2e.py` (T007 slice 8, D144–D149): `python -m tools.edittools_e2e` (headless; the page makes no foreign request; compile and SyncTeX only where XeLaTeX is installed). Find and replace with the backdrop's alignment and one-step undo, regular expressions, preview ↔ source, the equation builder's image route, "⇢ LaTeX", Ctrl+J into the PDF and a double click back to the line.

`ocr_measure.py` (T007 slice 8, OPT-042, developer-only, never in CI): `python -m tools.ocr_measure --engine rapid-latex-ocr --engine-python <venv>/bin/python --models <folder> [--out report.json]` measures a local equation-picture recognizer on DesMou's 40 equation-builder blocks (pdfLaTeX, clean and scan-like): exact, token similarity, compiles, visual overlap, start and per-picture time, peak memory. The engine runs in its own interpreter; DesMou imports none of it.

`api_fuzz.py` (checks per piece, D157, developer-only, never in CI): `python -m tools.api_fuzz record --out corpus.jsonl [--e2e search_e2e workflow_e2e …]` keeps every POST body the unit tests (and the named browser checks) send; `python -m tools.api_fuzz run --corpus corpus.jsonl --iterations 6000 --seed 11 [--out report.json]` sends mutated bodies to every route of a real server on a throw-away folder, every connection refused except to its own port. Exit 1 on an escaped exception, an unexpected 5xx, no answer, a slow request, a file outside the folder (`DESMOU_PIECE_CHECKS_01.md` §1).
