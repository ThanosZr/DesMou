'use strict';
// S2a of docs/DESMOU_NAVIGATION_SPACES_DESIGN.md (D412 (3)–(4), D419, D420): back and forward through the places the person went, and the
// left menu dragged to a bar at the top.
//
// Back and forward (§4). A place is a view of a kind with its reference (a course, a document, a profile), the tab inside a course, the
// chat's channel or private conversation, and the window it is in. It is recorded when the person goes somewhere (docking.js calls
// histNote from dockOpen, dockActivate, dockMove, dockClose and dockShowView; shell.js from a course's tab; chat.js and pm.js from a
// channel, a conversation or a group): never when a view only refreshes or opens itself at the start. The same place twice is one entry;
// a change inside a view right after it opened is the same step; at most HIST_MAX. Going back to a place shows its view; a closed one is
// opened again when it can be (a course, a profile, the chat, a conversation, a writing, a file that is still there), otherwise it is
// skipped; a place in a separate window brings that window forward. The buttons ◀ ▶ in the header, Alt+← / Alt+→ (⌘[ / ⌘] on macOS,
// where ⌥← moves by a word), and the mouse's back and forward buttons; never while a field has a selection. A long press or a right click on ◀
// or ▶ lists the last HIST_LIST places. The list lives in memory and in the page's session storage (a reload keeps it, a new start begins
// empty); nothing of it is written to disk or sent anywhere.
//
// The rail at the top (§5). A grip ⠿ at the rail's start: dragged toward the top edge it shows where the menu lands, let go there and the
// rail becomes a bar under the header that stays while a view scrolls; dragged back toward the left edge it is the column again; Escape
// cancels. Enter or Space on the grip, the rail's ▾ menu and Settings do the same by keyboard. The place is the setting workspace.rail_place.
const HIST_MAX = 100, HIST_LIST = 12, HIST_SAME_STEP_MS = 150, HIST_SETTLE_MS = 80, HIST_HOLD_MS = 450, HIST_STORE = 'desmou.nav.v1';
const histState = { list: [], at: -1, moving: false, ready: false };
const histWords = {
  en: { back: 'Back', forward: 'Forward', backKey: 'Back (Alt+←)', forwardKey: 'Forward (Alt+→)', backMac: 'Back (⌘[)', forwardMac: 'Forward (⌘])',
    hold: 'Hold or right-click for the last places', recent: 'Last places', now: 'now', min: '{n} min', hour: '{n} h', gone: 'cannot be opened',
    grip: 'Move the menu: drag it to the top or to the left (Enter: switch)', toTop: 'Menu at the top', toLeft: 'Menu at the left',
    dropTop: 'Let go: the menu goes to the top', dropLeft: 'Let go: the menu goes to the left', conversation: 'Conversation', group: 'Group', privateArea: 'Private messages' },
  el: { back: 'Πίσω', forward: 'Μπροστά', backKey: 'Πίσω (Alt+←)', forwardKey: 'Μπροστά (Alt+→)', backMac: 'Πίσω (⌘[)', forwardMac: 'Μπροστά (⌘])',
    hold: 'Κράτα πατημένο ή δεξί κλικ για τα τελευταία μέρη', recent: 'Τελευταία μέρη', now: 'τώρα', min: '{n} λεπ.', hour: '{n} ώρ.', gone: 'δεν ανοίγει πια',
    grip: 'Μετακίνηση του μενού: σύρε το επάνω ή αριστερά (Enter: αλλαγή)', toTop: 'Μενού επάνω', toLeft: 'Μενού αριστερά',
    dropTop: 'Άφησέ το: το μενού πηγαίνει επάνω', dropLeft: 'Άφησέ το: το μενού πηγαίνει αριστερά', conversation: 'Συνομιλία', group: 'Ομάδα', privateArea: 'Προσωπικά μηνύματα' },
};
const hvw = (k, n) => { const s = histWords[typeof lang === 'string' && lang === 'el' ? 'el' : 'en'][k] || k; return n === undefined ? s : s.replace('{n}', String(n)); };
const HIST_KIND_ICONS = { home: 'home', course: 'hash', document: 'doc', docs: 'doc', editor: 'pencil', chat: 'chat', profile: 'user', feed: 'heart', planner: 'calendar',
  navigator: 'compass', forum: 'forum', inbox: 'inbox', organize: 'grid', github: 'branch', features: 'sparkles', help: 'bulb', coursemap: 'network', connections: 'network', imgtex: 'image' };
