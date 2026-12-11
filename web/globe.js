'use strict';
// D443 (D440 (2), the owner: «ως εναλλακτική ή και παράλληλα με τον navigator θα το επιλέγει ο χρήστης»): the Navigator's globe.
// Settings ▸ Navigator ▸ «Σφαίρα»: off (the default: nothing changes), in place of the Navigator's conversation, or beside it.
// The open places as points on a sphere round their anchors (courses, people, tools, windows), links between a place and its
// anchors, the closed and recent places on a ring (or only in the list); a click goes there. The globe is drawn by the scene
// engine's core on the render backend (web/scene/globe.js); it needs only the engine's `core` group, installed on the person's
// first choice (POST /api/scene-engine/install, from registry.npmjs.org, D440). Without it, without WebGL2, or when the card
// refuses, the list alone stays; the list is always there, it mirrors the globe for the keyboard and a screen reader. Nothing of
// the person's places leaves the page: only the globe's look comes from the server (/scene-world/globe).
const GLOBE_MODES = ['off', 'instead', 'beside'];
const GLOBE_TOOLS = ['home', 'planner', 'help', 'forum', 'inbox', 'docs', 'organize', 'github', 'chat', 'features', 'connections', 'feed', 'coursemap', 'document', 'editor', 'imgtex', 'profile'];
const globeWords = {
  en: { title: 'Globe', chat: 'Conversation', globe: 'Globe', list: 'Open places', course: 'Courses', person: 'People', tool: 'Tools', window: 'Windows',
    recent: 'Closed and recent', ring: 'Closed places on a ring round the globe', empty: 'No open place yet.', win: 'Window {n}',
    canvas: 'A globe of the open places; the list beside it has the same.', help: 'Drag to turn, wheel to zoom, click to go there. With the globe focused: arrows, + and −, Home.',
    core: 'The globe needs the engine\'s core (three.js and postprocessing, {mb} MB from registry.npmjs.org, once). Until then the list shows the same.',
    install: 'Install the core ({mb} MB)', installing: 'Installing… {d} of {n}', failedInstall: 'The install did not succeed.',
    webgl: 'This browser or graphics card gives no WebGL2: the list shows the same.', build: 'The globe could not be drawn: the list shows the same.',
    lost: 'The graphics card stopped the globe: the list shows the same.', drawing: 'Drawing the globe…',
    setting: 'Navigator globe', s_off: 'Off (default)', s_instead: 'In place of the Navigator\'s conversation', s_beside: 'Beside the Navigator\'s conversation',
    hint: 'Your open places on a globe. The first time you choose it, the engine\'s core (three.js and postprocessing, {mb} MB) is downloaded from registry.npmjs.org, checked and kept on this computer; nothing of yours is sent.',
    coreOn: 'The engine\'s core is installed.', coreOff: 'The engine\'s core is not installed yet: it is downloaded when you save this choice.' },
  el: { title: 'Σφαίρα', chat: 'Συνομιλία', globe: 'Σφαίρα', list: 'Ανοιχτά μέρη', course: 'Μαθήματα', person: 'Άνθρωποι', tool: 'Εργαλεία', window: 'Παράθυρα',
    recent: 'Κλειστά και πρόσφατα', ring: 'Τα κλειστά σε δαχτυλίδι γύρω από τη σφαίρα', empty: 'Δεν υπάρχει ακόμη ανοιχτό μέρος.', win: 'Παράθυρο {n}',
    canvas: 'Σφαίρα με τα ανοιχτά μέρη· η λίστα δίπλα έχει τα ίδια.', help: 'Σύρε για να τη γυρίσεις, ροδέλα για ζουμ, κλικ για να πας εκεί. Όταν είναι επιλεγμένη: βέλη, + και −, Home.',
    core: 'Η σφαίρα θέλει τον πυρήνα της μηχανής (three.js και postprocessing, {mb} MB από το registry.npmjs.org, μία φορά). Ως τότε η λίστα δείχνει τα ίδια.',
    install: 'Εγκατάσταση του πυρήνα ({mb} MB)', installing: 'Εγκατάσταση… {d} από {n}', failedInstall: 'Η εγκατάσταση δεν έγινε.',
    webgl: 'Αυτός ο browser ή η κάρτα γραφικών δεν δίνει WebGL2: η λίστα δείχνει τα ίδια.', build: 'Η σφαίρα δεν σχεδιάστηκε: η λίστα δείχνει τα ίδια.',
    lost: 'Η κάρτα γραφικών σταμάτησε τη σφαίρα: η λίστα δείχνει τα ίδια.', drawing: 'Σχεδιάζεται η σφαίρα…',
    setting: 'Σφαίρα του Navigator', s_off: 'Όχι (προεπιλογή)', s_instead: 'Αντί για τη συνομιλία του Navigator', s_beside: 'Δίπλα στη συνομιλία του Navigator',
    hint: 'Τα ανοιχτά σου μέρη σε μια σφαίρα. Την πρώτη φορά που τη διαλέγεις, ο πυρήνας της μηχανής (three.js και postprocessing, {mb} MB) κατεβαίνει από το registry.npmjs.org, ελέγχεται και μένει σε αυτόν τον υπολογιστή· τίποτα δικό σου δεν στέλνεται.',
    coreOn: 'Ο πυρήνας της μηχανής είναι εγκατεστημένος.', coreOff: 'Ο πυρήνας της μηχανής δεν είναι ακόμη εγκατεστημένος: κατεβαίνει όταν αποθηκεύσεις αυτή την επιλογή.' },
};
const gw = (k, n, d) => { const s = globeWords[typeof lang === 'string' && lang === 'el' ? 'el' : 'en'][k] || k; return s.replace('{n}', n === undefined ? '' : String(n)).replace('{mb}', n === undefined ? '' : String(n)).replace('{d}', d === undefined ? '' : String(d)); };
const gmb = (bytes) => (bytes / 1e6).toFixed(1).replace('.', typeof lang === 'string' && lang === 'el' ? ',' : '.');

