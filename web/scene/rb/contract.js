// DesMou scene engine · the render-backend contract (D439, D441; docs/DESMOU_SCENE_BACKEND_DESIGN.md §3).
//
// The engine's parts and the Navigator's globe talk to a backend only through these calls, with opaque handles
// (integers) and plain data; no object of a library crosses. Materials and image passes are closed sets of named
// kinds with checked parameters, so a second backend (WebGPU, or another library) implements the same calls with
// its own shaders. A new kind, or a new call, is a change of RB_VERSION.
//
// A backend is an object made by its module's rbOpen(canvas, opts) (a Promise): { id, version, caps, geometry,
// model (a Promise), texture, environment, material, set, node, instances, transforms, visible, light, camera, view,
// jitter, target, pass, compile (a Promise), frame, pick, stats, resize, dispose, on }. caps.kinds and caps.passes say
// which kinds it draws today; caps.environment whether it takes an HDRI. Coordinates: y up, metres; pick(x, y) takes
// CSS pixels from the canvas's top left and answers {id, instance} or null; node(model, 0, m4) and instances(model, 0, n)
// keep the model's own materials (D446: a model is instanced as a whole, each of its meshes at the instance's matrix).
// texture({..., flipY: false}) keeps the image's rows as they are, as glTF's UVs expect (default true: the GL convention).
// pick(x, y).instance is the instance's index for instanced sets, null otherwise.
//
// Version 2 (D449, P2 of the plan: the sky, the light, the ground's materials, the water):
// - environment(hdrBytes) takes a Radiance picture (.hdr, RGBE); its handle can be a material's texture (the `sky` kind's
//   `map` and `mapB`) or the source of a `sky` light;
// - the `sky` kind: the dome drawn behind everything (a sphere node with it follows the camera), a physically based
//   daylight (Rayleigh and Mie scattering, the sun's disc) from the sun's elevation and azimuth, the moon and the stars by
//   night, and up to two HDRIs blended over it (the timecycle's keys) above `mapFrom` degrees of elevation (an HDRI's own
//   ground and buildings stay below it);
// - the `water` kind draws: Gerstner waves (`waves` of them, `height` metres, `speed`) moved by frame({time}), the
//   environment's reflection, and a planar reflection at `planar` of the drawing buffer's size (0: none);
// - `pbr` gains `wetness` and `puddles` (wet asphalt: darker, smoother, standing water where a fixed world-space mask says)
//   and `detail` (a fine procedural relief, for sand until its texture comes);
// - lights: a `sun` with `shadow` is cascaded: `cascades` maps (1-4) of `shadowSize` over `shadowFar` metres from the
//   camera (set at run time); a `sky` light lights the scene from its `source` (a `sky` material or an environment),
//   re-read when set(light, 'refresh', true);
// - fog({color, density}): exponential fog, its colour and density set at run time (made before compile());
// - caps.lights lists the light types a backend draws and caps.fog says whether it has fog.
//
// Version 3 (D451, P3 of the plan: the final image, its three layers and the anti-aliasing):
// - lut({size, data}): a 3D colour table of size³ RGBA8 texels (red fastest, then green, then blue) over sRGB-encoded colour, a
//   texture of the lut3d pass; the pass blends two (`lut`, `lutB` by `mix`: the timecycle's two keys) by `strength`;
// - every pass takes `on` (default true): the debug overlay's switch, at any time, building no program;
// - set(pass, name, value) after compile(): every parameter but a program's own (RB_PASS_FIXED: bloom.levels, tonemap.mode,
//   smaa.preset), so the timecycle moves the exposure, the bloom and the grade every frame;
// - exposure: `value` in stops, and with `adapt` the eye's adaptation to the image's average luminance (towards middle grey,
//   within ± `range` stops, at `speed`), measured on the card, never read back; setting `adapt` (again) starts it from the
//   picture as it is (a cut: a jump of the hour, a still picture);
// - taa: with it on, the backend jitters every frame itself (Halton 2, 3: 8 positions within the pixel), reprojects the history
//   by the depth and the camera's last view, clamps it to the pixel's neighbourhood and keeps `feedback` of it; jitter(x, y) is
//   for a backend without it;
// - RB_PASS_ORDER: the anti-aliasing in time first, on the HDR image (before the light layer); the lens and screen layer last;
// - drawn(instances, n): only the first n instances of a set are drawn (a set is made at its capacity; a level of detail packs
//   the instances it shows first, so the others cost nothing: before, an instance held at scale 0 was still drawn).

export const RB_VERSION = 3;

