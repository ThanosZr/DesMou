'use strict';
// T007 slice 4 (USER 28/11/2026, D122–D124): the person's organization of their course
// material. (1) Exam files of the read-only repository can be renamed and placed under another
// course, year or period, for this person only (private record /api/organize, applied over the
// public snapshot), by a form or by drag and drop onto a course (left panel, large map) or onto
// a year/period of the course page; the same changes give a `git mv` proposal for the
// repository, copied only on request. (2) Course folders on the disk (copies, opened in the
// file manager). (3) ChatGPT: the folder to drag the file from, ready instructions to copy,
// and the answer pasted back as a Markdown solution. Nothing here sends anything anywhere
// except the authenticated local API; ChatGPT opens in the system browser on a click.
const ORG_DRAG = 'application/x-desmou-artifact';
const ORG_PERIOD = { 'ΚΑΝ': 'regular-unspecified', 'KΑΝ': 'regular-unspecified', 'ΕΠΑΝ': 'resit' }; // repository folders
const ORG_PERIOD_RAW = { 'regular-unspecified': 'ΚΑΝ', resit: 'ΕΠΑΝ' };
const orgWords = {
  en: {
    organize: 'Organize', intro: 'Your own order of the course material: names and places of exam files, a folder per course on this computer, and a proposal for the exam repository. Private, on this device.',
    foldersH: 'Course folders on this computer', foldersP: 'One ordinary folder per course: the exam files you downloaded (with your names and places), your solutions, your attached files, your notes and what the repository has. Copies: the originals stay in DesMou, and files you add or edit there are never deleted or replaced.',
    openAll: '📁 Open the course folders', update: '↻ Update all', folder: '📁 Course folder', folderTitle: 'Update this course\'s folder on this computer and open it in the file manager',
    report: '{w} written · {u} unchanged · {r} removed{k}', kept: ' · {n} of yours kept', opened: 'Opened: {p}', busy: 'Working…', failed: 'That did not work. Try again.',
    noFolder: 'No file manager could be opened here.',
    changesH: 'Your changes to exam files ({n})', none: 'No changes yet. Rename a file with ✎ or drag it onto another course, year or period.',
    proposalH: 'Proposal for the exam repository', proposalP: 'The repository is read-only for DesMou. These commands would apply your changes there; copy them for a maintainer if you want. Nothing is sent.',
    copy: '📋 Copy', copied: 'Copied', copyFailed: 'Copy failed: select the text and copy it.',
    reset: '↺ Undo change', resetAll: 'Remove all changes', confirmAll: 'Remove all your changes to exam files?',
    stale: 'the file changed in the repository since', gone: 'no longer in the repository snapshot', newFolder: 'new course folder in the repository',
    edit: '✎', editTitle: 'Rename or move this exam file (only for you)', name: 'Name', course: 'Course', year: 'Year', period: 'Period', same: '— as now —',
    regular: 'ΚΑΝ (regular)', resit: 'ΕΠΑΝ (resit)', save: 'Save', cancel: 'Cancel', original: 'Original: {p}',
    moved: 'Moved to {c}', undo: 'Undo', from: '↪ from {c}', renamed: 'renamed', movedAway: 'Moved elsewhere by you', dragHint: 'Drag onto a course, year or period to move it',
    filesH: 'Exam files', noYear: 'No year', noPeriod: 'No period', dropHere: 'Drop here: {y} · {p}',
    gpt: '🤖 ChatGPT', gptTitle: 'Convert or solve with ChatGPT and bring the answer back as a Markdown solution',
    gptH: 'With ChatGPT', gpt1: '1. Open the folder and drag the file into ChatGPT', gpt2: '2. Copy the instructions and paste them in ChatGPT', gpt3: '3. Paste the answer here',
    gptOpen: '📁 Open the folder with the file', gptChat: '↗ Open ChatGPT', gptNotCached: 'Download the file first (it is not on this computer yet).',
    modeConvert: 'Convert to Markdown (no solution)', modeSolve: 'Solve, as a Markdown solution', copyPrompt: '📋 Copy the instructions',
    paste: 'ChatGPT\'s answer (Markdown)', create: 'Create the Markdown solution', created: 'Created “{t}”', emptyPaste: 'Paste the answer first.',
    privacy: 'DesMou sends nothing to ChatGPT: you drag the file and paste the text yourself, under ChatGPT\'s terms.',
    aiNote: '> From ChatGPT ({mode}), not checked · {date}', aiConvert: 'conversion', aiSolve: 'solution',
  },
  el: {
    organize: 'Οργάνωση', intro: 'Η δική σου τάξη στο υλικό: ονόματα και θέσεις των θεμάτων, ένας φάκελος ανά μάθημα σε αυτόν τον υπολογιστή και πρόταση για το αποθετήριο θεμάτων. Ιδιωτικά, σε αυτή τη συσκευή.',
    foldersH: 'Φάκελοι μαθημάτων στον υπολογιστή', foldersP: 'Ένας κανονικός φάκελος ανά μάθημα: τα θέματα που κατέβασες (με τα δικά σου ονόματα και θέσεις), οι λύσεις σου, τα αρχεία σου, οι σημειώσεις σου και τι έχει το αποθετήριο. Είναι αντίγραφα: τα πρωτότυπα μένουν στο DesMou, και ό,τι προσθέσεις ή αλλάξεις εκεί δεν σβήνεται ούτε αντικαθίσταται.',
    openAll: '📁 Άνοιγμα φακέλων μαθημάτων', update: '↻ Ενημέρωση όλων', folder: '📁 Φάκελος μαθήματος', folderTitle: 'Ενημέρωση του φακέλου του μαθήματος σε αυτόν τον υπολογιστή και άνοιγμα στον διαχειριστή αρχείων',
    report: '{w} γράφτηκαν · {u} ίδια · {r} αφαιρέθηκαν{k}', kept: ' · {n} δικά σου έμειναν', opened: 'Άνοιξε: {p}', busy: 'Εκτελείται…', failed: 'Δεν έγινε. Δοκίμασε ξανά.',
    noFolder: 'Δεν άνοιξε διαχειριστής αρχείων εδώ.',
    changesH: 'Οι αλλαγές σου στα θέματα ({n})', none: 'Καμία αλλαγή ακόμη. Μετονόμασε ένα αρχείο με ✎ ή σύρε το σε άλλο μάθημα, έτος ή περίοδο.',
    proposalH: 'Πρόταση για το αποθετήριο θεμάτων', proposalP: 'Το αποθετήριο είναι μόνο για ανάγνωση από το DesMou. Αυτές οι εντολές θα εφάρμοζαν τις αλλαγές σου εκεί· αντέγραψέ τες για έναν maintainer αν θέλεις. Δεν στέλνεται τίποτα.',
    copy: '📋 Αντιγραφή', copied: 'Αντιγράφηκε', copyFailed: 'Η αντιγραφή απέτυχε: επίλεξε το κείμενο και αντέγραψέ το.',
    reset: '↺ Αναίρεση αλλαγής', resetAll: 'Αφαίρεση όλων των αλλαγών', confirmAll: 'Αφαίρεση όλων των αλλαγών σου στα θέματα;',
    stale: 'το αρχείο άλλαξε στο αποθετήριο από τότε', gone: 'δεν υπάρχει πια στο snapshot του αποθετηρίου', newFolder: 'νέος φάκελος μαθήματος στο αποθετήριο',
    edit: '✎', editTitle: 'Μετονομασία ή μετακίνηση του θέματος (μόνο για σένα)', name: 'Όνομα', course: 'Μάθημα', year: 'Έτος', period: 'Περίοδος', same: '— όπως είναι —',
    regular: 'ΚΑΝ (κανονική)', resit: 'ΕΠΑΝ (επαναληπτική)', save: 'Αποθήκευση', cancel: 'Άκυρο', original: 'Αρχικά: {p}',
    moved: 'Μετακινήθηκε: {c}', undo: 'Αναίρεση', from: '↪ από {c}', renamed: 'μετονομάστηκε', movedAway: 'Τα μετακίνησες αλλού', dragHint: 'Σύρε το σε μάθημα, έτος ή περίοδο για να το μετακινήσεις',
    filesH: 'Θέματα', noYear: 'Χωρίς έτος', noPeriod: 'Χωρίς περίοδο', dropHere: 'Άφησε εδώ: {y} · {p}',
    gpt: '🤖 ChatGPT', gptTitle: 'Μετατροπή ή λύση με το ChatGPT και επιστροφή της απάντησης ως λύση Markdown',
    gptH: 'Με το ChatGPT', gpt1: '1. Άνοιξε τον φάκελο και σύρε το αρχείο στο ChatGPT', gpt2: '2. Αντίγραψε τις οδηγίες και επικόλλησέ τες στο ChatGPT', gpt3: '3. Επικόλλησε εδώ την απάντηση',
    gptOpen: '📁 Άνοιγμα φακέλου με το αρχείο', gptChat: '↗ Άνοιγμα ChatGPT', gptNotCached: 'Κατέβασε πρώτα το αρχείο (δεν είναι ακόμη σε αυτόν τον υπολογιστή).',
    modeConvert: 'Μετατροπή σε Markdown (χωρίς λύση)', modeSolve: 'Λύση, ως λύση Markdown', copyPrompt: '📋 Αντιγραφή οδηγιών',
    paste: 'Η απάντηση του ChatGPT (Markdown)', create: 'Δημιουργία λύσης Markdown', created: 'Δημιουργήθηκε «{t}»', emptyPaste: 'Επικόλλησε πρώτα την απάντηση.',
    privacy: 'Το DesMou δεν στέλνει τίποτα στο ChatGPT: εσύ σέρνεις το αρχείο και επικολλάς το κείμενο, με τους όρους του ChatGPT.',
    aiNote: '> Από ChatGPT ({mode}), μη ελεγμένο · {date}', aiConvert: 'μετατροπή', aiSolve: 'λύση',
  },
};
const ow = (k, vars) => {
  let s = orgWords[typeof lang === 'string' && lang === 'el' ? 'el' : 'en'][k] ?? k;
  for (const [a, b] of Object.entries(vars || {})) s = s.replaceAll('{' + a + '}', String(b));
  return s;
};
let orgValue = { schema_version: 1, items: [] }, orgRevision = null, orgLoaded = false, orgBusy = false;
let orgDragging = null, orgEditing = null, orgGptOpen = null, orgMessage = '', orgToastTimer = 0;
const orgPanels = new Set(), orgGptState = new Map();

