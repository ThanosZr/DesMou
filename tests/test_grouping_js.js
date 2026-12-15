'use strict';
// Contract of the grouping of open views (USER D247/D249) over the real placement model
// (web/docking.js + windows.js) in a synthetic DOM: the key of every kind of view, the tabs of
// one course side by side, a new view of a course beside that course, a course or a document
// opened again shown instead of copied, Documents · Editor per course with its own form, the
// other courses folded while one is in use, a closed tab replaced by a tab of the same course,
// the editor of course A untouched while course B's editor is used, gathering every window,
// grouping by kind, and "by hand" exactly as before. Not browser acceptance (tools/grouping_e2e.py).
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const source = fs.readFileSync(path.join(__dirname, '../web/app.js'), 'utf8');
const split = { value: '50' };
const context = vm.createContext({
  open: () => null, location: { hash: '#synthetic:el', pathname: '/' }, history: { replaceState() {} },
  document: { getElementById: (id) => (id === 'split' ? split : null), documentElement: { style: { setProperty() {} } } },
  console, crypto: globalThis.crypto, performance, setTimeout: () => 0, clearTimeout() {},
  screen: { availLeft: 0, availTop: 0, availWidth: 1920, availHeight: 1080 }, screenX: 10, screenY: 10,
  outerWidth: 1200, outerHeight: 900, innerWidth: 1200, innerHeight: 844,
});
context.window = context;
for (const file of ['docking.js', 'windows.js', 'settings.js', 'forum.js', 'navigator.js'])
  vm.runInContext(fs.readFileSync(path.join(__dirname, '../web', file), 'utf8'), context);
vm.runInContext(source.slice(0, source.indexOf("document.addEventListener('keydown'")), context);
const run = (code) => vm.runInContext(code, context);
let checks = 0;
const plain = (v) => (v === undefined ? v : JSON.parse(JSON.stringify(v)));
const eq = (a, b, m) => { assert.deepEqual(plain(a), plain(b), m); checks++; };
const ok = (v, m) => { assert.ok(v, m); checks++; };

// The catalogue, the documents and the attachments as the page has them once loaded.
run('dockGroupingReady=true'); // the settings were read (USER D249: nothing is re-arranged before)
run(`render=()=>{};connected=true;var changed=0;dockChanged=()=>{changed++};dockStatus=()=>{};plannerMayClose=()=>true;docsMayClose=()=>true;
data={courses:[{id:'A',title:'Σήματα και Συστήματα'},{id:'B',title:'Ηλεκτρικά Κυκλώματα'}],
  artifacts:[{path:'1o/A/2024/feb.pdf',course_id:'A'},{path:'2o/B/2023/jun.pdf',course_id:'B'}],exams:[]};
var META={'doc-${'a'.repeat(32)}':{course_id:'A',title:'Λύση Α'},'doc-${'b'.repeat(32)}':{course_id:'B',title:'Λύση Β'},'doc-${'c'.repeat(32)}':{course_id:null,title:'Σημειώσεις'}};
docsMeta=id=>META[id]||null;docsTitle=id=>META[id]?.title||'?';
inboxFiles={attachments:[{sha256:'${'1'.repeat(64)}',course_id:'B'},{sha256:'${'2'.repeat(64)}',course_id:'A'},{sha256:'${'2'.repeat(64)}',course_id:'B'}]};`);
const pdfA = { snapshot: 's'.repeat(64), path: '1o/A/2024/feb.pdf', blob: 'a'.repeat(40) };
const pdfB = { snapshot: 's'.repeat(64), path: '2o/B/2023/jun.pdf', blob: 'b'.repeat(40) };
const edA = 'doc-' + 'a'.repeat(32), edB = 'doc-' + 'b'.repeat(32), edN = 'doc-' + 'c'.repeat(32);
context.__pdfA = pdfA; context.__pdfB = pdfB;
const tabsOf = (g) => run(`groups.find(g=>g.id==='${g}').tabs.map(t=>t.kind+':'+(t.course||(typeof t.ref==='string'?t.ref.slice(4,5):t.ref?.path?.split('/')[1]||t.ref?.file?.slice(0,1)||'-')))`);
const focusKind = () => run('(()=>{const t=dockTabs().find(v=>v.id===dockFocus);return t.kind+":"+(t.course||t.ref?.path||t.ref||"")})()');

