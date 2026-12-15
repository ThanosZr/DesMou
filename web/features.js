'use strict';
// USER D216: what DesMou does. Mplas asked for a button on the left with the basic features
// ("files of this kind can be uploaded and read", "LaTeX files can be made from Markdown files",
// "the basics"); the owner asked that the Navigator help in Greek, recommend and show the
// features step by step. One registry serves both: the "✨ What DesMou does" view (kind
// `features`) and the Navigator (its guides, the `features`/`feature` intents and the next-step
// chips). Every sentence here says what the code does today; what depends on this computer
// (the PDF renderer, TeX, the offline assets, a packaged build, the chat relay, the Forum
// address) is read from GET /api/features and the settings, never assumed. Nothing here runs a
// change: "Open" opens a view, "Show me" highlights the screen step by step.
// The file types come from the code: desmou/api/inbox.py `sniff` and desmou/api/file_view.py
// `describe` (tests/test_features.py checks every extension against them).
const FEATURE_FORMATS = [
  { kind: 'pdf', ext: ['pdf'], en: 'pages in the sandboxed PDF viewer, with comments beside a page', el: 'σελίδες στον απομονωμένο viewer PDF, με σχόλια δίπλα σε κάθε σελίδα' },
  { kind: 'image', ext: ['png', 'jpg', 'jpeg', 'gif', 'webp'], en: 'shown with zoom and rotation, with comments beside them', el: 'προβολή με μεγέθυνση και περιστροφή, με σχόλια δίπλα' },
  { kind: 'text', ext: ['md', 'markdown'], en: 'Markdown, rendered or as its source', el: 'Markdown, με απόδοση ή ως πηγή' },
  { kind: 'text', ext: ['tex', 'bib', 'cls', 'sty'], en: 'LaTeX and BibTeX, as text', el: 'LaTeX και BibTeX, ως κείμενο' },
  { kind: 'text', ext: ['txt', 'csv', 'tsv', 'json', 'xml', 'log', 'html', 'css', 'ini', 'cfg', 'yaml', 'yml', 'm', 'c', 'h', 'cpp', 'java'], en: 'text in UTF-8, UTF-16 or old Greek Windows-1253 (the first 1 MiB)', el: 'κείμενο σε UTF-8, UTF-16 ή παλιό ελληνικό Windows-1253 (το πρώτο 1 MiB)' },
  { kind: 'archive', ext: ['zip', 'docx', 'xlsx', 'pptx', 'odt', 'ods', 'odp', 'epub'], en: 'ZIP, Office and OpenDocument: the list of what they contain (their text is not shown yet; nothing is unpacked)', el: 'ZIP, Office και OpenDocument: η λίστα του περιεχομένου τους (το κείμενό τους δεν φαίνεται ακόμη· τίποτα δεν αποσυμπιέζεται)' },
  { kind: 'other', ext: ['gz', '7z', 'rar', 'bz2', 'xz'], en: 'other archives: name, size, type and SHA-256 only', el: 'άλλα συμπιεσμένα: μόνο όνομα, μέγεθος, τύπος και SHA-256' },
];
const FEATURE_SECTIONS = [
  { id: 'files', icon: '📂', en: 'Files', el: 'Αρχεία' },
  { id: 'docs', icon: '📝', en: 'Documents', el: 'Έγγραφα' },
  { id: 'courses', icon: '🎓', en: 'Courses', el: 'Μαθήματα' },
  { id: 'planner', icon: '📅', en: 'Planner', el: 'Planner' },
  { id: 'search', icon: '🔍', en: 'Search and the Navigator', el: 'Αναζήτηση και Navigator' },
  { id: 'community', icon: '💬', en: 'Forum, Discord and Chat', el: 'Forum, Discord και Chat' },
  { id: 'github', icon: '🔀', en: 'GitHub workflow', el: 'Ροή GitHub' },
  { id: 'package', icon: '📦', en: 'The executable', el: 'Εκτελέσιμο' },
];
// A step of a tour: the element to light up (a CSS selector), the view to open first, the words.
const FS = (target, view, en, el) => ({ target, view, en, el });
// A feature: id, section, icon, title and one sentence (EN/EL); `open`: {view, section?} (a view
// kind of desmou/core/docking.py, the Help section to focus) or {call} (a page function);
// `tour`: its own steps, or `guide`: an existing Navigator guide (no second copy);
// `cues`: words of a "how do I…" question (the guide); `keys`: words that name the feature in
// any request (a string, or an array whose words must all be there); `ask`: a request that
// names it (EN/EL; the next-step chips ask it); `next`: features that come after it.
const FEATURES = [
  // ---------------------------------------------------------------- files
  { id: 'import', section: 'files', icon: '📥', title: { en: 'Bringing files in', el: 'Εισαγωγή αρχείων' },
    text: { en: 'Drop a file on DesMou or use Inbox → “Choose files”; what you download in DesMou’s Forum, Discord and GitHub windows lands there too. Up to 64 MiB a file.',
      el: 'Σύρε ένα αρχείο πάνω στο DesMou ή πάτα Εισερχόμενα → «Επιλογή αρχείων»· ό,τι κατεβάζεις στα παράθυρα Forum, Discord και GitHub του DesMou έρχεται κι αυτό εκεί. Έως 64 MiB ανά αρχείο.' },
    open: { view: 'inbox' }, cues: ['ανεβ', 'εισαγ', 'import', 'upload', 'drop', 'αρχει', 'file', 'pdf', ['προσθ', 'αρχει'], ['προσθ', 'pdf'], ['φερν', 'αρχει'], ['φερω', 'αρχει'], ['add', 'file'], ['bring', 'file']],
    keys: ['ανεβασμ', 'εισαγωγη αρχει', 'import file', ['ανεβ', 'αρχει'], ['ανεβ', 'pdf']],
    ask: { en: 'how do I bring a file in?', el: 'πώς ανεβάζω ένα αρχείο;' }, next: ['formats', 'attach'],
    tour: [FS('#inbox', null, 'Inbox: every file you bring in or download in a DesMou window.', 'Εισερχόμενα: κάθε αρχείο που φέρνεις ή κατεβάζεις σε παράθυρο του DesMou.'),
      FS('.inbox-drop', 'inbox', 'Drop files here (or anywhere on DesMou), or choose them; up to 64 MiB each.', 'Άφησε εδώ αρχεία (ή οπουδήποτε στο DesMou) ή διάλεξέ τα· έως 64 MiB το καθένα.'),
      FS('.inbox-entry', 'inbox', 'Each file: preview it, attach it to a course, use it in a solution, or discard it. DesMou never runs a file.', 'Κάθε αρχείο: προβολή, επισύναψη σε μάθημα, χρήση σε λύση ή απόρριψη. Το DesMou δεν εκτελεί ποτέ αρχεία.')] },
  { id: 'formats', section: 'files', icon: '📄', title: { en: 'Files DesMou reads', el: 'Ποια αρχεία διαβάζονται' },
    text: { en: 'PDF, images (PNG, JPEG, GIF, WebP), text, Markdown and LaTeX open inside DesMou; of ZIP and Office files (DOCX, XLSX, PPTX, ODT…) you see the list of what they contain. Programs and scripts are never run.',
      el: 'PDF, εικόνες (PNG, JPEG, GIF, WebP), κείμενο, Markdown και LaTeX ανοίγουν μέσα στο DesMou· από ZIP και Office (DOCX, XLSX, PPTX, ODT…) βλέπεις τη λίστα του περιεχομένου. Προγράμματα και scripts δεν εκτελούνται ποτέ.' },
    open: { view: 'inbox' }, cues: ['μορφ', 'τυπο αρχει', 'τι αρχει', 'ποια αρχει', 'διαβαζ', 'docx', 'word', 'xlsx', 'pptx', 'odt', 'epub', 'zip', 'format', 'file type', 'which files'],
    keys: ['τι αρχει', 'ποια αρχει', 'μορφεσ αρχει', 'τυπουσ αρχει', 'τυποι αρχει', 'docx', 'word', 'xlsx', 'pptx', 'odt', 'epub', 'excel', 'powerpoint', 'libreoffice', 'file types', 'which files', 'formats', 'διαβαζει', ['ανοιγει', 'αρχει'], ['κανει', 'αρχει']],
    // D221: "βλέπει αρχεία rar;", "διαβάζει json;": a verb of opening or reading with a file type (any listed extension, or the name of its program).
    match: (q) => !q.courses.length && navHas(q, FEAT_READ) && featFileWord(q),
    ask: { en: 'which files can DesMou read?', el: 'τι αρχεία διαβάζει το DesMou;' }, next: ['import', 'pdf'],
    tour: [FS('#inbox', null, 'Open the Inbox: bring a file in first.', 'Άνοιξε τα Εισερχόμενα: φέρε πρώτα ένα αρχείο.'),
      FS('[data-viewer-open]', 'inbox', '“Preview” shows the file inside DesMou: PDF, image, text, Markdown, LaTeX, or the list of an archive or Office file.', 'Η «Προβολή» δείχνει το αρχείο μέσα στο DesMou: PDF, εικόνα, κείμενο, Markdown, LaTeX ή τη λίστα ενός συμπιεσμένου ή Office αρχείου.')] },
  { id: 'pdf', section: 'files', icon: '📕', title: { en: 'PDF viewer', el: 'Προβολή PDF' },
    text: { en: 'PDFs open page by page in DesMou’s sandboxed viewer, also in a separate window. If its renderer is missing, “Install the PDF renderer” installs it from inside DesMou, and “Open in Chromium’s viewer” shows the PDF meanwhile.', el: 'Τα PDF ανοίγουν σελίδα-σελίδα στον απομονωμένο (sandboxed) viewer του DesMou, και σε ξεχωριστό παράθυρο. Αν λείπει ο renderer, η «Εγκατάσταση του renderer PDF» τον βάζει μέσα από το DesMou, και το «Άνοιγμα στον viewer του Chromium» δείχνει το PDF στο μεταξύ.' },
    open: { view: 'help', section: 'pdf' }, need: 'pdf', cues: ['pdf', 'βλεπ', 'προβολ', 'viewer', 'renderer', 'view'],
    keys: ['pdf viewer', 'renderer', 'προβολη pdf', ['βλεπ', 'pdf'], ['ανοιγ', 'pdf']],
    ask: { en: 'how do I view a PDF?', el: 'πώς βλέπω ένα pdf;' }, next: ['comments', 'attach'],
    tour: [FS('#courses', null, 'Open a course from the list on the left (or a file of the Inbox).', 'Άνοιξε ένα μάθημα από τη λίστα αριστερά (ή ένα αρχείο από τα Εισερχόμενα).'),
      FS('[data-viewer-open]', null, '“Preview” opens the PDF in its own view.', 'Η «Προβολή» ανοίγει το PDF σε δικό του view.'),
      FS('[data-dock-action="detach"]', null, '⧉ moves the view to a separate window.', 'Το ⧉ μεταφέρει το view σε ξεχωριστό παράθυρο.')] },
  { id: 'comments', section: 'files', icon: '🗨️', title: { en: 'Comments on PDFs and images', el: 'Σχόλια σε PDF και εικόνες' },
    text: { en: 'Beside a PDF page or an image you write notes that stay on this computer; the Navigator finds them.', el: 'Δίπλα σε μια σελίδα PDF ή μια εικόνα γράφεις σημειώσεις που μένουν σε αυτόν τον υπολογιστή· ο Navigator τις βρίσκει.' },
    open: { view: 'help', section: 'pdf' }, need: 'pdf-or-image', cues: ['σχολι', 'comment', 'annotat'],
    keys: ['σχολια σε pdf', 'σχολια σε εικον', 'annotation', ['γραψ', 'σχολι'], ['γραφ', 'σχολι']],
    ask: { en: 'how do I comment on a PDF?', el: 'πώς γράφω σχόλια σε ένα pdf;' }, next: ['pdf'],
    tour: [FS('[data-viewer-open]', null, 'Open a PDF or an image with “Preview”.', 'Άνοιξε ένα PDF ή μια εικόνα με την «Προβολή».'),
      FS('.ann-stage', null, 'The comments panel is beside the page: write, and it is kept here only.', 'Το πάνελ σχολίων είναι δίπλα στη σελίδα: γράψε, και μένει μόνο εδώ.')] },
  // USER D230 (5), D231 (4): the editor's abilities in every PDF view (web/pdftools.js).
  { id: 'pdftools', section: 'files', icon: '🖍', title: { en: 'Find, copy and draw in a PDF', el: 'Εύρεση, αντιγραφή και σχέδιο σε PDF' },
    text: { en: 'In every PDF view: Ctrl+F finds words (accents ignored), the page’s text is selected and copied, a highlighter, a pen, text boxes and pictures (choose, drop or paste a PNG or JPEG) stay on this computer (the PDF is not changed), “📄 Export PDF” makes a new PDF with them on its pages, and “✍️ New solution beside” opens the editor next to the PDF.', el: 'Σε κάθε προβολή PDF: το Ctrl+F βρίσκει λέξεις (χωρίς τόνους), το κείμενο της σελίδας επιλέγεται και αντιγράφεται, μαρκαδόρος, πένα, πλαίσια κειμένου και εικόνες (διάλεξε, σύρε ή κάνε επικόλληση PNG ή JPEG) μένουν σε αυτόν τον υπολογιστή (το PDF δεν αλλάζει), η «📄 Εξαγωγή PDF» φτιάχνει νέο PDF με αυτά πάνω στις σελίδες, και το «✍️ Νέα λύση δίπλα» ανοίγει τον editor δίπλα στο PDF.' },
    open: { view: 'help', section: 'pdf' }, need: 'pdf', cues: ['μαρκαδορ', 'highlight', 'υπογραμμ', ['σχεδ', 'pdf'], ['ζωγραφ', 'pdf'], ['draw', 'pdf'], ['λεξ', 'pdf'], ['κειμεν', 'pdf'], ['αντιγρ', 'pdf'], ['copy', 'pdf'], ['find', 'pdf']],
    keys: ['ευρεση σε pdf', 'αναζητηση σε pdf', 'find in a pdf', 'μαρκαδορος', 'highlighter', ['λεξ', 'pdf'], ['αντιγρ', 'κειμεν'], ['πενα', 'pdf']],
    ask: { en: 'how do I highlight in a PDF?', el: 'πώς υπογραμμίζω σε ένα pdf;' }, next: ['comments', 'editor'],
    tour: [FS('[data-viewer-open]', null, 'Open a PDF with “Preview”.', 'Άνοιξε ένα PDF με την «Προβολή».'),
      FS('.pt-bar', null, 'Above the page: 🔍 Find (Ctrl+F), 𝙸 Text to select and copy, the highlighter, the pen, text boxes, the eraser and ✍️ New solution beside.', 'Πάνω από τη σελίδα: 🔍 Εύρεση (Ctrl+F), 𝙸 Κείμενο για επιλογή και αντιγραφή, μαρκαδόρος, πένα, πλαίσια κειμένου, γόμα και ✍️ Νέα λύση δίπλα.')] },
  { id: 'attach', section: 'files', icon: '📎', title: { en: 'Files on a course', el: 'Αρχεία σε μάθημα' },
    text: { en: 'A file of the Inbox is attached to a course, an exam and a problem: DesMou keeps a private copy and shows it on the course page.', el: 'Ένα αρχείο των Εισερχομένων επισυνάπτεται σε μάθημα, εξέταση και θέμα: το DesMou κρατά ιδιωτικό αντίγραφο και το δείχνει στη σελίδα του μαθήματος.' },
    open: { view: 'inbox' }, cues: ['επισυναπ', 'attach', 'σε μαθημα', 'στο μαθημα', 'αποθηκευ', ['βαζ', 'αρχει', 'μαθημ'], ['βαλ', 'αρχει', 'μαθημ'], ['προσθ', 'αρχει', 'μαθημ'], ['add', 'file', 'course']],
    keys: ['επισυναψ', 'attach', ['αποθηκευ', 'αρχει']],
    ask: { en: 'how do I attach a file to a course?', el: 'πώς επισυνάπτω ένα αρχείο σε μάθημα;' }, next: ['folders'],
    tour: [FS('#inbox', null, 'Open the Inbox.', 'Άνοιξε τα Εισερχόμενα.'),
      FS('.inbox-attach', 'inbox', '“Attach…”: choose the course, the exam and the problem.', '«Επισύναψη…»: διάλεξε μάθημα, εξέταση και θέμα.')] },
  // ---------------------------------------------------------------- documents
  { id: 'megakar', section: 'docs', icon: '📚', title: { en: 'MegaKAR', el: 'MegaKAR' },
    text: { en: 'Knowledge & Academic Resources. Open studies and notes from Home. Choose a course for past papers, shared solutions and discussion with other students. Your own notes and drafts stay on this device.',
      el: 'Knowledge & Academic Resources. Άνοιξε τις μελέτες και τις σημειώσεις σου από την Αρχική. Σε κάθε μάθημα θα βρεις παλιά θέματα, λύσεις της κοινότητας και συζητήσεις με συμφοιτητές. Οι σημειώσεις και τα πρόχειρά σου μένουν στη συσκευή σου.' },
    open: { call: 'studyLibrary' }, cues: ['megakar'], keys: ['megakar', 'knowledge academic resources'],
    ask: { en: 'what is MegaKAR?', el: 'τι είναι το MegaKAR;' }, next: ['exams', 'editor', 'github'] },
  { id: 'editor', section: 'docs', icon: '✍️', title: { en: 'Solutions in Markdown and LaTeX', el: 'Λύσεις σε Markdown και LaTeX' },
    text: { en: 'The editor is in “Documents · Editor” on the left: a new Markdown or LaTeX solution, saved as you type, with a preview of the formulas (KaTeX). From a PDF: “✍️ New solution beside”.', el: 'Ο editor είναι στα «Έγγραφα · Editor» αριστερά: νέα λύση Markdown ή LaTeX, με αυτόματη αποθήκευση και προεπισκόπηση των τύπων (KaTeX). Από ένα PDF: «✍️ Νέα λύση δίπλα».' },
    open: { view: 'docs' }, need: 'katex', cues: ['γραψ', 'γραφ', 'λυσ', 'write', 'markdown', 'latex', 'editor'], /* not 'solution': “upload a solution” is the upload guide */
    keys: ['editor', 'νεα λυση', 'new solution', ['γραψ', 'λυσ'], ['γραφ', 'λυσ'], ['write', 'solution']],
    ask: { en: 'how do I write a solution?', el: 'πώς γράφω μια λύση;' }, next: ['md2tex', 'equation', 'print'],
    tour: [FS('#docs', null, 'Documents · Editor: your solutions and LaTeX projects.', 'Έγγραφα · Editor: οι λύσεις και τα έργα LaTeX σου.'),
      FS('[data-docs-new="markdown"]', 'docs', '“New solution · Markdown”: text with $…$ formulas and a live preview.', '«Νέα λύση · Markdown»: κείμενο με τύπους $…$ και ζωντανή προεπισκόπηση.'),
      FS('[data-docs-new="latex"]', 'docs', '“New solution · LaTeX”: a .tex project with DesMou’s preamble.', '«Νέα λύση · LaTeX»: έργο .tex με το preamble του DesMou.')] },
  // USER D179 (b), D240: image → LaTeX with an optional local model (Pix2Text-MFR, MIT), installed on a click.
  { id: 'ocr', section: 'docs', icon: '📷', title: { en: 'Image → LaTeX', el: 'Εικόνα → LaTeX' },
    text: { en: 'Drop or paste a picture of an equation (a screenshot, a photo, a file) in “Image → equation”, on the equation builder or on a solution; or drag a box around a formula in a PDF view. A local model reads it as LaTeX for you to check, then copy it, put it into the open solution or into the builder. Nothing leaves this computer.', el: 'Σύρε ή επικόλλησε μια εικόνα με εξίσωση (στιγμιότυπο, φωτογραφία, αρχείο) στο «Εικόνα → εξίσωση», πάνω στον builder εξισώσεων ή πάνω σε μια λύση· ή σύρε ένα πλαίσιο γύρω από έναν τύπο σε μια προβολή PDF. Ένα τοπικό μοντέλο τον διαβάζει ως LaTeX για να τον ελέγξεις και μετά τον αντιγράφεις, τον βάζεις στην ανοιχτή λύση ή στον builder. Τίποτα δεν φεύγει από τον υπολογιστή.' },
    open: { view: 'imgtex' }, need: 'ocr', cues: ['ocr', ['εξισωσ', 'εικον'], ['equation', 'image'], ['screenshot', 'equation'], ['drag', 'drop'], ['εικον', 'latex'], ['φωτογραφ', 'latex'], ['image', 'latex'], ['εικον', 'τυπ'], ['photo', 'formula']],
    keys: ['ocr', 'εικονα σε latex', 'image to latex', ['εικον', 'latex'], ['image', 'latex']],
    ask: { en: 'how do I turn an image into LaTeX?', el: 'πώς κάνω μια εικόνα latex;' }, next: ['equation', 'pdftools'],
    tour: [FS('[data-imgtex-drop]', 'imgtex', 'Drop or paste a picture of an equation here.', 'Σύρε ή επικόλλησε εδώ μια εικόνα με εξίσωση.'),
      FS('[data-viewer-open]', null, 'Or open a PDF with “Preview”…', 'Ή άνοιξε ένα PDF με την «Προβολή»…'),
      FS('[data-pt-mode="ocr"]', null, '∑ Image → LaTeX, then drag a box around the formula.', '∑ Εικόνα → LaTeX, και σύρε ένα πλαίσιο γύρω από τον τύπο.')] },
  { id: 'md2tex', section: 'docs', icon: '⇢', title: { en: 'Markdown → LaTeX (.tex)', el: 'Markdown → LaTeX (.tex)' },
    text: { en: 'A Markdown solution becomes a new LaTeX document (.tex) with the editor’s “⇢ LaTeX”; the Markdown stays as it is.', el: 'Μια λύση Markdown γίνεται νέο έγγραφο LaTeX (.tex) με το «⇢ LaTeX» του editor· το Markdown μένει ως έχει.' },
    open: { view: 'docs' }, cues: ['markdown σε latex', 'markdown σε tex', 'απο markdown', 'markdown to latex', 'μετατροπ', 'μετατρεπ', 'μετατρεψ', 'convert', 'tex', 'markdown', 'latex'],
    keys: ['markdown σε latex', 'markdown σε tex', 'markdown to latex', 'md σε tex', 'απο markdown', 'μετατροπ', ['convert', 'latex'], ['convert', 'markdown'], ['μετατρεψ', 'latex'], ['μετατρεπ', 'markdown'], ['markdown', 'tex'], ['markdown', 'latex', 'σε']],
    ask: { en: 'convert Markdown to LaTeX', el: 'μετατροπή markdown σε latex' }, next: ['print', 'synctex'],
    tour: [FS('#docs', null, 'Open a Markdown solution from Documents.', 'Άνοιξε μια λύση Markdown από τα Έγγραφα.'),
      FS('[data-mt-open]', null, '“⇢ LaTeX” in the editor’s bar: preview the .tex, then create the LaTeX document.', 'Το «⇢ LaTeX» στη μπάρα του editor: δες το .tex και φτιάξε το έγγραφο LaTeX.')] },
  { id: 'print', section: 'docs', icon: '🖨️', title: { en: 'PDF and printing', el: 'PDF και εκτύπωση' },
    text: { en: 'Markdown: “Print / PDF” from the preview. LaTeX: “Compile” to PDF with the XeLaTeX, pdfLaTeX or LuaLaTeX of this computer.', el: 'Markdown: «Εκτύπωση / PDF» από την προεπισκόπηση. LaTeX: «Μεταγλώττιση» σε PDF με το XeLaTeX, pdfLaTeX ή LuaLaTeX του υπολογιστή σου.' },
    open: { view: 'docs' }, need: 'tex-latex', cues: ['εκτυπωσ', 'εκτυπων', 'τυπων', 'τυπωσ', 'print', 'pdf', 'βγαζ', 'βγαλ', 'μεταγλωττ', 'compile', 'make a pdf', 'pdf of', ['φτιαχν', 'pdf'], ['φτιαξ', 'pdf'], ['σωζ', 'pdf'], ['σωσ', 'pdf'], ['αποθηκευ', 'pdf'], ['save', 'pdf'], ['κανω', 'pdf']],
    keys: ['εκτυπωσ', 'εκτυπων', 'τυπων', 'τυπωσ', 'print', 'export pdf', ['φτιαξ', 'pdf'], ['φτιαχν', 'pdf'], ['βγαζ', 'pdf'], ['βγαλ', 'pdf'], ['κανω', 'pdf'], ['σωζ', 'pdf'], ['save', 'pdf']],
    ask: { en: 'how do I make a PDF of my solution?', el: 'πώς βγάζω pdf από τη λύση μου;' }, next: ['synctex'],
    tour: [FS('#docs', null, 'Open a solution from Documents.', 'Άνοιξε μια λύση από τα Έγγραφα.'),
      FS('[data-docs-compile]', null, 'LaTeX: “Compile” (Ctrl+Enter) makes the PDF and shows it beside the editor.', 'LaTeX: η «Μεταγλώττιση» (Ctrl+Enter) φτιάχνει το PDF και το δείχνει δίπλα στον editor.')] },
  { id: 'thesis', section: 'docs', icon: '🎓', title: { en: 'A thesis with the NTUA ECE template', el: 'Διπλωματική με το πρότυπο ΣΗΜΜΥ' },
    text: { en: 'A new LaTeX project from the NTUA ECE thesis template (ThanosZr/ntua-ece-thesis-template, MIT), installed once and offline afterwards.', el: 'Νέο έργο LaTeX από το πρότυπο διπλωματικής της ΣΗΜΜΥ (ThanosZr/ntua-ece-thesis-template, MIT), που εγκαθίσταται μία φορά και μετά δουλεύει offline.' },
    open: { view: 'docs' }, need: 'thesis', cues: ['διπλωματικ', 'thesis', 'προτυπο διπλωματ'],
    keys: ['διπλωματικ', 'thesis', 'ntua-ece-thesis'],
    ask: { en: 'a thesis with the NTUA ECE template', el: 'διπλωματική με το πρότυπο της ΣΗΜΜΥ' }, next: ['print', 'equation'],
    tour: [FS('#docs', null, 'Open Documents.', 'Άνοιξε τα Έγγραφα.'),
      FS('[data-docs-install]', 'docs', 'Offline files: install the thesis template once (and the formula preview).', 'Offline αρχεία: εγκατάστησε μία φορά το πρότυπο διπλωματικής (και την προεπισκόπηση τύπων).'),
      FS('[data-docs-new="thesis"]', 'docs', '“New thesis · NTUA ECE template”: a project with the template’s chapters.', '«Νέα διπλωματική · πρότυπο ΣΗΜΜΥ»: έργο με τα κεφάλαια του προτύπου.')] },
  { id: 'equation', section: 'docs', icon: '∑', title: { en: 'Equation builder', el: 'Βοηθός εξισώσεων' },
    text: { en: 'Ready blocks and symbols with a live preview, inserted at the cursor; from a picture of an equation through ChatGPT, on your own click.', el: 'Έτοιμα blocks και σύμβολα με ζωντανή προεπισκόπηση, στη θέση του κέρσορα· και από φωτογραφία εξίσωσης μέσω ChatGPT, με δικό σου κλικ.' },
    open: { view: 'docs' }, guide: 'equation', keys: ['βοηθοσ εξισωσ', 'εξισωσ', 'equation', 'formula'],
    ask: { en: 'equation builder', el: 'βοηθός εξισώσεων' }, next: ['table'] },
  { id: 'table', section: 'docs', icon: '▦', title: { en: 'Table builder', el: 'Βοηθός πινάκων' },
    text: { en: 'Markdown tables, LaTeX tabular, arrays and matrices from a grid, or pasted from a spreadsheet.', el: 'Πίνακες Markdown, LaTeX tabular, arrays και μητρώα από πλέγμα κελιών ή επικόλληση από λογιστικό φύλλο.' },
    open: { view: 'docs' }, guide: 'table', keys: ['βοηθοσ πινακ', 'tabular', 'table builder', ['πινακα', 'latex'], ['πινακα', 'markdown'], ['πινακεσ', 'λυσ']],
    ask: { en: 'table builder', el: 'βοηθός πινάκων' }, next: ['equation'] },
  { id: 'find', section: 'docs', icon: '🔎', title: { en: 'Find and replace', el: 'Εύρεση και αντικατάσταση' },
    text: { en: 'Ctrl+F in the editor: with or without accents and case, whole words, regular expressions, one-step undo.', el: 'Ctrl+F στον editor: με ή χωρίς τόνους και κεφαλαία, ολόκληρες λέξεις, κανονικές εκφράσεις, αναίρεση με ένα βήμα.' },
    open: { view: 'docs' }, guide: 'find', keys: ['ευρεσ', 'αντικατασ', 'find and replace', 'replace', ['αλλαξ', 'παντου'], ['αλλαζ', 'παντου'], ['λεξ', 'παντου'], ['word', 'everywhere']],
    cues: ['παντου', 'everywhere', ['αλλαζ', 'λεξ'], ['αλλαξ', 'λεξ'], ['αλλαζ', 'φρασ'], ['αλλαξ', 'φρασ'], ['βρισκ', 'λεξ'], ['βρω', 'λεξ'], ['replace', 'word'], ['change', 'word']],
    ask: { en: 'find and replace', el: 'εύρεση και αντικατάσταση' }, next: ['synctex'] },
  { id: 'synctex', section: 'docs', icon: '↔', title: { en: 'PDF ↔ source', el: 'PDF ↔ πηγή' },
    text: { en: 'Ctrl+J goes from the line to its place in the PDF, a double click on the PDF back to the line (LaTeX after a compile; Markdown with the preview).', el: 'Ctrl+J από τη γραμμή στο σημείο της στο PDF, διπλό κλικ στο PDF πίσω στη γραμμή (LaTeX μετά τη μεταγλώττιση· Markdown με την προεπισκόπηση).' },
    open: { view: 'docs' }, need: 'tex-latex', guide: 'sync', keys: ['synctex', 'ctrl j', 'ctrl+j', 'pdf στην πηγη', 'πηγη στο pdf', 'pdf to the source', 'source to the pdf', 'inverse search', 'forward search', ['pdf', 'πηγ', 'γραμμ']],
    ask: { en: 'from the PDF to the source', el: 'από το pdf στην πηγή' }, next: ['print'] },
  // ---------------------------------------------------------------- courses
  { id: 'catalogue', section: 'courses', icon: '📚', title: { en: 'Course catalogue', el: 'Κατάλογος μαθημάτων' },
    text: { en: 'The courses of the study guide in the list on the left, with search; “Refresh public sources” brings what is new, “Read local cache” works offline.', el: 'Τα μαθήματα του οδηγού σπουδών στη λίστα αριστερά, με αναζήτηση· η «Ενημέρωση δημόσιων πηγών» φέρνει τα νέα, η «Ανάγνωση τοπικής cache» δουλεύει offline.' },
    open: { view: 'help', section: 'study' }, need: 'catalogue', cues: ['ενημερωσ', 'ενημερων', 'ανανεωσ', 'ανανεων', 'refresh', 'καταλογ', 'offline', 'χωρισ internet', ['φερν', 'μαθημ'], ['καινουργ', 'μαθημ'], ['νεα', 'μαθημ'], ['new', 'courses']],
    keys: ['ανανεωσ', 'refresh', 'δημοσιων πηγων', 'καταλογ', ['ενημερ', 'μαθημ'], ['χωρισ', 'internet'], 'offline'],
    ask: { en: 'refresh the public sources', el: 'ανανέωση δημόσιων πηγών' }, next: ['coursemap', 'exams'],
    tour: [FS('#query', null, 'Search the course list (with or without accents).', 'Αναζήτηση στη λίστα μαθημάτων (με ή χωρίς τόνους).'),
      FS('#courses', null, 'Every course of the study guide; a click opens its page.', 'Κάθε μάθημα του οδηγού σπουδών· με ένα κλικ ανοίγει η σελίδα του.'),
      FS('#sync', null, '“Refresh public sources” fetches the approved public sources; “Read local cache” needs no network.', 'Η «Ενημέρωση δημόσιων πηγών» φέρνει τις εγκεκριμένες δημόσιες πηγές· η «Ανάγνωση τοπικής cache» δεν θέλει δίκτυο.')] },
  { id: 'coursemap', section: 'courses', icon: '🗺️', title: { en: 'Course map', el: 'Χάρτης μαθημάτων' },
    text: { en: 'Every course by semester and flow, with filters, in its own view.', el: 'Όλα τα μαθήματα ανά εξάμηνο και ροή, με φίλτρα, σε δικό τους view.' },
    open: { view: 'coursemap' }, cues: ['χαρτ', 'course map'], keys: ['course map', ['χαρτ', 'μαθηματ', 'δειχν'], ['χαρτ', 'μαθηματ', 'τι']],
    ask: { en: 'what does the course map show?', el: 'τι δείχνει ο χάρτης μαθημάτων;' }, next: ['exams'],
    tour: [FS('#cm-head', null, 'The course map in the sidebar, or in its own view.', 'Ο χάρτης μαθημάτων στο πλαϊνό μενού ή σε δικό του view.')] },
  { id: 'connections', section: 'courses', icon: '🕸️', title: { en: 'Map of connections', el: 'Χάρτης συνδέσεων' },
    text: { en: 'A course, its exam sessions, papers, your solutions, its chat channel, Forum and statistics as a tree you walk with the arrow keys; every node has its card.', el: 'Ένα μάθημα, οι εξεταστικές του, τα θέματα, οι λύσεις σου, το κανάλι του στο chat, το Forum και τα στατιστικά ως δέντρο που περπατάς με τα βέλη· κάθε κόμβος έχει την κάρτα του.' },
    open: { view: 'connections' }, cues: [['χαρτ', 'συνδεσ'], ['map', 'connections']], keys: ['map of connections', ['χαρτ', 'συνδεσ'], ['συνδεσ', 'μαθημ', 'δειχν']],
    ask: { en: 'what does the map of connections show?', el: 'τι δείχνει ο χάρτης συνδέσεων;' }, next: ['coursemap', 'exams'] },
  { id: 'exams', section: 'courses', icon: '🗓️', title: { en: 'Exams by year and period', el: 'Εξετάσεις ανά έτος και περίοδο' },
    text: { en: 'On a course page, a table of years and periods with schedule records and files, and filters.', el: 'Στη σελίδα κάθε μαθήματος, πίνακας με έτη και περιόδους, εγγραφές προγράμματος και αρχεία, με φίλτρα.' },
    open: { view: 'help', section: 'study' }, need: 'catalogue', guide: 'exams', keys: [['ανα ετ', 'περιοδ'], ['θεμα', 'περιοδ'], ['εξετασ', 'ανα ετ'], ['exam', 'year', 'period']],
    ask: { en: 'exams by year and period', el: 'θέματα ανά έτος και περίοδο' }, next: ['folders', 'editor'] },
  { id: 'folders', section: 'courses', icon: '📁', title: { en: 'Course folder', el: 'Φάκελος μαθήματος' },
    text: { en: '“📁 Course folder” on a course page opens, on your computer, the folder with the course’s files (the cache and yours).', el: 'Ο «📁 Φάκελος μαθήματος» στη σελίδα ενός μαθήματος ανοίγει στον υπολογιστή σου τον φάκελο με τα αρχεία του (της cache και τα δικά σου).' },
    open: { view: 'organize' }, cues: ['φακελ', 'folder'], keys: ['φακελο του μαθημ', 'φακελοσ μαθημ', 'φακελοσ του μαθημ', 'course folder'],
    ask: { en: 'how do I open the course folder?', el: 'πώς ανοίγω τον φάκελο του μαθήματος;' }, next: ['organize'],
    tour: [FS('#courses', null, 'Open a course.', 'Άνοιξε ένα μάθημα.'),
      FS('.course-context>.org-folder', null, '“📁 Course folder” opens its folder on your computer.', 'Ο «📁 Φάκελος μαθήματος» ανοίγει τον φάκελό του στον υπολογιστή σου.')] },
  { id: 'organize', section: 'courses', icon: '🗂️', title: { en: 'Organizing exam files', el: 'Οργάνωση αρχείων' },
    text: { en: 'Rename exam files and move them between courses, years and periods for yourself (the repository does not change); Organize lists the changes and a git mv proposal.', el: 'Μετονομάζεις αρχεία θεμάτων και τα μετακινείς σε μαθήματα, έτη και περιόδους για σένα (το αποθετήριο δεν αλλάζει)· η Οργάνωση δείχνει τις αλλαγές και πρόταση git mv.' },
    open: { view: 'organize' }, cues: ['οργανων', 'οργανωσ', 'μετονομ', 'rename', 'organiz'], keys: [['οργανωσ', 'αρχει'], ['μετονομ', 'αρχει']],
    ask: { en: 'how do I organize the files of a course?', el: 'πώς οργανώνω τα αρχεία ενός μαθήματος;' }, next: ['folders'],
    tour: [FS('#organize', null, 'Organize: your names and places of the exam files.', 'Οργάνωση: τα δικά σου ονόματα και θέσεις των αρχείων θεμάτων.')] },
  // USER D247/D249: the open views grouped by course, under the course in the sidebar.
  { id: 'grouping', section: 'courses', icon: '🧺', title: { en: 'Open views by course', el: 'Ανοιχτά ανά μάθημα' },
    text: { en: 'What you open for a course (its page, PDFs, solutions, Documents · Editor) stays together: a coloured chip in the tabs and the “Open” list under the course in the sidebar, and the other courses fold away. View ▸ group by course, by kind or by hand; “Gather every window here”.', el: 'Ό,τι ανοίγεις για ένα μάθημα (σελίδα, PDF, λύσεις, Έγγραφα · Editor) μένει μαζί: χρωματιστό chip στις καρτέλες και η λίστα «Ανοιχτά» κάτω από το μάθημα στην πλαϊνή στήλη, και τα άλλα μαθήματα συμπτύσσονται. Προβολή ▸ ομαδοποίηση ανά μάθημα, ανά είδος ή χειροκίνητα· «Μάζεμα όλων των παραθύρων εδώ».' },
    open: { call: 'dockGroupingMenu' }, cues: ['ομαδοποι', 'ομαδοπ', 'χαοσ', 'μαζεψ', 'μαζεμα', 'τακτοποι', 'group', 'gather'],
    keys: ['ομαδοποιησ', ['ομαδοποι', 'ανοιχτ'], ['ομαδ', 'καρτελ'], ['ομαδ', 'παραθυρ'], ['πολλα', 'παραθυρα'], ['ανοιχτ', 'ανα μαθημα'], ['group', 'views'], ['group', 'tabs'], ['group', 'windows'], 'gather the windows', 'open views by course'],
    ask: { en: 'group the open views by course', el: 'ομαδοποίηση των ανοιχτών ανά μάθημα' }, next: ['catalogue'],
    tour: [FS('#view-menu', null, 'View: group the open views by course, by kind or by hand, and gather every window into the main one.', 'Προβολή: ομαδοποίηση των ανοιχτών ανά μάθημα, ανά είδος ή χειροκίνητα, και μάζεμα όλων των παραθύρων στο κύριο.')] },
  // ---------------------------------------------------------------- planner
  { id: 'planner', section: 'planner', icon: '📅', title: { en: 'Personal planner', el: 'Προσωπικός planner' },
    text: { en: 'Exam schedule, study plans, tasks, notes and favourites, on this device only.', el: 'Πρόγραμμα εξετάσεων, πλάνα μελέτης, εργασίες, σημειώσεις και αγαπημένα, μόνο σε αυτή τη συσκευή.' },
    open: { view: 'planner' }, guide: 'planner', keys: [['κραταω', 'σημειωσ'], ['οργανωσ', 'διαβασμ'], 'πλανο μελετ', 'study plan', ['προγραμμα', 'μελετ'], ['keep', 'notes']],
    ask: { en: 'keep notes for my studies', el: 'θέλω να κρατάω σημειώσεις για το διάβασμα' }, next: ['phone'] },
  { id: 'phone', section: 'planner', icon: '📱', title: { en: 'HTML for your phone', el: 'HTML για το κινητό' },
    text: { en: 'The planner’s “📱 HTML for your phone” makes one file that you send to your phone (e-mail, Viber…) and that opens offline; DesMou sends nothing.', el: 'Το «📱 HTML για το κινητό» του planner φτιάχνει ένα αρχείο που στέλνεις στο κινητό σου (e-mail, Viber…) και ανοίγει offline· το DesMou δεν στέλνει τίποτα.' },
    open: { view: 'planner' }, cues: ['κινητ', 'phone', 'mobile', 'html', 'στο κινητο', 'για το κινητο', 'to my phone', 'to the phone'], keys: ['κινητ', 'phone', 'mobile', 'html'],
    ask: { en: 'HTML for my phone', el: 'html για το κινητό' }, next: ['planner'],
    tour: [FS('#planner', null, 'Open the planner.', 'Άνοιξε τον planner.'),
      FS('.planner-phone', 'planner', '“📱 HTML for your phone”: one file with your exams, plans, tasks and notes, saved in Downloads.', '«📱 HTML για το κινητό»: ένα αρχείο με τις εξετάσεις, τα πλάνα, τις εργασίες και τις σημειώσεις σου, στις Λήψεις.')] },
  // ---------------------------------------------------------------- search and the Navigator
  { id: 'search', section: 'search', icon: '🔍', title: { en: 'Search (Ctrl+K)', el: 'Αναζήτηση (Ctrl+K)' },
    text: { en: 'Courses, exams, files and guides in one box, with or without accents; the Navigator also searches your documents, files and notes.', el: 'Μαθήματα, εξετάσεις, αρχεία και οδηγοί σε ένα πεδίο, με ή χωρίς τόνους· ο Navigator ψάχνει και στα έγγραφα, στα αρχεία και στις σημειώσεις σου.' },
    open: { call: 'discoveryOpen' }, guide: 'search', keys: ['ctrl k', 'ctrl+k'],
    ask: { en: 'how do I search with Ctrl+K?', el: 'πώς ψάχνω με Ctrl+K;' }, next: ['navigator'] },
  { id: 'navigator', section: 'search', icon: '🧭', title: { en: 'Navigator', el: 'Navigator' },
    text: { en: 'Ask in Greek or English (greeklish too): it understands typos, proposes, corrects and shows you step by step; nothing happens without your click.', el: 'Ρωτάς στα ελληνικά ή στα αγγλικά (και σε greeklish): καταλαβαίνει τα λάθη, προτείνει, διορθώνει και σου δείχνει βήμα-βήμα· τίποτα δεν γίνεται χωρίς το κλικ σου.' },
    open: { view: 'navigator' }, need: 'navmodel', cues: ['navigator', 'bot'], keys: [['πωσ', 'navigator'], ['τι κανει', 'navigator'], ['μοντελ', 'navigator'], ['model', 'navigator']],
    ask: { en: 'how do I use the Navigator?', el: 'πώς χρησιμοποιώ τον navigator;' }, next: ['search'],
    tour: [FS('#navigator', null, 'The Navigator: local, nothing leaves this device.', 'Ο Navigator: τοπικός, τίποτα δεν φεύγει από τη συσκευή.'),
      FS('#navigator-input', 'navigator', 'Write as you speak: “πού είναι τα θέματα των σημάτων;”, “thelo na grapso ti lysi mou se latex”.', 'Γράψε όπως μιλάς: «πού είναι τα θέματα των σημάτων;», «thelo na grapso ti lysi mou se latex».')] },
  // ---------------------------------------------------------------- Forum, Discord, Chat
  { id: 'forum', section: 'community', icon: '📰', title: { en: 'The ΣΗΜΜΥ Forum', el: 'Το Forum της ΣΗΜΜΥ' },
    text: { en: 'The Forum opens in its own DesMou window, at the address of Settings; downloads go to the Inbox. DesMou reads and posts nothing there.', el: 'Το Forum ανοίγει σε δικό του παράθυρο του DesMou, στη διεύθυνση των Ρυθμίσεων· οι λήψεις πάνε στα Εισερχόμενα. Το DesMou δεν διαβάζει και δεν δημοσιεύει τίποτα εκεί.' },
    open: { view: 'forum' }, need: 'forum', guide: 'forum', keys: [],
    ask: { en: 'how do I use the Forum?', el: 'πώς χρησιμοποιώ το forum;' }, next: ['discord', 'chat'] },
  { id: 'feed', section: 'community', icon: '♥', title: { en: 'What’s new', el: 'Τι νέο' },
    text: { en: 'Replies to you and mentions of you, what is new in the courses you follow and the exam files the last sync added, in one view and as three rows on the home; a double click on a message is a ♥.', el: 'Απαντήσεις σε σένα και αναφορές σου, τι νέο έχουν τα μαθήματα που ακολουθείς και τα αρχεία θεμάτων που έφερε ο τελευταίος συγχρονισμός, σε ένα view και ως τρεις γραμμές στο home· το διπλό κλικ σε ένα μήνυμα είναι ♥.' },
    limits: { en: 'Limits: only what this computer already holds (it fetches nothing and sends nothing); the order is time, grouped by course, nobody ranks it; the ring on an avatar is only for a reply or a mention you have not read; where you last looked is kept on this computer; solutions will show here once they are shared (a later step).', el: 'Όρια: μόνο όσα έχει ήδη αυτός ο υπολογιστής (δεν φέρνει και δεν στέλνει τίποτα)· η σειρά είναι ο χρόνος, ανά μάθημα, κανείς δεν το κατατάσσει· το δαχτυλίδι στο avatar είναι μόνο για απάντηση ή αναφορά που δεν έχεις διαβάσει· το πού κοίταξες τελευταία μένει σε αυτόν τον υπολογιστή· οι λύσεις θα φαίνονται εδώ όταν υπάρξουν κοινές λύσεις (επόμενο βήμα).' },
    open: { view: 'feed' }, cues: [['τι', 'νεο'], ['what', 'new'], ['νεα', 'μαθημ'], ['new', 'files']], keys: [['τι', 'νεο', 'εχει'], ['νεα', 'αρχεια'], ['απαντησ', 'σε', 'μενα'], ['replies', 'to', 'me'], ['whats', 'new']],
    ask: { en: 'what is “What’s new”?', el: 'τι είναι το «Τι νέο»;' }, next: ['chat', 'connections'],
    tour: [FS('#feed', null, 'Open “What’s new”: the rail’s count says how much there is.', 'Άνοιξε το «Τι νέο»: ο αριθμός στο rail λέει πόσα υπάρχουν.')] },
  { id: 'profile', section: 'community', icon: '👤', title: { en: 'Profile and posts for friends', el: 'Προφίλ και posts για φίλους' },
    text: { en: 'Your profile (School, role, a few words, links, a picture), field by field for your friends or only for you; posts with text, a link or pictures that only the friends you choose for each one can open; “What’s new · From friends”. A rehearsal with Despina and Ermioni shows it on this computer.', el: 'Το προφίλ σου (Σχολή, ρόλος, λίγα λόγια, σύνδεσμοι, εικόνα), πεδίο πεδίο για τους φίλους σου ή μόνο για σένα· posts με κείμενο, σύνδεσμο ή εικόνες που ανοίγουν μόνο οι φίλοι που διαλέγεις για το καθένα· «Τι νέο · Από φίλους». Μια πρόβα με τη Δέσποινα και την Ερμιόνη το δείχνει σε αυτόν τον υπολογιστή.' },
    limits: { en: 'Limits: there is no relay yet, so posts reach friends on this computer or on the same local network while you are both open (its own switch, off by default); School and role are declared, never verified; what was delivered cannot be called back; a link is never fetched and pictures are re-encoded, so their location is removed.', el: 'Όρια: δεν υπάρχει ακόμη relay, οπότε τα posts φτάνουν σε φίλους σε αυτόν τον υπολογιστή ή στο ίδιο τοπικό δίκτυο όσο είστε και οι δύο ανοιχτοί (δικός του διακόπτης, κλειστός από προεπιλογή)· Σχολή και ρόλος δηλώνονται, δεν επιβεβαιώνονται· ό,τι παραδόθηκε δεν ανακαλείται· ένας σύνδεσμος δεν διαβάζεται ποτέ και οι εικόνες ξαναγράφονται, οπότε η τοποθεσία τους αφαιρείται.' },
    open: { view: 'profile' }, cues: [['προφιλ'], ['profile'], ['ποστ'], ['posts']], keys: [['το', 'προφιλ', 'μου'], ['my', 'profile'], ['νεο', 'ποστ'], ['new', 'post'], ['ποιος', 'βλεπει']],
    ask: { en: 'how do I post for some of my friends?', el: 'πώς κάνω post μόνο για κάποιους φίλους;' }, next: ['chat', 'feed'],
    tour: [FS('#profile', null, 'Open your profile: edit it, or write a new post and choose who sees it.', 'Άνοιξε το προφίλ σου: άλλαξέ το ή γράψε ένα νέο post και διάλεξε ποιος το βλέπει.')] },
  { id: 'discord', section: 'community', icon: '🎧', title: { en: 'The ΣΗΜΜΥ Discord', el: 'Το Discord της ΣΗΜΜΥ' },
    text: { en: 'The ΣΗΜΜΥ server in a DesMou window; you sign in there with your own Discord account, DesMou sees nothing of it.', el: 'Ο server της ΣΗΜΜΥ σε παράθυρο του DesMou· συνδέεσαι εκεί με τον δικό σου λογαριασμό Discord και το DesMou δεν βλέπει τίποτα.' },
    open: { call: 'discordOpen' }, cues: ['discord', 'ντισκορ'], keys: [],
    ask: { en: 'how do I join the ΣΗΜΜΥ Discord?', el: 'πώς μπαίνω στο discord της ΣΗΜΜΥ;' }, next: ['chat'],
    tour: [FS('#discord', null, '“ΣΗΜΜΥ Discord”: its own window, where you sign in as in a browser.', '«Discord ΣΗΜΜΥ»: δικό του παράθυρο, όπου συνδέεσαι όπως σε browser.')] },
  { id: 'chat', section: 'community', icon: '💬', title: { en: 'Chat', el: 'Chat' },
    text: { en: 'Channels like Discord’s under a pseudonym, on this computer; with others on the same network, or through the internet relay when you turn it on.', el: 'Κανάλια όπως στο Discord με ψευδώνυμο, σε αυτόν τον υπολογιστή· με άλλους στο ίδιο δίκτυο ή μέσω του relay στο internet, όταν το ανοίξεις.' },
    limits: { en: 'Limits: text only (up to 4 000 characters a message); through the internet the chat is public (everyone, and the relay’s operator, can read it); a pseudonym is not anonymity; 10 channels and 3 categories per pseudonym; a channel is changed only by whoever made it; no moderators yet.',
      el: 'Όρια: μόνο κείμενο (έως 4 000 χαρακτήρες ανά μήνυμα)· μέσω internet το chat είναι δημόσιο (το διαβάζουν όλοι και ο διαχειριστής του relay)· το ψευδώνυμο δεν είναι ανωνυμία· 10 κανάλια και 3 κατηγορίες ανά ψευδώνυμο· ένα κανάλι το αλλάζει μόνο όποιος το έφτιαξε· χωρίς moderators ακόμη.' },
    open: { view: 'chat' }, need: 'relay', cues: ['chat', 'τσατ', 'μιλα', 'μιλησ', 'καναλ', 'channel', 'μεσω internet', 'συνδεσ', 'συνδεομ'],
    keys: ['ανωνυμ', 'ψευδωνυμ', 'relay', ['χωρισ', 'λογαριασμ', 'chat'], ['μεσω', 'internet', 'chat'], ['μιλ', 'φοιτητ'], ['μιλ', 'αλλουσ'], ['talk', 'students']],
    ask: { en: 'how does the chat work?', el: 'πώς δουλεύει το chat;' }, next: ['discord'],
    tour: [FS('#chat', null, 'Open the chat: a pseudonym is made at first use, nothing to set up.', 'Άνοιξε το chat: το ψευδώνυμο φτιάχνεται με την πρώτη χρήση, χωρίς ρυθμίσεις.'),
      FS('[data-focus="head-lan"]', 'chat', '📡 Connect on this network: with DesMou copies on the same network.', '📡 Σύνδεση σε αυτό το δίκτυο: με αντίγραφα του DesMou στο ίδιο δίκτυο.'),
      FS('[data-focus="head-relay"]', 'chat', '🌐 Connect through the internet: the shared relay; public, off until you turn it on.', '🌐 Σύνδεση μέσω internet: το κοινό relay· δημόσιο, κλειστό μέχρι να το ανοίξεις.')] },
  { id: 'threads', section: 'community', icon: '🧵', title: { en: 'Threads per exam session', el: 'Νήματα ανά εξεταστική' },
    text: { en: 'Every exam session of a course has a thread in the chat: open it from the 💬 chip of its cell on the course page, from its card or from the map of connections; it opens beside the page.', el: 'Κάθε εξεταστική ενός μαθήματος έχει νήμα στο chat: το ανοίγεις από το 💬 του κελιού της στη σελίδα του μαθήματος, από την κάρτα της ή από τον χάρτη συνδέσεων· ανοίγει δίπλα στη σελίδα.' },
    limits: { en: 'Limits: a thread is made by its first message and is part of the chat (public through the internet relay); only a session with a year has one; copies of DesMou older than this version do not see thread messages; no thread for a solution yet.',
      el: 'Όρια: το νήμα φτιάχνεται με το πρώτο μήνυμα και είναι μέρος του chat (δημόσιο μέσω του relay στο internet)· μόνο εξεταστική με έτος έχει νήμα· τα παλιότερα αντίγραφα του DesMou δεν βλέπουν τα μηνύματα των νημάτων· ακόμη δεν υπάρχει νήμα για λύση.' },
    open: { view: 'chat' }, cues: ['νημα', 'νηματα', 'thread'], keys: ['threads', 'νηματα', ['νημα', 'εξεταστικ'], ['thread', 'exam'], ['νημα', 'chat'], ['συζητησ', 'εξεταστικ']],
    ask: { en: 'what are threads?', el: 'τι είναι τα νήματα;' }, next: ['chat', 'connections'] },
  // ---------------------------------------------------------------- GitHub workflow
  { id: 'github', section: 'github', icon: '🔀', title: { en: 'GitHub workflow for solutions', el: 'Ροή GitHub για λύσεις' },
    text: { en: 'Solver, two reviewers and a coordinator up to the Forum post with a confirmation key, without git. It is a test (MOCK) until the sandbox repository is set up: it sends no real solution yet.', el: 'Λύτης, δύο ελεγκτές και συντονιστής μέχρι την ανάρτηση στο Forum με κλειδί επιβεβαίωσης, χωρίς git. Είναι δοκιμαστική (MOCK) μέχρι να στηθεί το sandbox: δεν στέλνει ακόμη πραγματική λύση.' },
    open: { view: 'github' }, need: 'mock', cues: ['github', 'ροη git', 'pull request', 'ελεγκτ', 'συντονιστ', 'reviewer', 'mock', ['ελεγχ', 'λυσ'], ['ελεγξ', 'λυσ'], ['review', 'solution']],
    keys: ['mock', 'pull request', 'reviewer', 'συμφοιτητ', ['ελεγξ', 'λυσ'], ['στελν', 'github'], ['στειλ', 'github']],
    ask: { en: 'what is the GitHub workflow?', el: 'τι είναι η ροή github;' }, next: ['editor'],
    tour: [FS('#github', null, 'GitHub workflow: the roles and the steps of a solution, inside DesMou.', 'Ροή GitHub: οι ρόλοι και τα βήματα μιας λύσης, μέσα στο DesMou.'),
      FS('.wf-guide', 'github', 'The guide of each role; for now against a test GitHub (MOCK).', 'Ο οδηγός κάθε ρόλου· προς το παρόν με δοκιμαστικό GitHub (MOCK).')] },
  // ---------------------------------------------------------------- the executable
  { id: 'package', section: 'package', icon: '📦', title: { en: 'Executable for Windows, macOS, Linux', el: 'Εκτελέσιμο για Windows, macOS, Linux' },
    text: { en: 'tools/build_app.py builds DesMou.exe, DesMou.app or DesMou, which need no Python; test builds from CI, unsigned (SmartScreen and Gatekeeper warn).', el: 'Το tools/build_app.py φτιάχνει DesMou.exe, DesMou.app ή DesMou, που δεν θέλουν Python· δοκιμαστικά builds από το CI, χωρίς υπογραφή (το SmartScreen και το Gatekeeper προειδοποιούν).' },
    open: { view: 'help', section: 'package' }, need: 'package', cues: ['εκτελεσιμ', 'executable', 'exe ', 'pyinstaller', 'build_app'],
    keys: ['εκτελεσιμ', 'executable', 'exe ', '.exe', 'pyinstaller', 'build_app', 'χωρισ python', 'without python'],
    ask: { en: 'is there an executable?', el: 'υπάρχει εκτελέσιμο;' }, next: [],
    tour: [FS('#help', null, 'Help → “The executable”: how it is built and run.', 'Βοήθεια → «Το εκτελέσιμο»: πώς φτιάχνεται και πώς τρέχει.')] },
];
const FEATURE_BY_ID = new Map(FEATURES.map((f) => [f.id, f]));
// Words of the view (EN/EL).
const FEAT_WORDS = {
  en: { title: 'What DesMou does', intro: 'The basics, by area. Each line says whether it works on this computer; “Open” goes there and “Show me” lights up where to click.',
    open: 'Open', show: 'Show me', help: 'Help', ask: 'Ask the Navigator', formats: 'Files DesMou reads', checking: 'Checking this computer…', failed: 'The state of this computer could not be read; what follows is what DesMou does in general.',
    ready: 'Works', setup: 'Needs a step', partial: 'Partly', mock: 'Test (MOCK)', absent: 'Not here', info: 'Info',
    pdfReady: 'The renderer is installed.', pdfPackage: 'The executable has no PDF renderer yet (its licence check comes first); run DesMou from its source folder to view PDFs.',
    pdfAsset: 'The renderer is missing: a PDF shows an “Install the PDF renderer” button.', pdfRuntime: 'The PDF renderer’s Python package is missing: python -m pip install ".[pdf]".',
    pdfSeccomp: 'On Linux the PDF worker needs libseccomp.', pdfPlatform: 'There is no PDF renderer for this system.',
    imagesOnly: 'Images: yes. PDFs: when the PDF renderer is installed.', katexMissing: 'The formulas show as TeX until you install the formula preview (Documents → Offline files).',
    texFound: 'TeX on this computer: {n}.', texMissing: 'Markdown → PDF works; LaTeX needs TeX Live or MiKTeX on this computer.', texMissingSync: 'Markdown: yes. LaTeX: after TeX Live or MiKTeX is installed.',
    ocrReady: 'Installed on this computer.', ocrSetup: 'Installed with one button in a PDF view (∑ Image → LaTeX).', ocrUnpinned: 'Not available in this version yet: its model files are not pinned yet.',
    thesisReady: 'The template is installed.', thesisMissing: 'The template is installed once from Documents → Offline files.',
    catalogue: '{n} courses in the local cache.', catalogueEmpty: 'Press “Refresh public sources” once (then it works offline).',
    forumReady: 'Address: {n}', forumMissing: 'Set the Forum address in Settings → Forum.',
    relayOn: 'Internet: the relay is built in, off until you turn it on in the chat.', relayOff: 'Internet: no relay in this build; same network only.',
    mockNote: 'Until the owner’s sandbox repository is ready, it talks to a test GitHub only.',
    packaged: 'You are running the executable (no PDF renderer in it yet).', source: 'You are running DesMou from its source; guide: docs/DESMOU_BUILD_APP.md.',
    phoneNote: 'Checked on a phone-sized page; not yet on a real phone.', never: 'Programs and scripts (.exe, .sh, .py, .js…) are never run.', exts: '.{n}',
    navRules: 'Its own rules, built in. Optional local models (E5 small, base, large): Navigator → Model. GPU: a future extension, in the plan.',
    navModel: 'Model {n}, local, on the processor (CPU); used where the rules understand nothing. GPU: a future extension, in the plan.',
    showTitle: 'Show me: {n}', openTitle: 'Open: {n}', sectionTitle: '{n}', limit: 'Up to 64 MiB a file; PDF preview up to 32 MiB.' },
  el: { title: 'Τι κάνει το DesMou', intro: 'Τα βασικά, ανά ενότητα. Κάθε γραμμή λέει αν λειτουργεί σε αυτόν τον υπολογιστή· το «Άνοιγμα» πηγαίνει εκεί και το «Δείξε μου» φωτίζει πού να πατήσεις.',
    open: 'Άνοιγμα', show: 'Δείξε μου', help: 'Βοήθεια', ask: 'Ρώτα τον Navigator', formats: 'Ποια αρχεία διαβάζονται', checking: 'Έλεγχος αυτού του υπολογιστή…', failed: 'Η κατάσταση αυτού του υπολογιστή δεν διαβάστηκε· όσα ακολουθούν είναι τι κάνει γενικά το DesMou.',
    ready: 'Λειτουργεί', setup: 'Θέλει ένα βήμα', partial: 'Εν μέρει', mock: 'Δοκιμαστικό (MOCK)', absent: 'Δεν υπάρχει εδώ', info: 'Πληροφορία',
    pdfReady: 'Ο renderer είναι εγκατεστημένος.', pdfPackage: 'Στο εκτελέσιμο δεν υπάρχει ακόμη renderer PDF (πρώτα ο έλεγχος της άδειάς του)· για PDF τρέξε το DesMou από τον φάκελο του κώδικα.',
    pdfAsset: 'Λείπει ο renderer: ένα PDF δείχνει κουμπί «Εγκατάσταση του renderer PDF».', pdfRuntime: 'Λείπει το πακέτο Python του renderer PDF: python -m pip install ".[pdf]".',
    pdfSeccomp: 'Στο Linux ο worker PDF θέλει τη libseccomp.', pdfPlatform: 'Δεν υπάρχει renderer PDF για αυτό το σύστημα.',
    imagesOnly: 'Εικόνες: ναι. PDF: όταν εγκατασταθεί ο renderer PDF.', katexMissing: 'Οι τύποι φαίνονται ως TeX μέχρι να εγκαταστήσεις την προεπισκόπηση τύπων (Έγγραφα → Offline αρχεία).',
    texFound: 'TeX σε αυτόν τον υπολογιστή: {n}.', texMissing: 'Markdown → PDF λειτουργεί· για LaTeX χρειάζεται TeX Live ή MiKTeX στον υπολογιστή.', texMissingSync: 'Markdown: ναι. LaTeX: όταν εγκατασταθεί TeX Live ή MiKTeX.',
    ocrReady: 'Εγκατεστημένο σε αυτόν τον υπολογιστή.', ocrSetup: 'Εγκαθίσταται με ένα κουμπί σε μια προβολή PDF (∑ Εικόνα → LaTeX).', ocrUnpinned: 'Δεν είναι ακόμη διαθέσιμο σε αυτή την έκδοση: τα αρχεία του μοντέλου δεν έχουν ακόμη pins.',
    thesisReady: 'Το πρότυπο είναι εγκατεστημένο.', thesisMissing: 'Το πρότυπο εγκαθίσταται μία φορά από Έγγραφα → Offline αρχεία.',
    catalogue: '{n} μαθήματα στην τοπική cache.', catalogueEmpty: 'Πάτα μία φορά «Ενημέρωση δημόσιων πηγών» (μετά δουλεύει offline).',
    forumReady: 'Διεύθυνση: {n}', forumMissing: 'Όρισε τη διεύθυνση του Forum στις Ρυθμίσεις → Forum.',
    relayOn: 'Internet: το relay είναι ενσωματωμένο, κλειστό μέχρι να το ανοίξεις στο chat.', relayOff: 'Internet: χωρίς relay σε αυτό το build· μόνο στο ίδιο δίκτυο.',
    mockNote: 'Μέχρι να ετοιμαστεί το sandbox του ιδιοκτήτη, μιλά μόνο με δοκιμαστικό GitHub.',
    packaged: 'Τρέχεις το εκτελέσιμο (χωρίς renderer PDF ακόμη).', source: 'Τρέχεις το DesMou από τον κώδικα· οδηγός: docs/DESMOU_BUILD_APP.md.',
    phoneNote: 'Ελεγμένο σε σελίδα μεγέθους κινητού· όχι ακόμη σε πραγματικό κινητό.', never: 'Προγράμματα και scripts (.exe, .sh, .py, .js…) δεν εκτελούνται ποτέ.', exts: '.{n}',
    navRules: 'Οι δικοί του κανόνες, ενσωματωμένοι. Προαιρετικά τοπικά μοντέλα (E5 small, base, large): Navigator → Μοντέλο. GPU: μελλοντική επέκταση, στο πλάνο.',
    navModel: 'Μοντέλο {n}, τοπικά, στον επεξεργαστή (CPU)· χρησιμοποιείται όπου οι κανόνες δεν καταλαβαίνουν. GPU: μελλοντική επέκταση, στο πλάνο.',
    showTitle: 'Δείξε μου: {n}', openTitle: 'Άνοιγμα: {n}', sectionTitle: '{n}', limit: 'Έως 64 MiB ανά αρχείο· προβολή PDF έως 32 MiB.' },
};
const featEl = () => typeof lang === 'string' && lang === 'el';
const featw = (k, n) => { const s = FEAT_WORDS[featEl() ? 'el' : 'en'][k] ?? k; return n === undefined ? s : s.replace('{n}', String(n)); };
const featText = (x) => (x ? (featEl() ? x.el : x.en) : '');
function featureText(id) { const f = FEATURE_BY_ID.get(id); return f ? featText(f.text) : ''; }