const HIST_SINGLE = ['home', 'planner', 'help', 'navigator', 'forum', 'inbox', 'coursemap', 'organize', 'github', 'chat', 'features', 'connections', 'feed'];
if (typeof SHELL_ICONS === 'object') Object.assign(SHELL_ICONS, { back: ['M15 5l-7 7 7 7'], forward: ['M9 5l7 7-7 7'], grip: [['d', 8, 7, 1.5], ['d', 16, 7, 1.5], ['d', 8, 12, 1.5], ['d', 16, 12, 1.5], ['d', 8, 17, 1.5], ['d', 16, 17, 1.5]] });

// ---------------------------------------------------------------- the list (pure)
// What makes two places the same: not the view's id or the window, which change when a view is opened again.
function histKey(p) { return JSON.stringify([p.kind, p.ref ?? null, p.course ?? null, p.tab ?? null, p.channel ?? null, p.conv ?? null, p.group ?? null, !!p.pm]); }
// Records `place` as where the person is now. Returns true when the list changed.
function histPush(s, place, now) {
  const top = s.list[s.at];
  if (top && histKey(top) === histKey(place)) { top.view = place.view; top.win = place.win; return false; }
  const p = { ...place, at: now };
  // A change inside the same view right after it was reached, sooner than a person clicks twice (the chat opened by a course's
  // «# κανάλι», then that channel), is the same step; so is the chat's first channel, known only once the chat has read its state.
  const completes = top && top.kind === 'chat' && place.kind === 'chat' && top.view === place.view && !top.pm && !place.pm && top.channel == null;
  if (top && top.view === place.view && top.kind === place.kind && (now - top.at < HIST_SAME_STEP_MS || completes)) { s.list[s.at] = completes ? { ...p, at: top.at } : p; return true; }
  s.list = s.list.slice(0, s.at + 1);
  s.list.push(p);
  if (s.list.length > HIST_MAX) s.list = s.list.slice(s.list.length - HIST_MAX);
  s.at = s.list.length - 1;
  return true;
}
// The index of the next place in direction dir (-1 back, +1 forward) that `ok` accepts, or -1.
function histStep(s, dir, ok) {
  for (let i = s.at + dir; i >= 0 && i < s.list.length; i += dir) if (!ok || ok(s.list[i])) return i;
  return -1;
}
// The places a long press lists: the nearest first, at most n.
function histRecent(s, dir, n = HIST_LIST) {
  const out = [];
  for (let i = s.at + dir; i >= 0 && i < s.list.length && out.length < n; i += dir) out.push(i);
  return out;
}
function histAgo(ms) { const m = Math.floor(Math.max(0, ms) / 60000); return m < 1 ? hvw('now') : m < 60 ? hvw('min', m) : hvw('hour', Math.floor(m / 60)); }
// Session storage: a bounded copy of the list; anything malformed is dropped.
function histRestore(text) {
  try {
    const v = JSON.parse(text);
    if (!v || !Array.isArray(v.list) || !Number.isInteger(v.at)) return null;
    const list = v.list.filter((p) => p && typeof p.kind === 'string' && /^[a-z]{2,20}$/.test(p.kind) && Number.isFinite(p.at)).slice(-HIST_MAX);
    return { list, at: Math.min(Math.max(v.at, -1), list.length - 1) };
  } catch { return null; }
}

// ---------------------------------------------------------------- where the person is
function histCurrent() {
  if (typeof dockTabs !== 'function' || typeof dockFocus === 'undefined' || !dockFocus) return null;
  const t = dockTabs().find((v) => v.id === dockFocus);
  if (!t || t.detached) return null;
  const g = dockGroupOf(t.id);
  const p = { kind: t.kind, ref: t.ref ?? null, course: t.course ?? null, view: t.id, win: g?.place === 'window' ? g.id : null };
  if (t.kind === 'course' && t.course && typeof shellCourseTab !== 'undefined') p.tab = shellCourseTab.get(t.course) || 'exams';
  if (t.kind === 'chat' && typeof chat === 'object' && chat) {
    if (chat.mode === 'pm' && typeof pmState === 'object' && pmState) {
      p.pm = true;
      if (pmState.current) p.conv = pmState.current;
      else if (pmState.group) p.group = pmState.group;
    } else if (chat.current) p.channel = chat.current;
  }
  return p;
}
let histQueued = false;
// Called where the person goes somewhere; the place is read once the change has settled (a microtask later).
function histNote() {
  if (histQueued || !histState.ready) return;
  histQueued = true;
  queueMicrotask(() => { histQueued = false; histObserve(); });
}
function histObserve() {
  if (!histState.ready || histState.moving) return;
  const p = histCurrent();
  if (p && histPush(histState, p, Date.now())) histSave();
  histDraw();
}
function histSave() { try { sessionStorage.setItem(HIST_STORE, JSON.stringify({ list: histState.list, at: histState.at })); } catch {} }
// After the start (app.js, once the layout and the catalogue are in): the list of this session, if a reload kept one, and the place now.
function histBoot() {
  if (histState.ready) return;
  let kept = null;
  try { kept = histRestore(sessionStorage.getItem(HIST_STORE)); } catch {}
  if (kept) { histState.list = kept.list; histState.at = kept.at; }
  histState.ready = true;
  histInstall();
  histObserve();
}

