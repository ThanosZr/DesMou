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
