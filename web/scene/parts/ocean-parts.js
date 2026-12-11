// DesMou scene engine · the Ocean Drive scene's parts for P1 (D446; plan §2.2, §5 P1).
//
// assets (the world's files from /scene-assets/, each checked by size and SHA-256 against the world service's index, then
// handed to the backend; P2: each texture at the first tier's size, the timecycle's HDRIs as environments), quality (the tier:
// the setting, else a hint from the renderer's name; the profile's render scale, LOD bias and palm count; one step down after
// 2 s over the frame budget, one up after 8 s well under it, never above the first tier), ground (road, pavements, kerbs,
// sand; P2: wet asphalt, the pavers and the sand of ocean-assets-v2), lod (models instanced per level of detail, each instance
// at the level its distance and the tier's bias choose, far ones hidden), and drive (the camera along the road; the autopilot
// and the physics are P5's). P2's sky, lighting, lamps and water are in ./sky-parts.js (D449). They call only the
// render-backend contract.
import { layoutBox, layoutDrive, layoutLamps, layoutMatrix, layoutParked, layoutQuad, layoutRoad, layoutRows, layoutShore } from './layout.js';
import { lampsPart, lightingPart, skyPart, waterPart } from './sky-parts.js';
import { postPart } from './post-parts.js';
import { buildingsPart, trafficPart } from './city-parts.js';

const I = () => new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
const noop = () => {};
const part = (id, extra) => ({ id, update: noop, setQuality: noop, resize: noop, dispose: noop, ...extra });
export const OCEAN_TIERS = Object.freeze(['low', 'medium', 'high', 'ultra']);

async function sha256(bytes) {
  const d = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
  return [...d].map((b) => b.toString(16).padStart(2, '0')).join('');
}

// every file the world names, read from DesMou itself and checked, then made into backend textures and models
export function assetsPart(fetcher) {
  return part('assets', {
    async init(ctx) {
      const index = ctx.data.assets, get = fetcher || ((url) => fetch(url, { credentials: 'omit' }));
      const bytesOf = async (name) => {
        const a = index[name];
        if (!a) throw new Error('not-installed: ' + name);
        const r = await get(a.url);
        if (!r.ok) throw new Error('not-installed: ' + name + ' ' + r.status);
        const b = new Uint8Array(await r.arrayBuffer());
        if (b.byteLength !== a.bytes || (await sha256(b)) !== a.sha256) throw new Error('not-installed: ' + name + ' changed');
        return b;
      };
      const w = ctx.world, textures = {}, models = {}, maps = {}, envs = {};
      // D449: each texture at the first tier's size (or the largest below it), the HDRIs the timecycle names as environments
      const want = (ctx.profile && ctx.profile.textures) || '1k', order = ['1k', '2k', '4k'], aniso = (ctx.profile && ctx.profile.aniso) || 8;
      const pick = (t) => { for (let i = order.indexOf(want); i > 0; i--) if (t.sizes && t.sizes[order[i]]) return t.sizes[order[i]]; return t.file; };
      const hdris = new Set((w.timecycle || []).map((k) => k.hdri).filter(Boolean));
      await Promise.all(Object.entries(w.textures).map(async ([key, t]) => {
        if (t.file.endsWith('.hdr')) { if (hdris.has(key)) envs[key] = ctx.rb.environment(await bytesOf(t.file)); return; }
        textures[key] = ctx.rb.texture({ bytes: await bytesOf(pick(t)), space: t.space, aniso });
      }));
      // D451: each model's picture once (the six cars share one, the four palms another; each was made once per model before)
      const pictures = [...new Set(Object.values(w.models).map((m) => m.texture).filter(Boolean))];
      await Promise.all(pictures.map(async (name) => { maps[name] = ctx.rb.texture({ bytes: await bytesOf(name), space: 'srgb', flipY: false }); }));
      await Promise.all(Object.entries(w.models).map(async ([key, m]) => {
        models[key] = await Promise.all(m.lod.filter((f) => !f.startsWith('impostor:')).map(async (f) => ctx.rb.model(await bytesOf(f))));
      }));
      ctx.assets = { textures, models, maps, envs, files: Object.keys(index).length, size: want };
    },
  });
}

