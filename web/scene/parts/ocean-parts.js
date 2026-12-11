// DesMou scene engine · the Ocean Drive scene's parts for P1 (D446; plan §2.2, §5 P1).
//
// assets (the world's files from /scene-assets/, each checked by size and SHA-256 against the world service's index, then
// handed to the backend), quality (the tier: the setting, else a hint from the renderer's name; the profile's render scale,
// LOD bias and palm count; one step down after 2 s over the frame budget, one up after 8 s well under it, never above the
// first tier), sun (the light of the world's starting hour), ground (road, pavements, kerbs, sand), sea (its plane; its
// waves are P2's), lod (models instanced per level of detail, each instance at the level its distance and the tier's bias
// choose, far ones hidden), and drive (the camera along the road; the autopilot and the physics are P5's). They call only
// the render-backend contract.
import { layoutBox, layoutDrive, layoutMatrix, layoutParked, layoutQuad, layoutRoad, layoutRows, layoutShore } from './layout.js';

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
      const w = ctx.world, textures = {}, models = {}, maps = {};
      await Promise.all(Object.entries(w.textures).filter(([, t]) => !t.file.endsWith('.hdr')).map(async ([key, t]) => {
        textures[key] = ctx.rb.texture({ bytes: await bytesOf(t.file), space: t.space, aniso: 8 });
      }));
      await Promise.all(Object.entries(w.models).map(async ([key, m]) => {
        models[key] = await Promise.all(m.lod.filter((f) => !f.startsWith('impostor:')).map(async (f) => ctx.rb.model(await bytesOf(f))));
        if (m.texture && !maps[m.texture]) maps[m.texture] = ctx.rb.texture({ bytes: await bytesOf(m.texture), space: 'srgb', flipY: false });
      }));
      ctx.assets = { textures, models, maps, files: Object.keys(index).length };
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
      ctx.rb.pass('tonemap', { mode: 'agx' });
      ctx.rb.pass(ctx.profile.aa === 'fxaa' ? 'fxaa' : 'smaa', ctx.profile.aa === 'fxaa' ? {} : { preset: tier === 'ultra' ? 'ultra' : 'high' }); // TAA comes with P3
      this.auto = chosen === 'auto';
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

// the light of the world's starting hour: P1 has the sun alone (its sky, the day's cycle and the cascaded shadows are P2's)
export function sunPart() {
  return part('sun', {
    init(ctx) {
      const hour = ctx.world.day?.start ?? 19, low = hour >= 17 || hour <= 8;
      this.sun = ctx.rb.light({ type: 'sun', color: low ? 0xffa868 : 0xfff2e0, intensity: low ? 2.4 : 3.2, shadow: false });
      ctx.rb.set(this.sun, 'direction', low ? [0.85, -0.28, 0.32] : [0.3, -1, 0.2]);
      ctx.rb.light({ type: 'ambient', color: low ? 0x6a6aa8 : 0xbfd4ff, intensity: low ? 0.55 : 0.7 });
    },
  });
}

export function groundPart() {
  return part('ground', {
    init(ctx) {
      const rb = ctx.rb, road = layoutRoad(ctx.world), shore = layoutShore(ctx.world, road), t = ctx.assets.textures;
      ctx.road = road;
      const tex = ctx.world.textures[road.texture] ? road.texture : null;
      const tile = road.width / (ctx.world.textures[tex]?.repeat || 4);
      const asphalt = rb.material('pbr', { color: 0xffffff, roughness: 1, ...(tex && t[tex] ? { map: t[tex] } : { color: 0x2b2c30 }),
                                           ...(t[tex + '_nor'] ? { normalMap: t[tex + '_nor'] } : {}), ...(t[tex + '_arm'] ? { armMap: t[tex + '_arm'] } : {}) });
      const half = road.width / 2;
      rb.node(rb.geometry(layoutQuad(road.x - half, road.x + half, road.z0, road.z1, 0, tile)), asphalt, I());
      const pave = rb.material('pbr', { color: 0xb9b2a6, roughness: 0.85 }), kerb = rb.material('pbr', { color: 0xd8d4cc, roughness: 0.7 });
      for (const side of [-1, 1]) {
        const a = road.x + side * half, b = a + side * road.pavement;
        rb.node(rb.geometry(layoutQuad(Math.min(a, b), Math.max(a, b), road.z0, road.z1, road.kerb, 1.5)), pave, I());
        const k0 = side > 0 ? a : a - 0.25, k1 = side > 0 ? a + 0.25 : a;
        rb.node(rb.geometry(layoutBox(k0, k1, 0, road.kerb + 0.005, road.z0, road.z1, 1)), kerb, I());
      }
      const sand = rb.material('pbr', { color: 0xd9c49a, roughness: 0.95 }); // a sand texture comes with ocean-assets-v2 (P0.8)
      rb.node(rb.geometry(layoutQuad(shore.sand.x0, shore.sand.x1, shore.sand.z0, shore.sand.z1, 0.02, 4)), sand, I());
      const city = rb.material('pbr', { color: 0x34343a, roughness: 0.9 }); // the land of the city side (its blocks come with P4)
      rb.node(rb.geometry(layoutQuad(road.x - half - road.pavement - 400, road.x - half - road.pavement, road.z0 - 400, road.z1 + 400, 0.01, 8)), city, I());
      ctx.shore = shore;
    },
  });
}

export function seaPart() {
  return part('sea', {
    init(ctx) {
      const s = ctx.shore.sea;
      ctx.rb.node(ctx.rb.geometry(layoutQuad(s.x0, s.x1, s.z0, s.z1, -0.05, 50)), ctx.rb.material('pbr', { color: 0x16465f, roughness: 0.08, metalness: 0.1 }), I());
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
        const ms = set.levels.map(() => new Float32Array(16 * set.own.length));
        set.own.forEach((x, i) => {
          if (stride > 1 && this.items.indexOf(x) % stride) return;
          const d = Math.hypot(x.x - eye[0], x.z - eye[2]);
          if (d > far) return;
          let level = set.distances.findIndex((lim) => d < lim * bias);
          if (level < 0) level = set.distances.length;
          if (level >= set.levels.length) return; // beyond its last level (an impostor comes with ocean-assets-v2)
          ms[level].set(layoutMatrix(x.x, 0, x.z, x.yaw, x.scale), 16 * i);
          drawn++;
        });
        set.levels.forEach((h, k) => ctx.rb.transforms(h, ms[k], 0, set.own.length));
      }
      ctx.lodDrawn[id] = drawn;
    },
  });
}

export function drivePart() {
  return part('drive', {
    init(ctx) { ctx.view.set(layoutDrive(ctx.road, 0)); },
    update(dt, ctx) { ctx.view.set(layoutDrive(ctx.road, ctx.time)); },
  });
}

export function oceanParts(opts = {}) {
  return [assetsPart(opts.fetcher), qualityPart(opts.quality), sunPart(), groundPart(), seaPart(), drivePart(),
          lodPart('vegetation', layoutRows, { kind: 'foliage', cap: (ctx) => (ctx.profile ? ctx.profile.palms : Infinity) }),
          lodPart('parked', layoutParked, { far: 300 })];
}
