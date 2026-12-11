// DesMou scene engine · where the world's layout rules put things (P1, D446; plan §2.3, the world file of D442).
//
// Pure functions, no backend: the same world and seed give the same places on every computer, and Node tests them. Units are
// metres, y up; the road runs along z, the beach and the sea on the +x side. P1 places the road, its pavements and kerbs, the
// sand, the sea's plane, the palms of each `row` and the cars of `traffic` parked at the kerbs; P2 (D449) the street lamps of a
// `lamps` rule and the water's grid; P4 (D451) the hotels of a `block` rule and the cars driving their lanes are in ./city.js.

// a small, fast, deterministic generator (mulberry32)
export function layoutRandom(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// a column-major matrix: rotation about y by `yaw`, uniform scale `s`, at (x, y, z)
export function layoutMatrix(x, y, z, yaw = 0, s = 1) {
  const c = Math.cos(yaw) * s, n = Math.sin(yaw) * s;
  return [c, 0, -n, 0, 0, s, 0, 0, n, 0, c, 0, x, y, z, 1];
}

export function layoutRoad(world) {
  const r = world.layout.find((x) => x.kind === 'road');
  if (!r) return null;
  const z0 = Math.min(r.from[2], r.to[2]), z1 = Math.max(r.from[2], r.to[2]);
  return { x: (r.from[0] + r.to[0]) / 2, z0, z1, length: z1 - z0, width: r.width, lanes: r.lanes, texture: r.texture || null, wet: r.wet ?? 0,
           pavement: 3.2, kerb: 0.15 };
}

// the palms of every `row` rule: [{model, x, z, yaw, scale}], one every `every` metres with a seeded jitter
export function layoutRows(world, road) {
  const out = [];
  for (const rule of world.layout.filter((x) => x.kind === 'row')) {
    const rnd = layoutRandom(rule.seed ?? 1), models = Array.isArray(rule.model) ? rule.model : [rule.model];
    for (let z = road.z0 + rule.every / 2; z < road.z1; z += rule.every) {
      const j = (rnd() * 2 - 1) * (rule.jitter ?? 0), k = (rnd() * 2 - 1) * (rule.jitter ?? 0) * 0.3;
      out.push({ model: models[Math.floor(rnd() * models.length) % models.length], x: road.x + rule.side * (rule.offset + k), z: z + j,
                 yaw: rnd() * Math.PI * 2, scale: 0.9 + rnd() * 0.25, side: rule.side });
    }
  }
  return out;
}

// the cars of the `traffic` rule, parked at the kerbs for P1: a car every ~7 m where the density says, facing its lane's way
export function layoutParked(world, road) {
  const rule = world.layout.find((x) => x.kind === 'traffic');
  if (!rule) return [];
  const rnd = layoutRandom(rule.seed ?? 1), out = [], kerbLane = road.width / 2 - road.width / (2 * road.lanes); // the outer lanes' middle
  for (const side of [-1, 1]) {
    for (let z = road.z0 + 6; z < road.z1 - 6; z += 7.2) {
      if (rnd() > rule.density) continue;
      // D451: the kit's cars face +z, so a car of the +x side (whose lane drives -z) is turned round; drawn at a car's size (0.78)
      out.push({ model: rule.cars[Math.floor(rnd() * rule.cars.length) % rule.cars.length], x: road.x + side * kerbLane, z: z + rnd() * 1.5,
                 yaw: side > 0 ? Math.PI : 0, scale: 0.78, side });
    }
  }
  return out;
}

// the sand between the pavement and the sea, and the sea's plane, on the +x side
export function layoutShore(world, road) {
  const sea = world.layout.find((x) => x.kind === 'sea');
  const edge = road.x + road.width / 2 + road.pavement;
  const seaFrom = sea ? road.x + sea.from : edge + 30;
  return { sand: { x0: edge, x1: seaFrom + 4, z0: road.z0, z1: road.z1 }, sea: { x0: seaFrom, x1: seaFrom + 1200, z0: road.z0 - 600, z1: road.z1 + 600, waves: sea?.waves ?? 0 } };
}

// a flat rectangle on y = h with UVs in tiles of `tile` metres (so a texture repeats at its real size), facing up
export function layoutQuad(x0, x1, z0, z1, h, tile) {
  const positions = new Float32Array([x0, h, z0, x1, h, z0, x1, h, z1, x0, h, z1]);
  const normals = new Float32Array([0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0]);
  const u0 = x0 / tile, u1 = x1 / tile, v0 = z0 / tile, v1 = z1 / tile;
  const uvs = new Float32Array([u0, v0, u1, v0, u1, v1, u0, v1]);
  return { positions, normals, uvs, indices: new Uint16Array([0, 2, 1, 0, 3, 2]) };
}

// a long box (a kerb) as raw geometry, x0..x1 × 0..h × z0..z1, with UVs in tiles
export function layoutBox(x0, x1, y0, y1, z0, z1, tile) {
  const P = [], N = [], U = [], I = [];
  const face = (a, b, c, d, n, us, vs) => {
    const k = P.length / 3;
    for (const p of [a, b, c, d]) P.push(...p);
    for (let i = 0; i < 4; i++) N.push(...n);
    U.push(0, 0, us, 0, us, vs, 0, vs);
    I.push(k, k + 2, k + 1, k, k + 3, k + 2);
  };
  const lz = (z1 - z0) / tile, lx = (x1 - x0) / tile, ly = (y1 - y0) / tile;
  face([x0, y1, z0], [x1, y1, z0], [x1, y1, z1], [x0, y1, z1], [0, 1, 0], lx, lz);
  face([x1, y0, z0], [x1, y0, z1], [x1, y1, z1], [x1, y1, z0], [1, 0, 0], lz, ly);
  face([x0, y0, z1], [x0, y0, z0], [x0, y1, z0], [x0, y1, z1], [-1, 0, 0], lz, ly);
  return { positions: new Float32Array(P), normals: new Float32Array(N), uvs: new Float32Array(U), indices: new Uint16Array(I) };
}

// D449 (P2): the street lamps of a `lamps` rule: one every `every` metres on its side (0: both sides, the other half a step on)
export function layoutLamps(world, road) {
  const out = [];
  for (const rule of world.layout.filter((x) => x.kind === 'lamps')) {
    const rnd = layoutRandom(rule.seed ?? 1), sides = rule.side === 0 ? [1, -1] : [rule.side];
    for (const side of sides) {
      const start = road.z0 + rule.every / 2 + (side < 0 && rule.side === 0 ? rule.every / 2 : 0);
      for (let z = start; z < road.z1; z += rule.every) {
        out.push({ model: rule.model, x: road.x + side * rule.offset, z: z + (rnd() * 2 - 1) * 0.3, yaw: side > 0 ? Math.PI : 0, scale: 1, side,
                   height: rule.height, color: rule.color });
      }
    }
  }
  return out;
}

// D449 (P2): a flat grid on y = h, finer near x0 (the shore) than far out (its columns at (i/nx)^2), for the water's waves
export function layoutGrid(x0, x1, z0, z1, h, nx, nz) {
  const positions = new Float32Array((nx + 1) * (nz + 1) * 3), normals = new Float32Array(positions.length);
  const uvs = new Float32Array((nx + 1) * (nz + 1) * 2), indices = new Uint32Array(nx * nz * 6);
  for (let j = 0, k = 0; j <= nz; j++) {
    for (let i = 0; i <= nx; i++, k++) {
      const u = i / nx, x = x0 + (x1 - x0) * u * u, z = z0 + ((z1 - z0) * j) / nz;
      positions.set([x, h, z], 3 * k); normals.set([0, 1, 0], 3 * k); uvs.set([u, j / nz], 2 * k);
    }
  }
  for (let j = 0, k = 0; j < nz; j++) {
    for (let i = 0; i < nx; i++) {
      const a = j * (nx + 1) + i, b = a + 1, c = a + nx + 1, d = c + 1;
      indices.set([a, c, b, b, c, d], k); k += 6;
    }
  }
  return { positions, normals, uvs, indices };
}

// the camera's drive for P1: along the right lane at a driver's eye, a slow loop (the autopilot and the physics come with P5)
export function layoutDrive(road, t, speed = 9) {
  const span = road.length - 40, s = ((t * speed) % span + span) % span;
  // the inner lane of the +x side (lanes of width / lanes metres; the parked cars stand in the outer ones)
  const z = road.z1 - 20 - s, x = road.x + road.width / (2 * road.lanes), y = 1.25 + Math.sin(t * 0.7) * 0.02;
  const pitch = -0.04, yaw = Math.sin(t * 0.11) * 0.05;
  const cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
  // the camera looks down its -z: forward = (-sin yaw · cos p, sin p, -cos yaw · cos p)
  const zx = sy * cp, zy = -sp, zz = cy * cp; // the camera's +z (backwards)
  const xx = cy, xy = 0, xz = -sy;            // its right
  const yx = zy * xz - zz * xy, yy = zz * xx - zx * xz, yz = zx * xy - zy * xx;
  return [xx, xy, xz, 0, yx, yy, yz, 0, zx, zy, zz, 0, x, y, z, 1];
}
