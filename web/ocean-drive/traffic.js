const FOLLOW_GAP = 2.4;
const DRIVER_HALF_LENGTH = 1.15;
const DRIVER_HALF_WIDTH = .72;

// The northbound lane has no oncoming traffic. All distances are in metres.
export function createStreetTraffic(laneX, entrance, exit, entries) {
  const cars = entries.map(entry => ({ ...entry, north:entry.start, speed:entry.cruise, distance:0, braking:false }));

  function lateralGap(car, driver) {
    return car.width/2 + (driver.halfWidth ?? DRIVER_HALF_WIDTH);
  }

  function reset() {
    for (const car of cars) {
      car.north = car.start;
      car.speed = car.cruise;
      car.distance = 0;
      car.braking = false;
    }
  }

  function advance(dt, driver) {
    if (dt <= 0) return;
    const ordered = cars.slice().sort((a,b) => b.north - a.north);
    let leader = null;
    const driverOffset = Math.abs(driver.x-laneX);
    for (const car of ordered) {
      let limit = exit;
      if (leader) {
        limit = Math.min(limit,leader.north-(car.length+leader.length)/2-FOLLOW_GAP);
      }
      if (driver.north >= car.north && driverOffset < lateralGap(car,driver)) {
        limit = Math.min(limit,driver.north-car.length/2-(driver.halfLength ?? DRIVER_HALF_LENGTH)-FOLLOW_GAP);
      }
      const room = Math.max(0,limit-car.north);
      const target = Math.min(car.cruise,room*1.35);
      // Do not asymptotically approach the exit. Leave the road at cruising speed.
      const speed = limit === exit ? car.cruise : target;
      car.speed += (speed-car.speed)*Math.min(1,dt*2.6);
      const step = Math.min(room,car.speed*dt);
      car.north += step;
      car.distance += step; // Never include the off-screen transfer back to the entrance.
      car.braking = speed < car.speed-.08 || room < .3;
      leader = car;
    }
    const first = ordered[0], last = ordered.at(-1);
    if (first?.north >= exit &&
        (first === last || last.north-entrance >= (first.length+last.length)/2+FOLLOW_GAP)) {
      first.north = entrance;
      first.speed = first.cruise;
      first.braking = false;
    }
  }

  function limitDriver(from, to) {
    let north = to.north, x = to.x;
    for (const car of cars) {
      const clearance = car.length/2 + (from.halfLength ?? DRIVER_HALF_LENGTH) + .6;
      const left = laneX - lateralGap(car,from), right = laneX + lateralGap(car,from);
      const back = car.north - clearance, front = car.north + clearance;
      if (from.x > left && from.x < right) {
        if (from.north <= back) north = Math.min(north,back);
        else if (from.north >= front) north = Math.max(north,front);
        // A wider vehicle can be enabled in an existing queue. It must be able to move out.
        else if (from.north < car.north) north = Math.min(north,from.north);
        else north = Math.max(north,from.north);
      }
      if (north > back && north < front) {
        if (from.x <= left) x = Math.min(x,left);
        if (from.x >= right) x = Math.max(x,right);
      }
    }
    return { x, north };
  }

  return { cars, advance, limitDriver, reset };
}
