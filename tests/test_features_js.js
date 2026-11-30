'use strict';
// Contract of "What DesMou does" (USER D216, web/features.js) and of the Greek Navigator that
// reads it, without a browser: every feature opens a view that exists (desmou/core/docking.py
// KINDS, mounted by web/docking.js) or a page function that is defined, its tour lights up
// elements of views that exist, its existing guide exists, its words are in Greek and English,
// its request is answered by the Navigator with that feature, its state never says "works"
// where this computer lacks what it needs; the Navigator's corrections never change a word of
// a course title (D174) and say "Did you mean" for typos but not for greeklish; answering
// never runs an action; the Greek corpus (fixtures/navigator_greek_corpus.json) is answered.
// The file types are checked against the backend by tests/test_features.py.
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const ROOT = path.join(__dirname, '..'), WEB = path.join(ROOT, 'web');
const read = (f) => fs.readFileSync(path.join(WEB, f), 'utf8');
let checks = 0;
const ok = (v, m) => { assert.ok(v, m); checks++; };
const plainOf = (x) => (x === undefined ? x : JSON.parse(JSON.stringify(x))); // values of the page's realm
const eq = (a, b, m) => { assert.deepEqual(plainOf(a), plainOf(b), m); checks++; };

const source = read('features.js');
for (const banned of ['innerHTML', 'outerHTML', 'insertAdjacentHTML', 'document.write', 'eval(', 'new Function', 'createContextualFragment', 'DOMParser', "setAttribute('style"])
  ok(!source.includes(banned), 'features.js must not use ' + banned);

// The real catalogue, and the scripts in the page's order (the ones that register with the Navigator).
const real = JSON.parse(fs.readFileSync(path.join(ROOT, 'fixtures/catalogue_courses.json'), 'utf8'));
const calls = [];
const record = (name) => (...a) => calls.push([name, ...a]);
const tabs = [{ id: 'view-1', kind: 'home' }];
const ctx = vm.createContext({
  console, lang: 'el', childNonce: null, connected: true, session: 's', setInterval: () => 1, clearInterval() {}, setTimeout: () => 1, clearTimeout() {},
  data: { snapshot: 'a'.repeat(64), courses: real.courses, exams: [], folders: [], artifacts: [] },
  dockTabs: () => tabs, groups: [{ id: 'left', active: 'view-1' }], dockFocus: 'view-1', dockMounts: new Map(),
  workspaceOpen: record('open'), dockOpen: record('dockOpen'), dockResetPositions: record('reset'), api: async (p) => { calls.push(['api', p]); return { results: [], query: [], suggestions: [], records: {}, documents: [], entries: [] }; },
  JSON, Math, Number, Set, Map, WeakMap, Object, Array, String, RegExp, Promise, URL, Date, encodeURIComponent, structuredClone, performance,
});
const order = ['file_viewer.js', 'discovery.js', 'settings.js', 'forum.js', 'navigator.js', 'inbox.js', 'markdown.js', 'docs.js', 'doctools.js', 'findbar.js', 'mdtex.js', 'srcsync.js', 'features.js'];
for (const f of order) vm.runInContext(read(f), ctx, { filename: f });
// The page functions a feature may call are stubs from here on (recorded, never real).
for (const name of ['settingsOpen', 'discordOpen', 'discoveryOpen', 'navSpotlight', 'forumOpen']) ctx[name] = record(name);
const run = (code) => vm.runInContext(code, ctx);
const F = run('FEATURES'), SECTIONS = run('FEATURE_SECTIONS'), FORMATS = run('FEATURE_FORMATS'), WORDS = run('FEAT_WORDS');