// ---------------------------------------------------------------- pure helpers
function orgBase(path) { return String(path).split('/').at(-1); }
function orgRawPeriod(p) { return p === 'KΑΝ' ? 'ΚΑΝ' : p; }
// The snapshot artifact `a` with the person's item applied (a new object; `a` unchanged).
function orgApplyOne(a, item, courseOf) {
  if (!item) return a;
  const o = { ...a, org: { item, changed: [], stale: item.blob !== a.blob, from: { course_id: a.course_id, year: a.year, raw_period: a.raw_period, name: orgBase(a.path) } } };
  if (item.name !== null && item.name !== orgBase(a.path)) { o.org.name = item.name; o.org.changed.push('name'); }
  if (item.course_id !== null && item.course_id !== a.course_id && (!courseOf || courseOf(item.course_id))) { o.course_id = item.course_id; o.org.changed.push('course_id'); }
  if (item.year !== null && item.year !== a.year) { o.year = item.year; o.org.changed.push('year'); }
  if (item.period !== null && item.period !== orgRawPeriod(a.raw_period)) { o.raw_period = item.period; o.period = ORG_PERIOD[item.period]; o.org.changed.push('period'); }
  return o;
}
function orgApplyAll(artifacts, items, courseOf) {
  const by = new Map(items.map((i) => [i.path, i]));
  return artifacts.map((a) => orgApplyOne(a, by.get(a.path), courseOf));
}
function orgName(a) { return a.org?.name || orgBase(a.path); }
// The new item for artifact `raw` after `change` ({name?, course_id?, year?, period?}); a value
// equal to the repository's is stored as null (no change); null when nothing changes.
function orgItemFor(raw, previous, change) {
  const item = previous ? { ...previous } : { path: raw.path, blob: raw.blob, name: null, course_id: null, year: null, period: null };
  item.blob = raw.blob;
  const same = { name: orgBase(raw.path), course_id: raw.course_id, year: raw.year, period: orgRawPeriod(raw.raw_period) };
  for (const k of ['name', 'course_id', 'year', 'period']) if (k in change) item[k] = change[k] === same[k] || change[k] === '' ? null : change[k];
  return ['name', 'course_id', 'year', 'period'].some((k) => item[k] !== null) ? item : null;
}
function orgNameValid(name) {
  return typeof name === 'string' && name.length > 0 && name.length <= 200 && name === name.trim() && !name.startsWith('.') && !name.endsWith('.')
    && !/[<>:"/\\|?*\u0000-\u001f\u007f]/.test(name) && !/^(con|prn|aux|nul|com[0-9]|lpt[0-9])(\..*)?$/i.test(name);
}
function orgQuote(s) { return "'" + String(s).replaceAll("'", "'\\''") + "'"; }
// The repository folder of a course: the `course_key` its files or folders have in the snapshot,
// else a new folder "<N>ο_Εξάμηνο/<Title_with_underscores>" (flagged).
function orgCourseKey(courseId, snapshot) {
  const counts = new Map();
  for (const r of [...(snapshot.artifactsRaw || snapshot.artifacts || []), ...(snapshot.folders || [])]) if (r.course_id === courseId && r.course_key) counts.set(r.course_key, (counts.get(r.course_key) || 0) + 1);
  if (counts.size) return { key: [...counts].sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1))[0][0], created: false };
  const c = (snapshot.courses || []).find((x) => x.id === courseId);
  const sem = Math.min(...(c?.semesters?.length ? c.semesters : [0]));
  return { key: (sem ? sem + 'ο_Εξάμηνο' : 'Χωρίς_Εξάμηνο') + '/' + String(c?.title || courseId).trim().replace(/[\s/\\]+/g, '_'), created: true };
}
// [{from, to, created, stale}] for the items whose file is in the snapshot; `gone` lists the rest.
function orgProposal(items, snapshot) {
  const raw = new Map((snapshot.artifactsRaw || snapshot.artifacts || []).map((a) => [a.path, a]));
  const moves = [], gone = [];
  for (const i of items) {
    const a = raw.get(i.path);
    if (!a) { gone.push(i); continue; }
    const parts = a.path.split('/');
    let key = parts.slice(0, 2).join('/'), created = false;
    if (i.course_id !== null && i.course_id !== a.course_id) ({ key, created } = orgCourseKey(i.course_id, snapshot));
    const year = i.year !== null ? String(i.year) : parts[2] ?? 'Χωρίς_Έτος';
    const period = i.period !== null ? i.period : parts[3] ?? 'ΚΑΝ';
    const rest = parts.length > 5 ? parts.slice(4, -1) : [];
    const to = [key, year, period, ...rest, i.name ?? orgBase(a.path)].join('/');
    if (to !== a.path) moves.push({ from: a.path, to, created, stale: i.blob !== a.blob });
  }
  return { moves, gone };
}
function orgProposalText(items, snapshot, when = new Date()) {
  const { moves, gone } = orgProposal(items, snapshot);
  const lines = ['# DesMou: proposal for ece-ntua-exam-solutions/Problems-Solutions (' + moves.length + ' git mv)', '# snapshot ' + String(snapshot.snapshot || '').slice(0, 12) + ' · ' + when.toISOString().slice(0, 10)];
  for (const m of moves) {
    if (m.created) lines.push('mkdir -p ' + orgQuote(m.to.split('/').slice(0, -1).join('/')) + '  # ' + ow('newFolder'));
    else if (m.to.split('/').slice(0, -1).join('/') !== m.from.split('/').slice(0, -1).join('/')) lines.push('mkdir -p ' + orgQuote(m.to.split('/').slice(0, -1).join('/')));
    lines.push('git mv ' + orgQuote(m.from) + ' ' + orgQuote(m.to) + (m.stale ? '  # ' + ow('stale') : ''));
  }
  for (const g of gone) lines.push('# ' + g.path + ': ' + ow('gone'));
  return lines.join('\n') + '\n';
}
function orgStripFences(text) {
  const t = String(text || '').trim();
  const m = t.match(/^```(?:markdown|md)?[ \t]*\n([\s\S]*?)\n```$/i);
  return (m ? m[1] : t).trim() + '\n';
}
function orgPrompt(mode, info, el) {
  const head = el
    ? ['Μάθημα: ' + info.course, 'Έτος: ' + (info.year || '—') + ' · Περίοδος: ' + (info.period || '—'), 'Αρχείο: ' + info.name]
    : ['Course: ' + info.course, 'Year: ' + (info.year || '—') + ' · Period: ' + (info.period || '—'), 'File: ' + info.name];
  const math = el
    ? ['- Μαθηματικά σε LaTeX: $…$ μέσα στο κείμενο και $$…$$ σε δική τους γραμμή (όχι \\( \\) ή \\[ \\]).', '- Πίνακες ως πίνακες Markdown· σχήματα ως [Σχήμα: σύντομη περιγραφή].', '- Ό,τι δεν διαβάζεται γράψε το [δυσανάγνωστο]· μη μαντεύεις.', '- Δώσε μόνο το Markdown, σε ένα code block ```markdown.']
    : ['- Math in LaTeX: $…$ inline and $$…$$ on its own line (not \\( \\) or \\[ \\]).', '- Tables as Markdown tables; figures as [Figure: short description].', '- Write [illegible] for anything you cannot read; do not guess.', '- Answer with the Markdown only, in one ```markdown code block.'];
  if (mode === 'solve') {
    return [el ? 'Λύσε τα θέματα του συνημμένου αρχείου και γράψε τη λύση σε Markdown για το DesMou.' : 'Solve the exam problems of the attached file and write the solution in Markdown for DesMou.', '', ...head, '',
      el ? 'Δομή, για κάθε θέμα:' : 'Structure, for each problem:', el ? '## Θέμα N, και μέσα του ### Άσκηση (η εκφώνηση), ### Μεθοδολογία, ### Λύση.' : '## Problem N, with ### Statement, ### Method, ### Solution inside.',
      el ? '- Εξήγησε τα βήματα· στο τέλος κάθε θέματος γράψε σε μία γραμμή τι πρέπει να ελέγξει άνθρωπος.' : '- Explain the steps; end each problem with one line on what a person should check.', ...math].join('\n');
  }
  return [el ? 'Μετάτρεψε το συνημμένο αρχείο (θέματα εξέτασης) σε Markdown για το DesMou, χωρίς να λύσεις τίποτα.' : 'Convert the attached file (exam problems) to Markdown for DesMou, without solving anything.', '', ...head, '',
    el ? 'Κανόνες:' : 'Rules:', el ? '- Κράτα το κείμενο όπως είναι, στη γλώσσα του αρχείου.' : '- Keep the text as it is, in the language of the file.',
    el ? '- Ένα θέμα ανά ενότητα: ## Θέμα 1, ## Θέμα 2 …· τα υποερωτήματα ως λίστα (α), (β) …' : '- One problem per section: ## Problem 1, ## Problem 2 …; sub-questions as a list (a), (b) …', ...math].join('\n');
}

