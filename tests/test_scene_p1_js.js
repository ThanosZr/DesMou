// D446 (P1): the Ocean Drive scene's parts in Node, on the recording backend (no browser, no GPU), with the world as the backend
// serves it. Where the layout rules put things (the same seed, the same places; palms on their side and offset; cars in the outer
// lanes; the drive in the inner lane), the assets part (every file checked by size and SHA-256, a changed one refused), the tier
// (the setting, the renderer's hint, the profile's render scale; a run-time step down after 2 s over budget, never up past the
// first tier), the LOD part (instanced per model and level, far ones hidden, the tier's palm count) and the whole mount.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const crypto = require('node:crypto');
const { execFileSync } = require('node:child_process');
const { pathToFileURL } = require('node:url');

let checks = 0;
const ok = (value, label) => { assert.ok(value, label); checks++; };
const eq = (a, b, label) => { assert.deepEqual(a, b, label); checks++; };
const WEB = path.join(__dirname, '..', 'web');
const ROOT = path.join(__dirname, '..');

async function main() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'desmou-p1-'));
  for (const rel of ['core.js', 'scene.js', 'parts/layout.js', 'parts/ocean-parts.js', 'parts/sky-parts.js', 'parts/timecycle.js', 'rb/contract.js', 'rb/record.js', 'parts/post-parts.js', 'parts/grade.js', 'parts/city.js', 'parts/city-parts.js']) {
    fs.mkdirSync(path.dirname(path.join(dir, rel)), { recursive: true });
    fs.copyFileSync(path.join(WEB, 'scene', rel), path.join(dir, rel));
  }
  fs.writeFileSync(path.join(dir, 'package.json'), '{"type": "module"}\n');
  try {
    const L = await import(pathToFileURL(path.join(dir, 'parts', 'layout.js')).href);
    const P = await import(pathToFileURL(path.join(dir, 'parts', 'ocean-parts.js')).href);
    const C = await import(pathToFileURL(path.join(dir, 'core.js')).href);
    const { rbOpen } = await import(pathToFileURL(path.join(dir, 'rb', 'record.js')).href);
    // the world exactly as /scene-world/ocean-drive answers it (checked and normalised by desmou/scene_world.py)
    const answer = JSON.parse(execFileSync(process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3'), ['-c', 'import json; from desmou.scene_world import Worlds; from pathlib import Path; '
      + 'print(json.dumps(Worlds(Path("web/scene/worlds")).get("ocean-drive")[0]))'], { cwd: ROOT, encoding: 'utf8' }));
    const world = answer.world;

    // ---- the layout
    const road = L.layoutRoad(world);
    eq([road.z0, road.z1, road.width, road.lanes], [-400, 400, 8.3, 4], 'the road of the world file');
    const rows = L.layoutRows(world, road);
    eq(JSON.stringify(L.layoutRows(world, road)), JSON.stringify(rows), 'the same seed, the same palms');
    ok(rows.length > 90 && rows.length < 130, 'the palms of the two rows: ' + rows.length);
    ok(rows.filter((p) => p.side > 0).every((p) => Math.abs(p.x - 6.2) <= 0.45 + 1e-9), 'the +x row at its offset (jitter within 0.3 of it)');
    ok(rows.filter((p) => p.side < 0).every((p) => Math.abs(p.x + 7.5) <= 0.6 + 1e-9), 'the -x row at its offset');
    ok(rows.every((p) => world.models[p.model] && p.z >= road.z0 - 3 && p.z <= road.z1 + 3), 'only the world\'s models, along the road');
    const cars = L.layoutParked(world, road);
    ok(cars.length > 40, 'parked cars: ' + cars.length);
    ok(cars.every((c) => Math.abs(Math.abs(c.x) - (4.15 - 1.0375)) < 1e-9), 'in the outer lanes');
    const shore = L.layoutShore(world, road);
    eq([shore.sea.x0, shore.sand.x0], [40, 4.15 + 3.2], 'the sea from the world\'s 40 m, the sand from the pavement\'s edge');
    const v = L.layoutDrive(road, 0);
    ok(Math.abs(v[12] - 8.3 / 8) < 1e-9 && Math.abs(v[13] - 1.25) < 0.03 && v[14] === 380, 'the drive in the inner lane at a driver\'s eye');
    const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
    ok(Math.abs(dot([v[0], v[1], v[2]], [v[4], v[5], v[6]])) < 1e-9 && Math.abs(dot([v[8], v[9], v[10]], [v[4], v[5], v[6]])) < 1e-9, 'its axes orthogonal');
    ok(L.layoutDrive(road, 10)[14] < 380, 'and it moves down the road');
    const q = L.layoutQuad(0, 4, 0, 8, 0, 2);
    eq([...q.uvs], [0, 0, 2, 0, 2, 4, 0, 4], 'UVs in tiles of the given size');

    // ---- the tier
    eq(['SwiftShader Device', 'ANGLE (Mesa, llvmpipe)', 'ANGLE (Intel, Intel(R) UHD Graphics 620)', 'ANGLE (NVIDIA, NVIDIA GeForce RTX 5060 Laptop GPU)', 'n/a']
      .map(P.qualityHint), ['low', 'low', 'medium', 'high', 'high'], 'the hint from the renderer\'s name');

    // ---- the whole mount on the recording backend, with the files served by a fetcher that checks nothing itself
    const bytes = {};
    const fake = (name) => {
      if (name.endsWith('.glb')) { const b = Buffer.alloc(64); b.write('glTF', 0, 'latin1'); b.write(name, 12, 'latin1'); return b; }
      return Buffer.from('image ' + name);
    };
    for (const name of Object.keys(answer.assets)) bytes[name] = fake(name);
    // the index the backend would give for these files
    const index = Object.fromEntries(Object.keys(answer.assets).map((n) => [n, { url: '/scene-assets/' + n, bytes: bytes[n].length, sha256: crypto.createHash('sha256').update(bytes[n]).digest('hex') }]));
    const fetcher = async (url) => { const n = url.split('/').pop(); return { ok: !!bytes[n], status: 200, arrayBuffer: async () => bytes[n].buffer.slice(bytes[n].byteOffset, bytes[n].byteOffset + bytes[n].length) }; };
    let rb = null;
    const frames = [], raf = (fn) => { frames.push(fn); return frames.length; };
    const flush = (t) => { const f = frames.splice(0); for (const fn of f) fn(t); };
    const open = async (canvas, o) => { rb = await rbOpen(canvas, o); rb.caps.renderer = 'ANGLE (NVIDIA, RTX)'; return rb; };
    const mountWith = (quality, idx) => C.coreMount(null, { canvas: { width: 1280, height: 720 }, rbOpen: open, parts: P.oceanParts({ quality, fetcher }),
      world, data: { assets: idx }, raf, caf() {}, dpr: 1, continuous: true, camera: { fov: 58, near: 0.1, far: 2000 } });
    const m = await mountWith('auto', index);
    eq(m.info.failed, null, 'the scene mounts');
    eq([m.ctx.tier, m.info.quality], ['high', 'high'], 'auto: the hint (a discrete card) gives High');
    // D451 (P3): every pass of the final image, made once; the tier's anti-aliasing on (High: TAA), the others off
    eq(rb.stats().passes, ['taa', 'exposure', 'bloom', 'tonemap', 'lut3d', 'smaa', 'fxaa', 'lens'], 'the final image\'s passes in their order');
    eq(rb.stats().passesOn, ['taa', 'exposure', 'bloom', 'tonemap', 'lut3d', 'lens'], 'High: TAA, not SMAA or FXAA');
    // D449: every level of detail of the ten models of P1 and the street lamp (palms 3, cars 2, the lamp 3), each once
    eq(rb.calls.filter((c) => c[0] === 'model').length, Object.values(world.models).reduce((n, m) => n + m.lod.length, 0), 'every level of every model, each once');
    const sets = rb.calls.filter((c) => c[0] === 'instances').length;
    const used = Object.keys(world.models).filter((k) => [...rows, ...cars, ...L.layoutLamps(world, road)].some((x) => x.model === k));
    // D451 (P4): the hotels' windows (three sets) and the traffic (its own set per model and level, the head and tail lamps)
    const CITY = await import(pathToFileURL(path.join(dir, 'parts', 'city.js')).href);
    const driving = [...new Set(CITY.trafficCars(world, road).map((c) => c.model))];
    eq(sets, used.reduce((n, k) => n + world.models[k].lod.length, 0) + 1 + 3 + driving.reduce((n, k) => n + world.models[k].lod.length, 0) + 2,
       'one instanced set per model and level, the lamps\' bulbs, the windows, the traffic and its lamps');
    ok(m.ctx.lodDrawn.vegetation > 20 && m.ctx.lodDrawn.parked > 20, 'palms and cars drawn: ' + JSON.stringify(m.ctx.lodDrawn));
    ok(m.ctx.lodDrawn.vegetation < rows.length, 'the far ones hidden');
    const z0 = m.ctx.view[14], f0 = m.info.frames;
    flush(1000); flush(2000);
    ok(m.info.frames === f0 + 2 && m.ctx.view[14] < z0, 'it draws on (continuous) and the camera drives: ' + z0 + ' -> ' + m.ctx.view[14]);
    // the tier at run time: High -> Low (render scale 0.6, LOD bias 0.5: fewer palms), no new model or set
    m.setQuality('low');
    eq([m.ctx.tier, m.ctx.renderScale, rb.size().scale], ['low', world.profiles.low.renderScale, world.profiles.low.renderScale], 'Low: its render scale');
    flush(48);
    const lowDrawn = m.ctx.lodDrawn.vegetation;
    m.setQuality('ultra'); flush(64);
    ok(m.ctx.lodDrawn.vegetation > lowDrawn, 'Ultra draws more palms than Low: ' + lowDrawn + ' -> ' + m.ctx.lodDrawn.vegetation);
    eq(rb.calls.filter((c) => c[0] === 'instances').length, sets, 'no new set');
    // the run-time step: over the budget for 2 s steps down; well under it never climbs past the first tier
    m.setQuality('high');
    const qp = P.qualityPart('auto');
    const ctx = { world, rb: { caps: { renderer: 'RTX' }, pass() {} }, setQuality(t) { this.asked = t; }, resize() {} };
    qp.init(ctx);
    for (let i = 0; i < 70; i++) qp.update(0.04, ctx); // 40 ms frames at High (budget 16.7)
    eq(ctx.asked, 'medium', 'two seconds over budget: one step down');
    const qp2 = P.qualityPart('auto'), ctx2 = { ...ctx, asked: null };
    qp2.init(ctx2);
    for (let i = 0; i < 1000; i++) qp2.update(0.005, ctx2);
    eq(ctx2.asked, null, 'never above the first tier');
    const fixed = P.qualityPart('medium'), ctx3 = { ...ctx, asked: null };
    fixed.init(ctx3);
    for (let i = 0; i < 100; i++) fixed.update(0.08, ctx3);
    eq([ctx3.tier, ctx3.asked], ['medium', null], 'a chosen tier stays');
    m.stop();
    // a file that changed since it was installed: the scene is refused, with the reason the callers know
    const bad = { ...index, [Object.keys(index)[0]]: { ...index[Object.keys(index)[0]], sha256: '0'.repeat(64) } };
    let reason = null;
    const refused = await C.coreMount(null, { canvas: { width: 64, height: 64 }, rbOpen: open, parts: P.oceanParts({ quality: 'low', fetcher }), world, data: { assets: bad },
      raf, caf() {}, dpr: 1, onFail: (r) => { reason = r; } });
    eq([refused.info.failed, reason], ['not-installed', 'not-installed'], 'a changed file: not installed, nothing drawn');
    // ---- the page's gate (web/scene-gate.js): the new engine only with the scene chosen and the new engine chosen; nothing requested at load
    const vm = require('node:vm');
    const gate = vm.createContext({ fetched: 0, fetch() { gate.fetched++; return Promise.reject(new Error('no')); } });
    vm.runInContext(fs.readFileSync(path.join(WEB, 'scene-gate.js'), 'utf8') + ';this.w = sceneEngineWanted; this.i = sceneEngineInstalled;', gate);
    const doc = (d) => ({ documentElement: { dataset: d } });
    eq([gate.w(doc({ scene: 'on', sceneEngine: 'new' })), gate.w(doc({ scene: 'on' })), gate.w(doc({ sceneEngine: 'new' })), gate.w(undefined)], [true, false, false, false], 'wanted: the scene and the new engine both chosen');
    eq(gate.fetched, 0, 'nothing requested at load');
    eq(await gate.i(), false, 'not installed when its state cannot be read');
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
  console.log('scene P1 JS contract: ' + checks + ' checks passed');
}

main().catch((e) => { console.error(e); process.exit(1); });
