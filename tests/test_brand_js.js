'use strict';
// D384: the startup picture's off switch, without a browser. The page is served with data-intro="off" when the person turned the picture
// off (desmou/api/server.py, document_for) and web/brand.js then plays nothing; every other rule of D378 stays (not under automation, not in
// a separate window, once at load, shorter with «reduce motion»). Not browser or end-to-end acceptance.
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../web/brand.js'), 'utf8');
let checks = 0;
const eq = (a, b, m) => { assert.deepEqual(a, b, m); checks++; };

function load({ intro, hash = '', webdriver = false, reduced = false } = {}) {
  const appended = [], timers = [], listeners = [];
  const node = () => ({ classList: { add() {}, contains: () => false }, setAttribute() {}, append() {}, remove() {}, className: '', dataset: {} });
  const document = { documentElement: { dataset: intro === undefined ? {} : { intro }, append: (n) => appended.push(n) }, createElement: node, querySelectorAll: () => [] };
  const context = vm.createContext({ document, location: { hash }, navigator: { webdriver }, matchMedia: () => ({ matches: reduced }),
    oceanPresentation: () => 'film', oceanFilmMount: () => ({ pause() {}, stop() {} }),
    addEventListener: (t) => listeners.push(t), removeEventListener() {}, setTimeout: (f, ms) => timers.push(ms) });
  vm.runInContext(source, context);
  return { shown: appended.length === 1, timers, listeners, context };
}

// The default: the picture plays until «Είσοδος» (D428), offered once DesMou has loaded or after 9 s at the latest; only a key is listened to.
let p = load();
eq([p.shown, p.timers, p.listeners], [true, [9000], ['keydown']], 'by default the picture plays');
// Off: nothing is added to the page, nothing is listened to, no timer is set.
p = load({ intro: 'off' });
eq([p.shown, p.timers, p.listeners], [false, [], []], 'data-intro="off": no picture, no listener, no timer');
eq(load({ intro: 'on' }).shown, true, 'only the word «off» turns it off');
eq(load({ intro: '' }).shown, true, 'an empty attribute does not');
// The earlier rules (D378) are unchanged.
eq(load({ webdriver: true }).shown, false, 'automation does not show it');
eq(load({ hash: '#native' }).shown, false, 'a separate window does not show it');
eq(load({ hash: '#native:abc' }).shown, false, 'a separate window with its ticket does not show it');
eq(load({ hash: '#abcdef:el' }).shown, true, 'the main window shows it');
eq(load({ reduced: true }).timers, [9000], 'with «reduce motion» the still picture, until «Είσοδος»');
// The function itself: the third argument is optional, so every earlier call reads as before.
const w = p.context.dmIntroWanted;
eq([w('', false), w('', false, undefined), w('', false, 'off'), w('#native', false, undefined), w('', true, undefined)], [true, true, false, false, false], 'dmIntroWanted');
// A deliberate call (force) is not stopped by the switch: it is how a later «show it again» would play it.
p = load({ intro: 'off' });
eq(p.context.dmIntroPlay(true), true, 'a forced call plays');
// D428: «Είσοδος» in Greek on a Greek page; before it a key does nothing, after it Enter lets the person in.
{ const q = load({ hash: '#abcdef:el' }); const c = q.context;
  let stopped = false; c.dmIntroKey({ key: 'Enter', preventDefault() { stopped = true; }, stopPropagation() {} });
  eq(stopped, false, 'before «Είσοδος» a key is not taken');
  eq(c.dmIntroWord(), 'Είσοδος', 'the word in Greek');
  eq(load({ hash: '#abcdef:en' }).context.dmIntroWord(), 'Enter', 'and in English'); }
// D421: the inline mark's ids are renamed per copy, with every reference to them; nothing else in the text changes, and loading the file fetches nothing.
const ids = p.context.dmMarkIds;
eq(ids('<x id="dm-a" fill="url(#dm-a)"/><use href="#dm-a"/><y id="dm-b" stroke="url(#dm-b)"/>', 'm1'),
  '<x id="dm-a-m1" fill="url(#dm-a-m1)"/><use href="#dm-a-m1"/><y id="dm-b-m1" stroke="url(#dm-b-m1)"/>', 'dmMarkIds renames ids and references');
eq(ids('<x class="dm-a" data-id="q"/>', 'm2'), '<x class="dm-a" data-id="q"/>', 'a class or data attribute is not an id');
const icon = fs.readFileSync(path.join(__dirname, '../web/brand/desmou/icon.svg'), 'utf8'), renamed = ids(icon, 'm9');
eq([...renamed.matchAll(/\sid="([^"]+)"/g)].every((m) => m[1].endsWith('-m9')), true, 'every id of icon.svg renamed');
eq([...renamed.matchAll(/url\(#([^)]+)\)/g)].every((m) => m[1].endsWith('-m9')), true, 'every url(#…) of icon.svg follows');
eq(typeof load().context.dmMarkText, 'undefined', 'a let is not on the context'); // loading brand.js calls no fetch (the context has none)
eq(load().context.dmMarkNode(null), null, 'no text, no node');
console.log('test_brand_js: %d checks passed', checks);
