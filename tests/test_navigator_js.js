'use strict';
// Contract test of the local Navigator (web/navigator.js, R53) without a browser: which
// intent and which course a Greek or English request gets, ambiguity, the "this course"
// context, how-to guides before actions, the fallback, and that a change is only proposed.
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const read = (f) => fs.readFileSync(path.join(__dirname, '../web', f), 'utf8');
const C = (id, title, semesters) => ({ id: 'ntua-ece:course:' + id, title, titles: [title], semesters });
const courses = [C(1, 'Γραμμική Άλγεβρα', [1]), C(2, 'Σήματα και Συστήματα', [3]), C(3, 'Αγγλική Γλώσσα', [1]), C(4, 'Αγγλική Γλώσσα', [2]),
  C(5, 'Ηλεκτρομαγνητικά Πεδία Α', [4]), C(6, 'Ηλεκτρομαγνητικά Πεδία Β', [5]), C(7, 'Δυναμικά Ηλεκτρομαγνητικά Πεδία', [5]),
  C(8, 'Μαθηματική Ανάλυση (Συναρτήσεις μιας Μεταβλητής)', [1]), C(9, 'Θεωρία Πιθανοτήτων και Στατιστική', [3]),
  C(10, 'Εισαγωγή στον Αυτόματο Έλεγχο', [5]), C(11, 'Μηχανική Μάθηση', [7]), C(12, 'Προγραμματισμός Ηλεκτρονικών Υπολογιστών', [1]),
  C(13, 'Ηλεκτρονική I', [4]), C(14, 'Βιομηχανική Ηλεκτρονική', [5]), C(15, 'Μηχανική (Κινηματική - Δυναμική του Στερεού Σώματος)', [2])];
const data = { snapshot: 'a'.repeat(64), courses, exams: [
  { course_id: courses[1].id, year: 2024, period: 'feb', raw_period: 'Φεβρουάριος', date: '2024-02-10', observation_id: 'o1' },
  { course_id: courses[1].id, year: 2023, period: 'sep', raw_period: 'Σεπτέμβριος', date: '2023-09-01', observation_id: 'o2' }], folders: [],
  artifacts: [{ course_id: courses[1].id, year: 2024, path: 'signals/2024/feb/exam.pdf', blob: 'b'.repeat(40), artifact_id: 'a1' }] };
const tabs = [{ id: 'view-1', kind: 'home' }, { id: 'view-2', kind: 'course', course: courses[0].id }];
const calls = [];
const context = vm.createContext({ console, setInterval: () => 1, clearInterval() {}, lang: 'el', childNonce: null, connected: true, data,
  dockTabs: () => tabs, groups: [{ id: 'left', active: 'view-2' }], dockFocus: 'view-1', dockMounts: new Map(),
  workspaceOpen: (...a) => calls.push(['open', ...a]), dockOpen: (...a) => calls.push(['dockOpen', ...a]), dockResetPositions: () => calls.push(['reset']),
  settingsOpen: () => calls.push(['settings']), api: async () => ({ records: { note: [{ entity_id: 'n1', value: { text: 'Fourier σειρές: άσκηση 3 λυμένη' } }] } }),
  JSON, Math, Number, Set, Map, WeakMap, Object, Array, String, RegExp, Promise, URL, encodeURIComponent, structuredClone });
for (const f of ['settings.js', 'forum.js', 'navigator.js']) vm.runInContext(read(f), context);
const run = (code) => vm.runInContext(code, context);
let checks = 0;
const eq0 = (a, b) => { assert.equal(a, b); checks++; };
const ask = (q) => { context.__q = q; return JSON.parse(run('(()=>{const r=navigatorAnswer(__q);return JSON.stringify({intent:r.intent, courses:r.q.courses.map(x=>x.course.title), best:navBest(r.q).map(c=>c.title), year:r.q.year, text:r.answer.text, items:(r.answer.items||[]).map(i=>i.label), actions:(r.answer.actions||[]).map(a=>[a.label,a.change]), itemActions:(r.answer.items||[]).flatMap(i=>(i.actions||[]).map(a=>[a.label,a.change])), guide:r.answer.guide?.id, pending:!!r.answer.pending})})()')); };
const expect = (q, intent, check = () => true) => { const r = ask(q); assert.equal(r.intent, intent, q + ' -> ' + JSON.stringify(r)); assert.ok(check(r), q + ' -> ' + JSON.stringify(r)); checks++; return r; };

