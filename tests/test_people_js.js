'use strict';
// Contract test of web/people.js without a browser (D413, D414; slice S1): the words in both languages, the links cleaned of tracking
// parameters (the same list as desmou.community.posts.TRACKING), the site read from the address only, the short age, the delivery line,
// the rows of «Τι νέο · Από φίλους», the audience (nothing preselected), the budget of pictures, and the page's wiring (the view kind, the
// rail button, the feed's hook, the server's assets). Not browser acceptance (tools/posts_e2e.py, tools/posts_lan_e2e.py are).
const assert = require('node:assert/strict'), fs = require('node:fs'), vm = require('node:vm'), path = require('node:path');
const ROOT = path.join(__dirname, '..');
const read = (f) => fs.readFileSync(path.join(ROOT, f), 'utf8');
const context = vm.createContext({ console, lang: 'el', JSON, Math, Number, Set, Map, Object, Array, String, RegExp, Date, Promise, URL, URLSearchParams, Error });
vm.runInContext(read('web/people.js'), context);
const run = (code) => vm.runInContext(code, context);
let checks = 0;
const eq = (a, b, m) => { assert.deepEqual(JSON.parse(JSON.stringify(a)), b, m); checks++; };
const ok = (v, m) => { assert.ok(v, m); checks++; };

// The words: the same keys in both languages, nothing empty; Greek for the person, English for the docs.
const w = JSON.parse(JSON.stringify(run('peopleWords')));
eq(Object.keys(w.en).sort(), Object.keys(w.el).sort(), 'the same words in both languages');
for (const l of ['en', 'el']) for (const [k, v] of Object.entries(w[l])) ok(typeof v === 'string' && v.trim(), `${l}.${k}`);
for (const k of Object.keys(w.en)) if (!['like', 'linkPh', 'tabPosts', 'posts', 'noValue', 'likes'].includes(k)) ok(w.en[k] !== w.el[k] || /^[A-Za-z@{}·\s.()-]+$/.test(w.en[k]), 'translated: ' + k);
eq(run("ppw('delivered', { d: 2, n: 3 })"), 'παραδόθηκε σε 2 από 3', 'a word with numbers (Greek)');
ok(run("ppw('note')").includes('Χωρίς relay ακόμη'), 'the honest line says there is no relay');
ok(run("ppw('declared')") === 'δηλωμένο', 'School and role are «δηλωμένο»');
for (const s of ['arch', 'chem', 'civil', 'ece', 'mech', 'mining', 'naval', 'rural', 'semfe', 'other']) ok(run(`peopleSchool('${s}')`) !== 'sch_' + s, 'a School named: ' + s);
for (const r of ['student', 'teacher', 'alumnus', 'staff']) ok(run(`peopleRole('${r}')`) !== 'role_' + r, 'a role named: ' + r);

// Links: http(s) only, no user name; the tracking parameters removed and named; a page's own parameters kept; nothing fetched.
const clean = (u) => run(`peopleCleanUrl(${JSON.stringify(u)})`);
eq(clean('https://www.linkedin.com/posts/x-7398?utm_source=share&utm_medium=member&trk=abc&rcm=1&id=7'),
  { url: 'https://www.linkedin.com/posts/x-7398?id=7', removed: ['utm_source', 'utm_medium', 'trk', 'rcm'], host: 'www.linkedin.com' }, 'LinkedIn');
eq(clean('https://www.instagram.com/p/abc/?igsh=MTE2&img_index=1').url, 'https://www.instagram.com/p/abc/?img_index=1', 'Instagram');
eq(clean('https://example.org/a?fbclid=1#frag').url, 'https://example.org/a#frag', 'the fragment stays');
eq(clean('https://example.org/search?q=signals&ref=x'), { url: 'https://example.org/search?q=signals&ref=x', removed: [], host: 'example.org' }, 'a page’s own parameters stay');
eq(clean('  https://example.org/x  ').url, 'https://example.org/x', 'spaces around are trimmed');
for (const bad of ['javascript:alert(1)', 'ftp://example.org/x', 'https://user:pw' + String.fromCharCode(64) + 'example.org/', 'https://exa mple.org/', '', 'data:text/html,x', 'file:///etc/passwd', 'x'.repeat(2001), null])
  eq(clean(bad), null, 'refused: ' + String(bad).slice(0, 30));
