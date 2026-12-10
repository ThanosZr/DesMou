'use strict';
// USER D222: the Navigator may use an optional local model, chosen by the person. The default is
// the Navigator's own rules (no weights, ~1 ms, also in the executable); a model (E5 small is the
// recommended one, E5 base and large are heavier) is downloaded only on a click, checked against
// its pinned SHA-256 and run on this computer (desmou/navigator_model.py). It is asked only when
// the rules understand nothing: the request goes to the local service, which returns the nearest
// features, guides, views and courses of the registry by meaning; the answer proposes them, with
// "Open" and "Show me", and says that it came from the model. Nothing runs by itself and nothing
// leaves the computer.
const NM_WORDS = {
  en: { label: 'Model', rules: 'Rules (built in, no download)', size: '{n} MB', install: 'Download {n} ({y} MB)', installing: 'Downloading… {n} %', cancel: 'Stop',
    installed: 'installed', notPinned: 'not available yet (its files are not pinned)', runtime: 'Needs the model runtime: python -m pip install ".[navigator]"', package: 'The executable has no model runtime; the rules are used.',
    failed: 'The download failed; nothing was installed.', mock: 'MOCK', why: 'By meaning (model {n}, similarity {y})', maybe: 'Maybe you mean:', note: 'Local: the request stays on this computer. Used only where the rules understand nothing.',
    licence: 'Licence: {n}. From huggingface.co, checked by SHA-256.', busy: 'The model is busy, try again.', open: 'Open', course: 'Course',
    cpu: 'Runs on the processor (CPU)', chip: 'Model: {n}', rulesShort: 'Rules', settings: 'Settings', section: 'Navigator', local: 'Local · offline · nothing leaves this device', applied: 'A choice here applies at once.', gpu: 'GPU acceleration · future extension (planned)', gpuNote: 'Planned, not in this version: it needs an extra runtime (onnxruntime-gpu with CUDA, or DirectML on Windows) and a graphics driver; the models run on the CPU.' },
  el: { label: 'Μοντέλο', rules: 'Κανόνες (ενσωματωμένο, χωρίς κατέβασμα)', size: '{n} MB', install: 'Κατέβασμα {n} ({y} MB)', installing: 'Κατέβασμα… {n} %', cancel: 'Διακοπή',
    installed: 'εγκατεστημένο', notPinned: 'δεν διατίθεται ακόμη (τα αρχεία του δεν έχουν καταγραφεί)', runtime: 'Θέλει το runtime των μοντέλων: python -m pip install ".[navigator]"', package: 'Το εκτελέσιμο δεν έχει runtime μοντέλων· χρησιμοποιούνται οι κανόνες.',
    failed: 'Το κατέβασμα απέτυχε· δεν εγκαταστάθηκε τίποτα.', mock: 'MOCK', why: 'Κατά το νόημα (μοντέλο {n}, ομοιότητα {y})', maybe: 'Ίσως εννοείς:', note: 'Τοπικό: το ερώτημα μένει σε αυτόν τον υπολογιστή. Μόνο όπου οι κανόνες δεν καταλαβαίνουν.',
    licence: 'Άδεια: {n}. Από το huggingface.co, με έλεγχο SHA-256.', busy: 'Το μοντέλο είναι απασχολημένο, δοκίμασε ξανά.', open: 'Άνοιγμα', course: 'Μάθημα',
    cpu: 'Εκτέλεση στον επεξεργαστή (CPU)', chip: 'Μοντέλο: {n}', rulesShort: 'Κανόνες', settings: 'Ρυθμίσεις', section: 'Navigator', local: 'Τοπικό · εκτός σύνδεσης · τίποτα δεν φεύγει από τη συσκευή', applied: 'Η επιλογή εδώ εφαρμόζεται αμέσως.', gpu: 'Επιτάχυνση GPU · μελλοντική επέκταση (στο πλάνο)', gpuNote: 'Στο πλάνο, όχι σε αυτή την έκδοση: θέλει επιπλέον runtime (onnxruntime-gpu με CUDA ή DirectML στα Windows) και driver κάρτας γραφικών· τα μοντέλα τρέχουν στον επεξεργαστή.' },
};
const nmEl = () => typeof lang === 'string' && lang === 'el';
const nmw = (k, n, y) => { const s = NM_WORDS[nmEl() ? 'el' : 'en'][k] ?? k; return s.replace('{n}', n === undefined ? '' : String(n)).replace('{y}', y === undefined ? '' : String(y)); };
// A model answers only above this similarity and this distance from the request's other scores
// (z, in standard deviations), chosen per model on the development sets by tools/navigator_model_eval.py
// (navigator-model run 46384154006, D228; DESMOU_OPTIMIZATION.md OPT-051).
const NM_FLOOR = { 'e5-small': { score: 0.90, z: 5.0 }, 'e5-base': { score: 0.88, z: 4.0 }, 'e5-large': { score: 0.84, z: 3.5 }, 'test-fake': { score: 0.30, z: 0 } };
const nmAbove = (x, model) => { const f = NM_FLOOR[model] || { score: 0.9, z: 0 }; return x.score >= f.score && (x.z ?? Infinity) >= f.z; };
let nmState = null, nmSent = new Map(), nmPoll = null;

