'use strict';
// Contract test of web/annotations.js without a browser (T007 slice 5, D127; images D133): keys, points,
// reading order, pin numbers, the record value. Not browser or end-to-end acceptance.
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const web = (f) => fs.readFileSync(path.join(__dirname, '../web', f), 'utf8');
const context = vm.createContext({ console, lang: 'el', JSON, Math, Number, Set, Map, Object, Array, String, RegExp, Date, Uint8Array, crypto: require('node:crypto').webcrypto });
vm.runInContext(web('annotations.js'), context);
const run = (code) => vm.runInContext(code, context);
let checks = 0;
const eq = (a, b, m) => { assert.deepEqual(JSON.parse(JSON.stringify(a)), b, m); checks++; };

const B = 'b'.repeat(40), S = 'c'.repeat(64), D = 'doc-' + 'd'.repeat(32);
// Keys: the same rule as desmou.core.annotations.key_of.
eq(run(`[annKey({snapshot:'a', path:'x.pdf', blob:'${B}'}), annKey({file:'${S}', name:'a.pdf'}), annKey({doc:'${D}', pdf:'${S}', name:'m.pdf'}), annKey({path:'x'}), annKey(null), annKey({blob:'XYZ'})]`),
  ['pdf:' + B, 'pdf:' + S, 'pdfdoc:' + D, null, null, null], 'keys by content; no key without one');
const py = fs.readFileSync(path.join(__dirname, '../desmou/core/annotations.py'), 'utf8');
assert.ok(py.includes("KEY = re.compile(r'(?:pdf|img):(?:[0-9a-f]{40}|[0-9a-f]{64})|pdfdoc:doc-[0-9a-f]{32}')"), 'the Python key rule this test mirrors'); checks++;
// T007 slice 7 (D133): images by content (img:), never a compiled document; media from the key.
eq(run(`[annKey({snapshot:'a', path:'x.gif', blob:'${B}'}, 'image'), annKey({file:'${S}', name:'σχήμα.png'}, 'image'), annKey({doc:'${D}', pdf:'${S}', name:'m.pdf'}, 'image'), annKey({blob:'${B}'}, 'video')]`),
  ['img:' + B, 'img:' + S, null, null], 'image keys');
eq(run(`[annMedia('img:${B}'), annMedia('pdf:${B}'), annMedia('pdfdoc:${D}'), annMedia(null)]`), ['image', 'pdf', 'pdf', 'pdf'], 'media of a key');
// A click on a turned image, back into the image's own frame: the inverse of CSS rotate (clockwise).
const turn = (x, y, d) => (d === 90 ? [1 - y, x] : d === 180 ? [1 - x, 1 - y] : d === 270 ? [y, 1 - x] : [x, y]);
for (const d of [0, 90, 180, 270]) for (const [x, y] of [[0.1, 0.2], [0.25, 0.75], [0, 1], [0.5, 0.5]]) {
  const [u, v] = turn(x, y, d);
  eq(run(`annUnrotate(${u}, ${v}, ${d}).map(n => Math.round(n * 1e6) / 1e6)`), [x, y], 'unrotate ' + d + ' of ' + x + ',' + y);
}
eq(run('[annUnrotate(0.8, 0.1, 90), annUnrotate(0.8, 0.1, 450), annUnrotate(0.8, 0.1, -90)]').map((p) => p.map((n) => Math.round(n * 1e6) / 1e6)), [[0.1, 0.2], [0.1, 0.2], [0.9, 0.8]], 'turns modulo 360');
eq(run(`[aw('imgAdd'), aw('imgNone'), aw('imgComments', {n: 3}), aw('overviewAllH', {n: 2}), aw('imgPointClick')]`), ['Προσθήκη στην εικόνα', 'Κανένα σχόλιο στην εικόνα ακόμη.', '3 σχόλια · εικόνα', 'Σχόλια σε PDF και εικόνες (2)', 'Κάνε κλικ στην εικόνα εκεί που ανήκει το σχόλιο.'], 'image labels');
// Points in hundredths of a percent, clamped; integers only (private JSON has no floats).
eq(run('[annPoint(0.5, 0.25), annPoint(-1, 2), annPoint(0.12345, 0.99999)]'), [{ x: 5000, y: 2500 }, { x: 0, y: 10000 }, { x: 1235, y: 10000 }], 'points');
eq(run('Number.isInteger(annPoint(1/3, 2/3).x)'), true, 'integer points');
// Reading order and pin numbers.
const notes = [
  { id: 'a', page: 2, x: null, y: null, created: 5 }, { id: 'b', page: 1, x: 100, y: 9000, created: 1 }, { id: 'c', page: 1, x: 200, y: 1000, created: 9 },
  { id: 'd', page: 1, x: null, y: null, created: 2 }, { id: 'e', page: 1, x: null, y: null, created: 1 },
];
context.notes = notes;
eq(run('annSorted(notes).map(n => n.id)'), ['c', 'b', 'e', 'd', 'a'], 'by page, pinned top to bottom, then by time');
eq(run('annPins(notes, 1)'), [{ id: 'c', n: 1, x: 200, y: 1000 }, { id: 'b', n: 2, x: 100, y: 9000 }], 'pins of page 1 numbered in reading order');
eq(run('annPins(notes, 2)'), [], 'no pins without a point');
eq(run('annPins(notes, 7)'), [], 'an empty page');
// The value sent to the backend.
eq(run(`annValue({file:'${S}', name:'a/b.pdf'}, 'a/b\\\\c.pdf', '', [])`), { ref: { file: S, name: 'a/b.pdf' }, name: 'a_b_c.pdf', course_id: null, notes: [] }, 'name without separators; empty course is null');
eq(run(`annName({file:'${S}', name:'Θέματα.pdf'})`), 'Θέματα.pdf', 'a private file keeps its name');
eq(run(`annName({snapshot:'a', path:'x/y/θέματα.pdf', blob:'${B}'})`), 'θέματα.pdf', 'an exam file: its file name');
eq(run('/^[0-9a-f]{16}$/.test(annNoteId())'), true, 'note ids');
eq(run(`[aw('add', {p: 3}), aw('comments', {n: 2, p: '1, 3'}), aw('badge', {n: 4})]`), ['Προσθήκη στη σελ. 3', '2 σχόλια · σελίδες 1, 3', '💬 4'], 'labels');
assert.ok(!/innerHTML|outerHTML|insertAdjacentHTML|\beval\(|new Function/.test(web('annotations.js')), 'no HTML strings or eval'); checks++;
// Two panels may share a file. Unmounting one releases only its own view.
eq(run(`(()=>{
  globalThis.node = () => ({ setAttribute() {} });
  annLoad = () => Promise.resolve();
  let draws = 0;
  annDraw = () => { draws++; };
  const handlers = new Set();
  const image = { addEventListener(k,f){handlers.add(f);}, removeEventListener(k,f){handlers.delete(f);} };
  const ctx = { image, stage: { append() {} } };
  const t = { ref: { blob: 'b'.repeat(40) } };
  const a = annMount({},t,ctx), b = annMount({},t,{...ctx,media:'image'});
  a.cleanup(); a.cleanup(); a.draw(); b.draw();
  const before = [annViews.size, annViews.has(b), handlers.size, draws];
  b.cleanup();
  return [...before, annViews.size, handlers.size];
})()`), [1,true,1,3,0,0], 'one registration per live view and no further draws after cleanup');
console.log(JSON.stringify({ test_annotations_js: 'passed', checks }));
