'use strict';
// Contract test of web/organize.js without a browser (T007 slice 4, D122–D124): the private
// overlay over the snapshot, items, names, the git mv proposal, ChatGPT instructions and the
// pasted answer. Not browser or end-to-end acceptance.
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path'), cp = require('node:child_process');
const web = (f) => fs.readFileSync(path.join(__dirname, '../web', f), 'utf8');
const context = vm.createContext({ console, lang: 'el', JSON, Math, Number, Set, Map, Object, Array, String, RegExp, Date });
vm.runInContext(web('organize.js'), context);
const run = (code) => vm.runInContext(code, context);
let checks = 0;
const eq = (a, b, m) => { assert.deepEqual(JSON.parse(JSON.stringify(a)), b, m); checks++; };

const B = 'a'.repeat(40), C = 'c'.repeat(40);
context.arts = [
  { path: '6ο_Εξάμηνο/Σήματα/2024/ΚΑΝ/θέματα.pdf', blob: B, course_id: 'c1', course_key: '6ο_Εξάμηνο/Σήματα', year: 2024, period: 'regular-unspecified', raw_period: 'ΚΑΝ' },
  { path: '6ο_Εξάμηνο/Σήματα/2023/KΑΝ/x/λύσεις.pdf', blob: C, course_id: 'c1', course_key: '6ο_Εξάμηνο/Σήματα', year: 2023, period: 'regular-unspecified', raw_period: 'KΑΝ' },
  { path: '8ο_Εξάμηνο/Μεταγλωττιστές/2022/ΕΠΑΝ/a.pdf', blob: B, course_id: 'c2', course_key: '8ο_Εξάμηνο/Μεταγλωττιστές', year: 2022, period: 'resit', raw_period: 'ΕΠΑΝ' },
];
context.snapshot = { snapshot: 'f'.repeat(64), artifactsRaw: context.arts, folders: [], courses: [
  { id: 'c1', title: 'Σήματα', semesters: [6] }, { id: 'c2', title: 'Μεταγλωττιστές', semesters: [8] }, { id: 'c3', title: 'Νέο Μάθημα', semesters: [9, 7] }] };
const item = (o) => ({ path: context.arts[0].path, blob: B, name: null, course_id: null, year: null, period: null, ...o });

// Overlay.
eq(run(`orgApplyOne(arts[0], null)`), context.arts[0], 'no item: the same artifact');
eq(run(`(() => { const o = orgApplyOne(arts[0], ${JSON.stringify(item({ name: 'Φεβ 2024.pdf', course_id: 'c2', year: 2025, period: 'ΕΠΑΝ' }))}); return [orgName(o), o.course_id, o.year, o.raw_period, o.period, o.org.changed, o.org.stale, o.path, arts[0].course_id]; })()`),
  ['Φεβ 2024.pdf', 'c2', 2025, 'ΕΠΑΝ', 'resit', ['name', 'course_id', 'year', 'period'], false, context.arts[0].path, 'c1'], 'every change applied; path and snapshot row unchanged');
eq(run(`orgApplyOne(arts[1], ${JSON.stringify(item({ path: context.arts[1].path, blob: B, period: 'ΚΑΝ' }))}).org`),
  { item: item({ path: context.arts[1].path, blob: B, period: 'ΚΑΝ' }), changed: [], stale: true, from: { course_id: 'c1', year: 2023, raw_period: 'KΑΝ', name: 'λύσεις.pdf' } }, 'Latin-K ΚΑΝ is the same period; another blob is stale');
eq(run(`orgApplyOne(arts[0], ${JSON.stringify(item({ course_id: 'gone' }))}, id => id !== 'gone').course_id`), 'c1', 'a course no longer in the catalogue is not applied');
eq(run(`orgApplyAll(arts, [${JSON.stringify(item({ year: 2020 }))}]).map(a => a.year)`), [2020, 2023, 2022], 'applied by path');

// Items: a value equal to the repository's is no change; an item with no change is removed.
eq(run(`orgItemFor(arts[0], null, {course_id: 'c2'})`), item({ course_id: 'c2' }), 'new item');
eq(run(`orgItemFor(arts[0], ${JSON.stringify(item({ course_id: 'c2' }))}, {year: 2023})`), item({ course_id: 'c2', year: 2023 }), 'merged');
eq(run(`orgItemFor(arts[0], ${JSON.stringify(item({ course_id: 'c2' }))}, {course_id: 'c1'})`), null, 'back to the original: no item');
eq(run(`orgItemFor(arts[0], null, {name: 'θέματα.pdf', course_id: 'c1', year: 2024, period: 'ΚΑΝ'})`), null, 'the same values: no item');
eq(run(`orgItemFor(arts[1], null, {period: 'ΚΑΝ'})`), null, 'ΚΑΝ equals Latin-K ΚΑΝ');
eq(run(`orgItemFor(arts[0], ${JSON.stringify(item({ blob: C, year: 2020 }))}, {}).blob`), B, 'the blob follows the snapshot');