export const RB_SHAPES = Object.freeze(['sphere', 'plane', 'box', 'ring']);
export const RB_SPACES = Object.freeze(['srgb', 'linear']);
export const RB_LIGHTS = Object.freeze(['sun', 'point', 'spot', 'ambient', 'sky']);

const num = (lo, hi) => ({ type: 'number', lo, hi });
const colour = { type: 'colour' };
const texture = { type: 'texture' };
const flag = { type: 'boolean' };

// kind -> parameter -> rule; a parameter not listed is refused
export const RB_MATERIALS = Object.freeze({
  pbr: { color: colour, roughness: num(0, 1), metalness: num(0, 1), map: texture, normalMap: texture, armMap: texture,
         emissive: colour, emissiveIntensity: num(0, 1e4), opacity: num(0, 1), shadows: flag,
         wetness: num(0, 1), puddles: num(0, 1), detail: num(0, 1) },
  unlit: { color: colour, map: texture, opacity: num(0, 1), wireframe: flag },
  emissive: { color: colour, intensity: num(0, 1e4) },
  water: { color: colour, roughness: num(0, 1), waves: num(0, 8), speed: num(0, 10), height: num(0, 5), planar: num(0, 1) },
  foliage: { color: colour, map: texture, normalMap: texture, translucency: texture, bend: num(0, 1), flutter: num(0, 4) },
  line: { color: colour, opacity: num(0, 1), vertexColors: flag },
  point: { color: colour, size: num(0, 256), opacity: num(0, 1), sizeAttenuation: flag, vertexColors: flag },
  sprite: { color: colour, map: texture, size: num(0, 1e4), opacity: num(0, 1) },
  // v2: angles in degrees (azimuth from north, -z, towards east, +x); intensity scales the whole dome (the key's exposure)
  sky: { sunElevation: num(-90, 90), sunAzimuth: num(-360, 360), moonElevation: num(-90, 90), moonAzimuth: num(-360, 360),
         turbidity: num(1, 20), rayleigh: num(0, 4), mie: num(0, 0.1), mieG: num(0, 0.9999), intensity: num(0, 100),
         stars: num(0, 1), moon: num(0, 1), map: texture, mapB: texture, mix: num(0, 1), mapWeight: num(0, 1), mapIntensity: num(0, 100),
         mapFrom: num(-10, 90) },
});

export const RB_PASSES = Object.freeze({
  bloom: { intensity: num(0, 20), threshold: num(0, 100), smoothing: num(0, 1), levels: num(1, 8), radius: num(0, 1), on: flag },
  exposure: { value: num(-10, 10), adapt: flag, range: num(0, 4), speed: num(0.01, 20), on: flag },
  tonemap: { mode: { type: 'enum', of: ['agx', 'aces', 'neutral', 'reinhard', 'linear'] }, on: flag },
  lut3d: { lut: texture, lutB: texture, mix: num(0, 1), strength: num(0, 1), on: flag },
  lens: { vignette: num(0, 1), grain: num(0, 1), aberration: num(0, 0.05), on: flag },
  fxaa: { on: flag },
  smaa: { preset: { type: 'enum', of: ['low', 'medium', 'high', 'ultra'] }, on: flag },
  taa: { feedback: num(0, 1), on: flag },
});
// v3: the parameters that are a program's own (set when the pass is made, never after compile())
export const RB_PASS_FIXED = Object.freeze({ bloom: ['levels'], tonemap: ['mode'], smaa: ['preset'] });
// the order of the final image: the anti-aliasing in time on the HDR image, plan §2.2 post's light and colour layers, the
// anti-aliasing of the finished image, and the lens and screen layer last (its grain and aberration are not smoothed away)
export const RB_PASS_ORDER = Object.freeze(['taa', 'exposure', 'bloom', 'tonemap', 'lut3d', 'smaa', 'fxaa', 'lens']);
export const RB_LUT_SIZES = Object.freeze([2, 64]);

export class RbError extends Error {
  constructor(code, detail) { super(code + (detail ? ': ' + detail : '')); this.name = 'RbError'; this.code = code; }
}

function rbValue(rule, value, name) {
  const bad = () => { throw new RbError('bad-param', name); };
  switch (rule.type) {
    case 'number': if (typeof value !== 'number' || !Number.isFinite(value) || value < rule.lo || value > rule.hi) bad(); break;
    case 'boolean': if (typeof value !== 'boolean') bad(); break;
    case 'colour': if (!(Number.isInteger(value) && value >= 0 && value <= 0xffffff)) bad(); break;
    case 'texture': if (!(Number.isInteger(value) && value > 0)) bad(); break;
    case 'enum': if (!rule.of.includes(value)) bad(); break;
    default: bad();
  }
  return value;
}

