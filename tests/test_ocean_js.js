'use strict';
// Contract of D428's engine (web/ocean.js): eight procedural models, no AI (five build the world, three decide the light), each a piece of the
// one shader in their order; nothing fetched and no markup written; the ladder of quality: the first step from a probe, never past the
// probe's choice upwards, one step down after a second of slow frames, and no scene at all (the caller's picture) on a card too slow even
// for the last step; no WebGL2 → null. Not a browser test: tools/intro_e2e.py runs it in a real engine.
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../web/ocean.js'), 'utf8');
let checks = 0;
const ok = (v, m) => { assert.ok(v, m); checks++; };
const eq = (a, b, m) => { assert.deepEqual(JSON.parse(JSON.stringify(a)), JSON.parse(JSON.stringify(b)), m); checks++; };
for (const banned of ['innerHTML', 'outerHTML', 'insertAdjacentHTML', 'document.write', 'eval(', 'new Function', 'fetch(', 'XMLHttpRequest', 'WebSocket', 'importScripts', 'http://', 'https://'])
  ok(!source.includes(banned), 'ocean.js must not use ' + banned);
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
eq(run(`oceanStep(1, 1, 30, 500, 0)`), 1, 'not after half a second');
eq(run(`oceanStep(${N - 1}, 0, 40, 5000, 0)`), N - 1, 'never past the last step');
eq(run(`oceanStep(3, 1, 8, 0, 4500)`), 2, 'four seconds of fast frames: one step up');
eq(run(`oceanStep(1, 1, 8, 0, 9000)`), 1, 'never above the probe\'s choice');
// no page, no WebGL2: null
eq(run('oceanMount(null)'), null, 'no host');
vm.runInContext("var document = { createElement: () => ({ getContext: () => null, setAttribute() {} }) }", ctx);
eq(run('oceanMount({})'), null, 'no WebGL2: null, the caller keeps its picture');
console.log(`ocean: ${checks} checks passed`);