// Favourites: Greek with endings and without accents, English, "this course", removal.
let r = expect('Βάλε τη γραμμική άλγεβρα στα αγαπημένα', 'favorite_add', (x) => x.best.join() === 'Γραμμική Άλγεβρα');
assert.deepEqual(r.actions, [['Προσθήκη «Γραμμική Άλγεβρα» στα αγαπημένα', true]], 'a change is proposed, never run'); checks++;
assert.deepEqual(calls, [], 'answering runs nothing'); checks++;
expect('θελω τη γραμμικη αλγεβρα στα αγαπημενα μου', 'favorite_add', (x) => x.best.join() === 'Γραμμική Άλγεβρα');
run("lang='en'");
expect('Add linear algebra to my favourites', 'favorite_add', (x) => x.best.join() === 'Γραμμική Άλγεβρα');
run("lang='el'");
expect('θέλω αυτό το μάθημα στα αγαπημένα μου', 'favorite_add', (x) => x.best.join() === 'Γραμμική Άλγεβρα'); // the course on screen
run("settingsValue.course_list.favorites=['ntua-ece:course:1']");
expect('βγάλε τη γραμμική άλγεβρα από τα αγαπημένα', 'favorite_remove', (x) => x.actions[0][1] === true);
expect('βάλε τη γραμμική άλγεβρα στα αγαπημένα', 'favorite_add', (x) => x.text.includes('ήδη') && !x.actions.length);
expect('δείξε μου τα αγαπημένα μου', 'favorites', (x) => x.items.join() === 'Γραμμική Άλγεβρα' && x.actions[0][1] === true);
// Topics that are not in a title, in both languages.
expect('ιδιοτιμές πινάκων', 'course', (x) => x.courses[0] === 'Γραμμική Άλγεβρα');
expect('fourier', 'course', (x) => x.courses[0] === 'Σήματα και Συστήματα');
expect('νευρωνικά δίκτυα', 'course', (x) => x.courses[0] === 'Μηχανική Μάθηση');
expect('άνοιξε τα σήματα και συστήματα', 'course', (x) => x.actions.length === 1 && x.actions[0][1] === false);
// Ambiguity: ask which one instead of guessing.
expect('βάλε την αγγλική γλώσσα στα αγαπημένα', 'favorite_add', (x) => x.text === 'Ποιο εννοείς;' && x.items.length === 2);
expect('ηλεκτρομαγνητικά πεδία στα αγαπημένα', 'favorite_add', (x) => x.text === 'Ποιο εννοείς;' && x.items.length === 2);
// Exams and files with a year.
expect('παλιά θέματα σήματα και συστήματα 2024', 'exams', (x) => x.year === 2024 && x.items.length === 2 && x.items[1] === 'exam.pdf');
expect('θέματα σημάτων', 'exams', (x) => x.items.length === 3);
expect('αρχεία pdf για σήματα', 'files', (x) => x.items.join() === 'exam.pdf');
expect('θέματα γραμμικής άλγεβρας 2019', 'exams', (x) => x.text.includes('Δεν υπάρχουν'));
// How-to before actions; honest guide for an action that is not active yet.
expect('πώς ανεβάζω μια λύση;', 'howto', (x) => x.guide === 'upload');
expect('πώς βάζω ένα μάθημα στα αγαπημένα', 'howto', (x) => x.guide === 'favorites');
expect('How do I open a separate window?', 'howto', (x) => x.guide === 'windows');
// Windows, views, language, grouping, Forum.
expect('κλείσε όλα τα παράθυρα', 'close_windows', (x) => x.actions[0][1] === true);
expect('άνοιξε τα σήματα σε νέο παράθυρο', 'detach', (x) => x.actions[0][1] === true && x.best.join() === 'Σήματα και Συστήματα');
expect('άνοιξε τον planner', 'open_view', (x) => x.actions.length === 1);
expect('άνοιξε τα εισερχόμενα', 'open_view', (x) => x.actions.length === 1 && x.text.includes('Εισερχόμενα')); // R56
expect('open my downloads inbox', 'open_view', (x) => x.actions.length === 1);
expect('άλλαξε τη γλώσσα στα αγγλικά', 'language', (x) => x.actions[0][0].includes('English'));
expect('ομαδοποίησε τα μαθήματα ανά έτος σπουδών', 'group', (x) => x.actions[0][0].includes('έτος σπουδών'));
expect('ομαδοποίηση ανά εξάμηνο', 'group', (x) => x.actions[0][0].includes('εξάμηνο'));
eq0(run('settingsValue.forum.url'), 'https://shmmy.ntua.gr/forum/');
expect('συζητήσεις για σήματα στο forum', 'forum', (x) => x.itemActions.length === 2 && x.itemActions.every((a) => a[1] === false)); // the Forum itself and the Forum view
run("settingsValue.forum={url:'',search:'',courses:{}}");
expect('συζητήσεις για σήματα στο forum', 'forum', (x) => x.text.includes('Ρυθμίσεις'));
run("settingsValue.forum={url:'https://forum.example.org',search:'https://forum.example.org/search?q={q}',courses:{}}");
expect('συζητήσεις για σήματα στο forum', 'forum', (x) => x.itemActions.length === 1);
// Private notes: searched locally (the stub API), never sent elsewhere.
r = expect('ψάξε στις σημειώσεις μου για fourier', 'mine', (x) => x.pending);
// Unknown request: lexical fallback or suggestions, no invented answer.
expect('ζζζζ', 'fallback', (x) => x.text.length > 0);
run("lang='en'");
expect('hello, what can you do?', 'hello', (x) => x.text.startsWith('I can'));
assert.deepEqual(calls, [], 'no request ran an action by itself'); checks++;

