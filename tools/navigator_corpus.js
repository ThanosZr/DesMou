'use strict';
// USER D216: the Greek Navigator corpus (fixtures/navigator_greek_corpus.json) answered by the
// Navigator of a web folder, without a browser: the success rate per group and the answer time
// (DESMOU_OPTIMIZATION.md OPT-050). Developer tool, never in CI; the contract that keeps the
// result is tests/test_navigator_greek_js.js.
//
//   node tools/navigator_corpus.js                  # web/ of this checkout
//   node tools/navigator_corpus.js --web /tmp/old   # another tree's web/ (e.g. git archive of the base)
//   node tools/navigator_corpus.js --verbose        # every failing request and what it gave
//   node tools/navigator_corpus.js --timing         # also OPT-045/OPT-046 style timings
//   node tools/navigator_corpus.js --json           # one JSON line
//   node tools/navigator_corpus.js --server URL --session S [--floor F] [--items]
//        # D222: the chosen model of a running DesMou answers what the rules did not understand
//        # (tools/navigator_model_eval.py starts the server); --items prints every request's result
//
// An answer's outcome tokens: intent:<id>, course:<title> (navBest), guide:<id>, feature:<id>,
// view:<kind> (what each plain, non-change action of the answer opens, run against stubs: a
// change is never run). Nothing is sent anywhere; the API is a stub.
const fs = require('node:fs'), path = require('node:path'), vm = require('node:vm');
const args = process.argv.slice(2);
const flag = (name) => args.includes(name);
const option = (name, value) => { const k = args.indexOf(name); return k >= 0 ? args[k + 1] : value; };
const root = path.resolve(__dirname, '..');
const web = path.resolve(option('--web', path.join(root, 'web')));
const corpus = JSON.parse(fs.readFileSync(option('--corpus', path.join(root, 'fixtures/navigator_greek_corpus.json')), 'utf8'));
const real = JSON.parse(fs.readFileSync(path.join(root, 'fixtures/catalogue_courses.json'), 'utf8'));
const server = option('--server', null), session = option('--session', null), floor = option('--floor', null);
const modelMs = { targets: [], rank: [] };
// D222: with --server, the model's routes go to a real DesMou (its session), the rest stays a stub.
async function realApi(p, body) {
  const r = await fetch(server + p, { method: body === undefined ? 'GET' : 'POST', headers: { 'X-DesMou-Session': session, 'Content-Type': 'application/json', Origin: server }, body: body === undefined ? undefined : JSON.stringify(body) });
  if (!r.ok) { const e = Error('request failed'); e.status = r.status; throw e; }
  const out = await r.json();
  if (p.endsWith('/targets')) modelMs.targets.push(out.ms); else if (p.endsWith('/rank')) modelMs.rank.push(out.ms);
  return out;
}

function contextFor(courses) {
  const calls = [];
  const byTitle = (t) => courses.find((c) => c.title === t)?.id;
  const exams = [];
  for (const [title, year, period, date] of [['Σήματα και Συστήματα', 2024, 'feb', '2024-02-10'], ['Σήματα και Συστήματα', 2099, 'feb', '2099-02-10'],
    ['Γραμμική Άλγεβρα', 2023, 'feb', '2023-02-01'], ['Γραμμική Άλγεβρα', 2099, 'sep', '2099-09-01']])
    if (byTitle(title)) exams.push({ course_id: byTitle(title), year, period, raw_period: period, date, observation_id: 'o' + exams.length });
  const data = { snapshot: 'a'.repeat(64), courses, exams, folders: [], artifacts: [] };
  const tabs = [{ id: 'view-1', kind: 'home' }];
  const record = (name) => (...a) => calls.push([name, ...a]);
  const ctx = vm.createContext({
    console: { log() {}, warn() {}, error() {} }, setInterval: () => 1, clearInterval() {}, setTimeout: () => 1, clearTimeout() {}, lang: 'el', childNonce: null, connected: true, data, session: 's',
    dockTabs: () => tabs, groups: [{ id: 'left', active: 'view-1' }], dockFocus: 'view-1', dockMounts: new Map(),
    workspaceOpen: record('open'), dockOpen: record('dockOpen'), dockResetPositions: record('reset'), settingsOpen: record('settings'),
    discoveryOpen: record('discovery'), discordOpen: record('discord'),
    api: async (p, body) => (server && p.startsWith('/api/navigator-model') ? realApi(p, body) : { records: {}, documents: [], entries: [], results: [], query: [], suggestions: [] }),
    JSON, Math, Number, Set, Map, WeakMap, Object, Array, String, RegExp, Promise, URL, Date, BigInt, encodeURIComponent, structuredClone, performance,
  });
  const files = ['file_viewer.js', 'settings.js', 'forum.js', 'navigator.js', 'inbox.js', 'markdown.js', 'docs.js', 'doctools.js', 'findbar.js', 'mdtex.js', 'srcsync.js', 'features.js', 'navmodel.js'];
  for (const f of files) { const p = path.join(web, f); if (fs.existsSync(p)) vm.runInContext(fs.readFileSync(p, 'utf8'), ctx, { filename: f }); }
  // The page's own openers, recorded (these are defined by the scripts above).
  for (const [name, as] of [['forumOpen', 'forum-window'], ['navSpotlight', 'tour'], ['viewerOpen', 'viewer'], ['featuresShow', 'tour'],
    ['settingsOpen', 'settings'], ['discordOpen', 'discord'], ['discoveryOpen', 'discovery']])
    if (typeof ctx[name] === 'function') ctx[name] = (...a) => calls.push([as, ...a]);
  return { ctx, calls };
}

