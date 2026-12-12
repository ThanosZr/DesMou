// The camera may turn, the car may coast and the worker may report a constrained pose.
// Only the accepted displacement along the actual path contributes to wheel travel.
export function signedTravel(from, to, heading) {
  const east = to.x-from.x, north = to.north-from.north;
  const forward = east*Math.sin(heading)+north*Math.cos(heading);
  return Math.sign(forward)*Math.hypot(east,north);
}

export function animateAxles(wheels,distance,steering) {
  // The models point along local +Z, with local +X on the driver's left.
  for (const { hub, rotor, radius, front } of wheels) {
    hub.rotation.y = front ? -steering : 0;
    rotor.rotation.x = distance/radius;
  }
}

const clamp = (x,limit) => Math.max(-limit,Math.min(limit,x));

// A sprung body above fixed road contacts. Sample distance, not wall time, for
// small road irregularities. Rapier supplies the actual chassis pose when active.
export function suspension(initialSpeed=0) {
  let lastSpeed, lastDistance;
  const body = { rise:0, tilt:0, lean:0 };
  const velocity = { rise:0, tilt:0, lean:0 };
  function reset() {
    lastSpeed = initialSpeed;
    lastDistance = 0;
    body.rise = body.tilt = body.lean = velocity.rise = velocity.tilt = velocity.lean = 0;
  }
  reset();
  function step(dt,pose) {
    if (dt<=0) return body;
    const { distance,speed,steering=0,physics } = pose;
    const accel = clamp((speed-lastSpeed)/dt,8);
    const moving = distance!==lastDistance;
    const ripple = moving ? .008*Math.sin(distance*1.7)+.004*Math.sin(distance*4.3) : 0;
    if(physics?.wheels){
      // Already sprung by Rapier. Do not apply a second, distance-driven bounce.
      body.rise=physics.heave;body.tilt=physics.pitch;body.lean=physics.roll;
      velocity.rise=velocity.tilt=velocity.lean=0;
      lastSpeed=speed;lastDistance=distance;
      return body;
    }
    const target = {
      rise:clamp((physics?.heave ?? 0)*.55+ripple,.033),
      tilt:clamp(physics?.pitch ?? (accel*.0037+ripple*.4),.032),
      lean:clamp(physics?.roll ?? (-speed*speed*Math.tan(steering)*.006/2.5),.038),
    };
    lastSpeed = speed;
    lastDistance = distance;
    const n = Math.ceil(dt*120), h = dt/n;
    for (let i=0;i<n;i++) for (const key of ['rise','tilt','lean']) {
      velocity[key] += (155*(target[key]-body[key])-18*velocity[key])*h;
      body[key] += h*velocity[key];
    }
    return body;
  }
  return { step,reset };
}
