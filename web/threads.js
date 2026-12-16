'use strict';
// D426 (USER 10/12/2026 14:35, «τα threads», and his answer of 14:4x: «φυσικά εννοώ οτιδήποτε σαν αντικείμενο συζήτησης που να φαίνεται
// συνάφεια και να αποτελεί engine πχ ο navigator να μπορεί να συνδέσει πράγματα από το νόημα»). One list of the discussions DesMou knows on
// this computer, whatever their home:
//   - the chat's thread of an exam session (D340: `exam:<course>:<year>:<period>`, with its count and what is unread);
//   - a thread of answers in a loaded chat channel (a message and every answer under it, web/chat.js chatReplyThreads);
//   - the course's board on the Forum (its default from web/forum.js forumBoardOf, or the person's own link) and the Forum topics the
//     person keeps for the course (settings forum.topics).
// threadsRelated() ranks them for a course or a text: by the same course, by shared words (accents and endings folded, so «μετασχηματισμός»
// meets «μετασχηματισμού»), and, with a local model chosen in Settings ▸ Navigator (web/navmodel.js), by meaning: the model's targets include
// these discussions (`t:` ids), so the Navigator can answer «συζητήσεις για …» and propose a discussion where the rules found nothing.
// Everything is read from this computer; nothing is fetched from the Forum or sent anywhere.
const THR_WORDS = {
  en: { title: 'Related discussions', none: 'No discussion yet for this course.', exam: 'Exam thread', reply: 'Chat thread', board: 'Forum board',
    topic: 'Forum thread', open: 'Open', msgs: '{n} messages', one: '1 message', unread: 'unread', why_course: 'this course', why_words: 'shared words: {n}',
    why_meaning: 'by meaning', more: 'Show all', less: 'Show fewer', ask: 'Discussions about {n}', nothing: 'No discussion found for that.' },
  el: { title: 'Σχετικές συζητήσεις', none: 'Καμία συζήτηση ακόμη για αυτό το μάθημα.', exam: 'Νήμα εξεταστικής', reply: 'Νήμα στο chat', board: 'Ενότητα του Forum',
    topic: 'Νήμα στο Forum', open: 'Άνοιγμα', msgs: '{n} μηνύματα', one: '1 μήνυμα', unread: 'αδιάβαστα', why_course: 'αυτό το μάθημα', why_words: 'κοινές λέξεις: {n}',
    why_meaning: 'κατά το νόημα', more: 'Όλες', less: 'Λιγότερες', ask: 'Συζητήσεις για {n}', nothing: 'Δεν βρέθηκε συζήτηση για αυτό.' },
};
const thw = (k, n) => { const s = THR_WORDS[typeof lang === 'string' && lang === 'el' ? 'el' : 'en'][k] ?? k; return n === undefined ? s : s.replace('{n}', String(n)); };
// Words that carry no topic, in both languages (folded: no accents, σ for ς).
const THR_STOP = new Set(('και του της των τον την το τα οι ο η σε στο στη στην στον στα στις στους για με απο απ ως που πως τι ποιο ποια ενα μια ειναι θα να δεν μη '
  + 'αλλα ομως οτι αυτο αυτη αυτα εχει εχω ειχε κι μου σου μας σας τους ουτε ηδη πιο λιγο πολυ οσο οπου οταν αν εαν ' + 'θεμα θεματα λυση λυσεις ερωτηση απορια '
  + 'the and for with from that this what how are was were has have not you your about into of to in on at by an or is it be as do does').split(' '));
function thrFold(s) { return String(s ?? '').normalize('NFD').replace(/\p{M}/gu, '').toLowerCase().replace(/ς/g, 'σ'); }
// The stems of a text: words of three letters or more, not stop words, cut to six letters (Greek endings vary after that), at most 80.
function thrStems(text) {
  const out = new Set();
  for (const w of thrFold(text).split(/[^\p{L}\p{N}]+/u)) {
    if (w.length < 3 || THR_STOP.has(w) || /^[0-9]+$/.test(w)) continue;
    out.add(w.slice(0, 6));
    if (out.size >= 80) break;
  }
  return out;
}
function thrCourses() { return (typeof data !== 'undefined' && data?.courses) || []; }
function thrCourse(id) { return thrCourses().find((c) => c.id === id) || null; }
// The short, stable id a model target needs (t:<8 hex>), from a discussion's own id.
function thrKey(id) { let h = 0x811c9dc5; for (const ch of String(id)) { h ^= ch.codePointAt(0); h = Math.imul(h, 0x01000193) >>> 0; } return 't:' + h.toString(16).padStart(8, '0'); }

