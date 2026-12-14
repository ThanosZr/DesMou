# DesMou 0.49 · Pearl Drive

The lab `lab-desmou-0.49.0-pearl-drive` starts at `4132f5d96ec1e82a7c014d656a7060e5d1641919`. On 14 December the 0.48 lab and main pointed to that commit. Its Foundation 49178376000, Browser 49178375999, WASM 49178376039 and Package 49178376065 runs had 4, 11, 3 and 3 successful jobs. Verify the four new runs separately against the published 0.49 commit. Retain every lab branch. Promotion of 0.49 needs separate approval.

## Try it

Open the drive, choose Ibiza and press **Περλέ / Pearl**. This resets the trip, chooses daylight and enables assisted driving. The camera moves along the driver's side, follows the car towards the village and visits the terrace. At 154 m it follows the car again. The cuts depend on the position along the road. Steering, reversing, braking or turning off assistance returns the view to the car. Select Chase for continuous manual driving. Flyby still starts at dusk. Ibiza Flight remains the startup and Home default. Explicit Miami and panorama choices are unchanged.

The independent ten-second comparison places the Spyder Pearl reference on the left and High WebGL on the right. It samples 240 frames after 42 integration steps of 75 ms, starting near 19.6 m. The right view uses the shipped camera, geometry and paint with no recolouring or composited people. It advances the clock at 24 samples/s. Playback rate does not measure renderer speed. The film is review material outside the application. SHA-256 of DesMou-Pearl-049.mp4 is `f46fe4fd0e6ce7a6fce0b85896f2e0ba893548e18ff8d162390a842729b285b9`.

## Rendering and limits

- The roadster uses a swept windscreen, tan trim, two instrument housings, split spokes, orange calipers and revised intakes and rear lights. The shared vehicle changes also apply in Miami. The island car uses an sRGB #92D6FF base with clearcoat, iridescence and filtered environment lighting. High and Ultra add a 320 × 160 or 512 × 256 side reflection during the driver views. That local pass hides vehicles, restores render state and releases its target on close. It approximates the landscape seen from a single point.
- The driver wears daylight glasses. Hair strips and sleeves move with the rig. The café at station 121 has three whitewashed buildings, shutters, balconies, flowers, table settings, lamps and parasols. Two seated skeletons independently reach, gesture, breathe, blink and move their jaws, with motion suppressed under reduced motion. The close cuts narrow the shadow camera. All new geometry is authored here or derived from the existing documented assets. No additional external media or network dependency was added.
- The two patrons share the underlying anatomical model. Facial differentiation, gaze at grazing angles, clothing, foliage, the car silhouette and light transport still fall short of the film. There is no general hand-to-object collision solver for the café. The guests are distance culled. Owner assessment of the moving footage remains open.

## Local measurements

One Chrome headless session on Windows, ANGLE D3D11, RTX 5060 Laptop GPU. The fixed view was 960 × 540 CSS pixels at device pixel ratio 1. Start time includes mounting with locally installed assets through the first Pearl draw and a one-pixel readback. The four mounts ran in table order, sharing browser caches. Each timing series used 24 draws with readback after five warm-ups, advancing by 75 ms per draw. Calls and triangles are the final visible render pass. These short measurements exclude installation and are sensitive to background load, caches and driver compilation.

| Tier | First draw (s) | Frame median (ms) | Frame p95 (ms) | Calls | Triangles |
| --- | ---: | ---: | ---: | ---: | ---: |
| Low | 12.66 | 5.2 | 12.2 | 193 | 880770 |
| Medium | 5.02 | 4.2 | 4.6 | 194 | 937671 |
| High | 5.33 | 9.8 | 13.6 | 194 | 1042164 |
| Ultra | 4.89 | 7.1 | 19.0 | 194 | 1157364 |

All four sessions returned GL error 0. The contact harness exercised 70 poses. Finger clearance was 0.099–0.120 mm and minimum wheel-to-clothing clearance was 37.37 mm. Dashboard and cushion tests measured zero penetration. The isolated harness now decodes embedded GLB images through the image loader used by the app. Check startup time, memory, full-course driving with optional physics and slower devices separately.

## Study and publication

Open **Δική μου λύση / My solution** before revealing steps. Try a Markdown draft with TeX, expand Preview and save with the button, Ctrl+S or Command+S. The private library keeps the text with this source revision. An empty save removes it. Older versions can be read from history. A competing edit must be read before an explicit overwrite. Updating a step cannot silently resolve a draft conflict. Preview uses the existing safe Markdown renderer and optional local math assets. This adds no GitHub write, automatic recovery or public submission action.

For R52, [P10](DESMOU_SANDBOX_TEST.md) checks the merged Markdown files, independent approvals and signed-out course stamp against the default branch. The live sandbox still lacks its roles, CODEOWNERS, submission template and two rulesets. A licensed submission by a Solver, two independent Reviewers, Coordinator approval and merge, and a real signed-out verification are pending. A real student's clean-device session and the distinct School deployment remain open. D462 still governs readiness.

## Checks

Run `python -m unittest tests.test_study tests.test_sandbox_readback`, the JavaScript contracts, `python -m tools.study_e2e`, `python -m tools.ocean_drive_e2e` and the contact harness with the prepared browser assets. Locally the 17 targeted tests and all 40 JavaScript test scripts passed. Chrome checked the two-window draft conflict and mobile layout, wheel poses, both route switches and the Pearl control. The full local Windows discovery ran 956 tests with 38 skips, eight MiKTeX compile failures and two errors. The loopback native-window test passed on isolated repeat. Credential Manager refused the test write. Retain those local limitations separately from hosted CI.