function rbParams(table, kind, params, what) {
  const rules = Object.prototype.hasOwnProperty.call(table, kind) ? table[kind] : null;
  if (!rules) throw new RbError('unknown-' + what, String(kind));
  if (params === undefined) return {};
  if (!params || typeof params !== 'object' || Array.isArray(params)) throw new RbError('bad-param', what);
  const out = {};
  for (const [name, value] of Object.entries(params)) {
    if (!Object.prototype.hasOwnProperty.call(rules, name)) throw new RbError('unknown-param', kind + '.' + name);
    out[name] = rbValue(rules[name], value, kind + '.' + name);
  }
  return out;
}

export const rbMaterialParams = (kind, params) => rbParams(RB_MATERIALS, kind, params, 'material');
export const rbPassParams = (kind, params) => rbParams(RB_PASSES, kind, params, 'pass');
// v3: what set(pass, name, value) takes; `compiled` refuses a program's own parameter after compile()
export function rbPassParam(kind, name, value, compiled) {
  const v = rbPassParams(kind, { [name]: value })[name];
  if (compiled && (RB_PASS_FIXED[kind] || []).includes(name)) throw new RbError('unsupported', kind + '.' + name + ' after compile');
  return v;
}

// v3: a 3D colour table: {size, data} with size³ RGBA8 texels, red fastest
export function rbLut(desc) {
  if (!desc || !Number.isInteger(desc.size) || desc.size < RB_LUT_SIZES[0] || desc.size > RB_LUT_SIZES[1]) throw new RbError('bad-lut', 'size');
  if (!(desc.data instanceof Uint8Array) || desc.data.length !== desc.size ** 3 * 4) throw new RbError('bad-lut', 'data');
  return { size: desc.size, data: desc.data };
}

export function rbMaterialParam(kind, name, value) {
  return rbMaterialParams(kind, { [name]: value })[name];
}

// geometry: a shape {shape, ...} or raw arrays {positions, normals?, uvs?, colors?, indices?}
export function rbGeometry(desc) {
  if (!desc || typeof desc !== 'object') throw new RbError('bad-geometry');
  if (desc.shape !== undefined) {
    if (!RB_SHAPES.includes(desc.shape)) throw new RbError('bad-geometry', String(desc.shape));
    const size = desc.size === undefined ? 1 : desc.size, detail = desc.detail === undefined ? 16 : desc.detail;
    if (typeof size !== 'number' || !(size > 0) || !Number.isFinite(size)) throw new RbError('bad-geometry', 'size');
    if (!Number.isInteger(detail) || detail < 3 || detail > 256) throw new RbError('bad-geometry', 'detail');
    return { shape: desc.shape, size, detail };
  }
  const p = desc.positions;
  if (!(p instanceof Float32Array) || p.length === 0 || p.length % 3) throw new RbError('bad-geometry', 'positions');
  const n = p.length / 3, check = (a, k, name) => {
    if (a === undefined) return undefined;
    if (!(a instanceof Float32Array) || a.length !== n * k) throw new RbError('bad-geometry', name);
    return a;
  };
  let indices;
  if (desc.indices !== undefined) {
    if (!(desc.indices instanceof Uint32Array || desc.indices instanceof Uint16Array) || desc.indices.some((i) => i >= n)) {
      throw new RbError('bad-geometry', 'indices');
    }
    indices = desc.indices;
  }
  return { positions: p, normals: check(desc.normals, 3, 'normals'), uvs: check(desc.uvs, 2, 'uvs'),
           colors: check(desc.colors, 3, 'colors'), indices };
}

// v3: how many instances of a set of `count` are drawn
export function rbDrawn(n, count) {
  if (!Number.isInteger(n) || n < 0 || n > count) throw new RbError('bad-count', String(n));
  return n;
}

export function rbMatrix(m) {
  if (!(m instanceof Float32Array) || m.length !== 16 || !m.every(Number.isFinite)) throw new RbError('bad-matrix');
  return m;
}

