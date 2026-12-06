# DesMou · Chat with Discord-like channels (USER D186, D185, D187) · 29/11/2026

Branch `lab-desmou-0.9.0-workflow`, then `lab-desmou-0.14.0-package`. Status: **IMPLEMENTED CANDIDATE.** The chat view, its channels and its log work on one computer (D189); copies on one local network exchange signed events (D203), and copies anywhere through the owner's relay (D206, deployed D210), each only after the person turns it on. Moderation of the shared chat: changes to a channel or a category by its creator only (D211, below). Not yet tested between two real computers.

## What the person sees
- **A view "Chat"** (sidebar button, the Navigator "open the chat", the course page's "Course chat"), docked like every view: left/right/bottom area, in-app window or separate window.
- **The server rail** (left): the DesMou chat, the **ΣΗΜΜΥ Discord beside it** (D187: its invite opens in DesMou's Discord window, D180/D190), "Create category", "Browse channels".
- **The channel list**: the server menu (create channel/category, browse, pseudonym, Discord); categories that collapse (remembered); text channels `#name` with an unread badge; course channels `§name`. Categories and channels are reordered by **drag and drop** or **Alt+↑ / Alt+↓** on the focused row; the gear edits a channel or a category. The person's pseudonym at the bottom with an amber "on this computer" dot.
- **There from the start** (D185, D186 "να υπάρχουν"): the category *General* with `#general`, `#questions`, `#off-topic` (named in the person's language until renamed); **one channel per course**, shown under its semester ("Semester 3") for every followed course. The favourite courses are followed by themselves (zero configuration); "Browse channels" lists every course by semester with a search box and Follow/Following.
- **Built by people** (D186 "να χτίζονται"): create/rename/delete categories; create/rename/describe (topic)/move/delete channels (Discord-style names: lower case with dashes, any script, e.g. «Ψηφιακά Κυκλώματα 2025» → `#ψηφιακά-κυκλώματα-2025`). Since D211 only the pseudonym that made a channel or a category changes it, and its gear, drag and drop, Alt+↑/↓ and editable topic appear only there; the general category, its rooms and the course channels belong to nobody (DesMou's own names and descriptions); one pseudonym has at most 10 channels and 3 categories.
- **Messages**: grouped by author (7 minutes), day dividers (Today/Yesterday/date), a "NEW" divider at the first unread message of somebody else, Markdown (DesMou's safe renderer: no HTML, links shown not followed) with LaTeX through the installed KaTeX (else shown as TeX), line breaks kept, replies with a preview, eight reactions, edit (also ↑ in an empty composer) and delete (own messages, with a confirmation). Enter sends, Shift+Enter is a new line, Esc cancels a reply or an edit.
- **Pseudonym**: made on first use from the author key (a School scientist's name and a 4-digit tag, e.g. "Nyquist #4821", and a colour); the person may change name and colour. The dialog says that a pseudonym is not anonymity once the chat connects to others (D184).
- **Narrow areas** (under 700 px): the rail and the channel list slide over the messages (☰). EL/EN throughout; keyboard reachable; `role="log"` for the messages.
- **The local note** (dismissible, per device): the messages stay on this computer until the way to connect is decided (D185), with a button to the ΣΗΜΜΥ Discord for live talk now.

## Data and scopes
| Scope | File | Contents |
|---|---|---|
| Community | `<root>/community/chat.sqlite3` | The log: `events(seq, id, raw)`; nothing else. This is the part a transport would replicate. |
| Private | `<root>/private/chat.json` (0600, atomic write) | The author key of the pseudonym (`author`, 32 hex, random), followed/unfollowed courses, last read message per channel, collapsed categories. Never in the log. |

The private library database, the settings and the documents are not used or exported by the chat. The pseudonym's name and colour are in the log (`profile.set`, written with the first message), because others would need them.

## The log (desmou/community/chat.py)
An event is canonical JSON `{"v":1,"kind","author","lamport","at","body"}` (sorted keys, no spaces, UTF-8); its **id is the SHA-256 of those bytes**, and an object created by an event (category, channel, message) takes the event's id. On load every row is checked (id = hash, valid shape, canonical bytes); a damaged row is skipped and counted (`skipped`), never trusted.

| Kind | Body | Applies when |
|---|---|---|
| `category.create` | `name` | fewer than 50 categories, and fewer than 3 live ones of this author (D211) |
| `category.rename` / `.move` / `.delete` | `cat` (+ `name` / `before`) | a live category **made by this author** (D211); General belongs to nobody, stays first and is never deleted; a deleted category's channels go to the end of General |
| `channel.create` | `cat`, `name`, `topic` | a live category of the log (General or anybody's); fewer than 200 channels, and fewer than 10 live ones of this author (D211) |
| `channel.rename` / `.move` / `.delete` | `ch` (+ `name` / `cat`, `before`) | a live channel **made by this author** (D211); never a genesis or course channel |
| `channel.topic` | `ch`, `topic` | a live channel made by this author (D211); genesis and course channels keep DesMou's built-in descriptions |
| `msg.post` | `ch`, `text` (≤ 4 000), `reply` | a live channel (a course channel or a thread exists before its first message); a reply to a message of the same channel |
| `msg.edit` / `msg.delete` | `msg` (+ `text`) | the author's own live message |
| `msg.react` | `msg`, `emoji` (8), `on` | a live message |
| `profile.set` | `name` (≤ 32), `color` (10) | always |

**Order and convergence.** The fold applies events by `(lamport, author, id)`; a new event takes `lamport = max seen + 1`. An event that does not apply to the state it meets is skipped by the fold (and refused with 409 when the person makes it), so copies that receive the same events in any order reach the same state (tested with shuffled concurrent events: a channel deleted while someone answers in it). Moves are "put X before Y" and replay deterministically.

**Bounds.** 100 000 events (then 413), 16 KiB per event, the limits above; pages of at most 200 messages.

## Moderation of the shared chat (D211)
- **Creator.** The creator of a category or a channel is the author of its `*.create` event (`by` in the state). Only that author's `rename`, `topic`, `move` and `delete` apply; anybody else's are Inapplicable: refused with 409 when the person makes one, skipped by every copy's fold, kept in the log and served to peers like any signed event, so all copies stay alike.
- **No creator.** General, `#general`, `#questions`, `#off-topic` and the course channels belong to nobody: nobody renames, describes, moves or deletes them. Their names and descriptions are DesMou's own, in the person's language. A rule "the first to describe it" was rejected: an author chooses its own `lamport`, so "first" can be claimed. Moderators who could change them are the owner's decision (OPEN).
- **Anyone creates.** A channel in General or in any live category; its creator moves it into any live category and before any channel; deleting a category moves the channels in it (anybody's) to the end of General.
- **Legacy.** The person's v1 id from before signing (`legacy` in `private/chat.json`) folds as the person's key on this computer (`Chat(aliases=…)`), so what they made before D202 stays theirs; v1 events never leave the computer.
- **Limits per author.** At most 10 live channels and 3 live categories, under the totals of 200 and 50, counted in fold order (the same in every copy); a deletion frees a place. Many new keys can still fill the totals: the relay's and the LAN's rate limits bound that.
- **Block** hides, on this computer only, the channels and categories a blocked pseudonym made (other people's channels inside such a category show at the end of General); their messages are not served and count no unread. The fold does not change.
- **The relay** checks only signatures and shape; it stays as it is (no new kind, no deploy).

## Threads (D340, D6)
- **A thread is a channel named by its anchor:** `exam:<course number>:<year>:<period>` (`exam:3008:2025:winter-degree`; the period is the catalogue's slug, `[a-z]+(-[a-z]+)*`, at most 24 characters; at most 47 characters in all). It is made by its first `msg.post`, like a course channel, belongs to nobody (no `channel.*` event applies to it) and is not in the sidebar: it is reached from the course's page, its cards and the map of connections. Every copy computes the same id for the same exam session, so two people cannot make two threads of one session.
- **No new kind and no new field.** A reply, an edit, a deletion and a reaction work as in any channel; a reply to a message of another thread or channel is Inapplicable. The state's `threads` lists the threads with live messages (`id`, `course`, `year`, `period`, `count`, `last_seq`, `last_at`, `unread`); `stats` and the read marks count them as any channel.
- **Old copies.** A copy from before D6 does not know the shape: it drops a thread message as an invalid event (`model.parse` returns `None`), never stores or shows it, and every other event keeps working; the dropped id is listed again each round (at most 2 000 ids a round). The relay Worker checks a message's `ch` only as a string of 1–80 characters, so it carries a thread message as it is: no deploy.
- **Not yet:** the thread of a solution waits for the solutions' shared identity (S5); the prefix `sol:` is reserved.

## Routes (desmou/api/chat.py)
All `POST`, the session header and DesMou's exact Origin like every private route, strict JSON (no floats, no duplicate keys), exact fields, 32 KiB: `/api/chat/state {}`, `/api/chat/messages {ch, before, limit}`, `/api/chat/op {kind, body}` (returns the new state; 400 invalid, 409 inapplicable, 413 full), `/api/chat/prefs` (some of `follow`, `unfollow`, `read`, `collapsed`). The log is opened on the first chat request (nothing at startup); reads come from the fold in memory; each append is one SQLite transaction (insert, then apply; a failure re-folds from the disk).

## Peer-to-peer on the same network (USER D200, threat model D202, written before the code)
The owner chose "peer-to-peer on the same network": DesMou copies on one local network (a home network, a phone's hotspot, a lab) exchange the chat's events directly, with no server and no account. Zero configuration stays (D185): one button in the chat turns it on.

**What is exchanged.** Only signed chat events (version 2 below): the community log. Never the private file (`private/chat.json`: the key, follows, read marks), never v1 events made before signing (they stay on this computer), never anything of the library, documents, settings or files.

**Protocol (v1).**
- *Opt-in*: off until the person presses "Connect with fellow students on this network" in the chat; remembered in the private preferences (`lan`); the same place turns it off. Nothing listens or sends while it is off.
- *Signing*: each person has an Ed25519 key made on first use (`desmou/community/ed25519.py`, plain Python, no dependency); the seed is in `private/chat.json` (0600). A v2 event is `{"v": 2, "kind", "author": <public key, 64 hex>, "lamport", "at", "body", "sig": <128 hex>}`; `sig` signs the canonical bytes of the event without `sig`; the id is the SHA-256 of the canonical bytes with it. The author-only rules of the fold (edit, delete, profile) then hold between copies.
- *Discovery*: every 5 s a UDP datagram of at most 300 bytes to the multicast group 239.255.77.77 (TTL 1: it does not leave the local network) and to the IPv4 broadcast address, port 47647: `{"app": "desmou-chat", "v": 1, "peer": <random per run>, "port": <TCP port>, "events": n, "digest": <16 hex>}`. Received beacons fill a table of at most 32 peers, forgotten after 30 s.
- *Replication*: a separate, read-only HTTP server on an ephemeral TCP port of all interfaces, apart from DesMou's loopback server (no session, no private route). `GET /desmou-chat/v1/summary` (count and 256 bucket digests of the event ids), `GET /desmou-chat/v1/bucket/<00..ff>` (the ids of a bucket), `GET /desmou-chat/v1/events?ids=…` (at most 64 events). Pull only: a copy asks for what it lacks from a peer whose digest differs; nothing is ever pushed into a copy.
- *Checks on every received event*: at most 16 KiB, canonical JSON, the id is its SHA-256, a valid v2 event with a valid signature of its author, not of a blocked author; then stored, and the state folded again in (lamport, author, id) order, so copies converge.

**Threat model.**

| Threat | Mitigation | Remains |
|---|---|---|
| A device on the network reads private data | The LAN server serves only signed community events, read from `community/chat.sqlite3`; it shares no code path, port or session with the loopback server | — |
| A web page in a browser on the network (or DNS rebinding) reads or writes through the LAN port | No write route; requests with an `Origin` header (every cross-origin browser fetch) are refused; GET only | — |
| An address on the internet reaches the LAN port (a computer with a public IP and no firewall) | Connections from addresses that are not loopback, private (RFC 1918, fc00::/7) or link-local are refused; beacons have TTL 1; the port is ephemeral | A misconfigured network that routes private addresses |
| Impersonation: edits, deletions or a pseudonym change in somebody else's name | Ed25519 signatures; the author is the public key; unsigned or wrongly signed events are dropped | Names are not identities: two people may choose one name; the 4-digit tag and the key fingerprint in the profile tell them apart (a tag alone can be matched by trying keys) |
| Spam, flooding, many fake pseudonyms | Opt-in; at most 2 000 new events per peer and round, 64 per request, responses ≤ 2 MiB, one round per peer per 10 s, 32 peers, 5 s timeouts; the log's cap (100 000 events); "Block" hides a pseudonym and stops fetching and serving its events | A determined device on the network can fill a copy's log up to the cap; the person can turn the connection off |
| Malformed input against the LAN server or client | Fixed routes, no request body, bounded headers and responses, strict JSON (no floats, no duplicate keys), a concurrency bound; messages are shown through the existing safe Markdown/LaTeX renderer | — |
| IP exposure | — | Every device on the network sees that this computer runs DesMou and its address; a pseudonym is not anonymity on a network (D184). Traffic is plain HTTP: anyone who can see the network's traffic can read the chat, which is shared with that network anyway |
| Deletion | A deletion is a signed event that every copy applies (the message disappears from the view) | The text of a deleted message stays in the event logs of the copies that received it |
| Unlawful or harmful content copied to the person's disk | Block; the events are text only (no files, no images); bounded | No moderators yet (owner's decision) |
| Withholding | Any peer that has an event can serve it | A copy that is never on the same network as another sees nothing of it |
| Firewall prompts | — | Windows asks to allow DesMou on private networks (choose Allow); macOS may ask for incoming connections; university Wi-Fi often isolates clients, so it may not work there |

## Through the internet: the owner's Cloudflare Worker (USER D204, threat model D205, written before the code)
For people on different networks the owner chose an always-on relay on his own Cloudflare account: `relay/desmou-chat/`, a Worker with one Durable Object (SQLite storage) that keeps the signed log. DesMou copies push their signed events to it and pull what they lack, with the same summary/bucket/events exchange as between peers. It works only after the owner deploys it (free plan) and its address is built into DesMou; until then the option is not shown.

**Protocol.** HTTPS only. `GET /v1/summary`, `GET /v1/bucket/<xx>`, `GET /v1/events?ids=` as between peers; `POST /v1/events {"events": {"<id>": "<canonical event>"}}` (at most 64 events, 1 MiB). The Worker keeps an event only when its bytes are canonical JSON, its id is their SHA-256, it is a v2 event of a known kind with fields in bounds, and its Ed25519 signature is valid (WebCrypto); it never changes or signs anything. Opt-in: a second choice in the chat's connection dialog ("Through the internet"), off until the person turns it on; one round when it is turned on, then every 20 s and soon after the person writes.

**Threat model (additions to D202).**

| Threat | Mitigation | Remains |
|---|---|---|
| The relay's operator (the owner, and Cloudflare) reads messages and sees addresses | Nothing private is sent: only the signed events the person wrote in the chat, as between peers; the dialog says that the relay keeps them and sees the address | It is a public chat, like a public forum: everyone who uses the relay, and its operator, can read it; Cloudflare logs addresses by its own terms |
| Forged messages, edits, deletions or name changes | Signatures checked by the Worker and again by every DesMou copy before it stores an event | The relay can hide or delay events (withholding); peers on one network still exchange directly |
| Spam and flooding from anywhere on the internet | Per-address rate limit (Workers rate-limiting binding: 30 pushes and 300 reads per minute), 64 events per push, 16 KiB per event, the log's cap (`MAX_EVENTS`, default 100 000), an owner block list of author keys (`BLOCKED_AUTHORS`, applied to new pushes and to what is served), the person's Block | No moderators yet; a flood of new keys within the limits remains possible; the owner can empty the store |
| Unlawful content on the owner's account | Text only, bounded; the owner's block list; the store can be emptied | The owner is the operator; Cloudflare's terms apply |
| Interception | HTTPS only (the client refuses `http://` except loopback for tests); the system's CA roots (desmou.tls in a package) | — |
| Cost and availability | Free plan: the client polls every 20 s only while it is on, and the Worker answers summaries from a per-bucket table | Cloudflare's free daily request limits; when they are reached the relay refuses until the next day and the chat stays local/peer-to-peer |

## Not done, and what the transport needs (OPEN)
- **No transport beyond the local network.** Peer-to-peer on the same network is above (D200, D202). For people on different networks the options remain (D184, D185): (a) an always-on **anchor** that stores the signed logs: a Cloudflare Worker with Durable Objects/D1/R2 (no machine of ours online; the owner's account) or a server behind Cloudflare Tunnel (`cloudflared`, one always-on machine); (b) peer-to-peer gossip between DesMou copies (WebRTC needs signalling and STUN, sometimes TURN; peers see IP addresses); (c) both, the anchor for history and peers for speed. Zero configuration for students holds in every option: the address of the anchor would ship with DesMou.
- **Signatures.** Done for the local network (v2 events, Ed25519 in plain Python, D202). A person's v1 events made before (random author id) stay on this computer; their name and colour carry over to the signed key.
- **Moderation.** Messages: only their author edits or deletes them. Channels and categories: only their creator changes them (D211). Not yet: moderators (signed deletions applied by clients), size and age bounds per channel, reports; who moderates is the owner's decision.
- **Threat model** to write with the transport: spam and flooding, impersonation of pseudonyms (signatures), withholding by the anchor, unlawful content copied to students' disks, IP exposure, deletion that cannot reach other disks.
- Not in this slice: search inside the chat (the unified search does not index it), mentions, pinned messages, attachments (files go by link: Forum/Git), threads.

## Deploying the relay (D209)
The owner deploys `relay/desmou-chat` from GitHub: `.github/workflows/relay-chat-deploy.yml`, run by hand, with the secrets `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`; steps for him in `relay/desmou-chat/README.md`. The token stays in Cloudflare and GitHub. The run checks that `/v1/summary` answers and shows the address, which then goes into `DEFAULT_URL`. Deployed (D210, again under its new name in D333): `https://desmou-chat.desmou-ntua.workers.dev`, built in as `DEFAULT_URL` (D334); a copy contacts it only after the person turns on "Through the internet". D331: the Worker's name in `wrangler.json` is `desmou-chat`; D333: the owner deployed it under that name and renamed the account's workers.dev subdomain to `desmou-ntua`, so the address the copies before 0.23.0 carry no longer answers. The Worker starts with an empty log; every copy sends its events again on its next exchange. Copies from before 0.23.0 and after it do not see each other on a local network (the beacon and the paths carry the name).

## Tests
`tests/test_chat.py` (model, store, HTTP; a second author written into the log as a transport would), `tests/test_chat_js.js` (names, plan, layout, words), `tools/chat_e2e.py` (Chromium, two sessions with a server restart, EL/EN), `tools/chat_benchmark.py` (OPT-047). Local network (D203): `tests/test_chat_lan.py` (Ed25519 against RFC 8032 and the `cryptography` library, forgeries, migration of a v1 pseudonym, two real nodes converging, Block, resume, the server's refusals, private addresses, beacons, a bad peer), `tools/chat_lan_e2e.py` (two DesMou copies in Chromium on 127.0.0.1). Internet (D206): `relay/desmou-chat` `node --test` (the Worker's checks with events signed by DesMou), `tests/test_chat_relay.py` and `tools/chat_relay_e2e.py` (two DesMou copies through the Worker's code run in Node; since D211 also a channel of copy A without tools in copy B). Moderation (D211): `tests/test_chat_moderation.py` (two authors, forged changes, any arrival order, legacy, the per-author limits, Block). Not tested: two different computers on one network or on different networks, Cloudflare's runtime.
