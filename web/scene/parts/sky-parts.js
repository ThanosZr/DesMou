// DesMou scene engine · the Ocean Drive scene's parts for P2 (D449; plan §2.2 `sky`, `lighting`, `water`, §5 P2).
//
// sky (the dome: the analytic daylight, the moon and the stars, the timecycle's HDRIs over them; the fog; the scene's light from
// the sky, prefiltered again as the hour moves), lighting (the sun by day and the moon by night as the one cascaded,
// shadow-casting light, over the tier's distance), lamps (the street lamps: their model per level of detail, a glow on each
// bulb and the nearest few as spot lights, some with shadows, switched on with the timecycle's `lamps`) and water (the sea's
// Gerstner waves, its reflection: the sky's, and a planar one by tier). Only the render-backend contract is called.
import { layoutGrid, layoutLamps, layoutMatrix } from './layout.js';
import { cycleColour, cycleDirection, cycleHour, cycleState } from './timecycle.js';

const I = () => new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]);
const noop = () => {};
const part = (id, extra) => ({ id, update: noop, setQuality: noop, resize: noop, dispose: noop, ...extra });
// how far the hour moves before the sky's light is prefiltered again, by tier (hours of the drive; 0.05 h is 1.5 s of a 12-minute day)
const REFRESH = { low: 0.25, medium: 0.1, high: 0.05, ultra: 0.05 };

// the hour now: the one asked (tests, a still picture) or the drive's
export function skyHour(ctx) {
  return ctx.hourFixed != null ? ctx.hourFixed : cycleHour(ctx.world.day, ctx.time);
}

export function skyPart() {
  return part('sky', {
    init(ctx) {
      const rb = ctx.rb;
      this.mat = rb.material('sky', { turbidity: 2.6, intensity: 1 });
      rb.node(rb.geometry({ shape: 'sphere', size: 1, detail: 32 }), this.mat, I());
      this.fog = rb.fog({ color: 0x8090a0, density: 0.003 });
      this.light = rb.light({ type: 'sky', source: this.mat, intensity: 1, size: 128 });
      this.envs = (ctx.assets && ctx.assets.envs) || {};
      this.refreshed = null;
      this.apply(ctx);
    },
    update(dt, ctx) { this.apply(ctx); },
    apply(ctx) {
      const rb = ctx.rb, s = cycleState(ctx.world, skyHour(ctx)), m = this.mat, e = s.exposure;
      ctx.cycle = s;
      rb.set(m, 'sunElevation', s.sun.elevation); rb.set(m, 'sunAzimuth', ((s.sun.azimuth % 360) + 360) % 360);
      rb.set(m, 'moonElevation', s.moon.elevation); rb.set(m, 'moonAzimuth', ((s.moon.azimuth % 360) + 360) % 360);
      rb.set(m, 'turbidity', s.sky.turbidity); rb.set(m, 'rayleigh', s.sky.rayleigh); rb.set(m, 'mie', s.sky.mie); rb.set(m, 'mieG', s.sky.mieG);
      rb.set(m, 'stars', s.stars); rb.set(m, 'moon', Math.min(1, s.moonLight + s.stars * 0.5));
      // the analytic sky is a day's: dimmed towards the night, where the stars, the moon and the night's HDRI take over
      rb.set(m, 'intensity', Math.min(100, e * (0.06 + 0.94 * s.day)));
      const ha = s.hdri.a && this.envs[s.hdri.a], hb = s.hdri.b && this.envs[s.hdri.b];
      if (ha && hb) { rb.set(m, 'map', ha); rb.set(m, 'mapB', hb); rb.set(m, 'mix', s.key.w); rb.set(m, 'mapWeight', 1); }
      else if (ha || hb) { rb.set(m, 'map', ha || hb); rb.set(m, 'mix', 0); rb.set(m, 'mapWeight', ha ? s.hdri.weightA : s.hdri.weightB); }
      else rb.set(m, 'mapWeight', 0);
      rb.set(m, 'mapIntensity', Math.min(100, s.hdri.intensity)); rb.set(m, 'mapFrom', s.hdri.from);
      rb.set(this.fog, 'color', cycleColour(s.fog.color.map((v) => v * Math.min(4, e) * (0.25 + 0.75 * s.day + 0.75 * (1 - s.day)))));
      rb.set(this.fog, 'density', s.fog.density);
      rb.set(this.light, 'intensity', Math.min(1e5, e * (0.6 + 0.4 * s.day)));
      // the sky's light again once the hour has moved enough (a jump, as a test asks, at once)
      const step = REFRESH[ctx.tier] || 0.1, d = this.refreshed == null ? 0 : Math.abs(s.hour - this.refreshed);
      if (this.refreshed == null || Math.min(d, 24 - d) >= step) { rb.set(this.light, 'refresh', true); this.refreshed = s.hour; ctx.skyRefreshes = (ctx.skyRefreshes || 0) + 1; }
    },
  });
}

