// DesMou scene engine · the Ocean Drive scene's parts for P4 (D451; plan §2.2 `buildings` and `traffic`, §5 P4).
//
// buildings (the art-deco hotels of ./city.js: one draw per material: the pastel bodies with the stucco of ocean-assets-v2 tinted,
// the white trim, the neon tubes by colour; the windows as instances of one quad in three sets, warm and cool lit ones and dark
// glass, re-sorted only when the timecycle's lamps move a step; the neon and the lit windows brighter by night) and traffic (the
// cars of the `traffic` rule driving their lanes, each model instanced per level of detail, their head and tail lamps as small
// emissive instances, lit by night). Only the render-backend contract is called.
import { CAR_LAMPS, CAR_SCALE, cityBlocks, cityLit, cityMatrix, cityMeshes, trafficAt, trafficCars } from './city.js';
import { layoutMatrix } from './layout.js';

const I = () => new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
const noop = () => {};
const part = (id, extra) => ({ id, update: noop, setQuality: noop, resize: noop, dispose: noop, ...extra });
const hex = (c) => parseInt(c.slice(1), 16);
const QUAD = { positions: new Float32Array([0, -0.5, 0.5, 0, -0.5, -0.5, 0, 0.5, -0.5, 0, 0.5, 0.5]), normals: new Float32Array([1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0]),
               uvs: new Float32Array([0, 0, 1, 0, 1, 1, 0, 1]), indices: new Uint16Array([0, 1, 2, 0, 2, 3]) };
const ZERO = new Float32Array(16);
// the light's level of the city (0 by day, 1 by night), as the lamps' (sky-parts.js)
export const cityLevel = (cycle) => (cycle ? Math.max(0, Math.min(1, cycle.key.lamps * (1 - cycle.day * 0.9))) : 0);

export function buildingsPart() {
  return part('buildings', {
    init(ctx) {
      const rb = ctx.rb, t = ctx.assets ? ctx.assets.textures : {};
      this.blocks = cityBlocks(ctx.world, ctx.road);
      if (!this.blocks.length) { this.windows = []; return; }
      const { meshes, windows } = cityMeshes(this.blocks, ctx.tier === 'low' ? 0 : 1);
      const stucco = this.blocks[0].texture && t[this.blocks[0].texture] ? this.blocks[0].texture : null;
      const tex = stucco ? { map: t[stucco], ...(t[stucco + '_nor'] ? { normalMap: t[stucco + '_nor'] } : {}) } : {};
      this.neon = [];
      let triangles = 0;
      for (const [key, mesh] of Object.entries(meshes)) {
        const [kind, colour] = key.split(':');
        let mat;
        if (kind === 'body') mat = rb.material('pbr', { color: hex(colour), roughness: 0.92, ...tex });
        else if (kind === 'trim') mat = rb.material('pbr', { color: hex('#f4f0e6'), roughness: 0.8, ...tex });
        else { mat = rb.material('emissive', { color: hex(colour), intensity: 0.4 }); this.neon.push(mat); }
        rb.node(rb.geometry(mesh), mat, I());
        triangles += mesh.indices.length / 3;
      }
      // the windows: three instanced sets over all of them, each window in one (the others hold it at scale 0)
      const quad = rb.geometry(QUAD);
      this.windows = windows;
      this.sets = {
        warm: rb.instances(quad, this.warmMat = rb.material('emissive', { color: hex('#ffd59c'), intensity: 0 }), windows.length),
        cool: rb.instances(quad, this.coolMat = rb.material('emissive', { color: hex('#bfe3ff'), intensity: 0 }), windows.length),
        dark: rb.instances(quad, rb.material('pbr', { color: hex('#1d2a36'), roughness: 0.12, metalness: 0.4 }), windows.length),
      };
      this.ms = windows.map((w) => cityMatrix(w.x, w.y, w.z, w.yaw, 1, w.h, w.w));
      this.level = -1;
      ctx.city = { blocks: this.blocks.length, windows: windows.length, triangles: Math.round(triangles), lit: 0, neon: 0 };
      this.update(0, ctx);
    },
    update(dt, ctx) {
      if (!this.windows.length) return;
      const level = Math.round(cityLevel(ctx.cycle) * 20) / 20;
      if (level === this.level) return;
      this.level = level;
      const rb = ctx.rb, n = this.windows.length, lit = cityLit(this.windows, level);
      const arrays = { warm: new Float32Array(16 * n), cool: new Float32Array(16 * n), dark: new Float32Array(16 * n) }, count = { warm: 0, cool: 0, dark: 0 };
      let on = 0;
      this.windows.forEach((w, i) => {
        const set = lit[i] ? (w.warm ? 'warm' : 'cool') : 'dark';
        if (lit[i]) on++;
        arrays[set].set(this.ms[i], 16 * count[set]++);
      });
      for (const k of Object.keys(arrays)) { rb.drawn(this.sets[k], count[k]); if (count[k]) rb.transforms(this.sets[k], arrays[k].subarray(0, 16 * count[k]), 0, count[k]); }
      rb.set(this.warmMat, 'intensity', 0.4 + 2.6 * level);
      rb.set(this.coolMat, 'intensity', 0.3 + 2.0 * level);
      for (const m of this.neon) rb.set(m, 'intensity', 0.5 + 9 * level);
      ctx.city.lit = on; ctx.city.neon = 0.5 + 9 * level;
    },
  });
}

