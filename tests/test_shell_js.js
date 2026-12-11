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
eq(ids.length, 17, 'the rail has its seventeen buttons (plan D adds «What’s new», D413 «Profile»)');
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
eq(run('[1, 2, 3, 8, 11].map((n) => shw("semN", {n}))'), ['1st semester', '2nd semester', '3rd semester', '8th semester', '11th semester'], 'D353: the semester in English ordinals');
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
  function docsImportMarkdown(o) { calls.push(['import', o.course, o.exam]); }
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
eq(labels(exam), ['📄 θέματα.pdf', '📄 λύσεις.pdf', '✍️ Νέα λύση εδώ', 'Εισαγωγή αρχείου Markdown', '💬 #σηματα-και-συστηματα', '📊 Στατιστικά'], 'its papers, a new solution here, the chat and the statistics');
eq(run(`(() => { calls.length = 0; const s = shellCardSpec('exam', 'c1\\n2025\\nfeb'); s.links[0][1](); s.links[2][1](); s.links[3][1](); s.links[4][1](); return calls; })()`),
  [['viewer', 'θέματα.pdf'], ['create', 'c1', '2025\nfeb'], ['import', 'c1', '2025\nfeb'], ['chat', 'c1']], 'each link does what it says');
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

// D340 (D6): the thread of an exam session in the cards and in the chips of the grid. The chat's own helpers (web/chat.js) are the ones under test here.
const chatSource = web('chat.js');
vm.runInContext(chatSource.slice(chatSource.indexOf('const CHAT_THREAD='), chatSource.indexOf('function chatInitials')), context);
vm.runInContext(chatSource.slice(chatSource.indexOf('function chatThreadsOf'), chatSource.indexOf('function chatThreadsOf') + chatSource.slice(chatSource.indexOf('function chatThreadsOf')).indexOf('\n')), context);
run(`function chatOpenThread(c, y, p) { calls.push(['thread', c, y, p]); } function chatExcerpt(t, n) { return String(t).slice(0, n); }
  data.courses.push({ id: 'ntua-ece:course:1', title: 'Ψηφιακή Επεξεργασία', map_row: 'Κ', semesters: [5] });
  data.artifacts.push({ course_id: 'ntua-ece:course:1', year: 2025, period: 'feb', raw_period: 'Φεβρουάριος', path: 'n1/2025/feb/θέματα.pdf', blob: 'n1' });
  chat.state.threads = [{ id: 'exam:1:2025:feb', course: 'course:1', year: 2025, period: 'feb', count: 3, last_seq: 9, last_at: Date.UTC(2026, 10, 28, 12), unread: 1 }];`);
