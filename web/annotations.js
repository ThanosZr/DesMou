'use strict';
// T007 slice 5 (USER 28/11/2026 "τα σχόλια που κάνει σε pdf", D127): private comments on the
// pages of a PDF, in every PDF view (exam files, private files, compiled documents). A comment
// belongs to a page and optionally to a point on it (a numbered pin over the page); the list
// shows this page or all pages, a page number goes to that page. One private record per PDF
// (/api/annotations, desmou/core/annotations.py), keyed by the file's content; the course folders
// get a Markdown copy (Σχόλια/). Nothing leaves this computer.
// T007 slice 7 (D133): the same comments on images (scanned old exam statements, Inbox and
// attached pictures) in the image viewer (file_viewer.js): one page, points in the image's own
// unrotated frame, pins that turn with the image; key img:<hash>.
const annWords = {
  en: {
    title: 'Comments', count: '{n}', thisPage: 'This page', allPages: 'All pages', none: 'No comments on this page yet.', noneAll: 'No comments yet.',
    add: 'Add to page {p}', placeholder: 'A comment on page {p}…', point: '📍 Point', pointTitle: 'Then click on the page to pin the comment there',
    pointSet: 'Point set: {x}%, {y}%', pointClick: 'Click on the page where the comment belongs.', page: 'p. {p}', edit: '✎', save: 'Save', cancel: 'Cancel',
    remove: '✕', removeTitle: 'Delete the comment', removed: 'Comment deleted', undo: 'Undo', failed: 'Not saved. Try again.', busy: 'Saving…',
    loadFailed: 'The comments could not be read.', overviewH: 'Comments on PDFs ({n})', overviewNone: 'No comments on PDFs yet. Open a PDF and write one on its page.',
    open: 'Open', comments: '{n} comments · pages {p}', private: 'Private · this device', badge: '💬 {n}',
    imgNone: 'No comments on this image yet.', imgAdd: 'Add to the image', imgPlaceholder: 'A comment on the image…', imgComments: '{n} comments · image',
    imgPointTitle: 'Then click on the image to pin the comment there', imgPointClick: 'Click on the image where the comment belongs.',
    overviewAllH: 'Comments on PDFs and images ({n})', overviewAllNone: 'No comments yet. Open a PDF or an image and write one beside it.',
  },
  el: {
    title: 'Σχόλια', count: '{n}', thisPage: 'Αυτή η σελίδα', allPages: 'Όλες οι σελίδες', none: 'Κανένα σχόλιο σε αυτή τη σελίδα ακόμη.', noneAll: 'Κανένα σχόλιο ακόμη.',
    add: 'Προσθήκη στη σελ. {p}', placeholder: 'Ένα σχόλιο στη σελίδα {p}…', point: '📍 Σημείο', pointTitle: 'Μετά κάνε κλικ στη σελίδα για να καρφιτσώσεις εκεί το σχόλιο',
    pointSet: 'Σημείο: {x}%, {y}%', pointClick: 'Κάνε κλικ στη σελίδα εκεί που ανήκει το σχόλιο.', page: 'σ. {p}', edit: '✎', save: 'Αποθήκευση', cancel: 'Άκυρο',
    remove: '✕', removeTitle: 'Διαγραφή του σχολίου', removed: 'Το σχόλιο διαγράφηκε', undo: 'Αναίρεση', failed: 'Δεν αποθηκεύτηκε. Δοκίμασε ξανά.', busy: 'Αποθήκευση…',
    loadFailed: 'Τα σχόλια δεν διαβάστηκαν.', overviewH: 'Σχόλια σε PDF ({n})', overviewNone: 'Κανένα σχόλιο σε PDF ακόμη. Άνοιξε ένα PDF και γράψε στη σελίδα του.',
    open: 'Άνοιγμα', comments: '{n} σχόλια · σελίδες {p}', private: 'Ιδιωτικά · αυτή η συσκευή', badge: '💬 {n}',
    imgNone: 'Κανένα σχόλιο στην εικόνα ακόμη.', imgAdd: 'Προσθήκη στην εικόνα', imgPlaceholder: 'Ένα σχόλιο στην εικόνα…', imgComments: '{n} σχόλια · εικόνα',
    imgPointTitle: 'Μετά κάνε κλικ στην εικόνα για να καρφιτσώσεις εκεί το σχόλιο', imgPointClick: 'Κάνε κλικ στην εικόνα εκεί που ανήκει το σχόλιο.',
    overviewAllH: 'Σχόλια σε PDF και εικόνες ({n})', overviewAllNone: 'Κανένα σχόλιο ακόμη. Άνοιξε ένα PDF ή μια εικόνα και γράψε δίπλα.',
  },
};
const aw = (k, vars) => {
  let s = annWords[typeof lang === 'string' && lang === 'el' ? 'el' : 'en'][k] ?? k;
  for (const [a, b] of Object.entries(vars || {})) s = s.replaceAll('{' + a + '}', String(b));
  return s;
};
const annStore = new Map(); // key -> {value, revision}
const annViews = new Set();
let annSummaries = new Map(); // key -> summary {key, name, course_id, ref, count, pages, updated}

