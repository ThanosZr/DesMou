'use strict';
// S2b (D415, D420; docs/DESMOU_NAVIGATION_SPACES_DESIGN.md §3, §7), built with D426 (USER 10/12/2026 14:35, «Μαζί»): three spaces,
// «Μαθήματα», «Κοινότητα» and «Όλα μαζί» (the look of before, the default at the first start). A space is a filter on the views: nothing is
// closed or moved when it changes; the other space's tabs stay open behind and come back as they were, the active tab of each group is
// remembered per space, and a separate window keeps its view. The rail and the sidebar follow the space: «Κοινότητα» lists people and
// places (friends, conversations, groups, the channels of the courses followed) where the courses were. A link that leads into the other
// space switches to it and says so for a moment; back (web/navhistory.js) returns. Alt+1, Alt+2, Alt+3 (never while typing); on a phone, three
// tabs at the bottom. The choice is the private setting workspace.space, written on the page's first byte by the server.
const SPACE_IDS = ['courses', 'community', 'all'];
const SPACE_KINDS = {
  courses: new Set(['course', 'planner', 'document', 'inbox', 'docs', 'editor', 'coursemap', 'organize', 'github', 'imgtex']),
  community: new Set(['chat', 'feed', 'profile', 'connections']),
};
// The rail's buttons of each space; Home, Help, What DesMou does, the Navigator, the Forum and Discord are in both (D420 (2)).
const SPACE_RAIL = {
  courses: new Set(['home', 'help', 'features', 'reload', 'sync', 'cancel', 'planner', 'navigator', 'forum', 'discord', 'web', 'inbox', 'docs', 'organize', 'github']),
  community: new Set(['home', 'help', 'features', 'navigator', 'forum', 'discord', 'web', 'chat', 'feed', 'profile']),
};
const SPACE_WORDS = {
  el: { courses: 'Μαθήματα', community: 'Κοινότητα', all: 'Όλα μαζί', label: 'Χώρος', went: '→ {n}', key: 'Alt+{n}', friends: 'Φίλοι', convs: 'Συνομιλίες',
    groups: 'Ομάδες', channels: 'Κανάλια μαθημάτων', general: 'Γενικά κανάλια', none: 'Κανένα ακόμη.', me: 'Το προφίλ μου', chat: 'Άνοιγμα του chat', loading: 'Φόρτωση…' },
  en: { courses: 'Courses', community: 'Community', all: 'Everything', label: 'Space', went: '→ {n}', key: 'Alt+{n}', friends: 'Friends', convs: 'Conversations',
    groups: 'Groups', channels: 'Course channels', general: 'General channels', none: 'None yet.', me: 'My profile', chat: 'Open the chat', loading: 'Loading…' },
};
const spw = (k, n) => { const s = SPACE_WORDS[typeof lang === 'string' && lang === 'el' ? 'el' : 'en'][k] ?? k; return n === undefined ? s : s.replace('{n}', String(n)); };
const spaceMemory = {}; // space -> {group id: the active view's id}

function spaceNow(doc) { const s = (doc || (typeof document !== 'undefined' ? document : null))?.documentElement?.dataset?.space; return s === 'courses' || s === 'community' ? s : 'all'; }
// Whether a view of `kind` shows in `space` (a kind of neither list is shared).
function spaceAllows(kind, space = spaceNow()) {
  if (space === 'all') return true;
  return !SPACE_KINDS[space === 'courses' ? 'community' : 'courses'].has(kind);
}
function spaceOfKind(kind) { return SPACE_KINDS.courses.has(kind) ? 'courses' : SPACE_KINDS.community.has(kind) ? 'community' : null; }
// A view shows when its space allows it; a separate window's views are outside the filter.
function spaceShows(g, t) { return !g || g.place === 'window' || spaceAllows(t.kind); }

