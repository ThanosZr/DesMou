# DesMou · The engine and the boxes that call it · image → equation from anywhere · plan (D370)

Written 06/12/2026, 23:53–00:30, on the owner's message of the evening (verbatim in D370). Status: **I1, I2, I3, I4 and I5 BUILT (I3: D386, 07/12/2026, and D395, 08/12/2026; I4: D396, 08/12/2026; I5: D397, 08/12/2026)**: the piece `web/imgtex.js`, the box «Εικόνα → εξίσωση», the builder, the Markdown and LaTeX sources (a dropped or pasted picture asks «as a figure» or «as an equation»; a Markdown figure is `![](figures/…)`, drawn in the preview, in `lysi/` with a submission), the Inbox's «read as an equation» and the PDF view call it. **I4 (D396)**: where the box opens (floating beside the page by default, a tab, a window of its own) and what follows a reading (show only, or also insert) are settings. **I5 (D397)**: pictures on a PDF page (the `image` kind of the private drawings record, the file in the private store by SHA-256; move, resize, delete, undo; drop and paste) and «📄 Εξαγωγή PDF», a new PDF with the drawings and the pictures; **the exported pages are pictures (one JPEG per page), so their text is not selectable; a vector-preserving export needs a new operation in the sandboxed worker and is not done**. **G1 (submitting through a fork, the second half of the owner's request) is built against the fake GitHub in D389** (the real run on the sandbox is still to come). The text below is the plan as approved; D386 lists what changed while building it. Earlier status: **PLAN, nothing of it is built** except the pieces named in «What exists today». Git is authoritative: `docs/DESMOU_DECISIONS_06.md` D370, `docs/DESMOU_NEXT_STEPS.md` line 4 and the table of Track A.

## 1. The rule (the owner's: «έχουμε το engine και διάφορα boxes που το καλούν· το engine έχει πολλά κομμάτια»)

- **The engine** is the program: the Python side (`desmou/`) and the pure functions of the page that several screens share. It has many **pieces**, each with one job and one contract, each testable without a screen.
- **A box** is a small panel (a docked view, a floating panel, or a window of its own: D307) that **calls pieces** and shows their result. A box owns no logic and no data except what it is showing; a second box can call the same piece and must get the same answer.
- **So a capability is built once, as a piece, and reached from as many boxes as make sense**; a feature that exists in one box only (as image → LaTeX does today) is a defect of the plan, not of the engine.
- A box never reaches around a piece (no second copy of the preprocessing, no private route), and a piece never knows which box called it.
- The existing rules stay: offline-first, nothing downloaded by itself, nothing sent anywhere without a visible step, the answer of a model is never claimed correct and never inserted by itself, one recognition at a time.

## 2. What exists today (read in the code of `lab-desmou-0.24.0`, 06/12/2026)

| Piece (engine) | Where | Called today by (boxes) |
|---|---|---|
| **Formula recognizer**: Pix2Text-MFR (ONNX, no PyTorch), optional, installed with one button together with its runtime; `GET /api/ocr-model`, `POST …/install`, `POST …/recognize` (**the model's pixels**: RGB bytes 384 × 384, base64); one at a time (429 when busy); unloaded after 10 idle minutes; `DESMOU_OCR_FAKE_MODEL=1` adds a MOCK model for tests | `desmou/ocr_model.py`, `desmou/api/ocr_http.py`, `desmou/model_runtime.py` | **one box only**: the PDF view's mode «∑ Image → LaTeX» (`web/pdftools.js`: draw a box on the page; the *page* crops it, resizes it to the model's input and sends the pixels) |
| **Image → pixels for the model** (crop, white background, resize, RGB, base64) | `ocrPixels()` inside `web/pdftools.js` | the same one box; **it lives inside that box**, so nothing else can feed the recognizer |
| **Equation builder** (blocks, symbols, a preview) and its «from an image» route, which is only the hand-off to ChatGPT (copy the instructions, open ChatGPT, paste the answer: D144) | `web/doctools.js` | the editor |
| **Image dropped on a LaTeX source** → saved as a figure (`docsAddImage`) | `web/docs.js` | the LaTeX editor only; **the Markdown editor takes no image** |
| **Files dropped anywhere in the window** → the Inbox | `web/inbox.js` | every window |
| **Page raster, page text, compile, ink (highlighter, pen, text, eraser)** | `desmou/api/pdf_*`, `desmou/api/ink.py`, `web/pdftools.js` | the PDF view |
| **Published solutions of other people** (D401): the sandbox's tree read without a sign-in and parsed to exams and solutions (`desmou/workflow/published.py`, `Client.listing`, `WorkflowAPI.published`), a PDF fetched by its blob id, checked and kept in a bounded **public** cache (`desmou/api/community.py`, `<root>/community/files/<sha256>`, never the private store), served to the viewer by `pdf_http.pdf_bytes`, asked before the private store since D404 (the same bytes either way: both by SHA-256); at most 10 MiB, the size of a submission (D404), a larger file opened on GitHub's page | `desmou/api/workflow.py`, `web/workflow.js` | the GitHub view's card «Δημοσιευμένες λύσεις» (opens a `{file, name}` reference in the PDF view) |
| **Solutions as documents** (Markdown/LaTeX, the caret, insertion `docsInsert`) | `desmou/documents`, `web/docs.js` | the editor, the Inbox, the PDF view («new solution beside this PDF») |

**Why the owner does not see «drag an image somewhere and read an equation»:** the recognizer is reachable only through a mode button inside a PDF view, and only on a rendered page; there is no place to drop or paste a picture, no way to read a picture that is not a PDF page (a screenshot, a photo of a problem, an image from the Inbox), and the equation builder offers the ChatGPT route only. He asked for it on 05/12 (D262, 14:50: «στον pdf editor δεν είδα κάπου θέση να σέρνω εικόνες και να μπορώ να σαρώσω εκτός του pdf κάτι για εξίσωση»), it was planned as slice **S1** (D264) and widened by D307 (17:03: small panels, dragged out into their own window), and again on 06/12 at 23:53. **It was never built**: the later rounds (the shell, the chat, the feed, the Navigator, the older screens) went to the owner's other queues.

## 3. The design

### 3.1 One new piece, shared: image → model pixels (browser side, no new dependency)

`web/imgtex.js` (new): `imgtexPixels(source, rect?)` takes **any image the page can hold** (a `File`/`Blob` from a drop, a paste or a file chooser; an `<img>` or a canvas such as the PDF page's raster) and an optional crop rectangle, and returns what `/api/ocr-model/recognize` expects (the same function as `ocrPixels` today, moved out of `pdftools.js`; `pdftools.js` then calls it, with the same result: no change of behaviour for the PDF box). `imgtexRead(source, rect?)` wraps the whole call: model state, the install button, busy (429), errors, and returns `{latex}` or a named failure.
**Why in the page and not in the engine:** the engine would need an image decoder (Pillow or similar: a new dependency, to be justified and measured: «no heavyweight dependency without justification»), and decoding untrusted images in the browser keeps that risk in the browser's sandbox. The engine's route stays as it is.

### 3.2 One box: «Image → equation» (a docked view kind, `imgtex`)

- **Takes a picture four ways:** drop a file on it (several: a queue, one at a time), paste (Ctrl+V / ⌘V) an image from the clipboard (a screenshot), choose a file, or **«from the page»** (the PDF view's box, as today, now feeding this box's result area).
- **Crop:** the picture is shown and a box is dragged on it (the same gesture as on a PDF page); no box = the whole picture.
- **Result:** the LaTeX in an editable text area with the **rendered preview of the equation builder** next to it («to check; the model can make mistakes»), then: copy; **insert into the open solution** at the caret (`$$…$$` in Markdown, `\[…\]` in LaTeX, as now); **send to the equation builder**; **put on the PDF page** as a text mark (`ink` kind `text`, which exists).
- **Not installed:** the one install button as today (size said first), and the ChatGPT route (D144) as the fallback, unchanged.
- **The screenshot key of the person's system is named** (Windows: Win+Shift+S; macOS: ⌘⌃⇧4 copies the region to the clipboard; Linux: depends on the desktop, said as such), so «paste» is learnable.
- **Where it lives (D307):** it is a docked view kind, so the person can keep it as a tab, float it, or drag it out into its own window beside the PDF; a **setting** decides where it opens (default: floating beside the page) and what happens after a reading (default: show, never insert by itself).

### 3.3 Entry points (all call §3.1; none has its own copy)

1. **The equation builder:** paste/drop an image on it → the same reading, the result goes into its code box.
2. **The editor's source (Markdown and LaTeX):** dropping an image asks one small question, «as a figure» (the LaTeX behaviour today, now also for Markdown: image saved beside the document, `![](…)`, travelling with a submission in `lysi/`: D264 S1) or «read it as an equation»; pasting an image does the same.
3. **The PDF view's toolbar** (the existing mode button) and its box → the box of §3.2.
4. **Ctrl+K** («image to equation») and the Help/«What DesMou does» entries (they already name `∑ Image → LaTeX`).
5. **The Inbox:** an image entry gets «read as an equation» next to its other choices.
6. A drop overlay: a dropped image on the box or on an editor is taken there (the document-level Inbox import already yields to a target that stops the event, as the LaTeX source does today).

### 3.4 What this plan does *not* include (stated, not hidden)

- **Images on a PDF page** (S2: a new `image` kind in the private ink record, move/resize/delete, export of a new PDF with them) is its own slice after this one; until then the result can go to the page only as text.
- **Accuracy is not claimed.** D144/OPT-042 measured size only; the `ocr-model` workflow pins and measures the model. Handwriting, photos at an angle and long multi-line equations are **not promised**: what the model does on them is measured on synthetic samples first and written in `DESMOU_OPTIMIZATION*.md` with the method, or not said.
- No new network access, no cloud OCR, no new dependency: the real model is exercised only where it can be installed (CI's `ocr-model` workflow; the working session cannot reach Hugging Face), everything else with the MOCK model, **and the tests say which one they ran**.

## 4. Slices (each certified before the next; code needs all four CI workflows on the exact commit)

| Slice | What | Tests |
|---|---|---|
| **I1** | `web/imgtex.js` (`imgtexPixels`, `imgtexRead`), `pdftools.js` calls it (no change of behaviour) | JS contract on a fake canvas (the same pixels as `ocrPixels` for the same crop: byte-for-byte), the PDF box e2e as before |
| **I2** | the box (`imgtex` view kind): drop, paste, choose, crop, result with preview, copy / insert / to the builder, install and fallback, the setting | e2e with the MOCK model on the three engines: a dropped PNG, a pasted image (a synthetic clipboard event with a file), the queue, busy, not installed, insertion at the caret of a Markdown and of a LaTeX solution; no foreign request, no error |
| **I3** | the entry points of §3.3 (builder, editor source with the figure/equation choice and the Markdown figure, Inbox, Ctrl+K, Help) | e2e per entry; unit for the Markdown figure's storage and its travel in `lysi/` |
| **I4** | floating panel, dock, own window (D307) and the settings of §3.2 | the docking/windows e2e extended; settings unit + JS |
| **I5** (S2) | images on a PDF page, export of a new PDF | as D264. **BUILT, D397** (the export flattens each page to a picture; see the decision) |

## 5. Decisions proposed, open to the owner (nothing waits on them: the defaults below are the ones I would build)

1. **A dropped image anywhere in the window:** keep going to the Inbox (today), with the box and the editors taking it first when it is dropped on them [proposed]; or make the box the default target.
2. **Where the box opens:** floating beside the page [proposed]; docked tab; own window.
3. **After a reading:** show only [proposed]; or copy at once; or insert at the caret (the model can be wrong, so not the default).
4. **Order:** this is placed **before** the more «live» home graphic, because it is a requested function that was never built (the graphic is cosmetic); the owner may swap them.