// ---------------------------------------------------------------- pure helpers
// media: what the viewer shows, 'pdf' or 'image' (D133); a compiled document is a PDF.
function annKey(ref, media = 'pdf') {
  if (!ref || (media !== 'pdf' && media !== 'image')) return null;
  const prefix = media === 'image' ? 'img:' : 'pdf:';
  if (typeof ref.blob === 'string' && /^[0-9a-f]{40}$/.test(ref.blob)) return prefix + ref.blob;
  if (typeof ref.file === 'string' && /^[0-9a-f]{64}$/.test(ref.file)) return prefix + ref.file;
  if (media === 'pdf' && typeof ref.doc === 'string' && /^doc-[0-9a-f]{32}$/.test(ref.doc)) return 'pdfdoc:' + ref.doc;
  return null;
}
function annMedia(key) { return typeof key === 'string' && key.startsWith('img:') ? 'image' : 'pdf'; }
function annNoteId() { const b = new Uint8Array(8); crypto.getRandomValues(b); return [...b].map((x) => x.toString(16).padStart(2, '0')).join(''); }
function annNow() { return Math.floor(Date.now() / 1000); }
function annPoint(fx, fy) { const c = (v) => Math.max(0, Math.min(10000, Math.round(v * 10000))); return { x: c(fx), y: c(fy) }; }
// A click at (u, v), fractions of the shown (turned) image's box, as fractions of the image's
// own frame (D133): the image viewer turns the image by 90° steps clockwise (CSS rotate).
function annUnrotate(u, v, deg) {
  switch (((Math.round(deg / 90) * 90) % 360 + 360) % 360) {
    case 90: return [v, 1 - u];
    case 180: return [1 - u, 1 - v];
    case 270: return [1 - v, u];
    default: return [u, v];
  }
}
// Notes in reading order: by page, pinned ones top to bottom, then the others by time.
function annSorted(notes) {
  return [...notes].sort((a, b) => a.page - b.page || (a.y ?? 1e9) - (b.y ?? 1e9) || a.created - b.created);
}
// The pin numbers of a page: 1, 2, … in reading order of its pinned notes.
function annPins(notes, page) {
  return annSorted(notes.filter((n) => n.page === page && n.x !== null)).map((n, i) => ({ id: n.id, n: i + 1, x: n.x, y: n.y }));
}
function annValue(ref, name, courseId, notes) { return { ref, name: String(name).slice(0, 255).replace(/[/\\]/g, '_'), course_id: courseId || null, notes }; }
function annName(ref) {
  if (ref.name) return ref.name;
  const a = (typeof data !== 'undefined' ? data?.artifacts || [] : []).find((x) => x.path === ref.path);
  return (a && typeof orgName === 'function' ? orgName(a) : null) || String(ref.path || 'PDF').split('/').at(-1);
}
function annCourseOf(ref) {
  if (ref.path) return (typeof data !== 'undefined' ? data?.artifacts || [] : []).find((x) => x.path === ref.path)?.course_id || null;
  if (ref.doc) return (typeof docsList !== 'undefined' ? docsList?.documents || [] : []).find((d) => d.id === ref.doc)?.course_id || null;
  if (ref.file && typeof inboxFiles !== 'undefined') return (inboxFiles?.attachments || []).find((a) => a.sha256 === ref.file)?.course_id || null;
  return null;
}