// ---------------------------------------------------------------- the registry
const kinds = [...fs.readFileSync(path.join(ROOT, 'desmou/core/docking.py'), 'utf8').match(/^KINDS = \(([^)]*)\)/m)[1].matchAll(/'([a-z]+)'/g)].map((m) => m[1]);
ok(kinds.includes('features'), 'the layout validator knows the features view');
const docking = read('docking.js');
const mounted = (k) => k === 'course' || docking.includes(`t.kind === "${k}"`);
ok(mounted('features') && docking.includes('"chat", "features"].includes(kind)'), 'docking.js mounts one features view');
const scripts = fs.readdirSync(WEB).filter((f) => f.endsWith('.js')).map(read).join('\n');
const defined = (fn) => new RegExp('function ' + fn + '\\(').test(scripts);
const helpSections = [...run('Discovery.guides').map((g) => g.id), 'package'];
ok(read('discovery.js').includes("h.id='guide-package'"), 'the Help has the executable section');
const ids = new Set();
const text = (x, where) => { ok(x && typeof x.en === 'string' && x.en.trim() && typeof x.el === 'string' && x.el.trim(), where + ': EN and EL'); };
for (const s of SECTIONS) { text(s, 'section ' + s.id); ok(F.some((f) => f.section === s.id), 'section ' + s.id + ' has features'); }
eq(SECTIONS.map((s) => s.id), ['files', 'docs', 'courses', 'planner', 'search', 'community', 'github', 'package'], 'the sections Mplas and the owner asked for');
for (const f of F) {
  ok(/^[a-z0-9]+$/.test(f.id) && !ids.has(f.id), 'unique id ' + f.id); ids.add(f.id);
  ok(SECTIONS.some((s) => s.id === f.section), f.id + ': its section exists');
  text(f.title, f.id + ' title'); text(f.text, f.id + ' text'); text(f.ask, f.id + ' ask');
  ok(f.title.en !== f.title.el || /^[A-Za-zΑ-Ω→()\s.]+$/.test(f.title.en), f.id + ': a Greek title, not a copy of the English one');
  ok(f.text.en !== f.text.el, f.id + ': the Greek sentence is not the English one');
  // "Open" goes to a view that exists, or to a page function that exists.
  const o = f.open;
  ok(o && (o.view ? kinds.includes(o.view) && mounted(o.view) : o.call && defined(o.call)), f.id + ': opens ' + JSON.stringify(o));
  if (o.section) ok(o.view === 'help' && helpSections.includes(o.section), f.id + ': its Help section exists');
  // "Show me": its own tour (views that exist) or an existing Navigator guide (no second copy).
  ok(!!f.tour !== !!f.guide || !f.tour && !f.guide, f.id + ': a tour or a guide, not both');
  for (const st of f.tour || []) { ok(typeof st.target === 'string' && st.target.length > 1, f.id + ': a step names an element'); text(st, f.id + ' step');
    if (st.view) ok(kinds.includes(st.view) && mounted(st.view), f.id + ': a step opens ' + st.view); }
  if (f.guide || f.tour) ok(run(`featureGuide(${JSON.stringify(f.id)})`)?.steps?.length > 0, f.id + ': its guide is registered with the Navigator');
  for (const n of f.next || []) ok(F.some((x) => x.id === n), f.id + ': next ' + n + ' exists');
  if (f.limits) text(f.limits, f.id + ' limits');
}
ok(F.length >= 25, 'the basic features are listed');
// The Navigator's words and the view's words in both languages.
eq(Object.keys(WORDS.en).sort(), Object.keys(WORDS.el).sort(), 'the view has the same words in EN and EL');
for (const k of Object.keys(WORDS.en)) ok(WORDS.en[k].trim() && WORDS.el[k].trim(), 'word ' + k + ' in both languages');
for (const k of ['v_features', 'f_all', 'f_open', 'f_show', 'f_why', 'next_step', 'corrected', 'as_typed', 'doc_new_any', 'doc_new_tex_any'])
  ok(run(`NAV_WORDS.en[${JSON.stringify(k)}]`) && run(`NAV_WORDS.el[${JSON.stringify(k)}]`), 'Navigator word ' + k + ' in both languages');
