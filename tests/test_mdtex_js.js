'use strict';
// Contract test of T007 slice 8 (D144) without a browser:
//  - Markdown → LaTeX (web/mdtex.js): every block kind of the preview's parser, LaTeX escaping
//    of text, math copied as written (AMS environments kept, \\ lines gathered), lists with
//    start numbers and the four-level bound, tables, links, image placeholders, verbatim guard,
//    the cover page of web/doctools.js first;
//  - the preview's source lines (web/markdown.js: data-line on every block, nested bodies);
//  - the pure helpers of web/srcsync.js (line ↔ position, preview block of a line, page point).
// The real compile of the exported text is tests/test_documents.py (XeLaTeX when installed).
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const read = (f) => fs.readFileSync(path.join(__dirname, '../web', f), 'utf8');
let checks = 0;
const ok = (v, m) => { assert.ok(v, m); checks++; };
const eq = (a, b, m) => { assert.deepEqual(a, b, m); checks++; };

for (const f of ['mdtex.js', 'srcsync.js']) {
  const code = read(f).replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
  for (const banned of ['innerHTML', 'outerHTML', 'insertAdjacentHTML', 'document.write', 'eval(', 'new Function', 'createContextualFragment', 'DOMParser', "setAttribute('style"])
    ok(!code.includes(banned), f + ' must not use ' + banned);
}
const ctx = vm.createContext({ console, lang: 'el', data: { courses: [], exams: [], artifacts: [] }, dockTabs: () => [], JSON, Math, Number, Set, Map, WeakMap, Object, Array, String, RegExp, Promise, Date, URL });
for (const f of ['navigator.js', 'markdown.js', 'doctools.js', 'mdtex.js', 'srcsync.js']) vm.runInContext(read(f), ctx);
const run = (expr, vars = {}) => { Object.assign(ctx, vars); return JSON.parse(vm.runInContext('JSON.stringify(' + expr + ')', ctx)); };
const tex = (md, opts = {}) => run('mdToTex(__m,__o)', { __m: md, __o: opts });
const body = (md) => tex(md).body;

// ---------------------------------------------------------------- blocks
eq(body('# Τίτλος\n\n## Θέμα 1\n\n### Λύση\n\n#### α\n\n##### β'), '\\section*{Τίτλος}\n\n\\subsection*{Θέμα 1}\n\n\\subsubsection*{Λύση}\n\n\\paragraph*{α}\n\n\\subparagraph*{β}', 'headings');
eq(body('Κόστος 5$ & 10% για #1 και a_b ~ c^d {x} \\ "q"'), 'Κόστος 5\\$ \\& 10\\% για \\#1 και a\\_b \\textasciitilde{} c\\textasciicircum{}d \\{x\\} \\textbackslash{} \\textquotedbl{}q\\textquotedbl{}', 'text escaped');
eq(body('*em* **strong** ***both*** ~~del~~ `a_b{}`'), '\\emph{em} \\textbf{strong} \\textbf{\\emph{both}} \\sout{del} \\texttt{a\\_b\\{\\}}', 'inline styles');
eq(body('Νόμος $I=\\frac{V}{R}$ και \\(x^2\\).'), 'Νόμος \\(I=\\frac{V}{R}\\) και \\(x^2\\).', 'inline math copied');
eq(body('$$\nP = V I\n$$'), '\\[\nP = V I\n\\]', 'display math');
eq(body('\\[\na \\\\ b\n\\]'), '\\[\n\\begin{gathered}\na \\\\ b\n\\end{gathered}\n\\]', 'display lines broken with \\\\ are gathered (as KaTeX shows them)');
eq(body('$$\n\\begin{align}\na&=1\\\\\nb&=2\n\\end{align}\n$$'), '\\begin{align}\na&=1\\\\\nb&=2\n\\end{align}', 'an AMS environment is kept as it is');
eq(body('$$\n\\begin{aligned}a&=1\\\\b&=2\\end{aligned}\n$$'), '\\[\n\\begin{aligned}a&=1\\\\b&=2\\end{aligned}\n\\]', 'aligned stays inside display math');
eq(body('γραμμή ένα  \nγραμμή δύο'), 'γραμμή ένα\\newline\nγραμμή δύο', 'hard break');
eq(body('- α\n- β\n  - γ\n\n3. x\n4. y'), '\\begin{itemize}\n\\item α\n\\item β\n\n\\begin{itemize}\n\\item γ\n\\end{itemize}\n\\end{itemize}\n\n\\begin{enumerate}\n\\setcounter{enumi}{2}\n\\item x\n\\item y\n\\end{enumerate}', 'lists, nesting and the start number');
const deep = tex('1. a\n   1. b\n      1. c\n         1. d\n            1. e');
eq(deep.notes.deep, 1, 'a fifth enumerate level is flattened');
ok(!deep.body.includes('enumv') && (deep.body.match(/\\begin\{enumerate\}/g) || []).length === 4, 'at most four enumerate levels');
eq(body('> Σημείωση\n> δεύτερη'), '\\begin{quote}\nΣημείωση δεύτερη\n\\end{quote}', 'quote');
eq(body('```py\nx = {"a": 1}  # σχόλιο\n```'), '\\begin{verbatim}\nx = {"a": 1}  # σχόλιο\n\\end{verbatim}', 'code is verbatim, unescaped');
const v = tex('```\n\\end{verbatim}\n```');
eq([v.body, v.notes.verbatim], ['\\begin{verbatim}\n\\end {verbatim}\n\\end{verbatim}', 1], 'verbatim cannot be closed from inside');
eq(body('---'), '\\par\\noindent\\rule{\\linewidth}{0.4pt}\\par', 'rule');
eq(body('| Μέγεθος | Τιμή | x |\n|:--|--:|:-:|\n| Τάση | $V$ | 100 & 5 |\n| Ρεύμα |'),
  '\\begin{center}\n\\begin{tabular}{lrc}\n\\hline\n\\textbf{Μέγεθος} & \\textbf{Τιμή} & \\textbf{x} \\\\\n\\hline\nΤάση & \\(V\\) & 100 \\& 5 \\\\\nΡεύμα &  &  \\\\\n\\hline\n\\end{tabular}\n\\end{center}', 'table with alignments and a short row');
