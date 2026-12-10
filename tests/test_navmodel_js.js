'use strict';
// Contract of the Navigator's optional model on the page (USER D222, web/navmodel.js): off by
// default (the rules answer as before); with a model chosen, only a request the rules did not
// understand is sent to the local service, with the registry's targets (features, guides without
// a feature, views, courses: valid, unique, bounded, under a stable hash); the answer proposes the
// nearest target above the model's floor with "Open"/"Show me" and says it came from the model;
// below the floor, the rules' fallback stays; nothing runs by itself; words in EL and EN.
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const ROOT = path.join(__dirname, '..'), WEB = path.join(ROOT, 'web');
const read = (f) => fs.readFileSync(path.join(WEB, f), 'utf8');
let checks = 0;
const ok = (v, m) => { assert.ok(v, m); checks++; };
const plain = (x) => JSON.parse(JSON.stringify(x));
const eq = (a, b, m) => { assert.deepEqual(plain(a), plain(b), m); checks++; };
for (const banned of ['innerHTML', 'outerHTML', 'insertAdjacentHTML', 'document.write', 'eval(', 'new Function', 'fetch(', 'XMLHttpRequest', 'WebSocket'])
  ok(!read('navmodel.js').includes(banned), 'navmodel.js must not use ' + banned);

const real = JSON.parse(fs.readFileSync(path.join(ROOT, 'fixtures/catalogue_courses.json'), 'utf8'));
const calls = [], posts = [];
let rankAnswer = null, knownHash = null;
const record = (name) => (...a) => calls.push([name, ...a]);
const ctx = vm.createContext({
  console, lang: 'el', childNonce: null, setInterval: () => 1, clearInterval() {}, setTimeout: () => 1, clearTimeout() {},
  data: { snapshot: 'a'.repeat(64), courses: real.courses, exams: [], folders: [], artifacts: [] },
  dockTabs: () => [{ id: 'view-1', kind: 'home' }], groups: [{ id: 'left', active: 'view-1' }], dockFocus: 'view-1', dockMounts: new Map(),
  workspaceOpen: record('open'), dockOpen: record('dockOpen'),
  api: async (p, body) => {
    posts.push([p, body]);
    if (p === '/api/navigator-model/targets') { knownHash = body.hash; return { model: 'test-fake', count: body.targets.length, ms: 1 }; }
    if (p === '/api/navigator-model/rank') { if (body.hash !== knownHash) { const e = Error('404'); e.status = 404; throw e; } return rankAnswer; }
    return { results: [], query: [], suggestions: [], records: {}, documents: [], entries: [] };
  },
  JSON, Math, Number, Set, Map, WeakMap, Object, Array, String, RegExp, Promise, URL, Date, BigInt, encodeURIComponent, structuredClone, performance,
});
for (const f of ['file_viewer.js', 'discovery.js', 'settings.js', 'forum.js', 'navigator.js', 'inbox.js', 'markdown.js', 'docs.js', 'doctools.js', 'findbar.js', 'mdtex.js', 'srcsync.js', 'features.js', 'navmodel.js'])
  vm.runInContext(read(f), ctx, { filename: f });
for (const name of ['navSpotlight', 'discordOpen', 'discoveryOpen', 'settingsOpen']) ctx[name] = record(name);
const run = (code) => vm.runInContext(code, ctx);

// Words and floors.
const W = run('NM_WORDS');
eq(Object.keys(W.en).sort(), Object.keys(W.el).sort(), 'the same words in EN and EL');
for (const k of Object.keys(W.en)) ok(W.en[k].trim() && W.el[k].trim() && (W.en[k] !== W.el[k] || k === 'mock' || k === 'size' || k === 'section'), 'word ' + k);
const floors = run('NM_FLOOR');
for (const m of ['e5-small', 'e5-base', 'e5-large', 'test-fake']) ok(floors[m].score > 0 && floors[m].score < 1 && typeof floors[m].z === 'number', 'a floor for ' + m);
const py = fs.readFileSync(path.join(ROOT, 'desmou/navigator_model.py'), 'utf8');
for (const m of ['e5-small', 'e5-base', 'e5-large']) ok(py.includes(`'${m}': {'repo':`), m + ' is a model of the service');