function outcome(env, q, resolved) {
  const { ctx, calls } = env;
  ctx.__q = q;
  const r = resolved || vm.runInContext('navigatorAnswer(__q)', ctx);
  const tokens = new Set(['intent:' + r.intent]);
  ctx.__r = r;
  for (const c of vm.runInContext('navBest(__r.q)', ctx)) tokens.add('course:' + c.title);
  if (r.answer.guide) tokens.add('guide:' + r.answer.guide.id);
  if (r.answer.feature) tokens.add('feature:' + r.answer.feature);
  if (r.answer.course) tokens.add('course:' + r.answer.course); // D222: a course by meaning
  if (r.answer.semantic) tokens.add('semantic'); else if (r.intent === 'fallback') tokens.add('nothing'); // D222: no answer by intent or by meaning
  for (const a of r.answer.actions || []) {
    if (a.change) continue;
    const n = calls.length;
    try { a.run(); } catch { /* a view helper the stubs do not have */ }
    for (const [name, kind, ref] of calls.slice(n)) {
      if (name === 'open') tokens.add('view:' + kind);
      else if (name === 'dockOpen') tokens.add('view:' + kind);
      else if (name === 'settings') tokens.add('view:settings');
      else if (name === 'discovery') tokens.add('view:search');
      else if (name === 'discord') tokens.add('view:discord');
      else if (name === 'forum-window') tokens.add('view:forum');
      else if (name === 'tour' && kind?.id) tokens.add('guide:' + kind.id);
      else if (name === 'tour' && typeof kind === 'string') tokens.add('feature:' + kind);
      void ref;
    }
  }
  return { r, tokens };
}
const matches = (tokens, ok) => ok.some((alt) => alt.split('&').every((t) => tokens.has(t)));

async function score(env) {
  const groups = {}, failures = [], items = [];
  for (const item of corpus.items) {
    let tokens, semantic = null, semanticZ = null, suggested = null, suggestScore = null, suggestZ = null;
    try {
      let resolved = null;
      if (server) { // the model's answer arrives later (pending); measure what the person finally sees
        env.ctx.__q = item.q;
        const r = vm.runInContext('navigatorAnswer(__q)', env.ctx);
        resolved = r; // answered once: a second call would ask the model again
        if (r.answer.pending) { const a = await r.answer.pending; resolved = { ...r, answer: a }; semantic = a.semantic?.score ?? null; semanticZ = a.semantic?.z ?? null; }
        if (r.answer.suggest) { const m = await r.answer.suggest; if (m) { suggested = outcome(env, item.q, { ...r, intent: 'semantic', answer: m }).tokens; suggestScore = m.semantic?.score ?? null; suggestZ = m.semantic?.z ?? null; } }
      }
      tokens = outcome(env, item.q, resolved).tokens;
    } catch (e) { tokens = new Set(['error:' + e.message]); }
    const ok = matches(tokens, item.ok);
    const g = groups[item.g] || (groups[item.g] = { n: 0, ok: 0 });
    g.n++; if (ok) g.ok++;
    items.push({ q: item.q, ok: ok ? 1 : 0, semantic_score: semantic, semantic_z: semanticZ, suggest_score: suggestScore, suggest_z: suggestZ, suggest_ok: suggested ? (matches(suggested, item.ok) ? 1 : 0) : null });
    if (!ok) failures.push({ q: item.q, want: item.ok, got: [...tokens] });
  }
  const n = corpus.items.length, good = n - failures.length;
  return { n, ok: good, rate: +(100 * good / n).toFixed(1), groups, failures, items };
}