// 0. Before the settings are read nothing is grouped or re-arranged (a layout kept by hand stays).
run('dockGroupingReady=false');
eq(run('dockGrouping()'), 'manual', 'before the settings: as by hand');
run('dockGroupingReady=true');
// 1. The default is by course (USER D249) and its keys.
eq(run('dockGrouping()'), 'course', 'by course is the default');
eq(run('dockFoldOthers()'), true);
eq(run("dockKeyOf({kind:'course',course:'A'})"), 'c:A');
eq(run("dockKeyOf({kind:'docs',course:'B'})"), 'c:B');
eq(run("dockKeyOf({kind:'docs',course:null})"), null, 'Documents · Editor of all has no course');
eq(run(`dockKeyOf({kind:'document',ref:__pdfB})`), 'c:B', 'a catalogue PDF by its path');
eq(run(`dockKeyOf({kind:'editor',ref:'${edA}'})`), 'c:A', 'an editor by its document');
eq(run(`dockKeyOf({kind:'editor',ref:'${edN}'})`), null, 'a document of no course');
eq(run(`dockKeyOf({kind:'document',ref:{doc:'${edB}',pdf:'${'e'.repeat(64)}',name:'x.pdf'}})`), 'c:B', "a compiled PDF by its document");
eq(run(`dockKeyOf({kind:'document',ref:{file:'${'1'.repeat(64)}',name:'x.pdf'}})`), 'c:B', 'a private file attached to one course');
eq(run(`dockKeyOf({kind:'document',ref:{file:'${'2'.repeat(64)}',name:'y.pdf'}})`), null, 'attached to two courses: no single course');
for (const k of ['home', 'planner', 'chat', 'forum', 'inbox', 'help']) eq(run(`dockKeyOf({kind:'${k}'})`), null, k + ' belongs to no course');
eq(run("dockKeyLabel('c:A')"), 'Σήματα και Συστήματα');
eq(run("dockKeyLabel('c:zzz')"), 'zzz', 'an unknown course shows its id');
eq(run("dockKeyColor('c:A')===dockKeyColor('c:A')&&dockKeyColor('c:A')!=='grey'"), true, 'a stable colour per course');

// 2. Opening: a course opened again is shown, not copied; its PDF and editor join it.
run("dockOpen('home');dockOpen('course','A');dockOpen('course','B');dockOpen('course','A',{year:'2024',period:'feb'})");
eq(tabsOf('left'), ['home:-', 'course:A', 'course:B'], 'course A opened again: one view');
eq(run("dockTabs().find(t=>t.course==='A').year"), '2024', 'its selection applied to the open view');
eq(focusKind(), 'course:A');
run('dockOpen("document",JSON.parse(JSON.stringify(__pdfA)))');
eq(tabsOf('left'), ['home:-', 'course:A', 'document:A', 'course:B'], "course A's PDF beside course A, not at the end");
run('dockOpen("document",JSON.parse(JSON.stringify(__pdfA)))');
eq(run("dockTabs().filter(t=>t.kind==='document').length"), 1, 'the same PDF again: shown, not copied');
run(`dockOpen('editor','${edB}');dockOpen('editor','${edA}');dockOpen('editor','${edN}')`);
eq(tabsOf('left'), ['home:-', 'editor:c', 'course:A', 'document:A', 'editor:a', 'course:B', 'editor:b'], 'each editor under its course; one of no course first');