// The targets: everything the Navigator can open, once, bounded.
const targets = run('navModelTargets()');
const ids = targets.map((t) => t.id), bases = new Set(ids.map((i) => i.split('@')[0]));
eq(ids.length, new Set(ids).size, 'unique passages');
ok(targets.length <= 800 && targets.every((t) => /^[a-z0-9][a-z0-9:_.-]{0,99}@[0-9]{1,2}$/.test(t.id) && t.text.length >= 1 && t.text.length <= 400), 'valid passages');
for (const f of run('FEATURES')) {
  const own = targets.filter((t) => t.id.startsWith('f:' + f.id + '@')).map((t) => t.text);
  ok(own.includes(f.title.el) && own.includes(f.text.en) && own.includes(f.ask.el), 'feature ' + f.id + ': its title, sentence and question, apart');
  eq(own.length, new Set(own).size, 'no passage twice: ' + f.id);
}
ok(run('NAV_GUIDES').filter((g) => !g.feature).every((g) => bases.has('g:' + g.id)), 'every guide without a feature is a target');
ok(bases.has('v:chat') && bases.has('v:inbox'), 'views are targets');
eq([...bases].filter((i) => i.startsWith('c:')).length, new Set(real.courses.map((c) => c.id)).size, 'every course is a target');
const hash = run('navModelHash(navModelTargets())');
ok(/^[0-9a-f]{16}$/.test(hash) && hash === run('navModelHash(navModelTargets())'), 'a stable hash');
ok(hash !== run('navModelHash(navModelTargets().slice(1))'), 'other targets, another hash');

