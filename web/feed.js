// Plan D (D360–D362, USER D343/D353; docs/DESMOU_PULL_DESIGN.md): «Τι νέο», Instagram's pull. What is new for the person, from what this
// computer already holds: replies to their messages and mentions of them first; then, per followed course, the other unread messages of its
// channel and its exam threads; then the files the last sync added since they last looked. Order is time, grouped by course: no ranking, no
// account, no tracking, nothing sent. A row is a card of D5's kind (a click goes there); a double click on a message is a ♥ (an ordinary
// `msg.react`). The one thing written is the person's private mark of where they last looked (`/api/feed/seen`, desmou/api/feed.py).
// The model (feedBuild, feedAgo, the words) takes no page: tests/test_feed_js.js runs it without a browser.

const FEED_PAGE = 30; // rows of a section drawn at first; «more» draws the next ones (a whole catalogue is not drawn at once)
const FEED_POLL_MS = 20000, FEED_DWELL_MS = 3000, FEED_MAX_FILES = 2000, FEED_MIN_GAP_MS = 3000, FEED_CLICK_MS = 260; // the chat redraws often: one question every 3 s at most
const feedWords = {
  en: {
    title: 'What’s new', intro: 'What is new for you, from what this computer already holds: replies to you and mentions of you first, then your courses, then new exam files. Nothing is sent, nobody ranks it: the order is time.',
    forYou: 'For you', forYouNone: 'Nothing for you right now: no reply to your messages and no one naming you.',
    courses: 'In your courses', coursesNone: 'Nothing new in the courses you follow.', coursesFollow: 'Follow a course (☆) to see what is new in its channel.',
    files: 'New exam files', filesNone: 'No new files since you last looked.', filesMore: '… and {n} more files',
    solutions: 'Solutions', solutionsNone: 'A solution’s approval will show here once solutions are shared (a later step). Nothing yet.',
    reply: 'replied to you', mention: 'named you', newMsgs: '{n} new', newMentions: '{n} naming you', newFiles: '{n} new files', another: 'another {n}',
    open: 'Open', openCourse: 'Open the course', openChat: 'Open the channel', more: 'Show {n} more', loading: 'Reading what is new…', failed: 'Could not read what is new. It will try again.',
    foot: 'Only what this computer already holds. The marks of where you looked stay on this computer.', heart: 'Double click to ♥', liked: 'You ♥ this',
    now: 'now', min: '{n} min', hour: '{n} h', day: '{n} d', quoted: 'In reply to “{t}”', unknown: 'a course', badge: '{n} new', none: 'Nothing new',
    home: 'What’s new', seeAll: 'See all', homeNone: 'Nothing new right now.', rings: 'Ring on avatars', ringsNote: 'A coloured ring on the avatar of a person who replied to you or named you, until you read it. Nothing is sent.',
  },
  el: {
    title: 'Τι νέο', intro: 'Τι νέο υπάρχει για σένα, από όσα έχει ήδη αυτός ο υπολογιστής: πρώτα απαντήσεις σε σένα και αναφορές σου, μετά τα μαθήματά σου, μετά νέα αρχεία θεμάτων. Τίποτα δεν στέλνεται, κανείς δεν το κατατάσσει: η σειρά είναι ο χρόνος.',
    forYou: 'Για σένα', forYouNone: 'Τίποτα για σένα τώρα: καμία απάντηση στα μηνύματά σου και καμία αναφορά.',
    courses: 'Στα μαθήματά σου', coursesNone: 'Τίποτα νέο στα μαθήματα που ακολουθείς.', coursesFollow: 'Ακολούθησε ένα μάθημα (☆) για να βλέπεις τι νέο έχει το κανάλι του.',
    files: 'Νέα αρχεία θεμάτων', filesNone: 'Κανένα νέο αρχείο από την τελευταία φορά που κοίταξες.', filesMore: '… και άλλα {n} αρχεία',
    solutions: 'Λύσεις', solutionsNone: 'Η έγκριση μιας λύσης θα φαίνεται εδώ όταν υπάρξουν κοινές λύσεις (επόμενο βήμα). Προς το παρόν τίποτα.',
    reply: 'σου απάντησε', mention: 'σε ανέφερε', newMsgs: '{n} νέα', newMentions: '{n} σε αναφέρουν', newFiles: '{n} νέα αρχεία', another: 'άλλα {n}',
    open: 'Άνοιγμα', openCourse: 'Άνοιγμα του μαθήματος', openChat: 'Άνοιγμα του καναλιού', more: 'Δείξε άλλα {n}', loading: 'Διαβάζω τι νέο υπάρχει…', failed: 'Δεν μπόρεσα να διαβάσω τι νέο υπάρχει. Θα ξαναδοκιμάσει.',
    foot: 'Μόνο όσα έχει ήδη αυτός ο υπολογιστής. Τα σημάδια του πού κοίταξες μένουν σε αυτόν τον υπολογιστή.', heart: 'Διπλό κλικ για ♥', liked: 'Έβαλες ♥',
    now: 'τώρα', min: '{n} λ.', hour: '{n} ώ.', day: '{n} μ.', quoted: 'Απάντηση στο «{t}»', unknown: 'ένα μάθημα', badge: '{n} νέα', none: 'Τίποτα νέο',
    home: 'Τι νέο', seeAll: 'Δες όλα', homeNone: 'Τίποτα νέο αυτή τη στιγμή.', rings: 'Δαχτυλίδι στα avatars', ringsNote: 'Ένα χρωματιστό δαχτυλίδι στο avatar όποιου σου απάντησε ή σε ανέφερε, μέχρι να το διαβάσεις. Τίποτα δεν στέλνεται.',
  },
};
const feedw = (k, vars) => {
  let s = feedWords[typeof lang === 'string' && lang === 'el' ? 'el' : 'en'][k] ?? k;
  if (typeof s === 'string') for (const [a, b] of Object.entries(vars || {})) s = s.replaceAll('{' + a + '}', String(b));
  return s;
};

