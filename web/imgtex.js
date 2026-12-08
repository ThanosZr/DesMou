'use strict';
// Image → equation from anywhere (USER D262 05/12 14:50, D264 S1, D307, D370; built in D386, owner 07/12/2026 22:15 «θα φτιάξουμε επιτέλους όσα ζήτησα με τα ocr
// εξισώσεις drag and drop»). The engine/boxes rule of D370: ONE piece, here, turns any picture the page can hold (a dropped or pasted file, a chosen file, the PDF
// page's raster) into what the local recognizer reads (desmou/ocr_model.py: RGB 384 × 384, base64), and every box calls it: the box «Εικόνα → εξίσωση» (a docked
// view kind, `imgtex`), the equation builder (web/doctools.js), the editor's source (web/docs.js) and the PDF view's ∑ mode (web/pdftools.js). Decoding happens in
// the browser (createImageBitmap), so the engine needs no image library. The model's answer is shown to be checked and is never inserted by itself.

const IMGTEX_LIMIT = { bytes: 16 * 1024 * 1024, queue: 12, side: 12000 };
const IMGTEX_TYPES = ['image/png', 'image/jpeg', 'image/webp', 'image/gif', 'image/bmp'];
const imgtexWords = {
  en: {
    title: 'Image → equation', intro: 'Drop a picture of an equation here, paste a screenshot, or choose a file. Drag a box on it to read only a part.',
    drop: 'Drop a picture here, or paste it', choose: 'Choose a picture…', paste: 'Screenshot to the clipboard: {key}, then Ctrl+V here.',
    read: 'Read the selection', readAll: 'Read the whole picture', reading: 'Reading…', result: 'LaTeX (check it: the model can make mistakes)', preview: 'Preview',
    copy: 'Copy', copied: 'Copied.', copyFailed: 'Could not copy.', insert: 'Insert into the open solution', inserted: 'Inserted at the caret of the solution.',
    noEditor: 'Open a solution first (Documents), then insert.', toBuilder: 'To the equation builder', sentBuilder: 'In the builder of the open solution.',
    queue: 'Pictures waiting: {n}', next: 'Next picture', remove: 'Remove', clear: 'Clear',
    notImage: 'Not a picture DesMou can read (PNG, JPEG, WebP, GIF, BMP, up to 16 MB).', tooMany: 'At most {n} pictures at a time.',
    decodeFailed: 'The picture could not be opened.', busy: 'Another formula is being read; try again in a moment.', error: 'The formula could not be read.',
    install: 'Install image → LaTeX ({mb} MB: the runtime and the model, each file checked)', installing: 'Installing… {p}%',
    installFailed: 'The installation did not finish ({e}). Press the button again.', notYet: 'The image → LaTeX model is not available in this version yet. Meanwhile the equation builder can take the picture through ChatGPT (📷 From an image).',
    fake: 'Test model (MOCK): its answer is not a reading.', selection: 'Selection: {w} × {h} px', whole: 'The whole picture ({w} × {h} px)',
    noKatex: 'The preview of formulas needs KaTeX: install it from a Markdown solution’s preview (one button).', previewErr: 'The preview cannot draw this LaTeX: check it.', asEquation: 'Read it as an equation instead', keyWin: 'Win+Shift+S', keyMac: '⌘ Control Shift 4', keyLinux: 'Shift+Print Screen (it depends on the desktop)'
  },
  el: {
    title: 'Εικόνα → εξίσωση', intro: 'Σύρε εδώ μια εικόνα με εξίσωση, επικόλλησε ένα στιγμιότυπο ή διάλεξε αρχείο. Σύρε ένα πλαίσιο πάνω της για να διαβαστεί μόνο ένα κομμάτι.',
    drop: 'Σύρε εδώ μια εικόνα ή επικόλλησέ την', choose: 'Επιλογή εικόνας…', paste: 'Στιγμιότυπο στο πρόχειρο: {key}, μετά Ctrl+V εδώ.',
    read: 'Ανάγνωση της επιλογής', readAll: 'Ανάγνωση όλης της εικόνας', reading: 'Ανάγνωση…', result: 'LaTeX (έλεγξέ το: το μοντέλο μπορεί να κάνει λάθος)', preview: 'Προεπισκόπηση',
    copy: 'Αντιγραφή', copied: 'Αντιγράφηκε.', copyFailed: 'Δεν έγινε αντιγραφή.', insert: 'Εισαγωγή στην ανοιχτή λύση', inserted: 'Μπήκε στη θέση του κέρσορα της λύσης.',
    noEditor: 'Άνοιξε πρώτα μια λύση (Έγγραφα) και μετά κάνε εισαγωγή.', toBuilder: 'Στον builder εξισώσεων', sentBuilder: 'Στον builder της ανοιχτής λύσης.',
    queue: 'Εικόνες σε αναμονή: {n}', next: 'Επόμενη εικόνα', remove: 'Αφαίρεση', clear: 'Καθαρισμός',
    notImage: 'Δεν είναι εικόνα που διαβάζει το DesMou (PNG, JPEG, WebP, GIF, BMP, ως 16 MB).', tooMany: 'Το πολύ {n} εικόνες κάθε φορά.',
    decodeFailed: 'Η εικόνα δεν άνοιξε.', busy: 'Διαβάζεται ήδη άλλος τύπος· δοκίμασε ξανά σε λίγο.', error: 'Ο τύπος δεν διαβάστηκε.',
    install: 'Εγκατάσταση εικόνας → LaTeX ({mb} MB: runtime και μοντέλο, κάθε αρχείο ελεγμένο)', installing: 'Εγκατάσταση… {p}%',
    installFailed: 'Η εγκατάσταση δεν ολοκληρώθηκε ({e}). Πάτα ξανά το κουμπί.', notYet: 'Το μοντέλο εικόνας → LaTeX δεν είναι ακόμη διαθέσιμο σε αυτή την έκδοση. Ως τότε ο builder εξισώσεων παίρνει την εικόνα μέσω ChatGPT (📷 Από εικόνα).',
    fake: 'Δοκιμαστικό μοντέλο (MOCK): η απάντησή του δεν είναι ανάγνωση.', selection: 'Επιλογή: {w} × {h} px', whole: 'Όλη η εικόνα ({w} × {h} px)',
    noKatex: 'Η προεπισκόπηση τύπων θέλει το KaTeX: εγκαθίσταται από την προεπισκόπηση μιας λύσης Markdown (ένα κουμπί).', previewErr: 'Η προεπισκόπηση δεν σχεδιάζει αυτό το LaTeX: έλεγξέ το.', asEquation: 'Διάβασέ την ως εξίσωση', keyWin: 'Win+Shift+S', keyMac: '⌘ Control Shift 4', keyLinux: 'Shift+Print Screen (εξαρτάται από το περιβάλλον)'
  }
};
function itw(key, vars) {
  let s = (imgtexWords[typeof lang === 'string' && lang === 'el' ? 'el' : 'en'] || imgtexWords.en)[key] || key;
  for (const [k, v] of Object.entries(vars || {})) s = s.split('{' + k + '}').join(String(v));
  return s;
}

