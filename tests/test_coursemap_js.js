'use strict';
// Contract test of web/coursemap.js without a browser (T007 slice 4, D120): rows, filters,
// the map grid and its selection, greeklish search. Not browser or end-to-end acceptance.
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const web = (f) => fs.readFileSync(path.join(__dirname, '../web', f), 'utf8');
const context = vm.createContext({ console, lang: 'el', JSON, Math, Number, Set, Map, WeakMap, Object, Array, String, RegExp });
vm.runInContext(web('navigator.js'), context); // navTokens / navSkelOf (the Navigator's skeleton)
vm.runInContext(web('coursemap.js'), context);
const run = (code) => vm.runInContext(code, context);
let checks = 0;
const eq = (a, b, m) => { assert.deepEqual(JSON.parse(JSON.stringify(a)), b, m); checks++; };

// The rows are those of desmou/api/workspace.py (MAP_ROWS), in the same order.
const py = fs.readFileSync(path.join(__dirname, '../desmou/api/workspace.py'), 'utf8');
const flows = py.match(/FLOW_LETTERS = \(([^)]*)\)/)[1].match(/'([^']+)'/g).map((x) => x.slice(1, -1));
const rest = py.match(/MAP_ROWS = \('Κ',\) \+ FLOW_LETTERS \+ \(([^)]*)\)/)[1].match(/'([^']+)'/g).map((x) => x.slice(1, -1));
eq(run('CM_ROWS'), ['Κ', ...flows, ...rest], 'CM_ROWS = MAP_ROWS');

const courses = [
  { id: 'a', title: 'Γραμμική Άλγεβρα', titles: ['Γραμμική Άλγεβρα'], semesters: [1], map_row: 'Κ', codes: ['3.4.3001.1'] },
  { id: 'b', title: 'Μεταγλωττιστές', titles: ['Μεταγλωττιστές'], semesters: [8], map_row: 'Λ', taught: true },
  { id: 'c', title: 'Βάσεις Δεδομένων', titles: ['Βάσεις Δεδομένων'], semesters: [6], map_row: 'Λ' },
  { id: 'd', title: 'Επίδοση Συστημάτων', titles: ['Επίδοση Συστημάτων'], semesters: [8], map_row: 'Υ', taught: false },
  { id: 'e', title: 'Φιλοσοφία', titles: ['Φιλοσοφία'], semesters: [1, 8], map_row: 'Α' },
  { id: 'f', title: 'Αγγλική Γλώσσα', titles: ['Αγγλική Γλώσσα'], semesters: [1], map_row: 'Γ' },
  { id: 'g', title: 'Χωρίς εξάμηνο', titles: ['Χωρίς εξάμηνο'], semesters: [], map_row: 'zz' },
];
context.courses = courses;
const ctx = (extra = {}) => `({tokens: cmTokens(${JSON.stringify(extra.q || '')}), favorites: new Set(${JSON.stringify(extra.fav || [])}), material: new Map(${JSON.stringify(extra.material || [])})})`;
const filters = (f = {}) => `({years:new Set(${JSON.stringify(f.years || [])}),types:new Set(${JSON.stringify(f.types || [])}),sems:new Set(${JSON.stringify(f.sems || [])}),rows:new Set(${JSON.stringify(f.rows || [])}),fav:${!!f.fav},material:${!!f.material},taught:${!!f.taught}})`;
const pass = (f, x = {}) => run(`courses.filter(c => cmPasses(c, ${filters(f)}, ${ctx(x)}, false)).map(c => c.id)`);

