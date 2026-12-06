'use strict';
// Contract test of web/connections.js without a browser (D7, USER D325): the model of the map of connections (what a course connects to,
// from the lists that are already loaded), its tidy-tree layout, the window of rows that are drawn, the keys of a tree and the words.
// Not browser acceptance (tools/shell_e2e.py `run_map` is).
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const web = (f) => fs.readFileSync(path.join(__dirname, '../web', f), 'utf8');
const context = vm.createContext({ console, lang: 'el', JSON, Math, Number, Set, Map, WeakMap, Object, Array, String, RegExp, Date, Intl, Infinity });
vm.runInContext(web('connections.js'), context);
const run = (code) => vm.runInContext(code, context);
let checks = 0;
const eq = (a, b, m) => { assert.deepEqual(JSON.parse(JSON.stringify(a)), b, m); checks++; };
const ok = (v, m) => { assert.ok(v, m); checks++; };

// The words: both languages, the same keys, nothing empty.
const w = JSON.parse(JSON.stringify(run('connWords')));
eq(Object.keys(w.en).sort(), Object.keys(w.el).sort(), 'the same words in both languages');
for (const lang of ['en', 'el']) for (const [k, v] of Object.entries(w[lang])) ok(typeof v === 'string' && v.trim(), `${lang}.${k}`);
eq(run("connw('count', { n: 7 })"), '7 κόμβοι', 'a word with a number');
for (const kind of ['root', 'course', 'session', 'paper', 'solution', 'note', 'channel', 'thread', 'forum', 'stats']) ok(run(`CONN_ICON['${kind}']`) && w.en[kind] && w.el[kind], 'an icon and words for ' + kind);

// The catalogue: a course with a channel and papers over three sessions (one of them of no year), a course the catalogue has not resolved.
context.data = {
  snapshot: 's1',
  courses: [{ id: 'ntua-ece:course:1', title: 'Σήματα και Συστήματα' }, { id: 'unresolved:x', title: 'Άγνωστο μάθημα' }, { id: 'ntua-ece:course:2', title: 'Αναλογικά Κυκλώματα' }],
  artifacts: [
    { course_id: 'ntua-ece:course:1', year: 2025, period: 'feb', raw_period: 'Φεβρουάριος', path: 'a/2025/feb/θέματα.pdf', blob: 'b1' },
    { course_id: 'ntua-ece:course:1', year: 2025, period: 'feb', raw_period: 'Φεβρουάριος', path: 'a/2025/feb/λύσεις.pdf', blob: 'b2' },
    { course_id: 'ntua-ece:course:1', year: 2025, period: 'feb', raw_period: 'Φεβρουάριος', path: 'a/2025/feb/λύσεις.pdf', blob: 'b2' },
    { course_id: 'ntua-ece:course:1', year: 2024, period: 'jun', raw_period: 'Ιούνιος', path: 'a/2024/jun/θέματα.pdf', blob: 'b3' },
    { course_id: 'ntua-ece:course:1', year: null, period: 'sep', raw_period: 'Σεπτέμβριος', path: 'a/x/sep/θέματα.pdf', blob: 'b4' },
    { course_id: 'unresolved:x', year: 2023, period: 'feb', raw_period: '', path: 'u/2023/feb/θέματα.pdf', blob: 'b5' },
  ],
  exams: [{ course_id: 'ntua-ece:course:1', year: 2025, period: 'jun', raw_period: 'Ιούνιος', date: '2025-06-10' }], folders: [],
};
context.docsList = { documents: [
  { id: 'd1', title: 'Λύση Φεβ 2025', course_id: 'ntua-ece:course:1', year: 2025, period: 'feb' },
  { id: 'd2', title: 'Σημειώσεις', course_id: 'ntua-ece:course:1', year: '', period: '' },
  { id: 'd3', title: '', course_id: 'ntua-ece:course:1', year: 2024, period: 'jun' },
  { id: 'd4', title: 'Χωρίς μάθημα', course_id: null, year: '', period: '' },
] };
context.chatCourseChannel = (id) => { const m = /^ntua-ece:course:([0-9]+)$/.exec(id || ''); return m ? 'course:' + m[1] : null; };
context.shellDocExam = (d) => (d?.year !== '' && d?.year != null && d.period ? [String(d.year), d.period] : null);
context.shellSlug = (s) => String(s).toLowerCase().replace(/\s+/g, '-');
context.threadRows = []; // D340: the chat's threads with messages; none until the thread section below
context.chatThreadsOf = (cid) => { const m = /^ntua-ece:course:([0-9]+)$/.exec(cid || ''); return m ? context.threadRows.filter((t) => t.course === 'course:' + m[1]) : []; };
context.chatThreadChannel = (cid, year, period) => { const m = /^ntua-ece:course:([0-9]{1,12})$/.exec(cid || ''); const ch = m ? 'exam:' + m[1] + ':' + String(year ?? '') + ':' + period : ''; return /^exam:[0-9]{1,12}:[0-9]{4}:[a-z-]{1,24}$/.test(ch) ? ch : null; };
run('var ix = connIndex(connSource());');

