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
const ok = (v, m) => { assert.ok(v, m); checks++; };

for (const [typed,query] of [['  @Navigator: ψάξε στο chat σήματα','ψάξε στο chat σήματα'],
  ['@NAVIGATOR open the chat','open the chat'],['@Navigator',''],['@Navigator#1234 hello',null],
  ['hello @Navigator',null],['@Navigator2 hello',null]]) {
  eq(run('chatPrivateQuery('+JSON.stringify(typed)+')'),query,typed);
}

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
// D340 (D6): the thread of an exam session is the channel exam:<course number>:<year>:<period>; the same list of ids as the Python model reads.
const corpus = JSON.parse(fs.readFileSync(path.join(__dirname, '../fixtures/thread_ids.json'), 'utf8'));
for (const ch of corpus.valid) {
  const parts = run(`chatThreadParts(${JSON.stringify(ch)})`);
  ok(parts && parts.channel === 'course:' + parts.course.split(':').at(-1), 'a thread id: ' + ch);
  eq(run(`chatThreadChannel(${JSON.stringify(parts.course)}, ${JSON.stringify(parts.year)}, ${JSON.stringify(parts.period)})`), ch, 'its parts name it again: ' + ch);
}
for (const ch of corpus.invalid) eq(run(`chatThreadParts(${JSON.stringify(ch)})`), null, 'not a thread id: ' + JSON.stringify(ch));
for (const a of corpus.anchors) eq(run(`chatThreadChannel(${JSON.stringify(a.course)}, ${JSON.stringify(a.year)}, ${JSON.stringify(a.period)})`), a.id, 'an exam session: ' + JSON.stringify(a));
eq(run('[chatThreadParts(undefined), chatThreadParts(null), chatThreadParts(7), chatThreadChannel(undefined, 2025, "a")]'), [null, null, null, null], 'no id, no thread, never an error');
eq(run("chatThreadParts('exam:3008:2025:winter-degree')"), { course: 'ntua-ece:course:3008', channel: 'course:3008', year: '2025', period: 'winter-degree' }, 'the parts of a thread');
// What a thread is in the chat: a channel that is not in the list, named by its course and its exam session; its course's row is the one shown.
context.data = { courses: [{ id: 'ntua-ece:course:3008', title: 'Ψηφιακή Επεξεργασία' }] };
context.shellExamLabel = (cid, year, period) => `Χειμερινή ${year}`;
context.dockMounts = new Map();
const T1 = { id: 'exam:3008:2025:winter-degree', course: 'course:3008', year: 2025, period: 'winter-degree', count: 3, last_seq: 9, last_at: 1, unread: 1 };
const T2 = { id: 'exam:3008:2024:resit', course: 'course:3008', year: 2024, period: 'resit', count: 1, last_seq: 4, last_at: 1, unread: 0 };
context.T1 = T1; context.T2 = T2;
run("chat.state = { channels: [], courses: [], categories: [], threads: [T1, T2], prefs: { follow: [], unfollow: [], read: {} } }; chat.light = null; chat.current = 'ch:general';");
eq(run("chatChannel('exam:3008:2025:winter-degree')"), { id: 'exam:3008:2025:winter-degree', cat: null, name: null, key: null, topic: null, kind: 'thread', course: { id: 'ntua-ece:course:3008', title: 'Ψηφιακή Επεξεργασία' }, year: '2025', period: 'winter-degree', courseChannel: 'course:3008' }, 'a thread is a channel with its course and session');
eq(run("chatChannel('exam:9:2025:winter')"), null, 'a thread of a course this copy does not know is no channel (never an error)');
eq(run("chatChannelName(chatChannel('exam:3008:2025:winter-degree'))"), 'ψηφιακή-επεξεργασία · Χειμερινή 2025', 'its name: the course and the exam session');
eq(run("chatChannelTopic(chatChannel('exam:3008:2025:winter-degree'))").startsWith('Το νήμα μιας εξεταστικής'), true, 'its description says where it is reached from');
eq(run("(chat.current = 'exam:3008:2025:winter-degree', chatShownRow())"), 'course:3008', 'a thread shows its course\'s row of the sidebar');
eq(run("(chat.current = 'ch:questions', chatShownRow())"), 'ch:questions', 'any other channel shows itself');
eq(run("chatThreadsList().map((t) => t.id)"), [T1.id, T2.id], 'the threads of the state');
eq(run("[chatThreadInfo('exam:3008:2025:winter-degree').count, chatThreadInfo('exam:1:2020:feb')]"), [3, null], 'a thread\'s counts, or nothing');
eq(run("[chatThreadsOf('ntua-ece:course:3008').length, chatThreadsOf('ntua-ece:course:1').length, chatThreadsOf('unresolved:x').length, chatThreadsOf(null).length]"), [2, 0, 0, 0], 'the threads of a course');
eq(run("(chat.state = null, chat.light = { threads: [T2] }, chatThreadsList().map((t) => t.id))"), [T2.id], 'before the chat is loaded, the list a course page asked for');
// The chips, the cards and the map are drawn again only when a count changed.
let draws = 0, maps = 0;
context.shellThreadsDraw = () => { draws++; }; context.connDrawAll = () => { maps++; };
run("chat.sig = ''; chatThreadsChanged();");
eq([draws, maps], [1, 1], 'the first list draws them');
run('chatThreadsChanged();');
eq([draws, maps], [1, 1], 'the same list: nothing drawn');
run("chat.light = { threads: [{ ...T2, count: 2 }] }; chatThreadsChanged();");
eq([draws, maps], [2, 2], 'a count changed: drawn again');
run("chat.light = { threads: [{ ...T2, count: 2, unread: 1 }] }; chatThreadsChanged();");
eq([draws, maps], [3, 3], 'an unread count changed: drawn again');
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
// D347: who may pin, the moderators, the saved list and the people an @ offers (the backend's rules are tests/test_chat_pins.py; the client only shows what the log will accept).
run(`chat.state = {me: {author: 'me', name: 'Nikos', tag: '0001', mod: false}, moderators: {roots: [], mods: ['ele']}, saved: ['m1'], prefs: {blocked: ['bad']},
  profiles: {ele: {name: 'Elena', color: '#2888c7', tag: '4821'}, bob: {name: 'Bob', color: '#2888c7', tag: '0007'}, bad: {name: 'Eve', color: '#2888c7', tag: '6666'}},
  categories: [{id: 'cat:general'}], channels: [{id: 'ch:mine', mine: true, kind: 'text', cat: 'cat:general'}, {id: 'ch:theirs', mine: false, kind: 'text', cat: 'cat:general'}, {id: 'course:1', kind: 'course'}], stats: {}};`);
