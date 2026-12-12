# DesMou — the scene engine (Ocean Drive): plan (D437, 10/12/2026)

Status: **plan; the owner answered its three questions (§6, 10/12/2026 22:52); P0 authorised (D439, 10/12/2026 23:2x)**. P0 built (D440–D445: the libraries, Rapier's worker, the render-backend interface, the world service, the Navigator's globe with the core's first version, the harness); open in P0: the owner's card's run of the harness, the `ocean-assets-v2` list (P0.8). **P1 built (D446)**: core, `assets`, `lod`, `quality`, the world file, road, pavements, kerbs, sand, the sea's plane, instanced palms and parked cars, the picture until the first frame; its gate's e2e `tools/scene_p1_e2e.py`. Shown only where the person chooses the new engine (Settings ▸ Ανοιχτές προβολές ▸ «Μηχανή της σκηνής», a proposal for the owner's word). **P0.8 done (D449):** `ocean-assets-v2` (65 files, 146.1 MB, the Release made by the owner). **P2 built (D449):** `sky` (the analytic daylight, the moon, the stars, the keys' HDRIs above their horizons, the fog, the sky's light prefiltered as the hour moves), `lighting` (the sun by day, the moon by night: one cascaded light, cascades and size from the first tier, its reach per tier), the lamps (models by level of detail, the nearest as spot lights, shadows by tier), the `ground` materials (wet asphalt with puddles, pavers, the v2 sand), `water` (Gerstner waves, a planar reflection on High and Ultra); render-backend contract version 2; its gate's e2e `tools/scene_p2_e2e.py`. **P3 and P4 built (D451):** the final image (`post`: the key's exposure and the eye's adaptation, the bloom by tier, ACES tone mapping, a 3D table per key of the timecycle blended as the hour moves, vignette, grain and aberration; `aa`: TAA with jitter, reprojection and a neighbourhood clamp, SMAA, FXAA, each tier's on and the others off; the debug overlay with a switch per layer and the frame time per part), render-backend contract version 3; the art-deco hotels (pastel stucco, white pilasters and eyebrow ledges, stepped crowns and towers, neon tubes, windows lit by the hour) and the traffic (cars driving their lanes, head and tail lamps); their gate's e2e `tools/scene_p3_e2e.py`. Not yet: depth of field, motion blur, lens dirt and flares, a sharpen after TAA, ambient occlusion (plan §3's table), motion vectors for the cars. It replaces the ray-marched
`web/ocean.js` (D428–D436), which stays, opt-in and off by default (D436), until phase P6 removes it.

## 1. Why a new engine

What we measured and saw, not opinions:

- **Build time on the owner's card.** First build of `web/ocean.js`'s programs on an RTX 5060 Laptop
  under Windows (ANGLE → Direct3D 11): **43,825 ms**. A second build in the same process took 1,047 ms. DesMou's browser
  profile is temporary, so every start pays the 44 s again (D436 (1)). The cause is structural: one fragment shader
  holds the whole world as a distance function. The Direct3D compiler inlines it about 36 times (marches,
  normals, shadows, occlusion, reflections). Shortening it can only win by a constant factor.
- **Picture quality.** The owner's screenshot (22:30) shows the scene in the home page's hero at a low step: blocky,
  with few objects and no real models. A distance field cannot carry the CC0 meshes of `ocean-assets-v1` (palms,
  cars). Those need rasterised geometry.
- **No motion of its own.** The camera follows a fixed path. The car has no suspension and the palms no wind. The
  owner (22:28): «δεν έχει physics».

The owner's requirements (10/12/2026, 22:35–22:37, verbatim):

> «φτιάξε πλάνο να μπει σωστό engine και η gpu να το φτιάχνει. θα ορίσεις με js ή ότι αρχεία καλεί το engine δέντρ
> φοίνηκες κλπ άμμο κλπ θα έχεις ανάλυση για όλα και τρία διαφορετικά στρώματα για την τελική εικόνα hue, έντασης
> κλπ όπως στο gta v και φυσικά antializing» — «θα τρέχει low medium high ultra αναλογα τη gpu» — «άρα core
> (orchestrator) / engine parts και μοντέλα» — «gta v».

