// DesMou scene engine · the Ocean Drive scene's final image (P3, D451; plan §2.2 `post`, `aa`, `debug`; §5 P3).
//
// post: the passes of the contract's v3, made once (before compile(), so every program is built before the first frame): the
// anti-aliasing of every tier (TAA, SMAA and FXAA, the tier's on and the others off, so a run-time step builds nothing), layer 1
// (the exposure from the timecycle's key, the eye's adaptation within the world's range, the bloom with the first tier's mip
// levels), layer 2 (AgX tone mapping, the grade: the two keys' 3D tables blended as the hour moves), layer 3 (vignette, grain,
// aberration). Each layer can be switched off (the debug overlay, the gate's checks), on top of what the tier says.
// Only the render-backend contract is called; the tables are baked by ./grade.js.
import { gradeLut } from './grade.js';

const noop = () => {};
const part = (id, extra) => ({ id, update: noop, setQuality: noop, resize: noop, dispose: noop, ...extra });

// the layers a person can switch, in the order of the image, and the passes behind each
export const POST_LAYERS = Object.freeze(['taa', 'exposure', 'bloom', 'tonemap', 'grade', 'lens', 'smaa', 'fxaa']);
const PASS_OF = { grade: 'lut3d' };
// which anti-aliasing passes a tier's `aa` turns on
export function postAa(aa) {
  return { taa: aa === 'taa' || aa === 'taa+smaa', smaa: aa === 'smaa' || aa === 'taa+smaa', fxaa: aa === 'fxaa' };
}

export function postPart() {
  return part('post', {
    init(ctx) {
      const rb = ctx.rb, w = ctx.world, post = w.post || {}, prof = ctx.profile, size = post.lut || 32;
      const aa = postAa(prof.aa);
      this.off = {}; // layers the person (or a test) switched off
      this.luts = {};
      for (const [name, g] of Object.entries(w.grades || {})) this.luts[name] = rb.lut({ size, data: gradeLut(g, size) });
      const firstLut = this.luts[(w.timecycle || []).map((k) => k.lut).find((n) => n && this.luts[n])] || null;
      const e = post.exposure || {}, b = post.bloom || {}, l = post.lens || {};
      this.pass = {
        taa: rb.pass('taa', { feedback: post.taa?.feedback ?? 0.9, on: aa.taa }),
        exposure: rb.pass('exposure', { value: 0, adapt: !!e.adapt, range: e.range ?? 0.5, speed: e.speed ?? 1.5 }),
        bloom: rb.pass('bloom', { intensity: b.intensity ?? 0.8, threshold: b.threshold ?? 1, smoothing: b.smoothing ?? 0.2, radius: b.radius ?? 0.7,
                                  levels: prof.bloomLevels || 6 }),
        tonemap: rb.pass('tonemap', { mode: post.tonemap || 'agx' }),
        ...(firstLut ? { grade: rb.pass('lut3d', { lut: firstLut, lutB: firstLut, mix: 0, strength: post.gradeStrength ?? 1 }) } : {}),
        smaa: rb.pass('smaa', { preset: ctx.tier === 'ultra' ? 'ultra' : 'high', on: aa.smaa }),
        fxaa: rb.pass('fxaa', { on: aa.fxaa }),
        lens: rb.pass('lens', { vignette: l.vignette ?? 0.4, grain: l.grain ?? 0, aberration: l.aberration ?? 0 }),
      };
      this.tierAa = aa;
      this.adapt = !!e.adapt;
      this.bloom = b.intensity ?? 0.8;
      this.last = {};
      const self = this;
      // the switches (the debug overlay and the tests): a layer the tier does not use stays off
      ctx.post = {
        layers() {
          const out = {};
          for (const k of POST_LAYERS) if (self.pass[k]) out[k] = self.wanted(k);
          return out;
        },
        set(layer, on) {
          if (!self.pass[layer]) return false;
          self.off[layer] = !on;
          ctx.rb.set(self.pass[layer], 'on', self.wanted(layer));
          if (ctx.invalidate) ctx.invalidate();
          return true;
        },
        luts: Object.keys(this.luts),
      };
      this.update(0, ctx);
    },
    wanted(layer) {
      if (this.off[layer]) return false;
      return layer in this.tierAa ? this.tierAa[layer] : true;
    },
    setQuality(q, ctx) {
      this.tierAa = postAa(ctx.profile.aa);
      for (const k of ['taa', 'smaa', 'fxaa']) ctx.rb.set(this.pass[k], 'on', this.wanted(k));
    },
    update(dt, ctx) {
      const s = ctx.cycle, rb = ctx.rb;
      if (!s) return;
      // a cut (the hour jumped, as a test or a still picture asks, or the drive was fixed or let go): the eye's adaptation starts
      // from the new picture and the TAA's history again, as after a cut in a film; the drive's own hour moves 0.03 h a second
      const jump = this.last.hour != null && Math.min(Math.abs(s.hour - this.last.hour), 24 - Math.abs(s.hour - this.last.hour)) > 0.2;
      if (jump || (this.last.hour != null && (ctx.driveFixed ?? null) !== this.last.drive)) {
        rb.set(this.pass.exposure, 'adapt', this.adapt);
        if (this.wanted('taa')) rb.set(this.pass.taa, 'on', true);
        ctx.cuts = (ctx.cuts || 0) + 1;
      }
      this.last.hour = s.hour; this.last.drive = ctx.driveFixed ?? null;
      // layer 1: the key's exposure in stops (the lights and the sky are the key's light at an exposure of 0, D451)
      const ev = Math.round(Math.log2(s.exposure) * 100) / 100;
      if (ev !== this.last.ev) { rb.set(this.pass.exposure, 'value', ev); this.last.ev = ev; }
      const bloom = Math.round(this.bloom * (s.bloom ?? 1) * 100) / 100;
      if (bloom !== this.last.bloom) { rb.set(this.pass.bloom, 'intensity', Math.min(20, bloom)); this.last.bloom = bloom; }
      // layer 2: the two keys' grades, blended as the hour moves
      if (this.pass.grade) {
        const a = this.luts[s.key.a.lut], b = this.luts[s.key.b.lut], mix = Math.round(s.key.w * 200) / 200;
        if (a && a !== this.last.lutA) { rb.set(this.pass.grade, 'lut', a); this.last.lutA = a; }
        if ((b || a) !== this.last.lutB) { rb.set(this.pass.grade, 'lutB', b || a); this.last.lutB = b || a; }
        if (mix !== this.last.mix) { rb.set(this.pass.grade, 'mix', b ? mix : 0); this.last.mix = mix; }
        ctx.grade = { a: s.key.a.lut, b: s.key.b.lut, mix: b ? mix : 0 };
      }
      ctx.exposureEv = ev;
    },
  });
}

