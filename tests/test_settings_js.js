'use strict';
// Contract test of web/settings.js without a browser: R57 course-list groups and filters,
// the R-18 draft selection and the D087 fallback. Not browser or end-to-end acceptance.
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../web/settings.js'), 'utf8');
const rendered = [];
const context = vm.createContext({ console, setInterval: () => 1, clearInterval() {}, lang: 'en', childNonce: null, connected: true, data: null,
  JSON, Math, Number, Set, Map, WeakMap, Object, Array, String, URL, structuredClone });
vm.runInContext(source, context);
vm.runInContext(fs.readFileSync(path.join(__dirname, '../web/forum.js'), 'utf8'), context); // forumHost for the Forum checks
const run = (code) => vm.runInContext(code, context);
let checks = 0;
const eq = (a, b, m) => { assert.deepEqual(JSON.parse(JSON.stringify(a)), b, m); checks++; };

const courses = [
  { id: 'c1', title: 'Ανάλυση Ι', semesters: [1] },
  { id: 'c2', title: 'Signals', semesters: [3] },
  { id: 'c3', title: 'Ηλεκτρομαγνητισμός', semesters: [4, 6] },
  { id: 'c4', title: 'Elective', semesters: [7, 9] },
  { id: 'c5', title: 'Άγνωστο εξάμηνο', semesters: [], unresolved: true },
];
const snapshot = {
  exams: [{ course_id: 'c1', year: 2024 }, { course_id: 'c1', year: 2023 }, { course_id: 'c3', year: 2024 }, { course_id: 'c5', year: null }],
  folders: [{ course_id: 'c2', year: null }], artifacts: [{ course_id: 'c4', year: 2021 }],
};
context.courses = courses; context.snapshot = snapshot;
const groups = (cfg) => run(`settingsCourseGroups(courses, snapshot, ${JSON.stringify({ favorites: [], filter: 'all', group: 'none', year_basis: 'study', ...cfg })})`)
  .map((g) => [g.kind, g.key, g.courses.map((c) => c.id)]);

eq(groups({}), [[null, null, ['c1', 'c2', 'c3', 'c4', 'c5']]], 'default: one ungrouped list in catalogue order');
eq(groups({ group: 'semester' }), [['semester', 1, ['c1']], ['semester', 3, ['c2']], ['semester', 4, ['c3']], ['semester', 6, ['c3']],
  ['semester', 7, ['c4']], ['semester', 9, ['c4']], ['unknown', '?', ['c5']]], 'a course is listed under each of its semesters');
eq(groups({ group: 'year', year_basis: 'study' }), [['year', 1, ['c1']], ['year', 2, ['c2', 'c3']], ['year', 3, ['c3']], ['year', 4, ['c4']],
  ['year', 5, ['c4']], ['unknown', '?', ['c5']]], 'year of study: semesters 1-2 -> 1, 3-4 -> 2, ...');
eq(groups({ group: 'year', year_basis: 'exam' }), [['exam_year', 2024, ['c1', 'c3']], ['exam_year', 2021, ['c4']],
  ['unknown', '?', ['c2', 'c5']]], 'exam year: once per course under its newest exam year, newest first; no dated exam or file -> unknown');
eq(groups({ filter: 'favorites', favorites: ['c3', 'c9'] }), [[null, null, ['c3']]], 'favourites only');
eq(groups({ filter: 'favorites', favorites: [] }), [[null, null, []]], 'no favourites: empty list');
eq(groups({ filter: 'material' }), [[null, null, ['c1', 'c2', 'c3', 'c4', 'c5']]], 'every synthetic course has a row');
context.snapshot = { exams: [{ course_id: 'c1', year: 2024 }], folders: [], artifacts: [] };
eq(groups({ filter: 'material', group: 'semester' }), [['semester', 1, ['c1']]], 'material filter, then grouping');
eq(groups({ group: 'year', year_basis: 'exam', filter: 'favorites', favorites: ['c2'] }), [['unknown', '?', ['c2']]], 'filters combine with grouping');
context.snapshot = null;
eq(groups({ group: 'year', year_basis: 'exam' }), [['unknown', '?', ['c1', 'c2', 'c3', 'c4', 'c5']]], 'no cache yet');

