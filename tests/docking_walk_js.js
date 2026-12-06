'use strict';
// Model-based walk over the real placement model (web/docking.js + windows.js, v4, T006-A
// iteration 04; checks per piece part 2, D160). Random dock actions in a synthetic DOM;
// after every action the snapshot that would be saved is printed as one JSON line, for
// tests/test_docking_walk.py to check with the server's validator (desmou.core.docking).
// Also checked here: dockRestore(snapshot) -> dockSnapshot() is lossless.
// Usage: node tests/docking_walk_js.js SEED STEPS
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const seed = Number(process.argv[2] || 1), steps = Number(process.argv[3] || 500);
let state = seed >>> 0 || 1;
const rnd = () => { state ^= state << 13; state >>>= 0; state ^= state >>> 17; state ^= state << 5; state >>>= 0; return state / 4294967296; };
const pick = (a) => a[Math.floor(rnd() * a.length)];
const int = (lo, hi) => lo + Math.floor(rnd() * (hi - lo + 1));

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
run('render=()=>{};connected=true;dockChanged=()=>{};dockStatus=()=>{};plannerMayClose=()=>true;docsMayClose=()=>true;');
run('dockGroupingReady=true'); // the settings were read (USER D249: nothing is re-arranged before)
run("dockOpen('home')"); // the application starts from the default layout (a home view)

const hex = (n) => Array.from({ length: n }, () => '0123456789abcdef'[int(0, 15)]).join('');
const refs = {
  course: ['x:1', 'x:2', 'shmmy.ece:3.1', 'y-9'],
  document: [
    { snapshot: 'a'.repeat(64), path: 'courses/x/2024/feb.pdf', blob: 'b'.repeat(40) },
    { file: 'c'.repeat(64), name: 'exam-2024.pdf' },
    { doc: 'doc-' + 'd'.repeat(32), pdf: 'e'.repeat(64), name: 'λύση.pdf' },
  ],
  editor: ['doc-' + '1'.repeat(32), 'doc-' + '2'.repeat(32)],
  docs: [null, null, 'x:1', 'x:2'], // USER D249: Documents · Editor of all, or of one course
};
const SINGLE = ['home', 'help', 'planner', 'navigator', 'forum', 'inbox', 'docs', 'coursemap', 'organize', 'github', 'chat', 'features', 'connections', 'feed'];
const tabs = () => run('dockTabs()');
const anyTab = () => pick(tabs());
const anyGroup = () => pick(run('groups'));

