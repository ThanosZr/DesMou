# DesMou · Navigation and spaces · S2 design (D412 (2)–(4), D414 (b), D415, D420) · 09/12/2026

Status: **ACCEPTED with the owner's answers (D420)**: built as working code in DesMou, not only as a mockup («κάντο λειτουργικό στο μέτρο που μπορείς όχι σκέτο Mockup»), S2a first, then S2b, each certified on its exact commit before the next; he is asked for his word at each such step. Written before the code (D418, D419); what was built and how it differs is recorded per slice in the decisions. It continues §8 of `DESMOU_PEOPLE_POSTS_DESIGN.md` (navigation) and adds the owner's direction of 20:34 (D415). The screens are `docs/mockups/DESMOU_S2_NAVIGATION_SPACES.html` (light and dark, wide and a 390 px phone). The Navigator's globe is not here: it has a design of its own later (S3), and `ThanosZr/semmy-flow-map` stays a reference of ideas only.

## 1. What was asked and how it is read
- **D412 (2), D414 (b):** the rail's colours become the **default** («Το καθένα με το δικό του απαλό χρώμα», D385); «Μονόχρωμα» stays a choice in Settings.
- **D412 (3):** the rail can be **dragged** and **docked at the top**, **sticky** while the content scrolls; dragged back, it is the left column again.
- **D412 (4):** **back and forward** buttons to the previous or next place: a tab, a view, or another DesMou window.
- **D415 (verbatim in `DESMOU_DECISIONS_07.md`):** the chat, the Discord-like places and the person's profile are **independent of the courses**: they can be shown **in a space of their own**, they **stay connected**, and **the current look stays as a choice**. Read as **three spaces**: «Μαθήματα» (study), «Κοινότητα» (community) and «Όλα μαζί» (today's look, everything in one rail and one sidebar).

## 2. The map of what exists (read from the code at `3bfa318`)
| Piece | Where | What it gives this design |
|---|---|---|
| The rail | `web/index.html` `aside>nav` (17 buttons since S1); symbols `web/shell.js` `SHELL_NAV_ICONS`; colours `html[data-rail=color]` in `web/social.css` | the buttons, their order and hidden ones (Settings, `workspace.menu`, `menu_hidden`, `menu_only`); one place to add a grip |
| The rail's colour | `desmou/core/settings.py` `workspace.rail` (`mono` default, `color`), `web/settings.js` | **a stored `mono` cannot be told from a choice**: every save writes every key (§5) |
| The sidebar | `aside` after the rail: the courses as a channel list (`#courses`), search, filters, the person's panel `#k-me` | the study space's sidebar, unchanged |
| The header | `body>header`: the mark, the tab strip, `#k-tools` (search, Navigator, Inbox), «⋮» | where ◀ ▶ and the space switch go |
| Views | `web/docking.js`: groups (left, right, bottom, the top strip, floating, windows), tabs, `dockFocus`, `dockActivate`, `dockOpen`, `dockMove`; kinds in `desmou/core/docking.py` `KINDS` | a «place» is a view in a group; every change of focus passes through these few functions |
| Windows | `web/windows.js`: a separate window is an auxiliary document of **the same page** (`/viewhost.html`); `windowsReveal(group)` brings it forward | back and forward across windows need no messages between processes |
| Inside a view | a course's tab (`shellCourseTab`, `web/shell.js`), a chat channel (`chat.current`, `chatSelect`), a conversation (`pmState.current`, `pmOpen`), a profile (`profile`, S1) | the places inside a view that history records |
| Narrow screens | `web/social.css` `@media (max-width:900px)`: the sidebar slides over (`k-side-open`) | where a phone's layout starts |
| Persistence | `/api/layout` (`desmou/core/docking.py`, v4), `/api/settings` | the space and the rail's place are settings; the history is **not** stored |

