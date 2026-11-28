# DesMou T007 · slice 5: comments on PDF pages (28/11/2026)

Branch `lab-desmou-0.8.0-studio`, package 0.5.0, base `6468647` (T007 slice 4, pushed from this session at the user's request, D128; live `git ls-remote` check before and after; `main` `0f77d8c` unchanged; the 0.6/0.7 force pushes still pending, the session's attempt was refused by the environment). USER request of slice 4 (D120: "τα σχόλια που κάνει σε pdf" in the course folders); "προχωράμε" (D128). Design D127 (`DESMOU_DECISIONS_02.md`). Working mode D093. CI PENDING (D079).

## 1. What was built

**Comments in every PDF view** (exam files of the snapshot, private files of the Inbox/attachments, compiled PDFs of documents), in a panel beside the page (`web/annotations.js`, hooks in `web/pdf_viewer.js`):
- write a comment on the page shown ("Add to page N", or Ctrl+Enter);
- **📍 Point**, then a click on the page: the comment is pinned there; pins are numbered in reading order and drawn over the page at that place (they follow zoom, since they are placed in percentages of the page image); a pin brings its comment into view;
- the list shows this page or all pages ("All pages"); a page number goes to that page; ✎ edits, ✕ deletes with Undo;
- the course page shows "💬 n" on an exam file with comments; the Organize view lists every PDF with comments ("n comments · pages …", Open), and an exam file opens in the current snapshot when it is still there;
- the **course folders** get `Σχόλια/<file>.md`: the comments by page, with the point as percentages; a comment follows its exam file when the person moves the file to another course (D122).

**Store.** One private Library record per PDF (kind `annotation`, `desmou/core/annotations.py`), keyed by the content: `pdf:<git blob>` (exam file), `pdf:<sha256>` (private file), `pdfdoc:<document id>` (compiled PDF of a document, which changes with every compile). The value: the reference to open the PDF again, its name, its course, and at most 1000 comments `{id, page, x, y, text, created, updated}` (point in hundredths of a percent as integers, text ≤ 4000 characters). Routes `POST /api/annotations/{read,write,list}` (session + exact Origin, strict JSON ≤ 2 MiB, expected revision, 409 on a stale writer; value null deletes the PDF's record).

## 2. Scopes and security

| Asset / boundary | Threat | Control |
|---|---|---|
| Comments | Leaving the private scope | Local Library only; nothing exported or sent; the course folders are on the same computer (D123). |
| Record | Invalid or oversized values, silent overwrite, a record pointing at another file | Exact fields; the key must be the reference's content key; reference validated as a document reference (layout rules); ≤ 1000 comments, ≤ 4000 characters, no control characters but newline/tab; integer points 0–10000; expected revision. |
| Comment text in the page | Markup injection | Text nodes only; pins positioned through CSSOM percentages (CSP `style-src 'self'` unchanged). |
| Folder copy | Writing outside the folders, over the person's files | The rules of D123 (safe names, no links, manifest ownership). |

## 3. Checks run (local, Linux, Python 3.13, Node 22, Playwright Chromium headless)

- `python -m unittest discover -s tests`: see the handoff. New `tests/test_annotations.py`: keys, valid and invalid records (key/reference mismatch, points, floats, text, ids, limits), Markdown by page, store read/write/conflict/delete/summaries, the folder copy following a moved exam file, HTTP routes (200/409/400/403).
- JS: `tests/test_annotations_js.js` (keys = the Python rule, points, reading order, pin numbers, value, labels; no HTML strings), `test_web_globals_js` (new script).
- `tools.annotations_e2e` (new, headless, synthetic, offline, real local PDF renderer): **passed** — comment on page 1, a pinned comment whose pin lands on the clicked point (±2 %), pinned first in the list, edit, delete and Undo, all pages, "💬 2" on the file row, the Organize overview, `Σχόλια/alpha.md` in the course folder, the comments after a new page load.
- The PDF browser checks (`browser_e2e`, `windows_e2e`, `docs_e2e`) and `coursemap_e2e`, `doctools_e2e`: see the handoff.
- Not run (D093): Windows/macOS, CI.

## 4. Limitations

- Comments only, no drawing or highlighting on the page; images (non-PDF files) have no comments yet.
- A compiled document's comments are kept by document, so after a recompile with other page breaks a pin can point at the wrong place.
- A pin is placed with the mouse; with the keyboard a comment is added to the page without a point.
- Comments of a private file or document go to the course folder of its recorded course (an Inbox file attached to no course has none).