// Labels, both languages.
eq(run(`[settingsGroupLabel({kind:'year',key:2}),settingsGroupLabel({kind:'semester',key:3}),settingsGroupLabel({kind:'exam_year',key:2024}),settingsGroupLabel({kind:'unknown',key:'?'})]`),
  ['Year 2', 'Semester 3', 'Latest exams 2024', 'Unknown']);
run("lang='el'");
eq(run(`[settingsGroupLabel({kind:'year',key:2}),settingsGroupLabel({kind:'semester',key:3}),settingsGroupLabel({kind:'unknown',key:'?'})]`), ['2ο έτος', '3ο εξάμηνο', 'Άγνωστο']);
run("lang='en'");

// Client-side relay check mirrors desmou/core/settings.py (the server validates again).
for (const [url, route, ok] of [['', 'maintainer', true], ['', 'relay', false], ['https://desmou-submit.example.workers.dev', 'relay', true],
  ['http://relay.example.org', 'relay', false], ['https://relay.example.org/?q=1', 'maintainer', false], ['https://user' + String.fromCharCode(64) + 'relay.example.org', 'relay', false]])
  eq(run(`settingsValid({...SETTINGS_DEFAULTS, contribution:{route:${JSON.stringify(route)}, relay_url:${JSON.stringify(url)}, license:'CC0-1.0'}})`), ok, url);

// Forum (links only): default ΣΗΜΜΥ address; search with {q} once on the same host; course links on that host.
for (const [forum, ok] of [[{ url: 'https://shmmy.ntua.gr/forum/', search: '', courses: {} }, true],
  [{ url: 'https://shmmy.ntua.gr/forum/', search: 'https://shmmy.ntua.gr/forum/search.php?keywords={q}', courses: { c1: 'https://shmmy.ntua.gr/forum/viewtopic.php?t=1#p2' } }, true],
  [{ url: '', search: '', courses: {} }, true], [{ url: 'http://shmmy.ntua.gr/forum/', search: '', courses: {} }, false],
  [{ url: 'https://shmmy.ntua.gr/forum/', search: 'https://shmmy.ntua.gr/forum/search.php?keywords=x', courses: {} }, false],
  [{ url: 'https://shmmy.ntua.gr/forum/', search: 'https://other.example.org/s?q={q}', courses: {} }, false],
  [{ url: 'https://shmmy.ntua.gr/forum/', search: '', courses: { c1: 'https://other.example.org/t/1' } }, false],
  [{ url: 'https://shmmy.ntua.gr:443/forum/', search: '', courses: {} }, false],
  [{ url: '', search: '', courses: { c1: 'https://shmmy.ntua.gr/forum/t/1' } }, false]])
  eq(run(`settingsValid({...SETTINGS_DEFAULTS, forum:${JSON.stringify(forum)}})`), ok, JSON.stringify(forum));

// R-18: only unsaved forms of planner views are kept (not the choice/filter state).
context.dockTabs = () => [{ kind: 'planner', planner: { forms: new Map([['note:new', { text: 'x' }], ['task:new', { title: '' }], ['choices', { course: 'c' }]]),
  baselines: new Map([['note:new', '{"text":""}'], ['task:new', '{"title":""}'], ['choices', '{}']]) } }, { kind: 'course' }];
eq(run('plannerDraftsCollect()'), { 'note:new': { text: 'x' } });

// D087: the default and a reopened saved window use the full render.
context.render = () => rendered.push('full');
context.dockFrames = new Map([['w2', {}]]);
context.dockGroup = (id) => ({ id, tabs: [{ id: 'v' }], active: 'v' });
context.dockVisible = (g) => g.tabs;
context.dockRenderGroup = (g, section, t) => rendered.push('group:' + g.id + ':' + t.id);
context.windowsRenderTitles = () => rendered.push('titles');
context.windowMenuUpdate = () => rendered.push('menu');
run("settingsAttachRender({g:'w1', section:{dataset:{}}})");
run("settingsValue.experimental.attach_render='targeted'");
run("settingsAttachRender({g:'w1', section:{dataset:{}}})");
run("settingsAttachRender({g:'w2', section:{dataset:{}}})");
run("settingsAttachRender({g:'w1', section:null})");
eq(rendered, ['full', 'group:w1:v', 'titles', 'menu', 'full', 'full']);

