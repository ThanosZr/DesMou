# T006-A iteration 07 — memory attribution per process role, exam-scan fidelity classes, manual CI (2026-11-27)

Model: Opus (SOL/Opus alternate per chat; same rules, roadmap and gates). One task, no subagents. Branch `lab-desmou-0.6.0-shell`, package **0.5.0** (no bump). No main, upstream (`ece-ntua-exam-solutions/Problems-Solutions`) or `ThanosZr/power-control-lab` writes. Commits use the owner identity, unsigned, without co-author or session trailers (D069).

## Verified base

Live before changes: repository private, main `0f77d8c06d4b4d646ff83aba944a49a44c3ed593`, branch HEAD `20201f3f4991bfa4c184f188f3c6530f2925cd42` (tree `2c7048778c1cf98679348a3027dbca537ec63f7d`), as in the iteration 06 handoff. CI at 20201f3: Foundation 46022162216 success 4/4, Portable 46022162266 success 3/3, Browser 46022162342 success 4/4.

Iteration commits:
- `7063650` (tools, tests, workflows; its CI did not start, §0)
- the commit that makes every workflow manual (D079) and adds this file

## 0. CI: private-repository allowance exhausted; USER decision manual runs only (D078, D079)

Every job of the three workflows for `7063650` (runs 46033867601, 46033867336, 46033867238; 15 jobs) ended without running a step. GitHub's annotation: "The job was not started because recent account payments have failed or your spending limit needs to be increased." **No CI evidence exists for any commit after 20201f3.** Everything below is local evidence unless a 20201f3 run is named.

Cause, from the owner's billing page (27/11/2026):
- The account is on GitHub Free.
- Actions in **public** repositories are free.
- **Private** repositories share an included allowance of **$12 per month** of runner time.
- DesMou (private) used **$14.40** this month, so the allowance was exhausted. With no payment method or budget, GitHub stops jobs instead of charging: billable usage **$0**, nothing to pay. The allowance resets on 1 December 2026.

An independent count over all 142 DesMou runs of November confirms the figure:
- $14.39 at the published per-minute rates (Linux $0.006, Windows $0.010, macOS $0.062; each job rounded up to a minute);
- $13.44 of it on 27/11;
- macOS $8.37, Windows $3.70, Linux $2.32.

One full push at 20201f3 cost about $1: about 165 minutes in the old ×1/×2/×10 minute accounting, macOS 90 of them.

None of the earlier handoffs said that the Windows/macOS jobs draw on a small monthly allowance of a private repository. That is now recorded here and in D078.

**USER decision (D079): CI runs only manually.** Every workflow now has only `workflow_dispatch`: a push starts no job.
- Certification of an iteration is one manual run of Foundation, Portable WASM and Desktop browser on the exact final HEAD, about $1.
- The new attribution jobs moved to a separate manual workflow, `memory-attribution.yml` (about 60 Linux and 12 Windows minutes, about $0.5), run only when OPT-030 needs it.
- About 10 certifications per month fit in the allowance.
- No push trigger, payment method or paid usage without a new user decision.

## 1. Physical M0–M16

No results were received: none in Git, the project documents or the repository issues. Every case stays **OPEN**; the results log in `DESMOU_R49_MANUAL_TEST_SCRIPT.md` has an iteration 07 entry.

## 2. OPT-030: attribution of the long-session memory growth

### Instruments (7063650)

- `tools/memory_infra.py`: asks Chromium for a deterministic memory dump over the browser-level DevTools session (Tracing, category `disabled-by-default-memory-infra`, `Tracing.requestMemoryDump`). Per process it keeps:
  - allocator sizes: malloc, partition_alloc and its partitions, blink_gc, v8, cc, skia, gpu, discardable, shared_memory, ...;
  - Blink object types (`blink_objects/<Type>`);
  - Chromium's own `private_footprint_bytes`, which exists on every platform.

  Only identifier names are kept: no URL, path or address from a dump name. On Linux it also sums PSS per mapping class (anonymous, named anonymous, heap, stack, memfd, shm, lib, font, code, file); file names are never recorded.
