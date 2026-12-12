// The physics worker uses metres, seconds and an east-positive X, north-positive Z.
export const VEHICLE_STEP = 1 / 120;
export const VEHICLE_REST_HEIGHT = .60;
export const VEHICLE_BODY = Object.freeze({halfLength:1.92,halfWidth:.83});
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
  world.createCollider(R.ColliderDesc.cuboid(200,.1,200).setTranslation(0,-.1,start.north));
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
    for (const x of [-.78,.78]) {
      const i = car.numWheels();
      car.addWheel({x,y:0,z},{x:0,y:-1,z:0},{x:-1,y:0,z:0},.35,.33);
      car.setWheelSuspensionStiffness(i,30);
      car.setWheelSuspensionCompression(i,4.2);
      car.setWheelSuspensionRelaxation(i,3.8);
      car.setWheelMaxSuspensionTravel(i,.21);
      car.setWheelFrictionSlip(i,1.45);
    }
  }
  let carry = 0;
  let steering = 0, brake = 0;

  function pose() {
    const p = body.translation(), q = body.rotation(), v = body.linvel();
    const forwardX = 2*(q.x*q.z+q.w*q.y), forwardY = 2*(q.y*q.z-q.w*q.x);
    const forwardZ = 1-2*(q.x*q.x+q.y*q.y);
    const angle = Math.atan2(forwardX,forwardZ);
    const upX = 2*(q.x*q.y-q.w*q.z), upY = 1-2*(q.x*q.x+q.z*q.z), upZ = 2*(q.y*q.z+q.w*q.x);
    return {
      x:p.x, north:p.z, heave:p.y-VEHICLE_REST_HEIGHT, heading:angle, steering, braking:brake>3,
      speed:v.x*forwardX+v.z*forwardZ,
      pitch:Math.asin(clamp(forwardY,-1,1)),
      roll:Math.atan2(upX*Math.cos(angle)-upZ*Math.sin(angle),upY),
    };
  }

  function tick(command,stopNorth) {
    const current = pose();
    const room = stopNorth-current.north-BRAKE_RESPONSE*Math.max(0,current.speed);
    const ahead = Math.sqrt(2*STOP_DECELERATION*Math.max(0,room));
    const requested = command.automatic ? 6.5 : command.power > 0 ? 7 : command.power < 0 ? -2.8 : 0;
    const target = Math.min(requested,ahead);
    const direction = Math.sign(target);
    const along = current.speed*direction;
    const braking = command.brake || along < -.22;
    const coast = !direction && !command.automatic && !command.power;
    brake = braking ? WHEEL_BRAKE
      : !direction ? coast ? 3 : WHEEL_BRAKE
      : WHEEL_BRAKE*clamp((along-Math.abs(target)-.08)*.6,0,1);
    const force = brake ? 0 : direction*clamp((Math.abs(target)-along)*2100,0,REAR_WHEEL_FORCE);
    const look = 4.5+.55*Math.abs(current.speed);
    const angle = Math.atan2(laneCenter-current.x,look)-current.heading;
    steering = command.automatic
      ? clamp(Math.atan2(2*WHEELBASE*Math.sin(angle),look),-STEERING_LIMIT,STEERING_LIMIT)
      : command.steer*STEERING_LIMIT;
    for (let i=0; i<4; i++) {
      car.setWheelBrake(i,brake);
      car.setWheelEngineForce(i,i<2 ? 0 : force);
      if (i<2) car.setWheelSteering(i,steering);
    }
    car.updateVehicle(VEHICLE_STEP);
    world.step();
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
      body.setLinvel({x:position.stopX ? 0 : v.x,y:v.y,z:position.stopNorth ? 0 : v.z},true);
    },
    close() { world.free(); },
  };
}