// ---------------------------------------------------------------- what works on this computer
let featState = null, featLoading = null;
const featPanels = new Set();
function featLoad(force = false) {
  if (featLoading && !force) return featLoading;
  featLoading = api('/api/features').then((s) => { featState = s; }, () => { featState = { failed: true }; }).then(() => { featDrawAll(); return featState; });
  return featLoading;
}
// {level, note}: level is ready, setup, partial, mock, absent, info or checking.
function featureStatus(f, s = featState) {
  const need = f.need;
  const settled = (level, note = '') => ({ level, note });
  if (need === 'catalogue') {
    const n = (typeof data !== 'undefined' && data?.snapshot && data.courses?.length) || 0;
    return n ? settled('ready', featw('catalogue', n)) : settled('setup', featw('catalogueEmpty'));
  }
  if (need === 'forum') {
    const url = typeof settingsValue !== 'undefined' ? settingsValue?.forum?.url : '';
    return url ? settled('ready', featw('forumReady', url)) : settled('setup', featw('forumMissing'));
  }
  if (need === 'mock') return settled('mock', featw('mockNote'));
  if (f.id === 'phone') return settled('ready', featw('phoneNote'));
  if (!need) return settled('ready');
  if (!s) return settled('checking', featw('checking'));
  if (s.failed) return settled('info', featw('failed'));
  if (need === 'pdf') {
    const m = s.pdf;
    if (!m) return settled('ready', featw('pdfReady'));
    if (m === 'package') return settled('absent', featw('pdfPackage'));
    if (m === 'platform') return settled('absent', featw('pdfPlatform'));
    return settled('setup', featw(m === 'runtime' ? 'pdfRuntime' : m === 'seccomp' ? 'pdfSeccomp' : 'pdfAsset'));
  }
  if (need === 'pdf-or-image') return s.pdf ? settled('partial', featw('imagesOnly')) : settled('ready');
  if (need === 'katex') return s.katex ? settled('ready') : settled('partial', featw('katexMissing'));
  if (need === 'ocr') return s.ocr === 'ready' ? settled('ready', featw('ocrReady')) : s.ocr === 'setup' ? settled('setup', featw('ocrSetup')) : settled('absent', featw('ocrUnpinned'));  // USER D240
  if (need === 'tex-latex') {
    if ((s.tex || []).length) return settled('ready', featw('texFound', s.tex.join(', ')));
    return settled('partial', featw(f.id === 'synctex' ? 'texMissingSync' : 'texMissing'));
  }
  if (need === 'thesis') return s.thesis ? settled('ready', featw('thesisReady')) : settled('setup', featw('thesisMissing'));
  if (need === 'relay') return settled('ready', featw(s.relay ? 'relayOn' : 'relayOff'));
  if (need === 'package') return s.packaged ? settled('ready', featw('packaged')) : settled('info', featw('source'));
  if (need === 'navmodel') return settled('ready', !s.navigator_model || s.navigator_model === 'rules' ? featw('navRules') : featw('navModel', s.navigator_model)); // D222, D223
  return settled('ready');
}

