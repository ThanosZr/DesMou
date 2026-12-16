'use strict';
// Contract of D426 (USER 10/12/2026 14:35 and 14:4x): the course -> Forum board table and its default rule (web/forum.js), and the
// related-discussions engine (web/threads.js): one list of the chat's exam threads, its threads of answers and the Forum's boards and the
// person's Forum topics; ranked by course, shared words (accents and endings folded) and given to the Navigator's model as `t:` targets;
// the Navigator's «συζητήσεις για …». No network: forumOpen and the chat are recorded stubs.
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const ROOT = path.join(__dirname, '..'), WEB = path.join(ROOT, 'web');
const read = (f) => fs.readFileSync(path.join(WEB, f), 'utf8');
let checks = 0;
const ok = (v, m) => { assert.ok(v, m); checks++; };
const plain = (x) => JSON.parse(JSON.stringify(x));
const eq = (a, b, m) => { assert.deepEqual(plain(a), plain(b), m); checks++; };
for (const banned of ['innerHTML', 'outerHTML', 'insertAdjacentHTML', 'document.write', 'eval(', 'new Function', 'fetch(', 'XMLHttpRequest', 'WebSocket'])
  ok(!read('threads.js').includes(banned), 'threads.js must not use ' + banned);

const courses = [
  { id: 'ntua-ece:course:1001', title: 'Σήματα και Συστήματα', semesters: [3], map_row: 'Κ' },
  { id: 'ntua-ece:course:1002', title: 'Τεχνητή Νοημοσύνη (Λ)', semesters: [7], map_row: 'Λ' },
  { id: 'ntua-ece:course:1003', title: 'Μηχανική Μάθηση', semesters: [7], map_row: 'Κ' },
  { id: 'ntua-ece:course:1004', title: 'Θεωρία Μέτρου', semesters: [9], map_row: 'Μ' },
  { id: 'ntua-ece:course:1005', title: 'Άγνωστο', semesters: [], map_row: '?' },
  { id: 'ntua-ece:course:1006', title: 'Οικονομία', semesters: [8], map_row: 'Α' },
];
const calls = [], registered = [];
const ctx = vm.createContext({
  console, lang: 'el', childNonce: null, setTimeout: () => 1, clearTimeout() {},
  data: { snapshot: 'a', courses, exams: [], folders: [], artifacts: [] },
  dockTabs: () => [{ id: 'v1', kind: 'course', course: 'ntua-ece:course:1003' }],
  navigatorRegister: (i) => registered.push(i), navAction: (label, run) => ({ label, run }), navWhy: () => 'why',
  JSON, Math, Number, Set, Map, WeakMap, Object, Array, String, RegExp, Promise, URL, Date, encodeURIComponent, Intl,
});
vm.runInContext(read('settings.js'), ctx, { filename: 'settings.js' });
vm.runInContext(read('forum.js'), ctx, { filename: 'forum.js' });
vm.runInContext(read('threads.js'), ctx, { filename: 'threads.js' });
const run = (code) => vm.runInContext(code, ctx);
run(`forumOpen = (u) => { globalThis.__opened = (globalThis.__opened || []).concat([u]); return true; };`);

// ---------------------------------------------------------------- the board of a course (D426: the Forum's index of 10/12/2026)
eq(courses.map((c) => run(`forumBoardKey(data.courses.find(x => x.id === ${JSON.stringify(c.id)}))`)), ['s3', 'Λ', 'core', 'Μ', null, 'other'],
  'semester 1–5 → its board; later: the flow, the core courses, Μ, else «Μη εντασσόμενα»; nothing known → none');
const b = run(`forumBoardOf(data.courses[0])`);
eq(b, { key: 's3', name: '3ο Εξάμηνο', board: 'https://shmmy.ntua.gr/forum/viewforum.php?f=8', notes: 'https://shmmy.ntua.gr/forum/viewforum.php?f=51',
  old: 'https://shmmy.ntua.gr/forum/viewforum.php?f=52',
  search: 'https://shmmy.ntua.gr/forum/search.php?keywords=' + encodeURIComponent('Σήματα και Συστήματα') + '&terms=all&sf=titleonly&sr=topics&fid%5B%5D=8&sc=1' },
  'the semester board, its notes, its past exams and a title search there');
