'use strict';
// Contract test of the editor tools (web/doctools.js, T007 slice 3) without a browser:
// block search in Greek, accent-free Greek and greeklish; the math regions found at the
// cursor agree with the Markdown preview's own parser; the text put for each insert mode;
// table code for every format and the table at the cursor read back from that code;
// spreadsheet paste; the cover sheet built from text nodes; the LaTeX cover block put in,
// replaced and removed again byte for byte.
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const read = (f) => fs.readFileSync(path.join(__dirname, '../web', f), 'utf8');
let checks = 0;
const ok = (v, m) => { assert.ok(v, m); checks++; };
const eq = (a, b, m) => { assert.deepEqual(a, b, m); checks++; };

const source = read('doctools.js');
const code = source.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
for (const banned of ['innerHTML', 'outerHTML', 'insertAdjacentHTML', 'document.write', 'eval(', 'new Function', 'createContextualFragment', 'DOMParser', 'setAttribute(\'style'])
  ok(!code.includes(banned), 'doctools.js must not use ' + banned);

const ctx = vm.createContext({ console, lang: 'el', setInterval: () => 1, clearInterval() {}, data: { courses: [], exams: [], artifacts: [] }, dockTabs: () => [], groups: [],
  JSON, Math, Number, Set, Map, WeakMap, Object, Array, String, RegExp, Promise, URL, Date, encodeURIComponent, structuredClone });
for (const f of ['navigator.js', 'markdown.js', 'doctools.js']) vm.runInContext(read(f), ctx);
const run = (expr, vars = {}) => { Object.assign(ctx, vars); return JSON.parse(vm.runInContext('JSON.stringify(' + expr + ')', ctx)); };
const blocks = run('DT_BLOCKS.map(b=>b[0][0])');

// ---------------------------------------------------------------- block search
const find = (q) => run('dtFind(__q).map(k=>DT_BLOCKS[k][0][0])', { __q: q });
for (const q of ['ολοκλήρωμα', 'ολοκληρωμα', 'olokliroma', 'oloklhrwma', 'integral'])
  ok(find(q).includes('Definite integral'), q + ' finds the integral');
for (const q of ['σύστημα', 'systima', 'sistima', 'cases']) ok(find(q)[0] === 'System of equations', q + ' finds the system first');
ok(find('fourier')[0] === 'Fourier transform' && find('φουριε').includes('Fourier transform'), 'Fourier in Latin and Greek letters');
ok(find('συνάρτηση μεταφοράς')[0] === 'Transfer function', 'Greek transfer function search selects the intended equation');
ok(find('frac').includes('Fraction'), 'a LaTeX command name finds its blocks');
ok(find('ιδιοτιμες')[0] === 'Eigenvalues' && find('idiotimes')[0] === 'Eigenvalues', 'eigenvalues');
ok(find('συνέλιξη σήματα')[0] === 'Convolution', 'two words: both must match');
eq(find('ξξξ ζζζ'), [], 'nothing matches nonsense');
eq(find('').length, blocks.length, 'an empty query lists every block');
ok(blocks.length >= 35 && new Set(blocks).size === blocks.length, 'distinct block names');

