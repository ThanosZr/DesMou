'use strict';
// Contract test of web/pm.js without a browser (D375, P3): the pure helpers of the private conversations (the plan of the bubbles, the
// unread count, the invitation link check, the safety number groups), the two dictionaries, the icons and the rules of the page's CSP
// (no markup is ever built from a string). Not browser or end-to-end acceptance (tools/pm_e2e.py is).
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const web = (f) => fs.readFileSync(path.join(__dirname, '../web', f), 'utf8');
const context = vm.createContext({ console, lang: 'el', JSON, Math, Number, Set, Map, Object, Array, String, RegExp, Date, Intl, Infinity, Error });
vm.runInContext(web('chat.js'), context);
vm.runInContext(web('pm.js'), context);
const run = (code) => vm.runInContext(code, context);
let checks = 0;
const eq = (a, b, m) => { assert.deepEqual(JSON.parse(JSON.stringify(a)), b, m); checks++; };
const ok = (v, m) => { assert.ok(v, m); checks++; };
const source = web('pm.js');

// ---- the scripts of the page share one global scope: a top-level name pm.js declares is declared by no other script (a second `const` of the
// same name is a SyntaxError that stops the whole script, which is how the first run of the browser test found `pw`).
const declared = (text) => new Set([...text.matchAll(/^(?:async\s+)?(?:function\*?|const|let|var|class)\s+([A-Za-z_$][\w$]*)/gm)].map((m) => m[1]));
const mine = declared(source);
ok(mine.size > 40, 'pm.js declares its functions (' + mine.size + ')');
for (const name of mine) ok(/^(pm|Pm|PM_|pmw$)/.test(name), 'pm.js keeps to its own prefix: ' + name);
for (const src of [...web('index.html').matchAll(/<script[^>]*\bsrc="\/([^"]+)"/g)].map((m) => m[1]).filter((f) => f !== 'pm.js' && fs.existsSync(path.join(__dirname, '../web', f)))) {
  const others = declared(web(src));
  for (const name of mine) ok(!others.has(name), name + ' is declared by pm.js and by ' + src);
}

