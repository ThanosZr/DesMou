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
const assert = require('node:assert/strict');

async function checkVehicleMotion(RAPIER) {
  const source = await readFile(join(__dirname,'../web/scene/vehicle-motion.js'));
  const {createVehicleMotion,VEHICLE_STEP} = await import('data:text/javascript;base64,'+source.toString('base64'));
  const idle = {power:0, steer:0, brake:false, automatic:false, headroom:100};

  function run(start,command,seconds,batch=1) {
    const motion = createVehicleMotion(RAPIER,{x:0,north:0,...start},0);
    const input = {...idle,...command};
    let stop = null, pitch = 0, roll = 0, laneError = 0;
    let pose = motion.pose();
    const trace = [];
    try {
      for (let step=0; step<seconds*120; step+=batch) {
        pose = motion.advance(batch*VEHICLE_STEP,input);
        pitch = Math.min(pitch,pose.pitch);
        if (Math.abs(pose.roll)>Math.abs(roll)) roll=pose.roll;
        if (stop === null && Math.abs(pose.speed)<.1) stop = pose.north;
        laneError = Math.max(laneError,Math.abs(pose.x));
        if ((step+batch)%120 === 0) trace.push(pose);
      }
      return {pose,stop,pitch,roll,laneError,trace};
    } finally { motion.close(); }
  }

  const forward = run({}, {power:1},3).pose;
  assert.ok(forward.north>10 && forward.speed>5,'rear-wheel drive moves north');
  const reverse = run({}, {power:-1},3).pose;
  assert.ok(reverse.north<-4 && reverse.speed<-2,'reverse moves south');
  const braking = run({speed:50/3.6},{brake:true},4);
  assert.ok(braking.stop>=9 && braking.stop<=16 && Math.abs(braking.pose.speed)<.1,'brake from 50 km/h on the test surface');
  assert.ok(braking.pitch<-.01,'nose pitches down under braking');
  const right = run({speed:4},{power:1,steer:1},2);
  const left = run({speed:4},{power:1,steer:-1},2);
  assert.ok(right.pose.steering>0 && left.pose.steering<0,'front wheels receive actual Rapier steering');
  assert.ok(braking.pose.braking,'brake command reaches the lamps');
  assert.ok(right.pose.x>1 && right.roll<-.002,'a right turn rolls outward');
  assert.ok(left.pose.x<-1 && left.roll>.002,'a left turn rolls outward');
  const auto = run({x:.2,heading:.01},{automatic:true},8);
  assert.ok(auto.laneError<.3 && auto.pose.north>35,'autopilot keeps the lane');
  const recovery = run({x:1,heading:.05},{automatic:true},8);
  assert.ok(Math.abs(recovery.pose.x)<.05,'autopilot returns to the centre from an offset');
  assert.deepEqual(run({x:.2,heading:.01},{automatic:true},8,4).trace,auto.trace,
    'the same controls give identical one-second samples at 30 and 120 Hz');
  assert.deepEqual(run({x:.2,heading:.01},{automatic:true},8).trace,auto.trace,
    'a new vehicle from the same pose reproduces the drive');

  // Inspect the same street patch at several render cadences. Compare poses at
  // integer seconds, including the four ray contacts and the filtered acceleration.
  const street={street:true,north:7,speed:5};
  const pass=run(street,{power:1},3,1);
  for(const batch of [2,4])assert.deepEqual(run(street,{power:1},3,batch).trace,pass.trace);
  const crossing=createVehicleMotion(RAPIER,{x:0,...street},0);
  let peak=0,front=null,rear=null,load=0;
  try {
    for(let i=0;i<360;i++){
      const state=crossing.advance(VEHICLE_STEP,{...idle,power:1});
      assert.equal(state.wheels.length,4);
      for(const [j,w] of state.wheels.entries()){
        assert.ok(Number.isFinite(w.load)&&Number.isFinite(w.height)&&w.load>=0);
        if(!w.contact)continue;
        peak=Math.max(peak,w.height);load=Math.max(load,w.load);
        if(w.height>.01){if(j<2)front??=i;else rear??=i;}
      }
      if(i===90)assert.deepEqual(crossing.advance(0,idle),state);
    }
    assert.ok(peak>.031&&peak<.036&&front!==null&&rear>front&&load>0,'axles follow the raised joint in sequence');
    assert.ok(crossing.pose().wheels.every(w=>w.contact&&Math.abs(w.height)<.001));
  } finally {crossing.close();}
  const course=await readFile(join(__dirname,'../web/ocean-drive/route.js'));
  const {IBIZA,follow,center,widthFactor}=await import('data:text/javascript;base64,'+course.toString('base64'));
  let islandError=0,finalNorth=0,peakSpeed=0;
  for(const wet of [false,true]){
    const lap=createVehicleMotion(RAPIER,{x:IBIZA.initialX,north:0,heading:IBIZA.heading,island:true},0);
    try{
      let pose=lap.pose();
      for(let i=0;i<80*60;i++){
        const goal=follow(pose.north,pose.speed);
        pose=lap.advance(1/60,{...idle,automatic:true,wet,goal,headroom:IBIZA.end-pose.north});
        islandError=Math.max(islandError,Math.abs(pose.x-center(pose.north))/widthFactor(pose.north));
        peakSpeed=Math.max(peakSpeed,pose.speed);
        if(pose.north>=IBIZA.end-.1 && Math.abs(pose.speed)<.13)break;
      }
      finalNorth=pose.north;
      assert.ok(finalNorth>=IBIZA.end-.1 && finalNorth<IBIZA.end+.3 && islandError<1.6,
        JSON.stringify({finalNorth,islandError,peakSpeed,wet,speed:pose.speed}));
    }finally{lap.close();}
  }
  const parked = createVehicleMotion(RAPIER,{x:0,north:0},0);
  try {
    let pose = parked.pose();
    for (let i=0; i<8*120; i++) {
      pose = parked.advance(VEHICLE_STEP,{...idle,automatic:true,headroom:Math.max(0,12-pose.north)});
      assert.ok(pose.north<=12.02,'autopilot stops within the reported distance to the constraint');
    }
    assert.ok(pose.north>11.8 && Math.abs(pose.speed)<.13,'autopilot settles at the stop');
    parked.constrain({x:.25,north:9,stopX:true,stopNorth:true});
    assert.equal(parked.pose().x,.25);
    assert.equal(parked.pose().north,9);
    assert.equal(parked.pose().speed,0);
  } finally { parked.close(); }
  return {
    island:{islandError,finalNorth,peakSpeed},
    bump_m:peak,front_tick:front,rear_tick:rear,peak_load_N:load,street_cadences:[30,60,120],
    brake_distance_m:+braking.stop.toFixed(2), brake_pitch_deg:+(braking.pitch*180/Math.PI).toFixed(2),
    lane_max_error_m:+auto.laneError.toFixed(3), same_30_and_120_hz:true,
  };
}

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
out.vehicle = await checkVehicleMotion(RAPIER);
out.node = process.version;
await rm(folder, { recursive: true, force: true });
console.log(JSON.stringify(out));
}

module.exports = { checkVehicleMotion };
if (require.main === module) main().catch((e) => { console.error(e && e.stack || e); process.exit(1); });
