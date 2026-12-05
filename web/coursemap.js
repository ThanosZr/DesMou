'use strict';
// T007 slice 4 (USER D111(b), D120–D121): the courses of the left panel organized like the
// Exam Atlas tool, with a course map (rows × semesters, as in the Flow Map) as the primary
// view and the list as a secondary one. Rows come from the catalogue projection
// (`map_row`, desmou/api/workspace.py): Κ core, the ten flows, the groups Φ Μ Ρ, Α
// humanities, Γ foreign languages, ? without a category. The filters are one shared session
// state for the left panel and the large map view (kind `coursemap`); only the choice
// map/list is a private setting (course_list.view). Nothing here calls the network.
const CM_ROWS = ['Κ', 'Υ', 'Λ', 'Η', 'Δ', 'Τ', 'Σ', 'Ζ', 'Ε', 'Ο', 'Ι', 'Φ', 'Μ', 'Ρ', 'Α', 'Γ', '?']; // = MAP_ROWS
const CM_TYPE_OF = { 'Κ': 'core', 'Γ': 'core', 'Α': 'humanities', 'Ρ': 'other', '?': 'other' }; // the rest: flow
const CM_TYPES = ['core', 'flow', 'humanities', 'other'];
const CM_YEARS = [1, 2, 3, 4, 5];
const cmWords = {
  en: {
    map: 'Map', list: 'List', large: '⤢ Large map', largeTitle: 'Open the course map in a view of its own', title: 'Course map',
    year: 'Year', yearN: '{n}', semester: 'Semester', type: 'Type', flow: 'Row', show: 'Show',
    core: 'Core', flowT: 'Flow', humanities: 'Humanities', other: 'Other', humanitiesShort: 'Hum.',
    fav: '★ Favourites', favN: '★ Favourites · {n}', favTitle: 'Only your favourite courses', favEmpty: 'No favourites yet: mark one with ☆ beside a course', material: 'With exams or files', materialShort: 'Material', taught: 'Taught this year', taughtShort: 'Taught', clear: '✕ Clear', total: '{n} courses',
    hint: 'Choose a cell, a row or a semester on the map, or a filter above. Search lists matching courses.',
    favs: '★ Your favourites', none: 'No course matches', semN: '{n}th semester', semNone: 'No semester',
    cell: '{row} · semester {sem}: {n} courses', rowTitle: 'Row {row}: {name}', colTitle: 'Semester {sem}',
    rowK: 'Core', rowG: 'Foreign languages', rowQ: 'Without a category', rowA: 'Humanities',
    grid: 'Course map: rows by flow or category, columns by semester', unresolved: 'identity not resolved',
    notTaught: 'not taught this year', listNote: 'Grouping and “Show” of the list: ⚙ Settings.',
    legend: 'Each row is a flow or category, each column a semester. Click a cell, row or semester to filter; Ctrl+click adds.',
    source_atlas: 'row from the Exam Atlas', source_guide: 'row from the study guide',
  },
  el: {
    map: 'Χάρτης', list: 'Λίστα', large: '⤢ Μεγάλος χάρτης', largeTitle: 'Άνοιγμα του χάρτη μαθημάτων σε δική του προβολή', title: 'Χάρτης μαθημάτων',
    year: 'Έτος', yearN: '{n}ο', semester: 'Εξάμηνο', type: 'Τύπος', flow: 'Γραμμή', show: 'Εμφάνιση',
    core: 'Κορμός', flowT: 'Ροή', humanities: 'Ανθρωπιστικό', other: 'Λοιπό', humanitiesShort: 'Ανθρ.',
    fav: '★ Αγαπημένα', favN: '★ Αγαπημένα · {n}', favTitle: 'Μόνο τα αγαπημένα σου μαθήματα', favEmpty: 'Κανένα αγαπημένο ακόμα: σημείωσε ένα με το ☆ δίπλα σε ένα μάθημα', material: 'Με θέματα ή αρχεία', materialShort: 'Υλικό', taught: 'Διδάσκεται φέτος', taughtShort: 'Διδάσκεται', clear: '✕ Καθαρισμός', total: '{n} μαθήματα',
    hint: 'Διάλεξε κελί, γραμμή ή εξάμηνο στον χάρτη ή ένα φίλτρο πάνω. Η αναζήτηση δείχνει τα μαθήματα που ταιριάζουν.',
    favs: '★ Τα αγαπημένα σου', none: 'Κανένα μάθημα δεν ταιριάζει', semN: '{n}ο εξάμηνο', semNone: 'Χωρίς εξάμηνο',
    cell: '{row} · {sem}ο εξάμηνο: {n} μαθήματα', rowTitle: 'Γραμμή {row}: {name}', colTitle: '{sem}ο εξάμηνο',
    rowK: 'Κορμός', rowG: 'Ξένες γλώσσες', rowQ: 'Χωρίς κατηγορία', rowA: 'Ανθρωπιστικά',
    grid: 'Χάρτης μαθημάτων: γραμμές ανά ροή ή κατηγορία, στήλες ανά εξάμηνο', unresolved: 'ανεπίλυτη ταυτότητα',
    notTaught: 'δεν διδάσκεται φέτος', listNote: 'Ομαδοποίηση και «Εμφάνιση» της λίστας: ⚙ Ρυθμίσεις.',
    legend: 'Κάθε γραμμή είναι μια ροή ή κατηγορία, κάθε στήλη ένα εξάμηνο. Κλικ σε κελί, γραμμή ή εξάμηνο φιλτράρει· Ctrl+κλικ προσθέτει.',
    source_atlas: 'γραμμή από το Exam Atlas', source_guide: 'γραμμή από τον οδηγό σπουδών',
  },
};
const cmw = (k, vars) => {
  let s = cmWords[typeof lang === 'string' && lang === 'el' ? 'el' : 'en'][k] || k;
  for (const [a, b] of Object.entries(vars || {})) s = s.replaceAll('{' + a + '}', String(b));
  return s;
};
const cmState = { years: new Set(), types: new Set(), sems: new Set(), rows: new Set(), fav: false, material: false, taught: false };
const cmPanels = new Set();
let cmViewLocal = null, cmFocusKey = null, cmMoreOpen = false; // cmMoreOpen: D3c's «⋯ Φίλτρα»

