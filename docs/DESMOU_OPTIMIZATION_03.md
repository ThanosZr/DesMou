# DesMou · Optimization and independent review register, part 3

[Part 2](DESMOU_OPTIMIZATION_02.md) · [Testing](DESMOU_TESTING.md) · [D556](DESMOU_DECISIONS_09.md)

## OPT-094 · Repeated raster requests and viewer lifetime, continued

### Linux evidence from 0.66.0

Commit `23fd259f9d97a343a65cbe4bef696a031473488f`, Ubuntu X11 and Chrome 158.0.8127.88. Each paired job ran 500 document cycles first, then 500 course cycles. All five arms had 12 Chrome processes per sample. Fit PSS in KiB per 100 cycles to the closed samples at cycles 100, 200, 300, 400 and 500. Anonymous mappings are included in renderer PSS. See the [Browser run](https://github.com/ThanosZr/DesMou/actions/runs/49925973030) for the workflow commands and the retained successful jobs.

| Layout | Scope | PDF | Courses | PDF minus courses |
| --- | --- | ---: | ---: | ---: |
| [4 windows, 8 views](https://github.com/ThanosZr/DesMou/actions/runs/49925973030/job/153876771332) | All processes | 56811.0 | 30765.7 | 26045.3 |
| 4 windows | Renderers | 41238.9 | 25439.9 | 15799.0 |
| 4 windows | Anonymous renderer mappings | 40871.2 | 25150.0 | 15721.2 |
| 4 windows | Main process | 12587.7 | 3243.1 | 9344.6 |
| [8 tabs in 1 window](https://github.com/ThanosZr/DesMou/actions/runs/49925973030/job/153876771454) | All processes | 28421.0 | 2188.5 | 26232.5 |
| 8 tabs | Renderers | 7649.2 | 2153.3 | 5495.9 |
| 8 tabs | Anonymous renderer mappings | 9189.7 | 2104.0 | 7085.7 |
| 8 tabs | Main process | 18288.8 | 3.7 | 18285.1 |

The excess fell from 40.8 to 25.4 MiB per 100 cycles in the window comparison and grew from 19.5 to 25.6 in the tab comparison. The directions differ. The [mixed 4×8 session](https://github.com/ThanosZr/DesMou/actions/runs/49925973030/job/153876771835) on a separate runner took 393.8 s. Slopes were +40503.5 overall and +31993.9 for renderers. Steady growth was +243794 KiB PSS, +1150744 JavaScript heap bytes, +301 nodes and no additional documents or listeners. Closed samples showed no surviving windows, pages, hosts or PDF processes.

### Attached image controls after 0.66

Windows and headless Chrome 159.0.8154.59. Repeat the detached control in part 2 with one reused image, detached or attached at 256×320 CSS pixels. Remove its source immediately after decode or after two requestAnimationFrame callbacks. Run all four cases in the order shown, then in reverse. Each pair is the first and second observation of private memory slopes in KiB per 100 cycles at the five points above. Keep Linux PSS separate.

| Image and timing | Browser | Three renderers | GPU |
| --- | ---: | ---: | ---: |
| Detached, immediate | −284.0 / −172.0 | 3230.8 / 2165.6 | 3583.6 / 3691.2 |
| Attached, immediate | −247.6 / −30.4 | 4169.6 / 4885.6 | 19688.4 / 47469.6 |
| Attached, two frames | −605.2 / −608.8 | 3134.4 / 3572.4 | 277.6 / 506.4 |
| Detached, two frames | −444.4 / −470.4 | 2200.4 / 3275.6 | 4112.8 / 750.0 |

Each run verified 4001 PNGs and decodes including startup. Final counters were 2211 nodes, 368 listeners, three documents and one remaining URL for the initial viewer before cleanup. No page errors or outside requests. The attached two-frame GPU already used 477252 and 479208 KiB at cycle 100. Timing changes the workload. A small slope can accompany high absolute use.

### Viewer controls during 0.67 development

On the same Windows Chrome version, use a fresh headless browser and one attached `pdfPanel` for each case. The disposable local driver invoked as `python probe.py base T A TAX TA` remained outside the repository. Seed the synthetic cache and return the same PNG from page 1 of the five-page complex fixture at zoom 90 (360×270 pixels, 10425 bytes). In the page, supply a fresh Response over those bytes to each preview request and check every SHA-256. Keep real blob URL creation, image.decode(), unmount and cleanup. Invoke Retry eight times per cycle for 500 cycles, targeting 20 ms per operation including decode. After the first successful load and every 100 cycles, collect garbage, simulate critical memory pressure, wait 500 ms, collect again and sample private memory. The initial reading is outside the slope fit.

| Mounted components | Browser initial / slope | Three renderers initial / slope | GPU initial / slope | Elapsed work, s | Over 20 ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Viewer alone | 41868 / −91.6 | 108436 / 13387.6 | 172720 / −1724.8 | 81.9 | 6 |
| Text tools only | 41004 / 2534.0 | 113392 / 44472.4 | 172316 / −1212.0 | 82.7 | 107 |
| Annotations only | 41472 / 162.0 | 107796 / 13118.4 | 172208 / −851.2 | 84.1 | 271 |
| Both with returned draw callbacks suppressed | 41220 / 76.4 | 109636 / 13642.4 | 173600 / −1660.0 | 82.5 | 58 |

Initial values are KiB and slopes are KiB per 100 cycles. Each completed arm checked 4001 rasters and successful loads, three documents and a single live URL before cleanup. The harness reported no page error or external request. The final node and listener counts were respectively 2156/323, 2261/355, 2181/330 and 2286/362. The full viewer with both callbacks active reached cycle 400 and then timed out. Exclude it from fits. Other local tests were running and Windows reported insufficient virtual memory. The reverse sequence did not complete.

The larger renderer slope with text tools warrants a repeat with no concurrent workloads. Test the returned draw and clear callbacks of `ptMount` separately, then isolate the work inside them. Keep the same cadence and record missed deadlines. The experiment has one complete observation per condition and no complete full-viewer control. No leak diagnosis, speedup or production change follows from it.

### Linux evidence from 0.67.0

Commit `774c4238d33963432bc325ef6e88400081783b08`, Chrome 158.0.8127.88 on Ubuntu X11. Each paired job ran 500 PDF cycles then 500 course cycles with 12 processes per closed sample. Slopes in KiB PSS per 100 cycles use cycles 100, 200, 300, 400 and 500. Anonymous mappings are a subset of renderer memory.

| Layout | Scope | PDF | Courses | PDF minus courses |
| --- | --- | ---: | ---: | ---: |
| [4 windows, 8 views](https://github.com/ThanosZr/DesMou/actions/runs/50111836327/job/154510591386) | All processes | 64767.6 | 29744.2 | 35023.4 |
| 4 windows | Renderers | 50204.8 | 25691.9 | 24512.9 |
| 4 windows | Anonymous renderer mappings | 50130.0 | 25251.6 | 24878.4 |
| 4 windows | Main process | 13457.4 | 2409.8 | 11047.6 |
| [8 tabs in 1 window](https://github.com/ThanosZr/DesMou/actions/runs/50111836327/job/154510591036) | All processes | 24206.8 | 2294.2 | 21912.6 |
| 8 tabs | Renderers | 8370.8 | 2248.0 | 6122.8 |
| 8 tabs | Anonymous renderer mappings | 10188.6 | 2188.4 | 8000.2 |
| 8 tabs | Main process | 14163.4 | 2.2 | 14161.2 |

The separate [mixed 4×8 run](https://github.com/ThanosZr/DesMou/actions/runs/50111836327/job/154510590738) took 415.2 s. Slopes were +48037.6 overall and +39012.9 for renderers. From cycle 1 to 500, PSS rose 252958 KiB, JavaScript heap rose 1165016 bytes and node count rose 157. Document and listener counts did not grow. No surviving pages, hosts, PDF workers or OS windows after the last return. The four-window excess increased relative to 0.66 while the tab excess fell. There is no consistent improvement across layouts.

### Isolating ptMount on the 0.67 baseline during 0.68 development

Windows, Chrome 159.0.8154.59, one fresh headless browser, server and synthetic profile per completed arm. Keep both text tools and annotations mounted. Enable or suppress only the returned `ptMount.draw` and `ptMount.clear` callbacks. Run all four combinations and reverse the order. The first draw-only start with a reused server timed out before sample zero. Exclude it and start each arm independently.

As above, use eight retries per cycle with a 20 ms target per operation including decode. Count operations taking at least that long before the pacing wait. Collect garbage, signal critical memory pressure, wait 500 ms and collect again before each sample. Each cell gives initial Windows private KiB followed by slope in KiB per 100 cycles. Fit only the same five post-baseline samples. These values cannot be added to Linux PSS.

| Active callbacks in run order | Browser | Three renderers | GPU | Work, s | Missed pacing targets |
| --- | ---: | ---: | ---: | ---: | ---: |
| Both | 42308 / +2642.0 | 111744 / +46720.0 | 172476 / -1168.8 | 83.2 | 178 |
| Draw only | 40764 / +3266.0 | 110088 / +47194.4 | 172296 / -1435.2 | 84.1 | 308 |
| Clear only | 41288 / +310.8 | 111604 / +12885.2 | 170044 / +10226.8 | 87.4 | 632 |
| Neither | 40312 / +359.6 | 114104 / +12357.2 | 173316 / +12626.8 | 86.5 | 561 |
| Neither | 40972 / +172.0 | 109680 / +13224.8 | 172040 / +7536.8 | 87.0 | 592 |
| Clear only | 40104 / -82.8 | 108736 / +12757.2 | 172916 / -1658.0 | 94.8 | 553 |
| Draw only | 41192 / +3204.8 | 109268 / +45002.0 | 175652 / -1556.8 | 84.1 | 297 |
| Both | 41912 / +2732.0 | 114708 / +47305.2 | 172576 / -1878.0 | 83.2 | 194 |

All eight completed arms verified 4001 identical raster digests, loads and calls to each callback wrapper. All samples had 2286 nodes, 362 listeners, three documents and one live URL. Cleanup left zero URLs. No page errors or outside requests. The higher renderer slope followed draw in both orders. Clear alone was much closer to neither. Missed pacing targets varied and the raster replay supplies no backing PDF for live text extraction. These controls do not establish which work inside draw accounts for the difference, a leak, or a production fix.

The original measurement used a disposable driver. For a repeatable version with additional text request counters use `python -m tools.study_redraw` on Windows with Chrome, Node Playwright, Pillow and PDFium. Use `--smoke` for five cycles without a fit. The optional `both cached cached both` sequence contrasts the normal text route for the synthetic file reference with one successful synthetic empty-text reply that seeds the viewer cache. Check the actual request and error counts. A successful empty reply changes both network activity and text work. Separate those effects before considering any viewer change. Retain the real PDF suites and the long window sessions.

In the Windows smoke run on the 0.68 candidate, both and draw alone each attempted 41 text reads with 41 non-success responses over five cycles plus setup. Cached made one successful synthetic text request. Clear alone and neither made none. Each arm checked 41 raster loads. This is a material workload difference in the replay harness. Do not equate the draw contrast with a cost of DOM painting or extrapolate failed reads to a working renderer. The short smoke series has no slope estimate.

### 0.68.0 · Linux sessions

Commit `48f14591e39f6818610d64859e6fda82b283aeb9`, [Browser attempt 1](https://github.com/ThanosZr/DesMou/actions/runs/50121676350/attempts/1). Chrome 158.0.8127.88 on Ubuntu X11. Each job measured 500 PDF cycles then 500 course cycles with 12 processes per closed sample. PSS slopes in KiB per 100 cycles use cycles 100, 200, 300, 400 and 500. Anonymous mappings are included in renderer PSS.

| Layout | Scope | PDF | Courses | PDF minus courses |
| --- | --- | ---: | ---: | ---: |
| [4 windows, 8 views](https://github.com/ThanosZr/DesMou/actions/runs/50121676350/job/154545188996) | All processes | 57979.9 | 29433.1 | 28546.8 |
| 4 windows | Renderers | 41799.8 | 24323.9 | 17475.9 |
| 4 windows | Anonymous renderer mappings | 41920.8 | 24175.6 | 17745.2 |
| 4 windows | Main process | 12881.3 | 3363.4 | 9517.9 |
| [8 tabs in 1 window](https://github.com/ThanosZr/DesMou/actions/runs/50121676350/job/154545188674) | All processes | 25390.0 | 1941.4 | 23448.6 |
| 8 tabs | Renderers | 10747.2 | 2060.2 | 8687.0 |
| 8 tabs | Anonymous renderer mappings | 9884.4 | 2127.6 | 7756.8 |
| 8 tabs | Main process | 14100.0 | 3.4 | 14096.6 |

The separate [mixed session](https://github.com/ThanosZr/DesMou/actions/runs/50121676350/job/154545189079) took 472.4 s at 4×8. The slopes were +46135.4 overall and +38059.1 for renderers. From cycle 1 to 500 PSS grew 253839 KiB, JavaScript heap grew 1178780 bytes, nodes increased by 43, and documents and listeners showed no net growth. No pages, hosts, PDF workers or OS windows remained. The PDF excess persisted in both comparisons.

### 0.68.0 · Windows text and HTTP controls

Windows private memory, Chrome 159.0.8154.59. One new server and profile per arm, 500 cycles, 4001 verified raster loads each. The 20 ms target includes decode. Each cell gives the initial KiB and slope in KiB per 100 cycles at the five post-baseline samples. The callback controls above on 0.67 had renderer slopes of 46720.0 / 47305.2 with both, 47194.4 / 45002.0 with draw only, 12885.2 / 12757.2 with clear only and 12357.2 / 13224.8 with neither.

| Series and arm in order | Browser | Three renderers | GPU | Work, s | Missed targets |
| --- | ---: | ---: | ---: | ---: | ---: |
| cache both | 39708 / +2732.8 | 109912 / +46599.2 | 170024 / -1484.8 | 90.1 | 235 |
| cache cached | 41244 / +101.2 | 111624 / +12388.4 | 173584 / +8461.2 | 87.6 | 705 |
| cache cached | 41064 / -104.0 | 110628 / +12726.0 | 172040 / +1236.8 | 99.4 | 613 |
| cache both | 40816 / +2965.2 | 113324 / +46285.6 | 172120 / -1786.8 | 83.9 | 290 |
| http both | 41068 / +3446.8 | 117224 / +46524.8 | 169892 / -1515.2 | 83.3 | 202 |
| http mockfailure | 40888 / -17.2 | 112892 / +12645.6 | 172400 / -1203.2 | 86.8 | 630 |
| http mockfailure | 41344 / +494.8 | 110988 / +12368.0 | 173436 / +2244.0 | 84.8 | 381 |
| http both | 39796 / +2577.6 | 110728 / +46700.0 | 171836 / -1302.8 | 83.7 | 217 |

In `python -m tools.study_redraw both cached cached both` the synthetic reference has no backing text document. Each both arm produced 4001 unsuccessful text requests. Each cached arm produced one synthetic empty success that the viewer reused. This changes both work and outcome.

The separate local HTTP driver delivered 4001 identical empty 404 responses to the viewer in every arm. Both made 4001 real loopback requests. Mockfailure made one and replayed the same status in the page. Two underlying non-success responses differed in the last arm before normalization. Exclude an earlier interrupted attempt with insufficient diagnostics. The higher renderer slope followed repeated HTTP activity even when the viewer received the same failure. This does not identify a production leak or show a fix.

### Successful text controls during 0.69 development

Run `python -m tools.study_redraw reuse replay headers consume consume headers replay reuse` with the Windows setup above. Add `--smoke` for five cycles without a fit. The five-page complex PDF is generated locally. PDFium supplies the first page raster, 39 text characters and character boxes from the actual fixture. The harness registers those PDF bytes in a temporary workspace and seeds the bounded server text cache with its validated 870-byte JSON response. No user files. No worker launch per reload. The real authenticated text handler serves the first read in every arm. Check the viewer's text layer, exactly one viewer text request, every raster digest, decode, draw, clear, process counts and URL cleanup.

| Control | Additional work after each viewer reload | HTTP 200 | Total responses | Bodies read |
| --- | --- | ---: | ---: | ---: |
| reuse | The viewer uses its existing page text | 1 | 1 | 1 |
| replay | Construct a fresh local Response and verify its text | 1 | 4001 | 4001 |
| headers | Fetch the same page, check the status, leave the body unread | 4001 | 4001 | 1 |
| consume | Fetch the same page, check the status and verify the full text | 4001 | 4001 | 4001 |

Only the added probes issue repeated reads. The viewer keeps reusing its page text. The 20 ms budget includes any extra operation. The initial reading stays outside the fit. Keep the successful-response controls separate from failed reads, packaged worker tests and Linux PSS.

Windows Chrome 159.0.8154.59, 500 cycles per arm, 4001 verified loads each. The first consume attempt stopped before returning a complete series. Its cause is unknown. Exclude it and resume in a fresh session. The probe now emits only a fixed failure category, phase and sample count on error. Local automated checks overlapped part of the reverse sequence. These are exploratory observations with recorded pacing overruns.

| Order | Control | Browser | Three renderers | GPU | Work, s | Missed targets |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | reuse | 40808 / -62.4 | 112360 / +26539.6 | 177444 / +7248.0 | 89.9 | 768 |
| 2 | replay | 42732 / -193.6 | 112612 / +24618.4 | 175256 / +2868.4 | 90.4 | 780 |
| 3 | headers | 40808 / +3117.6 | 113780 / +77542.4 | 172944 / -1146.8 | 91.4 | 911 |
| 4 | consume | 40808 / +73.6 | 114552 / +38481.2 | 173004 / -1384.4 | 88.5 | 732 |
| 5 | consume | 42064 / -74.4 | 117532 / +38792.4 | 172004 / -1857.2 | 97.8 | 1515 |
| 6 | headers | 41196 / +2643.6 | 114308 / +79078.4 | 178752 / -1614.0 | 95.3 | 855 |
| 7 | replay | 40204 / -151.6 | 112436 / +25737.2 | 173304 / -580.0 | 87.6 | 518 |
| 8 | reuse | 40108 / +23.2 | 111668 / +25556.4 | 176644 / +11340.8 | 92.1 | 939 |

Each sample had three documents, 2310 nodes, 362 listeners and one live URL. All arms closed with zero URLs and no page or outside request errors. Each memory column shows initial KiB and signed slope in KiB per 100 cycles. Both orders placed headers highest, consume in between, and reuse close to replay. Compared to consuming the same successful responses, leaving their bodies unread added 39061.2 and 40286.0 KiB per 100 cycles in the renderer group. Timing and the observation tools themselves may affect retention. Nothing here proves a leak or a production improvement.

Next, isolate routing instrumentation with the same successful response and duration, keeping network isolation and request counting intact. Retain the successful viewer cache as the ordinary workload. Test handling of non-success bodies independently before considering a product change. Do not equate synthetic repeated fetches, application reloads and the Linux window sessions.

### 0.69.0 · Linux observations retained separately

Chrome 158.0.8127.88. Each cell gives total browser PSS / renderer PSS slopes in KiB per 100 cycles, at cycles 100 through 500. The first pair in each content comparison ran PDFs before courses. The mixed series has a different workload.

| Browser run | Mixed 1×1 | Mixed 4×8 | PDF minus courses 4×8 | PDF minus courses 0×8 |
| --- | ---: | ---: | ---: | ---: |
| [Initial](https://github.com/ThanosZr/DesMou/actions/runs/50137294636) | 21425.3 / 6984.2 | 43893.6 / 36372.4 | 28997.9 / 19858.4 | 25831.6 / 5066.6 |
| [D565](https://github.com/ThanosZr/DesMou/actions/runs/50146139482) | 21939.5 / 8939.7 | 40097.3 / 32225.1 | 31193.7 / 22251.3 | 22742.8 / 7253.4 |
| [D566](https://github.com/ThanosZr/DesMou/actions/runs/50164156128) | 18531.0 / 5641.0 | 44698.3 / 35867.4 | 27108.8 / 17818.1 | 25670.1 / 4559.8 |

The certified D566 [mixed](https://github.com/ThanosZr/DesMou/actions/runs/50164156128/job/154694768178) 4×8 series lasted 454.8 s with 12 processes at each point. The [4×8](https://github.com/ThanosZr/DesMou/actions/runs/50164156128/job/154694768033) comparison showed more of the difference in renderers. In [tabs](https://github.com/ThanosZr/DesMou/actions/runs/50164156128/job/154694768091) the main process contributed 18024.7. The PDF run there counted 13 processes at 400 and 12 elsewhere. Keep Linux PSS distinct from Windows private memory.

### 0.70.0 · OPT-094 · Does Playwright routing explain the growth?

Run `python -m tools.study_redraw --routes headers` on Windows. The independent variable is the Playwright route callback and its interception machinery. Both paths count requests from the context and the page. Both block service workers and disable browser HTTP caching. The same loopback proxy refuses traffic outside the exact test origin. In a separate control Chrome reached the allowed port and the proxy rejected a second local port before its server received any request.

Use fresh Chrome processes in routed, direct, direct, routed order. Five blocks of 800 redraws follow the baseline. Each block targets 24 seconds including idle time before memory sampling. The inner 20 ms target, overruns and actual work time remain visible. Exclude an incomplete block, a missed block deadline or a counter mismatch. A normal viewer uses the first 870-byte successful response and reads the text once. Only the synthetic headers arm requests another 4000 responses and leaves their bodies unread. The consume arm reads each body. Failed responses and the old unavailable-text run belong outside this comparison.

Windows Chrome 159.0.8154.59, successful headers, 500 cycles per row. Each memory column shows initial KiB and change in KiB per 100 cycles fitted to points 100 through 500. The active time excludes block padding and sampling. All five blocks met the target in each included run.

| Order | Route | Browser | Three renderers | GPU | Active s | Missed 20 ms targets |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | routed | 40368 / +2392.4 | 112392 / +76250.4 | 173300 / −2366.4 | 87.7 | 538 |
| 2 | direct | 39336 / +2362.8 | 116624 / +80678.4 | 177920 / −1466.0 | 83.6 | 193 |
| 3 | direct | 40064 / +2245.2 | 113896 / +78113.6 | 171392 / −1812.8 | 91.9 | 914 |
| 4 | routed | 41188 / +2410.8 | 112556 / +77228.4 | 176464 / −2766.0 | 93.6 | 1051 |

All four included sessions observed 4001 successful text requests with 4001 or zero route callbacks respectively. No page errors, outside requests or outstanding URLs at close. Excluded an early incomplete routed run with unknown cause and one incomplete direct run with a fetch failure. Restarted the reverse pair in fresh sessions. Other checks overlapped some measurements. A preliminary smoke run failed at cleanup without isolating the reason. The revised check distinguishes local object URLs and data URLs from outside traffic.

Renderer growth persisted when the Playwright route was absent. The two direct slopes exceeded the corresponding routed slopes by 4428.0 and 885.2. The browser still emitted request events in both configurations. These observations cannot establish a leak, a causal difference between routes or any improvement to normal viewer use. Compare consumption and single-read controls separately before investigating the failed-response path.

### 0.70.0 · OPT-094 · Successful response controls

The [D570 code](https://github.com/ThanosZr/DesMou/commit/b659efbe69f70048c202db933d63a5bef420c365) also ran with `--routes consume` and `--routes reuse` in the same order as headers. Each of the eight new Windows sessions completed 4001 verified image loads, 500 cycles, no missed 24 s block, no text error and no URL left after cleanup. The renderer column sums private memory over three renderers. Each cell below shows the slope in KiB per 100 cycles.

| Control | Text requests | Bodies read | Routed | Direct | Direct | Routed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| headers | 4001 | 1 | 76250.4 | 80678.4 | 78113.6 | 77228.4 |
| consume | 4001 | 4001 | 38806.4 | 38489.2 | 38916.8 | 38697.6 |
| reuse | 1 | 1 | 24853.2 | 25237.6 | 24209.6 | 25552.8 |

Reading every response reduced the observed slope in each comparison. The viewer itself requested text once in every session. Only the harness added the other 4000 requests. Growth remained with reuse and direct observation. The arm order, two observations per combination, synthetic raster and concurrent local work limit causal attribution. Next isolate unsuccessful responses with otherwise matched work. Preserve the working viewer and measure both request and body counts.

Separately, D570 Linux PSS (whole browser / renderer KiB per 100 cycles) measured [4×8 mixed](https://github.com/ThanosZr/DesMou/actions/runs/50178159675/job/154743703440) 43210.9 / 33498.1, [4×8 documents and courses](https://github.com/ThanosZr/DesMou/actions/runs/50178159675/job/154743703273) 54844.9 / 41632.2 and 28201.9 / 24030.9, [0×8 tabs](https://github.com/ThanosZr/DesMou/actions/runs/50178159675/job/154743703473) 25436.2 / 7638.5 and 2251.5 / 2244.5.

### 0.71.0 · Synthetic HTTP failures at matched load on Windows

Run `python -m tools.study_redraw --routes headers404 consume404`. The first authenticated PDF text response succeeds. For each of 4,000 repeated requests the disposable server changes the status of the same cached response to 404. Same endpoint, payload, checks and draw cadence. The viewer keeps the first result. Each fresh Windows Chrome 159.0.8154.59 session has five paced 100-cycle blocks, 24 s each, eight loads per cycle and six samples. Each ends with 4,001 draws, 4,001 observed requests, one success and 4,000 errors. Only the routed runs intercept requests. Read bodies count is 1 or 4,001 respectively. No missed blocks. The production server and viewer are unchanged by this experiment.

| Renderer private KiB per 100 cycles | Routed | Direct | Direct | Routed |
|---|---:|---:|---:|---:|
| headers404 | 76088 | 78414 | 78296.8 | 77678.8 |
| consume404 | 41639.2 | 39332.4 | 39854.4 | 40921.6 |

The separation by body consumption persists in both routing modes. Compare the earlier successful rows above. Different session times, concurrent development and two repetitions per cell limit inference. These results do not establish a leak or isolate a status effect. Next interleave successful and failed blocks across fresh sessions, sample idle recovery by process including GPU, and keep body policy and work fixed. No runtime cache or timeout change.

### 0.72.0 · Focused reader and OPT-094

The focused example loads 13 static entries (395,942 bytes) on the local server. A full application server for the same profile holds 130 (2,964,035 bytes). This is an asset count and payload comparison. It excludes Python objects, browser allocations, dynamic responses, optional packages and streaming media.

`python -m tools.study_redraw --status` ran four fresh direct Windows Chrome 159.0.8154.59 sessions. Same fixture, read every body, initial successful text load, five paced 100-cycle blocks with eight loads per cycle, no missed blocks. The middle two sessions returned 404 for all 4,000 repeated requests. The six active samples per session retain D575 controls. Sample again after 30 seconds idle without another pressure notification. Check unchanged work and process counts and exclude idle from the fit.

| Repeated status | Renderer slope | GPU slope | Renderer idle change | GPU idle change |
| --- | ---: | ---: | ---: | ---: |
| 200 | 38520.8 | -2849.2 | -2148 | -285460 |
| 404 | 41655.2 | -1551.6 | -1412 | -284668 |
| 404 | 40629.2 | -2369.2 | -1652 | -284356 |
| 200 | 36876.4 | -2437.2 | -1484 | -284780 |

Slopes are private KiB per 100 cycles. Idle changes are private KiB from the last active point to the idle sample. GPU process memory falls substantially during idle. Renderer memory remains close to its last active level. The two 404 slopes are higher than the two 200 slopes here. The small sample, sequence and concurrent local work do not establish causality or a leak. Next distinguish retention after panel disposal from idle with the panel mounted, reversing the sequence. No viewer cache policy change from this experiment.

For the mixed PDF fixture inspect signed event wait minus requested milliseconds, the largest step and counts above 20 and 100 ms of excess. A cancelled wait can wake early. In the smoke profile the existing paint deadline reports which callback is still missing and document visibility at timeout. A callback is only a scheduling signal, not proof of pixels on screen.

## 0.73.0 · 18 December 2026 · Selected offline solutions

Windows Chrome, `python -m tools.study_redraw --dispose`. Four fresh direct sessions, 404/200/200/404. Keep 4,001 requests and bodies, 500 cycles, six active samples and 30 seconds idle. Release the panel and injected hooks, require zero live object URLs and a disconnected panel, then measure after another 30 seconds without a new pressure notification. Reject process changes and extra work. Report the second delta relative to the mounted idle sample. Neither idle reading enters the active fit. Elapsed time and release are confounded. Compare repeated controls before attributing a leak.

On macOS WebKit only, after the 12-frame job is terminal, run the same 80-step demo on the same scheduler without driving frames. Report `pdf_without_frames` separately. Each scheduler budget is 10 seconds. An incomplete control cannot change the original result. Order, worker scheduling and background activity limit inference. No changes to the production viewer.

## 0.74.0 · OPT-094 · Matched idle control

On Windows run `python -m tools.study_redraw --paired` with local Chrome. Use `--smoke` for the short functional check only. Four new direct sessions consume all responses. After the first successful viewer request, use 404 with the panel retained, 404 with release, 200 with release, then 200 with retention. Keep the six active samples and 4,001 checked responses per session. Take two idle readings separated by at least 30 s, keeping the panel mounted during the first interval. In the retained condition require text, the same work counts, one live object URL and a connected panel. Release requires a disconnected panel and zero live URLs. Reject a change in process counts. No second pressure signal. Report the second minus first idle reading separately from the active slope. One pair per status is exploratory.

### Local results on Windows · Chrome 159.0.8154.59

The four sessions each completed 500 cycles, 4,001 checked responses, and two idle waits of at least 30 seconds. Synthetic raster and real local text endpoint. Private renderer memory in KiB.

| Repeated response | Second interval | Active slope per 100 cycles | Second idle minus first |
|---|---|---:|---:|
| 404 | Keep | 41,754.4 | −56 |
| 404 | Release | 39,949.2 | −3,756 |
| 200 | Release | 38,342.8 | −3,156 |
| 200 | Keep | 36,820.8 | −12 |

Release coincided with an additional decrease of 3,700 KiB for 404 and 3,144 KiB for 200. Both released panels had zero live URLs. The two retained panels still held one. The exercise ran during development, with other local tests sharing the machine. The diagnostic script stayed fixed. Four sessions cannot establish a leak, prove causality or predict production PDF performance.

## 0.75.0 · Waiting for device authorization

`wfPoll` used to rebuild the GitHub panel every two seconds even while the device state stayed pending. Keep the existing poll interval and leave the DOM intact while waiting so the verification link and selected code stay usable. Render status changes and explicit actions. Verify the pending state, retry and cancellation in the browser. No timing improvement claimed.
