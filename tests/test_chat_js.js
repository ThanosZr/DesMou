'use strict';
// Contract test of web/chat.js without a browser (USER D186): channel names, the message plan
// (groups, days, the "new" divider), followed courses, the sidebar layout, reply excerpts and the
// words. Not browser or end-to-end acceptance (tools/chat_e2e.py is).
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const web = (f) => fs.readFileSync(path.join(__dirname, '../web', f), 'utf8');
const context = vm.createContext({ console, lang: 'el', JSON, Math, Number, Set, Map, Object, Array, String, RegExp, Date, Intl, Infinity });
vm.runInContext(web('chat.js'), context);
const run = (code) => vm.runInContext(code, context);
let checks = 0;
const eq = (a, b, m) => { assert.deepEqual(JSON.parse(JSON.stringify(a)), b, m); checks++; };

// Discord-style names: lower case, dashes, any script, at most 50 characters, never a dash at an end.
for (const [typed, slug] of [['Σήματα και Συστήματα', 'σήματα-και-συστήματα'], ['  Ψηφιακά Κυκλώματα  2025!! ', 'ψηφιακά-κυκλώματα-2025'],
  ['Off Topic', 'off-topic'], ['a/b.c,d', 'a-b-c-d'], ['--x--', 'x'], ['###', ''], ['Θέμα_3 (λύσεις)', 'θέμα_3-λύσεις'], ['ΑΒΓ', 'αβγ'],
  ['x'.repeat(49) + ' y', 'x'.repeat(49)], ['emoji 🎉 ok', 'emoji-ok']])
  eq(run(`chatSlug(${JSON.stringify(typed)})`), slug, typed);
// A slug always passes the backend's rule (desmou.community.chat.channel_name).
for (const typed of ['Ά Β', 'test--x', 'Ω_ω-1', ' - ', 'ﬁ ligature', 'İstanbul']) {
  const s = run(`chatSlug(${JSON.stringify(typed)})`);
  assert.ok(s === '' || (s === s.toLowerCase() && !/^-|-$|--/.test(s) && [...s].length <= 50 && /^[\p{L}\p{N}_-]+$/u.test(s)), typed + ' -> ' + s); checks++;
}
// Course channels.
eq(run(`[chatCourseChannel('ntua-ece:course:3008'), chatCourseChannel('x:3008'), chatCourseId('course:3008'), chatCourseId('ch:general')]`),
  ['course:3008', null, 'ntua-ece:course:3008', null], 'course channel ids');
eq(run(`[chatInitials('Nyquist'), chatInitials('Ada Lovelace'), chatInitials(''), chatInitials('  μαρία  ')]`), ['N', 'AL', '?', 'Μ'], 'initials');

// The plan of a message list.
const T = Date.UTC(2026, 10, 28, 10, 0);
const msgs = [
  { id: 'a', author: 'me', at: T, seq: 1, reply: null },
  { id: 'b', author: 'me', at: T + 60e3, seq: 2, reply: null }, // same author within 7 min: no head
  { id: 'c', author: 'me', at: T + 9 * 60e3, seq: 3, reply: null }, // 8 minutes later: head
  { id: 'd', author: 'x', at: T + 10 * 60e3, seq: 4, reply: null }, // other author, unread
  { id: 'e', author: 'x', at: T + 11 * 60e3, seq: 5, reply: 'a' }, // a reply always starts a group
  { id: 'f', author: 'x', at: T + 26 * 3600e3, seq: 6, reply: null }, // next day
];
const plan = run(`chatPlan(${JSON.stringify(msgs)}, 'me', 3)`).map((r) => r.t === 'msg' ? r.m.id + (r.head ? '*' : '') : r.t);
eq(plan, ['day', 'a*', 'b', 'c*', 'new', 'd*', 'e*', 'day', 'f*'], 'plan');
eq(run(`chatPlan(${JSON.stringify(msgs)}, 'me', 9).filter(r => r.t === 'new').length`), 0, 'nothing new when all is read');
eq(run(`chatPlan(${JSON.stringify(msgs.slice(0, 3))}, 'me', 0).filter(r => r.t === 'new').length`), 0, 'own messages are never "new"');
eq(run(`chatPlan([], 'me')`), [], 'empty');
// Day labels.
eq(run(`[chatDayLabel(${T}, ${T + 3600e3}), chatDayLabel(${T}, ${T + 24 * 3600e3})]`), ['Σήμερα', 'Χθες'], 'today / yesterday');
context.lang = 'en';
eq(run(`[chatDayLabel(${T}, ${T}), chatDayLabel(${T}, ${T + 24 * 3600e3})]`), ['Today', 'Yesterday'], 'English labels');
assert.match(run(`chatDayLabel(${T}, ${T + 9 * 24 * 3600e3})`), /2026/); checks++;
context.lang = 'el';
assert.match(run(`chatClock(${T})`), /^\d\d:\d\d$/, '24-hour clock'); checks++;
// Reply excerpts: one line, no Markdown marks, bounded.
eq(run(`chatExcerpt('Καλησπέρα! **flip-flops**;\\n\`\`\`\\ncode\\n\`\`\` τέλος')`), 'Καλησπέρα! flip-flops; ⌨ τέλος', 'excerpt');
eq([...run(`chatExcerpt('α'.repeat(300))`)].length, 140, 'excerpt bound');