Read as requirements:

| # | Requirement | Where in this plan |
|---|---|---|
| R1 | A proper engine, with the GPU doing the work (rasterised, not one huge shader) | §2, §4 |
| R2 | The world defined in JS/data files that the engine reads: trees, palms, sand, … | §2.3 |
| R3 | Resolution (levels of detail) for everything | §2.3, §3 |
| R4 | Three separate layers for the final image (intensity, hue, …) as in GTA V | §2.2 (post) |
| R5 | Anti-aliasing | §2.2 (AA), §3 |
| R6 | Low / Medium / High / Ultra, chosen by the GPU | §3 |
| R7 | Three tiers of code: core (orchestrator) / engine parts / models | §2 |
| R8 | The reference is GTA V | §2.2 (the GTA V techniques kept) |
| R9 | Still opt-in, and only with the files installed (D436) | §2.1 |

GTA V reference: Adrian Courrèges, *GTA V — Graphics Study*, parts 1–3 (2015). It covers the deferred HDR pipeline,
the cascaded sun shadows, the LOD chains and the post effects (bloom, tone mapping, the colour grade, DOF, lens effects).

## 2. Architecture: core / engine parts / models

> **Note (D439, the owner, 10/12/2026 23:16):** «θα είναι backend based οπότε δε δεσμευόμαστε μονο από three.js».
> The engine is backend-based and not tied to three.js alone. Both readings put to him hold (D439 in
> `docs/DESMOU_DECISIONS_08.md`): (a) a render-backend interface under the parts, three.js/WebGL2 its first backend
> (his answer: «the same render backend» for the scene and the Navigator's globe); (b) the world's data served and
> checked by DesMou's Python backend («Ναι, και το (β)»). **The Navigator's globe
> (S3) is designed as a part of this engine, on the same render backend, together with P0** (D439 (2)). The interface,
> the world service and the globe are designed in `docs/DESMOU_SCENE_BACKEND_DESIGN.md` (P0's first step, a proposal
> for his word); the layout below changes only through that design (its §6).

```
web/scene/core.js            the orchestrator (one per mount)
web/scene/parts/*.js         the engine parts, one concern each, one common interface
web/scene/worlds/ocean-drive.js   the world: what is where, with what model, at which level of detail
web/vendor/three/            three.js, pinned (as KaTeX: web/vendor/katex)
release ocean-assets-v2      the models and textures (GLB, KTX2/JPG, HDR), installed on a press (D433)
```

### 2.1 Core (orchestrator) — `web/scene/core.js`

- **Gate.** The engine starts only when `oceanWanted(document)` and `oceanInstalled()` both hold (D436). Otherwise
  it never creates a WebGL context.
- **Context and build.** It creates one `WebGLRenderer` (WebGL2, half-float targets). Before the first frame it
  builds every material with `renderer.compileAsync(scene, camera)`, which polls `KHR_parallel_shader_compile` so the
  page never waits (as D435 does now). The picture stays until the first frame.
- **Loading.** It reads the world file (§2.3), loads the models it names through the asset loader part (§2.2), and
  hands each part its share.
- **Clock and loop.** One `requestAnimationFrame` loop with a fixed physics step (60 Hz, accumulated) and a variable
  render step. It pauses while hidden or off-screen (as now).
- **Quality.** It picks the tier (§3), applies it to every part (`setQuality`), and steps down or up at run time.
- **Failure.** A failed build, a lost context or a hopeless probe calls `onFail` and the caller shows the picture
  again (as now).
- **API, unchanged for the callers** (`brand.js`, `sky.js`): `mount(host, opts) → {stop, pause, info, render,
  canvas}` with `onReady` and `onFail`.

### 2.2 Engine parts — `web/scene/parts/*.js`

Every part has the same interface: `{ id, init(ctx), update(dt, ctx), setQuality(q), resize(w, h), dispose() }`.
The orchestrator calls them in a fixed order. A part never reads another part's internals; parts share data through
`ctx`.

| Part | What it does | GTA V technique kept |
|---|---|---|
| `assets` | Reads GLB (GLTFLoader) and textures (KTX2/Basis where installed, else JPG/PNG) and the HDRI (RGBE). Checks the installed index first. | streaming by distance (simplified: by tier) |
| `lod` | Per object: LOD0/LOD1/LOD2 meshes and a billboard impostor at the far end. Switch distances × the tier's LOD bias. Instancing (`InstancedMesh`/`BatchedMesh`) per LOD. | LOD chains, impostors |
| `sky` | A day–night cycle (§6.2): a physically based sky by day (sun, Rayleigh/Mie scattering), dusk and dawn, the night with moon and stars; an HDRI per key time for reflections and ambient light (PMREM), blended between keys. Height fog with in-scattering of the sun or the lamps. | sky dome + fog; the timecycle |
| `lighting` | The sun or the moon (by the hour) as the one directional light with cascaded shadow maps; street lamps and neon switched on at dusk; lamps as spot lights (only the nearest N cast shadows, by tier); neon as emissive materials feeding the bloom. | CSM (4 cascades), many lights with few shadow casters |
| `ground` | Road (wet asphalt PBR, puddles with a mask), pavement, kerbs, sand (PBR with a detail normal), beach. | material layers, wetness |
| `water` | The sea: Gerstner waves in the vertex shader; reflections of the env (all tiers) and a planar reflection (High/Ultra). | water reflections |
| `vegetation` | Palms and other trees, instanced, with wind sway in the vertex shader (trunk bend + frond flutter). | wind on vegetation |
| `buildings` | Art-deco hotels built from parameters in the world file (blocks, floors, pastel, neon trims, lit windows), instanced windows. | building LODs |
| `traffic` | Cars from the GLB kit along lanes with their head and tail lights. | — |
| `vehicle` | The driven convertible and the driver's hands (models), the steering wheel turning. | first-person cockpit |
| `physics` | **Real vehicle dynamics on Rapier, driven by an autopilot** (the owner: 22:47 «ας είναι σα ταινία βαλε και physics», «optimal όχι χαζομάρες δες και πηγές στο web»; 22:53, on not taking Rapier: «βάλτο μήπως και»). **Engine:** Rapier 0.21.0, its deterministic build (Apache-2.0; WASM 3,105,893 B, 1,175,676 B gzip, measured from npm). It runs in a dedicated **Web Worker**, so the main thread only draws, and it is loaded only when the scene is chosen. **The car:** a dynamic rigid body (mass, inertia) with Rapier's `DynamicRayCastVehicleController`: four ray-cast wheels, each with suspension stiffness, damping, travel and friction slip, engine force, brakes and steering per wheel. That is the model PhysX, Unity and Bullet use (§7). **Collisions are there for later** (kerbs, palm trunks, parked cars, the traffic) without another engine. **Step:** fixed 1/120 s with an accumulator in the worker; each step posts the bodies' poses (a transferable `Float32Array`), and the render interpolates between the last two (Fiedler, §7), so the drive is the same at 30 or 144 fps. The same seed gives the same drive. **The autopilot is the director:** pure-pursuit steering, with a look-ahead that grows with speed (Coulter, §7), and a PID on speed. They turn the route's cues in the world file (speeds, lane changes, a stop at a light) into the controller's engine force, brake and steering. The film is written, but the pitch under braking, the roll in the bends, the bumps, the slip and the wheels' spin come from the simulation. **Secondary motion, cheap and on the main thread:** the camera (the driver's head) on a spring-damper attached to the body; the steering wheel and the hands following the steering angle; a gust field for `vegetation`; buoyancy from the sea's Gerstner waves for boats and buoys. **Traffic cars:** kinematic bodies along their lanes in Rapier (so collisions can be turned on later), each with a single spring for its bob. **Content security policy:** WebAssembly needs `'wasm-unsafe-eval'`. It is given **only** to the worker's script (the server sends that one response its own policy); the page keeps `script-src 'self'` as now. This is to be verified in P0 and changes nothing without the owner's yes. | GTA V's vehicles: ray-cast wheels, suspension, tyre slip |
| `post` | **The three layers of the final image (R4)**, all on the HDR image, in this order:<br>**Layer 1 — light (ένταση):** auto-exposure (the eye's adaptation to the average luminance), bloom (threshold + mip chain), filmic tone mapping (AgX or ACES).<br>**Layer 2 — colour (hue):** the grade from a 3D LUT. Hue, saturation, temperature/tint, contrast and lift/gamma/gain are baked into it. Its keys come from a small timecycle table (time of day, weather), as in GTA V.<br>**Layer 3 — lens and screen:** vignette, film grain, chromatic aberration, lens dirt and flares; depth of field and motion blur by tier; a sharpen after TAA. | the post chain of Courrèges part 3; the timecycle grade |
| `aa` | Anti-aliasing (R5): FXAA (Low), SMAA (Medium), TAA with jitter, history reprojection and neighbourhood clamp (High/Ultra; the same method as D429's accumulation), plus SMAA on Ultra for the first frames after a cut. | FXAA/MSAA on PC; TAA is the modern equivalent |
| `quality` | The probe and the tier tables (§3); the run-time step down and up. | the PC graphics settings |
| `debug` | Optional overlay (frame ms per part, draw calls, triangles, tier) for tests and tuning; off by default. | — |

### 2.3 Models and the world file — `web/scene/worlds/ocean-drive.js`

The world is data, not code (R2). The file is a plain JS module that exports one object:

```js
export default {
  id: 'ocean-drive', version: 1,
  timecycle: [                    // keys of the day–night cycle (§6.2), blended between neighbours
    { hour: 6.5,  exposure: 0.3,  lut: 'dawn_pink',          sky: 'dawn',  fog: 0.020, wind: 0.20, lamps: 0 },
    { hour: 13.0, exposure: -0.6, lut: 'day_warm',           sky: 'day',   fog: 0.006, wind: 0.30, lamps: 0 },
    { hour: 19.5, exposure: 0.2,  lut: 'dusk_orange',        sky: 'dusk',  fog: 0.010, wind: 0.35, lamps: 1 },
    { hour: 22.0, exposure: 0.0,  lut: 'night_teal_magenta', sky: 'night', fog: 0.012, wind: 0.35, lamps: 1 },
  ],
  day: { minutes: 12, start: 19.0 },   // one full cycle in 12 minutes, starting at dusk
  models: {                       // one entry per model, its levels of detail and its materials
    palm_tall: { lod: ['palm_straight.glb', 'palm_straight_l1.glb', 'palm_straight_l2.glb', 'impostor:palm_straight'],
                 distances: [25, 70, 160], wind: { bend: 0.06, flutter: 0.4 } },
    car_taxi:  { lod: ['car-taxi.glb', 'car-taxi_l1.glb'], distances: [40] },
    …
  },
  layout: [                       // what goes where: rules, not single placements
    { kind: 'road', from: [0, 0, -400], to: [0, 0, 400], lanes: 4, width: 8.3, wet: 0.6 },
    { kind: 'row', model: ['palm_tall', 'palm_bend'], along: 'road', side: +1, offset: 6.2, every: 11, jitter: 1.5, seed: 7 },
    { kind: 'area', material: 'sand', polygon: [[11, -400], [40, -400], [40, 400], [11, 400]] },
    { kind: 'sea', from: 20 },
    { kind: 'block', generator: 'artdeco', side: -1, every: 16, floors: [4, 9], palette: ['#f8b8c6', '#9eebd6', '#faed9e', '#a8ccfa'] },
    { kind: 'traffic', lanes: [-2.1, 2.1], cars: ['car_taxi', 'car_sedan', 'car_suv'], density: 0.5 },
  ],
};
```

- **Resolution for everything (R3).** Every model has a chain of levels of detail with distances. Every texture
  comes in 1k and 2k (and 4k for Ultra where the source has it). The tier's LOD bias and texture size choose among
  them. The engine never draws a model at a level the world file does not name.
- **Files.** The models and textures come from a new release, `ocean-assets-v2`, installed by the same press
  in Settings (D433), checked by SHA-256, CC0 only, provenance in `docs/DESMOU_SOURCES.md`. **Each new download is
  shown to the owner first (D429).** The LOD meshes are derived by us (decimation with a pinned tool, recorded). The
  release `ocean-assets-v1` stays as it is.
- **Size budget:** at most **150 MB** for v2 (the owner, §6.3), which allows 4k textures for Ultra and an HDRI per key time.

## 3. Low / Medium / High / Ultra (R6)

| | Low | Medium | High | Ultra |
|---|---|---|---|---|
| Render scale | 0.6 | 0.8 | 1.0 | 1.0 (+ 1.25 internal for TAA on ≥ 1080p) |
| Moon shadows | 1 map 1024 | 2 cascades 2048 | 3 cascades 2048 | 4 cascades 4096 |
| Lamp shadows (nearest N) | 0 | 2 | 4 | 8 |
| Ambient occlusion | none | SAO half res | GTAO half res | GTAO full res |
| Water reflections | env only | env only | planar half res | planar full res |
| Anti-aliasing | FXAA | SMAA | TAA | TAA + SMAA |
| Bloom mips | 4 | 5 | 6 | 6 |
| Depth of field / motion blur | off / off | off / on | on / on | bokeh / on |
| LOD bias (× distances) | 0.5 | 0.75 | 1.0 | 1.5 |
| Textures | 1k | 1k | 2k | 2k/4k |
| Anisotropy | 2 | 4 | 8 | 16 |
| Palms drawn | 120 | 250 | 500 | 900 |
| Frame budget | 33 ms | 25 ms | 16.7 ms | 16.7 ms |

How the tier is chosen:

1. **The setting.** Settings ▸ Open views gains «Ποιότητα: Αυτόματη / Low / Medium / High / Ultra» (default
   Automatic), saved as a private setting, beside the box of D436.
2. **Automatic.** First the hint, then the benchmark:
   - **Hint:** `WEBGL_debug_renderer_info` (`SwiftShader`/`llvmpipe` mean Low; a known integrated GPU means Medium at
     most).
   - **Benchmark:** after the build, 30 frames of a fixed view at Medium, measured with `EXT_disjoint_timer_query_webgl2`
     where present, else frame times. Then one step up or down to meet the budget.
3. **At run time.** One step down after 2 s over budget, one step up after 8 s well under it, never above the
   benchmark's choice (as `oceanStep` now).

## 4. Dependencies (to be measured in P0 before anything is vendored)

> **Note (D439):** three.js is the first backend, not the only one: the engine is backend-based (the owner, 23:16). The
> parts (and the Navigator's globe) call an interface of ours, three.js sits behind it, and WebGPU (listed below as not
> chosen *for now*) or another library can be a later backend without changing the parts or the world file.
>
> **D440:** the libraries are **installed on a press, pinned** (`desmou/scene_engine.py`, served at `/scene-lib/`), not
> in Git: the privacy gate refuses `three.core.js` (over 1 MB) and Rapier's `.wasm`. Measured sizes: OPT-066.

| Library | Version (npm, 10/12/2026) | Licence | Size | Why |
|---|---|---|---|---|
| three.js | 0.187.0 | MIT | full ESM build minified 748,760 B (190,428 B gzip); the subset we would use about 540,027 B (134,381 B gzip), measured with esbuild 0.25 | renderer, PBR materials, GLTFLoader, KTX2Loader, CSM, instancing, `compileAsync` |
| postprocessing (pmndrs) | 6.39.6 | Zlib | to measure | merges effects into few passes; SMAA, LUT3D, tone mapping, bloom; peer `three >= 0.168 < 0.188` |
| Rapier (`@dimforge/rapier3d-deterministic`) | 0.21.0 | Apache-2.0 | WASM 3,105,893 B (1,175,676 B gzip) + its JS bindings | the vehicle (`DynamicRayCastVehicleController`), rigid bodies, collisions for later; in a Web Worker, loaded only with the scene (the owner, 22:53) |

- Both are served from `web/vendor/`, pinned by SHA-256 as KaTeX is. Nothing is fetched from a CDN (offline-first).
- **P0 gate:** three.js and postprocessing must run under DesMou's content security policy as it is (no `eval`, no inline styles). Rapier must run in its worker with `'wasm-unsafe-eval'` on that worker's script alone, and that change needs the owner's yes. The first build
  must be measured on the owner's card (the method of D436 (1): the built-in browser pane on his Windows computer).
  The target is **under 3 s** to the first frame on his RTX 5060 at High. If either library fails the gate, we write
  that part ourselves (the post layers are a few hundred lines).
- **Not chosen:** Babylon.js (several MB, more than we need); WebGPU for now (the e2e engines Firefox and WebKit, and
  the build times of Dawn/Tint, are unmeasured); a game engine export (Unity/Godot WebGL: tens of MB, not offline-light).

## 5. Phases, each with its gate (one at a time, each certified before the next)

| Phase | Content | Gate (all measured, nothing mocked) |
|---|---|---|
| **P0** | Vendoring three.js (+ postprocessing) and Rapier pinned; CSP check (and the worker's policy for Rapier, with the owner's yes); a harness that measures build ms and frame ms per tier on SwiftShader (CI) and on the owner's card (pane); `ocean-assets-v2` list shown to the owner | sizes and SHA-256 recorded; build < 3 s on his card for a test scene of the target's complexity |
| **P1** | Core (orchestrator), `assets`, `lod`, `quality`, the world file; road, pavement, sand, sea plane, palms (instanced, LOD), parked cars; the picture until the first frame | e2e: opt-in gate, no context without the setting/files, first frame, tiers switch, no page errors, no foreign requests |
| **P2** | `sky`, `lighting` (CSM, lamp shadows), `ground` materials (wet asphalt, sand), `water` | pixel checks per tier; frame ms per tier on his card within budget (D449: built; the pixel checks pass on SwiftShader; his card's numbers are his) |
| **P3** | `post`: the three layers; `aa`: FXAA/SMAA/TAA | each layer can be turned off in the debug overlay and shown to differ; AA measured on edges (D451: built; both pass on SwiftShader, `tools/scene_p3_e2e.py`) |
| **P4** | `buildings` generator (art deco, neon, windows), `traffic` | — (D451: built; the same e2e checks the hotels, more windows lit and the neon brighter by night, the cars moving) |
| **P5** | `vehicle` (convertible + hands models), `physics` (Rapier in its worker: the ray-cast vehicle, engine, brakes, steering; the autopilot; the head's spring; buoyancy), wind on palms | unit tests on the model: a stop from 50 km/h within the expected distance; pitch forward under braking, roll outwards in a bend; the autopilot keeps the lane within 0.3 m; the same seed gives the same drive |
| **P6** | Tuning per tier on the owner's card; the old `web/ocean.js` removed; docs | the owner's visual approval; CI green on the exact commit |

The numbers (build ms, frame ms per part and tier, draw calls, triangles, VRAM) are recorded at every gate in
`docs/DESMOU_OPTIMIZATION_02.md` (OPT-065 onwards; OPT-065 holds the baseline below).

## 6. The owner's answers (10/12/2026, 22:52)

1. **A cinematic drive with physics** («Σαν ταινία»; 22:47: «ας είναι σα ταινία βαλε και physics», «optimal όχι
   χαζομάρες δες και πηγές στο web»; 22:53, Rapier: «βάλτο μήπως και»): an autopilot drives a car simulated by Rapier
   (§2.2 `physics`): a rigid body, ray-cast wheels, suspension, friction slip, engine and brakes; the head on a spring;
   buoyancy on the sea. No keyboard driving; collisions available for later.
2. **A day–night cycle** («Κύκλος μέρας-νύχτας»): dawn, day, dusk and night as keys of the timecycle (§2.3), the sun
   and the moon in turn as the shadow-casting light (§2.2 `lighting`), lamps and neon on at dusk, a LUT per key
   (layer 2). Tests check each key time with a pixel check, and one blend between two keys.
3. **The download budget: up to 150 MB** («Έως 150 MB») for `ocean-assets-v2`.

P0 authorised by the owner (D439: «Ναι, ξεκίνα την P0»), with the Navigator's globe designed together with it; each download, the Rapier worker's CSP and `main` are asked separately.

## 7. Sources

- Adrian Courrèges, *GTA V — Graphics Study*, parts 1–3 (2015): the deferred HDR pipeline, LOD, reflections, the post
  effects. https://www.adriancourreges.com/blog/2015/11/02/gta-v-graphics-study/ ,
  https://www.adriancourreges.com/blog/2015/11/02/gta-v-graphics-study-part-2/ ,
  https://www.adriancourreges.com/blog/2015/11/02/gta-v-graphics-study-part-3/
- three.js (MIT), version 0.187.0 on npm (10/12/2026); release notes https://github.com/mrdoob/three.js/releases
- pmndrs/postprocessing (Zlib), 6.39.6 on npm: effects merged into few passes, SMAA, tone mapping.
  https://github.com/pmndrs/postprocessing , https://pmndrs.github.io/postprocessing/manual/demos/anti-aliasing/smaa
- NVIDIA PhysX Vehicle SDK guide: one ray cast per suspension line, the sprung-mass model, tyre forces applied to
  the rigid body. https://docs.nvidia.com/gameworks/content/gameworkslibrary/physx/guide/Manual/Vehicles.html
- Unity, Wheel colliders: a single ray cast along the suspension through the wheel's centre.
  https://docs.unity3d.com/Manual/wheel-colliders-introduction.html
- Rapier, `DynamicRayCastVehicleController` (JavaScript bindings); the packages `@dimforge/rapier3d` and
  `@dimforge/rapier3d-deterministic` 0.21.0 (Apache-2.0) on npm, measured 10/12/2026.
  https://rapier.rs/javascript3d/classes/DynamicRayCastVehicleController.html
- Hans B. Pacejka, the Magic Formula: an empirical fit; it diverges at low speed in code.
  https://en.wikipedia.org/wiki/Hans_B._Pacejka ; Pacejka, *Tire and Vehicle Dynamics*, Butterworth-Heinemann, 2002.
- Glenn Fiedler, *Fix Your Timestep!* (2006): a fixed step, an accumulator, interpolation for the render.
  https://gafferongames.com/post/fix_your_timestep/
- R. Craig Coulter, *Implementation of the Pure Pursuit Path Tracking Algorithm*, CMU-RI-TR-92-01 (1992): the
  geometry and the effect of the look-ahead distance.
  https://www.ri.cmu.edu/publications/implementation-of-the-pure-pursuit-path-tracking-algorithm/

## P5 update · D466 · December 2026

The interactive street now runs a bounded buoyancy model for seven markers with shared surface displacement, heave, damping and slope response. See [0.45 review and measurements](DESMOU_STREET_045.md). Unconstrained vessel motion, measured water interaction and expanded scene fidelity remain open. The street benchmark does not replace the standalone engine harness.

## Ibiza · D468–469

Use the original Ibiza coast as the primary interactive driving environment. Keep comparison cameras and measurements for each quality tier. Next visual work starts with a readable owner reference and equal field-of-view frames. Priorities include vegetation silhouettes and occlusion, rock stratification, boat decks and contact shadows, far waves, paint and driver close-ups. The temporary film is produced separately. See [0.46](DESMOU_IBIZA_046.md).
