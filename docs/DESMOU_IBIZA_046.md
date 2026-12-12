# Ibiza · 0.46.0

## What runs

Open the drive, select Ibiza and use the arrow keys or WASD. Space brakes. Drag to turn a road, cockpit, chase or coast view. Flyby starts an assisted sunset pass. Select Audio separately in DesMou to enable sound. The separate offline preview enables it from the Flyby button. The initial page, Home and background are silent. Select Miami to compare the older street. Route and quality changes create one new renderer and reset the session, including best time, audio and physics.

The start line is station 0 and the finish is 600 m north, 638.797 m along the centreline. A timed manual run begins under forward power or when moving north. A guard touch adds two seconds once per contact. Reset to compare a clean time within the same mount. Assisted runs cannot set a best time. Timing is local simulation time, with frame deltas capped at 80 ms. This is a private practice drive without a competitive leaderboard. Two boards mark the intermediate stations. A chequered line marks the finish.

## From engine to objects to frame

- Route geometry, preview steering and lane limits share a metric centreline. The renderer uses negative Z for north. The physics worker uses positive Z. The island has a level roadway with a shore 16 m below. The 7th Street joint is specific to Miami. The kinematic island drive limits forward speed to 22 m/s and assisted speed to 14 m/s. Rapier is opt-in. The controller aims at a moving lookahead point in the same world coordinates. A lane edge correction preserves forward motion and aligns the vehicle with the road. It approximates a barrier and does not resolve a physical crash.
- The [0.45 human and roadster](DESMOU_STREET_045.md) remain separate models, joined through their cabin anchors. The island has no moving traffic. Seeds keep the arrangement stable across lighting changes. Instanced plants, rock, rail and building elements are partitioned along the road for frustum culling. Palms move in wind. Limestone shading uses world-space noise, stratification and normal perturbations. The colour and depth passes use the same moving palm vertices.
- The sea has three waves, filtered surface roughness, a shallow shelf colour, a sun reflection and moored sailboats. High and Ultra render a separate reflected view of boats and headlands at most once in 32 ms. Lower tiers omit this pass. The boat motion uses the existing damped buoy model and reduced pitch and roll. The boats are fixed horizontally. Shallow-water colour and foam are approximations. The moving surface and objects do not simulate fluid coupling or wakes.
- The passing camera tracks the car, then rises and turns toward the light. Reduced motion suppresses the elevation change and shake. The time and distance to the car drive a short, damped shake. The audio graph synthesises harmonics, filtered tyre noise, attenuation and stereo pan. Pitch follows radial velocity using 343 m/s as the nominal speed of sound. The sound is synthetic. The preview and DesMou use the same 3D engine. The standalone preview carries the island and kinematic controller only.

## Local checks

The retained 0.43 lab and main resolved to c6bf810116604bd37c902b9326b929a95f58ab85. GitHub push runs returned for this SHA were Foundation 48974794937 (4 jobs), WASM 48974794973 (3), Package 48974794902 (3) and Browser 48974794852 (11). All succeeded. The unshipped 0.45 tree was checked against 94931daedc5b6f8525b394fb5677b12fd00970c6 before making changes. No CI status is inherited by 0.46.

- Run `node tests/test_ocean_drive_js.js` for geometry, clock and passing sound controls. Run `node tools/scene_engine_check.js <scene-engine-v1>` with installed packages for the real, fixed-step Rapier test. On dry and wet automatic runs the maximum estimated lateral error was 0.392 m or less, with a peak of 13.45 m/s and a final north position of 599.949 m on wet. The existing straight braking and raised joint cases measured 10.56 m and 0.035 m.
- The local Chromium rehearsal used the application server, a synthetic cache and the pinned local scene libraries. The held asphalt request gave 82% at startup and 74% on Home. Both reached 100% and the canvas changed over time. The interactive test covered the passing camera, light, controls, worker, 390 px viewport, quality change, route changes and closing. The independent single-file test disabled network access and completed an assisted run in 47.1 simulated seconds, followed by reset and manual throttle and brake. Maximum RMS amplitudes before, near and after the pass were 0.0065, 0.0691 and 0.0042 at the engine gain node. This checks the amplitude envelope, not subjective sound quality.
- Run the foundation workflow's JavaScript checks, theme verification, Python compilation and the study, scene, settings, theme and workflow unit suites. The targeted 157-case Windows run had 155 passes, one skip and one error in the existing Windows Credential Manager test. CredWriteW returned error 5. The same test and store code are unchanged from 0.43. Python Playwright is unavailable locally. Node Playwright drove Chromium. The full hosted browser, PDF and cross-platform gates remain open.

## OPT-076

[Raw frame intervals](evidence/opt076_ibiza.json) on an RTX 5060 Laptop using ANGLE D3D11 and headless Chrome 159. The harness mounted the real drive in a 1280 × 720 host with DPR 1, activated vehicle physics, accelerated after reset and collected 180 frame intervals after 15 warmup frames per tier. Percentiles use nearest ranks. High ran first, then Low, Medium and Ultra in one browser process. Each first-frame result is a single sample that includes asset loading, compilation and the first rendered frame.

| Tier | First frame (s) | JS heap (MiB) | p50 / p95 / p99 (ms) |
| --- | ---: | ---: | ---: |
| Low | 2.317 | 40.15 | 13.4 / 13.9 / 14.9 |
| Medium | 2.386 | 79.05 | 13.3 / 14.0 / 15.4 |
| High | 5.971 | 74.48 | 13.4 / 14.6 / 15.8 |
| Ultra | 2.400 | 81.86 | 13.2 / 14.7 / 15.4 |

Each run requested 15,452,925 decoded resource bytes by first frame. JS heap is a snapshot and excludes VRAM. Cache warmth varies. The High first frame misses the three-second target. No controlled performance comparison with the Miami route has been made.

## Open visual work

The owner has requested photorealism. The scene still shows repeated roadside vegetation, angular rocks, approximate distant water, sparse building fronts and simplified boat and driver detail. The owner reference was inaccessible for direct comparison. Repeat matched views with a readable reference, prioritise contact lighting and natural scale, then assess movement, exposure and startup again. The separate background film is outside this candidate. R52, the PDF gate and the inherited S007 follow-ups remain in [next steps](DESMOU_NEXT_STEPS.md).
