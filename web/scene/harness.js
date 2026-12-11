// DesMou scene engine · the harness (P0.6; plan §5 P0, docs/DESMOU_SCENE_BACKEND_DESIGN.md §7).
//
// It measures, on the computer it runs on, what the gate of P0 asks: the build (every program compiled before the first
// frame) and the frame times per tier (Low, Medium, High, Ultra, plan §3) for a test scene of the target's complexity, and
// the same for the Navigator's globe. Everything goes through the render-backend contract; the test scene is procedural
// (boxes and spheres in the numbers the plan's tiers name: palms, buildings with lit windows, cars, lamps, a sun with
// shadows, the three image layers and anti-aliasing), so it needs no asset. High runs first, in a page that has built
// nothing yet, so its build is the cold one the gate is about (under 3 s to the first frame on the owner's RTX 5060).
// Frames are timed with a 1×1 read of the picture after each, which waits for the card: wall-clock times, not the card's
// own timer. Nothing is sent anywhere: the result is shown, and copied only on the person's press.
import { globeMount } from './globe.js';

// plan §3, as the contract can draw it today (D449: the sun's shadows cascaded as in plan §3; TAA comes with P3: SMAA stands in for it)
export const HARNESS_TIERS = Object.freeze({
  low: { scale: 0.6, shadow: 1024, cascades: 1, far: 60, lamps: 0, bloom: 4, aa: 'fxaa', palms: 120, budgetMs: 33 },
  medium: { scale: 0.8, shadow: 2048, cascades: 2, far: 100, lamps: 2, bloom: 5, aa: 'smaa', palms: 250, budgetMs: 25 },
  high: { scale: 1.0, shadow: 2048, cascades: 3, far: 150, lamps: 4, bloom: 6, aa: 'smaa', palms: 500, budgetMs: 16.7 },
  ultra: { scale: 1.0, shadow: 4096, cascades: 4, far: 250, lamps: 8, bloom: 6, aa: 'smaa', palms: 900, budgetMs: 16.7 },
});
export const HARNESS_ORDER = Object.freeze(['high', 'low', 'medium', 'ultra']);
export const HARNESS_SIZE = Object.freeze([1920, 1080]);

const M = (sx, sy, sz, x, y, z) => [sx, 0, 0, 0, 0, sy, 0, 0, 0, 0, sz, 0, x, y, z, 1];
// a deterministic sequence (the same scene on every computer)
function rand(seed) { let s = seed >>> 0; return () => { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 4294967296; }; }
function fill(count, make) { const out = new Float32Array(16 * count); for (let i = 0; i < count; i++) out.set(make(i), 16 * i); return out; }