// ---------------------------------------------------------------- going to a place
function histCourseKnown(id) { return typeof data !== 'undefined' && !!(data?.courses || []).some((c) => c.id === id); }
function histInboxHas(sha) {
  for (const src of [typeof inboxState !== 'undefined' ? inboxState : null, typeof inboxFiles !== 'undefined' ? inboxFiles : null])
    for (const v of Object.values(src || {})) if (Array.isArray(v) && v.some((x) => x && x.sha256 === sha)) return true;
  return false;
}
// Whether a place whose view was closed can be opened again.
function histReopenable(p) {
  if (HIST_SINGLE.includes(p.kind)) return true;
  if (p.kind === 'course') return histCourseKnown(p.course);
  if (p.kind === 'docs') return !p.course || histCourseKnown(p.course);
  if (p.kind === 'profile') return p.ref == null || (typeof pmFriend === 'function' && !!pmFriend(p.ref));
  if (p.kind === 'editor') return typeof docsList !== 'undefined' && !!(docsList?.documents || []).some((d) => d.id === p.ref);
  if (p.kind === 'document') {
    const r = p.ref || {};
    if (r.file) return histInboxHas(r.file);
    return typeof data !== 'undefined' && !!r.path && !!(data?.artifacts || []).some((a) => a.path === r.path);
  }
  return false;
}
function histView(p) {
  const tabs = typeof dockTabs === 'function' ? dockTabs().filter((v) => !v.detached) : [];
  return tabs.find((v) => v.id === p.view && v.kind === p.kind)
    || tabs.find((v) => v.kind === p.kind && JSON.stringify(v.ref ?? null) === JSON.stringify(p.ref ?? null) && (v.course ?? null) === (p.course ?? null)) || null;
}
function histReachable(p) { return !!histView(p) || histReopenable(p); }
function histCourseTab(course, tab) {
  if (typeof SHELL_TABS === 'undefined' || !SHELL_TABS.includes(tab) || typeof shellCourseTab === 'undefined') return;
  shellCourseTab.set(course, tab);
  setTimeout(() => {
    for (const doc of (typeof windowsDocs === 'function' ? windowsDocs() : [document]))
      for (const b of doc.querySelectorAll(`.k-course[data-course="${CSS.escape(course)}"] [role=tab][data-tab="${tab}"]`))
        if (b.getAttribute('aria-selected') !== 'true') b.click();
  }, 0);
}
function histChat(p) {
  if (typeof chat !== 'object' || !chat) return;
  if (p.pm) {
    if (chat.mode !== 'pm' && typeof pmEnter === 'function') pmEnter();
    if (p.conv && pmState.current !== p.conv && typeof pmOpen === 'function' && (typeof pmFriend !== 'function' || pmFriend(p.conv))) pmOpen(p.conv);
    else if (p.group && pmState.group !== p.group && typeof pmgOpen === 'function') pmgOpen(p.group);
  } else {
    if (chat.mode === 'pm' && typeof pmLeave === 'function') pmLeave();
    if (p.channel && chat.current !== p.channel && typeof chatSelect === 'function') chatSelect(p.channel);
  }
}
function histApply(p) {
  const t = histView(p);
  if (t) dockShowView(t.id);
  else if (histReopenable(p)) workspaceOpen(p.kind, p.kind === 'course' || p.kind === 'docs' ? p.course : p.ref);
  else return false;
  if (p.kind === 'course' && p.course && p.tab) histCourseTab(p.course, p.tab);
  if (p.kind === 'chat') histChat(p);
  return true;
}
function histGo(i) {
  const s = histState;
  if (!s.ready || i < 0 || i >= s.list.length || i === s.at) return false;
  s.moving = true;
  let ok = false;
  try { ok = histApply(s.list[i]); } catch { ok = false; }
  if (ok) { s.at = i; histSave(); }
  setTimeout(() => {
    s.moving = false;
    const now = histCurrent(), top = s.list[s.at];
    if (now && top && histKey(now) === histKey(top)) { top.view = now.view; top.win = now.win; histSave(); } // a view opened again has a new id
    histDraw();
  }, HIST_SETTLE_MS);
  histDraw();
  return ok;
}
function histBack() { return histGo(histStep(histState, -1, histReachable)); }
function histForward() { return histGo(histStep(histState, 1, histReachable)); }

