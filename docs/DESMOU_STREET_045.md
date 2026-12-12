# 7th Street · 0.45.0 review · 12 December 2026

**Candidate, visual acceptance open.** The direct parent is 0.43.0 `c6bf810116604bd37c902b9326b929a95f58ab85`. The unshipped 0.44 tree `ef3c30f8e81b9183b0da8b45abac67e8d2429a48` was restored from commit `24515ff6af3e89a6a99ad61d6763a7ca26045402` and reworked on that base. D463–D464 and OPT-074 describe the recovered build. The [new measurements](evidence/opt075_street.json) describe this candidate. No release or CI result is implied.

## D465 · Model contract

The reusable scene engine owns installation, render scheduling, worker integration and the shared world conventions. `web/ocean-drive/assembly.js` collects surfaces, compatible instances and authored geometry for this Three.js scene. Models own deformers, local anchors, joints, materials and levels of detail. The mounted view owns camera, lighting and input. This preserves the renderer boundary of the general scene engine. The custom materials and skinning adapters in Ocean Drive still require Three.js.

The human can be instantiated without a cabin. Load the reviewed GLB scene as the second argument. All lengths are metres, rotations radians. The following calls are independent samples. Use one controller per frame.

```js
const person = buildHuman(THREE, gltf.scene)
scene.add(person.root)
person.stand()
person.pose({grip: {right: [.3, .7, .8, .8, .6]}, blink: .25, look: [.03, 0]})
person.walk(.12, .84)
person.sit(.52, .445)
person.stand()
person.reach(1, [.31, 1.28, .49])
```

`joints` exposes the controllable names for `pose({joints: {[name]: [x,y,z]}})`. There are 49 bones including 15 per hand. The code controls the two arms and legs, gaze, blink, breathing and separate finger chains. In-place walk, reach and sit are usable motion primitives. Playing a walk does not perform path planning, entry into a moving car, foot locking on arbitrary terrain or a universal human movement simulation. These are code controls. The normal scene chooses driving.

The CC0-derived [asset and rebuild recipe](DESMOU_HUMAN_ASSET.md) provide the head, textures, hand topology and clothing surfaces. Clothing uses weighted deformation and locally shaped folds. Secondary expression, gaze and breath are procedural. Short hair follows the head. No strand or cloth solver is active. The first hand fit cut into the steering rim by about 11.3 mm. Two calibrated grip corrections in the hand meshes resolve the tested contacts with the wheel section. They must be recalibrated for a materially different rim or hand.

Vehicle types are roadster, coupé, GT and track coupé. The two old internal names sedan and crossover resolve to GT and track for callers using historical fixtures. Parked and moving cars use the sport variants. The roadster can be inspected with either door and attached mirror moved through `openDoor(side, fraction)`, with wheels, lights and steering operated separately. Cabin occupancy can be cleared with `occupy(null)`. Articulated doors are specific to the roadster. A player and car are joined through `ROADSTER_STATION` in driver.js. Body posture follows the hip anchor, damped acceleration and steering. Fixed-length two-segment IK solves wrists and legs with pole directions and shoulder adjustment. The right foot interpolates between pedal anchors. Contacts use geometric constraints and sampled clearance tests. There is no general deformable body collision system or instrumented pressure measurement at the seat back.

### Checks and remaining defects

- 58,883 vertices, 107,636 triangles, 28 meshes, 4,155,416 geometry bytes for the isolated driver. The texture allocation model estimates 45,176,149 bytes with mipmaps. 44,167 skinned vertices checked. Tested independent walking and sitting over 121 samples each, reaching and individual joint controls.
- 35 steering positions with and without braking. Minimum sampled hand-to-rim clearance across the 70 poses was 0.099 mm and the largest of the minima was 0.120 mm. The probe evaluates 7,116 vertices per hand. Closest garment-to-wheel clearance 37.37 mm. Dashboard and cushion proxies returned zero penetration. Wrist and sole anchor errors below 1e-12 m describe numerical constraint closure. Vertex samples cannot rule out every triangle crossing, self-contact or transient intersection.
- The same crop on 0.43 shows a torso and simplified face. In 0.44 the face is anatomical but the shoulders and curled fingers still form disconnected-looking volumes. In 0.45 the skin, palm webbing, fingertips, weighted sleeves, shoes and collar hold together better. Finger spacing during strong turns, the ear and hair silhouette, the rigid collar, jacket texture frequency, gaze and specular response around the eyes still need close-range work. The original upper body is shown as such.