eq(run(`['ch:mine', 'ch:theirs', 'course:1', 'ch:general'].map((c) => { chat.current = c; return chatCanPin(); })`), [true, false, false, false], 'the creator of a channel pins in it; nobody in General or a course channel');
run('chat.state.me.mod = true');
eq(run(`['ch:mine', 'ch:theirs', 'course:1'].map((c) => { chat.current = c; return chatCanPin(); })`), [true, true, true], 'a moderator pins in every channel');
run('chat.state.me.mod = false');
eq(run(`[chatIsMod('ele'), chatIsMod('bob'), chatIsMod('nobody')]`), [true, false, false], 'who carries the moderator tag');
eq(run('chatSaved()'), ['m1'], 'the saved list');
eq(run(`chatMentionPeople('').map((p) => p.name)`), ['Bob', 'Elena', 'Nikos'], 'everybody but a blocked pseudonym, by name');
eq(run(`chatMentionPeople('el').map((p) => p.name + '#' + p.tag)`), ['Elena#4821'], 'by what is typed after the @');
eq(run(`chatMentionPeople('#00').map((p) => p.name)`), ['Bob', 'Nikos'], 'or by the start of the tag');
eq(run(`chatMentionPeople('zzz')`), [], 'nobody: no list');
for (const k of ['pin', 'unpin', 'pinned', 'pinsTitle', 'nPinned', 'save', 'unsave', 'saved', 'savedTitle', 'savedEmpty', 'modTag', 'mentionPeople', 'mentionsN', 'like']) {
  for (const l of ['el', 'en']) { context.lang = l; ok(run(`cw('${k}', {n: 3})`) !== k, `chat word ${k} in ${l}`); }
}
context.lang = 'el';
run('chat.state = null; chat.current = null;');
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
// D356 (plan C, step 1): the chat search's highlight. The backend matches (tests/test_chat_search.py); this only finds where to put the marks.
eq(run("chatFold('ΆέήΊόύώ Ϊϊ ΟΛΟΚΛΉΡΩΣΗ ΑΣΤΕΡΟΣ αστερος')"), 'αεηιουω ιι ολοκληρωση αστεροσ αστεροσ', 'accents, case and the final sigma are folded');
eq(run("chatSearchTerms('  Ολοκλήρωση  ΟΛΟΚΛΗΡΩΣΗ  step ')"), ['ολοκληρωση', 'step'], 'the words are folded, each once, in the order typed');
eq(run("chatSearchTerms('a b c d e f g h i j k')"), ['a', 'b', 'c', 'd', 'e', 'f', 'g', 'h'], 'at most eight words, as the backend');
eq(run("chatSearchTerms('   ')"), [], 'no word');
// The ranges are in the ORIGINAL text, although the match is on the folded one (an accent or a capital changes no offset).
eq(run("chatMarkRanges('Η ΟΛΟΚΛΉΡΩΣΗ κατά μέρη', ['ολοκληρωση'])"), [[2, 12]], 'a word with accents and capitals');
eq(run("chatMarkRanges('Η ΟΛΟΚΛΉΡΩΣΗ κατά μέρη', ['ολοκληρωση', 'μερη'])"), [[2, 12], [18, 22]], 'two words, in order');
eq(run("chatMarkRanges('step by step', ['step'])"), [[0, 4], [8, 12]], 'every place of a word');
eq(run("chatMarkRanges('integral', ['integ', 'tegr', 'ral'])"), [[0, 8]], 'overlapping and touching ranges are one');
eq(run("chatMarkRanges('ΑΣΤΕΡΟΣ και αστερος', ['αστεροσ'])"), [[0, 7], [12, 19]], 'the final sigma matches the other sigma');
eq(run("chatMarkRanges('nothing here', ['zzz'])"), [], 'no place');
eq(run("chatMarkRanges('a 🎉 b step', ['step'])"), [[7, 11]], 'a letter outside the BMP (two UTF-16 units) keeps the offsets right');
eq(run("chatMarkRanges('', ['x'])"), [], 'an empty text');
// A snippet: the whole text if it is short, else the words around the first hit, with ellipses.
eq(run("chatSnippet('short text with step in it', ['step'])"), 'short text with step in it', 'a short text is whole');
const long = 'x '.repeat(150) + 'NEEDLE ' + 'y '.repeat(150);
const snip = run(`chatSnippet(${JSON.stringify(long)}, ['needle'], 100)`);
ok(snip.startsWith('…') && snip.endsWith('…') && snip.includes('NEEDLE') && [...snip].length <= 102, 'a long text is cut around the hit: ' + snip.length);
ok(run(`chatSnippet(${JSON.stringify('NEEDLE ' + 'y '.repeat(200))}, ['needle'], 100)`).startsWith('NEEDLE'), 'a hit at the start has no leading ellipsis');
ok(run(`chatSnippet(${JSON.stringify('y '.repeat(200) + 'NEEDLE')}, ['needle'], 100)`).endsWith('NEEDLE'), 'a hit at the end has no trailing ellipsis');
ok(run(`chatSnippet(${JSON.stringify('y '.repeat(200))}, ['needle'], 100)`).endsWith('…'), 'no hit in the text (an author-name match): the start of the text');
eq(run("chatSnippet('```code```  *bold* step', ['step'])"), '⌨ bold step', 'the markdown marks are not shown');
eq(run("chatSnippet('see @Thales#6891 now', ['#6891'])"), 'see @Thales#6891 now', 'a «#» stays (a handle or a tag can be searched)');
eq(run("chatMarkRanges(chatSnippet('see @Thales#6891 now', ['#6891']), ['#6891'])"), [[11, 16]], 'and it is marked');