// ---------------------------------------------------------------- state and saving
function orgCourseOf(id) { return (data?.courses || []).find((c) => c.id === id) || null; }
function orgApplyData() {
  if (!data) return;
  if (!data.artifactsRaw) data.artifactsRaw = data.artifacts || [];
  data.artifacts = orgApplyAll(data.artifactsRaw, orgValue.items, orgCourseOf);
  data.organized = (data.organized || 0) + 1; // slice 6 (D131): Ctrl+K's index is rebuilt with the new names
  if (typeof settingsCourseIndexes !== 'undefined') settingsCourseIndexes.delete(data);
}
async function orgLoad() {
  try {
    const r = await api('/api/organize');
    orgValue = r.value; orgRevision = r.revision; orgLoaded = true;
  } catch { orgMessage = 'failed'; }
  orgRefresh();
}
function orgRefresh() {
  orgApplyData();
  if (typeof browse === 'function' && $('courses')) browse();
  orgRemountCourses();
  orgDrawAll();
}
// Course pages show counts and files from the data: mount them again (keeping their scroll).
function orgRemountCourses() {
  if (typeof dockMounts === 'undefined' || typeof render !== 'function') return;
  const scroll = new Map();
  for (const t of dockTabs().filter((v) => v.kind === 'course')) {
    const m = dockMounts.get(t.id);
    if (m) { scroll.set(t.id, m.panel.scrollTop); dockUnmount(t.id); }
  }
  render();
  for (const [id, top] of scroll) { const m = dockMounts.get(id); if (m) m.panel.scrollTop = top; }
}
// The file lists of the open course pages, drawn again in place (an editor or a ChatGPT panel
// opened or closed): no remount, so the page keeps its scroll and filters.
function orgFilesRedraw() {
  const docs = typeof windowsDocs === 'function' ? windowsDocs() : [document];
  for (const doc of docs) for (const box of doc.querySelectorAll?.('.org-files') || []) orgFilesDraw(box);
}
// Saves items = mutate(copy of the current items); on a conflict reads again and retries once.
async function orgSave(mutate) {
  if (orgBusy || !orgLoaded) return false;
  orgBusy = true;
  try {
    for (let attempt = 0; attempt < 2; attempt++) {
      const items = mutate(JSON.parse(JSON.stringify(orgValue.items)));
      const value = { schema_version: 1, items };
      try {
        const r = await api('/api/organize', { expected: orgRevision, value });
        orgValue = value; orgRevision = r.revision;
        return true;
      } catch (e) {
        if (e.status !== 409 || attempt) { orgMessage = 'failed'; return false; }
        const r = await api('/api/organize');
        orgValue = r.value; orgRevision = r.revision;
      }
    }
    return false;
  } finally {
    orgBusy = false;
    orgRefresh();
  }
}
async function orgChange(path, change, toast) {
  const raw = (data?.artifactsRaw || []).find((a) => a.path === path);
  if (!raw) return false;
  if ('name' in change && change.name !== '' && !orgNameValid(change.name)) return false;
  const before = JSON.parse(JSON.stringify(orgValue.items));
  const ok = await orgSave((items) => {
    const at = items.findIndex((i) => i.path === path), next = orgItemFor(raw, at >= 0 ? items[at] : null, change);
    if (at >= 0) items.splice(at, 1);
    if (next) items.push(next);
    return items;
  });
  if (ok && toast) orgToast(toast, () => orgSave(() => before));
  return ok;
}
function orgReset(path) { return orgSave((items) => items.filter((i) => i.path !== path)); }