## D466 · Dynamics and scene

The default drive and background use the kinematic path. Enable **Vehicle physics** in the street dialog to install/activate the optional local Rapier worker. A quality remount clears this opt-in and creates one replacement canvas. A missing or failed worker leaves the kinematic path available. The branch does not silently require a physics download at startup.

Inputs feed the steering rate, rear drive force and brake controller. The worker integrates at 120 Hz, with 1,320 kg on a rectangular inertia proxy, 2.50 m wheelbase, 0.33 m wheel radius, 0.35 m suspension rest length, 0.21 m maximum travel, stiffness 30 and compression/rebound coefficients 4.45/5.25. Rear drive limit 2,800 N per wheel, brake scale 1.12 front and 0.88 rear, dry/wet friction-slip parameters 1.45/1.08. These are controller parameters, without tyre test calibration. The body returns pitch, roll, heave, accelerations and wheel loads, contact, height and travel to the renderer. The camera, driver and chassis use that state. Wheel rotation tracks travelled distance. The moving traffic remains scripted with following and spacing logic.

A raised road joint at north 14 m uses the same profile in collision and presentation. The fixed-step check at 30/60/120 updates per second records a 35 mm crest, front/rear contacts at ticks 101/146 and peak sampled load about 4,021 N. The synthetic 50 km/h stop takes about 10.56 m with peak dive about 1.52 degrees. The short live recording peaks at 24.21 km/h and uses a separate steer, countersteer, brake and stop sequence. Timing and calibration are particular to this model.

P5 now has seven anchored markers. Three gravity-wave components drive both the visible surface and fixed-step immersed volume. A 96 kg marker with 0.37 m waterplane radius has bounded immersion, hydrostatic restoring force, damped heave and filtered slope-following pitch and roll. The water material adds three spatially filtered bands of wind ripples in normals. These add no force. Fixed horizontal coordinates, simplified hull volume, analytic swell and visual palm wind remain approximations. Current, free drift, mooring line loads, wakes, wave breaking and coupled fluid dynamics remain open.

## OPT-075 · Measurements

Headless Chrome 159 on Windows, physical NVIDIA GeForce RTX 5060 Laptop GPU via ANGLE D3D11, 1280×720 CSS at DPR 1. Each tier opened a fresh page using the same installed local assets. Order High, Low, Medium, Ultra. The timing window follows more than 15 warmup frames of physics-enabled chase driving. Intervals use nearest-rank percentiles. Values include browser scheduling. They are neither GPU query timings nor guaranteed frame rates. Image readback and recording were separate. The High page also visited the lighting and camera combinations first, so resources and cache states differ. Start times are single observations, with background jobs and cache state uncontrolled.

| Tier | Buffer | Intervals | p50/95/99 ms | Calls | Triangles | Geometries | Textures | Start s | JS heap MiB |
|---|---|---:|---|---|---|---|---|---:|---:|
| Low | 972×547 | 181 | 15.5/26/30.9 | 641–664 | 1115493–1230241 | 206–207 | 35–35 | 11.158 | 28.22 |
| Medium | 1280×720 | 180 | 13.5/19.1/30.4 | 655–676 | 1295951–1322999 | 206–207 | 35–35 | 4.087 | 28.81 |
| High | 1280×720 | 181 | 14.8/22.1/33.8 | 673–702 | 1518431–1568815 | 208–208 | 45–45 | 12.899 | 39.78 |
| Ultra | 1280×720 | 181 | 15.9/26.7/31.2 | 674–709 | 1764393–1796335 | 206–206 | 35–35 | 3.565 | 61.46 |