// A second view of course A is asked for explicitly: independent, beside it.
run("var __c=dockTabs().find(t=>t.course==='A'&&t.kind==='course');var __d=dockDuplicate(__c.id)");
eq(run("dockTabs().filter(t=>t.course==='A'&&t.kind==='course').length"), 2, 'a second view of a course on request');
eq(run("(()=>{const g=dockGroupOf(__d);const i=g.tabs.findIndex(t=>t.id===__d);return g.tabs[i-1].id===__c.id})()"), true, 'beside the first');
eq(run("dockTabs().find(t=>t.id===__d).year"), '2024', 'with the same selection to start from');
run("dockTabs().find(t=>t.id===__d).year='2023'");
eq(run('__c.year'), '2024', 'and independent of it');
run("dockClose(dockGroupOf(__d),dockTabs().find(t=>t.id===__d))");
// 3. The other courses fold while one is in use, and unfold when it is used again.
run(`dockShowView(dockTabs().find(t=>t.ref==='${edA}').id)`);
eq([run("dockFolded('c:A')"), run("dockFolded('c:B')")], [false, true], 'course A in use: B folded');
run(`dockShowView(dockTabs().find(t=>t.ref==='${edB}').id)`);
eq([run("dockFolded('c:A')"), run("dockFolded('c:B')")], [true, false], 'course B in use: A folded');
// USER D249 example: course A's editor is untouched while course B's is used, and comes back.
eq(run("dockLastOf.get('c:A')===dockTabs().find(t=>t.ref==='" + edA + "').id"), true, "course A remembers its editor");
eq(run("dockLastOf.get('c:B')===dockTabs().find(t=>t.ref==='" + edB + "').id"), true);
eq(run(`dockTabs().filter(t=>t.kind==='editor').map(t=>t.ref).sort()`), [edA, edB, edN].sort(), 'both editors stay open');
run("dockFold('c:A',false)");
eq(run("dockFolded('c:A')"), false, 'a chip unfolds by hand');
run("settingsValue.workspace.collapse_others=false");
run(`dockShowView(dockTabs().find(t=>t.course==='A'&&t.kind==='course').id)`);
eq(run("dockFolded('c:B')"), false, 'with the option off nothing folds by itself');
run("settingsValue.workspace.collapse_others=true;dockFocusKey=null");

// 4. A closed tab gives its place to the tab shown before it, else to the next tab of its course.
run(`dockShowView(dockTabs().find(t=>t.ref==='${edB}').id)`);
run(`dockShowView(dockTabs().find(t=>t.kind==='document').id)`);
run('dockClose(groups[0],dockTabs().find(t=>t.kind==="document"))');
eq(run("dockTabs().find(t=>t.id===groups[0].active).ref"), edB, 'back to the tab shown before (course B\'s editor)');
run(`dockShowView(dockTabs().find(t=>t.ref==='${edA}').id)`);
run(`dockClose(groups[0],dockTabs().find(t=>t.ref==='${edB}'))`);
eq(run("dockTabs().find(t=>t.id===groups[0].active).ref"), edA, 'a tab that was not shown closes without a change');
run('dockPrevOf.clear()');
run('dockClose(groups[0],dockTabs().find(t=>t.ref===' + JSON.stringify(edA) + '))');
eq(run("dockTabs().find(t=>t.id===groups[0].active).course"), 'A', 'with no tab before it: the next tab of course A, not of another course');
// A PDF opened beside an editor and moved to the other side leaves that editor shown (Documents).
run(`dockOpen('editor','${edN}')`);
run(`var __ed=dockFocus;dockOpen('document',{doc:'doc-${'c'.repeat(32)}',pdf:'${'f'.repeat(64)}',name:'n.pdf'});dockMove(dockFocus,'right')`);
eq(run("groups[0].active===__ed"), true, 'the editor stays shown where it was');
run("dockClose(groups[1],dockTabs().find(t=>t.ref?.name==='n.pdf'))");
run(`dockOpen('editor','${edB}')`);

// 5. Documents · Editor per course: one view each, reopened, kept in the layout.
run("dockOpen('docs','A');dockOpen('docs','B');dockOpen('docs');dockOpen('docs','A')");
eq(run("dockTabs().filter(t=>t.kind==='docs').map(t=>t.course).sort()"), [null, 'A', 'B'].sort(), 'one per course and one of all');
eq(run("dockTitle(dockTabs().find(t=>t.kind==='docs'&&t.course==='B'))").endsWith('Ηλεκτρικά Κυκλώματα'), true, 'titled with its course');
const snap = run('dockSnapshot()');
eq(snap.views.filter((v) => v.kind === 'docs').map((v) => v.ref).sort(), [null, 'A', 'B'].sort(), 'the course is the view ref in the layout');
run('dockRestore')(JSON.parse(JSON.stringify(snap)));
eq(plain(run('dockSnapshot()')), plain(snap), 'restore -> snapshot lossless');
eq(run("dockTabs().filter(t=>t.kind==='docs').map(t=>t.course).sort()"), [null, 'A', 'B'].sort());