// ---------------------------------------------------------------- store
async function annLoad(key) {
  if (annStore.has(key)) return annStore.get(key);
  const r = await api('/api/annotations/read', { key });
  const entry = { value: r.value, revision: r.revision };
  annStore.set(key, entry);
  return entry;
}
async function annSummariesLoad() {
  try { const r = await api('/api/annotations/list', {}); annSummaries = new Map(r.annotations.map((s) => [s.key, s])); } catch { /* the overview stays as it was */ }
  if (typeof orgFilesRedraw === 'function') orgFilesRedraw();
  if (typeof orgDrawAll === 'function') orgDrawAll();
}
// notes = mutate(copy of the notes); a conflict reads the record again and retries once.
async function annSave(key, ref, mutate) {
  for (let attempt = 0; attempt < 2; attempt++) {
    const entry = annStore.get(key) || { value: null, revision: null };
    const notes = mutate(JSON.parse(JSON.stringify(entry.value?.notes || [])));
    const value = notes.length ? annValue(entry.value?.ref || ref, annName(ref), annCourseOf(ref) || entry.value?.course_id, notes) : null;
    try {
      const r = await api('/api/annotations/write', { key, expected: entry.revision, value });
      annStore.set(key, { value: r.value, revision: r.revision });
      annDrawKey(key);
      annSummariesLoad();
      return true;
    } catch (e) {
      if (e.status !== 409 || attempt) return false;
      annStore.delete(key);
      await annLoad(key);
    }
  }
  return false;
}