// Off by default: the rules' fallback, no request to the model.
const ask = async (q) => { ctx.__q = q; const r = run('navigatorAnswer(__q)'); const a = r.answer.pending ? await r.answer.pending : r.answer; return { intent: r.intent, a }; };
(async () => {
  ok(!run('navModelOn()'), 'off before the state is read');
  let r = await ask('ζζζζ ξξξξ');
  ok(!r.a.semantic && !posts.some(([p]) => p.startsWith('/api/navigator-model')), 'the rules only');
  // A model chosen: a request the rules understood does not go to the model.
  run("nmState={selected:'test-fake',models:[{id:'test-fake',title:{en:'Test model (MOCK)',el:'Δοκιμαστικό μοντέλο (MOCK)'},mock:true,installed:true,bytes:0,params:'0',pinned:true}],licence:'x',job:null}");
  ok(run('navModelOn()'), 'on with a chosen model');
  posts.length = 0;
  r = await ask('άνοιξε τα εισερχόμενα');
  ok(r.intent === 'open_view' && !posts.some(([p]) => p.startsWith('/api/navigator-model')), 'understood by the rules: no model');
  // Not understood: targets once, then the ranking; the nearest feature is proposed.
  rankAnswer = { model: 'test-fake', ms: 2, results: [{ id: 'f:md2tex', score: 0.91 }, { id: 'c:' + real.courses[0].id, score: 0.25 }, { id: 'v:chat', score: 0.2 }] };
  r = await ask('ζζζζ ξξξξ');
  const modelPosts = () => posts.map(([p]) => p).filter((p) => p.startsWith('/api/navigator-model'));
  eq(modelPosts(), ['/api/navigator-model/targets', '/api/navigator-model/rank'], 'targets, then rank (the local search of the fallback may run beside it)');
  eq([r.a.feature, r.a.semantic.model, r.a.semantic.score], ['md2tex', 'test-fake', 0.91]);
  ok(r.a.why.includes('Κατά το νόημα') && r.a.why.includes('0.91'), 'the answer says it came from the model');
  ok(r.a.actions.length === 2 && r.a.actions.every((x) => !x.change), 'Open and Show me, no change');
  eq(r.a.items.length, 1, 'only targets above the floor are listed');
  posts.length = 0;
  r = await ask('ζζζζ ξξξξ ωωωω');
  eq(modelPosts(), ['/api/navigator-model/rank'], 'the targets are sent once');
  // The service forgot the targets (a restart): sent again, then ranked.
  knownHash = null; posts.length = 0;
  r = await ask('ζζζζ ξξξξ');
  eq(modelPosts(), ['/api/navigator-model/rank', '/api/navigator-model/targets', '/api/navigator-model/rank'], 'sent again after a 404');
  // A course and a view by meaning.
  rankAnswer = { model: 'test-fake', ms: 2, results: [{ id: 'c:' + real.courses[0].id, score: 0.8 }] };
  r = await ask('ζζζζ ξξξξ');
  eq(r.a.course, real.courses[0].title, 'a course');
  rankAnswer = { model: 'test-fake', ms: 2, results: [{ id: 'v:chat', score: 0.8 }] };
  r = await ask('ζζζζ ξξξξ');
  calls.length = 0; r.a.actions[0].run(); eq(calls, [['open', 'chat']], 'a view, opened only by its button');
  // A weak answer of the rules (a search, or a score under 0.78) stays; the model adds "maybe you mean" under it.
  // A floor on z too: an answer close to the request's other scores is not given.
  run("NM_FLOOR['test-fake']={score:0.3,z:2}");
  rankAnswer = { model: 'test-fake', ms: 2, results: [{ id: 'f:md2tex', score: 0.9, z: 1.2 }] };
  r = await ask('ζζζζ ξξξξ');
  ok(!r.a.semantic, 'under the z floor: the fallback');
  rankAnswer = { model: 'test-fake', ms: 2, results: [{ id: 'f:md2tex', score: 0.9, z: 3.1 }] };
  r = await ask('ζζζζ ξξξξ');
  eq([r.a.feature, r.a.semantic.z], ['md2tex', 3.1], 'above both floors');
  run("NM_FLOOR['test-fake']={score:0.3,z:0}");
  rankAnswer = { model: 'test-fake', ms: 2, results: [{ id: 'f:md2tex', score: 0.9 }] };
  ctx.__q = 'ψάξε για μετασχηματισμό laplace';
  let w = run('navigatorAnswer(__q)');
  ok(w.intent !== 'fallback' && (w.score < 0.78 || w.intent === 'search') && w.answer.suggest, 'a weak answer gets a suggestion: ' + w.intent);
  let sug = await w.answer.suggest;
  eq([sug.feature, sug.semantic.model], ['md2tex', 'test-fake'], 'the model\'s suggestion');
  ok(!w.answer.semantic && !w.answer.pending?.semantic, 'the rules\' answer is not replaced');
  rankAnswer = { model: 'test-fake', ms: 2, results: [{ id: 'f:md2tex', score: 0.1 }] };
  w = run('navigatorAnswer(__q)');
  eq(await w.answer.suggest, null, 'below the floor: no suggestion');
  ctx.__q = 'πώς κάνω markdown σε latex';
  w = run('navigatorAnswer(__q)');
  ok(w.score >= 0.78 && !w.answer.suggest, 'a sure answer of the rules: no suggestion (' + w.intent + ')');
  ok(run('navSameTarget({feature:"md2tex"},{feature:"md2tex"})') && !run('navSameTarget({feature:"md2tex"},{feature:"print"})'), 'the same target is not suggested twice');
  // Below the floor: the rules' fallback stays.
  rankAnswer = { model: 'test-fake', ms: 2, results: [{ id: 'f:md2tex', score: 0.1 }] };
  r = await ask('ζζζζ ξξξξ');
  ok(!r.a.semantic && r.a.text.length > 0, 'below the floor: the fallback');
  // Back to the rules.
  run("nmState={...nmState,selected:'rules'}"); posts.length = 0;
  r = await ask('ζζζζ ξξξξ');
  ok(!r.a.semantic && !posts.some(([p]) => p.startsWith('/api/navigator-model')), 'the rules again');
  ok(!calls.some(([n]) => n === 'navSpotlight'), 'nothing started by itself');
  console.log(`navigator model JS contract: ${checks} checks passed`);
})().catch((e) => { console.error(e); process.exit(1); });