function globeMode() { const m = typeof settingsValue === 'object' && settingsValue?.workspace?.globe; return GLOBE_MODES.includes(m) ? m : 'off'; }

// ---------------------------------------------------------------- the graph (pure, given what DesMou knows)
// env: { tabs, groupOf(id), courseTitle(id), personTitle(id), toolTitle(kind), viewTitle(t), chatPerson(), hist: {list, at}, histKey(p),
//        histOpen(p), histReachable(p), histTitle(p) }
function globeGraph(env) {
  const anchors = new Map(), views = [];
  const anchor = (key, kind, label, open) => { if (!anchors.has(key)) anchors.set(key, { key, kind, label, open }); return key; };
  const windows = [];
  for (const t of env.tabs) {
    if (!t || t.detached || t.kind === 'navigator') continue;
    const g = env.groupOf(t.id), own = [];
    if (t.course) own.push(anchor('course:' + t.course, 'course', env.courseTitle(t.course), { kind: 'course', ref: t.course }));
    if (t.kind === 'profile' && t.ref) own.push(anchor('person:' + t.ref, 'person', env.personTitle(t.ref), { kind: 'profile', ref: t.ref }));
    if (t.kind === 'chat') { const p = env.chatPerson(); if (p) own.push(anchor('person:' + p, 'person', env.personTitle(p), { kind: 'profile', ref: p })); }
    if (t.kind !== 'course' && !(t.kind === 'profile' && t.ref) && GLOBE_TOOLS.includes(t.kind)) own.push(anchor('tool:' + t.kind, 'tool', env.toolTitle(t.kind), { kind: t.kind }));
    if (g && g.place === 'window') {
      if (!windows.includes(g.id)) windows.push(g.id);
      own.push(anchor('window:' + g.id, 'window', gw('win', windows.indexOf(g.id) + 1), { window: g.id }));
    }
    if (!own.length) own.push(anchor('tool:' + t.kind, 'tool', env.toolTitle(t.kind), null));
    views.push({ key: 'view:' + t.id, view: t.id, kind: t.kind, label: env.viewTitle(t), anchors: own });
  }
  const recent = [], seen = new Set();
  const list = env.hist?.list || [];
  for (let i = list.length - 1; i >= 0 && recent.length < 48; i--) {
    const p = list[i], k = env.histKey(p);
    if (seen.has(k)) continue;
    seen.add(k);
    if (p.kind === 'navigator' || env.histOpen(p) || !env.histReachable(p)) continue;
    recent.push({ key: 'place:' + k, index: i, kind: p.kind, label: env.histTitle(p) });
  }
  return { anchors: [...anchors.values()], views, recent };
}
function globeEnv() {
  const courses = typeof data !== 'undefined' && data?.courses ? data.courses : [];
  return {
    tabs: typeof dockTabs === 'function' ? dockTabs() : [],
    groupOf: (id) => (typeof dockGroupOf === 'function' ? dockGroupOf(id) : null),
    courseTitle: (id) => courses.find((c) => c.id === id)?.title || id,
    personTitle: (id) => (typeof peopleTitle === 'function' ? peopleTitle(id) : typeof pmFriend === 'function' ? pmFriend(id)?.name || id : id),
    toolTitle: (kind) => (typeof tr === 'function' ? tr(kind) : kind),
    viewTitle: (t) => (typeof dockTitle === 'function' ? dockTitle(t) : t.kind),
    chatPerson: () => (typeof chat === 'object' && chat?.mode === 'pm' && typeof pmState === 'object' && pmState?.current ? pmState.current : null),
    hist: typeof histState === 'object' ? histState : { list: [], at: -1 },
    histKey: (p) => (typeof histKey === 'function' ? histKey(p) : JSON.stringify([p.kind, p.ref ?? null, p.course ?? null])),
    histOpen: (p) => (typeof histView === 'function' ? !!histView(p) : false),
    histReachable: (p) => (typeof histReachable === 'function' ? histReachable(p) : false),
    histTitle: (p) => (typeof histTitle === 'function' ? histTitle(p) : p.kind),
  };
}
// what changes the globe: the open views, their windows and titles, the history's places
function globeSignature(graph) { return JSON.stringify([graph.anchors.map((a) => [a.key, a.label]), graph.views.map((v) => [v.key, v.label, v.anchors]), graph.recent.map((r) => [r.key, r.label])]); }