// ---------------------------------------------------------------- the header's ◀ ▶, the keys, the mouse
function histMac() { try { return /Mac|iPhone|iPad/.test(navigator.platform || navigator.userAgent || ''); } catch { return false; } }
// §4: never while a text field has a selection (the keys then belong to it); in a field with only a caret, Alt+← / Alt+→ (and ⌘[ / ⌘])
// edit nothing, so they go back and forward there too (the chat's composer takes the focus whenever a channel opens).
function histTyping(el) {
  if (!el || el.nodeType !== 1) return false;
  if (el.isContentEditable) { const sel = (el.ownerDocument || document).getSelection?.(); return !!sel && !sel.isCollapsed; }
  const tag = el.localName, text = tag === 'textarea' || (tag === 'input' && !['button', 'checkbox', 'radio', 'range', 'color', 'file', 'submit', 'reset', 'image'].includes((el.type || '').toLowerCase()));
  if (!text) return false;
  try { return el.selectionStart !== el.selectionEnd; } catch { return false; } // a field without a selection API (email, number) holds no selection we can see
}
// -1, +1 or 0 for a key event: Alt+← / Alt+→, or ⌘[ / ⌘] on macOS; nothing else held.
function histKeyDir(e, mac) {
  if (e.shiftKey || e.ctrlKey) return 0;
  if (mac) return e.metaKey && !e.altKey ? (e.key === '[' ? -1 : e.key === ']' ? 1 : 0) : 0;
  return e.altKey && !e.metaKey ? (e.key === 'ArrowLeft' ? -1 : e.key === 'ArrowRight' ? 1 : 0) : 0;
}
function histKeydown(e) {
  if (e.defaultPrevented || e.isComposing) return;
  const dir = histKeyDir(e, histMac());
  if (!dir || histTyping(e.target)) return;
  e.preventDefault(); // also keeps the browser's own history out of it
  if (e.repeat) return;
  if (dir < 0) histBack(); else histForward();
}
// The mouse's back (3) and forward (4) buttons; the browser's own navigation for them is stopped on the same event.
function histMouse(e) {
  if (e.button !== 3 && e.button !== 4) return;
  e.preventDefault();
  if (e.type === 'mouseup') { if (e.button === 3) histBack(); else histForward(); }
}
let histInstalled = new WeakSet(), histHold = 0, histHeld = false;
function histInstallDoc(doc) {
  if (!doc || histInstalled.has(doc)) return;
  histInstalled.add(doc);
  doc.addEventListener('keydown', histKeydown);
  doc.addEventListener('mousedown', histMouse);
  doc.addEventListener('mouseup', histMouse);
}
function histButton(dir) {
  const b = typeof button === 'function' ? button('', () => { if (histHeld) { histHeld = false; return; } if (dir < 0) histBack(); else histForward(); }) : document.createElement('button');
  b.type = 'button';
  b.id = dir < 0 ? 'k-back' : 'k-forward';
  b.className = 'k-icon k-nav-step';
  b.setAttribute('aria-haspopup', 'menu');
  if (typeof shellIcon === 'function') b.append(shellIcon(dir < 0 ? 'back' : 'forward'));
  b.addEventListener('contextmenu', (e) => { e.preventDefault(); histListOpen(dir, b); });
  b.addEventListener('pointerdown', (e) => {
    if (e.button !== 0) return;
    clearTimeout(histHold);
    histHold = setTimeout(() => { histHeld = true; histListOpen(dir, b); }, HIST_HOLD_MS);
  });
  for (const t of ['pointerup', 'pointerleave', 'pointercancel']) b.addEventListener(t, () => clearTimeout(histHold));
  b.addEventListener('keydown', (e) => { if (e.key === 'ArrowDown' || (e.key === 'F10' && e.shiftKey)) { e.preventDefault(); histListOpen(dir, b); } });
  return b;
}
function histInstall() {
  const head = typeof document !== 'undefined' && document.querySelector('body>header');
  if (head && !document.getElementById('k-back')) {
    const box = document.createElement('div');
    box.id = 'k-steps';
    box.className = 'k-steps';
    box.setAttribute('role', 'group');
    box.append(histButton(-1), histButton(1));
    const strip = document.getElementById('strip');
    head.insertBefore(box, strip || head.firstChild);
  }
  for (const doc of (typeof windowsDocs === 'function' ? windowsDocs() : [document])) histInstallDoc(doc);
  railInstall();
  histLabels();
}
function histLabels() {
  if (typeof document === 'undefined') return;
  const mac = histMac();
  for (const [id, words] of [['k-back', mac ? 'backMac' : 'backKey'], ['k-forward', mac ? 'forwardMac' : 'forwardKey']]) {
    const b = document.getElementById(id);
    if (!b) continue;
    b.setAttribute('aria-label', hvw(words));
    b.title = hvw(words) + ' · ' + hvw('hold');
  }
  const grip = document.getElementById('rail-grip');
  if (grip) { grip.setAttribute('aria-label', hvw('grip')); grip.title = hvw('grip'); }
}
function histDraw() {
  if (typeof document === 'undefined') return;
  const back = document.getElementById('k-back'), fwd = document.getElementById('k-forward');
  if (back) back.disabled = histStep(histState, -1, histReachable) < 0;
  if (fwd) fwd.disabled = histStep(histState, 1, histReachable) < 0;
}
function histTitle(p) {
  if (p.kind === 'chat') {
    if (p.conv) return (typeof pmFriend === 'function' && pmFriend(p.conv)?.name) || hvw('conversation');
    if (p.group) return (typeof pmgGroup === 'function' && pmgGroup(p.group)?.name) || hvw('group');
    if (p.pm) return hvw('privateArea');
    const ch = p.channel && typeof chatChannel === 'function' ? chatChannel(p.channel) : null;
    return ch?.name ? '#' + ch.name : (typeof tr === 'function' ? tr('chat') : 'Chat');
  }
  let title = typeof dockTitle === 'function' ? dockTitle({ kind: p.kind, ref: p.ref, course: p.course }) : p.kind;
  if (p.kind === 'course' && p.tab && p.tab !== 'exams' && typeof shw === 'function') {
    const tab = { solutions: 'tabSolutions', files: 'tabFiles', forum: 'tabForum', stats: 'tabStats' }[p.tab];
    title += ' · ' + (tab ? shw(tab) : '#');
  }
  return title;
}
function histListClose(refocus) {
  const pop = document.getElementById('k-steps-pop');
  if (!pop) return;
  const owner = document.getElementById(pop.dataset.owner);
  pop.remove();
  owner?.setAttribute('aria-expanded', 'false');
  if (refocus) owner?.focus();
}
function histListOpen(dir, owner) {
  histListClose(false);
  const items = histRecent(histState, dir);
  if (!items.length) return;
  const pop = document.createElement('div');
  pop.id = 'k-steps-pop';
  pop.className = 'k-steps-pop';
  pop.setAttribute('role', 'menu');
  pop.setAttribute('aria-label', hvw('recent'));
  pop.dataset.owner = owner.id;
  const head = document.createElement('div');
  head.className = 'k-steps-title';
  head.textContent = hvw('recent');
  pop.append(head);
  const now = Date.now();
  for (const i of items) {
    const p = histState.list[i], ok = histReachable(p);
    const b = document.createElement('button');
    b.type = 'button';
    b.setAttribute('role', 'menuitem');
    b.tabIndex = -1;
    b.dataset.histIndex = String(i);
    if (typeof shellIcon === 'function') b.append(shellIcon(HIST_KIND_ICONS[p.kind] || 'doc'));
    const name = document.createElement('span'), when = document.createElement('span');
    name.className = 'k-steps-name';
    name.textContent = histTitle(p);
    when.className = 'k-steps-when';
    when.textContent = ok ? histAgo(now - p.at) : hvw('gone');
    b.append(name, when);
    if (!ok) { b.disabled = true; b.setAttribute('aria-disabled', 'true'); }
    b.addEventListener('click', () => { histListClose(false); histGo(i); });
    pop.append(b);
  }
  pop.addEventListener('keydown', (e) => {
    const list = [...pop.querySelectorAll('button:not(:disabled)')], k = list.indexOf(document.activeElement);
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); list[(k + (e.key === 'ArrowDown' ? 1 : list.length - 1)) % list.length]?.focus(); }
    else if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); histListClose(true); }
    else if (e.key === 'Tab') histListClose(false);
  });
  const r = owner.getBoundingClientRect();
  pop.style.left = Math.round(Math.max(8, r.left)) + 'px';
  pop.style.top = Math.round(r.bottom + 6) + 'px';
  document.body.append(pop);
  owner.setAttribute('aria-expanded', 'true');
  pop.querySelector('button:not(:disabled)')?.focus();
  const outside = (e) => { if (!pop.contains(e.target) && e.target !== owner) { histListClose(false); removeEventListener('pointerdown', outside, true); } };
  addEventListener('pointerdown', outside, true);
}

