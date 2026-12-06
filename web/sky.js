'use strict';
// D346 (USER 14:44: «να αλλάξεις αυτό το άσχημο με τα σύνεφα που αργεί να φορτώσει με κάτι πιο ωραίο, ένα animation μεταξύ
// realistic και anime», 14:45: «να φορτώνει με μετάβαση, να μην εμφανίζεται θολά»): the sky of the home page.
//
// Painted once into a few layers (a sky with its sun and stars, two ridges of hills, the campus against the light) and
// moved in front of each other: cumulus clouds of soft cel-shaded blobs (a warm lit side, a cool shadow, a flat base),
// drifting at their own speed, a pointer parallax, motes of light in the air (pollen by day, fireflies at dusk), now
// and then a flock of birds by day and a shooting star at dusk. The light theme is the day, the dark one the hour
// after sunset. No shader, no image, no request: a 2D canvas that is ready in a few milliseconds, so the page never
// waits for it; web/sky.css paints the same sky as a poster at once, and the canvas fades in over it.
function skyRng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }
function skyDusk() {
  const t = document.documentElement.dataset.theme;
  return t === 'dark' || t === 'dim' || t === 'black' || (t !== 'light' && typeof matchMedia === 'function' && matchMedia('(prefers-color-scheme: dark)').matches);
}
const SKY_DAY = { top: '#2a74d6', mid: '#5fb4f2', low: '#b7e2f8', hz: '#ffe8cc', sun: '255,244,214', lit: '255,253,246', shade: '148,176,226',
  far: '128,166,218', mid2: '88,132,194', near: '40,78,142', mote: '255,255,255', haze: '255,236,210' };
const SKY_DUSK = { top: '#080d2b', mid: '#2a2f72', low: '#8a4f95', hz: '#ff9b77', sun: '255,170,118', lit: '255,194,166', shade: '70,60,138',
  far: '120,88,156', mid2: '64,50,112', near: '20,18,50', mote: '255,226,150', haze: '255,150,120' };