ok(run(`forumBoardOf(data.courses[1]).search`).includes(encodeURIComponent('Τεχνητή Νοημοσύνη') + '&'), 'the parenthesis of a title is left out of the search');
eq(run(`forumDefaultLink('ntua-ece:course:1002')`), 'https://shmmy.ntua.gr/forum/viewforum.php?f=12', 'the default link of a course is its board');
eq(run(`forumCourseLinkOf(data.courses[1])`), { link: 'https://shmmy.ntua.gr/forum/viewforum.php?f=12', kind: 'default' }, 'shown as the default');
run(`settingsValue.forum.courses['ntua-ece:course:1002'] = 'https://shmmy.ntua.gr/forum/viewtopic.php?t=7'`);
eq(run(`forumCourseLinkOf(data.courses[1])`), { link: 'https://shmmy.ntua.gr/forum/viewtopic.php?t=7', kind: 'yours' }, 'the person\'s link wins');
for (const [k, ids] of Object.entries(run('FORUM_BOARDS'))) ok(ids.slice(0, 3).every((n) => Number.isInteger(n) && n > 0) && typeof ids[3] === 'string', 'board row ' + k);
run(`settingsValue.forum.url = 'https://forum.example.org/'`);
eq(run(`forumBoardOf(data.courses[0])`), null, 'no default on another Forum');
eq(run(`forumDefaultLink('ntua-ece:course:1001')`), null, 'nor a default link');
run(`settingsValue.forum.url = 'https://shmmy.ntua.gr/forum/'`);

// ---------------------------------------------------------------- one list of discussions
run(`
  chatThreadsList = () => [{ id: 'exam:1001:2025:winter', course: 'course:1001', year: 2025, period: 'winter', count: 3, unread: 1, last_at: 50 },
                           { id: 'exam:1003:2024:spring', course: 'course:1003', year: 2024, period: 'spring', count: 1, unread: 0, last_at: 40 }];
  chatThreadParts = (ch) => { const m = /^exam:([0-9]+):([0-9]+):(.+)$/.exec(ch); return m ? { course: 'ntua-ece:course:' + m[1], channel: 'course:' + m[1], year: m[2], period: m[3] } : null; };
  shellExamLabel = (c, y, p) => p + ' ' + y;
  chatOpenThread = (...a) => (globalThis.__threadOpened = a);
  chat = { messages: new Map([['course:1001', { items: [] }]]) };
  chatChannel = (ch) => ({ kind: 'course', course: { id: 'ntua-ece:course:1001', title: 'Σήματα και Συστήματα' } });
  chatChannelName = () => 'σήματα';
  chatReplyThreads = (ch) => [{ root: 'm1', text: 'Πώς λύνεται ο μετασχηματισμός Laplace στο θέμα 2;', author: 'a', count: 2, at: 60, words: 'μετασχηματισμός Laplace πόλοι' }];
  settingsValue.course_list.favorites = ['ntua-ece:course:1001'];
  settingsValue.forum.topics = { 'ntua-ece:course:1003': [['Μηχανική Μάθηση (2025-2026) εργασίες', 'https://shmmy.ntua.gr/forum/viewtopic.php?t=9']] };
`);
const all = run('threadsAll()');
eq(all.map((t) => [t.kind, t.id]).sort(), [
  ['board', 'board:ntua-ece:course:1001'], ['board', 'board:ntua-ece:course:1002'], ['board', 'board:ntua-ece:course:1003'],
  ['exam', 'exam:1001:2025:winter'], ['exam', 'exam:1003:2024:spring'], ['reply', 'reply:course:1001:m1'], ['topic', 'topic:ntua-ece:course:1003:0']].sort(),
  'exam threads, threads of answers, the boards of the courses kept near (favourite, own link, a topic, an open page) and the person\'s topics');
