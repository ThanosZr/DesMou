'use strict';
// Contract test of web/navhistory.js without a browser (S2a of docs/DESMOU_NAVIGATION_SPACES_DESIGN.md, D420): the list of places
// (recorded, the same place once, a change inside a view right after it opened as one step, forward cut by a new place, bounded),
// stepping over places that cannot be reached, the long press's list, the session copy read back safely, the keys (Alt+← / Alt+→,
// ⌘[ / ⌘] on macOS, never in a field), which closed places open again, and where a dragged rail lands. Not browser acceptance
// (tools/nav_history_e2e.py is).
const assert = require('node:assert/strict'), fs = require('node:fs'), path = require('node:path'), vm = require('node:vm');
const read = (f) => fs.readFileSync(path.join(__dirname, '..', f), 'utf8').replace(/\r\n/g, '\n'); // a Windows checkout writes CRLF
let checks = 0;
const eq = (a, b, m) => { assert.deepEqual(a, b, m); checks++; };
const ok = (v, m) => { assert.ok(v, m); checks++; };
const context = vm.createContext({ lang: 'el', queueMicrotask: (f) => f(), setTimeout: (f) => f(), JSON, Date, Math, Number, Object, Array, String, CSS: { escape: (s) => s } });
vm.runInContext(read('web/navhistory.js'), context);
const run = (code) => vm.runInContext(code, context);
const N = (o) => JSON.parse(JSON.stringify(o));

// ---- the list
const s = { list: [], at: -1 };
const place = (kind, extra = {}) => ({ kind, ref: null, course: null, view: 'view-' + kind, win: null, ...extra });
context.__s = s;
const push = (p, t) => { context.__p = p; context.__t = t; return run('histPush(__s, __p, __t)'); };
eq(push(place('home'), 1000), true, 'the first place');
eq(push(place('home'), 1100), false, 'the same place twice is one entry');
eq(push(place('course', { course: 'c1', tab: 'exams' }), 2000), true, 'a course');
eq(push(place('course', { course: 'c1', tab: 'files' }), 2100), true, 'its tab, right after it opened');
eq([s.list.length, s.list[1].tab], [2, 'files'], 'a change inside the view right after it opened is the same step');
eq(push(place('course', { course: 'c1', tab: 'stats' }), 2400), true, 'its tab a moment later, as a person clicks');
eq(s.list.length, 3, 'a change later is a step of its own');
eq(push(place('chat', { channel: 'ch:general' }), 9000), true, 'the chat');
eq([s.at, s.list.map((p) => p.kind)], [3, ['home', 'course', 'course', 'chat']], 'four places, here at the last');
// back twice, then somewhere new: the forward part is cut
s.at = 1;
eq(push(place('profile', { ref: 'f1', view: 'view-p' }), 20000), true, 'somewhere new from the middle');
eq(N(s.list.map((p) => p.kind)), ['home', 'course', 'profile'], 'what was ahead is gone, as in a browser');
eq(push(place('profile', { ref: 'f1', view: 'view-p2', win: 'window-3' }), 21000), false, 'the same place in another view is not a new entry');
eq([s.list[2].view, s.list[2].win], ['view-p2', 'window-3'], 'but where it is now is kept');
// bounded
const big = { list: [], at: -1 };
context.__s = big;
for (let i = 0; i < 130; i++) push(place('course', { course: 'c' + i, view: 'v' + i }), i * 1000);
eq([big.list.length, big.at, big.list[0].course, big.list.at(-1).course], [100, 99, 'c30', 'c129'], 'at most HIST_MAX, the oldest dropped');
eq(run('histKey({kind:"chat",channel:"a"})') === run('histKey({kind:"chat",channel:"b"})'), false, 'another channel is another place');
const c = { list: [], at: -1 };
context.__s = c;
push(place('chat'), 1000);
push(place('chat', { channel: 'ch:general' }), 60000);
eq([c.list.length, c.list[0].channel, c.list[0].at], [1, 'ch:general', 1000], 'the chat\'s first channel, known later, completes the same place');
push(place('chat', { channel: 'ch:other' }), 90000);
eq(c.list.length, 2, 'another channel later is a step');
eq(run('histKey({kind:"chat",pm:true,conv:"x",view:"v1"})') === run('histKey({kind:"chat",pm:true,conv:"x",view:"v9",win:"w"})'), true, 'the view and the window are not part of a place');

