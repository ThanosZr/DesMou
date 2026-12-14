# DesMou 0.52.0 · Ibiza Flight · Brisa

## Scope and baseline

The candidate `lab-desmou-0.52.0-brisa` follows [0.51.1](DESMOU_MOTION_051.md) at `ae1cdf1c27589ef77219b21380dd4020b04e1209`. The four push workflows on **that parent** passed 21 jobs, [Foundation](https://github.com/ThanosZr/DesMou/actions/runs/49325896333), [Package](https://github.com/ThanosZr/DesMou/actions/runs/49325896483), [Portable WASM](https://github.com/ThanosZr/DesMou/actions/runs/49325896313) and [Browser](https://github.com/ThanosZr/DesMou/actions/runs/49325896418) after its failed-job retry. Main remains at `bcc569cff09d5733274180e2bf4e23106d7d4fbd`. Verify the four workflows on the new commit separately. Keep every lab. Promotion needs owner authorization.

## Film review

The final master is DesMou-Brisa-Toast-052.mp4, SHA-256 `2b89590f7a902a05a0a82ae2d60584bdae7d04351994b78e1230d5c85c93eeb7`. Keep full-resolution production sources outside the repository. Entry and Home use local 720p MP4 or WebM, plus independently controlled M4A or Ogg music. Existing poster and driving options stay available. See [credits](../web/ocean-drive/credits.html).

| Time | Change and visual checks |
| --- | --- |
| 0–6.75 s | Rear views of the pilots retain an independent neck transform and the original roll. Check the less rippled leg and arm panels, glove outlines, canopy and hang-glider harness against the sea. The panoramic horizon has limited parallax. |
| 6.75–19 s | A rear axle trajectory drives body placement, four rolling distances and individual front steering angles. The 11–14 s tracking insert is a slower take. The inside front wheel turns more. Exposure integrates wheel spin. |
| 19–24.75 s | Irregular roof bearings, masonry, railings, weathering, paving, lamps, market stalls, distant figures and vegetation. Curved arches, a cast bell with yoke, a minute dial and timber replace simplified shapes. The 24-exposure transition pulls focus across the bay. This fictional square is inspired by Ibiza. |
| 24.75–30 s | A slimmer guest raises his right hand with four fingers toward the camera. The two guests face each other. The beer stays clear of both mouths. The rims meet at frame 650 (27.083 s), followed by an asymmetric nod and release. A separate light title treatment leaves the faces visible. Calibrated 3D surfaces carry generated appearance and use articulated transforms with limited facial motion. |

The Brisa instrumental has 14 bars at 112 bpm. Passing cars cross the view at 25.633 and 26.546 seconds. Their straight lanes use zero steering and 33.25 and 31 m/s respectively. Engine pitch and stereo position follow the same passes. The glass transient is keyed to the contact frame.

For the chase and insert a 240 Hz finite difference check compared each wheel path with its nominal integrated arc and heading. Maximum discrepancy was under 0.094 degrees and under 0.01 mm of accumulated distance per uninterrupted section. This is a numerical consistency check on a cinematic kinematic model. It excludes tyre slip and transitions between takes. The 1080p master decoded to 720 frames at 24 fps with 48 kHz stereo. No black or consecutive duplicate frames were detected. Chrome on the build host completed the preloaded master and both local HTTP encodes with zero stalls or playback drops in the recorded run. WebM reported 30.008 s with Opus, MP4 30 s. Check effects, music, loop off, last frame, replay, reduced motion and fit at 390 and 1440 px. Physical phone playback remains open.

## S007 · Private results

Documents and private notes start together and can appear independently. If notes arrive first, the user can focus one without its position changing when documents arrive. Each result group has a pending state. Escape or another query invalidates outstanding work. Retain the two backend scopes, pagination, revision guard, notes-only copy, and exclusion of private attempts. Reproduce the synthetic timing with `python -m tools.study_paint`. See [OPT-078 and OPT-079](DESMOU_OPTIMIZATION_02.md) for scope and variance. The test uses an ephemeral seeded origin and a headless browser.

Local checks covered both video codecs and switches, 40 JavaScript test scripts, 86 study, settings, sandbox and search tests, plus 74 PDF tests with 11 platform or runtime skips in that group. A synthetic first-attempt exercise covered revision conflicts and private copy. School demo checks returned four courses, 84 exams, 28 suppressed groups, HTTP 304 and offline use.

## Open work

Observe an actual student attempting a problem before revealing the steps, finding a saved note, and copying the current revision. The read-only [R52 sandbox](https://github.com/desmou-sandbox/desmou-solutions-sandbox) check found README only at `1b8ada65380028cd084a5574694715a6f277b85d`, unprotected main, no rulesets and no PRs. Arrange [roles and protection](DESMOU_SANDBOX_SETUP.md) before the licensed review by two independent reviewers and a coordinator. Run signed-out [P10](DESMOU_SANDBOX_TEST.md) after the real merge. School hosting remains separate under D462.