ok(all.every((t) => /^t:[0-9a-f]{8}$/.test(t.key)) && new Set(all.map((t) => t.key)).size === all.length, 'a short, unique key for each');
eq(all.find((t) => t.id === 'board:ntua-ece:course:1002').detail, '', 'the person\'s own link has no board name');
all.find((t) => t.kind === 'exam').open(); eq(run('globalThis.__threadOpened'), ['ntua-ece:course:1001', '2025', 'winter'], 'an exam thread opens in the chat');
all.find((t) => t.kind === 'topic').open(); eq(run('globalThis.__opened.at(-1)'), 'https://shmmy.ntua.gr/forum/viewtopic.php?t=9', 'a Forum topic opens in the Forum window');

// ---------------------------------------------------------------- related
const forCourse = run(`threadsRelated({ course: 'ntua-ece:course:1001' })`).map((t) => t.id);
eq(forCourse.slice(0, 3).sort(), ['board:ntua-ece:course:1001', 'exam:1001:2025:winter', 'reply:course:1001:m1'].sort(), 'the course\'s own discussions first');
ok(!forCourse.includes('topic:ntua-ece:course:1003:0'), 'nothing unrelated');
const laplace = run(`threadsRelated({ text: 'μετασχηματισμού laplace' })`);
eq(laplace[0].id, 'reply:course:1001:m1', 'shared words, accents and endings folded');
ok(laplace[0].why.includes('κοινές λέξεις'), 'and says why');
eq(run(`threadsRelated({ text: 'μάθηση' }).map(t => t.id)`).includes('topic:ntua-ece:course:1003:0'), true, 'a Forum topic of the person by its words');
eq(run(`threadsRelated({ text: 'κβαντική οπτική' })`), [], 'no shared word, no course: nothing');
eq(run(`threadsRelated({ course: 'ntua-ece:course:1001', exclude: 'exam:1001:2025:winter' }).map(t => t.id)`).includes('exam:1001:2025:winter'), false, 'exclude');

// ---------------------------------------------------------------- the model's targets and the Navigator
const targets = run('threadsTargets()');
ok(targets.length >= all.length && targets.every((t) => /^[a-z0-9][a-z0-9:_.-]{0,99}@[0-9]{1,2}$/.test(t.id) && t.text.length <= 400), 'targets the model service accepts');
eq(run(`threadsByKey(threadsAll()[0].key).id`), all[0].id, 'a model\'s answer finds its discussion back');
const intent = registered.find((i) => i.id === 'threads');
ok(intent, 'the Navigator learns «συζητήσεις για …»');
ok(intent.score({ full: { tokens: ['συζητησεισ', 'για', 'laplace'] }, tokens: [] }) > 0.8, 'asked for discussions');
eq(intent.score({ full: { tokens: ['θεματα', 'laplace'] }, tokens: [] }), 0, 'not otherwise');
eq(intent.score({ full: { tokens: ['συζητησεισ', 'στο', 'forum'] }, tokens: [] }), 0, 'the Forum named: the Forum intent answers');
const ans = intent.answer({ full: { tokens: ['συζητησεισ', 'μετασχηματισμου', 'laplace'] }, tokens: [], courses: [] });
eq(ans.items[0].label, 'Πώς λύνεται ο μετασχηματισμός Laplace στο θέμα 2;', 'the thread of answers that matches');
ok(typeof ans.items[0].actions[0].run === 'function', 'with «Άνοιγμα»');
eq(run(`(()=>{
  globalThis.node = () => ({dataset:{}});
  threadsBoxDraw = () => {};
  const root = {append() {}}, course = {id:'test'};
  const a = threadsCourseBox(root,course), b = threadsCourseBox(root,course);
  const counts = [threadsBoxes.size];
  a(); a(); counts.push(threadsBoxes.size);
  b(); counts.push(threadsBoxes.size);
  return counts;
})()`), [2,1,0], 'course panels release their own box even without a chat refresh');
const words = run('THR_WORDS');
eq(Object.keys(words.en).sort(), Object.keys(words.el).sort(), 'the same words in EN and EL');
console.log(`threads: ${checks} checks passed`);