// ---------------------------------------------------------------- the panel in a PDF view
// Called by pdfPanel (pdf_viewer.js) with the page stage (a wrapper around the page image);
// returns {element, draw, cleanup} or null for a reference without comments (no key).
// The image viewer (D133) passes ctx.media 'image' and ctx.rotation() (degrees).
function annMount(panel, t, ctx) {
  const media = ctx.media === 'image' ? 'image' : 'pdf', key = annKey(t.ref, media);
  if (!key) return null;
  const view = { key, media, t, ctx, element: node('section'), all: false, pending: null, picking: false, editing: null, message: '', text: '' };
  view.element.className = 'ann-notes';
  view.element.setAttribute('aria-label', aw('title'));
  view.pins = node('div');
  view.pins.className = 'ann-pins';
  ctx.stage.append(view.pins);
  const pick = (e) => {
    if (!view.picking) return;
    const box = ctx.image.getBoundingClientRect();
    if (!box.width || !box.height) return;
    const [fx, fy] = annUnrotate((e.clientX - box.left) / box.width, (e.clientY - box.top) / box.height, ctx.rotation ? ctx.rotation() : 0);
    view.pending = annPoint(fx, fy);
    view.picking = false;
    annDraw(view);
  };
  ctx.image.addEventListener('click', pick);
  view.draw = () => { if (annViews.has(view)) annDraw(view); };
  view.cleanup = () => {
    annViews.delete(view);
    ctx.image.removeEventListener('click', pick);
  };
  annViews.add(view);
  annLoad(key).then(view.draw).catch(() => { view.message = aw('loadFailed'); view.draw(); });
  annDraw(view);
  // Opened from a search result (slice 6, D131): go to the comment's page once the panel exists.
  const go = annGoto.get(key);
  if (go) { annGoto.delete(key); setTimeout(() => { if (annViews.has(view)) annGo(view, go.page, go.note); }, 0); }
  return view;
}
// T007 slice 6 (D131): open a PDF with comments at a page (a search result, the Navigator).
const annGoto = new Map(); // key -> {page, note} for a view not mounted yet
// The page the comments of a view are on: the PDF's page shown, or 1 for an image (D133).
function annPage(view) { return view.media === 'image' ? 1 : view.t.page; }
function annGo(view, page, note) {
  view.all = false;
  view.focusNote = view.found = note || null; // marked until another comment is opened
  if (view.media !== 'image' && page && page !== view.t.page) view.ctx.goto(page);
  annDraw(view);
}
function annOpenAt(s, page, note) {
  annGoto.set(s.key, { page, note });
  annOpen(s);
  const live = [...annViews].find((v) => v.key === s.key && v.element.isConnected);
  if (live && annGoto.has(s.key)) { annGoto.delete(s.key); annGo(live, page, note); }
}
function annDrawKey(key) {
  for (const v of [...annViews]) {
    if (!v.element.isConnected && !v.ctx.stage.isConnected) { annViews.delete(v); continue; }
    if (v.key === key) annDraw(v);
  }
}
function annDraw(view) {
  const entry = annStore.get(view.key), notes = entry?.value?.notes || [], page = annPage(view), image = view.media === 'image';
  // Pins over the page image (only while the page is shown).
  const pins = view.ctx.image.hidden ? [] : annPins(notes, page);
  const marks = pins.map((p) => {
    const m = button(String(p.n), () => { const li = view.element.querySelector(`[data-ann-note="${p.id}"]`); li?.scrollIntoView({ block: 'nearest' }); li?.focus(); });
    m.className = 'ann-pin';
    m.style.left = p.x / 100 + '%';
    m.style.top = p.y / 100 + '%';
    m.dataset.annPin = p.id;
    return m;
  });
  if (view.pending && !view.ctx.image.hidden) {
    const m = node('span', '＋');
    m.className = 'ann-pin ann-pending';
    m.style.left = view.pending.x / 100 + '%';
    m.style.top = view.pending.y / 100 + '%';
    marks.push(m);
  }
  view.pins.replaceChildren(...marks);
  view.ctx.stage.classList.toggle('ann-picking', view.picking);
  // The list.
  const head = node('div');
  head.className = 'ann-head';
  const title = node('strong', aw('title') + ' (' + notes.length + ')');
  head.append(title);
  if (!image) { // an image has one page: no page filter (D133)
    const mode = button(view.all ? aw('allPages') : aw('thisPage'), () => { view.all = !view.all; annDraw(view); });
    mode.setAttribute('aria-pressed', String(view.all));
    mode.dataset.annMode = '1';
    head.append(mode);
  }
  const list = node('ol');
  list.className = 'ann-list';
  const shown = annSorted(notes.filter((n) => view.all || n.page === page));
  const pinNo = new Map(annPins(notes, page).map((p) => [p.id, p.n]));
  for (const n of shown) list.append(annItem(view, n, pinNo.get(n.id)));
  const out = [head];
  if (!shown.length) { const p = node('p', image ? aw('imgNone') : view.all ? aw('noneAll') : aw('none')); p.className = 'ann-empty'; out.push(p); } else out.push(list);
  // The form for a new comment on this page.
  const form = node('form');
  form.className = 'ann-form';
  const area = node('textarea');
  const placeholder = image ? aw('imgPlaceholder') : aw('placeholder', { p: page });
  area.rows = 3; area.maxLength = 4000; area.value = view.text; area.placeholder = placeholder; area.setAttribute('aria-label', placeholder);
  area.dataset.annInput = '1';
  area.oninput = () => { view.text = area.value; };
  area.onkeydown = (e) => { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) { e.preventDefault(); add.click(); } };
  const point = button(aw('point'), (e) => { e.preventDefault(); view.picking = !view.picking; if (!view.picking) view.pending = null; annDraw(view); });
  point.type = 'button'; point.title = aw(image ? 'imgPointTitle' : 'pointTitle'); point.setAttribute('aria-pressed', String(view.picking || !!view.pending)); point.dataset.annPoint = '1';
  const add = button(image ? aw('imgAdd') : aw('add', { p: page }), async (e) => {
    e.preventDefault();
    const text = view.text.trim();
    if (!text) { area.focus(); return; }
    view.message = aw('busy'); annDrawStatus(view);
    const now = annNow(), note = { id: annNoteId(), page, x: view.pending?.x ?? null, y: view.pending?.y ?? null, text: text.slice(0, 4000), created: now, updated: now };
    if (await annSave(view.key, view.t.ref, (ns) => (ns.push(note), ns))) { view.text = ''; view.pending = null; view.picking = false; view.message = ''; annDraw(view); view.element.querySelector('[data-ann-input]')?.focus(); }
    else { view.message = aw('failed'); annDrawStatus(view); }
  });
  add.type = 'submit'; add.dataset.annAdd = '1';
  form.onsubmit = (e) => { e.preventDefault(); add.click(); };
  const hint = node('p', view.picking ? aw(image ? 'imgPointClick' : 'pointClick') : view.pending ? aw('pointSet', { x: Math.round(view.pending.x / 100), y: Math.round(view.pending.y / 100) }) : '');
  hint.className = 'ann-hint';
  const actions = node('div');
  actions.className = 'ann-actions';
  actions.append(point, add);
  form.append(area, hint, actions);
  const status = node('p', view.message);
  status.className = 'ann-status'; status.setAttribute('role', 'status');
  const privacy = node('p', aw('private'));
  privacy.className = 'ann-private';
  out.push(form, status, privacy);
  const focusInput = view.element.contains(view.element.ownerDocument.activeElement) && view.element.ownerDocument.activeElement?.dataset?.annInput;
  view.element.replaceChildren(...out);
  if (focusInput) area.focus();
  if (view.focusNote) { const li = view.element.querySelector(`[data-ann-note="${view.focusNote}"]`); if (li) { view.focusNote = null; li.scrollIntoView({ block: 'nearest' }); li.focus(); } }
}
function annDrawStatus(view) { const s = view.element.querySelector('.ann-status'); if (s) s.textContent = view.message; }
function annItem(view, n, pin) {
  const li = node('li');
  li.className = 'ann-item';
  li.dataset.annNote = n.id;
  li.tabIndex = -1;
  if (view.found === n.id) li.classList.add('ann-found');
  const meta = node('div');
  meta.className = 'ann-meta';
  if (view.media !== 'image') { // an image has no pages (D133)
    const go = button(aw('page', { p: n.page }), () => { if (n.page !== view.t.page) view.ctx.goto(n.page); });
    go.className = 'ann-page';
    meta.append(go);
  }
  if (pin) { const b = node('span', '📍' + pin); b.className = 'ann-pin-label'; meta.append(b); }
  if (view.editing === n.id) {
    const area = node('textarea');
    area.rows = 3; area.maxLength = 4000; area.value = n.text; area.dataset.annEdit = '1';
    const save = button(aw('save'), async () => {
      const text = area.value.trim();
      if (!text) return;
      if (await annSave(view.key, view.t.ref, (ns) => ns.map((x) => (x.id === n.id ? { ...x, text, updated: Math.max(x.created, annNow()) } : x)))) { view.editing = null; annDraw(view); }
      else { view.message = aw('failed'); annDrawStatus(view); }
    });
    const cancel = button(aw('cancel'), () => { view.editing = null; annDraw(view); });
    const row = node('div');
    row.className = 'ann-actions';
    row.append(save, cancel);
    li.append(meta, area, row);
    setTimeout(() => area.focus(), 0);
    return li;
  }
  const text = node('p', n.text);
  text.className = 'ann-text';
  const edit = button(aw('edit'), () => { view.editing = n.id; annDraw(view); });
  edit.title = aw('edit'); edit.setAttribute('aria-label', aw('edit') + (view.media === 'image' ? '' : ' ' + aw('page', { p: n.page })));
  const remove = button(aw('remove'), async () => {
    const before = n;
    if (await annSave(view.key, view.t.ref, (ns) => ns.filter((x) => x.id !== n.id)) && typeof orgToast === 'function') {
      orgToast(aw('removed'), () => annSave(view.key, view.t.ref, (ns) => (ns.some((x) => x.id === before.id) ? ns : [...ns, before])));
    }
  });
  remove.title = aw('removeTitle'); remove.setAttribute('aria-label', aw('removeTitle'));
  meta.append(edit, remove);
  li.append(meta, text);
  return li;
}

