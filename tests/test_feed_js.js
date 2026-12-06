'use strict';
// Contract test of web/feed.js without a browser (plan D, D360): the words, the short age, the files grouped by course, the rows built from the
// server's answer (the highlights of a visit, the badge, the rings), the home's top rows, the ring switch. Not browser acceptance
// (tools/feed_e2e.py is).
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const web = (f) => fs.readFileSync(path.join(__dirname, '../web', f), 'utf8');
const context = vm.createContext({ console, lang: 'el', JSON, Math, Number, Set, Map, WeakMap, Object, Array, String, RegExp, Date, Intl, Infinity, Promise });
vm.runInContext(web('feed.js'), context);
const run = (code) => vm.runInContext(code, context);
let checks = 0;
const eq = (a, b, m) => { assert.deepEqual(JSON.parse(JSON.stringify(a)), b, m); checks++; };
const ok = (v, m) => { assert.ok(v, m); checks++; };

// The words: both languages, the same keys, nothing empty; a word with a number.
const w = JSON.parse(JSON.stringify(run('feedWords')));
eq(Object.keys(w.en).sort(), Object.keys(w.el).sort(), 'the same words in both languages');
for (const l of ['en', 'el']) for (const [k, v] of Object.entries(w[l])) ok(typeof v === 'string' && v.trim(), `${l}.${k}`);
eq(run("feedw('newMsgs', { n: 4 })"), '4 νέα', 'a word with a number (Greek)');
run("lang = 'en'");
eq(run("feedw('newMsgs', { n: 4 })"), '4 new', 'a word with a number (English)');
eq(run("feedw('filesMore', { n: 2 })"), '… and 2 more files', 'the number is replaced everywhere it stands');
run("lang = 'el'");

// The short age: «now» under a minute, then minutes, hours, days; a time in the future is «now», not a negative age.
const NOW = 10_000_000_000;
eq(run(`[0, 59, 60, 3599, 3600, 86399, 86400, 172800].map((s) => feedAgo(${NOW} - s * 1000, ${NOW}))`), ['τώρα', 'τώρα', '1 λ.', '59 λ.', '1 ώ.', '23 ώ.', '1 μ.', '2 μ.'], 'ages');
eq(run(`feedAgo(${NOW} + 5000, ${NOW})`), 'τώρα', 'a clock that is ahead');

// The files of the difference by course: the catalogue places a path; the rest is counted, never shown or invented.
const art = {
  'a/2025/feb/θέματα.pdf': { course_id: 'c1', year: 2025, period: 'feb', raw_period: 'Φεβρουάριος', blob: 'b1' },
  'a/2024/jun/θέματα.pdf': { course_id: 'c1', year: 2024, period: 'jun', raw_period: 'Ιούνιος', blob: 'b2' },
  'a/2025/feb/λύσεις.pdf': { course_id: 'c1', year: 2025, period: 'feb', raw_period: 'Φεβρουάριος', blob: 'b3' },
  'b/2025/feb/θέματα.pdf': { course_id: 'c2', year: 2025, period: 'feb', raw_period: 'Φεβρουάριος', blob: 'b4' },
};
const titles = { c1: 'Σήματα', c2: 'Αλγεβρα' };
context.ctxBase = { artifactAt: (p) => art[p] || null, courseTitle: (id) => titles[id] || null };
const added = [{ path: 'a/2025/feb/θέματα.pdf', sha: 's1' }, { path: 'a/2024/jun/θέματα.pdf', sha: 's2' }, { path: 'a/2025/feb/λύσεις.pdf', sha: 's3' }, { path: 'b/2025/feb/θέματα.pdf', sha: 's4' }, { path: 'zzz/unknown.pdf', sha: 's5' }];
context.added = added;
const groups = run('feedFileGroups(added, ctxBase)');
eq(groups.groups.map((g) => [g.courseId, g.title, g.count]), [['c1', 'Σήματα', 3], ['c2', 'Αλγεβρα', 1]], 'the course with most files first');
eq(groups.unplaced, 1, 'a path the catalogue does not hold is counted, not shown');
eq(groups.groups[0].items.map((i) => [i.year, i.name]), [[2025, 'θέματα.pdf'], [2025, 'λύσεις.pdf'], [2024, 'θέματα.pdf']], 'newest year first, then by name');
eq(run('feedFileGroups([], ctxBase)'), { groups: [], unplaced: 0 }, 'no files');
eq(run('feedFileGroups(null, ctxBase)'), { groups: [], unplaced: 0 }, 'no list');