// Size: grouping 200 and 2000 synthetic courses with 25 exams each (pure part of a refresh).
for (const n of [200, 2000]) {
  const many = Array.from({ length: n }, (_, i) => ({ id: 'k' + i, title: (i % 2 ? 'Μάθημα ' : 'Course ') + i, semesters: i % 11 ? [1 + (i % 10)] : [] }));
  const exams = many.flatMap((c, i) => Array.from({ length: 25 }, (_, j) => ({ course_id: c.id, year: 2000 + ((i + j) % 25) })));
  context.many = many; context.manySnapshot = { exams, folders: [], artifacts: [] };
  const times = [];
  for (const cfg of ['semester', 'study', 'exam', 'exam', 'study', 'semester'].flatMap((x) => Array(5).fill(x))) {
    const t0 = performance.now();
    const out = run(`settingsCourseGroups(many, manySnapshot, {favorites:[], filter:'all', group:${JSON.stringify(cfg === 'semester' ? 'semester' : 'year')}, year_basis:${JSON.stringify(cfg === 'exam' ? 'exam' : 'study')}})`);
    times.push(performance.now() - t0);
    assert.ok(out.length > 0); checks++;
  }
  times.sort((a, b) => a - b);
  console.log(JSON.stringify({ settings_groups: n, samples: times.length, p50_ms: +times[Math.floor(times.length / 2)].toFixed(3), p95_ms: +times[Math.ceil(times.length * 0.95) - 1].toFixed(3) }));
}