eq(body('[DesMou](https://github.com/ThanosZr/M-DesMou#a%20b) και [x](javascript:alert(1)) και [m](mailto:a@b.c)'),
  '\\href{https://github.com/ThanosZr/M-DesMou\\#a\\%20b}{DesMou} και x (javascript:alert(1)) και \\href{mailto:a@b.c}{m}', 'links: http/mailto only, % and # escaped');
const img = tex('![Κύκλωμα](fig.png)');
eq([img.body, img.notes.images], ['[\\emph{εικόνα: Κύκλωμα}]', 1], 'image placeholder');
eq(body('<!-- σχόλιο -->\n\nκείμενο <b>x</b>'), 'κείμενο <b>x</b>', 'HTML comments left out, raw HTML as text');
eq(body(''), '', 'empty');
const cover = { style: 'plain', brand: '', title: 'Λύση', subtitle: '', author: 'Α', reviewer_a: '', reviewer_b: '', date: '', tagline: '', accent: '#1f4e79' };
const withCover = tex('# Θέμα', { cover, labels: { solver: 'Λύτης', reviewerA: 'Α', reviewerB: 'Β', nobody: '—' } }).body;
ok(withCover.startsWith('% desmou:cover begin') && withCover.includes('\\begin{titlepage}') && withCover.endsWith('\\section*{Θέμα}'), 'the cover page first');

// ---------------------------------------------------------------- the preview's source lines
const blocks = run('(()=>{const out=[];const walk=(bs,d)=>{for(const b of bs){out.push([d,b.t,b.line,b.end]);if(b.blocks)walk(b.blocks,d+1);if(b.items)b.items.forEach(it=>{out.push([d+1,"item",it.line,null]);walk(it,d+2);});}};walk(mdParse(__s),0);return out;})()',
  { __s: '# A\n\np1\np2\n\n> q1\n> q2\n\n- a\n- b\n  c\n\n  d\n\n```\nx\n```\n\n$$\ny\n$$\n\n| a |\n|---|\n| 1 |\n\nS\n===' });
