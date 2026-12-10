# DesMou · Profiles, posts for chosen friends, sharing, and navigation · design and threat model (D411–D413) · 09/12/2026

Status: **DESIGN, written before the code** (the owner's rule for every transport, D202/D205/D270 (3)), for the owner's yes. Nothing here is built. It builds on the private chat (`DESMOU_CHAT_PRIVATE_DESIGN.md`, D374–D377) and changes neither the public chat's protocol nor the relay Worker: anything in `relay/` waits for his yes on the exact diff. His words are in D411 and D412 of `DESMOU_DECISIONS_07.md`; the screens are `docs/mockups/DESMOU_D411_PEOPLE_POSTS.html` (light and dark).

## 1. What was asked and how it is read
- **D411:** everyone builds a **profile**; uploads **posts** of their own; **shares** things from LinkedIn, Instagram or other applications; **chooses which friends see** each post; the front end shows it now, even where infrastructure is missing; it fits with what exists (identity, private chat, «Νέα», «Λύσεις»), each part usable **alone** and **unified**.
- **«Εφαρμογή ΕΜΠ» (D412 (1), his answers to the question card):** for **all the Schools of NTUA**, not only ECE; **teachers and alumni** too; in form **the NTUA «network»** (people, posts and friends at the centre, courses, «Λύσεις» and the chat as parts of it), **official at NTUA**, **on the phone too**, and the **name/identity** follows. Read as: the profile carries School and role from day one; everything else in this design is School-neutral; «official» and the phone are tracks of their own (§9), not part of the first slice.
- **Navigation (D412 (2)–(5), his messages of 15:35–15:37):** the rail's colours; the rail can be **dragged** and **docked at the top, sticky** while the page scrolls; **back and forward** buttons to the previous or next tab or window; the **Navigator** opens a **globe** of what the person has open and takes them there, with the closed places shown condensed or as they choose; `ThanosZr/semmy-flow-map` as a reference (§8).

## 2. The map of what exists (read from the code at `f840275`)
| Piece | Where | What it gives this design |
|---|---|---|
| Identity | `desmou/community/ed25519.py`; the seed in `ChatAPI.prefs` (D202) | one Ed25519 key per person: signs the public chat, the bundles and every sealed payload |
| Public profile | the chat's `profile.set {name, color}` (`desmou/community/chat.py`) | name and colour, public, signed, replicated (LAN, relay) |
| Private chat | `desmou/community/pm.py`, `pm_group.py`, `x25519.py`, `aead.py`; `desmou/api/pm.py`, `pm_groups.py` | friends by invitation link, signed bundles, sealed 1:1 payloads with a per-friend counter, sender-key groups, safety numbers, block, the rehearsal partners Despina and Ermioni |
| Transport | `desmou/community/pm_local.py` (`LocalHub.put/poll/peek`) | opaque envelopes in opaque mailboxes; **local only**: there is **no LAN or relay transport for private envelopes yet** |
| LAN | `desmou/community/lan.py` (`LanNode`) | beacons, peers, a read-only HTTP server on private addresses; today it serves **only signed public chat events** |
| «Νέα» | `desmou/api/feed.py`, `web/feed.js` (D361) | sections built only from what this computer holds; one private mark |
| Social look | `web/social.css` (D345–D352): the rail, a course's profile page (`.k-prof-*`: cover, ringed avatar, counts, tabs, grid) | the person's profile reuses the course profile's component |
| «Λύσεις» | `desmou/workflow/board.py`, the course tab (D407) | stamps name GitHub logins, not chat identities |
| Rail colours | `html[data-rail=color]` in `web/social.css`, Settings «Εικονίδια του αριστερού μενού» (D385) | exists; the default is one colour |
| Back/forward | — | nothing yet (only Ctrl+PageUp/PageDown inside a dock strip) |

## 3. Two scopes, as in the private chat
| Scope | Where | Contents |
|---|---|---|
| Community (public) | the chat log | **unchanged in the first slice**: `profile.set` name and colour. A public card (School, role) is a new kind and needs the Worker: a later slice, on his yes |
| Private | `private/posts.json` (0600, atomic) and `private/posts.sqlite3`, `private/posts-media/` (0600) | my profile card and the visibility of each field, my posts with their audience, saved audiences, the cards and posts friends sent me, the content keys. Never an event of the public log, never in a shared copy, never in an export |

## 4. The pieces
### 4.1 Profile
- **The card** `{v:1, rev, name, color, school, role, year, bio, links[≤5], avatar}`: `school` one of the nine NTUA Schools or «άλλο»; `role` `student | teacher | alumnus | staff`; `year` optional; `bio` ≤ 300 characters; `links` `{site, url}` (LinkedIn, Instagram, GitHub, a personal page), `https` only; `avatar` a 128 × 128 picture of at most 8 KiB, re-encoded in the page (§4.3), or none (the coloured initial, as today).
- **Visibility per field:** «Φίλοι» or «Μόνο εγώ». Name and colour stay **public** as today (the chat shows them). A field set to «Μόνο εγώ» never leaves the computer.
- **Delivery:** a new private payload kind `pc {card}` sealed 1:1 to every friend when the card changes (only the fields marked «Φίλοι»); a friend keeps the highest `rev`.
- **Role and School are declared, not verified:** shown with «δηλωμένο». Nothing in the interface calls them verified until a verification exists (§9).
- **Tabs of a profile:** Posts (the grid), «Κοινοποιήσεις» (shared links), «Λύσεις» (only if the person adds their GitHub login to the card: then the board's stamps of that login; opt-in, because it ties the pseudonym to a GitHub account, D184), «Σχετικά».

### 4.2 A post for chosen friends
- **The post** `{v:1, k:'post', id:<32 hex>, by:<ed>, at, text ≤ 4 000, share, media[≤4], course}`, signed by the author's Ed25519 key (`DOMAIN ‖ 'post' ‖ canonical`). `share` = `{url, site, title, note}`; `media` items `{t, name, size, h:sha256}`, types `image/webp|jpeg|png` and `application/pdf`; `course` optional (a course code: the post appears on that course's page for those who received it).
- **One content key per post.** A random 32-byte key `K`. The container (signed post, then the media bytes) is cut into pieces of 16 380 bytes; piece `i` is sealed with ChaCha20-Poly1305 under `HKDF(K, salt ‖ '-post', id ‖ i ‖ n)`, padded to the 16 384 bucket, in the same envelope shape `{v, mb, e, ct}` as a private message (`e` random), in a mailbox `HKDF(K, …, 'mb' ‖ id ‖ i)[:16]`. Only holders of `K` can name or open the pieces; a transport cannot tell a piece from a long message. **Bound: 1 MiB per post** (64 pieces), 4 pictures.
- **The key to each chosen friend:** a private payload `pk {id, key, c, h}` (c pieces, h the SHA-256 of the container) sealed 1:1 to that friend, signed and counted like a message. The friend opens it, fetches the pieces, checks `h`, the post's signature and that `by` is that friend. **Cost:** n small envelopes and the content once, not n copies.
- **The audience:** chosen per post, required (nothing is preselected): friends one by one, a **saved audience** («Κοντινοί», «Ομάδα ΗΜΥ»; names never sent), or «Όλοι οι φίλοι». Recipients **do not learn** who else received it. Adding a friend later sends them the key. **Removing a friend:** if their key has not been fetched yet (local and LAN only) it is withdrawn from the outbox; **what was delivered cannot be called back**, and the composer and the post say so.
- **Delete:** `pd {id}` to the audience; their copies remove it. Copies that are offline, or modified, keep it: said.
- **♥:** `pl {id, on}` to the author only (Instagram's close friends). «Απάντηση ιδιωτικά» opens the private conversation with the author (no new kind). Comments are a later slice.
- **Report and block:** block drops a friend's posts and cards unread (the pm rule); a report carries the post with its signature (§5).

### 4.3 Sharing from other applications
- What the person brings: **a link** (paste, drop, or typed), **pictures** and **one PDF** (drop, paste, choose). The system's «share to DesMou» on a phone is the phone track (§9).
- **Nothing is fetched.** The share card is built from what the person gives: the site from the address (linkedin.com → LinkedIn, instagram.com → Instagram, any other host as itself), the title and a note typed or pasted. No reading of LinkedIn, Instagram, the Forum or any page behind a sign-in, and no stored login of another service (D402). Their APIs only where their terms allow and the owner decides.
- **Tracking parameters removed** from a shared address (`utm_*`, `fbclid`, `igsh`, `trk`, `si` and the like), and the card shows what was removed.
- **Pictures re-encoded in the page** (canvas → WebP, at most 1 600 px): the **location and camera data are removed**; the person sees «Η τοποθεσία της φωτογραφίας αφαιρέθηκε». SVG is refused (it can carry script).
- A shared link opens in the person's own browser (never in a frame of DesMou), with its full host shown.

### 4.4 Transports
- **Local (rehearsal):** `LocalHub` as today. Despina and Ermioni get profiles and post to the person, and see what the person shares with them, each honestly labelled a rehearsal copy.
- **LAN, new: the private exchange.** An opt-in switch «Ιδιωτικά και posts στο τοπικό δίκτυο» (off by default, apart from the chat's LAN switch). The LAN server gains two read-only routes for private addresses only: `POST /desmou-pm/v1/tags {salt}` answers `HMAC(salt, mb)[:8]` for each mailbox **this copy wrote into** (its outbox; never what it received or the rehearsal's); `POST /desmou-pm/v1/poll {mbs, after}` answers those envelopes. A copy asks each peer for tags with a fresh salt, matches them against the mailboxes **it reads**, and polls only the matches. So a peer learns **nothing of the names a copy reads** unless it wrote into them itself, and a copy can only test names it already knows. Pull only: nothing is pushed into a copy (D202). Fetched envelopes go into the local hub (deduplicated by their hash) and the existing sync opens them, so **private messages and groups travel on the LAN too**, unchanged.
- **Delivery on the LAN needs both copies open on the same network at once**: said in the composer («φτάνει όταν είστε και οι δύο ανοιχτοί στο ίδιο δίκτυο») and per friend («παραδόθηκε» once their copy fetched the key).
- **Relay (later, P6 of the chat design):** the same envelopes and mailboxes; the pieces of large posts belong to DesMou's infrastructure or the Worker's storage, a design of its own and his yes.

### 4.5 Unification
One identity everywhere. **«Νέα»** gains a section «Από φίλους» (posts and changed profiles), read from `private/posts.sqlite3` when the posts API exists, absent otherwise. A friend's avatar in the private chat opens their profile; a profile has «Μήνυμα». A post with `course` shows on that course page, for its recipients only. The profile is a docked view kind `profile`, so back and forward and the Navigator see it. Each part works alone: the profile without posts, posts without the chat's public log, the chat without posts.

### 4.6 Compatibility
The new payload kinds (`pc`, `pk`, `pd`, `pl`) share the per-friend counter. A copy of 0.35 or older refuses them and shows «N did not arrive» for each: said in the notes of the version; both copies of a rehearsal or a LAN test run this version.

## 5. Threat model (in plain words; adds to §5 of the private chat's design)
| Threat | Mitigation | Remains |
|---|---|---|
| A transport (LAN peer, later the relay) reads posts or profiles | Only ciphertext: pieces under the post's key, keys sealed 1:1 to each friend | **Metadata:** that a copy wrote n small envelopes and some 16 KiB ones at one moment («posted to about n people»), sizes in buckets, times, addresses |
| Someone on the same Wi-Fi watches the LAN | Envelopes are sealed; mailbox names are 128-bit secrets | The LAN routes are plain HTTP: a watcher sees which address polls which address for which opaque names and when, and so who talks to whom **on that network** |
| A LAN peer learns what I read | The salted tags: a copy polls a peer only for names that peer wrote into | A peer learns how many mailboxes I served it from (a count) and that my address reads its envelopes to me |
| A malicious LAN peer sends junk or floods | Nothing is pushed; answers bounded (size, count, rate per peer); every envelope must open and verify | It can waste a round of polling |
| A recipient forwards, re-shares or screenshots | — | **Nothing prevents it.** The post is signed, so a leaked copy also proves who wrote it (no deniability, as in the private chat) |
| Who else received a post | Recipients get no list; the audience stays on the author's computer | Recipients who know each other can compare |
| Taking back a post | Withdrawn from the outbox while undelivered (local, LAN); `pd` asks copies to delete | **Delivered is delivered**: offline or modified copies keep it; said in the interface |
| A shared link tracks people | Tracking parameters removed, shown; DesMou fetches nothing | Opening the link visits that site, which sees the reader |
| A photo reveals where it was taken | Re-encoded in the page: location and camera data gone | What the picture itself shows |
| Harmful content in a post | Text shown as text only, no markup; pictures only of the three types, decoded by the browser from local data; PDF opened in DesMou's sandboxed viewer; sizes bounded | — |
| A stranger posts to me | Only friends' keys are opened (the pm rule); block drops them unread | A friend who becomes abusive, until blocked |
| A role or School is claimed falsely | Shown as «δηλωμένο», never as verified | Anyone can declare anything until there is a verification (§9) |
| Linking a pseudonym to a GitHub login | The «Λύσεις» tab only with a login the person chose to add | Whoever sees that tab links the two |
| A lost or shared computer | Private files 0600; the system's disk encryption | As in the private chat: lost keys = lost history without a backup (P5) |
| Local timing | Plain Python cryptography, **not constant-time** (as stated in the chat's design) | A process on the same computer |

## 6. What changes in `relay/`: nothing in these slices
Listed for later, each on his yes to the diff: the mailboxes of P6; storage for pieces of large posts; a public kind `profile.card` (School, role) if he wants a public card. Until then the transports are the local one and the LAN.

## 7. The front end first, honestly
The screens are the real ones, in the social look, light and dark, wide and narrow (mobile-first: a 390 px column). A dismissible line says: «Δεν υπάρχει ακόμη relay: τα posts φτάνουν σε φίλους στον ίδιο υπολογιστή (πρόβα) ή στο ίδιο τοπικό δίκτυο όταν είστε και οι δύο ανοιχτοί». No screen claims delivery over the internet until the connector exists and a two-computer test has passed.

## 8. Navigation (D412 (2)–(5)) · design, to build after the first slice
- **Colours:** already an option (D385). His word decides whether «Το καθένα με το δικό του απαλό χρώμα» becomes the default.
- **Back and forward:** ◀ ▶ at the left of the header, Alt+← / Alt+→ and the mouse's back and forward buttons. A history of **places** (a docked view with its parameters, a course and its tab, a profile, a conversation, or another DesMou window), at most 100, recorded when the person goes somewhere (not when a view only refreshes); a place that no longer exists is skipped; going to another window brings it to the front. Long press (or right click) lists the last places.
- **The rail dragged and docked:** a grip at the rail's top; dragged to the top edge it becomes a horizontal bar under the header, **sticky** while the content scrolls; dragged back it is vertical again; the place is remembered (Settings) and also offered in the rail's ▾ menu, for keyboard and touch. Ideas from `semmy-flow-map`'s floating menu (fixed to the screen, a side switch, a handle when hidden, remembered): ideas, not code.
- **The Navigator's globe:** open places as points on a sphere, grouped round anchors (courses, people, tools, windows), links between related places, a click takes the person there; closed and recent places condensed into a ring or a list, as the person chooses. `semmy-flow-map` (the owner's repository, Three.js, no licence file) is read as a reference of the interaction (anchors, centroid placement, touch modes, cards); DesMou draws the globe with its own canvas code, **no new dependency**, unless a measurement shows that is not enough (then his decision). Its own design and slice. **Superseded in part by D439 (10/12/2026):** the globe is designed as a part of the new scene engine, on its render backend, not with canvas code of its own; `semmy-flow-map` is the owner's own code, used only if needed.

## 9. «Εφαρμογή ΕΜΠ»: what each part needs
| Part | In this design | Needs |
|---|---|---|
| All the Schools | School on the profile; the posts are School-neutral | The catalogue and «Λύσεις» of other Schools: sources and licences per School, a task of its own |
| Teachers and alumni | Roles on the profile, declared | Verification: NTUA's sign-in or a vouching scheme, his decision and NTUA's permission |
| Official at NTUA | Nothing claims «official»; no NTUA emblem | NTUA's approval (the owner's step); the infrastructure of D322 at the School |
| Phone | Screens drawn mobile-first | A phone app or a web app of its own, and a relay or infrastructure (phones are rarely on the same LAN at once): a track of its own |
| Name and subtitle | Unchanged in the first slice | His wording; proposal: «για την κοινότητα του ΕΜΠ» / «for the NTUA community» (D308 (2) changes) |

## 10. Slices (each certified before the next; code needs the four CI workflows on the exact commit)
| Slice | What | Tests |
|---|---|---|
| **S0** | this design, the mockup, D412–D413 | docs only, CI-skip marker |
| **S1** | profile card and posts (`desmou/community/posts.py` pure; `desmou/api/posts.py` store and routes; the new kinds in the pm sync), the LAN private exchange (`desmou/community/pm_lan.py`), the screens (`web/people.js`, `web/people.css`), «Νέα»'s «Από φίλους», the rehearsal partners' profiles and posts | unit (a forged post, a wrong key, a tampered piece, a missing piece, a post from a stranger, a blocked friend, a recipient outside the audience who cannot open it, a removed friend who gets nothing new, delete, re-encoding, tracking parameters, bounds); the LAN exchange between two backends on loopback (tags reveal nothing of the reader's names; junk refused); JS contract; e2e in Chromium (`tools/posts_e2e.py`: profile, a post to one of two partners, the other cannot see it, ♥, delete, dark, narrow, Greek) and `tools/posts_lan_e2e.py` (two copies on loopback) |
| **S2** | back and forward, the dragged and sticky rail, the colour default (his word) | unit, JS contract, e2e |
| **S3** | the Navigator's globe | design first |
| later | comments; a public card (relay); P6 connector and storage for large posts; the phone; verification; other Schools | each its own decision |

## 11. Defaults proposed (built unless the owner says otherwise)
1. Beyond name and colour, the profile is for friends only (no public card yet). 2. Role and School declared, shown «δηλωμένο». 3. An audience is required for every post; nothing preselected. 4. ♥ to the author only; no comments yet. 5. Links never fetched; tracking parameters removed; pictures re-encoded. 6. 1 MiB and 4 pictures per post, 4 000 characters. 7. The LAN private exchange is its own switch, off by default. 8. S1 before S2, on the same branch, each with its own CI.

## 12. As built, S1 (D414, D416) · 09/12/2026
The owner's yes (D414: the design and every default of §11; the coloured rail as the default, built with S2; S1 then S2; the subtitle «για την κοινότητα του ΕΜΠ») and S1 on `lab-desmou-0.36.0`.

**Model** (`desmou/community/posts.py`, pure): the card and `check_card` (the nine Schools and «other», four roles, a year 1–10, a bio of 300 characters, at most 5 `https` links whose site is read from the address, a 128-px avatar of at most 8 KiB with no metadata, a GitHub login), `shared_card` (only the fields marked «Φίλοι»); the signed post and its container; the pieces under the content key (each padded to 16 384 bytes, a random `e`, the private chat's envelope shape); `clean_url` (the tracking list is the same in `web/people.js`, a JS test checks it name by name) and `site_of`; `meta_free` (a JPEG, PNG or WebP with no EXIF, XMP, IPTC or text chunk) and `strip_meta` (the backend's own pass on what the page sends, a post's pictures and the avatar: those segments taken out, the picture otherwise byte for byte, because some encoders write EXIF of their own; a received picture that still carries one is refused; SVG is never a picture); `valid_payload` for `pc`, `pk`, `pd`, `pl`.

**Store and routes** (`desmou/api/posts.py`, a mixin of `PmAPI` like the groups): `private/posts.json`, `private/posts.sqlite3`, `private/posts-media/`, as §3 says. Routes `/api/posts/` `state`, `card`, `media` (the bytes of one picture the page re-encoded; any metadata segment taken out), `file`, `create`, `audience`, `delete`, `like`, `list`, `profile`, `audiences`, `lan`, `rehearsal`, `sync`, and **`open`**: a link that a post or a card here holds, opened in the person's own browser by the backend (never fetched, never in a frame); no other address can be asked. The private chat's sync takes the four kinds (a hidden group peer may not send them) and fetches the pieces of the posts whose keys arrived; a card goes to every friend who lacks its revision, so a new friend gets it too.

**Delivery, as the interface says it:** «παραδόθηκε» means a friend's copy fetched the key: over the LAN a key **served** is delivered (only that friend can name its mailbox); in the rehearsal the partner copies are in this process and are asked; a ♥ also proves it. On the local transport a second real copy on the same disk cannot be seen reading, so its key stays «σε αναμονή». **Deleting** sends `pd` to every member of the audience, also to those whose key is withdrawn (a copy on the same disk may have read it), and takes the pieces out of the transport and the outbox. **Removing** a friend from the audience withdraws a key not known to be fetched (and asks that copy to delete it); a delivered one stays with the friend, and the answer says so.

**LAN private exchange** (`desmou/community/pm_lan.py`; `desmou/community/lan.py` answers its two POST routes and asks them in its rounds): as §4.4, with these details. The outbox is `private/pm-lan.sqlite3` (at most 4 000 envelopes and 30 days), written only by the person's own copy, so the rehearsal partners' envelopes are never answered. A copy polls new matches from the start and known ones after a per-peer position; every envelope is checked to be in a name it asked for; what it takes goes into its local transport once (by SHA-256). The server answers at most 64 envelopes at a time, refuses a body over 16 KiB, an `Origin` header (a page of a browser), a public address, and more than 30 questions in 10 s from one address. **The switch works while the chat's local network is on too** (the same node and beacons); the dialog says so and offers the chat.

**Front end** (`web/people.js`, `web/people.css`): «Προφίλ» at the end of the rail (Settings can move or hide it like the others); the view kind `profile` (my profile, or a friend's by their key) with the cover, the ringed avatar, the chips with «δηλωμένο», the stats, «Επεξεργασία» and «Νέο post» (or «Μήνυμα»), the LAN chip, the rehearsal button, and the tabs Posts (the grid), Κοινοποιήσεις, Φίλοι (mine only), Λύσεις (only with a GitHub login: what DesMou last read from GitHub for that login, no call made), Σχετικά (each field with its visibility). The composer: text, a link (its card built from the address, what was removed shown), up to four pictures (chosen, dropped or pasted; drawn again on a canvas, WebP or JPEG, smaller until they fit the 1 MiB together), «Ποιος το βλέπει» (all friends, a saved list, «+ νέα λίστα», friend by friend; nothing chosen at first; publishing needs a choice), and the lock line. «Τι νέο · Από φίλους» after «Για σένα», with «Όλα», «Από φίλους», «Δικά μου». The honest line about the relay is dismissible (kept in the page's own storage).

**Not in S1 (said, not hidden):** a PDF in a post (the owner's words of D414 were «συνδέσμου ή εικόνας»; the sandboxed viewer route for a received PDF is its own step); choosing a course for a post (the field exists in the model, no picker yet, so no post shows on a course page); comments; the public card; the relay; the phone track; the system's «share to DesMou». The owner's direction of 20:34 (D415: chat, places and profile in a space of their own, connected, the current look kept as a choice) is a design for S2.

**Evidence** (this computer, Linux x86_64, Python 3.13, Node 22, Chromium of Playwright 1.63): `tests/test_posts.py` (20: the model's links, sites, pictures, cards, posts, pieces and bounds; three copies on one transport: the card's hidden fields, a post for one friend only, a ♥ and the delivery mark, deletion, the audience changed, a blocked and a removed friend, a stranger, a forged and a damaged post, a missing piece that arrives later, clean pictures and bounds, saved lists, the held links; the rehearsal; the HTTP routes) and `tests/test_pm_lan.py` (6: two backends on loopback with their own transports: off by default, friends, a post, a ♥, a message and a group across, the tags of the answering copy's outbox only, the partners never answered, junk, a page, a flood and a push refused, a lying peer stopped); `tests/test_people_js.js` (530 checks); `tools/posts_e2e.py` and `tools/posts_lan_e2e.py` in Chromium. Firefox and WebKit are not installable here: the CI runs `posts_e2e` on them. Figures: OPT-064 in `DESMOU_OPTIMIZATION_02.md`.
