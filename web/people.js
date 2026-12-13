'use strict';
// D413, D414 (slice S1 of docs/DESMOU_PEOPLE_POSTS_DESIGN.md): profiles and posts for chosen friends, the front end.
// A profile (my card, field by field for friends or for me only; School and role «δηλωμένο», never verified), a post that only the friends
// chosen for it can open (sealed once under its own key, the key to each of them), a link or pictures shared without anything being
// fetched (tracking parameters removed and shown; pictures re-encoded here so their location and camera data are gone), the private
// exchange on the local network (its own switch, off by default) and «Τι νέο · Από φίλους». Everything comes from /api/posts/*
// (desmou/api/posts.py). There is no relay yet: a dismissible line says how posts arrive today, and nothing claims the internet.
// The model (peopleCleanUrl, peopleSite, peopleAgo, peopleDelivery, peopleFeedRows, the words) takes no page: tests/test_people_js.js.

const PEOPLE_POLL_MS = 10000;
const PEOPLE_MAX_PX = 1600;
const PEOPLE_AVATAR_PX = 128;
const peopleWords = {
  en: {
    profile: 'Profile', me: 'My profile', loading: 'Loading…', failed: 'Could not load the profiles and posts. It will try again.',
    note: 'No relay yet: posts reach friends on this same computer (a rehearsal) or on the same local network when you are both open.', noteClose: 'Hide',
    publicLine: 'public in the chat: name and colour', declared: 'declared', friendsOnly: 'for friends only', meOnly: 'only me',
    edit: 'Edit', newPost: 'New post', message: 'Message', posts: 'posts', friends: 'friends', lists: 'saved lists',
    tabPosts: 'Posts', tabShares: 'Shares', tabFriends: 'Friends', tabSolutions: 'Solutions', tabAbout: 'About',
    noPosts: 'No posts yet.', noShares: 'No shared links yet.', noFriends: 'No friends yet. A friend is made with an invitation link in the private messages, or rehearse with Despina and Ermioni.',
    rehearse: 'Rehearse with Despina and Ermioni', rehearseOff: 'End the rehearsal', rehearsal: 'rehearsal', invite: 'Invite a friend',
    rehearsalNote: 'Despina and Ermioni are two rehearsal copies of DesMou on this computer, not people. They have profiles, send you a post each and see only what you choose to show them.',
    school: 'School', role: 'Role', year: 'Year', bio: 'About me', links: 'Links', avatar: 'Picture', gh: 'GitHub login', name: 'Name and colour',
    nameNote: 'Your chat pseudonym and colour: public, as in the chat. Change them in the chat.', visFriends: 'Friends', visMe: 'Only me',
    yearN: 'Year {n}', noValue: '—', chooseAvatar: 'Choose a picture', removeAvatar: 'Remove', ghNote: 'Only if you want the «Solutions» tab: it ties your pseudonym to this GitHub account for whoever sees it.',
    linkPh: 'https://…', save: 'Save', cancel: 'Cancel', close: 'Close', saved: 'Saved',
    editTitle: 'Edit profile', editHelp: 'Beyond name and colour, each field goes to your friends or stays on this computer. School and role are declared: nobody verifies them.',
    newTitle: 'New post', textPh: 'What do you want to share?', addLink: 'Link', addPicture: 'Picture', linkTitlePh: 'Title (yours: the page is not read)', linkNotePh: 'A note (optional)',
    linkCard: 'Title and note from you: the page is not read', removedParams: 'removed from the address: {list}', noParams: 'nothing to remove from the address',
    badLink: 'This is not a web address (http or https).', photoNote: 'The location and camera data of the photo were removed', svgNo: 'SVG is not accepted (it can carry a script).',
    notPicture: 'Only pictures: JPEG, PNG, WebP or GIF.', tooBig: 'The post would be larger than 1 MiB: use fewer or smaller pictures.', tooMany: 'At most {n} pictures.',
    who: 'Who sees it', allFriends: 'All friends ({n})', newList: '+ new list', listName: 'List name', listSave: 'Save list', listDrop: 'Delete list',
    chooseWho: 'Choose who sees it: nothing is chosen for you.', publish: 'Publish', publishing: 'Publishing…',
    lockLine: 'End-to-end encrypted · {n} friends see it, nobody else · what is delivered cannot be called back', lockLine1: 'End-to-end encrypted · 1 friend sees it, nobody else · what is delivered cannot be called back',
    lanLine: 'It arrives when you are both open on the same network.', localLine: 'On this computer: a rehearsal copy opens it at once.',
    sharedWithYou: 'Shared with you', seenBy: 'Seen by {n}', seenBy1: 'Seen by 1', delivered: 'delivered to {d} of {n}', queued: 'waiting: arrives when they open',
    youLabel: 'You', like: '♥', liked: 'You ♥ this', likes: '♥ {n}', replyPrivately: 'Reply privately', open: 'Open', opened: 'Opened in your browser',
    del: 'Delete', delMine: 'Delete for everyone who has it?', delMineNote: 'Copies that are offline or changed may keep it.', hide: 'Remove from this computer',
    audienceEdit: 'Who sees it', audienceSaved: 'Saved. Those who already have it keep it.', keptNote: 'Already delivered: {n} keep it (delivered cannot be called back).',
    pending: '{n} post(s) still arriving', feedTitle: 'From friends', feedAll: 'All', feedFriends: 'From friends', feedMine: 'Mine', feedNone: 'Nothing from friends yet.',
    feedEmpty: 'Posts your friends share with you and your own show here.',
    lanTitle: 'Private messages and posts on the local network', lanOff: 'Local network · off', lanOn: 'Local network · on', lanPeers: 'Local network · {n}',
    lanHelp: 'With this on, your private messages, groups and posts also travel to copies of DesMou on the same network (Wi-Fi), when both are open. Only sealed envelopes go; a copy can ask only for the mailboxes it can already name.',
    lanWatch: 'Someone watching the same network sees which computer asks which and when, not what.', lanNeedsChat: 'It needs the chat’s local network too (Chat ▸ Network).',
    lanTurnOn: 'Turn on', lanTurnOff: 'Turn off', openChat: 'Open the chat',
    solutionsOf: 'What DesMou last read from GitHub for @{gh}: stamped solutions and submissions.', solutionsNone: 'Nothing read yet for @{gh}. Open «GitHub» to read the solutions repository.',
    stage_stamped: 'stamped', stage_published: 'published', stage_ready: 'ready', stage_changes: 'changes', stage_review: 'in review', stage_submitted: 'submitted',
    now: 'now', min: '{n} min', hour: '{n} h', day: '{n} d', notFriend: 'Not a friend any more.', blocked: 'Blocked: their posts are not read.', unknown: 'a friend',
    picture: 'picture', aboutEmpty: 'Nothing here yet.',
    sch_arch: 'Architecture', sch_chem: 'Chemical Engineering', sch_civil: 'Civil Engineering', sch_ece: 'Electrical and Computer Engineering', sch_mech: 'Mechanical Engineering',
    sch_mining: 'Mining and Metallurgical Engineering', sch_naval: 'Naval Architecture and Marine Engineering', sch_rural: 'Rural, Surveying and Geoinformatics Engineering',
    sch_semfe: 'Applied Mathematical and Physical Sciences', sch_other: 'Other',
    role_student: 'Student', role_teacher: 'Teacher', role_alumnus: 'Alumnus', role_staff: 'Staff',
  },
  el: {
    profile: 'Προφίλ', me: 'Το προφίλ μου', loading: 'Φόρτωση…', failed: 'Δεν φορτώθηκαν τα προφίλ και τα posts. Θα ξαναδοκιμάσει.',
    note: 'Χωρίς relay ακόμη: τα posts φτάνουν σε φίλους στον ίδιο υπολογιστή (πρόβα) ή στο ίδιο τοπικό δίκτυο όταν είστε και οι δύο ανοιχτοί.', noteClose: 'Απόκρυψη',
    publicLine: 'δημόσιο στο chat: όνομα και χρώμα', declared: 'δηλωμένο', friendsOnly: 'μόνο για φίλους', meOnly: 'μόνο εγώ',
    edit: 'Επεξεργασία', newPost: 'Νέο post', message: 'Μήνυμα', posts: 'posts', friends: 'φίλοι', lists: 'λίστες κοινού',
    tabPosts: 'Posts', tabShares: 'Κοινοποιήσεις', tabFriends: 'Φίλοι', tabSolutions: 'Λύσεις', tabAbout: 'Σχετικά',
    noPosts: 'Κανένα post ακόμη.', noShares: 'Καμία κοινοποίηση ακόμη.', noFriends: 'Κανένας φίλος ακόμη. Φίλος γίνεται με link πρόσκλησης στα ιδιωτικά μηνύματα, ή κάνε πρόβα με τη Δέσποινα και την Ερμιόνη.',
    rehearse: 'Πρόβα με Δέσποινα και Ερμιόνη', rehearseOff: 'Τέλος πρόβας', rehearsal: 'πρόβα', invite: 'Κάλεσε έναν φίλο',
    rehearsalNote: 'Η Δέσποινα και η Ερμιόνη είναι δύο δοκιμαστικά αντίγραφα του DesMou σε αυτόν τον υπολογιστή, όχι άνθρωποι. Έχουν προφίλ, σου στέλνουν από ένα post και βλέπουν μόνο ό,τι διαλέξεις να τους δείξεις.',
    school: 'Σχολή', role: 'Ρόλος', year: 'Έτος', bio: 'Λίγα λόγια', links: 'Σύνδεσμοι', avatar: 'Εικόνα', gh: 'Λογαριασμός GitHub', name: 'Όνομα και χρώμα',
    nameNote: 'Το ψευδώνυμο και το χρώμα σου στο chat: δημόσια, όπως στο chat. Αλλάζουν από το chat.', visFriends: 'Φίλοι', visMe: 'Μόνο εγώ',
    yearN: '{n}ο έτος', noValue: '—', chooseAvatar: 'Διάλεξε εικόνα', removeAvatar: 'Αφαίρεση', ghNote: 'Μόνο αν θέλεις την καρτέλα «Λύσεις»: δένει το ψευδώνυμό σου με αυτόν τον λογαριασμό GitHub για όποιον τη βλέπει.',
    linkPh: 'https://…', save: 'Αποθήκευση', cancel: 'Άκυρο', close: 'Κλείσιμο', saved: 'Αποθηκεύτηκε',
    editTitle: 'Επεξεργασία προφίλ', editHelp: 'Πέρα από όνομα και χρώμα, κάθε πεδίο πάει στους φίλους σου ή μένει σε αυτόν τον υπολογιστή. Σχολή και ρόλος είναι δηλωμένα: δεν τα επιβεβαιώνει κανείς.',
    newTitle: 'Νέο post', textPh: 'Τι θέλεις να μοιραστείς;', addLink: 'Σύνδεσμος', addPicture: 'Εικόνα', linkTitlePh: 'Τίτλος (δικός σου: η σελίδα δεν διαβάζεται)', linkNotePh: 'Σημείωση (προαιρετική)',
    linkCard: 'Τίτλος και σημείωση από εσένα: η σελίδα δεν διαβάζεται', removedParams: 'αφαιρέθηκαν από τη διεύθυνση: {list}', noParams: 'τίποτα για αφαίρεση από τη διεύθυνση',
    badLink: 'Αυτό δεν είναι διεύθυνση ιστού (http ή https).', photoNote: 'Η τοποθεσία και τα στοιχεία κάμερας της φωτογραφίας αφαιρέθηκαν', svgNo: 'Το SVG δεν γίνεται δεκτό (μπορεί να κρύβει script).',
    notPicture: 'Μόνο εικόνες: JPEG, PNG, WebP ή GIF.', tooBig: 'Το post θα ξεπερνούσε το 1 MiB: βάλε λιγότερες ή μικρότερες εικόνες.', tooMany: 'Το πολύ {n} εικόνες.',
    who: 'Ποιος το βλέπει', allFriends: 'Όλοι οι φίλοι ({n})', newList: '+ νέα λίστα', listName: 'Όνομα λίστας', listSave: 'Αποθήκευση λίστας', listDrop: 'Διαγραφή λίστας',
    chooseWho: 'Διάλεξε ποιος το βλέπει: τίποτα δεν είναι προεπιλεγμένο.', publish: 'Δημοσίευση', publishing: 'Δημοσίευση…',
    lockLine: 'Κρυπτογραφημένο από άκρο σε άκρο · το βλέπουν {n} φίλοι, κανείς άλλος · ό,τι παραδοθεί δεν ανακαλείται', lockLine1: 'Κρυπτογραφημένο από άκρο σε άκρο · το βλέπει 1 φίλος, κανείς άλλος · ό,τι παραδοθεί δεν ανακαλείται',
    lanLine: 'Φτάνει όταν είστε και οι δύο ανοιχτοί στο ίδιο δίκτυο.', localLine: 'Σε αυτόν τον υπολογιστή: ένα δοκιμαστικό αντίγραφο το ανοίγει αμέσως.',
    sharedWithYou: 'Μοιράστηκε μαζί σου', seenBy: 'Το βλέπουν {n}', seenBy1: 'Το βλέπει 1', delivered: 'παραδόθηκε σε {d} από {n}', queued: 'σε αναμονή: φτάνει όταν ανοίξουν',
    youLabel: 'Εσύ', like: '♥', liked: 'Έβαλες ♥', likes: '♥ {n}', replyPrivately: 'Απάντηση ιδιωτικά', open: 'Άνοιγμα', opened: 'Άνοιξε στον browser σου',
    del: 'Διαγραφή', delMine: 'Διαγραφή για όλους όσοι το έχουν;', delMineNote: 'Αντίγραφα κλειστά ή πειραγμένα μπορεί να το κρατήσουν.', hide: 'Αφαίρεση από αυτόν τον υπολογιστή',
    audienceEdit: 'Ποιος το βλέπει', audienceSaved: 'Αποθηκεύτηκε. Όσοι το έχουν ήδη, το κρατούν.', keptNote: 'Ήδη παραδομένο: το κρατούν {n} (ό,τι παραδόθηκε δεν ανακαλείται).',
    pending: '{n} post ακόμη έρχονται', feedTitle: 'Από φίλους', feedAll: 'Όλα', feedFriends: 'Από φίλους', feedMine: 'Δικά μου', feedNone: 'Τίποτα από φίλους ακόμη.',
    feedEmpty: 'Εδώ φαίνονται τα posts που μοιράζονται μαζί σου οι φίλοι σου, και τα δικά σου.',
    lanTitle: 'Ιδιωτικά και posts στο τοπικό δίκτυο', lanOff: 'Τοπικό δίκτυο · κλειστό', lanOn: 'Τοπικό δίκτυο · ανοιχτό', lanPeers: 'Τοπικό δίκτυο · {n}',
    lanHelp: 'Ανοιχτό, τα ιδιωτικά μηνύματα, οι ομάδες και τα posts σου ταξιδεύουν και σε αντίγραφα του DesMou στο ίδιο δίκτυο (Wi-Fi), όταν είναι και τα δύο ανοιχτά. Φεύγουν μόνο σφραγισμένοι φάκελοι· ένα αντίγραφο ζητά μόνο γραμματοκιβώτια που ήδη ξέρει να ονομάσει.',
    lanWatch: 'Όποιος παρακολουθεί το ίδιο δίκτυο βλέπει ποιος υπολογιστής ρωτά ποιον και πότε, όχι τι.', lanNeedsChat: 'Χρειάζεται και το τοπικό δίκτυο του chat (Chat ▸ Δίκτυο).',
    lanTurnOn: 'Άνοιγμα', lanTurnOff: 'Κλείσιμο', openChat: 'Άνοιγμα του chat',
    solutionsOf: 'Ό,τι διάβασε τελευταία το DesMou από το GitHub για τον @{gh}: λύσεις με σφραγίδα και υποβολές.', solutionsNone: 'Τίποτα ακόμη για τον @{gh}. Άνοιξε το «GitHub» για να διαβαστεί το αποθετήριο λύσεων.',
    stage_stamped: 'με σφραγίδα', stage_published: 'δημοσιευμένη', stage_ready: 'έτοιμη', stage_changes: 'αλλαγές', stage_review: 'σε έλεγχο', stage_submitted: 'υποβλήθηκε',
    now: 'τώρα', min: '{n} λ.', hour: '{n} ώ.', day: '{n} μ.', notFriend: 'Δεν είναι πια φίλος.', blocked: 'Μπλοκαρισμένος: τα posts του δεν διαβάζονται.', unknown: 'ένας φίλος',
    picture: 'εικόνα', aboutEmpty: 'Τίποτα εδώ ακόμη.',
    sch_arch: 'Αρχιτεκτόνων Μηχανικών', sch_chem: 'Χημικών Μηχανικών', sch_civil: 'Πολιτικών Μηχανικών', sch_ece: 'ΣΗΜΜΥ', sch_mech: 'Μηχανολόγων Μηχανικών',
    sch_mining: 'Μηχανικών Μεταλλείων-Μεταλλουργών', sch_naval: 'Ναυπηγών Μηχανολόγων Μηχανικών', sch_rural: 'Αγρονόμων και Τοπογράφων Μηχανικών',
    sch_semfe: 'ΣΕΜΦΕ', sch_other: 'Άλλη',
    role_student: 'Φοιτητής/τρια', role_teacher: 'Διδάσκων/ουσα', role_alumnus: 'Απόφοιτος', role_staff: 'Προσωπικό',
  },
};
const ppw = (k, vars) => {
  let s = peopleWords[typeof lang === 'string' && lang === 'el' ? 'el' : 'en'][k] ?? k;
  for (const [a, b] of Object.entries(vars || {})) s = s.replaceAll('{' + a + '}', String(b));
  return s;
};