// ---------------------------------------------------------------- pure helpers
function cmType(row) { return CM_TYPE_OF[row] || 'flow'; }
function cmRowOf(c) { return CM_ROWS.includes(c?.map_row) ? c.map_row : '?'; }
function cmSems(c) { const s = (c.semesters || []).filter(Number.isInteger); return s.length ? s : [0]; } // 0 = no semester
function cmYearOf(sem) { return sem ? Math.min(5, Math.ceil(sem / 2)) : 0; }
function cmRowName(row, flows) {
  if (row === 'Κ') return cmw('rowK');
  if (row === 'Γ') return cmw('rowG');
  if (row === '?') return cmw('rowQ');
  if (row === 'Α') return cmw('rowA');
  return flows?.[row] || (typeof NAV_FLOW_NAMES === 'object' && NAV_FLOW_NAMES[row]) || row;
}
function cmTokens(q) { return typeof navTokens === 'function' ? navTokens(q) : String(q || '').toLowerCase().split(/\s+/).filter(Boolean); }
// Every query word must start a word of one of the course's titles (or its code), in Greek,
// accent-free Greek or greeklish (the Navigator's skeleton).
function cmQueryMatch(c, tokens) {
  if (!tokens.length) return true;
  const words = [];
  for (const t of [...(c.titles || [c.title]), ...(c.codes || [])]) words.push(...cmTokens(t));
  const skel = typeof navSkelOf === 'function' ? navSkelOf : (w) => w;
  return tokens.every((q) => words.some((w) => w.startsWith(q) || (q.length >= 3 && skel(w).startsWith(skel(q)))));
}
// filters: the state above; ctx: {tokens, favorites:Set, material:Map}. `skipMap` leaves out
// the map's own dimensions (rows, semesters), so the map can count what the other filters keep.
function cmPasses(c, f, ctx, skipMap) {
  const row = cmRowOf(c), sems = cmSems(c);
  if (!cmQueryMatch(c, ctx.tokens)) return false;
  if (f.years.size && !sems.some((s) => f.years.has(cmYearOf(s)))) return false;
  if (f.types.size && !f.types.has(cmType(row))) return false;
  if (f.fav && !ctx.favorites.has(c.id)) return false;
  if (f.material && !ctx.material.get(c.id)?.material) return false;
  if (f.taught && c.taught === false) return false;
  if (skipMap) return true;
  if (f.rows.size && !f.rows.has(row)) return false;
  if (f.sems.size && !sems.some((s) => f.sems.has(s))) return false;
  return true;
}
function cmActive(f, query) {
  return !!(f.years.size || f.types.size || f.sems.size || f.rows.size || f.fav || f.material || f.taught || cmTokens(query).length);
}
// The semesters shown as columns: 1–9 always, then any other semester of the data and 0.
function cmColumns(courses) {
  const extra = new Set();
  for (const c of courses) for (const s of cmSems(c)) if (s < 1 || s > 9) extra.add(s);
  return [1, 2, 3, 4, 5, 6, 7, 8, 9, ...[...extra].filter((s) => s > 9).sort((a, b) => a - b), ...(extra.has(0) ? [0] : [])];
}
// {rows, columns, cells: Map("row|sem" -> courses)} of the courses that pass the other filters.
function cmGrid(courses, f, ctx) {
  const cells = new Map(), present = new Set();
  for (const c of courses) {
    const row = cmRowOf(c);
    present.add(row);
    if (!cmPasses(c, f, ctx, true)) continue;
    for (const s of cmSems(c)) {
      const k = row + '|' + s;
      let list = cells.get(k);
      if (!list) cells.set(k, (list = []));
      if (list.at(-1) !== c) list.push(c);
    }
  }
  return { rows: CM_ROWS.filter((r) => present.has(r)), columns: cmColumns(courses), cells };
}
// A cell click: replace the map selection by this cell (or clear it if it is the only one);
// with `add` (Ctrl/⌘/Shift), add its row and semester to the selection.
function cmPickCell(f, row, sem, add) {
  if (add) { f.rows.add(row); f.sems.add(sem); return; }
  const only = f.rows.size === 1 && f.rows.has(row) && f.sems.size === 1 && f.sems.has(sem);
  f.rows.clear(); f.sems.clear();
  if (!only) { f.rows.add(row); f.sems.add(sem); }
}
function cmSelected(f, row, sem) {
  if (!f.rows.size && !f.sems.size) return false;
  return (!f.rows.size || f.rows.has(row)) && (!f.sems.size || f.sems.has(sem));
}
function cmLevel(n) { return n <= 0 ? 0 : n <= 2 ? 1 : n <= 5 ? 2 : n <= 9 ? 3 : 4; }
// Courses of the selection grouped by semester (a course appears under each selected one).
function cmBySemester(courses, f) {
  const groups = new Map();
  for (const c of courses) for (const s of cmSems(c)) {
    if (f.sems.size && !f.sems.has(s)) continue;
    let g = groups.get(s);
    if (!g) groups.set(s, (g = []));
    g.push(c);
  }
  const order = [...groups.keys()].sort((a, b) => (a || 99) - (b || 99));
  return order.map((s) => ({ sem: s, courses: groups.get(s).sort((a, b) => CM_ROWS.indexOf(cmRowOf(a)) - CM_ROWS.indexOf(cmRowOf(b)) || a.title.localeCompare(b.title, 'el')) }));
}

