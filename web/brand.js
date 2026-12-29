'use strict';
// D378: the startup mark of DesMou (web/brand/desmou/intro.svg, docs/DESMOU_BRAND_GUIDE.md): silent, one-shot, about 1.8 seconds, a picture over the page that takes no
// input and is no part of the page for a keyboard or a screen reader. It never waits for anything and nothing waits for it: the application starts as usual underneath,
// the first key, click, touch or wheel ends it, and in any case it is gone after DM_INTRO_LIMIT. With «reduce motion» it is the still logo for a moment, no motion at all.
// Separate windows (#native) and automation (navigator.webdriver) do not show it, and it is played once, when the page is loaded: never again on navigation, on a message
// or on a change of theme. D384: the person can turn it off (Settings ▸ Open views); the server then writes data-intro="off" on the page's <html> (desmou/api/server.py,
// document_for), so the choice is known at the first line of this file, before any setting is fetched.
// D428 (USER 15:44): it now plays until the person presses «Είσοδος», which shows when DesMou has loaded (or after DM_INTRO_READY at the latest);
// behind the mark, the live Ocean Drive scene (web/ocean.js) where WebGL2 and the card allow it, else the picture of D390.
const DM_INTRO_READY = 9000, DM_INTRO_FADE = 350, DM_BRAND = '/brand/desmou/';
let dmIntroOcean = null, dmIntroFilm = null, dmIntroPoll = 0;
// The platform's current orientation (USER 14:14: «ECE NTUA ... όχι στο logo αλλά στον τρέχοντα προσανατολισμό της πλατφόρμας»): the department the catalogue, the courses and the
// community are about. It is its own line under the mark and a chip in the header, never a part of the logo files; one place to change when the platform is oriented to another
// school. It says what the platform is about, not that the School is behind it (D298: no claim of an official tie).
const DM_ORIENTATION = {
  id: 'ntua-ece', short: 'ECE NTUA',
  name: { el: 'Σχολή Ηλεκτρολόγων Μηχανικών και Μηχανικών Υπολογιστών ΕΜΠ', en: 'School of Electrical and Computer Engineering, NTUA' },
  note: { el: 'Προσανατολισμός της πλατφόρμας · ανεπίσημο', en: 'Platform orientation · unofficial' },
};
let dmIntro = null;
function dmOrientTitle(lang) { const k = lang === 'el' ? 'el' : 'en'; return DM_ORIENTATION.note[k] + ': ' + DM_ORIENTATION.name[k]; }
function dmOrientApply(lang) {
  for (const el of document.querySelectorAll('.dm-orient')) { el.textContent = DM_ORIENTATION.short; el.title = dmOrientTitle(lang); el.dataset.orient = DM_ORIENTATION.id; }
}
function dmOrientNode(lang) { const el = document.createElement('span'); el.className = 'dm-orient'; el.textContent = DM_ORIENTATION.short; el.title = dmOrientTitle(lang); el.dataset.orient = DM_ORIENTATION.id; return el; }
function dmIntroWanted(hash, webdriver, off) { return !webdriver && off !== 'off' && String(hash || '').slice(1).split(':')[0] !== 'native'; }
function dmIntroReduced() { try { return matchMedia('(prefers-reduced-motion: reduce)').matches; } catch { return false; } }
function dmIntroEnd() {
  const box = dmIntro;
  if (!box || box.classList.contains('dm-out')) return;
  removeEventListener('keydown', dmIntroKey, true);
  if (dmIntroPoll) clearInterval(dmIntroPoll);
  if (dmIntroOcean) { dmIntroOcean.stop(); dmIntroOcean = null; }
  box.classList.add('dm-out');
  dmIntroFilm?.pause(true);
  setTimeout(() => {
    dmIntroFilm?.stop(); dmIntroFilm = null;
    box.remove();
    if (dmIntro === box) dmIntro = null;
    document.dispatchEvent(new Event('dm-intro-closed'));
  }, dmIntroReduced() ? 0 : DM_INTRO_FADE);
}
function dmIntroPlay(force) {
  if (dmIntro || !(force || dmIntroWanted(location.hash, navigator.webdriver, document.documentElement.dataset.intro))) return false;
  const still = dmIntroReduced(), box = document.createElement('div'), img = document.createElement('img');
  box.id = 'dm-intro';
  box.setAttribute('aria-hidden', 'true');
  img.alt = '';
  img.className = 'dm-logo';
  img.src = DM_BRAND + (still ? 'logo-dark.svg' : 'intro.svg');
  // Miami Beach at dusk behind the mark (USER 14:14): a picture of its own, in the identity's colours, that plays with the same clock as the mark. Then the orientation, as text.
  const scene = document.createElement('img'), stack = document.createElement('div'), line = document.createElement('div');
  scene.className = 'dm-scene';
  scene.alt = '';
  scene.src = oceanPresentation() === 'poster' && !legacyIbiza() ? OCEAN_DRIVE_MEDIA + 'nephele.webp' : DM_BRAND + (still ? 'scene-miami-still.svg' : 'scene-miami.svg');  // an <img> does not see «reduce motion»: the still one has no motion at all
  stack.className = 'dm-stack';
  line.className = 'dm-orient-line';
  line.textContent = DM_ORIENTATION.short;
  stack.append(img, line);
  box.append(scene, stack);
  document.documentElement.append(box);
  dmIntro = box;
  // D428: the live scene behind the mark; the picture stays under it if WebGL2 is missing or the card is too slow
  // D435: and until the scene's first frame (its programs build in the background), so the picture is never replaced by an empty canvas
  // Classic can draw its first frame with procedural materials while optional textures load.
  const mode = oceanPresentation();
  if (mode === 'film' || mode === 'still') {
    dmIntroFilm = oceanFilmMount(box, { still: still || mode === 'still', onReady: () => box.classList.add('dm-film-ready') });
    dmIntroFilm.pause(false);
  }
  if (mode === 'street' || mode === 'poster') {
    dmIntroFilm = oceanFlightMount(box, true, () => box.classList.add('dm-film-ready'));
    dmIntroFilm.pause(false);
  }
  if (!still && mode === 'miami') {
    dmIntroOcean = oceanStreetMount(box, {
      onReady: () => box.classList.add('dm-live'),
      onFallback: () => box.classList.remove('dm-live'),
    });
  }
  const engine = typeof sceneEngineWanted === 'function' && sceneEngineWanted(document); // D446: the new engine, where chosen
  if (!still && (mode === 'classic' || engine) && typeof oceanMount === 'function') (engine ? sceneEngineInstalled() : Promise.resolve(true)).then((ok) => {
    if (!ok || dmIntro !== box || box.classList.contains('dm-out')) return;
    const o = (engine ? sceneEngineMount : oceanMount)(box, { onReady: () => { if (dmIntroOcean === o) box.classList.add('dm-live'); },
      onFail: () => { box.classList.remove('dm-live'); if (dmIntroOcean === o) dmIntroOcean = null; } });
    if (o) dmIntroOcean = o;
  });
  addEventListener('keydown', dmIntroKey, true);
  // «Είσοδος» once DesMou has loaded (its settings and its catalogue's state), or after DM_INTRO_READY whatever happens
  if (typeof setInterval === 'function') dmIntroPoll = setInterval(() => { if (dmIntroLoaded()) dmIntroReady(); }, 250);
  setTimeout(dmIntroReady, DM_INTRO_READY);
  return true;
}
function dmIntroLoaded() { try { return typeof settingsLoaded !== 'undefined' && settingsLoaded === true && !!document.getElementById('state')?.textContent; } catch { return false; } }
function dmIntroWord() { return String(location.hash || '').endsWith(':el') || (typeof lang === 'string' && lang === 'el') ? 'Είσοδος' : 'Enter'; }
function dmIntroReady() {
  const box = dmIntro;
  if (!box || box.classList.contains('dm-out') || box.querySelector('.dm-enter')) return;
  if (dmIntroPoll) { clearInterval(dmIntroPoll); dmIntroPoll = 0; }
  const b = document.createElement('button');
  b.type = 'button'; b.className = 'dm-enter'; b.textContent = dmIntroWord();
  b.addEventListener('click', dmIntroEnd);
  box.removeAttribute('aria-hidden'); box.setAttribute('role', 'dialog'); box.setAttribute('aria-label', 'DesMou');
  box.classList.add('dm-ready'); box.append(b);
  if (!box.classList.contains('ff-playing')) try { b.focus({ preventScroll: true }); } catch { /* an old engine */ }
}
// Before «Είσοδος» a key does nothing to the page underneath (it is still loading); after it, Enter, Space or Escape lets the person in.
function dmIntroKey(e) {
  if (!dmIntro || dmIntro.classList.contains('dm-out')) return;
  if (!dmIntro.classList.contains('dm-ready')) return;
  if (e.key === 'Escape' && dmIntroFilm?.collapse?.()) { e.preventDefault(); e.stopPropagation(); return; }
  if (e.target?.closest?.('.flight-tools, .flight-stop, .ff-video') && e.key !== 'Escape' && e.key !== 'Tab') return;
  if (e.key === 'Tab') {
    const buttons = [...dmIntro.querySelectorAll('button, a[href], video[controls]')].filter(b => !b.disabled && b.getClientRects().length && getComputedStyle(b).visibility !== 'hidden');
    const at = buttons.indexOf(document.activeElement);
    e.preventDefault();
    buttons[(at + (e.shiftKey ? -1 : 1) + buttons.length) % buttons.length]?.focus();
    return;
  }
  if (e.key === 'Enter' || e.key === ' ' || e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); dmIntroEnd(); }
}
// The name as the pictures of the identity: the dark one is shown in a dark theme (web/brand.css). `alt` is read once, from the light one.
function dmWordmark(cls) {
  const wrap = document.createElement('span');
  wrap.className = cls || 'dm-wordmark';
  for (const [kind, alt] of [['light', 'DesMou'], ['dark', '']]) {
    const img = document.createElement('img');
    img.className = 'dm-word dm-word-' + kind;
    img.src = DM_BRAND + 'wordmark-' + kind + '.svg';
    img.alt = alt;
    img.width = 122;
    img.height = 30;
    wrap.append(img);
  }
  return wrap;
}
dmIntroPlay(false);

