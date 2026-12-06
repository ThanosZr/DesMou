// D7 (USER D325): the map of connections. A view of what DesMou already knows about how things connect:
//   course -> its exam sessions -> their papers and the person's own solutions; the course's notes, its channel of the chat,
//   its Forum and its statistics. One course, or all of them (a branch opens when asked: nothing is built before it).
// A tree, drawn left to right, with the arrows of a tree for the keyboard (↑↓ move, → opens a branch or goes into it, ← closes it or
// goes out, Enter opens the thing, Space shows its card of D5). Only the rows in view are in the page (a map of every course with every
// branch open is thousands of rows). Nothing is fetched, nothing leaves the computer: it reads the catalogue, the document list and
// the chat's channel names and thread counts that are already loaded. A thread (D340, D6) is a node under its exam session.

const CONN_ROW = 34, CONN_GAP = 56, CONN_PAD = 12, CONN_MARGIN = 420;
const connBox = (node) => (node.kind === 'course' ? 300 : node.kind === 'root' ? 190 : 230); // a course's name is long; the rest is a file or a word
const CONN_ICON = { root: '🕸️', course: '📚', session: '📅', paper: '📄', solution: '✎', note: '📝', channel: '💬', thread: '🧵', forum: '📰', stats: '📊' };
const connWords = {
  en: {
    title: 'Map of connections', intro: 'How the things DesMou knows connect: a course, its exam sessions, their papers, your own solutions, the thread of each session, its channel of the chat, its Forum and its statistics. Nothing leaves this computer.',
    scope: 'Show', all: 'All courses', expandAll: 'Open every branch', collapseAll: 'Close the branches', count: '{n} nodes', tree: 'Map of connections',
    keys: '↑ ↓ move · → opens a branch, ← closes it · Enter opens the thing · Space shows its card · Home / End', none: 'Nothing to show yet: read the local cache first.',
    session: 'Exam session', paper: 'File', solution: 'Your solution', note: 'Your note', channel: 'Channel of the chat', thread: 'Thread', forum: 'Forum', stats: 'Statistics', course: 'Course', root: 'All courses',
    threadLabel: 'Thread', messages: '{n} messages',
    forumLabel: 'Forum', statsLabel: 'Statistics', untitled: 'untitled', unknownYear: 'year unknown', sessions: '{n} exam sessions', papers: '{n} files', yours: '{n} of yours',
  },
  el: {
    title: 'Χάρτης συνδέσεων', intro: 'Πώς συνδέονται όσα ξέρει το DesMou: ένα μάθημα, οι εξεταστικές του, τα θέματά τους, οι δικές σου λύσεις, το νήμα κάθε εξεταστικής, το κανάλι του στο chat, το Forum και τα στατιστικά του. Τίποτα δεν φεύγει από αυτόν τον υπολογιστή.',
    scope: 'Εμφάνιση', all: 'Όλα τα μαθήματα', expandAll: 'Άνοιγμα όλων των κλάδων', collapseAll: 'Κλείσιμο των κλάδων', count: '{n} κόμβοι', tree: 'Χάρτης συνδέσεων',
    keys: '↑ ↓ κινείσαι · → ανοίγει έναν κλάδο, ← τον κλείνει · Enter ανοίγει το αντικείμενο · Space δείχνει την κάρτα του · Home / End', none: 'Δεν υπάρχει τίποτα να δείξω ακόμα: διάβασε πρώτα την τοπική cache.',
    session: 'Εξεταστική', paper: 'Αρχείο', solution: 'Δική σου λύση', note: 'Δική σου σημείωση', channel: 'Κανάλι του chat', thread: 'Νήμα', forum: 'Forum', stats: 'Στατιστικά', course: 'Μάθημα',
    threadLabel: 'Νήμα', messages: '{n} μηνύματα', root: 'Όλα τα μαθήματα',
    forumLabel: 'Forum', statsLabel: 'Στατιστικά', untitled: 'χωρίς τίτλο', unknownYear: 'άγνωστο έτος', sessions: '{n} εξεταστικές', papers: '{n} αρχεία', yours: '{n} δικά σου',
  },
};
const connw = (k, vars) => {
  let s = connWords[typeof lang === 'string' && lang === 'el' ? 'el' : 'en'][k] ?? k;
  if (typeof s === 'string') for (const [a, b] of Object.entries(vars || {})) s = s.replaceAll('{' + a + '}', String(b));
  return s;
};