// ---------------------------------------------------------------- the list
// [{id, key, kind: 'exam'|'reply'|'board'|'topic', title, detail, course, text, count, unread, at, open()}]
function threadsAll() {
  const out = [], seen = new Set(), add = (x) => { if (!seen.has(x.id)) { seen.add(x.id); out.push({ ...x, key: thrKey(x.id) }); } };
  // 1. the chat's threads of exam sessions
  if (typeof chatThreadsList === 'function' && typeof chatThreadParts === 'function')
    for (const t of chatThreadsList()) {
      const p = chatThreadParts(t.id); if (!p) continue;
      const c = thrCourse(p.course), label = typeof shellExamLabel === 'function' ? shellExamLabel(p.course, p.year, p.period) : [p.period, p.year].join(' ');
      add({ id: t.id, kind: 'exam', title: (c ? c.title + ' · ' : '') + label, detail: t.count ? (t.count === 1 ? thw('one') : thw('msgs', t.count)) : '',
        course: p.course, text: (c?.title || '') + ' ' + label, count: t.count || 0, unread: t.unread || 0, at: t.last_at || 0,
        open: () => (typeof chatOpenThread === 'function' ? chatOpenThread(p.course, p.year, p.period) : null) });
    }
  // 2. threads of answers in the chat's loaded channels
  if (typeof chat !== 'undefined' && chat?.messages && typeof chatReplyThreads === 'function')
    for (const ch of chat.messages.keys()) {
      const channel = typeof chatChannel === 'function' ? chatChannel(ch) : null, course = channel?.course?.id || null;
      const where = channel && typeof chatChannelName === 'function' ? '#' + chatChannelName(channel) : '#';
      for (const r of chatReplyThreads(ch).slice(0, 40))
        add({ id: 'reply:' + ch + ':' + r.root, kind: 'reply', title: r.text.replace(/\s+/g, ' ').slice(0, 90) || where, detail: where + ' · ' + (r.count === 1 ? thw('one') : thw('msgs', r.count)),
          course, text: r.words, count: r.count, unread: 0, at: r.at,
          open: () => { if (typeof chatSelect === 'function') Promise.resolve(chatSelect(ch)).then(() => chatThreadOpen(r.root)); if (typeof workspaceOpen === 'function') workspaceOpen('chat'); } });
    }
  // 3. the Forum: the board of every course the person keeps near (favourites, open pages, a link or a topic of theirs), and their topics
  const f = typeof settingsValue !== 'undefined' ? settingsValue.forum : null;
  if (f && typeof forumOpen === 'function') {
    const near = new Set([...(settingsValue.course_list?.favorites || []), ...Object.keys(f.courses || {}), ...Object.keys(f.topics || {}),
      ...(typeof dockTabs === 'function' ? dockTabs().filter((t) => t.kind === 'course').map((t) => t.course) : [])]);
    for (const id of near) {
      const c = thrCourse(id); if (!c) continue;
      const own = f.courses?.[id], def = typeof forumBoardOf === 'function' ? forumBoardOf(c) : null, link = own || def?.board;
      if (link) add({ id: 'board:' + id, kind: 'board', title: c.title + ' · Forum', detail: own ? '' : def.name, course: id, text: c.title + ' forum ' + (def?.name || ''), count: 0, unread: 0, at: 0, open: () => forumOpen(link) });
      for (const [i, [t, url]] of (f.topics?.[id] || []).entries())
        add({ id: 'topic:' + id + ':' + i, kind: 'topic', title: t, detail: c.title, course: id, text: t + ' ' + c.title, count: 0, unread: 0, at: 0, open: () => forumOpen(url) });
    }
  }
  return out;
}

// ---------------------------------------------------------------- the ranking
// For {course, text, exclude}: the same course first, then shared stems with the text (and, for a course, with its title), newest first among
// equals. Each result carries why it is there. The model's answers come in through threadsByMeaning.
function threadsRelated(want = {}, k = 8, all = threadsAll()) {
  const course = want.course || null, c = course ? thrCourse(course) : null;
  const stems = thrStems([want.text || '', c?.title || ''].join(' '));
  const scored = [];
  for (const t of all) {
    if (want.exclude && t.id === want.exclude) continue;
    const mine = thrStems(t.text || t.title), shared = [...stems].filter((s) => mine.has(s));
    const same = !!course && t.course === course;
    const score = (same ? 1 : 0) + shared.length / Math.max(3, Math.min(stems.size, 12)) + (t.unread ? 0.05 : 0) + (t.count ? 0.02 : 0);
    if (!same && shared.length < (stems.size >= 4 ? 2 : 1)) continue;
    scored.push({ ...t, score, why: same ? thw('why_course') : thw('why_words', shared.length) });
  }
  return scored.sort((a, b) => b.score - a.score || (b.at || 0) - (a.at || 0)).slice(0, k);
}
// The model's view (web/navmodel.js): the discussions as targets, and a ranking of them for a text, or null without a model.
function threadsTargets() {
  const out = [];
  for (const t of threadsAll().slice(0, 300)) { out.push({ id: t.key + '@0', text: t.title.slice(0, 400) }); if (t.text && t.text !== t.title) out.push({ id: t.key + '@1', text: String(t.text).slice(0, 400) }); }
  return out;
}
function threadsByKey(key) { return threadsAll().find((t) => t.key === key) || null; }