// T007 slice 4 (D126): course -> Forum mapping: your link > reviewed default > search; pasted lines.
{
  const F = 'https://forum.example.org';
  context.mapCourses = [
    { id: 'c1', title: 'Σήματα και Συστήματα', titles: ['Σήματα και Συστήματα'], codes: ['3.3.3110.3'] },
    { id: 'c2', title: 'Μεταγλωττιστές', titles: ['Μεταγλωττιστές'], codes: ['3.4.3186.8'] },
    { id: 'c3', title: 'Σήματα ΙΙ', titles: ['Σήματα ΙΙ'], codes: [] },
  ];
  run(`settingsValue.forum.url = ${JSON.stringify(F)}; settingsValue.forum.search = ''; settingsValue.forum.courses = {c1: '${F}/t/1'}; FORUM_DEFAULTS.c2 = '${F}/t/2'; FORUM_DEFAULTS.c3 = 'https://other.example.org/t/3';`);
  eq(run('mapCourses.map(c => forumCourseLinkOf(c))'), [{ link: F + '/t/1', kind: 'yours' }, { link: F + '/t/2', kind: 'default' }, { link: null, kind: null }], 'yours, the reviewed default, a default on another host ignored');
  run(`settingsValue.forum.search = '${F}/search?q={q}'`);
  eq(run('forumCourseLinkOf(mapCourses[2])'), { link: F + '/search?q=%CE%A3%CE%AE%CE%BC%CE%B1%CF%84%CE%B1%20%CE%99%CE%99', kind: 'search' }, 'search as the last fallback');
  const text = ['# comment', `Σήματα και Συστήματα | ${F}/t/10`, `3.4.3186.8 | Μεταγλωττιστές | ${F}/t/20`, `${F}/t/30 Σήματα ΙΙ`, `σηματα ιι;${F}/t/31`,
    `Άγνωστο μάθημα | ${F}/t/40`, `Σήματα | ${F}/t/41`, `Μεταγλωττιστές | https://other.example.org/x`, 'no link here', '3186\t' + F + '/t/21'].join('\n');
  const p = run(`forumParseMapping(${JSON.stringify(text)}, mapCourses, 'forum.example.org')`);
  eq(p.matched.map((m) => [m.id, m.link]), [['c1', F + '/t/10'], ['c2', F + '/t/20'], ['c3', F + '/t/30'], ['c3', F + '/t/31'], ['c2', F + '/t/21']], 'by title, code, link first, accents/case, 4-digit id');
  eq(p.unmatched, [`Άγνωστο μάθημα | ${F}/t/40`, `Σήματα | ${F}/t/41`], 'unknown or ambiguous (two courses) stay unmatched');
  eq(p.invalid, [`Μεταγλωττιστές | https://other.example.org/x`, 'no link here'], 'another host or no link');
  const out = run('forumMappingText(mapCourses)');
  assert.ok(out.includes(`3.3.3110.3 | Σήματα και Συστήματα | ${F}/t/1`) && out.includes(`3.4.3186.8 | Μεταγλωττιστές | ${F}/t/2`) && !out.includes('other.example.org')); checks++;
  eq(run(`forumParseMapping(${JSON.stringify(out)}, mapCourses, 'forum.example.org').matched.map(m => m.id)`), ['c1', 'c2'], 'the copied mapping reads back');
  run(`settingsValue.forum.courses = {}; settingsValue.forum.search = ''; delete FORUM_DEFAULTS.c2; delete FORUM_DEFAULTS.c3;`);
}
// U2 (D272): which menu buttons are hidden now; never all of them; accents ignored when Ctrl+K matches a hidden one.
const present = JSON.stringify(['home', 'help', 'sync', 'cancel']);
eq(run(`settingsMenuHiddenNow({menu_only: false, menu_hidden: ['sync']}, ${present})`), [], 'all buttons: nothing hidden, the choice kept');
eq(run(`settingsMenuHiddenNow({menu_only: true, menu_hidden: ['sync', 'cancel']}, ${present})`), ['sync', 'cancel'], 'only the chosen');
eq(run(`settingsMenuHiddenNow({menu_only: true, menu_hidden: ['sync', 'forum']}, ${present})`), ['sync'], 'a button not on this page is ignored');
eq(run(`settingsMenuHiddenNow({menu_only: true, menu_hidden: ['home', 'help', 'sync', 'cancel']}, ${present})`), [], 'never an empty menu');
eq(run(`settingsMenuHiddenNow(null, ${present})`), [], 'no settings yet: all shown');
eq(run(`[settingsMenuFold('Βοήθεια'), settingsMenuFold('  ΑΝΑΝΈΩΣΗ '), settingsMenuFold('Documents · Editor')]`), ['βοηθεια', 'ανανεωση', 'documents · editor'], 'folded for matching');
eq(run(`SETTINGS_DEFAULTS.workspace`), { grouping: 'course', collapse_others: true, font: 'system', menu: [], menu_hidden: [], menu_only: false, theme: 'system', text_size: 'normal', intro: true, rail: 'color', rail_chosen: false, rail_place: 'left', courses_panel: 'popup', space: 'all', hide: [], scene: true, globe: 'off', scene_engine: 'street', scene_quality: 'auto', flight_music: true, flight_loop: true, flight_sound: false, flight_effects: true, flight_photo: 'panorama', flight_hd: false }, 'the defaults carry the two U2 fields and the theme (D2); the layout is no longer a setting (D346: the classic layout was removed); S2: the coloured rail at the left');
// D2, D346: the five themes (the system's, light, and the dark in three depths: dim, dark, black), applied to the page as data-theme; anything else reads as the system's.
context.document = { documentElement: { dataset: {} } };
eq(run(`SETTINGS_THEMES`), ['system', 'light', 'dim', 'dark', 'black'], 'the five themes');
for (const [t, want] of [['dark', 'dark'], ['black', 'black'], ['dim', 'dim'], ['light', 'light'], ['system', 'system'], ['navy', 'system'], [undefined, 'system']]) {
  eq(run(`(()=>{settingsValue={workspace:{theme:${JSON.stringify(t)}}};settingsThemeApply();return document.documentElement.dataset.theme;})()`), want, 'theme ' + t);
}
for (const l of ['en', 'el']) { context.lang = l; eq(run(`['theme','th_system','th_light','th_dim','th_dark','th_black'].every(k=>sw(k)&&sw(k)!==k)`), true, 'theme words in ' + l); }
context.lang = 'en';
// D365: the text size of the whole interface: five steps, applied as data-size next to data-font (every window); anything else reads as normal.
eq(run(`SETTINGS_TEXT_SIZES`), ['small', 'normal', 'large', 'larger', 'largest'], 'the five text sizes');
context.document = { documentElement: { dataset: {} } };
for (const [z, want] of [['small', 'small'], ['large', 'large'], ['larger', 'larger'], ['largest', 'largest'], ['normal', 'normal'], ['huge', 'normal'], [undefined, 'normal']]) {
  eq(run(`(()=>{settingsValue={workspace:{font:'system',text_size:${JSON.stringify(z)}}};settingsFontApply();return document.documentElement.dataset.size+'/'+document.documentElement.dataset.font;})()`), want + '/system', 'text size ' + z);
}
for (const l of ['en', 'el']) { context.lang = l; eq(run(`['textsize','ts_small','ts_normal','ts_large','ts_larger','ts_largest'].every(k=>sw(k)&&sw(k)!==k)`), true, 'text size words in ' + l); }
context.lang = 'en';
// D346: «Νέα» is the only layout: every window carries data-shell=new, and no `shell` setting exists any more.
eq(run(`typeof SETTINGS_SHELLS + typeof settingsShell`), 'undefinedundefined', 'no layout choice is left');
eq(run(`'shell' in SETTINGS_DEFAULTS.workspace`), false, 'the defaults have no shell');
run(`settingsValue=JSON.parse(JSON.stringify(SETTINGS_DEFAULTS))`);
delete context.document;
// U1 (D272): a row's star names its course; the course page's star keeps its short name.
context.lang = 'el';
eq(run(`[settingsStarLabel('Σήματα και Συστήματα'), settingsStarLabel(), settingsStarLabel('')]`), ['Αγαπημένο: Σήματα και Συστήματα', 'Αγαπημένο μάθημα', 'Αγαπημένο μάθημα'], 'star labels (el)');
context.lang = 'en';
eq(run(`[settingsStarLabel('Signals $& Systems'), sw('favoriteAdd'), sw('favoriteRemove')]`), ['Favourite: Signals $& Systems', 'Add to favourites', 'Remove from favourites'], 'star labels (en), a title with $& kept as it is');
// S2 (D414 (b), D412 (3)): the rail's colour and place are put on the page; an unknown value reads as the default (colour, left).
{
  const doc = { documentElement: { dataset: {} } };
  context.document = doc;
  context.windowsDocs = () => [doc];
  for (const [w, want] of [[{ rail: 'color', rail_place: 'left' }, ['color', 'left']], [{ rail: 'mono', rail_place: 'top' }, ['mono', 'top']], [{ rail: 'x', rail_place: 'y' }, ['color', 'left']], [{}, ['color', 'left']]]) {
    context.__w = w;
    run(`settingsValue = Object.assign(JSON.parse(JSON.stringify(SETTINGS_DEFAULTS)), { workspace: Object.assign({}, SETTINGS_DEFAULTS.workspace, { rail: undefined, rail_place: undefined }, __w) }); settingsFontApply()`);
    eq([doc.documentElement.dataset.rail, doc.documentElement.dataset.railPlace], want, 'rail and place applied: ' + JSON.stringify(w));
  }
  delete context.windowsDocs;
}
// D571. The first save finishes after Alt+2. Its response must not reopen
// Courses, and a third selection before the timer fires must win.
{
  const calls = [], timers = [], writes = [];
  context.spaceSet = (space, opts) => calls.push([space, opts.save, opts.quiet]);
  context.setTimeout = (cb, ms) => timers.push([cb, ms]);
  context.capture = value => writes.push(value.workspace.space);
  run(`settingsValue = JSON.parse(JSON.stringify(SETTINGS_DEFAULTS));
       settingsLoaded = settingsBusy = true;
       settingsWorkspaceSave({space:'community'});
       settingsValue.workspace.space='courses';
       settingsFontApply();
       settingsBusy=false;`);
  eq(calls, [['community',false,true]], 'a late Courses acknowledgement keeps Community visible');
  eq(run('settingsValue.workspace.space'), 'courses', 'the saved snapshot is unchanged');
  run(`settingsSave=async next=>{capture(next);return true;};
       settingsWorkspaceSave({space:'all'});
       settingsFontApply();`);
  eq(calls.at(-1), ['all',false,true], 'All remains visible while the timer is pending');
  eq(timers.map(t=>t[1]), [150], 'one pending save');
  timers[0][0]();
  eq(writes, ['all'], 'the latest choice wins before the timer fires');
  eq(run('settingsWorkspacePending'), null, 'the queue drained');
  run('settingsFontApply()');
  eq(calls.at(-1), ['courses',false,true], 'without a pending request, apply the saved value');
}
console.log(`settings JS contract: ${checks} checks passed`);