// the debug overlay (plan §2.2 `debug`): frame time per part, draw calls, triangles, programs, the tier, and a switch per layer;
// DOM over the canvas (text a screen reader reads), off by default, made only when asked
export function debugOverlay(doc, host, handle, words = {}) {
  const box = doc.createElement('div');
  box.className = 'scene-debug';
  box.setAttribute('role', 'group');
  box.setAttribute('aria-label', words.title || 'Scene engine: debug');
  const stats = doc.createElement('pre');
  stats.className = 'scene-debug-stats';
  box.append(stats);
  const list = doc.createElement('div');
  list.className = 'scene-debug-layers';
  box.append(list);
  const inputs = {};
  for (const [layer, on] of Object.entries(handle.layers())) {
    const label = doc.createElement('label'), input = doc.createElement('input');
    input.type = 'checkbox'; input.checked = on; input.dataset.layer = layer;
    input.addEventListener('change', () => handle.setLayer(layer, input.checked));
    label.append(input, doc.createTextNode(' ' + (words[layer] || layer)));
    list.append(label);
    inputs[layer] = input;
  }
  host.append(box);
  let timer = 0;
  const show = () => {
    const d = handle.debugInfo();
    if (d) {
      const parts = Object.entries(d.partMs || {}).map(([k, v]) => `${k.padEnd(12)} ${v.toFixed(2)} ms`).join('\n');
      stats.textContent = `tier ${d.tier}  frame ${d.frameMs ?? '–'} ms  draws ${d.draws}  triangles ${d.triangles}  programs ${d.programs}\n${parts}`;
    }
    timer = setTimeout(show, 500);
  };
  show();
  return { box, remove() { clearTimeout(timer); box.remove(); },
           sync() { for (const [layer, on] of Object.entries(handle.layers())) if (inputs[layer]) inputs[layer].checked = on; } };
}