// ---- the private columns never take the public columns' names: the chat's tests (and any script) look for `.chat-side`, `.chat-log`, `.chat-head`
// and the like and must find exactly one; the first run of the existing chat test in CI found two (strict mode).
const taken = new Set(['chat-side', 'chat-main', 'chat-head', 'chat-log', 'chat-compose', 'chat-input', 'chat-title', 'chat-rail', 'chat-root', 'chat-channels', 'chat-box', 'chat-send']);
for (const [, classes] of source.matchAll(/chat(?:El|Btn)\('[a-z0-9]+',\s*'([^']*)'/g)) for (const c of classes.split(/\s+/).filter(Boolean)) ok(!taken.has(c), 'pm.js makes an element with the public class ' + c);
ok(!/chat-priv/.test(source) && !/chat-priv/.test(web('pm.css')), 'no class borrowed from the public columns is left');

// ---- the words: both languages say the same things, and every word the page asks for exists
const words = run('pmWords');
const keys = (l) => Object.keys(words[l]).sort();
eq(keys('el'), keys('en'), 'English and Greek have the same words');
const used = new Set([...source.matchAll(/\bpmw\('([A-Za-z]+)'/g)].map((m) => m[1]));
ok(used.size > 40, 'the page uses its words (' + used.size + ')');
for (const k of used) { ok(k in words.en && k in words.el, 'the word exists in both languages: ' + k); }
for (const k of Object.keys(words.en)) {
  const holes = (l) => [...words[l][k].matchAll(/\{([a-z]+)\}/g)].map((m) => m[1]).sort();
  eq(holes('el'), holes('en'), 'the same placeholders in both languages: ' + k);
  ok(words.el[k].trim() && words.en[k].trim(), 'no empty word: ' + k);
}
eq(run("pmw('lockNote',{n:'Elena'})").includes('Elena'), true, 'a placeholder is filled');
eq(run("(lang='en', pmw('send'))"), 'Send', 'English');
eq(run("(lang='el', pmw('send'))"), 'Αποστολή', 'Greek');
eq(run("pmw('no such word')"), 'no such word', 'an unknown word shows itself, never an error');
eq(run("pmw('replying',{n:'$&'})").includes('$&'), true, 'a name with replacement patterns is inserted as it is');

// ---- the icons the page draws exist
const icons = new Set([...source.matchAll(/chatIcon\(([^)]*)\)/g)].flatMap((m) => [...m[1].matchAll(/'([a-z]+)'/g)].map((x) => x[1])));
ok(icons.size >= 6, 'the page draws icons');
for (const name of icons) ok(Array.isArray(run('CHAT_ICONS')[name]) && run('CHAT_ICONS')[name].length > 0, 'an icon: ' + name);

// ---- the page's CSP: no markup from strings, no inline style markup, no network or storage besides the local helpers
for (const bad of ['innerHTML', 'outerHTML', 'insertAdjacentHTML', 'document.write', 'eval(', 'new Function', 'setAttribute(\'style\'', 'srcdoc', 'XMLHttpRequest', 'WebSocket', 'sendBeacon'])
  ok(!source.includes(bad), 'pm.js never uses ' + bad);
ok(!/\bfetch\(/.test(source), 'pm.js reaches the server only through api()');
ok(!/localStorage\.(set|get)Item\([^)]*(key|secret|seed|link|text)/i.test(source), 'nothing secret is stored by the page');
for (const [, route] of source.matchAll(/'(\/api\/pm\/[a-z]+)'/g)) ok(['state', 'thread', 'send', 'like', 'sync', 'verify', 'block', 'trust', 'invite', 'revoke', 'accept', 'remove', 'rehearsal', 'relay'].includes(route.split('/').pop()), 'a route the server has: ' + route);

// ---- helpers
eq(run("pmUnreadTotal({friends:[{unread:2},{unread:3,blocked:true},{unread:1}]})"), 3, 'a blocked friend does not count as unread');
eq(run('[pmUnreadTotal(null), pmUnreadTotal({}), pmUnreadTotal({friends:[]})]'), [0, 0, 0], 'no data, no unread');
eq(run("pmSafetyGroups('11111 22222  33333\\n44444')"), ['11111', '22222', '33333', '44444'], 'a safety number is split into its groups');
eq(run('[pmSafetyGroups(null), pmSafetyGroups(7), pmSafetyGroups("")]'), [[], [], []], 'a missing safety number has no groups');
const link = 'desmou://invite/' + 'A1b2_-'.repeat(20);
eq(run(`[pmLinkLooksRight(${JSON.stringify(link)}), pmLinkLooksRight('  ' + ${JSON.stringify(link)} + '\\n'), pmLinkLooksRight('desmou://invite/short'), pmLinkLooksRight('https://example.org/' + 'a'.repeat(60)), pmLinkLooksRight('desmou://invite/' + '!'.repeat(60)), pmLinkLooksRight(null), pmLinkLooksRight('desmou://invite/' + 'a'.repeat(5000))]`),
  [true, true, false, false, false, false, false], 'only an invitation link passes the page check (the server checks it for real)');
eq(run("pmExcerpt('  a\\n\\n b   c ')"), 'a b c', 'an excerpt is one line');
eq(run("[...pmExcerpt('x'.repeat(200), 20)].length"), 20, 'an excerpt has a bound');
eq(run("pmExcerpt('😀'.repeat(50), 10)"), '😀'.repeat(9) + '…', 'an excerpt never cuts a character in half');
eq(run('[pmExcerpt(null), pmExcerpt(undefined)]'), ['', ''], 'no text, no excerpt');

// ---- the plan of the bubbles: day dividers, and where a run of one author starts and ends
const T = (d, h, mi) => new Date(2026, 11, d, h, mi).getTime();
const msgs = [
  { id: 'a', mine: false, at: T(5, 10, 0) }, { id: 'b', mine: false, at: T(5, 10, 3) }, { id: 'c', mine: false, at: T(5, 10, 20) },
  { id: 'd', mine: true, at: T(5, 10, 21) }, { id: 'e', mine: true, at: T(5, 23, 59) }, { id: 'f', mine: true, at: T(6, 0, 1) },
];
context.msgs = msgs; context.noon = T(7, 12, 0);
const plan = run('pmPlan(msgs, noon)').map((r) => r.type === 'day' ? 'day' : r.m.id + (r.first ? '^' : '') + (r.last ? '$' : ''));
eq(plan, ['day', 'a^', 'b$', 'c^$', 'd^$', 'e^$', 'day', 'f^$'], 'runs: within 5 minutes and one author; a new day starts a new run and a divider');
eq(run('pmPlan([], noon)'), [], 'no messages, no rows');
eq(run('pmPlan([{id:"x",mine:true,at:noon}], noon).map((r)=>r.type==="day"?r.label:r.m.id)'), [run('cw("today")'), 'x'], 'today is called today');
eq(run('pmPlan([{id:"x",mine:true,at:noon-86400000}], noon)[0].label'), run('cw("yesterday")'), 'yesterday is called yesterday');
const alternating = [{ id: 'p', mine: false, at: T(5, 9, 0) }, { id: 'q', mine: true, at: T(5, 9, 1) }, { id: 'r', mine: false, at: T(5, 9, 2) }];
context.alternating = alternating;
eq(run('pmPlan(alternating, noon).filter((r)=>r.type==="msg").map((r)=>[r.first,r.last])'), [[true, true], [true, true], [true, true]], 'authors that alternate never join');

// ---- the page's functions exist where the chat calls them
for (const name of ['pmBuild', 'pmDraw', 'pmRailButton', 'pmEnter', 'pmLeave', 'pmRedraw', 'pmOpen', 'pmSend', 'pmLike', 'pmRehearse', 'pmInviteDialog', 'pmAcceptDialog', 'pmVerifyDialog', 'pmRelayDialog'])
  eq(run(`typeof ${name}`), 'function', name);
eq(run('chat.mode'), 'public', 'the chat starts in its public mode');
const chatSource = web('chat.js');
for (const hook of ['pmBuild(panel._chat)', 'pmRailButton()', "chat.mode==='pm'", "classList.toggle('pm-mode'"]) ok(chatSource.includes(hook), 'chat.js is hooked: ' + hook);
// the private columns are reached only through these two hooks: nothing else of chat.js knows them
ok(chatSource.split('\n').filter((l) => /\bpm[A-Z]/.test(l)).length <= 6, 'chat.js keeps its knowledge of the private area to a few hooks');

console.log(`pm.js contract: ${checks} checks passed`);
