# DesMou · Threads per exam session (D6) · design for the owner's approval · D340 · 06/12/2026

Status: **IMPLEMENTED (design A), D341.** The owner approved A and both bounds (D341); code `eb1ea5e`, its test fixed in `bd21530`, CI in D342. The text below is the design as proposed (D340); «As built» at the end lists what differs. D8 (Instagram's pull) builds on it afterwards.

## What the plan asks (D325, `DESMOU_NEXT_STEPS.md`, D6)
Threads per exam session (and per solution) in the course's channel, opened beside the page, never moving the person away; a thread's link in the grid's cell; threads as nodes of the map of connections (D7) and in the cards (D5).

## The finding that shapes it: the relay needs no change
The relay Worker (`relay/desmou-chat/src/chat.js`, `checkBody`) checks a message's `ch` only as a non-empty string of at most 80 characters (the exact shape rules are every copy's own: its header says «upper bounds only»). I ran the repository's own `checkEvent` (the code the deployed Worker is built from) on three signed v2 `msg.post` events: `ch` = `course:3008` ACCEPTED; `ch` = `exam:3008:2025:winter-degree` (28 characters) ACCEPTED; `ch` of 83 characters REJECTED (`ch`). So a thread that is **a message to a channel id of a new shape** crosses the deployed relay as it is: **no change to the Worker, no deploy by the owner**. (I cannot test the deployed Worker itself without writing to it, which is not mine to do; the implementation's two-copy test runs the Worker's own code in Node, as `tools/chat_relay_e2e.py` does, and the owner's first real exchange is the last check.)

## The design (A, proposed)
**A thread is an implicit channel named by its anchor**, as a course channel already is.
- **Identity.** `exam:<N>:<YYYY>:<period>`: `N` = the course's number (the digits of `course:<N>`, `ntua-ece:course:<N>`), `YYYY` a four-digit year, `period` the catalogue's period slug (`winter`, `winter-degree`, `spring`, `spring-degree`, `resit`, …; `[a-z]+(-[a-z]+)*`, at most 24 characters). Every copy computes the same id for the same exam session: nobody creates it, two people cannot make two threads of one session. A session with no year has no thread.
- **Existence.** Like `course:<N>` (`Chat._channel(.., create_course=True)`): it exists as soon as a message refers to it. No event creates, renames, moves or deletes it (`channel.*` refuse it, as they refuse a course channel).
- **Model changes (`desmou/community/chat.py`).** `THREAD_CHANNEL` regex; `channel_id()` accepts it; `_channel()` makes the implicit channel (`kind: 'thread'`, `parent: 'course:<N>'`); `page()` accepts it before its first message; `stats()` counts it as any channel. `KINDS` and every body's field set are **unchanged** (`msg.post` stays `{ch, text, reply}`); replies, edits, deletes and reactions work unchanged, since they name a message. `structure()` does not list threads in the sidebar (they are reached from the course page, the course's channel and the map); a new `threads` list in the state: `[{id, course, year, period, count, last_at, unread}]` of the threads with live messages.
- **Rules unchanged.** A message ≤ 4000 characters, only the author edits or deletes, a blocked pseudonym's messages are hidden, the event total is bounded (100 000). A thread is as open as a course channel (anyone with a pseudonym writes in it).
- **Anchors for solutions (not now).** A solution's thread needs an identity that all copies share (the published file's content hash, from the solutions' track S5). Reserved: the prefix `sol:`. D6 now is the exam sessions only; this is said, not silently dropped.

## Compatibility
- **Every existing event stays valid and folds to the same state** (tested by folding the stored fixtures and a log written before the change, and comparing the state).
- **A copy from before D6** validates `ch` with the old `channel_id()`: a thread message is not a valid event for it, so `exchange()` (`desmou/community/lan.py`) drops it (`model.parse` → `None`: «a damaged row is skipped, never trusted») and everything else keeps working; it never stores or shows a thread. One cost, said plainly: an event it drops is never `known`, so each round lists it again as missing (a round pulls at most `MAX_ROUND` = 2000 ids): only if more than 2000 thread events existed could an old copy's round be filled with them. The application is pre-release (D334 already dropped copies before 0.23.0); I propose no negative cache for old copies.
- **The relay Worker: unchanged** (above). Its README and `docs/DESMOU_CHAT.md` get a line saying `ch` may be a thread id.
- **Read marks:** `prefs.read` keys are channel ids; thread ids are accepted by the same check; the limit (2000 marks) stays, and the client keeps marks only of threads that have messages.