// ---------------------------------------------------------------- the model (no page)
// The same list as desmou.community.posts.TRACKING: a parameter goes only when its whole name is one of these (or starts with utm_).
const PEOPLE_TRACKING = /^(?:utm_[a-z0-9_]+|fbclid|gclid|dclid|gbraid|wbraid|msclkid|yclid|twclid|ttclid|igsh|igshid|trk|trkinfo|trackingid|lipi|rcm|mc_cid|mc_eid|_hsenc|_hsmi|mkt_tok|si|ref_src|ref_url|spm|_ga|_gl|share_id|sharer_id)$/i;
const PEOPLE_SITES = { 'linkedin.com': 'LinkedIn', 'lnkd.in': 'LinkedIn', 'instagram.com': 'Instagram', 'instagr.am': 'Instagram', 'github.com': 'GitHub',
  'youtube.com': 'YouTube', 'youtu.be': 'YouTube', 'facebook.com': 'Facebook', 'fb.com': 'Facebook', 'x.com': 'X', 'twitter.com': 'X' };
// {url, removed, host} of a pasted address: http or https only, no user name in it; the tracking parameters are taken out. Nothing is fetched.
function peopleCleanUrl(text) {
  const raw = String(text || '').trim();
  if (!raw || raw.length > 2000 || /\s/.test(raw)) return null;
  let u;
  try { u = new URL(raw); } catch { return null; }
  if (!['http:', 'https:'].includes(u.protocol) || u.username || u.password || !u.hostname) return null;
  const removed = [];
  for (const k of [...u.searchParams.keys()]) if (PEOPLE_TRACKING.test(k) && !removed.some((r) => r.toLowerCase() === k.toLowerCase())) removed.push(k);
  for (const k of removed) for (const key of [...u.searchParams.keys()]) if (key.toLowerCase() === k.toLowerCase()) u.searchParams.delete(key);
  return { url: u.toString(), removed, host: u.hostname };
}
function peopleSite(url) {
  let host = '';
  try { host = new URL(url).hostname.toLowerCase(); } catch { return ''; }
  for (const p of ['www.', 'm.', 'mobile.']) if (host.startsWith(p)) { host = host.slice(p.length); break; }
  for (const [d, n] of Object.entries(PEOPLE_SITES)) if (host === d || host.endsWith('.' + d)) return n;
  return host;
}
// The address as a card shows it: the host in full, then a shortened path (a link is never shown as anything else than where it goes).
function peopleShortUrl(url, max = 48) {
  try {
    const u = new URL(url), rest = (u.pathname + u.search).replace(/\/$/, '');
    const s = u.host + rest;
    return s.length <= max ? s : u.host + (rest.length > max - u.host.length - 1 ? rest.slice(0, Math.max(6, max - u.host.length - 1)) + '…' : rest);
  } catch { return String(url).slice(0, max); }
}
function peopleAgo(at, now) {
  const s = Math.max(0, Math.floor((now - at) / 1000));
  if (s < 60) return ppw('now');
  if (s < 3600) return ppw('min', { n: Math.floor(s / 60) });
  if (s < 86400) return ppw('hour', { n: Math.floor(s / 3600) });
  return ppw('day', { n: Math.floor(s / 86400) });
}
// The line of one of my posts: who sees it and how many already have it (delivered is what a friend's copy fetched).
function peopleDelivery(a) {
  if (!a || !a.total) return '';
  const head = (a.total === 1 ? ppw('seenBy1') : ppw('seenBy', { n: a.total }));
  if (a.delivered >= a.total) return head + ' · ' + ppw('delivered', { d: a.delivered, n: a.total });
  return head + ' · ' + ppw('delivered', { d: a.delivered, n: a.total }) + (a.queued ? ' · ' + ppw('queued') : '');
}
function peopleInitial(name) { const s = String(name || '?').trim(); return ([...s][0] || '?').toUpperCase(); }
function peopleSchool(code) { return code ? ppw('sch_' + code) : ''; }
function peopleRole(code) { return code ? ppw('role_' + code) : ''; }
// The rows of «Από φίλους»: every post here (mine and what friends sent), newest first; the filter keeps friends' or mine.
function peopleFeedRows(posts, filter) {
  const list = (posts || []).filter((p) => p && p.state === 'ok' && (filter === 'mine' ? p.mine : filter === 'friends' ? !p.mine : true));
  return list.sort((a, b) => b.at - a.at || (a.id < b.id ? -1 : 1));
}
// Who a post goes to: the chosen ids that are still friends, in the friends' order; an empty choice is no choice (nothing preselected).
function peopleAudience(friends, chosen) {
  const set = new Set(chosen || []);
  return (friends || []).filter((f) => set.has(f.id)).map((f) => f.id);
}
// The budget of each picture so that the post stays within 1 MiB: what is left after the text and the signed head, shared out.
function peopleBudget(limit, count, textBytes) {
  const left = limit - 16384 - (textBytes || 0);
  return count > 0 ? Math.floor(left / count) : left;
}