function skyLayer(w, h, dpr) {
  const c = document.createElement('canvas');
  c.width = Math.max(1, Math.round(w * dpr)); c.height = Math.max(1, Math.round(h * dpr));
  const x = c.getContext('2d');
  x.scale(dpr, dpr);
  return { c, x };
}
// A ridge: smooth hills from a few sine waves and a little noise, filled from its top colour into the haze at its foot.
function skyRidge(x, w, h, base, amp, seed, colour, haze, dusk) {
  const r = skyRng(seed), ph = [r() * 6, r() * 6, r() * 6], f = [1.1 + r() * .6, 2.6 + r(), 5.3 + r() * 1.4];
  x.beginPath();
  x.moveTo(0, h);
  for (let i = 0; i <= 64; i++) {
    const t = i / 64, y = base - amp * (.55 * Math.sin(t * f[0] * Math.PI + ph[0]) + .3 * Math.sin(t * f[1] * Math.PI + ph[1]) + .15 * Math.sin(t * f[2] * Math.PI + ph[2]) + .5);
    x.lineTo(t * w, y);
  }
  x.lineTo(w, h);
  x.closePath();
  const g = x.createLinearGradient(0, base - amp, 0, h);
  g.addColorStop(0, `rgba(${colour},1)`);
  g.addColorStop(.7, `rgba(${colour},.96)`);
  g.addColorStop(1, `rgba(${haze},${dusk ? .5 : .65})`);
  x.fillStyle = g;
  x.fill();
}
// The campus: blocks of its own height, a clock tower, lit windows at dusk; a silhouette against the sky, on a low ridge.
function skyCampus(x, w, h, base, pal, dusk, seed) {
  const r = skyRng(seed);
  x.fillStyle = `rgb(${pal.near})`;
  x.beginPath();
  x.moveTo(0, h);
  x.lineTo(0, base);
  for (let i = 1; i <= 24; i++) x.lineTo(i / 24 * w, base - 8 - 10 * Math.sin(i * .7 + seed) - r() * 4);
  x.lineTo(w, h);
  x.closePath();
  x.fill();
  const hill = (px) => base - 8 - 10 * Math.sin((px / w) * 24 * .7 + seed) - 2;
  let px = w * .34;
  const end = w * .86, windows = [];
  while (px < end) {
    const bw = 22 + r() * 34, bh = 26 + r() * 54 * (1 - Math.abs((px - w * .6) / w) * 1.4), top = hill(px) - Math.max(18, bh);
    x.fillRect(px, top, bw, hill(px) - top + 14);
    if (r() < .35) { x.beginPath(); x.moveTo(px - 2, top); x.lineTo(px + bw / 2, top - 9 - r() * 6); x.lineTo(px + bw + 2, top); x.closePath(); x.fill(); }
    for (let wy = top + 7; wy < hill(px) - 4; wy += 9) for (let wx = px + 5; wx < px + bw - 5; wx += 8) windows.push([wx, wy, r()]);
    px += bw + 3 + r() * 9;
  }
  const tx = w * .6;
  x.fillRect(tx - 8, hill(tx) - 118, 16, 126);
  x.beginPath(); x.moveTo(tx - 11, hill(tx) - 118); x.lineTo(tx, hill(tx) - 142); x.lineTo(tx + 11, hill(tx) - 118); x.closePath(); x.fill();
  if (dusk) { // a few lit windows, warm; a clock face
    for (const [wx, wy, v] of windows) if (v < .22) { x.fillStyle = `rgba(255,214,140,${.55 + v * 1.4})`; x.fillRect(wx, wy, 3, 4); }
    x.fillStyle = 'rgba(255,226,160,.9)';
    x.beginPath(); x.arc(tx, hill(tx) - 100, 4.2, 0, 7); x.fill();
  }
  // the lawn and its trees in front: round crowns
  x.fillStyle = `rgb(${pal.near})`;
  for (let i = 0; i < 16; i++) { const tx2 = (i + r() * .7) / 16 * w, ty = base + 2 + r() * 8, tr = 9 + r() * 12; x.beginPath(); x.arc(tx2, ty - tr * .6, tr, 0, 7); x.fill(); }
}
// One cumulus: overlapping blobs of shade first, the lit side shifted toward the sun over them, a bright rim, and a flat base.
function skyCloud(pal, w, h, seed, flat) {
  const { c, x } = skyLayer(w, h, 1), r = skyRng(seed), n = flat ? 9 : 13, blobs = [];
  for (let i = 0; i < n; i++) {
    const t = (i + .5 + (r() - .5) * .6) / n, env = Math.sin(Math.PI * t);
    const rad = h * (flat ? .2 + .12 * r() : .22 + .2 * r()) * (.5 + .75 * env);
    const bx = w * (.1 + .8 * t), by = h * (flat ? .66 : .64) - rad * (flat ? .35 : .55) * env + (r() - .5) * h * .06;
    const rr = Math.min(rad, by / 1.5, bx / 1.2, (w - bx) / 1.2); // the lit side is shifted up and left: every blob stays inside the sprite, so no edge shows
    blobs.push({ x: bx, y: by, r: Math.max(4, rr) });
  }
  const paint = (dx, dy, k, stops) => {
    for (const b of blobs) {
      const g = x.createRadialGradient(b.x + dx * b.r, b.y + dy * b.r, b.r * .1, b.x + dx * b.r, b.y + dy * b.r, b.r * k);
      for (const [o, col] of stops) g.addColorStop(o, col);
      x.fillStyle = g;
      x.beginPath(); x.arc(b.x + dx * b.r, b.y + dy * b.r, b.r * k, 0, 7); x.fill();
    }
  };
  paint(0, 0, 1, [[0, `rgba(${pal.shade},.96)`], [.72, `rgba(${pal.shade},.88)`], [1, `rgba(${pal.shade},0)`]]);
  paint(-.16, -.2, .82, [[0, `rgba(${pal.lit},1)`], [.65, `rgba(${pal.lit},.95)`], [1, `rgba(${pal.lit},0)`]]);
  paint(-.3, -.42, .42, [[0, `rgba(${pal.lit},1)`], [1, `rgba(${pal.lit},0)`]]);
  x.globalCompositeOperation = 'destination-out'; // the flat base of a fair-weather cloud
  const base = x.createLinearGradient(0, h * .66, 0, h * .84);
  base.addColorStop(0, 'rgba(0,0,0,0)'); base.addColorStop(1, 'rgba(0,0,0,1)');
  x.fillStyle = base; x.fillRect(0, h * .66, w, h * .34);
  return c;
}
// D346: the home is drawn again whenever its state changes (eight times while the program starts), and a sky made again each time would
// restart its fade each time. A sky that is let go is kept for a moment; the next hero takes it over (the same canvas, already made,
// already shown: no new fade, no new layers), and it is taken down for good if nobody does.
let skyKept = null;
function mountSky(heroNow, isStaticNow, isUsableNow = () => true) {
  if (skyKept && skyKept.alive()) { const kept = skyKept; skyKept = null; return kept.adopt(heroNow, isStaticNow, isUsableNow); }
  let hero = heroNow, isStatic = isStaticNow, isUsable = isUsableNow, detached = false;
  const canvas = document.createElement('canvas');
  canvas.className = 'sky-clouds';
  canvas.setAttribute('aria-hidden', 'true');
  hero.prepend(canvas);
  const ctx = canvas.getContext('2d', { alpha: true });
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  let layers = null, clouds = [], motes = [], stars = [], frame = 0, timer = 0, disposed = false, visible = true, last = 0, t0 = performance.now();
  let px = 0, py = 0, tx = 0, ty = 0, W = 0, H = 0, dpr = 1, observer = null, io = null, theme = null, special = null, nextSpecial = 9000;
  const bootDeadline = performance.now() + 22000;
  const still = () => isStatic() || motion.matches;
  function build() {
    const rect = hero.getBoundingClientRect();
    if (rect.width < 2 || rect.height < 2 || !ctx) return false;
    const dusk = skyDusk(), pal = dusk ? SKY_DUSK : SKY_DAY;
    W = Math.round(rect.width); H = Math.round(rect.height);
    dpr = Math.min(1.5, window.devicePixelRatio || 1, Math.sqrt(850000 / (W * H)));
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    theme = dusk ? 'dusk' : 'day';
    const rnd = skyRng(dusk ? 77 : 31);
    const bg = skyLayer(W, H, dpr), far = skyLayer(W, H, dpr), mid = skyLayer(W, H, dpr), near = skyLayer(W, H, dpr);
    // the sky, the sun and its bloom (a low red sun and stars at dusk)
    const g = bg.x.createLinearGradient(0, 0, 0, H);
    g.addColorStop(0, pal.top); g.addColorStop(.38, pal.mid); g.addColorStop(.72, pal.low); g.addColorStop(1, pal.hz);
    bg.x.fillStyle = g; bg.x.fillRect(0, 0, W, H);
    const sx = dusk ? W * .72 : W * .2, sy = dusk ? H * .66 : H * .2, big = Math.max(W, H) * (dusk ? .75 : .6);
    const glow = bg.x.createRadialGradient(sx, sy, 0, sx, sy, big);
    glow.addColorStop(0, `rgba(${pal.sun},${dusk ? .85 : .95})`); glow.addColorStop(.12, `rgba(${pal.sun},.55)`); glow.addColorStop(.4, `rgba(${pal.sun},.16)`); glow.addColorStop(1, `rgba(${pal.sun},0)`);
    bg.x.fillStyle = glow; bg.x.fillRect(0, 0, W, H);
    bg.x.fillStyle = `rgba(255,255,255,${dusk ? .9 : .98})`; bg.x.beginPath(); bg.x.arc(sx, sy, Math.min(W, H) * (dusk ? .03 : .026), 0, 7); bg.x.fill();
    stars = [];
    if (dusk) for (let i = 0; i < 90; i++) stars.push({ x: rnd() * W, y: rnd() * H * .55, r: .4 + rnd() * 1.1, p: rnd() * 6, s: .6 + rnd() * 1.4 });
    ctxLayers(far, mid, near, pal, dusk);
    layers = { bg: bg.c, far: far.c, mid: mid.c, near: near.c };
    // clouds: far thin ones, middle and near cumulus; each with its own speed and height
    const mk = [];
    const kinds = [['far', 3, .12, .28, 320, 90, true, 3, 6], ['mid', 3, .22, .46, 380, 150, false, 7, 11], ['near', 2, .5, .7, 520, 200, false, 13, 17]];
    for (const [layer, count, y0, y1, cw, ch, flat, s0] of kinds) {
      for (let i = 0; i < count; i++) {
        const k = rnd(), sc = (layer === 'far' ? .85 : layer === 'mid' ? 1 : 1.25) * (W / 1100 + .5) * (.8 + k * .5);
        mk.push({ layer, img: skyCloud(pal, cw, ch, s0 * 10 + i + (dusk ? 3 : 0), flat), x: (i + rnd()) / count * (W + cw * sc) - cw * sc * .5, y: H * (y0 + (y1 - y0) * rnd()) - ch * sc * .5,
          sc, v: (layer === 'far' ? 3.5 : layer === 'mid' ? 6 : 10) * (.75 + rnd() * .5), depth: layer === 'far' ? .25 : layer === 'mid' ? .5 : 1 });
      }
    }
    clouds = mk;
    motes = [];
    for (let i = 0; i < (dusk ? 46 : 34); i++) motes.push({ x: rnd() * W, y: H * (.35 + rnd() * .62), r: .8 + rnd() * 1.9, v: 4 + rnd() * 9, a: rnd() * 6, w: .3 + rnd() * .8, p: rnd() * 6 });
    return true;
  }
  function ctxLayers(far, mid, near, pal, dusk) {
    skyRidge(far.x, W, H, H * .76, H * .2, dusk ? 5 : 2, pal.far, pal.haze, dusk);
    skyRidge(mid.x, W, H, H * .84, H * .16, dusk ? 9 : 4, pal.mid2, pal.haze, dusk);
    skyCampus(near.x, W, H, H * .93, pal, dusk, dusk ? 5 : 8);
  }
  function draw(now) {
    frame = 0;
    if (disposed || detached || !layers || !ctx) return;
    const dt = Math.min(.1, last ? (now - last) / 1000 : .033);
    last = now;
    const pal = theme === 'dusk' ? SKY_DUSK : SKY_DAY, quiet = still();
    if (quiet) { px = py = tx = ty = 0; } else { px += (tx - px) * .1; py += (ty - py) * .1; }
    const time = quiet ? 0 : (now - t0) / 1000;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    const lay = (img, depth) => ctx.drawImage(img, px * depth * 22 - 12, py * depth * 8 - 4, W + 24, H + 8);
    lay(layers.bg, .05);
    for (const s of stars) { ctx.fillStyle = `rgba(255,255,255,${.35 + .5 * Math.abs(Math.sin(time * s.s + s.p))})`; ctx.beginPath(); ctx.arc(s.x, s.y, s.r, 0, 7); ctx.fill(); }
    const cloud = (c, depth) => {
      const wd = c.img.width * c.sc, x = ((c.x + c.v * time) % (W + wd) + (W + wd)) % (W + wd) - wd;
      ctx.drawImage(c.img, x + px * c.depth * 30, c.y + py * c.depth * 8, wd, c.img.height * c.sc);
    };
    for (const c of clouds) if (c.layer === 'far') cloud(c);
    lay(layers.far, .25);
    for (const c of clouds) if (c.layer === 'mid') cloud(c);
    lay(layers.mid, .5);
    for (const c of clouds) if (c.layer === 'near') cloud(c);
    lay(layers.near, 1);
    // motes: pollen by day, fireflies at dusk (they pulse)
    for (const m of motes) {
      const mx = ((m.x + m.v * time * .6 + Math.sin(time * m.w + m.p) * 14) % (W + 20) + W + 20) % (W + 20) - 10, my = m.y + Math.sin(time * m.w * 1.3 + m.a) * 12 - ((time * m.v * .12) % 16);
      const a = theme === 'dusk' ? .25 + .65 * Math.max(0, Math.sin(time * m.w * 2.1 + m.p)) : .55;
      const g = ctx.createRadialGradient(mx, my, 0, mx, my, m.r * 4);
      g.addColorStop(0, `rgba(${pal.mote},${a})`); g.addColorStop(1, `rgba(${pal.mote},0)`);
      ctx.fillStyle = g; ctx.beginPath(); ctx.arc(mx, my, m.r * 4, 0, 7); ctx.fill();
    }
    // now and then: a flock of birds (day), a shooting star (dusk)
    if (!quiet) {
      if (!special && time * 1000 > nextSpecial) { special = { t: time, kind: theme === 'dusk' ? 'star' : 'birds', y: H * (.14 + Math.random() * .22) }; nextSpecial = time * 1000 + 14000 + Math.random() * 12000; }
      if (special) {
        const k = (time - special.t) / (special.kind === 'star' ? 1.1 : 14);
        if (k > 1) special = null;
        else if (special.kind === 'star') {
          const x0 = W * (.55 + .3 * k), y0 = special.y + H * .3 * k;
          const g = ctx.createLinearGradient(x0, y0, x0 + 90, y0 - 50);
          g.addColorStop(0, 'rgba(255,255,255,' + (1 - k) + ')'); g.addColorStop(1, 'rgba(255,255,255,0)');
          ctx.strokeStyle = g; ctx.lineWidth = 1.6; ctx.beginPath(); ctx.moveTo(x0, y0); ctx.lineTo(x0 + 90, y0 - 50); ctx.stroke();
        } else {
          ctx.strokeStyle = 'rgba(40,64,110,.7)'; ctx.lineWidth = 1.3; ctx.lineCap = 'round';
          for (let i = 0; i < 5; i++) {
            const bx = -40 + (W + 80) * k - i * 22, by = special.y + Math.abs(i - 2) * 9 + Math.sin(time * 3 + i) * 3, flap = Math.sin(time * 9 + i * 1.3) * 3.2;
            ctx.beginPath(); ctx.moveTo(bx - 6, by - flap); ctx.quadraticCurveTo(bx - 2, by - 3 - flap * .4, bx, by); ctx.quadraticCurveTo(bx + 2, by - 3 - flap * .4, bx + 6, by - flap); ctx.stroke();
          }
        }
      }
    }
    if (!canvas.dataset.rendered) { canvas.dataset.rendered = 'true'; hero.classList.add('sky-live'); } // the fade-in begins with the first picture
    schedule();
  }
  function schedule() {
    if (frame || disposed || detached || document.hidden || !visible || !layers) return;
    const moving = !still() || Math.abs(tx - px) + Math.abs(ty - py) > .002;
    if (!moving && canvas.dataset.rendered) return; // a still page draws its picture once
    frame = requestAnimationFrame((now) => { if (!still() && now - last < 33) { frame = 0; schedule(); return; } draw(now); });
  }
  function redraw() { last = 0; if (frame) { cancelAnimationFrame(frame); frame = 0; } if (layers) { frame = requestAnimationFrame(draw); } }
  function rebuild() { if (disposed) return; if (build()) redraw(); }
  function pointer(event) {
    if (still()) return;
    const r = hero.getBoundingClientRect();
    tx = (event.clientX - r.left - r.width / 2) / Math.max(r.width, 1);
    ty = (event.clientY - r.top - r.height / 2) / Math.max(r.height, 1);
    schedule();
  }
  function leave() { tx = ty = 0; schedule(); }
  function visibility() { if (document.hidden && frame) { cancelAnimationFrame(frame); frame = 0; } else schedule(); }
  function theming() { if (layers && theme !== (skyDusk() ? 'dusk' : 'day')) rebuild(); }
  function init() {
    timer = 0;
    if (disposed) return;
    // Decorative work never contends with the layout and the cache's start, even when the first launch is slow.
    if (!isUsable()) { if (performance.now() < bootDeadline) timer = setTimeout(init, 120); return; }
    try {
      if (!build()) { timer = setTimeout(init, 120); return; }
      observe();
      redraw();
    } catch { canvas.remove(); hero.classList.remove('sky-live'); }
  }
  function observe() {
    observer = new ResizeObserver(() => { const r = hero.getBoundingClientRect(); if (Math.round(r.width) === W && Math.round(r.height) === H) return; clearTimeout(rebuild.timer); rebuild.timer = setTimeout(rebuild, 120); });
    observer.observe(hero);
    if (typeof IntersectionObserver === 'function') { io = new IntersectionObserver((e) => { visible = e[e.length - 1].isIntersecting; if (visible) schedule(); }); io.observe(hero); }
  }
  function wire() { hero.addEventListener('pointermove', pointer); hero.addEventListener('pointerleave', leave); }
  function unwire() {
    hero.removeEventListener('pointermove', pointer); hero.removeEventListener('pointerleave', leave);
    observer?.disconnect(); io?.disconnect(); observer = io = null; clearTimeout(rebuild.timer);
  }
  const themeWatch = typeof MutationObserver === 'function' ? new MutationObserver(theming) : null;
  themeWatch?.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  const dark = matchMedia('(prefers-color-scheme: dark)');
  wire();
  motion.addEventListener('change', redraw);
  dark.addEventListener('change', theming);
  document.addEventListener('visibilitychange', visibility);
  function kill() {
    disposed = true; clearTimeout(timer); clearTimeout(rebuild.timer);
    if (frame) cancelAnimationFrame(frame);
    unwire(); themeWatch?.disconnect();
    motion.removeEventListener('change', redraw); dark.removeEventListener('change', theming); document.removeEventListener('visibilitychange', visibility);
    canvas.remove(); layers = null; clouds = []; motes = [];
    if (skyKept === api) skyKept = null;
  }
  const api = {
    refresh: redraw,
    alive: () => !disposed,
    // The hero is let go (the home is drawn again): the sky waits a moment for the next one.
    dispose() {
      if (disposed || detached) return;
      detached = true; clearTimeout(timer); timer = 0; if (frame) { cancelAnimationFrame(frame); frame = 0; }
      unwire(); canvas.remove();
      skyKept = api; clearTimeout(api.keep); api.keep = setTimeout(kill, 2500);
    },
    // The next hero takes the sky over: the same canvas, shown at once when it has been shown before.
    adopt(next, nextStatic, nextUsable) {
      clearTimeout(api.keep);
      hero = next; isStatic = nextStatic; isUsable = nextUsable; detached = false;
      hero.prepend(canvas);
      if (canvas.dataset.rendered) hero.classList.add('sky-live');
      wire();
      if (layers) { observe(); theming(); redraw(); } else if (!timer) timer = setTimeout(init, 60);
      return api;
    },
  };
  timer = setTimeout(init, 60);
  return api;
}