// ---------------------------------------------------------------- math regions
const regions = (text, format = 'markdown') => run('dtMathRegions(__t,__f).map(r=>[r.open,r.inner,r.close,r.kind])', { __t: text, __f: format });
const at = (text, pos, format = 'markdown', b = pos) => run('dtMathAt(__t,__a,__b,__f)', { __t: text, __a: pos, __b: b, __f: format });
// The regions agree with the preview's parser (web/markdown.js) on the same Markdown.
const samples = [
  'Από $I=\\frac{V}{R}$ και \\(x^2\\), κόστος 5$ και 3$ ακόμη, και $$a+b$$.',
  'Τιμή $5 και $10, αλλά $x$ ναι και $ y$ όχι.',
  '\\$5 δεν είναι, $a\\$b$ είναι.',
  '# Τίτλος $T$\n\n$$\nI = \\frac{V}{R}\n$$\n\n\\[\ny\n\\]\n\nκείμενο `$κώδικας$` και $z$.',
  '```\n$μέσα σε κώδικα$\n```\n\n$έξω$',
  '| a | $b$ |\n|---|---|\n| $c$ | d |',
];
const previewMath = (text) => run('(()=>{const out=[];const walk=(bs)=>{for(const b of bs){if(b.t==="math")out.push(b.tex.trim());for(const k of ["inl","head"])if(b[k])(b.t==="table"?b[k].flat():b[k]).forEach(n=>{if(n.t==="math")out.push(n.v.trim());});if(b.rows)b.rows.flat(2).forEach(n=>{if(n.t==="math")out.push(n.v.trim());});if(b.blocks)walk(b.blocks);if(b.items)b.items.forEach(walk);}};walk(mdParse(__t));return out;})()', { __t: text });
for (const s of samples) eq(regions(s).map((r) => r[1].trim()), previewMath(s), 'same math as the preview: ' + JSON.stringify(s.slice(0, 40)));
eq(regions('% $x$ σχόλιο\n$y$ και \\% $z$', 'latex').map((r) => r[1]), ['y', 'z'], 'LaTeX comments are skipped, \\% is not a comment');
eq(regions('\\begin{equation}\n  a = b\n\\end{equation} και \\begin{align*}x&=1\\end{align*} \\begin{center}x\\end{center}', 'latex').map((r) => [r[0], r[3]]),
  [['\\begin{equation}', 'env'], ['\\begin{align*}', 'env']], 'math environments (center is not one)');
const s1 = 'Νόμος: $I = V/R$ εδώ.';
eq(at(s1, s1.indexOf('V')).inner, 'I = V/R', 'cursor inside inline math');
eq(at(s1, 2), null, 'cursor in text');
eq(at(s1, s1.indexOf('$'), 'markdown', s1.lastIndexOf('$') + 1).open, '$', 'a selection over the whole formula');
eq(run('dtMode(dtMathAt(__t,3,3,"latex"))', { __t: '\\begin{equation}x\\end{equation}' }), 'numbered');

// ---------------------------------------------------------------- insert modes
const wrap = (c, mode, format, target = null) => run('dtWrap(__c,__m,__f,__g)', { __c: c, __m: mode, __f: format, __g: target });
eq(wrap(' x^2 ', 'display', 'markdown'), { text: '$$\nx^2\n$$', block: true });
eq(wrap('a\n= b', 'inline', 'markdown'), { text: '$a = b$', block: false }, 'inline collapses lines');
eq(wrap('x', 'display', 'latex'), { text: '\\[\nx\n\\]', block: true });
eq(wrap('x', 'numbered', 'latex'), { text: '\\begin{equation}\nx\n\\end{equation}', block: true });
eq(wrap('x', 'plain', 'latex'), { text: 'x', block: false });
eq(wrap('y', 'keep', 'latex', { open: '\\begin{align*}', close: '\\end{align*}', inner: '\n  x\n', kind: 'env' }).text, '\\begin{align*}\ny\n\\end{align*}', 'keep the delimiters');
eq(wrap('y', 'keep', 'markdown', { open: '\\(', close: '\\)', inner: 'x', kind: 'inline' }), { text: '\\(y\\)', block: false });
const pad = (t, a, b, block, blank) => run('dtPad(__t,__a,__b,__k,__l)', { __t: t, __a: a, __b: b, __k: block, __l: blank });
eq(pad('ab cd', 2, 2, true, false), { before: '\n', after: '\n' }, 'a block in the middle of a line gets its own line');
eq(pad('ab\n\ncd', 3, 3, true, true), { before: '\n', after: '\n' }, 'tables: a blank line before and after');
eq(pad('ab\n', 3, 3, true, false), { before: '', after: '' }, 'at the end, after a newline: nothing');
eq(pad('ab cd', 2, 2, false, false), { before: '', after: '' }, 'inline: nothing');