export function trafficPart() {
  return part('traffic', {
    init(ctx) {
      const rb = ctx.rb;
      this.cars = trafficCars(ctx.world, ctx.road);
      this.sets = {};
      if (!this.cars.length) return;
      for (const name of [...new Set(this.cars.map((c) => c.model))]) {
        const m = ctx.world.models[name], levels = (ctx.assets && ctx.assets.models[name]) || [];
        if (!levels.length) continue;
        const own = this.cars.map((c, i) => (c.model === name ? i : -1)).filter((i) => i >= 0);
        const map = m.texture ? ctx.assets.maps[m.texture] : 0, mat = map ? rb.material('pbr', { map, roughness: 0.45, metalness: 0.15 }) : 0;
        this.sets[name] = { own, distances: m.distances || [], levels: levels.map((lv) => rb.instances(lv, mat, own.length)) };
      }
      const n = this.cars.length, box = rb.geometry({ shape: 'box', size: 1 });
      this.headMat = rb.material('emissive', { color: hex('#fff1d6'), intensity: 0 });
      this.tailMat = rb.material('emissive', { color: hex('#ff2a1a'), intensity: 0 });
      this.head = rb.instances(box, this.headMat, 2 * n);
      this.tail = rb.instances(box, this.tailMat, 2 * n);
      this.level = -1;
      ctx.traffic = { cars: n, moving: 0, drawn: 0 };
    },
    update(dt, ctx) {
      if (!this.cars.length) return;
      const rb = ctx.rb, v = ctx.view, eye = [v[12], v[13], v[14]], bias = ctx.profile ? ctx.profile.lodBias : 1;
      const at = trafficAt(this.cars, ctx.road, ctx.driveTime ?? ctx.time, eye[2]);
      let drawn = 0;
      for (const set of Object.values(this.sets)) {
        const ms = set.levels.map(() => new Float32Array(16 * set.own.length)), n = set.levels.map(() => 0);
        set.own.forEach((ci) => {
          const p = at[ci];
          if (!p.visible) return;
          const d = Math.hypot(p.x - eye[0], p.z - eye[2]);
          if (d > 400 * bias) return;
          let level = set.distances.findIndex((lim) => d < lim * bias);
          if (level < 0) level = set.distances.length;
          if (level >= set.levels.length) level = set.levels.length - 1;
          ms[level].set(layoutMatrix(p.x, 0, p.z, p.yaw, CAR_SCALE), 16 * n[level]++);
          drawn++;
        });
        set.levels.forEach((h, k) => { rb.drawn(h, n[k]); if (n[k]) rb.transforms(h, ms[k].subarray(0, 16 * n[k]), 0, n[k]); });
      }
      // the lamps: two at the front, two at the back of each car, small boxes
      const n = this.cars.length, head = new Float32Array(32 * n), tail = new Float32Array(32 * n);
      at.forEach((p, i) => {
        if (!p.visible) { head.set(ZERO, 32 * i); head.set(ZERO, 32 * i + 16); tail.set(ZERO, 32 * i); tail.set(ZERO, 32 * i + 16); return; }
        const c = Math.cos(p.yaw), s = Math.sin(p.yaw), place = (out, j, [lx, ly, lz], side, size) => {
          const x = side * lx * CAR_SCALE, z = lz * CAR_SCALE;
          out.set(cityMatrix(p.x + c * x + s * z, ly * CAR_SCALE, p.z - s * x + c * z, p.yaw, size[0], size[1], 0.06), 16 * j);
        };
        place(head, 2 * i, CAR_LAMPS.head, -1, [0.34, 0.16]); place(head, 2 * i + 1, CAR_LAMPS.head, 1, [0.34, 0.16]);
        place(tail, 2 * i, CAR_LAMPS.tail, -1, [0.3, 0.14]); place(tail, 2 * i + 1, CAR_LAMPS.tail, 1, [0.3, 0.14]);
      });
      rb.transforms(this.head, head, 0, 2 * n);
      rb.transforms(this.tail, tail, 0, 2 * n);
      const level = Math.round(Math.max(0, Math.min(1, ctx.cycle ? ctx.cycle.key.lamps * (1 - ctx.cycle.day * 0.9) : 0)) * 20) / 20;
      if (level !== this.level) {
        this.level = level;
        rb.set(this.headMat, 'intensity', 0.6 + 14 * level);
        rb.set(this.tailMat, 'intensity', 1.2 + 6 * level);
      }
      ctx.traffic.drawn = drawn;
      ctx.traffic.first = at.find((p) => p.visible) || null;
    },
  });
}
