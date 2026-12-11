// D451 (P3, P4): the Ocean Drive scene's final image and its city in Node, on the recording backend (no browser, no GPU), with the
// world as the backend serves it. The grades (a neutral one is the identity; the day warmer, the night's shadows teal and its
// highlights magenta; the table's bytes the same every time), the post part per tier (every pass made once before compile, the
// tier's anti-aliasing on and the others off, a run-time step switching them without a new pass, the key's exposure and the two
// keys' tables following the hour, each layer switched off and on), the hotels (along the road on the city side, behind the
// pavement, not overlapping, their meshes well formed, the windows lit more by night) and the traffic (in its lanes, each lane's
// way, the camera's lane only ahead of it, moving).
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
const near = (a, b, tol, label) => { assert.ok(Math.abs(a - b) <= tol, label + ': ' + a + ' vs ' + b); checks++; };
const WEB = path.join(__dirname, '..', 'web');
const ROOT = path.join(__dirname, '..');

async function main() {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'desmou-p3-'));
  for (const rel of ['core.js', 'parts/layout.js', 'parts/ocean-parts.js', 'parts/sky-parts.js', 'parts/timecycle.js', 'parts/post-parts.js',
    'parts/grade.js', 'parts/city.js', 'parts/city-parts.js', 'rb/contract.js', 'rb/record.js']) {
    fs.mkdirSync(path.dirname(path.join(dir, rel)), { recursive: true });
    fs.copyFileSync(path.join(WEB, 'scene', rel), path.join(dir, rel));
  }
  fs.writeFileSync(path.join(dir, 'package.json'), '{"type": "module"}\n');
  try {
    const imp = (rel) => import(pathToFileURL(path.join(dir, rel)).href);
    const G = await imp('parts/grade.js'), PP = await imp('parts/post-parts.js'), CITY = await imp('parts/city.js');
    const L = await imp('parts/layout.js'), P = await imp('parts/ocean-parts.js'), C = await imp('core.js');
    const { rbOpen } = await imp('rb/record.js');
    const answer = JSON.parse(execFileSync(process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3'), ['-c', 'import json; from desmou.scene_world import Worlds; from pathlib import Path; '
      + 'print(json.dumps(Worlds(Path("web/scene/worlds")).get("ocean-drive")[0]))'], { cwd: ROOT, encoding: 'utf8' }));
    const world = answer.world;

    // ---- the grades
    const id = G.gradeLut({}, 17);
    let worst = 0;
    for (let b = 0, i = 0; b < 17; b++) for (let g = 0; g < 17; g++) for (let r = 0; r < 17; r++, i += 4) {
      worst = Math.max(worst, Math.abs(id[i] - Math.round((r / 16) * 255)), Math.abs(id[i + 1] - Math.round((g / 16) * 255)), Math.abs(id[i + 2] - Math.round((b / 16) * 255)));
    }
    ok(worst <= 1, 'a neutral grade is the identity (within a step): ' + worst);
    eq(id.length, 17 ** 3 * 4, 'size³ RGBA texels');
    const hashOf = (a) => crypto.createHash('sha256').update(a).digest('hex');
    eq(hashOf(G.gradeLut(world.grades.day_warm, 32)), hashOf(G.gradeLut(world.grades.day_warm, 32)), 'the same grade, the same bytes');
    const grey = [0.5, 0.5, 0.5];
    const day = G.gradeColour(world.grades.day_warm, grey), night = G.gradeColour(world.grades.night_teal_magenta, grey);
    ok(day[0] > day[2] + 0.02, 'the day\'s grey warmer (red over blue): ' + day.map((v) => v.toFixed(3)));
    ok(night[2] > night[0] - 0.02 || night[2] > day[2], 'the night\'s grey cooler than the day\'s: ' + night.map((v) => v.toFixed(3)));
    const nShadow = G.gradeColour(world.grades.night_teal_magenta, [0.08, 0.08, 0.08]), nHigh = G.gradeColour(world.grades.night_teal_magenta, [0.85, 0.85, 0.85]);
    ok(nShadow[1] > nShadow[0] && nShadow[2] > nShadow[0], 'the night\'s shadows teal (green and blue over red): ' + nShadow.map((v) => v.toFixed(3)));
    ok(nHigh[0] > nHigh[1] && nHigh[2] > nHigh[1], 'the night\'s highlights magenta (red and blue over green): ' + nHigh.map((v) => v.toFixed(3)));
    const dusk = G.gradeColour(world.grades.dusk_orange, grey);
    ok(dusk[0] - dusk[2] > day[0] - day[2], 'the dusk warmer still than the day');
    const t32 = G.gradeLut(world.grades.dusk_orange, 32), probe = [0.3, 0.6, 0.2];
    const direct = G.gradeColour(world.grades.dusk_orange, probe), viaTable = G.gradeSample(t32, 32, probe);
    ok(direct.every((v, k) => Math.abs(v - viaTable[k]) < 0.02), 'a 32³ table holds the grade within 2 %: ' + direct.map((v) => v.toFixed(3)) + ' / ' + viaTable.map((v) => v.toFixed(3)));
    ok(world.timecycle.every((k) => world.grades[k.lut]), 'every key of the timecycle names a grade of the world');

    // ---- the anti-aliasing per tier
    eq(PP.postAa('fxaa'), { taa: false, smaa: false, fxaa: true }, 'Low: FXAA');
    eq(PP.postAa('smaa'), { taa: false, smaa: true, fxaa: false }, 'Medium: SMAA');
    eq(PP.postAa('taa'), { taa: true, smaa: false, fxaa: false }, 'High: TAA');
    eq(PP.postAa('taa+smaa'), { taa: true, smaa: true, fxaa: false }, 'Ultra: TAA and SMAA');

    // ---- the whole scene per tier on the recording backend
    const fake = (name) => { const b = new Uint8Array(64); if (name.endsWith('.glb')) b.set([0x67, 0x6c, 0x54, 0x46]); b[10] = name.length; return b; };
    const bytes = {};
    for (const name of Object.keys(answer.assets)) bytes[name] = fake(name);
    const index = Object.fromEntries(Object.keys(answer.assets).map((n) => [n, { url: '/scene-assets/' + n, bytes: bytes[n].length, sha256: crypto.createHash('sha256').update(bytes[n]).digest('hex') }]));
    const fetcher = async (url) => { const n = url.split('/').pop(); return { ok: !!bytes[n], status: 200, arrayBuffer: async () => bytes[n].buffer.slice(bytes[n].byteOffset, bytes[n].byteOffset + bytes[n].length) }; };
    const frames = [], raf = (fn) => { frames.push(fn); return frames.length; };
    const flush = (t) => { const f = frames.splice(0); for (const fn of f) fn(t); };
    const mount = async (quality) => {
      let rb = null;
      const open = async (canvas, o) => { rb = await rbOpen(canvas, o); return rb; };
      const m = await C.coreMount(null, { canvas: { width: 1280, height: 720 }, rbOpen: open, parts: P.oceanParts({ quality, fetcher }),
        world, data: { assets: index }, raf, caf() {}, dpr: 1, continuous: true, camera: { fov: 58, near: 0.1, far: 2000 } });
      return { m, rb };
    };
    const on = { low: ['exposure', 'bloom', 'tonemap', 'lut3d', 'fxaa', 'lens'], medium: ['exposure', 'bloom', 'tonemap', 'lut3d', 'smaa', 'lens'],
                 high: ['taa', 'exposure', 'bloom', 'tonemap', 'lut3d', 'lens'], ultra: ['taa', 'exposure', 'bloom', 'tonemap', 'lut3d', 'smaa', 'lens'] };
    for (const tier of ['low', 'medium', 'high', 'ultra']) {
      const { m, rb } = await mount(tier);
      eq(m.info.failed, null, tier + ': the scene mounts');
      eq(rb.stats().passes, ['taa', 'exposure', 'bloom', 'tonemap', 'lut3d', 'smaa', 'fxaa', 'lens'], tier + ': every pass made once, in order');
      eq(rb.stats().passesOn, on[tier], tier + ': the tier\'s anti-aliasing on, the others off');
      const passes = rb.calls.filter((c) => c[0] === 'pass').map((c) => c[1]);
      const bloom = rb.passOf(passes[2]);
      eq(bloom.levels, world.profiles[tier].bloomLevels, tier + ': the bloom\'s mip levels of the tier');
      eq(rb.calls.filter((c) => c[0] === 'texture').length - Object.keys(world.textures).filter((k) => !world.textures[k].file.endsWith('.hdr')).length
         - new Set(Object.values(world.models).map((x) => x.texture).filter(Boolean)).size, Object.keys(world.grades).length, tier + ': one table per grade');
      m.stop();
    }
    const { m, rb } = await mount('high');
    const passes = Object.fromEntries(rb.calls.filter((c) => c[0] === 'pass').map((c) => [rb.passOf(c[1]).kind, c[1]]));
    // the key's exposure and the two keys' tables follow the hour (the lights are at an exposure of 0, the pass holds the key's)
    const S = await imp('parts/sky-parts.js');
    ok(typeof S.skyHour === 'function', 'the hour is the sky part\'s');
    m.ctx.hourFixed = 13; flush(16);
    near(rb.passOf(passes.exposure).value, -0.6, 1e-9, 'at 13:00 the day\'s exposure (−0.6 stops)');
    eq(m.ctx.grade, { a: 'day_warm', b: 'dusk_orange', mix: 0 }, 'at 13:00 the day\'s grade');
    m.ctx.hourFixed = 16.25; flush(32);
    ok(m.ctx.grade.mix > 0.2 && m.ctx.grade.mix < 0.8, 'between the day and the dusk, both tables: ' + JSON.stringify(m.ctx.grade));
    ok(rb.passOf(passes.exposure).value > -0.6 && rb.passOf(passes.exposure).value < 0.2, 'and an exposure between theirs');
    const cuts = m.ctx.cuts || 0;
    m.ctx.hourFixed = 23; flush(48);
    eq([m.ctx.grade.a, m.ctx.grade.b], ['night_teal_magenta', 'night_teal_magenta'], 'by night, the night\'s grade');
    eq(m.ctx.cuts, cuts + 1, 'a jump of the hour is a cut: the adaptation and the TAA start again');
    const adaptSets = rb.calls.filter((c) => c[0] === 'set' && c[1] === passes.exposure && c[2] === 'adapt').length;
    flush(52); flush(56);
    eq(rb.calls.filter((c) => c[0] === 'set' && c[1] === passes.exposure && c[2] === 'adapt').length, adaptSets, 'no cut while the hour holds');
    ok(rb.passOf(passes.bloom).intensity > world.post.bloom.intensity, 'and a stronger bloom (the key\'s)');
    // the layers: off and on, the tier's choice kept; a step of tier switches the anti-aliasing, no new pass
    const layers = m.ctx.post.layers();
    eq(Object.keys(layers), ['taa', 'exposure', 'bloom', 'tonemap', 'grade', 'lens', 'smaa', 'fxaa'], 'the layers a person can switch');
    eq([layers.taa, layers.smaa, layers.fxaa], [true, false, false], 'High: TAA on');
    for (const layer of ['bloom', 'grade', 'lens', 'taa']) {
      m.ctx.post.set(layer, false);
      ok(!m.ctx.post.layers()[layer], layer + ' off');
      m.ctx.post.set(layer, true);
    }
    eq(rb.passOf(passes.lut3d).on, true, 'the grade on again');
    const before = rb.calls.filter((c) => c[0] === 'pass').length;
    m.setQuality('medium'); flush(64);
    eq([m.ctx.post.layers().taa, m.ctx.post.layers().smaa], [false, true], 'a step to Medium: SMAA instead of TAA');
    m.ctx.post.set('smaa', false); m.setQuality('ultra'); flush(80);
    eq([m.ctx.post.layers().taa, m.ctx.post.layers().smaa], [true, false], 'Ultra with SMAA switched off by the person: TAA only');
    eq(rb.calls.filter((c) => c[0] === 'pass').length, before, 'no new pass after compile');

    // ---- the hotels
    const road = L.layoutRoad(world);
    const blocks = CITY.cityBlocks(world, road), rule = world.layout.find((x) => x.kind === 'block');
    ok(blocks.length > 30, 'hotels along the road: ' + blocks.length);
    const edge = road.x + rule.side * (road.width / 2 + road.pavement);
    ok(blocks.every((b) => (b.front - edge) * rule.side >= 1.5 && b.z0 >= road.z0 && b.z1 <= road.z1), 'each behind the pavement, within the road\'s length');
    ok(blocks.every((b, i) => i === 0 || b.z0 >= blocks[i - 1].z1), 'none overlapping');
    ok(blocks.every((b) => b.floors >= rule.floors[0] && b.floors <= rule.floors[1] && rule.palette.includes(b.colour)), 'floors and colours of the rule');
    ok(new Set(blocks.map((b) => b.crown)).size >= 2 && blocks.some((b) => b.sign) && blocks.some((b) => b.roofNeon), 'crowns of more than one kind, signs, roof neon');
    eq(CITY.cityBlocks(world, road), blocks, 'the same world, the same city');
    const { meshes, windows } = CITY.cityMeshes(blocks, 1), plain = CITY.cityMeshes(blocks, 0);
    for (const [key, mesh] of Object.entries(meshes)) {
      const n = mesh.positions.length / 3;
      ok(mesh.normals.length === n * 3 && mesh.uvs.length === n * 2 && mesh.indices.every((i) => i < n) && mesh.indices.length % 3 === 0, key + ': a well-formed mesh');
    }
    ok(Object.keys(meshes).some((k) => k.startsWith('neon:')) && meshes.trim && Object.keys(meshes).filter((k) => k.startsWith('body:')).length >= 3, 'bodies by colour, trim, neon');
    ok(plain.meshes.trim.indices.length < meshes.trim.indices.length, 'Low leaves out the pilasters and ledges');
    eq(windows.length, blocks.reduce((n, b) => n + b.floors * b.bays, 0), 'a window per bay and floor');
    // a facade's triangles face the road: the +x face of a box of the city side (−x) is wound counter-clockwise from outside
    const box = { P: [], N: [], U: [], I: [] };
    CITY.cityBox(box, 0, 1, 0, 1, 0, 1);
    const [a, b2, c] = [box.I[0], box.I[1], box.I[2]].map((i) => box.P.slice(3 * i, 3 * i + 3));
    const cross = [(b2[1] - a[1]) * (c[2] - a[2]) - (b2[2] - a[2]) * (c[1] - a[1]), (b2[2] - a[2]) * (c[0] - a[0]) - (b2[0] - a[0]) * (c[2] - a[2]), (b2[0] - a[0]) * (c[1] - a[1]) - (b2[1] - a[1]) * (c[0] - a[0])];
    ok(cross[0] > 0 && box.N[0] === 1, 'the winding agrees with the normal (+x)');
    const litDay = CITY.cityLit(windows, 0).filter(Boolean).length, litNight = CITY.cityLit(windows, 1).filter(Boolean).length;
    ok(litNight > 3 * litDay && litDay > 0, 'more windows lit by night: ' + litDay + ' -> ' + litNight);
    ok(m.ctx.city.blocks === blocks.length && m.ctx.city.windows > 0, 'the part drew them: ' + JSON.stringify(m.ctx.city));
    m.ctx.hourFixed = 13; flush(96);
    const dayLit = m.ctx.city.lit;
    m.ctx.hourFixed = 23; flush(112);
    ok(m.ctx.city.lit > dayLit * 3 && m.ctx.city.neon > 5, 'by night the windows and the neon: ' + dayLit + ' -> ' + m.ctx.city.lit);

    // ---- the traffic
    const cars = CITY.trafficCars(world, road);
    const traffic = world.layout.find((x) => x.kind === 'traffic');
    ok(cars.length >= 8, 'cars: ' + cars.length);
    ok(cars.every((x) => traffic.lanes.some((l) => Math.abs(road.x + l - x.x) < 1e-9) && (x.dir > 0) === (x.x < road.x)), 'in their lanes, each lane its way');
    ok(cars.filter((x) => x.ahead).length === 3 && cars.filter((x) => x.ahead).every((x) => x.dir < 0), 'the camera\'s lane: three cars ahead');
    ok(cars.filter((x) => !x.ahead).every((x) => x.speed >= traffic.speed[0] && x.speed <= traffic.speed[1]), 'speeds within the rule');
    for (const t of [0, 7, 33, 90]) {
      const camZ = L.layoutDrive(road, t)[14], at = CITY.trafficAt(cars, road, t, camZ);
      ok(at.every((p, i) => !cars[i].ahead || p.z < camZ - 20), 't=' + t + ': the cars of the camera\'s lane stay ahead of it');
    }
    const p0 = CITY.trafficAt(cars, road, 10, 0), p1 = CITY.trafficAt(cars, road, 11, 0);
    ok(cars.every((x, i) => x.ahead || Math.abs(Math.abs(p1[i].z - p0[i].z) - x.speed) < 1e-6 || !p0[i].visible || !p1[i].visible
                         || Math.abs(p1[i].z - p0[i].z) > road.length / 2), 'each moves its speed in a second');
    ok(p0.every((p, i) => p.yaw === (cars[i].dir > 0 ? 0 : Math.PI)), 'facing its way (the kit\'s cars face +z)');
    ok(m.ctx.traffic.cars === cars.length && m.ctx.traffic.drawn > 0, 'the part drives them: ' + JSON.stringify({ ...m.ctx.traffic, first: undefined }));
    m.ctx.driveFixed = 40; flush(128);
    const z40 = m.ctx.view[14];
    m.ctx.driveFixed = 40; flush(144);
    eq(m.ctx.view[14], z40, 'a fixed moment of the drive holds the camera');
    m.ctx.driveFixed = null; flush(2000);
    ok(m.ctx.view[14] !== z40, 'and lets it go');
    m.stop();
    console.log('scene P3 JS contract: ' + checks + ' checks passed');
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
}
main().catch((e) => { console.error(e); process.exit(1); });