// ---------------------------------------------------------------- tables
const model = (cells, align, header = true) => run('dtModel(__c,__a,__h)', { __c: cells, __a: align, __h: header });
const tcode = (m, format, lines = 'header') => run('dtTableCode(__m,__f,__l)', { __m: m, __f: format, __l: lines });
const tableAt = (t, pos, format) => run('dtTableAt(__t,__p,__f)', { __t: t, __p: pos, __f: format });
const m1 = model([['Μέγεθος', 'Σύμβολο', 'Τιμή'], ['Τάση', '$V$', '100 V'], ['a|b', '$|x|$', '5']], ['l', 'c', 'r']);
const md = tcode(m1, 'markdown');
eq(md.split('\n')[1], '| ------- | :-----: | ----: |', 'separator with the alignments');
ok(md.includes('a\\|b') && md.includes('$\\|x\\|$'), 'a | in a cell is escaped (also inside math, as the preview reads it)');
const parsed = run('mdParse(__t)[0]', { __t: md });
eq(parsed.t, 'table');
eq(parsed.align, ['', 'center', 'right'], 'the preview reads the alignments');
eq(parsed.rows[1][0], [{ t: 'text', v: 'a|b' }], 'the preview reads the escaped |');
const back = tableAt('Πριν\n\n' + md + '\n\nΜετά', 10, 'markdown');
eq(back.model, m1, 'Markdown table read back at the cursor');
eq(tableAt('Πριν\n\n' + md + '\n\nΜετά', 2, 'markdown'), null, 'cursor outside the table');
eq(tableAt(tcode(model([['x', 'y']], ['l', 'l'], false), 'markdown'), 2, 'markdown').model.header, false, 'no header: an empty header row');
const tab = tcode(model([['Α & Β', '50%', 'x_1'], ['$x_1$', '#3', '~']], ['l', 'c', 'r']), 'tabular');
eq(tab, '\\begin{tabular}{lcr}\n  \\hline\n  Α \\& Β & 50\\% & x\\_1 \\\\\n  \\hline\n  $x_1$ & \\#3 & \\textasciitilde{} \\\\\n  \\hline\n\\end{tabular}', 'tabular: text escaped, math kept, rules');
const tb = tableAt(tab, 30, 'latex');
eq([tb.format, tb.lines, tb.model.cells, tb.model.align, tb.model.header, tb.simplified],
  ['tabular', 'header', [['Α & Β', '50%', 'x_1'], ['$x_1$', '#3', '~']], ['l', 'c', 'r'], true, false], 'tabular read back');
