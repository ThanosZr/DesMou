// DesMou scene engine · the core (orchestrator), one per mount (plan §2.1; docs/DESMOU_SCENE_BACKEND_DESIGN.md §2).
//
// It opens a render backend on a canvas, hands every part the same `ctx`, builds every program in one compile() before
// the first frame (so the page never waits on the card: compileAsync, D435), and runs one requestAnimationFrame loop. A
// mount that draws only on change (the globe) asks for frames with ctx.invalidate(); one that moves (the scene) passes
// `continuous`. The loop pauses while the page is hidden or the canvas is off-screen. It never imports a library: the
// backend does (rb/three.js), behind the contract (rb/contract.js).
//
// A part is { id, init(ctx) (may return a Promise), update(dt, ctx), setQuality(q, ctx), resize(w, h, ctx), dispose(ctx) };
// parts share data only through ctx. The quality tiers of plan §3 are 'low' | 'medium' | 'high' | 'ultra'.

export const CORE_TIERS = Object.freeze(['low', 'medium', 'high', 'ultra']);
const PART_CALLS = ['init', 'update', 'setQuality', 'resize', 'dispose'];

export class CoreError extends Error {
  constructor(code, detail) { super(code + (detail ? ': ' + detail : '')); this.name = 'CoreError'; this.code = code; }
}

export function corePart(part) {
  if (!part || typeof part.id !== 'string' || !/^[a-z][a-z0-9-]{0,40}$/.test(part.id)) throw new CoreError('bad-part', String(part && part.id));
  for (const k of PART_CALLS) if (typeof part[k] !== 'function') throw new CoreError('bad-part', part.id + '.' + k);
  return part;
}

// a backend refusal or a missing library becomes one of four reasons the caller shows (the picture or the list stays)
export function coreReason(error) {
  const text = String((error && (error.code || error.message)) || error);
  if (/not-installed|Failed to fetch dynamically imported module|Importing a module script failed|error loading dynamically imported module/i.test(text)) return 'not-installed';
  if (/WebGL|context/i.test(text)) return 'webgl';
  if (/lost/i.test(text)) return 'lost';
  return 'build';
}