const actions = {
  open() {
    const kind = pick([...SINGLE, 'course', 'course', 'document', 'document', 'editor']);
    const ref = refs[kind] ? JSON.parse(JSON.stringify(pick(refs[kind]))) : null;
    context.__a = [kind, ref, kind === 'course' && rnd() < 0.5 ? { year: pick(['2026', '?', '']), period: pick(['', 'Φεβρουάριος', 'Σεπτέμβριος 2024']) } : null];
    run('dockOpen(...__a)');
  },
  move() { const t = anyTab(); context.__a = [t.id, rnd() < 0.5 ? int(0, run('groups.length') - 1) : anyGroup().id, rnd() < 0.3 ? anyTab().id : null]; run('dockMove(...__a)'); },
  place() {
    const t = anyTab(), where = pick(['left', 'right', 'bottom', 'default', 'side', 'anchor', 'tab', 'float', 'float', 'max', 'close', 'strip', 'strip']);
    const W = context.innerWidth, H = context.innerHeight;
    const opts = where === 'float' ? { x: int(-3 * W, 3 * W), y: int(-3 * H, 3 * H), width: int(1, 2 * W), height: int(1, 2 * H) }
      : where === 'tab' ? { group: anyGroup().id, before: rnd() < 0.5 ? anyTab().id : null } : {};
    context.__a = [t.id, where, opts]; run('dockPlace(...__a)');
  },
  close() { const t = anyTab(); context.__t = t; run('dockClose(dockGroupOf(__t.id),__t)'); },
  toggle() { context.__k = pick(['planner', 'help']); run('dockToggle(__k)'); }, // the only toggles of the toolbar
  max() { context.__g = anyGroup(); run('dockToggleMax(__g)'); },
  activate() { context.__a = [anyGroup().id, rnd() < 0.8 ? anyTab().id : 'nope']; run('dockActivate(...__a)'); },
  reset() { run('dockResetPositions()'); },
  // USER D188: the tab strip at the top and its tab groups.
  strip() { const t = anyTab(); context.__a = [t.id, rnd() < 0.4 ? anyTab().id : null]; run('dockStripPlace(...__a)'); },
  stripDrop() {
    const strip = run("dockGroup('strip')"), t = anyTab();
    const groups = run('dockStrip.groups');
    context.__a = [t, { before: strip && rnd() < 0.6 ? pick(strip.tabs).id : null, tgroup: groups.length && rnd() < 0.3 ? pick(groups).id : null }];
    run('dockStripDrop(...__a)');
  },
  stripShow() { const strip = run("dockGroup('strip')"); context.__a = [strip && rnd() < 0.7 ? pick(strip.tabs).id : null]; run('dockStripShow(...__a)'); },
  tabGroup() {
    const strip = run("dockGroup('strip')"), groups = run('dockStrip.groups');
    if (!strip) return;
    const t = pick(strip.tabs), g = groups.length ? pick(groups) : null;
    const op = pick(['new', 'new', 'join', 'leave', 'collapse', 'name', 'color', 'ungroup', 'closeGroup']);
    context.__a = [t.id, g?.id, op, pick(['', 'Εξετάσεις', 'Lab 2', 'x'.repeat(40)]), pick(['grey', 'blue', 'red', 'orange'])];
    run(`(([id, gid, op, name, color]) => {
      if (op === 'new') dockStripNewGroup(id);
      else if (!gid) return;
      else if (op === 'join') dockStripJoin(id, gid);
      else if (op === 'leave') dockStripLeave(id);
      else if (op === 'collapse') dockStripSetGroup(gid, { collapsed: !dockStrip.groups.find(g => g.id === gid).collapsed });
      else if (op === 'name') dockStripSetGroup(gid, { name });
      else if (op === 'color') dockStripSetGroup(gid, { color });
      else if (op === 'ungroup') dockStripUngroup(gid);
      else dockStripCloseGroup(gid);
    })(__a)`);
  },
  fields() {
    const t = anyTab();
    if (t.kind === 'course') { t.year = pick(['', '2026', '?']); t.period = pick(['', 'Ιούνιος']); }
    if (t.kind === 'document') { t.page = int(1, 400); t.zoom = 10 + 5 * int(0, 198); }
  },
  frame() { // a resize or move of an in-app frame, as dockFrameResize/drag would leave it
    const g = run("groups.filter(g=>g.place==='float')");
    if (!g.length) return;
    const f = pick(g), W = context.innerWidth, H = context.innerHeight;
    const width = Math.round(run('dockClamp')(int(1, 2 * W), 240, W)), height = Math.round(run('dockClamp')(int(1, 2 * H), 160, H));
    f.geometry = { x: Math.round(run('dockClamp')(int(-W, 2 * W), 0, Math.max(0, W - width))), y: Math.round(run('dockClamp')(int(-H, 2 * H), 0, Math.max(0, H - 40))), width, height };
  },
  viewport() { // a different window size or browser zoom (CSS pixels), within Chromium's 25-500%
    const [w, h] = pick([[320, 480], [1200, 844], [1920, 1040], [3840, 2100], [7680, 4200], [20480, 11000]]);
    context.innerWidth = w; context.innerHeight = h;
  },
  // USER D249: grouping by course, by kind or by hand, folds, gathering, a course's views closed.
  grouping() {
    run('var __prev=settingsCopy()');
    context.__a = [pick(['course', 'course', 'kind', 'manual']), rnd() < 0.7];
    run('settingsValue.workspace.grouping=__a[0];settingsValue.workspace.collapse_others=__a[1];dockGroupingApplied(__prev)');
  },
  gather() { run('dockGather()'); },
  fold() { const t = anyTab(); context.__t = t; run('(k=>{if(k!==null)dockFold(k,!dockFolded(k))})(dockKeyOf(__t))'); },
  closeKey() { const t = anyTab(); context.__t = t; run('(k=>{if(k!==null&&dockGrouping()!=="manual")dockCloseKey(k)})(dockKeyOf(__t))'); },
  show() { const t = anyTab(); context.__t = t; run('dockShowView(__t.id)'); },
  roundtrip() { const s = run('dockSnapshot()'), copy = JSON.parse(JSON.stringify(s)); run('dockRestore')(copy); assert.deepEqual(JSON.parse(JSON.stringify(run('dockSnapshot()'))), JSON.parse(JSON.stringify(s)), 'restore -> snapshot lossless'); },
};
const names = Object.keys(actions);
for (let i = 0; i < steps; i++) {
  const name = pick(names);
  actions[name]();
  const snap = run('dockSnapshot()');
  process.stdout.write(JSON.stringify({ step: i, action: name, viewport: [context.innerWidth, context.innerHeight], snapshot: snap }) + '\n');
}
