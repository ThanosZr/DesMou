'use strict';
// Contract test of the Markdown preview (web/markdown.js, T007 slice 1) without a browser:
// block and inline structure, math delimiters, raw HTML kept as text, comments left out,
// links and images never followed or loaded, bounded nesting, and a DOM built with
// createElement/textContent only (a minimal fake document records every node it makes).
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const read = (f) => fs.readFileSync(path.join(__dirname, '../web', f), 'utf8');
const source = read('markdown.js'), docs = read('docs.js');
let checks = 0;
const ok = (v, m) => { assert.ok(v, m); checks++; };
const eq = (a, b, m) => { assert.deepEqual(a, b, m); checks++; };

const code = (text) => text.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, ''); // comments may name what is avoided
for (const [file, code_] of [['markdown.js', code(source)], ['docs.js', code(docs)]])
  for (const banned of ['innerHTML', 'outerHTML', 'insertAdjacentHTML', 'document.write', 'eval(', 'new Function', 'createContextualFragment', 'DOMParser'])
    ok(!code_.includes(banned), file + ' must not use ' + banned);

const ctx = vm.createContext({ console });
vm.runInContext(source, ctx);
const parse = (s) => JSON.parse(vm.runInContext('JSON.stringify(mdParse(' + JSON.stringify(s) + '))', ctx));
const kinds = (s) => parse(s).map((b) => b.t);

eq(kinds('# A\n\npara\n\n> q\n\n- a\n- b\n\n1. x\n\n---\n\n```js\ncode\n```\n\n$$\nx\n$$\n\n\\[\ny\n\\]\n\n| a | b |\n|---|:-:|\n| 1 | 2 |'),
  ['h', 'p', 'quote', 'list', 'list', 'hr', 'code', 'math', 'math', 'table']);
eq(parse('Title\n=====\n\nSub\n---')[0], { t: 'h', level: 1, inl: [{ t: 'text', v: 'Title' }], line: 1, end: 2 });
eq(parse('Title\n=====\n\nSub\n---')[1].level, 2);
const p = parse('Από $I=\\frac{V}{R}$ και \\(x^2\\), κόστος 5$ και 3$ ακόμη, και $$a+b$$.')[0].inl;
eq(p.filter((n) => n.t === 'math').map((n) => [n.v, n.display]), [['I=\\frac{V}{R}', false], ['x^2', false], ['a+b', true]]);
ok(p.some((n) => n.t === 'text' && n.v.includes('5$ και 3$')), 'currency is not math');
eq(parse('\\$5 and \\*not em\\*')[0].inl, [{ t: 'text', v: '$5 and *not em*' }]);
eq(parse('snake_case_name *em* **strong** ***both*** ~~del~~ `a*b*`')[0].inl.map((n) => n.t), ['text', 'em', 'text', 'strong', 'text', 'strong', 'text', 'del', 'text', 'code']);
const html = parse('<script>alert(1)</script> <img src=x onerror=alert(1)>')[0].inl;
eq(html, [{ t: 'text', v: '<script>alert(1)</script> <img src=x onerror=alert(1)>' }], 'raw HTML stays text');
eq(kinds('<!-- hidden\nmore -->\n\nvisible'), ['p']);
eq(parse('a <!-- c --> b')[0].inl, [{ t: 'text', v: 'a  b' }]);
const link = parse('[κείμενο](javascript:alert(1)) ![alt](http://example.org/x.png)')[0].inl;
eq(link.map((n) => n.t), ['link', 'text', 'img']);
eq(link[0].href, 'javascript:alert(1)'); // kept only as a tooltip; never an href
const list = parse('- a\n  - nested\n- b\n\n  para of b')[0];
eq([list.t, list.items.length, list.items[0][1].t, list.loose], ['list', 2, 'list', true]);
eq(parse('3. c\n4. d')[0].start, 3);
const table = parse('| x | y |\n|:--|--:|\n| `a|b` | $z$ |')[0];
eq([table.align, table.rows[0][0][0], table.rows[0][1][0].t], [['left', 'right'], { t: 'code', v: 'a|b' }, 'math']);
eq(parse('line one  \nline two\\\nline three')[0].inl.filter((n) => n.t === 'br').length, 2);
// Bounded: deep nesting and huge input do not throw or recurse without limit.
ok(parse('>'.repeat(200) + ' deep').length === 1, 'deep quotes bounded');
ok(parse('['.repeat(5000) + 'x').length === 1, 'unbalanced brackets bounded');
ok(parse('*'.repeat(10000)).length === 1, 'emphasis runs bounded');
const t0 = Date.now(); parse(Array.from({ length: 5000 }, (_, i) => `- item ${i} with $x_${i}$ and **bold**`).join('\n')); ok(Date.now() - t0 < 2000, 'large list parses quickly');

// DOM building with a minimal fake document: only createElement / createTextNode / textContent.
const made = [];
class N {
  constructor(tag) { this.tag = tag; this.children = []; this.dataset = {}; this.className = ''; this._text = ''; made.push(tag); }
  append(...xs) { for (const x of xs) { if (x.tag === '#fragment') this.children.push(...x.children); else this.children.push(x); } }
  set textContent(v) { this._text = String(v); this.children = []; }
  get textContent() { return this._text + this.children.map((c) => c.textContent).join(''); }
}
const fakeDoc = { createElement: (t) => new N(t), createTextNode: (v) => { const n = new N('#text'); n._text = v; return n; }, createDocumentFragment: () => new N('#fragment') };
ctx.fakeDoc = fakeDoc;
const frag = vm.runInContext('mdRender("# T\\n\\n<b>x</b> $a$\\n\\n$$\\nb\\n$$", fakeDoc)', ctx);
eq(frag.children.map((c) => c.tag), ['h1', 'p', 'div']);
eq(frag.children[1].children.map((c) => c.tag), ['#text', 'span']);
eq(frag.children[1].children[0].textContent, '<b>x</b> ');
eq([frag.children[1].children[1].dataset.tex, frag.children[1].children[1].className], ['a', 'md-math']);
eq([frag.children[2].dataset.tex, frag.children[2].className], ['b', 'md-math md-display']);
ok(!made.includes('script') && !made.includes('a') && !made.includes('img') && !made.includes('iframe'), 'no script, anchor, image or frame elements');

// KaTeX is called with trust off and bounded expansion.
ok(/trust:false/.test(source) && /maxExpand:1000/.test(source) && /throwOnError:false/.test(source), 'KaTeX options');
console.log(`markdown preview: ${checks} checks passed`);
