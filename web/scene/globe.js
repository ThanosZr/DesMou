// DesMou scene engine · the Navigator's globe (D443; docs/DESMOU_SCENE_BACKEND_DESIGN.md §5).
//
// A second user of the core and the render backend (the scene is the first). It draws only on change: a new graph, a
// drag, the wheel, a key or a choice in the list. The person's places never leave the page: the graph is built by the
// caller (web/globe.js) from the open views and the session's history; only the look (globe.json) comes from the world
// service. Labels are DOM elements over the canvas, so they are crisp and translated; the list beside it (the caller's)
// is what a keyboard and a screen reader use, and it mirrors everything the globe shows.
import { coreMount } from './core.js';
import { GLOBE_KINDS, globeAnchors, globeLinks, globeOrbit, globeProject, globeRing, globeViews } from './parts/globe-layout.js';
import { globeParts } from './parts/globe-parts.js';

export const GLOBE_FOV = 40;
const PITCH = 1.25, NEAR = 2.1, FAR = 8, DISTANCE = 4.4;

// the yaw and pitch that face the middle of the open places (the views, else the anchors), so the first look shows them
export function globeFacing(layout) {
  const pts = (layout.views.length ? layout.views : layout.anchors).map((x) => x.pos);
  if (!pts.length) return { yaw: 0.6, pitch: 0.32 };
  // the yaw of their summed horizontal directions, the pitch of their mean latitude (the summed direction of points spread
  // round the globe points at a pole, and would show the globe from below)
  const sx = pts.reduce((a, p) => a + p[0], 0), sz = pts.reduce((a, p) => a + p[2], 0);
  const lat = pts.reduce((a, p) => a + Math.asin(Math.max(-1, Math.min(1, p[1]))), 0) / pts.length;
  return { yaw: Math.hypot(sx, sz) < 1e-6 ? 0.6 : Math.atan2(sx, sz), pitch: Math.max(-PITCH, Math.min(PITCH, lat)) };
}

// graph: { anchors: [{key, kind, label}], views: [{key, label, anchors}], recent: [{key, label}] } -> the laid-out globe
export function globeLayout(graph, world) {
  const anchors = globeAnchors(graph.anchors);
  const views = globeViews(graph.views, anchors);
  return { anchors, views, links: globeLinks(views, anchors), ring: globeRing(graph.recent, world.globe.ring) };
}

// every item of a layout by its key (anchors, views and ring items)
export function globeIndex(layout) {
  const m = new Map();
  for (const a of layout.anchors) m.set(a.key, { ...a, what: 'anchor', r: 0.06 });
  for (const v of layout.views) m.set(v.key, { ...v, what: 'view', r: 0.045 });
  for (const x of layout.ring) m.set(x.key, { ...x, what: 'ring', r: 0.05 });
  return m;
}