// ---------------------------------------------------------------- the model (no page)
// A short age, «now» to days; older than that is the date the page writes itself.
function feedAgo(at, now) {
  const s = Math.max(0, Math.floor((now - at) / 1000));
  if (s < 60) return feedw('now');
  if (s < 3600) return feedw('min', { n: Math.floor(s / 60) });
  if (s < 86400) return feedw('hour', { n: Math.floor(s / 3600) });
  return feedw('day', { n: Math.floor(s / 86400) });
}
// The files of the difference by course (the page's catalogue says which course a path is in): [{key, courseId, title, count, items}], the
// course with most files first and then by title; `unplaced` counts the paths the catalogue does not hold (not shown, never invented).
function feedFileGroups(list, ctx) {
  const by = new Map();
  let unplaced = 0;
  for (const f of list || []) {
    const a = ctx.artifactAt(f.path);
    if (!a || !a.course_id) { unplaced++; continue; }
    let g = by.get(a.course_id);
    if (!g) { g = { key: 'x:' + a.course_id, courseId: a.course_id, title: ctx.courseTitle(a.course_id), count: 0, items: [] }; by.set(a.course_id, g); }
    g.count++;
    g.items.push({ path: f.path, blob: a.blob || f.sha, name: String(f.path).split('/').at(-1), year: a.year ?? null, period: a.period || '', raw: a.raw_period || '' });
  }
  const out = [...by.values()];
  for (const g of out) g.items.sort((x, y) => (y.year ?? 0) - (x.year ?? 0) || x.name.localeCompare(y.name));
  out.sort((x, y) => y.count - x.count || String(x.title).localeCompare(String(y.title)));
  return { groups: out, unplaced };
}
// The feed's rows from the server's answer. `ctx`: courseId(channel key) -> the application's course id (or null), courseTitle(id),
// artifactAt(path) -> the catalogue's artifact, `base` {seen} where the person last looked before this visit (the highlights), `files` the
// files of this visit [{path, sha}] (the page keeps them: the server forgets them once the person has looked).
function feedBuild(state, ctx) {
  const chat = state?.chat || {}, files = state?.files || {}, base = ctx.base || { seen: state?.marks?.seen || 0 };
  const forYou = (chat.for_you || []).map((r) => ({ ...r, key: 'f:' + r.id, fresh: r.seq > base.seen }));
  const groups = (chat.groups || []).map((g) => {
    const courseId = ctx.courseId(g.course);
    return { key: 'c:' + g.course, course: g.course, courseId, title: (courseId && ctx.courseTitle(courseId)) || feedw('unknown'), unread: g.unread, mentions: g.mentions,
      last_at: g.last_at, fresh: g.max_seq > base.seen, channels: g.channels || [], items: (g.items || []).map((i) => ({ ...i, key: 'm:' + i.id, fresh: i.seq > base.seen })) };
  });
  const shown = feedFileGroups(ctx.files || files.added || [], ctx);
  const fromServer = feedFileGroups(files.added || [], ctx); // what the server holds as new now: the badge
  const badge = forYou.filter((r) => r.new && r.unread).length + (chat.groups || []).filter((g) => g.new).length + fromServer.groups.length; // the server's marks: it goes once the person has looked
  return { forYou, groups, files: shown.groups, unplaced: shown.unplaced, more: !!chat.more, badge,
    rings: new Set(forYou.filter((r) => r.unread).map((r) => r.author)), empty: !forYou.length && !groups.length && !shown.groups.length };
}
// What the home shows: at most `n` rows, the person's own first (replies and mentions), then the courses by time, then the files.
function feedTop(model, n = 3) {
  return [...model.forYou.map((r) => ({ type: 'for_you', row: r })), ...model.groups.map((g) => ({ type: 'course', row: g })), ...model.files.map((f) => ({ type: 'files', row: f }))].slice(0, n);
}