const grid = tcode(model([['a', 'b'], ['c', 'd']], ['c', 'c']), 'tabular', 'grid');
ok(grid.startsWith('\\begin{tabular}{|c|c|}') && grid.split('\\hline').length - 1 === 3, 'grid: a rule after every row');
eq(tableAt(grid, 25, 'latex').lines, 'grid');
const none = tcode(model([['a', 'b'], ['c', 'd']], ['l', 'l'], false), 'tabular', 'none');
eq(none, '\\begin{tabular}{ll}\n  a & b \\\\\n  c & d\n\\end{tabular}', 'no rules: no trailing \\\\');
for (const f of ['array', 'bmatrix', 'pmatrix']) {
  const c = tcode(model([['1', '\\alpha'], ['x_1', '0']], ['r', 'l']), f);
  ok(!/\\\\\n\\end/.test(c) && c.includes('\\alpha') && c.includes('x_1'), f + ': math cells as typed, no trailing \\\\');
  const r = tableAt('$$\n' + c + '\n$$', 8, 'markdown');
  ok(r === null, f + ': in Markdown, a matrix is edited as math, not as a table');
  const l = tableAt('\\[\n' + c + '\n\\]', 8, 'latex');
  eq([l.format, l.model.cells], [f, [['1', '\\alpha'], ['x_1', '0']]], f + ' read back in LaTeX');
}
eq(tcode(model([['1', '2']], ['r', 'l']), 'array').split('\n')[0], '\\begin{array}{rl}');
ok(tableAt('\\begin{tabular}{p{3cm}l}\na & b\\\\\n\\multicolumn{2}{c}{x}\\\\\n\\end{tabular}', 20, 'latex').simplified, 'unsupported LaTeX is flagged');
eq(tableAt('\\begin{tabular}{ll}\n\\textbf{a} & {b & c} \\\\ d & e\n\\end{tabular}', 20, 'latex').model.cells, [['\\textbf{a}', '{b & c}'], ['d', 'e']], '& inside braces stays in the cell');
const nested = '\\begin{tabular}{l}\nx \\\\\n\\end{tabular} \\begin{tabular}{ll}\n1 & 2\n\\end{tabular}';
eq(tableAt(nested, nested.lastIndexOf('1'), 'latex').model.cells, [['1', '2']], 'the table around the cursor, not the one before it');
// Spreadsheet paste
const grid2 = (t) => run('dtGrid(__t)', { __t: t });
eq(grid2('a\tb\n1\t2\n'), [['a', 'b'], ['1', '2']], 'TSV with a trailing newline');
eq(grid2('"x\ty"\t"say ""hi"""\n"two\nlines"\tz'), [['x\ty', 'say "hi"'], ['two\nlines', 'z']], 'quoted TSV fields (as Excel copies them)');
eq(grid2('a,b,"c,d"\n1,2,3'), [['a', 'b', 'c,d'], ['1', '2', '3']], 'CSV');
eq(grid2('a;b\n1,5;2'), [['a', 'b'], ['1,5', '2']], 'semicolons (decimal commas)');
eq(grid2(''), []);
const filled = run('(()=>{const m=dtModel([["a"]],["l"]);const said=[];dtFill(m,[["1","2"],["3","4"]],0,1,false,s=>said.push(s));return [m.cells,said];})()');
eq(filled, [[['a', '1', '2'], ['', '3', '4']], []], 'paste into a cell grows the table');
const big = run('(()=>{const m=dtModel([["a"]],["l"]);const said=[];dtFill(m,Array.from({length:60},()=>Array(25).fill("x")),0,0,true,s=>said.push(s));return [m.cells.length,m.cells[0].length,said.length];})()');
eq(big, [50, 20, 1], 'limits: 50 rows, 20 columns, with a notice');

