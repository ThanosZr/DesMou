// DesMou scene engine · the city of the Ocean Drive scene (P4, D451; plan §2.2 `buildings` and `traffic`, the world's `block` and
// `traffic` rules).
//
// Pure functions, no backend, so Node tests them; the same world and seed give the same city on every computer. Units are metres,
// y up, the road along z; the city on the side the `block` rule names (the beach and the sea are on +x).
// - cityBlocks: the art-deco hotels of a `block` rule: one lot every `every` metres (some lots joined), set back from the pavement,
//   `floors` high (a taller ground floor), a pastel of the palette, a crown (flat, stepped or a tower with a fin), white pilasters
//   and eyebrow ledges over the windows (the Miami Beach look), neon tubes (the roofline, a vertical sign, a band over the shops);
// - cityMeshes: their boxes merged into one mesh per material (the bodies by colour, the white trim, the neon by colour) and the
//   windows as instances of one quad, each with a seeded number that decides when it is lit;
// - trafficCars and trafficAt: the cars of a `traffic` rule driving their lanes (a lane left of the road's middle drives +z, one right
//   of it -z, the camera's way), where each is at a time; the lane of the camera holds cars ahead of it at its speed.

import { layoutRandom } from './layout.js';

export const CITY_FLOOR = Object.freeze({ ground: 4.2, upper: 3.2 });
export const CITY_TRIM = '#f4f0e6';
export const CITY_NEON = Object.freeze(['#ff3fa4', '#36e8ff', '#b45cff', '#ffd23f']);
// the models of the car kit face +z and are about 2.6 m wide; drawn at this scale they are a car's size beside the lanes
export const CAR_SCALE = 0.78;
// a car's lamps in the model's own metres (front at +z): head lamps and tail lamps, x on either side
export const CAR_LAMPS = Object.freeze({ head: [0.82, 0.78, 2.36], tail: [0.86, 0.92, -2.38] });

// a column-major matrix: scale (sx, sy, sz), a rotation about y by `yaw`, at (x, y, z)
export function cityMatrix(x, y, z, yaw, sx, sy, sz) {
  const c = Math.cos(yaw), n = Math.sin(yaw);
  return [c * sx, 0, -n * sx, 0, 0, sy, 0, 0, n * sz, 0, c * sz, 0, x, y, z, 1];
}

// the hotels of every `block` rule
export function cityBlocks(world, road) {
  const out = [];
  for (const rule of world.layout.filter((x) => x.kind === 'block')) {
    const rnd = layoutRandom(rule.seed ?? 1), side = rule.side, neon = rule.neon || CITY_NEON;
    const edge = road.x + side * (road.width / 2 + road.pavement);
    for (let z = road.z0 + 2; z < road.z1 - 4;) {
      const lots = rnd() < 0.2 ? 2 : 1, width = Math.min(road.z1 - 2 - z, rule.every * lots) - (0.6 + rnd() * 1.8);
      if (width < 6) break;
      const floors = rule.floors[0] + Math.floor(rnd() * (rule.floors[1] - rule.floors[0] + 1));
      const setback = 1.6 + rnd() * 1.8, depth = 12 + rnd() * 8;
      const front = edge + side * setback;
      out.push({ side, z0: z, z1: z + width, front, back: front + side * depth, floors,
                 height: CITY_FLOOR.ground + (floors - 1) * CITY_FLOOR.upper,
                 colour: rule.palette[Math.floor(rnd() * rule.palette.length) % rule.palette.length],
                 accent: rule.palette[Math.floor(rnd() * rule.palette.length) % rule.palette.length],
                 crown: ['flat', 'stepped', 'stepped', 'tower'][Math.floor(rnd() * 4)],
                 neon: neon[Math.floor(rnd() * neon.length) % neon.length], sign: rnd() < 0.45, roofNeon: rnd() < 0.75, band: rnd() < 0.55,
                 bays: Math.max(3, Math.round(width / 3.4)), seed: Math.floor(rnd() * 2 ** 31), texture: rule.texture || null });
      z += rule.every * lots;
    }
  }
  return out;
}