(async () => {

  // D340: opening a thread from a course page: the chat beside the page (never over it), the course followed, the thread selected.
  const calls = { opened: [], moved: [], requests: [], selected: [] };
  let tabs, area;
  const reset = () => { calls.opened.length = calls.moved.length = calls.requests.length = calls.selected.length = 0; };
  context.dockTabs = () => tabs;
  context.dockGroupOf = (id) => ({ id: area[id] });
  context.dockMove = (id, side) => { calls.moved.push([id, side]); area[id] = side; return true; };
  context.workspaceOpen = (kind) => { calls.opened.push(kind); if (!tabs.some((t) => t.kind === 'chat')) { tabs.push({ id: 't2', kind: 'chat', visible: true }); area.t2 = 'left'; } };
  context.api = (url, body) => { calls.requests.push([url, body]); return Promise.resolve(url === '/api/chat/prefs' ? { prefs: { follow: body.follow, unfollow: body.unfollow, read: {} } } : { threads: [T1] }); };
  run("chatSelect = async (ch) => { chat.current = ch; }; chat.state = { channels: [], courses: [], categories: [], threads: [], prefs: { follow: [], unfollow: [], read: {} } };");
  tabs = [{ id: 't1', kind: 'course', course: 'ntua-ece:course:3008', visible: true }]; area = { t1: 'left' };
  eq(await run("chatOpenThread('ntua-ece:course:3008', '2025', 'winter-degree')"), true, 'the thread opens');
  eq([calls.opened, calls.moved, run('chat.current')], [['chat'], [['t2', 'right']], 'exam:3008:2025:winter-degree'], 'the chat opened in the group beside the page (the page did not move), on the thread');
  eq(calls.requests.map((r) => r[0]), ['/api/chat/prefs'], 'the course is followed from then on');
  eq(run("chat.state.prefs.follow"), ['ntua-ece:course:3008'], 'and the state knows it');
  reset(); area.t2 = 'right';
  await run("chatOpenThread('ntua-ece:course:3008', '2025', 'winter-degree')");
  eq([calls.moved, calls.requests.length], [[], 0], 'the chat already beside the page: nothing moves; a followed course is not asked again');
  reset(); area = { t1: 'right', t2: 'right' };
  await run("chatOpenThread('ntua-ece:course:3008', '2024', 'resit')");
  eq(calls.moved, [['t2', 'left']], 'a page on the right: the chat goes to the left');
  reset(); tabs = [{ id: 't1', kind: 'course', course: 'ntua-ece:course:3008', visible: true }, { id: 't2', kind: 'chat', visible: true }]; area = { t1: 'strip', t2: 'strip' };
  await run("chatOpenThread('ntua-ece:course:3008', '2024', 'resit')");
  eq(calls.moved, [], 'a page in the strip or a window: the dock is not rearranged');
  reset();
  eq([await run("chatOpenThread('ntua-ece:course:3008', '?', 'winter-degree')"), await run("chatOpenThread('unresolved:x', '2025', 'winter')"), calls.opened], [false, false, []], 'a session with no thread opens nothing');
  context.childNonce = 'abc'; tabs = [{ id: 't1', kind: 'course', course: 'ntua-ece:course:3008', visible: true }]; area = { t1: 'left' };
  await run("chatOpenThread('ntua-ece:course:3008', '2025', 'winter-degree')");
  eq(calls.moved, [], 'in a DesMou window of its own the dock is not touched');
  delete context.childNonce;
  // A course page asks for the threads without opening the chat: once, not again within five seconds, unless asked, and never when the chat has them.
  reset();
  run("chat.state = null; chat.light = null; chat.lightAt = 0; chat.sig = 'x';");
  await run('chatThreadsLoad()');
  eq([calls.requests, run('chat.light.threads.length')], [[['/api/chat/threads', {}]], 1], 'the threads, by the read-only route');
  await run('chatThreadsLoad()');
  eq(calls.requests.length, 1, 'not again within five seconds');
  await run('chatThreadsLoad(true)');
  eq(calls.requests.length, 2, 'unless asked');
  run("chat.state = { threads: [] };");
  await run('chatThreadsLoad(true)');
  eq(calls.requests.length, 2, 'the chat\'s own state has them: no request');
  context.api = () => Promise.reject(new Error('down'));
  run("chat.state = null; chat.light = null; chat.lightAt = 0;");
  await run('chatThreadsLoad(true)');
  eq(run('chat.light'), null, 'a failed read: no list, no throw');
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
  // D426: threads of answers, built from the loaded messages: a message and every answer under it, at any depth; a reply in a thread answers its root.
  run(`chat.current = 'ch:t'; chat.messages.set('ch:t', { items: [
    { id: 'a', text: 'root', author: 'x', at: 1, reactions: [] }, { id: 'b', text: 'answer', author: 'y', at: 2, reply: { id: 'a' }, reactions: [] },
    { id: 'c', text: 'deeper', author: 'x', at: 3, reply: { id: 'b' }, reactions: [] }, { id: 'd', text: 'other', author: 'z', at: 4, reactions: [] }] });`);
  eq(run(`[chatReplyCount('a'), chatReplyCount('b'), chatReplyCount('d')]`), [2, 1, 0], 'answers counted under a message, at any depth');
  eq(run(`chatThreadItems(chat.messages.get('ch:t').items, 'a').map(x => x.id)`), ['a', 'b', 'c'], 'a thread is its message and the answers under it');
  eq(run(`chatReplyThreads('ch:t').map(t => [t.root, t.count])`), [['a', 2], ['b', 1]], 'the loaded channel\'s threads, by their latest answer');
  eq(run(`chatReplyThreads('nope')`), [], 'none for a channel not loaded');
  console.log(`chat JS contract: ${checks} checks passed`);
})().catch((e) => { console.error(e); process.exit(1); });