const pct = (xs, p) => { const s = [...xs].sort((a, b) => a - b); return s[Math.min(s.length - 1, Math.floor(p * (s.length - 1)))]; };
function timeAll(env, queries, rounds) {
  const { ctx } = env, times = [];
  for (const q of queries) { ctx.__q = q; vm.runInContext('navigatorAnswer(__q)', ctx); } // warm-up: indexes built once per catalogue
  for (let k = 0; k < rounds; k++) for (const q of queries) { ctx.__q = q; const t0 = performance.now(); vm.runInContext('navigatorAnswer(__q)', ctx); times.push(performance.now() - t0); }
  return { n: times.length, p50: +pct(times, 0.5).toFixed(3), p95: +pct(times, 0.95).toFixed(3), max: +Math.max(...times).toFixed(3) };
}
function firstAnswer(courses, q, warm = false) {
  const env = contextFor(courses); env.ctx.__q = q;
  // D221: navWarm's pieces as the page runs them in idle time (each timed), before the question.
  const pieces = warm && vm.runInContext('typeof navWarmSteps', env.ctx) === 'function' ? vm.runInContext('navWarmSteps()', env.ctx).map((s) => { const t0 = performance.now(); s(); return +(performance.now() - t0).toFixed(1); }) : null;
  const t0 = performance.now(); vm.runInContext('navigatorAnswer(__q)', env.ctx); const ms = +(performance.now() - t0).toFixed(2);
  return pieces ? { pieces, first: ms } : ms;
}

(async () => {
const env = contextFor(real.courses);
if (server) {
  await vm.runInContext('navModelLoad()', env.ctx);
  if (floor !== null) vm.runInContext(`for(const k of Object.keys(NM_FLOOR))NM_FLOOR[k]={score:${Number(floor)},z:-1e9}`, env.ctx);
}
const result = { web, ...(await score(env)) };
if (server) {
  const st = (xs) => (xs.length ? { n: xs.length, p50: pct(xs, 0.5), p95: pct(xs, 0.95), max: Math.max(...xs) } : null);
  result.model = vm.runInContext('nmState?.selected', env.ctx); result.targets_ms = st(modelMs.targets); result.rank_ms = st(modelMs.rank);
}
if (flag('--timing')) {
  const rounds = +option('--rounds', 20);
  result.corpus_time = timeAll(env, corpus.items.map((i) => i.q), rounds);
  // OPT-046's eight requests, on the real catalogue and on 2 000 synthetic courses more.
  const eight = ['Βάλε τη γραμμική άλγεβρα στα αγαπημένα', 'παλιά θέματα σήματα 2024', 'πώς ανεβάζω λύση', 'ιδιοτιμές', 'Γλώσσες Προγραμματισμού', 'glwsses programmatismou', 'ανάλυση συστημάτων 5', 'άνοιξε τον προγραμματισμό'];
  result.opt046_300 = timeAll(env, eight, 100);
  const big = Array.from({ length: 2000 }, (_, i) => ({ id: 'ntua-ece:course:' + (90000 + i), title: (i % 2 ? 'Μάθημα ' : 'Course ') + i + ' Ανάλυση Συστημάτων', titles: [], semesters: [1 + (i % 10)] })).concat(real.courses);
  result.opt046_2300 = timeAll(contextFor(big), eight, 100);
  result.first_answer_ms = { c300: firstAnswer(real.courses, 'Γλώσσες Προγραμματισμού'), c2300: firstAnswer(big, 'Γλώσσες Προγραμματισμού') };
  result.first_answer_after_idle = { c300: firstAnswer(real.courses, 'Γλώσσες Προγραμματισμού', true), c2300: firstAnswer(big, 'Γλώσσες Προγραμματισμού', true) };
  // OPT-045: random requests within the page's 500-character bound.
  let seed = 7; const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
  const alphabet = 'αβγδεζηθικλμνξοπρστυφχψωάέήίόύώ abcdefghijklmnopqrstuvwxyz0123456789 ';
  const random = Array.from({ length: +option('--random', 2000) }, () => { const len = Math.floor(rnd() * rnd() * 500); let s = ''; for (let i = 0; i < len; i++) s += alphabet[Math.floor(rnd() * alphabet.length)]; return s; });
  result.opt045_random = timeAll(env, random, 1);
  // The bound itself: 200 requests of exactly 500 characters (words of 3-9 letters).
  const words = () => { let s = ''; while (s.length < 500) { const n = 3 + Math.floor(rnd() * 7); for (let i = 0; i < n; i++) s += alphabet[Math.floor(rnd() * 31)]; s += ' '; } return s.slice(0, 500); };
  result.opt045_500 = timeAll(env, Array.from({ length: 200 }, words), 1);
}
if (flag('--json')) console.log(JSON.stringify({ ...result, failures: result.failures.length, items: flag('--items') ? result.items : undefined }));
else {
  console.log(`${result.web}\n${result.ok} / ${result.n} = ${result.rate} %`);
  for (const [g, x] of Object.entries(result.groups)) console.log(`  ${g.padEnd(10)} ${x.ok} / ${x.n}`);
  if (flag('--verbose')) for (const f of result.failures) console.log(`  ✗ ${f.q}\n      want ${f.want.join(' | ')}\n      got  ${f.got.join(' ')}`);
  for (const k of ['corpus_time', 'opt046_300', 'opt046_2300', 'first_answer_ms', 'first_answer_after_idle', 'opt045_random', 'opt045_500']) if (result[k]) console.log(`  ${k}: ${JSON.stringify(result[k])}`);
}
})().catch((e) => { console.error(e); process.exit(1); });
