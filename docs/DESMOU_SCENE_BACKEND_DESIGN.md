# DesMou — the scene engine's render backend, world service and the Navigator's globe (P0 design, D439)

Status: **ACCEPTED (D440, 10/12/2026), with the changes of §0; built: P0.2–P0.3 (the libraries, D440), P0.7 (Rapier's worker policy) and the interface's first version (contract, record, three; D441), P0.5 (the world service, D442), the globe and the core's first version (D444), the harness P0.6 (D445), P0.8 (`ocean-assets-v2`, D449), the contract's version 2 (P2, D449, §3.5). Not yet: the owner's card's run of the harness.** It is the first step of P0 of
`docs/DESMOU_SCENE_ENGINE_PLAN.md`, which the owner started (D439: «Ναι, ξεκίνα την P0»). It changes the plan's §2 only
where it says so (§6 below); everything else in the plan stands.

## 0. Changes since the owner's yes (D440)

1. **The libraries are not in Git:** the privacy gate refuses `three.core.js` (over 1 MB) and Rapier's `.wasm` (binary), so
   they are installed on a press, pinned, as KaTeX is (the owner's choice): `desmou/scene_engine.py`, groups `core`
   (three.js + postprocessing, 2,975,800 B) and `physics` (Rapier, 3,853,721 B), served at `/scene-lib/<path>`. Where §2
   and §7 say `web/vendor/`, read `/scene-lib/`.
2. **The globe is the person's choice, as an alternative to the Navigator's view or beside it** (the owner). It needs the
   `core` group, installed when the person first chooses it; nothing else.
3. **SMAA's lookup tables** are `data:` URLs in postprocessing; the `three` backend decodes them to `blob:` images (the
   page's `img-src` allows `blob:`), so the policy stays as it is.

## 1. What was asked (D439)

- 23:16: «θα είναι backend based οπότε δε δεσμευόμαστε μονο από three.js».
- Both readings put to him hold:
  - **(a)** a render-backend interface of ours under the engine parts, with three.js/WebGL2 as its first backend;
  - **(b)** the world's data served and checked by DesMou's Python backend («Ναι, και το (β)»).
- The Navigator's globe (S3, not built: `docs/DESMOU_PEOPLE_POSTS_DESIGN.md` §8, `docs/DESMOU_NAVIGATION_SPACES_DESIGN.md`
  §8) is designed **as a part of the new engine, on the same render backend**, **together with P0** («Μαζί με την P0»).
- `ThanosZr/semmy-flow-map` is the owner's own code; a reference of ideas, used only if needed (23:20).

## 2. Layers

```
callers      web/brand.js (startup), web/sky.js (hero), web/navigator.js (the globe's button)
core         web/scene/core.js           one orchestrator per mount (plan §2.1), unchanged in role
parts        web/scene/parts/*.js        the scene's parts (plan §2.2) and the globe's parts (§5); they call only `rb`
interface    web/scene/rb/contract.js    the render-backend contract: names, kinds, checks (RB_VERSION = 1)
backends     web/scene/rb/three.js       the first backend: three.js 0.187.0 on WebGL2 (the only file that imports three)
             web/scene/rb/record.js      a backend that draws nothing and records every call (unit tests in Node, no GPU)
libraries   /scene-lib/three/, /scene-lib/postprocessing/, /scene-lib/rapier/   installed on a press, pinned (desmou/scene_engine.py, D440)
world        desmou/scene/world.py       schema, validation and normalisation of the world files and quality profiles
             desmou/scene/worlds/*.json  the worlds (data): ocean-drive.json, globe.json
routes       GET /scene-world/<id>       a checked world + its asset index + the profiles (public data, no session)
```

Loading: the engine's files are ES modules reached only by a dynamic `import()` from the caller, and only when the
scene is chosen and installed (D436) or the globe is opened. A page that uses neither loads none of them. The page's
policy (`script-src 'self'`) allows both; nothing comes from a CDN.

## 3. The render-backend interface (reading (a))

### 3.1 Rules

1. **Handles, not objects.** The parts get opaque numbers (`GeoId`, `MatId`, …). No three.js object, class or
   constant crosses the interface, so a second backend (WebGPU, or another library) implements the same calls.
2. **A closed set of kinds.** Materials and post passes are named kinds with plain-data parameters, not shader text.
   Each backend owns its shader code per kind (GLSL for WebGL2; WGSL for a later WebGPU). A new kind is a change of
   the contract and of `RB_VERSION`.
3. **Few, small programs.** The lesson of OPT-065 (one huge shader, 44 s on the owner's card): the number of
   programs is bounded by the kinds × a few defines per tier, all built in one `compile()` before the first frame,
   without blocking the page (`compileAsync`, `KHR_parallel_shader_compile`).
4. **Build at init, update per frame.** Resources are made once; a frame only sets transforms, the camera and named
   parameters. Typed arrays (`Float32Array`) carry bulk data; no per-frame allocation in the contract.
5. **Same tests for every backend.** One contract test runs on `record` in Node (the CI's JS list) and on `three` in
   the browser e2e (SwiftShader in CI; the owner's card through the pane method of D436 (1)).

### 3.2 The calls (version 1)

| Group | Calls | Notes |
|---|---|---|
| Life | `rbOpen(canvas, opts) → rb`, `rb.caps`, `rb.resize(w, h, scale)`, `rb.dispose()`, `rb.on('lost'|'restored', fn)` | `caps`: `webgl2`, `halfFloat`, `parallelCompile`, `timerQuery`, `maxTexture`, `maxAniso`, `renderer` (the hint of plan §3) |
| Geometry | `geometry({positions, normals, uvs, indices, bounds})`, `geometry({shape: 'sphere'|'plane'|'box'|'ring', …})`, `model(glbBytes) → ModelId` | a GLB is parsed by the backend; its meshes and materials map to the kinds below |
| Textures | `texture({image|bytes, space: 'srgb'|'linear', mips, aniso})`, `environment(hdrBytes)` | the RGBE reader of D433 moves behind `environment` |
| Materials | `material(kind, params)`, `rb.set(mat, name, value)` | kinds: `pbr`, `unlit`, `emissive`, `water`, `foliage`, `line`, `point`, `sprite` |
| Drawing | `node(geo|model, mat, m4)`, `instances(geo|model, mat, count)`, `rb.transforms(inst, Float32Array, from, to)`, `rb.visible(id, on)`, `lod(chain, distances)` | instancing per level of detail (plan §2.2 `lod`) |
| Light | `light({type: 'sun'|'point'|'spot', shadow, cascades})`, `rb.set(light, …)` | one shadow-casting sun or moon, the nearest N lamps by tier |
| Camera | `camera({fov, near, far})`, `rb.view(cam, m4)`, `rb.jitter(x, y)` | the jitter for TAA |
| Image | `target({w, h, format})`, `pass(kind, params)` | pass kinds: `bloom`, `exposure`, `tonemap`, `lut3d`, `lens`, `fxaa`, `smaa`, `taa` (the three layers of plan §2.2 `post`) |
| Frame | `compile() → Promise<{ms}>`, `frame({camera, time})`, `pick(x, y) → {id, instance} | null`, `stats() → {draws, triangles, programs, textures, gpuMs?}` | `pick` serves the globe's click |

### 3.3 What stays outside the interface

- **Physics (Rapier)** is not rendering: it runs in its Web Worker (plan §2.2 `physics`) and sends poses; the
  `vehicle` and `traffic` parts turn them into `rb.transforms` calls.
- **Text and labels** are DOM elements over the canvas (readable by a screen reader, crisp, translated), placed by
  the core from projected positions; the backend draws no text.

## 4. The world service (reading (b))

- **The world files become JSON** (`desmou/scene/worlds/ocean-drive.json`), so that Python can read and check them:
  this replaces the plan's §2.3 sketch of a JS module; the contents (timecycle, models with LOD chains and
  distances, layout rules) are the same.
- **`desmou/scene/world.py`** (standard library only):
  - **schema**: a version, closed sets of `kind`s, types, ranges and lengths of every field (no unknown keys);
  - **assets**: every model, texture and HDRI a world names must be in the pinned table of the installed release
    (as `desmou/scene_assets.py` pins `ocean-assets-v1`), with its SHA-256 and size; a world that names a missing or
    unpinned file is refused;
  - **budgets**: the release's total within the owner's 150 MB (D438); per tier, the counts the layout would draw
    (palms, cars, lamps with shadows) within the tier table of plan §3, which becomes data (`profiles`) in the same
    file and is checked the same way;
  - **normalisation**: the answer is the checked world with defaults filled, seeds as integers, the asset index
    (name → URL under `/scene-assets/`, SHA-256, bytes) and the profiles.
- **Route `GET /scene-world/<id>`**: public data (no personal data, no session), like `/scene-assets/` and
  `/vendor/katex/`, so the startup picture can use it before the session is claimed (D435); the same Host, Origin and
  `Sec-Fetch-Site` checks as every request; `ETag` from the checked answer's SHA-256; 404 for an unknown id or when
  the assets are not installed; 422 never reaches the page (a broken world is a test failure, not a runtime state).
- **The quality choice** (Auto / Low / Medium / High / Ultra, plan §3) is a private setting; the server writes it on
  the page as it writes `data-scene` (D436), so no session is needed to read it.
- **Tests:** `tests/test_scene_world.py`: the shipped worlds pass; one broken world per rule is refused; the answer
  names only pinned files; the route's checks, `ETag` and 404s.

## 5. The Navigator's globe on the same backend (S3, with P0)

- **What it shows** (D412 (5), §8 of the people/posts design): the open views as points on a sphere, grouped round
  anchors (courses, people, tools, windows); lines between what is related; a click takes the person there; the
  closed and recent places in a ring round the sphere or in a list, as the person chooses.
- **Parts** (`web/scene/parts/globe-*.js`): `globe-sphere` (an `unlit` sphere with a faint grid), `globe-anchors`
  (`point` instances, one colour per kind of anchor), `globe-views` (`point` instances placed at the centroid of their
  anchors on the sphere: an idea from `semmy-flow-map`, written anew), `globe-links` (`line`), `globe-ring` (the
  closed and recent places, `point` instances on a ring); the core's orbit camera (drag, wheel, keys), `pick` for the
  click, DOM labels.
- **Its data stay in the page:** the open views come from `web/docking.js` and the recent places from
  `web/navhistory.js` (session only, never on disk); nothing of them goes to the server. Only `globe.json` (anchor
  kinds, colours, sizes, the ring's look; no person's data) comes from the world service.
- **Light by design:** four material kinds, no shadows, no post except FXAA, no assets; it needs the engine's `core`
  group only (installed on the person's first choice of the globe), neither the scene's files nor its setting (D436
  concerns the Ocean Drive scene). Without WebGL2, or without the `core` group, it is the list.
- **Where it shows (D440):** the person chooses the globe as an alternative to the Navigator's view or beside it.
- **Keyboard and screen reader:** a DOM list mirrors the globe (arrow keys, `aria-*`), as the map of connections
  does (OPT-058).
- **Its gate:** build and frame ms measured with the scene's (§7), in SwiftShader and on the owner's card.

### 3.4 Changes to the interface since its first version (D446, P1; `RB_VERSION` stays 1: no call or kind added)

- `instances(model, 0 | material, n)`: a model is instanced as a whole (each of its meshes at the instance's matrix ×
  its own); `0` keeps the model's materials, as `node(model, 0, m4)`.
- `texture({..., flipY: false})`: the image's rows as they are, for glTF's UVs (default `true`, the GL convention).
- The three backend draws the `foliage` kind (alpha cut-out, both faces); its wind comes with P5.
- `pick(x, y).instance` is the instance's index for any instanced set (models included).

### 3.5 Version 2 (D449, P2; `RB_VERSION` = 2)

- `environment(hdrBytes)`: a Radiance picture (`.hdr`, RGBE; `web/scene/rb/hdr.js` reads it), an equirectangular RGBA16F
  texture clipped at 64; its handle is a texture parameter of the `sky` kind or a `sky` light's source.
- The `sky` kind: a sphere node with it is the dome, drawn last behind everything and following the camera. Parameters:
  the sun's and the moon's elevation and azimuth (degrees; azimuth from north, -z, towards east, +x), `turbidity`,
  `rayleigh`, `mie`, `mieG`, `intensity`, `stars`, `moon`, and two HDRIs `map` and `mapB` blended by `mix`, over the
  analytic sky by `mapWeight` × `mapIntensity`, above `mapFrom` degrees of elevation. The three backend writes the analytic
  daylight of Preetham, Shirley and Smits (1999) as three's `Sky.js` computes it, again (`web/scene/rb/three-glsl.js`).
- The `water` kind draws: `waves` Gerstner waves of `height` metres at `speed`, moved by `frame({time})`; the environment's
  reflection; a planar one at `planar` × the drawing buffer's size (0: none).
- `pbr` gains `wetness`, `puddles` and `detail` (set at creation: they are a define of its program).
- Lights: a `sun` with `shadow` is cascaded (`cascades` 1–4 of `shadowSize`, over `shadowFar` metres, set at run time); one
  per scene. A `sky` light lights the scene from its `source` (a `sky` material or an environment), prefiltered again when
  `set(light, 'refresh', true)`. Spot lights take `position` and `direction`.
- `fog({color, density})`: exponential fog, one per scene, before `compile()`; colour and density at run time.
- `caps.lights`, `caps.fog`; `stats().programNames`.
- `compile()` builds every program a frame needs before the first one: the scene's materials for the target the frames draw
  into (`compileAsync`), then one frame drawn inside it for the shadow maps' and image passes' few programs.

### 3.6 Version 3 (D451, P3; `RB_VERSION` = 3)

- `lut({size, data})`: a 3D colour table of size³ RGBA8 texels (red fastest, then green, then blue; size 2–64) over sRGB-encoded
  colour, a texture of the `lut3d` pass. The tables are baked by the parts from the world's `grades`
  (`web/scene/parts/grade.js`), one per key of the timecycle.
- Every pass takes `on` (default true): the debug overlay's switch, at any time, building no program. `set(pass, name, value)`
  after `compile()` takes every parameter but a program's own (`RB_PASS_FIXED`: `bloom.levels`, `tonemap.mode`, `smaa.preset`).
- `exposure`: `value` in stops; with `adapt` the eye's adaptation to the image's geometric mean luminance (64×64 log luminance, its
  last mip, followed over time at `speed`, towards middle grey within ± `range` stops), measured on the card, never read back;
  setting `adapt` again starts it from the picture as it is (the parts do so at a cut: a jump of the hour, the drive fixed or let go).
- `lut3d`: `lut` and `lutB` blended by `mix` (the timecycle's two keys), by `strength`. `bloom` gains `radius`.
- `taa`: with it on the backend jitters every frame itself (Halton 2, 3: 8 positions), reprojects the history by the depth and
  the camera's last view without the jitter, clamps it to the pixel's 3×3 neighbourhood in YCoCg (a variance clip within the
  min/max box) weighted by 1/(1+luma), and keeps `feedback` of it; a reset after a cut (a tier, a jump). Moving objects have no
  motion vectors yet: the clamp keeps their ghosts short.
- `RB_PASS_ORDER` = taa, exposure, bloom, tonemap, lut3d, smaa, fxaa, lens: the anti-aliasing in time on the HDR image, the light
  and colour layers, the anti-aliasing of the finished image, and the lens and screen layer last (its grain is not smoothed away).
- `drawn(instances, n)`: only the first n instances of a set are drawn. A set is made at its capacity; a level of detail packs the
  instances it shows first. Before, an instance held at scale 0 was still drawn (OPT-070: the street lamp's 30,610 triangles once
  per lamp of the road at every level, in every shadow map: 26.6 M → 3.0 M triangles a frame at High).
- The three backend's chain is `web/scene/rb/three-post.js` (pmndrs/postprocessing's composer; the library's bloom, tone mapping,
  SMAA and FXAA blended NORMAL so `on` is an opacity; the TAA, the exposure, the grade and the lens are ours). An anti-aliasing
  pass that is off is skipped, unless it is the one that draws to the screen.

### 5.1 As built (D444)

- The setting is `workspace.globe`: `off` (default), `instead`, `beside`, in Settings ▸ Navigator; the first choice of
  `instead` or `beside` installs the `core` group.
- Anchors, views and the ring are instanced `unlit` spheres, not `point` instances (the contract's `point` kind is not
  instanced and cannot be picked per point); links are thin instanced boxes along great-circle arcs (the contract has no
  lines that change). Every set is made once at its capacity (`GLOBE_CAPACITY`) and the unused instances are scaled to
  nothing, so the open views changing never makes or frees a backend resource.
- The parts live in two files (`web/scene/parts/globe-layout.js`, pure; `web/scene/parts/globe-parts.js`), with the ids
  `globe-sphere`, `globe-links`, `globe-anchors`, `globe-views`, `globe-ring`, `globe-mark`; the mount is
  `web/scene/globe.js`, the page's glue `web/globe.js`.
- The orbit camera and the picking are in the globe's mount; the core (`web/scene/core.js`) gives the loop, the tiers,
  `pick` → the part that owns the hit, and the four failure reasons.

## 6. Changes to the plan this design makes (for the owner's word)

1. The parts call `rb`, never three.js (plan §2.2 names three.js classes: `InstancedMesh`, `GLTFLoader`, …; those
   become the backend's implementation).
2. The world file is JSON, served and checked by Python (plan §2.3).
3. The globe is a second user of the core and the backend (new).

## 7. P0, in order (each step shown to the owner; nothing downloaded, nothing changed in the page's policy without his yes)

| Step | What | Needs his yes |
|---|---|---|
| P0.1 | This design | **yes** (D440) |
| P0.2 | The downloads from npm, each shown first (below) | **yes** (D440); done, integrity matched |
| P0.3 | The files we use (not the whole package), pinned by SHA-256, installed on a press, served from `/scene-lib/`; sizes measured (OPT-066) | done (D440) |
| P0.4 | `contract.js`, `record.js` and a first `three.js` backend with the calls a test scene needs; the contract test in Node and in the browser | done (D441) |
| P0.5 | `world.py`, `ocean-drive.json`, `globe.json`, `GET /scene-world/<id>`, their tests | done (D442: `desmou/scene_world.py`; the worlds in `web/scene/worlds/`) |
| P0.6 | The harness: build ms and frame ms per tier for a test scene of the target's complexity and for the globe; on SwiftShader (CI) and on his card (**inside DesMou**, Settings ▸ Ανοιχτές προβολές, his choice in D443: the pane cannot load the libraries, which are not in Git); recorded in OPT-067 | built (D445); his card's run is his |
| P0.7 | The page's policy: three.js and postprocessing under `script-src 'self'` as it is; **Rapier's worker with `'wasm-unsafe-eval'` on that one response** | **yes** (D441); done |
| P0.8 | The `ocean-assets-v2` list (CC0, ≤ 150 MB) shown to him | **yes to the list** |
| Gate | sizes and SHA-256 recorded; the first frame under 3 s on his RTX 5060 at High; the globe's first frame measured | — |

**The downloads of P0.2 (npm metadata read 10/12/2026; no package downloaded yet):**

| Package | Licence | Files | Unpacked | Source |
|---|---|---|---|---|
| `three` 0.187.0 | MIT | 1,277 | 21,030,536 B | `registry.npmjs.org/three/-/three-0.187.0.tgz` |
| `postprocessing` 6.39.6 (peer `three` ≥ 0.168 < 0.188) | Zlib | 9 | 2,774,205 B | `registry.npmjs.org/postprocessing/-/postprocessing-6.39.6.tgz` |
| `@dimforge/rapier3d-deterministic` 0.21.0 | Apache-2.0 | 180 | 5,023,727 B | `registry.npmjs.org/@dimforge/rapier3d-deterministic/-/rapier3d-deterministic-0.21.0.tgz` |

Only the files used are vendored (for three.js the plan's §4 measured a used subset of about 540 KB minified); the
download is the whole package, checked against npm's `integrity` (SHA-512) before it is unpacked.

## 8. Open questions for the owner

1. Yes to this design (§2–§6)?
2. The globe in the Navigator: always offered (it is light and needs no download), or chosen in Settings like the
   scene?
3. Yes to the three downloads of §7?

## D465 integration boundary

Ocean Drive uses its own Three.js skinning, assembly, instancing and material adapters. Its pose data, fixed-step controller and geometric tests remain separate from the camera. Backend portability of these custom materials is unverified. See [0.45 review and measurements](DESMOU_STREET_045.md).
