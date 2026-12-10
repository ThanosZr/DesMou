'use strict';
// Contract of S2b (web/spaces.js; docs/DESMOU_NAVIGATION_SPACES_DESIGN.md §3): which view kind belongs where, Forum and Discord in both
// rails (D420 (2)), a space is a filter (nothing closed: the groups' active views are remembered per space and come back), a view of the
// other space switches to it, a separate window is outside the filter, Alt+1/2/3 never while typing, the choice saved once per switch.
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const ROOT = path.join(__dirname, '..'), WEB = path.join(ROOT, 'web');
const read = (f) => fs.readFileSync(path.join(WEB, f), 'utf8');
let checks = 0;
const ok = (v, m) => { assert.ok(v, m); checks++; };
const plain = (x) => JSON.parse(JSON.stringify(x));
const eq = (a, b, m) => { assert.deepEqual(plain(a), plain(b), m); checks++; };
for (const banned of ['innerHTML', 'outerHTML', 'insertAdjacentHTML', 'document.write', 'eval(', 'new Function', 'fetch(', 'XMLHttpRequest', 'WebSocket'])
  ok(!read('spaces.js').includes(banned), 'spaces.js must not use ' + banned);

const listeners = {}, saved = [], notes = [];
const html = { dataset: {} };
const said = [];
const el = () => ({ dataset: {}, classList: { add() {}, remove() {} }, setAttribute() {}, append() {}, set textContent(v) { said.push(v); } });
const document = { documentElement: html, body: { append() {} }, querySelector: () => null, querySelectorAll: () => [], getElementById: () => null, createElement: el,
  addEventListener: (k, f) => { listeners[k] = f; } };
const groups = [
  { id: 'left', place: 'left', active: 'c1', tabs: [{ id: 'c1', kind: 'course' }, { id: 'ch', kind: 'chat' }, { id: 'h', kind: 'home' }] },
  { id: 'right', place: 'right', active: 'f', tabs: [{ id: 'f', kind: 'feed' }, { id: 'd', kind: 'docs' }] },
  { id: 'w1', place: 'window', active: 'p', tabs: [{ id: 'p', kind: 'profile' }] },
];
const ctx = vm.createContext({
  console, lang: 'el', document, groups, setTimeout: () => 1, clearTimeout() {},
  dockNormalize: () => { for (const g of groups) { const vis = g.tabs.filter((t) => ctx.spaceShows(g, t)); if (!vis.some((t) => t.id === g.active)) g.active = vis.at(-1)?.id ?? null; } },
  render: () => {}, histNote: () => notes.push(1), settingsWorkspaceSave: (p) => { saved.push(p); return Promise.resolve(true); },
  JSON, Math, Number, Set, Map, Object, Array, String, RegExp, Promise,
});
vm.runInContext(read('spaces.js'), ctx, { filename: 'spaces.js' });
const run = (code) => vm.runInContext(code, ctx);

// ---------------------------------------------------------------- where each kind belongs
const kinds = fs.readFileSync(path.join(ROOT, 'desmou/core/docking.py'), 'utf8').match(/^KINDS = \(([^)]*)\)/m)[1].match(/'([a-z]+)'/g).map((x) => x.slice(1, -1));
const C = run('[...SPACE_KINDS.courses]'), M = run('[...SPACE_KINDS.community]');
ok([...C, ...M].every((k) => kinds.includes(k)), 'every kind of a space is a view kind of desmou/core/docking.py');
ok(!C.some((k) => M.includes(k)), 'no kind in both');
eq(kinds.filter((k) => !C.includes(k) && !M.includes(k)).sort(), ['features', 'forum', 'help', 'home', 'navigator'].sort(), 'shared: home, help, what DesMou does, the Navigator, the Forum');
for (const [kind, space, want] of [['course', 'courses', true], ['course', 'community', false], ['chat', 'community', true], ['chat', 'courses', false],
  ['home', 'courses', true], ['home', 'community', true], ['forum', 'community', true], ['profile', 'all', true], ['docs', 'all', true]])
  eq(run(`spaceAllows(${JSON.stringify(kind)}, ${JSON.stringify(space)})`), want, `${kind} in ${space}`);