ok(read('app.js').includes("words.en.features='What DesMou does';words.el.features='Τι κάνει το DesMou'"), 'the sidebar button in both languages');
ok(read('index.html').includes('<button id="features" data-label="features">'), 'the sidebar button is in the page');
// File types: one row per kind of reading, every extension once.
const exts = FORMATS.flatMap((r) => r.ext);
eq(exts.length, new Set(exts).size, 'every extension once');
for (const r of FORMATS) { ok(['pdf', 'image', 'text', 'archive', 'other'].includes(r.kind), 'kind ' + r.kind); text(r, 'format ' + r.ext[0]); }
for (const x of ['pdf', 'png', 'jpg', 'md', 'tex', 'txt', 'docx', 'zip']) ok(exts.includes(x), x + ' is listed');
for (const x of ['exe', 'py', 'js', 'sh']) ok(!exts.includes(x), x + ' (a program or script) is not listed as read');

// ---------------------------------------------------------------- the state on this computer
const status = (id, s) => { ctx.__id = id; ctx.__s = s; return run('featureStatus(FEATURE_BY_ID.get(__id),__s)'); };
const full = { packaged: false, pdf: null, tex: ['xelatex'], katex: true, thesis: true, relay: true };
for (const f of F) ok(['ready', 'setup', 'partial', 'mock', 'absent', 'info', 'checking'].includes(status(f.id, full).level), f.id + ' has a state');
eq(status('pdf', full).level, 'ready', 'PDF with the renderer');
for (const m of ['asset', 'runtime_asset', 'runtime', 'seccomp']) eq(status('pdf', { ...full, pdf: m }).level, 'setup', 'PDF without its ' + m + ' is not "works"');
eq(status('pdf', { ...full, pdf: 'package' }).level, 'absent', 'no PDF renderer in the package');
eq(status('pdf', { ...full, pdf: 'platform' }).level, 'absent', 'no PDF renderer for the system');
eq(status('comments', { ...full, pdf: 'asset' }).level, 'partial', 'comments: images only without the renderer');
eq(status('print', { ...full, tex: [] }).level, 'partial', 'LaTeX to PDF needs TeX');
eq(status('synctex', { ...full, tex: [] }).level, 'partial', 'SyncTeX of LaTeX needs TeX');
ok(status('print', full).note.includes('xelatex'), 'the TeX found is named');
eq(status('thesis', { ...full, thesis: false }).level, 'setup', 'the thesis template not installed');
eq(status('editor', { ...full, katex: false }).level, 'partial', 'formulas as TeX without the preview');
eq(status('package', full).level, 'info', 'from the source: no executable claimed');
eq(status('package', { ...full, packaged: true }).level, 'ready', 'running the executable');
eq(status('github', full).level, 'mock', 'the GitHub workflow is a test (MOCK) until the sandbox');
eq(status('github', { ...full, packaged: true, tex: ['x'] }).level, 'mock', 'MOCK whatever the computer');
ok(status('chat', { ...full, relay: false }).note.length > 0 && status('chat', full).note !== status('chat', { ...full, relay: false }).note, 'the chat says whether the relay is built in');
eq(status('pdf', null).level, 'checking', 'before the state is read');
eq(status('pdf', { failed: true }).level, 'info', 'a failed read claims nothing');
run("settingsValue.forum.url=''"); eq(status('forum', full).level, 'setup', 'no Forum address');
run("settingsValue.forum.url='https://shmmy.ntua.gr/forum/'"); eq(status('forum', full).level, 'ready', 'with a Forum address');
run('data=Object.assign({},data,{snapshot:null})'); eq(status('catalogue', full).level, 'setup', 'no snapshot yet');
run('data=Object.assign({},data,{snapshot:"a".repeat(64)})'); ok(status('catalogue', full).note.includes('300'), 'the number of courses from the cache');
// "Open": a view or a page function, recorded; never a change.
calls.length = 0;
for (const f of F) { ctx.__id = f.id; run('featureOpen(__id)'); }
ok(calls.every(([name]) => ['open', 'settingsOpen', 'discordOpen', 'discoveryOpen'].includes(name)), 'Open only opens: ' + JSON.stringify(calls.filter(([n]) => !['open', 'settingsOpen', 'discordOpen', 'discoveryOpen'].includes(n))));
ok(!calls.some(([n]) => n === 'api'), 'Open sends nothing');

