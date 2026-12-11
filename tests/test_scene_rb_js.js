// D441: the render-backend contract (web/scene/rb/contract.js) and its recording backend (web/scene/rb/record.js), in Node.
// The conformance run of the contract passes on the recording backend; parameters, kinds, handles and matrices outside
// the contract are refused with their codes; and no file of web/ but rb/three.js imports the library (the parts and the
// globe reach it only through the contract, D439 (a)). D449 (version 2): the sky and water kinds, pbr's wet ground, the
// cascaded sun's reach, the sky light (a sky material or an environment, nothing else), fog; the Radiance reader
// (web/scene/rb/hdr.js) on a picture written here, flat and run-length encoded, and its half floats.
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
  for (const f of ['contract.js', 'record.js', 'hdr.js']) fs.copyFileSync(path.join(web, 'scene', 'rb', f), path.join(dir, f));
  fs.writeFileSync(path.join(dir, 'package.json'), '{"type": "module"}\n');
  try {
    const C = await import(pathToFileURL(path.join(dir, 'contract.js')).href);
    const { rbOpen } = await import(pathToFileURL(path.join(dir, 'record.js')).href);
    eq(C.RB_VERSION, 3, 'contract version');
    eq(Object.keys(C.RB_MATERIALS), ['pbr', 'unlit', 'emissive', 'water', 'foliage', 'line', 'point', 'sprite', 'sky'], 'the material kinds');
    eq(C.RB_LIGHTS, ['sun', 'point', 'spot', 'ambient', 'sky'], 'the light types');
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
    // v2
    eq(C.rbMaterialParams('pbr', { wetness: 0.4, puddles: 0.5, detail: 0.2 }), { wetness: 0.4, puddles: 0.5, detail: 0.2 }, 'wet ground');
    refuse(() => C.rbMaterialParams('pbr', { wetness: 2 }), 'bad-param');
    eq(C.rbMaterialParams('sky', { sunElevation: -10, sunAzimuth: 270, stars: 1, mapFrom: 30 }).sunElevation, -10, 'a sky');
    refuse(() => C.rbMaterialParams('sky', { sunElevation: 95 }), 'bad-param');
    refuse(() => C.rbMaterialParams('water', { planar: 2 }), 'bad-param');
    eq(C.rbLight({ type: 'sun', shadow: true, cascades: 3, shadowFar: 150 }).shadowFar, 150, 'the cascades\' reach');
    eq(C.rbLight({ type: 'sky', source: 4 }).size, 128, 'a sky light\'s default picture');
    refuse(() => C.rbLight({ type: 'sky' }), 'bad-light');
    refuse(() => C.rbLight({ type: 'sky', source: 4, size: 100 }), 'bad-light');
    refuse(() => C.rbLight({ type: 'sun', source: 4 }), 'bad-light');
    refuse(() => C.rbLight({ type: 'sun', shadowFar: 5 }), 'bad-param');
    eq([C.rbLightParam('refresh', true), C.rbLightParam('shadowFar', 80)], [true, 80], 'refresh and reach at run time');
    refuse(() => C.rbLightParam('refresh', 1), 'bad-param');
    eq(C.rbFog({ color: 0x102030, density: 0.01 }), { color: 0x102030, density: 0.01 }, 'fog');
    refuse(() => C.rbFog({ density: 1 }), 'bad-param');
    refuse(() => C.rbFogParam('height', 1), 'unknown-param');
    // v3 (D451): the 3D tables, the passes' switches, a program's own parameters only before compile(), the order
    eq(C.RB_PASS_ORDER, ['taa', 'exposure', 'bloom', 'tonemap', 'lut3d', 'smaa', 'fxaa', 'lens'], 'TAA first, on the HDR image; the lens last');
    eq(C.rbLut({ size: 2, data: new Uint8Array(32) }).size, 2, 'a 2³ table');
    refuse(() => C.rbLut({ size: 1, data: new Uint8Array(4) }), 'bad-lut');
    refuse(() => C.rbLut({ size: 4, data: new Uint8Array(255) }), 'bad-lut');
    refuse(() => C.rbLut({ size: 2, data: new Float32Array(32) }), 'bad-lut');
    for (const kind of Object.keys(C.RB_PASSES)) eq(C.rbPassParams(kind, { on: false }), { on: false }, kind + ' can be switched off');
    eq(C.rbPassParam('bloom', 'intensity', 2, true), 2, 'the bloom moved after compile');
    refuse(() => C.rbPassParam('bloom', 'levels', 4, true), 'unsupported');
    refuse(() => C.rbPassParam('tonemap', 'mode', 'aces', true), 'unsupported');
    eq(C.rbPassParam('tonemap', 'mode', 'aces', false), 'aces', 'a program\'s own before compile');
    refuse(() => C.rbPassParams('exposure', { range: 5 }), 'bad-param');
    refuse(() => C.rbPassParams('lut3d', { lut: 0 }), 'bad-param');

    const rb = await rbOpen({ width: 640, height: 360 });
    const seen = await C.rbConformance(rb);
    eq(seen.version, 3, 'the backend speaks version 3');
    eq(seen.refused, ['bad-param', 'unknown-param', 'unknown-material', 'bad-param'], 'the conformance run\'s refusals');
    ok(seen.compiled && seen.handles, 'compiled, handles distinct');
    eq(seen.stats.draws, 4, 'a ground node, one instanced set, the sky\'s dome and the water are drawn');
    ok(Number.isInteger(seen.skyLight) && Number.isInteger(seen.fog), 'a sky light from the sky material, and fog');
    eq(seen.badSource, 'bad-handle', 'a sky light from a geometry is refused');
    eq(seen.stats.frames, 2 + Object.keys(C.RB_PASSES).length + 1, 'two frames, one with each pass off, one after the moves');
    eq(seen.stats.passes, C.RB_PASS_ORDER, 'the passes in their order');
    eq(seen.switched, C.RB_PASS_ORDER, 'each pass switched off and on after compile');
    eq([seen.badLut, seen.fixedAfter], ['bad-lut', 'unsupported'], 'a short table refused; the bloom\'s levels refused after compile');
    eq(seen.badDrawn, 'bad-count', 'more instances drawn than the set holds: refused');
    eq(seen.stats.passesOn, C.RB_PASS_ORDER, 'all on again');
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
    // v2 on the recording backend: a sky light from a pbr material is refused; reach only on a shadowed sun; one fog, before compile
    const pbr = r2.material('pbr', {});
    refuse(() => r2.light({ type: 'sky', source: pbr }), 'bad-handle');
    const env = r2.environment(new Uint8Array(8));
    ok(Number.isInteger(r2.light({ type: 'sky', source: env })), 'a sky light from an environment');
    const plain = r2.light({ type: 'sun' });
    refuse(() => r2.set(plain, 'shadowFar', 50), 'unknown-param');
    refuse(() => r2.set(plain, 'refresh', true), 'unknown-param');
    r2.fog({});
    refuse(() => r2.fog({}), 'unsupported');
    // v3 on the recording backend: a pass of a kind once; a table's handle must be a texture; the record of a pass
    const lutH = r2.lut({ size: 2, data: new Uint8Array(32) });
    const grade = r2.pass('lut3d', { lut: lutH, strength: 0.5 });
    refuse(() => r2.pass('lut3d', {}), 'unsupported');
    refuse(() => r2.pass('bloom', { levels: 9 }), 'bad-param');
    refuse(() => r2.set(grade, 'lutB', mat), 'bad-handle');
    r2.set(grade, 'on', false);
    eq(r2.passOf(grade), { kind: 'lut3d', lut: lutH, strength: 0.5, on: false }, 'the pass as set');
    r2.dispose();
    refuse(() => r2.geometry({ shape: 'box' }), 'disposed');

    // the Radiance reader: a 9 × 3 picture, flat and run-length encoded rows, read back exactly; its half floats
    const H = await import(pathToFileURL(path.join(dir, 'hdr.js')).href);
    const w = 9, h = 3, px = [];
    for (let i = 0; i < w * h; i++) px.push([(i * 7) % 256, (i * 13) % 256, (i * 29) % 256, 128 + (i % 3)]);
    const head = Buffer.from('#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y ' + h + ' +X ' + w + '\n', 'latin1');
    const flat = Buffer.from(px.flat());
    const rle = [];
    for (let y = 0; y < h; y++) {
      rle.push(2, 2, 0, w);
      for (let c = 0; c < 4; c++) {
        const vals = px.slice(y * w, y * w + w).map((p) => p[c]);
        if (c === 3) { rle.push(128 + w, vals[0]); continue; } // a run (the test's exponents are not all equal: see below)
        rle.push(w, ...vals);
      }
    }
    for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) px[y * w + x][3] = px[y * w][3]; // the run's value for the whole row
    const flatImg = H.hdrRead(Buffer.concat([head, Buffer.from(px.flat())]));
    const rleImg = H.hdrRead(Buffer.concat([head, Buffer.from(rle)]));
    eq([flatImg.w, flatImg.h, rleImg.w, rleImg.h], [w, h, w, h], 'its size');
    eq([...rleImg.rgbe], [...flatImg.rgbe], 'the run-length rows read as the flat ones');
    eq(H.hdrRead(Buffer.from('not a picture')), null, 'anything else: null');
    eq(H.hdrRead(Buffer.concat([head, Buffer.from([2, 2, 0, w, 200, 1])])), null, 'a run past the row: null');
    eq([H.hdrToHalf(1), H.hdrToHalf(0), H.hdrToHalf(-2), H.hdrToHalf(65504), H.hdrToHalf(1e6), H.hdrToHalf(5.960464477539063e-8)],
       [0x3c00, 0, 0xc000, 0x7bff, 0x7c00, 1], 'half floats: one, zero, minus two, the largest, overflow, the smallest');
    const halves = H.hdrHalf({ w: 2, h: 1, rgbe: new Uint8Array([128, 64, 0, 129, 255, 255, 255, 200]) }, { clip: 64 });
    eq([...halves], [0x3c00, 0x3800, 0, 0x3c00, 0x5400, 0x5400, 0x5400, 0x3c00], 'RGBE to halves: 1, 0.5, 0; the bright one clipped at 64');

    // Keep direct imports confined to the shared Three.js backend and the independent Ocean Drive renderer.
    const files = [];
    const walk = (d) => { for (const e of fs.readdirSync(d, { withFileTypes: true })) { const p = path.join(d, e.name); if (e.isDirectory()) walk(p); else if (p.endsWith('.js')) files.push(p); } };
    walk(web);
    const users = files.filter((f) => /scene-lib\/(three|postprocessing)\//.test(fs.readFileSync(f, 'utf8')) || /lib \+ '(three|postprocessing)\//.test(fs.readFileSync(f, 'utf8')));
    eq(users.map((f) => path.relative(web, f).split(path.sep).join('/')).sort(),
       ['ocean-drive/drive.js', 'scene/rb/three.js'], 'only the two rendering modules import the library');
    const three = fs.readFileSync(path.join(web, 'scene', 'rb', 'three.js'), 'utf8');
    ok(!/^import .* from ['"](three|postprocessing)/m.test(three), 'and only dynamically, from DesMou\'s /scene-lib/');
  } finally {
    fs.rmSync(dir, { recursive: true, force: true });
  }
  console.log(`scene rb: ${checks} checks passed`);
}

main().catch((e) => { console.error(e); process.exit(1); });