function navModelLoad() {
  return api('/api/navigator-model').then((s) => { nmState = s; navModelPrepare(); return s; }, () => { nmState = null; return null; });
}
// With a model chosen, its targets are embedded in idle time after the catalogue, not at the first question.
function navModelPrepare() {
  if (!navModelOn() || !(typeof data !== 'undefined' && data?.courses?.length)) return;
  const go = () => { const targets = navModelTargets(), hash = navModelHash(targets), model = nmState?.selected;
    if (navModelOn() && nmSent.get(model) !== hash) api('/api/navigator-model/targets', { hash, targets }).then(() => nmSent.set(model, hash), () => {}); };
  if (typeof requestIdleCallback === 'function') requestIdleCallback(go, { timeout: 3000 }); else setTimeout(go, 0);
}
function navModelOn() { return !!nmState && nmState.selected && nmState.selected !== 'rules'; }

// ---------------------------------------------------------------- the targets: what a model may propose
// Each target is sent as a few short passages ('id@n'): its title, its sentence and its sample
// question, in Greek and in English, apart; the service scores a target by its best passage.
function navModelTargets() {
  const out = [], add = (id, texts) => { let n = 0; for (const t of new Set(texts.filter(Boolean).map((x) => String(x).trim()).filter(Boolean))) out.push({ id: id + '@' + n++, text: t.slice(0, 400) }); };
  const both = (x) => (x ? [x.el, x.en] : []);
  if (typeof FEATURES !== 'undefined') for (const f of FEATURES) add('f:' + f.id, [...both(f.title), ...both(f.text), ...both(f.ask)]);
  if (typeof NAV_GUIDES !== 'undefined') for (const g of NAV_GUIDES) if (!g.feature) add('g:' + g.id, [...both(g.title), ...both(g.steps?.[0])]);
  if (typeof NAV_VIEWS !== 'undefined') for (const [kind] of NAV_VIEWS) add('v:' + kind, [NAV_WORDS.el['v_' + kind], NAV_WORDS.en['v_' + kind]]);
  for (const c of (typeof data !== 'undefined' && data?.courses) || []) add('c:' + c.id, [c.title, ...(c.titles || [])].slice(0, 3));
  if (typeof threadsTargets === 'function') for (const t of threadsTargets()) out.push(t); // D426: the discussions, by meaning too
  const seen = new Set();
  return out.filter((t) => /^[a-z0-9][a-z0-9:_.-]{0,99}@[0-9]{1,2}$/.test(t.id) && !seen.has(t.id) && seen.add(t.id)).slice(0, 800);
}
// FNV-1a, 64 bits, of the targets: the service keeps their vectors under it.
function navModelHash(targets) {
  let h = 0xcbf29ce484222325n; const p = 0x100000001b3n, s = JSON.stringify(targets);
  for (let i = 0; i < s.length; i++) { h ^= BigInt(s.charCodeAt(i)); h = (h * p) & 0xffffffffffffffffn; }
  return h.toString(16).padStart(16, '0');
}
async function navModelRank(text) {
  const targets = navModelTargets(), hash = navModelHash(targets), model = nmState?.selected;
  const send = async () => { await api('/api/navigator-model/targets', { hash, targets }); nmSent.set(model, hash); };
  if (nmSent.get(model) !== hash) await send();
  try { return await api('/api/navigator-model/rank', { hash, q: String(text).slice(0, 500), k: 5 }); }
  catch (e) { if (e.status !== 404) throw e; await send(); return api('/api/navigator-model/rank', { hash, q: String(text).slice(0, 500), k: 5 }); }
}