// ---------------------------------------------------------------- toast
function orgToast(text, undo) {
  let t = $('org-toast');
  if (!t) { t = node('div'); t.id = 'org-toast'; t.setAttribute('role', 'status'); document.body.append(t); }
  const msg = node('span', text);
  const parts = [msg];
  if (undo) { const b = button(ow('undo'), () => { t.hidden = true; undo(); }); parts.push(b); }
  t.replaceChildren(...parts);
  t.hidden = false;
  clearTimeout(orgToastTimer);
  orgToastTimer = setTimeout(() => { t.hidden = true; }, 9000);
}

// ---------------------------------------------------------------- drag and drop
function orgDraggable(row, a) {
  row.draggable = true;
  row.classList.add('org-draggable');
  row.title = ow('dragHint');
  row.addEventListener('dragstart', (e) => {
    orgDragging = a.path;
    e.dataTransfer.setData(ORG_DRAG, a.path);
    e.dataTransfer.setData('text/plain', orgName(a));
    e.dataTransfer.effectAllowed = 'move';
    document.body.classList.add('org-dragging');
  });
  row.addEventListener('dragend', () => orgDragEnd());
}
function orgDragEnd() {
  orgDragging = null;
  document.body.classList.remove('org-dragging');
  for (const el of document.querySelectorAll('.cm-drop-over')) el.classList.remove('cm-drop-over');
}
function orgTargetOf(el) { return el?.closest?.('[data-cm-course],[data-org-year]') || null; }
function orgBoot() {
  document.addEventListener('dragover', (e) => {
    if (!orgDragging) return;
    const t = orgTargetOf(e.target);
    for (const el of document.querySelectorAll('.cm-drop-over')) if (el !== t) el.classList.remove('cm-drop-over');
    if (!t) return;
    e.preventDefault();
    e.dataTransfer.dropEffect = 'move';
    t.classList.add('cm-drop-over');
  });
  document.addEventListener('drop', (e) => {
    const path = orgDragging, t = orgTargetOf(e.target);
    orgDragEnd();
    if (!path || !t) return;
    e.preventDefault();
    orgDrop(path, t.dataset);
  });
}
function orgDrop(path, d) {
  const a = (data?.artifacts || []).find((x) => x.path === path);
  if (!a) return;
  if (d.cmCourse) {
    const c = orgCourseOf(d.cmCourse);
    if (!c || c.id === a.course_id) return;
    return orgChange(path, { course_id: c.id }, ow('moved', { c: c.title }));
  }
  const change = {}, label = [];
  if (d.orgCourse && d.orgCourse !== a.course_id) { change.course_id = d.orgCourse; label.push(orgCourseOf(d.orgCourse)?.title || ''); }
  if (d.orgYear) { change.year = d.orgYear === '?' ? null : Number(d.orgYear); label.push(d.orgYear === '?' ? ow('noYear') : d.orgYear); }
  if (d.orgPeriod) { change.period = d.orgPeriod; label.push(d.orgPeriod); }
  if (change.year === null) delete change.year; // "no year" cannot be set; the year stays
  if (!Object.keys(change).length) return;
  return orgChange(path, change, ow('moved', { c: label.filter(Boolean).join(' · ') }));
}
function orgDropTarget(el, course, year, period) {
  el.dataset.orgCourse = course;
  el.dataset.orgYear = year === null || year === undefined ? '?' : String(year);
  const raw = ORG_PERIOD[period] ? orgRawPeriod(period) : ORG_PERIOD_RAW[period]; // a folder name or a normalized period
  if (raw) el.dataset.orgPeriod = raw;
  return el;
}

