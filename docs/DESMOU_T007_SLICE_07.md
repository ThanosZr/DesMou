# DesMou T007 · slice 7: comments on images (28/11/2026)

Branch `lab-desmou-0.8.0-studio`, package 0.5.0, base `6c3539d` (T007 slice 6; checked live at the start of the chat with `git ls-remote` and the GitHub API: visibility `public`, `main` at `0f77d8c`, `lab-desmou-0.6.0-shell` / `lab-desmou-0.7.0-workspace` still at the old `9a802f4` / `d387ccf`, so the owner's two force pushes of D118 are still pending; push CI of `6c3539d` green). USER D132: the next piece is "Σχόλια σε εικόνες"; the force pushes stay with the owner; the Forum table is optional ("δεν είναι μαστ") and the old exams come first ("Μας ενδιαφέρουν κυρίως τα παλιά θέματα"). Design D133, Forum finding D134 (`DESMOU_DECISIONS_02.md`). Working mode D093; delivery pushed fast-forward from the session (D128); CI by the push (D129).

## 1. What was built

**Comments on images (D133).** Many old exam statements in the exam repository are scans (.gif, .jpg, .png), and pictures also arrive in the Inbox or are attached to a course. The image viewer now has the same comments panel as the PDF views:
- write a comment on the image ("Προσθήκη στην εικόνα", or Ctrl+Enter);
- **📍 Σημείο**, then a click on the image: the comment is pinned there; pins are numbered top to bottom and drawn over the image at that place, at any zoom (Fit, 100 %, ±);
- **⟳ Περιστροφή** turns the image together with its pins (they stay on their place of the image, their numbers stay upright), and a point chosen on a turned image is kept in the image's own frame, so it lands in the same place after turning back;
- edit ✎, delete ✕ with Undo; no page filter or page numbers (an image has one page);
- the course page shows "💬 n" on an exam image with comments; the Organize view lists PDFs and images with comments ("n σχόλια · εικόνα", Open);
- the **course folders** get `Σχόλια/<file>.md` for an image too, a single list with the points in percent; an exam image's comments follow the file when the person moves it to another course (D122), as for PDFs;
- the **search** finds them: "ψάξε markov στα σχόλιά μου" lists "σχόλιο σε εικόνα · <course>"; "Άνοιγμα" opens the image with the comment marked, also when its view was closed; "τα σχόλιά μου" lists images and PDFs;
- the image view moves to a separate window (⧉) with its comments, and a comment can be written there.

**Defect fixed on the way (slice 2).** A quarter-turned image was cut off at the top and left of its view, since the turn is around the image's centre and a view cannot scroll above its start. The turned image now gets room around it.

**Forum table (D134).** Searched public web results for the Forum's board addresses as asked: none found (only another school's forum); the Forum's pages themselves were not opened (robots.txt, R54/D092). Inventing board ids would give wrong links, so the reviewed default table stays empty; the per-course links work as before (your link, else your Forum search address with the course title).

## 2. Store

The same private Library records as the PDF comments (kind `annotation`, `desmou/core/annotations.py`), keyed by content: `img:<git blob>` for an exam image of the public snapshot, `img:<sha256>` for a private stored picture (Inbox / attachment). Every comment is on page 1; its point is in hundredths of a percent of the unrotated image (integers). A compiled document is never an image. Same routes `POST /api/annotations/{read,write,list}`, same limits and revision rule; the list carries `media` (`pdf` or `image`).

## 3. Scopes and security

| Asset / boundary | Threat | Control |
|---|---|---|
| Comments | Leaving the private scope | Local Library only; nothing exported or sent; course folders on the same computer (D123). |
| Record | A record pointing at another file, an image record with pages | The key must equal the reference's content key for the media (`key_of(ref, 'image')`); a document reference is refused for an image; page must be 1. Everything else as D127. |
| Comment text and pins in the page | Markup or style injection | Text nodes only; pins and the turn set through CSSOM (`element.style`), CSS rules by `data-rotate`; CSP `style-src 'self'` and `script-src 'self'` unchanged. |
| Forum | Reading a site that forbids it | Only a public search engine was queried; no Forum page was fetched; no guessed address entered the table. |

## 4. Checks run (local, Linux, Python 3.13, Node 22, Playwright 1.63 with Chromium 158 headless, TeX Live 2023/Debian)

- `python -m unittest discover -s tests`: **305 tests, OK (2 skipped)** (301 before; new: image keys and media, image records valid/invalid, image Markdown, image comments in the course folder beside a PDF of the same name, image record through the HTTP routes with page 2 refused, image comments in the search index with `media` and the organized name/course).
- JS: `test_annotations_js` 34 checks (+image keys, media of a key, `annUnrotate` round trip for 0/90/180/270 and modulo 360, image labels), `test_navigator_js` 178 (+5: image comment found and opened without a page, "τα σχόλιά μου" with images), the other contract tests unchanged and passing; `node --check` of every script.
- `tools.annotations_e2e` (extended, headless, synthetic, offline; a synthetic 400×300 PNG "scan" added to the seeded snapshot): **passed** — panel without page filter, a comment, a pinned comment at the clicked point (±2 %), the pin after a 90° turn at the expected place, its label turned back (computed transform `matrix(0, -1, 1, 0, …)`), a point chosen while turned stored in the image's frame (10 %, 20 %) and found there after turning back, "💬 3" on the row, the Organize overview, `Σχόλια/scan_2004.md` (no pages, both points), the Navigator search opening the closed image view with the comment marked, the view in a separate window with a fourth comment written there; then the PDF part as before.
- Other browser checks: `search_e2e` (image viewer in the Inbox and in a new window), `search_organized_e2e`, `navigator_e2e`, `browser_e2e`, `windows_e2e`, `inbox_e2e`, `coursemap_e2e`, `settings_e2e`, `doctools_e2e`, `docs_e2e`: passed.
- Screenshots of the panel at 0° and 90° checked by eye (pins on their places, numbers upright, the turned image fully visible).
- CI: by the push of the final HEAD (D129); run IDs in the handoff.
- Not run: Windows/macOS by hand, `aux_windows_e2e` locally (CI runs it), the window soak.

## 5. Limitations and open items

- Comments only: no drawing or highlighting on images or PDF pages.
- A pin is placed with the mouse; with the keyboard a comment is added without a point.
- Comments of an Inbox picture attached to no course have no course folder (as for PDFs).
- Ctrl+K does not search comments (slice 6 limit).
- The reviewed default Forum table stays empty (D134).
- The Windows soak `1x8` timeout of D130 (4) stays open (it passed on the last three runs).