// ---------------------------------------------------------------- the model (no page: what is loaded in, nodes out)
function connSource() {
  return {
    courses: (typeof data === 'object' && data?.courses) || [], artifacts: (typeof data === 'object' && data?.artifacts) || [],
    exams: (typeof data === 'object' && data?.exams) || [], folders: (typeof data === 'object' && data?.folders) || [],
    docs: (typeof docsList === 'object' && docsList?.documents) || [], snapshot: (typeof data === 'object' && data?.snapshot) || '',
    channel: (cid) => (typeof chatCourseChannel === 'function' ? chatCourseChannel(cid) : null),
    threads: (cid) => (typeof chatThreadsOf === 'function' ? chatThreadsOf(cid) : []), // D340: the threads with messages
    threadChannel: (cid, year, period) => (typeof chatThreadChannel === 'function' ? chatThreadChannel(cid, year, period) : null),
    docSession: (d) => (typeof shellDocExam === 'function' ? shellDocExam(d) : null),
    slug: (s) => (typeof shellSlug === 'function' ? shellSlug(s) : String(s)),
  };
}
// One pass over the lists, by course: a branch asks the index, never the whole catalogue.
function connIndex(src) {
  const by = new Map(), ix = { src, kids: new Map(), course: new Map(src.courses.map((c) => [c.id, c])) };
  const get = (cid) => { let e = by.get(cid); if (!e) { e = { artifacts: [], rows: [], docs: [], sessions: null }; by.set(cid, e); } return e; };
  for (const a of src.artifacts) { const e = get(a.course_id); e.artifacts.push(a); e.rows.push(a); }
  for (const r of src.exams) get(r.course_id).rows.push(r);
  for (const r of src.folders) get(r.course_id).rows.push(r);
  for (const d of src.docs) if (d.course_id) get(d.course_id).docs.push(d);
  ix.of = get;
  return ix;
}
const connYearKey = (y) => (y === '?' ? -1 : Number(y));
// A course's exam sessions, newest first (years of no year last), each with its papers and the person's own solutions.
function connSessions(ix, cid) {
  const e = ix.of(cid);
  if (e.sessions) return e.sessions;
  const map = new Map(), at = (year, period) => {
    const key = year + '\n' + period;
    let s = map.get(key);
    if (!s) { s = { key, year, period, raw: '', papers: [], mine: [], thread: null }; map.set(key, s); }
    return s;
  };
  for (const r of e.rows) {
    if (!r.period) continue;
    const s = at(String(r.year ?? '?'), r.period);
    if (!s.raw && r.raw_period) s.raw = r.raw_period;
  }
  for (const a of e.artifacts) if (a.period) at(String(a.year ?? '?'), a.period).papers.push(a);
  for (const d of e.docs) { const x = ix.src.docSession(d); if (x) at(x[0], x[1]).mine.push(d); }
  for (const t of ix.src.threads(cid)) at(String(t.year), t.period).thread = t; // a thread is a node even where the session has no file here
  e.sessions = [...map.values()].sort((a, b) => connYearKey(b.year) - connYearKey(a.year) || (a.period < b.period ? -1 : a.period > b.period ? 1 : 0));
  return e.sessions;
}
const connSessionLabel = (s) => [s.raw || s.period, s.year === '?' ? connw('unknownYear') : s.year].filter(Boolean).join(' ');
function connNode(id, kind, label, extra) {
  return { id, kind, label, sub: '', ref: null, hasKids: false, card: null, ...extra };
}
function connCourseNode(ix, c) {
  const e = ix.of(c.id), s = connSessions(ix, c.id);
  return connNode('c:' + c.id, 'course', c.title, { ref: c.id, hasKids: true, card: ['course', c.id],
    sub: [connw('sessions', { n: s.length }), connw('papers', { n: e.artifacts.length })].join(' · ') });
}
function connSessionNode(ix, cid, s) {
  return connNode('s:' + cid + '\n' + s.key, 'session', connSessionLabel(s), { ref: { cid, year: s.year, period: s.period }, hasKids: s.papers.length + s.mine.length + (s.thread ? 1 : 0) > 0,
    card: ['exam', cid + '\n' + s.key], sub: [connw('papers', { n: s.papers.length }), ...(s.mine.length ? [connw('yours', { n: s.mine.length })] : []), ...(s.thread ? ['💬 ' + s.thread.count] : [])].join(' · ') });
}
// The children of a node, made when the branch is first asked for and kept until the data changes.
function connKids(ix, node) {
  let k = ix.kids.get(node.id);
  if (k) return k;
  k = [];
  if (node.kind === 'root') {
    k = [...ix.src.courses].sort((a, b) => String(a.title).localeCompare(String(b.title), 'el')).map((c) => connCourseNode(ix, c));
  } else if (node.kind === 'course') {
    const cid = node.ref, c = ix.course.get(cid), e = ix.of(cid), ch = ix.src.channel(cid);
    if (ch) k.push(connNode('ch:' + cid, 'channel', '#' + ix.src.slug(c?.title || ''), { ref: cid, card: ['channel', ch], sub: connw('channel') }));
    k.push(connNode('f:' + cid, 'forum', connw('forumLabel'), { ref: cid }), connNode('st:' + cid, 'stats', connw('statsLabel'), { ref: cid }));
    for (const d of e.docs) if (!ix.src.docSession(d)) k.push(connNode('d:' + d.id, 'note', d.title || connw('untitled'), { ref: d.id, card: ['solution', d.id], sub: connw('note') }));
    for (const s of connSessions(ix, cid)) k.push(connSessionNode(ix, cid, s));
  } else if (node.kind === 'session') {
    const { cid, year, period } = node.ref, s = connSessions(ix, cid).find((x) => x.year === year && x.period === period);
    const seen = new Set(); // an id is one node: a path listed twice is one paper
    const add = (n) => { if (!seen.has(n.id)) { seen.add(n.id); k.push(n); } };
    const ch = s?.thread ? ix.src.threadChannel(cid, year, period) : null; // the thread first: it is what is alive in a session
    if (ch) add(connNode('t:' + ch, 'thread', connw('threadLabel'), { ref: { cid, year, period }, card: ['thread', ch], sub: connw('messages', { n: s.thread.count }) + (s.thread.unread ? ' ●' : '') }));
    for (const a of s?.papers || []) add(connNode('p:' + a.path, 'paper', String(a.path).split('/').at(-1), { ref: a, sub: connw('paper') }));
    for (const d of s?.mine || []) add(connNode('d:' + d.id, 'solution', d.title || connw('untitled'), { ref: d.id, card: ['solution', d.id], sub: connw('solution') }));
  }
  ix.kids.set(node.id, k);
  return k;
}
// The root of the map: one course (its own branches), or the whole catalogue (its courses, each closed).
function connRoot(ix, scope) {
  if (scope && scope !== 'all') { const c = ix.course.get(scope); if (c) return connCourseNode(ix, c); }
  return connNode('root', 'root', connw('root'), { hasKids: ix.src.courses.length > 0 });
}