// boxes into buckets: { key: {positions, normals, uvs, indices} } (outward faces, counter-clockwise seen from outside; no bottom)
function bucket() { return { P: [], N: [], U: [], I: [] }; }
function face(b, corners, n, uv) {
  const k = b.P.length / 3;
  for (const c of corners) b.P.push(c[0], c[1], c[2]);
  for (let i = 0; i < 4; i++) b.N.push(n[0], n[1], n[2]);
  b.U.push(...uv);
  b.I.push(k, k + 1, k + 2, k, k + 2, k + 3);
}
export function cityBox(b, x0, x1, y0, y1, z0, z1, tile = 1) {
  if (x0 > x1) [x0, x1] = [x1, x0];
  if (z0 > z1) [z0, z1] = [z1, z0];
  const u = (a, c) => [a[0] / tile, a[1] / tile, c[0] / tile, a[1] / tile, c[0] / tile, c[1] / tile, a[0] / tile, c[1] / tile];
  face(b, [[x1, y0, z1], [x1, y0, z0], [x1, y1, z0], [x1, y1, z1]], [1, 0, 0], u([-z1, y0], [-z0, y1]));
  face(b, [[x0, y0, z0], [x0, y0, z1], [x0, y1, z1], [x0, y1, z0]], [-1, 0, 0], u([z0, y0], [z1, y1]));
  face(b, [[x0, y0, z1], [x1, y0, z1], [x1, y1, z1], [x0, y1, z1]], [0, 0, 1], u([x0, y0], [x1, y1]));
  face(b, [[x1, y0, z0], [x0, y0, z0], [x0, y1, z0], [x1, y1, z0]], [0, 0, -1], u([-x1, y0], [-x0, y1]));
  face(b, [[x0, y1, z1], [x1, y1, z1], [x1, y1, z0], [x0, y1, z0]], [0, 1, 0], u([x0, -z1], [x1, -z0]));
}
function finish(b) {
  const n = b.P.length / 3;
  return { positions: new Float32Array(b.P), normals: new Float32Array(b.N), uvs: new Float32Array(b.U),
           indices: n > 65535 ? new Uint32Array(b.I) : new Uint16Array(b.I) };
}

// the merged meshes and the windows of the hotels; `detail` 0 leaves out the pilasters and the ledges (the first tier Low)
export function cityMeshes(blocks, detail = 1, tile = 3) {
  const buckets = {}, windows = [];
  const get = (key) => (buckets[key] = buckets[key] || bucket());
  for (const h of blocks) {
    const s = h.side, out = -s; // the facade faces the road: towards -side
    const rnd = layoutRandom(h.seed);
    const body = get('body:' + h.colour), trim = get('trim'), neon = get('neon:' + h.neon);
    const fx = h.front, bx = h.back, w = h.z1 - h.z0;
    let top = h.height;
    // the body, then the crown
    cityBox(body, fx, bx, 0, h.height, h.z0, h.z1, tile);
    cityBox(trim, fx + out * 0.12, bx - out * 0.12, h.height, h.height + 0.7, h.z0 - 0.1, h.z1 + 0.1, tile); // the parapet
    if (h.crown === 'stepped') {
      const inset = w * (0.14 + rnd() * 0.1), up = CITY_FLOOR.upper * (1 + Math.floor(rnd() * 2));
      cityBox(body, fx + s * 2, bx - s * 1.5, h.height, h.height + up, h.z0 + inset, h.z1 - inset, tile);
      cityBox(trim, fx + s * 2 + out * 0.1, bx - s * 1.5 - out * 0.1, h.height + up, h.height + up + 0.5, h.z0 + inset - 0.1, h.z1 - inset + 0.1, tile);
      top = h.height + up + 0.5;
    } else if (h.crown === 'tower') {
      const mid = (h.z0 + h.z1) / 2, half = Math.min(2.2, w * 0.16), up = 5 + rnd() * 5;
      cityBox(get('body:' + h.accent), fx + s * 1.2, fx + s * 5, h.height, h.height + up, mid - half, mid + half, tile);
      cityBox(trim, fx + s * 0.9, fx + s * 1.3, h.height, h.height + up + 3.5, mid - 0.35, mid + 0.35, tile); // the fin
      top = h.height + up + 3.5;
      if (h.roofNeon) cityBox(neon, fx + s * 0.75, fx + s * 0.9, h.height + 1, h.height + up + 3.2, mid - 0.08, mid + 0.08, 1);
    }
    // windows: a bay of the facade per column, one per floor above the ground floor's shops
    const bay = w / h.bays;
    for (let f = 0; f < h.floors; f++) {
      const y0 = f === 0 ? 0.6 : CITY_FLOOR.ground + (f - 1) * CITY_FLOOR.upper + 0.75, hgt = f === 0 ? 2.9 : 1.75;
      for (let b = 0; b < h.bays; b++) {
        const zc = h.z0 + bay * (b + 0.5), ww = f === 0 ? bay * 0.78 : Math.min(2.1, bay * 0.55);
        windows.push({ x: fx + out * 0.03, y: y0 + hgt / 2, z: zc, w: ww, h: hgt, yaw: s < 0 ? 0 : Math.PI, u: rnd(), warm: rnd() < 0.7, shop: f === 0 });
        if (detail && f > 0) cityBox(trim, fx, fx + out * 0.55, y0 + hgt + 0.12, y0 + hgt + 0.3, zc - ww / 2 - 0.25, zc + ww / 2 + 0.25, tile); // the eyebrow
      }
    }
    // pilasters between the bays, from the shops' top to the parapet
    if (detail) {
      for (let b = 0; b <= h.bays; b++) {
        const zc = h.z0 + bay * b;
        cityBox(trim, fx, fx + out * 0.22, CITY_FLOOR.ground, h.height, zc - 0.22, zc + 0.22, tile);
      }
    }
    // neon: the roofline, a vertical sign, a band over the shops
    if (h.roofNeon) cityBox(neon, fx + out * 0.14, fx + out * 0.26, h.height + 0.72, h.height + 0.84, h.z0 + 0.2, h.z1 - 0.2, 1);
    if (h.band) cityBox(neon, fx + out * 0.1, fx + out * 0.22, CITY_FLOOR.ground - 0.35, CITY_FLOOR.ground - 0.23, h.z0 + 0.4, h.z1 - 0.4, 1);
    if (h.sign) {
      const zc = rnd() < 0.5 ? h.z0 + 0.9 : h.z1 - 0.9, y0 = CITY_FLOOR.ground + 0.5, y1 = Math.max(y0 + 4, h.height - 1.2);
      cityBox(get('body:' + h.accent), fx + out * 0.1, fx + out * 0.7, y0, y1, zc - 0.4, zc + 0.4, tile);
      cityBox(neon, fx + out * 0.7, fx + out * 0.82, y0 + 0.3, y1 - 0.3, zc - 0.08, zc + 0.08, 1);
    }
    h.top = top;
  }
  const meshes = {};
  for (const [key, b] of Object.entries(buckets)) meshes[key] = finish(b);
  return { meshes, windows };
}