## 3. Spaces (D415)
**Three choices** in a switch at the left of the header, after ◀ ▶: **«Μαθήματα»**, **«Κοινότητα»**, **«Όλα μαζί»**. Alt+1, Alt+2, Alt+3, never while typing (Ctrl+1–3 belong to the browser's tabs). The choice is a setting (`workspace.space`, private, on this computer); a phone shows it as two tabs at the bottom (§7).

| | «Μαθήματα» | «Κοινότητα» | «Όλα μαζί» (today) |
|---|---|---|---|
| Rail | Planner, Documents · Editor, Organize, GitHub, Inbox, read cache, sync, **Forum, Discord** (D420 (2)) | What's new, Chat, private messages, Profile, Forum, Discord | all 17, as today |
| Sidebar | the courses (today's) | **people and places**: friends (avatar, ring when something is new), conversations, groups and places with their channels, the channels of the followed courses | the courses |
| Views shown | course, document, docs, editor, coursemap, organize, github, planner | chat, profile, feed, and the private area of the chat | all |
| Shared | Home, Help, What DesMou does, Navigator, Settings, search: in every space; **Forum and Discord in both spaces** (D420 (2)) | | |

- **Nothing is closed or moved when the space changes.** A space is a **filter** on the views: the other space's tabs stay open behind and come back as they were. The active tab of each group is remembered per space. Separate windows are outside the filter (a window keeps its view).
- **Connected:** a link that leads into the other space **switches to it** and says so for a moment («→ Κοινότητα»): a course's «# κανάλι», a post's course chip, «Μήνυμα» on a profile, a row of «Τι νέο», a result of search or of the Navigator. Back returns to the space it came from.
- **Home and «Τι νέο»** show both sides in every space (what is new in the courses and from friends).
- **«Όλα μαζί»** is today's look, unchanged, and it is the **default at the first start** until the owner says otherwise (§9, question 1).
- **The chat view in «Κοινότητα»:** its own Discord-like rail and channel list stay inside the view; the space's sidebar lists people and places, so a press there opens the chat at that place (a course channel, a group's channel, a conversation).

## 4. Back and forward (D412 (4))
- **Buttons ◀ ▶** at the left of the header; **Alt+← / Alt+→** (**⌘[ / ⌘]** on macOS, where ⌥← moves by word in a text field); the mouse's back and forward buttons (`auxclick`, buttons 3 and 4). Never while a text field has a selection or a modifier is held for something else.
- **A place** = `{space, kind, ref, course, tab, channel, conversation, window}`: a view of a kind with its reference (a course, a document, a profile), the tab inside a course, the chat's channel or conversation, and the window or group it is in.
- **Recorded** when the person goes somewhere: `dockActivate`, `dockOpen`, `dockMove` (when the moved view takes the focus), a course's tab, `chatSelect`, `pmOpen`, a profile opened, a space switched. **Not** when a view only refreshes, a poll redraws, or a view opens itself at start. The same place twice in a row is one entry. **At most 100.**
- **Going back** to a place: its view is activated; if it was closed it is **opened again** when it can be (a course, a profile, the chat, a conversation); otherwise (a document whose file is gone) it is **skipped**. A place in a separate window brings that window to the front (`windowsReveal`). A place in the other space switches the space.
- **A list:** a long press (or right click) on ◀ or ▶ lists the last 12 places, each with its symbol, its name and how long ago (the mockup's popover).
- **Not stored on disk:** the history lives in memory and in the page's session storage (a reload keeps it, a new start begins empty). Nothing of it is sent anywhere.

## 5. The rail: coloured by default, dragged, sticky at the top
- **The default becomes `color` (D414 (b)).** A value saved before S2 says `mono` whether the person chose it or not (every save writes every key). As with the Forum window in D249, **such a value moves once to `color`**, marked by a new key (`workspace.rail_chosen`, false until the person picks in Settings); after that, whatever is chosen stays. Settings keeps «Μονόχρωμα (όπως πριν)» and «Το καθένα με το δικό του απαλό χρώμα».
- **A grip** (⠿) at the rail's top. Dragged toward the top edge, a shadow shows where it lands; let go, the rail becomes a **horizontal bar under the header**, **sticky** while a view scrolls (`position: sticky` in the layout's column, so no view is covered). Dragged back to the left edge, it is the column again. Escape while dragging cancels.
- **Keyboard and touch:** the rail's ▾ menu gains «Μενού αριστερά / Μενού επάνω» (the same as dragging), and Settings ▸ Open views «Θέση του μενού». The place is a setting (`workspace.rail_place`: `left` default, `top`).
- **At the top**, the buttons keep their order, colours and hidden ones; their names show as tooltips; the bar scrolls sideways when it is too narrow. The sidebar (courses, or people and places) stays a column at the left: the space it frees is the rail's 62 px.
- **Ideas taken from `semmy-flow-map`** (its floating menu: fixed to the screen, a side switch, remembered placement): ideas, not code; no licence file there, and nothing is written to that repository.

## 6. Compatibility and what does not change
- No new view kind; the layout stays v4 (the space is a filter, not a field of the layout). Two new settings keys (`space`, `rail_place`) and one marker (`rail_chosen`), added through `ADDED` like every key since D249, so an older saved value stays valid.
- The public chat's protocol, the private scopes, the transports and `relay/` do not change. The history and the space are private and local.

## 7. On a phone (390 px)
Mobile first, as in S1: the space switch becomes **two tabs at the bottom** («Μαθήματα», «Κοινότητα») beside Home, search and the person; ◀ at the top left of a view, as a phone's own back. «Όλα μαζί» is offered in the ⋮ menu. The phone app itself is its own track (D412 (1), §9 of the people design).

## 8. Slices (each certified before the next; code needs the four CI workflows on the exact commit)
| Slice | What | Tests |
|---|---|---|
| **S2a** | the coloured rail by default (the one-time move), back and forward (buttons, keys, mouse, the list, windows, reopening), the rail dragged and docked at the top, sticky | unit: the settings' move and validation; JS contract: the history (record, coalesce, bound, skip, reopen), the keys not taken in text fields; e2e in Chromium, Firefox, WebKit (`tools/nav_history_e2e.py`: back and forward through courses, tabs, chat channels, a conversation, a profile, another window, a closed view reopened; the rail dragged to the top and back, sticky while scrolling, by keyboard too; light and dark; narrow) |
| **S2b** | the three spaces (D415): the switch, the filter of views, the rail and sidebar per space, people and places in the community sidebar, the links that cross spaces, the phone's two tabs | unit: the settings; JS contract: which kind belongs where, the filter keeps every view open; e2e (`tools/spaces_e2e.py`: switch and back, nothing closed, a course channel opens «Κοινότητα» at that channel, «Μήνυμα» on a profile, back returns to «Μαθήματα», «Όλα μαζί» as today, 390 px, dark, Greek) |
| S3 | the Navigator's globe | its own design |

## 9. Defaults proposed, and the owner's questions
**Built unless he says otherwise:** 1. The coloured rail by default, with the one-time move of §5. 2. The rail on the left by default; the top is a choice that is remembered. 3. Back and forward reopen a closed place when they can, and skip what cannot be reopened. 4. The history is not written to disk. 5. A space is a filter: nothing is closed or moved by switching. 6. S2a, then S2b, on the same branch, each with its own CI.

**His questions (the card of D419), answered (D420):**
1. **The space at the first start:** **«Όλα μαζί»**, today's look (as proposed).
2. **Forum and Discord:** **in both spaces** (not as proposed): they sit in the rail of «Μαθήματα» and of «Κοινότητα» (§3; the mockup's study rail has them too).
3. **The order:** **S2a, then S2b** (as proposed).
4. **Yes to this design and the mockup's look, with one change:** it is built **as working code in DesMou, as far as it can be**, not left as a mockup (22:17, «κάντο λειτουργικό στο μέτρο που μπορείς όχι σκέτο Mockup»); and he gives his word between the steps when asked (22:18, «αν θες ενδιάμεσα να δίνω έγκριση ρώτα με ή δείξε μου»).

## 10. As built, S2a (D422) · 09/12/2026
- **The rail coloured by default** (`desmou/core/settings.py`): `rail` defaults to `color`; a value saved before S2 (no `rail_chosen`) that says `mono` moves once to `color`, and `rail_chosen` (false, true once the person picks a colour in Settings) keeps a later choice, `mono` included. The page applies the colour unless it says `data-rail="mono"`; the server writes `data-rail="mono"` and `data-rail-place="top"` on the page's `<html>` from its first byte (as `data-intro` of D384), so the menu does not change when the settings arrive. Settings ▸ Open views offers the colour first, and «Θέση του μενού».
- **Back and forward** (`web/navhistory.js`, prefix `hist`): as §4, with these details. A place is recorded by `histNote()`, called from `dockOpen`, `dockActivate`, `dockMove`, `dockClose`, `dockShowView`, a course's tab, `chatSelect`, the chat's first channel, `pmEnter`/`pmLeave`, `pmOpen` and `pmgOpen`; it starts after the layout and the catalogue are in (`histBoot` in app.js). The same place twice is one entry; a change inside the same view **within 150 ms** (sooner than a person clicks twice: the chat opened from a course's «# κανάλι», then that channel) is the same step, and the chat's first channel completes its place. **Deviation from §4:** the keys work in a field that has only a caret (Alt+← / Alt+→ edit nothing there; the chat's composer takes the focus whenever a channel opens), and never in a field with a selection, as §4 says. A closed place opens again when it can (one-of-a-kind views, a course the catalogue knows, my profile or a friend's, a writing that still exists, a catalogue file still listed, an Inbox file still there); otherwise back and forward step over it. The list: a right click or a long press (450 ms) on ◀ or ▶, or ↓ on them, nearest first, 12 at most, with how long ago; a place that cannot be opened is shown and disabled. Session storage only (`desmou.nav.v1`); a separate window drops the copy the browser makes of it (`web/viewhost.js`).
- **The rail at the top**: a grip ⠿ at the rail's start (a `div` with the role of a button, not one of the rail's buttons, so the menu's order, hiding and Ctrl+K are unchanged); dragged near the top edge a dashed shadow says where it lands, let go there and the rail is a bar of 56 px fixed under the header, the layout leaving its height free; near the left edge, the column again; Escape cancels; Enter or Space on the grip switches; the rail's ▾ menu has «Μενού αριστερά» and «Μενού επάνω». At the top the buttons keep their order, colours and hidden ones, their tooltips open below them, and the bar scrolls sideways when narrow; on a phone the courses' drawer opens under the bar.
- **The logo of D421 in the same slice**: `tools/brand_mark.py` writes every file of the mark; `web/brand.js` puts `icon.svg` inline in the header and on the rail's home tile; the interaction is in `web/brand.css`.
- **Tests:** `tests/test_settings.py` (the move once, the choice kept, the place validated, the page's first byte), `tests/test_settings_js.js`, `tests/test_navhistory_js.js` (the list, stepping, the session copy, the keys, what opens again, where a drag lands, the wiring, no shared top-level name), `tests/test_brand_mark.py`, `tests/test_brand_js.js`, `tools/nav_history_e2e.py` (Chromium here; Firefox and WebKit in the CI), `tools/shell_e2e.py` (the mark inline, its pulse under the pointer, none with «reduce motion»).