// ---------------------------------------------------------------- the Navigator with the registry
calls.length = 0;
const ask = (q, exact = false) => { ctx.__q = q; ctx.__x = exact; return run('(()=>{const r=navigatorAnswer(__q,__x);return {intent:r.intent,feature:r.answer.feature||r.answer.guide?.feature||null,guide:r.answer.guide?.id||null,corrected:r.answer.corrected||null,next:r.answer.next||[],actions:(r.answer.actions||[]).map(a=>[a.label,!!a.change]),best:navBest(r.q).map(c=>c.title)}})()'); };
for (const f of F) for (const l of ['el', 'en']) {
  run(`lang=${JSON.stringify(l)}`);
  const r = ask(f.ask[l]);
  ok(r.feature === f.id, `${l} "${f.ask[l]}" -> ${f.id}: ${JSON.stringify(r)}`);
}
run("lang='el'");
let r = ask('τι κάνει το DesMou;');
eq(r.intent, 'features'); ok(r.actions.length === 1 && !r.actions[0][1], 'the features view is proposed, not opened');
r = ask('ti kanei to desmou'); eq(r.intent, 'features', 'greeklish');
r = ask('μετατροπή markdown σε latex'); eq([r.intent, r.feature], ['feature', 'md2tex']);
ok(r.actions.some((a) => a[0].startsWith('Δείξε μου')) && r.actions.every((a) => !a[1]), 'Open and Show me, no change');
// "Μήπως εννοείς…;": a typo is corrected and said; greeklish is read silently; as typed on request.
r = ask('άνιξε τον planner'); eq(r.intent, 'open_view'); eq(r.corrected?.to, 'άνοιξε τον planner', 'a typo of a command is corrected and said');
r = ask('άνιξε τον planner', true); ok(!r.corrected, 'as typed: no correction');
r = ask('παλια θεμτα σηματων και συστηματων'); eq([r.intent, r.best], ['exams', ['Σήματα και Συστήματα']]); eq(r.corrected?.words.map((w) => w[1]), ['θέματα'], 'one missing letter');
r = ask('σμήατα και συστήματα'); eq(r.best, ['Σήματα και Συστήματα']); ok(r.corrected, 'a swapped letter in a title word');
r = ask('μεταγλωτισε'); eq(r.intent, 'compile', 'a command, not the course «Μεταγλωτιστές»');
r = ask('σίματα κε συστίματα'); eq(r.best, ['Σήματα και Συστήματα'], 'ι/η and ε/αι are not errors');
r = ask('anoixe ta eiserxomena'); ok(!r.corrected, 'greeklish is not an error: ' + JSON.stringify(r.corrected));
r = ask('βοηθία'); ok(r.corrected?.to === 'βοήθεια', 'the same sound written otherwise');
r = ask('άνοιξε τους φακέλους μαθημάτων'); ok(!r.corrected, 'another ending is not an error'); eq(r.intent, 'open_view');
// D174: a course title (as written, without accents, two greeklish styles) is never "corrected".
const plain = (s) => s.normalize('NFD').replace(/\p{M}/gu, '').normalize('NFC').toLowerCase();
const GA = { α: 'a', β: 'v', γ: 'g', δ: 'd', ε: 'e', ζ: 'z', η: 'i', θ: 'th', ι: 'i', κ: 'k', λ: 'l', μ: 'm', ν: 'n', ξ: 'x', ο: 'o', π: 'p', ρ: 'r', σ: 's', ς: 's', τ: 't', υ: 'y', φ: 'f', χ: 'ch', ψ: 'ps', ω: 'o' };
const GB = { ...GA, η: 'h', θ: '8', υ: 'u', ω: 'w', χ: 'x', ξ: 'ks', β: 'b' };
const greeklish = (s, T) => plain(s).replace(/ου/g, 'ou').replace(/./gu, (c) => T[c] ?? c);
const touched = [];
for (const c of real.courses) for (const q of [c.title, plain(c.title), greeklish(c.title, GA), greeklish(c.title, GB)]) {
  ctx.__q = q; const fix = run('navCorrect(__q)');
  if (fix && fix.words.some((w) => !w[3])) touched.push(q + ' -> ' + fix.text);
  checks++;
}
eq(touched, [], 'titles changed by the corrections');
// Next steps: from the answer and from the view in front of the person; they ask, nothing runs.
tabs.push({ id: 'view-2', kind: 'editor', ref: 'd' }); ctx.dockFocus = 'view-2';
r = ask('πώς βάζω εξίσωση;'); ok(r.next.length >= 1 && r.next.every((n) => n.ask && n.feature), 'next steps in the editor: ' + JSON.stringify(r.next));
ok(r.next.some((n) => n.feature === 'table'), 'after the equation builder, the table builder');
tabs.pop(); ctx.dockFocus = 'view-1';
r = ask('παλιά θέματα σήματα και συστήματα'); ok(r.next.some((n) => n.feature === 'editor'), 'after past exams: write a solution');
for (const n of r.next) { const a = ask(n.ask); ok(a.feature === n.feature, 'a next step asks for its feature: ' + n.ask); }
// "Show me" lights up the guide; nothing else runs.
calls.length = 0;
ctx.__id = 'import'; run('featuresShow(__id)');
eq(calls.map((c) => c[0]), ['navSpotlight'], 'Show me starts the tour'); eq(calls[0][1].id, 'import');