// The same list as the backend's: every name of desmou.community.posts.TRACKING is removed here too.
const py = read('desmou/community/posts.py').match(/TRACKING = re\.compile\(r'\(\?:([^']+)'\s*\n\s*r'([^']+)\)'/);
ok(py, 'the backend’s list is found');
const names = (py[1] + py[2]).split('|').map((n) => n.replace('[a-z0-9_]+', 'campaign'));
for (const n of names) eq(clean('https://x.org/?' + n + '=1&keep=2').url, 'https://x.org/?keep=2', 'removed here as there: ' + n);

// The site is the address's, never what a page says.
for (const [u, s] of [['https://www.linkedin.com/in/x', 'LinkedIn'], ['https://lnkd.in/a', 'LinkedIn'], ['https://m.instagram.com/p/1', 'Instagram'], ['https://github.com/x', 'GitHub'],
  ['https://www.ntua.gr/el/', 'ntua.gr'], ['https://evil-linkedin.com/x', 'evil-linkedin.com'], ['https://linkedin.com.evil.org/x', 'linkedin.com.evil.org']]) eq(run(`peopleSite(${JSON.stringify(u)})`), s, u);
eq(run("peopleShortUrl('https://www.linkedin.com/posts/a-very-long-path-that-goes-on-and-on-and-on-activity-7398', 40)").slice(0, 17), 'www.linkedin.com/', 'the full host first');

// The short age and the delivery line.
const NOW = 10_000_000_000;
eq(run(`[0, 59, 60, 3600, 86400].map((s) => peopleAgo(${NOW} - s * 1000, ${NOW}))`), ['τώρα', 'τώρα', '1 λ.', '1 ώ.', '1 μ.'], 'ages');
eq(run("peopleDelivery({ total: 3, delivered: 2, queued: 1, removed: 0 })"), 'Το βλέπουν 3 · παραδόθηκε σε 2 από 3 · σε αναμονή: φτάνει όταν ανοίξουν', 'partly delivered');
eq(run("peopleDelivery({ total: 1, delivered: 1, queued: 0, removed: 0 })"), 'Το βλέπει 1 · παραδόθηκε σε 1 από 1', 'one friend: the singular');
eq(run("peopleDelivery(null)"), '', 'nothing for a friend’s post');

// «Από φίλους»: newest first; the filters; a post still arriving is not a row.
context.posts = [{ id: 'a', mine: true, at: 5, state: 'ok' }, { id: 'b', mine: false, at: 9, state: 'ok' }, { id: 'c', mine: false, at: 7, state: 'pending' }, { id: 'd', mine: false, at: 9, state: 'ok' }];
eq(run("peopleFeedRows(posts, 'all').map((p) => p.id)"), ['b', 'd', 'a'], 'all, newest first, a tie by id');
eq(run("peopleFeedRows(posts, 'friends').map((p) => p.id)"), ['b', 'd'], 'from friends');
eq(run("peopleFeedRows(posts, 'mine').map((p) => p.id)"), ['a'], 'mine');
eq(run("peopleFeedRows(null, 'all')"), [], 'no posts');

// The audience: only friends, in the friends' order; nothing chosen is nothing (no preselection anywhere).
context.friends = [{ id: 'f1' }, { id: 'f2' }, { id: 'f3' }];
eq(run("peopleAudience(friends, ['f3', 'x', 'f1'])"), ['f1', 'f3'], 'a stranger is never in an audience');
eq(run("peopleAudience(friends, [])"), [], 'nothing preselected');
const src = read('web/people.js');
ok(!/chosen\.add\([^)]*\)\s*;\s*\/\/\s*default/.test(src) && /chosen: new Set\(\)/.test(src), 'the composer starts with an empty audience');
ok(/publish\.disabled = st\.busy \|\| !n/.test(src), 'publishing needs a chosen audience');

// Pictures: within 1 MiB together; re-encoded on a canvas (only pixels leave); SVG refused.
eq(run('peopleBudget(1048320, 4, 1000)'), Math.floor((1048320 - 16384 - 1000) / 4), 'the budget shared out');
ok(/toBlob\(resolve, type, quality\)/.test(src) && /drawImage\(img/.test(src), 'pictures are drawn again on a canvas');
ok(/image\/svg\+xml/.test(src) && /throw Error\('svg'\)/.test(src), 'SVG is refused');
ok(!/fetch\((?!'\/api\/posts\/)/.test(src.replace(/fetch\('\/api\/posts\/(file|media)'/g, '')), 'the page fetches nothing but its own /api/posts routes');

// The wiring: a view kind the layout knows, mounted by the docking, a rail button, the feed's hook, the server's assets and route.
const kinds = [...read('desmou/core/docking.py').match(/^KINDS = \(([^)]*)\)/m)[1].matchAll(/'([a-z]+)'/g)].map((m) => m[1]);
ok(kinds.includes('profile'), 'the layout validator knows the profile view');
const docking = read('web/docking.js');
ok(docking.includes('t.kind === "profile") profilePanel(panel, t)'), 'docking mounts it');
ok(/kind === "document" \|\| kind === "editor" \|\| kind === "profile" \? ref : null/.test(docking), 'a profile view keeps whose it is');
ok(/<button id="profile" data-label="profile">/.test(read('web/index.html')), 'the rail has «Προφίλ»');
ok(read('web/index.html').includes('<script defer src="/people.js"></script>') && read('web/index.html').includes('href="/people.css"'), 'the page loads it');
ok(read('web/feed.js').includes("typeof peopleFeedSection === 'function' ? peopleFeedSection() : null"), 'the feed draws «Από φίλους»');
const server = read('desmou/api/server.py');
ok(server.includes("'/people.js': ('people.js'") && server.includes("'/people.css': ('people.css'") && server.includes('posts_http.handle(self'), 'the server serves it');
ok(read('desmou/core/settings.py').includes("'github', 'profile')"), 'the menu ids know it');

console.log(`people JS contract: ${checks} checks passed`);