eq(run(`[spaceOfKind('docs'), spaceOfKind('feed'), spaceOfKind('home')]`), ['courses', 'community', null], 'the space of a kind');
const menu = fs.readFileSync(path.join(ROOT, 'desmou/core/settings.py'), 'utf8').match(/^MENU_IDS = \(([^)]*)\)/m)[1].match(/'([a-z]+)'/g).map((x) => x.slice(1, -1));
const RC = run('[...SPACE_RAIL.courses]'), RM = run('[...SPACE_RAIL.community]');
ok([...RC, ...RM].every((id) => menu.includes(id)), 'rail buttons of desmou/core/settings.py MENU_IDS');
ok(['forum', 'discord'].every((id) => RC.includes(id) && RM.includes(id)), 'Forum and Discord in both rails (D420 (2))');
ok(['chat', 'feed', 'profile'].every((id) => RM.includes(id) && !RC.includes(id)), 'the community rail');
ok(['planner', 'docs', 'organize', 'github', 'inbox'].every((id) => RC.includes(id) && !RM.includes(id)), 'the study rail');
eq(menu.filter((id) => !RC.includes(id) && !RM.includes(id)), [], 'every rail button is in a space');

// ---------------------------------------------------------------- a filter, remembered per space
eq(run('spaceNow()'), 'all', '«Όλα μαζί» at the first start');
ok(run(`spaceSet('community')`), 'switched');
eq(html.dataset.space, 'community', 'the page says the space');
eq(groups.map((g) => g.active), ['h', 'f', 'p'], 'a course view hides behind (the group shows its last allowed view), the window keeps its view');
eq(groups[0].tabs.length + groups[1].tabs.length + groups[2].tabs.length, 6, 'nothing closed');
eq(saved.at(-1), { space: 'community' }, 'saved');
run(`groups[0].active = 'ch'`);
run(`spaceSet('courses')`);
eq(groups.map((g) => g.active), ['c1', 'd', 'p'], 'back in «Μαθήματα»: its active views as they were');
run(`spaceSet('community')`);
eq(groups.map((g) => g.active), ['ch', 'f', 'p'], 'and «Κοινότητα» its own');
eq(run(`spaceShows(groups[2], { kind: 'course' })`), true, 'a separate window is outside the filter');
const n = saved.length;
ok(run(`spaceSet('community')`) && saved.length === n, 'the same space: nothing saved');
eq(run(`spaceSet('nowhere')`), false, 'an unknown space is refused');
// ---------------------------------------------------------------- crossing
eq(run(`spaceFor('chat')`), false, 'a view of this space: no switch');
ok(run(`spaceFor('course')`), 'a course from «Κοινότητα» switches');
eq(run('spaceNow()'), 'courses', 'to «Μαθήματα»');
eq(said.at(-1), '→ Μαθήματα', 'and says so for a moment');
run(`spaceSet('all', { save: false })`);
ok(html.dataset.space === undefined, '«Όλα μαζί» writes no attribute');
ok(notes.length >= 4, 'each switch is a place for back and forward');
// ---------------------------------------------------------------- keys
run('spaceInstall()');
const key = (e) => { let stopped = false; listeners.keydown({ altKey: true, ctrlKey: false, metaKey: false, shiftKey: false, target: { tagName: 'DIV' }, preventDefault: () => { stopped = true; }, ...e }); return stopped; };
ok(key({ key: '2' }) && run('spaceNow()') === 'community', 'Alt+2: «Κοινότητα»');
ok(!key({ key: '1', target: { tagName: 'TEXTAREA' } }) && run('spaceNow()') === 'community', 'not while typing');
ok(key({ key: '3' }) && run('spaceNow()') === 'all', 'Alt+3: «Όλα μαζί»');
ok(!key({ key: '1', ctrlKey: true }), 'Ctrl+Alt is not ours');
const W = run('SPACE_WORDS');
eq(Object.keys(W.en).sort(), Object.keys(W.el).sort(), 'the same words in EN and EL');
console.log(`spaces: ${checks} checks passed`);