// ---------------------------------------------------------------- cover page
const made = [];
class N {
  constructor(tag) { this.tag = tag; this.children = []; this.dataset = {}; this.className = ''; this._text = ''; this.props = {}; made.push(tag);
    this.style = { setProperty: (k, v) => { this.props[k] = v; } }; }
  append(...xs) { this.children.push(...xs); }
  set textContent(v) { this._text = String(v); this.children = []; }
  get textContent() { return this._text + this.children.map((c) => c.textContent).join('|'); }
}
ctx.fakeDoc = { createElement: (t) => new N(t) };
const cover = { style: 'team', brand: 'ΟΜΑΔΑ', title: 'Σήματα & Συστήματα', subtitle: 'Φεβρουάριος 2024', author: 'Α. Λύτης', reviewer_a: '', reviewer_b: 'Β. Ελεγκτής', date: '', tagline: '<b>για φοιτητές</b>', accent: '#7446a7' };
ctx.__c = cover;
const sheet = vm.runInContext('dtCoverSheet(fakeDoc,__c)', ctx);
ok(sheet.textContent.includes('Σήματα & Συστήματα') && sheet.textContent.includes('<b>για φοιτητές</b>'), 'cover texts as text nodes (markup stays text)');
ok(sheet.textContent.includes('Ελεγκτής Α|—'), 'an empty reviewer shows a dash');
eq(sheet.props, { '--dt-accent': '#7446a7' }, 'the accent is a CSS custom property set through CSSOM');
ok(!made.includes('script') && !made.includes('a') && !made.includes('img'), 'no script, link or image elements');
ctx.__c = { ...cover, accent: 'red;background:url(x)' };
eq(vm.runInContext('dtCoverSheet(fakeDoc,__c)', ctx).props, {}, 'an invalid accent is not applied');
const labels = { solver: 'Λύτης', reviewerA: 'Ελεγκτής Α', reviewerB: 'Ελεγκτής Β', nobody: '—' };
const tex = '\\documentclass{article}\n\\usepackage{amsmath}\n\\begin{document}\n\nΚείμενο.\n\\end{document}\n';
const apply = (t, c) => run('dtCoverApply(__t,__c,__l)', { __t: t, __c: c, __l: labels });
const once = apply(tex, cover).text;
ok(once.includes('\\usepackage{xcolor} % desmou:cover\n\\begin{document}\n% desmou:cover begin'), 'xcolor before \\begin{document}, the block right after it');
ok(once.includes('{\\Huge\\bfseries Σήματα \\& Συστήματα\\par}') && once.includes('\\color[HTML]{7446A7}'), 'escaped title, accent colour');
ok(once.includes('\\textbf{Ελεγκτής Α:} & — \\\\') && once.includes('\\itshape <b>για φοιτητές</b>'), 'labels and tagline');
const twice = apply(once, { ...cover, style: 'plain', author: 'Νέος' }).text;
eq(twice.split('% desmou:cover begin').length, 2, 'applying again replaces the block');
eq(twice.split('\\usepackage{xcolor}').length, 2, 'and keeps one xcolor line');
ok(twice.includes('{\\Large Νέος\\par}') && !twice.includes('Ελεγκτής'), 'the plain style');
eq(apply(twice, null).text, tex, 'removing the cover gives back the original text exactly');
const own = '\\documentclass{article}\n\\usepackage[table]{xcolor}\n\\begin{document}\nx\n\\end{document}\n';
ok(!apply(own, cover).text.includes('% desmou:cover\n\\begin'), 'xcolor already loaded: no second line');
const commented = '\\documentclass{article}\n% \\usepackage{xcolor}\n\\begin{document}\nx\n\\end{document}\n';
ok(apply(commented, cover).text.includes('\\usepackage{xcolor} % desmou:cover'), 'a commented-out xcolor does not count');
eq(apply('\\documentclass{article}\n% \\begin{document}\n', cover), { error: 'nodoc' }, 'no \\begin{document}');
// D330: a block and an xcolor line written before the rename carry the earlier name in their
// marker; they are found, replaced by the new block and removed the same way.
const earlier = String.fromCharCode(109, 97, 114, 118, 108);
const before = once.split('desmou:cover').join(earlier + ':cover');
const renewed = apply(before, cover).text;
eq(renewed, once, 'a block under the earlier marker is replaced by the new one, one xcolor line');
eq(apply(before, null).text, tex, 'and removed again byte for byte');
const evil = run('dtCoverTex(__c,__l)', { __c: { ...cover, title: '}\\input{/etc/passwd}{', brand: '\\write18{x}' }, __l: labels });
ok(!/[^\\]\\input\{/.test(evil.replace(/\\textbackslash\{\}/g, '')) && evil.includes('\\textbackslash{}input\\{/etc/passwd\\}'), 'cover text cannot inject TeX');
eq(run('dtCoverValue(__f)', { __f: { ...cover, title: ' a\n\tb ', accent: 'blue', style: 'x' } }).title, 'a b', 'single-line text');
eq(run('dtCoverValue(__f)', { __f: { ...cover, accent: 'blue', style: 'x' } }).style, 'plain', 'an unknown style becomes plain');

// The Navigator knows the tools.
eq(run('["equation","table","cover"].map(id=>NAV_GUIDES.some(g=>g.id===id))'), [true, true, true], 'guides');
eq(run('NAV_INTENTS.some(i=>i.id==="doctools")'), true, 'intent');
console.log(`editor tools: ${checks} checks passed`);