// ---------------------------------------------------------------- course page
// The exam files of course `c` (already filtered by the page's year/period), grouped by year and
// period; each group heading is a drop target, each row draggable with ✎ and 🤖.
function orgCourseFiles(panel, c, match) {
  const box = node('div');
  box.className = 'org-files';
  box.orgCourse = c;
  box.orgMatch = match;
  panel.append(node('h2', ow('filesH')), box);
  orgFilesDraw(box);
}
function orgFilesDraw(box) {
  const c = box.orgCourse, files = (data?.artifacts || []).filter((a) => a.course_id === c.id && box.orgMatch(a)), out = [];
  const panel = { append: (...x) => out.push(...x) };
  if (!files.length) panel.append(node('p', tr('noFiles')));
  const groups = new Map();
  for (const a of files) {
    const key = (a.year ?? '?') + '|' + (orgRawPeriod(a.raw_period) || '?');
    let g = groups.get(key);
    if (!g) groups.set(key, (g = { year: a.year ?? null, period: orgRawPeriod(a.raw_period) || null, files: [] }));
    g.files.push(a);
  }
  const order = [...groups.values()].sort((a, b) => (b.year || 0) - (a.year || 0) || String(a.period).localeCompare(String(b.period)));
  for (const g of order) {
    const box = node('div');
    box.className = 'org-group';
    orgDropTarget(box, c.id, g.year, g.period);
    const h = node('h3', (g.year ?? ow('noYear')) + ' · ' + (g.period || ow('noPeriod')) + ' (' + g.files.length + ')');
    h.className = 'org-group-head';
    box.append(h);
    for (const a of g.files.sort((x, y) => orgName(x).localeCompare(orgName(y), 'el'))) box.append(orgFileRow(a, c));
    panel.append(box);
  }
  // Drop zones for the other year/period groups of the course (a file can move to a new one).
  const away = (data?.artifactsRaw || []).filter((r) => r.course_id === c.id).map((r) => (data.artifacts || []).find((x) => x.path === r.path)).filter((a) => a && a.course_id !== c.id);
  if (away.length) {
    const h = node('h3', ow('movedAway') + ' (' + away.length + ')');
    h.className = 'org-group-head';
    panel.append(h);
    for (const a of away) {
      const p = node('p');
      p.className = 'org-away';
      p.append(node('span', orgName(a) + ' → ' + (orgCourseOf(a.course_id)?.title || a.course_id) + ' '), button(ow('reset'), () => orgReset(a.path)));
      panel.append(p);
    }
  }
  box.replaceChildren(...out);
}
function orgFileRow(a, c) {
  const row = node('div');
  row.className = 'org-file';
  row.dataset.artifact = a.artifact_id || '';
  row.tabIndex = -1;
  orgDraggable(row, a);
  const grip = node('span', '⠿');
  grip.className = 'org-grip';
  grip.setAttribute('aria-hidden', 'true');
  const name = node('span', orgName(a));
  name.className = 'org-name';
  const meta = node('span', a.path);
  meta.className = 'org-path';
  const info = node('div');
  info.className = 'org-info';
  info.append(name, meta);
  const comments = typeof annBadge === 'function' ? annBadge(a.path) : '';
  if (comments) { const b = node('span', comments); b.className = 'org-comments'; info.append(b); } // D127
  if (a.org?.changed.length) {
    const badges = node('span');
    badges.className = 'org-badges';
    if (a.org.changed.includes('course_id')) badges.append(node('span', ow('from', { c: orgCourseOf(a.org.from.course_id)?.title || '?' })));
    if (a.org.changed.includes('name')) badges.append(node('span', '✎ ' + ow('renamed')));
    if (a.org.stale) badges.append(node('span', '⚠ ' + ow('stale')));
    info.append(badges);
  }
  const actions = node('div');
  actions.className = 'org-actions';
  const dl = button(tr('download'), () => runJob('/api/public-download', { snapshot: data.snapshot, path: a.path }));
  dl.disabled = !!active || !connected || reading;
  actions.append(dl);
  const ref = { snapshot: data.snapshot, path: a.path, blob: a.blob };
  for (const b of viewerButtons(ref, a.path.toLowerCase().endsWith('.pdf') ? pdfWord('preview') : fvw('preview'))) { b.disabled = !connected || !ref.snapshot; actions.append(b); }
  const edit = button(ow('edit'), () => { orgEditing = orgEditing === a.path ? null : a.path; orgGptOpen = null; orgFilesRedraw(); });
  edit.title = ow('editTitle'); edit.setAttribute('aria-label', ow('editTitle')); edit.setAttribute('aria-expanded', String(orgEditing === a.path));
  edit.dataset.orgEdit = a.path;
  const gpt = button(ow('gpt'), () => { orgGptOpen = orgGptOpen === a.path ? null : a.path; orgEditing = null; orgFilesRedraw(); });
  gpt.title = ow('gptTitle'); gpt.setAttribute('aria-expanded', String(orgGptOpen === a.path));
  gpt.dataset.orgGpt = a.path;
  actions.append(edit, gpt);
  if (a.org) { const r = button('↺', () => orgReset(a.path)); r.title = ow('reset'); r.setAttribute('aria-label', ow('reset')); actions.append(r); }
  row.append(grip, info, actions);
  if (orgEditing === a.path) row.append(orgEditForm(a));
  if (orgGptOpen === a.path) row.append(orgGptPanel(a, c));
  return row;
}
function orgEditForm(a) {
  const form = node('form');
  form.className = 'org-form';
  const field = (label, control) => { const l = node('label'); l.append(node('span', label), control); return l; };
  const name = node('input');
  name.value = orgName(a); name.maxLength = 200; name.spellcheck = false; name.dataset.orgField = 'name';
  const course = node('select');
  course.dataset.orgField = 'course';
  const courses = [...(data?.courses || [])].sort((x, y) => (Math.min(...(x.semesters.length ? x.semesters : [99])) - Math.min(...(y.semesters.length ? y.semesters : [99]))) || x.title.localeCompare(y.title, 'el'));
  for (const c of courses) { const o = node('option', (c.semesters.length ? Math.min(...c.semesters) + 'ο · ' : '') + c.title + (c.unresolved ? ' · ?' : '')); o.value = c.id; course.append(o); }
  course.value = a.course_id;
  const year = node('input');
  year.type = 'number'; year.min = '1900'; year.max = '2200'; year.value = a.year ?? ''; year.dataset.orgField = 'year';
  const period = node('select');
  period.dataset.orgField = 'period';
  for (const [v, l] of [['', ow('same') + (a.raw_period ? ' (' + a.raw_period + ')' : '')], ['ΚΑΝ', ow('regular')], ['ΕΠΑΝ', ow('resit')]]) { const o = node('option', l); o.value = v; period.append(o); }
  period.value = ORG_PERIOD[a.raw_period] ? orgRawPeriod(a.raw_period) : '';
  const msg = node('p');
  msg.className = 'org-msg';
  msg.setAttribute('role', 'status');
  const save = button(ow('save'), async (e) => {
    e.preventDefault();
    const change = { name: name.value.trim(), course_id: course.value };
    if (year.value) change.year = Number(year.value);
    if (period.value) change.period = period.value;
    if (!orgNameValid(change.name) || (change.year !== undefined && !(Number.isInteger(change.year) && change.year >= 1900 && change.year <= 2200))) { msg.textContent = ow('failed'); return; }
    orgEditing = null;
    if (!(await orgChange(a.path, change))) { orgEditing = a.path; orgFilesRedraw(); }
  });
  save.type = 'submit';
  const cancel = button(ow('cancel'), (e) => { e.preventDefault(); orgEditing = null; orgFilesRedraw(); });
  cancel.type = 'button';
  form.onsubmit = (e) => { e.preventDefault(); save.click(); };
  form.append(field(ow('name'), name), field(ow('course'), course), field(ow('year'), year), field(ow('period'), period),
    node('p', ow('original', { p: a.path })), msg);
  const actions = node('div');
  actions.className = 'org-form-actions';
  actions.append(save, cancel);
  form.append(actions);
  setTimeout(() => name.focus(), 0);
  return form;
}