// ---------------------------------------------------------------- open, show me
function featuresOpen() { workspaceOpen('features'); }
function featureOpen(id) {
  const f = FEATURE_BY_ID.get(id); if (!f) return false;
  const o = f.open;
  if (o.call) { const fn = globalThis[o.call]; if (typeof fn === 'function') fn(); return true; }
  workspaceOpen(o.view);
  if (o.section && typeof $ === 'function') $('guide-' + o.section)?.focus();
  return true;
}
// The guide of a feature: its own tour (registered with the Navigator below) or an existing one.
function featureGuide(id) {
  const f = FEATURE_BY_ID.get(id); if (!f || typeof NAV_GUIDES === 'undefined') return null;
  return NAV_GUIDES.find((g) => g.id === (f.guide || f.id)) || null;
}
// USER D257: the button that asked is handed to the tour, so Esc returns the focus to it even where a
// click does not focus a button (WebKit on macOS, as Safari).
function featuresShow(id, opener) { const g = featureGuide(id); if (g && typeof navSpotlight === 'function') { navSpotlight(g, 0, opener); return true; } return false; }

// ---------------------------------------------------------------- the view
function featuresPanel(panel) {
  featPanels.add(panel); featDraw(panel);
  if (!featState) featLoad();
}
function featDrawAll() { for (const p of [...featPanels]) { if (p.isConnected) featDraw(p); else featPanels.delete(p); } }
function featDraw(panel) {
  const el = (tag, text, cls) => { const e = node(tag, text); if (cls) e.className = cls; return e; };
  const root = el('div', '', 'feat-root');
  const head = el('div', '', 'planner-head feat-head');
  head.append(el('h2', '✨ ' + featw('title')), el('p', featw('intro')));
  const help = button('💡 ' + featw('help'), () => workspaceOpen('help')); help.className = 'feat-link'; help.dataset.featHelp = '1';
  const ask = button('🧭 ' + featw('ask'), () => workspaceOpen('navigator')); ask.className = 'feat-link'; ask.dataset.featAsk = '1';
  head.append(help, ask); root.append(head);
  if (!featState) root.append(el('p', featw('checking'), 'feat-checking'));
  for (const sec of FEATURE_SECTIONS) {
    const box = el('section', '', 'feat-section'); box.dataset.featSection = sec.id;
    const h = el('h3', sec.icon + ' ' + featText(sec)); h.id = 'feat-' + sec.id; box.setAttribute('aria-labelledby', h.id); box.append(h);
    const list = el('ul', '', 'feat-list');
    for (const f of FEATURES.filter((x) => x.section === sec.id)) list.append(featRow(f, el));
    box.append(list);
    if (sec.id === 'files') box.append(featFormats(el));
    root.append(box);
  }
  panel.replaceChildren(root);
}
function featRow(f, el) {
  const li = el('li', '', 'feat-item'); li.dataset.feature = f.id;
  const title = featText(f.title), st = featureStatus(f);
  const top = el('div', '', 'feat-top');
  const name = el('strong', f.icon + ' ' + title); name.className = 'feat-name';
  const badge = el('span', featw(st.level === 'checking' ? 'info' : st.level), 'feat-badge feat-' + st.level); badge.dataset.featState = st.level;
  top.append(name, badge); li.append(top, el('p', featText(f.text), 'feat-text'));
  if (st.note) li.append(el('p', st.note, 'feat-note'));
  if (f.limits) li.append(el('p', featText(f.limits), 'feat-note feat-limits'));
  const acts = el('div', '', 'feat-actions');
  const open = button(featw('open'), () => featureOpen(f.id)); open.className = 'feat-open'; open.dataset.featOpen = f.id;
  open.setAttribute('aria-label', featw('openTitle', title)); open.title = featw('openTitle', title); acts.append(open);
  if (f.tour || f.guide) { const show = button(featw('show'), () => featuresShow(f.id, show)); show.className = 'feat-show'; show.dataset.featShow = f.id;
    show.setAttribute('aria-label', featw('showTitle', title)); show.title = featw('showTitle', title); acts.append(show); }
  li.append(acts);
  return li;
}
function featFormats(el) {
  const box = el('div', '', 'feat-formats'); box.append(el('h4', featw('formats')));
  const table = node('table'), body = node('tbody');
  for (const r of FEATURE_FORMATS) { const tr = node('tr'); tr.dataset.featKind = r.kind; tr.append(el('th', r.ext.map((x) => '.' + x).join(' ')), el('td', featEl() ? r.el : r.en)); body.append(tr); }
  table.append(body); box.append(table, el('p', featw('limit'), 'feat-note'), el('p', featw('never'), 'feat-note'));
  return box;
}
function featuresLabels() { featDrawAll(); }