// ---------------------------------------------------------------- going somewhere
function globeOpen(item) {
  if (!item) return;
  if (item.view) { if (typeof dockShowView === 'function') dockShowView(item.view); return; }
  if (item.index !== undefined) { if (typeof histGo === 'function') histGo(item.index); return; }
  const o = item.open;
  if (o?.window) {
    const first = (typeof dockTabs === 'function' ? dockTabs() : []).find((t) => !t.detached && dockGroupOf(t.id)?.id === o.window);
    if (first) dockShowView(first.id);
  } else if (o?.kind && typeof workspaceOpen === 'function') workspaceOpen(o.kind, o.ref ?? null);
}

// ---------------------------------------------------------------- the engine's core: installed or not, and the press
let globeCore = null, globeCoreTimer = 0;
const globeWaiting = new Set();
async function globeCoreCheck() {
  try { globeCore = await api('/api/scene-engine'); } catch { globeCore = null; }
  clearTimeout(globeCoreTimer);
  if (globeCore?.job?.state === 'running') globeCoreTimer = setTimeout(globeCoreCheck, 600);
  for (const fn of [...globeWaiting]) fn();
  if (typeof globeSettingDraw === 'function') globeSettingDraw();
  if (typeof settingsSceneDraw === 'function') settingsSceneDraw(); // D451: what the new scene engine lacks
  return globeCore;
}
async function globeCoreInstall() {
  if (globeCore?.groups?.core?.installed) return;
  try { await api('/api/scene-engine/install', { groups: ['core'] }); } catch { /* the state says what happened */ }
  return globeCoreCheck();
}
const globeCoreReady = () => !!globeCore?.groups?.core?.installed;