// the test scene: what P1–P4 will draw, in the tier's numbers, through the contract only
export function harnessScene(rb, tier) {
  const t = HARNESS_TIERS[tier], r = rand(7);
  const box = rb.geometry({ shape: 'box', size: 1 }), ball = rb.geometry({ shape: 'sphere', size: 1, detail: 16 });
  const I = new Float32Array(M(1, 1, 1, 0, 0, 0));
  rb.node(rb.geometry({ shape: 'plane', size: 800 }), rb.material('pbr', { color: 0x2a2c30, roughness: 0.35 }), I);
  const road = rb.instances(box, rb.material('pbr', { color: 0x1b1c1f, roughness: 0.25 }), 40);
  rb.transforms(road, fill(40, (i) => M(8.3, 0.05, 20, 0, 0.025, -400 + 20 * i + 10)), 0, 40);
  const sand = rb.instances(box, rb.material('pbr', { color: 0xd8c39a, roughness: 0.9 }), 40);
  rb.transforms(sand, fill(40, (i) => M(30, 0.04, 20, 26, 0.02, -400 + 20 * i + 10)), 0, 40);
  const palms = t.palms;
  const trunks = rb.instances(box, rb.material('pbr', { color: 0x6b5236, roughness: 0.8 }), palms);
  const crowns = rb.instances(ball, rb.material('pbr', { color: 0x2f6b3a, roughness: 0.7 }), palms);
  const at = [];
  for (let i = 0; i < palms; i++) { const side = i % 2 ? 1 : -1; at.push([side * (6.2 + r() * 1.5 + (i % 4 > 1 ? 14 : 0)), -400 + (800 * i) / palms + r() * 1.5, 6 + r() * 4]); }
  rb.transforms(trunks, fill(palms, (i) => M(0.35, at[i][2], 0.35, at[i][0], at[i][2] / 2, at[i][1])), 0, palms);
  rb.transforms(crowns, fill(palms, (i) => M(2.2, 0.9, 2.2, at[i][0], at[i][2], at[i][1])), 0, palms);
  const blocks = 160, palette = [0xf8b8c6, 0x9eebd6, 0xfaed9e, 0xa8ccfa];
  const sizes = [];
  for (let i = 0; i < blocks; i++) sizes.push([10 + r() * 6, 12 + r() * 24, 10 + r() * 4]);
  for (let k = 0; k < 4; k++) {
    const own = sizes.map((s, i) => [s, i]).filter(([, i]) => i % 4 === k);
    const set = rb.instances(box, rb.material('pbr', { color: palette[k], roughness: 0.6 }), own.length);
    rb.transforms(set, fill(own.length, (j) => { const [s, i] = own[j]; return M(s[0], s[1], s[2], -22 - s[2] / 2, s[1] / 2, -400 + 5 * i); }), 0, own.length);
  }
  const windows = 4000;
  const lit = rb.instances(box, rb.material('emissive', { color: 0xffd9a0, intensity: 3 }), windows);
  rb.transforms(lit, fill(windows, (i) => { const b = i % blocks, s = sizes[b]; return M(0.05, 1.1, 1.4, -22 + 0.03, 2 + ((i * 7) % 11) * 2.2 % s[1], -400 + 5 * b + ((i * 3) % 5) - 2); }), 0, windows);
  const cars = 80;
  const body = rb.instances(box, rb.material('pbr', { color: 0xc0c4cc, roughness: 0.2, metalness: 0.9 }), cars);
  rb.transforms(body, fill(cars, (i) => M(1.9, 1.3, 4.4, i % 2 ? 2.1 : -2.1, 0.75, -400 + 10 * i)), 0, cars);
  const lamps = 60;
  const bulbs = rb.instances(ball, rb.material('emissive', { color: 0xff40a0, intensity: 8 }), lamps);
  rb.transforms(bulbs, fill(lamps, (i) => M(0.4, 0.4, 0.4, i % 2 ? 5 : -5, 7, -400 + (800 * i) / lamps)), 0, lamps);
  const sun = rb.light({ type: 'sun', intensity: 2.5, shadow: true, shadowSize: t.shadow, cascades: t.cascades, shadowFar: t.far });
  rb.set(sun, 'direction', [-0.4, -1, -0.3]);
  rb.light({ type: 'ambient', intensity: 0.35 });
  for (let i = 0; i < t.lamps; i++) {
    const l = rb.light({ type: 'spot', color: 0xffb070, intensity: 60, shadow: true, shadowSize: 512 });
    rb.set(l, 'position', [i % 2 ? 5 : -5, 7, -60 + 30 * i]);
  }
  rb.pass('exposure', { value: 0 });
  rb.pass('bloom', { intensity: 1.2, threshold: 1, levels: t.bloom });
  rb.pass('tonemap', { mode: 'agx' });
  rb.pass('lens', { vignette: 0.35 });
  rb.pass(t.aa, t.aa === 'smaa' ? { preset: tier === 'ultra' ? 'ultra' : 'high' } : {});
}

// the camera drives along the road
export function harnessView(f) {
  const z = 120 - f * 1.2, x = Math.sin(f / 30) * 1.5;
  return new Float32Array([1, 0, 0, 0, 0, Math.cos(-0.08), Math.sin(-0.08), 0, 0, -Math.sin(-0.08), Math.cos(-0.08), 0, x, 1.6, z, 1]);
}

const pct = (sorted, p) => sorted[Math.min(sorted.length - 1, Math.max(0, Math.round((p / 100) * (sorted.length - 1))))];
const round1 = (v) => Math.round(v * 10) / 10;
function summary(times) {
  const s = times.slice().sort((a, b) => a - b), mean = times.reduce((a, b) => a + b, 0) / times.length;
  return { p50: round1(pct(s, 50)), p95: round1(pct(s, 95)), mean: round1(mean), max: round1(s[s.length - 1]), n: times.length };
}

// the 1×1 read after a frame: it returns once the card has drawn it
function syncOf(rb) {
  const gl = typeof rb.gl === 'function' ? rb.gl() : null, px = new Uint8Array(4);
  return () => { if (gl) gl.readPixels(0, 0, 1, 1, gl.RGBA, gl.UNSIGNED_BYTE, px); };
}