(async () => {
  const a = JSON.parse(JSON.stringify(await run("navMine(navParse('ψάξε στις σημειώσεις μου για fourier'))")));
  assert.equal(a.items.length, 1); assert.ok(a.items[0].label.startsWith('Fourier')); checks++;
  const none = await run("navMine(navParse('σημειώσεις μου για laplace'))");
  assert.equal(none.items.length, 0); checks++;
  // T007 (D099): a new private solution draft for a course is proposed, created only on "Do it".
  run("lang='el'");
  const drafted = calls.length;
  let d = expect('νέο πρόχειρο λύσης για γραμμική άλγεβρα', 'doc_new', (x) => x.best.join() === 'Γραμμική Άλγεβρα');
  assert.deepEqual(d.actions, [['Νέο πρόχειρο λύσης (Markdown) για «Γραμμική Άλγεβρα»', true]]); checks++;
  expect('θέλω να γράψω λύση σε latex για τα σήματα', 'doc_new', (x) => x.actions[0][0] === 'Νέα λύση LaTeX για «Σήματα και Συστήματα»');
  expect('άνοιξε τα έγγραφα', 'open_view', (x) => x.text === 'Άνοιγμα: τα Έγγραφα');
  assert.notEqual(ask('παλιά θέματα σήματα 2024').intent, 'doc_new', 'finding past exams is not a new draft'); checks++;
  assert.equal(calls.length, drafted, 'answering created nothing'); checks++;
  // Size: answering at 2000 synthetic courses.
  context.data = { ...data, courses: Array.from({ length: 2000 }, (_, i) => C(1000 + i, (i % 2 ? 'Μάθημα ' : 'Course ') + i + ' Ανάλυση Συστημάτων', [1 + (i % 10)])).concat(courses) };
  run('data=globalThis.data');
  const times = [];
  for (const q of Array(40).fill(['Βάλε τη γραμμική άλγεβρα στα αγαπημένα', 'παλιά θέματα σήματα 2024', 'πώς ανεβάζω λύση', 'ιδιοτιμές']).flat()) {
    context.__q = q; const t0 = performance.now(); run('navigatorAnswer(__q)'); times.push(performance.now() - t0);
  }
  times.sort((a, b) => a - b);
  console.log(JSON.stringify({ navigator_answer: 2034, samples: times.length, p50_ms: +times[80].toFixed(3), p95_ms: +times[151].toFixed(3) }));
  console.log(`navigator JS contract: ${checks} checks passed`);
})().catch((e) => { console.error(e); process.exit(1); });