// Sessions: newest year first, a session of no year last, the periods in order; the papers once, the person's solutions in their session.
eq(run("connSessions(ix, 'ntua-ece:course:1').map((s) => [s.year, s.period, s.papers.length, s.mine.length, connSessionLabel(s)])"),
  [['2025', 'feb', 3, 1, 'Φεβρουάριος 2025'], ['2025', 'jun', 0, 0, 'Ιούνιος 2025'], ['2024', 'jun', 1, 1, 'Ιούνιος 2024'], ['?', 'sep', 1, 0, 'Σεπτέμβριος άγνωστο έτος']],
  'sessions of a course (a paper listed twice is in the list twice, and one node below)');
eq(run("connSessions(ix, 'unresolved:x').map((s) => [s.year, s.period, connSessionLabel(s)])"), [['2023', 'feb', 'feb 2023']], 'a session with no raw name is named by its period');
eq(run("connSessions(ix, 'ntua-ece:course:2')"), [], 'a course with nothing has no session');

// A course's branches: the channel (only where there is one), the Forum, the statistics, the notes, then its sessions.
const kidsOf = (id, kind, ref) => run(`connKids(ix, ${JSON.stringify({ id, kind, ref })}).map((n) => [n.id, n.kind, n.label, n.hasKids, n.card])`);
const course1 = kidsOf('c:ntua-ece:course:1', 'course', 'ntua-ece:course:1');
eq(course1.map((k) => k[1]), ['channel', 'forum', 'stats', 'note', 'session', 'session', 'session', 'session'], 'a course connects to its channel, Forum, statistics, notes, sessions');
eq(course1[0], ['ch:ntua-ece:course:1', 'channel', '#σήματα-και-συστήματα', false, ['channel', 'course:1']], 'the channel is a card of D5 with the chat\'s own id');
eq(course1[3], ['d:d2', 'note', 'Σημειώσεις', false, ['solution', 'd2']], 'a document with no exam session is a note');
eq(course1[4].slice(0, 4), ['s:ntua-ece:course:1\n2025\nfeb', 'session', 'Φεβρουάριος 2025', true], 'a session with papers has branches');
eq(course1[4][4], ['exam', 'ntua-ece:course:1\n2025\nfeb'], 'the exam card of D5 is named by the course, the year and the period');
eq(course1[5].slice(0, 4), ['s:ntua-ece:course:1\n2025\njun', 'session', 'Ιούνιος 2025', false], 'a session with nothing in it has none');
eq(kidsOf('c:unresolved:x', 'course', 'unresolved:x').map((k) => k[1]), ['forum', 'stats', 'session'], 'a course the catalogue has not resolved has no channel');
eq(kidsOf('s:ntua-ece:course:1\n2025\nfeb', 'session', { cid: 'ntua-ece:course:1', year: '2025', period: 'feb' }).map((k) => [k[0], k[1], k[2]]),
  [['p:a/2025/feb/θέματα.pdf', 'paper', 'θέματα.pdf'], ['p:a/2025/feb/λύσεις.pdf', 'paper', 'λύσεις.pdf'], ['d:d1', 'solution', 'Λύση Φεβ 2025']], 'a session: its papers (a path once) and the person\'s solution');
eq(kidsOf('s:ntua-ece:course:1\n2024\njun', 'session', { cid: 'ntua-ece:course:1', year: '2024', period: 'jun' }).map((k) => k[2]), ['θέματα.pdf', 'χωρίς τίτλο'], 'a solution without a title has a word');
eq(run("connKids(ix, { id: 'p:x', kind: 'paper' })"), [], 'a paper has no branches');
eq(run("connKids(ix, connRoot(ix, 'all')).map((n) => n.label)"), ['Άγνωστο μάθημα', 'Αναλογικά Κυκλώματα', 'Σήματα και Συστήματα'], 'the whole catalogue: the courses by name');
eq(run("[connRoot(ix, 'ntua-ece:course:1').id, connRoot(ix, 'nope').id, connRoot(ix, 'all').id]"), ['c:ntua-ece:course:1', 'root', 'root'], 'the scope of the map');

