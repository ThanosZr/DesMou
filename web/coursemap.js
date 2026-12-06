'use strict';
// T007 slice 4 (USER D111(b), D120–D121): the courses of the left panel organized like the
// Exam Atlas tool, with a course map (rows × semesters, as in the Flow Map) as the primary
// view. Rows come from the catalogue projection
// (`map_row`, desmou/api/workspace.py): Κ core, the ten flows, the groups Φ Μ Ρ, Α
// humanities, Γ foreign languages, ? without a category. The filters are one shared session
// state for the left panel and the large map view (kind `coursemap`). D346: the left panel is the shell's list (shell.js);
// the map is the large view only (the toggle between a compact map and a list is gone). Nothing here calls the network.
const CM_ROWS = ['Κ', 'Υ', 'Λ', 'Η', 'Δ', 'Τ', 'Σ', 'Ζ', 'Ε', 'Ο', 'Ι', 'Φ', 'Μ', 'Ρ', 'Α', 'Γ', '?']; // = MAP_ROWS
const CM_TYPE_OF = { 'Κ': 'core', 'Γ': 'core', 'Α': 'humanities', 'Ρ': 'other', '?': 'other' }; // the rest: flow
const CM_TYPES = ['core', 'flow', 'humanities', 'other'];
const CM_YEARS = [1, 2, 3, 4, 5];
const cmWords = {
  en: {
    large: '⤢ Large map', largeTitle: 'Open the course map in a view of its own', title: 'Course map',
    year: 'Year', yearN: '{n}', semester: 'Semester', type: 'Type', flow: 'Row', show: 'Show',
    core: 'Core', flowT: 'Flow', humanities: 'Humanities', other: 'Other', humanitiesShort: 'Hum.',
    fav: '★ Favourites', favN: '★ Favourites · {n}', favTitle: 'Only your favourite courses', favEmpty: 'No favourites yet: mark one with ☆ beside a course', material: 'With exams or files', materialShort: 'Material', taught: 'Taught this year', taughtShort: 'Taught', clear: '✕ Clear', total: '{n} courses',
    none: 'No course matches', semN: '{nth} semester', semNone: 'No semester',
    rowK: 'Core', rowG: 'Foreign languages', rowQ: 'Without a category', rowA: 'Humanities',
    unresolved: 'identity not resolved',
    notTaught: 'not taught this year', listNote: 'Grouping and “Show” of the list: ⚙ Settings.',
    legend: 'Each row is a flow or category, each column a semester. Click a row or a semester to filter; click a course to open it.',
    source_atlas: 'row from the Exam Atlas', source_guide: 'row from the study guide',
  },
  el: {
    large: '⤢ Μεγάλος χάρτης', largeTitle: 'Άνοιγμα του χάρτη μαθημάτων σε δική του προβολή', title: 'Χάρτης μαθημάτων',
    year: 'Έτος', yearN: '{n}ο', semester: 'Εξάμηνο', type: 'Τύπος', flow: 'Γραμμή', show: 'Εμφάνιση',
    core: 'Κορμός', flowT: 'Ροή', humanities: 'Ανθρωπιστικό', other: 'Λοιπό', humanitiesShort: 'Ανθρ.',
    fav: '★ Αγαπημένα', favN: '★ Αγαπημένα · {n}', favTitle: 'Μόνο τα αγαπημένα σου μαθήματα', favEmpty: 'Κανένα αγαπημένο ακόμα: σημείωσε ένα με το ☆ δίπλα σε ένα μάθημα', material: 'Με θέματα ή αρχεία', materialShort: 'Υλικό', taught: 'Διδάσκεται φέτος', taughtShort: 'Διδάσκεται', clear: '✕ Καθαρισμός', total: '{n} μαθήματα',
    none: 'Κανένα μάθημα δεν ταιριάζει', semN: '{n}ο εξάμηνο', semNone: 'Χωρίς εξάμηνο',
    rowK: 'Κορμός', rowG: 'Ξένες γλώσσες', rowQ: 'Χωρίς κατηγορία', rowA: 'Ανθρωπιστικά',
    unresolved: 'ανεπίλυτη ταυτότητα',
    notTaught: 'δεν διδάσκεται φέτος', listNote: 'Ομαδοποίηση και «Εμφάνιση» της λίστας: ⚙ Ρυθμίσεις.',
    legend: 'Κάθε γραμμή είναι μια ροή ή κατηγορία, κάθε στήλη ένα εξάμηνο. Κλικ σε γραμμή ή εξάμηνο φιλτράρει· κλικ σε μάθημα το ανοίγει.',
    source_atlas: 'γραμμή από το Exam Atlas', source_guide: 'γραμμή από τον οδηγό σπουδών',
  },
};
// D353: English ordinals (1st, 2nd, 3rd, 4th … 11th, 12th, 13th, 21st): «{nth}» follows «{n}» in every phrase that takes a number.
const cmOrdinal = (n) => { const k = Math.abs(Number(n)) % 100, d = k % 10; return n + (k > 10 && k < 14 ? 'th' : d === 1 ? 'st' : d === 2 ? 'nd' : d === 3 ? 'rd' : 'th'); };
const cmw = (k, vars) => {
  let s = cmWords[typeof lang === 'string' && lang === 'el' ? 'el' : 'en'][k] || k;
  if (vars && vars.n !== undefined) vars = { nth: cmOrdinal(vars.n), ...vars };
  for (const [a, b] of Object.entries(vars || {})) s = s.replaceAll('{' + a + '}', String(b));
  return s;
};
const cmState = { years: new Set(), types: new Set(), sems: new Set(), rows: new Set(), fav: false, material: false, taught: false };
const cmPanels = new Set();
let cmMoreOpen = false; // cmMoreOpen: D3c's «⋯ Φίλτρα»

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
function cmSelected(f, row, sem) {
  if (!f.rows.size && !f.sems.size) return false;
  return (!f.rows.size || f.rows.has(row)) && (!f.sems.size || f.sems.has(sem));
}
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

function cmContext() {
  return {
    tokens: cmTokens($('query')?.value || ''),
    favorites: new Set(settingsValue?.course_list?.favorites || []),
    material: cmState.material && typeof settingsCourseIndex === 'function' ? settingsCourseIndex(data) : new Map(),
  };
}
function cmChanged() { browse(); cmDrawPanels(); }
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
  // D3c (USER D318), D346: the sidebar «Μαθήματα» of the shell is the only list (the map and the list of the old sidebar are gone;
  // the map of every course is the view «Χάρτης μαθημάτων», drawn by cmDraw).
  cmFilters($('cm-filters'), true);
  return shellCourses(target, data?.courses || [], cmContext());
}
function cmHead() {
  const head = $('cm-head');
  if (!head) return;
  if (!head.firstChild) {
    const big = button('', () => workspaceOpen('coursemap'));
    big.id = 'cm-large';
    head.append(big);
  }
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
  if (compact) {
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
function cmFavoriteCount(courses, favorites) {
  const set = new Set(favorites);
  return courses.reduce((n, c) => n + (set.has(c.id) ? 1 : 0), 0);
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
