'use strict';
// Contract test of find and replace (web/findbar.js, T007 slice 8, D144) without a browser: the
// accent folding maps every match back to the exact source characters (precomposed and
// decomposed Greek, characters outside the BMP); match case, whole word and regular expressions
// (Unicode, the Greek final sigma under case folding); empty matches skipped; invalid expressions
// reported; replacement groups read from the source; "Replace all" with its bound.
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const read = (f) => fs.readFileSync(path.join(__dirname, '../web', f), 'utf8');
let checks = 0;
const ok = (v, m) => { assert.ok(v, m); checks++; };
const eq = (a, b, m) => { assert.deepEqual(a, b, m); checks++; };

const source = read('findbar.js');
const code = source.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '');
for (const banned of ['innerHTML', 'outerHTML', 'insertAdjacentHTML', 'document.write', 'eval(', 'new Function', 'createContextualFragment', 'DOMParser', "setAttribute('style"])
  ok(!code.includes(banned), 'findbar.js must not use ' + banned);

const ctx = vm.createContext({ console, lang: 'el', JSON, Math, Number, Set, Map, Object, Array, String, RegExp, Promise });
vm.runInContext(read('findbar.js'), ctx);
const run = (expr, vars = {}) => { Object.assign(ctx, vars); return JSON.parse(vm.runInContext('JSON.stringify(' + expr + ')', ctx)); };
const scan = (text, q, opts = {}) => run('fbScan(__t,__q,__o)', { __t: text, __q: q, __o: opts });
const spans = (text, q, opts = {}) => scan(text, q, opts).matches.map((m) => text.slice(m.a, m.b));

// ---------------------------------------------------------------- folding
const f = run('fbFold(__t)', { __t: 'Τάση ά' });
eq(f.text, 'Ταση α', 'accents removed');
eq([f.map.length, f.end.length], [6, 6], 'one entry per folded unit');
const dec = 'άβγ'; // decomposed ά
const fd = run('fbFold(__t)', { __t: dec });
eq([fd.text, fd.map, fd.end], ['αβγ', [0, 2, 3], [2, 3, 4]], 'a lone combining mark joins the previous character');
const emoji = 'x😀ά';
const fe = run('fbFold(__t)', { __t: emoji });
eq([fe.text, fe.map, fe.end], ['x😀α', [0, 1, 1, 3], [1, 3, 3, 4]], 'surrogate pairs keep both units mapped');

// ---------------------------------------------------------------- matching
const greek = 'Η τάση V και η ΤΑΣΗ, τασεις και ταση.';
eq(spans(greek, 'ταση'), ['τάση', 'ΤΑΣΗ', 'ταση'], 'accents and case ignored by default');
eq(spans(greek, 'τασ'), ['τάσ', 'ΤΑΣ', 'τασ', 'τασ'], 'a prefix finds τασεις too');
eq(spans(greek, 'τασ', { word: true }), [], 'whole word: no prefix');
eq(spans(greek, 'ταση', { word: true }), ['τάση', 'ΤΑΣΗ', 'ταση'], 'whole word');
eq(spans(greek, 'ταση', { accents: false }), ['ΤΑΣΗ', 'ταση'], 'accents kept: τάση is not ταση, case still ignored');
eq(spans(greek, 'ΤΑΣΗ', { matchCase: true }), ['ΤΑΣΗ'], 'match case');
eq(spans(greek, 'τάση', { accents: true }), ['τάση', 'ΤΑΣΗ', 'ταση'], 'an accented query also ignores accents');
eq(spans('Ο νόμος του Ohm: ΝΌΜΟΣ', 'νομος'), ['νόμος', 'ΝΌΜΟΣ'], 'final sigma and capital sigma under case folding');
eq(spans(dec + ' αβ', 'αβ'), [dec.slice(0, 3), 'αβ'], 'a decomposed source letter is matched whole');
eq(spans('a.b axb', 'a.b'), ['a.b'], 'plain text: the dot is literal');
eq(spans('(x) [y] $z$ \\frac', '\\frac'), ['\\frac'], 'backslash literal');
eq(spans('$x$ and $y$', '$'), ['$', '$', '$', '$'], 'dollar literal');
eq(spans('I1 = 2 A, I2 = 3 A', 'I(\\d) = (\\d)', { regex: true }), ['I1 = 2', 'I2 = 3'], 'regular expression');
eq(spans('ab', 'x*', { regex: true }), [], 'empty matches are skipped');
eq(spans('a😀b😀', '😀'), ['😀', '😀'], 'astral characters');
ok(scan('x', '(', { regex: true }).error.length > 0, 'an invalid expression is reported');
eq(scan('x', '(', { regex: false }).error, '', 'the same text is fine as plain text');
eq(scan('abc', '').matches, [], 'an empty query finds nothing');
eq(scan('x'.repeat(10), 'x', {}).matches.length, 10);
const many = run('fbScan(__t,"x",{},5)', { __t: 'x'.repeat(10) });
eq([many.matches.length, many.more], [5, true], 'bounded, with "more"');
eq(scan('a', 'a'.repeat(1001)).error, 'length', 'query length bound');
eq(spans('Ά ά Α α', 'α', { accents: true, matchCase: true }), ['ά', 'α'], 'accents ignored, case kept (Ά and Α are capitals)');