// opts: { graph, world, background, lib?, rbOpen?, dpr?, label(item) -> text, onOpen(item), onHover(item|null), reduced, onFail(reason) }
export async function globeMount(host, opts) {
  const doc = host.ownerDocument;
  const stage = doc.createElement('div');
  stage.className = 'globe-stage';
  const labels = doc.createElement('div');
  labels.className = 'globe-labels';
  labels.setAttribute('aria-hidden', 'true');
  const tip = doc.createElement('div');
  tip.className = 'globe-tip';
  tip.setAttribute('aria-hidden', 'true');
  tip.hidden = true;
  stage.append(labels, tip); // over the canvas by their z-index (globe.css); the first frame already places the labels
  host.append(stage);
  const labelEls = new Map();
  const data = { version: 1, layout: globeLayout(opts.graph, opts.world), mark: null, ringShown: opts.ringShown !== false };
  const orbit = { ...globeFacing(data.layout), distance: DISTANCE };
  let index = globeIndex(data.layout), cam = globeOrbit(orbit), failed = null;
  const mount = await coreMount(stage, {
    rbOpen: opts.rbOpen, lib: opts.lib, background: opts.background, dpr: opts.dpr, parts: globeParts(), world: opts.world, data,
    camera: { fov: GLOBE_FOV, near: 0.05, far: 50 }, view: cam.matrix, passes: [['fxaa', {}]], quality: 'medium',
    onFail: (reason, error) => { failed = reason; if (opts.onFail) opts.onFail(reason, error); },
    onFrame: (ctx) => placeLabels(ctx),
  });
  if (failed || mount.info.failed) { stage.remove(); return { failed: failed || mount.info.failed, info: mount.info, stop() {} }; }
  const canvas = mount.canvas;
  canvas.tabIndex = 0;
  canvas.setAttribute('role', 'img');
  if (opts.canvasLabel) canvas.setAttribute('aria-label', opts.canvasLabel);
  const ctx = mount.ctx;
  const setView = () => { cam = globeOrbit(orbit); ctx.view.set(cam.matrix); mount.render(); };

  function placeLabels(c) {
    const { w, h } = c.size;
    const seen = new Set();
    for (const a of data.layout.anchors) {
      const p = globeProject(cam, GLOBE_FOV, w, h, a.pos);
      let el = labelEls.get(a.key);
      if (!el) { el = doc.createElement('span'); el.className = 'globe-label'; el.dataset.kind = a.kind; labels.append(el); labelEls.set(a.key, el); }
      el.textContent = opts.label ? opts.label(a) : a.label;
      el.hidden = !p.front || !(p.x >= 0 && p.x <= w && p.y >= 0 && p.y <= h);
      if (!el.hidden) el.style.transform = 'translate(' + Math.round(p.x) + 'px,' + Math.round(p.y) + 'px) translate(-50%,-150%)';
      seen.add(a.key);
    }
    for (const [k, el] of labelEls) if (!seen.has(k)) { el.remove(); labelEls.delete(k); }
  }

  // pointer: a drag turns the globe, a click (moved less than 5 px) opens what is under it, a hover names it
  let down = null, hoverFrame = 0, hovered = null;
  const local = (e) => { const r = canvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  const onDown = (e) => { if (e.button !== 0) return; down = { x: e.clientX, y: e.clientY, yaw: orbit.yaw, pitch: orbit.pitch, moved: false }; canvas.setPointerCapture?.(e.pointerId); };
  const onMove = (e) => {
    if (down) {
      const dx = e.clientX - down.x, dy = e.clientY - down.y;
      if (Math.hypot(dx, dy) > 4) down.moved = true;
      if (down.moved) { orbit.yaw = down.yaw - dx * 0.008; orbit.pitch = Math.max(-PITCH, Math.min(PITCH, down.pitch + dy * 0.008)); setView(); }
      return;
    }
    if (hoverFrame) return;
    const [x, y] = local(e);
    hoverFrame = requestAnimationFrame(() => { hoverFrame = 0; hover(x, y); });
  };
  const onUp = (e) => {
    const d = down; down = null;
    if (!d || d.moved) return;
    const [x, y] = local(e), hit = mount.pick(x, y);
    if (hit && opts.onOpen) opts.onOpen(index.get(hit.item.key) || hit.item);
  };
  const onLeave = () => { hover(-1, -1); };
  const onWheel = (e) => { e.preventDefault(); orbit.distance = Math.max(NEAR, Math.min(FAR, orbit.distance * Math.exp(e.deltaY * 0.0012))); setView(); };
  const onKey = (e) => {
    const step = e.shiftKey ? 0.3 : 0.12;
    if (e.key === 'ArrowLeft') orbit.yaw += step;
    else if (e.key === 'ArrowRight') orbit.yaw -= step;
    else if (e.key === 'ArrowUp') orbit.pitch = Math.min(PITCH, orbit.pitch + step);
    else if (e.key === 'ArrowDown') orbit.pitch = Math.max(-PITCH, orbit.pitch - step);
    else if (e.key === '+' || e.key === '=') orbit.distance = Math.max(NEAR, orbit.distance / 1.15);
    else if (e.key === '-' || e.key === '_') orbit.distance = Math.min(FAR, orbit.distance * 1.15);
    else if (e.key === 'Home') Object.assign(orbit, globeFacing(data.layout), { distance: DISTANCE });
    else return;
    e.preventDefault();
    setView();
  };
  function hover(x, y) {
    const hit = x < 0 ? null : mount.pick(x, y);
    const item = hit ? index.get(hit.item.key) || hit.item : null;
    if ((item && item.key) === (hovered && hovered.key)) return;
    hovered = item;
    canvas.style.cursor = item ? 'pointer' : '';
    tip.hidden = !item;
    if (item) {
      tip.textContent = opts.label ? opts.label(item) : item.label;
      tip.style.transform = 'translate(' + Math.round(x + 12) + 'px,' + Math.round(y + 12) + 'px)';
    }
    if (opts.onHover) opts.onHover(item);
  }
  canvas.addEventListener('pointerdown', onDown);
  canvas.addEventListener('pointermove', onMove);
  canvas.addEventListener('pointerup', onUp);
  canvas.addEventListener('pointerleave', onLeave);
  canvas.addEventListener('wheel', onWheel, { passive: false });
  canvas.addEventListener('keydown', onKey);

  return {
    failed: null, info: mount.info, canvas, mount,
    setGraph(graph, extra = {}) {
      data.layout = globeLayout(graph, opts.world);
      if ('ringShown' in extra) data.ringShown = extra.ringShown !== false;
      index = globeIndex(data.layout);
      if (data.mark && !index.has(data.mark.key)) data.mark = null;
      else if (data.mark) data.mark = index.get(data.mark.key);
      data.version++;
      mount.render();
    },
    // marks an item (the list's focus) and turns the globe so that it faces the camera; null clears the mark
    select(key, turn = true) {
      const item = key ? index.get(key) : null;
      data.mark = item || null;
      data.version++;
      if (item && turn) {
        const p = item.pos, r = Math.hypot(p[0], p[1], p[2]) || 1;
        orbit.yaw = Math.atan2(p[0], p[2]);
        orbit.pitch = Math.max(-PITCH, Math.min(PITCH, Math.asin(Math.max(-1, Math.min(1, p[1] / r)))));
        cam = globeOrbit(orbit); ctx.view.set(cam.matrix);
      }
      mount.render();
      return !!item;
    },
    // where an item is on the canvas now (tests, and the list's «show me»)
    where(key) {
      const item = index.get(key);
      if (!item) return null;
      const p = globeProject(cam, GLOBE_FOV, ctx.size.w, ctx.size.h, item.pos, item.what !== 'ring');
      return { x: p.x, y: p.y, front: p.front };
    },
    layout: () => data.layout,
    orbit: () => ({ ...orbit }),
    stop() {
      if (hoverFrame) cancelAnimationFrame(hoverFrame);
      mount.stop();
      stage.remove();
    },
  };
}

export { GLOBE_KINDS };