Renderer counters span moving frames in the reported pass. Reflection and shadow work can cost more. First-frame decoded resource body total 15,931,950 bytes per tier, 20/20 scene assets. Excludes later optional physics installation. JS heap is taken at first frame, before the timed sequence. Neither the process peak nor VRAM was measured. Previous software-only OPT-074 results are not directly comparable. A second decode at accelerated playback completed the 1280×720 MP4 with 223 reported frames, 16 dropped in that playback test. The 719 controller callbacks are a separate simulation trace.

Low disables antialiasing and caps DPR at .76. Its distant wheels, rail edges and palm leaves lose definition. Medium preserves native resolution on this display with less distant geometry. High improves near shadows and distant detail. Ultra gives limited additional edge detail here at higher submission cost. Shadow maps target 512/1024/2048/4096 subject to hardware limits. Distance detail scales by .53/.76/1/1.35. Ocean subdivisions are 90/144/236/320. These tiers retain the same startup model payload. Loading a smaller texture pack would require separate assets. Loading progress, LODs, freeze on pause, reset and fallback stay available.

### Reproduce

From the repository root with installed core and physics folders in ENGINE_DIR, Python, Node and Playwright installed, run the following. Set CHROME to use an installed Chromium executable and PYTHON to select the interpreter if needed.

```sh
node tools/scene_engine_check.js ENGINE_DIR
node tests/test_ocean_drive_js.js
node tools/street_measure.js ENGINE_DIR EMPTY_OUTPUT_DIR video
python -m tools.human_model_e2e --core ENGINE_DIR --scene --screenshots MODEL_OUTPUT
python -m tools.ocean_drive_e2e --screenshots DIALOG_OUTPUT
python -m tools.study_e2e
```

The timing fixture verifies local files by digest, uses a disposable data root and mounts the shipping scene via `mountOceanDrive`. It captures the actual WebGL canvas. The dialog check additionally exercises the normal app shell. The Python model gate uses SwiftShader for CI reproducibility. Frozen comparisons use its SETUP cameras, omitting new-only assertions when running older code.

## Neutral-light review

Reference [Ocean Drive northbound past 7th Street](https://commons.wikimedia.org/wiki/File:Ocean_Drive_NB_past_7th_Street_Miami_Beach.jpeg), Dough4872, CC BY-SA 4.0, used for visual comparison only. The left-hand hotel line, right-side palms, crossings and green cycle lane give the right street structure. The simulated road converges slightly nearer the centre than the reference. The sky had a pale veil and the palms lost internal detail in shade. Adjusting the daylight gradient, backlit fronds and contact shadows improved separation. The road still lacks irregular paint wear, hotel glazing needs more varied local reflections, and the sidewalks lack the density of people and furniture in the photograph. Repeated vegetation and far-water patterns remain apparent. A physically lit 3D illustration is a fair description of this build. Photographic acceptance remains open.

## D467 · Study slices and gates

- **S007 T004**. Save per-step study progress privately by exact blob and source line. A new revision starts with separate progress. Reading old records without a completion flag stays supported. Guarded updates preserve a stale draft when another editor changes that step.
- **S007 T006-A**. Resume at the first incomplete step and find note text within this problem, including the draft. The search stays local. Broader workspace layout persistence and cross-collection search remain separate tasks.
- **S007 T007**. Closing a dirty editor by button or Escape requires an explicit discard. Declining preserves the draft. This covers the study dialog, without promising recovery from a process crash.

The question, progressive Markdown solution, PDF path, Greek and English labels, private revision history and narrow layout remain. Local browser replay with a synthetic repository covered note conflicts across two editors, progress, search, resume, revision changes, close protection, language switch and 390 px layout. The PDF portion could not run locally without the pinned Wasmtime and PDFium module. The full browser gate retains PDF paging. Real submission and review under R52 still need the sandbox protections, Solver, two independent Reviewers, Coordinator and signed-out verification of the merged row. No external role or repository settings changed.