// The rows from the server's answer: the highlights are against where the person looked BEFORE this visit, the badge against the server's mark.
const msg = (id, seq, extra = {}) => ({ id, ch: 'course:1', at: NOW - 1000, seq, author: 'a'.repeat(8), name: 'Ελένη', color: '#2888c7', tag: '1234', text: 'γεια', new: seq > 10, kind: 'reply', unread: true, liked: false, reply: null, ...extra });
const state = {
  marks: { seen: 10, snap: 's0' },
  chat: {
    seq: 20, more: false,
    for_you: [msg('m1', 15), msg('m2', 8, { new: false, unread: false, kind: 'mention', author: 'b'.repeat(8) })],
    groups: [{ course: 'course:1', unread: 3, mentions: 1, last_at: NOW - 5000, last_seq: 18, max_seq: 18, new: true, channels: [{ ch: 'course:1', unread: 3 }], items: [msg('m3', 18, { kind: null })] },
             { course: 'course:9', unread: 1, mentions: 0, last_at: NOW - 9000, last_seq: 5, max_seq: 5, new: false, channels: [], items: [] }],
  },
  files: { count: 5, added, more: false, snap: 's1', ok: true },
};
context.state = state;
run(`var ctx = { ...ctxBase, courseId: (k) => ({ 'course:1': 'c1' })[k] || null, courseTitle: (id) => ({ c1: 'Σήματα', c2: 'Αλγεβρα' })[id] || null, base: { seen: 10 }, files: null };`);
const m = run('feedBuild(state, ctx)');
eq(m.forYou.map((r) => [r.key, r.fresh]), [['f:m1', true], ['f:m2', false]], 'a reply after the last look is highlighted, an older one is not');
eq(m.groups.map((g) => [g.key, g.title, g.fresh, g.unread, g.mentions]), [['c:course:1', 'Σήματα', true, 3, 1], ['c:course:9', 'ένα μάθημα', false, 1, 0]], 'a course the page cannot resolve is not named by its key');
eq(m.groups[0].items.map((i) => [i.key, i.fresh]), [['m:m3', true]], 'the unread messages of a course');
eq(m.files.map((f) => [f.courseId, f.count]), [['c1', 3], ['c2', 1]], 'the new files by course');
eq(m.unplaced, 1, 'unplaced paths');
eq(m.badge, 1 + 1 + 2, 'the badge: replies new and unread, courses new, courses with new files');
eq([...m.rings], ['aaaaaaaa'], 'a ring only for an unread reply or mention');
eq(m.empty, false, 'not empty');

// After the person has looked (the mark moved) the badge goes, and the page keeps this visit's highlights from `base`.
const looked = JSON.parse(JSON.stringify(state));
looked.marks.seen = 20; looked.marks.snap = 's1';
looked.chat.for_you[0].new = false; looked.chat.groups[0].new = false; looked.files.added = [];
context.looked = looked;
const m2 = run('feedBuild(looked, ctx)');
eq(m2.badge, 0, 'nothing is new once the server holds the mark');
eq(m2.forYou[0].fresh, true, 'the visit still shows what was new when it opened');
run('ctx.files = added');
eq(run('feedBuild(looked, ctx).files.map((f) => f.count)'), [3, 1], 'the files of the visit stay while the view is open');
run('ctx.files = null');
eq(run('feedBuild({ marks: { seen: 0, snap: null }, chat: {}, files: {} }, ctx).empty'), true, 'an empty answer is empty');
eq(run('feedBuild(null, ctx).empty'), true, 'no answer is empty');

// The home: at most three rows, the person's own first, then the courses, then the files.
eq(run('feedTop(feedBuild(state, ctx), 3).map((t) => [t.type, t.row.key || t.row.courseId])'), [['for_you', 'f:m1'], ['for_you', 'f:m2'], ['course', 'c:course:1']], 'three rows');
eq(run('feedTop(feedBuild(state, ctx), 10).map((t) => t.type)'), ['for_you', 'for_you', 'course', 'course', 'files', 'files'], 'the order of sections');
eq(run('feedTop(feedBuild(null, ctx), 3)'), [], 'nothing, no rows');

// The ring switch: on unless the profile says no; a ring only for an author in the set.
context.chatStored = (name) => (context.stored === undefined ? null : context.stored[name] ?? null);
eq(run('feedRingsOn()'), true, 'on by default');
run("feed.rings = new Set(['aaaaaaaa'])");
eq(run("[feedRing('aaaaaaaa'), feedRing('bbbbbbbb')]"), [true, false], 'a ring for an author in the set');
context.stored = { 'feed.rings': '0' };
eq(run("feedRing('aaaaaaaa')"), false, 'off: no ring');
eq(run('feedRingsOn()'), false, 'the switch is read from the profile');

// The followed courses become the question's channels (and none → an empty list, not "every course").
context.chatFollowed = () => new Set(['ntua-ece:course:1', 'ntua-ece:course:2']);
context.chatCourseChannel = (id) => { const k = /^ntua-ece:course:([0-9]+)$/.exec(id || ''); return k ? 'course:' + k[1] : null; };
eq(run('feedFollowedChannels()'), ['course:1', 'course:2'], 'followed courses to channels');
context.chatFollowed = () => new Set();
eq(run('feedFollowedChannels()'), [], 'following nothing asks for nothing');

console.log(`feed contract: ${checks} checks passed`);
