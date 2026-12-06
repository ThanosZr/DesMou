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
  'k-me-who', 'k-me-theme', 'k-me-settings', 'k-fav', 'k-folder', 'k-new', 'k-publish', 'k-xlsx', 'k-map']) {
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

// D5: the connection cards. What each kind of anchor shows is built from what the page already holds (stubs stand in for the
// other scripts); an id the page does not know shows no card.
run(`var calls = [], connected = true, childNonce = '';
  function viewerOpen(r) { calls.push(['viewer', r.name]); } function docsCreate(f, t, o) { calls.push(['create', o.course, o.exam]); }
  function docsOpenEditor(id) { calls.push(['editor', id]); } function chatOpen(id) { calls.push(['chat', id]); } function chatCourseChannel(id) { return id === 'c1' ? 'course:1' : null; } function chatSelect(id) { calls.push(['select', id]); }
  function chatJump(id) { calls.push(['jump', id]); } function dsw(k) { return k === 'f_markdown' ? 'Markdown' : k; }`);
context.data = { snapshot: 's1', flows: {}, courses: [{ id: 'c1', title: 'Σήματα και Συστήματα', map_row: 'Κ', semesters: [4] }],
  artifacts: [{ course_id: 'c1', year: 2025, period: 'feb', raw_period: 'Φεβρουάριος', path: 'c1/2025/feb/θέματα.pdf', blob: 'b1' },
    { course_id: 'c1', year: 2025, period: 'feb', raw_period: 'Φεβρουάριος', path: 'c1/2025/feb/λύσεις.pdf', blob: 'b2' },
    { course_id: 'c1', year: 2024, period: 'jun', raw_period: 'Ιούνιος', path: 'c1/2024/jun/θέματα.pdf', blob: 'b3' }],
  exams: [{ course_id: 'c1', year: 2025, period: 'feb', raw_period: 'Φεβρουάριος', date: '2025-02-10', time: '09:00' }], folders: [] };
context.docsList = { documents: [{ id: 'd1', title: 'Λύση Φεβ 2025', course_id: 'c1', year: 2025, period: 'feb', format: 'markdown' }, { id: 'd2', title: 'Σημειώσεις', course_id: 'c1', year: '', period: '', format: 'markdown' }] };
const labels = (spec) => spec.links.map((l) => l[0]);
const course = JSON.parse(JSON.stringify(run(`shellCardSpec('course', 'c1')`)));
eq([course.title, course.side, course.facts.length], ['Σήματα και Συστήματα', 'aside', 3], 'the course card');
eq(labels(course).length, 4, 'a course: exams, chat, statistics, Forum');
const exam = run(`shellCardSpec('exam', 'c1\\n2025\\nfeb')`);
eq([exam.title, exam.line, exam.side], ['Φεβρουάριος 2025', 'Σήματα και Συστήματα', 'below'], 'an exam session’s card');
eq(JSON.parse(JSON.stringify(exam.facts)), ['📄 2 θέματα', '✎ 1 δικά σου', '📅 2025-02-10 09:00'], 'papers, own solutions, the date');
eq(labels(exam), ['📄 θέματα.pdf', '📄 λύσεις.pdf', '✍️ Νέα λύση εδώ', '💬 #σηματα-και-συστηματα', '📊 Στατιστικά'], 'its papers, a new solution here, the chat and the statistics');
eq(run(`(() => { calls.length = 0; const s = shellCardSpec('exam', 'c1\\n2025\\nfeb'); s.links[0][1](); s.links[2][1](); s.links[3][1](); return calls; })()`),
  [['viewer', 'θέματα.pdf'], ['create', 'c1', '2025\nfeb'], ['chat', 'c1']], 'each link does what it says');
eq(run(`(() => { connected = false; const s = shellCardSpec('exam', 'c1\\n2024\\njun'); connected = true; return [s.title, s.facts.length, s.links.length]; })()`), ['Ιούνιος 2024', 2, 3],
  'without a connection there is no new solution; no date shows no date');
eq(run(`(() => { const s = shellCardSpec('exam', 'c1\\n?\\nfeb'); return s.title; })()`), 'feb άγνωστο έτος', 'an unknown year is said so');
eq(run(`[shellDocIn(docsList.documents[0], '2025', 'feb'), shellDocIn(docsList.documents[0], '2025', 'jun'), shellDocIn(docsList.documents[1], '', ''), shellDocIn(docsList.documents[1], '?', 'feb')]`), [true, false, false, false], 'a document is in the exam session of its year and period, none without them');
const own = run(`shellCardSpec('solution', 'd1')`);
context.data.courses.push({ id: 'c9', title: 'Χωρίς κανάλι', map_row: 'Κ', semesters: [] });
eq(labels(run(`shellCardSpec('course', 'c9')`)).filter((l) => l.startsWith('💬')), [], 'a course with no channel of the chat has no link to it');
eq(labels(run(`shellCardSpec('exam', 'c9\\n2025\\nfeb')`)).filter((l) => l.startsWith('💬')), [], 'nor has its exam session');
context.data.courses.pop();
eq([own.title, own.line, JSON.parse(JSON.stringify(own.facts))], ['Λύση Φεβ 2025', 'Σήματα και Συστήματα · Φεβρουάριος 2025', ['Δικό σου · σε αυτόν τον υπολογιστή', 'Markdown']], 'a solution of one’s own');
eq(labels(own), ['✎ Άνοιγμα στον editor', '📄 θέματα.pdf', '📚 Το μάθημα', '💬 #σηματα-και-συστηματα'], 'its editor, its paper, its course and chat');
eq(labels(run(`shellCardSpec('solution', 'd2')`)), ['✎ Άνοιγμα στον editor', '📚 Το μάθημα', '💬 #σηματα-και-συστηματα'], 'a note with no exam has no paper');
for (const [k, id] of [['course', 'nope'], ['exam', 'nope\n2025\nfeb'], ['solution', 'nope'], ['channel', 'ch:x'], ['person', 'a'.repeat(32)], ['unknown', 'c1']]) eq(run(`shellCardSpec(${JSON.stringify(k)}, ${JSON.stringify(id)})`), null, k + ': nothing known, no card');
// The chat's cards: a channel (a course's, and a made one), and a person (oneself, another).
run(`var chat = { current: 'course:3', state: { me: { author: 'me', name: 'Nyquist', tag: '4821', color: '#2888c7' }, stats: { 'course:3': { unread: 2 }, 'ch:general': { unread: 0 } } },
  messages: new Map([['course:3', { loaded: true, more: true, items: [{ id: 'm1', author: 'me' }, { id: 'm2', author: 'ab', deleted: false }, { id: 'm3', author: 'ab' }, { id: 'm4', author: 'ab', deleted: true }] }]]) };
  var chatCourse = { id: 'c1', title: 'Σήματα και Συστήματα' };
  function chatChannel(id) { return id === 'course:3' ? { id, kind: 'course', course: chatCourse } : id === 'ch:general' ? { id, kind: 'text', name: 'general', topic: 'x'.repeat(200) } : null; }
  function chatCourseOf(id) { return id === 'course:3' ? chatCourse : null; } function chatChannelName(c) { return c.name || 'σηματα-και-συστηματα'; }
  function chatChannelTopic(c) { return c.topic || 'Απορίες για το μάθημα'; }
  function chatProfile(a) { return a === 'me' ? { name: 'Nyquist', tag: '4821', color: '#2888c7' } : { name: 'Shannon', tag: '0007', color: '#7a8fa1' }; }`);
const chan = run(`shellCardSpec('channel', 'course:3')`);
eq([chan.title, chan.line, chan.side, JSON.parse(JSON.stringify(chan.facts))], ['§σηματα-και-συστηματα', 'Απορίες για το μάθημα', 'right', ['Το κανάλι του μαθήματος', '● μη αναγνωσμένα: 2', '✉ φορτωμένα μηνύματα: 4+']], 'a course’s channel');
eq(labels(chan), ['💬 Άνοιγμα του καναλιού', '📚 Το μάθημα', '📊 Στατιστικά'], 'it opens, and leads to its course');
const made = run(`shellCardSpec('channel', 'ch:general')`);
eq([made.title, made.line.length, made.facts.length, labels(made).length], ['#general', 140, 0, 1], 'a made channel: no course, a long topic cut');
const them = run(`shellCardSpec('person', 'ab')`);
eq([them.title, them.color, them.line, JSON.parse(JSON.stringify(them.facts))], ['Shannon', '#7a8fa1', 'Ψευδώνυμο στο chat · #0007', ['✉ φορτωμένα μηνύματα: 2']], 'another person: deleted messages are not counted');
eq(run(`(() => { calls.length = 0; shellCardSpec('person', 'ab').links[0][1](); return calls; })()`), [['jump', 'm3']], 'the latest message of theirs');
eq(run(`shellCardSpec('person', 'me').line`), 'Ψευδώνυμο στο chat · #4821 · Εσύ', 'oneself');
eq(run(`shellCardSpec('person', 'zz').links.length`), 0, 'nobody’s message here: no link');

console.log(JSON.stringify({ shell_js: 'passed', checks }));