## The client (after the model)
- **A thread beside the page:** the course page's grid cell gets a `💬 n` chip (n live messages; shown when it has any, and a «Ξεκίνα νήμα» one on hover/focus of the cell when it has none); it opens the thread in the right-hand group of the dock, beside the course page, and the page does not move. The thread view is the chat's message list and composer bound to the thread (the same code, with the thread as its channel and a header «<course> · <exam session>»).
- **D5 cards:** the exam-session card shows «💬 n νήμα» and opens it; a thread kind of card (its course, its session, its last message, who wrote). **D7 map:** a `thread` node under each exam session that has one.
- **Unread:** the thread's unread count (existing `stats`) in the chip, the card and the course's sidebar badge; following a course follows its threads.
- **Keyboard:** the chip is a button; Enter opens, Escape returns the focus to the cell (as the cards do); the thread's composer is the chat's.

## Tests (before the code is certified)
Unit: the id's grammar (valid and invalid cases), the fold (implicit channel, replies and reactions inside a thread, a reply across threads refused, `channel.*` refused), the replay of existing logs unchanged, `structure()` unchanged, `threads`/`stats`/`page`, the prefs. Node: the unchanged Worker accepts a thread message and rejects an 81-character `ch` (`relay/desmou-chat`'s `node --test`). JS contract: the chip, the card, the node. Browser: two copies through the Worker's own code in Node (a message in a thread written in one copy appears in the other; the other cannot edit it; the grid's chip counts it), the LAN exchange, the keyboard, no request outside DesMou. REAL on the owner's side: one exchange through the deployed relay (nothing to deploy).

## Alternatives considered
- **B. Explicit `thread.create` + `thread.post` events** (a title, any anchor, solution threads now): a new kind in `KINDS`, so **the relay's `checkBody` must change and the owner must deploy it**; two people may create two threads of one session (a deterministic id would be needed anyway); more code for the same exam-session threads. Better only if threads need titles or free anchors.
- **C. A `thread` field in `msg.post`**: breaks the exact-field-set rule in the model, the relay and every old copy at once (all drop every message, not only thread ones), and the messages stay in the course channel; rejected.

## Open points for the owner
1. Approve **A** (implicit thread channels, relay unchanged, no deploy), or choose B (the relay changes and you deploy).
2. Solution threads wait for the solutions' shared identity (S5): agreed?
3. The old copies' cost (a re-listed id each round, bounded by 2000 per round): accepted for a pre-release?
4. After A: the next step is D8 (the pull: a ring on an avatar for something new, ♥ on a double click, a feed «Τι νέο» of the followed courses, private and local), built from replies and reactions that already exist.

## As built (D341)
Everything under «The design (A)» and «Compatibility» is as written; the relay Worker is unchanged and nothing has to be deployed. Where the client differs from «The client»:
- **One thread at a time.** The chat is one view with one current channel (`chat.current`); opening a thread selects its channel there, beside the course page (`chatOpenThread`: the chat's tab goes to the other of the left and right groups if it was in the page's), so a second thread replaces the first.
- **«Back» is a button** (`data-chat-thread-back`), which opens the course page at its exams and focuses the chip; Escape is not bound to it.
- **The chip** `💬 Thread[ · n][ ●]` (a `button.k-thread`, `data-thread`, its card) is in every cell with a paper or a solution, with no count before the first message; an empty cell gets it when its thread gets a message (a «slot» registered by `shellGrid`, drawn by `shellThreadsDraw`).
- **Unread** is in the chip, the card and the map; the course's sidebar badge is not changed. Opening a thread follows its course.
- **The card** of a thread (`thread` kind) shows the last message only when the thread is loaded in the chat.
- **The count without the chat:** a course page asks the read-only `POST /api/chat/threads` (at most every 5 s, never when the chat's state is loaded); a copy that never used the chat gets `{threads: []}` and no file is made.
- **Grammar parity:** `chatThreadChannel` (`web/chat.js`) and `thread_channel` (`desmou/community/chat.py`) answer the same on `fixtures/thread_ids.json`, tested on both sides.
