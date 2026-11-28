# DesMou T007 · slice 4: course map, organization of the exam files, course folders, ChatGPT, Forum mapping (28/11/2026)

Branch `lab-desmou-0.8.0-studio` (USER D118), package 0.5.0, base `7ed39bd` (tree `7a98f2b`; verified live with `git ls-remote` at 14:15 together with `main` at `0f77d8c`; `lab-desmou-0.7.0-workspace` and `lab-desmou-0.6.0-shell` were still at the old `d387ccf` / `9a802f4`, the two force pushes of the slice 3 handoff not yet done). USER choices D120; design D121–D124, D126; findings D125 (`DESMOU_DECISIONS_02.md`). Working mode D093: build, check that it works, deliver; detailed checks and CI later, per piece and per branch. CI PENDING (D079, allowance resets 1/12). Delivered as a Git bundle that the owner pushes (USER D120, D119 (5)).

The Exam Atlas (R008) and the Flow Map (R007) are functional references only: no code from them. Their public data were read from read-only clones for a local visual check (298 courses), never committed.

## 1. What was built

**Course map in the left panel (USER D111(b), D121).** The courses of the left panel, organized like the Exam Atlas:
- *Map* (default view): a grid of rows × semesters 1–9 with the number of courses in each cell, shaded by count and coloured by type (core, flow, humanities, other). Rows: Κ core, the ten flows Υ Λ Η Δ Τ Σ Ζ Ε Ο Ι, Φ physics, Μ mathematics, Ρ outside the flows, Α humanities, Γ foreign languages, ? without a category; only rows that have courses are shown. A cell selects its row and semester and lists the courses under the map, grouped by semester; the same cell again clears; Ctrl/⌘/Shift+click adds; a row letter or a semester number selects the whole row or column. One tab stop for the grid; the arrow keys, Home and End move; the focus stays on the cell after a redraw. While nothing is chosen the panel shows a hint and the favourites, not a long list.
- *Filters* as pills, like the Exam Atlas: year of study 1ο–5ο, type (core, flow, humanities, other), and ★ favourites, with exams or files, taught this year; the search box matches word prefixes of titles and codes in Greek, accent-free Greek or greeklish (the Navigator's skeleton). AND across groups, OR inside a group. "✕ Clear".
- *List* (secondary view): the list of slice 2 (R57 grouping and "Show" of ⚙ Settings) with the same pills plus semester and row pills. The choice map/list is a private setting, `course_list.view` (default `map`); a value saved before reads as `map`.
- *Large map* (⤢, view kind `coursemap`): the same grid with the course names in the cells, the flow names on the rows (from the Flow Map in the snapshot; the reviewed copy only as fallback), the same filters; a name opens the course. "άνοιξε τον χάρτη μαθημάτων" in the Navigator opens it.
- Each course button shows its row letter; its tooltip says the row, where the row came from (Flow Map, Exam Atlas, study guide), "identity not resolved" and "not taught this year".

Where a course's row comes from (`map_row`, `map_source` of the catalogue projection, `desmou/api/workspace.py`): the Flow Map category where it exists (semesters 6–9); else a single Exam Atlas flow letter (titles that the reconciliation could not tie to a guide code, marked "?"); else a single Exam Atlas category (Κορμός → Κ, Ανθρωπιστικό → Α, Λοιπό → ?); else the guide category of the core courses (required/choice → Κ, language → Γ); else ?. Nothing is guessed from a title. The projection also gives `atlas_category` and `atlas_flows`.

**Organization of the exam files (USER 14:52, D122).** The files of the exam repository stay read-only; each person can still:
- rename a file and place it under another course, year or period (ΚΑΝ/ΕΠΑΝ), with ✎ on the file (a form) or by **drag and drop**: a file row onto a course of the left panel (map selection or list), onto a name in the large map, or onto a year/period of the course page (the availability matrix or a group heading). A drop says "Moved: …" with **Undo** (9 s);
- see the course page's exam files grouped by year and period, with the person's names, "↪ from …", "renamed" and "the file changed in the repository since"; files moved away are listed under "Moved elsewhere by you" with "↺ Undo change";
- in the **Organize** view (new button and view kind `organize`): every change with its original path and state, "Remove all changes", and the **proposal for the repository**: `git mv` (and `mkdir -p` for a new course folder) commands that would apply the changes there, with "📋 Copy". Nothing is sent.

The changes are one private Library record (kind `organize`, `desmou/core/organize.py`): items `path blob name course_id year period`, keyed by the repository path, with the Git blob to recognise a changed file; null = unchanged; at most 5000 items; names valid on Windows, macOS and Linux (no separators, reserved characters or device names, not hidden). Written with the expected revision (409 on a stale one, read again and retried once). The interface applies them over the public snapshot; download and preview still use the repository path and blob.

**Course folders on the disk (USER 14:52 and the answer "και να ανοίγει κανείς και το path στα windows…", D123).** `<data root>/Μαθήματα/<N>ο εξάμηνο/<course>/`, opened in Explorer, Finder or the Linux file manager by "📁 Course folder" on the course page or "📁 Open the course folders" in Organize:
- `Θέματα/<year>/<period>/` the exam files that are in the local cache, with the person's names and places (a moved file goes to its new course, year and period);
- `Λύσεις/<solution>/` the files of each document of the course and `<title>.pdf`, its last compiled PDF;
- `Τα αρχεία μου/` the files attached to the course (Inbox, R56);
- `Σημειώσεις.md` the planner notes of the course;
- `Repo.md` what the repository has for the course: every file with year, period, whether it is on this computer, and the person's changes;
- `README.txt` (Greek and English) at the top.
They are copies made on request; the originals stay in DesMou. DesMou writes, updates and removes only files listed in its manifest (`.desmou-folders.json`, SHA-256 of what it wrote) and unchanged since: a file the person added or edited there is never deleted or replaced (reported as kept). One course is rebuilt alone without touching the others; a full rebuild also removes copies of courses that no longer have them.

**ChatGPT (USER 14:52, D124).** "🤖 ChatGPT" on every exam file opens three steps:
1. "📁 Open the folder with the file": the course folder is updated and the folder that holds this file's copy opens, so the file can be dragged into ChatGPT (or any other program); "↗ Open ChatGPT" opens https://chatgpt.com/ in the system browser (a fixed address, like the TeX install guides).
2. "📋 Copy the instructions" for *Convert to Markdown (no solution)* or *Solve, as a Markdown solution*: course, year, period and file name, one section per problem, DesMou's math (`$…$`, `$$…$$`), tables, `[illegible]` instead of guesses, Markdown only; the solution mode uses the structure Statement · Method · Solution of the solutions team and asks what a person should check.
3. Paste the answer and "Create the Markdown solution": a new private Markdown document of the course (outer ```markdown fences removed), its first line `> From ChatGPT (conversion|solution), not checked · date`, the exam file as its statement (📌), opened in the editor.
DesMou sends nothing to ChatGPT; the person drags the file and pastes the text, under ChatGPT's terms.

**Course ↔ Forum mapping (USER D111(c), D126).** The link of a course is the person's own link, else a reviewed default (only on the configured Forum host), else the Forum search address, else none; the Forum view says which ("(reviewed default)", "(Forum search)") and offers "Back to the default". The reviewed table is empty at this commit, because DesMou may not read the Forum (R54/D092) and nobody has given and reviewed the board addresses yet. Meanwhile many links can be pasted at once as lines "course | link" (title or code; from a table students share): the Forum view shows what matched, what matched no course and what is not a Forum link, and saves only on "Save n links"; "📋 Copy the mapping" gives the lines back. Nothing is fetched.

## 2. Scopes and security

| Asset / boundary | Threat | Control |
|---|---|---|
| Exam repository (R001) | A write or a claim of a change | Never written. Changes are a private record; the proposal is text copied on request. |
| Organization record | Invalid or oversized items, silent overwrite | Exact fields, repository path rules, Git blob, safe names, course id pattern, year 1900–2200, ΚΑΝ/ΕΠΑΝ, ≤ 5000 items, one item per path, an item must change something; expected revision (409); session + exact Origin; strict JSON ≤ 4 MiB. |
| Course folders on the disk | Writing outside the folder, through a link, over the person's files; huge copies | Every path below `<data root>/Μαθήματα`, each part a safe name, any link refused (checked component by component, also the base); atomic writes; only manifest files that are unchanged are replaced or removed; ≤ 20 000 files and 2 GiB per build; cached blobs verified by SHA-256 and Git hash when read. |
| Opening folders | Running something | The folder only, with the Inbox's opener (`os.startfile` on Windows, `open`, `xdg-open`); never a file. |
| Private material in the folders | Leaving the private scope | The folders are on the same computer, in the person's data root; nothing is uploaded; README says they are copies. |
| ChatGPT | Data sent without consent; unmarked AI text | DesMou sends nothing; https://chatgpt.com/ opens only from a fixed key in the system browser; the pasted text becomes a private document marked "From ChatGPT, not checked". |
| Pasted text | Cost, injection | ≤ 1 MiB UTF-8 as a Markdown document; the Markdown preview of slice 1 (no raw HTML). |
| Drag and drop | A drop changing another course by mistake | Only rows of exam files are draggable; targets are course buttons/names and year/period cells; Undo. |
| Forum mapping | Reading the Forum, links to other sites | Nothing fetched; pasted links accepted only as https on the configured Forum host; preview before saving; settings limits (≤ 500 links); defaults count only on that host. |

## 3. Checks run (local, Linux, Python 3.13, Node 22, Playwright Chromium headless, TeX Live 2023/Debian)

- `python -m unittest discover -s tests`: see the handoff for the final count. New: `tests/test_coursemap.py` (rows from the Flow Map, the Exam Atlas, the guide; nothing guessed), `tests/test_organize.py` (record validation, revisions, safe names, overlay, unique folders; a real build from the seeded snapshot: copies equal to the cached blob, rename and move to another course and year, the old copy removed, the person's file and an edited copy kept, one-course builds; documents, notes; the folder of a file; links refused and nothing written through them; HTTP routes incl. 409/400/403/404, the pasted solution and its statement, 413 above 1 MiB, ChatGPT opened through the recorder), `tests/test_settings.py` (view setting, upgrade of an older value).
- JS: `tests/test_coursemap_js.js` (rows = Python, filters, grid, selection, greeklish, labels; no HTML strings), `tests/test_organize_js.js` (overlay, items, names = Python's rule, the git mv proposal with quoting, subfolders, new folders and files gone, instructions, fences), `test_navigator_js` (the two new view cues), `test_web_globals_js` (two new scripts), the others unchanged; `node --check` of every script.
- `tools.coursemap_e2e` (new, headless, synthetic, offline): every step listed in its docstring passed (incl. the Forum mapping: 1 matched · 1 without a course · 1 not a Forum link, saved only on the click, copied back); cell → list 43–53 ms.
- `test_settings_js` (+7): link precedence (yours > reviewed default > search; a default on another host ignored), pasted lines by title/code/4-digit id/link first/accents, unknown and ambiguous lines, other hosts, the copied mapping read back.
- The browser checks that open courses from the left list now switch it to the list first (`list_view` in `tools/browser_e2e.py`) and find exam files as `.org-file` rows.
- Visual check with the real Flow Map and Exam Atlas texts (local only): 298 courses, rows as expected.
- Not run (D093): Windows/macOS (Explorer/Finder opening, Windows names in practice), drag and drop in separate windows, CI.

## 4. Limitations and open items

- The local search index and the Navigator still list exam files under their repository names and places; the course pages, the course map counts, discovery and the folders use the person's.
- Drag and drop works in the main window; in separate windows the ✎ form does the same.
- A file can be moved to a year/period that has no group yet only with the form.
- Comments on PDFs do not exist yet; `Σημειώσεις.md` holds the planner notes of the course. PDF annotations are a next piece.
- The course folders are copies made on request (a button), not kept in sync continuously; edits made there do not come back into DesMou.
- Dragging a file from DesMou's window straight into a browser tab is not offered; the folder is the route (any browser, any program).
- The reviewed default Forum table is empty: DesMou may not read the Forum (R54/D092), so its entries need the board addresses from a person and a review (D126); pasted lines work now.