eq(blocks, [[0, 'h', 1, 1], [0, 'p', 3, 4], [0, 'quote', 6, 7], [1, 'p', 6, 7], [0, 'list', 9, 13], [1, 'item', 9, null], [2, 'p', 9, 9], [1, 'item', 10, null], [2, 'p', 10, 11], [2, 'p', 13, 13],
  [0, 'code', 15, 17], [0, 'math', 19, 21], [0, 'table', 23, 25], [0, 'h', 27, 28]], 'every block knows its source lines, nested ones too');

// ---------------------------------------------------------------- srcsync helpers
const text = 'one\ntwo\n\nfour';
eq([1, 2, 3, 4, 5].map((n) => run('syncPosOf(__t,__n)', { __t: text, __n: n })), [0, 4, 8, 9, 13], 'start of a line (past the end: the end)');
eq([0, 3, 4, 8, 9, 13].map((p) => run('syncLineOf(__t,__p)', { __t: text, __p: p })), [1, 1, 2, 3, 4, 4], 'line of a position');
eq(run('syncPagePoint(0.5,0.25,1240,1754,150)'), { x: 310, y: 219.25 }, 'a point of the raster in PDF points (zoom/75 px per point)');
// syncBlockFor over a minimal element list in document order
const el = (line) => ({ dataset: { line: String(line) } });
const fake = { querySelectorAll: () => [el(1), el(3), el(3), el(9), el(10), el(13), el(15)] };
const pick = (line) => { ctx.__root = fake; ctx.__l = line; return vm.runInContext('(()=>{const e=syncBlockFor(__root,__l);return e?e.dataset.line:null;})()', ctx); };
eq([1, 2, 3, 4, 12, 13, 99].map(pick), ['1', '1', '3', '3', '10', '13', '15'], 'the last block starting at or before the line');
eq(pick(0), null, 'before the first block');
// The equation builder's paste cleaner (web/doctools.js, the "From an image (ChatGPT)" route).
const clean = (t) => run('dtCleanPasted(__t)', { __t: t });
eq(['```latex\n\\frac{a}{b}\n```', '$$ x^2 $$', '\\[ y \\]', '\\(z\\)', '$a$', '```\r\nE=mc^2\r\n```', '  $$\n\\begin{aligned}a&=1\\\\b&=2\\end{aligned}\n$$  '].map(clean),
  ['\\frac{a}{b}', 'x^2', 'y', 'z', 'a', 'E=mc^2', '\\begin{aligned}a&=1\\\\b&=2\\end{aligned}'], 'fences and delimiters removed');
eq(['$a$ and $b$', 'plain \\alpha', 'x', '$$', ''].map(clean), ['$a$ and $b$', 'plain \\alpha', 'x', '$$', ''], 'other text is left as it is');
// D156 (property check: random Markdown compiled with XeLaTeX): text after \item or a row's \\
// never starts with [ (it would be the label or the spacing), and & is escaped in a link.
eq(body('- [ ] να γίνει\n- [x] έγινε'), '\\begin{itemize}\n\\item {}[ ] να γίνει\n\\item {}[x] έγινε\n\\end{itemize}', 'a task list keeps its boxes');
ok(body('- ![σχήμα](fig.png) μετά').includes('\\item {}[\\emph{'), 'an image first in an item stays in the text');
ok(body('| a | b |\n|---|---|\n| x | y |\n| [1] ref | z |').includes('x & y \\\\\n{}[1] ref & z \\\\'), 'a row that starts with [');
ok(body('| [a](https://e.org/?y=1&z=2) | b |\n|---|---|\n| x | y |').includes('\\textbf{\\href{https://e.org/?y=1\\&z=2}{a}}'), '& escaped in a link (table header)');
eq(body('- απλό'), '\\begin{itemize}\n\\item απλό\n\\end{itemize}', 'no group where none is needed');
ok(run('dtw("imgPrompt")').includes('LaTeX') && run('(lang="en",dtw("imgPrompt"))').startsWith('The image shows'), 'the instructions in both languages');
ctx.lang = 'el';
ok(Object.keys(run('mtWords.el')).every((k) => k in run('mtWords.en')) && Object.keys(run('syncWords.el')).every((k) => k in run('syncWords.en')), 'same keys in Greek and English');

console.log('markdown → latex and source sync: ' + checks + ' checks passed');