// ---------------------------------------------------------------- the answer by meaning
function navModelItem(id) {
  const [kind, ref] = [id.slice(0, 1), id.slice(2)];
  if (kind === 'f' && typeof FEATURE_BY_ID !== 'undefined' && FEATURE_BY_ID.has(ref)) {
    const f = FEATURE_BY_ID.get(ref), title = nmEl() ? f.title.el : f.title.en;
    return { label: f.icon + ' ' + title, detail: nmEl() ? f.text.el : f.text.en, feature: ref,
      actions: [navAction(nw('f_open', title), () => featureOpen(ref)), ...(featureGuide(ref) ? [navAction(nw('f_show', title), (b) => featuresShow(ref, b))] : [])] };
  }
  if (kind === 'g') { const g = NAV_GUIDES.find((x) => x.id === ref); if (g) return { label: navText(g.title), detail: navText(g.steps[0] || ''), guide: g, actions: [navAction(nw('show'), () => navSpotlight(g, 0))] }; }
  if (kind === 'v') return { label: nw('view_open', nw('v_' + ref)), detail: '', view: ref, actions: [navAction(nw('view_open', nw('v_' + ref)), () => navOpenView(ref))] };
  if (kind === 'c') { const c = navCourseOf(ref); if (c) return { ...navCourseItem(c), course: c.title }; }
  if (kind === 't' && typeof threadsByKey === 'function') { const t = threadsByKey(id); if (t) return { label: t.title, detail: [thw(t.kind), t.detail].filter(Boolean).join(' · '), thread: t.id, actions: [navAction(thw('open'), () => t.open())] }; }
  return null;
}
// The model's answer for a request the rules did not understand, or null below the floor.
async function navModelAnswer(q) {
  let r;
  try { r = await navModelRank(q.raw); } catch (e) { return e.status === 429 ? { text: nmw('busy'), items: [] } : null; }
  const hits = (r.results || []).filter((x) => nmAbove(x, r.model)).map((x) => ({ ...x, item: navModelItem(x.id) })).filter((x) => x.item);
  if (!hits.length) return null;
  const top = hits[0].item, title = (nmState?.models || []).find((m) => m.id === r.model);
  const answer = { text: nmw('maybe') + ' ' + top.label, items: hits.slice(0, 3).map((x) => ({ label: x.item.label, detail: x.item.detail, actions: x.item.actions })),
    actions: top.actions, semantic: { model: r.model, score: hits[0].score, z: hits[0].z ?? null, ms: r.ms }, why: nmw('why', title ? (nmEl() ? title.title.el : title.title.en) : r.model, hits[0].score.toFixed(2)) };
  if (top.feature) answer.feature = top.feature;
  if (top.guide) answer.guide = top.guide;
  if (top.course) answer.course = top.course;
  return answer;
}
if (typeof navigatorSemantic === 'function') navigatorSemantic({ on: navModelOn, answer: navModelAnswer });