// ---------------------------------------------------------------- the rail at the top (§5)
const railDrag = { on: false, x: 0, y: 0, target: null };
function railPlace() { return typeof settingsValue === 'object' && settingsValue?.workspace?.rail_place === 'top' ? 'top' : 'left'; }
// Where a drag let go at (x, y) puts the rail, or null: near the top edge (under the header) → top; near the left edge → left.
function railZone(x, y, place, header = 60, width = 1440) {
  if (place === 'left' && y <= header + 90 && x > 90 && x < width - 20) return 'top';
  if (place === 'top' && x <= 90 && y > header + 70) return 'left';
  return null;
}
async function railSet(place) {
  if (place !== 'top' && place !== 'left') return false;
  if (typeof settingsWorkspaceSave !== 'function' || railPlace() === place) return false;
  document.documentElement.dataset.railPlace = place; // at once; the save follows (and goes back if it fails)
  const ok = await settingsWorkspaceSave({ rail_place: place });
  if (!ok && typeof settingsFontApply === 'function') settingsFontApply();
  return ok;
}
function railShadow(zone) {
  let s = document.getElementById('rail-drop');
  if (!zone) { s?.remove(); return; }
  if (!s) {
    s = document.createElement('div');
    s.id = 'rail-drop';
    s.className = 'rail-drop';
    s.setAttribute('aria-hidden', 'true');
    document.body.append(s);
  }
  s.dataset.zone = zone;
  s.textContent = hvw(zone === 'top' ? 'dropTop' : 'dropLeft');
}
function railEnd(cancel, e) {
  if (!railDrag.on) return;
  railDrag.on = false;
  document.documentElement.classList.remove('rail-dragging');
  const zone = cancel ? null : railDrag.target;
  railShadow(null);
  removeEventListener('pointermove', railMove, true);
  removeEventListener('pointerup', railUp, true);
  removeEventListener('keydown', railEsc, true);
  if (zone) railSet(zone);
}
function railMove(e) {
  if (!railDrag.on) return;
  const header = Math.ceil(document.querySelector('body>header')?.getBoundingClientRect().bottom || 60);
  railDrag.target = railZone(e.clientX, e.clientY, railPlace(), header, innerWidth);
  railShadow(railDrag.target);
}
function railUp(e) { railEnd(false, e); }
function railEsc(e) { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); railEnd(true); } }
function railInstall() {
  const nav = typeof document !== 'undefined' && document.querySelector('.layout>aside>nav');
  if (!nav || document.getElementById('rail-grip')) return;
  const grip = document.createElement('div');
  grip.id = 'rail-grip';
  grip.className = 'rail-grip';
  grip.tabIndex = 0;
  grip.setAttribute('role', 'button');
  if (typeof shellIcon === 'function') grip.append(shellIcon('grip'));
  grip.addEventListener('pointerdown', (e) => {
    if (e.button !== 0 || !e.isPrimary) return;
    e.preventDefault();
    railDrag.on = true;
    railDrag.target = null;
    document.documentElement.classList.add('rail-dragging');
    addEventListener('pointermove', railMove, true);
    addEventListener('pointerup', railUp, true);
    addEventListener('keydown', railEsc, true);
  });
  grip.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); railSet(railPlace() === 'top' ? 'left' : 'top').then(() => grip.focus()); }
  });
  nav.prepend(grip);
}