// the sun or the moon as the one cascaded light: cascades and map size from the first tier (programs are built once), its reach
// from the tier at any time
export function lightingPart() {
  return part('lighting', {
    init(ctx) {
      const p = ctx.profile;
      this.sun = ctx.rb.light({ type: 'sun', shadow: true, cascades: Math.max(1, Math.min(4, p.shadowMaps || 1)), shadowSize: p.shadowSize,
                                shadowFar: p.shadowFar, intensity: 1 });
      ctx.shadow = { cascades: Math.max(1, Math.min(4, p.shadowMaps || 1)), size: p.shadowSize, far: p.shadowFar };
      this.update(0, ctx);
    },
    setQuality(q, ctx) { ctx.rb.set(this.sun, 'shadowFar', ctx.profile.shadowFar); ctx.shadow.far = ctx.profile.shadowFar; },
    update(dt, ctx) {
      const s = ctx.cycle;
      if (!s) return;
      const bySun = s.sunLight >= s.moonLight * 0.5 && s.sun.elevation > -4;
      const body = bySun ? s.sun : s.moon, dir = cycleDirection(Math.max(2, body.elevation), body.azimuth);
      const colour = bySun ? s.sunColor : [0.62, 0.72, 1.0];
      const intensity = bySun ? 3.4 * s.sunLight : 0.9 * s.moonLight;
      ctx.rb.set(this.sun, 'direction', [-dir[0], -dir[1], -dir[2]]);
      ctx.rb.set(this.sun, 'color', cycleColour(colour));
      ctx.rb.set(this.sun, 'intensity', Math.min(1e5, intensity * s.exposure));
      ctx.lightBy = bySun ? 'sun' : 'moon';
    },
  });
}

// the street lamps: models per level of detail are the `lod` part's (ocean-parts.js); here their bulbs' glow and their lights
export function lampsPart() {
  return part('lamp-lights', {
    init(ctx) {
      const rb = ctx.rb, lamps = layoutLamps(ctx.world, ctx.road), p = ctx.profile;
      this.lamps = lamps;
      if (!lamps.length) return;
      this.glow = rb.material('emissive', { color: cycleColour([1, 0.82, 0.55]), intensity: 0 });
      const bulbs = rb.instances(rb.geometry({ shape: 'sphere', size: 0.13, detail: 12 }), this.glow, lamps.length);
      const ms = new Float32Array(16 * lamps.length);
      lamps.forEach((l, i) => ms.set(layoutMatrix(l.x, l.height, l.z, 0, 1), 16 * i));
      rb.transforms(bulbs, ms, 0, lamps.length);
      // the nearest lamps light the street: as many lights as the first tier allows, the first `lampShadows` with shadows
      const count = Math.min(lamps.length, Math.max(2, p.lampShadows || 0)), colour = parseInt(lamps[0].color.slice(1), 16);
      this.lights = [];
      for (let i = 0; i < count; i++) {
        this.lights.push(rb.light({ type: 'spot', color: colour, intensity: 0, shadow: i < (p.lampShadows || 0), shadowSize: 512 }));
      }
      ctx.lampLights = { count, shadows: Math.min(count, p.lampShadows || 0) };
      this.from = null; this.level = -1;
    },
    update(dt, ctx) {
      if (!this.lamps.length || !ctx.cycle) return;
      const rb = ctx.rb, v = ctx.view, eye = [v[12], v[13], v[14]], on = ctx.cycle.key.lamps * (1 - ctx.cycle.day * 0.9), e = ctx.cycle.exposure;
      const level = Math.round(on * 50) / 50;
      if (level !== this.level) {
        this.level = level;
        rb.set(this.glow, 'intensity', Math.min(1e4, 24 * level * e));
        for (const l of this.lights) rb.set(l, 'intensity', Math.min(1e5, 30 * level * e));
      }
      if (this.from && Math.hypot(eye[0] - this.from[0], eye[2] - this.from[2]) < 3) return;
      this.from = eye;
      // the nearest ahead first (the drive looks down -z), then behind
      const ranked = this.lamps.map((l) => ({ l, d: Math.hypot(l.x - eye[0], l.z - eye[2]) + (l.z > eye[2] + 4 ? 40 : 0) })).sort((a, b) => a.d - b.d);
      this.lights.forEach((h, i) => {
        const l = ranked[i].l;
        rb.set(h, 'position', [l.x, l.height + 0.05, l.z]);
        rb.set(h, 'direction', [0, -1, 0]);
      });
    },
  });
}

// the sea: a grid finer near the shore, the water kind's waves from the world, a planar reflection where the tier says
export function waterPart() {
  return part('water', {
    init(ctx) {
      const s = ctx.shore.sea, rule = ctx.world.layout.find((x) => x.kind === 'sea') || {};
      const planar = { 'planar-half': 0.5, 'planar-full': 1 }[ctx.profile.water] || 0;
      this.mat = ctx.rb.material('water', { color: 0x0b3346, roughness: 0.05, waves: Math.min(8, rule.waves ?? 4), height: rule.swell ?? 0.4, speed: 1, planar });
      ctx.rb.node(ctx.rb.geometry(layoutGrid(s.x0, s.x1, s.z0, s.z1, -0.05, 96, 240)), this.mat, I());
      ctx.water = { planar, waves: Math.min(8, rule.waves ?? 4) };
    },
  });
}
