'use strict';
// USER D249 (OPT-053): the cost of grouping the open views by course, without a browser, on the
// real placement model (web/docking.js + windows.js) in a synthetic DOM: dockNormalize (which
// arranges every tab bar) and the key of a view, with 32 open views (the limit; documents,
// editors, course pages, Documents views) and catalogues of 2 000, 20 000 and 100 000 files.
// Developer tool, never in CI.   node tools/grouping_bench.js [--json]
const fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const web = path.join(__dirname, '../web'), source = fs.readFileSync(path.join(web, 'app.js'), 'utf8');
function context() {
  const ctx = vm.createContext({
    open: () => null, location: { hash: '#synthetic:el', pathname: '/' }, history: { replaceState() {} },
    document: { getElementById: (id) => (id === 'split' ? { value: '50' } : null), documentElement: { style: { setProperty() {} } } },
    console, crypto: globalThis.crypto, performance, setTimeout: () => 0, clearTimeout() {},
    screen: { availLeft: 0, availTop: 0, availWidth: 1920, availHeight: 1080 }, screenX: 10, screenY: 10,
    outerWidth: 1200, outerHeight: 900, innerWidth: 1200, innerHeight: 844,
  });
  ctx.window = ctx;
  for (const f of ['docking.js', 'windows.js', 'settings.js', 'forum.js', 'navigator.js']) vm.runInContext(fs.readFileSync(path.join(web, f), 'utf8'), ctx);
  vm.runInContext(source.slice(0, source.indexOf("document.addEventListener('keydown'")), ctx);
  vm.runInContext('render=()=>{};connected=true;dockChanged=()=>{};dockStatus=()=>{};dockGroupingReady=true;', ctx);
  return ctx;
}
const pct = (a, q) => a.slice().sort((x, y) => x - y)[Math.min(a.length - 1, Math.floor(q * a.length))];
const out = [];
for (const files of [2000, 20000, 100000]) {
  for (const mode of ['manual', 'course']) {
    const ctx = context(), run = (c) => vm.runInContext(c, ctx);
    ctx.__n = files;
    run(`data={courses:Array.from({length:300},(_,i)=>({id:'c'+i,title:'Course '+i})),exams:[],
      artifacts:Array.from({length:__n},(_,i)=>({path:'s/c'+(i%300)+'/'+i+'.pdf',course_id:'c'+(i%300)}))};
      var META={};for(let i=0;i<8;i++)META['doc-'+String(i).repeat(32)]={course_id:'c'+(i*7),title:'Λύση '+i};
      docsMeta=id=>META[id]||null;docsTitle=id=>META[id]?.title||'?';settingsValue.workspace.grouping=${JSON.stringify(mode)};
      dockOpen('home');
      for(let i=0;i<12;i++)dockOpen('course','c'+(i*5));
      for(let i=0;i<10;i++)dockOpen('document',{snapshot:'s'.repeat(64),path:'s/c'+(i*5)+'/'+(__n-1-i*300)+'.pdf',blob:'b'.repeat(40)});
      for(let i=0;i<8;i++)dockOpen('editor','doc-'+String(i).repeat(32));`);
    // The index of the catalogue's paths, built once per catalogue (OPT-053): a fresh copy of the array.
    const t0 = performance.now();
    run('data.artifacts=data.artifacts.slice();dockKeyOf(dockTabs().find(v=>v.kind==="document"),"course")');
    const build = performance.now() - t0;
    const views = run('dockTabs().length'), norm = [], key = [];
    for (let i = 0; i < 300; i++) { const t = performance.now(); run('dockNormalize()'); norm.push(performance.now() - t); }
    for (let i = 0; i < 300; i++) { const t = performance.now(); run('for(const v of dockTabs())dockKeyOf(v,"course")'); key.push(performance.now() - t); }
    out.push({ files, mode, views, first_key_with_index_build_ms: +build.toFixed(2), normalize_ms: { p50: +pct(norm, 0.5).toFixed(3), p95: +pct(norm, 0.95).toFixed(3) }, keys_of_all_views_ms: { p50: +pct(key, 0.5).toFixed(3), p95: +pct(key, 0.95).toFixed(3) } });
  }
}
if (process.argv.includes('--json')) console.log(JSON.stringify(out));
else for (const r of out) console.log(`${String(r.files).padStart(6)} files · ${r.mode.padEnd(6)} · ${r.views} views · first key (index built) ${r.first_key_with_index_build_ms} ms · dockNormalize p50 ${r.normalize_ms.p50} ms p95 ${r.normalize_ms.p95} ms · keys of all views p50 ${r.keys_of_all_views_ms.p50} ms p95 ${r.keys_of_all_views_ms.p95} ms`);
