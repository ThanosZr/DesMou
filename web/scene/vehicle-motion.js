// The physics worker uses metres, seconds and an east-positive X, north-positive Z.
export const VEHICLE_STEP = 1 / 120;
export const VEHICLE_REST_HEIGHT = .60;
export const VEHICLE_BODY = Object.freeze({halfLength:1.92,halfWidth:.83});
export const ROAD_JOINT=Object.freeze({north:14,halfWidth:1.04,height:.035,lanes:[-2.7,.45]});
export function roadLift(north,x) {
  const d=(north-ROAD_JOINT.north)/ROAD_JOINT.halfWidth;
  return Math.abs(d)<1 && x>=ROAD_JOINT.lanes[0] && x<=ROAD_JOINT.lanes[1]
    ? ROAD_JOINT.height*(.5+.5*Math.cos(Math.PI*d)) : 0;
}
const WHEELBASE = 2.50;
const STEERING_LIMIT = .34;
const WHEEL_BRAKE = 22;
const REAR_WHEEL_FORCE = 2800;
const STOP_DECELERATION = 2.8;
const BRAKE_RESPONSE = .28;
const clamp = (x, lo, hi) => Math.min(hi, Math.max(lo, x));

export function createVehicleMotion(R, start, laneCenter) {
  const world = new R.World({ x:0, y:-9.81, z:0 });
  world.timestep = VEHICLE_STEP;
  world.createCollider(R.ColliderDesc.cuboid(200,.1,start.island ? 700 : 200).setTranslation(0,-.1,start.north));
  if(start.street){
    // Same crown as the visual surface. Four independent rays cross the joint.
    const {north,halfWidth,lanes}=ROAD_JOINT;
    const dx=(lanes[1]-lanes[0])/2,h=halfWidth/24;
    for(let i=-12;i<=12;i++){
      const n=north+i*2*h,top=roadLift(n,0);
      if(top>0)world.createCollider(R.ColliderDesc.cuboid(dx,.04,h)
        .setTranslation(lanes[0]+dx,top-.04,n));
    }
  }
  const heading = start.heading || 0;
  const speed = start.speed || 0;
  const body = world.createRigidBody(R.RigidBodyDesc.dynamic()
    .setTranslation(start.x,VEHICLE_REST_HEIGHT,start.north)
    .setRotation({x:0,y:Math.sin(heading/2),z:0,w:Math.cos(heading/2)})
    .setLinvel(speed*Math.sin(heading),0,speed*Math.cos(heading))
    .setLinearDamping(.13).setAngularDamping(.65).setCanSleep(false));
  world.createCollider(R.ColliderDesc.cuboid(VEHICLE_BODY.halfWidth,.23,VEHICLE_BODY.halfLength).setMass(1320),body);
  const car = world.createVehicleController(body);
  car.setIndexForwardAxis = 2;
  for (const z of [WHEELBASE/2,-WHEELBASE/2]) {
    for (const x of [-.72605,.72605]) {
      const i = car.numWheels();
      car.addWheel({x,y:0,z},{x:0,y:-1,z:0},{x:-1,y:0,z:0},.35,.33);
      car.setWheelSuspensionStiffness(i,30);
      car.setWheelSuspensionCompression(i,4.45);
      car.setWheelSuspensionRelaxation(i,5.25);
      car.setWheelMaxSuspensionTravel(i,.21);
      car.setWheelFrictionSlip(i,1.45);
    }
  }
  let longitudinal=0,lateral=0,carry=0;
  const samples=Array.from({length:4},()=>({contact:false,height:0,load:0,travel:0}));
  function sample() {
    for(let i=0;i<4;i++){
      const w=samples[i];w.contact=!!car.wheelIsInContact(i);
      w.load=w.contact?car.wheelSuspensionForce(i):0;
      w.travel=car.wheelSuspensionLength(i)??.35;
      w.height=w.contact?car.wheelContactPoint(i).y:Math.max(0,body.translation().y-w.travel-.33);
    }
  }
  let steering = 0, brake = 0;

  function pose(full=true) {
    const p = body.translation(), q = body.rotation(), v = body.linvel();
    const forwardX = 2*(q.x*q.z+q.w*q.y), forwardY = 2*(q.y*q.z-q.w*q.x);
    const forwardZ = 1-2*(q.x*q.x+q.y*q.y);
    const angle = Math.atan2(forwardX,forwardZ);
    const upX = 2*(q.x*q.y-q.w*q.z), upY = 1-2*(q.x*q.x+q.z*q.z), upZ = 2*(q.y*q.z+q.w*q.x);
    return {
      ...(full?{wheels:samples.map(w=>({...w})), longitudinal,lateral}:{}),
      x:p.x, north:p.z, heave:p.y-VEHICLE_REST_HEIGHT, heading:angle, steering, braking:brake>3,
      speed:v.x*forwardX+v.z*forwardZ,
      pitch:Math.asin(clamp(forwardY,-1,1)),
      roll:Math.atan2(upX*Math.cos(angle)-upZ*Math.sin(angle),upY),
    };
  }

  function tick(command,stopNorth) {
    const current = pose(false),v0=body.linvel();
    const room = stopNorth-current.north-BRAKE_RESPONSE*Math.max(0,current.speed);
    const ahead = Math.sqrt(2*STOP_DECELERATION*Math.max(0,room));
    const requested = command.automatic ? (start.island ? 14 : 6.5)
      : command.power > 0 ? (start.island ? 22 : 7) : command.power < 0 ? -2.8 : 0;
    const target = Math.min(requested,ahead);
    const direction = Math.sign(target);
    const along = current.speed*direction;
    const braking = command.brake || along < -.22;
    const coast = !direction && !command.automatic && !command.power;
    brake = braking ? WHEEL_BRAKE
      : !direction ? coast ? 3 : WHEEL_BRAKE
      : WHEEL_BRAKE*clamp((along-Math.abs(target)-.08)*.6,0,1);
    const force = brake ? 0 : direction*clamp((Math.abs(target)-along)*2100,0,REAR_WHEEL_FORCE);
    const goal=start.island && command.goal;
    const dx=(goal ? goal.x : laneCenter)-current.x;
    const dz=goal ? goal.north-current.north : 4.5+.55*Math.abs(current.speed);
    const look=goal ? Math.max(1,Math.hypot(dx,dz)) : dz;
    const angle=Math.atan2(dx,dz)-current.heading;
    const demand = command.automatic
      ? clamp(Math.atan2(2*WHEELBASE*Math.sin(angle),look),-STEERING_LIMIT,STEERING_LIMIT)
      : clamp(command.steer,-1,1)*STEERING_LIMIT;
    steering+=clamp(demand-steering,-1.7*VEHICLE_STEP,1.7*VEHICLE_STEP);
    for (let i=0; i<4; i++) {
      // Modest front bias. Grip is reduced on the wet road, also under power.
      car.setWheelFrictionSlip(i,command.wet?1.08:1.45);
      car.setWheelBrake(i,brake*(i<2?1.12:.88));
      car.setWheelEngineForce(i,i<2 ? 0 : force);
      if (i<2) car.setWheelSteering(i,steering);
    }
    car.updateVehicle(VEHICLE_STEP);
    world.step();
    const v1=body.linvel(),s=Math.sin(current.heading),c=Math.cos(current.heading);
    const ax=(v1.x-v0.x)/VEHICLE_STEP,az=(v1.z-v0.z)/VEHICLE_STEP;
    const alpha=1-Math.exp(-VEHICLE_STEP/.078);
    longitudinal+=(clamp(ax*s+az*c,-12,12)-longitudinal)*alpha;
    lateral+=(clamp(ax*c-az*s,-12,12)-lateral)*alpha;
    sample();
  }

  return {
    pose,
    advance(seconds,command) {
      carry += clamp(seconds,0,.1);
      const ticks = Math.floor((carry+1e-10)/VEHICLE_STEP);
      carry = Math.max(0,carry-ticks*VEHICLE_STEP);
      const stopNorth = body.translation().z+command.headroom;
      for (let i=0; i<ticks; i++) tick(command,stopNorth);
      return pose();
    },
    constrain(position) {
      const p = body.translation(), v = body.linvel();
      body.setTranslation({x:position.x,y:p.y,z:position.north},true);
      if(start.island && Number.isFinite(position.alignment)){
        // A soft lane guard aligns both the chassis and velocity with the tangent.
        const h=position.alignment, speed=position.stopNorth?0:pose(false).speed*.88;
        body.setRotation({x:0,y:Math.sin(h/2),z:0,w:Math.cos(h/2)},true);
        body.setAngvel({x:0,y:0,z:0},true);
        body.setLinvel({x:speed*Math.sin(h),y:v.y,z:speed*Math.cos(h)},true);
      }else body.setLinvel({x:position.stopX ? 0 : v.x,y:v.y,z:position.stopNorth ? 0 : v.z},true);
    },
    close() { world.free(); },
  };
}