// ---- stepping, skipping what cannot be reached
const t = { list: ['a', 'b', 'c', 'd', 'e'].map((k) => ({ kind: k })), at: 4 };
context.__t2 = t;
eq(run('histStep(__t2, -1, (p) => p.kind !== "d")'), 2, 'back skips a place that cannot be reached');
eq(run('histStep(__t2, 1, null)'), -1, 'nothing ahead');
t.at = 0;
eq(run('histStep(__t2, -1, null)'), -1, 'nothing behind');
eq(run('histStep(__t2, 1, (p) => p.kind === "e")'), 4, 'forward to the next that can be reached');
t.at = 4;
eq(N(run('histRecent(__t2, -1, 3)')), [3, 2, 1], 'the list: nearest first, at most n');
eq(N(run('histRecent(__t2, 1)')), [], 'nothing ahead to list');

// ---- the session copy
eq(run('histRestore("not json")'), null, 'junk');
eq(run('histRestore(JSON.stringify({list:"x",at:0}))'), null, 'not a list');
eq(N(run('histRestore(JSON.stringify({list:[{kind:"home",at:1},{kind:"<b>",at:2},null,{kind:"course",at:"x"},{kind:"chat",at:3}],at:9}))')),
  { list: [{ kind: 'home', at: 1 }, { kind: 'chat', at: 3 }], at: 1 }, 'malformed places dropped, the position kept inside the list');

// ---- the keys
const key = (k, mods = {}, mac = false) => { context.__e = { key: k, altKey: false, metaKey: false, ctrlKey: false, shiftKey: false, ...mods }; context.__mac = mac; return run('histKeyDir(__e, __mac)'); };
eq([key('ArrowLeft', { altKey: true }), key('ArrowRight', { altKey: true })], [-1, 1], 'Alt+← and Alt+→');
eq([key('ArrowLeft'), key('ArrowLeft', { altKey: true, shiftKey: true }), key('ArrowLeft', { altKey: true, ctrlKey: true }), key('ArrowLeft', { metaKey: true })], [0, 0, 0, 0], 'nothing else held');
eq([key('[', { metaKey: true }, true), key(']', { metaKey: true }, true)], [-1, 1], '⌘[ and ⌘] on macOS');
eq([key('ArrowLeft', { altKey: true }, true), key('[', { metaKey: true, altKey: true }, true), key('[', {}, true)], [0, 0, 0], 'on macOS ⌥← stays the word move of a field');
const el = (localName, extra = {}) => ({ nodeType: 1, localName, isContentEditable: false, type: '', ...extra });
context.__typing = [el('input', { type: 'text', selectionStart: 0, selectionEnd: 3 }), el('textarea', { selectionStart: 2, selectionEnd: 5 })];
eq(run('__typing.map(histTyping)'), [true, true], 'a field with a selection keeps its keys');
context.__not = [el('input', { type: 'search', selectionStart: 2, selectionEnd: 2 }), el('textarea', { selectionStart: 0, selectionEnd: 0 }), el('button'),
  el('input', { type: 'checkbox' }), el('select'), el('div'), null];
eq(run('__not.map(histTyping)'), [false, false, false, false, false, false, false], 'a caret alone, or no field: the keys go back and forward');
context.document = { getSelection: () => ({ isCollapsed: false }) };
context.__ce = el('div', { isContentEditable: true });
eq(run('histTyping(__ce)'), true, 'editable text with a selection keeps its keys');
context.document = { getSelection: () => ({ isCollapsed: true }) };
eq(run('histTyping(__ce)'), false, 'with a caret alone it does not');
delete context.document;

// ---- which closed places open again
context.data = { courses: [{ id: 'c1' }], artifacts: [{ path: 'a/b.pdf' }] };
context.pmFriend = (id) => (id === 'f1' ? { id, name: 'Δέσποινα' } : null);
context.docsList = { documents: [{ id: 'd1' }] };
context.inboxState = { items: [{ sha256: 'ab' }] };
const can = (p) => { context.__p = p; return run('histReopenable(__p)'); };
eq([can({ kind: 'home' }), can({ kind: 'chat' }), can({ kind: 'feed' }), can({ kind: 'github' })], [true, true, true, true], 'one-of-a-kind views open again');
eq([can({ kind: 'course', course: 'c1' }), can({ kind: 'course', course: 'gone' })], [true, false], 'a course the catalogue knows');
eq([can({ kind: 'profile', ref: null }), can({ kind: 'profile', ref: 'f1' }), can({ kind: 'profile', ref: 'f9' })], [true, true, false], 'my profile, a friend’s, not a former friend’s');
eq([can({ kind: 'editor', ref: 'd1' }), can({ kind: 'editor', ref: 'd9' })], [true, false], 'a writing that still exists');
eq([can({ kind: 'document', ref: { path: 'a/b.pdf' } }), can({ kind: 'document', ref: { path: 'x.pdf' } }), can({ kind: 'document', ref: { file: 'ab' } }), can({ kind: 'document', ref: { file: 'cd' } })],
  [true, false, true, false], 'a file that is still there; one whose file is gone is skipped');