// ---------------------------------------------------------------- the state
const people = { state: null, posts: null, failed: false, loading: null, panels: new Set(), timer: null, profiles: new Map(), urls: new Map(), avatars: new Map(),
  tab: new Map(), feedFilter: 'all', rev: 0, busy: false, board: null, message: '' };
function peopleStored(name) { try { return localStorage.getItem('desmou.people.' + name); } catch { return null; } }
function peopleStore(name, value) { try { localStorage.setItem('desmou.people.' + name, value); } catch {} }
async function peopleCall(path, body) { return api(path, body || {}); }
async function peopleLoad() {
  if (people.loading) return people.loading;
  people.loading = (async () => {
    try {
      const [state, list] = await Promise.all([peopleCall('/api/posts/state'), peopleCall('/api/posts/list', { who: null, limit: 100 })]);
      people.state = state; people.posts = list; people.failed = false;
      for (const id of [...people.profiles.keys()]) people.profiles.set(id, await peopleCall('/api/posts/profile', { id }).catch(() => false));
    } catch { people.failed = true; } finally { people.loading = null; }
    people.rev++;
    peopleDrawAll();
  })();
  return people.loading;
}
async function peopleSync() {
  try { await peopleCall('/api/posts/sync'); } catch {}
  return peopleLoad();
}
function peopleVisible() {
  const shown = (p) => p.isConnected && p.getClientRects().length > 0;
  return [...people.panels].some(shown) || (typeof feedPanels !== 'undefined' && [...feedPanels].some(shown));
}
function peoplePoll() {
  if (!people.timer) people.timer = setInterval(() => { if (!document.hidden && peopleVisible()) peopleSync(); }, PEOPLE_POLL_MS);
}
function peopleAlive(p) { return p.isConnected || (typeof dockMounts !== 'undefined' && dockMounts.has(p.dataset.panelView)); }
function peopleDrawAll() {
  for (const p of [...people.panels]) { if (!peopleAlive(p)) people.panels.delete(p); else peopleDraw(p); }
  if (typeof feedDrawAll === 'function' && typeof feedPanels !== 'undefined' && feedPanels.size) feedDrawAll(true);
  const b = typeof document !== 'undefined' && document.getElementById('profile');
  if (b && people.posts) b.dataset.pending = people.posts.pending ? '1' : '';
}
function peopleFeedSig() { return people.rev + ':' + people.feedFilter; }
function peopleFriend(id) { return (people.state?.friends || []).find((f) => f.id === id) || null; }