// ---------------------------------------------------------------- the Navigator
// Guides from the registry: a feature with its own tour becomes a Navigator guide (so "πώς …"
// questions find it); an existing guide gets the feature's id and "Open" (no second copy).
const featStep = (s) => ({ en: s.en, el: s.el, target: s.target, prepare: s.view ? () => { if (!dockTabs().some((t) => t.kind === s.view && t.visible !== false)) workspaceOpen(s.view); } : undefined });
if (typeof navigatorGuide === 'function') {
  for (const f of FEATURES) {
    if (f.tour) navigatorGuide({ id: f.id, cues: f.cues || [], title: f.title, feature: f.id, steps: f.tour.map(featStep),
      action: { label: { en: FEAT_WORDS.en.openTitle.replace('{n}', f.title.en), el: FEAT_WORDS.el.openTitle.replace('{n}', f.title.el) }, run: () => featureOpen(f.id) } });
  }
  for (const f of FEATURES) {
    if (!f.guide) continue;
    const g = NAV_GUIDES.find((x) => x.id === f.guide); if (!g) continue;
    g.feature = f.id;
    if (f.cues) g.cues.push(...f.cues); // D221: the registry's words for an existing guide
    if (!g.action) g.action = { label: { en: FEAT_WORDS.en.openTitle.replace('{n}', f.title.en), el: FEAT_WORDS.el.openTitle.replace('{n}', f.title.el) }, run: () => featureOpen(f.id) };
  }
}
// The feature a request names: the longest key that matches (a key array: all its words).
function featKeyMatch(q, key) { return Array.isArray(key) ? key.every((k) => navHas(q, [k])) : navHas(q, [key]); }
// D221: verbs of opening or reading, and the file types (every listed extension, or its program).
const FEAT_READ = ['ανοιγ', 'ανοιξ', 'διαβαζ', 'βλεπ', 'υποστηριζ', 'δεχεται', 'open', 'read', 'support', 'view'];
const FEAT_FILE_WORDS = new Set([...FEATURE_FORMATS.flatMap((r) => r.ext), 'doc', 'xls', 'ppt', 'excel', 'powerpoint', 'word', 'libreoffice', 'office', 'εικονα', 'εικονεσ', 'φωτογραφια', 'φωτογραφιεσ', 'κειμενο', 'images', 'photos']);
function featFileWord(q) { return q.tokens.some((t) => FEAT_FILE_WORDS.has(t)); }
function featNamed(q) {
  let best = null, size = 0;
  for (const f of FEATURES) {
    for (const k of f.keys || []) if (featKeyMatch(q, k)) { const n = Array.isArray(k) ? k.join('').length : k.length; if (n > size) { best = f; size = n; } }
    if (f.match && size < 10 && f.match(q)) { best = f; size = 10; }
  }
  return best;
}
const FEAT_WHAT = ['τι ειναι', 'τι σημαινει', 'τι κανει', 'what is', 'what does'];
// Word arrays (every word must be there) also match in greeklish ("ti kanei to desmou").
const FEAT_ALL = [['κανει', 'desmou'], ['κανει', 'εφαρμογ'], ['μπορω', 'κανω'], 'δυνατοτητ', 'features', 'λειτουργιεσ', ['what', 'desmou', 'do'], ['what', 'does', 'app'],
  ['απο', 'που', 'ξεκιν'], 'ξεκινησω', ['κανω', 'πρωτα'], 'where do i start', 'getting started', 'τα βασικα', 'the basics', ['χωρισ', 'internet'], 'offline'];