// ---------------------------------------------------------------- the layout: a tidy tree, left to right, parents at the middle of their children
function connLayout(ix, root, expanded) {
  const order = [], wide = [];
  let leaf = 0, depth = 0;
  const walk = (node, level, parent, pos, size) => {
    const i = order.length, row = { node, level, parent, pos, size, y: 0, kids: [], open: false };
    order.push(row);
    depth = Math.max(depth, level);
    wide[level] = Math.max(wide[level] || 0, connBox(node)); // a level is as wide as its widest node
    const kids = node.hasKids && expanded.has(node.id) ? connKids(ix, node) : [];
    row.open = kids.length > 0;
    kids.forEach((k, j) => row.kids.push(walk(k, level + 1, i, j + 1, kids.length)));
    row.y = kids.length ? (order[row.kids[0]].y + order[row.kids.at(-1)].y) / 2 : leaf++;
    return i;
  };
  walk(root, 0, -1, 1, 1);
  const colX = [];
  wide.forEach((w, level) => { colX[level] = level ? colX[level - 1] + wide[level - 1] + CONN_GAP : CONN_PAD; });
  return { order, leaves: leaf, depth, wide, colX, width: colX[depth] + wide[depth] + CONN_PAD, height: Math.max(1, leaf) * CONN_ROW + 2 * CONN_PAD };
}
const connX = (layout, row) => layout.colX[row.level];
const connY = (row) => CONN_PAD + row.y * CONN_ROW;
// The rows in a window of the page, and the links that cross it: the map of a whole catalogue is not all in the page.
function connWindow(layout, top, height) {
  const lo = top - CONN_MARGIN, hi = top + height + CONN_MARGIN, rows = [], links = [];
  layout.order.forEach((row, i) => {
    const y = connY(row);
    if (y >= lo && y <= hi) rows.push(i);
    if (row.parent >= 0) {
      const py = connY(layout.order[row.parent]);
      if (Math.max(y, py) >= lo && Math.min(y, py) <= hi) links.push(i);
    }
  });
  return { rows, links };
}
function connLink(layout, i) {
  const row = layout.order[i], p = layout.order[row.parent];
  const x1 = connX(layout, p) + connBox(p.node), y1 = connY(p) + CONN_ROW / 2 - 3, x2 = connX(layout, row), y2 = connY(row) + CONN_ROW / 2 - 3, mid = (x1 + x2) / 2;
  return `M${x1} ${y1}C${mid} ${y1} ${mid} ${y2} ${x2} ${y2}`;
}
// The keys of a tree. `i` is a row of layout.order; the answer is {focus, toggle}: a row to move to, a branch to open or close.
function connNav(layout, i, key) {
  const order = layout.order, row = order[i];
  if (!row) return { focus: 0, toggle: null };
  if (key === 'ArrowDown') return { focus: Math.min(order.length - 1, i + 1), toggle: null };
  if (key === 'ArrowUp') return { focus: Math.max(0, i - 1), toggle: null };
  if (key === 'Home') return { focus: 0, toggle: null };
  if (key === 'End') return { focus: order.length - 1, toggle: null };
  if (key === 'ArrowRight') {
    if (row.node.hasKids && !row.open) return { focus: i, toggle: 'open' };
    return { focus: row.kids.length ? row.kids[0] : i, toggle: null };
  }
  if (key === 'ArrowLeft') {
    if (row.open) return { focus: i, toggle: 'close' };
    return { focus: row.parent >= 0 ? row.parent : i, toggle: null };
  }
  return { focus: i, toggle: null };
}