// ---------------------------------------------------------------- pictures
function peopleEl(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; }
function peopleBtn(cls, text, fn, label) { const b = peopleEl('button', cls, text); b.type = 'button'; if (fn) b.onclick = fn; if (label) { b.setAttribute('aria-label', label); b.title = label; } return b; }
async function peopleBlobUrl(h) {
  if (people.urls.has(h)) return people.urls.get(h);
  const p = (async () => {
    const r = await fetch('/api/posts/file', { method: 'POST', headers: { 'X-DesMou-Session': session, 'Content-Type': 'application/json' }, body: JSON.stringify({ h }), credentials: 'omit', cache: 'no-store' });
    if (!r.ok) throw Error('picture');
    return URL.createObjectURL(await r.blob());
  })();
  people.urls.set(h, p);
  p.catch(() => people.urls.delete(h));
  return p;
}
function peopleImg(h, alt) {
  const img = peopleEl('img', 'pp-img');
  img.alt = alt || ppw('picture');
  img.decoding = 'async';
  img.dataset.h = h;
  peopleBlobUrl(h).then((u) => { img.src = u; }).catch(() => img.classList.add('pp-img-missing'));
  return img;
}
function peopleAvatarUrl(avatar) {
  if (!avatar?.d) return null;
  if (!people.avatars.has(avatar.d)) {
    try {
      const bin = atob(avatar.d), bytes = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      people.avatars.set(avatar.d, URL.createObjectURL(new Blob([bytes], { type: avatar.t })));
    } catch { return null; }
  }
  return people.avatars.get(avatar.d);
}
function peopleAvatar(who, size, avatar) {
  const a = peopleEl('span', 'pp-av' + (size ? ' pp-av-' + size : ''));
  a.style.setProperty('--c', who?.color || '#2888c7');
  a.setAttribute('aria-hidden', 'true');
  const url = peopleAvatarUrl(avatar);
  if (url) { const img = peopleEl('img'); img.src = url; img.alt = ''; a.append(img); } else a.textContent = peopleInitial(who?.name);
  return a;
}
async function peopleDecode(file) {
  if (typeof createImageBitmap === 'function') return createImageBitmap(file);
  const url = URL.createObjectURL(file);
  try { const img = new Image(); img.src = url; await img.decode(); return img; } finally { setTimeout(() => URL.revokeObjectURL(url), 1000); }
}
function peopleCanvasBlob(canvas, type, quality) { return new Promise((resolve) => canvas.toBlob(resolve, type, quality)); }
// A picture drawn again on a canvas: what leaves is only pixels (no EXIF, no XMP: no place, no camera). WebP where the browser writes it,
// JPEG otherwise; smaller and smaller until it fits the post's budget.
async function peopleReencode(file, budget, crop) {
  if (file.type === 'image/svg+xml' || /\.svg$/i.test(file.name || '')) throw Error('svg');
  if (!/^image\/(jpeg|png|webp|gif|avif|bmp)$/.test(file.type)) throw Error('type');
  const img = await peopleDecode(file);
  const w0 = img.width || img.naturalWidth, h0 = img.height || img.naturalHeight;
  const tries = crop ? [[crop, 0.82], [crop, 0.6], [crop, 0.4], [96, 0.4], [72, 0.35]] : [[PEOPLE_MAX_PX, 0.82], [PEOPLE_MAX_PX, 0.7], [1280, 0.7], [1024, 0.62], [800, 0.55], [640, 0.5]];
  for (const [px, q] of tries) {
    const canvas = document.createElement('canvas');
    let sx = 0, sy = 0, sw = w0, sh = h0, dw, dh;
    if (crop) { const side = Math.min(w0, h0); sx = (w0 - side) / 2; sy = (h0 - side) / 2; sw = sh = side; dw = dh = px; } else {
      const k = Math.min(1, px / Math.max(w0, h0)); dw = Math.max(1, Math.round(w0 * k)); dh = Math.max(1, Math.round(h0 * k));
    }
    canvas.width = dw; canvas.height = dh;
    const g = canvas.getContext('2d');
    g.fillStyle = '#ffffff'; g.fillRect(0, 0, dw, dh);
    g.drawImage(img, sx, sy, sw, sh, 0, 0, dw, dh);
    let blob = await peopleCanvasBlob(canvas, 'image/webp', q);
    if (!blob || blob.type !== 'image/webp') blob = await peopleCanvasBlob(canvas, 'image/jpeg', q);
    if (blob && blob.size <= budget) return blob;
  }
  throw Error('big');
}
async function peopleUpload(blob) {
  const r = await fetch('/api/posts/media', { method: 'POST', headers: { 'X-DesMou-Session': session, 'Content-Type': 'application/octet-stream' }, body: blob, credentials: 'omit', cache: 'no-store' });
  if (!r.ok) throw Error('upload');
  return r.json();
}
function peopleB64(buffer) { let s = ''; const b = new Uint8Array(buffer); for (let i = 0; i < b.length; i += 0x8000) s += String.fromCharCode(...b.subarray(i, i + 0x8000)); return btoa(s); }

