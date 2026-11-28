# DesMou T007 · slice 6: search and Navigator with your names and places, PDF comments in the search; CI again (28/11/2026)

Branch `lab-desmou-0.8.0-studio`, package 0.5.0, base `9aef3d2` (T007 slice 5; checked live with `git ls-remote` at the start of the chat together with `main` at `0f77d8c`; `lab-desmou-0.6.0-shell` and `lab-desmou-0.7.0-workspace` still at the old `9a802f4` / `d387ccf`, the owner's two force pushes of D118 still pending). USER D129: the repository is public, CI again; the next piece chosen: "Αναζήτηση / Navigator" (slice 5 handoff, item 3: the search index and the Navigator with the person's names and places of exam files, D122). Findings of the first CI run D130, design D131 (`DESMOU_DECISIONS_02.md`). Working mode D093; deliveries pushed fast-forward from the session (D128).

## 1. What was built

**The search finds exam files under your names and in your places (D131).** Since slice 4 a person can rename an exam file and move it to another course, year or period (a private record; the exam repository is never written). The course pages, the course map, the course folders and Ctrl+K already showed the person's names; the local search index and the Navigator now do too:
- the file is listed under the name you gave it, at your course, year and period ("Γραμμική Άλγεβρα · ΕΠΑΝ · 2025"); the repository folder is shown only for a file still in its repository place;
- its repository name still finds it ("ψάξε alpha" finds "Σήματα Φεβρουάριος λυμένα.pdf"), and the course words find it at its new course, no longer at the old one;
- the result says what you changed: "δικό σου όνομα (στο αποθετήριο: alpha.pdf)", "το μετακίνησες από «…»", "δικό σου έτος/περίοδος (στο αποθετήριο: 2024 · ΚΑΝ)", and "το αρχείο άλλαξε στο αποθετήριο από τότε" when the repository file changed since;
- "Εμφάνιση στο μάθημα" opens the course at the file's year and period with the file's row focused (Preview and ⧉ as before);
- a change is followed at the next search without reading the catalogue again: only the files whose item changed are indexed again (OPT-037).

**Your comments on PDF pages are searched (D131).** Every comment written beside a PDF page (slice 5) is a private item of the index: "ψάξε συνέλιξη στα σχόλιά μου" lists the comment with the PDF's name (an exam file under your name), "σελίδα 2", the course and the matching words; "Άνοιγμα στη σελίδα 2" opens the PDF at that page with the comment marked and focused, also when the PDF view is already open on another page.

**Navigator.**
- "τι μετονόμασα;", "ποια αρχεία μετακίνησα στη γραμμική άλγεβρα", "what did I rename?", greeklish "ti metonomasa": the exam files you renamed or moved (also by the course they came from), with "Εμφάνιση στο μάθημα" and "Άνοιγμα Οργάνωσης (αλλαγές και πρόταση git mv)";
- "τα σχόλιά μου", "σχόλια σήματα", "my comments": the PDFs with comments (number of comments, pages), each opened at its first commented page;
- the files of a course ("αρχεία γραμμικής άλγεβρας") under your names, with what changed.

**Ctrl+K kept the repository names after a change (slice 4 defect, fixed).** Its index was cached per snapshot and revision; the organization changes the files of the same snapshot in place, so the new names appeared only after a reload. The index is now keyed also by a counter the organization raises, and a renamed file is still found by its repository name.