export function rbLight(desc) {
  if (!desc || !RB_LIGHTS.includes(desc.type)) throw new RbError('bad-light');
  const out = { type: desc.type, color: desc.color === undefined ? 0xffffff : rbValue(colour, desc.color, 'light.color'),
                intensity: desc.intensity === undefined ? 1 : rbValue(num(0, 1e5), desc.intensity, 'light.intensity'),
                shadow: desc.shadow === undefined ? false : rbValue(flag, desc.shadow, 'light.shadow') };
  if (desc.shadowSize !== undefined && ![512, 1024, 2048, 4096].includes(desc.shadowSize)) throw new RbError('bad-light', 'shadowSize');
  out.shadowSize = desc.shadowSize || 1024;
  if (desc.cascades !== undefined && !(Number.isInteger(desc.cascades) && desc.cascades >= 1 && desc.cascades <= 4)) throw new RbError('bad-light', 'cascades');
  out.cascades = desc.cascades || 1;
  // v2: how far from the camera the cascades reach (metres)
  out.shadowFar = desc.shadowFar === undefined ? 120 : rbValue(num(10, 5000), desc.shadowFar, 'light.shadowFar');
  // v2: a sky light's source (a `sky` material or an environment, checked by the backend) and its picture's size
  if (desc.type === 'sky') {
    if (!(Number.isInteger(desc.source) && desc.source > 0)) throw new RbError('bad-light', 'source');
    out.source = desc.source;
    if (desc.size !== undefined && ![32, 64, 128, 256].includes(desc.size)) throw new RbError('bad-light', 'size');
    out.size = desc.size || 128;
  } else if (desc.source !== undefined || desc.size !== undefined) throw new RbError('bad-light', 'source');
  return out;
}

const vec3 = (v, name) => {
  if (!Array.isArray(v) || v.length !== 3 || !v.every(Number.isFinite)) throw new RbError('bad-param', name);
  return v.slice();
};
// what set(light, name, value) takes
export function rbLightParam(name, value) {
  if (name === 'direction' || name === 'position') return vec3(value, 'light.' + name);
  if (name === 'color') return rbValue(colour, value, 'light.color');
  if (name === 'intensity') return rbValue(num(0, 1e5), value, 'light.intensity');
  if (name === 'shadowFar') return rbValue(num(10, 5000), value, 'light.shadowFar');
  if (name === 'refresh') return rbValue(flag, value, 'light.refresh');
  throw new RbError('unknown-param', 'light.' + name);
}

// v2: exponential fog
export function rbFog(desc) {
  const d = desc || {};
  return { color: d.color === undefined ? 0x808080 : rbValue(colour, d.color, 'fog.color'),
           density: d.density === undefined ? 0.002 : rbValue(num(0, 0.2), d.density, 'fog.density') };
}
export function rbFogParam(name, value) {
  if (name === 'color') return rbValue(colour, value, 'fog.color');
  if (name === 'density') return rbValue(num(0, 0.2), value, 'fog.density');
  throw new RbError('unknown-param', 'fog.' + name);
}

export function rbCamera(desc) {
  const d = desc || {};
  const fov = d.fov === undefined ? 60 : d.fov, near = d.near === undefined ? 0.1 : d.near, far = d.far === undefined ? 1000 : d.far;
  if (!(fov > 1 && fov < 179) || !(near > 0) || !(far > near)) throw new RbError('bad-camera');
  return { fov, near, far };
}