// D340 (D6): a thread is a node under its exam session, first among its branches; a session that only has a thread is a session too.
context.threadRows = [
  { id: 'exam:1:2025:feb', course: 'course:1', year: 2025, period: 'feb', count: 3, last_seq: 9, last_at: 1, unread: 1 },
  { id: 'exam:1:2020:feb', course: 'course:1', year: 2020, period: 'feb', count: 1, last_seq: 4, last_at: 1, unread: 0 },
  { id: 'exam:2:2025:feb', course: 'course:2', year: 2025, period: 'feb', count: 2, last_seq: 5, last_at: 1, unread: 0 },
];
run('var tix = connIndex(connSource());');
eq(run("connSessions(tix, 'ntua-ece:course:1').map((s) => [s.year, s.period, s.papers.length, s.mine.length, s.thread ? s.thread.count : 0])"),
  [['2025', 'feb', 3, 1, 3], ['2025', 'jun', 0, 0, 0], ['2024', 'jun', 1, 1, 0], ['2020', 'feb', 0, 0, 1], ['?', 'sep', 1, 0, 0]], 'a session with only a thread is in the list, in its year');
eq(run("connSessions(tix, 'ntua-ece:course:2').map((s) => [s.year, s.period, s.thread.count])"), [['2025', 'feb', 2]], 'a course with nothing else but a thread has its session');
const tkids = (id, ref) => run(`connKids(tix, ${JSON.stringify({ id, kind: 'session', ref })}).map((n) => [n.id, n.kind, n.label, n.sub, n.card, n.ref])`);
const tfeb = tkids('s:ntua-ece:course:1\n2025\nfeb', { cid: 'ntua-ece:course:1', year: '2025', period: 'feb' });
eq(tfeb.map((k) => k[1]), ['thread', 'paper', 'paper', 'solution'], 'the thread is the first branch of its session');
eq(tfeb[0], ['t:exam:1:2025:feb', 'thread', 'Νήμα', '3 μηνύματα ●', ['thread', 'exam:1:2025:feb'], { cid: 'ntua-ece:course:1', year: '2025', period: 'feb' }], 'a thread: a card of D5 of its own kind, the unread dot');
eq(tkids('s:ntua-ece:course:1\n2020\nfeb', { cid: 'ntua-ece:course:1', year: '2020', period: 'feb' }).map((k) => [k[1], k[3]]), [['thread', '1 μηνύματα']], 'a session of only a thread has that one branch');
const tsession = run("(() => { const s = connSessions(tix, 'ntua-ece:course:1'); return [connSessionNode(tix, 'ntua-ece:course:1', s[0]), connSessionNode(tix, 'ntua-ece:course:1', s[1]), connSessionNode(tix, 'ntua-ece:course:1', s[3])].map((n) => [n.hasKids, n.sub]); })()");
eq(tsession, [[true, '3 αρχεία · 1 δικά σου · 💬 3'], [false, '0 αρχεία'], [true, '0 αρχεία · 💬 1']], 'the count of a thread is in its session\'s line');
eq(run("(() => { const g = connSource(); return [typeof g.threads, g.threadChannel('ntua-ece:course:1', 2025, 'feb'), g.threadChannel('ntua-ece:course:1', '?', 'feb'), g.threadChannel('unresolved:x', 2025, 'feb')]; })()"),
  ['function', 'exam:1:2025:feb', null, null], 'the source asks the chat for the thread ids; a session with no year has none');
context.threadRows = [];
eq(run("(() => { const x = connIndex(connSource()); return connSessions(x, 'ntua-ece:course:1').length; })()"), 4, 'no threads: the sessions are the ones of before');

// The layout: parents in the middle of their children, a leaf a row, a closed branch a leaf.
run("var all = new Set(['root']), L = connLayout(ix, connRoot(ix, 'all'), all);");
eq(run('[L.order.length, L.leaves, L.depth, L.order.map((r) => r.y)]'), [4, 3, 1, [1, 0, 1, 2]], 'a closed catalogue: the courses in a column, the root at their middle');
eq(run("L.order.map((r) => [r.level, r.pos, r.size])"), [[0, 1, 1], [1, 1, 3], [1, 2, 3], [1, 3, 3]], 'level, place and number among the sisters (for a screen reader)');
run("var one = new Set(['c:ntua-ece:course:1', 's:ntua-ece:course:1\\n2025\\nfeb']), L1 = connLayout(ix, connRoot(ix, 'ntua-ece:course:1'), one);");
eq(run('[L1.order.length, L1.depth, L1.leaves]'), [12, 2, 10], 'one course with its first session open: 12 nodes in 3 levels');
eq(run('L1.order.map((r) => r.node.id).length === new Set(L1.order.map((r) => r.node.id)).size'), true, 'every node of the map has its own id');
eq(run('L1.order[0].y === (L1.order[L1.order[0].kids[0]].y + L1.order[L1.order[0].kids.at(-1)].y) / 2'), true, 'a parent is at the middle of its first and last branch');
eq(run('[L1.wide, L1.colX, L1.width, L1.height]'), [[300, 230, 230], [12, 368, 654], 896, 10 * 34 + 24], 'a column is as wide as its widest node; the size of the canvas');
eq(run("connLayout(ix, connRoot(ix, 'ntua-ece:course:1'), new Set()).order.length"), 1, 'nothing open: the root alone');