// the tier, from the setting or the renderer's name; its profile applied; run-time steps within the frame budget
export function qualityHint(renderer) {
  const r = String(renderer || '').toLowerCase();
  if (/swiftshader|llvmpipe|software|basic render|microsoft basic/.test(r)) return 'low';
  if (/intel|uhd|iris|mali|adreno|powervr|videocore|apple gpu/.test(r)) return 'medium';
  return 'high';
}
export function qualityPart(chosen = 'auto') {
  return part('quality', {
    init(ctx) {
      const tier = OCEAN_TIERS.includes(chosen) ? chosen : qualityHint(ctx.rb.caps.renderer);
      this.ceiling = tier; this.over = 0; this.under = 0; this.ema = 0;
      ctx.tier = tier;
      ctx.profile = ctx.world.profiles[tier];
      ctx.renderScale = ctx.profile.renderScale;
      this.auto = chosen === 'auto'; // D451: the passes of the final image are the post part's (./post-parts.js)
    },
    setQuality(q, ctx) {
      ctx.tier = q;
      ctx.profile = ctx.world.profiles[q];
      ctx.renderScale = ctx.profile.renderScale;
      ctx.resize();
      this.over = this.under = 0;
    },
    update(dt, ctx) {
      if (!this.auto || !(dt > 0)) return;
      const ms = dt * 1000, budget = ctx.profile.budgetMs;
      this.ema = this.ema ? this.ema * 0.9 + ms * 0.1 : ms;
      this.over = this.ema > budget * 1.15 ? this.over + dt : 0;
      this.under = this.ema < budget * 0.6 ? this.under + dt : 0;
      const i = OCEAN_TIERS.indexOf(ctx.tier);
      if (this.over > 2 && i > 0) ctx.setQuality(OCEAN_TIERS[i - 1]);
      else if (this.under > 8 && i < OCEAN_TIERS.indexOf(this.ceiling)) ctx.setQuality(OCEAN_TIERS[i + 1]);
    },
  });
}

export function groundPart() {
  return part('ground', {
    init(ctx) {
      const rb = ctx.rb, road = layoutRoad(ctx.world), shore = layoutShore(ctx.world, road), t = ctx.assets.textures;
      ctx.road = road;
      // a material from a texture set of the world (name, name_nor, name_arm), else a plain colour
      const set = (name, fallback, extra = {}) => (name && t[name]
        ? rb.material('pbr', { color: 0xffffff, roughness: 1, map: t[name], ...(t[name + '_nor'] ? { normalMap: t[name + '_nor'] } : {}),
                               ...(t[name + '_arm'] ? { armMap: t[name + '_arm'] } : {}), ...extra })
        : rb.material('pbr', { color: fallback, roughness: 0.9, ...extra }));
      const tex = ctx.world.textures[road.texture] ? road.texture : null;
      const tile = road.width / (ctx.world.textures[tex]?.repeat || 4);
      // D449: the asphalt wet by the world's `wet` (darker and smoother; standing water where the mask says)
      const asphalt = set(tex, 0x2b2c30, { wetness: Math.min(1, road.wet * 0.6), puddles: Math.min(1, road.wet * 0.8) });
      const half = road.width / 2;
      rb.node(rb.geometry(layoutQuad(road.x - half, road.x + half, road.z0, road.z1, 0, tile)), asphalt, I());
      const paveRule = ctx.world.layout.find((x) => x.kind === 'road')?.pavement;
      const pave = set(paveRule, 0xb9b2a6), kerb = rb.material('pbr', { color: 0xd8d4cc, roughness: 0.7 });
      const paveTile = road.pavement / (ctx.world.textures[paveRule]?.repeat || 2);
      for (const side of [-1, 1]) {
        const a = road.x + side * half, b = a + side * road.pavement;
        rb.node(rb.geometry(layoutQuad(Math.min(a, b), Math.max(a, b), road.z0, road.z1, road.kerb, paveTile)), pave, I());
        const k0 = side > 0 ? a : a - 0.25, k1 = side > 0 ? a + 0.25 : a;
        rb.node(rb.geometry(layoutBox(k0, k1, 0, road.kerb + 0.005, road.z0, road.z1, 1)), kerb, I());
      }
      // D449: the beach's sand of ocean-assets-v2 (its `repeat` tiles across the beach's width), with a fine relief over it
      const sandRule = ctx.world.layout.find((x) => x.kind === 'sea')?.sand;
      const sand = set(sandRule, 0xd9c49a, { detail: 0.25 });
      const sandTile = (shore.sand.x1 - shore.sand.x0) / (ctx.world.textures[sandRule]?.repeat || 16);
      rb.node(rb.geometry(layoutQuad(shore.sand.x0, shore.sand.x1, shore.sand.z0, shore.sand.z1, 0.02, sandTile)), sand, I());
      const city = rb.material('pbr', { color: 0x34343a, roughness: 0.9 }); // the land of the city side (its blocks come with P4)
      rb.node(rb.geometry(layoutQuad(road.x - half - road.pavement - 400, road.x - half - road.pavement, road.z0 - 400, road.z1 + 400, 0.01, 8)), city, I());
      ctx.shore = shore;
    },
  });
}

