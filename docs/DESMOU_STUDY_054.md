# DesMou 0.54.0 · Study and collaborative solutions

15 December 2026 · [Current roadmap](DESMOU_NEXT_STEPS.md) · [D501–D503](DESMOU_DECISIONS_09.md) · [OPT-081](DESMOU_OPTIMIZATION_02.md)

## Lineage and evidence

The lab `lab-desmou-0.54.0-study` starts at `lab-desmou-0.52.0-brisa`, commit `c54ee4292a2fb5ba35acc79af219035238f97c42`. The 0.53 experiment stays on its own branch. The observed main was `bcc569cff09d5733274180e2bf4e23106d7d4fbd`. Keep every previous lab.

For the parent only, [Foundation](https://github.com/ThanosZr/DesMou/actions/runs/49359322441) passed 4/4, [Package](https://github.com/ThanosZr/DesMou/actions/runs/49359322480) 3/3 and [Portable WASM](https://github.com/ThanosZr/DesMou/actions/runs/49359322651) 3/3. [Browser](https://github.com/ThanosZr/DesMou/actions/runs/49359322509) passed 8/11. Record the new commit and its four run IDs in the handoff after the single lab push. Main requires separate approval.

## Entry and Home

Open the arrow in the upper right with a pointer, touch or the keyboard. Choose Video or Photo. In Video, Sound controls both channels. Music and Effects retain their own settings while muted. Pause, replay and repeat work independently. New profiles start muted with repeat on. In Photo, choose the whole panorama or the toast. The last choice remains when switching back. Escape closes the panel. Reduced motion waits for a deliberate play. When browser policy blocks playback, use Play to resume. A pending audio unlock needs a gesture.

The approved 1920 × 1080 master has 720 frames at 24 fps. Its SHA-256 is `dce252cb955e8856dc6dbaf1f13caeccc9c19cd1ceb85371634d9ecd52320445`. Local delivery uses 1280 × 720 H.264 and VP9 encodes with the same 720 frames and no embedded sound. The separate stereo FLAC channels decode to the original PCM, each with 1,440,000 samples per channel at 48 kHz. A common start time and offset keep the tracks aligned. Resynchronise on seek, resume or drift of at least 65 ms. The final still is the approved lossless 1920 × 1080 frame 719. The original 2048 × 682 panorama remains unchanged. Hash and length pins are in `tools/privacy_check.py`.

Run `python -m tools.presentation_check` with local Chrome, Node and Playwright. Set `DESMOU_SHOTS` to an existing output directory to capture the synthetic views. The local run covered 1440 px, 390 px touch emulation, keyboard, reduced motion, explicit policy denial, shared audio start, pause during remount, final frame, replay, and saved preferences after server restart. Physical phones and device-specific audio policies need separate observation.

## Regressions and study

| Risk | Change and check |
| --- | --- |
| Linux detached window | Coalesce renders while a live tab holds pointer capture. The X11 check now forces a render during drag and still requires the actual new window. |
| WebKit cover | Focus the panel synchronously. Check the author field, generated LaTeX and persisted author. |
| WebKit course drawer | Bind Enter to the target, scope the focus fallback to the current opening and prevent a hidden field transition in reduced motion. Keep the class, alignment, focus and pin checks. |
| Competing saves | The private draft survives a 409. Two concurrent saves on the same revision yield one success and one conflict. |
| Stale copy | After a 409 the old copy button stays disabled. Reread, then copy the new revision once. Documents receives no attempt or history fields. |
| Private search | The two sources render independently. Advance through note pages in Documents. Ignore results for a superseded query. A TeX probe cannot block the list. |
| Published PDFs | Use a validated local hit even when disconnected if the matching listing is still available. Reject substituted or damaged bytes and repair the cache on a verified fetch. |

Run `python -m tools.study_windows` against its temporary workspace. The local Chrome exercise used two pages, a private attempt before reveal, conflicting edits, a stale copy, one fresh copy, eight drawer cycles, cover persistence and pointer capture. The simulated host received reads only. Observe an actual student separately. Run `python -m tools.study_paint` for timing.

The 40 JavaScript scripts passed locally. The focused Python group with an unavailable compiler ran 182 tests with one skip. The PDF group ran 85 with 11 skips. Groups overlap with the larger suite. A local Windows discovery run before the last focus and test changes ran 964 tests, with 38 skips, eight MiKTeX compile failures and one Credential Manager error. A probe timeout and a dropped loopback connection also occurred during focused runs. Keep the CI platform matrix and real compiler tests in place.

## Governance and pilot

The [sandbox](https://github.com/desmou-sandbox/desmou-solutions-sandbox) was read at `1b8ada65380028cd084a5574694715a6f277b85d`. Only main and README existed. No protection, rulesets, role file, CODEOWNERS, PR template or pull requests were found. Individual permissions remain unverified. No administrative or publication action was taken.

Follow [setup](DESMOU_SANDBOX_SETUP.md) with the administrator. Check role assignments, branch protection, sign-in and rejected unauthorized changes. A solver submits licensed Markdown. Two independent reviewers and a separate coordinator must approve the actual revision under the project rules. After the real merge, run [signed-out P10](DESMOU_SANDBOX_TEST.md). The reader checks the public listing, review stamp and readable Markdown bytes on the exact Git blobs. Synthetic cases exercise rejection and acceptance paths only.

Run `python -m tools.school_demo --check`. Local synthetic results were four courses, 84 exams, 28 suppressed groups, four digest checks, HEAD, conditional 304, missing object 404, POST rejected with 501, offline use and reconnection. Under D462, list real hosting, DNS/TLS, permissions, approved School data and production network verification separately. They do not delay the remaining product work or enter the readiness estimate. Operator tests, clean machines, long sessions, complex PDFs and live collaborative review remain product gates.