// The conformance run: the same calls on any backend; returns what it saw (no pixels: the e2e reads those).
export async function rbConformance(rb) {
  const seen = { id: rb.id, version: rb.version, kinds: [...rb.caps.kinds], passes: [...rb.caps.passes] };
  if (rb.version !== RB_VERSION) throw new RbError('version', String(rb.version));
  const sphere = rb.geometry({ shape: 'sphere', size: 1, detail: 24 });
  const plane = rb.geometry({ shape: 'plane', size: 50 });
  const tri = rb.geometry({ positions: new Float32Array([0, 0, 0, 1, 0, 0, 0, 1, 0]), indices: new Uint16Array([0, 1, 2]) });
  const handles = [sphere, plane, tri];
  const mats = {};
  for (const kind of ['pbr', 'unlit', 'emissive', 'line', 'point']) {
    if (rb.caps.kinds.includes(kind)) mats[kind] = rb.material(kind, { color: 0x88aaff });
  }
  const refused = [];
  for (const [kind, params] of [['pbr', { roughness: 2 }], ['pbr', { shininess: 1 }], ['glass', {}], ['unlit', { color: -1 }]]) {
    try { rb.material(kind, params); } catch (e) { if (e instanceof RbError) refused.push(e.code); else throw e; }
  }
  seen.refused = refused;
  const I = new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
  const ground = rb.node(plane, mats.pbr || mats.unlit, I);
  const many = rb.instances(sphere, mats.pbr || mats.unlit, 64);
  const ms = new Float32Array(16 * 64);
  for (let i = 0; i < 64; i++) { ms.set(I, 16 * i); ms[16 * i + 12] = (i % 8) * 2 - 7; ms[16 * i + 13] = 1; ms[16 * i + 14] = Math.floor(i / 8) * -2; }
  rb.transforms(many, ms, 0, 64);
  if (rb.version >= 3) { rb.drawn(many, 32); try { rb.drawn(many, 65); seen.badDrawn = 'accepted'; } catch (e) { seen.badDrawn = e.code; } rb.drawn(many, 64); }
  rb.visible(ground, true);
  const sun = rb.light({ type: 'sun', intensity: 2, shadow: true, shadowSize: 1024, cascades: 2, shadowFar: 60 });
  rb.light({ type: 'ambient', intensity: 0.3 });
  const v2 = rb.version >= 2;
  if (v2 && rb.caps.kinds.includes('sky')) {
    const sky = rb.material('sky', { sunElevation: 30, sunAzimuth: 120, turbidity: 3, intensity: 1 });
    rb.node(sphere, sky, I);
    if ((rb.caps.lights || []).includes('sky')) seen.skyLight = rb.light({ type: 'sky', source: sky, intensity: 0.5, size: 32 });
    try { rb.light({ type: 'sky', source: sphere }); seen.badSource = 'accepted'; } catch (e) { seen.badSource = e.code; }
  }
  if (v2 && rb.caps.kinds.includes('water')) rb.node(plane, rb.material('water', { color: 0x16465f, waves: 4, height: 0.4, speed: 1 }), I);
  if (v2 && rb.caps.fog) seen.fog = rb.fog({ color: 0x8899aa, density: 0.01 });
  const cam = rb.camera({ fov: 60, near: 0.1, far: 200 });
  const V = new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 3, 14, 1]);
  rb.view(cam, V);
  rb.set(sun, 'direction', [0.4, -1, 0.3]);
  if (v2) rb.set(sun, 'shadowFar', 80);
  const passOf = {};
  if (rb.version >= 3 && rb.caps.passes.includes('lut3d')) {
    const n = 4, data = new Uint8Array(n ** 3 * 4);
    for (let b = 0, i = 0; b < n; b++) for (let g = 0; g < n; g++) for (let r = 0; r < n; r++, i += 4) data.set([r * 85, g * 85, b * 85, 255], i);
    seen.lut = rb.lut({ size: n, data });
    try { rb.lut({ size: n, data: new Uint8Array(8) }); seen.badLut = 'accepted'; } catch (e) { seen.badLut = e.code; }
  }
  for (const kind of RB_PASS_ORDER) {
    if (!rb.caps.passes.includes(kind)) continue;
    passOf[kind] = rb.pass(kind, kind === 'lut3d' && seen.lut ? { lut: seen.lut, strength: 1 } : {});
  }
  const built = await rb.compile();
  seen.compiled = typeof built.ms === 'number' && built.ms >= 0;
  rb.frame({ camera: cam, time: 0 });
  if (seen.skyLight) rb.set(seen.skyLight, 'refresh', true);
  if (seen.fog) rb.set(seen.fog, 'density', 0.02);
  rb.frame({ camera: cam, time: 1 / 60 });
  if (rb.version >= 3) {
    // v3: a pass turned off and on, and moved, after compile(); a program's own parameter refused then
    const set = [];
    for (const [kind, h] of Object.entries(passOf)) { rb.set(h, 'on', false); rb.frame({ camera: cam, time: 2 / 60 }); rb.set(h, 'on', true); set.push(kind); }
    if (passOf.exposure) rb.set(passOf.exposure, 'value', -1);
    if (passOf.bloom) {
      rb.set(passOf.bloom, 'intensity', 2);
      try { rb.set(passOf.bloom, 'levels', 3); seen.fixedAfter = 'accepted'; } catch (e) { seen.fixedAfter = e.code; }
    }
    rb.frame({ camera: cam, time: 3 / 60 });
    seen.switched = set;
  }
  seen.stats = rb.stats();
  seen.pickMiss = rb.pick(-1, -1);
  seen.handles = handles.every((h) => Number.isInteger(h) && h > 0) && new Set(handles).size === handles.length;
  try { rb.transforms(many, new Float32Array(15), 0, 1); seen.badTransforms = 'accepted'; } catch (e) { seen.badTransforms = e.code; }
  try { rb.node(9999, mats.pbr || mats.unlit, I); seen.badHandle = 'accepted'; } catch (e) { seen.badHandle = e.code; }
  rb.dispose();
  return seen;
}