// D421 (USER 09/12/2026 22:21: the logo «advanced διαδραστικό … αλλά και διακριτικό», «το ίδιο παντού»): the mark of tools/brand_mark.py, the same file as the
// window's icon, is put inline where the page shows it (the header and the rail's home tile), so it can answer: under the pointer a pulse of light runs along
// the circuit and a soft light follows the pointer; while DesMou is working (a job that can be cancelled) the pulse runs slowly. The rules are in the file
// itself (scoped to .dm-mark) and none of them moves with «reduce motion». Its ids are renamed per copy, so two copies never share a gradient. Until the file
// is read (one request to this page's own server) the picture stays; if it cannot be read, the picture stays for good.
let dmMarkText = null, dmMarkSerial = 0, dmMarkWatch = null;
function dmMarkSource() {
  if (!dmMarkText) dmMarkText = fetch(DM_BRAND + 'icon.svg').then((r) => (r.ok ? r.text() : null)).catch(() => null);
  return dmMarkText;
}
// Pure: the file's text with every id it defines renamed to id-suffix, and every reference to one of them (url(#…), href="#…") with it.
function dmMarkIds(text, suffix) {
  const ids = [...String(text).matchAll(/\sid="([A-Za-z][\w-]*)"/g)].map((m) => m[1]);
  let out = String(text);
  for (const id of ids) out = out.split('id="' + id + '"').join('id="' + id + '-' + suffix + '"').split('url(#' + id + ')').join('url(#' + id + '-' + suffix + ')').split('href="#' + id + '"').join('href="#' + id + '-' + suffix + '"');
  return out;
}
// The inline copy, or null: only an <svg> root is accepted, and nothing in it that runs or reaches outside (a script, a foreign object, an event attribute, an outside link).
function dmMarkNode(text, doc) {
  if (typeof text !== 'string' || !text.includes('<svg') || typeof DOMParser !== 'function') return null;
  const parsed = new DOMParser().parseFromString(dmMarkIds(text, 'm' + ++dmMarkSerial), 'image/svg+xml'), svg = parsed.documentElement;
  if (!svg || svg.localName !== 'svg' || parsed.querySelector('parsererror')) return null;
  for (const el of svg.querySelectorAll('script,style,foreignObject,title,desc,a')) el.remove(); // the page's own policy refuses an inline style; the rules are in brand.css
  for (const el of [svg, ...svg.querySelectorAll('*')]) for (const a of [...el.attributes]) if (/^on/i.test(a.name) || (/href$/i.test(a.name) && !a.value.startsWith('#'))) el.removeAttribute(a.name);
  svg.removeAttribute('role');
  svg.removeAttribute('aria-labelledby');
  svg.setAttribute('aria-hidden', 'true');
  svg.setAttribute('focusable', 'false');
  return (doc || document).importNode(svg, true);
}
function dmMarkPointer(e) {
  const svg = e.currentTarget, r = svg.getBoundingClientRect();
  if (!r.width || !r.height) return;
  svg.style.setProperty('--dm-x', Math.round(((e.clientX - r.left) / r.width - 0.5) * 70) + 'px');
  svg.style.setProperty('--dm-y', Math.round(((e.clientY - r.top) / r.height - 0.5) * 70) + 'px');
  svg.style.setProperty('--dm-o', '1');
}
function dmMarkLeave(e) { e.currentTarget.style.setProperty('--dm-o', '0'); }
// The picture <img> of the mark is replaced by its inline copy, with the same classes and size; data-src keeps the file's address.
function dmMarkUpgrade(img) {
  if (!img || img.localName !== 'img' || img.dataset.dmMark) return Promise.resolve(null);
  img.dataset.dmMark = 'pending';
  const src = img.getAttribute('src') || DM_BRAND + 'icon.svg';
  return dmMarkSource().then((text) => {
    const svg = img.isConnected ? dmMarkNode(text, img.ownerDocument) : null;
    if (!svg) { img.dataset.dmMark = 'picture'; return null; }
    svg.setAttribute('class', (img.getAttribute('class') || '') + ' dm-mark dm-live');
    svg.setAttribute('width', img.getAttribute('width') || '36');
    svg.setAttribute('height', img.getAttribute('height') || '36');
    svg.dataset.src = src;
    svg.dataset.dmMark = 'inline';
    svg.addEventListener('pointermove', dmMarkPointer);
    svg.addEventListener('pointerleave', dmMarkLeave);
    img.replaceWith(svg);
    dmMarkBusy();
    return svg;
  });
}
// DesMou is working while the rail's «Cancel» can be pressed (a running job); the marks then carry .dm-busy.
function dmMarkBusy() {
  const cancel = document.getElementById('cancel'), on = !!cancel && !cancel.disabled;
  for (const svg of document.querySelectorAll('svg.dm-mark.dm-live')) svg.classList.toggle('dm-busy', on);
  return on;
}
function dmMarkInstall() {
  for (const img of document.querySelectorAll('header .brand-k img.mk,#home img.k-home-mark')) dmMarkUpgrade(img);
  const cancel = document.getElementById('cancel');
  if (cancel && !dmMarkWatch && typeof MutationObserver === 'function') {
    dmMarkWatch = new MutationObserver(dmMarkBusy);
    dmMarkWatch.observe(cancel, { attributes: true, attributeFilter: ['disabled'] });
  }
}