- Per role, the private heaps (malloc + partition_alloc + blink_gc + v8) are compared with the private footprint and the anonymous PSS. The remainders are the private memory that no instrumented heap accounts for.
- `tools/process_tree.py`: a new role, `renderer:top_chrome` (the switch `--top-chrome-webui`), is kept apart from the page renderer.
- `tools/window_soak.py` gains:
  - `--views mixed|courses|documents`;
  - `--memory-infra`;
  - `--idle-probe S` (process roles of an idle session every 30 s);
  - per-role series that include roles starting during a run;
  - the test-only arm `no_webui_omnibox`;
  - the browser version in the report.

  With `--memory-infra` a `utility:tracing` process exists; it is test-only.

### Finding 1: the +2 processes after cycle 200 on CI are Chromium's on-device model service (D075)

The 20201f3 Linux job log (Chrome on the runner, 4x8 × 500 cycles) shows, in the cell's steady-state role delta, `broker` +1 and `utility:on_device_model` +1. Process counts at cycles 100–500 were 12, 12, 14, 14, 14. Both are Chromium's on-device model service and its Linux sandbox broker. They are not a DesMou process and not a renderer.

They appeared between the samples at cycles 200 and 300, about 3 to 4 minutes into the session. The 1x1 × 500 run, which lasted 107 s, never shows them. This is consistent with a timer in the browser rather than with the window cycles.

Before this iteration, `long_trend` sloped only the roles present at every point. Their PSS therefore entered the total slope (+31 MB per 100 cycles) but no role slope: the role slopes summed to about 22 MB. The idle probe (`--idle-probe 420`, 8 views open, no cycles, in `memory-attribution.yml`) was added to confirm the timer, but it has not run (§0, OPEN).

### Finding 2: the "renderer" of iteration 06 was two different processes (D075)

`--top-chrome-webui` marks the renderer of Chromium's own browser UI written as WebUI. In the DesMou app session it hosts the **WebUI omnibox popup** (`chrome://omnibox-popup.top-chrome/` and its AI-mode variant), and Chromium creates these per browser window, including every separate DesMou window. It is not DesMou content.

The old sampler counted this process as `renderer`, together with the page renderer that hosts DesMou and its separate windows. So the iteration 06 figures "renderer 263 → 2090 MB" and "1432 MB PSS vs 180 MB attributed at cycle 320" mixed two processes.

Direct observation in an interrupted local run (mixed 4x8 with memory dumps, Chrome for Testing 153, about 14 minutes in): the top-chrome renderer had **885 MB RSS**, the page renderer 321 MB.