// models placed by a layout rule, instanced per level of detail; `cap(ctx)` limits how many are drawn (the tier's palms)
export function lodPart(id, place, opts = {}) {
  return part(id, {
    init(ctx) {
      const rb = ctx.rb, items = place(ctx.world, ctx.road);
      this.items = items;
      this.sets = {};
      for (const name of [...new Set(items.map((x) => x.model))]) {
        const m = ctx.world.models[name], levels = ctx.assets.models[name] || [];
        if (!levels.length) continue;
        const own = items.filter((x) => x.model === name), map = m.texture ? ctx.assets.maps[m.texture] : 0;
        const mat = map ? rb.material(opts.kind || 'pbr', { map, ...(opts.kind === 'foliage' ? {} : { roughness: 0.55 }) }) : 0;
        this.sets[name] = { own, distances: m.distances || [], levels: levels.map((lv) => rb.instances(lv, mat, own.length)) };
      }
      this.from = null; this.bias = null; this.cap = null;
    },
    setQuality() { this.from = null; },
    update(dt, ctx) {
      const v = ctx.view, eye = [v[12], v[13], v[14]], bias = ctx.profile ? ctx.profile.lodBias : 1;
      const cap = opts.cap ? opts.cap(ctx) : Infinity;
      if (this.from && Math.hypot(eye[0] - this.from[0], eye[2] - this.from[2]) < 2 && bias === this.bias && cap === this.cap) return;
      this.from = eye; this.bias = bias; this.cap = cap;
      const far = (opts.far ?? 420) * bias, stride = Math.max(1, Math.ceil(this.items.length / Math.max(1, cap)));
      ctx.lodDrawn = ctx.lodDrawn || {};
      let drawn = 0;
      for (const set of Object.values(this.sets)) {
        // D451: each level's instances packed first and only those drawn (an instance at scale 0 was still drawn: the street
        // lamp's 30,610 triangles once per lamp of the road at every level, in every shadow map)
        const ms = set.levels.map(() => new Float32Array(16 * set.own.length)), n = set.levels.map(() => 0);
        set.own.forEach((x) => {
          if (stride > 1 && this.items.indexOf(x) % stride) return;
          const d = Math.hypot(x.x - eye[0], x.z - eye[2]);
          if (d > far) return;
          let level = set.distances.findIndex((lim) => d < lim * bias);
          if (level < 0) level = set.distances.length;
          if (level >= set.levels.length) return; // beyond its last level (an impostor comes with ocean-assets-v2)
          ms[level].set(layoutMatrix(x.x, 0, x.z, x.yaw, x.scale), 16 * n[level]++);
          drawn++;
        });
        set.levels.forEach((h, k) => { ctx.rb.drawn(h, n[k]); if (n[k]) ctx.rb.transforms(h, ms[k].subarray(0, 16 * n[k]), 0, n[k]); });
      }
      ctx.lodDrawn[id] = drawn;
    },
  });
}

export function drivePart() {
  return part('drive', {
    init(ctx) { ctx.driveTime = 0; ctx.view.set(layoutDrive(ctx.road, 0)); },
    // D451: a fixed moment of the drive (a still picture, the gate's checks of the final image) or the scene's time
    update(dt, ctx) { ctx.driveTime = ctx.driveFixed != null ? ctx.driveFixed : ctx.time; ctx.view.set(layoutDrive(ctx.road, ctx.driveTime)); },
  });
}

// the order matters: the tier before the files (their sizes), the files before the sky (its HDRIs), the sky before the light,
// the ground (the road and the shore) before the water and the lamps, the drive (the view) before the levels of detail
// (D451) the final image after the sky (its timecycle), the city after the ground (the road) and the traffic after the drive
export function oceanParts(opts = {}) {
  return [qualityPart(opts.quality), assetsPart(opts.fetcher), skyPart(), postPart(), lightingPart(), groundPart(), waterPart(), drivePart(),
          lodPart('vegetation', layoutRows, { kind: 'foliage', cap: (ctx) => (ctx.profile ? ctx.profile.palms : Infinity) }),
          lodPart('parked', layoutParked, { far: 300 }), lodPart('lamps', layoutLamps, { far: 260 }), lampsPart(), buildingsPart(), trafficPart()];
}
