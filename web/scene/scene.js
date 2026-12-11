// DesMou scene engine · the Ocean Drive scene's mount (P1, D446; plan §2.1).
//
// The same handle the callers had from web/ocean.js (brand.js: the startup picture; sky.js: the home page's hero): {stop, pause,
// info, render, canvas}, with onReady after the first frame and onFail with a reason; the caller keeps its picture until
// onReady, and again after onFail. The world comes checked from the backend (/scene-world/ocean-drive, D442), which answers
// 404 while the scene's files are not installed (D436); the engine's libraries from /scene-lib/ (D440). Nothing else is
// fetched, and nothing is drawn before both are there.
import { coreMount } from './core.js';
import { oceanParts } from './parts/ocean-parts.js';

export const SCENE_WORLD = '/scene-world/ocean-drive';

// opts: { quality: 'auto' | 'low' | 'medium' | 'high' | 'ultra', hour? (a fixed hour), onReady(info), onFail(reason), rbOpen?, lib?, dpr?, world? (an answer) }
export async function sceneMount(host, opts = {}) {
  const doc = host.ownerDocument;
  let stopped = false, mount = null;
  const canvas = doc.createElement('canvas');
  canvas.className = 'ocean-canvas scene-engine';
  canvas.setAttribute('aria-hidden', 'true');
  const handle = {
    canvas, info: { engine: 'scene', failed: null },
    stop() { stopped = true; if (mount) mount.stop(); canvas.remove(); },
    pause(on) { if (mount) mount.pause(on); },
    render() { if (mount) mount.render(); },
    setQuality(q) { if (mount) mount.setQuality(q); },
    tier: () => (mount && mount.ctx ? mount.ctx.tier : null),
    drawn: () => (mount && mount.ctx ? { ...(mount.ctx.lodDrawn || {}) } : {}),
    // D449 (P2): the hour of the day's cycle: a fixed one (a still picture, the tests) or null to follow the drive's again
    setHour(h) { if (mount && mount.ctx) { mount.ctx.hourFixed = h == null ? null : ((Number(h) % 24) + 24) % 24; mount.render(); } },
    hour: () => (mount && mount.ctx && mount.ctx.cycle ? mount.ctx.cycle.hour : null),
    frames: () => (mount ? mount.info.frames : 0),
    // what the light is made of now (for the e2e and the harness's notes): the tier, the light's body, the cascades, the lamps, the water
    lighting: () => { const c = mount && mount.ctx; return c ? { tier: c.tier, by: c.lightBy || null, shadow: c.shadow || null, lamps: c.lampLights || null,
      water: c.water || null, skyRefreshes: c.skyRefreshes || 0, textures: c.assets ? c.assets.size : null } : null; },
  };
  const fail = (reason, error) => { if (handle.info.failed) return; handle.info.failed = reason; handle.info.error = error ? String(error.message || error).slice(0, 300) : null; canvas.remove(); if (!stopped && opts.onFail) opts.onFail(reason, error); };
  let answer = opts.world || null;
  if (!answer) {
    try {
      const r = await fetch(SCENE_WORLD, { credentials: 'omit' });
      if (!r.ok) { fail('not-installed'); return handle; }
      answer = await r.json();
    } catch { fail('not-installed'); return handle; }
  }
  if (stopped) return handle;
  host.append(canvas);
  mount = await coreMount(host, {
    canvas, rbOpen: opts.rbOpen, lib: opts.lib, dpr: opts.dpr, background: 0x2b2440, continuous: true,
    parts: oceanParts({ quality: opts.quality || 'auto', fetcher: opts.fetcher }), world: answer.world, data: { assets: answer.assets },
    camera: { fov: 58, near: 0.1, far: 2000 },
    onFail: (reason, error) => fail(reason, error),
    onReady: (info) => { if (!stopped) { Object.assign(handle.info, info); if (opts.onReady) opts.onReady(handle.info); } },
  });
  if (stopped) { mount.stop(); return handle; }
  if (mount.info.failed) fail(mount.info.failed);
  return handle;
}