// ---------------------------------------------------------------- the view
let globeWorld = null;
async function globeWorldGet() {
  if (globeWorld) return globeWorld;
  const r = await fetch('/scene-world/globe', { cache: 'no-cache', credentials: 'omit' });
  if (!r.ok) throw Error('world ' + r.status);
  globeWorld = (await r.json()).world;
  return globeWorld;
}
function globeBackground(el) {
  try { const c = getComputedStyle(el).getPropertyValue('--bg').trim() || getComputedStyle(el.ownerDocument.body).backgroundColor; const m = c.match(/^#([0-9a-f]{6})$/i); if (m) return parseInt(m[1], 16); const r = c.match(/rgba?\((\d+),\s*(\d+),\s*(\d+)/); if (r) return (+r[1] << 16) | (+r[2] << 8) | +r[3]; } catch { /* the default */ }
  return 0x0d1424;
}
// the list: anchors by kind, each with its views; then the closed and recent places. Up and down move between its buttons.
function globeListDraw(box, graph, st) {
  const doc = box.ownerDocument, el = (tag, text) => { const e = doc.createElement(tag); if (text !== undefined) e.textContent = text; return e; };
  const nav = el('nav'); nav.className = 'globe-list'; nav.setAttribute('aria-label', gw('list'));
  const item = (label, key, what, go) => {
    const b = el('button', label); b.type = 'button'; b.className = 'globe-item'; b.dataset.what = what; b.dataset.globeKey = key;
    b.onclick = () => globeOpen(go);
    b.onfocus = b.onmouseenter = () => st.mount?.select?.(key, b.matches(':focus-visible'));
    return b;
  };
  if (!graph.views.length) nav.append(el('p', gw('empty')));
  for (const kind of ['course', 'person', 'tool', 'window']) {
    const own = graph.anchors.filter((a) => a.kind === kind);
    if (!own.length) continue;
    const sec = el('section'); sec.className = 'globe-group'; sec.dataset.kind = kind;
    sec.append(el('h3', gw(kind)));
    const ul = el('ul');
    for (const a of own) {
      const li = el('li'); const ab = item(a.label, a.key, 'anchor', a.open ? a : graph.views.find((v) => v.anchors.includes(a.key))); ab.dataset.kind = kind; li.append(ab);
      const sub = el('ul');
      for (const v of graph.views.filter((x) => x.anchors[0] === a.key)) { const vi = el('li'); vi.append(item(v.label, v.key, 'view', v)); sub.append(vi); }
      if (sub.children.length) li.append(sub);
      ul.append(li);
    }
    sec.append(ul); nav.append(sec);
  }
  if (graph.recent.length) {
    const sec = el('section'); sec.className = 'globe-group'; sec.dataset.kind = 'recent';
    sec.append(el('h3', gw('recent')));
    const ul = el('ul');
    for (const r of graph.recent.slice(0, 24)) { const li = el('li'); li.append(item(r.label, r.key, 'ring', r)); ul.append(li); }
    sec.append(ul); nav.append(sec);
  }
  nav.addEventListener('keydown', (e) => {
    if (e.key !== 'ArrowDown' && e.key !== 'ArrowUp') return;
    const all = [...nav.querySelectorAll('button')], i = all.indexOf(doc.activeElement);
    if (i < 0) return;
    e.preventDefault();
    all[Math.max(0, Math.min(all.length - 1, i + (e.key === 'ArrowDown' ? 1 : -1)))].focus();
  });
  box.replaceChildren(nav);
}
// mounts the globe in `host` once the core is installed and the world is read; st holds the mount and what it drew
async function globeStart(host, st) {
  if (st.mount || st.starting || st.stopped) return;
  if (!globeCoreReady()) return;
  st.starting = true;
  st.note.textContent = gw('drawing');
  try {
    const world = await globeWorldGet();
    const { globeMount } = await import('/scene/globe.js');
    if (st.stopped) return;
    const m = await globeMount(host, { graph: st.graph, world, background: globeBackground(host), ringShown: st.ring,
      canvasLabel: gw('canvas'), onOpen: globeOpen, onFail: (reason) => { st.failed = reason; } });
    if (st.stopped) { m.stop(); return; }
    if (m.failed) { st.failed = m.failed; st.note.textContent = gw(m.failed === 'not-installed' ? 'build' : m.failed); return; }
    st.mount = m;
    st.note.textContent = gw('help');
    host.dataset.globe = 'ready';
    host.dataset.globeBuildMs = String(m.info.buildMs);
  } catch (e) {
    st.failed = 'build';
    st.note.textContent = gw('build');
  } finally { st.starting = false; }
}
// the globe in the Navigator's view; returns the element where the conversation is drawn, or null when only the globe shows
function globePanel(panel, t, mode) {
  const doc = panel.ownerDocument, el = (tag, cls) => { const e = doc.createElement(tag); if (cls) e.className = cls; return e; };
  const st = t.globe || (t.globe = { chat: false, ring: true });
  Object.assign(st, { mount: null, starting: false, stopped: false, failed: null, graph: globeGraph(globeEnv()) });
  st.sig = globeSignature(st.graph);
  const root = el('div', 'globe-view'); root.dataset.mode = mode;
  const head = el('div', 'planner-head globe-head');
  const h = el('h2'); h.textContent = gw('title'); head.append(h);
  if (mode === 'instead') {
    const sw = el('button', 'globe-switch'); sw.type = 'button'; sw.dataset.globeSwitch = '1';
    sw.textContent = st.chat ? '◍ ' + gw('globe') : '💬 ' + gw('chat');
    sw.onclick = () => { st.chat = !st.chat; panel.cleanup?.(); panel.cleanup = null; panel.replaceChildren(); navigatorPanel(panel, t); };
    head.append(sw);
  }
  const ringBox = el('label', 'globe-ring-choice'), ring = el('input'); ring.type = 'checkbox'; ring.checked = st.ring !== false; ring.dataset.globeRing = '1';
  ringBox.append(ring, doc.createTextNode(' ' + gw('ring')));
  ring.onchange = () => { st.ring = ring.checked; st.mount?.setGraph(st.graph, { ringShown: st.ring }); };
  head.append(ringBox);
  const body = el('div', 'globe-body'), stage = el('div', 'globe-host'), side = el('div', 'globe-side'), list = el('div', 'globe-list-box');
  const note = el('p', 'globe-note'); note.setAttribute('role', 'status'); st.note = note;
  const press = el('button', 'globe-install'); press.type = 'button'; press.hidden = true; press.dataset.globeInstall = '1';
  press.onclick = () => { press.disabled = true; globeCoreInstall(); };
  side.append(note, press, list);
  body.append(stage, side);
  root.append(head, body);
  let chatHost = null;
  if (mode === 'instead' && st.chat) {
    // the conversation alone, with the way back to the globe above it
    const bar = el('div', 'globe-bar'); bar.append(head.querySelector('.globe-switch'));
    chatHost = el('div', 'globe-chat'); panel.append(bar, chatHost); panel.dataset.globeMode = 'chat';
    return chatHost;
  }
  if (mode === 'beside') { const both = el('div', 'globe-both'); chatHost = el('div', 'globe-chat'); both.append(root, chatHost); panel.append(both); }
  else panel.append(root);
  panel.dataset.globeMode = mode;
  globeListDraw(list, st.graph, st);
  const drawCore = () => {
    const ready = globeCoreReady(), job = globeCore?.job, core = globeCore?.groups?.core;
    press.hidden = ready || !core;
    if (!ready && core) {
      press.disabled = job?.state === 'running';
      press.textContent = gw('install', gmb(core.download));
      note.textContent = job?.state === 'running' ? gw('installing', job.total, job.done) : (job?.state === 'failed' ? gw('failedInstall') + ' ' : '') + gw('core', gmb(core.download));
    }
    if (ready && !st.mount && !st.failed) globeStart(stage, st);
  };
  globeWaiting.add(drawCore);
  if (globeCore) drawCore();
  globeCoreCheck();
  // the open views change without telling anyone: look once a second while the view is on screen (a cheap comparison)
  const timer = setInterval(() => {
    if (!panel.isConnected || doc.visibilityState === 'hidden') return;
    const g = globeGraph(globeEnv()), sig = globeSignature(g);
    if (sig === st.sig) return;
    st.graph = g; st.sig = sig;
    globeListDraw(list, g, st);
    st.mount?.setGraph(g, { ringShown: st.ring });
  }, 1000);
  const prev = panel.cleanup;
  panel.cleanup = () => { if (prev) prev(); clearInterval(timer); globeWaiting.delete(drawCore); st.stopped = true; if (st.mount) st.mount.stop(); st.mount = null; };
  return chatHost;
}

// ---------------------------------------------------------------- Settings ▸ Navigator ▸ «Σφαίρα»
function globeSetting() {
  const box = document.createElement('div'); box.id = 'settings-globe-box';
  const label = document.createElement('label'), s = document.createElement('select'); s.id = 'settings-globe'; label.htmlFor = 'settings-globe'; label.id = 'settings-globe-label';
  const hint = document.createElement('p'); hint.id = 'settings-globe-hint'; hint.className = 'settings-hint';
  const state = document.createElement('p'); state.id = 'settings-globe-state'; state.className = 'settings-hint'; state.setAttribute('role', 'status');
  box.append(label, s, hint, state);
  return box;
}
function globeSettingDraw(value) {
  const s = document.getElementById('settings-globe');
  if (!s) return;
  const current = value || s.value || globeMode();
  document.getElementById('settings-globe-label').textContent = gw('setting');
  s.replaceChildren(...GLOBE_MODES.map((m) => { const o = document.createElement('option'); o.value = m; o.textContent = gw('s_' + m); return o; }));
  s.value = GLOBE_MODES.includes(current) ? current : 'off';
  const core = globeCore?.groups?.core;
  document.getElementById('settings-globe-hint').textContent = gw('hint', core ? gmb(core.download) : '…');
  const job = globeCore?.job;
  document.getElementById('settings-globe-state').textContent = !globeCore ? '' : core?.installed ? gw('coreOn')
    : job?.state === 'running' ? gw('installing', job.total, job.done) : (job?.state === 'failed' ? gw('failedInstall') + ' ' : '') + gw('coreOff');
}
// after a save: the first choice of the globe installs the core; every Navigator view is drawn again in its new mode
function globeApplied(previous) {
  const was = previous?.workspace?.globe || 'off', now = globeMode();
  if (was === now) return;
  if (now !== 'off' && !globeCoreReady()) globeCoreInstall();
  if (typeof dockTabs === 'function' && typeof dockUnmount === 'function') {
    for (const t of dockTabs()) if (t.kind === 'navigator') dockUnmount(t.id);
    if (typeof render === 'function') render();
  }
}

// ---------------------------------------------------------------- P0.6: the measurement of this computer's graphics card (web/scene/harness.js)
// Settings ▸ Ανοιχτές προβολές ▸ «Μέτρηση της κάρτας γραφικών» (D443: the owner's choice, «Μέσα στο DesMou»): the scene engine's test scene of the
// target's complexity per tier and the globe, built and drawn here; the table is shown, and copied only on a press. Nothing is sent.
Object.assign(globeWords.en, { harness: 'Measure the graphics card', harnessHint: 'Measures on this computer how long the scene engine takes to its first picture and how many ms each picture takes, at Low, Medium, High and Ultra, and for the globe. It needs the engine\'s core. About a minute; nothing is sent: the result is shown here, and copied if you press «Copy».',
  harnessRun: 'Measure', harnessStep: 'Measuring: {n}…', harnessDone: 'Done. High: first picture in {n} ms.', harnessFailed: 'The measurement stopped: {n}', copy: 'Copy', copied: 'Copied', close: 'Close',
  needCore: 'First the engine\'s core is installed ({mb} MB from registry.npmjs.org), then the measurement starts.',
  h_tier: 'Tier', h_ready: 'First picture (ms)', h_build: 'Build (ms)', h_p50: 'Frame p50 (ms)', h_p95: 'Frame p95 (ms)', h_budget: 'Budget (ms)', h_draws: 'Draws', h_tris: 'Triangles', globe_row: 'Globe' });
Object.assign(globeWords.el, { harness: 'Μέτρηση της κάρτας γραφικών', harnessHint: 'Μετρά σε αυτόν τον υπολογιστή σε πόσο χρόνο η μηχανή της σκηνής βγάζει την πρώτη εικόνα και πόσα ms θέλει κάθε εικόνα, σε Low, Medium, High και Ultra, και για τη σφαίρα. Χρειάζεται τον πυρήνα της μηχανής. Περίπου ένα λεπτό· τίποτα δεν στέλνεται: το αποτέλεσμα φαίνεται εδώ και αντιγράφεται μόνο αν πατήσεις «Αντιγραφή».',
  harnessRun: 'Μέτρηση', harnessStep: 'Μέτρηση: {n}…', harnessDone: 'Έγινε. High: πρώτη εικόνα σε {n} ms.', harnessFailed: 'Η μέτρηση σταμάτησε: {n}', copy: 'Αντιγραφή', copied: 'Αντιγράφηκε', close: 'Κλείσιμο',
  needCore: 'Πρώτα εγκαθίσταται ο πυρήνας της μηχανής ({mb} MB από το registry.npmjs.org) και μετά ξεκινά η μέτρηση.',
  h_tier: 'Βαθμίδα', h_ready: 'Πρώτη εικόνα (ms)', h_build: 'Κατασκευή (ms)', h_p50: 'Εικόνα p50 (ms)', h_p95: 'Εικόνα p95 (ms)', h_budget: 'Όριο (ms)', h_draws: 'Draw calls', h_tris: 'Τρίγωνα', globe_row: 'Σφαίρα' });
let globeHarnessResult = null, globeHarnessBusy = false, globeHarnessFrames = 120; // frames per tier; the CI's check on a software renderer asks fewer
function globeHarnessRow() {
  const row = document.createElement('div'); row.className = 'settings-infra-row'; row.id = 'settings-harness';
  const run = document.createElement('button'); run.type = 'button'; run.id = 'settings-harness-run';
  run.onclick = (e) => { e.preventDefault(); globeHarnessOpen(); };
  const hint = document.createElement('p'); hint.id = 'settings-harness-hint'; hint.className = 'settings-hint';
  row.append(run, hint);
  return row;
}
function globeHarnessDraw() {
  const b = document.getElementById('settings-harness-run'), h = document.getElementById('settings-harness-hint');
  if (b) b.textContent = '⏱ ' + gw('harness');
  if (h) h.textContent = gw('harnessHint');
}
function globeHarnessTable(r) {
  const t = document.createElement('table'); t.className = 'harness-table';
  const head = document.createElement('tr');
  for (const k of ['h_tier', 'h_ready', 'h_build', 'h_p50', 'h_p95', 'h_budget', 'h_draws', 'h_tris']) { const th = document.createElement('th'); th.textContent = gw(k); head.append(th); }
  t.append(head);
  const row = (name, x, budget) => {
    const tr = document.createElement('tr');
    for (const v of [name, x.readyMs, x.buildMs, x.frame?.p50, x.frame?.p95, budget ?? '—', x.draws, x.triangles]) { const td = document.createElement('td'); td.textContent = v === undefined ? '—' : String(v); tr.append(td); }
    if (budget && x.frame && x.frame.p95 > budget) tr.dataset.over = '1';
    t.append(tr);
  };
  for (const tier of ['low', 'medium', 'high', 'ultra']) if (r.tiers[tier]) row(tier[0].toUpperCase() + tier.slice(1), r.tiers[tier], r.tiers[tier].budgetMs);
  if (r.globe && !r.globe.failed) row(gw('globe_row'), r.globe);
  return t;
}
async function globeHarnessOpen() {
  let d = document.getElementById('harness-dialog');
  if (!d) {
    d = document.createElement('dialog'); d.id = 'harness-dialog'; d.setAttribute('aria-labelledby', 'harness-title');
    const h = document.createElement('h2'); h.id = 'harness-title';
    const stage = document.createElement('div'); stage.id = 'harness-stage';
    const status = document.createElement('p'); status.id = 'harness-status'; status.setAttribute('role', 'status');
    const table = document.createElement('div'); table.id = 'harness-result';
    const pre = document.createElement('pre'); pre.id = 'harness-json'; pre.hidden = true;
    const actions = document.createElement('div'); actions.className = 'settings-actions';
    const install = document.createElement('button'); install.type = 'button'; install.id = 'harness-install'; install.hidden = true;
    const copy = document.createElement('button'); copy.type = 'button'; copy.id = 'harness-copy'; copy.disabled = true;
    const close = document.createElement('button'); close.type = 'button'; close.id = 'harness-close';
    copy.onclick = async () => { if (!globeHarnessResult) return; pre.hidden = false; try { await navigator.clipboard.writeText(pre.textContent); copy.textContent = gw('copied'); } catch { const s = getSelection(); s.selectAllChildren(pre); } };
    close.onclick = () => { if (!globeHarnessBusy) d.close(); };
    install.onclick = async () => { install.disabled = true; await globeCoreInstall(); const wait = () => (globeCore?.job?.state === 'running' ? setTimeout(async () => { await globeCoreCheck(); wait(); }, 600) : globeHarnessStart()); wait(); };
    d.addEventListener('cancel', (e) => { if (globeHarnessBusy) e.preventDefault(); });
    actions.append(install, copy, close);
    d.append(h, status, stage, table, pre, actions);
    document.body.append(d);
  }
  document.getElementById('harness-title').textContent = gw('harness');
  document.getElementById('harness-copy').textContent = gw('copy');
  document.getElementById('harness-close').textContent = gw('close');
  if (!d.open) d.showModal();
  await globeCoreCheck();
  const install = document.getElementById('harness-install');
  if (!globeCoreReady()) {
    install.hidden = false; install.disabled = globeCore?.job?.state === 'running';
    install.textContent = gw('install', gmb(globeCore?.groups?.core?.download || 0));
    document.getElementById('harness-status').textContent = gw('needCore', gmb(globeCore?.groups?.core?.download || 0));
    return;
  }
  install.hidden = true;
  globeHarnessStart();
}
async function globeHarnessStart() {
  if (globeHarnessBusy) return;
  const status = document.getElementById('harness-status'), stage = document.getElementById('harness-stage'), table = document.getElementById('harness-result');
  const pre = document.getElementById('harness-json'), copy = document.getElementById('harness-copy'), close = document.getElementById('harness-close');
  if (!globeCoreReady()) { status.textContent = gw('failedInstall'); return; }
  globeHarnessBusy = true; close.disabled = true; copy.disabled = true; copy.textContent = gw('copy'); table.replaceChildren(); pre.hidden = true;
  try {
    const { harnessRun } = await import('/scene/harness.js');
    const world = await globeWorldGet();
    globeHarnessResult = await harnessRun(stage, { world, frames: globeHarnessFrames, progress: (n) => { status.textContent = gw('harnessStep', n); } });
    pre.textContent = JSON.stringify(globeHarnessResult, null, 1);
    table.replaceChildren(globeHarnessTable(globeHarnessResult));
    status.textContent = gw('harnessDone', globeHarnessResult.tiers.high?.readyMs ?? '—');
    copy.disabled = false;
    document.getElementById('harness-dialog').dataset.done = '1';
  } catch (e) {
    status.textContent = gw('harnessFailed', String(e && e.message || e).slice(0, 200));
  } finally { globeHarnessBusy = false; close.disabled = false; stage.replaceChildren(); }
}