// 6. Arrangement is stable and idempotent; a key that appears later (data loaded) is saved once.
const order = run("groups[0].tabs.map(t=>t.id)");
run('dockNormalize()');
eq(run("groups[0].tabs.map(t=>t.id)"), order, 'arranging again changes nothing');
run("data.artifacts.push({path:'3o/C/2022/sep.pdf',course_id:'A'})");
run("dockOpen('document',{snapshot:'s'.repeat(64),path:'3o/C/2022/sep.pdf',blob:'c'.repeat(40)})");
run("data.artifacts.pop();dockKeysSeen='';dockNormalize()");
eq(run("dockKeyOf(dockTabs().find(t=>t.ref?.path==='3o/C/2022/sep.pdf'))"), null, 'not in the catalogue (yet): no course');
// In the bottom area: the PDF of no course yet, course B, then course A's Documents.
run("dockMove(dockTabs().find(t=>t.course==='B'&&t.kind==='course').id,'bottom');dockMove(dockTabs().find(t=>t.ref?.path==='3o/C/2022/sep.pdf').id,'bottom');dockMove(dockTabs().find(t=>t.kind==='docs'&&t.course==='A').id,'bottom')");
eq(tabsOf('bottom'), ['document:C', 'course:B', 'docs:A']);
const before = run('changed');
run("data.artifacts.push({path:'3o/C/2022/sep.pdf',course_id:'A'});dockGroupingRefresh()");
eq(tabsOf('bottom'), ['document:C', 'docs:A', 'course:B'], 'the PDF learnt to be of course A: its run comes together');
ok(run('changed') > before, 'a key learnt later re-arranges and saves the layout');
const again = run('changed');
run('dockGroupingRefresh()');
eq(run('changed'), again, 'and only once');

// 7. Gathering: in-app windows (and separate ones) back into the main window.
run("dockPlace(dockTabs().find(t=>t.course==='B'&&t.kind==='course').id,'float');dockPlace(dockTabs().find(t=>t.kind==='docs'&&!t.course).id,'float')");
eq(run("groups.filter(g=>g.place==='float').length"), 2);
eq(run('dockGather()'), 2, 'two views gathered');
eq(run("groups.filter(g=>g.place==='float').length"), 0, 'no in-app window left');
eq(run('dockMessage'), 'gathered');
eq(run('dockGather()'), 0);
eq(run('dockMessage'), 'nothingToGather');

// 8. A new view of a course goes where that course already is (here the right area).
run("dockMove(dockTabs().find(t=>t.course==='B'&&t.kind==='course').id,'right')");
run(`dockShowView(dockTabs().find(t=>t.course==='B'&&t.kind==='course').id)`);
run('dockOpen("document",JSON.parse(JSON.stringify(__pdfB)))');
eq(run("dockGroupOf(dockTabs().find(t=>t.kind==='document'&&t.ref.path===__pdfB.path).id).id"), 'right', "course B's PDF opens beside course B");