// Rows, types, years.
eq(run(`courses.map(cmRowOf)`), ['Κ', 'Λ', 'Λ', 'Υ', 'Α', 'Γ', '?'], 'an unknown row is ?');
eq(run(`['Κ','Γ','Λ','Φ','Μ','Α','Ρ','?'].map(cmType)`), ['core', 'core', 'flow', 'flow', 'flow', 'humanities', 'other', 'other'], 'types of the Exam Atlas');
eq(run(`[1,2,3,8,9,10,0].map(cmYearOf)`), [1, 1, 2, 4, 5, 5, 0], 'year of study from the semester');
eq(run(`cmColumns(courses)`), [1, 2, 3, 4, 5, 6, 7, 8, 9, 0], 'columns 1–9 and 0 for no semester');
eq(run(`cmColumns([{semesters:[10]}])`), [1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 'a 10th semester gets a column');

// Filters (AND across groups, OR inside a group).
eq(pass({}), ['a', 'b', 'c', 'd', 'e', 'f', 'g'], 'no filter: every course');
eq(pass({ years: [4] }), ['b', 'd', 'e'], 'year 4 = semesters 7–8');
eq(pass({ types: ['core'] }), ['a', 'f'], 'core includes languages');
eq(pass({ types: ['humanities', 'other'] }), ['e', 'g'], 'types are OR');
eq(pass({ rows: ['Λ'], sems: [8] }), ['b'], 'row and semester are AND');
eq(pass({ sems: [1, 8] }), ['a', 'b', 'd', 'e', 'f'], 'semesters are OR');
eq(pass({ taught: true }), ['a', 'b', 'c', 'e', 'f', 'g'], 'taught hides only an explicit false');
eq(pass({ fav: true }, { fav: ['c', 'e'] }), ['c', 'e'], 'favourites');
eq(pass({ material: true }, { material: [['b', { material: true }]] }), ['b'], 'courses with exams or files');

// Search: Greek, accent-free, greeklish, word prefixes, codes.
eq(pass({}, { q: 'μεταγλ' }), ['b'], 'prefix');
eq(pass({}, { q: 'metaglot' }), ['b'], 'greeklish');
eq(pass({}, { q: 'vaseis dedomenon' }), ['c'], 'greeklish, two words');
eq(pass({}, { q: 'ΒΑΣΕΙΣ' }), ['c'], 'case and accents');
eq(pass({}, { q: 'αλγεβρα γραμμ' }), ['a'], 'any word order');
eq(pass({}, { q: '3001' }), ['a'], 'course code');
eq(pass({}, { q: 'σήματα' }), [], 'no match');
eq(run(`cmActive(${filters()}, '  ')`), false, 'nothing chosen');
eq(run(`cmActive(${filters({ fav: true })}, '')`), true, 'a filter is a choice');
eq(run(`cmActive(${filters()}, 'x')`), true, 'a search is a choice');

// The grid counts what the other filters keep; the map's own dimensions are left out.
const grid = (f, x) => run(`(() => { const g = cmGrid(courses, ${filters(f)}, ${ctx(x)}); return {rows: g.rows, cells: Object.fromEntries([...g.cells].map(([k, v]) => [k, v.map(c => c.id)]))}; })()`);
eq(grid({}), { rows: ['Κ', 'Υ', 'Λ', 'Α', 'Γ', '?'], cells: { 'Κ|1': ['a'], 'Λ|8': ['b'], 'Λ|6': ['c'], 'Υ|8': ['d'], 'Α|1': ['e'], 'Α|8': ['e'], 'Γ|1': ['f'], '?|0': ['g'] } }, 'grid of every course; a course in each of its semesters');
eq('Υ|8' in grid({ rows: ['Λ'], sems: [6], taught: true }).cells, false, 'the other filters apply to the counts');
eq(grid({ rows: ['Λ'], sems: [6] }).cells['Λ|8'], ['b'], 'row and semester choices do not empty the map');
eq(grid({ years: [1] }).rows, ['Κ', 'Υ', 'Λ', 'Α', 'Γ', '?'], 'rows stay while their cells are empty');

// Cell clicks.
const pick = (f, row, sem, add) => run(`(() => { const f = ${filters(f)}; cmPickCell(f, ${JSON.stringify(row)}, ${sem}, ${add}); return [[...f.rows], [...f.sems]]; })()`);
eq(pick({}, 'Λ', 8, false), [['Λ'], [8]], 'a cell selects its row and semester');
eq(pick({ rows: ['Λ'], sems: [8] }, 'Λ', 8, false), [[], []], 'the same cell again clears');
eq(pick({ rows: ['Λ'], sems: [8] }, 'Υ', 7, false), [['Υ'], [7]], 'another cell replaces');
eq(pick({ rows: ['Λ'], sems: [8] }, 'Υ', 7, true), [['Λ', 'Υ'], [8, 7]], 'Ctrl adds');
eq(run(`[cmSelected(${filters({ rows: ['Λ'] })}, 'Λ', 3), cmSelected(${filters({ rows: ['Λ'] })}, 'Υ', 3), cmSelected(${filters({ sems: [8] })}, 'Υ', 8), cmSelected(${filters()}, 'Λ', 8)]`),
  [true, false, true, false], 'selected cells: a whole row, a whole column, nothing while nothing is chosen');
eq(run('[0,1,2,3,5,6,9,10,40].map(cmLevel)'), [0, 1, 1, 2, 2, 3, 3, 4, 4], 'shade levels');

// Selection grouped by semester; a course under each chosen semester.
eq(run(`cmBySemester(courses.filter(c => ['b','d','e'].includes(c.id)), ${filters({ sems: [8] })}).map(g => [g.sem, g.courses.map(c => c.id)])`), [[8, ['d', 'b', 'e']]], 'by semester, rows in map order');
eq(run(`cmBySemester([courses[4], courses[6]], ${filters()}).map(g => [g.sem, g.courses.map(c => c.id)])`), [[1, ['e']], [8, ['e']], [0, ['g']]], 'no semester last');

// Row names: Flow Map names from the snapshot, the reviewed copy as fallback, own rows.
eq(run(`[cmRowName('Λ', {'Λ': 'Από το snapshot'}), cmRowName('Λ', {}), cmRowName('Κ'), cmRowName('Γ'), cmRowName('?')]`),
  ['Από το snapshot', 'Λογισμικό Η/Υ', 'Κορμός', 'Ξένες γλώσσες', 'Χωρίς κατηγορία'], 'row names');
context.lang = 'en';
eq(run(`[cmRowName('Κ'), cmw('cell', {row: 'Λ', sem: 8, n: 3})]`), ['Core', 'Λ · semester 8: 3 courses'], 'English labels');

// U1 (D272): the favourites chip counts the favourites the catalogue holds (an old id is not counted);
// the left list is the home of its stars; no course button keeps a «★ » prefix (the star is beside it).
eq(run(`[cmFavoriteCount(courses, []), cmFavoriteCount(courses, ['a', 'c', 'gone']), cmFavoriteCount([], ['a'])]`), [0, 2, 0], 'favourites counted');
context.lang = 'el';
eq(run(`[cmw('favN', {n: 3}), cmw('fav')]`), ['★ Αγαπημένα · 3', '★ Αγαπημένα'], 'the chip in full');
context.lang = 'en';
const prefix = /'★ '\s*\+|\?\s*'★ '/;
assert.ok(!prefix.test(web('coursemap.js')) && !prefix.test(web('settings.js')), 'no ★ prefix on a course button'); checks++;
assert.ok(prefix.test("(fav?'★ ':'')") && prefix.test("(fav ? '★ ' : '')"), 'the check would see the old prefix'); checks++;
assert.ok(/target\.dataset\.starHome/.test(web('coursemap.js')) && /panel\.dataset\.starHome/.test(web('coursemap.js')), 'the list and the large map keep their stars\' focus'); checks++;

// No innerHTML or eval in the script.
assert.ok(!/innerHTML|outerHTML|insertAdjacentHTML|\beval\(|new Function/.test(web('coursemap.js')), 'no HTML strings or eval'); checks++;
console.log(JSON.stringify({ test_coursemap_js: 'passed', checks }));
