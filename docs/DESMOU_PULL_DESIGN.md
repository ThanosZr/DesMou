# DesMou · Instagram's pull (D8) · plan for the owner's approval · 06/12/2026

Status: **BUILT (06/12/2026, D360–D361; CI in D362): the owner approved it in D353 and gave his go-ahead in D360.** What was planned below is the text he approved; the changes made while building it are listed in D360 (the marks are one number and one snapshot id; the double click only adds a ♥) and the measurements are OPT-060. The original status line follows. **PLAN ONLY. Nothing of it is built** (the owner's order, D343 (2): «προχωράμε με πρόταση σχεδίου», a plan first, built only after his approval). It needs no change of the chat protocol and no change of the relay; it builds on what D5–D7, D341 and D347 delivered.

## What the plan of the track says (D325, `DESMOU_NEXT_STEPS.md`, D8)
«A ring on an avatar for something new (a solution approved, a reply), ♥ on a double click, a feed «Τι νέο» of the courses one follows, kept private and local.»

## What exists today
- **The ring.** `shellStory(id)` marks a course's avatar (the sidebar's row, the home's stories, the course page) with the gradient ring while its channel or one of its threads has unread messages (`shellStoriesDraw`).
- **♥ on a double click** in the chat (`chat.js`: `dblclick` on a message body toggles the heart, an ordinary `msg.react` event).
- **Mentions and unread** counts per channel and per thread (`Chat.stats`: `unread`, `mentions`), read marks in the private preferences.
- **Not yet:** a feed; a ring for a reply to the person's own message or for a solution's state change (the second needs the solutions' shared identity, S5, and track B's review events: not available).

## The proposal
1. **A feed «Τι νέο» as a view** (a single docked view like «Τι κάνει το DesMou»; also a row in the sidebar's rail), built **only from what the computer already holds**: (a) new messages in the channels and threads of the courses the person follows, grouped by course, newest first, each row a card (D5) with a click to the message; (b) replies to the person's own messages and mentions of them, first; (c) new exam files in the catalogue's snapshot since the person's last visit (a difference of two snapshots: whether `desmou/sync` can give it cheaply is to be checked before it is promised; if not, this section waits); (d) a solution's state change **only when S5 exists** (an empty, honest section until then).
2. **Rings.** The same ring on the avatar of a **person** (a message of theirs the person has not read, a reply to the person's message) beside the course rings; read marks clear them. No new setting except a switch «Ring on avatars» (default on).
3. **♥ everywhere a message shows:** the double click on the card's preview of a message in the feed (the same `msg.react`).
4. **Private and local.** The feed's «last seen» marks are private preferences (like `read`), never an event, never sent; nothing is fetched for the feed beyond the syncs the person already runs; no account, no tracking, no ranking by engagement: the order is time, grouped by course (the pull is the content, not a hook).
5. **Limits.** At most 200 rows, 30 days; the marks are bounded like `read` (2 000); one redraw per frame, lazily drawn (the full catalogue's size is the test).

## Questions for the owner
- **(a)** The feed as a view only, or also as the home's second section below the stories? (Proposal: a view, and the home shows three rows with «Δες όλα».)
- **(b)** Should a person's ring be shown at all? (Proposal: yes, for replies to the person and mentions only, never for «somebody posted».)
- **(c)** Shall a notification of the system (a desktop notice) follow later, as a separate step with its own switch? (Proposal: later, off by default.)

## Tests planned
JS contract for the feed's model (grouping, order, bounds, marks), the state of a copy with a second pseudonym (Elena) replying and mentioning, a browser e2e (the feed, the card, the click, the marks clearing the rings, reduced motion), and a benchmark against the full synthetic catalogue (200 courses, 5 000 exams) before any performance claim.

## Not part of this plan
Anything that needs the relay (WebSockets for «live», private conversations), pictures and calls, and any ranking or recommendation by the program.