// Line breaks kept outside code and math blocks.
const breaks = (text) => run('chatBreaks(' + JSON.stringify(text) + ')');
eq(breaks('ένα\nδύο\n\nτρία'), 'ένα  \nδύο\n\nτρία', 'hard breaks');
eq(breaks('α\n```\nx\ny\n```\nβ'), 'α  \n```\nx\ny\n```\nβ', 'not inside code');
eq(breaks('$$\na\nb\n$$\nγ'), '$$\na\nb\n$$\nγ', 'not inside display math');
eq(breaks('$$x$$\nδ'), '$$x$$  \nδ', 'one-line display math');
// Followed courses: favourites, plus followed, minus unfollowed.
eq(run(`[...chatFollowedSet({follow: ['c2'], unfollow: ['c1']}, ['c1', 'c3'])].sort()`), ['c2', 'c3'], 'followed');
eq(run(`[...chatFollowedSet(undefined, ['c1'])]`), ['c1'], 'favourites only');
// The sidebar layout: state categories, then semester categories of followed courses.
const state = {
  categories: [{ id: 'cat:general', kind: 'general', name: null, key: 'general' }, { id: 'u1', kind: 'user', name: 'Εργαστήρια', key: null }],
  channels: [{ id: 'ch:general', cat: 'cat:general', key: 'general', kind: 'text' }, { id: 'x1', cat: 'u1', name: 'λογική', kind: 'text' }],
  courses: [{ id: 'course:2', topic: 'Θέμα' }],
};
const courses = [{ id: 'ntua-ece:course:1', title: 'Φυσική', semesters: [1] }, { id: 'ntua-ece:course:2', title: 'Ανάλυση', semesters: [1, 2] },
  { id: 'ntua-ece:course:3', title: 'Χωρίς εξάμηνο', semesters: [] }, { id: 'ntua-ece:course:4', title: 'Όχι', semesters: [3] }];
const layout = run(`chatLayout(${JSON.stringify(state)}, ${JSON.stringify(courses)}, new Set(['ntua-ece:course:1', 'ntua-ece:course:2', 'ntua-ece:course:3']))`);
eq(layout.map((c) => [c.id, c.channels.map((x) => x.id)]), [['cat:general', ['ch:general']], ['u1', ['x1']], ['sem:1', ['course:2', 'course:1']], ['sem:0', ['course:3']]], 'layout');
eq(layout[2].channels[0].topic, 'Θέμα', 'a course channel keeps its topic');
eq(run(`chatLayout(null, [], new Set())`), [], 'no state');
// D211: tools only on one's own channels and categories; the per-pseudonym limits.
const mineState = { ...state, categories: [state.categories[0], { ...state.categories[1], mine: true }] };
eq(run(`chatLayout(${JSON.stringify(mineState)}, [], new Set()).map((c) => c.mine)`), [false, true], 'a category keeps `mine`');
eq(run(`[chatMine({mine: true}), chatMine({mine: false}), chatMine({}), chatMine(null), chatMine({mine: 'yes'})]`), [true, false, false, false, false], 'mine');
const lim = { limits: { channels_per_author: 10, categories_per_author: 3 } };
eq(run(`[chatRoom(${JSON.stringify({ ...lim, owned: { channels: 9, categories: 3 } })}, 'channel'), chatRoom(${JSON.stringify({ ...lim, owned: { channels: 9, categories: 3 } })}, 'category'),
  chatRoom(${JSON.stringify({ ...lim, owned: { channels: 10, categories: 0 } })}, 'channel'), chatRoom(null, 'channel')]`), [true, false, false, true], 'room left');