// ---------------------------------------------------------------- the choice
// D426 (USER 10/12/2026 14:35, «αυτά του navigator βάλτα στα settings»): the model, the CPU line and the planned GPU live in
// Settings ▸ Navigator; the Navigator's head keeps one quiet chip with the model's name that opens them.
function navModelBar(s) {
  const box = node('div'); box.className = 'nm-chip-row'; box.dataset.nmChipRow = '1';
  const st = nmState;
  if (!st) { navModelLoad().then((x) => { if (x && s.panel?.isConnected) navigatorDraw(s); }); return box; }
  const m = st.models.find((x) => x.id === st.selected), job = st.job && st.job.state === 'running' ? ' · ' + nmw('installing', st.job.progress) : '';
  const b = button(nmw('chip', m ? (nmEl() ? m.title.el : m.title.en) : nmw('rulesShort')) + job, () => { if (typeof settingsOpen === 'function') settingsOpen('settings-nm-select'); });
  b.className = 'nm-chip'; b.dataset.nmSettings = '1'; b.title = nmw('settings'); b.type = 'button';
  box.append(b); return box;
}
// Settings ▸ Navigator: its fieldset's content, redrawn when Settings opens and while a download runs.
function navModelSetting() { const box = node('div'); box.id = 'settings-nm'; return box; }
function navModelSettingDraw() {
  const host = document.getElementById('settings-nm'); if (!host) return;
  const legend = host.parentElement?.querySelector('legend'); if (legend) legend.textContent = nmw('section');
  const local = node('p', nmw('local') + ' · ' + nmw('applied')); local.className = 'settings-hint';
  host.replaceChildren(local, navModelControls(navModelSettingDraw));
}
function navModelRedrawAll() {
  navModelSettingDraw();
  if (typeof navigatorDraw !== 'function') return;
  const states = [...(typeof dockTabs === 'function' ? dockTabs() : []).filter((t) => t.kind === 'navigator').map((t) => t.navigator), typeof navPop !== 'undefined' ? navPop?.state : null];
  for (const st of states) if (st?.panel?.isConnected) navigatorDraw(st);
}
function navModelControls(redraw) {
  const box = node('div'); box.className = 'nm-bar'; box.dataset.nmBar = '1';
  const st = nmState;
  if (!st) { navModelLoad().then((x) => { if (x) redraw(); }); return box; }
  const label = node('label', nmw('label') + ' '); const pick = node('select'); pick.dataset.nmSelect = '1'; pick.id = 'settings-nm-select'; pick.setAttribute('aria-label', nmw('label'));
  const opt = (value, text) => { const o = node('option', text); o.value = value; pick.append(o); };
  opt('rules', nmw('rules'));
  for (const m of st.models) {
    const mb = Math.round(m.bytes / 1048576), name = nmEl() ? m.title.el : m.title.en;
    opt(m.id, [name, m.params, m.mock ? nmw('mock') : m.pinned ? nmw('size', mb) : nmw('notPinned'), m.installed ? '✓ ' + nmw('installed') : ''].filter(Boolean).join(' · '));
  }
  pick.value = st.selected;
  const say = node('small'); say.className = 'nm-status'; say.setAttribute('role', 'status');
  const act = node('span');
  const draw = () => {
    act.replaceChildren(); say.textContent = '';
    const m = st.models.find((x) => x.id === pick.value), job = st.job;
    if (job && job.state === 'running') { say.textContent = nmw('installing', job.progress); const c = button(nmw('cancel'), async () => { st.job = await api('/api/navigator-model/cancel', {}); draw(); }); c.dataset.nmCancel = '1'; act.append(c); return; }
    if (job && job.state === 'failed' && job.model === pick.value) say.textContent = nmw('failed');
    if (!m || m.installed) { say.textContent = say.textContent || nmw('note'); return; }
    if (st.packaged) { say.textContent = nmw('package'); return; }
    if (st.runtime_missing?.length) { say.textContent = nmw('runtime'); return; }
    if (!m.pinned) { say.textContent = nmw('notPinned'); return; }
    const mb = Math.round(m.bytes / 1048576), name = nmEl() ? m.title.el : m.title.en;
    const b = button(nmw('install', name, mb), async () => { try { st.job = await api('/api/navigator-model/install', { model: m.id }); } catch { st.job = { model: m.id, state: 'failed', progress: 0 }; } navModelWatch(); draw(); });
    b.dataset.nmInstall = m.id; act.append(b); say.textContent = nmw('licence', st.licence);
  };
  pick.onchange = async () => {
    const m = st.models.find((x) => x.id === pick.value);
    if (pick.value === 'rules' || m?.installed) { try { nmState = await api('/api/navigator-model/select', { model: pick.value }); navModelPrepare(); } catch { /* the list says why */ } navModelRedrawAll(); return; }
    draw();
  };
  // USER D223: GPU acceleration is in the plan, shown greyed out; this version runs the models on the CPU.
  const gpu = node('label'); gpu.className = 'nm-gpu'; gpu.dataset.nmGpu = 'planned'; gpu.title = nmw('gpuNote'); gpu.setAttribute('aria-disabled', 'true');
  const tick = node('input'); tick.type = 'checkbox'; tick.disabled = true; tick.checked = false;
  gpu.append(tick, ' ' + nmw('gpu'));
  const cpu = node('small', nmw('cpu')); cpu.className = 'nm-device';
  label.append(pick); box.append(label, act, cpu, gpu, say); draw();
  return box;
}
// While a download runs, Settings and the Navigator's chip are redrawn with its progress; at the end the model is chosen.
function navModelWatch() {
  if (nmPoll) return;
  nmPoll = setInterval(async () => {
    const st = await navModelLoad();
    if (!st || !st.job || st.job.state !== 'running') {
      clearInterval(nmPoll); nmPoll = null;
      if (st?.job?.state === 'succeeded') { nmState = await api('/api/navigator-model/select', { model: st.job.model }).catch(() => st); navModelPrepare(); }
    }
    navModelRedrawAll();
  }, 1000);
}