// -------------------------------------------------------------------------------- the piece
// The model's input from a picture: the rectangle {x, y, w, h} in the picture's own pixels (none: the whole picture) drawn on a white square of `size`,
// then its RGB bytes in base64. The same arithmetic as the PDF box had (`ocrPixels`, D243), so a page reads the same as before (tests/test_imgtex_js.js).
function imgtexPixels(image, rect, size, doc) {
  const W = image.naturalWidth || image.width, H = image.naturalHeight || image.height, S = size || 384;
  const r = rect || { x: 0, y: 0, w: W, h: H };
  if (!(r.w >= 4 && r.h >= 4)) return null;
  const canvas = (doc || document).createElement('canvas'); canvas.width = canvas.height = S;
  const c = canvas.getContext('2d');
  c.fillStyle = '#fff'; c.fillRect(0, 0, S, S); c.imageSmoothingEnabled = true; c.drawImage(image, r.x, r.y, r.w, r.h, 0, 0, S, S);
  const rgba = c.getImageData(0, 0, S, S).data, rgb = new Uint8Array(S * S * 3);
  for (let i = 0, j = 0; i < rgba.length; i += 4, j += 3) { rgb[j] = rgba[i]; rgb[j + 1] = rgba[i + 1]; rgb[j + 2] = rgba[i + 2]; }
  let bin = ''; for (let i = 0; i < rgb.length; i += 32768) bin += String.fromCharCode(...rgb.subarray(i, i + 32768));
  return btoa(bin);
}
// The picture files of a drop or a paste (DataTransfer), each checked by type and size; the rest named for a message.
function imgtexFiles(transfer) {
  const out = { files: [], refused: 0 };
  const items = [...(transfer?.files || [])];
  if (!items.length) for (const it of [...(transfer?.items || [])]) if (it.kind === 'file') { const f = it.getAsFile(); if (f) items.push(f); }
  for (const f of items) { if (IMGTEX_TYPES.includes(f.type) && f.size > 0 && f.size <= IMGTEX_LIMIT.bytes) out.files.push(f); else out.refused++; }
  return out;
}
function imgtexHasFiles(e) { return [...(e.dataTransfer?.types || [])].includes('Files'); }
// The system's key for a screenshot of a region to the clipboard, so «paste» can be learnt (D264 S1).
function imgtexScreenshotKey(platform) {
  const p = String(platform ?? (navigator.userAgentData?.platform || navigator.platform || '')).toLowerCase();
  return itw(p.includes('win') ? 'keyWin' : p.includes('mac') ? 'keyMac' : 'keyLinux');
}
async function imgtexDecode(file) {
  const image = await createImageBitmap(file);
  if (image.width > IMGTEX_LIMIT.side || image.height > IMGTEX_LIMIT.side) { image.close?.(); throw Error('too large'); }
  return image;
}
let imgtexModelState = null, imgtexBusy = false;
async function imgtexModel(fresh) { if (fresh || !imgtexModelState) imgtexModelState = await api('/api/ocr-model'); return imgtexModelState; }
function imgtexReady(st) { return !!(st && st.installed && !st.runtime_missing?.length); }
// One reading: {latex} or throws {status} (429 busy; 409 not installed; other: an error). One at a time (the engine refuses a second with 429 anyway).
async function imgtexRecognize(image, rect, doc) {
  const st = await imgtexModel();
  if (!imgtexReady(st)) { const e = Error('not installed'); e.status = 409; throw e; }
  const size = st.size || 384, pixels = imgtexPixels(image, rect, size, doc);
  if (!pixels) { const e = Error('empty'); e.status = 400; throw e; }
  if (imgtexBusy) { const e = Error('busy'); e.status = 429; throw e; }
  imgtexBusy = true;
  try { return await api('/api/ocr-model/recognize', { pixels, width: size, height: size }); } finally { imgtexBusy = false; }
}
// The open solution (the last editor tab) and the equation as its format writes it: $$…$$ in Markdown, \[…\] in LaTeX (docs.js; one undo step).
let imgtexTarget = null;  // the solution a picture came from (its «Insert» goes back there while it is open)
function imgtexEditor() {
  // The solution a picture came from, while its tab is open: also when the box covers or replaces it (as a tab the editor is not on screen, and
  // an insertion must still go to it, not to whichever solution was opened last) (D396).
  if (imgtexTarget?.ui?.ta && typeof docsInsert === 'function' && typeof dockTabs === 'function' && dockTabs().some((x) => x.kind === 'editor' && x.ref === imgtexTarget.id)) return imgtexTarget;
  const tab = typeof dockTabs === 'function' ? dockTabs().filter((x) => x.kind === 'editor').at(-1) : null;
  const st = tab && typeof docsEditors !== 'undefined' ? docsEditors.get(tab.ref) : null;
  return st?.ui?.ta && typeof docsInsert === 'function' ? st : null;
}
function imgtexBlock(latex, format) { return format === 'latex' ? '\\[\n' + latex + '\n\\]\n' : '$$\n' + latex + '\n$$\n'; }
function imgtexInsert(latex) {
  const st = imgtexEditor(); if (!st) return false;
  docsInsert(st, imgtexBlock(latex, st.meta?.format)); return true;
}
// To the equation builder of the open solution (web/doctools.js), when it offers the hook.
function imgtexToBuilder(latex) {
  const st = imgtexEditor(); if (!st || typeof dtBuilderTake !== 'function') return false;
  return dtBuilderTake(st, latex);
}
// D396 (I4 of D370, USER D307): where a new box opens is a setting: floating at the right of the page (default; the page and the solution stay in
// view), a tab, or a window of its own (when the window cannot open, it floats). Dragging it elsewhere is always possible (web/docking.js).
function imgtexPlaced(id) {
  const place = typeof settingsValue === 'object' && settingsValue ? settingsValue.imgtex?.place : 'float';
  if (place === 'tab' || typeof dockPlace !== 'function') return;
  if (place === 'window' && dockPlace(id, 'window')) return;
  const view = typeof dockViewport === 'function' ? dockViewport() : { width: 1280, height: 800 };
  const width = Math.round(Math.min(Math.max(view.width * 0.36, 340), 560)), height = Math.round(Math.min(Math.max(view.height * 0.7, 360), Math.max(240, view.height - 96)));
  dockPlace(id, 'float', { x: Math.max(0, view.width - width - 16), y: 72, width, height });
}
// Open the box with pictures already in it (from the editor, the builder, the Inbox, the PDF view).
const imgtexPending = [];
function imgtexOpenWith(files, editor) {
  if (editor) imgtexTarget = editor;
  for (const f of files || []) if (imgtexPending.length < IMGTEX_LIMIT.queue) imgtexPending.push(f);
  if (typeof workspaceOpen === 'function') workspaceOpen('imgtex');
  for (const b of imgtexBoxes) if (b.panel.isConnected) imgtexTakePending(b);
}