eq(run(`cw('limitChannels', {n: 10})`), 'Ένα ψευδώνυμο έχει έως 10 κανάλια. Διάγραψε ένα δικό σου για να φτιάξεις άλλο.', 'limit (el)');
// Names of channels and categories in both languages.
eq(run(`[chatChannelName({key: 'general'}), chatChannelName({name: 'λογική', key: null}), chatChannelName({id: 'course:9', course: {title: 'Σήματα και Συστήματα'}})]`),
  ['γενικά', 'λογική', 'σήματα-και-συστήματα'], 'channel names (el)');
eq(run(`[chatCategoryName({kind: 'semester', sem: 3}), chatCategoryName({kind: 'semester', sem: 0}), chatCategoryName({kind: 'general', key: 'general'}), chatCategoryName({kind: 'user', name: 'Ομάδες'})]`),
  ['Εξάμηνο 3', 'Άλλα μαθήματα', 'Γενικά', 'Ομάδες'], 'category names (el)');
context.lang = 'en';
eq(run(`[chatChannelName({key: 'offtopic'}), chatChannelTopic({key: 'questions'}).length > 10, cw('message', {n: 'general'})]`), ['off-topic', true, 'Message #general'], 'English');
context.lang = 'el';
// Every Greek word has an English one and the reverse; placeholders match.
const el = run('chatWords.el'), en = run('chatWords.en');
eq(Object.keys(el).filter((k) => !(k in en)), [], 'el ⊆ en');
eq(Object.keys(en).filter((k) => !(k in el)), [], 'en ⊆ el');
for (const k of Object.keys(en)) { const ph = (s) => (s.match(/\{[a-z]\}/g) || []).sort().join(); assert.equal(ph(el[k]), ph(en[k]), k); checks++; }
// D330: the browser keys are 'desmou.<name>'; one saved under the earlier name is moved once.
const store = new Map(), earlier = String.fromCharCode(109, 97, 114, 118, 108);
context.localStorage = { getItem: (k) => (store.has(k) ? store.get(k) : null), setItem: (k, v) => store.set(k, String(v)), removeItem: (k) => store.delete(k) };
store.set(earlier + '.chat.channel', 'ch:questions');
eq(run("chatStored('chat.channel')"), 'ch:questions', 'a key saved before the rename is read');
eq([...store.entries()], [['desmou.chat.channel', 'ch:questions']], 'and moved to the new key, the old one removed');
store.set('desmou.chat.localNote', 'seen'); store.set(earlier + '.chat.localNote', 'other');
eq(run("chatStored('chat.localNote')"), 'seen', 'the new key wins; the old one is left alone');
delete context.localStorage;
eq(run("chatStored('chat.channel')"), null, 'no storage: nothing, never an error');
// D5: a second chatLoad while the state is on its way waits for it (the cards open the chat from anywhere: chatOpen found no state when the view's own load was in flight).
(async () => {
  const requests = [];
  let answer;
  context.api = (url) => { requests.push(url); return url === '/api/chat/state' ? new Promise((resolve) => { answer = () => resolve({ prefs: { follow: [], unfollow: [], read: {} } }); }) : Promise.resolve({ messages: [], more: false }); };
  run("chatDrawAll = () => {}; chatMarkRead = () => {}; chatPollSchedule = () => {}; chatChannel = () => ({ id: 'ch:general' }); chat.state = null; chat.current = null;");
  const first = run('chatLoad()'), second = run('chatLoad()');
  eq(run('chat.loading'), true, 'the load is in flight');
  answer();
  await second;
  eq([run('chat.state !== null'), run('chat.loading'), run('chat.pending')], [true, false, null], 'the second call returns when the state is there');
  await first;
  eq(requests.filter((u) => u === '/api/chat/state').length, 1, 'one request for the two calls');
  // A failed load leaves no state; chatOpen to a course then does nothing (and does not throw).
  context.api = () => Promise.reject(new Error('down'));
  run('chat.state = null; chat.current = null; workspaceOpen = () => {};');
  await run("chatOpen('ntua-ece:course:3008')");
  eq([run('chat.state'), run('chat.failed')], [null, true], 'a failed load: no state, no throw');
  console.log(`chat JS contract: ${checks} checks passed`);
})().catch((e) => { console.error(e); process.exit(1); });