// ---------------------------------------------------------------- replacing
const all = (text, q, r, opts = {}) => run('fbReplaceAllText(__t,__q,__r,__o)', { __t: text, __q: q, __r: r, __o: opts });
eq(all('Τάση ταση ΤΑΣΗ', 'ταση', 'ρεύμα'), { text: 'ρεύμα ρεύμα ρεύμα', count: 3, error: '', more: false }, 'replace all, accents and case ignored');
eq(all('cost $5', '$5', '$$10').text, 'cost $$10', 'plain replacement is literal ($ not special)');
eq(all('I1 = 2', 'I(\\d) = (\\d)', 'I_$1 = $2\\,A', { regex: true }).text, 'I_1 = 2\\,A', 'groups');
eq(all('ab', '(?<x>a)(b)', '$<x>-$2-$&-$$-$3', { regex: true }).text, 'a-b-ab-$-$3', 'named group, whole match, dollar, missing group kept');
eq(all('Τάση', '(τα)(ση)', '$2$1', { regex: true }).text, 'σηΤά', 'groups keep the source accents and case');
eq(all('abcdefghijkl', '(a)(b)(c)(d)(e)(f)(g)(h)(i)(j)(k)', '$11|$1', { regex: true }).text, 'k|al', 'two-digit groups');
eq(all('a b', 'x', 'y'), { text: 'a b', count: 0, error: '', more: false }, 'nothing found');
eq(all('a', '(', 'y', { regex: true }).count, 0, 'invalid expression replaces nothing');
eq(all('x1 x2 x3', 'x', 'y', {}).text, 'y1 y2 y3');
eq(run('fbIndexAt(__m,__p)', { __m: [{ a: 2 }, { a: 8 }], __p: 3 }), 1, 'first match at or after the cursor');
eq(run('fbIndexAt(__m,__p)', { __m: [{ a: 2 }, { a: 8 }], __p: 9 }), 0, 'wraps to the first');
eq(run('fbIndexAt([],0)'), -1);
// Multi-line text: positions are UTF-16 offsets of the textarea value.
const doc = '# Θέμα\n\nΑπό τον νόμο $I = V/R$\nκαι πάλι νομος.\n';
eq(scan(doc, 'νομο').matches.map((m) => [m.a, m.b]), [[doc.indexOf('νόμο'), doc.indexOf('νόμο') + 4], [doc.indexOf('νομος'), doc.indexOf('νομος') + 4]], 'source offsets');
ok(Object.keys(run('fbWords.el')).every((k) => k in run('fbWords.en')), 'same keys in Greek and English');

// ---------------------------------------------------------------- property (checks per piece, D093/D157)
// Random Greek/Latin texts with precomposed and decomposed accents, final sigma, characters outside
// the BMP and lone combining marks: with "ignore accents" every match is the exact source span of
// the query (the same RegExp on the span's own folding), matches never overlap, never start or end
// inside a surrogate pair, never leave a combining mark behind, and "Replace all" equals replacing
// those exact ranges. 20 000 texts locally (31 896 checks, no failure); 3 000 here, fixed seed.
{
  let seed = 157;
  const rnd = () => { seed = (seed * 1103515245 + 12345) % 2147483648; return seed / 2147483648; };
  const pick = (a) => a[Math.floor(rnd() * a.length)];
  const atoms = ['α', 'ά', 'ά', 'Ά', 'Ά', 'σ', 'ς', 'Σ', 'ι', 'ϊ', 'ΐ', 'ΐ', 'ε', 'έ', 'e', 'é', 'é', 'E', 'ο', 'ό', 'Ω', 'ώ',
    '𝑥', '😀', ' ', '\n', '$', '\\', 'x', 'X', '́', 'ß', 'İ', 'ﬁ', 'Å', 'Å'];
  const strip = (s) => s.normalize('NFD').replace(/\p{M}/gu, '');
  const esc = (s) => s.replace(/[.*+?^${}()|[\]\\/]/g, '\\$&');
  let matched = 0;
  for (let i = 0; i < 3000; i++) {
    const text = Array.from({ length: 1 + Math.floor(rnd() * 40) }, () => pick(atoms)).join('');
    const q = Array.from({ length: 1 + Math.floor(rnd() * 3) }, () => pick(atoms.filter((a) => a !== '́' && a !== '\n'))).join('');
    const opts = { matchCase: rnd() < 0.3, word: false, regex: false, accents: true };
    const res = run('fbScan(__t,__q,__o)', { __t: text, __q: q, __o: opts });
    let last = -1;
    for (const m of res.matches) {
      const span = text.slice(m.a, m.b), first = text.charCodeAt(m.a), end = text.charCodeAt(m.b - 1);
      if (!(m.a >= last && m.a < m.b) || (first >= 0xdc00 && first <= 0xdfff) || (end >= 0xd800 && end <= 0xdbff) || /^\p{M}/u.test(text.slice(m.b, m.b + 1))
          || !new RegExp('^(?:' + esc(strip(q)) + ')$', 'u' + (opts.matchCase ? '' : 'i')).test(strip(span)))
        assert.fail('match ' + JSON.stringify({ text, q, opts, a: m.a, b: m.b, span }));
      last = m.b; matched++;
    }
    let expect = text;
    for (const m of [...res.matches].reverse()) expect = expect.slice(0, m.a) + '<>' + expect.slice(m.b);
    eq(run('fbReplaceAllText(__t,__q,"<>",__o).text', { __t: text, __q: q, __o: opts }), expect, 'replace all: ' + JSON.stringify({ text, q }));
  }
  ok(matched > 1000, 'the property saw matches (' + matched + ')');
}
console.log('find and replace: ' + checks + ' checks passed');