// one tier: a fresh backend on a fresh canvas, built, then `frames` frames timed
export async function harnessTier(host, tier, opts = {}) {
  const now = () => performance.now();
  const doc = host.ownerDocument, canvas = doc.createElement('canvas');
  canvas.className = 'harness-canvas';
  host.replaceChildren(canvas);
  const open = opts.rbOpen || (await import('./rb/three.js')).rbOpen;
  const t0 = now();
  const rb = await open(canvas, { lib: opts.lib, background: 0x0b1020 });
  try {
    const [w, h] = opts.size || HARNESS_SIZE;
    rb.resize(w, h, HARNESS_TIERS[tier].scale);
    const cam = rb.camera({ fov: 55, near: 0.1, far: 900 });
    rb.view(cam, harnessView(0));
    harnessScene(rb, tier);
    const built = await rb.compile();
    const buildMs = now() - t0, sync = syncOf(rb);
    const f0 = now();
    rb.frame({ camera: cam, time: 0, delta: 1 / 60 });
    sync();
    const firstFrameMs = now() - f0;
    const times = [], frames = opts.frames ?? 120;
    for (let f = 1; f <= frames; f++) {
      const a = now();
      rb.view(cam, harnessView(f));
      rb.frame({ camera: cam, time: f / 60, delta: 1 / 60 });
      sync();
      times.push(now() - a);
      if (f % 30 === 0) await new Promise((ok) => setTimeout(ok, 0)); // let the page breathe
    }
    const st = rb.stats();
    return { tier, scale: HARNESS_TIERS[tier].scale, buildMs: Math.round(buildMs), compileMs: built.ms, firstFrameMs: round1(firstFrameMs),
             readyMs: Math.round(buildMs + firstFrameMs), frame: summary(times), budgetMs: HARNESS_TIERS[tier].budgetMs,
             draws: st.draws, triangles: st.triangles, programs: st.programs, renderer: rb.caps.renderer, caps: { ...rb.caps, kinds: undefined, passes: undefined } };
  } finally {
    rb.dispose();
    canvas.remove();
  }
}

// the globe with a busy graph: 40 anchors, 120 views, 24 recent places
export function harnessGraph() {
  const anchors = [], views = [], recent = [];
  for (let i = 0; i < 24; i++) anchors.push({ key: 'course:' + i, kind: 'course', label: 'Course ' + i });
  for (let i = 0; i < 6; i++) anchors.push({ key: 'person:' + i, kind: 'person', label: 'Person ' + i });
  for (let i = 0; i < 8; i++) anchors.push({ key: 'tool:' + i, kind: 'tool', label: 'Tool ' + i });
  for (let i = 0; i < 2; i++) anchors.push({ key: 'window:' + i, kind: 'window', label: 'Window ' + i });
  for (let i = 0; i < 120; i++) views.push({ key: 'view:' + i, label: 'View ' + i, anchors: [anchors[i % 24].key, ...(i % 3 ? [] : [anchors[24 + (i % 16)].key])] });
  for (let i = 0; i < 24; i++) recent.push({ key: 'place:' + i, label: 'Place ' + i });
  return { anchors, views, recent };
}

export async function harnessGlobe(host, world, opts = {}) {
  const now = () => performance.now();
  host.replaceChildren();
  host.style.position = 'relative';
  const t0 = now();
  const g = await globeMount(host, { graph: harnessGraph(), world, rbOpen: opts.rbOpen, lib: opts.lib, background: 0x0b1020 });
  if (g.failed) return { failed: g.failed };
  try {
    const readyMs = now() - t0, rb = g.mount.rb, sync = syncOf(rb), times = [];
    for (let f = 0; f < (opts.frames ?? 120); f++) {
      g.select('view:' + (f % 120), true); // turns the globe to a view: a new mark and a new camera each frame
      const a = now();
      rb.view(g.mount.ctx.camera, g.mount.ctx.view);
      rb.frame({ camera: g.mount.ctx.camera, time: f / 60, delta: 1 / 60 });
      sync();
      times.push(now() - a);
      if (f % 30 === 29) await new Promise((ok) => setTimeout(ok, 0));
    }
    return { buildMs: g.info.buildMs, compileMs: g.info.compileMs, firstFrameMs: g.info.firstFrameMs, readyMs: Math.round(readyMs), frame: summary(times),
             draws: rb.stats().draws, triangles: rb.stats().triangles, programs: rb.stats().programs };
  } finally { g.stop(); }
}

// the whole run: High first (cold), then Low, Medium, Ultra, then the globe; progress(text) after each step
export async function harnessRun(host, opts = {}) {
  const out = { harness: 1, when: new Date().toISOString(), userAgent: navigator.userAgent, dpr: devicePixelRatio, size: (opts.size || HARNESS_SIZE).slice(), tiers: {} };
  for (const tier of opts.tiers || HARNESS_ORDER) {
    if (opts.progress) opts.progress(tier);
    const r = await harnessTier(host, tier, opts);
    out.renderer = out.renderer || r.renderer;
    out.caps = out.caps || r.caps;
    delete r.renderer; delete r.caps;
    out.tiers[tier] = r;
  }
  if (opts.world) {
    if (opts.progress) opts.progress('globe');
    out.globe = await harnessGlobe(host, opts.world, opts);
  }
  const high = out.tiers.high;
  out.gate = high ? { highReadyMs: high.readyMs, highUnder3s: high.readyMs < 3000, highFrameP95WithinBudget: high.frame.p95 <= high.budgetMs } : null;
  return out;
}