// ---------------------------------------------------------------- the view
function profilePanel(panel, t) {
  people.panels.add(panel);
  panel.dataset.ppRef = t?.ref || '';
  peopleDraw(panel);
  peoplePoll();
  if (!people.state) peopleLoad(); else peopleSync();
}
function peopleOpen(id) {
  if (typeof workspaceOpen === 'function') workspaceOpen('profile', id || null);
}
function peopleTitle(ref) { if (!ref) return ppw('me'); const f = peopleFriend(ref); return f ? f.name : ppw('profile'); }
// A poll may finish between pointerdown and click. Keep the pressed control
// mounted through click, then draw the latest state once for this panel.
const peoplePresses = new WeakMap();
function peoplePress(panel, e) {
  if (e.button !== 0 || !e.isPrimary || !e.target.closest?.('button') || peoplePresses.has(panel)) return;
  const view = panel.ownerDocument.defaultView;
  const events = new view.AbortController();
  const hold = { refresh: false };
  peoplePresses.set(panel, hold);
  const release = event => {
    if (event.pointerId != null && event.pointerId !== e.pointerId) return;
    events.abort();
    peoplePresses.delete(panel);
    if (hold.refresh) view.setTimeout(() => {
      if (peopleAlive(panel)) peopleDraw(panel);
    }, 0);
  };
  for (const name of ['pointerup', 'pointercancel', 'blur', 'pagehide']) {
    view.addEventListener(name, release, { capture: name.startsWith('pointer'), signal: events.signal });
  }
}
function peopleDraw(panel) {
  const hold = peoplePresses.get(panel);
  if (hold) { hold.refresh = true; return; }
  const ref = panel.dataset.ppRef || null, keep = panel.scrollTop;
  const root = peopleEl('div', 'pp-root');
  root.dataset.ppRoot = '1';
  root.addEventListener('pointerdown', e => peoplePress(panel, e), true);
  if (!people.state) { root.append(peopleEl('p', 'pp-empty', people.failed ? ppw('failed') : ppw('loading'))); panel.replaceChildren(root); return; }
  if (peopleStored('note') !== 'hidden') {
    const n = peopleEl('div', 'pp-note');
    n.dataset.ppNote = '1';
    n.append(peopleEl('span', 'pp-note-i', 'ⓘ'), peopleEl('span', '', ppw('note')), peopleBtn('pp-x', '✕', () => { peopleStore('note', 'hidden'); peopleDrawAll(); }, ppw('noteClose')));
    n.lastChild.dataset.ppNoteClose = '1';
    root.append(n);
  }
  if (ref) peopleFriendView(root, ref); else peopleMineView(root);
  panel.replaceChildren(root);
  panel.scrollTop = keep;
}
function peopleChip(text, cls, title) { const c = peopleEl('span', 'pp-chip' + (cls ? ' ' + cls : ''), text); if (title) c.title = title; return c; }
function peopleHead(who, card, opts) {
  const head = peopleEl('section', 'pp-head');
  const cover = peopleEl('div', 'pp-cover');
  cover.style.setProperty('--c', who.color);
  const row = peopleEl('div', 'pp-head-row');
  const av = peopleAvatar(who, 'xl', card?.avatar);
  const main = peopleEl('div', 'pp-head-main');
  const h = peopleEl('h2', 'pp-name', who.name);
  if (who.rehearsal) h.append(' ', peopleChip(ppw('rehearsal'), 'pp-chip-rehearsal'));
  main.append(h, peopleEl('p', 'pp-sub', who.tag + ' · ' + ppw('publicLine')));
  const chips = peopleEl('div', 'pp-chips');
  if (card?.school) chips.append(peopleChip(peopleSchool(card.school), 'pp-chip-school'));
  if (card?.role) chips.append(peopleChip(peopleRole(card.role), 'pp-chip-role'));
  if (card?.year) chips.append(peopleChip(ppw('yearN', { n: card.year })));
  if (card?.school || card?.role) chips.append(peopleChip(ppw('declared'), 'pp-chip-declared'));
  if (chips.childNodes.length) main.append(chips);
  if (card?.bio) main.append(peopleEl('p', 'pp-bio', card.bio));
  if (card?.links?.length) {
    const links = peopleEl('div', 'pp-links');
    card.links.forEach((l, i) => {
      const b = peopleBtn('pp-chip pp-chip-link', l.site, () => peopleOpenLink(opts.self ? { card: 'me', i } : { card: who.id, i }), l.url);
      b.dataset.ppLink = String(i);
      links.append(b);
    });
    if (opts.self) links.append(peopleChip('🔒 ' + ppw('friendsOnly'), 'pp-chip-quiet'));
    main.append(links);
  }
  const stats = peopleEl('ul', 'pp-stats');
  for (const [n, w] of opts.stats) { const li = peopleEl('li'); li.append(peopleEl('b', '', String(n)), ' ' + w); stats.append(li); }
  main.append(stats);
  const acts = peopleEl('div', 'pp-acts');
  acts.append(...opts.actions);
  row.append(av, main, acts);
  head.append(cover, row);
  return head;
}
function peopleMineView(root) {
  const s = people.state, me = s.me, card = me.card;
  const mine = (people.posts?.posts || []).filter((p) => p.mine);
  const edit = peopleBtn('pp-btn', '✎ ' + ppw('edit'), () => peopleEditDialog());
  edit.dataset.ppEdit = '1';
  const add = peopleBtn('pp-btn pp-primary', '+ ' + ppw('newPost'), () => peopleComposer());
  add.dataset.ppNew = '1';
  add.disabled = !s.friends.length;
  if (!s.friends.length) add.title = ppw('noFriends');
  root.dataset.ppMe = '1';
  root.append(peopleHead({ ...me, rehearsal: false }, card, { self: true, stats: [[s.counts.mine, ppw('posts')], [s.friends.length, ppw('friends')], [s.audiences.length, ppw('lists')]], actions: [edit, add] }));
  const bar = peopleEl('div', 'pp-bar');
  bar.append(peopleLanChip());
  if (s.rehearsal) { const off = peopleBtn('pp-btn pp-quiet', ppw('rehearseOff'), () => peopleRehearse(false)); off.dataset.ppRehearseOff = '1'; bar.append(off); }
  else { const on = peopleBtn('pp-btn pp-quiet', ppw('rehearse'), () => peopleRehearse(true)); on.dataset.ppRehearse = '1'; bar.append(on); }
  if (people.posts?.pending) bar.append(peopleChip(ppw('pending', { n: people.posts.pending }), 'pp-chip-quiet'));
  if (people.message) bar.append(peopleEl('span', 'pp-msg', people.message));
  root.append(bar);
  if (!s.friends.length) {
    const empty = peopleEl('div', 'pp-card pp-empty-card');
    const go = peopleBtn('pp-btn pp-primary', ppw('rehearse'), () => peopleRehearse(true));
    go.dataset.ppRehearse = '2';
    const inv = peopleBtn('pp-btn', ppw('invite'), () => peopleInvite());
    empty.append(peopleEl('p', '', ppw('noFriends')), peopleEl('p', 'pp-quiet-text', ppw('rehearsalNote')), go, ' ', inv);
    root.append(empty);
  }
  const tabs = [['posts', ppw('tabPosts')], ['shares', ppw('tabShares')], ['friends', ppw('tabFriends')]];
  if (card.gh) tabs.push(['solutions', ppw('tabSolutions')]);
  tabs.push(['about', ppw('tabAbout')]);
  root.append(peopleTabs('me', tabs, (tab, box) => {
    if (tab === 'posts') box.append(peopleGrid(mine, ppw('noPosts')));
    else if (tab === 'shares') box.append(peopleShares(mine));
    else if (tab === 'friends') box.append(peopleFriendList(s.friends));
    else if (tab === 'solutions') box.append(peopleSolutions(card.gh));
    else box.append(peopleAbout(card, me.vis));
  }));
}
function peopleFriendView(root, fid) {
  let prof = people.profiles.get(fid);
  const f = peopleFriend(fid);
  if (prof === undefined) {
    people.profiles.set(fid, 'loading');
    peopleCall('/api/posts/profile', { id: fid }).then((p) => { people.profiles.set(fid, p); peopleDrawAll(); }).catch(() => { people.profiles.set(fid, false); peopleDrawAll(); });
  }
  if (prof === 'loading' || prof === undefined) prof = null;
  if (!f || prof === false) { root.append(peopleEl('p', 'pp-empty', prof === false || (people.state && !f) ? ppw('notFriend') : ppw('loading'))); return; }
  const who = prof?.friend || f, card = prof?.card || null;
  root.dataset.ppFriend = fid;
  const msg = peopleBtn('pp-btn pp-primary', '✉ ' + ppw('message'), () => peopleReply(fid));
  msg.dataset.ppMessage = '1';
  root.append(peopleHead(who, card, { self: false, stats: [[prof?.count ?? 0, ppw('posts')]], actions: [msg] }));
  if (prof?.friend?.blocked) { root.append(peopleEl('p', 'pp-empty', ppw('blocked'))); return; }
  const posts = prof?.posts || [];
  const list = Array.isArray(posts) ? posts : [];
  const tabs = [['posts', ppw('tabPosts')], ['shares', ppw('tabShares')]];
  if (card?.gh) tabs.push(['solutions', ppw('tabSolutions')]);
  tabs.push(['about', ppw('tabAbout')]);
  root.append(peopleTabs(fid, tabs, (tab, box) => {
    if (tab === 'posts') box.append(peopleGrid(list, ppw('noPosts')));
    else if (tab === 'shares') box.append(peopleShares(list));
    else if (tab === 'solutions') box.append(peopleSolutions(card.gh));
    else box.append(peopleAbout(card || {}, null));
  }));
}
function peopleTabs(key, tabs, fill) {
  const wrap = peopleEl('div', 'pp-tabwrap');
  const bar = peopleEl('div', 'pp-tabs');
  bar.setAttribute('role', 'tablist');
  let cur = people.tab.get(key);
  if (!tabs.some(([t]) => t === cur)) cur = tabs[0][0];
  const box = peopleEl('div', 'pp-tabpanel');
  box.setAttribute('role', 'tabpanel');
  for (const [t, label] of tabs) {
    const b = peopleBtn('pp-tab', label, () => { people.tab.set(key, t); peopleDrawAll(); });
    b.setAttribute('role', 'tab');
    b.setAttribute('aria-selected', String(t === cur));
    b.dataset.ppTab = t;
    bar.append(b);
  }
  fill(cur, box);
  wrap.append(bar, box);
  return wrap;
}
function peopleGrid(posts, none) {
  if (!posts.length) return peopleEl('p', 'pp-empty', none);
  const grid = peopleEl('div', 'pp-grid');
  for (const p of posts) {
    const tile = peopleBtn('pp-tile', '', () => peoplePostDialog(p));
    tile.dataset.ppTile = p.id;
    if (p.media.length) tile.append(peopleImg(p.media[0].h, ''));
    else tile.append(peopleEl('span', 'pp-tile-text', p.share ? (p.share.title || p.share.site) : p.text.slice(0, 120)));
    if (p.mine && p.audience) tile.append(peopleEl('span', 'pp-tile-badge', '🔒 ' + p.audience.total));
    else if (!p.mine) tile.append(peopleEl('span', 'pp-tile-badge', '🔒'));
    tile.setAttribute('aria-label', (p.text || p.share?.title || ppw('picture')).slice(0, 80));
    grid.append(tile);
  }
  return grid;
}
function peopleShares(posts) {
  const list = posts.filter((p) => p.share);
  if (!list.length) return peopleEl('p', 'pp-empty', ppw('noShares'));
  const box = peopleEl('div', 'pp-list');
  for (const p of list) box.append(peopleShareCard(p));
  return box;
}
function peopleFriendList(friends) {
  if (!friends.length) return peopleEl('p', 'pp-empty', ppw('noFriends'));
  const ul = peopleEl('ul', 'pp-friends');
  for (const f of friends) {
    const li = peopleEl('li');
    const b = peopleBtn('pp-friend', '', () => peopleOpen(f.id));
    b.dataset.ppOpenFriend = f.id;
    const text = peopleEl('span', 'pp-friend-text');
    text.append(peopleEl('b', '', f.name), peopleEl('small', '', [peopleSchool(f.school), peopleRole(f.role)].filter(Boolean).join(' · ') || f.tag));
    b.append(peopleAvatar(f, 'm', f.avatar), text);
    if (f.rehearsal) b.append(peopleChip(ppw('rehearsal'), 'pp-chip-rehearsal'));
    li.append(b);
    ul.append(li);
  }
  return ul;
}
function peopleAbout(card, vis) {
  const dl = peopleEl('dl', 'pp-about');
  const rows = [['school', peopleSchool(card.school)], ['role', peopleRole(card.role)], ['year', card.year ? ppw('yearN', { n: card.year }) : ''], ['bio', card.bio || ''],
    ['links', (card.links || []).map((l) => l.site).join(', ')], ['gh', card.gh ? '@' + card.gh : '']];
  let any = false;
  for (const [k, v] of rows) {
    if (!v && !vis) continue;
    any = true;
    dl.append(peopleEl('dt', '', ppw(k)));
    const dd = peopleEl('dd', '', v || ppw('noValue'));
    if (vis) dd.append(' ', peopleChip(vis[k] === 'me' ? '🔒 ' + ppw('meOnly') : ppw('visFriends'), 'pp-chip-quiet'));
    if ((k === 'school' || k === 'role') && v) dd.append(' ', peopleChip(ppw('declared'), 'pp-chip-declared'));
    dl.append(dd);
  }
  return any ? dl : peopleEl('p', 'pp-empty', ppw('aboutEmpty'));
}
function peopleSolutions(gh) {
  const box = peopleEl('div', 'pp-solutions');
  const draw = () => {
    box.replaceChildren();
    const b = people.board, rows = [];
    for (const it of b?.items || []) {
      for (const s of it.solutions || []) if (s.stamp && String(s.stamp.solver).toLowerCase() === gh.toLowerCase()) rows.push([it, 'stamped', s.problem || s.path]);
      for (const e of it.submissions || []) if (String(e.author).toLowerCase() === gh.toLowerCase()) rows.push([it, e.stage, e.title]);
    }
    box.append(peopleEl('p', 'pp-quiet-text', rows.length ? ppw('solutionsOf', { gh }) : ppw('solutionsNone', { gh })));
    const ul = peopleEl('ul', 'pp-sol-list');
    for (const [it, stage, what] of rows.slice(0, 100)) {
      const li = peopleEl('li');
      li.append(peopleEl('b', '', it.course_key + ' · ' + it.year + ' ' + it.period), ' ', peopleChip(ppw('stage_' + stage)), ' ', peopleEl('span', '', String(what || '')));
      ul.append(li);
    }
    box.append(ul);
  };
  if (people.board) draw();
  else { box.append(peopleEl('p', 'pp-empty', ppw('loading'))); peopleCall('/api/workflow/board', { refresh: false }).then((b) => { people.board = b; draw(); }).catch(() => { people.board = { items: [] }; draw(); }); }
  return box;
}