// ---------------------------------------------------------------- the view
const connPanels = new Set(), connStates = new WeakMap(), CONN_SVG = 'http://www.w3.org/2000/svg';
let connWant = null; // the course the map that is being made opens on
function connectionsOpen(cid = null) {
  connWant = cid || null;
  workspaceOpen('connections');
  if (cid) for (const p of [...connPanels]) if (p.isConnected) connSetScope(p, cid); // a map already open goes to this course
  connWant = null;
}
function connectionsPanel(panel) {
  connPanels.add(panel);
  connStates.set(panel, { scope: connWant || 'all', expanded: new Set(), focus: null, ix: null, layout: null, index: new Map(), dom: new Map(), frame: 0, scroll: null, canvas: null, path: null });
  connDraw(panel);
}
function connDrawAll() { for (const p of [...connPanels]) { if (p.isConnected) connDraw(p, true); else connPanels.delete(p); } }
function connSetScope(panel, scope) {
  const st = connStates.get(panel);
  if (!st) return;
  st.scope = scope; st.expanded = new Set(); st.focus = null;
  connDraw(panel);
}
function connDraw(panel, keep = false) {
  const st = connStates.get(panel);
  if (!st) return;
  const el = (tag, text, cls) => { const e = node(tag, text); if (cls) e.className = cls; return e; };
  const top = keep && st.scroll ? st.scroll.scrollTop : 0, left = keep && st.scroll ? st.scroll.scrollLeft : 0;
  st.ix = connIndex(connSource());
  if (st.scope !== 'all' && !st.ix.course.has(st.scope)) { st.scope = 'all'; st.expanded = new Set(); st.focus = null; }
  st.root = connRoot(st.ix, st.scope);
  if (!st.expanded.size) st.expanded.add(st.root.id);
  st.dom = new Map();
  const root = el('div', '', 'conn-view'), head = el('div', '', 'planner-head conn-head');
  head.append(el('h2', '🕸️ ' + connw('title')), el('p', connw('intro')));
  root.append(head);
  if (!st.ix.src.courses.length) {
    root.append(el('p', connw('none'), 'conn-none'));
    panel.replaceChildren(root);
    st.scroll = null;
    return;
  }
  const bar = el('div', '', 'conn-bar'), label = el('label', connw('scope') + ' '), select = el('select', undefined, 'conn-scope');
  select.dataset.connScope = '1';
  select.append(new Option(connw('all'), 'all'));
  for (const c of [...st.ix.src.courses].sort((a, b) => String(a.title).localeCompare(String(b.title), 'el'))) select.append(new Option(c.title, c.id));
  select.value = st.scope;
  select.onchange = () => connSetScope(panel, select.value);
  label.append(select);
  const openAll = button(connw('expandAll'), () => connExpandAll(panel)), closeAll = button(connw('collapseAll'), () => connCollapseAll(panel));
  openAll.dataset.connExpand = '1'; closeAll.dataset.connCollapse = '1';
  const count = el('span', '', 'conn-count');
  count.setAttribute('aria-live', 'polite');
  bar.append(label, openAll, closeAll, count);
  const scroll = el('div', '', 'conn-scroll'), canvas = el('div', '', 'conn-canvas'), svg = document.createElementNS(CONN_SVG, 'svg'), path = document.createElementNS(CONN_SVG, 'path');
  scroll.setAttribute('role', 'tree');
  scroll.setAttribute('aria-label', connw('tree'));
  svg.setAttribute('class', 'conn-edges');
  svg.setAttribute('aria-hidden', 'true');
  svg.append(path);
  canvas.append(svg);
  scroll.append(canvas);
  scroll.onscroll = () => { if (!st.frame) st.frame = requestAnimationFrame(() => { st.frame = 0; connPaint(panel); }); };
  scroll.onkeydown = (e) => connKey(panel, e);
  scroll.onclick = (e) => connClick(panel, e, false);
  scroll.ondblclick = (e) => connClick(panel, e, true);
  root.append(bar, el('p', connw('keys'), 'conn-hint'), scroll);
  panel.replaceChildren(root);
  Object.assign(st, { scroll, canvas, path, count });
  connRelayout(panel);
  scroll.scrollTop = top; scroll.scrollLeft = left;
  connPaint(panel);
}
function connRelayout(panel) {
  const st = connStates.get(panel);
  st.layout = connLayout(st.ix, st.root, st.expanded);
  st.index = new Map(st.layout.order.map((r, i) => [r.node.id, i]));
  if (!st.index.has(st.focus)) st.focus = st.root.id;
  st.canvas.style.width = st.layout.width + 'px';
  st.canvas.style.height = st.layout.height + 'px';
  st.count.textContent = connw('count', { n: st.layout.order.length });
  connPaint(panel);
}
function connMakeNode(node) {
  const el = connEl('div', 'conn-node conn-' + node.kind);
  el.setAttribute('role', 'treeitem');
  el.dataset.connId = node.id;
  el.dataset.connKind = node.kind;
  if (node.card) { el.dataset.card = node.card[0]; el.dataset.cardId = node.card[1]; } // D5: the card of this node, on hover or Space
  const tog = connEl('span', 'conn-tog'), ico = connEl('span', 'conn-ico', CONN_ICON[node.kind] || ''), name = connEl('span', 'conn-label', node.label), sub = connEl('span', 'conn-sub', node.sub);
  tog.setAttribute('aria-hidden', 'true'); ico.setAttribute('aria-hidden', 'true');
  el.append(tog, ico, name, sub);
  el.title = node.label;
  el.setAttribute('aria-label', [node.label, connw(node.kind), node.sub].filter((x, i, a) => x && a.indexOf(x) === i).join(', '));
  return el;
}
const connEl = (tag, cls, text) => { const e = document.createElement(tag); e.className = cls; if (text !== undefined) e.textContent = text; return e; };
function connPlace(el, layout, row, stop) {
  el.style.left = connX(layout, row) + 'px'; el.style.top = connY(row) + 'px'; el.style.width = connBox(row.node) + 'px';
  el.setAttribute('aria-level', String(row.level + 1)); el.setAttribute('aria-posinset', String(row.pos)); el.setAttribute('aria-setsize', String(row.size));
  if (row.node.hasKids) { el.setAttribute('aria-expanded', row.open ? 'true' : 'false'); el.firstChild.textContent = row.open ? '▾' : '▸'; } else { el.removeAttribute('aria-expanded'); el.firstChild.textContent = ''; }
  el.tabIndex = stop ? 0 : -1;
}
function connPaint(panel) {
  const st = connStates.get(panel);
  if (!st?.layout || !st.scroll) return;
  const { order } = st.layout, win = connWindow(st.layout, st.scroll.scrollTop, st.scroll.clientHeight || 640), want = new Set(win.rows), focusAt = st.index.get(st.focus);
  if (focusAt !== undefined) want.add(focusAt); // the row with the focus stays, wherever the page is scrolled
  const keep = new Set();
  for (const i of want) {
    const row = order[i], id = row.node.id;
    keep.add(id);
    let el = st.dom.get(id);
    if (!el) { el = connMakeNode(row.node); st.dom.set(id, el); st.canvas.append(el); }
    connPlace(el, st.layout, row, id === st.focus);
  }
  for (const [id, el] of st.dom) if (!keep.has(id)) { el.remove(); st.dom.delete(id); }
  st.path.setAttribute('d', win.links.map((i) => connLink(st.layout, i)).join(''));
}
function connFocus(panel, id, take = true) {
  const st = connStates.get(panel), i = st?.index.get(id);
  if (i === undefined) return;
  st.focus = id;
  const row = st.layout.order[i], sc = st.scroll, y = connY(row), x = connX(st.layout, row), w = connBox(row.node);
  if (y < sc.scrollTop + CONN_ROW) sc.scrollTop = Math.max(0, y - CONN_ROW);
  else if (y + 2 * CONN_ROW > sc.scrollTop + sc.clientHeight) sc.scrollTop = y + 2 * CONN_ROW - sc.clientHeight;
  if (x < sc.scrollLeft) sc.scrollLeft = Math.max(0, x - CONN_PAD);
  else if (x + w + CONN_PAD > sc.scrollLeft + sc.clientWidth) sc.scrollLeft = x + w + CONN_PAD - sc.clientWidth;
  connPaint(panel);
  if (take) st.dom.get(id)?.focus({ preventScroll: true });
}
function connToggle(panel, id, open) {
  const st = connStates.get(panel);
  if (open) st.expanded.add(id); else st.expanded.delete(id);
  connRelayout(panel);
  connFocus(panel, id, st.dom.get(id)?.matches(':focus') ?? false);
}
function connExpandAll(panel) {
  const st = connStates.get(panel), stack = [st.root];
  while (stack.length) {
    const n = stack.pop();
    if (!n.hasKids) continue;
    st.expanded.add(n.id);
    stack.push(...connKids(st.ix, n));
  }
  connRelayout(panel);
  connFocus(panel, st.focus, false);
}
function connCollapseAll(panel) {
  const st = connStates.get(panel);
  st.expanded = new Set([st.root.id]);
  st.focus = st.root.id;
  connRelayout(panel);
  st.scroll.scrollTop = 0; st.scroll.scrollLeft = 0;
  connPaint(panel);
}
function connKey(panel, e) {
  const item = e.target.closest?.('.conn-node'), st = connStates.get(panel);
  if (!item || !st || e.altKey || e.ctrlKey || e.metaKey) return;
  const i = st.index.get(item.dataset.connId);
  if (i === undefined) return;
  if (e.key === 'Enter') { e.preventDefault(); connActivate(st.layout.order[i].node); return; }
  if (e.key === ' ') { e.preventDefault(); if (item.dataset.card && typeof shellCardShow === 'function') shellCardShow(item, true); return; }
  if (!['ArrowDown', 'ArrowUp', 'ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(e.key)) return;
  e.preventDefault(); // before the document sees it: → on a card's anchor (D5) is this tree's own
  const go = connNav(st.layout, i, e.key), id = st.layout.order[i].node.id;
  if (go.toggle) connToggle(panel, id, go.toggle === 'open');
  else connFocus(panel, st.layout.order[go.focus].node.id);
}
// A click on a branch opens or closes it, on a leaf opens the thing; a double click opens the thing either way.
function connClick(panel, e, dbl) {
  const item = e.target.closest?.('.conn-node'), st = connStates.get(panel), i = item && st?.index.get(item.dataset.connId);
  if (i === undefined || i === null || i === false) return;
  const row = st.layout.order[i];
  connFocus(panel, row.node.id);
  if (dbl) connActivate(row.node);
  else if (row.node.hasKids) connToggle(panel, row.node.id, !row.open);
  else connActivate(row.node);
}
// Opening a thing is what the same thing does elsewhere in DesMou.
function connActivate(n) {
  const course = (tab) => (typeof shellOpenCourse === 'function' ? shellOpenCourse(n.ref, tab) : workspaceOpen('course', n.ref));
  if (n.kind === 'course') workspaceOpen('course', n.ref);
  else if (n.kind === 'session') (typeof shellOpenCourse === 'function' ? shellOpenCourse(n.ref.cid, 'exams') : workspaceOpen('course', n.ref.cid));
  else if (n.kind === 'paper') viewerOpen({ snapshot: (typeof data === 'object' && data?.snapshot) || '', path: n.ref.path, blob: n.ref.blob, name: String(n.ref.path).split('/').at(-1) });
  else if (n.kind === 'solution' || n.kind === 'note') docsOpenEditor(n.ref);
  else if (n.kind === 'channel') chatOpen(n.ref);
  else if (n.kind === 'thread') chatOpenThread(n.ref.cid, n.ref.year, n.ref.period);
  else if (n.kind === 'forum') course('forum');
  else if (n.kind === 'stats') course('stats');
}
function connectionsLabels() { connDrawAll(); }
