'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const importDrive = file => {
  const source = fs.readFileSync(path.join(__dirname,'..','web','ocean-drive',file));
  return import('data:text/javascript;base64,' + source.toString('base64'));
};

async function main() {
  const {IBIZA,progress,bounds,center,widthFactor,tangent,follow,sprint}=await importDrive('route.js');
  assert.equal(IBIZA.initialX,center(0));
  assert.equal(progress(0),0);
  assert.ok(Math.abs(progress(IBIZA.end)-638.797)<.002);
  for(let n=0;n<IBIZA.end;n+=.25){
    assert.ok(progress(n+.25)>progress(n));
    assert.ok(follow(n,14).north>n);
    assert.ok(Math.abs((center(n+.01)-center(n-.01))/.02-Math.tan(tangent(n)))<1e-6);
    for(const dir of [-1,1]){
      const x=bounds(n,center(n)+dir*100);
      assert.ok(Math.abs((x-center(n))/widthFactor(n)-dir*2.78)<1e-8);
    }
  }
  const asUrl=s=>'data:text/javascript;base64,'+Buffer.from(s).toString('base64');
  const read=name=>fs.readFileSync(path.join(__dirname,'..','web','ocean-drive',name),'utf8');
  const {passBy}=await import(asUrl(read('pass.js').replace('./route.js',asUrl(read('route.js')))));
  const passage=(n,reduce)=>passBy(center(n),n,tangent(n),14,3,reduce);
  const approach=passage(31),passing=passage(52),depart=passage(78);
  assert.ok(approach.doppler>1&&depart.doppler<1&&passing.gain>approach.gain);
  assert.ok(approach.pan>0&&depart.pan<0);
  assert.equal(passage(52,true).shake,0);
  assert.ok(Math.abs(passing.shake)<.0025&&passage(110).lift===1);
  const clock=sprint();
  clock.advance(5,0,false,false,false);assert.equal(clock.read().time,0);
  clock.advance(.5,1,true,false,true);clock.advance(.5,2,true,false,true);
  clock.advance(1,IBIZA.end,true,false,false);assert.equal(clock.read().best,4);
  clock.advance(8,IBIZA.end,true,false,false);assert.equal(clock.read().time,4);
  clock.reset();clock.advance(.5,1,true,true,false);clock.advance(.5,IBIZA.end,true,false,false);
  assert.equal(clock.read().best,4);assert.equal(clock.read().assisted,true);
  const {mooring,wave}=await importDrive('coast.js');
  const floating=mooring(86,9);
  const evolve=hz=>{
    floating.reset();let p;const results=[];
    for(let i=1;i<=hz*10;i++){
      p=floating.advance(1/hz);
      assert.ok(Math.abs(p.y)<.38 && Math.abs(p.v)<1.9 && Math.abs(p.rx)<.54);
      if(i%hz===0)results.push(p);
    }
    assert.deepEqual(floating.advance(0),p);
    return results;
  };
  const at120=evolve(120);
  assert.deepEqual(evolve(30),at120);assert.deepEqual(evolve(60),at120);
  assert.ok(at120.some(p=>Math.abs(p.y-wave(86,9,p.t))>.02));
  assert.ok(at120.some(p=>Math.abs(p.rz)>.04));
  const { signedTravel,animateAxles,suspension } = await importDrive('motion.js');
  const start = {x:-1,north:6}, end = {x:2,north:10};
  assert.equal(signedTravel(start,end,0),5);
  assert.equal(signedTravel(end,start,0),-5);
  assert.equal(signedTravel(end,end,.35),0);
  const axles = [.325,.37,.33,.40].map((radius,i)=>({
    radius,front:i<2,hub:{rotation:{}},rotor:{rotation:{}},
  }));
  const rig = axles.map((w,i)=>({...w,rotor:{rotation:{}},hub:{rotation:{},position:{x:i%2 ? .8 : -.8,z:i<2?1.3:-1.3}}}));
  animateAxles(rig,4,.28);
  assert.ok(Math.abs(rig[0].hub.rotation.y) > Math.abs(rig[1].hub.rotation.y));
  assert.ok(rig[2].arc < rig[3].arc && Math.abs(rig[2].arc+rig[3].arc-8)<1e-10);
  const arcs = rig.map(w=>w.arc);
  animateAxles(rig,4,-.28);
  assert.deepEqual(rig.map(w=>w.arc),arcs);
  animateAxles(rig,0,.28);
  assert.ok(rig.every(w=>Math.abs(w.arc)<1e-10));
  for (const distance of [0,5,5,2,-1]) {
    animateAxles(axles,distance,.28);
    for (const wheel of axles) {
      assert.equal(wheel.rotor.rotation.x,distance/wheel.radius);
      assert.equal(wheel.hub.rotation.y,wheel.front ? -.28 : 0);
    }
  }
  const spring=suspension(5);
  const braking=spring.step(.06,{distance:0,speed:0});
  assert.ok(braking.tilt<0,'braking loads the front axle');
  for(let i=0;i<120;i++) spring.step(.016,{distance:0,speed:0});
  assert.ok(Math.abs(braking.tilt)<1e-6,'settles at rest');
  spring.reset();
  assert.equal(braking.tilt,0);
  const { createStreetTraffic } = await importDrive('traffic.js');
  const lane = -1.23, entrance = -38, exit = 156;
  const entries = [
    { start:5, length:4.7, width:1.86, cruise:6.1 },
    { start:38, length:4.53, width:1.96, cruise:4.8 },
    { start:119, length:4.57, width:1.94, cruise:5.5 },
  ];
  const traffic = createStreetTraffic(lane,entrance,exit,entries);
  const witness = createStreetTraffic(lane,entrance,exit,entries);
  let wrapped = false;
  for (let frame=0; frame<1080; frame++) {
    const prior=traffic.cars.map(c=>({north:c.north,distance:c.distance}));
    const leadBefore = traffic.cars[2].north;
    traffic.advance(1/30,{ x:3,north:4 });
    witness.advance(1/30,{ x:3,north:4+frame/6 });
    traffic.cars.forEach((car,i)=>{
      const step=(car.north===entrance ? exit : car.north)-prior[i].north;
      assert.ok(Math.abs(car.distance-prior[i].distance-step)<1e-9,'only road travel counts at wrap and in queues');
    });
    wrapped ||= traffic.cars[2].north < leadBefore;
    assert.deepEqual(traffic.cars,witness.cars,'Camera travel cannot pace traffic in a free lane');
    const order = traffic.cars.slice().sort((a,b) => a.north-b.north);
    for (let i=0; i<order.length-1; i++) {
      const [rear,front] = [order[i],order[i+1]];
      const gap = front.north-rear.north-(rear.length+front.length)/2;
      assert.ok(gap >= 2.4-1e-8,'Following vehicles retain bumper clearance');
    }
    assert.ok(order[0].north >= entrance && order.at(-1).north <= exit);
  }
  assert.ok(wrapped,'A car re-enters past the opposite end of the drive');
  traffic.reset();
  assert.ok(traffic.cars.every((car,i) => car.north === entries[i].start));

  const queue = createStreetTraffic(lane,entrance,exit,[entries[0]]);
  const driver = { x:lane, north:23 };
  for (let frame=0; frame<600; frame++) queue.advance(1/30,driver);
  assert.ok(queue.cars[0].north > entries[0].start + 8);
  assert.ok(driver.north-queue.cars[0].north >= entries[0].length/2+1.15+2.4-1e-8);
  assert.ok(queue.cars[0].braking);
  const stoppedDistance=queue.cars[0].distance;
  queue.advance(.05,driver);
  assert.ok(Math.abs(queue.cars[0].distance-stoppedDistance)<1e-7);
  assert.ok(traffic.cars.every(car=>car.distance===0 && !car.braking));
  const { north:queued } = queue.cars[0];
  const clearance = entries[0].length/2+1.15+.6;
  assert.equal(queue.limitDriver({ x:lane,north:queued-5 },{ x:lane,north:queued }).north,queued-clearance);
  assert.equal(queue.limitDriver({ x:lane,north:queued+5 },{ x:lane,north:queued }).north,queued+clearance);
  assert.equal(queue.limitDriver({ x:lane+2,north:queued },{ x:lane+1,north:queued }).x,lane+(entries[0].width/2+.72));

  const chassis = { x:lane,north:queued-6,halfLength:1.92,halfWidth:.83 };
  const bumper = queued-(entries[0].length/2+chassis.halfLength+.6);
  assert.equal(queue.limitDriver(chassis,{ x:lane,north:queued }).north,bumper);
  const near = { ...chassis,north:bumper+.5 };
  assert.equal(queue.limitDriver(near,{ x:lane,north:queued }).north,near.north);
  assert.equal(queue.limitDriver(near,{ x:lane,north:bumper-1 }).north,bumper-1);

  const { facadeRelief } = await importDrive('facades.js');
  class BufferGeometry {
    attributes = {};
    groups = [];
    setAttribute(name,array) { this.attributes[name] = array; }
    computeVertexNormals() {}
    addGroup(start,count,material) { this.groups.push({ start,count,material }); }
  }
  const three = { BufferGeometry, Float32BufferAttribute: Float32Array };
  for (const hotel of ['avalon','beacon','beacon-wing','colony']) {
    const geo = facadeRelief(three,hotel,20,10);
    const { position,uv } = geo.attributes;
    const offsets = position.filter((_,idx) => idx%3===2);
    assert.ok(offsets.some(offset => offset < -.25),hotel + ' recessed windows');
    assert.ok(offsets.some(offset => offset > .10),hotel + ' projecting trim');
    assert.ok(uv.every(value => value >= 0 && value <= 1),hotel + ' retains the original UV bounds');
    assert.equal(geo.groups.length,2);
    assert.equal(geo.groups.reduce((n,group) => n+group.count,0),position.length/3);
  }
  console.log('7th Street facade geometry, independent movement, following and driver clearance passed');
}

main().catch(error => { console.error(error); process.exitCode = 1; });