// ---------------------------------------------------------------- a post
function peopleShareCard(p) {
  const card = peopleEl('div', 'pp-share');
  const s = p.share;
  const icon = peopleEl('span', 'pp-share-site', s.site === 'LinkedIn' ? 'in' : s.site === 'Instagram' ? '◎' : s.site === 'GitHub' ? '⎇' : '↗');
  icon.dataset.site = s.site;
  const text = peopleEl('div', 'pp-share-text');
  text.append(peopleEl('b', '', s.title || s.site), peopleEl('small', 'pp-share-url', peopleShortUrl(s.url)));
  if (s.note) text.append(peopleEl('span', 'pp-share-note', s.note));
  const open = peopleBtn('pp-btn pp-small', '↗ ' + ppw('open'), () => peopleOpenLink({ post: p.id }), s.url);
  open.dataset.ppOpenLink = p.id;
  card.append(icon, text, open);
  return card;
}
function peoplePostCard(p, now) {
  const art = peopleEl('article', 'pp-post');
  art.dataset.ppPost = p.id;
  const head = peopleEl('div', 'pp-post-head');
  const who = p.mine ? { name: ppw('youLabel'), color: people.state?.me?.color } : p.by;
  const avatar = p.mine ? people.state?.me?.card?.avatar : peopleFriend(p.by?.id)?.avatar;
  const name = peopleBtn('pp-post-who', '', () => peopleOpen(p.mine ? null : p.by.id));
  name.append(peopleAvatar(who, 's', avatar));
  const t = peopleEl('span', 'pp-post-name');
  t.append(peopleEl('b', '', who?.name || ppw('unknown')));
  if (!p.mine && p.by?.rehearsal) t.append(' ', peopleChip(ppw('rehearsal'), 'pp-chip-rehearsal'));
  t.append(peopleEl('small', '', peopleAgo(p.at, now)));
  name.append(t);
  const aud = peopleEl('span', 'pp-post-aud', p.mine ? '🔒 ' + ((p.audience?.total || 0) === 1 ? ppw('seenBy1') : ppw('seenBy', { n: p.audience?.total || 0 })) : '🔒 ' + ppw('sharedWithYou'));
  head.append(name, aud);
  art.append(head);
  if (p.text) art.append(peopleEl('p', 'pp-post-text', p.text));
  if (p.share) art.append(peopleShareCard(p));
  if (p.media.length) {
    const g = peopleEl('div', 'pp-post-media pp-n' + Math.min(4, p.media.length));
    for (const m of p.media) g.append(peopleImg(m.h, ''));
    art.append(g);
  }
  const foot = peopleEl('div', 'pp-post-foot');
  if (p.mine) {
    const likes = peopleEl('span', 'pp-likes', p.likes?.length ? ppw('likes', { n: p.likes.length }) : '♡');
    likes.dataset.ppLikes = String(p.likes?.length || 0);
    if (p.likes?.length) likes.title = p.likes.map((l) => l.name).join(', ');
    const who2 = peopleBtn('pp-link', ppw('audienceEdit'), () => peopleAudienceDialog(p));
    who2.dataset.ppAudienceEdit = p.id;
    const del = peopleBtn('pp-link pp-danger', ppw('del'), () => peopleDelete(p));
    del.dataset.ppDelete = p.id;
    const line = peopleEl('small', 'pp-delivery', peopleDelivery(p.audience));
    line.dataset.ppDelivery = (p.audience?.delivered || 0) + '/' + (p.audience?.total || 0);
    foot.append(likes, who2, del, line);
  } else {
    const like = peopleBtn('pp-heart' + (p.liked ? ' on' : ''), p.liked ? '♥' : '♡', () => peopleLike(p), p.liked ? ppw('liked') : ppw('like'));
    like.dataset.ppLike = p.liked ? 'on' : 'off';
    like.setAttribute('aria-pressed', String(p.liked));
    const reply = peopleBtn('pp-link', '✉ ' + ppw('replyPrivately'), () => peopleReply(p.by.id));
    reply.dataset.ppReply = p.by.id;
    const hide = peopleBtn('pp-link pp-quiet', ppw('hide'), () => peopleDelete(p));
    hide.dataset.ppDelete = p.id;
    foot.append(like, reply, hide);
  }
  art.append(foot);
  art.addEventListener('dblclick', (e) => { if (!p.mine && !p.liked && !e.target.closest('button')) peopleLike(p); });
  return art;
}
async function peopleLike(p) {
  try { await peopleCall('/api/posts/like', { id: p.id, on: !p.liked }); } catch {}
  peopleLoad();
}
async function peopleDelete(p) {
  const ask = p.mine ? ppw('delMine') + ' ' + ppw('delMineNote') : ppw('hide') + '?';
  peopleConfirm(ask, async () => { try { await peopleCall('/api/posts/delete', { id: p.id }); } catch {} for (const d of document.querySelectorAll('dialog.pp-dialog[data-pp-dialog=post]')) d.close(); peopleLoad(); });
}
function peopleReply(fid) {
  if (typeof workspaceOpen === 'function') workspaceOpen('chat');
  setTimeout(() => { if (typeof pmEnter === 'function') { pmEnter(); if (typeof pmOpen === 'function') pmOpen(fid); } }, 0);
}
async function peopleOpenLink(what) {
  try { await peopleCall('/api/posts/open', what); people.message = ppw('opened'); } catch { people.message = ''; }
  peopleDrawAll();
  setTimeout(() => { people.message = ''; peopleDrawAll(); }, 3000);
}
async function peopleRehearse(on) {
  people.busy = true;
  try { people.state = await peopleCall('/api/posts/rehearsal', { on, lang: lang === 'el' ? 'el' : 'en' }); } catch {}
  people.busy = false;
  people.profiles.clear();
  if (typeof pmLoad === 'function' && typeof pmState === 'object' && pmState.data) pmLoad();
  peopleLoad();
}
function peopleInvite() {
  if (typeof workspaceOpen === 'function') workspaceOpen('chat');
  setTimeout(() => { if (typeof pmEnter === 'function') pmEnter(); if (typeof pmInviteDialog === 'function') pmInviteDialog(); }, 0);
}
function peoplePostDialog(p) {
  peopleDialog('post', p.mine ? ppw('youLabel') : p.by?.name || ppw('unknown'), (body) => body.append(peoplePostCard(p, Date.now())));
}

