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
    discoveryOpen: record('discovery'), discordOpen: record('discord'), api: async () => ({ records: {}, documents: [], entries: [], results: [], query: [], suggestions: [] }),
    JSON, Math, Number, Set, Map, WeakMap, Object, Array, String, RegExp, Promise, URL, Date, encodeURIComponent, structuredClone, performance,
  });
  const files = ['file_viewer.js', 'settings.js', 'forum.js', 'navigator.js', 'inbox.js', 'markdown.js', 'docs.js', 'doctools.js', 'findbar.js', 'mdtex.js', 'srcsync.js', 'features.js'];
  for (const f of files) { const p = path.join(web, f); if (fs.existsSync(p)) vm.runInContext(fs.readFileSync(p, 'utf8'), ctx, { filename: f }); }
  // The page's own openers, recorded (these are defined by the scripts above).
  for (const [name, as] of [['forumOpen', 'forum-window'], ['navSpotlight', 'tour'], ['viewerOpen', 'viewer'], ['featuresShow', 'tour'],
    ['settingsOpen', 'settings'], ['discordOpen', 'discord'], ['discoveryOpen', 'discovery']])
    if (typeof ctx[name] === 'function') ctx[name] = (...a) => calls.push([as, ...a]);
  return { ctx, calls };
}

function outcome(env, q) {
  const { ctx, calls } = env;
  ctx.__q = q;
  const r = vm.runInContext('navigatorAnswer(__q)', ctx);
  const tokens = new Set(['intent:' + r.intent]);
  for (const c of vm.runInContext('navBest(navigatorAnswer(__q).q)', ctx)) tokens.add('course:' + c.title);
  if (r.answer.guide) tokens.add('guide:' + r.answer.guide.id);
  if (r.answer.feature) tokens.add('feature:' + r.answer.feature);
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

function score(env) {
  const groups = {}, failures = [];
  for (const item of corpus.items) {
    let tokens;
    try { tokens = outcome(env, item.q).tokens; } catch (e) { tokens = new Set(['error:' + e.message]); }
    const ok = matches(tokens, item.ok);
    const g = groups[item.g] || (groups[item.g] = { n: 0, ok: 0 });
    g.n++; if (ok) g.ok++;
    if (!ok) failures.push({ q: item.q, want: item.ok, got: [...tokens] });
  }
  const n = corpus.items.length, good = n - failures.length;
  return { n, ok: good, rate: +(100 * good / n).toFixed(1), groups, failures };
}

const pct = (xs, p) => { const s = [...xs].sort((a, b) => a - b); return s[Math.min(s.length - 1, Math.floor(p * (s.length - 1)))]; };
function timeAll(env, queries, rounds) {
  const { ctx } = env, times = [];
  for (const q of queries) { ctx.__q = q; vm.runInContext('navigatorAnswer(__q)', ctx); } // warm-up: indexes built once per catalogue
  for (let k = 0; k < rounds; k++) for (const q of queries) { ctx.__q = q; const t0 = performance.now(); vm.runInContext('navigatorAnswer(__q)', ctx); times.push(performance.now() - t0); }
  return { n: times.length, p50: +pct(times, 0.5).toFixed(3), p95: +pct(times, 0.95).toFixed(3), max: +Math.max(...times).toFixed(3) };
}
function firstAnswer(courses, q) {
  const env = contextFor(courses); env.ctx.__q = q;
  const t0 = performance.now(); vm.runInContext('navigatorAnswer(__q)', env.ctx); return +(performance.now() - t0).toFixed(2);
}

const env = contextFor(real.courses);
const result = { web, ...score(env) };
if (flag('--timing')) {
  const rounds = +option('--rounds', 20);
  result.corpus_time = timeAll(env, corpus.items.map((i) => i.q), rounds);
  // OPT-046's eight requests, on the real catalogue and on 2 000 synthetic courses more.
  const eight = ['Βάλε τη γραμμική άλγεβρα στα αγαπημένα', 'παλιά θέματα σήματα 2024', 'πώς ανεβάζω λύση', 'ιδιοτιμές', 'Γλώσσες Προγραμματισμού', 'glwsses programmatismou', 'ανάλυση συστημάτων 5', 'άνοιξε τον προγραμματισμό'];
  result.opt046_300 = timeAll(env, eight, 100);
  const big = Array.from({ length: 2000 }, (_, i) => ({ id: 'ntua-ece:course:' + (90000 + i), title: (i % 2 ? 'Μάθημα ' : 'Course ') + i + ' Ανάλυση Συστημάτων', titles: [], semesters: [1 + (i % 10)] })).concat(real.courses);
  result.opt046_2300 = timeAll(contextFor(big), eight, 100);
  result.first_answer_ms = { c300: firstAnswer(real.courses, 'Γλώσσες Προγραμματισμού'), c2300: firstAnswer(big, 'Γλώσσες Προγραμματισμού') };
  // OPT-045: random requests within the page's 500-character bound.
  let seed = 7; const rnd = () => (seed = (seed * 1103515245 + 12345) % 2147483648) / 2147483648;
  const alphabet = 'αβγδεζηθικλμνξοπρστυφχψωάέήίόύώ abcdefghijklmnopqrstuvwxyz0123456789 ';
  const random = Array.from({ length: +option('--random', 2000) }, () => { const len = Math.floor(rnd() * rnd() * 500); let s = ''; for (let i = 0; i < len; i++) s += alphabet[Math.floor(rnd() * alphabet.length)]; return s; });
  result.opt045_random = timeAll(env, random, 1);
  // The bound itself: 200 requests of exactly 500 characters (words of 3-9 letters).
  const words = () => { let s = ''; while (s.length < 500) { const n = 3 + Math.floor(rnd() * 7); for (let i = 0; i < n; i++) s += alphabet[Math.floor(rnd() * 31)]; s += ' '; } return s.slice(0, 500); };
  result.opt045_500 = timeAll(env, Array.from({ length: 200 }, words), 1);
}
if (flag('--json')) console.log(JSON.stringify({ ...result, failures: result.failures.length }));
else {
  console.log(`${result.web}\n${result.ok} / ${result.n} = ${result.rate} %`);
  for (const [g, x] of Object.entries(result.groups)) console.log(`  ${g.padEnd(10)} ${x.ok} / ${x.n}`);
  if (flag('--verbose')) for (const f of result.failures) console.log(`  ✗ ${f.q}\n      want ${f.want.join(' | ')}\n      got  ${f.got.join(' ')}`);
  for (const k of ['corpus_time', 'opt046_300', 'opt046_2300', 'first_answer_ms', 'opt045_random', 'opt045_500']) if (result[k]) console.log(`  ${k}: ${JSON.stringify(result[k])}`);
}