// opts: { canvas?, rbOpen?, backend?, lib?, background?, preserve?, parts, world?, data?, camera?, view?, passes?, quality?,
//         continuous?, dpr?, raf?, caf?, now?, onReady?(info), onFail?(reason, error), onFrame?(ctx) }
export async function coreMount(host, opts = {}) {
  const parts = (opts.parts || []).map(corePart);
  if (new Set(parts.map((p) => p.id)).size !== parts.length) throw new CoreError('bad-part', 'repeated id');
  const doc = (host && host.ownerDocument) || (typeof document !== 'undefined' ? document : null);
  const win = (doc && doc.defaultView) || (typeof window !== 'undefined' ? window : globalThis);
  const raf = opts.raf || ((fn) => win.requestAnimationFrame(fn)), caf = opts.caf || ((id) => win.cancelAnimationFrame(id));
  const now = opts.now || (() => (win.performance || performance).now());
  const canvas = opts.canvas || doc.createElement('canvas');
  if (!opts.canvas) { canvas.className = 'scene-canvas'; host.append(canvas); }
  const t0 = now();
  const info = { backend: null, renderer: null, buildMs: null, firstFrameMs: null, frames: 0, quality: opts.quality || null, failed: null };
  let rb = null, ctx = null, onVisibility = null, ready = false, stopped = false, frameId = 0, paused = false, hidden = false, offscreen = false, last = 0, resizeObs = null, seeObs = null;
  const fail = (error) => {
    if (info.failed) return info.failed;
    info.failed = coreReason(error);
    stop();
    if (opts.onFail) opts.onFail(info.failed, error);
    return info.failed;
  };
  // the drawing buffer's scale: the screen's pixel ratio × the tier's render scale (plan §3), within the contract's (0, 2]
  const size = () => {
    const w = Math.max(1, Math.round((host && host.clientWidth) || canvas.width || 300)), h = Math.max(1, Math.round((host && host.clientHeight) || canvas.height || 150));
    const dpr = Math.min(2, Math.max(0.5, opts.dpr || win.devicePixelRatio || 1));
    return { w, h, dpr: Math.min(2, Math.max(0.25, dpr * ((ctx && ctx.renderScale) || 1))) };
  };
  try {
    const open = opts.rbOpen || (await import(opts.backend || './rb/three.js')).rbOpen;
    rb = await open(canvas, { lib: opts.lib, background: opts.background, preserve: !!opts.preserve });
  } catch (e) {
    fail(e);
    return handle();
  }
  info.backend = rb.id; info.renderer = rb.caps.renderer;
  const first = size();
  ctx = {
    rb, canvas, world: opts.world || null, data: opts.data || null, quality: info.quality, time: 0,
    size: { w: first.w, h: first.h, dpr: first.dpr }, dirty: true,
    camera: null, view: new Float32Array(opts.view || [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 5, 1]),
    invalidate() { ctx.dirty = true; schedule(); },
    renderScale: 1, partMs: {}, frameMs: null,
    // a part may resize the drawing buffer (a new render scale) or ask for another tier (the run-time step of plan §3)
    resize: () => resize(),
    setQuality: (q) => applyQuality(q),
  };
  try {
    rb.resize(first.w, first.h, first.dpr);
    ctx.size = first;
    ctx.camera = rb.camera(opts.camera || { fov: 45, near: 0.05, far: 100 });
    rb.view(ctx.camera, ctx.view);
    for (const p of parts) await p.init(ctx);
    // the caller's tier, when it gives one; else a part chose it (the scene's quality part, from the renderer)
    if (opts.quality) for (const p of parts) p.setQuality(info.quality, ctx);
    info.quality = ctx.quality = ctx.tier || info.quality;
    resize(); // the tier's render scale, set by a part in its init
    for (const [kind, params] of opts.passes || []) rb.pass(kind, params || {});
    // D451: the parts' first update before the build, so compile()'s own frame draws what the first frame draws (the levels of
    // detail packed, the lamps' lights placed, the traffic on the road): at Ultra a shadow program of an instanced set was built
    // by the first frame (the cars' and lamps' sets were still where init left them)
    for (const p of parts) p.update(0, ctx);
    rb.view(ctx.camera, ctx.view);
    const built = await rb.compile();
    info.buildMs = Math.round(now() - t0);
    info.compileMs = built.ms;
    // D449: the programs built by compile() and after the first frame (a program the first frame had to build is a stall on a card)
    info.programsCompiled = rb.stats().programs;
    if (stopped) return handle();
    ready = true;
    const f0 = now();
    draw(0);
    info.firstFrameMs = Math.round(now() - f0);
    const late = rb.stats();
    info.programsFirstFrame = late.programs;
    if (late.programNames) { info.programsLate = late.programNames.slice(info.programsCompiled); info.programNames = late.programNames; }
    info.readyMs = Math.round(now() - t0);
  } catch (e) {
    fail(e);
    return handle();
  }
  rb.on('lost', () => fail(new CoreError('lost')));
  if (win.ResizeObserver && host) {
    resizeObs = new win.ResizeObserver(() => resize());
    resizeObs.observe(host);
  }
  if (win.IntersectionObserver && host) {
    seeObs = new win.IntersectionObserver((entries) => { offscreen = !entries.some((e) => e.isIntersecting); if (!offscreen) schedule(); });
    seeObs.observe(host);
  }
  onVisibility = () => { hidden = doc.visibilityState === 'hidden'; if (!hidden) { ctx.dirty = true; schedule(); } };
  if (doc && doc.addEventListener) doc.addEventListener('visibilitychange', onVisibility);
  if (opts.onReady) opts.onReady(info);
  schedule();
  return handle();

  function draw(dt) {
    ctx.time += dt;
    // D451: each part's update time (the debug overlay's), smoothed; the whole frame's on the main thread
    const t0 = now();
    let t = t0;
    for (const p of parts) {
      p.update(dt, ctx);
      const t1 = now();
      ctx.partMs[p.id] = ctx.partMs[p.id] === undefined ? t1 - t : ctx.partMs[p.id] * 0.9 + (t1 - t) * 0.1;
      t = t1;
    }
    rb.view(ctx.camera, ctx.view);
    rb.frame({ camera: ctx.camera, time: ctx.time, delta: dt });
    const t2 = now();
    ctx.partMs.frame = ctx.partMs.frame === undefined ? t2 - t : ctx.partMs.frame * 0.9 + (t2 - t) * 0.1;
    if (dt > 0) ctx.frameMs = ctx.frameMs ? ctx.frameMs * 0.9 + dt * 100 : dt * 1000;
    ctx.dirty = false;
    info.frames++;
    if (opts.onFrame) opts.onFrame(ctx);
  }
  function tick(t) {
    frameId = 0;
    if (stopped || paused || hidden || offscreen) return;
    const dt = last ? Math.min(0.1, (t - last) / 1000) : 0;
    last = t;
    try { draw(dt); } catch (e) { fail(e); return; }
    if (opts.continuous || ctx.dirty) schedule(); else last = 0;
  }
  function schedule() {
    if (!ready || stopped || paused || hidden || offscreen || frameId || !(opts.continuous || ctx.dirty)) return;
    frameId = raf(tick);
  }
  function resize() {
    if (stopped || !rb || !ctx) return;
    const s = size();
    if (s.w === ctx.size.w && s.h === ctx.size.h && s.dpr === ctx.size.dpr) return;
    ctx.size = s;
    try { rb.resize(s.w, s.h, s.dpr); for (const p of parts) p.resize(s.w, s.h, ctx); } catch (e) { fail(e); return; }
    ctx.invalidate();
  }
  function applyQuality(q) {
    if (!CORE_TIERS.includes(q)) throw new CoreError('bad-quality', String(q));
    info.quality = q;
    if (!ctx || stopped) return;
    ctx.quality = q;
    for (const p of parts) p.setQuality(q, ctx);
    ctx.invalidate();
  }
  function stop() {
    if (stopped) return;
    stopped = true;
    if (frameId) caf(frameId);
    frameId = 0;
    if (resizeObs) resizeObs.disconnect();
    if (seeObs) seeObs.disconnect();
    if (doc && doc.removeEventListener && onVisibility) doc.removeEventListener('visibilitychange', onVisibility);
    for (const p of parts.slice().reverse()) { try { p.dispose(ctx); } catch { /* a part's failure does not keep the others */ } }
    if (rb) { try { rb.dispose(); } catch { /* already gone */ } }
    if (!opts.canvas && canvas.parentNode) canvas.remove();
  }
  function handle() {
    return {
      canvas, info, rb, ctx, stop,
      pause(on) { paused = !!on; if (!paused) schedule(); },
      render() { if (ctx && !stopped) ctx.invalidate(); },
      resize,
      setQuality: applyQuality,
      // the part and the item under a CSS pixel of the canvas, or null
      pick(x, y) {
        if (stopped || !rb || !ctx) return null;
        const hit = rb.pick(x, y);
        if (!hit) return null;
        for (const p of parts) if (typeof p.owns === 'function') { const item = p.owns(hit, ctx); if (item) return { part: p.id, item }; }
        return null;
      },
    };
  }
}