// ---------------------------------------------------------------- dialogs
function peopleDialog(kind, title, build) {
  const doc = [...people.panels].find((p) => p.isConnected)?.ownerDocument || document;
  const d = doc.createElement('dialog');
  d.className = 'pp-dialog';
  d.dataset.ppDialog = kind;
  d.setAttribute('aria-label', title);
  const head = peopleEl('div', 'pp-dialog-head');
  head.append(peopleEl('h2', '', title), peopleBtn('pp-x', '✕', () => d.close(), ppw('close')));
  const body = peopleEl('div', 'pp-dialog-body');
  d.append(head, body);
  d.addEventListener('close', () => d.remove());
  doc.body.append(d);
  build(body, d);
  d.showModal();
  return d;
}
function peopleConfirm(text, yes) {
  peopleDialog('confirm', ppw('del'), (body, d) => {
    const ok = peopleBtn('pp-btn pp-danger-btn', ppw('del'), () => { d.close(); yes(); });
    ok.dataset.ppConfirm = '1';
    const acts = peopleEl('div', 'pp-dialog-actions');
    acts.append(peopleBtn('pp-btn', ppw('cancel'), () => d.close()), ok);
    body.append(peopleEl('p', '', text), acts);
  });
}
function peopleVisSelect(field, value) {
  const sel = peopleEl('select', 'pp-vis');
  sel.dataset.ppVis = field;
  for (const [v, label] of [['friends', ppw('visFriends')], ['me', '🔒 ' + ppw('visMe')]]) { const o = peopleEl('option', '', label); o.value = v; sel.append(o); }
  sel.value = value || 'friends';
  sel.setAttribute('aria-label', ppw(field) + ': ' + ppw('who'));
  return sel;
}
function peopleEditDialog() {
  const s = people.state, card = structuredCloneSafe(s.me.card), vis = { ...s.me.vis };
  peopleDialog('edit', ppw('editTitle'), (body, d) => {
    body.append(peopleEl('p', 'pp-help', ppw('editHelp')));
    const form = peopleEl('div', 'pp-form');
    const row = (field, input, note) => {
      const r = peopleEl('div', 'pp-row');
      const l = peopleEl('label', 'pp-label');
      l.append(peopleEl('span', '', ppw(field)), input);
      r.append(l, peopleVisSelect(field, vis[field]));
      if (note) r.append(peopleEl('small', 'pp-note-small', note));
      form.append(r);
      return r;
    };
    const nameRow = peopleEl('div', 'pp-row pp-row-fixed');
    nameRow.append(peopleAvatar(s.me, 's', null), peopleEl('b', '', s.me.name), peopleEl('small', 'pp-note-small', ppw('nameNote')));
    form.append(nameRow);
    const sel = (field, options, value) => {
      const e = peopleEl('select', 'pp-input');
      e.dataset.ppField = field;
      const none = peopleEl('option', '', ppw('noValue')); none.value = ''; e.append(none);
      for (const [v, label] of options) { const o = peopleEl('option', '', label); o.value = String(v); e.append(o); }
      e.value = value === null || value === undefined ? '' : String(value);
      return e;
    };
    const school = sel('school', s.schools.map((c) => [c, peopleSchool(c)]), card.school);
    const role = sel('role', s.roles.map((c) => [c, peopleRole(c)]), card.role);
    const year = sel('year', Array.from({ length: 10 }, (_, i) => [i + 1, ppw('yearN', { n: i + 1 })]), card.year);
    row('school', school, ppw('declared'));
    row('role', role);
    row('year', year);
    const bio = peopleEl('textarea', 'pp-input');
    bio.rows = 3; bio.maxLength = s.limits.bio; bio.value = card.bio || ''; bio.dataset.ppField = 'bio';
    row('bio', bio);
    const links = peopleEl('div', 'pp-links-edit');
    const linkInputs = [];
    for (let i = 0; i < s.limits.links; i++) {
      const input = peopleEl('input', 'pp-input');
      input.type = 'url'; input.placeholder = ppw('linkPh'); input.value = card.links?.[i]?.url || ''; input.dataset.ppLinkField = String(i);
      linkInputs.push(input);
      links.append(input);
    }
    row('links', links);
    const av = peopleEl('div', 'pp-avatar-edit');
    const preview = peopleEl('span', 'pp-avatar-preview');
    const file = peopleEl('input');
    file.type = 'file'; file.accept = 'image/jpeg,image/png,image/webp,image/gif'; file.hidden = true; file.dataset.ppAvatarFile = '1';
    const note = peopleEl('small', 'pp-note-small');
    const drawAv = () => { preview.replaceChildren(peopleAvatar(s.me, 'm', card.avatar)); };
    drawAv();
    file.onchange = async () => {
      const f = file.files?.[0];
      if (!f) return;
      try {
        const blob = await peopleReencode(f, s.limits.avatar, PEOPLE_AVATAR_PX);
        card.avatar = { t: blob.type, d: peopleB64(await blob.arrayBuffer()) };
        note.textContent = '✓ ' + ppw('photoNote');
        note.dataset.ppPhotoNote = '1';
        drawAv();
      } catch (e) { note.textContent = e.message === 'svg' ? ppw('svgNo') : ppw('notPicture'); }
    };
    const choose = peopleBtn('pp-btn pp-small', ppw('chooseAvatar'), () => file.click());
    const drop = peopleBtn('pp-btn pp-small pp-quiet', ppw('removeAvatar'), () => { card.avatar = null; drawAv(); });
    av.append(preview, choose, drop, file, note);
    row('avatar', av);
    const gh = peopleEl('input', 'pp-input');
    gh.value = card.gh || ''; gh.placeholder = 'login'; gh.maxLength = 39; gh.dataset.ppField = 'gh'; gh.autocomplete = 'off'; gh.spellcheck = false;
    row('gh', gh, ppw('ghNote'));
    body.append(form);
    const err = peopleEl('p', 'pp-error');
    const save = peopleBtn('pp-btn pp-primary', ppw('save'), async () => {
      for (const v of form.querySelectorAll('select[data-pp-vis]')) vis[v.dataset.ppVis] = v.value;
      const next = { school: school.value || null, role: role.value || null, year: year.value ? Number(year.value) : null, bio: bio.value.trim(),
        links: linkInputs.map((i) => i.value.trim()).filter(Boolean).map((url) => ({ url })), avatar: card.avatar || null, gh: gh.value.trim() || null };
      for (const l of next.links) if (!peopleCleanUrl(l.url) || !l.url.startsWith('https://')) { err.textContent = ppw('badLink') + ' (https)'; return; }
      try { people.state = await peopleCall('/api/posts/card', { card: next, vis }); d.close(); peopleLoad(); }
      catch { err.textContent = ppw('failed'); }
    });
    save.dataset.ppSave = '1';
    const acts = peopleEl('div', 'pp-dialog-actions');
    acts.append(err, peopleBtn('pp-btn', ppw('cancel'), () => d.close()), save);
    body.append(acts);
  });
}
function structuredCloneSafe(v) { return JSON.parse(JSON.stringify(v)); }
function peopleLanChip() {
  const l = people.state.lan;
  const b = peopleBtn('pp-chip pp-chip-lan' + (l.on ? ' on' : ''), l.on ? (l.chat && l.peers ? ppw('lanPeers', { n: l.peers }) : ppw('lanOn')) : ppw('lanOff'), () => peopleLanDialog());
  b.dataset.ppLan = l.on ? 'on' : 'off';
  return b;
}
function peopleLanDialog() {
  peopleDialog('lan', ppw('lanTitle'), (body, d) => {
    const l = people.state.lan;
    body.append(peopleEl('p', '', ppw('lanHelp')), peopleEl('p', 'pp-help', ppw('lanWatch')));
    if (!l.chat) {
      const p = peopleEl('p', 'pp-warn', ppw('lanNeedsChat'));
      const go = peopleBtn('pp-btn pp-small', ppw('openChat'), () => { d.close(); if (typeof workspaceOpen === 'function') workspaceOpen('chat'); });
      p.append(' ', go);
      body.append(p);
    }
    const acts = peopleEl('div', 'pp-dialog-actions');
    const on = peopleBtn('pp-btn pp-primary', ppw('lanTurnOn'), async () => { people.state = await peopleCall('/api/posts/lan', { on: true }); d.close(); peopleDrawAll(); });
    on.dataset.ppLanOn = '1';
    const off = peopleBtn('pp-btn', ppw('lanTurnOff'), async () => { people.state = await peopleCall('/api/posts/lan', { on: false }); d.close(); peopleDrawAll(); });
    off.dataset.ppLanOff = '1';
    acts.append(peopleBtn('pp-btn', ppw('close'), () => d.close()), l.on ? off : on);
    body.append(acts);
  });
}