// The switch: the groups keep each space's active view; the views are filtered (web/docking.js dockVisible); the rail and sidebar follow.
function spaceSet(space, opts = {}) {
  if (!SPACE_IDS.includes(space)) return false;
  const from = spaceNow();
  if (from === space) { spaceDraw(); return true; }
  if (typeof groups !== 'undefined') spaceMemory[from] = Object.fromEntries(groups.map((g) => [g.id, g.active]));
  for (const doc of (typeof windowsDocs === 'function' ? windowsDocs() : [document])) {
    const h = doc?.documentElement; if (!h) continue;
    if (space === 'all') delete h.dataset.space; else h.dataset.space = space;
  }
  if (typeof groups !== 'undefined') {
    // the view each group showed in this space last time, else the one it showed in «Όλα μαζί» if it belongs here
    const fits = (g, id) => id && g.tabs.some((t) => t.id === id && t.visible !== false && !t.detached && spaceShows(g, t));
    for (const g of groups) for (const want of [spaceMemory[space]?.[g.id], spaceMemory.all?.[g.id]]) if (fits(g, want)) { g.active = want; break; }
    if (typeof dockNormalize === 'function') dockNormalize();
    if (typeof render === 'function') render();
  }
  spaceDraw();
  if (opts.say) spaceSay(space);
  if (typeof histNote === 'function' && !opts.quiet) histNote();
  if (opts.save !== false && typeof settingsWorkspaceSave === 'function') settingsWorkspaceSave({ space });
  return true;
}
// Called before a view opens: a view of the other space switches to its space and says so.
function spaceFor(kind) {
  if (spaceAllows(kind)) return false;
  return spaceSet(spaceOfKind(kind) || 'all', { say: true });
}
function spaceSay(space) {
  if (typeof document === 'undefined') return;
  let t = document.getElementById('k-space-say');
  if (!t) { t = document.createElement('div'); t.id = 'k-space-say'; t.className = 'k-space-say'; t.setAttribute('role', 'status'); document.body.append(t); }
  t.textContent = spw('went', spw(space));
  t.classList.add('on');
  clearTimeout(spaceSay.timer);
  spaceSay.timer = setTimeout(() => t.classList.remove('on'), 1600);
}

// ---------------------------------------------------------------- what is drawn
function spaceDraw() {
  if (typeof document === 'undefined') return;
  const space = spaceNow();
  // the header keeps three quiet symbols (its strip of tabs needs the width); the phone's bar at the bottom shows the words
  const icons = { courses: 'grid', community: 'users', all: 'layout' };
  for (const box of document.querySelectorAll('.k-spaces')) for (const b of box.querySelectorAll('button[data-space]')) {
    b.setAttribute('aria-pressed', String(b.dataset.space === space));
    if (box.classList.contains('k-spacebar') || typeof shellIcon !== 'function') b.textContent = spw(b.dataset.space);
    else if (b.querySelector('.k-ico')?.dataset.ico !== icons[b.dataset.space]) b.replaceChildren(shellIcon(icons[b.dataset.space]));
    b.setAttribute('aria-label', spw(b.dataset.space));
    b.title = spw(b.dataset.space) + ' · ' + spw('key', SPACE_IDS.indexOf(b.dataset.space) + 1);
  }
  for (const b of document.querySelectorAll('aside>nav>button')) {
    const out = space !== 'all' && !SPACE_RAIL[space].has(b.id);
    if (out) b.dataset.spaceOut = '1'; else delete b.dataset.spaceOut;
  }
  if (space === 'community') spaceSideDraw(); else document.getElementById('k-community')?.replaceChildren();
}
function spaceInstall() {
  if (typeof document === 'undefined' || !document.body) return;
  const head = document.querySelector('body>header');
  if (head && !document.getElementById('k-spaces')) {
    const box = document.createElement('div'); box.id = 'k-spaces'; box.className = 'k-spaces'; box.setAttribute('role', 'group'); box.setAttribute('aria-label', spw('label'));
    for (const s of SPACE_IDS) { const b = document.createElement('button'); b.type = 'button'; b.dataset.space = s; b.addEventListener('click', () => spaceSet(s)); box.append(b); }
    const steps = document.getElementById('k-steps');
    head.insertBefore(box, steps ? steps.nextSibling : document.getElementById('strip') || head.firstChild);
    // a phone: the same three at the bottom
    const bar = box.cloneNode(true); bar.id = 'k-spacebar'; bar.className = 'k-spaces k-spacebar';
    for (const b of bar.querySelectorAll('button')) b.addEventListener('click', () => spaceSet(b.dataset.space));
    document.body.append(bar);
  }
  const aside = document.querySelector('.layout>aside');
  if (aside && !document.getElementById('k-community')) {
    const side = document.createElement('section'); side.id = 'k-community'; side.className = 'k-community'; side.setAttribute('aria-label', spw('community'));
    const at = aside.querySelector('.cm-title');
    aside.insertBefore(side, at || null);
  }
  if (!spaceInstall.keys) {
    spaceInstall.keys = true;
    document.addEventListener('keydown', (e) => {
      if (!e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || !['1', '2', '3'].includes(e.key)) return;
      const t = e.target, typing = t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName));
      if (typing || document.querySelector('dialog[open]')) return;
      e.preventDefault();
      spaceSet(SPACE_IDS[Number(e.key) - 1]);
    });
  }
  spaceDraw();
}

