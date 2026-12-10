// Check the installed scene engine libraries (D440) in Node, without a browser or a GPU.
//
//   node tools/scene_engine_check.js <root>/cache/assets/scene-engine-v1
//
// core: three.js, its GLTFLoader and CSM, and postprocessing import through the rewritten specifiers; three's REVISION.
// physics: Rapier's WebAssembly is instantiated through DesMou's shim, a car with four ray-cast wheels
// (DynamicRayCastVehicleController) drives on a ground plane at 120 Hz for 3 s, twice; the two drives must be equal
// bit for bit (the deterministic build), the car must move forward and settle on its suspension.
'use strict';
const { cp, mkdtemp, readFile, rm, writeFile } = require('node:fs/promises');
const { tmpdir } = require('node:os');
const { pathToFileURL } = require('node:url');
const { join } = require('node:path');

async function main() {
const installed = process.argv[2];
if (!installed) { console.error('usage: node tools/scene_engine_check.js <engine folder>'); process.exit(2); }
// a copy marked as ES modules, so any Node from 18 on reads the .js files as the browser does (the installed folder is not touched)
const folder = await mkdtemp(join(tmpdir(), 'desmou-engine-check-'));
await cp(installed, folder, { recursive: true });
await writeFile(join(folder, 'package.json'), '{"type": "module"}\n');
const url = (p) => pathToFileURL(join(folder, p)).href;
const out = {};

const THREE = await import(url('core/three/build/three.module.js'));
out.three = THREE.REVISION;
if (THREE.REVISION !== '187') throw new Error('three.js revision ' + THREE.REVISION);
const { GLTFLoader } = await import(url('core/three/examples/jsm/loaders/GLTFLoader.js'));
const { CSM } = await import(url('core/three/examples/jsm/csm/CSM.js'));
const PP = await import(url('core/postprocessing/build/index.js'));
out.addons = [typeof GLTFLoader, typeof CSM, typeof PP.EffectComposer, typeof PP.SMAAEffect, typeof PP.LUT3DEffect, typeof PP.BloomEffect];
if (out.addons.some((t) => t !== 'function')) throw new Error('an export is missing: ' + out.addons);

const shim = await import(url('physics/rapier/rapier_wasm3d.js'));
const t0 = performance.now();
await shim.rapierInstantiate(await readFile(join(folder, 'physics/rapier/rapier_wasm3d_bg.wasm')));
out.wasm_ms = Math.round(performance.now() - t0);
const RAPIER = await import(url('physics/rapier/rapier.js'));
out.rapier = RAPIER.version();

function drive() {
  const world = new RAPIER.World({ x: 0, y: -9.81, z: 0 });
  world.timestep = 1 / 120;
  world.createCollider(RAPIER.ColliderDesc.cuboid(200, 0.1, 200).setTranslation(0, -0.1, 0));
  const body = world.createRigidBody(RAPIER.RigidBodyDesc.dynamic().setTranslation(0, 0.8, 0));
  world.createCollider(RAPIER.ColliderDesc.cuboid(0.9, 0.3, 2.1).setDensity(250), body);
  const car = world.createVehicleController(body);
  for (const [x, z] of [[-0.8, 1.3], [0.8, 1.3], [-0.8, -1.3], [0.8, -1.3]]) {
    car.addWheel({ x, y: 0, z }, { x: 0, y: -1, z: 0 }, { x: -1, y: 0, z: 0 }, 0.35, 0.33);
  }
  for (let i = 0; i < 4; i++) { car.setWheelSuspensionStiffness(i, 30); car.setWheelFrictionSlip(i, 1.4); }
  const trace = new Float64Array(3 * 360);
  for (let step = 0; step < 360; step++) {
    const force = step > 60 ? 1800 : 0; // settle for 0.5 s, then drive
    car.setWheelEngineForce(2, force); car.setWheelEngineForce(3, force);
    car.updateVehicle(world.timestep);
    world.step();
    const p = body.translation();
    trace.set([p.x, p.y, p.z], 3 * step);
  }
  const result = { z: body.translation().z, y: body.translation().y, contact: car.wheelIsInContact(0), trace };
  world.free();
  return result;
}
const a = drive(), b = drive();
out.forward_m = +Math.abs(a.z).toFixed(3);
out.height_m = +a.y.toFixed(3);
out.contact = a.contact;
out.same_bits = Buffer.compare(Buffer.from(a.trace.buffer), Buffer.from(b.trace.buffer)) === 0;
if (!out.same_bits) throw new Error('two drives from the same start differ');
if (!(out.forward_m > 1)) throw new Error('the car did not move');
if (!out.contact) throw new Error('a wheel is not on the ground');
out.node = process.version;
await rm(folder, { recursive: true, force: true });
console.log(JSON.stringify(out));
}

main().catch((e) => { console.error(e && e.stack || e); process.exit(1); });