// ---------------------------------------------------------------- the page's state
const feed = { state: null, failed: false, loading: null, visit: null, visitWanted: false, sig: '', homeSig: '', timer: null, dwell: null, debounce: 0, rings: new Set(), shown: { forYou: FEED_PAGE, groups: FEED_PAGE, files: FEED_PAGE } };
const feedPanels = new Set();
function feedRingsOn() { return typeof chatStored === 'function' ? chatStored('feed.rings') !== '0' : true; }
function feedRing(author) { return feed.rings.has(author) && feedRingsOn(); }
// The courses the page knows the person follows, as channels: the favourites (and the chat's follows when the chat is loaded). The server adds the
// follows and unfollows of the chat itself, so the answer is right even when the chat was never opened in this window.
function feedFollowedChannels() {
  if (typeof chatFollowed !== 'function' || typeof chatCourseChannel !== 'function') return null;
  const out = [...chatFollowed()].map((c) => chatCourseChannel(c)).filter(Boolean);
  return out.length > 500 ? null : out; // more than the question takes: every course
}
function feedCtx() {
  const courses = (typeof data === 'object' && data?.courses) || [], byPath = feed.artifactIndex(), v = feed.visit;
  return {
    courseId: (key) => (typeof chatCourseId === 'function' ? chatCourseId(key) : null),
    courseTitle: (id) => courses.find((c) => c.id === id)?.title || null,
    artifactAt: (p) => byPath.get(p) || null,
    base: v ? { seen: v.seen } : { seen: feed.state?.marks?.seen || 0 },
    files: v ? [...v.files.values()] : null,
  };
}
// path -> artifact of the page's catalogue, built once for a snapshot
feed.artifactIndex = function () {
  const list = (typeof data === 'object' && data?.artifacts) || [], snap = (typeof data === 'object' && data?.snapshot) || '';
  if (feed.index?.snap !== snap || feed.index?.n !== list.length) feed.index = { snap, n: list.length, map: new Map(list.map((a) => [a.path, a])) };
  return feed.index.map;
};
function feedModel() { return feedBuild(feed.state, feedCtx()); }
function feedAccept(s) {
  feed.state = s;
  if (feed.visitWanted && !feed.visit) feed.visit = { seen: s.marks.seen, snap: s.marks.snap, files: new Map() };
  if (feed.visit) for (const f of s.files?.added || []) if (feed.visit.files.size < FEED_MAX_FILES) feed.visit.files.set(f.path, f);
}
async function feedLoad() {
  if (feed.loading) return feed.loading;
  feed.lastAt = Date.now();
  feed.loading = (async () => {
    try {
      feedAccept(await api('/api/feed/state', { courses: feedFollowedChannels(), limit: 100 }));
      feed.failed = false;
    } catch { feed.failed = true; } finally { feed.loading = null; }
    feedDrawAll();
  })();
  return feed.loading;
}
// A change somewhere (the chat's state, a read mark, the catalogue): ask again soon, once (a burst is one question).
function feedChanged(redrawOnly = false) {
  if (typeof document === 'undefined') return;
  if (redrawOnly) { feedDrawAll(); return; }
  clearTimeout(feed.debounce);
  feed.debounce = setTimeout(feedLoad, Math.max(250, (feed.lastAt || 0) + FEED_MIN_GAP_MS - Date.now()));
}
// A view stays mounted while its tab is behind another one (docking takes its panel out of the page and keeps it): it is alive until it is closed,
// and it is looked at only while it is in the page and has a box.
function feedAlive(p) { return p.isConnected || (typeof dockMounts !== 'undefined' && dockMounts.has(p.dataset.panelView)); }
// The views that are closed leave the set; with none left the visit is over (the next opening is a new one, with its own baseline).
function feedPrune() {
  for (const p of [...feedPanels]) if (!feedAlive(p)) feedPanels.delete(p);
  if (!feedPanels.size) { feed.visit = null; feed.visitWanted = false; }
}
function feedVisible(p) { return p.isConnected && p.getClientRects().length > 0 && !document.hidden; }
function feedPollSchedule() {
  if (!feed.timer) feed.timer = setInterval(() => { if (!document.hidden) feedLoad(); }, FEED_POLL_MS);
}
// The person has looked: after a few seconds with the feed in view, the position of the log and the snapshot it showed become their mark
// (private, never sent). The view keeps the highlights of this visit; the badge goes.
function feedSeenSoon() {
  if (feed.dwell || !feed.state || !feed.visit) return;
  feed.dwell = setTimeout(async () => {
    feed.dwell = null;
    const s = feed.state;
    if (!s || ![...feedPanels].some(feedVisible)) return;
    if (s.chat.seq <= s.marks.seen && (s.files?.snap || null) === (s.marks.snap || null)) return;
    try { await api('/api/feed/seen', { seq: s.chat.seq, snap: s.files?.snap || null }); } catch { return; }
    feedLoad();
  }, FEED_DWELL_MS);
}