// ---------------------------------------------------------------- ChatGPT
function orgGptPanel(a, c) {
  const st = orgGptState.get(a.path) || { mode: 'convert', text: '', message: '' };
  orgGptState.set(a.path, st);
  const box = node('div');
  box.className = 'org-gpt';
  const title = node('strong', ow('gptH'));
  title.className = 'org-gpt-title';
  box.append(title);
  const say = node('p');
  say.className = 'org-msg';
  say.setAttribute('role', 'status');
  say.textContent = st.message;
  const step = (label, ...controls) => { const d = node('div'); d.className = 'org-gpt-step'; d.append(node('span', label), ...controls); return d; };
  const open = button(ow('gptOpen'), async () => {
    st.message = ow('busy'); say.textContent = st.message;
    try { const r = await api('/api/course-folders/open', { course: a.course_id, file: a.path }); st.message = ow('opened', { p: r.opened }); }
    catch (e) { st.message = e.status === 404 ? ow('gptNotCached') : e.status === 503 ? ow('noFolder') : ow('failed'); }
    say.textContent = st.message;
  });
  const chat = button(ow('gptChat'), async () => { try { await api('/api/open-guide', { key: 'chatgpt' }); } catch { st.message = ow('failed'); say.textContent = st.message; } });
  const mode = node('select');
  for (const [v, l] of [['convert', ow('modeConvert')], ['solve', ow('modeSolve')]]) { const o = node('option', l); o.value = v; mode.append(o); }
  mode.value = st.mode;
  mode.onchange = () => { st.mode = mode.value; };
  const info = () => ({ course: c.title, year: a.year, period: a.raw_period, name: orgName(a) });
  const copy = button(ow('copyPrompt'), async () => {
    try { await navigator.clipboard.writeText(orgPrompt(st.mode, info(), lang === 'el')); st.message = ow('copied'); }
    catch { st.message = ow('copyFailed'); }
    say.textContent = st.message;
  });
  const area = node('textarea');
  area.rows = 6; area.value = st.text; area.placeholder = ow('paste'); area.setAttribute('aria-label', ow('paste'));
  area.oninput = () => { st.text = area.value; };
  const create = button(ow('create'), async () => {
    if (!st.text.trim()) { st.message = ow('emptyPaste'); say.textContent = st.message; return; }
    const note = ow('aiNote', { mode: ow(st.mode === 'solve' ? 'aiSolve' : 'aiConvert'), date: new Date().toISOString().slice(0, 10) });
    const title = orgName(a).replace(/\.[A-Za-z0-9]{1,5}$/, '') + (st.mode === 'solve' ? ' · λύση' : '');
    try {
      const d = await api('/api/documents/from-text', { title: title.slice(0, 200), course_id: c.id, course_title: c.title, year: a.year ? String(a.year) : '', period: a.period || '',
        exam_label: '', problem: '', lang: lang === 'el' ? 'el' : 'en', text: note + '\n\n' + orgStripFences(st.text) });
      try { await api('/api/documents/statement', { id: d.id, expected: d.revision, source: { public: { path: a.path, blob: a.blob } } }); } catch { /* the solution stays without a statement */ }
      st.text = ''; st.message = ow('created', { t: d.title });
      if (typeof docsRefresh === 'function') await docsRefresh();
      if (typeof docsOpenEditor === 'function') docsOpenEditor(d.id);
    } catch (e) { st.message = ow('failed'); }
    say.textContent = st.message;
  });
  const privacy = node('p', ow('privacy'));
  privacy.className = 'org-note';
  box.append(step(ow('gpt1'), open, chat), step(ow('gpt2'), mode, copy), step(ow('gpt3')), area, create, say, privacy);
  return box;
}