const thread = run(`shellCardSpec('exam', 'ntua-ece:course:1\\n2025\\nfeb')`);
eq(labels(thread), ['📄 θέματα.pdf', '✍️ Νέα λύση εδώ', 'Εισαγωγή αρχείου Markdown', '💬 Νήμα · 3 μηνύματα', '📊 Στατιστικά'], 'an exam session with a thread: its link, with the count, before the statistics');
eq(run(`(() => { calls.length = 0; shellCardSpec('exam', 'ntua-ece:course:1\\n2025\\nfeb').links[3][1](); return calls; })()`), [['thread', 'ntua-ece:course:1', '2025', 'feb']], 'it opens the thread of this exam session');
eq(labels(run(`shellCardSpec('exam', 'ntua-ece:course:1\\n2024\\njun')`)).filter((l) => l.startsWith('💬')), ['💬 Ξεκίνα το νήμα'], 'a session whose thread has no message offers to start it');
eq(labels(run(`shellCardSpec('exam', 'ntua-ece:course:1\\n?\\nfeb')`)).filter((l) => l.startsWith('💬')), [], 'a session of no year has no thread');
eq(labels(run(`shellCardSpec('exam', 'c1\\n2025\\nfeb')`)).filter((l) => /Νήμα|νήμα/.test(l)), [], 'a course that is not a numbered course of the catalogue has none');
const tcard = run(`shellCardSpec('thread', 'exam:1:2025:feb')`);
eq([tcard.title, tcard.line, tcard.side, JSON.parse(JSON.stringify(tcard.facts)).slice(0, 2)], ['💬 Φεβρουάριος 2025', 'Ψηφιακή Επεξεργασία · Νήμα εξεταστικής', 'below', ['✉ μηνύματα: 3', '● μη αναγνωσμένα: 1']], 'the card of a thread: its session, its course, what is in it');
ok(JSON.parse(JSON.stringify(tcard.facts))[2].startsWith('🕒 τελευταίο 28'), 'the day of its last message');
eq(labels(tcard), ['💬 Άνοιγμα του νήματος', '📚 Το μάθημα'], 'it opens the thread and leads to the course');
run(`chat.messages.set('exam:1:2025:feb', { loaded: true, more: false, items: [{ id: 'm9', author: 'ab', text: 'Θέμα 2 με μετασχηματισμό Laplace', deleted: false }] });`);
eq(JSON.parse(JSON.stringify(run(`shellCardSpec('thread', 'exam:1:2025:feb')`).facts)).at(-1), '↪ Shannon: Θέμα 2 με μετασχηματισμό Laplace', 'a loaded thread shows its last message and who wrote it');
eq(run(`shellCardSpec('channel', 'exam:1:2025:feb').title`), '💬 Φεβρουάριος 2025', 'a thread named as a channel is the card of the thread');
eq(run(`shellCardSpec('thread', 'exam:1:2025:jun')`).facts[0], 'Δεν υπάρχουν μηνύματα ακόμα', 'a thread with no messages says so');
for (const id of ['exam:9:2025:feb', 'nope', 'exam:1:25:feb']) eq(run(`shellCardSpec('thread', ${JSON.stringify(id)})`), null, 'no card for ' + id);
// The solution card leads to the thread of its own exam session.
context.docsList.documents.push({ id: 'd7', title: 'Λύση Ψηφιακής', course_id: 'ntua-ece:course:1', year: 2025, period: 'feb', format: 'markdown' });
eq(labels(run(`shellCardSpec('solution', 'd7')`)).filter((l) => l.startsWith('💬')), ['💬 Νήμα · 3 μηνύματα'], 'a solution of an exam session leads to its thread');
context.docsList.documents.pop();
// The chips: «💬 Νήμα», with the count and a dot when something is unread; redrawn from the chat's list.
run(`function fakeChip(ch) { const e = { dataset: { thread: ch }, isConnected: true, text: '', cls: {}, attrs: {}, classList: { toggle(k, v) { e.cls[k] = !!v; } }, setAttribute(k, v) { e.attrs[k] = v; } };
  Object.defineProperty(e, 'textContent', { get() { return e.text; }, set(v) { e.text = v; } }); return e; }
var chipA = fakeChip('exam:1:2025:feb'), chipB = fakeChip('exam:1:2024:jun'); shellThreadChips.add(chipA); shellThreadChips.add(chipB); shellThreadsDraw();`);
eq(run('[chipA.text, chipA.cls, chipA.attrs["aria-label"], chipA.title]'), ['Νήμα · 3 ●', { 'k-has': true, 'k-unread': true }, 'Νήμα αυτής της εξεταστικής: 3 μηνύματα, 1 αδιάβαστα', 'Νήμα αυτής της εξεταστικής: 3 μηνύματα, 1 αδιάβαστα'], 'a thread with messages and one unread');
eq(run('[chipB.text, chipB.cls, chipB.attrs["aria-label"]]'), ['Νήμα', { 'k-has': false, 'k-unread': false }, 'Ξεκίνα το νήμα αυτής της εξεταστικής'], 'a thread with none: the chip offers to start it');
run('chat.state.threads = [{ id: "exam:1:2024:jun", course: "course:1", year: 2024, period: "jun", count: 1, unread: 0 }]; chipA.isConnected = false; shellThreadsDraw();');
eq(run('[chipB.text, shellThreadChips.has(chipA), shellThreadChips.has(chipB)]'), ['Νήμα · 1', false, true], 'drawn again from the new list; a chip that left the page is forgotten');
run('lang = "en"');
eq(run('(shellThreadsDraw(), [chipB.text, chipB.attrs["aria-label"]])'), ['Thread · 1', 'Thread of this exam session: 1 messages, 0 unread'], 'in English too');
run('lang = "el"');

console.log(JSON.stringify({ shell_js: 'passed', checks }));