// ---------------------------------------------------------------- «Κοινότητα»: people and places where the courses were
function spaceSideDraw() {
  const side = document.getElementById('k-community'); if (!side) return;
  const d = typeof pmState !== 'undefined' ? pmState.data : null;
  if (!d && typeof pmLoad === 'function' && !spaceSideDraw.asked) { spaceSideDraw.asked = true; Promise.resolve(pmLoad()).then(() => { if (spaceNow() === 'community') spaceSideDraw(); }, () => {}); }
  const sec = (title, rows) => {
    const s = document.createElement('div'); s.className = 'k-comm-sec';
    const h = document.createElement('h3'); h.className = 'k-cat'; h.textContent = title; s.append(h);
    const ul = document.createElement('ul'); ul.className = 'k-comm-list';
    for (const r of rows) ul.append(r);
    if (!rows.length) { const li = document.createElement('li'); li.className = 'k-comm-none'; li.textContent = spw('none'); ul.append(li); }
    s.append(ul); return s;
  };
  const row = (label, icon, run, extra) => {
    const li = document.createElement('li'); const b = document.createElement('button'); b.type = 'button'; b.className = 'k-comm-row'; b.textContent = label;
    if (typeof shellIconize === 'function') shellIconize(b, icon);
    b.addEventListener('click', run); li.append(b);
    if (extra) { const n = document.createElement('span'); n.className = 'k-comm-n'; n.textContent = String(extra); li.append(n); }
    return li;
  };
  const openChat = (then) => { if (typeof workspaceOpen === 'function') workspaceOpen('chat'); Promise.resolve().then(then); };
  const friends = (d?.friends || []).filter((f) => !f.blocked);
  const parts = [
    row(spw('me'), 'user', () => (typeof peopleOpen === 'function' ? peopleOpen(null) : null)),
  ];
  const head = document.createElement('ul'); head.className = 'k-comm-list k-comm-top'; for (const p of parts) head.append(p);
  const people = friends.map((f) => row(f.name || f.id, 'user', () => (typeof peopleOpen === 'function' ? peopleOpen(f.id) : null)));
  const convs = friends.map((f) => row(f.name || f.id, 'chat', () => openChat(() => { if (typeof pmEnter === 'function') pmEnter(); if (typeof pmOpen === 'function') pmOpen(f.id); }), f.unread || 0));
  const grps = (d?.groups || []).filter((g) => g.joined && !g.out).map((g) => row(g.name || g.id, 'users', () => openChat(() => { if (typeof pmEnter === 'function') pmEnter(); if (typeof pmgOpen === 'function') pmgOpen(g.id); }), g.unread || 0));
  const followed = typeof chatFollowed === 'function' && typeof chat !== 'undefined' && chat.state ? [...chatFollowed()] : (typeof settingsValue !== 'undefined' ? settingsValue.course_list?.favorites || [] : []);
  const courses = (typeof data !== 'undefined' && data?.courses) || [];
  const chans = followed.map((id) => courses.find((c) => c.id === id)).filter(Boolean)
    .map((c) => row('#' + (typeof shellSlug === 'function' ? shellSlug(c.title) : c.title), 'hash', () => (typeof chatOpen === 'function' ? chatOpen(c.id) : null)));
  const general = [row('#' + (lang === 'el' ? 'γενικά' : 'general'), 'hash', () => openChat(() => {}))];
  const title = document.createElement('div'); title.className = 'cm-title k-comm-title'; const h2 = document.createElement('h2'); h2.textContent = spw('community'); title.append(h2);
  side.replaceChildren(title, head, sec(spw('friends'), people), sec(spw('convs'), convs), sec(spw('groups'), grps), sec(spw('channels'), chans), sec(spw('general'), general));
}
