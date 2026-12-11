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

export const RB_VERSION = 1;

export const RB_SHAPES = Object.freeze(['sphere', 'plane', 'box', 'ring']);
export const RB_SPACES = Object.freeze(['srgb', 'linear']);
export const RB_LIGHTS = Object.freeze(['sun', 'point', 'spot', 'ambient']);

const num = (lo, hi) => ({ type: 'number', lo, hi });
const colour = { type: 'colour' };
const texture = { type: 'texture' };
const flag = { type: 'boolean' };

// kind -> parameter -> rule; a parameter not listed is refused
export const RB_MATERIALS = Object.freeze({
  pbr: { color: colour, roughness: num(0, 1), metalness: num(0, 1), map: texture, normalMap: texture, armMap: texture,
         emissive: colour, emissiveIntensity: num(0, 1e4), opacity: num(0, 1), shadows: flag },
  unlit: { color: colour, map: texture, opacity: num(0, 1), wireframe: flag },
  emissive: { color: colour, intensity: num(0, 1e4) },
  water: { color: colour, roughness: num(0, 1), waves: num(0, 8), speed: num(0, 10) },
  foliage: { color: colour, map: texture, normalMap: texture, translucency: texture, bend: num(0, 1), flutter: num(0, 4) },
  line: { color: colour, opacity: num(0, 1), vertexColors: flag },
  point: { color: colour, size: num(0, 256), opacity: num(0, 1), sizeAttenuation: flag, vertexColors: flag },
  sprite: { color: colour, map: texture, size: num(0, 1e4), opacity: num(0, 1) },
});

export const RB_PASSES = Object.freeze({
  bloom: { intensity: num(0, 20), threshold: num(0, 100), smoothing: num(0, 1), levels: num(1, 8) },
  exposure: { value: num(-10, 10), adapt: flag },
  tonemap: { mode: { type: 'enum', of: ['agx', 'aces', 'neutral', 'reinhard', 'linear'] } },
  lut3d: { lut: texture, strength: num(0, 1) },
  lens: { vignette: num(0, 1), grain: num(0, 1), aberration: num(0, 0.05) },
  fxaa: {},
  smaa: { preset: { type: 'enum', of: ['low', 'medium', 'high', 'ultra'] } },
  taa: { feedback: num(0, 1) },
});
// the order of the final image (plan §2.2 post: light, colour, lens and screen), then anti-aliasing
export const RB_PASS_ORDER = Object.freeze(['exposure', 'bloom', 'tonemap', 'lut3d', 'lens', 'taa', 'smaa', 'fxaa']);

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
  throw new RbError('unknown-param', 'light.' + name);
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
  rb.visible(ground, true);
  const sun = rb.light({ type: 'sun', intensity: 2, shadow: true, shadowSize: 1024 });
  rb.light({ type: 'ambient', intensity: 0.3 });
  const cam = rb.camera({ fov: 60, near: 0.1, far: 200 });
  const V = new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 3, 14, 1]);
  rb.view(cam, V);
  rb.set(sun, 'direction', [0.4, -1, 0.3]);
  for (const kind of RB_PASS_ORDER) if (rb.caps.passes.includes(kind)) rb.pass(kind, {});
  const built = await rb.compile();
  seen.compiled = typeof built.ms === 'number' && built.ms >= 0;
  rb.frame({ camera: cam, time: 0 });
  rb.frame({ camera: cam, time: 1 / 60 });
  seen.stats = rb.stats();
  seen.pickMiss = rb.pick(-1, -1);
  seen.handles = handles.every((h) => Number.isInteger(h) && h > 0) && new Set(handles).size === handles.length;
  try { rb.transforms(many, new Float32Array(15), 0, 1); seen.badTransforms = 'accepted'; } catch (e) { seen.badTransforms = e.code; }
  try { rb.node(9999, mats.pbr || mats.unlit, I); seen.badHandle = 'accepted'; } catch (e) { seen.badHandle = e.code; }
  rb.dispose();
  return seen;
}