A full 4x8 × 500-cycle run with the role split and memory dumps on the same machine did **not** reproduce the superlinear growth. Total browser PSS was 676/749/754/787/804 MB at cycles 100–500 (+30 MB per 100 cycles, the same slope as CI's Chrome 158). The top-chrome renderer stayed at 98–143 MB, and the process count was 12 at every sample.

The local superlinear growth is therefore intermittent. Iteration 06 saw it in 2 of 2 runs; this iteration saw it in 1 of 2, the interrupted run above. The one observation with roles told apart places it in Chromium's WebUI omnibox-popup renderer. That is a single RSS reading, not a series, so the attribution is strong evidence but not a measured trend.

### Finding 3: page renderer and browser process growth is inside the instrumented heaps

Local, Chrome for Testing 153, 4x8, closed-state samples after GC and a pressure purge, slopes per 100 cycles from cycle 100 (run A: 300 cycles; run B: 500 cycles):

| Role | Run | PSS | Private heaps | Remainder (private footprint − heaps) | Breakdown |
|---|---|---|---|---|---|
| page renderer | A | +24.4 MB | +26.1 MB | −2.1 MB | blink_gc +16.5 (live blink_objects +3.7), malloc +8.6, cc +2.6 |
| page renderer | B | +20.5 MB | +22.1 MB | −4.1 MB | blink_gc +16.4 (25 → 89 MB at cycles 100–500; live blink_objects +3.7, 5.3 → 20.1 MB), malloc +4.6, partition_alloc +1.1 |
| browser process | A | +18.6 MB | +17.6 MB | −0.1 MB | malloc only (71 → 105 MB; live objects 40 → 47 MB) |
| browser process | B | +6.8 MB | +7.3 MB | 0.0 MB | malloc only |
| top-chrome renderer | A / B | −6.9 / +3.9 MB | +0.2 / +2.8 MB | +0.5 / −1.2 MB | flat (98–143 MB) |

Alongside, at the same samples: DOM nodes 611 → 617, JS listeners 192 (flat), documents 1, JS heap +0.15 MB per 200 cycles, 0 orphan pages, windows or PDF workers.

Reading:
- The steady growth of the page renderer is Blink's Oilpan heap capacity (blink_gc), with a smaller growth of live Blink objects. The JS heap, the DOM and listeners stay flat.
- The browser process growth is malloc capacity with a smaller growth of live objects.
- Neither is outside the allocators.
- About 50–60 KB of page renderer per separate window opened and closed (+20.5–24.4 MB per 400 windows), of which about 40 KB is Oilpan heap capacity and about 9 KB live Blink objects; plus 17–46 KB in the browser process.
- Chromium 153's detailed dump has no per-type `blink_objects/<Type>` entries (the parser keeps them where a version provides them), so the live Blink object types are not identified. DOM nodes (611) and documents (1) are flat, so they are not DOM nodes or retained documents.

### Finding 3b: course views vs PDF views

Local, Chrome for Testing 153, 4x8 × 300 cycles with memory dumps, same protocol, one run each (MB = 1000 KiB, slope per 100 cycles from cycle 100):

| Views (8) | Page renderer PSS | blink_gc | live blink_objects | malloc | cc | Remainder | Browser process | Detach-all p50 |
|---|---|---|---|---|---|---|---|---|
| courses only | +18.5 | +13.7 | +3.3 | +4.9 | −0.4 | +0.1 | +17.6 | 1544 ms |
| mixed (4 PDF + 4 courses) | +24.4 | +16.5 | +3.7 | +8.6 | +2.6 | −2.1 | +18.6 | 1568 ms |
| PDF only | +29.5 | +21.2 | +4.2 | +9.0 | +1.6 | −5.0 | +14.6 | 1670 ms |

No orphans in any run.

Reading:
- Most of the page renderer growth exists **without any PDF view**: about 46 KB per separate window opened and closed with course views only. It comes with opening and closing a window document and moving panels into it and back.
- PDF views (moving the `<img>` and its decoded image between documents) add about 1.4 MB per 100 cycles per PDF view, mostly malloc/cc and Oilpan. That is about 3.5 KB per PDF view move.
- Everything is inside the instrumented heaps.

A DesMou-side mitigation would therefore target the per-window document lifecycle. For example, reusing a closed separate window's document for the next one, which is a UX change, since the window has to disappear. That stays a hypothesis without before/after.

### Finding 4: test-only arm without the WebUI omnibox popup (D076, PROPOSED)

`--disable-features=WebUIOmniboxPopup,WebUIOmniboxAimPopup,WebUIOmniboxFullPopup`. The feature names were read from the Chromium 153 binary. Chromium then uses its native popup, and the top-chrome renderer is not created. DesMou windows have no omnibox (app mode and app popups), so nothing visible depends on it.

Local, 4x8 × 300 cycles, one run per arm on a busy 2-vCPU host:

| | default | no_webui_omnibox |
|---|---|---|
| Browser processes | 12 | 11 (no top-chrome renderer) |
| PSS at cycle 0 | 491 MB | 449 MB |
| PSS at cycle 300 | 771 MB | 670 MB |
| Detach-all p50 | 1568 ms | 1187 ms |
| Run wall time | 602 s | 458 s |
| Slope from cycle 100 | +37 MB / 100 | +43 MB / 100 |

So the arm removes one process and about 40–100 MB, and makes opening windows faster. It does not change the steady slope, which comes from the page renderer and the browser process (Finding 3).

This is **not applied** to the production command. Before that, it needs:
- the same-runner CI before/after on the current Chrome: the job is defined in `memory-attribution.yml`, waiting for the 1/12 allowance;
- Windows and macOS runs;
- a repeat of the local timing.

### Environment notes

The local browser is Chrome for Testing 153 started by a wrapper as root with `--no-sandbox`, on 2 vCPU. CI runs the runner's Chrome with the sandbox. Local timings are indicative only.

The superlinear local growth has never been seen on CI. Whether it exists on the current Chrome cannot be checked locally, because only 153 is available. The manual workflow `memory-attribution.yml` (Linux: mixed, courses, documents and no_webui_omnibox at 500 cycles each, plus the idle probe; Windows: 300 cycles with memory dumps) answers it on the runner's Chrome. It has not run (§0).

## 3. Intermittent Windows portable failure

The failure did not recur at 20201f3 (portable run 46022162266):
- Windows 0/100 (gating) and 0/500 (diagnostic burst), with `failed_renders` empty;
- render p50/p95 313/366 and 297/332 ms;
- `pdf_failures` empty in all 8 cells of the Windows soak.

Since 8349427 it has not recurred in about 2500 Windows renders. The diagnostic step stays as it is. OPEN until a recorded category explains it or a long enough record closes it.

## 4. A3/A4: exam-scan fidelity classes (D077)

`tools/pdf_scan_fixture.py` generates a 5-page PDF (25 079 bytes, about 0.7 s) deterministically in pure Python. The encoders are written here from the specifications; there is no committed binary and no third-party font, image, encoder or document.

| Page | Class | Construction |
|---|---|---|
| 1 | Large CCITT Group 4 | 2480×3508 (A4 at 300 dpi) on an A4 page; T.6 encoder with pass/vertical/horizontal modes and the extended make-up codes (a full-width black band) |
| 2 | JBIG2 MMR | embedded stream with page information segment 48 and immediate lossless generic region 39 coded with MMR; 1240×1754 at one image pixel per raster pixel |
| 3 | JBIG2 arithmetic | generic region with the MQ coder, template 0 with the nominal adaptive pixels, TPGDON 0; 480×640 at 1:1 |
| 4 | Type 1 from a PFB | eexec-encrypted private dictionary, lenIV 4 encrypted charstrings, standard Subrs. Converted to FontFile (Length1/2/3) and used with its built-in encoding and with a /Differences encoding |
| 5 | CJK | CID-keyed CFF (FontFile3/CIDFontType0C, ROS Adobe-Identity-0, FDArray, FDSelect) as Type0 Identity-H and Identity-V (vertical, DW2) with a ToUnicode CMap to 一二三; and a **non-embedded** Adobe-Japan1 font with the predefined UniJIS-UCS2-H CMap |

Checks:
- **Encoder self-checks** (committed tests):
  - The MQ coder reproduces the 30-byte output of the T.88 Annex H.2 test sequence.
  - The T.6 coder reproduces byte for byte the hand-derived 32×32 stream of `tools/pdf_complex_fixture.ccitt_g4`.
  - The code tables are prefix-free per colour.
  - Locally, libtiff (through Pillow) decodes the three T.6 bitmaps with 0 wrong pixels.
- **Fidelity:**
  - Pages 2 and 3: every pixel against the source bit.
  - Page 1: ink fraction of 16×16-pixel blocks against the exact coverage of the source bitmap.
  - Pages 4 and 5: glyph interiors, counters and the vertical stack.

Results (local Linux; production = sandboxed native worker; WASM = pinned pdfium in process):

| Page | Production native | WASM | native vs WASM |
|---|---|---|---|
| 1 CCITT 2480×3508 | block error max 0.028, mean 0.003 (3430 blocks), 185 ms | identical metrics, 121 ms | pixel-identical |
| 2 JBIG2 MMR | 0 / 2 174 960 pixels differ, 175 ms | 0 differ, 132 ms | pixel-identical |
| 3 JBIG2 arithmetic | 0 / 307 200 differ, 144 ms | 0 differ, 77 ms | pixel-identical |
| 4 Type 1 PFB | all points pass | all pass | pixel-identical |
| 5 CJK H/V | all points pass; text layer gives 一二三 | all pass | pixel-identical |

**Finding (D077): non-embedded CJK text is blank in DesMou's sandboxed renderers.** The non-embedded Adobe-Japan1 row draws 0 ink pixels in both the sandboxed native worker and the WASM worker, while in-process pdfium outside the sandbox finds a system font (384 ink pixels). Neither sandbox has CJK fonts, and pdfium has no built-in CJK substitute. The page still renders without an error, and the text layer is intact.

Embedded CJK fonts, the normal case for PDFs from LaTeX, Word or scanners, render correctly. A user-facing notice ("this document uses fonts that are not embedded") belongs to T007. Font access will not be added to the sandbox.

Windows/macOS production portable worker on this fixture: a step of the portable workflow, which has not run since 20201f3 (§0, OPEN).

## 5. A3/A4: Windows/macOS real desktop startup

`tools/startup_benchmark.py` now runs on Windows and macOS. Each sample has a fresh browser profile. The data root is fresh per sample via LOCALAPPDATA on Windows; on macOS it is the account default, created by the first sample.

The informational step "Real desktop startup, 20 fresh starts" (production `run.py --smoke-browser` on the runner's desktop session with the installed Chrome) was added to the portable workflow. **Exact blocker: the private Actions allowance was exhausted, so the step has not run (§0).** OPEN until the first manual run after 1/12.

## 6. Tests and commands (local, Linux x86_64, Python 3.13, Chrome for Testing 153 headed under Xvfb)

- `python -m unittest discover -s tests`: **173 tests, 2 skipped, OK**. New:
  - `test_memory_infra.py` (6): dump merging and name filtering, heaps and remainders per role, mapping classes without file names, trend with roles entering, slopes;
  - `test_pdf_scan.py` (10): T.88 test sequence, hand-derived T.6 stream, run-length tables, structure of JBIG2/PFB/CID-CFF, determinism; Linux: all 5 pages through the sandboxed native renderer and the CJK text layer.
- JS suites: discovery, PDF, web globals (980 checks), portable, workspace (61 assertions) pass.
- `python -m tools.pdf_complex_e2e` (complex, unchanged) and `python -m tools.pdf_complex_e2e --fixture scan --wasm <pinned asset>` pass.
- `python -m tools.pdf_wasm_probe <asset> --fetch`: identical rasters, boundary probes passed.
- `xvfb-run -a -s "-screen 0 1920x1200x24" python -m tools.window_soak --cells 4x8 --memory-infra` with `--cycles 300` (default, `--arm no_webui_omnibox`, `--views courses`, `--views documents`) and `--cycles 500` (default): all passed, 0 orphans, 0 PDF failures. Also `--cycles 10 --cells 2x4 --views courses|documents` smoke runs.
- `xvfb-run python -m tools.startup_benchmark --batches 1 --samples 3` (Linux, still passes).
- Privacy: `tools/privacy_check.py --staged` before each commit (exit 0), `--tracked` after (169/0 at 7063650).

## Limitations / OPEN

- **CI**: no run after 20201f3 started; the private allowance resets on 1/12. Exact-HEAD certification of this iteration is one manual run of the three acceptance workflows on the final HEAD after the reset (D079).
- Physical M0–M16: no results.
- OPT-030:
  - CI attribution on the current Chrome, the course vs PDF comparison on CI and the idle probe have not run (§0).
  - The production switch (D076) is proposed, not applied.
  - The page renderer's Oilpan heap growth (about 50–60 KB per window, live Blink objects about 9 KB) and the browser process malloc growth remain; there is no DesMou retention in the DOM, listeners or the JS heap.
  - The local superlinear growth is intermittent (1 of 2 runs this iteration); the single role-separated observation places it in Chromium's top-chrome renderer, which D076 would remove.
- Windows/macOS real desktop startup and the scan classes on the Windows/macOS portable worker are defined in CI and have not run (§0).
- Non-embedded CJK renders blank (D077, a notice is planned for T007).
- Intermittent Windows portable failure: not recurred; OPEN.
- Planner/editor ownership beyond the single-realm move, and the backend scoped-capability review for the flagged NativeApp path: unchanged, OPEN.

## Corrections (iteration 08, 28/11/2026)

From the independent read-only review of this iteration (D083):
- Finding 3 and 3b: "inside the instrumented heaps" means bounded by the reported heap sizes (review R-05); a remainder ≤ 0 does not prove that nothing grew outside them.
- The role `renderer` held 2 processes in these runs (review R-06), so "page renderer" is the role's sum; iteration 08 checks it with the `no_spare` arm.
- Finding 3b: the PDF view cost is about 6.9 KB per move (13.8 KB per round trip), not 3.5 KB (review R-09); the course-only remainder was +0.1 MB (review N-04).
- Finding 1: whether a timer or a window count starts the on-device model service stays a hypothesis until the idle probe runs (review R-10).
- §4, Type 1: the PFB's charstrings used several pairs per `rlineto` (a Type 2 form); pdfium accepted them. Iteration 08 emits one pair per `rlineto` and tests it (review R-03).