// ---------------------------------------------------------------- the Greek corpus
calls.length = 0;
const corpus = JSON.parse(fs.readFileSync(path.join(ROOT, 'fixtures/navigator_greek_corpus.json'), 'utf8'));
const tokens = (q) => {
  ctx.__q = q; const a = run('(()=>{const r=navigatorAnswer(__q);return {r,best:navBest(r.q)}})()');
  const t = new Set(['intent:' + a.r.intent, ...a.best.map((c) => 'course:' + c.title)]);
  if (a.r.answer.guide) t.add('guide:' + a.r.answer.guide.id);
  if (a.r.answer.feature) t.add('feature:' + a.r.answer.feature);
  for (const x of a.r.answer.actions || []) { if (x.change) continue; const n = calls.length; try { x.run(); } catch {} for (const [name, kind] of calls.slice(n)) {
    if (name === 'open' || name === 'dockOpen') t.add('view:' + kind); else if (name === 'settingsOpen') t.add('view:settings'); else if (name === 'discoveryOpen') t.add('view:search');
    else if (name === 'discordOpen') t.add('view:discord'); else if (name === 'navSpotlight') t.add('guide:' + kind.id); } }
  return t;
};
const missed = [];
for (const item of corpus.items) { const t = tokens(item.q); if (!item.ok.some((alt) => alt.split('&').every((x) => t.has(x)))) missed.push(item.q + ' -> ' + [...t].join(' ')); checks++; }
eq(missed, [], missed.length + ' of ' + corpus.items.length + ' corpus requests missed');
const READS = ['/api/search', '/api/inbox', '/api/documents', '/api/planner', '/api/annotations/list'];
ok(calls.every(([n, p]) => n !== 'reset' && (n !== 'api' || READS.includes(p))), 'the corpus only read and opened: ' + JSON.stringify(calls.filter(([n, p]) => n === 'reset' || n === 'api' && !READS.includes(p))));
console.log(`features JS contract: ${checks} checks passed (corpus ${corpus.items.length - missed.length}/${corpus.items.length})`);
