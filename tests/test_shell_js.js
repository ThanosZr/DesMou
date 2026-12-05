'use strict';
// Contract test of web/shell.js without a browser (D3b–D3e, G3; USER D318–D324): every symbol has its words in
// Greek and English, the two languages have the same words, the course line, the exam names, and the .xlsx the page
// makes (a valid stored ZIP whose sheet holds every exam). Not browser or end-to-end acceptance (tools/shell_e2e.py).
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path'), zlib = require('node:zlib');
const web = (f) => fs.readFileSync(path.join(__dirname, '../web', f), 'utf8');
const context = vm.createContext({ console, lang: 'el', JSON, Math, Number, Set, Map, WeakMap, Object, Array, String, RegExp, TextEncoder, Uint8Array, Uint32Array });
vm.runInContext(web('navigator.js'), context);
vm.runInContext(web('coursemap.js'), context);
vm.runInContext(web('shell.js'), context);
const run = (code) => vm.runInContext(code, context);
let checks = 0;
const eq = (a, b, m) => { assert.deepEqual(JSON.parse(JSON.stringify(a)), b, m); checks++; };
const ok = (v, m) => { assert.ok(v, m); checks++; };

// Every rail button (the menu of web/index.html) and every symbol «Νέα» adds has a name and one line, in both languages.
const page = web('index.html');
const ids = [...page.split('<nav', 2)[1].split('</nav>', 1)[0].matchAll(/<button id="([a-z]+)"/g)].map((m) => m[1]);
eq(ids.length, 15, 'the rail has its fifteen buttons');
const tips = run('SHELL_TIPS');
for (const id of [...ids, 'menu-more', 'cm-large', 'settings-open', 'lang', 'exit', 'static', 'split', 'k-search', 'k-nav', 'k-inbox',
  'k-me-who', 'k-me-theme', 'k-me-settings', 'k-fav', 'k-folder', 'k-new', 'k-publish', 'k-xlsx']) {
  const t = tips[id];
  ok(t && t.length === 2, 'words for ' + id);
  for (const [name, line] of t) { ok(name && name.trim() && line && line.length > 12 && line.length < 140, `${id}: a name and one line`); }
  ok(t[0][1] !== t[1][1], id + ': Greek and English differ');
}
// The data-tip keys the script sets all have words.
for (const m of web('shell.js').matchAll(/dataset\.tip = '([a-z-]+)'/g)) ok(tips[m[1]], 'data-tip ' + m[1]);
// Both languages have the same words.
const words = run('shellWords');
eq(Object.keys(words.el).sort(), Object.keys(words.en).sort(), 'the same keys in Greek and English');
eq(run('shw("examsWithPapers",{n:14})'), '14 εξεταστικές με θέματα');
run('lang="en"');
eq(run('shw("examsWithPapers",{n:14})'), '14 exam sessions with papers');
run('lang="el"');

// The course line, as drawn: «Κορμός · 4ο εξάμηνο · n εξεταστικές με θέματα».
context.data = { flows: {}, artifacts: [{ course_id: 'c1', year: 2025, period: 'feb' }, { course_id: 'c1', year: 2025, period: 'feb' }, { course_id: 'c1', year: 2024, period: 'jun' }, { course_id: 'x', year: 2024, period: 'jun' }] };
eq(run(`shellCourseLine({id:'c1',map_row:'Κ',semesters:[4]})`), 'Κορμός · 4ο εξάμηνο · 2 εξεταστικές με θέματα');
eq(run(`shellCourseLine({id:'c2',map_row:'Κ',semesters:[3,4]})`), 'Κορμός · 3ο εξάμηνο / 4ο εξάμηνο · χωρίς θέματα ακόμη');
eq(run(`shellExamName({year:2025,month:2,period:'regular'})`), 'Φεβ 2025 · Κανονική');
eq(run(`shellExamName({year:2024,period:'degree'})`), '2024 · Επί πτυχίω');
eq(run(`shellSlug('Σήματα και Συστήματα')`), 'σηματα-και-συστηματα');
eq(run(`shellGroupOpen('fav',false)`), true);
eq(run(`shellGroupOpen('sem4',false)`), false, 'semesters folded until a filter or search');
eq(run(`shellGroupOpen('sem1',false,true)`), true, 'the first semester open');
eq(run(`shellGroupOpen('sem4',true)`), true);
run(`shellFold.set('sem4',false)`);
eq(run(`shellGroupOpen('sem4',true)`), false, 'the person’s own folding wins');

// The .xlsx: a stored ZIP with the five parts of a workbook; every exam a row; text escaped; small groups as «<10».
const r = { course: '3173', exams: [
  { year: 2025, period: 'regular', month: 2, suppressed: false, participants: 17, passed: 10, pass_rate: 10 / 17, mean: 4.912, median: 5, sd: 2.84, exact: true, histogram: [[0, 2], [5, 4]], source: { kind: 'official', date: '2025-03-10', licence: 'CC-BY-4.0' } },
  { year: 2024, period: 'resit', month: 9, suppressed: true, participants: null, source: { kind: 'teacher' } },
] };
const bytes = Buffer.from(run(`Array.from(shellXlsxBytes({title:'Σήματα & <Συστήματα>'}, ${JSON.stringify(r)}))`));
const files = {};
let at = 0;
while (bytes.readUInt32LE(at) === 0x04034b50) {
  const crc = bytes.readUInt32LE(at + 14), size = bytes.readUInt32LE(at + 18), n = bytes.readUInt16LE(at + 26), x = bytes.readUInt16LE(at + 28);
  const name = bytes.slice(at + 30, at + 30 + n).toString('utf8'), data = bytes.slice(at + 30 + n + x, at + 30 + n + x + size);
  eq(bytes.readUInt16LE(at + 8), 0, name + ' stored');
  eq(zlib.crc32 ? zlib.crc32(data) >>> 0 : crc, crc, name + ' CRC-32');
  files[name] = data.toString('utf8');
  at += 30 + n + x + size;
}
eq(Object.keys(files), ['[Content_Types].xml', '_rels/.rels', 'xl/workbook.xml', 'xl/_rels/workbook.xml.rels', 'xl/worksheets/sheet1.xml']);
ok(bytes.readUInt32LE(bytes.length - 22) === 0x06054b50 && bytes.readUInt16LE(bytes.length - 12) === 5, 'the end of the central directory, 5 entries');
const sheet = files['xl/worksheets/sheet1.xml'];
eq((sheet.match(/<row /g) || []).length, 3, 'a header and one row per exam');
ok(sheet.includes('Σήματα &amp; &lt;Συστήματα&gt;'), 'text escaped');
ok(sheet.includes('<c r="F2"><v>17</v></c>') && sheet.includes('<t xml:space="preserve">&lt;10</t>'), 'figures as numbers, small groups as <10');
ok(sheet.includes('0:2 5:4'), 'the distribution in one cell');

console.log(JSON.stringify({ shell_js: 'passed', checks }));
