# Developer utilities

Reserved for privacy checks, codemap and benchmarks. Student-facing tools belong in desmou/extensions/. T001 uses a manual bootstrap review; the executable privacy gate is due in T002.

`inbox_e2e.py` (iteration 11, R56): `python -m tools.inbox_e2e` (headless, offline) and `xvfb-run -a python -m tools.inbox_e2e --part forum-window` (real Chromium Forum window download into the Inbox from a local test page; run as a normal account, Chromium refuses its sandbox as root).