// ---------------------------------------------------------------- course folders
async function orgOpenFolder(course, say) {
  orgMessage = ow('busy'); orgDrawAll(); if (say) say(orgMessage);
  try { const r = await api('/api/course-folders/open', { course }); orgMessage = orgReportText(r) + ' · ' + ow('opened', { p: r.opened }); }
  catch (e) { orgMessage = e.status === 503 ? ow('noFolder') : ow('failed'); }
  orgDrawAll(); if (say) say(orgMessage);
}
async function orgBuild() {
  orgMessage = ow('busy'); orgDrawAll();
  try { orgMessage = orgReportText(await api('/api/course-folders/build', { course: null })); } catch { orgMessage = ow('failed'); }
  orgDrawAll();
}
function orgReportText(r) { return ow('report', { w: r.written, u: r.unchanged, r: r.removed, k: r.kept?.length ? ow('kept', { n: r.kept.length }) : '' }); }
function orgFolderButton(c) {
  const b = button(ow('folder'), () => orgOpenFolder(c.id, (m) => { b.title = m; orgToast(m); }));
  b.title = ow('folderTitle');
  b.className = 'org-folder';
  return b;
}

// ---------------------------------------------------------------- the Organize view
function organizePanel(panel) { orgPanels.add(panel); orgDraw(panel); }
function orgDrawAll() { for (const p of [...orgPanels]) { if (!p.isConnected) { orgPanels.delete(p); continue; } orgDraw(p); } }
function orgDraw(panel) {
  // D368: the page is a quiet head and four cards (the same classes as the Forum and the planner), the same nodes, ids and handlers as before.
  const root = node('div');
  root.className = 'org-root';
  const head = node('div');
  head.className = 'planner-head';
  head.append(node('h2', ow('organize')), node('p', ow('intro')));
  root.append(head);
  const folders = plannerCard(root, ow('foldersH'));
  folders.append(node('p', ow('foldersP')));
  const actions = node('div');
  actions.className = 'org-form-actions';
  const openAll = button(ow('openAll'), () => orgOpenFolder(null));
  openAll.id = 'org-open-all';
  const update = button(ow('update'), orgBuild);
  update.id = 'org-update';
  actions.append(openAll, update);
  const msg = node('p', orgMessage);
  msg.className = 'org-msg'; msg.id = 'org-message'; msg.setAttribute('role', 'status');
  folders.append(actions, msg);
  const items = orgValue.items, raw = new Map((data?.artifactsRaw || []).map((a) => [a.path, a]));
  const changes = plannerCard(root, ow('changesH', { n: items.length }));
  if (!items.length) changes.append(node('p', ow('none')));
  for (const i of items) {
    const a = raw.get(i.path), shown = a ? orgApplyOne(a, i, orgCourseOf) : null;
    const row = node('div');
    row.className = 'org-change';
    const what = node('span', (i.name || orgBase(i.path)) + (shown ? ' · ' + (orgCourseOf(shown.course_id)?.title || shown.course_id) + ' · ' + (shown.year ?? ow('noYear')) + ' · ' + (shown.raw_period || ow('noPeriod')) : ''));
    const from = node('small', i.path + (!a ? ' — ' + ow('gone') : shown.org.stale ? ' — ' + ow('stale') : ''));
    const info = node('div');
    info.className = 'org-info';
    info.append(what, from);
    const acts = node('div');
    acts.className = 'org-actions';
    if (shown) acts.append(button('→', () => workspaceOpen('course', shown.course_id)));
    acts.append(button(ow('reset'), () => orgReset(i.path)));
    row.append(info, acts);
    changes.append(row);
  }
  if (items.length) changes.append(button(ow('resetAll'), () => { if (confirm(ow('confirmAll'))) orgSave(() => []); }));
  if (typeof annOverview === 'function') { // D127: comments on PDFs; its first node is its heading, which becomes the card's
    const [title, ...rows] = annOverview();
    plannerCard(root, title.textContent).append(...rows);
  }
  const proposal = plannerCard(root, ow('proposalH'));
  proposal.append(node('p', ow('proposalP')));
  const text = orgProposalText(items, data || {});
  const pre = node('pre', text);
  pre.className = 'org-proposal'; pre.id = 'org-proposal'; pre.tabIndex = 0;
  const copy = button(ow('copy'), async () => { try { await navigator.clipboard.writeText(text); copy.textContent = ow('copied'); } catch { copy.textContent = ow('copyFailed'); } });
  copy.id = 'org-copy';
  proposal.append(copy, pre);
  panel.replaceChildren(root);
}
