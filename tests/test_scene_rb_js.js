// D441: the render-backend contract (web/scene/rb/contract.js) and its recording backend (web/scene/rb/record.js), in Node.
// The conformance run of the contract passes on the recording backend; parameters, kinds, handles and matrices outside
// the contract are refused with their codes; and no file of web/ but rb/three.js imports the library (the parts and the
// globe reach it only through the contract, D439 (a)).
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

let checks = 0;
const ok = (value, label) => { assert.ok(value, label); checks++; };
const eq = (a, b, label) => { assert.deepEqual(a, b, label); checks++; };

async function main() {
  const web = path.join(__dirname, '..', 'web');
  // a copy marked as ES modules, so any Node from 18 on reads them as the browser does
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'desmou-rb-'));
  for (const f of ['contract.js', 'record.js']) fs.copyFileSync(path.join(web, 'scene', 'rb', f), path.join(dir, f));
  fs.writeFileSync(path.join(dir, 'package.json'), '{"type": "module"}\n');
  try {
    const C = await import(pathToFileURL(path.join(dir, 'contract.js')).href);
    const { rbOpen } = await import(pathToFileURL(path.join(dir, 'record.js')).href);
    eq(C.RB_VERSION, 1, 'contract version');
    eq(Object.keys(C.RB_MATERIALS), ['pbr', 'unlit', 'emissive', 'water', 'foliage', 'line', 'point', 'sprite'], 'the material kinds');
    eq(C.RB_PASS_ORDER.slice().sort(), Object.keys(C.RB_PASSES).sort(), 'every pass has its place in the order');
    eq(C.rbMaterialParams('pbr', { color: 0xff0000, roughness: 0.5 }), { color: 0xff0000, roughness: 0.5 }, 'a valid pbr');
    const refuse = (fn, code) => { try { fn(); } catch (e) { eq(e.code, code, 'refused: ' + code); return; } assert.fail('accepted: ' + code); };
    refuse(() => C.rbMaterialParams('pbr', { roughness: 1.5 }), 'bad-param');
    refuse(() => C.rbMaterialParams('pbr', { roughness: NaN }), 'bad-param');
    refuse(() => C.rbMaterialParams('pbr', { shininess: 3 }), 'unknown-param');
    refuse(() => C.rbMaterialParams('glass', {}), 'unknown-material');
    refuse(() => C.rbMaterialParams('pbr', { color: 0x1000000 }), 'bad-param');
    refuse(() => C.rbMaterialParams('pbr', { map: 0 }), 'bad-param');
    refuse(() => C.rbMaterialParams('__proto__', {}), 'unknown-material');
    refuse(() => C.rbPassParams('tonemap', { mode: 'filmic' }), 'bad-param');
    refuse(() => C.rbGeometry({ shape: 'torus' }), 'bad-geometry');
    refuse(() => C.rbGeometry({ positions: new Float32Array(4) }), 'bad-geometry');
    refuse(() => C.rbGeometry({ positions: new Float32Array(9), indices: new Uint16Array([0, 1, 3]) }), 'bad-geometry');
    refuse(() => C.rbMatrix(new Float32Array(15)), 'bad-matrix');
    refuse(() => C.rbMatrix(new Float32Array(16).fill(Infinity)), 'bad-matrix');
    refuse(() => C.rbLight({ type: 'area' }), 'bad-light');
    refuse(() => C.rbLight({ type: 'sun', shadowSize: 3000 }), 'bad-light');
    refuse(() => C.rbCamera({ near: 10, far: 1 }), 'bad-camera');
    refuse(() => C.rbLightParam('direction', [1, 2]), 'bad-param');
    refuse(() => C.rbLightParam('shadowBias', 1), 'unknown-param');

    const rb = await rbOpen({ width: 640, height: 360 });
    const seen = await C.rbConformance(rb);
    eq(seen.version, 1, 'the backend speaks version 1');
    eq(seen.refused, ['bad-param', 'unknown-param', 'unknown-material', 'bad-param'], 'the conformance run\'s refusals');
    ok(seen.compiled && seen.handles, 'compiled, handles distinct');
    eq(seen.stats.draws, 2, 'a ground node and one instanced set are drawn');
    eq(seen.stats.frames, 2, 'two frames');
    eq(seen.stats.passes, C.RB_PASS_ORDER, 'the passes in their order');
    eq(seen.pickMiss, null, 'a pick outside the canvas finds nothing');
    eq([seen.badTransforms, seen.badHandle], ['bad-transforms', 'bad-handle'], 'bad transforms and a foreign handle refused');

    const r2 = await rbOpen({ width: 10, height: 10 });
    const cam = r2.camera({});
    refuse(() => r2.frame({ camera: cam }), 'not-compiled');
    const geo = r2.geometry({ shape: 'box' }), mat = r2.material('unlit', {});
    refuse(() => r2.node(geo, 0, new Float32Array(16)), 'bad-handle');
    const t = r2.texture({ bytes: new Uint8Array([1]) });
    const lit = r2.material('pbr', { map: t });
    refuse(() => r2.material('pbr', { map: lit }), 'bad-handle');
    refuse(() => r2.set(geo, 'color', 1), 'bad-handle');
    refuse(() => r2.set(mat, 'roughness', 0.5), 'unknown-param');
    await assert.rejects(r2.model(new Uint8Array(20)), (e) => e.code === 'bad-model'); checks++;
    const glb = new Uint8Array(20); glb.set([0x67, 0x6c, 0x54, 0x46]);
    ok(Number.isInteger(await r2.model(glb)), 'a GLB header is taken');
    r2.dispose();
    refuse(() => r2.geometry({ shape: 'box' }), 'disposed');

    // only rb/three.js reaches the library; nothing else of web/ imports it or names its folder
    const files = [];
    const walk = (d) => { for (const e of fs.readdirSync(d, { withFileTypes: true })) { const p = path.join(d, e.name); if (e.isDirectory()) walk(p); else if (p.endsWith('.js')) files.push(p); } };
    walk(web);
    const users = files.filter((f) => /scene-lib\/(three|postprocessing)\//.test(fs.readFileSync(f, 'utf8')) || /lib \+ '(three|postprocessing)\//.test(fs.readFileSync(f, 'utf8')));
    eq(users.map((f) => path.relative(web, f).split(path.sep).join('/')), ['scene/rb/three.js'], 'only the three backend imports the library');
    const three = fs.readFileSync(path.join(web, 'scene', 'rb', 'three.js'), 'utf8');
    ok(!/^import .* from ['"](three|postprocessing)/m.test(three), 'and only dynamically, from DesMou\'s /scene-lib/');
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
  console.log(`scene rb: ${checks} checks passed`);
}

main().catch((e) => { console.error(e); process.exit(1); });
