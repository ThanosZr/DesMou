'use strict';
// D378: the startup mark of DesMou (web/brand/desmou/intro.svg, docs/DESMOU_BRAND_GUIDE.md): silent, one-shot, about 1.8 seconds, a picture over the page that takes no
// input and is no part of the page for a keyboard or a screen reader. It never waits for anything and nothing waits for it: the application starts as usual underneath,
// the first key, click, touch or wheel ends it, and in any case it is gone after DM_INTRO_LIMIT. With «reduce motion» it is the still logo for a moment, no motion at all.
// Separate windows (#native) and automation (navigator.webdriver) do not show it, and it is played once, when the page is loaded: never again on navigation, on a message
// or on a change of theme. D384: the person can turn it off (Settings ▸ Open views); the server then writes data-intro="off" on the page's <html> (desmou/api/server.py,
// document_for), so the choice is known at the first line of this file, before any setting is fetched.
const DM_INTRO_LIMIT = 2200, DM_INTRO_STILL = 800, DM_INTRO_FADE = 350, DM_BRAND = '/brand/desmou/';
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
  for (const t of ['keydown', 'pointerdown', 'wheel', 'touchstart']) removeEventListener(t, dmIntroEnd, true);
  box.classList.add('dm-out');
  setTimeout(() => { box.remove(); if (dmIntro === box) dmIntro = null; }, dmIntroReduced() ? 0 : DM_INTRO_FADE);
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
  scene.src = DM_BRAND + (still ? 'scene-miami-still.svg' : 'scene-miami.svg');  // an <img> does not see «reduce motion»: the still one has no motion at all
  stack.className = 'dm-stack';
  line.className = 'dm-orient-line';
  line.textContent = DM_ORIENTATION.short;
  stack.append(img, line);
  box.append(scene, stack);
  document.documentElement.append(box);
  dmIntro = box;
  for (const t of ['keydown', 'pointerdown', 'wheel', 'touchstart']) addEventListener(t, dmIntroEnd, { capture: true, passive: true });
  setTimeout(dmIntroEnd, still ? DM_INTRO_STILL : DM_INTRO_LIMIT);
  return true;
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
