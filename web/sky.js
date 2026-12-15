'use strict';
// The Ibiza panorama backs the default flight and remains available on its own.
// Startup and the interactive drive have independent lifecycles.
// Classic and the legacy procedural scene retain the D390 SVG artwork and motion.
const SKY_DIR = '/brand/desmou/', SKY_STILL = 'hero-miami-still.svg';
const SKY_LAYERS = [['hero-miami-sky.svg', .12], ['hero-miami-city.svg', .45], ['hero-miami-street.svg', 1]];  // the file, how far it moves with the pointer
function skyImage(name, cls) {
  const img = document.createElement('img');
  img.className = cls; img.alt = ''; img.draggable = false; img.decoding = 'async';
  img.setAttribute('aria-hidden', 'true');
  img.src = SKY_DIR + name;
  return img;
}
// The home is drawn again whenever its state changes (eight times while the program starts), and a scene made again each time would restart each time. A scene
// that is let go is kept for a moment; the next hero takes it over (the same elements, already shown), and it is taken down for good if nobody does.
let skyKept = null;
function mountSky(heroNow, isStaticNow, isUsableNow = () => true) {
  if (skyKept && skyKept.alive()) { const kept = skyKept; skyKept = null; return kept.adopt(heroNow, isStaticNow, isUsableNow); }
  let hero = heroNow, isStatic = isStaticNow, isUsable = isUsableNow, detached = false, disposed = false, visible = true, timer = 0, frame = 0, io = null, layers = [], film = null, ocean = null, oceanTried = false;
  let presentation = null, upgradeTimer = 0, generation = 0, flightResume = 0;
  function cancelUpgrade() {
    clearTimeout(upgradeTimer);
    upgradeTimer = 0;
    generation++;
    if (!ocean) oceanTried = false;
  }
  const scene = document.createElement('div');
  scene.className = 'sky-scene';
  scene.classList.toggle('sky-ibiza', ['street', 'poster', 'miami'].includes(oceanPresentation()));
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const bootDeadline = performance.now() + 22000;
  const quiet = () => isStatic() || motion.matches;
  function show() {
    const ibiza = ['street', 'poster', 'miami'].includes(presentation);
    const still = ibiza ? document.createElement('img') : skyImage(SKY_STILL, 'sky-still');
    if (ibiza) {
      still.className = 'sky-still sky-ibiza-photo';
      still.alt = ''; still.draggable = false; still.decoding = 'async';
      still.width = 2048; still.height = 682;
      still.src = OCEAN_DRIVE_MEDIA + 'ibiza-home.webp';
    }
    scene.prepend(still);  // always under the layers, whichever of the two the page got to first (the observer can start the layers before this runs)
    const live = () => { if (!disposed && still.parentNode === scene) hero.classList.add('sky-live'); };
    if (still.complete && still.naturalWidth) live(); else { still.addEventListener('load', live, { once: true }); still.addEventListener('error', () => {
      if (disposed || still.parentNode !== scene) return;
      still.remove();
      if (ibiza) {
        scene.classList.remove('sky-ibiza');
        const fallback = skyImage(SKY_STILL, 'sky-still');
        fallback.addEventListener('load', () => {
          if (!disposed && fallback.parentNode === scene) hero.classList.add('sky-live');
        }, { once: true });
        scene.prepend(fallback);
      }
    }, { once: true }); }
  }
  function stop() {
    if (flightResume && (detached || disposed || presentation !== oceanPresentation())) {
      clearTimeout(flightResume); flightResume = 0;
    }
    cancelUpgrade();
    film?.pause(true);
    if (ocean) ocean.pause(true);
    for (const l of layers) l.remove();
    layers = [];
    scene.style.removeProperty('--px'); scene.style.removeProperty('--py');
  }
  function go() {  // the layers: only while someone can see them
    if (disposed || detached || presentation === null) return;
    if (presentation === 'poster') { film?.pause(true); return; } // static photograph retains the choices menu
    if (quiet() || document.hidden || !visible || document.querySelector('.od-dialog[open]')) { stop(); return; }
    if (flightResume) return;
    if (presentation === 'miami' && !film && !document.getElementById('dm-intro')) {
      film = oceanStreetMount(scene);
    }
    if (presentation === 'miami' && !film) return;
    if (film) { film.pause(!!document.getElementById('dm-intro')); return; }
    // D428: the live Ocean Drive scene (web/ocean.js) where WebGL2 and the card allow it; not while the startup picture plays it already.
    // D433: not under automation (navigator.webdriver), as the startup picture (D378): a software renderer's probe, a few ms either side of
    // its limit, would decide whether a test saw the scene or these layers; the engine has its own test (tools/ocean_e2e.py).
    // Let the layers play during setup. Only the alternate 3D engine requires the installed files.
    if (!oceanTried && typeof oceanMount === 'function' && !navigator.webdriver && oceanWanted(document)) {
      if (document.getElementById('dm-intro')) return;
      oceanTried = true;
      // Show the Classic artwork immediately. Avoid starting an expensive
      // shader build while the user is still cycling through presentations.
      const request = ++generation;
      const wanted = presentation;
      upgradeTimer = setTimeout(() => {
        upgradeTimer = 0;
        const engine = typeof sceneEngineWanted === 'function' && sceneEngineWanted(document);
        (engine ? sceneEngineInstalled() : Promise.resolve(true)).then((ok) => {
          if (!ok || disposed || detached || request !== generation || wanted !== presentation) return;
          if (quiet() || document.hidden || !visible || document.getElementById('dm-intro') || document.querySelector('.od-dialog[open]')) {
            cancelUpgrade();
            return;
          }
          ocean = (engine ? sceneEngineMount : oceanMount)(scene, {
            onReady: () => { if (!disposed && wanted === presentation) scene.classList.add('sky-ocean'); },
            onFail: () => {
              if (disposed || wanted !== presentation) return;
              ocean?.stop?.(); ocean = null; scene.classList.remove('sky-ocean'); go();
            },
          });
          if (ocean) go();
        });
      }, 450);
    }
    if (ocean) { ocean.pause(false); return; }
    if (layers.length) return;
    layers = SKY_LAYERS.map(([name, k]) => {
      const img = skyImage(name, 'sky-layer');
      img.style.setProperty('--k', k);
      const on = () => { if (layers.includes(img)) img.classList.add('on'); };  // fades in over the still picture, which is the same picture, so an early start shows nothing
      // The load event as well as decode(): an SVG that has only a viewBox has no natural size in Firefox, and a decode() that does not answer must not keep the layer out.
      img.addEventListener('load', on, { once: true });
      if (typeof img.decode === 'function') img.decode().then(on, () => {});
      scene.append(img);
      return img;
    });
  }
  function pointer(event) {
    if (quiet() || !layers.length || frame) return;
    const r = hero.getBoundingClientRect(), x = (event.clientX - r.left) / Math.max(r.width, 1) - .5, y = (event.clientY - r.top) / Math.max(r.height, 1) - .5;
    frame = requestAnimationFrame(() => { frame = 0; scene.style.setProperty('--px', x.toFixed(3)); scene.style.setProperty('--py', y.toFixed(3)); });
  }
  function leave() { if (frame) { cancelAnimationFrame(frame); frame = 0; } scene.style.removeProperty('--px'); scene.style.removeProperty('--py'); }
  function init() {
    timer = 0;
    if (disposed) return;
    // Decorative work never contends with the layout and the cache's start, even when the first launch is slow.
    if (!isUsable()) { if (performance.now() < bootDeadline) timer = setTimeout(init, 120); return; }
    const mode = oceanPresentation();
    if (presentation === mode) { go(); return; }
    scene.classList.toggle('sky-ibiza', ['street', 'poster', 'miami'].includes(mode));
    scene.classList.toggle('sky-wide', mode === 'street' || mode === 'miami');
    presentation = mode;
    if (mode === 'film' || mode === 'still') {
      film = oceanFilmMount(scene, {
        still: mode === 'still',
        onReady: () => { if (!disposed) hero.classList.add('sky-live'); },
      });
    } else {
      show();
      if (mode === 'street' || mode === 'poster') film = oceanSirtakiMount(scene, false, () => hero.classList.add('sky-live'));
    }
    go();
  }
  function changePresentation() {
    const next = oceanPresentation();
    if (disposed || detached || presentation === next) return;
    // D496: the two primary choices are one surface; no teardown, lost focus, remount
    // or lost playback position while the user is adjusting the open menu.
    if (film && (presentation === 'street' || presentation === 'poster') &&
        (next === 'street' || next === 'poster')) {
      presentation = next;
      scene.classList.toggle('sky-wide', next === 'street');
      film.refresh();
      go();
      return;
    }
    clearTimeout(timer); timer = 0; leave();
    stop(); film?.stop(); film = null;
    ocean?.stop(); ocean = null; oceanTried = false; presentation = null;
    scene.replaceChildren();
    scene.classList.remove('sky-ocean');
    hero.classList.remove('sky-live');
    hero.querySelector('.ocean-film-credit')?.remove();
    if (['film','still'].includes(oceanPresentation())) hero.append(oceanFilmCredit(document));
    init();
  }
  function observe() {
    if (typeof IntersectionObserver !== 'function') return;
    io = new IntersectionObserver((e) => { visible = e[e.length - 1].isIntersecting; go(); });
    io.observe(hero);
  }
  const wire = () => { hero.addEventListener('pointermove', pointer); hero.addEventListener('pointerleave', leave); observe(); };
  const unwire = () => { hero.removeEventListener('pointermove', pointer); hero.removeEventListener('pointerleave', leave); io?.disconnect(); io = null; };
  hero.prepend(scene);
  wire();
  motion.addEventListener('change', go);
  document.addEventListener('visibilitychange', go);
  document.addEventListener('dm-intro-closed', go);
  document.addEventListener('dm-ocean-settings', changePresentation);
  document.addEventListener('dm-ocean-drive-visibility', go);
  function kill() {
    disposed = true; clearTimeout(timer); if (frame) cancelAnimationFrame(frame); if (ocean) { ocean.stop(); ocean.canvas?.remove(); ocean = null; }
    unwire(); stop(); film?.stop(); scene.remove();
    motion.removeEventListener('change', go); document.removeEventListener('visibilitychange', go); document.removeEventListener('dm-intro-closed', go); document.removeEventListener('dm-ocean-settings', changePresentation);
    document.removeEventListener('dm-ocean-drive-visibility', go);
    if (skyKept === api) skyKept = null;
  }
  const api = {
    refresh: go,
    alive: () => !disposed,
    // The hero is let go (the home is drawn again): the scene waits a moment for the next one.
    dispose() {
      if (disposed || detached) return;
      detached = true; clearTimeout(timer); timer = 0; leave(); unwire(); stop(); scene.remove();
      skyKept = api; clearTimeout(api.keep); api.keep = setTimeout(kill, 2500);
    },
    // The next hero takes the scene over: the same elements, shown at once when they have been shown before.
    adopt(next, nextStatic, nextUsable) {
      clearTimeout(api.keep);
      hero = next; isStatic = nextStatic; isUsable = nextUsable; detached = false;
      hero.prepend(scene);
      if (presentation !== null && presentation !== oceanPresentation()) changePresentation();
      else if (film && presentation === 'street') {
        // A course tab can expose Home for only a frame. Keep the current picture
        // and resume once the retained Home has stayed on screen for a moment.
        flightResume = setTimeout(() => { flightResume = 0; go(); }, 180);
      }
      if (scene.querySelector('.sky-still, .ocean-film-poster')) { hero.classList.add('sky-live'); go(); } else if (!timer) timer = setTimeout(init, 60);
      wire();
      return api;
    },
  };
  timer = setTimeout(init, 60);
  return api;
}