function featAll(q) { return FEAT_ALL.some((k) => featKeyMatch(q, k)); }
if (typeof navigatorRegister === 'function') {
  Object.assign(NAV_WORDS.en, { v_features: 'What DesMou does', f_all: 'What DesMou does, by area (each line says whether it works here):', f_open: 'Open: {n}', f_show: 'Show me: {n}', f_why: 'Feature: {n}' });
  Object.assign(NAV_WORDS.el, { v_features: 'το «Τι κάνει το DesMou»', f_all: 'Τι κάνει το DesMou, ανά ενότητα (κάθε γραμμή λέει αν λειτουργεί εδώ):', f_open: 'Άνοιγμα: {n}', f_show: 'Δείξε μου: {n}', f_why: 'Λειτουργία: {n}' });
  NAV_VIEWS.unshift(['features', ['τι κανει το desmou', 'δυνατοτητ', 'features', 'what desmou does']]);
  const answerFor = (f, q) => {
    const title = featText(f.title), st = featureStatus(f), out = { text: title + ': ' + featText(f.text), feature: f.id, items: [], why: navWhy(q) || nw('f_why', title) };
    if (st.note) out.text += ' ' + st.note;
    if (f.limits) out.items.push({ label: featText(f.limits), detail: '', actions: [] });
    if (f.id === 'formats') for (const r of FEATURE_FORMATS) out.items.push({ label: r.ext.map((x) => '.' + x).join(' '), detail: featEl() ? r.el : r.en, actions: [] });
    out.actions = [navAction(nw('f_open', title), () => featureOpen(f.id)), ...(featureGuide(f.id) ? [navAction(nw('f_show', title), (b) => featuresShow(f.id, b))] : [])];
    return out;
  };
  // "What does DesMou do?", "where do I start?": the areas, with the view and the first steps.
  navigatorRegister({ id: 'features', score: (q) => featAll(q) && !q.titled ? 0.76 : 0, answer: (q) => ({
    text: nw('f_all'), items: FEATURE_SECTIONS.map((sec) => ({ label: sec.icon + ' ' + featText(sec), detail: FEATURES.filter((f) => f.section === sec.id).map((f) => featText(f.title)).join(' · '),
      actions: FEATURES.filter((f) => f.section === sec.id).slice(0, 1).map((f) => navAction(nw('f_open', featText(f.title)), () => featureOpen(f.id))) })),
    actions: [navAction(nw('view_open', nw('v_features')), () => featuresOpen())], why: navWhy(q) }) });
  // A request that names a feature ("μετατροπή markdown σε latex", "html για το κινητό").
  const featCued = (q) => FEATURES.find((x) => (x.cues || []).some((c) => featKeyMatch(q, c)));
  navigatorRegister({ id: 'feature', score: (q) => { const f = featNamed(q); if (f) return 0.79; return navHas(q, FEAT_WHAT) && featCued(q) ? 0.79 : 0; },
    answer: (q) => answerFor(featNamed(q) || featCued(q), q) });
}
// Next steps (USER D216): after an answer, the features that usually come next, from what was
// asked and from the view in front of the person. They ask the Navigator; nothing runs.
const FEAT_NEXT_INTENT = { exams: ['editor', 'folders'], files: ['comments', 'attach'], doc_new: ['md2tex', 'equation', 'print'], course: ['exams', 'chat'], upcoming_exams: ['phone', 'planner'],
  favorite_add: ['planner'], favorites: ['planner'], inbox_list: ['attach', 'formats'], docs_mine: ['md2tex', 'print', 'synctex'], compile: ['synctex'], statement: ['editor'], doctools: ['equation', 'table'], open_view: [] };