**CI again (USER D129, D130).** The repository is public, so GitHub-hosted runners cost nothing: Foundation, Portable WASM and Desktop browser run on every push to a `lab-desmou-*` branch (and by hand), a newer push cancelling the older run; memory attribution, the catalogue replay and the live public sync stay manual. The first run (on slice 5, `9aef3d2`) found four things, three fixed here:
1. Windows: an Inbox PDF had no preview (the Inbox listing's `st_ino` is 0 on Windows, so a hashed file was never found again by its SHA-256): fixed in `desmou/api/inbox.py`.
2. Windows: three course-folder tests compared `\` and `/` paths: test-only fix.
3. Desktop browser: the browser checks waited with Playwright's `wait_for_function`, which in the CI's Playwright 1.51 uses `eval` in the page after the first check, refused by DesMou's CSP: `tools/e2e_wait.wait_js` asks the page from Python instead (all 18 waits); the app's CSP is unchanged.
4. OPEN: the Windows window soak (OPT-030) timed out once in the `1x8` cell ("reference view rendered"); the other cells and platforms passed. Re-checked on the next run.

## 2. Scopes and security

| Asset / boundary | Threat | Control |
|---|---|---|
| Organization record in the index | Private names mixed into public data, invalid items | In the in-memory index only (never on disk); results go only to the session's window; the record is validated with `desmou.core.organize.validate`, an invalid or unreadable record counts as none; a course id not in the catalogue is not applied. |
| Comment text in the index | Leaving the private scope | Private scope, counted in the 32 MiB private text bound; records validated with `desmou.core.annotations.validate`; deleted comments leave the index and the vocabulary. |
| Opening a comment | Opening another file | The stored PDF reference of the comment's record (the key equals its content key, D127); an exam file is opened in the current snapshot only when the same blob is there (`annOpen`). |
| Browser checks | Weakening the CSP to make tests pass | Not done: the waits changed, the page's `script-src 'self'` stays. |
| Public repository | Private material published | Privacy gate on the staged files of every commit and on all tracked files; audit of every branch tip at the visibility change (D129: 0 rejected). |

## 3. Checks run (local, Linux, Python 3.13, Node 22, Playwright 1.63 Chromium headless, TeX Live 2023/Debian)

- `python -m unittest discover -s tests`: see the handoff for the final count. New `tests/test_search_organized.py`: the pure rule = the interface rule; renamed file found by both names (greeklish too), no snippet of a file name; moved file at its new place, not at the old one; a change re-indexes one item without reading the catalogue again; an invalid or unreadable record and no reader; comments as private items with their page, under the file's organized name and course, edits and deletes followed; invalid comment records skipped; the server's index uses the record; a measurement (OPT-037). `tests/test_search.py`: the artifact reference now has `id`, `year`, `period`.
- JS: `test_navigator_js` 173 checks (+23: results with the person's names and what changed, "Εμφάνιση στο μάθημα" at the file's year/period, comments searched and opened at the page, `organized` and `comments_mine` in Greek, greeklish and English, `navDocItem` names), `test_discovery_js` (index follows the organization stamp, repository name still found), the others unchanged; `node --check` of every script.
- `tools.search_organized_e2e` (new, headless, synthetic, offline, real local PDF renderer): **passed** — Ctrl+K before/after a rename and move (new name at once, repository name still found), the Navigator search (name, place, what changed), "Εμφάνιση στο μάθημα" (course at 2025 · ΕΠΑΝ, row focused), "τι μετονόμασα;", a comment on page 2 found "… στα σχόλιά μου" and opened at page 2 marked with the view open on page 1, "τα σχόλιά μου" opening a closed PDF at page 2; no page errors, no foreign requests.
- The browser checks after the `wait_js` change: `navigator_e2e`, `annotations_e2e`, `search_e2e`, `settings_e2e`, `coursemap_e2e`, `browser_e2e`, `doctools_e2e`, `docs_e2e`, `inbox_e2e`, `windows_e2e`: passed.
- CI on the final HEAD: by the push itself (D129); run IDs in the handoff.
- Not run: Windows/macOS by hand (the Windows Inbox fix is checked by the Windows Foundation job), the window soak locally.

## 4. Limitations and open items

- The Ctrl+K dialog and the Navigator search the same names, but Ctrl+K does not search comments (it covers the public catalogue and guides only).
- A comment on a compiled document's PDF is listed under the document's PDF name; after a recompile with other page breaks its page may point elsewhere (slice 5 limit).
- The reviewed default Forum table is still empty until the board list is given (D126).
- Comments on images (non-PDF files) do not exist yet.
- The Windows soak `1x8` timeout of D130 (4) is open until the next runs show whether it repeats.
