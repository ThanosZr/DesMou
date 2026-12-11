// D449 (P2): the Ocean Drive scene's day's cycle and its P2 parts in Node, on the recording backend (no browser, no GPU), with
// the world as the backend serves it. The timecycle (the hour of the drive, the keys around an hour and their blend across
// midnight, the sun rising over the sea and setting behind the city, the moon by night), the state an hour gives (which body
// lights the street, the stars, the HDRIs' weights), and the whole mount per tier: each texture at the tier's size, the HDRIs as
// environments, the sky's dome, fog and sky light (prefiltered again only when the hour has moved enough), one cascaded sun with
// the tier's cascades, size and reach, the lamps' lights and shadows, the water's planar reflection; a fixed hour holds.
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
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'desmou-p2-'));
  for (const rel of ['core.js', 'parts/layout.js', 'parts/ocean-parts.js', 'parts/sky-parts.js', 'parts/timecycle.js', 'rb/contract.js', 'rb/record.js', 'parts/post-parts.js', 'parts/grade.js', 'parts/city.js', 'parts/city-parts.js']) {
    fs.mkdirSync(path.dirname(path.join(dir, rel)), { recursive: true });
    fs.copyFileSync(path.join(WEB, 'scene', rel), path.join(dir, rel));
  }
  fs.writeFileSync(path.join(dir, 'package.json'), '{"type": "module"}\n');
  try {
    const T = await import(pathToFileURL(path.join(dir, 'parts', 'timecycle.js')).href);
    const S = await import(pathToFileURL(path.join(dir, 'parts', 'sky-parts.js')).href);
    const P = await import(pathToFileURL(path.join(dir, 'parts', 'ocean-parts.js')).href);
    const C = await import(pathToFileURL(path.join(dir, 'core.js')).href);
    const { rbOpen } = await import(pathToFileURL(path.join(dir, 'rb', 'record.js')).href);
    const answer = JSON.parse(execFileSync(process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3'), ['-c', 'import json; from desmou.scene_world import Worlds; from pathlib import Path; '
      + 'print(json.dumps(Worlds(Path("web/scene/worlds")).get("ocean-drive")[0]))'], { cwd: ROOT, encoding: 'utf8' }));
    const world = answer.world;

    // ---- the timecycle
    eq(T.cycleHour({ minutes: 12, start: 19 }, 0), 19, 'the drive starts at the day\'s start');
    near(T.cycleHour({ minutes: 12, start: 19 }, 90), 22, 1e-9, '90 s of a 12-minute day: three hours on');
    near(T.cycleHour({ minutes: 12, start: 19 }, 720), 19, 1e-9, 'a whole day later, the same hour');
    const keys = world.timecycle;
    eq(keys.map((k) => k.sky), ['night', 'dawn', 'day', 'dusk', 'night'], 'the world\'s keys');
    let k = T.cycleAt(keys, 13);
    eq([k.a.sky, k.b.sky, k.w], ['day', 'dusk', 0], 'at a key: that key alone');
    k = T.cycleAt(keys, 1);
    eq([k.a.hour, k.b.hour], [22, 5], 'after midnight: between the night\'s keys, across midnight');
    near(k.w, (3 / 7) ** 2 * (3 - 2 * (3 / 7)), 1e-9, 'its weight smoothed (3 of 7 hours)');
    k = T.cycleAt(keys, 23.999);
    eq([k.a.hour, k.b.hour], [22, 5], 'before midnight too');
    const sunrise = T.sunAt(T.CYCLE_SUN.rise), noon = T.sunAt((T.CYCLE_SUN.rise + T.CYCLE_SUN.set) / 2), sunset = T.sunAt(T.CYCLE_SUN.set);
    near(sunrise.elevation, 0, 1e-9, 'the sun on the horizon at sunrise'); near(sunrise.azimuth, 90, 1e-9, 'in the east, over the sea');
    near(noon.elevation, 70, 1e-9, '70° at noon'); near(noon.azimuth, 180, 1e-9, 'in the south');
    near(sunset.azimuth, 270, 1e-9, 'it sets in the west, behind the city');
    ok(T.sunAt(0).elevation < -50 && T.sunAt(3).elevation < T.sunAt(5).elevation && T.sunAt(5).elevation < 0, 'below the horizon by night, rising towards dawn');
    ok(T.moonAt(1.5).elevation > 54 && T.moonAt(12).elevation < 0, 'the moon high by night, down by day');
    const east = T.cycleDirection(0, 90);
    near(east[0], 1, 1e-9, 'azimuth 90 is +x (the sea)');
    const st = (h) => T.cycleState(world, h);
    eq([st(13).sunLight > 0.9, st(13).moonLight, st(13).stars], [true, 0, 0], 'noon: the sun alone');
    ok(st(23).moonLight > 0.9 && st(23).sunLight === 0 && st(23).stars === 1, 'night: the moon and the stars');
    ok(st(20.2).stars > 0 && st(20.2).stars < 1, 'the stars come out in the dusk: ' + st(20.2).stars);
    eq([st(6.5).hdri.a, st(6.5).hdri.weightA], ['dawn_sky', 1], 'at dawn its HDRI');
    const half = st(9.75);
    eq([half.hdri.a, half.hdri.b, half.hdri.weightB], ['dawn_sky', null, 0], 'dawn to day: the dawn\'s HDRI only, fading');
    near(half.hdri.weightA, 0.5, 1e-9, 'half way: half of it');
    near(st(13).exposure, Math.pow(2, -0.6), 1e-9, 'the day\'s exposure as a factor');
    eq(T.cycleColour([1, 0.5, 0]), 0xff8000, 'colours as the contract\'s numbers');

    // ---- the whole mount per tier, on the recording backend, with stand-in files
    const fake = (name) => {
      if (name.endsWith('.glb')) { const b = Buffer.alloc(64); b.write('glTF', 0, 'latin1'); b.write(name, 12, 'latin1'); return b; }
      return Buffer.from('bytes of ' + name);
    };
    const bytes = Object.fromEntries(Object.keys(answer.assets).map((n) => [n, fake(n)]));
    const index = Object.fromEntries(Object.keys(answer.assets).map((n) => [n, { url: '/scene-assets/' + n, bytes: bytes[n].length, sha256: crypto.createHash('sha256').update(bytes[n]).digest('hex') }]));
    const asked = [];
    const fetcher = async (url) => { const n = url.split('/').pop(); asked.push(n); return { ok: true, status: 200, arrayBuffer: async () => bytes[n].buffer.slice(bytes[n].byteOffset, bytes[n].byteOffset + bytes[n].length) }; };
    const frames = [], raf = (fn) => { frames.push(fn); return frames.length; };
    const flush = (t) => { for (const fn of frames.splice(0)) fn(t); };
    const want = {
      low: { cascades: 1, size: 1024, far: 60, lights: 2, shadows: 0, planar: 0, sand: 'sand_03_diff_1k.jpg' },
      medium: { cascades: 2, size: 2048, far: 100, lights: 2, shadows: 2, planar: 0, sand: 'sand_03_diff_1k.jpg' },
      high: { cascades: 3, size: 2048, far: 150, lights: 4, shadows: 4, planar: 0.5, sand: 'sand_03_diff_2k.jpg' },
      ultra: { cascades: 4, size: 4096, far: 250, lights: 8, shadows: 8, planar: 1, sand: 'sand_03_diff_4k.jpg' },
    };
    for (const [tier, w] of Object.entries(want)) {
      let rb = null;
      asked.length = 0;
      const m = await C.coreMount(null, { canvas: { width: 640, height: 360 }, rbOpen: async (c, o) => (rb = await rbOpen(c, o)), parts: P.oceanParts({ quality: tier, fetcher }),
        world, data: { assets: index }, raf, caf() {}, dpr: 1, continuous: true, camera: { fov: 58, near: 0.1, far: 2000 } });
      eq(m.info.failed, null, tier + ': the scene mounts');
      const made = (what) => rb.calls.filter((c) => c[0] === what).map((c) => c[1]);
      ok(asked.includes(w.sand) && !Object.values(want).some((o) => o.sand !== w.sand && asked.includes(o.sand)), tier + ': the sand at its size only: ' + w.sand);
      eq(asked.filter((n) => n.endsWith('.hdr')).sort(), ['blouberg_sunrise_1_2k.hdr', 'blue_lagoon_night_2k.hdr', 'victoria_sunset_2k.hdr'], tier + ': the keys\' HDRIs, nothing else');
      eq(made('environment').length, 3, tier + ': three environments');
      // the lights the parts made: one cascaded sun, one sky light, the lamps' spots
      const lights = rb.calls.filter((c) => c[0] === 'light').length;
      eq(lights, 2 + w.lights, tier + ': the sun, the sky light and ' + w.lights + ' lamps');
      eq(m.ctx.shadow, { cascades: w.cascades, size: w.size, far: w.far }, tier + ': the cascades as plan §3');
      eq(m.ctx.lampLights, { count: w.lights, shadows: w.shadows }, tier + ': the lamps\' lights and shadows');
      eq(m.ctx.water.planar, w.planar, tier + ': the water\'s reflection');
      eq(m.ctx.assets.size, world.profiles[tier].textures, tier + ': the textures\' size');
      // a fixed hour: the light follows it, the sky's light is prefiltered again once for a jump, not for each frame
      m.ctx.hourFixed = 13; flush(16); flush(32);
      const r0 = m.ctx.skyRefreshes;
      eq(m.ctx.lightBy, 'sun', tier + ': noon, the sun');
      flush(48); flush(64);
      eq(m.ctx.skyRefreshes, r0, tier + ': the same hour, no new prefiltering');
      m.ctx.hourFixed = 23; flush(80);
      eq([m.ctx.lightBy, m.ctx.skyRefreshes], ['moon', r0 + 1], tier + ': night, the moon; one prefiltering for the jump');
      m.ctx.hourFixed = 23.01; flush(96);
      eq(m.ctx.skyRefreshes, r0 + 1, tier + ': a step smaller than the tier\'s, none');
      ok(rb.calls.some((c) => c[0] === 'set' && c[2] === 'refresh'), tier + ': the refresh reaches the backend');
      m.stop();
    }
    // the run-time step changes the cascades' reach, not the cascades (programs are built once)
    let rb2 = null;
    const m2 = await C.coreMount(null, { canvas: { width: 64, height: 64 }, rbOpen: async (c, o) => (rb2 = await rbOpen(c, o)), parts: P.oceanParts({ quality: 'high', fetcher }),
      world, data: { assets: index }, raf, caf() {}, dpr: 1, continuous: true });
    const sets = rb2.calls.filter((c) => c[0] === 'instances').length, lightsMade = rb2.calls.filter((c) => c[0] === 'light').length;
    m2.setQuality('low');
    eq([m2.ctx.shadow.cascades, m2.ctx.shadow.far], [3, 60], 'High → Low at run time: three cascades still, Low\'s reach');
    eq([rb2.calls.filter((c) => c[0] === 'instances').length, rb2.calls.filter((c) => c[0] === 'light').length], [sets, lightsMade], 'no new set or light');
    m2.stop();
    // the parts' ids and order (the tier before the files, the sky before the light, the ground before the water and the lamps)
    eq(P.oceanParts({}).map((p) => p.id), ['quality', 'assets', 'sky', 'post', 'lighting', 'ground', 'water', 'drive', 'vegetation', 'parked', 'lamps', 'lamp-lights', 'buildings', 'traffic'], 'the parts in their order');
    eq(typeof S.skyHour, 'function', 'the hour of a mount is the sky part\'s');
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
  console.log('scene P2 JS contract: ' + checks + ' checks passed');
}

main().catch((e) => { console.error(e); process.exit(1); });