// ---------------------------------------------------------------- state
function cmView() { return cmViewLocal || settingsValue?.course_list?.view || 'map'; }
function cmContext() {
  return {
    tokens: cmTokens($('query')?.value || ''),
    favorites: new Set(settingsValue?.course_list?.favorites || []),
    material: cmState.material && typeof settingsCourseIndex === 'function' ? settingsCourseIndex(data) : new Map(),
  };
}
function cmChanged() { browse(); cmDrawPanels(); }
async function cmSetView(v) {
  if (cmView() === v) return;
  cmViewLocal = v;
  browse();
  if (typeof settingsLoaded !== 'undefined' && settingsLoaded) {
    const next = settingsCopy();
    next.course_list.view = v;
    if (await settingsSave(next)) cmViewLocal = null;
  }
}
function cmClear() {
  for (const k of ['years', 'types', 'sems', 'rows']) cmState[k].clear();
  cmState.fav = cmState.material = cmState.taught = false;
  if ($('query')) $('query').value = '';
  cmChanged();
}

// ---------------------------------------------------------------- left panel
// Called by browse() (app.js); returns the number of distinct courses listed.
function cmBrowse() {
  const target = $('courses');
  if (!target) return 0;
  target.dataset.starHome = ''; // U1: a star's focus stays in this list when it is redrawn
  cmHead();
  const all = data?.courses || [], ctx = cmContext(), view = cmView();
  if (typeof shellNew === 'function' && shellNew()) { // D3c (USER D318): the mockup's sidebar «Μαθήματα» in «Νέα»
    cmFilters($('cm-filters'), true);
    return shellCourses(target, all, ctx);
  }
  cmFilters($('cm-filters'), view === 'list');
  const map = $('cm-map');
  if (view === 'list') {
    if (map) { map.hidden = true; map.replaceChildren(); }
    const rows = all.filter((c) => cmPasses(c, cmState, ctx, false));
    const shown = settingsCourseList(target, rows, (c) => workspaceOpen('course', c.id));
    const note = node('p', cmw('listNote'));
    note.className = 'cm-note';
    target.prepend(note);
    return shown;
  }
  if (map) {
    map.hidden = false;
    cmCompactMap(map, all, ctx);
  }
  return cmMapList(target, all, ctx);
}
function cmHead() {
  const head = $('cm-head');
  if (!head) return;
  const view = cmView();
  if (!head.firstChild) {
    const toggle = node('div');
    toggle.className = 'cm-toggle';
    toggle.setAttribute('role', 'group');
    const m = button('', () => cmSetView('map')), l = button('', () => cmSetView('list'));
    m.id = 'cm-view-map'; l.id = 'cm-view-list';
    toggle.append(m, l);
    const big = button('', () => workspaceOpen('coursemap'));
    big.id = 'cm-large';
    head.append(toggle, big);
  }
  $('cm-view-map').textContent = '▦ ' + cmw('map');
  $('cm-view-list').textContent = '☰ ' + cmw('list');
  $('cm-view-map').setAttribute('aria-pressed', String(view === 'map'));
  $('cm-view-list').setAttribute('aria-pressed', String(view === 'list'));
  $('cm-head').querySelector('.cm-toggle').setAttribute('aria-label', cmw('title'));
  $('cm-large').textContent = cmw('large');
  $('cm-large').title = cmw('largeTitle');
}
function cmPill(label, on, toggle, title) {
  const b = button(label, toggle);
  b.className = 'cm-pill';
  b.setAttribute('aria-pressed', String(!!on));
  if (title) b.title = title;
  return b;
}
function cmToggleSet(set, v) { if (set.has(v)) set.delete(v); else set.add(v); cmChanged(); }
// Pill rows like the Exam Atlas: year of study, type, (semester and row where no map shows
// them), show; a clear button while anything is chosen.
function cmFilters(target, withAxes, compact = target?.id === 'cm-filters') {
  if (!target) return;
  const f = cmState, rows = [];
  const short = (k, s) => (compact && s ? cmw(s) : cmw(k));
  // U1 (D272): «★ Favourites» first and in full, so «only favourites» is one click.
  const favN = cmFavoriteCount(data?.courses || [], settingsValue?.course_list?.favorites || []);
  const favChip = cmPill(favN ? cmw('favN', { n: favN }) : cmw('fav'), f.fav, () => { f.fav = !f.fav; cmChanged(); }, cmw(favN ? 'favTitle' : 'favEmpty'));
  favChip.classList.add('cm-fav-chip');
  if (compact) favChip.id = 'cm-fav';
  rows.push(favChip);
  const group = (label, pills) => {
    const g = node('div');
    g.className = 'cm-group';
    const t = node('span', label);
    t.className = 'cm-group-title';
    g.append(t, ...pills);
    rows.push(g);
  };
  group(cmw('year'), CM_YEARS.map((y) => cmPill(cmw('yearN', { n: y }), f.years.has(y), () => cmToggleSet(f.years, y))));
  group(cmw('type'), CM_TYPES.map((t) => {
    const key = t === 'flow' ? 'flowT' : t, p = cmPill(short(key, t === 'humanities' ? 'humanitiesShort' : null), f.types.has(t), () => cmToggleSet(f.types, t), cmw(key));
    p.classList.add('cm-t-' + t);
    return p;
  }));
  if (withAxes) {
    group(cmw('semester'), [1, 2, 3, 4, 5, 6, 7, 8, 9].map((s) => cmPill(String(s), f.sems.has(s), () => cmToggleSet(f.sems, s))));
    const present = new Set((data?.courses || []).map(cmRowOf));
    group(cmw('flow'), CM_ROWS.filter((r) => present.has(r)).map((r) => cmPill(r, f.rows.has(r), () => cmToggleSet(f.rows, r), cmRowName(r, data?.flows))));
  }
  if (compact && typeof shellNew === 'function' && shellNew()) {
    // D3c (USER D318): as drawn, «★ Αγαπημένα · n», «Με θέματα», «Διδάσκεται φέτος» as chips; year, type, semester
    // and row under «⋯ Φίλτρα» (open while any of them is chosen).
    const material = cmPill(shw('withExams'), f.material, () => { f.material = !f.material; cmChanged(); }, shw('withExamsTitle'));
    const taught = cmPill(cmw('taught'), f.taught, () => { f.taught = !f.taught; cmChanged(); }, cmw('taught'));
    material.id = 'cm-material'; taught.id = 'cm-taught';
    const groups = rows.splice(1), box = node('div');
    box.id = 'cm-more';
    box.className = 'cm-more';
    box.append(...groups);
    const chosen = !!(f.years.size || f.types.size || f.sems.size || f.rows.size);
    box.hidden = !(cmMoreOpen || chosen);
    const more = button(shw('moreFilters') + (chosen ? ' · ' + (f.years.size + f.types.size + f.sems.size + f.rows.size) : ''), () => { cmMoreOpen = box.hidden; box.hidden = !box.hidden; more.setAttribute('aria-expanded', String(!box.hidden)); });
    more.id = 'cm-more-toggle';
    more.className = 'cm-pill cm-more-toggle';
    more.title = shw('moreFiltersTitle');
    more.setAttribute('aria-expanded', String(!box.hidden));
    more.setAttribute('aria-controls', 'cm-more');
    rows.push(material, taught, more, box);
    if (cmActive(f, $('query')?.value || '')) {
      const clear = button(cmw('clear'), cmClear);
      clear.className = 'cm-clear';
      clear.id = 'cm-clear';
      rows.push(clear);
    }
    target.replaceChildren(...rows);
    return;
  }
  group(cmw('show'), [
    cmPill(short('material', 'materialShort'), f.material, () => { f.material = !f.material; cmChanged(); }, cmw('material')),
    cmPill(short('taught', 'taughtShort'), f.taught, () => { f.taught = !f.taught; cmChanged(); }, cmw('taught')),
  ]);
  if (cmActive(f, $('query')?.value || '')) {
    const clear = button(cmw('clear'), cmClear);
    clear.className = 'cm-clear';
    clear.id = target.id === 'cm-filters' ? 'cm-clear' : '';
    rows.push(clear);
  }
  target.replaceChildren(...rows);
}
// The compact map: a grid of buttons (row headers, semester headers, cells with counts).
// One roving tab stop; the arrow keys move, Home/End go to the row ends.
function cmCompactMap(target, courses, ctx) {
  const f = cmState, grid = cmGrid(courses, f, ctx), flows = data?.flows;
  const table = node('table');
  table.className = 'cm-grid';
  table.setAttribute('role', 'grid');
  table.setAttribute('aria-label', cmw('grid'));
  const head = node('tr'), corner = node('th');
  corner.className = 'cm-corner';
  head.append(corner);
  for (const s of grid.columns) {
    const th = node('th');
    th.scope = 'col';
    const b = button(s ? String(s) : '?', () => cmToggleSet(f.sems, s));
    b.className = 'cm-col';
    b.title = s ? cmw('colTitle', { sem: s }) : cmw('semNone');
    b.setAttribute('aria-pressed', String(f.sems.has(s)));
    b.dataset.cmKey = 'h|' + s;
    th.append(b);
    head.append(th);
  }
  const thead = node('thead');
  thead.append(head);
  const tbody = node('tbody');
  for (const r of grid.rows) {
    const tr = node('tr'), th = node('th');
    th.scope = 'row';
    const b = button(r, () => cmToggleSet(f.rows, r));
    b.className = 'cm-row cm-t-' + cmType(r);
    b.title = cmw('rowTitle', { row: r, name: cmRowName(r, flows) });
    b.setAttribute('aria-pressed', String(f.rows.has(r)));
    b.dataset.cmKey = r + '|h';
    th.append(b);
    tr.append(th);
    for (const s of grid.columns) {
      const td = node('td'), list = grid.cells.get(r + '|' + s) || [];
      td.setAttribute('role', 'gridcell');
      const n = list.length, cell = button(n ? String(n) : '·', (e) => cmCellClick(r, s, e));
      cell.className = `cm-cell cm-t-${cmType(r)} cm-l${cmLevel(n)}`;
      cell.dataset.cmKey = r + '|' + s;
      cell.dataset.cmRow = r;
      cell.dataset.cmSem = String(s);
      if (!n) cell.classList.add('cm-empty');
      cell.setAttribute('aria-pressed', String(cmSelected(f, r, s)));
      const names = list.slice(0, 8).map((c) => c.title).join(' · ') + (n > 8 ? ' …' : '');
      cell.title = cmw('cell', { row: r, sem: s || '?', n }) + (n ? '\n' + names : '');
      cell.setAttribute('aria-label', cmw('cell', { row: cmRowName(r, flows), sem: s || '?', n }));
      td.append(cell);
      tr.append(td);
    }
    tbody.append(tr);
  }
  table.append(thead, tbody);
  const doc = target.ownerDocument, hadFocus = target.contains(doc.activeElement) && doc.activeElement !== doc.body;
  const keep = cmRoving(table);
  target.replaceChildren(table);
  if (hadFocus && keep) keep.focus();
}
function cmCellClick(r, s, e) {
  cmFocusKey = r + '|' + s;
  cmPickCell(cmState, r, s, !!(e && (e.ctrlKey || e.metaKey || e.shiftKey)));
  cmChanged();
}
function cmRoving(table) {
  const buttons = [...table.querySelectorAll('button')];
  if (!buttons.length) return null;
  const keep = buttons.find((b) => b.dataset.cmKey === cmFocusKey) || buttons.find((b) => b.classList.contains('cm-cell') && !b.classList.contains('cm-empty')) || buttons[0];
  for (const b of buttons) b.tabIndex = b === keep ? 0 : -1;
  table.addEventListener('focusin', (e) => {
    if (e.target.tagName !== 'BUTTON') return;
    for (const b of buttons) b.tabIndex = b === e.target ? 0 : -1;
    cmFocusKey = e.target.dataset.cmKey;
  });
  table.addEventListener('keydown', (e) => {
    const b = e.target.closest?.('button');
    if (!b || !['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown', 'Home', 'End'].includes(e.key)) return;
    const rows = [...table.rows].map((tr) => [...tr.querySelectorAll('button')]);
    const y = rows.findIndex((r) => r.includes(b)), x = rows[y].indexOf(b);
    const width = (row) => rows[row].length, offset = (row) => (row === 0 ? 1 : 0); // the header row has no corner button
    let ny = y, nx = x + offset(y);
    if (e.key === 'ArrowLeft') nx--;
    else if (e.key === 'ArrowRight') nx++;
    else if (e.key === 'ArrowUp') ny--;
    else if (e.key === 'ArrowDown') ny++;
    else if (e.key === 'Home') nx = offset(y);
    else nx = width(y) - 1 + offset(y);
    ny = Math.max(0, Math.min(rows.length - 1, ny));
    nx = Math.max(offset(ny), Math.min(width(ny) - 1 + offset(ny), nx));
    const next = rows[ny][nx - offset(ny)];
    if (next) { e.preventDefault(); next.focus(); }
  });
  return keep;
}
function cmCourseButton(c, open) {
  const row = cmRowOf(c);
  const b = button(c.title + (c.unresolved ? ' · ?' : ''), () => open(c));
  b.className = 'cm-course';
  b.dataset.cmCourse = c.id;
  const badge = node('span', row);
  badge.className = 'cm-badge cm-t-' + cmType(row);
  b.append(badge);
  const notes = [cmRowName(row, data?.flows)];
  if (c.map_source === 'atlas' || c.map_source === 'guide') notes.push(cmw('source_' + c.map_source));
  if (c.unresolved) notes.push(cmw('unresolved'));
  if (c.taught === false) { notes.push(cmw('notTaught')); b.classList.add('cm-not-taught'); }
  b.title = notes.join(' · ');
  return b;
}
// U1 (D272): the course's button with its star beside it (settings.js), wherever a course is listed.
function cmCourseItem(c, open, extra) {
  const b = cmCourseButton(c, open);
  return typeof settingsCourseRow === 'function' ? settingsCourseRow(c, b, extra) : b;
}
// How many favourites the catalogue holds (a favourite no longer in it is not counted).
function cmFavoriteCount(courses, favorites) {
  const set = new Set(favorites);
  return courses.reduce((n, c) => n + (set.has(c.id) ? 1 : 0), 0);
}
// The courses under the compact map: the selection grouped by semester, or a hint and the
// favourites while nothing is chosen.
function cmMapList(target, all, ctx) {
  const f = cmState, out = [];
  const open = (c) => workspaceOpen('course', c.id);
  if (!cmActive(f, $('query')?.value || '')) {
    const hint = node('p', cmw('hint'));
    hint.className = 'cm-note';
    out.push(hint);
    const favs = all.filter((c) => ctx.favorites.has(c.id));
    if (favs.length) {
      const h = node('h3', cmw('favs'));
      h.className = 'course-group';
      out.push(h, ...favs.map((c) => cmCourseItem(c, open)));
    }
    target.replaceChildren(...out);
    return null; // nothing chosen: the caller shows the total
  }
  const rows = all.filter((c) => cmPasses(c, f, ctx, false));
  if (!rows.length) out.push(node('p', cmw('none')));
  for (const g of cmBySemester(rows, f)) {
    const h = node('h3', g.sem ? cmw('semN', { n: g.sem }) : cmw('semNone'));
    h.className = 'course-group';
    out.push(h, ...g.courses.map((c) => cmCourseItem(c, open)));
  }
  target.replaceChildren(...out);
  return rows.length;
}
function cmLabels() { cmHead(); }