// ---------------------------------------------------------------- drawing
function feedEl(tag, text, cls) { const e = node(tag, text); if (cls) e.className = cls; return e; }
function feedAvatar(r) {
  const a = feedEl('span', typeof chatInitials === 'function' ? chatInitials(r.name) : String(r.name || '?').slice(0, 1), 'chat-avatar feed-av');
  a.style.setProperty('--c', r.color);
  a.dataset.author = r.author;
  if (feedRing(r.author)) a.dataset.ring = '1';
  a.setAttribute('aria-hidden', 'true');
  return a;
}
function feedWhere(ch) {
  const t = typeof chatThreadParts === 'function' ? chatThreadParts(ch) : null;
  if (t) {
    const c = (data?.courses || []).find((x) => x.id === t.course);
    return (c?.title || feedw('unknown')) + ' · ' + (typeof shellExamLabel === 'function' ? shellExamLabel(t.course, String(t.year ?? '?'), t.period) : t.period);
  }
  const cid = typeof chatCourseId === 'function' ? chatCourseId(ch) : null;
  if (cid) return (data?.courses || []).find((x) => x.id === cid)?.title || feedw('unknown');
  const c = typeof chatChannel === 'function' && typeof chat === 'object' && chat.state ? chatChannel(ch) : null;
  return c && typeof chatChannelName === 'function' ? '#' + chatChannelName(c) : '#' + String(ch).replace(/^ch:/, '');
}
function feedExcerpt(text) { return typeof chatExcerpt === 'function' ? chatExcerpt(text, 140) : String(text).slice(0, 140); }
// A message as a card: who, where, how long ago, the words; a click goes to the message, a double click is a ♥.
function feedMessageCard(r, now, kind) {
  const li = feedEl('li', '', 'feed-card feed-msg' + (r.fresh ? ' fresh' : '') + (r.liked ? ' liked' : ''));
  li.dataset.feedMsg = r.id;
  const open = feedEl('button', '', 'feed-open');
  open.type = 'button';
  const head = feedEl('span', '', 'feed-line');
  head.append(feedEl('b', r.name), feedEl('span', kind ? feedw(kind) : '', 'feed-kind'), feedEl('time', feedAgo(r.at, now), 'feed-time'));
  const body = feedEl('span', '', 'feed-body');
  if (r.reply) body.append(feedEl('span', feedw('quoted', { t: feedExcerpt(r.reply.text).slice(0, 60) }), 'feed-quote'));
  body.append(feedEl('span', feedExcerpt(r.text), 'feed-text'), feedEl('span', feedWhere(r.ch), 'feed-where'));
  open.append(head, body);
  open.setAttribute('aria-label', r.name + (kind ? ' ' + feedw(kind) : '') + ': ' + feedExcerpt(r.text));
  open.title = feedw('heart');
  // A click goes to the message, a double click is a ♥ (two clicks come first, so a click waits for the second: Instagram's tap and double tap).
  let wait = 0;
  open.onclick = (e) => {
    clearTimeout(wait);
    if (e.detail === 0) feedOpenMessage(r); // a key press: at once
    else if (e.detail === 1) wait = setTimeout(() => feedOpenMessage(r), FEED_CLICK_MS);
  };
  open.ondblclick = (e) => { e.preventDefault(); clearTimeout(wait); feedLike(r, li); };
  const heart = feedEl('span', r.liked ? '♥' : '', 'feed-heart');
  heart.setAttribute('aria-hidden', 'true');
  if (r.liked) heart.title = feedw('liked');
  li.append(feedAvatar(r), open, heart);
  return li;
}
function feedGroupCard(g, now) {
  const li = feedEl('li', '', 'feed-card feed-course' + (g.fresh ? ' fresh' : ''));
  li.dataset.feedCourse = g.course;
  const head = feedEl('div', '', 'feed-course-head');
  const av = feedEl('span', (g.title || '?').slice(0, 1), 'feed-course-av');
  av.setAttribute('aria-hidden', 'true');
  const name = feedEl('button', g.title, 'feed-course-name');
  name.type = 'button';
  name.title = feedw('openCourse');
  name.onclick = () => g.courseId && typeof workspaceOpen === 'function' && workspaceOpen('course', g.courseId);
  const count = feedEl('button', feedw('newMsgs', { n: g.unread }) + (g.mentions ? ' · ' + feedw('newMentions', { n: g.mentions }) : ''), 'feed-count');
  count.type = 'button';
  count.title = feedw('openChat');
  count.onclick = () => g.courseId && typeof chatOpen === 'function' && chatOpen(g.courseId);
  head.append(av, name, count, feedEl('time', feedAgo(g.last_at, now), 'feed-time'));
  const list = feedEl('ul', '', 'feed-sublist');
  for (const i of g.items) list.append(feedMessageCard(i, now, null));
  const rest = g.unread - g.items.length;
  li.append(head, list);
  if (rest > 0) li.append(feedEl('p', feedw('another', { n: rest }), 'feed-rest'));
  return li;
}
function feedFilesCard(f) {
  const li = feedEl('li', '', 'feed-card feed-files fresh');
  li.dataset.feedFiles = f.courseId;
  const head = feedEl('div', '', 'feed-course-head');
  const av = feedEl('span', (f.title || '?').slice(0, 1), 'feed-course-av');
  av.setAttribute('aria-hidden', 'true');
  const name = feedEl('button', f.title || feedw('unknown'), 'feed-course-name');
  name.type = 'button';
  name.title = feedw('openCourse');
  name.onclick = () => typeof shellOpenCourse === 'function' && shellOpenCourse(f.courseId, 'exams');
  head.append(av, name, feedEl('span', feedw('newFiles', { n: f.count }), 'feed-count static'));
  const list = feedEl('ul', '', 'feed-sublist feed-filelist');
  for (const i of f.items.slice(0, 5)) {
    const row = feedEl('li', '', 'feed-file');
    const b = feedEl('button', '📄 ' + i.name, 'feed-file-open');
    b.type = 'button';
    b.title = [i.raw || i.period, i.year].filter(Boolean).join(' ');
    b.onclick = () => typeof viewerOpen === 'function' && viewerOpen({ snapshot: data.snapshot, path: i.path, blob: i.blob, name: i.name });
    row.append(b, feedEl('span', [i.raw || i.period, i.year].filter(Boolean).join(' '), 'feed-file-meta'));
    list.append(row);
  }
  li.append(head, list);
  if (f.count > 5) li.append(feedEl('p', feedw('filesMore', { n: f.count - 5 }), 'feed-rest'));
  return li;
}
function feedSection(title, rows, none, key, make) {
  const sec = feedEl('section', '', 'feed-sec');
  const h = feedEl('h3', title + (rows.length ? ' · ' + rows.length : ''));
  sec.append(h);
  if (!rows.length) { sec.append(feedEl('p', none, 'feed-empty')); return sec; }
  const ul = feedEl('ul', '', 'feed-list');
  const limit = feed.shown[key];
  for (const r of rows.slice(0, limit)) ul.append(make(r));
  sec.append(ul);
  if (rows.length > limit) {
    const more = feedEl('button', feedw('more', { n: rows.length - limit }), 'feed-more');
    more.type = 'button';
    more.onclick = () => { feed.shown[key] += FEED_PAGE; feedDrawAll(true); more.focus?.(); };
    sec.append(more);
  }
  return sec;
}
function feedSignature(m, extra) {
  return JSON.stringify([extra, m.forYou.map((r) => [r.id, r.fresh, r.unread, r.liked]), m.groups.map((g) => [g.course, g.unread, g.mentions, g.fresh, g.items.map((i) => [i.id, i.liked])],), m.files.map((f) => [f.courseId, f.count]), m.unplaced, feed.failed, typeof lang === 'string' ? lang : '', feed.shown.forYou, feed.shown.groups, feed.shown.files]);
}
function feedDraw(panel, force) {
  const st = feed.state;
  const m = st ? feedModel() : null;
  const sig = m ? feedSignature(m, [feed.visit?.seen, typeof peopleFeedSig === 'function' ? peopleFeedSig() : '']) : 'loading' + feed.failed;
  if (!force && panel._feedSig === sig && panel.querySelector('.feed-view')) return;
  panel._feedSig = sig;
  const keep = panel.querySelector('.feed-view')?.parentElement?.scrollTop ?? 0;
  const root = feedEl('div', '', 'feed-view'), head = feedEl('div', '', 'planner-head feed-head');
  head.append(feedEl('h2', '♥ ' + feedw('title')), feedEl('p', feedw('intro')));
  root.append(head);
  if (!m) root.append(feedEl('p', feed.failed ? feedw('failed') : feedw('loading'), 'feed-empty'));
  else {
    const now = Date.now();
    root.append(feedSection(feedw('forYou'), m.forYou, feedw('forYouNone'), 'forYou', (r) => feedMessageCard(r, now, r.kind)));
    const friends = typeof peopleFeedSection === 'function' ? peopleFeedSection() : null; // D413 (S1): «Από φίλους», posts from web/people.js
    if (friends) root.append(friends);
    const followed = typeof feedFollowedChannels === 'function' ? feedFollowedChannels() : null;
    root.append(feedSection(feedw('courses'), m.groups, followed && !followed.length ? feedw('coursesFollow') : feedw('coursesNone'), 'groups', (g) => feedGroupCard(g, now)));
    root.append(feedSection(feedw('files'), m.files, feedw('filesNone'), 'files', feedFilesCard));
    const sol = feedEl('section', '', 'feed-sec');
    sol.append(feedEl('h3', feedw('solutions')), feedEl('p', feedw('solutionsNone'), 'feed-empty'));
    root.append(sol, feedEl('p', feedw('foot'), 'feed-foot'));
  }
  panel.replaceChildren(root);
  if (keep) panel.scrollTop = keep;
}
function feedPanel(panel) {
  feedPrune();
  feedPanels.add(panel);
  feed.visitWanted = true;
  if (feed.state && !feed.visit) feed.visit = { seen: feed.state.marks.seen, snap: feed.state.marks.snap, files: new Map((feed.state.files?.added || []).map((f) => [f.path, f])) };
  feed.shown = { forYou: FEED_PAGE, groups: FEED_PAGE, files: FEED_PAGE };
  feedDraw(panel, true);
  feedPollSchedule();
  feedLoad().then(feedSeenSoon);
}
// the home: three rows and «See all»
function feedHome() {
  const box = feedEl('section', '', 'home-feed');
  box.id = 'home-feed';
  feedHomeFill(box);
  feedPollSchedule();
  if (!feed.state) feedLoad();
  return box;
}
function feedHomeFill(box) {
  const m = feed.state ? feedModel() : null, top = m ? feedTop(m, 3) : [], now = Date.now();
  const sig = JSON.stringify([top.map((t) => [t.type, t.row.key, t.row.fresh, t.row.unread, t.row.count]), !!m, typeof lang === 'string' ? lang : '']);
  if (box.dataset.sig === sig) return;
  box.dataset.sig = sig;
  const head = feedEl('div', '', 'home-feed-head');
  head.append(feedEl('h3', feedw('home')));
  const all = feedEl('button', feedw('seeAll'), 'home-feed-all');
  all.type = 'button';
  all.onclick = () => typeof workspaceOpen === 'function' && workspaceOpen('feed');
  head.append(all);
  const list = feedEl('ul', '', 'home-feed-list');
  for (const t of top) {
    const li = feedEl('li', '', 'home-feed-row' + (t.row.fresh ? ' fresh' : ''));
    const b = feedEl('button', '', 'home-feed-open');
    b.type = 'button';
    if (t.type === 'for_you') {
      b.append(feedAvatar(t.row), feedEl('span', t.row.name + ' ' + feedw(t.row.kind) + ' · ' + feedExcerpt(t.row.text), 'home-feed-text'), feedEl('time', feedAgo(t.row.at, now), 'feed-time'));
      b.onclick = () => feedOpenMessage(t.row);
    } else if (t.type === 'course') {
      b.append(feedEl('span', (t.row.title || '?').slice(0, 1), 'feed-course-av'), feedEl('span', t.row.title + ' · ' + feedw('newMsgs', { n: t.row.unread }), 'home-feed-text'), feedEl('time', feedAgo(t.row.last_at, now), 'feed-time'));
      b.onclick = () => t.row.courseId && typeof chatOpen === 'function' && chatOpen(t.row.courseId);
    } else {
      b.append(feedEl('span', (t.row.title || '?').slice(0, 1), 'feed-course-av'), feedEl('span', (t.row.title || feedw('unknown')) + ' · ' + feedw('newFiles', { n: t.row.count }), 'home-feed-text'));
      b.onclick = () => typeof shellOpenCourse === 'function' && shellOpenCourse(t.row.courseId, 'exams');
    }
    li.append(b);
    list.append(li);
  }
  box.replaceChildren(head, top.length ? list : feedEl('p', m ? feedw('homeNone') : feedw('loading'), 'feed-empty'));
}
// The rail's button: its count of what is new (the server's mark: it goes when the person has looked) and the rings on the avatars.
function feedBadgeDraw() {
  const b = document.getElementById('feed');
  if (!b) return;
  const n = feed.state ? feedModel().badge : 0;
  if (n > 0) { b.dataset.badge = n > 99 ? '99+' : String(n); b.setAttribute('aria-label', (b.dataset.label ? feedw('title') : feedw('title')) + ' · ' + feedw('badge', { n })); }
  else { delete b.dataset.badge; b.removeAttribute('aria-label'); }
}
function feedRingsDraw() {
  feed.rings = feed.state ? feedModel().rings : new Set();
  for (const a of document.querySelectorAll('.chat-avatar[data-author]')) {
    if (feedRing(a.dataset.author)) a.dataset.ring = '1';
    else delete a.dataset.ring;
  }
}
function feedDrawAll(force = false) {
  if (typeof document === 'undefined') return;
  feedPrune();
  for (const p of feedPanels) if (p.isConnected) feedDraw(p, force);
  const home = document.getElementById('home-feed');
  if (home) feedHomeFill(home);
  feedBadgeDraw();
  feedRingsDraw();
  if (feed.state && [...feedPanels].some(feedVisible)) feedSeenSoon();
}
function feedOpenMessage(r) {
  if (typeof chatGoto === 'function') { chatGoto(r.ch, r.id).then((ok) => { if (!ok && typeof workspaceOpen === 'function') workspaceOpen('chat'); }); return; }
  if (typeof workspaceOpen === 'function') workspaceOpen('chat');
}
// ♥ on a double click: an ordinary reaction, sent once (a heart already there stays).
async function feedLike(r, box) {
  if (typeof chatHeartPop === 'function') chatHeartPop(box);
  if (r.liked) return;
  r.liked = true;
  box.classList.add('liked');
  const body = { msg: r.id, emoji: typeof CHAT_LIKE === 'string' ? CHAT_LIKE : '❤️', on: true };
  let ok = false;
  try {
    // A loaded chat keeps its state in step (chatOp); one that is not loaded is left alone: the feed never loads it, so it marks nothing read.
    if (typeof chat === 'object' && chat.state && typeof chatOp === 'function') ok = !!(await chatOp('msg.react', body));
    else { await api('/api/chat/op', { kind: 'msg.react', body }); ok = true; }
  } catch { ok = false; }
  if (!ok) { r.liked = false; box.classList.remove('liked'); return; }
  feedLoad();
}
function feedLabels() { feed.homeSig = ''; for (const p of feedPanels) p._feedSig = ''; feedDrawAll(true); const h = document.getElementById('home-feed'); if (h) { h.dataset.sig = ''; feedHomeFill(h); } }

// The ring switch (Settings, «Chat notices»): kept for this window's profile like the desktop-notice switch; on by default. Only whether a ring is drawn.
const FEED_RING_KEY = 'desmou.feed.rings';
function feedRingSetting() {
  const wrap = feedEl('div'), label = feedEl('label'), box = feedEl('input'), hint = feedEl('p', '', 'settings-hint');
  box.type = 'checkbox';
  box.id = 'settings-feed-rings';
  hint.id = 'settings-feed-rings-hint';
  label.append(box, feedEl('span', ''));
  box.addEventListener('change', () => { try { localStorage.setItem(FEED_RING_KEY, box.checked ? '1' : '0'); } catch { /* a profile without storage keeps the default */ } feedRingsDraw(); feedRingDraw(); });
  wrap.append(label, hint);
  return wrap;
}
function feedRingDraw() {
  const box = document.getElementById('settings-feed-rings');
  if (!box) return;
  box.checked = feedRingsOn();
  box.parentElement.querySelector('span').textContent = ' ' + feedw('rings');
  document.getElementById('settings-feed-rings-hint').textContent = feedw('ringsNote');
}