// ...unless it is opened from a view of that course elsewhere (a click inside course B's page on
// the left): then beside that view, where the person clicked.
run("dockMove(dockTabs().find(t=>t.kind==='document'&&t.ref.path===__pdfB.path).id,'left');dockMove(dockTabs().find(t=>t.course==='B'&&t.kind==='course').id,'bottom')");
run("dockOpen('course','B');dockMove(dockTabs().find(t=>t.kind==='document'&&t.ref.path===__pdfB.path).id,'right')");
eq(run("dockGroupOf(dockFocus).id"), 'right', 'course B last used on the right');
run("var __page=dockTabs().find(t=>t.course==='B'&&t.kind==='course');document.activeElement={closest:s=>s==='.panel'?{dataset:{panelView:__page.id}}:null}");
run("dockOpen('document',{snapshot:'s'.repeat(64),path:'2o/B/2023/jun.pdf',blob:'d'.repeat(40)})");
eq(run("dockGroupOf(dockFocus).id"), run("dockGroupOf(__page.id).id"), 'opened beside the page it was clicked in');
run("document.activeElement=undefined");
// 9. The strip: grouped by course too; its own tab groups only by hand.
run("dockStripPlace(dockTabs().find(t=>t.kind==='docs'&&t.course==='A').id)");
eq(run("(()=>{const m={append(){}};dockStripMenuItems(m,dockTabs().find(t=>t.kind==='docs'&&t.course==='A'));return 'ok'})()"), 'ok');
eq(run("dockStripNewGroup(dockTabs().find(t=>t.kind==='docs'&&t.course==='A').id)!==null"), true, 'its groups are kept in the layout');

// 10. Closing a course's views: only that course.
run("dockCloseKey('c:B')");
eq(run("dockTabs().filter(t=>dockCourseOf(t)==='B').length"), 0, "course B's views closed");
ok(run("dockTabs().some(t=>dockCourseOf(t)==='A')"), "course A's views stay");

// 11. By kind: the same reuse, other keys.
run("var __p=settingsCopy();settingsValue.workspace.grouping='kind';dockGroupingApplied(__p)");
eq(run("dockKeyOf({kind:'course',course:'A'})"), 'k_courses');
eq(run("dockKeyOf({kind:'editor',ref:'x'})"), 'k_writing');
eq(run("dockKeyOf({kind:'document',ref:__pdfA})"), 'k_files');
eq(run("dockKeyOf({kind:'planner'})"), 'k_tools');
eq(run("dockKeyOf({kind:'home'})"), null);
const left = run("groups[0].tabs.map(t=>dockKeyOf(t))");
const runs = left.filter((k, i) => k !== left[i - 1]);
eq(new Set(runs).size, runs.length, 'every kind side by side');
eq(left[0] === null || !left.includes(null), true, 'the views of no kind first');
run("var n=dockTabs().filter(t=>t.kind==='course').length;dockOpen('course','A')");
eq(run("dockTabs().filter(t=>t.kind==='course').length"), run('n'), 'by kind a course is reused too');

// 12. By hand: exactly the earlier behaviour (a course opened twice: two views; order kept).
run("var __p=settingsCopy();settingsValue.workspace.grouping='manual';dockGroupingApplied(__p)");
const manual = run("groups[0].tabs.map(t=>t.id)");
run("dockOpen('course','A')");
eq(run("dockTabs().filter(t=>t.kind==='course'&&t.course==='A').length"), 2, 'by hand a course opened twice gives two views');
eq(run("groups[0].tabs.map(t=>t.id)").slice(0, manual.length), manual, 'by hand nothing is re-ordered');
eq(run("dockKeyOf({kind:'course',course:'A'})"), null, 'by hand no keys');

// 13. The choice is saved with the settings, as the View menu and Settings do.
run("var saved=null;settingsLoaded=true;settingsSave=async v=>{saved=v;return true}");
run("dockSetGrouping({grouping:'course',collapse_others:false})");
eq(run('saved.workspace'), { grouping: 'course', collapse_others: false, font: 'system', menu: [], menu_hidden: [], menu_only: false, theme: 'system', text_size: 'normal', intro: true, rail: 'color', rail_chosen: false, rail_place: 'left', courses_panel: 'popup', space: 'all', hide: [], scene: true, globe: 'off', scene_engine: 'street', scene_quality: 'auto', flight_music: true, flight_loop: true, flight_sound: false, flight_effects: true, flight_photo: 'panorama', flight_hd: false }, 'the View menu saves the settings (the font, the menu, the theme and the shell kept)');
eq(run('settingsValue.workspace.grouping'), 'manual', 'nothing changes before the save is confirmed');

console.log(`grouping JS contract: ${checks} checks passed`);
