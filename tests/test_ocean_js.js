'use strict';
// Contract of D428's engine (web/ocean.js): eight procedural models, no AI (five build the world, three decide the light), each a piece of the
// one shader in their order; nothing fetched and no markup written; the ladder of quality: the first step from a probe, never past the
// probe's choice upwards, one step down after a second of slow frames, and no scene at all (the caller's picture) on a card too slow even
// for the last step; no WebGL2 → null. D429: the HDR passes (accumulation, bloom, motion blur) and their pure parts. Not a browser test: tools/intro_e2e.py runs it in a real engine.
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../web/ocean.js'), 'utf8');
let checks = 0;
const ok = (v, m) => { assert.ok(v, m); checks++; };
const eq = (a, b, m) => { assert.deepEqual(JSON.parse(JSON.stringify(a)), JSON.parse(JSON.stringify(b)), m); checks++; };
for (const banned of ['innerHTML', 'outerHTML', 'insertAdjacentHTML', 'document.write', 'eval(', 'new Function', 'XMLHttpRequest', 'WebSocket', 'importScripts', 'http://', 'https://', 'sendBeacon'])
  ok(!source.includes(banned), 'ocean.js must not use ' + banned);
// D432: the one request it makes is for an installed asset, from DesMou itself
eq(source.match(/fetch\(/g).length, 1, 'one fetch');
ok(source.includes("fetch(OCEAN_ASSET_BASE + name, { credentials: 'omit' })") && source.includes("const OCEAN_ASSET_BASE = '/scene-assets/';"), 'only /scene-assets/ of DesMou itself');
const ctx = vm.createContext({ console, Math, JSON, Object, Array, Number, String, Float32Array });
vm.runInContext(source, ctx);
const run = (c) => vm.runInContext(c, ctx);

const mods = run('OCEAN_MODULES');
eq(mods.map((m) => m.id), ['city', 'cars', 'street', 'palms', 'seasky', 'atmosphere', 'lights', 'image'], 'the eight models, in order');
eq([mods.filter((m) => m.kind === 'world').length, mods.filter((m) => m.kind === 'light').length], [5, 3], 'five build the world, three decide the light');
ok(mods.every((m) => m.name.el && m.name.en && m.name.el !== m.name.en), 'named in Greek and English');
const glsl = run('OCEAN_GLSL'), src = run('oceanSource()');
ok(mods.every((m) => typeof glsl[m.id] === 'string' && glsl[m.id].length > 100 && src.includes(glsl[m.id])), 'each model is a piece of the shader');
ok(src.startsWith('#version 300 es') && src.includes('void main()'), 'one WebGL2 shader');
for (const fn of ['vec2 city(', 'vec2 ego(', 'vec2 traffic(', 'vec2 street(', 'vec2 palms(', 'vec3 sky(', 'vec3 fog(', 'vec3 lampsOn(', 'vec3 windows(', 'vec3 flood(', 'vec2 map(', 'vec2 march('])
  ok(src.includes(fn), 'the shader defines ' + fn);
ok(src.indexOf('vec2 map(') > src.indexOf('vec2 palms('), 'the image model uses what the world models defined');
ok(/Rayleigh|ray\*/.test(glsl.atmosphere) && /mie/.test(glsl.atmosphere), 'the atmosphere scatters (Rayleigh and Mie)');
ok(/ACES|2\.51/.test(glsl.image), 'the image is tone-mapped');

// the ladder
const T = run('OCEAN_TIERS'), N = T.length;
ok(T.every((t, i) => i === 0 || (t.scale <= T[i - 1].scale && t.steps <= T[i - 1].steps)), 'each step is cheaper than the one before');
eq(run('oceanTierFor(0)'), -1, 'no probe: no scene');
eq(run('oceanTierFor(NaN)'), -1, 'nor a broken one');
eq(run('oceanTierFor(OCEAN_GIVE_UP_MS + 1)'), -1, 'a card too slow even for the last step: the caller keeps its picture');
eq(run('oceanTierFor(0.2)'), 0, 'a fast card: the best step');
const tiers = [1, 2, 4, 8, 16, 32, 60].map((ms) => run(`oceanTierFor(${ms})`));
ok(tiers.every((t, i) => i === 0 || t >= tiers[i - 1]), 'slower cards, cheaper steps: ' + tiers);
eq(run(`oceanTierFor(60)`), N - 1, 'slow but usable: the last step');
eq(run(`oceanStep(1, 1, 30, 1200, 0)`), 2, 'a second of slow frames: one step down');
eq([run('oceanProbeHopeless([500, 400, 300, 250])'), run('oceanProbeHopeless([500, 400, 300])'), run('oceanProbeHopeless([500, 400, 300, 60])'), run('oceanProbeHopeless([30, 30, 20, 20, 20])')], [true, false, false, false], 'a hopeless card gives up after four frames, not before, and not for one slow one');
eq(run(`oceanStep(1, 1, 30, 500, 0)`), 1, 'not after half a second');
eq(run(`oceanStep(${N - 1}, 0, 40, 5000, 0)`), N - 1, 'never past the last step');
eq(run(`oceanStep(3, 1, 8, 0, 4500)`), 2, 'four seconds of fast frames: one step up');
eq(run(`oceanStep(1, 1, 8, 0, 9000)`), 1, 'never above the probe\'s choice');
// D429: the progressive light, in HDR where the card renders half floats; the single pass of D428 otherwise
const hdrSrc = run('oceanSource(true)'), ldrSrc = run('oceanSource(false)');
ok(hdrSrc.startsWith('#version 300 es\n#define OCEAN_HDR 1\n') && !ldrSrc.includes('#define OCEAN_HDR'), 'HDR is a define after the version line, absent from the single pass');
ok(src === ldrSrc && /#ifdef OCEAN_HDR[\s\S]*isnan\(col\)[\s\S]*frag=vec4\(min\(col, vec3\(1e3\)\), depth\)[\s\S]*#else[\s\S]*2\.51/.test(glsl.image), 'HDR writes the light and its depth; the single pass keeps its tone mapping');
for (const fn of ['float softShadow(', 'float ambOcc(', 'void oceanCam(', 'float ign(']) ok(hdrSrc.includes(fn), 'the scene defines ' + fn);
ok(/uJitter/.test(glsl.image) && /ign\(3\.\)/.test(glsl.image), 'each frame is shifted inside its pixel and its haze sampled anew');
ok(/gShadow=false;[^}]{0,40}rc=shade/.test(glsl.image), 'a reflection is shaded without a second shadow march');
ok(/-h\.x:h\.x/.test(glsl.image), 'the car\'s inside has a negative depth: it moves with the camera');
const post = run('OCEAN_POST');
eq(Object.keys(post), ['accum', 'down', 'up', 'comp'], 'four passes after the scene');
ok(Object.values(post).every((s) => s.startsWith('#version 300 es') && s.includes('void main()')), 'each a WebGL2 shader');
ok(/oceanReproject/.test(post.accum) && /clamp\(hc, mn, mx\)/.test(post.accum) && /abs\(abs\(h\.a\)-pr\.z\)/.test(post.accum), 'the history is reprojected, its disocclusions dropped and clamped while moving');
ok(/uThresh/.test(post.down) && /\.03125/.test(post.down), 'bloom down: a 13-tap filter with a threshold');
ok(/c\/16\./.test(post.up), 'bloom up: a tent filter');
ok(/oceanReproject/.test(post.comp) && /uBlur/.test(post.comp) && /2\.51/.test(post.comp) && /uBloomK/.test(post.comp), 'the image: motion blur, bloom, ACES');
ok(T.every((t, i) => i === 0 || (t.shadow <= T[i - 1].shadow && t.blur <= T[i - 1].blur)) && T[N - 1].shadow === 0 && T[N - 1].blur === 0, 'shadows and blur only where the card can afford them');
const jit = Array.from({ length: 16 }, (_, i) => run(`oceanJitter(${i})`));
ok(jit.every(([x, y]) => x >= -0.5 && x < 0.5 && y >= -0.5 && y < 0.5), 'the jitter stays inside the pixel');
eq(new Set(jit.slice(0, 8).map((j) => j.join())).size, 8, 'eight positions');
eq(jit[0], jit[8], 'then again');
eq(run('oceanAlpha(0, true)'), 1, 'the first frame after a reset is taken whole');
eq(run('oceanAlpha(3, false)'), 0.25, 'a still picture: the plain average');
eq(run('oceanAlpha(100, false)'), 1 / 101, 'that keeps converging');
eq(run('oceanAlpha(100, true)'), run('OCEAN_ACCUM_MIN'), 'a moving one never trails behind');
// D432: the installed assets' readers, and their use in the shader
const files = run('[...Object.values(OCEAN_ASSET_TEX).map((f) => f[0]), OCEAN_ASSET_ENV]');
eq(files, ['asphalt_02_diff_1k.jpg', 'asphalt_02_nor_gl_1k.jpg', 'asphalt_02_arm_1k.jpg', 'beige_wall_001_diff_2k.jpg', 'beige_wall_001_nor_gl_2k.jpg', 'beige_wall_001_arm_2k.jpg', 'blue_lagoon_night_2k.hdr'], 'the seven files it uses');
eq(run('Object.values(OCEAN_ASSET_TEX).map((f) => f[1])'), [true, false, false, true, false, false], 'colours sRGB, normals and ARM linear');
const scene = fs.readFileSync(path.join(__dirname, '../desmou/scene_assets.py'), 'utf8');
ok(files.every((f) => scene.includes("'" + f + "'")), 'each one pinned by desmou/scene_assets.py');
// The startup picture and hero share Firefly by default and honor explicit alternatives.
{ const presentation = fs.readFileSync(path.join(__dirname, '..', 'web', 'ocean-presentation.js'), 'utf8');
  const f = new Function(presentation + '; return { oceanWanted, oceanPresentation, oceanSceneSelection };')();
  const doc = dataset => ({ documentElement: { dataset } });
  eq(f.oceanPresentation(doc({})), 'poster', 'Firefly photo is the default');
  eq(f.oceanPresentation(doc({ legacyIbiza: 'on' })), 'street', 'Ibiza requires local opt-in');
  eq(f.oceanPresentation(doc({ sceneEngine: 'classic' })), 'classic', 'Classic remains selectable');
  for (const sceneEngine of ['film', 'still']) {
    eq(f.oceanPresentation(doc({ sceneEngine })), 'poster', 'stored film cannot autoplay');
    eq(f.oceanPresentation(doc({ sceneEngine, legacyIbiza: 'on' })), sceneEngine, 'legacy presentation');
    ok(!f.oceanWanted(doc({ sceneEngine })), 'photo modes do not mount a scene');
  }
  ok(!f.oceanWanted(doc({})) && f.oceanWanted(doc({sceneEngine:'miami'})) && f.oceanWanted(doc({ scene: 'on', sceneEngine: 'new' })) && !f.oceanWanted(undefined), '3D choices mount a scene');
  for (const scene_engine of ['classic', 'deprecated-classic', 'new', 'film'])
    eq(f.oceanSceneSelection({ scene: true, scene_engine }), 'ibiza-poster', 'old defaults show Firefly');
  eq(f.oceanSceneSelection({ scene: true, scene_engine: 'classic-scene' }), 'classic-scene', 'an explicit Classic selection stays selected');
  eq(f.oceanSceneSelection({ scene: false, scene_engine: 'photo-film' }), 'ibiza-poster', 'old photo film does not autoplay');
  const brand = fs.readFileSync(path.join(__dirname, '..', 'web', 'brand.js'), 'utf8'), sky = fs.readFileSync(path.join(__dirname, '..', 'web', 'sky.js'), 'utf8');
  for (const [name, js] of [['brand.js', brand], ['sky.js', sky]]) {
    // The alternate engine waits for its install. Classic can start with procedural materials.
    const at = js.indexOf('oceanMount)(box') >= 0 ? js.indexOf('oceanMount)(box') : js.indexOf('oceanMount)(scene');
    const before = js.slice(Math.max(0, at - 900), at);
    ok(at > 0 && before.includes('(engine ? sceneEngineInstalled() : Promise.resolve(true)).then(')
       && before.includes('sceneEngineWanted(document)') && js.slice(at - 40, at + 10).includes('(engine ? sceneEngineMount : oceanMount'), name + ': Classic and the alternate renderer keep their separate mounts');
    if (name === 'brand.js') ok(js.includes('oceanStreetMount('), 'startup keeps its own renderer');
    else ok(js.includes('oceanStreetMount(') && js.includes('oceanFlightMount(') && js.includes('ibiza-home.webp'), 'Home keeps the optional local panorama');
  } }
for (const fn of ['vec3 hand(', 'vec2 finger(', 'float sdTaper(', 'float smin('])
  ok(glsl.cars.includes(fn), 'D434: the hands are built by the cars model: ' + fn);
ok((glsl.cars.match(/finger\(d, /g) || []).length === 5 && /-abs\(wq\.x\)/.test(glsl.cars) && /wq\.xy=mat2/.test(glsl.cars), 'four fingers and a thumb, one hand mirrored, turning with the wheel');
for (const fn of ['vec3 envAt(', 'vec3 detailN(', 'vec3 skyEnv(', 'float texLod(', 'void planar(']) ok(hdrSrc.includes(fn), 'the scene defines ' + fn);
ok(/if\(uTex>0\)/.test(glsl.image) && /uRoadD/.test(glsl.image) && /uWallD/.test(glsl.image), 'the textures only where uTex says they are installed');
eq([0, 1, -2, 0.5, 65504, 1e6, 6e-8].map((f) => run(`oceanHalf(${f})`)), [0, 0x3c00, 0xc000, 0x3800, 0x7bff, 0x7c00, 1], 'half floats');
// a synthetic Radiance picture: 8 x 2, one flat scanline and one run-length encoded
const head = '#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y 2 +X 8\n', flat = [], rle = [2, 2, 0, 8];
for (let x = 0; x < 8; x++) flat.push(128, 64, 32, 129);   // (1, .5, .25) * 2
for (let c = 0; c < 4; c++) rle.push(128 + 8, [128, 128, 128, 128][c]);   // a run of 8: (1, 1, 1) * 2^0
const hdrBytes = [...Buffer.from(head, 'latin1'), ...flat, ...rle];
const img = run(`oceanReadHdr(new Uint8Array(${JSON.stringify(hdrBytes)}).buffer)`);
eq([img.w, img.h, img.rgbe.length], [8, 2, 64], 'its size');
eq(Array.from(img.rgbe.slice(0, 4)), [128, 64, 32, 129], 'the flat scanline');
eq(Array.from(img.rgbe.slice(32, 36)), [128, 128, 128, 128], 'the run-length one');
const half = run(`oceanRgbeHalf(oceanReadHdr(new Uint8Array(${JSON.stringify(hdrBytes)}).buffer))`);
eq(Array.from(half.slice(0, 4)), [0x3c00, 0x3800, 0x3400, 0x3c00], 'RGBE (128, 64, 32, e 129) is (1, .5, .25)');
eq(Array.from(run('oceanRgbeHalf({ w: 1, h: 1, rgbe: new Uint8Array([255, 1, 0, 160]) })').slice(0, 3)), [run('oceanHalf(64)'), run('oceanHalf(64)'), 0], 'a lamp past the clip is clipped, never infinite');
eq(Array.from(half.slice(32, 36)), [0x3800, 0x3800, 0x3800, 0x3c00], 'RGBE (128, 128, 128, e 128) is .5');
eq(run(`oceanReadHdr(new Uint8Array(${JSON.stringify([...Buffer.from('not a picture\n')])}).buffer)`), null, 'anything else: null');
eq(run(`oceanReadHdr(new Uint8Array(${JSON.stringify(hdrBytes.slice(0, hdrBytes.length - 3))}).buffer)`), null, 'a cut picture: null');
// no page, no WebGL2: null
eq(run('oceanMount(null)'), null, 'no host');
vm.runInContext("var document = { createElement: () => ({ getContext: () => null, setAttribute() {} }) }", ctx);
eq(run('oceanMount({})'), null, 'no WebGL2: null, the caller keeps its picture');
console.log(`ocean: ${checks} checks passed`);