// -------------------------------------------------------------------------------- the box (a docked view kind, `imgtex`)
const imgtexBoxes = new Set();
function imgtexPanel(panel, t) {
  let b = [...imgtexBoxes].find((x) => x.tab === t.id);
  if (!b) { b = { tab: t.id, panel, queue: [], cur: null, rect: null, latex: '', status: '', model: null, installing: null }; imgtexBoxes.add(b); }
  b.panel = panel;
  for (const x of [...imgtexBoxes]) if (x !== b && !x.panel.isConnected) imgtexBoxes.delete(x);
  imgtexDraw(b);
  imgtexTakePending(b);
  imgtexModel(true).then((st) => { b.model = st; imgtexDraw(b); }).catch(() => { b.model = { error: true }; imgtexDraw(b); });
}
// Pictures sent from elsewhere (an editor, the builder, the Inbox) are what the person is looking at: the first is shown and read at once.
async function imgtexTakePending(b) { const files = imgtexPending.splice(0); if (files.length) await imgtexAdd(b, files, 0, true); }
async function imgtexAdd(b, files, refused = 0, now = false) {
  if (refused) b.status = itw('notImage');
  const added = [];
  for (const f of files) {
    if (b.queue.length + added.length >= IMGTEX_LIMIT.queue) { b.status = itw('tooMany', { n: IMGTEX_LIMIT.queue }); break; }
    try { added.push({ name: f.name || 'clipboard.png', image: await imgtexDecode(f) }); } catch { b.status = itw('decodeFailed'); }
  }
  if (now && added.length) { b.cur?.image?.close?.(); b.cur = null; b.queue.unshift(...added); } else b.queue.push(...added);
  if (!b.cur && b.queue.length) { b.cur = b.queue.shift(); b.rect = null; b.latex = ''; if (!refused) b.status = ''; imgtexDraw(b); await imgtexRead(b); }
  else imgtexDraw(b);
}
async function imgtexRead(b) {
  if (!b.cur) return;
  if (!imgtexReady(b.model || imgtexModelState)) { imgtexDraw(b); return; }
  b.status = itw('reading'); imgtexDraw(b);
  try {
    const r = await imgtexRecognize(b.cur.image, b.rect, b.panel.ownerDocument); b.latex = r.latex || ''; b.status = '';
    // D396: «after a reading» is a setting: shown only (default), or also put at the caret of the open solution when there is one.
    if (b.latex.trim() && typeof settingsValue === 'object' && settingsValue?.imgtex?.after === 'insert' && imgtexInsert(b.latex)) b.status = itw('inserted');
  }
  catch (e) { b.status = itw(e?.status === 429 ? 'busy' : 'error'); }
  imgtexDraw(b);
}
async function imgtexInstall(b) {
  try { await api('/api/ocr-model/install', {}); } catch (e) { if (e?.status !== 409) { b.status = itw('installFailed', { e: e?.status || '?' }); imgtexDraw(b); return; } }
  for (;;) {
    let st; try { st = await imgtexModel(true); } catch { break; }
    b.model = st; const job = st.job;
    if (!job || job.state !== 'running') {
      b.status = job?.state === 'succeeded' || st.installed ? '' : itw('installFailed', { e: job?.error || job?.state || '?' });
      imgtexDraw(b); if (imgtexReady(st)) await imgtexRead(b); return;
    }
    b.status = itw('installing', { p: job.progress || 0 }); imgtexDraw(b);
    await new Promise((r) => setTimeout(r, 500));
  }
}
function imgtexDraw(b) {
  const panel = b.panel; if (!panel?.isConnected && panel?.childNodes?.length) return;
  const doc = panel.ownerDocument || document, mk = (tag, text, cls) => { const e = doc.createElement(tag); if (text !== undefined) e.textContent = text; if (cls) e.className = cls; return e; };
  const btn = (text, fn, cls) => { const e = mk('button', text, cls); e.type = 'button'; e.onclick = fn; return e; };
  const root = mk('div', undefined, 'imgtex-root'); root.dataset.imgtex = '1';
  const head = mk('div', undefined, 'planner-head'); head.append(mk('h2', itw('title')), mk('p', itw('intro'))); root.append(head);
  // the drop zone: drop, paste (when it has focus) or choose; it stops the event so the window's Inbox drop does not take it (web/inbox.js)
  const zone = mk('div', undefined, 'imgtex-drop'); zone.tabIndex = 0; zone.dataset.imgtexDrop = '1'; zone.setAttribute('role', 'region'); zone.setAttribute('aria-label', itw('drop'));
  const input = mk('input'); input.type = 'file'; input.accept = IMGTEX_TYPES.join(','); input.multiple = true; input.hidden = true; input.dataset.imgtexFile = '1';
  input.onchange = () => { const r = imgtexFiles({ files: input.files }); imgtexAdd(b, r.files, r.refused); input.value = ''; };
  zone.append(mk('strong', itw('drop')), mk('span', itw('paste', { key: imgtexScreenshotKey() })), btn(itw('choose'), () => input.click(), 'imgtex-choose'), input);
  zone.addEventListener('dragover', (e) => { if (!imgtexHasFiles(e)) return; e.preventDefault(); e.stopPropagation(); e.dataTransfer.dropEffect = 'copy'; zone.classList.add('over'); });
  zone.addEventListener('dragleave', () => zone.classList.remove('over'));
  zone.addEventListener('drop', (e) => { if (!imgtexHasFiles(e)) return; e.preventDefault(); e.stopPropagation(); zone.classList.remove('over'); const r = imgtexFiles(e.dataTransfer); imgtexAdd(b, r.files, r.refused); });
  root.addEventListener('paste', (e) => { const r = imgtexFiles(e.clipboardData); if (!r.files.length) return; e.preventDefault(); imgtexAdd(b, r.files, r.refused); });
  root.append(zone);
  // the model: not installed (one button), not available (the ChatGPT route of the builder), a MOCK model said as such
  const st = b.model;
  if (st && !st.error && !imgtexReady(st)) {
    if (st.pinned) { const go = btn(itw('install', { mb: Math.round((st.bytes || 0) / 1e6) + (st.runtime_missing?.length ? 110 : 0) }), () => imgtexInstall(b), 'primary'); go.dataset.imgtexInstall = '1'; root.append(go, mk('p', st.licence || '', 'imgtex-note')); }
    else root.append(mk('p', itw('notYet'), 'imgtex-note'));
  } else if (st?.fake) root.append(mk('p', itw('fake'), 'imgtex-note'));
  // the picture, with a box dragged on it to choose a part
  if (b.cur) {
    const img = b.cur.image, W = img.width, H = img.height;
    const stage = mk('div', undefined, 'imgtex-stage'); stage.dataset.imgtexStage = '1';
    const canvas = mk('canvas'); canvas.width = W; canvas.height = H; canvas.getContext('2d').drawImage(img, 0, 0); canvas.setAttribute('aria-label', b.cur.name);
    const sel = mk('div', undefined, 'imgtex-sel'); sel.hidden = !b.rect;
    const place = () => { if (!b.rect) { sel.hidden = true; return; } sel.hidden = false; sel.style.left = b.rect.x / W * 100 + '%'; sel.style.top = b.rect.y / H * 100 + '%'; sel.style.width = b.rect.w / W * 100 + '%'; sel.style.height = b.rect.h / H * 100 + '%'; };
    let start = null;
    const at = (e) => { const r = canvas.getBoundingClientRect(); return [Math.min(W, Math.max(0, (e.clientX - r.left) / r.width * W)), Math.min(H, Math.max(0, (e.clientY - r.top) / r.height * H))]; };
    stage.addEventListener('pointerdown', (e) => { if (e.button !== 0) return; start = at(e); stage.setPointerCapture?.(e.pointerId); e.preventDefault(); });
    stage.addEventListener('pointermove', (e) => { if (!start) return; const p = at(e); b.rect = { x: Math.min(start[0], p[0]), y: Math.min(start[1], p[1]), w: Math.abs(p[0] - start[0]), h: Math.abs(p[1] - start[1]) }; place(); size.textContent = itw('selection', { w: Math.round(b.rect.w), h: Math.round(b.rect.h) }); });
    stage.addEventListener('pointerup', () => { if (!start) return; start = null; if (b.rect && (b.rect.w < 4 || b.rect.h < 4)) b.rect = null; imgtexDraw(b); });
    stage.append(canvas, sel); place();
    const size = mk('p', b.rect ? itw('selection', { w: Math.round(b.rect.w), h: Math.round(b.rect.h) }) : itw('whole', { w: W, h: H }), 'imgtex-note'); size.dataset.imgtexSize = '1';
    const read = btn(b.rect ? itw('read') : itw('readAll'), () => imgtexRead(b), 'primary'); read.dataset.imgtexRead = '1'; read.disabled = !imgtexReady(st || imgtexModelState);
    const whole = btn(itw('readAll'), () => { b.rect = null; imgtexDraw(b); imgtexRead(b); }); whole.hidden = !b.rect;
    const drop = btn(itw('remove'), () => { b.cur?.image?.close?.(); b.cur = b.queue.shift() || null; b.rect = null; b.latex = ''; b.status = ''; imgtexDraw(b); if (b.cur) imgtexRead(b); }); drop.dataset.imgtexRemove = '1';
    const row = mk('div', undefined, 'imgtex-row'); row.append(read, whole, drop);
    if (b.queue.length) { const n = btn(itw('next') + ' (' + b.queue.length + ')', () => drop.onclick()); n.dataset.imgtexNext = '1'; row.append(n); }
    root.append(stage, size, row);
  }
  // the result: editable, with the builder's preview; copy, insert, to the builder
  if (b.latex || b.cur) {
    const area = mk('textarea', undefined, 'imgtex-latex'); area.value = b.latex; area.rows = 3; area.spellcheck = false; area.dataset.imgtexLatex = '1'; area.setAttribute('aria-label', itw('result'));
    const preview = mk('div', undefined, 'imgtex-preview md-preview'); preview.dataset.imgtexPreview = '1'; preview.setAttribute('aria-label', itw('preview'));
    const show = async () => { b.latex = area.value; if (typeof mdMathOne !== 'function' || !area.value.trim()) { preview.replaceChildren(); return; }
      const r = await mdMathOne(preview, area.value.trim(), true); pnote.textContent = r && !r.katex ? itw('noKatex') : r?.failed ? itw('previewErr') : ''; };
    area.addEventListener('input', show);
    const say = (s) => { b.status = s; status.textContent = s; };
    const copy = btn(itw('copy'), async () => { try { await navigator.clipboard.writeText(area.value); say(itw('copied')); } catch { say(itw('copyFailed')); } }); copy.dataset.imgtexCopy = '1';
    const ins = btn(itw('insert'), () => say(area.value.trim() && imgtexInsert(area.value.trim()) ? itw('inserted') : itw('noEditor')), 'primary'); ins.dataset.imgtexInsert = '1';
    const tob = btn(itw('toBuilder'), () => say(area.value.trim() && imgtexToBuilder(area.value.trim()) ? itw('sentBuilder') : itw('noEditor'))); tob.dataset.imgtexBuilder = '1';
    const out = mk('div', undefined, 'imgtex-result'); const lab = mk('label', itw('result')); lab.append(area);
    const pnote = mk('p', '', 'imgtex-note'); pnote.dataset.imgtexPreviewNote = '1';
    const pv = mk('div', undefined, 'imgtex-stack'); pv.append(mk('span', itw('preview')), preview, pnote);
    out.append(lab, pv);
    const row = mk('div', undefined, 'imgtex-row'); row.append(ins, tob, copy);
    root.append(out, row);
    if (b.latex) queueMicrotask(show);
    for (const c of [copy, ins, tob]) c.disabled = !b.latex && !area.value;
    area.addEventListener('input', () => { for (const c of [copy, ins, tob]) c.disabled = !area.value.trim(); });
  }
  const status = mk('p', b.status, 'imgtex-status'); status.setAttribute('role', 'status'); status.dataset.imgtexStatus = '1';
  root.append(status);
  panel.replaceChildren(root);
}