// ---------------------------------------------------------------- large map view
function coursemapPanel(panel) {
  cmPanels.add(panel);
  panel.classList.add('cm-panel');
  cmDraw(panel);
}
function cmDrawPanels() {
  for (const p of [...cmPanels]) {
    if (!p.isConnected) { cmPanels.delete(p); continue; }
    cmDraw(p);
  }
}
function cmDraw(panel) {
  const f = cmState, all = data?.courses || [], ctx = cmContext(), grid = cmGrid(all, f, ctx), flows = data?.flows;
  const head = node('div');
  head.className = 'cm-big-head';
  head.append(node('h2', cmw('title')));
  const filters = node('div');
  filters.className = 'cm-filters cm-big-filters';
  filters.id = '';
  cmFilters(filters, false);
  const legend = node('p', cmw('legend'));
  legend.className = 'cm-note';
  const table = node('table');
  table.className = 'cm-big';
  const tr = node('tr'), corner = node('th');
  tr.append(corner);
  for (const s of grid.columns) {
    const th = node('th');
    th.scope = 'col';
    const b = button(s ? cmw('semN', { n: s }) : cmw('semNone'), () => cmToggleSet(f.sems, s));
    b.className = 'cm-col';
    b.setAttribute('aria-pressed', String(f.sems.has(s)));
    th.append(b);
    tr.append(th);
  }
  const thead = node('thead');
  thead.append(tr);
  const tbody = node('tbody');
  const open = (c) => workspaceOpen('course', c.id);
  for (const r of grid.rows) {
    const row = node('tr'), th = node('th');
    th.scope = 'row';
    const b = button('', () => cmToggleSet(f.rows, r));
    b.className = 'cm-row cm-t-' + cmType(r);
    b.setAttribute('aria-pressed', String(f.rows.has(r)));
    const letter = node('strong', r), name = node('span', cmRowName(r, flows));
    b.append(letter, name);
    th.append(b);
    row.append(th);
    for (const s of grid.columns) {
      const td = node('td'), list = grid.cells.get(r + '|' + s) || [];
      td.className = 'cm-big-cell' + (cmSelected(f, r, s) ? ' cm-on' : '');
      td.dataset.cmRow = r;
      td.dataset.cmSem = String(s);
      for (const c of list.sort((a, b) => a.title.localeCompare(b.title, 'el'))) {
        const chip = cmCourseItem(c, open, 'cm-chip-row');
        (chip.querySelector?.('[data-cm-course]') || chip).classList.add('cm-chip');
        td.append(chip);
      }
      row.append(td);
    }
    tbody.append(row);
  }
  table.append(thead, tbody);
  const wrap = node('div');
  wrap.className = 'cm-big-wrap';
  wrap.append(table);
  panel.dataset.starHome = '';
  panel.replaceChildren(head, filters, legend, wrap);
}