// which windows are lit at a level of the timecycle's lamps (0 by day … 1 by night): a share that grows with it, the shops first
export function cityLit(windows, level) {
  const share = 0.06 + 0.5 * level;
  return windows.map((w) => (w.shop ? w.u < 0.25 + 0.65 * level : w.u < share));
}

// the cars of every `traffic` rule: {model, lane, dir, speed, phase, ahead}
export function trafficCars(world, road, drive = { speed: 9 }) {
  const out = [];
  for (const rule of world.layout.filter((x) => x.kind === 'traffic')) {
    const rnd = layoutRandom((rule.seed ?? 1) + 101), [lo, hi] = rule.speed || [10, 15];
    for (const lane of rule.lanes) {
      const dir = lane < 0 ? 1 : -1, x = road.x + lane;
      // the camera's lane: cars ahead of it at its speed (they never come through it); the others along the whole road
      const ahead = dir < 0 && Math.abs(lane - road.width / (2 * road.lanes)) < 0.6;
      const count = ahead ? 3 : Math.max(1, Math.round((road.length / 40) * rule.density));
      for (let i = 0; i < count; i++) {
        out.push({ model: rule.cars[Math.floor(rnd() * rule.cars.length) % rule.cars.length], x, dir, ahead,
                   speed: ahead ? drive.speed : lo + rnd() * (hi - lo),
                   phase: ahead ? 26 + i * 42 + rnd() * 10 : (i + rnd() * 0.6) * (road.length / count) });
      }
    }
  }
  return out;
}

// where each car is at time t (the camera at z = camZ): [{x, z, yaw, visible}]
export function trafficAt(cars, road, t, camZ) {
  return cars.map((c, i) => {
    let z;
    if (c.ahead) z = camZ - c.phase - 3 * Math.sin(t * 0.23 + i * 1.7);
    else { const s = ((c.phase + c.speed * t) % road.length + road.length) % road.length; z = c.dir > 0 ? road.z0 + s : road.z1 - s; }
    return { x: c.x, z, yaw: c.dir > 0 ? 0 : Math.PI, visible: z > road.z0 + 3 && z < road.z1 - 3 };
  });
}
