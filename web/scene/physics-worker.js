// DesMou scene engine · the physics worker (D441; P0.7 of docs/DESMOU_SCENE_ENGINE_PLAN.md).
//
// Rapier's WebAssembly is compiled here, never in the page: this script's response alone carries a policy with
// 'wasm-unsafe-eval' (the owner's yes, D441), and the page keeps its own policy as it was. The libraries come from
// DesMou itself (/scene-lib/, installed on a press and checked, D440); nothing is fetched from elsewhere.
//
// P0 answers one message, {type: 'check'}: it loads Rapier, drives a car of four ray-cast wheels on a ground plane
// at 120 Hz for 3 s, twice, and posts {type: 'checked', ...} with Rapier's version, the time to instantiate its
// module, the distance driven and whether the two drives were equal bit for bit (the deterministic build).
'use strict';

import { createVehicleMotion } from './vehicle-motion.js';

let physicsRapier = null, physicsInstantiateMs = 0;
let vehicle = null;

async function physicsLoad() {
  if (physicsRapier) return physicsRapier;
  const state = await (await fetch('/scene-lib/')).json();
  if (!state.physics) throw new Error('not-installed');
  const shim = await import('/scene-lib/rapier/rapier_wasm3d.js');
  const bytes = await (await fetch('/scene-lib/rapier/rapier_wasm3d_bg.wasm')).arrayBuffer();
  const t0 = performance.now();
  await shim.rapierInstantiate(bytes);
  physicsInstantiateMs = performance.now() - t0;
  physicsRapier = await import('/scene-lib/rapier/rapier.js');
  return physicsRapier;
}

function physicsDrive(R) {
  const world = new R.World({ x: 0, y: -9.81, z: 0 });
  world.timestep = 1 / 120;
  world.createCollider(R.ColliderDesc.cuboid(200, 0.1, 200).setTranslation(0, -0.1, 0));
  const body = world.createRigidBody(R.RigidBodyDesc.dynamic().setTranslation(0, 0.8, 0));
  world.createCollider(R.ColliderDesc.cuboid(0.9, 0.3, 2.1).setDensity(250), body);
  const car = world.createVehicleController(body);
  for (const [x, z] of [[-0.8, 1.3], [0.8, 1.3], [-0.8, -1.3], [0.8, -1.3]]) {
    car.addWheel({ x, y: 0, z }, { x: 0, y: -1, z: 0 }, { x: -1, y: 0, z: 0 }, 0.35, 0.33);
  }
  for (let i = 0; i < 4; i++) { car.setWheelSuspensionStiffness(i, 30); car.setWheelFrictionSlip(i, 1.4); }
  const trace = new Float64Array(3 * 360);
  for (let step = 0; step < 360; step++) {
    const force = step > 60 ? 1800 : 0;
    car.setWheelEngineForce(2, force); car.setWheelEngineForce(3, force);
    car.updateVehicle(world.timestep);
    world.step();
    const p = body.translation();
    trace.set([p.x, p.y, p.z], 3 * step);
  }
  const p = body.translation(), contact = car.wheelIsInContact(0);
  world.free();
  return { z: p.z, y: p.y, contact, trace };
}

function physicsSame(a, b) {
  const x = new Uint8Array(a.buffer), y = new Uint8Array(b.buffer);
  if (x.length !== y.length) return false;
  for (let i = 0; i < x.length; i++) if (x[i] !== y[i]) return false;
  return true;
}

self.onmessage = async (event) => {
  const message = event.data || {};
  const { type, generation } = message;
  try {
    if (type === 'check') {
      const R = await physicsLoad();
      const a = physicsDrive(R), b = physicsDrive(R);
      self.postMessage({ type:'checked', version:R.version(), instantiateMs:Math.round(physicsInstantiateMs),
        forward:+Math.abs(a.z).toFixed(3), height:+a.y.toFixed(3), contact:a.contact, same:physicsSame(a.trace,b.trace) });
    } else if (type === 'vehicle-open' || type === 'vehicle-reset') {
      // Only open loads WebAssembly. Reset is synchronous and keeps subsequent steps ordered.
      const R = physicsRapier || await physicsLoad();
      vehicle?.close();
      vehicle = createVehicleMotion(R,message.start,message.laneCenter);
      self.postMessage({ type:'vehicle-ready', generation, pose:vehicle.pose() });
    } else if (type === 'vehicle-step' && vehicle) {
      if (message.correction) vehicle.constrain(message.correction);
      const pose = vehicle.advance(message.seconds,message.command);
      self.postMessage({ type:'vehicle-pose', generation, pose });
    }
  } catch (e) {
    const failure = { type:'error' };
    if (generation !== undefined) failure.generation = generation;
    if (e?.message === 'not-installed') failure.error = 'not-installed';
    else {
      failure.error = e?.name || 'Error';
      failure.message = String(e?.message || '').slice(0,200);
    }
    self.postMessage(failure);
  }
};
