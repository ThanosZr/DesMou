'use strict';
// D446 (P1): the gate of the scene engine (web/scene/) in the page, beside the current engine (web/ocean.js): the startup picture
// (brand.js) and the hero (sky.js) ask it which engine draws the scene. Loaded before brand.js; it requests nothing by itself.
// D446 (P1): the same scene drawn by the new engine (web/scene/scene.js, on the render backend), where the person chose it (Settings ▸
// Open views ▸ «Μηχανή της σκηνής»: the server writes data-scene-engine="new") and its libraries (/scene-lib/, D440) are installed
// besides the scene's files; the handle is the one of oceanMount, returned at once while the module loads, so the callers stay as they were.
function sceneEngineWanted(doc) { const d = doc?.documentElement?.dataset; return d?.scene === 'on' && d?.sceneEngine === 'new'; }
async function sceneEngineInstalled() {
  try {
    const [lib, files] = await Promise.all([fetch('/scene-lib/', { credentials: 'omit', cache: 'no-store' }).then((r) => r.json()), fetch('/scene-assets/', { credentials: 'omit' }).then((r) => r.json())]);
    return lib?.core === true && files?.installed === true;
  } catch { return false; }
}
function sceneEngineMount(host, opts = {}) {
  if (typeof document === 'undefined' || !host) return null;
  let mount = null, stopped = false;
  const h = { info: { engine: 'scene' }, canvas: null,
    stop() { stopped = true; if (mount) mount.stop(); }, pause(on) { if (mount) mount.pause(on); }, render() { if (mount) mount.render(); },
    tier: () => (mount ? mount.tier() : null), drawn: () => (mount ? mount.drawn() : {}), setQuality(q) { if (mount) mount.setQuality(q); },
    // D449 (P2): the day's hour (null: the drive's) and what lights the scene
    setHour(hr) { if (mount) mount.setHour(hr); }, hour: () => (mount ? mount.hour() : null), lighting: () => (mount ? mount.lighting() : null),
    frames: () => (mount ? mount.frames() : 0),
    // D451 (P3, P4): the final image's layers and their switches, a fixed moment of the drive, the city, the debug overlay
    layers: () => (mount ? mount.layers() : {}), setLayer: (k, on) => (mount ? mount.setLayer(k, on) : false), setDrive(t) { if (mount) mount.setDrive(t); },
    image: () => (mount ? mount.image() : null), city: () => (mount ? mount.city() : null), debugInfo: () => (mount ? mount.debugInfo() : null),
    debug: (on) => (mount ? mount.debug(on) : false) };
  const quality = document.documentElement.dataset.sceneQuality || 'auto';
  import('/scene/scene.js').then(({ sceneMount }) => sceneMount(host, { quality,
    onReady: (info) => { if (stopped) return; h.info = info; if (opts.onReady) opts.onReady(info); },
    onFail: (reason, error) => { if (!stopped && opts.onFail) opts.onFail(reason, error); } }))
    .then((m) => { if (stopped) { m.stop(); return; } mount = m; h.canvas = m.canvas; }, () => { if (!stopped && opts.onFail) opts.onFail('not-installed'); });
  return h;
}