const FEAT_NEXT_VIEW = { editor: ['find', 'equation', 'print'], planner: ['phone'], course: ['exams', 'folders', 'chat'], docs: ['editor', 'thesis'], inbox: ['attach', 'formats'], document: ['comments'], chat: ['discord'], home: ['catalogue', 'search'], features: [] };
function featuresNext(q, intent, answer, view) {
  const own = answer?.feature, out = [];
  const add = (id) => { if (id && id !== own && !out.includes(id) && FEATURE_BY_ID.has(id)) out.push(id); };
  if (own) for (const id of FEATURE_BY_ID.get(own)?.next || []) add(id);
  for (const id of FEAT_NEXT_INTENT[intent] || []) add(id);
  for (const id of FEAT_NEXT_VIEW[view] || []) add(id);
  return out.slice(0, 3).map((id) => { const f = FEATURE_BY_ID.get(id); return { label: '➜ ' + featText(f.title), ask: featText(f.ask), feature: id }; });
}
if (typeof navigatorNext === 'function') navigatorNext(featuresNext);
// The feature names are words the Navigator corrects towards; their cues and keys are understood.
if (typeof navigatorVocabulary === 'function') {
  const words = [], cues = [];
  for (const f of FEATURES) { for (const l of ['en', 'el']) words.push(...f.title[l].split(/[\s()→↔.,·:]+/)); for (const k of [...(f.keys || []), ...(f.cues || [])]) cues.push(...[].concat(k)); }
  navigatorVocabulary(words.filter((w) => w.length >= 3 && /\p{L}/u.test(w)), cues);
}
if (typeof module !== 'undefined') module.exports = { FEATURES, FEATURE_SECTIONS, FEATURE_FORMATS, FEAT_WORDS };