// ---------------------------------------------------------------- overview (Organize view)
function annOverview() {
  const list = [...annSummaries.values()];
  const out = [node('h3', aw('overviewAllH', { n: list.length }))];
  if (!list.length) { out.push(node('p', aw('overviewAllNone'))); return out; }
  for (const s of list) {
    const row = node('div');
    row.className = 'org-change';
    const info = node('div');
    info.className = 'org-info';
    const course = (typeof data !== 'undefined' ? data?.courses || [] : []).find((c) => c.id === (s.ref.path ? annCourseOf(s.ref) || s.course_id : s.course_id));
    info.append(node('span', s.name + (course ? ' · ' + course.title : '')),
      node('small', annMedia(s.key) === 'image' ? aw('imgComments', { n: s.count }) : aw('comments', { n: s.count, p: s.pages.join(', ') })));
    const acts = node('div');
    acts.className = 'org-actions';
    acts.append(button(aw('open'), () => annOpen(s)));
    row.append(info, acts);
    out.push(row);
  }
  return out;
}
// Opens the PDF or image of a summary; an exam file opens in the current snapshot when it is still there.
function annOpen(s) {
  let ref = s.ref;
  if (ref.path && typeof data !== 'undefined' && data?.snapshot) {
    const a = (data.artifactsRaw || data.artifacts || []).find((x) => x.blob === ref.blob && x.path === ref.path) || (data.artifactsRaw || data.artifacts || []).find((x) => x.blob === ref.blob);
    if (a) ref = { snapshot: data.snapshot, path: a.path, blob: a.blob };
  }
  const media = annMedia(s.key), tab = dockTabs().find((v) => v.kind === 'document' && annKey(v.ref, media) === s.key);
  if (tab) { tab.visible = true; dockActivate(dockGroupOf(tab.id).id, tab.id); return; }
  workspaceOpen('document', ref);
}
function annBadge(path) {
  const a = (typeof data !== 'undefined' ? data?.artifacts || [] : []).find((x) => x.path === path);
  const s = a ? annSummaries.get('pdf:' + a.blob) || annSummaries.get('img:' + a.blob) : null; // D133: images too
  return s ? aw('badge', { n: s.count }) : '';
}