// Names: the same rule as desmou.core.organize.valid_name (checked against Python when available).
const names = ['Θέμα 1.pdf', 'a/b.pdf', '..', '.hidden', 'CON', 'nul.txt', 'com1.tex', 'a:b', 'x'.repeat(200), 'x'.repeat(201), ' a.pdf', 'a.', 'a\u0001.pdf', 'Ιούνιος 2024 – λύσεις (2).pdf', 'a|b', 'a?b'];
const js = run(`${JSON.stringify(names)}.map(orgNameValid)`);
eq(js, [true, false, false, false, false, false, false, false, true, false, false, false, false, true, false, false], 'names');
try {
  const py = JSON.parse(cp.execFileSync('python3', ['-c', 'import json,sys;from desmou.core.organize import valid_name;print(json.dumps([valid_name(n) for n in json.load(sys.stdin)]))'],
    { input: JSON.stringify(names), cwd: path.join(__dirname, '..') }).toString());
  eq(js, py, 'JS and Python agree on names');
} catch (e) { if (e.code !== 'ENOENT') throw e; }

// The git mv proposal.
eq(run(`orgQuote("it's")`), "'it'\\''s'", 'shell quoting');
eq(run(`orgCourseKey('c2', snapshot)`), { key: '8ο_Εξάμηνο/Μεταγλωττιστές', created: false }, 'existing course folder');
eq(run(`orgCourseKey('c3', snapshot)`), { key: '7ο_Εξάμηνο/Νέο_Μάθημα', created: true }, 'new folder from the first semester and the title');
const items = [item({ name: 'Φεβ 2024.pdf', course_id: 'c2', year: 2025, period: 'ΕΠΑΝ' }), item({ path: context.arts[1].path, blob: B, name: 'b.pdf' }),
  item({ path: 'gone/x/2020/ΚΑΝ/y.pdf', year: 2021 }), item({ path: context.arts[2].path, course_id: 'c3' })];
eq(run(`orgProposal(${JSON.stringify(items)}, snapshot)`), {
  moves: [
    { from: context.arts[0].path, to: '8ο_Εξάμηνο/Μεταγλωττιστές/2025/ΕΠΑΝ/Φεβ 2024.pdf', created: false, stale: false },
    { from: context.arts[1].path, to: '6ο_Εξάμηνο/Σήματα/2023/KΑΝ/x/b.pdf', created: false, stale: true },
    { from: context.arts[2].path, to: '7ο_Εξάμηνο/Νέο_Μάθημα/2022/ΕΠΑΝ/a.pdf', created: true, stale: false }],
  gone: [item({ path: 'gone/x/2020/ΚΑΝ/y.pdf', year: 2021 })] }, 'moves keep subfolders; a file not in the snapshot is listed apart');
const text = run(`orgProposalText(${JSON.stringify(items)}, snapshot, new Date('2026-11-28T12:00:00Z'))`);
eq(text.split('\n').filter((l) => l.startsWith('git mv')).length, 3, 'three git mv lines');
assert.ok(text.includes("mkdir -p '7ο_Εξάμηνο/Νέο_Μάθημα/2022/ΕΠΑΝ'  # νέος φάκελος μαθήματος στο αποθετήριο")); checks++;
assert.ok(text.includes("git mv '6ο_Εξάμηνο/Σήματα/2023/KΑΝ/x/λύσεις.pdf' '6ο_Εξάμηνο/Σήματα/2023/KΑΝ/x/b.pdf'  # το αρχείο άλλαξε")); checks++;
assert.ok(!text.includes("mkdir -p '6ο_Εξάμηνο/Σήματα/2023/KΑΝ/x'"), 'no mkdir for a rename in place'); checks++;
assert.ok(text.includes('# gone/x/2020/ΚΑΝ/y.pdf: δεν υπάρχει πια')); checks++;
eq(run(`orgProposal([], snapshot)`), { moves: [], gone: [] }, 'nothing to propose');

// ChatGPT: instructions and the pasted answer.
const info = JSON.stringify({ course: 'Σήματα', year: 2024, period: 'ΚΑΝ', name: 'θέματα.pdf' });
const convert = run(`orgPrompt('convert', ${info}, true)`), solve = run(`orgPrompt('solve', ${info}, true)`), en = run(`orgPrompt('convert', ${info}, false)`);
for (const [t, words] of [[convert, ['χωρίς να λύσεις', 'Μάθημα: Σήματα', '$…$', '$$…$$', '[δυσανάγνωστο]', '```markdown', '## Θέμα 1']],
  [solve, ['Λύσε', '### Μεθοδολογία', '### Λύση', 'τι πρέπει να ελέγξει άνθρωπος']], [en, ['without solving', 'Course: Σήματα', '[illegible]']]]) {
  for (const w of words) { assert.ok(t.includes(w), w); checks++; }
}
eq(run('orgStripFences("```markdown\\n## Θέμα 1\\n$x$\\n```")'), '## Θέμα 1\n$x$\n', 'a fenced answer');
eq(run('orgStripFences("  ## A\\n\\ntext  ")'), '## A\n\ntext\n', 'an unfenced answer');
eq(run('orgStripFences("```\\ncode\\n```\\nmore")'), '```\ncode\n```\nmore\n', 'fences inside are kept');
eq(run(`[ow('report', {w: 2, u: 3, r: 1, k: ow('kept', {n: 1})}), ow('moved', {c: 'Σήματα'})]`), ['2 γράφτηκαν · 3 ίδια · 1 αφαιρέθηκαν · 1 δικά σου έμειναν', 'Μετακινήθηκε: Σήματα'], 'labels');

assert.ok(!/innerHTML|outerHTML|insertAdjacentHTML|\beval\(|new Function/.test(web('organize.js')), 'no HTML strings or eval'); checks++;
console.log(JSON.stringify({ test_organize_js: 'passed', checks }));