// ---------------------------------------------------------------- on a course page
// «Σχετικές συζητήσεις»: the course's own discussions and the related ones of other courses, six shown, the rest folded.
const threadsBoxes = new Map();
function threadsCourseBox(body, c) {
  const box = node('section'); box.className = 'thr-box'; box.dataset.threads = c.id;
  threadsBoxes.set(box, c); body.append(box); threadsBoxDraw(box, c);
  return () => threadsBoxes.delete(box);
}
function threadsBoxesDraw() { for (const [b, c] of [...threadsBoxes]) { if (!b.isConnected) { threadsBoxes.delete(b); continue; } threadsBoxDraw(b, c); } }
function threadsBoxDraw(box, c) {
  const list = threadsRelated({ course: c.id }, 24), head = node('h3', thw('title'));
  const ul = node('ul'); ul.className = 'thr-list';
  const open = box.dataset.all === '1';
  for (const t of open ? list : list.slice(0, 6)) ul.append(threadsRow(t));
  const parts = [head, list.length ? ul : node('p', thw('none'))];
  if (list.length > 6) { const more = button(open ? thw('less') : thw('more') + ' · ' + list.length, () => { box.dataset.all = open ? '' : '1'; threadsBoxDraw(box, c); }); more.className = 'thr-more'; parts.push(more); }
  box.replaceChildren(...parts);
}
function threadsRow(t) {
  const li = node('li'); li.className = 'thr-row'; li.dataset.thrKind = t.kind; li.dataset.thrId = t.id;
  const icon = { exam: 'chat', reply: 'reply', board: 'forum', topic: 'forum' }[t.kind];
  const b = button('', () => t.open()); b.className = 'thr-open';
  const name = node('span', t.title); name.className = 'thr-title';
  const sub = node('span', [thw(t.kind), t.detail, t.why && t.why !== thw('why_course') ? t.why : ''].filter(Boolean).join(' · ')); sub.className = 'thr-sub';
  b.append(name, sub); if (typeof shellIconize === 'function') shellIconize(b, icon);
  li.append(b);
  if (t.unread) { const u = node('span', String(t.unread)); u.className = 'thr-unread'; u.setAttribute('aria-label', t.unread + ' ' + thw('unread')); li.append(u); }
  return li;
}

// ---------------------------------------------------------------- in the Navigator
// «συζητήσεις για …», «νήματα για …», «threads about …»: the discussions that share the request's words (or its course), each with «Open».
const THR_CUE = ['συζητηση', 'συζητησεισ', 'συζητησεων', 'νημα', 'νηματα', 'νηματων', 'thread', 'threads', 'discussion', 'discussions', 'κουβεντα'];
if (typeof navigatorRegister === 'function') navigatorRegister({
  id: 'threads',
  // a request that names the Forum is the Forum intent's (the course's board, web/navigator.js)
  score: (q) => { const w = q.full?.tokens || q.tokens || []; return w.some((x) => THR_CUE.includes(x)) && !w.some((x) => x === 'forum' || x.startsWith('φορουμ')) ? 0.86 : 0; },
  answer: (q) => {
    const words = (q.full?.tokens || q.tokens || []).filter((w) => !THR_CUE.includes(w)).join(' ');
    const course = q.courses?.[0]?.course?.id || null, list = threadsRelated({ course, text: words }, 6);
    const items = list.map((t) => ({ label: t.title, detail: [thw(t.kind), t.detail, t.why].filter(Boolean).join(' · '), actions: [navAction(thw('open'), () => t.open())] }));
    return { text: list.length ? thw('ask', words || (q.courses?.[0]?.course?.title ?? '')) : thw('nothing'), items, why: typeof navWhy === 'function' ? navWhy(q) : undefined };
  },
});