// The window: only the rows near the page and the links that cross it.
run("var W = connWindow(L1, 0, 200);");
eq(run('W.rows.every((i) => connY(L1.order[i]) <= 200 + CONN_MARGIN)'), true, 'no row below the window and its margin');
eq(run('connWindow(L1, 0, 100000).rows.length'), 12, 'a window of the whole page holds every row');
eq(run('connWindow(L1, 100000, 100).rows.length + connWindow(L1, 100000, 100).links.length'), 0, 'a window beyond the map holds nothing');
eq(run('connLink(L1, 1).startsWith("M")'), true, 'a link is one curve');
// A catalogue of thousands of rows: a window is a few dozen of them, wherever it is.
run(`var big = { courses: [], artifacts: [], exams: [], folders: [], docs: [], channel: () => null, threads: () => [], threadChannel: () => null, docSession: () => null, slug: (s) => s };
for (let c = 0; c < 200; c++) { big.courses.push({ id: 'c' + c, title: 'Μάθημα ' + c }); for (let y = 2010; y < 2022; y++) for (const p of ['feb', 'jun', 'sep']) for (let f = 0; f < 3; f++) big.artifacts.push({ course_id: 'c' + c, year: y, period: p, path: 'c' + c + '/' + y + '/' + p + '/' + f + '.pdf', blob: 'b' }); }
var bix = connIndex(big), every = new Set(['root']), stack = [connRoot(bix, 'all')];
while (stack.length) { const n = stack.pop(); if (!n.hasKids) continue; every.add(n.id); stack.push(...connKids(bix, n)); }
var BL = connLayout(bix, connRoot(bix, 'all'), every);`);
eq(run('BL.order.length'), 1 + 200 + 200 * 2 + 200 * 36 + 200 * 36 * 3, 'every branch of 200 courses open: the root, the courses, 2 hubs (Forum, statistics), 36 sessions and 108 papers each');
eq(run('[0, 1000, 80000, 200000].map((top) => connWindow(BL, top, 700).rows.length).every((n) => n < 70)'), true, 'a window of 700 px holds a few dozen rows of a 29 401-row map');
eq(run('BL.order.map((r) => r.node.id).length === new Set(BL.order.map((r) => r.node.id)).size'), true, 'unique ids across the whole catalogue');

// The keys of a tree.
const nav = (i, key) => run(`connNav(L1, ${i}, '${key}')`);
eq(nav(0, 'ArrowRight'), { focus: run('L1.order[0].kids[0]'), toggle: null }, 'an open branch: → goes to its first branch');
eq(run("connNav(L1, 0, 'ArrowLeft')"), { focus: 0, toggle: 'close' }, '← closes an open branch');
const idx = (id) => run(`L1.order.findIndex((r) => r.node.id === ${JSON.stringify(id)})`);
const sess = idx('s:ntua-ece:course:1\n2025\nfeb'), forum = idx('f:ntua-ece:course:1'), closed = idx('s:ntua-ece:course:1\n2024\njun');
eq(run(`connNav(L1, ${closed}, 'ArrowRight')`), { focus: closed, toggle: 'open' }, '→ on a closed branch opens it');
eq(run(`connNav(L1, ${forum}, 'ArrowRight')`), { focus: forum, toggle: null }, '→ on a leaf stays');
eq(run(`connNav(L1, ${forum}, 'ArrowLeft')`), { focus: 0, toggle: null }, '← on a leaf goes to its parent');
eq(run(`connNav(L1, ${sess}, 'ArrowLeft')`), { focus: sess, toggle: 'close' }, '← on an open branch closes it');
eq(run(`[connNav(L1, 3, 'ArrowDown').focus, connNav(L1, 3, 'ArrowUp').focus, connNav(L1, 0, 'ArrowUp').focus, connNav(L1, 11, 'ArrowDown').focus, connNav(L1, 5, 'Home').focus, connNav(L1, 5, 'End').focus]`), [4, 2, 0, 11, 0, 11], '↑ ↓ Home End, never out of the tree');
eq(run("connNav(L1, 5, 'x')"), { focus: 5, toggle: null }, 'another key does nothing');
eq(run("connNav(L1, 99, 'ArrowDown')"), { focus: 0, toggle: null }, 'a row that is not there: the first');
console.log(`connections JS contract: ${checks} checks passed`);
