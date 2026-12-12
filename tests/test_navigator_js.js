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
  settingsOpen: () => calls.push(['settings']), api: async (p, b) => { apiCalls.push([p, b]); return (routes[p] || routes['/api/planner'])(b); },
  JSON, Math, Number, Set, Map, WeakMap, Object, Array, String, RegExp, Promise, URL, encodeURIComponent, structuredClone });
// T007 slice 2: the local API the new intents read (documents, Inbox, search); never an action.
const apiCalls = [], DOC = 'doc-' + 'a'.repeat(32), PDFSHA = 'c'.repeat(64);
const routes = {
  '/api/planner': () => ({ records: { note: [{ entity_id: 'n1', value: { text: 'Fourier σειρές: άσκηση 3 λυμένη' } }] } }),
  '/api/documents': () => ({ documents: [{ id: DOC, revision: 'r1', title: 'Σήματα — Θέμα 2', format: 'markdown', course_id: courses[1].id, year: '2024', period: 'feb', problem: 'Θέμα 2', statement: null, updated: 2 },
    { id: 'doc-' + 'b'.repeat(32), revision: 'r2', title: 'Γραμμική — Θέμα 1', format: 'latex', course_id: courses[0].id, year: '', period: '', problem: '', statement: { sha256: PDFSHA, name: 'Θέματα.pdf' }, updated: 1 }] }),
  '/api/inbox': () => ({ entries: [{ name: 'Θέματα Φεβ 2024.pdf', size: 2048, sha256: PDFSHA, media: 'pdf', warning: null, state: 'ready' },
    { name: 'σχήμα.png', size: 512, sha256: 'd'.repeat(64), media: 'image', warning: null, state: 'ready' }, { name: 'σημειώσεις.md', size: 30, sha256: 'e'.repeat(64), media: 'text', warning: null, state: 'ready' }] }),
  '/api/search': (b) => b.q === 'furier' ? { query: ['furier'], mode: 'and', results: [], suggestions: [{ from: 'furier', to: 'fourier', score: 0.92 }], corrected: 'fourier' }
    : { query: b.q.split(' '), mode: 'and', results: [{ kind: 'document', scope: 'private', title: 'Σήματα — Θέμα 2', detail: 'main.md', ref: { id: DOC, path: 'main.md' }, line: 7, snippet: 'Ο μετασχηματισμός Fourier.', marks: [[18, 25]], why: ['fourier'] },
      { kind: 'course', scope: 'public', title: courses[1].title, detail: '3', ref: { id: courses[1].id }, why: ['fourier'] }], suggestions: [], corrected: null },
};
for (const f of ['settings.js', 'forum.js', 'navigator.js', 'inbox.js', 'docs.js', 'file_viewer.js']) vm.runInContext(read(f), context);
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
expect('άνοιξε τον χάρτη μαθημάτων', 'open_view', (x) => x.text === 'Άνοιγμα: τον χάρτη μαθημάτων'); // T007 slice 4
assert.equal(ask('άνοιξε τον χάρτη μαθημάτων').actions.length, 1); checks++;
expect('άνοιξε τους φακέλους μαθημάτων', 'open_view', (x) => x.text === 'Άνοιγμα: την Οργάνωση');
expect('open my downloads inbox', 'open_view', (x) => x.actions.length === 1);
expect('άλλαξε τη γλώσσα στα αγγλικά', 'language', (x) => x.actions[0][0].includes('English'));
expect('ομαδοποίησε τα μαθήματα ανά έτος σπουδών', 'group', (x) => x.actions[0][0].includes('έτος σπουδών'));
expect('ομαδοποίηση ανά εξάμηνο', 'group', (x) => x.actions[0][0].includes('εξάμηνο'));
eq0(run('settingsValue.forum.url'), 'https://shmmy.ntua.gr/forum/');
expect('συζητήσεις για σήματα στο forum', 'forum', (x) => x.itemActions.length === 1 && x.itemActions[0][0].includes('Σήματα')); // D426: the course's board on the Forum by default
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
expect('open the ΣΗΜΜΥ discord', 'discord', (x) => x.actions.length === 1 && x.actions[0][1] === false); // D180: opens on the click only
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
  // T007 slice 2 (D106): the normalization shared with desmou/search (one table for both).
  const table = JSON.parse(fs.readFileSync(path.join(__dirname, '../fixtures/search_normalization.json'), 'utf8'));
  for (const row of table.rows) {
    context.__t = row.text;
    assert.equal(run('navNorm(__t)'), row.norm, row.text);
    for (const w of row.words) {
      context.__w = w.word;
      assert.deepEqual(JSON.parse(run('JSON.stringify([navLatin(__w),navLatinVariants(__w),navStem(__w)])')), [w.latin, w.variants, w.stem], row.text + ' / ' + w.word);
    }
    checks++;
  }
  // Greeklish: the same intents and courses as in Greek script.
  expect('vale ti grammiki algevra sta agapimena', 'favorite_add', (x) => x.best.join() === 'Γραμμική Άλγεβρα');
  expect('palia themata simata kai systimata 2024', 'exams', (x) => x.best.join() === 'Σήματα και Συστήματα' && x.year === 2024);
  expect('neo proxeiro lysis gia grammiki algebra', 'doc_new', (x) => x.best.join() === 'Γραμμική Άλγεβρα');
  expect('mhxanikh mathish', 'course', (x) => x.courses[0] === 'Μηχανική Μάθηση');
  expect('pithanotites kai statistiki', 'course', (x) => x.courses[0] === 'Θεωρία Πιθανοτήτων και Στατιστική');
  expect('Add linear algebra to my favourites', 'favorite_add', (x) => x.best.join() === 'Γραμμική Άλγεβρα'); // English unchanged
  // Your documents, the Inbox, a statement, compile, search: proposals only.
  const pending = async (q) => { context.__q = q; const a = await run('navigatorAnswer(__q).answer.pending'); return JSON.parse(JSON.stringify({ ...a, items: (a.items || []).map((i) => ({ label: i.label, detail: i.detail, snippet: i.snippet, actions: (i.actions || []).map((x) => [x.label, x.change]) })), actions: (a.actions || []).map((x) => [x.label, x.change]) })); };
  const before = calls.length;
  expect('οι λύσεις μου', 'docs_mine', (x) => x.pending);
  let p = await pending('οι λύσεις μου');
  assert.deepEqual(p.items.map((i) => i.label), ['Σήματα — Θέμα 2', 'Γραμμική — Θέμα 1']); checks++;
  assert.deepEqual(p.items[1].actions, [['Άνοιγμα', false], ['Εκφώνηση', false]]); checks++;
  p = await pending('τα έγγραφά μου για τα σήματα');
  assert.deepEqual(p.items.map((i) => i.label), ['Σήματα — Θέμα 2']); checks++;
  expect('τι κατέβασα;', 'inbox_list', (x) => x.pending);
  p = await pending('τι κατέβασα;');
  assert.deepEqual(p.items.map((i) => i.label), ['Θέματα Φεβ 2024.pdf', 'σχήμα.png', 'σημειώσεις.md']); checks++;
  assert.deepEqual(p.items[0].actions, [['Προεπισκόπηση', false], ['⧉ Νέο παράθυρο', false]]); checks++; // a viewer, also in a new window
  assert.deepEqual(p.items[2].actions, [['Προεπισκόπηση', false], ['⧉ Νέο παράθυρο', false], ['Νέα λύση Markdown από αυτό το αρχείο', true]]); checks++;
  p = await pending('τι κατέβασα για τα σήματα');
  assert.ok(p.items[0].actions.some((a) => a[0] === 'Επισύναψη στο «Σήματα και Συστήματα»' && a[1] === true)); checks++;
  expect('άνοιξε τα εισερχόμενα', 'open_view'); // unchanged
  expect('βάλε το τελευταίο pdf ως εκφώνηση', 'statement', (x) => x.pending);
  p = await pending('βάλε το τελευταίο pdf ως εκφώνηση');
  assert.equal(p.text, 'Άνοιξε πρώτα μια λύση (ή πες μου ποια) και ρώτα ξανά.'); checks++;
  p = await pending('εκφώνηση για τη λύση της γραμμικής άλγεβρας από τα εισερχόμενα');
  assert.equal(p.text, 'Ποιο PDF είναι η εκφώνηση της «Γραμμική — Θέμα 1»;'); checks++;
  assert.deepEqual(p.actions, [['Ορισμός του «Θέματα Φεβ 2024.pdf» ως εκφώνησης της «Γραμμική — Θέμα 1»', true]]); checks++;
  p = await pending('άνοιξε την εκφώνηση της γραμμικής άλγεβρας');
  assert.deepEqual(p.actions, [['Άνοιγμα της εκφώνησης της «Γραμμική — Θέμα 1»', false]]); checks++;
  expect('μεταγλώττισε', 'compile', (x) => x.text === 'Άνοιξε πρώτα μια λύση LaTeX.');
  run("docsEditors.set('doc-" + 'b'.repeat(32) + "',{id:'doc-" + 'b'.repeat(32) + "',meta:{title:'Γραμμική — Θέμα 1',format:'latex'}})");
  tabs.push({ id: 'view-9', kind: 'editor', ref: 'doc-' + 'b'.repeat(32) });
  expect('μεταγλώττισε', 'compile', (x) => x.actions[0][0] === 'Μεταγλώττιση «Γραμμική — Θέμα 1»' && x.actions[0][1] === true);
  p = await pending('βάλε το τελευταίο pdf ως εκφώνηση');
  assert.equal(p.text, 'Ποιο PDF είναι η εκφώνηση της «Γραμμική — Θέμα 1»;'); checks++; // the editor on screen
  tabs.pop();
  expect('ψάξε fourier στις λύσεις μου', 'search', (x) => x.pending);
  p = await pending('ψάξε fourier στις λύσεις μου');
  assert.deepEqual(JSON.parse(JSON.stringify(apiCalls.at(-1))), ['/api/search', { q: 'fourier', scopes: ['private'], kinds: ['document'], limit: 12 }]); checks++;
  assert.deepEqual([p.items[0].snippet, p.items[0].actions], ['Ο μετασχηματισμός Fourier.', [['Άνοιγμα', false]]]); checks++;
  assert.ok(p.items[0].detail.includes('γραμμή 7') && p.items[0].detail.includes('δικό σου')); checks++;
  p = await pending('βρες furier');
  assert.deepEqual(p.chips, [{ label: 'Μήπως εννοείς «fourier»;', ask: 'βρες fourier' }]); checks++;
  expect('ψάξε στις σημειώσεις μου για fourier', 'mine'); // the planner search stays
  expect('πώς ορίζω την εκφώνηση μιας λύσης;', 'howto', (x) => x.guide === 'statement');
  expect('πώς ψάχνω μέσα στις λύσεις μου;', 'howto', (x) => x.guide === 'search');
  p = await pending('ζζζζ');
  assert.ok(p.text.length > 0); checks++;
  assert.equal(calls.length, before, 'answering and searching ran nothing'); checks++;
  // T007 slice 2 (D108): courses by semester, year, flow (ροή), category; flows; upcoming exams.
  const F = (id, title, sem, flows, extra = {}) => ({ ...C(id, title, [sem]), flows, category: null, taught: true, ...extra });
  context.__more = [F(40, 'Μεταγλωττιστές', 8, ['Λ']), F(41, 'Υπολογισιμότητα και Πολυπλοκότητα', 8, ['Λ'], { taught: false }), F(42, 'Βάσεις Δεδομένων', 6, ['Λ']),
    F(43, 'Τεχνητή Νοημοσύνη', 6, ['Λ']), F(44, 'Κρυπτογραφία', 9, ['Λ']), F(45, 'Ρομποτική', 8, ['Σ']), F(46, 'Ηλεκτρολογικό Σχέδιο', 7, ['Κ'], { category: 'required' })];
  run(`data=Object.assign({},data,{courses:data.courses.map(c=>c.title==='Γραμμική Άλγεβρα'||c.title.startsWith('Μαθηματική Ανάλυση')?{...c,category:'required',flows:[]}:{...c,flows:[]}).concat(__more),
    flows:{'Λ':'Λογισμικό Η/Υ','Σ':'Σήματα, Έλεγχος και Ρομποτική','Κ':'Κορμός 6ου–7ου εξαμήνου'},exams:data.exams.concat([{course_id:'${courses[1].id}',year:2099,period:'feb',raw_period:'Φεβρουάριος',date:'2099-02-10',time:'09:00',observation_id:'o9'}])})`);
  const titles = (x) => x.items.join('|');
  expect('ροή Λ 8ο', 'courses_list', (x) => titles(x) === 'Μεταγλωττιστές|Υπολογισιμότητα και Πολυπλοκότητα' && x.text.startsWith('8ο εξάμηνο · ροή Λ (Λογισμικό Η/Υ): 2'));
  expect('ροη λ 8ου εξαμηνου', 'courses_list', (x) => titles(x) === 'Μεταγλωττιστές|Υπολογισιμότητα και Πολυπλοκότητα');
  expect('roh L 8o', 'courses_list', (x) => titles(x) === 'Μεταγλωττιστές|Υπολογισιμότητα και Πολυπλοκότητα');
  expect('μαθήματα λογισμικού 6ου εξαμήνου', 'courses_list', (x) => titles(x) === 'Βάσεις Δεδομένων|Τεχνητή Νοημοσύνη');
  expect('όγδοο εξάμηνο ροή σ', 'courses_list', (x) => titles(x) === 'Ρομποτική');
  expect('ροή Λ 5ο', 'courses_list', (x) => x.items.length === 0 && x.text.includes('Η ροή Λ έχει μαθήματα στα εξάμηνα 6, 8, 9'));
  expect('υποχρεωτικά μαθήματα 1ου εξαμήνου', 'courses_list', (x) => titles(x) === 'Γραμμική Άλγεβρα|Μαθηματική Ανάλυση (Συναρτήσεις μιας Μεταβλητής)');
  expect('μαθήματα 4ου έτους', 'courses_list', (x) => x.items.includes('Μηχανική Μάθηση') && x.items.includes('Μεταγλωττιστές') && !x.items.includes('Βάσεις Δεδομένων'));
  expect('ποια μαθήματα της ροής Λ δεν διδάσκονται', 'courses_list', (x) => titles(x) === 'Υπολογισιμότητα και Πολυπλοκότητα');
  expect('κορμός 7ου εξαμήνου', 'courses_list', (x) => titles(x).includes('Ηλεκτρολογικό Σχέδιο'));
  run("lang='en'");
  expect('flow L 9th semester', 'courses_list', (x) => titles(x) === 'Κρυπτογραφία');
  expect('software courses of the 6th semester', 'courses_list', (x) => titles(x) === 'Βάσεις Δεδομένων|Τεχνητή Νοημοσύνη');
  run("lang='el'");
  expect('ποιες ροές υπάρχουν;', 'flows_list', (x) => x.items.length === 3 && x.items[0].startsWith('Λ · Λογισμικό'));
  expect('πότε δίνω σήματα;', 'upcoming_exams', (x) => x.items.join() === '2099-02-10 09:00');
  expect('επόμενες εξετάσεις', 'upcoming_exams', (x) => x.items[0] === '2099-02-10 09:00');
  expect('θέματα 8ου εξαμήνου', 'courses_list', (x) => x.items.includes('Μεταγλωττιστές'));
  expect('ομαδοποίηση ανά εξάμηνο', 'group'); // unchanged
  expect('Βάλε τη γραμμική άλγεβρα στα αγαπημένα', 'favorite_add'); // unchanged
  expect('θέμα 2', 'fallback'); // a bare number is not a semester
  // T007 slice 6 (D131): the person's names and places of exam files, comments on PDFs.
  const LIN = courses[0].id, SIGNALS = courses[1].id, KEY = 'pdf:' + 'e'.repeat(40);
  context.orgName = (a) => a.org?.name || a.path.split('/').at(-1); // organize.js (not loaded here)
  const opened = [];
  context.annOpenAt = (s, page, note) => opened.push([s.key, s.ref.path, page, note]);
  run(`data.artifacts=data.artifacts.concat([{course_id:'${LIN}',year:2025,period:'resit',raw_period:'ΕΠΑΝ',path:'signals/2024/ΚΑΝ/scan.pdf',blob:'${'e'.repeat(40)}',artifact_id:'a2',
    org:{changed:['name','course_id','year','period'],stale:false,name:'Σήματα Φεβ.pdf',from:{course_id:'${SIGNALS}',year:2024,raw_period:'ΚΑΝ',name:'scan.pdf'}}}])`);
  const search = routes['/api/search'];
  routes['/api/search'] = (b) => b.kinds?.includes('comment')
    ? { query: [b.q], mode: 'and', suggestions: [], corrected: null, results: [{ kind: 'comment', scope: 'private', title: 'Σήματα Φεβ.pdf', detail: 'Γραμμική Άλγεβρα',
      ref: { key: KEY, note: '0'.repeat(15) + '1', page: 2, pdf: { snapshot: 'a'.repeat(64), path: 'signals/2024/ΚΑΝ/scan.pdf', blob: 'e'.repeat(40) }, name: 'Σήματα Φεβ.pdf', course_id: LIN },
      snippet: 'Εδώ η συνέλιξη θέλει προσοχή', marks: [[4, 12]], line: 1, why: ['συνελιξη'] }] }
    : b.q.includes('φεβ') ? { query: [b.q], mode: 'and', suggestions: [], corrected: null, results: [{ kind: 'artifact', scope: 'public', title: 'Σήματα Φεβ.pdf', detail: 'Γραμμική Άλγεβρα · ΕΠΑΝ · 2025',
      ref: { course_id: LIN, path: 'signals/2024/ΚΑΝ/scan.pdf', blob: 'e'.repeat(40), snapshot: 'a'.repeat(64), id: 'a2', year: 2025, period: 'resit',
        org: { changed: ['name', 'course_id'], stale: true, from: { name: 'scan.pdf', course_id: SIGNALS, year: 2024, period: 'ΚΑΝ' } } }, why: ['φεβ'] }] } : search(b);
  routes['/api/annotations/list'] = () => ({ annotations: [{ key: KEY, name: 'scan.pdf', course_id: SIGNALS, ref: { snapshot: 'b'.repeat(64), path: 'signals/2024/ΚΑΝ/scan.pdf', blob: 'e'.repeat(40) },
    count: 2, pages: [2, 3], updated: 9 }] });
  expect('ψάξε σήματα φεβ', 'search', (x) => x.pending);
  p = await pending('ψάξε σήματα φεβ');
  assert.equal(p.items[0].label, 'Σήματα Φεβ.pdf'); checks++;
  assert.ok(p.items[0].detail.includes('το μετακίνησες από «Σήματα και Συστήματα»') && p.items[0].detail.includes('δικό σου όνομα (στο αποθετήριο: scan.pdf)')
    && p.items[0].detail.includes('το αρχείο άλλαξε στο αποθετήριο από τότε'), p.items[0].detail); checks++;
  assert.deepEqual(p.items[0].actions.map((a) => a[0]), ['Προεπισκόπηση', '⧉ Νέο παράθυρο', 'Εμφάνιση στο μάθημα']); checks++;
  context.__q = 'ψάξε σήματα φεβ';
  let live = await run('navigatorAnswer(__q).answer.pending');
  const n = calls.length;
  live.items[0].actions[2].run();
  assert.deepEqual(JSON.parse(JSON.stringify(calls.slice(n))), [['dockOpen', 'course', LIN, { year: '2025', period: 'resit' }]], 'the course at the file\'s place'); checks++;
  expect('ψάξε συνέλιξη στα σχόλιά μου', 'search', (x) => x.pending);
  p = await pending('ψάξε συνέλιξη στα σχόλιά μου');
  assert.deepEqual(JSON.parse(JSON.stringify(apiCalls.at(-1))), ['/api/search', { q: 'συνελιξη', scopes: ['private'], kinds: ['comment'], limit: 12 }]); checks++;
  assert.ok(p.items[0].detail.startsWith('σχόλιο σε PDF · σελίδα 2 · Γραμμική Άλγεβρα') && p.items[0].snippet.includes('συνέλιξη'), p.items[0].detail); checks++;
  assert.deepEqual(p.items[0].actions, [['Άνοιγμα στη σελίδα 2', false]]); checks++;
  context.__q = 'ψάξε συνέλιξη στα σχόλιά μου';
  live = await run('navigatorAnswer(__q).answer.pending');
  live.items[0].actions[0].run();
  assert.deepEqual(opened.at(-1), [KEY, 'signals/2024/ΚΑΝ/scan.pdf', 2, '0'.repeat(15) + '1']); checks++;
  expect('τα σχόλιά μου', 'comments_mine', (x) => x.pending);
  p = await pending('τα σχόλιά μου');
  assert.deepEqual([p.items[0].label, p.items[0].detail, p.items[0].actions], ['Σήματα Φεβ.pdf', 'Γραμμική Άλγεβρα · 2 σχόλια · σελίδες 2, 3', [['Άνοιγμα στη σελίδα 2', false]]]); checks++;
  p = await pending('σχόλια ηλεκτρονική');
  assert.equal(p.items.length, 0); checks++;
  // T007 slice 7 (D133): a comment on a scanned exam image: no page, "Άνοιγμα".
  const IMG = 'img:' + 'f'.repeat(40), gif = { snapshot: 'a'.repeat(64), path: 'signals/2004/ΚΑΝ/scan.gif', blob: 'f'.repeat(40) };
  const commentSearch = routes['/api/search'], comments = routes['/api/annotations/list'];
  routes['/api/search'] = (b) => b.kinds?.includes('comment') && b.q.includes('markov')
    ? { query: [b.q], mode: 'and', suggestions: [], corrected: null, results: [{ kind: 'comment', scope: 'private', title: 'scan.gif', detail: 'Σήματα και Συστήματα',
      ref: { key: IMG, note: '0'.repeat(15) + '7', page: 1, pdf: gif, media: 'image', name: 'scan.gif', course_id: SIGNALS }, snippet: 'αλυσίδα Markov', marks: [], line: 1, why: ['markov'] }] }
    : commentSearch(b);
  p = await pending('ψάξε markov στα σχόλιά μου');
  assert.ok(p.items[0].detail.startsWith('σχόλιο σε εικόνα · Σήματα και Συστήματα') && !p.items[0].detail.includes('σελίδα'), p.items[0].detail); checks++;
  assert.deepEqual(p.items[0].actions, [['Άνοιγμα', false]]); checks++;
  context.__q = 'ψάξε markov στα σχόλιά μου';
  live = await run('navigatorAnswer(__q).answer.pending');
  live.items[0].actions[0].run();
  assert.deepEqual(opened.at(-1), [IMG, 'signals/2004/ΚΑΝ/scan.gif', 1, '0'.repeat(15) + '7']); checks++;
  routes['/api/annotations/list'] = () => ({ annotations: [{ key: IMG, media: 'image', name: 'scan.gif', course_id: SIGNALS, ref: gif, count: 3, pages: [1], updated: 10 },
    ...comments().annotations] });
  p = await pending('τα σχόλιά μου');
  assert.deepEqual([p.text, p.items[0].label, p.items[0].detail, p.items[0].actions], ['Τα σχόλιά σου σε PDF και εικόνες:', 'scan.gif', 'Σήματα και Συστήματα · 3 σχόλια · εικόνα', [['Άνοιγμα', false]]]); checks++;
  assert.equal(p.items[1].detail, 'Γραμμική Άλγεβρα · 2 σχόλια · σελίδες 2, 3'); checks++;
  routes['/api/search'] = commentSearch; routes['/api/annotations/list'] = comments;
  expect('τι μετονόμασα;', 'organized', (x) => x.items.join() === 'Σήματα Φεβ.pdf' && x.actions[0][0].startsWith('Άνοιγμα Οργάνωσης') && x.actions[0][1] === false);
  expect('ποια αρχεία μετακίνησα στη γραμμική άλγεβρα', 'organized', (x) => x.items.join() === 'Σήματα Φεβ.pdf');
  expect('ποια αρχεία μετακίνησα από τα σήματα και συστήματα', 'organized', (x) => x.items.join() === 'Σήματα Φεβ.pdf'); // also by where it came from
  expect('ti metonomasa', 'organized', (x) => x.items.length === 1); // greeklish
  expect('μετονομασίες στη μηχανική μάθηση', 'organized', (x) => x.items.length === 0 && x.text.startsWith('Δεν έχεις μετονομάσει'));
  expect('άνοιξε την οργάνωση', 'open_view'); // unchanged
  expect('αρχεία γραμμικής άλγεβρας', 'files', (x) => x.items.join() === 'Σήματα Φεβ.pdf');
  r = ask('αρχεία γραμμικής άλγεβρας');
  run("lang='en'");
  expect('what did I rename?', 'organized', (x) => x.items.join() === 'Σήματα Φεβ.pdf');
  expect('my comments', 'comments_mine', (x) => x.pending);
  run("lang='el'");
  context.__q = 'αρχεία γραμμικής άλγεβρας';
  const det = run('navigatorAnswer(__q).answer.items[0].detail');
  assert.equal(det, '2025 · ΕΠΑΝ · το μετακίνησες από «Σήματα και Συστήματα» · δικό σου όνομα (στο αποθετήριο: scan.pdf)'); checks++;
  routes['/api/search'] = search;
  // USER D173 (D174): every title of the real catalogue (fixtures/catalogue_courses.json, the
  // course names of the pinned public sources) typed alone, without accents and in two kinds
  // of greeklish is that course; words of a title are not commands.
  const real = JSON.parse(fs.readFileSync(path.join(__dirname, '../fixtures/catalogue_courses.json'), 'utf8'));
  assert.equal(real.courses.length, 300); checks++;
  const rc = vm.createContext({ ...context, data: { snapshot: 'a'.repeat(64), courses: real.courses, exams: [], folders: [], artifacts: [] }, dockTabs: () => [], groups: [], dockFocus: null, lang: 'el' });
  for (const f of ['settings.js', 'forum.js', 'navigator.js', 'inbox.js', 'docs.js', 'file_viewer.js']) vm.runInContext(read(f), rc);
  const askReal = (q) => { rc.__q = q; return JSON.parse(vm.runInContext('(()=>{const r=navigatorAnswer(__q);return JSON.stringify({intent:r.intent,best:navBest(r.q).map(c=>c.id),titles:navBest(r.q).map(c=>c.title),text:r.answer.text,items:(r.answer.items||[]).map(i=>i.label),chips:(r.answer.chips||[]).map(c=>[c.label,c.ask])})})()', rc)); };
  const plain = (s) => s.normalize('NFD').replace(/\p{M}/gu, '').normalize('NFC').toLowerCase();
  const GA = { α: 'a', β: 'v', γ: 'g', δ: 'd', ε: 'e', ζ: 'z', η: 'i', θ: 'th', ι: 'i', κ: 'k', λ: 'l', μ: 'm', ν: 'n', ξ: 'x', ο: 'o', π: 'p', ρ: 'r', σ: 's', ς: 's', τ: 't', υ: 'y', φ: 'f', χ: 'ch', ψ: 'ps', ω: 'o' };
  const GB = { ...GA, η: 'h', θ: '8', υ: 'u', ω: 'w', χ: 'x', ξ: 'ks', β: 'b' }; // "glwsses programmatismou", "8emata"
  const greeklish = (s, T) => plain(s).replace(/ου/g, 'ou').replace(/./gu, (c) => T[c] ?? c);
  const missed = [];
  for (const c of real.courses)
    for (const q of [c.title, plain(c.title), greeklish(c.title, GA), greeklish(c.title, GB)]) {
      const r = askReal(q);
      if (r.intent !== 'course' || !r.best.includes(c.id)) missed.push(q + ' -> ' + r.intent + ' ' + r.titles.join(' | '));
      checks++;
    }
  assert.deepEqual(missed, [], missed.length + ' of ' + real.courses.length * 4 + ' titles missed');
  const realExpect = (q, intent, check = () => true) => { const r = askReal(q); assert.equal(r.intent, intent, q + ' -> ' + JSON.stringify(r)); assert.ok(check(r), q + ' -> ' + JSON.stringify(r)); checks++; return r; };
  const both = (x) => x.titles.join('|') === 'Γλώσσες Προγραμματισμού Ι|Γλώσσες Προγραμματισμού ΙΙ';
  r = realExpect('Γλώσσες Προγραμματισμού', 'course', (x) => both(x) && x.chips.length === 1 && x.chips[0][0] === 'Άνοιγμα: planner'); // the view only as a second choice
  realExpect(r.chips[0][1], 'open_view', (x) => x.text === 'Άνοιγμα: planner');
  realExpect('glwsses programmatismou', 'course', both);
  realExpect('Γλώσσες Προγραμματισμού ΙΙ', 'course', (x) => x.titles.join() === 'Γλώσσες Προγραμματισμού ΙΙ');
  realExpect('θέματα γλώσσες προγραμματισμού 2024', 'exams', (x) => x.text === 'Ποιο εννοείς;' && x.items.length === 2);
  realExpect('άνοιξε τον προγραμματισμό', 'open_view', (x) => x.text === 'Άνοιγμα: planner');
  realExpect('αλλαγή γλώσσας', 'language');
  realExpect('άλλαξε τη γλώσσα στα αγγλικά', 'language');
  realExpect('μεταγλώττισε', 'compile');
  realExpect('Μεταγλωττιστές', 'course', (x) => x.titles.includes('Μεταγλωττιστές'));
  realExpect('Θεμελιώδη Θέματα Επιστήμης Υπολογιστών', 'course');
  realExpect('θέματα θεμελιώδη θέματα επιστήμης υπολογιστών', 'exams', (x) => x.titles.join() === 'Θεμελιώδη Θέματα Επιστήμης Υπολογιστών');
  realExpect('αρχεία νέα τεχνολογικά υλικά', 'files', (x) => x.titles.join() === 'Νέα Τεχνολογικά Υλικά');
  realExpect('ηλεκτρονική 2', 'course', (x) => x.titles.join() === 'Ηλεκτρονική ΙΙ');
  realExpect('Ηλεκτρονική Ισχύος Ι', 'course', (x) => x.titles.join() === 'Ηλεκτρονική Ισχύος Ι');
  realExpect('βάλε τη γραμμική άλγεβρα στα αγαπημένα', 'favorite_add', (x) => x.titles.join() === 'Γραμμική Άλγεβρα');
  realExpect('Βάσεις Δεδομένων', 'course', (x) => x.titles.join() === 'Βάσεις Δεδομένων');
  realExpect('σήματα', 'course', (x) => x.titles.join() === 'Σήματα και Συστήματα');
  realExpect('άνοιξε την οργάνωση', 'open_view');
  realExpect('Οργάνωση και Διοίκηση', 'course', (x) => x.chips[0]?.[0] === 'Άνοιγμα: την Οργάνωση');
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

for (const [typed,want] of [['βρες στο chat Σήματα','Σήματα'],['ψάξε στα μηνύματα PA-1','PA-1'],
  ['search chat for @name#1111','@name#1111'],['chat: FFT','FFT'],['find messages about FFT','FFT'],
  ['open the chat',null],['where is chat?',null]]) {
  assert.equal(context.navChatQuery(typed),want,typed);
}