eq(can({ kind: 'nothing' }), false, 'an unknown kind is skipped');

// ---- where a dragged rail lands
const zone = (x, y, place) => { context.__z = [x, y, place]; return run('railZone(__z[0], __z[1], __z[2], 60, 1440)'); };
eq([zone(600, 90, 'left'), zone(600, 400, 'left'), zone(40, 90, 'left')], ['top', null, null], 'from the left: near the top edge');
eq([zone(40, 400, 'top'), zone(600, 400, 'top'), zone(40, 100, 'top')], ['left', null, null], 'from the top: near the left edge');
eq([run('histAgo(10_000)'), run('histAgo(5 * 60_000)'), run('histAgo(3 * 3_600_000)')], ['τώρα', '5 λεπ.', '3 ώρ.'], 'how long ago, in Greek');
context.lang = 'en';
eq([run('histAgo(0)'), run('histAgo(61_000)')], ['now', '1 min'], 'and in English');

// ---- the words: every key in both languages, and the wiring the design names
const words = run('histWords');
eq(Object.keys(words.el).sort(), Object.keys(words.en).sort(), 'every word in both languages');
const src = read('web/navhistory.js'), dock = read('web/docking.js'), shell = read('web/shell.js'), chatJs = read('web/chat.js'), pm = read('web/pm.js'), app = read('web/app.js');
ok(!/localStorage|fetch\(|XMLHttpRequest|api\(/.test(src), 'the history is never written to disk or sent: session storage only');
ok(src.includes('sessionStorage.setItem(HIST_STORE'), 'kept in the session');
for (const fn of ['function dockOpen', 'function dockActivate', 'function dockMove', 'function dockClose', 'function dockShowView']) {
  const body = dock.slice(dock.indexOf(fn), dock.indexOf('\n}\n', dock.indexOf(fn)));
  ok(body.includes('histNote()'), fn + ' records the place');
}
ok(shell.includes("shellTabDraw(body, key, c, t);\n    if (typeof histNote === 'function') histNote();"), "a course's tab records the place");
ok(chatJs.includes("if(typeof histNote==='function')histNote(); // S2a: a channel is a place"), 'a channel records the place');
ok(pm.includes("pmThread(id);if(typeof histNote==='function')histNote();}"), 'a conversation records the place');
ok(app.includes("workspaceUsable=true;if(typeof histBoot==='function')histBoot();"), 'it starts after the layout and the catalogue, not at the first paint');
ok(read('web/index.html').includes('<script defer src="/shell.js"></script><script defer src="/navhistory.js"></script>'), 'the page loads it after the shell');
ok(read('desmou/api/server.py').includes("'/navhistory.js': ('navhistory.js'"), 'the server serves it');
// Every top-level name of the file is its own: a function of the same name in another script would replace it, or be replaced (the
// Navigator's navView and navButton were, before the names took the prefix «hist»).
const declared = [...src.matchAll(/^(?:async\s+)?(?:function|const|let)\s+([A-Za-z_$][\w$]*)/gm)].map((m) => m[1]);
const others = fs.readdirSync(path.join(__dirname, '..', 'web')).filter((f) => f.endsWith('.js') && f !== 'navhistory.js').map((f) => read('web/' + f));
const clashes = declared.filter((n) => others.some((o) => new RegExp('^(?:async\\s+)?(?:function|const|let|var)\\s+' + n.replace('$', '\\$') + '\\b', 'm').test(o)));
eq(clashes, [], 'no top-level name shared with another script');
ok(declared.length > 30, 'the names were read: ' + declared.length);
console.log('test_navhistory_js: %d checks passed', checks);
