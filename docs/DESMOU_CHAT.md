# DesMou · Chat with Discord-like channels (USER D186, D185, D187) · 29/11/2026

Branch `lab-desmou-0.9.0-workflow`. Status: **IMPLEMENTED CANDIDATE, local only.** The chat view, its channels and its log work on one computer; nothing is sent anywhere. How the chat reaches other students (the transport) is **OPEN** and needs the owner's choice and a separate approval (S004 P2, D179 (c), D185).

## What the person sees
- **A view "Chat"** (sidebar button, the Navigator "open the chat", the course page's "Course chat"), docked like every view: left/right/bottom area, in-app window or separate window.
- **The server rail** (left): the DesMou chat, the **ΣΗΜΜΥ Discord beside it** (D187: its invite opens in DesMou's Discord window, D180/D190), "Create category", "Browse channels".
- **The channel list**: the server menu (create channel/category, browse, pseudonym, Discord); categories that collapse (remembered); text channels `#name` with an unread badge; course channels `§name`. Categories and channels are reordered by **drag and drop** or **Alt+↑ / Alt+↓** on the focused row; the gear edits a channel or a category. The person's pseudonym at the bottom with an amber "on this computer" dot.
- **There from the start** (D185, D186 "να υπάρχουν"): the category *General* with `#general`, `#questions`, `#off-topic` (named in the person's language until renamed); **one channel per course**, shown under its semester ("Semester 3") for every followed course. The favourite courses are followed by themselves (zero configuration); "Browse channels" lists every course by semester with a search box and Follow/Following.
- **Built by people** (D186 "να χτίζονται"): create/rename/delete categories; create/rename/describe (topic)/move/delete channels (Discord-style names: lower case with dashes, any script, e.g. «Ψηφιακά Κυκλώματα 2025» → `#ψηφιακά-κυκλώματα-2025`). The general category and `#general` cannot be deleted (D185); a course channel takes its course's name (only its topic changes).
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
| `category.create` | `name` | fewer than 50 categories |
| `category.rename` / `.move` / `.delete` | `cat` (+ `name` / `before`) | a live category; General stays first and is never deleted; a deleted category's channels go to the end of General |
| `channel.create` | `cat`, `name`, `topic` | a live category of the log (General or a user's); fewer than 200 channels |
| `channel.rename` / `.move` / `.delete` | `ch` (+ `name` / `cat`, `before`) | not a course channel; `#general` is never deleted |
| `channel.topic` | `ch`, `topic` | any live channel, course channels too |
| `msg.post` | `ch`, `text` (≤ 4 000), `reply` | a live channel (a course channel exists before its first message); a reply to a message of the same channel |
| `msg.edit` / `msg.delete` | `msg` (+ `text`) | the author's own live message |
| `msg.react` | `msg`, `emoji` (8), `on` | a live message |
| `profile.set` | `name` (≤ 32), `color` (10) | always |

**Order and convergence.** The fold applies events by `(lamport, author, id)`; a new event takes `lamport = max seen + 1`. An event that does not apply to the state it meets is skipped by the fold (and refused with 409 when the person makes it), so copies that receive the same events in any order reach the same state (tested with shuffled concurrent events: a channel deleted while someone answers in it). Moves are "put X before Y" and replay deterministically.

**Bounds.** 100 000 events (then 413), 16 KiB per event, the limits above; pages of at most 200 messages.

## Routes (desmou/api/chat.py)
All `POST`, the session header and DesMou's exact Origin like every private route, strict JSON (no floats, no duplicate keys), exact fields, 32 KiB: `/api/chat/state {}`, `/api/chat/messages {ch, before, limit}`, `/api/chat/op {kind, body}` (returns the new state; 400 invalid, 409 inapplicable, 413 full), `/api/chat/prefs` (some of `follow`, `unfollow`, `read`, `collapsed`). The log is opened on the first chat request (nothing at startup); reads come from the fold in memory; each append is one SQLite transaction (insert, then apply; a failure re-folds from the disk).

## Not done, and what the transport needs (OPEN)
- **No transport.** `state.transport` is `null`. Options for the owner (D184, D185): (a) an always-on **anchor** that stores the signed logs: a Cloudflare Worker with Durable Objects/D1/R2 (no machine of ours online; the owner's account) or a server behind Cloudflare Tunnel (`cloudflared`, one always-on machine); (b) peer-to-peer gossip between DesMou copies (WebRTC needs signalling and STUN, sometimes TURN; peers see IP addresses); (c) both, the anchor for history and peers for speed. Zero configuration for students holds in every option: the address of the anchor would ship with DesMou.
- **Signatures.** Events are not signed yet (the standard library has no Ed25519; the dependency is to be decided with the transport). The author key id is random, so changing it to a public key later is a new author, not a migration of names.
- **Moderation.** Locally only the author edits or deletes. With a transport: moderators' signed deletions applied by clients, rate limits, size and age bounds per channel, and reports; who moderates is the owner's decision.
- **Threat model** to write with the transport: spam and flooding, impersonation of pseudonyms (signatures), withholding by the anchor, unlawful content copied to students' disks, IP exposure, deletion that cannot reach other disks.
- Not in this slice: search inside the chat (the unified search does not index it), mentions, pinned messages, attachments (files go by link: Forum/Git), threads.

## Tests
`tests/test_chat.py` (model, store, HTTP; a second author written into the log as a transport would), `tests/test_chat_js.js` (names, plan, layout, words), `tools/chat_e2e.py` (Chromium, two sessions with a server restart, EL/EN), `tools/chat_benchmark.py` (OPT-047).