// ---------------------------------------------------------------- the composer
function peopleAudiencePicker(chosen, onChange) {
  const s = people.state, box = peopleEl('div', 'pp-who');
  const head = peopleEl('div', 'pp-who-head');
  const all = peopleBtn('pp-pill', ppw('allFriends', { n: s.friends.length }), () => { chosen.clear(); for (const f of s.friends) chosen.add(f.id); draw(); onChange(); });
  all.dataset.ppAll = '1';
  head.append(all);
  for (const a of s.audiences) {
    const b = peopleBtn('pp-pill', a.name + ' (' + a.members.length + ')', () => { chosen.clear(); for (const m of a.members) if (peopleFriend(m)) chosen.add(m); draw(); onChange(); });
    b.dataset.ppList = a.id;
    head.append(b);
  }
  const make = peopleBtn('pp-pill pp-pill-new', ppw('newList'), () => {
    const name = peopleEl('input', 'pp-input pp-list-name');
    name.placeholder = ppw('listName'); name.maxLength = 40; name.dataset.ppListName = '1';
    const save = peopleBtn('pp-btn pp-small', ppw('listSave'), async () => {
      if (!name.value.trim() || !chosen.size) return;
      try { people.state = await peopleCall('/api/posts/audiences', { save: { id: null, name: name.value.trim(), members: [...chosen] } }); } catch { return; }
      box.replaceWith(peopleAudiencePicker(chosen, onChange));
    });
    save.dataset.ppListSave = '1';
    make.replaceWith(name, save);
    name.focus();
  });
  head.append(make);
  const list = peopleEl('div', 'pp-who-list');
  const draw = () => {
    list.replaceChildren();
    for (const f of s.friends) {
      const row = peopleEl('label', 'pp-who-row' + (chosen.has(f.id) ? ' on' : ''));
      const c = peopleEl('input');
      c.type = 'checkbox'; c.checked = chosen.has(f.id); c.dataset.ppPick = f.id;
      c.onchange = () => { if (c.checked) chosen.add(f.id); else chosen.delete(f.id); row.classList.toggle('on', c.checked); onChange(); };
      const name = peopleEl('span', 'pp-who-name', f.name);
      if (f.rehearsal) name.append(' ', peopleChip(ppw('rehearsal'), 'pp-chip-rehearsal'));
      row.append(peopleAvatar(f, 's', f.avatar), name, c);
      list.append(row);
    }
  };
  draw();
  box.append(peopleEl('h3', 'pp-who-title', ppw('who')), head, list);
  return box;
}
function peopleComposer() {
  const s = people.state;
  const st = { pictures: [], link: null, chosen: new Set(), busy: false };
  peopleDialog('compose', ppw('newTitle'), (body, d) => {
    const text = peopleEl('textarea', 'pp-input pp-compose-text');
    text.rows = 4; text.maxLength = s.limits.text; text.placeholder = ppw('textPh'); text.dataset.ppText = '1';
    const linkBox = peopleEl('div', 'pp-compose-link');
    const link = peopleEl('input', 'pp-input');
    link.type = 'url'; link.placeholder = ppw('linkPh'); link.dataset.ppLink = '1'; link.setAttribute('aria-label', ppw('addLink'));
    const title = peopleEl('input', 'pp-input');
    title.placeholder = ppw('linkTitlePh'); title.maxLength = 200; title.dataset.ppLinkTitle = '1';
    const note = peopleEl('input', 'pp-input');
    note.placeholder = ppw('linkNotePh'); note.maxLength = 500; note.dataset.ppLinkNote = '1';
    const card = peopleEl('div', 'pp-link-preview');
    const drawLink = () => {
      card.replaceChildren();
      const v = link.value.trim();
      st.link = v ? peopleCleanUrl(v) : null;
      if (!v) { title.hidden = note.hidden = true; return update(); }
      if (!st.link) { const e = peopleEl('small', 'pp-error', ppw('badLink')); e.dataset.ppLinkBad = '1'; card.append(e); title.hidden = note.hidden = true; return update(); }
      title.hidden = note.hidden = false;
      const site = peopleSite(st.link.url);
      const icon = peopleEl('span', 'pp-share-site', site === 'LinkedIn' ? 'in' : site === 'Instagram' ? '◎' : '↗');
      const t = peopleEl('div', 'pp-share-text');
      t.append(peopleEl('b', '', site), peopleEl('small', 'pp-share-url', peopleShortUrl(st.link.url)), peopleEl('small', 'pp-quiet-text', ppw('linkCard')));
      const rm = peopleEl('small', 'pp-ok', st.link.removed.length ? '✓ ' + ppw('removedParams', { list: st.link.removed.join(', ') }) : ppw('noParams'));
      rm.dataset.ppRemoved = st.link.removed.join(',');
      t.append(rm);
      card.append(icon, t);
      update();
    };
    link.oninput = drawLink;
    link.addEventListener('paste', () => setTimeout(drawLink, 0));
    linkBox.append(link, card, title, note);
    title.hidden = note.hidden = true;
    const pics = peopleEl('div', 'pp-compose-pics');
    const picNote = peopleEl('small', 'pp-ok');
    const file = peopleEl('input');
    file.type = 'file'; file.multiple = true; file.accept = 'image/jpeg,image/png,image/webp,image/gif'; file.hidden = true; file.dataset.ppFile = '1';
    const drawPics = () => {
      pics.replaceChildren();
      st.pictures.forEach((p, i) => {
        const fig = peopleEl('figure', 'pp-thumb');
        fig.append(peopleImg(p.h, ''), peopleBtn('pp-x pp-thumb-x', '✕', () => { st.pictures.splice(i, 1); drawPics(); update(); }, ppw('removeAvatar')));
        pics.append(fig);
      });
    };
    const take = async (files) => {
      const list = [...(files || [])].filter(Boolean);
      for (const f of list) {
        if (st.pictures.length >= s.limits.media) { picNote.textContent = ppw('tooMany', { n: s.limits.media }); picNote.className = 'pp-error'; break; }
        try {
          const budget = peopleBudget(s.limits.bytes, Math.max(1, Math.min(s.limits.media, st.pictures.length + list.length)), new TextEncoder().encode(text.value).length);
          const used = st.pictures.reduce((n, p) => n + p.size, 0);
          const blob = await peopleReencode(f, Math.min(budget, s.limits.bytes - 16384 - used));
          const r = await peopleUpload(blob);
          st.pictures.push(r);
          picNote.textContent = '✓ ' + ppw('photoNote'); picNote.className = 'pp-ok'; picNote.dataset.ppPhotoNote = '1';
        } catch (e) { picNote.textContent = e.message === 'svg' ? ppw('svgNo') : e.message === 'big' ? ppw('tooBig') : ppw('notPicture'); picNote.className = 'pp-error'; }
      }
      drawPics(); update();
    };
    file.onchange = () => take(file.files).then(() => { file.value = ''; });
    body.addEventListener('dragover', (e) => { if ([...(e.dataTransfer?.items || [])].some((i) => i.kind === 'file')) { e.preventDefault(); e.dataTransfer.dropEffect = 'copy'; } });
    body.addEventListener('drop', (e) => { const fs = [...(e.dataTransfer?.files || [])]; if (fs.length) { e.preventDefault(); take(fs); } });
    body.addEventListener('paste', (e) => { const fs = [...(e.clipboardData?.files || [])].filter((f) => f.type.startsWith('image/')); if (fs.length) { e.preventDefault(); take(fs); } });
    const tools = peopleEl('div', 'pp-compose-tools');
    const addPic = peopleBtn('pp-btn pp-small', '🖼 ' + ppw('addPicture'), () => file.click());
    addPic.dataset.ppAddPicture = '1';
    const addLink = peopleBtn('pp-btn pp-small', '🔗 ' + ppw('addLink'), () => { linkBox.hidden = false; link.focus(); });
    tools.append(picNote, addPic, addLink, file);
    linkBox.hidden = true;
    const picker = peopleAudiencePicker(st.chosen, () => update());
    const foot = peopleEl('div', 'pp-compose-foot');
    const lock = peopleEl('small', 'pp-lock');
    lock.dataset.ppCount = '0';
    const reach = peopleEl('small', 'pp-quiet-text', s.lan.on ? ppw('lanLine') : ppw('localLine'));
    const err = peopleEl('p', 'pp-error');
    const publish = peopleBtn('pp-btn pp-primary', ppw('publish'), async () => {
      if (st.busy) return;
      const audience = peopleAudience(s.friends, [...st.chosen]);
      if (!audience.length) { err.textContent = ppw('chooseWho'); return; }
      st.busy = true; publish.disabled = true; publish.textContent = ppw('publishing');
      const share = st.link ? { url: st.link.url, title: title.value.trim(), note: note.value.trim() } : null;
      try {
        await peopleCall('/api/posts/create', { text: text.value, share, media: st.pictures.map((p) => ({ h: p.h })), audience });
        d.close();
        people.tab.set('me', 'posts');
        peopleSync();
      } catch { err.textContent = ppw('failed'); st.busy = false; publish.textContent = ppw('publish'); update(); }
    });
    publish.dataset.ppPublish = '1';
    const update = () => {
      const n = peopleAudience(s.friends, [...st.chosen]).length;
      const has = text.value.trim() || st.link || st.pictures.length;
      lock.textContent = '🔒 ' + (n === 1 ? ppw('lockLine1') : ppw('lockLine', { n }));
      lock.dataset.ppCount = String(n);
      publish.disabled = st.busy || !n || !has || (link.value.trim() && !st.link);
      err.textContent = n ? '' : ppw('chooseWho');
    };
    text.oninput = update;
    const acts = peopleEl('div', 'pp-dialog-actions');
    acts.append(peopleBtn('pp-btn', ppw('cancel'), () => d.close()), publish);
    foot.append(lock, reach, err, acts);
    body.append(text, linkBox, pics, tools, picker, foot);
    update();
    setTimeout(() => text.focus(), 0);
  });
}
function peopleAudienceDialog(p) {
  const s = people.state, had = new Set((p.audience?.people || []).filter((x) => x.status !== 'removed').map((x) => x.id)), chosen = new Set(had);
  peopleDialog('audience', ppw('audienceEdit'), (body, d) => {
    const msg = peopleEl('p', 'pp-help', peopleDelivery(p.audience));
    const picker = peopleAudiencePicker(chosen, () => {});
    const save = peopleBtn('pp-btn pp-primary', ppw('save'), async () => {
      const add = [...chosen].filter((id) => !had.has(id)), remove = [...had].filter((id) => !chosen.has(id));
      try {
        const r = await peopleCall('/api/posts/audience', { id: p.id, add, remove });
        msg.textContent = r.kept.length ? ppw('keptNote', { n: r.kept.length }) : ppw('audienceSaved');
        msg.dataset.ppKept = String(r.kept.length);
        save.remove();
        peopleSync();
      } catch { msg.textContent = ppw('failed'); }
    });
    save.dataset.ppSave = '1';
    const acts = peopleEl('div', 'pp-dialog-actions');
    acts.append(peopleBtn('pp-btn', ppw('close'), () => d.close()), save);
    body.append(msg, picker, acts);
  });
}

// ---------------------------------------------------------------- «Τι νέο · Από φίλους» (web/feed.js draws it after «Για σένα»)
function peopleFeedSection() {
  if (typeof document === 'undefined') return null;
  if (!people.state && !people.loading && !people.failed) { peopleLoad(); peoplePoll(); }
  peoplePoll();
  const sec = peopleEl('section', 'pp-feed');  // not a .feed-sec: the feed's own sections keep their order and their tests
  sec.dataset.ppFeed = '1';
  const head = peopleEl('div', 'pp-feed-head');
  const rows = peopleFeedRows(people.posts?.posts, people.feedFilter);
  head.append(peopleEl('h3', '', ppw('feedTitle') + (rows.length ? ' · ' + rows.length : '')));
  const pills = peopleEl('div', 'pp-pills');
  for (const [f, label] of [['all', ppw('feedAll')], ['friends', ppw('feedFriends')], ['mine', ppw('feedMine')]]) {
    const b = peopleBtn('pp-pill' + (people.feedFilter === f ? ' on' : ''), label, () => { people.feedFilter = f; people.rev++; peopleDrawAll(); });
    b.dataset.ppFilter = f;
    b.setAttribute('aria-pressed', String(people.feedFilter === f));
    pills.append(b);
  }
  head.append(pills);
  sec.append(head);
  if (!people.state) { sec.append(peopleEl('p', 'pp-feed-empty', people.failed ? ppw('failed') : ppw('loading'))); return sec; }
  if (peopleStored('note') !== 'hidden') sec.append(peopleEl('p', 'pp-feed-note', 'ⓘ ' + ppw('note')));
  if (!rows.length) {
    const p = peopleEl('p', 'pp-feed-empty', people.posts?.posts?.length ? ppw('feedNone') : ppw('feedEmpty'));
    const go = peopleBtn('pp-link', ppw('me'), () => peopleOpen(null));
    go.dataset.ppGoProfile = '1';
    p.append(' ', go);
    sec.append(p);
    return sec;
  }
  const now = Date.now(), list = peopleEl('div', 'pp-feed-list');
  for (const p of rows.slice(0, 30)) list.append(peoplePostCard(p, now));
  sec.append(list);
  return sec;
}
function peopleLabels() { peopleDrawAll(); }
