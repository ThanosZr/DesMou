'use strict';
// D3b–D3e (USER D318, D319): the approved D1 mockup's screens, light and dark,
// with DesMou and an explanation on every symbol, over the same views and data. Since D346 (USER, 06/12/2026) this is the
// only layout: the classic one and its setting are gone. Every function there is stays reachable (D299): what the
// drawing has no place for goes into a tab of the course page or the «⋯ Φίλτρα» of the sidebar.
// G3 (track G, USER D320–D322): the course page's «Στατιστικά» from DesMou's infrastructure, «Δεν βρέθηκε υποδομή»
// without one. web/shell.css draws all of it; its colours are literals turned into theme variables by tools/theme_build.py.

const shellWords = {
  en: {
    findCourse: 'Find a course', moreFilters: '⋯ Filters', moreFiltersTitle: 'Year, type, semester and row',
    withExams: 'With exams', withExamsTitle: 'Only courses with exams or files', favs: '★ Favourites', courses: 'Courses',
    groupOpen: 'Fold {g}', groupClosed: 'Unfold {g}',
    you: 'You', online: 'Local server connected', offline: 'Not connected', infraNone: 'Infrastructure: not found', infraFound: 'Infrastructure: {n}',
    themeNow: 'Theme: {t}', th_system: 'the system’s', th_light: 'light', th_dim: 'dim', th_dark: 'dark', th_black: 'black',
    searchField: 'Search or command', mapOfCourse: 'Map', folder: 'Folder', newSolution: 'New solution', publish: 'Publish a solution',
    tabExams: 'Exams and solutions', tabSolutions: 'Solutions', tabFiles: 'Files', tabForum: 'Forum', tabStats: 'Statistics', tabsLabel: 'Parts of the course page',
    examsWithPapers: '{n} exam sessions with papers', examsWithPaper: '1 exam session with papers', noPapers: 'no exam papers yet',
    semN: '{nth} semester', year: 'Year', pdf: 'PDF', yours: 'your solution', yoursTitle: 'Your document: {t}',
    gridNote: 'Each cell is an exam session: its papers and your solutions. Drop a file on a cell to file it there. Everyone’s solutions, with their three states (proposal, in review k/n, approved with the stamp), come with the solutions’ index (S5).',
    dates: 'Exam dates', none: 'Nothing yet.',
    channelP: 'The course’s channel in DesMou’s chat: questions, threads per exam and the solutions’ discussion.',
    forumP: 'The ΣΗΜΜΥ Forum’s thread of the course opens in DesMou’s Forum window; DesMou never reads or posts there.',
    statsTitle: 'Grade statistics', statsLoading: 'Asking the infrastructure…', statsMain: 'The statistics open in the main window.', solutionsMain: 'The solutions of the repository open in the main window.',
    noInfra: 'Infrastructure not found', noInfraP: 'Grade statistics come from DesMou’s infrastructure at the School (official aggregates, no person’s grade). Set its address in Settings → «Infrastructure».',
    toSettings: '⚙ Settings → Infrastructure', noData: 'No statistics for this course yet.', offlineAt: 'Offline: the figures read on {d}.',
    allPeriods: 'All', p_regular: 'Regular', p_resit: 'Resit', p_degree: 'Degree', month: ['', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'],
    n: 'Took part', pass: 'Passed', mean: 'Mean', median: 'Median', sd: 'σ', est: '≈ estimated from ranges', few: 'few participants (<10): not shown',
    histTitle: 'Distribution of grades · {e}', histNote: 'Bars: how many got each grade; the dashed line is the pass mark.', trendTitle: 'Over the exam sessions',
    trendMean: 'Mean grade', trendPass: 'Pass rate', exam: 'Exam session', src_official: 'the School’s official figures', src_teacher: 'the teacher’s published figures',
    src_contribution: 'a reviewed contribution', source: 'Source: {s}', xlsx: '⬇ Excel (.xlsx)', xlsxTitle: 'The figures of every exam session in a spreadsheet, made here; nothing is sent',
    tableCaption: 'Every exam session of the course',
    cardLabel: 'Connections of {t}', cardPapers: '📄 {n} papers', cardDocs: '✎ {n} of yours', cardDates: '📅 {n} dates', cardExams: '📄 Exams and solutions',
    cardHint: '→ or a click: everything this course connects to, one click away.',
    cardHintAny: '→ or a click: what this connects to. Esc closes.', cardDate: '📅 {d}', cardNewHere: '✍️ New solution here', cardImportHere: 'Import Markdown file', cardOwnDoc: 'Yours · on this computer',
    cardOpenEditor: '✎ Open in the editor', cardCourse: '📚 The course', cardUnread: '● unread: {n}', cardMsgs: '✉ messages loaded: {n}', cardOpenChannel: '💬 Open the channel',
    cardPerson: 'Pseudonym in the chat', cardYou: 'You', cardLatest: '↪ Latest message here', cardCourseChannel: 'The course’s channel', cardUnknownYear: 'year unknown',
    statSessions: 'exam sessions', statPapers: 'papers', statFolders: 'folders', favOn: 'In favourites', favOff: 'Favourite',
    threadWord: 'Thread', threadAria: 'Thread of this exam session: {n} messages, {u} unread', threadAriaNone: 'Start the thread of this exam session',
    cardThread: '💬 Thread · {n} messages', cardThreadStart: '💬 Start the thread', cardOpenThread: '💬 Open the thread', cardThreadOf: 'Thread of an exam session',
    cardThreadNone: 'No messages yet', cardThreadMsgs: '✉ messages: {n}', cardThreadLast: '🕒 last {d}', cardThreadBy: '↪ {w}: {t}',
  },
  el: {
    findCourse: 'Βρες μάθημα', moreFilters: '⋯ Φίλτρα', moreFiltersTitle: 'Έτος, τύπος, εξάμηνο και γραμμή',
    withExams: 'Με θέματα', withExamsTitle: 'Μόνο μαθήματα με θέματα ή αρχεία', favs: '★ Αγαπημένα', courses: 'Μαθήματα',
    groupOpen: 'Σύμπτυξη: {g}', groupClosed: 'Ανάπτυξη: {g}',
    you: 'Εσύ', online: 'Τοπικός server συνδεδεμένος', offline: 'Χωρίς σύνδεση', infraNone: 'Υποδομή: δεν βρέθηκε', infraFound: 'Υποδομή: {n}',
    themeNow: 'Θέμα: {t}', th_system: 'του συστήματος', th_light: 'φωτεινό', th_dim: 'ενδιάμεσο', th_dark: 'σκοτεινό', th_black: 'μαύρο',
    searchField: 'Αναζήτηση ή εντολή', mapOfCourse: 'Χάρτης', folder: 'Φάκελος', newSolution: 'Νέα λύση', publish: 'Δημοσίευση λύσης',
    tabExams: 'Θέματα και λύσεις', tabSolutions: 'Λύσεις', tabFiles: 'Αρχεία', tabForum: 'Forum', tabStats: 'Στατιστικά', tabsLabel: 'Μέρη της σελίδας του μαθήματος',
    examsWithPapers: '{n} εξεταστικές με θέματα', examsWithPaper: '1 εξεταστική με θέματα', noPapers: 'χωρίς θέματα ακόμη',
    semN: '{n}ο εξάμηνο', year: 'Έτος', pdf: 'PDF', yours: 'η λύση σου', yoursTitle: 'Δικό σου έγγραφο: {t}',
    gridNote: 'Κάθε κελί είναι μια εξεταστική: τα θέματά της και οι λύσεις σου. Ρίξε ένα αρχείο σε ένα κελί για να μπει εκεί. Οι λύσεις όλων, με τις τρεις καταστάσεις τους (πρόταση, υπό έλεγχο k/n, εγκεκριμένη με τη σφραγίδα), έρχονται με τον δείκτη των λύσεων (S5).',
    dates: 'Ημερομηνίες εξετάσεων', none: 'Τίποτα ακόμη.',
    channelP: 'Το κανάλι του μαθήματος στο chat του DesMou: απορίες, νήματα ανά εξεταστική και η συζήτηση των λύσεων.',
    forumP: 'Το νήμα του μαθήματος στο Forum της ΣΗΜΜΥ ανοίγει στο παράθυρο Forum του DesMou· το DesMou δεν διαβάζει ούτε δημοσιεύει εκεί.',
    statsTitle: 'Στατιστικά βαθμολογιών', statsLoading: 'Ρωτάω την υποδομή…', statsMain: 'Τα στατιστικά ανοίγουν στο κύριο παράθυρο.', solutionsMain: 'Οι λύσεις του repository ανοίγουν στο κύριο παράθυρο.',
    noInfra: 'Δεν βρέθηκε υποδομή', noInfraP: 'Τα στατιστικά βαθμολογιών έρχονται από την υποδομή του DesMou στη Σχολή (επίσημα συγκεντρωτικά, κανενός ο βαθμός). Όρισε τη διεύθυνσή της στις Ρυθμίσεις → «Υποδομή».',
    toSettings: '⚙ Ρυθμίσεις → Υποδομή', noData: 'Δεν υπάρχουν ακόμη στατιστικά για αυτό το μάθημα.', offlineAt: 'Εκτός σύνδεσης: τα στοιχεία της {d}.',
    allPeriods: 'Όλες', p_regular: 'Κανονική', p_resit: 'Επαναληπτική', p_degree: 'Επί πτυχίω', month: ['', 'Ιαν', 'Φεβ', 'Μαρ', 'Απρ', 'Μάι', 'Ιούν', 'Ιούλ', 'Αύγ', 'Σεπ', 'Οκτ', 'Νοέ', 'Δεκ'],
    n: 'Συμμετείχαν', pass: 'Πέρασαν', mean: 'Μέσος όρος', median: 'Διάμεσος', sd: 'σ', est: '≈ εκτίμηση από διαστήματα', few: 'λίγοι συμμετέχοντες (<10): δεν εμφανίζεται',
    histTitle: 'Κατανομή βαθμών · {e}', histNote: 'Οι μπάρες: πόσοι πήραν κάθε βαθμό· η διακεκομμένη γραμμή είναι η βάση.', trendTitle: 'Στις εξεταστικές',
    trendMean: 'Μέσος όρος', trendPass: 'Ποσοστό επιτυχίας', exam: 'Εξεταστική', src_official: 'επίσημα στοιχεία της Σχολής', src_teacher: 'στοιχεία που δημοσίευσε ο διδάσκων',
    src_contribution: 'ελεγμένη συνεισφορά', source: 'Πηγή: {s}', xlsx: '⬇ Excel (.xlsx)', xlsxTitle: 'Τα στοιχεία κάθε εξεταστικής σε υπολογιστικό φύλλο, φτιαγμένο εδώ· τίποτα δεν στέλνεται',
    tableCaption: 'Όλες οι εξεταστικές του μαθήματος',
    cardLabel: 'Συνδέσεις: {t}', cardPapers: '📄 {n} θέματα', cardDocs: '✎ {n} δικά σου', cardDates: '📅 {n} ημερομηνίες', cardExams: '📄 Θέματα και λύσεις',
    cardHint: '→ ή ένα κλικ: ό,τι συνδέεται με το μάθημα, ένα κλικ μακριά.',
    cardHintAny: '→ ή ένα κλικ: με τι συνδέεται. Esc για κλείσιμο.', cardDate: '📅 {d}', cardNewHere: '✍️ Νέα λύση εδώ', cardImportHere: 'Εισαγωγή αρχείου Markdown', cardOwnDoc: 'Δικό σου · σε αυτόν τον υπολογιστή',
    cardOpenEditor: '✎ Άνοιγμα στον editor', cardCourse: '📚 Το μάθημα', cardUnread: '● μη αναγνωσμένα: {n}', cardMsgs: '✉ φορτωμένα μηνύματα: {n}', cardOpenChannel: '💬 Άνοιγμα του καναλιού',
    cardPerson: 'Ψευδώνυμο στο chat', cardYou: 'Εσύ', cardLatest: '↪ Τελευταίο μήνυμα εδώ', cardCourseChannel: 'Το κανάλι του μαθήματος', cardUnknownYear: 'άγνωστο έτος',
    statSessions: 'εξεταστικές', statPapers: 'θέματα', statFolders: 'φάκελοι', favOn: 'Στα αγαπημένα', favOff: 'Αγαπημένο',
    threadWord: 'Νήμα', threadAria: 'Νήμα αυτής της εξεταστικής: {n} μηνύματα, {u} αδιάβαστα', threadAriaNone: 'Ξεκίνα το νήμα αυτής της εξεταστικής',
    cardThread: '💬 Νήμα · {n} μηνύματα', cardThreadStart: '💬 Ξεκίνα το νήμα', cardOpenThread: '💬 Άνοιγμα του νήματος', cardThreadOf: 'Νήμα εξεταστικής',
    cardThreadNone: 'Δεν υπάρχουν μηνύματα ακόμα', cardThreadMsgs: '✉ μηνύματα: {n}', cardThreadLast: '🕒 τελευταίο {d}', cardThreadBy: '↪ {w}: {t}',
  },
};
const shw = (k, vars) => {
  let s = shellWords[typeof lang === 'string' && lang === 'el' ? 'el' : 'en'][k] ?? k;
  if (vars && vars.n !== undefined && typeof cmOrdinal === 'function') vars = { nth: cmOrdinal(vars.n), ...vars }; // D353
  if (typeof s === 'string') for (const [a, b] of Object.entries(vars || {})) s = s.replaceAll('{' + a + '}', String(b));
  return s;
};
const shellNum = (v, d = 2) => Number(v).toLocaleString(typeof lang === 'string' && lang === 'el' ? 'el-GR' : 'en-GB', { maximumFractionDigits: d });

// ---------------------------------------------------------------- D3b: an explanation on every symbol
// Each symbol's name and one line on what it does, in Greek and English (keys: the element's id, or data-tip).
const SHELL_TIPS = {
  home: [['Αρχική', 'Η αρχική σελίδα: τα πρόσφατα, τα αγαπημένα και από πού να ξεκινήσεις.'], ['Home', 'The home page: what is recent, your favourites and where to start.']],
  help: [['Βοήθεια', 'Οδηγοί για κάθε μέρος του DesMou, και χωρίς σύνδεση.'], ['Help', 'Guides to every part of DesMou, offline too.']],
  features: [['Τι κάνει το DesMou', 'Όλες οι λειτουργίες και τι δουλεύει σε αυτόν τον υπολογιστή.'], ['What DesMou does', 'Every feature and what works on this computer.']],
  reload: [['Τοπική cache', 'Ξαναδιαβάζει τα θέματα και τα αρχεία που έχουν ήδη κατέβει.'], ['Local cache', 'Reads again the exams and files already downloaded.']],
  sync: [['Ανανέωση πηγών', 'Φέρνει τα νέα θέματα από τις δημόσιες πηγές· τίποτα δικό σου δεν στέλνεται.'], ['Refresh sources', 'Fetches new exams from the public sources; nothing of yours is sent.']],
  cancel: [['Ακύρωση', 'Σταματά την ανανέωση που τρέχει.'], ['Cancel', 'Stops the refresh that is running.']],
  planner: [['Planner', 'Το πρόγραμμα διαβάσματος, οι εξετάσεις και οι εργασίες σου· και στο κινητό ή στο ημερολόγιο.'], ['Planner', 'Your study plan, exams and tasks; on the phone or in a calendar too.']],
  navigator: [['Navigator', 'Ρώτα με δικά σου λόγια και σε πηγαίνει εκεί που χρειάζεσαι (Ctrl+K).'], ['Navigator', 'Ask in your own words and it takes you where you need (Ctrl+K).']],
  forum: [['Forum', 'Το Forum της ΣΗΜΜΥ στο δικό του παράθυρο· οι λήψεις στα Εισερχόμενα.'], ['Forum', 'The ΣΗΜΜΥ Forum in its own window; downloads go to the Inbox.']],
  web: [['Web', 'Αναζήτηση ή άνοιγμα ιστοσελίδας στον περιηγητή.'], ['Web', 'Search the web or open a website in your browser.']],
  discord: [['Discord', 'Το Discord της ΣΗΜΜΥ και τα φωνητικά του κανάλια.'], ['Discord', 'The ΣΗΜΜΥ Discord and its voice channels.']],
  chat: [['Chat', 'Κανάλια ανά μάθημα και μηνύματα, μέσα στο DesMou.'], ['Chat', 'Channels per course and messages, inside DesMou.']],
  feed: [['Τι νέο', 'Απαντήσεις σε σένα, νέα στα μαθήματά σου και νέα αρχεία θεμάτων, όλα από αυτόν τον υπολογιστή.'], ['What’s new', 'Replies to you, what is new in your courses and new exam files, all from this computer.']],
  inbox: [['Εισερχόμενα', 'Ό,τι κατέβασες ή έριξες εδώ, για να το βάλεις σε ένα μάθημα.'], ['Inbox', 'What you downloaded or dropped here, to file it under a course.']],
  docs: [['Έγγραφα · Editor', 'Οι λύσεις και οι σημειώσεις σου σε Markdown ή LaTeX, με προεπισκόπηση.'], ['Documents · Editor', 'Your solutions and notes in Markdown or LaTeX, with a preview.']],
  organize: [['Οργάνωση', 'Μετονομασίες και μετακινήσεις αρχείων ανάμεσα σε μαθήματα και εξεταστικές.'], ['Organize', 'Rename and move files between courses and exam sessions.']],
  profile: [['Προφίλ', 'Το προφίλ σου και τα posts για φίλους που διαλέγεις εσύ, κρυπτογραφημένα από άκρο σε άκρο.'], ['Profile', 'Your profile and posts for friends you choose, end-to-end encrypted.']],
  github: [['GitHub', 'Η ροή των λύσεων: υποβολή, έλεγχος και έγκριση στο αποθετήριο της κοινότητας.'], ['GitHub', 'The solutions’ workflow: submit, review and approve in the community repository.']],
  'menu-more': [['Κουμπιά του μενού', 'Δείξε ή κρύψε κουμπιά του rail· ένα κρυμμένο μένει στο Ctrl+K.'], ['Menu buttons', 'Show or hide the rail’s buttons; a hidden one stays in Ctrl+K.']],
  'cm-large': [['Χάρτης μαθημάτων', 'Όλα τα μαθήματα ανά ροή και εξάμηνο, σε δική του προβολή.'], ['Course map', 'Every course by row and semester, in a view of its own.']],
  'settings-open': [['Ρυθμίσεις', 'Θέμα, διάταξη, μενού, Forum, υποδομή· ιδιωτικές, σε αυτή τη συσκευή.'], ['Settings', 'Theme, layout, menu, Forum, infrastructure; private, on this device.']],
  lang: [['Γλώσσα', 'Ελληνικά ή English, σε όλη την εφαρμογή.'], ['Language', 'Greek or English, in the whole application.']],
  exit: [['Έξοδος', 'Κλείνει το DesMou· ό,τι αποθήκευσες μένει.'], ['Exit', 'Closes DesMou; what you saved stays.']],
  static: [['Στατική αρχική', 'Η αρχική χωρίς κινούμενα στοιχεία.'], ['Static home', 'The home page without moving parts.']],
  split: [['Χώρισμα', 'Πόσο πλάτος παίρνει το αριστερό και το δεξί πάνελ.'], ['Panel split', 'How wide the left and right panels are.']],
  'k-search': [['Αναζήτηση ή εντολή', 'Μαθήματα, θέματα, έγγραφα και εντολές, από οπουδήποτε (Ctrl+K).'], ['Search or command', 'Courses, exams, documents and commands, from anywhere (Ctrl+K).']],
  'k-nav': [['Navigator', 'Ο βοηθός του DesMou: βρίσκει και προτείνει, ποτέ δεν πράττει μόνος του.'], ['Navigator', 'DesMou’s helper: it finds and suggests, never acts by itself.']],
  'k-inbox': [['Εισερχόμενα', 'Τα αρχεία που περιμένουν να μπουν σε μάθημα.'], ['Inbox', 'The files waiting to be filed under a course.']],
  'k-me-who': [['Εσύ', 'Το ψευδώνυμό σου στο chat· κλικ για τα κανάλια και τα μηνύματα.'], ['You', 'Your chat pseudonym; click for the channels and messages.']],
  'k-me-theme': [['Θέμα', 'Γρήγορη αλλαγή: του συστήματος → φωτεινό → ενδιάμεσο → σκοτεινό → μαύρο.'], ['Theme', 'Quick switch: the system’s → light → dim → dark → black.']],
  'k-me-settings': [['Ρυθμίσεις', 'Όλες οι ρυθμίσεις: θέμα, γραμματοσειρά, μενού, Forum και υποδομή.'], ['Settings', 'Every setting: theme, font, menu, Forum and infrastructure.']],
  'k-fav': [['Αγαπημένο', 'Το μάθημα στα αγαπημένα σου, πρώτο στη λίστα.'], ['Favourite', 'The course among your favourites, first in the list.']],
  'k-folder': [['Φάκελος μαθήματος', 'Ανοίγει τον φάκελο του μαθήματος στον υπολογιστή, μπροστά και μεγιστοποιημένο.'], ['Course folder', 'Opens the course’s folder on this computer, in front and maximized.']],
  'k-new': [['Νέα λύση', 'Ένα νέο έγγραφο λύσης για το μάθημα, στον Editor.'], ['New solution', 'A new solution document for the course, in the Editor.']],
  'k-publish': [['Δημοσίευση λύσης', 'Η ροή GitHub: η λύση σου για έλεγχο από την κοινότητα, με προεπισκόπηση πριν σταλεί.'], ['Publish a solution', 'The GitHub workflow: your solution for the community’s review, with a preview before it is sent.']],
  'k-map': [['Ο χάρτης συνδέσεων του μαθήματος', 'Εξεταστικές, θέματα, λύσεις, κανάλι, Forum και στατιστικά του μαθήματος σε ένα δέντρο, και με πληκτρολόγιο.'], ['This course’s map of connections', 'Exam sessions, papers, your solutions, channel, Forum and statistics of the course in one tree, keyboard friendly.']],
  'k-chat': [['Το κανάλι του μαθήματος', 'Κατευθείαν στο chat του μαθήματος: απορίες και νήματα ανά εξεταστική.'], ['The course’s channel', 'Straight to the course’s chat: questions and threads per exam session.']],
  'k-side': [['Μαθήματα', 'Η λίστα των μαθημάτων και οι ανοιχτές προβολές.'], ['Courses', 'The list of courses and the open views.']],
  'k-more': [['Περισσότερα', 'Χώρισμα, προβολές, παράθυρα, ρυθμίσεις, γλώσσα και έξοδος.'], ['More', 'Panel split, views, windows, settings, language and exit.']],
  'k-xlsx': [['Excel (.xlsx)', 'Όλες οι εξεταστικές του μαθήματος σε φύλλο, για ανάλυση ή για ένα LLM· τίποτα δεν στέλνεται.'], ['Excel (.xlsx)', 'Every exam session of the course in a sheet, to analyse or give to an LLM; nothing is sent.']],
};
const SHELL_TIP_DELAY = 350;
const shellTip = { timer: 0, armed: null, shown: null, dismissed: null, key: 0 };
function shellTipWords(t) {
  const w = SHELL_TIPS[t?.dataset?.tip || t?.id];
  if (!w) return null;
  const [name, line] = w[typeof lang === 'string' && lang === 'el' ? 0 : 1];
  return { name: t.closest?.('aside>nav') ? (t.textContent.trim() || name) : name, line };
}
function shellTipTarget(el) {
  const t = el?.closest?.('[data-tip],aside>nav>button,#menu-more,#cm-large,#settings-open,#lang,#exit,#static,#split');
  return t && shellTipWords(t) ? t : null;
}
function shellTipBox(doc) {
  let b = doc.getElementById('k-tip');
  if (!b) {
    b = doc.createElement('div');
    b.id = 'k-tip';
    b.setAttribute('role', 'tooltip');
    b.hidden = true;
    b.append(doc.createElement('b'), doc.createElement('span'));
    doc.body.append(b);
  }
  return b;
}
function shellTipShow(t) {
  const doc = t.ownerDocument, w = shellTipWords(t);
  if (!w || !t.isConnected) return;
  const box = shellTipBox(doc);
  box.firstChild.textContent = w.name;
  box.lastChild.textContent = w.line;
  box.hidden = false;
  box.style.left = '0px'; box.style.top = '0px';
  const r = t.getBoundingClientRect(), vw = doc.documentElement.clientWidth, vh = doc.documentElement.clientHeight, bw = box.offsetWidth, bh = box.offsetHeight;
  let x, y;
  if ((t.closest('aside>nav') || t.id === 'menu-more') && doc.documentElement.dataset.railPlace !== 'top') { x = r.right + 10; y = r.top + r.height / 2 - bh / 2; box.dataset.side = 'right'; }
  else { x = r.left + r.width / 2 - bw / 2; y = r.bottom + 8; box.dataset.side = 'below'; if (y + bh > vh - 4) { y = r.top - bh - 8; box.dataset.side = 'above'; } }
  box.style.left = Math.round(Math.max(4, Math.min(x, vw - bw - 4))) + 'px';
  box.style.top = Math.round(Math.max(4, Math.min(y, vh - bh - 4))) + 'px';
  const ids = (t.getAttribute('aria-describedby') || '').split(/\s+/).filter(Boolean);
  if (!ids.includes('k-tip')) t.setAttribute('aria-describedby', [...ids, 'k-tip'].join(' '));
  shellTip.shown = t;
}
function shellTipHide() {
  clearTimeout(shellTip.timer);
  shellTip.timer = 0;
  for (const t of new Set([shellTip.armed, shellTip.shown])) {
    if (!t) continue;
    const ids = (t.getAttribute('aria-describedby') || '').split(/\s+/).filter((x) => x && x !== 'k-tip');
    if (ids.length) t.setAttribute('aria-describedby', ids.join(' ')); else t.removeAttribute('aria-describedby');
    // The browser's own tooltip was held back while ours could show: no double tooltip.
    if (t.dataset.tipTitle !== undefined) { t.title = t.dataset.tipTitle; delete t.dataset.tipTitle; }
    const box = t.ownerDocument.getElementById('k-tip');
    if (box) box.hidden = true;
  }
  shellTip.armed = shellTip.shown = null;
}
function shellTipArm(t) {
  if (shellTip.armed === t || shellTip.dismissed === t) return;
  shellTipHide();
  if (t.title) { t.dataset.tipTitle = t.title; t.removeAttribute('title'); }
  shellTip.armed = t;
  shellTip.timer = setTimeout(() => { shellTip.timer = 0; if (shellTip.armed === t) shellTipShow(t); }, SHELL_TIP_DELAY);
}
function shellTipsInstall(doc) {
  if (!doc || doc.kTips) return;
  doc.kTips = true;
  doc.addEventListener('pointerover', (e) => {
    if (e.pointerType === 'touch') return;
    const t = shellTipTarget(e.target);
    if (t) shellTipArm(t); else if (shellTip.armed && !shellTip.armed.contains(e.target)) shellTipHide();
  });
  doc.addEventListener('pointerout', (e) => {
    const t = shellTipTarget(e.target);
    if (t && !t.contains(e.relatedTarget)) { if (shellTip.dismissed === t) shellTip.dismissed = null; if (shellTip.armed === t) shellTipHide(); }
  });
  doc.addEventListener('focusin', (e) => {
    const t = shellTipTarget(e.target);
    // Keyboard focus: :focus-visible, or a key pressed just before (WebKit on macOS moves focus with keys other than Tab).
    if (t && (t.matches(':focus-visible') || Date.now() - shellTip.key < 1500)) shellTipArm(t);
  });
  doc.addEventListener('focusout', (e) => {
    const t = shellTipTarget(e.target);
    if (t && shellTip.armed === t) { shellTipHide(); if (shellTip.dismissed === t) shellTip.dismissed = null; }
  });
  doc.addEventListener('keydown', (e) => {
    shellTip.key = Date.now();
    if (e.key === 'Escape' && shellTip.armed) { shellTip.dismissed = shellTip.armed; shellTipHide(); }
  }, true);
  doc.addEventListener('pointerdown', () => { if (shellTip.armed) shellTipHide(); }, true);
  doc.defaultView?.addEventListener('scroll', () => { if (shellTip.shown) shellTipHide(); }, true);
}

// ---------------------------------------------------------------- D346: the symbols, drawn in the page
// Line icons on a 24 × 24 grid, drawn for DesMou (a stroke that takes the text's colour, round ends): the rail, the header, a course's tabs.
// A string is a path; an array is a shape: ['c', cx, cy, r] a circle, ['d', cx, cy, r] a filled dot, ['r', x, y, w, h, rx] a rectangle.
// Symbols are inline SVG, never an image or a font, so they follow the theme and the strict CSP lets them be.
const SHELL_ICONS = {
  home: ['M3.5 11 12 4l8.5 7', 'M6 9.5V20h12V9.5', 'M10 20v-5.5h4V20'],
  bulb: ['M9 18h6', 'M10 21h4', 'M12 3a6 6 0 0 0-3.6 10.8c.6.5.9 1.1.9 1.7V16h5.4v-.5c0-.6.3-1.2.9-1.7A6 6 0 0 0 12 3z'],
  sparkles: ['M11 3.5l1.9 5.4 5.4 1.9-5.4 1.9L11 18.1l-1.9-5.4L3.7 10.8l5.4-1.9z', 'M18.5 15.5l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8z'],
  folder: ['M3 7.5A1.5 1.5 0 0 1 4.5 6H9l2 2.5h8.5A1.5 1.5 0 0 1 21 10v8a1.5 1.5 0 0 1-1.5 1.5h-15A1.5 1.5 0 0 1 3 18z'],
  refresh: ['M20 11a8 8 0 0 0-14.3-4.5', 'M4 4v4h4', 'M4 13a8 8 0 0 0 14.3 4.5', 'M20 20v-4h-4'],
  stop: [['r', 6.5, 6.5, 11, 11, 2.5]],
  calendar: [['r', 4, 5.5, 16, 15, 3], 'M4 10h16', 'M8.5 3.5v4', 'M15.5 3.5v4'],
  compass: [['c', 12, 12, 9], 'M15.6 8.4l-2.1 5.1-5.1 2.1 2.1-5.1z'],
  forum: [['r', 3.5, 4.5, 17, 15, 3], 'M7.5 9h5', 'M7.5 12.5h9', 'M7.5 16h9'],
  headset: ['M4 14v-2a8 8 0 0 1 16 0v2', 'M4 14h3v5H5.5A1.5 1.5 0 0 1 4 17.5z', 'M17 14h3v3.5a1.5 1.5 0 0 1-1.5 1.5H17z'],
  chat: ['M5.5 5h13A2.5 2.5 0 0 1 21 7.5v8a2.5 2.5 0 0 1-2.5 2.5H13l-4.5 3.2V18H5.5A2.5 2.5 0 0 1 3 15.5v-8A2.5 2.5 0 0 1 5.5 5z'],
  inbox: ['M3.5 13.5 6 5.5h12l2.5 8', 'M3.5 13.5V18a1.5 1.5 0 0 0 1.5 1.5h14a1.5 1.5 0 0 0 1.5-1.5v-4.5', 'M3.5 13.5H9a3 3 0 0 0 6 0h5.5'],
  doc: ['M7 3.5h6.5L19 9v10.5a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1v-15a1 1 0 0 1 1-1z', 'M13.5 3.5V9H19', 'M9 13h6', 'M9 16.5h6'],
  grid: [['r', 4, 4, 6.5, 6.5, 2], ['r', 13.5, 4, 6.5, 6.5, 2], ['r', 4, 13.5, 6.5, 6.5, 2], ['r', 13.5, 13.5, 6.5, 6.5, 2]],
  branch: [['c', 6.5, 5.5, 2.2], ['c', 6.5, 18.5, 2.2], ['c', 17.5, 8.5, 2.2], 'M6.5 7.7v8.6', 'M17.5 10.7c0 3.3-2.2 5-5.2 5H9'],
  image: [['r', 3.5, 5, 17, 14, 3], ['c', 9, 10, 1.6], 'M4 17.5l5-4.5 3.5 3L16 12.5l4 3.5'],
  search: [['c', 11, 11, 6.5], 'M16 16l4.5 4.5'],
  users: [['c', 9, 8.5, 3.5], 'M2.8 19.5a6.2 6.2 0 0 1 12.4 0', ['c', 17, 9.5, 2.5], 'M16.8 14.3a5 5 0 0 1 4.4 5.2'],
  more: [['d', 12, 5.5, 1.7], ['d', 12, 12, 1.7], ['d', 12, 18.5, 1.7]],
  menu: ['M4 7h16', 'M4 12h16', 'M4 17h16'],
  moon: [['c', 12, 12, 8.5], ['half', 12, 3.5]],
  sliders: ['M4 7h9', 'M17 7h3', 'M4 17h3', 'M11 17h9', ['c', 15, 7, 2], ['c', 9, 17, 2]],
  star: ['M12 3.8l2.5 5.2 5.7.8-4.1 4 1 5.7L12 16.8l-5.1 2.7 1-5.7-4.1-4 5.7-.8z'],
  heart: ['M12 20s-7.5-4.6-7.5-10.3A4.2 4.2 0 0 1 12 7.4a4.2 4.2 0 0 1 7.5 2.3C19.5 15.4 12 20 12 20z'],
  user: [['c', 12, 8.5, 3.8], 'M4.8 20a7.2 7.2 0 0 1 14.4 0'],  // D413: a profile
  pencil: ['M4 20l1-4L16.5 4.5a2 2 0 0 1 2.8 2.8L7.8 18.8z', 'M14.5 6.5l3 3'],
  upload: ['M12 16V4.5', 'M7.5 9 12 4.5 16.5 9', 'M5 15v3.5A1.5 1.5 0 0 0 6.5 20h11a1.5 1.5 0 0 0 1.5-1.5V15'],
  network: [['c', 6, 6.5, 2.2], ['c', 18, 8, 2.2], ['c', 11.5, 18, 2.2], 'M8 7.2l7.8.5', 'M7 8.5l3.5 7.4', 'M16.8 10l-3.8 6.2'],
  hash: ['M9.5 4 8 20', 'M16 4l-1.5 16', 'M4.5 9h15', 'M4 15h15'],
  chart: ['M5 20v-9', 'M12 20V4', 'M19 20v-6'],
  close: ['M6 6l12 12', 'M18 6 6 18'],
  external: ['M14 4h6v6', 'M20 4l-8 8', 'M18 14v4.5a1.5 1.5 0 0 1-1.5 1.5h-11A1.5 1.5 0 0 1 4 18.5v-11A1.5 1.5 0 0 1 5.5 6H10'],
  send: ['M4 11.5 20 4l-6 16-2.5-6.5z', 'M11.5 13.5 20 4'],
  reply: ['M10 7 4 12l6 5', 'M4 12h9a7 7 0 0 1 7 7v1'],
  plus: ['M12 5v14', 'M5 12h14'],
  power: ['M12 3.5v8', 'M6.8 6.8a8 8 0 1 0 10.4 0'],
  windows: [['r', 3.5, 6.5, 12, 10, 2.5], ['r', 8.5, 9.5, 12, 10, 2.5]],
  layout: [['r', 3.5, 4.5, 17, 15, 3], 'M3.5 9.5h17', 'M10 9.5v10'],
  sidebar: [['r', 3.5, 4.5, 17, 15, 3], 'M9.5 4.5v15'],
  dockright: [['r', 3.5, 4.5, 17, 15, 3], 'M14.5 4.5v15'],
  float: [['r', 3.5, 4.5, 17, 15, 3], ['r', 10, 10, 7.5, 6.5, 1.5]],
  tag: ['M3.5 12.2V5.5a2 2 0 0 1 2-2h6.7l8.3 8.3a2 2 0 0 1 0 2.8l-5.9 5.9a2 2 0 0 1-2.8 0z', ['c', 8, 8, 1.4]],
  smile: [['c', 12, 12, 8.5], 'M8.5 14.2a4.2 4.2 0 0 0 7 0', ['d', 9.2, 9.8, .6], ['d', 14.8, 9.8, .6]],
  block: [['c', 12, 12, 8.5], 'M6 6l12 12'],
  trash: ['M4.5 7h15', 'M9.5 7V4.5h5V7', 'M6.5 7l.8 12.5h9.4L17.5 7', 'M10 11v5', 'M14 11v5'],
  earth: [['c',12,12,9], 'M3 12h18 M12 3c-5 5-5 13 0 18 M12 3c5 5 5 13 0 18'],
  pin: ['M9 4h6l-.9 5.2 3 3.1v1.2H6.9v-1.2l3-3.1z', 'M12 13.5V20'],
  chevron: ['M9.5 6l6 6-6 6'],  // D426
  chevronleft: ['M14.5 6l-6 6 6 6'],  // D426
  bookmark: ['M7 4.5h10v15.2l-5-3.7-5 3.7z'],
  trophy: ['M8 4.5h8v5a4 4 0 0 1-8 0z', 'M8 6H4.5v1.5A3.5 3.5 0 0 0 8 11', 'M16 6h3.5v1.5A3.5 3.5 0 0 1 16 11', 'M12 13.5V17', 'M8.5 20h7', 'M9.5 17h5'],
};
const SHELL_NAV_ICONS = { help: 'bulb', features: 'sparkles', reload: 'folder', sync: 'refresh', cancel: 'stop', planner: 'calendar', navigator: 'compass', forum: 'forum',
  discord: 'headset', web: 'earth', chat: 'chat', feed: 'heart', inbox: 'inbox', docs: 'doc', organize: 'grid', github: 'branch', profile: 'user', static: 'image', 'settings-open': 'sliders', exit: 'power' };
function shellIcon(name, doc) {
  doc = doc || document;
  const span = doc.createElement('span');
  span.className = 'k-ico';
  span.dataset.ico = name;
  span.setAttribute('aria-hidden', 'true');
  const svg = shellSvg(doc, 'svg', { viewBox: '0 0 24 24', focusable: 'false' });
  for (const sh of SHELL_ICONS[name] || []) {
    if (typeof sh === 'string') svg.append(shellSvg(doc, 'path', { d: sh }));
    else if (sh[0] === 'c') svg.append(shellSvg(doc, 'circle', { cx: sh[1], cy: sh[2], r: sh[3] }));
    else if (sh[0] === 'd') svg.append(shellSvg(doc, 'circle', { cx: sh[1], cy: sh[2], r: sh[3], class: 'k-fill' }));
    else if (sh[0] === 'r') svg.append(shellSvg(doc, 'rect', { x: sh[1], y: sh[2], width: sh[3], height: sh[4], rx: sh[5] || 0 }));
    else if (sh[0] === 'half') svg.append(shellSvg(doc, 'path', { d: `M${sh[1]} ${sh[2]}a8.5 8.5 0 0 1 0 17z`, class: 'k-fill' }));
  }
  span.append(svg);
  return span;
}
// The symbol first in a button or a link, once; the words stay its accessible name and its tooltip.
function shellIconize(el, name) {
  if (!el || !SHELL_ICONS[name] || (!el.ownerDocument && typeof document === 'undefined')) return el;  // no page, no symbol (the contract tests)
  const old = el.querySelector?.(':scope>.k-ico');
  if (old && old.dataset.ico === name) return el;
  old?.remove();
  el.prepend(shellIcon(name, el.ownerDocument));
  return el;
}
function shellIcons() {
  for (const [id, name] of Object.entries(SHELL_NAV_ICONS)) {
    const b = $(id);
    if (!b) continue;
    shellIconize(b, name);
    if (!b.title && b.dataset.tipTitle === undefined && b.closest('aside')) b.title = b.textContent.trim(); // (not while a tooltip holds its title back)
  }
  shellIconize($('cm-large'), 'network');
  shellIconize($('view-menu')?.querySelector('summary'), 'layout');
  shellIconize($('window-summary'), 'windows');
  if (!shellIcons.watch && typeof MutationObserver === 'function') { // a button whose words are set again (a count, a language) gets its symbol back
    shellIcons.watch = new MutationObserver(() => {
      if (shellIcons.queued) return;
      shellIcons.queued = true;
      queueMicrotask(() => { shellIcons.queued = false; shellIcons(); });
    });
    for (const el of [document.querySelector('aside>nav'), $('k-more-pop'), $('cm-head')]) if (el) shellIcons.watch.observe(el, { childList: true, subtree: true });
  }
}

// ---------------------------------------------------------------- D3c: the sidebar «Μαθήματα» as drawn
const shellFold = new Map(); // a group's key → open (true) or folded (false), as the person left it in this session
function shellGroupOpen(key, active, first, all) {
  if (shellFold.has(key)) return shellFold.get(key);
  return !!all || key === 'fav' || !!first || active; // favourites and the first semester open; the others folded until a filter or a search (or Settings → «Ανά εξάμηνο»/«Ανά έτος»: all open)
}
function shellCourses(target, all, ctx) {
  const f = cmState, query = $('query')?.value || '', active = cmActive(f, query);
  // D346: Settings → «Ομαδοποίηση» and «Φίλτρο» (kept since D3, honoured only by the old list until now) apply to this list: the default
  // («none») is the shell's own (favourites, then the semesters, folded but the first); «Ανά εξάμηνο» lists the semesters all open;
  // «Ανά έτος» groups by study year or by exam year (the basis chosen), all open; the filter keeps the favourites or the courses with material.
  const cfg = (typeof settingsValue === 'object' && settingsValue?.course_list) || {};
  let rows = all.filter((c) => cmPasses(c, f, ctx, false));
  const open = (c) => workspaceOpen('course', c.id), out = [];
  if ((cfg.filter === 'favorites' || cfg.filter === 'material') && typeof settingsCourseGroups === 'function') rows = settingsCourseGroups(rows, data, { ...cfg, group: 'none' })[0].courses;
  const groups = [], every = cfg.group === 'semester' || cfg.group === 'year';
  if (cfg.group === 'year' && typeof settingsCourseGroups === 'function') {
    for (const g of settingsCourseGroups(rows, data, { ...cfg, filter: 'all' })) groups.push({ key: 'y-' + g.kind + '-' + g.key, label: settingsGroupLabel(g), courses: g.courses });
  } else {
    const favs = rows.filter((c) => ctx.favorites.has(c.id));
    if (favs.length && !active && cfg.filter !== 'favorites') groups.push({ key: 'fav', label: shw('favs'), courses: favs }); // while a search or a filter narrows the list, a course is listed once: no group of the favourites
    for (const g of cmBySemester(rows, f)) groups.push({ key: 'sem' + g.sem, label: g.sem ? cmw('semN', { n: g.sem }) : cmw('semNone'), courses: g.courses });
  }
  if (!rows.length) out.push(node('p', cmw('none')));
  const firstSem = groups.find((g) => g.key !== 'fav')?.key;
  for (const g of groups) {
    const on = shellGroupOpen(g.key, active, g.key === firstSem, every);
    const head = button('', () => {
      shellFold.set(g.key, !on);
      browse();
      $('k-cat-' + g.key)?.focus();
    });
    head.className = 'k-cat';
    head.id = 'k-cat-' + g.key;
    head.setAttribute('aria-expanded', String(on));
    head.setAttribute('aria-controls', 'k-list-' + g.key);
    head.title = shw(on ? 'groupOpen' : 'groupClosed', { g: g.label });
    const chev = node('span', on ? '▾' : '▸');
    chev.className = 'k-chev';
    chev.setAttribute('aria-hidden', 'true');
    const count = node('span', String(g.courses.length));
    count.className = 'k-count';
    head.append(chev, node('span', g.label), count);
    const list = node('div');
    list.className = 'k-cat-list';
    list.id = 'k-list-' + g.key;
    list.hidden = !on;
    if (on) list.append(...g.courses.map((c) => shellRow(cmCourseItem(c, open)))); // folded groups build no rows
    out.push(head, list);
  }
  target.replaceChildren(...out);
  shellStoriesDraw();
  return active ? rows.length : null;
}
// D346 (Instagram): a gradient ring round a course's avatar while its chat, or one of its exam threads, has something new.
function shellStory(courseId) {
  if (typeof chatCourseChannel !== 'function' || typeof chat !== 'object') return false;
  const ch = chatCourseChannel(courseId);
  if (!ch) return false;
  if ((chat.state?.stats?.[ch]?.unread || 0) > 0) return true;
  const n = ch.slice('course:'.length);
  return typeof chatThreadsList === 'function' && chatThreadsList().some((t) => t.unread > 0 && String(t.id).startsWith('exam:' + n + ':'));
}
function shellStoriesDraw() {
  if (typeof document === 'undefined') return;
  for (const row of document.querySelectorAll('#courses .course-row,#k-stories [data-story-course]')) {
    const id = row.querySelector?.('[data-cm-course]')?.dataset.cmCourse || row.dataset.storyCourse;
    if (id && shellStory(id)) row.dataset.story = '1';
    else delete row.dataset.story;
  }
}
// A row of «Νέα»'s list: the course's name in its own span, so it stays on one line with an ellipsis after the badge.
function shellRow(row) {
  const b = row.querySelector?.('[data-cm-course]') || row, t = b.firstChild;
  if (t && t.nodeType === 3) { const s = node('span', t.textContent); s.className = 'k-name'; s.title = t.textContent; t.replaceWith(s); }  // D385: the whole name on hover
  if (b.dataset?.cmCourse && row !== b) { row.dataset.card = 'course'; row.dataset.cardId = b.dataset.cmCourse; } // D5
  return row;
}
// The person's panel at the sidebar's foot: the chat pseudonym, the connection and the infrastructure, ◐ and ⚙.
function shellMe() {
  const aside = document.querySelector('.layout>aside');
  if (!aside) return;
  let me = $('k-me');
  if (!me) {
    me = node('div');
    me.id = 'k-me';
    me.className = 'k-me';
    const av = node('span');
    av.className = 'k-av';
    av.setAttribute('aria-hidden', 'true');
    const who = button('', () => workspaceOpen('chat'));
    who.className = 'k-who';
    who.dataset.tip = 'k-me-who';
    who.append(node('b'), node('span'));
    const theme = button('', shellThemeNext);
    theme.append(shellIcon('moon'));
    theme.id = 'k-me-theme';
    theme.dataset.tip = 'k-me-theme';
    theme.className = 'k-icon';
    const gear = button('', () => settingsOpen());
    gear.append(shellIcon('sliders'));
    gear.id = 'k-me-settings';
    gear.dataset.tip = 'k-me-settings';
    gear.className = 'k-icon';
    me.append(av, who, theme, gear);
    aside.append(me);
  }
  const name = (typeof chat === 'object' && chat?.state?.me?.name) || shw('you');
  me.querySelector('.k-av').textContent = name.slice(0, 1).toUpperCase();
  me.querySelector('.k-who b').textContent = name;
  const inf = typeof settingsInfraState !== 'undefined' ? settingsInfraState : null;
  const line = [shw(typeof connected !== 'undefined' && connected ? 'online' : 'offline')];
  if (inf) line.push(inf.state === 'found' ? shw('infraFound', { n: inf.name }) : shw('infraNone'));
  me.querySelector('.k-who span').textContent = line.join(' · ');
  me.dataset.infra = inf?.state || '';
  const t = typeof settingsValue === 'object' ? settingsValue?.workspace?.theme || 'system' : 'system';
  me.querySelector('#k-me-theme').setAttribute('aria-label', shw('themeNow', { t: shw('th_' + t) }));
  me.querySelector('#k-me-settings').setAttribute('aria-label', typeof sw === 'function' ? sw('open') : 'Settings');
}
async function shellThemeNext() {
  if (typeof settingsLoaded === 'undefined' || !settingsLoaded) return;
  const order = ['system', 'light', 'dim', 'dark', 'black'], next = settingsCopy();
  next.workspace.theme = order[(order.indexOf(next.workspace.theme) + 1) % order.length];
  await settingsSave(next);
  shellMe();
}
function shellInfraChanged() { shellMe(); }

// ---------------------------------------------------------------- D3e: the header's search field and icons
// The rail's home tile shows the application's own mark: the header's picture of DesMou's icon (D378), a picture of its own, the same file.
function shellHomeMark() {
  const home = $('home'), mark = document.querySelector('header .brand-k .mk');
  if (!home || !mark || home.querySelector('.k-home-mark')) return;
  const img = document.createElement('img');
  img.className = 'k-home-mark';
  img.src = mark.getAttribute('src') || mark.dataset.src || '/brand/desmou/icon.svg'; // D421: the header's mark may already be inline (web/brand.js)
  img.alt = '';
  img.width = img.height = 44;
  img.setAttribute('aria-hidden', 'true');
  home.prepend(img);
  if (typeof dmMarkUpgrade === 'function') dmMarkUpgrade(img); // D421: the same mark, inline, so it answers the pointer
}
function shellHeader() {
  shellHomeMark();
  if (typeof dmMarkInstall === 'function') dmMarkInstall(); // D421: the header's mark inline (web/brand.js, tools/brand_mark.py)
  const head = document.querySelector('body>header');
  if (!head || $('k-tools')) return;
  const tools = node('div');
  tools.id = 'k-tools';
  tools.className = 'k-tools';
  const search = button('', () => { if (typeof discoveryOpen === 'function') discoveryOpen(); });
  search.id = 'k-search';
  search.dataset.tip = 'k-search';
  search.className = 'k-ask';
  search.append(shellIcon('search'), node('span'), node('kbd', 'Ctrl K'));
  const nav = button('', () => (typeof navigatorPopToggle === 'function' ? navigatorPopToggle() : workspaceOpen('navigator'))); // D346: the Navigator in a pop-up, to ask at once
  nav.id = 'k-nav'; nav.dataset.tip = 'k-nav'; nav.className = 'k-icon';
  nav.append(shellIcon('compass'));
  nav.setAttribute('aria-haspopup', 'dialog');
  const inbox = button('', () => workspaceOpen('inbox'));
  inbox.id = 'k-inbox'; inbox.dataset.tip = 'k-inbox'; inbox.className = 'k-icon';
  inbox.append(shellIcon('inbox'));
  tools.append(search, nav, inbox);
  head.insertBefore(tools, $('lang'));
}
function shellLabels() {
  const s = $('k-search');
  if (s) { s.children[1].textContent = shw('searchField'); s.setAttribute('aria-label', shw('searchField') + ' (Ctrl+K)'); }
  $('k-nav')?.setAttribute('aria-label', 'Navigator');
  $('k-side')?.setAttribute('aria-label', SHELL_TIPS['k-side'][typeof lang === 'string' && lang === 'el' ? 0 : 1][0]);
  $('k-inbox')?.setAttribute('aria-label', SHELL_TIPS['k-inbox'][typeof lang === 'string' && lang === 'el' ? 0 : 1][0]);
  const q = $('query');
  if (q) q.placeholder = shw('findCourse');
  if (typeof histLabels === 'function') histLabels(); // S2a
  shellMe();
}
// USER 19:55: in «Νέα» the header's tools (the split, the static home, the views and windows menus, ⚙, the language
// and exit) sit in one «⋮» menu; the same elements, moved into it.
function shellMoreToggle(open) {
  const btn = $('k-more'), pop = $('k-more-pop');
  if (!btn || !pop) return;
  const on = open === undefined ? pop.hidden : !!open;
  pop.hidden = !on;
  btn.setAttribute('aria-expanded', String(on));
  if (on) ([...pop.querySelectorAll('button:not(:disabled),select,input,summary')].find((el) => el.offsetParent !== null) || pop).focus();
}
function shellMoreMenu() {
  const tools = $('k-tools');
  if (!tools) return;
  if (!$('k-more')) {
    const btn = button('', () => shellMoreToggle());
    btn.append(shellIcon('more'));
    btn.id = 'k-more';
    btn.className = 'k-icon k-more';
    btn.dataset.tip = 'k-more';
    btn.setAttribute('aria-haspopup', 'true');
    btn.setAttribute('aria-expanded', 'false');
    btn.setAttribute('aria-controls', 'k-more-pop');
    const pop = node('div');
    pop.id = 'k-more-pop';
    pop.className = 'k-more-pop';
    pop.hidden = true;
    pop.tabIndex = -1;
    pop.setAttribute('role', 'group');
    tools.append(btn, pop);
    document.addEventListener('pointerdown', (e) => { if (!pop.hidden && !pop.contains(e.target) && !btn.contains(e.target) && !e.target.closest?.('dialog,#view-menu,#window-menu')) shellMoreToggle(false); }, true);
    document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && !pop.hidden && (pop.contains(document.activeElement) || document.activeElement === btn)) { shellMoreToggle(false); btn.focus(); } });
    pop.addEventListener('click', (e) => { if (e.target.closest?.('#settings-open,#static,#exit')) shellMoreToggle(false); }); // D353: a choice that opens a dialog or leaves the page closes the menu behind it
  }
  const pop = $('k-more-pop'), bar = document.querySelector('body>header .toolbar') || pop.querySelector('.toolbar'), lang_ = $('lang'), exit = $('exit');
  for (const el of [bar, lang_, exit]) if (el && el.parentElement !== pop) pop.append(el);
  $('k-more').setAttribute('aria-label', SHELL_TIPS['k-more'][typeof lang === 'string' && lang === 'el' ? 0 : 1][0]);
}
// D353: below 900 px the courses are a drawer beside the rail (web/social.css). The ☰ of the header opens it; a choice in it, Esc or a
// click elsewhere closes it. Above 900 px the button is not shown and the class does nothing.
// D426: the same drawer is the courses list at every width unless the person pins it (Settings ▸ workspace.courses_panel).
let shellSideGeneration = 0;
function shellSideToggle(open) {
  const opening = ++shellSideGeneration;
  const layout = document.querySelector('.layout'), btn = $('k-side'), aside = layout?.querySelector(':scope>aside');
  if (!layout || !btn || !aside || aside.hidden) return;
  const on = open === undefined ? !layout.classList.contains('k-side-open') : !!open;
  layout.classList.toggle('k-side-open', on);
  btn.setAttribute('aria-expanded', String(on));
  $('k-courses-tab')?.setAttribute('aria-expanded', String(on));
  // Do not leave a focus callback queued after Escape or an outside click.
  // It can consume the next Enter intended for the courses tab.
  if (on && open !== undefined) {
    const field = aside.querySelector('#query') || aside;
    field.focus?.({ preventScroll: true });
    // The visibility transition can still hide the field during the click.
    // Retry only for this opening, and never take focus from another control.
    const trigger = document.activeElement;
    if (trigger !== field) requestAnimationFrame(() => {
      if (opening === shellSideGeneration && layout.classList.contains('k-side-open') && (document.activeElement === trigger || document.activeElement === document.body))
        field.focus?.({ preventScroll: true });
    });
  }
}
// ---------------------------------------------------------------- D426: the courses list, hidden, with its «Εμφάνιση» tab
// USER 10/12/2026 14:35: «το μενού των μαθημάτων να είναι αναδυόμενο και να κρύβεται. όταν πας εκεί να εμφανίζει ένα πολύ ωραίο …
// αναπτυσσόμενο που να λέει εμφάνιση». Beside the rail, where the list was, a thin tab waits; the pointer near that edge (or the
// keyboard's focus) unfolds it into «Εμφάνιση μαθημάτων», and a press slides the list over the page. The pin in the list's head keeps
// it beside the rail as before; «Απόκρυψη» there hides it again. The choice is a setting (workspace.courses_panel).
const SHELL_COURSES_WORDS = {
  el: { show: 'Εμφάνιση', what: 'μαθημάτων', tip: 'Εμφάνιση της λίστας μαθημάτων', pin: 'Καρφίτσωμα δίπλα στο μενού', unpin: 'Απόκρυψη της λίστας' },
  en: { show: 'Show', what: 'courses', tip: 'Show the course list', pin: 'Pin beside the menu', unpin: 'Hide the list' },
};
const shellCw = (k) => SHELL_COURSES_WORDS[typeof lang === 'string' && lang === 'el' ? 'el' : 'en'][k];
function shellCoursesPinned() { return document.documentElement.dataset.courses === 'pinned'; }
async function shellCoursesPin(pinned) {
  const html = document.documentElement, before = html.dataset.courses;
  if (pinned) html.dataset.courses = 'pinned'; else delete html.dataset.courses;
  shellSideToggle(false);
  shellCoursesDraw();
  if (typeof settingsWorkspaceSave === 'function' && !(await settingsWorkspaceSave({ courses_panel: pinned ? 'pinned' : 'popup' }))) {
    if (before === undefined) delete html.dataset.courses; else html.dataset.courses = before;  // not saved: as it was
    shellCoursesDraw();
  }
}
function shellCoursesDraw() {
  const tab = $('k-courses-tab'), pin = $('k-courses-pin');
  if (tab) {
    tab.querySelector('.k-ct-show').textContent = shellCw('show');
    tab.querySelector('.k-ct-what').textContent = shellCw('what');
    tab.setAttribute('aria-label', shellCw('tip'));
    tab.hidden = shellCoursesPinned();
  }
  if (pin) {
    const pinned = shellCoursesPinned();
    pin.replaceChildren(shellIcon(pinned ? 'chevronleft' : 'pin'));
    pin.setAttribute('aria-label', shellCw(pinned ? 'unpin' : 'pin'));
    pin.title = shellCw(pinned ? 'unpin' : 'pin');
    pin.setAttribute('aria-pressed', String(pinned));
  }
}
function shellCoursesInstall() {
  const layout = document.querySelector('.layout'), aside = layout?.querySelector(':scope>aside');
  if (!layout || !aside || $('k-courses-tab')) return;
  const tab = document.createElement('button');
  tab.type = 'button'; tab.id = 'k-courses-tab'; tab.className = 'k-courses-tab';
  tab.setAttribute('aria-controls', 'courses'); tab.setAttribute('aria-expanded', 'false');
  const words = document.createElement('span'); words.className = 'k-ct-words';
  const show = document.createElement('span'); show.className = 'k-ct-show';
  const what = document.createElement('span'); what.className = 'k-ct-what';
  words.append(show, ' ', what);
  tab.append(shellIcon('chevron'), words);
  tab.addEventListener('click', () => shellSideToggle(true));
  const edge = document.createElement('div'); edge.id = 'k-courses-edge'; edge.className = 'k-courses-edge'; edge.setAttribute('aria-hidden', 'true');
  let leave = 0;
  const near = (on) => { clearTimeout(leave); if (on) tab.classList.add('near'); else leave = setTimeout(() => tab.classList.remove('near'), 380); };
  for (const el of [edge, tab]) { el.addEventListener('pointerenter', () => near(true)); el.addEventListener('pointerleave', () => near(false)); }
  edge.addEventListener('click', () => shellSideToggle(true));
  document.body.append(edge, tab);
  const head = aside.querySelector('.cm-title');
  if (head && !$('k-courses-pin')) {
    const pin = document.createElement('button');
    pin.type = 'button'; pin.id = 'k-courses-pin'; pin.className = 'k-courses-pin';
    pin.addEventListener('click', () => shellCoursesPin(!shellCoursesPinned()));
    head.append(pin);
  }
  shellCoursesDraw();
}
function shellSideInstall() {
  const head = document.querySelector('body>header'), layout = document.querySelector('.layout');
  if (!head || !layout || $('k-side')) return;
  const btn = button('', () => shellSideToggle());
  btn.id = 'k-side';
  btn.className = 'k-icon k-side';
  btn.dataset.tip = 'k-side';
  btn.setAttribute('aria-controls', 'courses');
  btn.setAttribute('aria-expanded', 'false');
  btn.append(shellIcon('menu'));
  head.insertBefore(btn, head.firstChild);
  document.addEventListener('pointerdown', (e) => {
    if (layout.classList.contains('k-side-open') && !e.target.closest?.('.layout>aside,#k-side,#k-tip,#k-courses-tab,#k-courses-edge')) shellSideToggle(false);
  }, true);
  layout.addEventListener('click', (e) => {
    if (layout.classList.contains('k-side-open') && e.target.closest?.('.layout>aside>nav button,.layout>aside [data-cm-course],.layout>aside .open-views button,.layout>aside #cm-large')) shellSideToggle(false);
  });
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape' && layout.classList.contains('k-side-open') && !document.querySelector('dialog[open]')) { shellSideToggle(false); btn.focus(); }
  });
}
// Called by settingsShellApply (D3) and on the first paint: the parts the shell adds and its explanations in every DesMou window.
function shellApply() {
  if (typeof document === 'undefined' || !document.body) return;
  shellHeader();
  shellSideInstall();
  shellCoursesInstall();  // D426
  if (typeof spaceInstall === 'function') spaceInstall();  // S2b
  shellMoreMenu();
  shellIcons();
  if (typeof navPopInstall === 'function') navPopInstall(); // D346
  const docs = typeof windowsDocs === 'function' ? windowsDocs() : [document];
  for (const doc of docs) { shellTipsInstall(doc); shellCardsInstall(doc); if (typeof histInstallDoc === 'function') histInstallDoc(doc); } // S2a: the keys and the mouse in every DesMou window
  shellLabels();
}

// ---------------------------------------------------------------- D3d: the course page as drawn
const shellCourseTab = new Map(); // course id → the tab last open on its page (this session)
const SHELL_TABS = ['exams', 'solutions', 'files', 'channel', 'forum', 'stats']; // D407: «Λύσεις», the solutions repository (web/workflow.js)
let shellSerial = 0;
function shellSlug(title) { return String(title || '').toLocaleLowerCase('el').normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^\p{L}\p{N}]+/gu, '-').replace(/^-+|-+$/g, '').slice(0, 40); }
function shellExamSessions(c) {
  const rows = (data?.artifacts || []).filter((a) => a.course_id === c.id);
  return new Set(rows.map((a) => String(a.year ?? '?') + '|' + (a.period || ''))).size;
}
function shellCourseLine(c) {
  const parts = [cmRowName(cmRowOf(c), data?.flows)];
  const sems = (c.semesters || []).filter(Number.isInteger);
  if (sems.length) parts.push(sems.map((s) => shw('semN', { n: s })).join(' / '));
  const n = shellExamSessions(c);
  parts.push(n === 0 ? shw('noPapers') : n === 1 ? shw('examsWithPaper') : shw('examsWithPapers', { n }));
  return parts.join(' · ');
}
function shellCoursePage(panel, t, c) {
  const root = node('div');
  root.className = 'k-course';
  root.dataset.course = c.id;
  // D346 (Instagram): a profile: a cover in the course's colour, its avatar on the cover's edge (a ring while its chat has news),
  // the name and the line, three counts, and the buttons; then the tabs, each with its symbol, and the grid under them.
  const row = cmRowOf(c), kind = cmType(row);
  root.classList.add('cm-t-' + kind);
  const cover = node('div');
  cover.className = 'k-cover';
  cover.setAttribute('aria-hidden', 'true');
  root.append(cover);
  const head = node('div');
  head.className = 'k-course-h';
  const av = node('span', row);
  av.className = 'k-prof-av';
  av.setAttribute('aria-hidden', 'true');
  if (shellStory(c.id)) av.dataset.story = '1';
  head.append(av);
  const titles = node('div');
  titles.className = 'k-prof-main';
  const sub = node('p', shellCourseLine(c));
  sub.className = 'k-sub';
  const exams_ = (data?.exams || []).filter((r) => r.course_id === c.id), files_ = (data?.folders || []).filter((r) => r.course_id === c.id), papers_ = (data?.artifacts || []).filter((r) => r.course_id === c.id);
  const stats = node('ul');
  stats.className = 'k-stats-row';
  for (const [n, key] of [[exams_.length, 'statSessions'], [papers_.length, 'statPapers'], [files_.length, 'statFolders']]) {
    const li = node('li'), b = node('b', String(n));
    li.append(b, node('span', shw(key)));
    stats.append(li);
  }
  titles.append(node('h2', c.title), sub, stats);
  head.append(titles);
  if (!childNonce) {
    const acts = node('div');
    acts.className = 'k-acts';
    const fav = settingsFavoriteButton(c.id, c.title);
    fav.classList.add('k-btn', 'k-star');
    fav.dataset.tip = 'k-fav';
    fav.dataset.on = shw('favOn');
    fav.dataset.off = shw('favOff');
    const folder = orgFolderButton(c);
    folder.textContent = shw('folder');
    shellIconize(folder, 'folder');
    folder.classList.add('k-btn');
    folder.dataset.tip = 'k-folder';
    const neu = button(shw('newSolution'), () => docsCreate('markdown', 'solution', { title: '', course: c.id, exam: '', problem: '' }));
    shellIconize(neu, 'pencil');
    neu.className = 'k-btn';
    neu.dataset.tip = 'k-new';
    neu.dataset.courseNew = 'markdown';
    neu.disabled = !connected;
    const pub = button(shw('publish'), () => workspaceOpen('github'));
    shellIconize(pub, 'upload');
    pub.className = 'k-btn k-primary';
    pub.dataset.tip = 'k-publish';
    const talk = button('#' + shellSlug(c.title), () => chatOpen(c.id)); // USER 19:51: straight to the course's chat
    shellIconize(talk, 'chat');
    talk.className = 'k-btn k-channel';
    talk.dataset.tip = 'k-chat';
    const map = button(shw('mapOfCourse'), () => (typeof connectionsOpen === 'function' ? connectionsOpen(c.id) : workspaceOpen('connections'))); // D7
    shellIconize(map, 'network');
    map.className = 'k-btn k-map';
    map.dataset.tip = 'k-map';
    acts.append(fav, talk, folder, map, neu, pub);
    head.append(acts);
  }
  root.append(head);
  if (c.unresolved) root.append(node('p', tr('unresolved')));
  const serial = ++shellSerial, tabs = node('div'), body = node('div');
  tabs.className = 'k-subtabs';
  tabs.setAttribute('role', 'tablist');
  tabs.setAttribute('aria-label', shw('tabsLabel'));
  body.className = 'k-tabpanel';
  body.setAttribute('role', 'tabpanel');
  body.tabIndex = 0;
  const words = { exams: shw('tabExams'), solutions: shw('tabSolutions'), files: shw('tabFiles'), channel: '#' + shellSlug(c.title), forum: shw('tabForum'), stats: shw('tabStats') };
  const symbols = { exams: 'grid', solutions: 'branch', files: 'folder', channel: 'chat', forum: 'forum', stats: 'chart' };
  // A tab can be replaced without another chat update. Drop its registrations
  // on replacement or unmount, never just because the panel moved to a popup.
  let releaseTab;
  panel.cleanup = () => { releaseTab?.(); releaseTab = null; };
  const select = (key, focus) => {
    shellCourseTab.set(c.id, key);
    for (const b of tabs.children) {
      const on = b.dataset.tab === key;
      b.setAttribute('aria-selected', String(on));
      b.tabIndex = on ? 0 : -1;
      if (on) { body.setAttribute('aria-labelledby', b.id); if (focus) b.focus(); }
    }
    panel.cleanup();
    body.dataset.tab = key;
    body.replaceChildren();
    releaseTab = shellTabDraw(body, key, c, t);
    if (typeof histNote === 'function') histNote(); // S2a: a course's tab is a place (web/navhistory.js)
    if (typeof dockOpenList === 'function') dockOpenList(); // D426: the open list names the course's tab
  };
  for (const key of SHELL_TABS) {
    const b = button(words[key], () => select(key));
    shellIconize(b, symbols[key]);
    b.setAttribute('role', 'tab');
    b.id = `k-tab-${serial}-${key}`;
    b.dataset.tab = key;
    b.setAttribute('aria-controls', `k-panel-${serial}`);
    tabs.append(b);
  }
  body.id = `k-panel-${serial}`;
  tabs.addEventListener('keydown', (e) => {
    const i = SHELL_TABS.indexOf(shellCourseTab.get(c.id) || 'exams');
    const j = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: SHELL_TABS.length - 1 }[e.key];
    if (j === undefined) return;
    e.preventDefault();
    select(SHELL_TABS[(j + SHELL_TABS.length) % SHELL_TABS.length], true);
  });
  root.append(tabs, body);
  panel.append(root);
  select(SHELL_TABS.includes(shellCourseTab.get(c.id)) ? shellCourseTab.get(c.id) : 'exams');
}
function shellTabDraw(body, key, c, t) {
  const exams = (data?.exams || []).filter((r) => r.course_id === c.id), folders = (data?.folders || []).filter((r) => r.course_id === c.id), artifacts = (data?.artifacts || []).filter((r) => r.course_id === c.id);
  if (key === 'exams') {
    const releaseGrid = shellGrid(body, c, exams, folders, artifacts);
    body.append(node('h3', shw('dates')));
    const table = node('table'), head = node('tr');
    table.className = 'k-dates';
    for (const k of ['year', 'period', 'date', 'status', 'source']) head.append(node('th', tr(k)));
    const thead = node('thead');
    thead.append(head);
    const tbody = node('tbody');
    for (const e of exams.slice().sort((a, b) => b.year - a.year || a.period.localeCompare(b.period) || (a.date || '').localeCompare(b.date || ''))) {
      const row = node('tr');
      for (const v of [e.year, e.raw_period, e.date ? [e.date, e.time || tr('unknown')].join(' ') : tr('unknown'), e.date_status, [e.published_source, e.source_page, e.source_cell].filter(Boolean).join(' / ')]) row.append(node('td', v));
      tbody.append(row);
    }
    table.append(thead, tbody);
    body.append(tbody.children.length ? table : node('p', shw('none')));
    const releaseBox = typeof threadsCourseBox === 'function' ? threadsCourseBox(body, c) : null;
    return () => {
      releaseBox?.();
      releaseGrid?.();
      for (const b of shellThreadChips) if (body.contains(b)) shellThreadChips.delete(b);
      for (const slot of shellThreadSlots) if (body.contains(slot.td)) shellThreadSlots.delete(slot);
    };
  } else if (key === 'solutions') {
    if (!childNonce && typeof dmFocus !== 'undefined') dmFocus.course(body, c);
    if (childNonce) body.append(node('p', shw('solutionsMain'))); // a separate window runs no application code (D064)
    else if (typeof wfBoardTab === 'function') return wfBoardTab(body, c); // D407: published solutions with and without a stamp, submissions, comments
  } else if (key === 'files') {
    body.append(node('h3', tr('folders') + ' · ' + folders.length));
    orgCourseFiles(body, c, () => true);
    const releaseFiles = inboxCourseFiles(body, c);
    const releaseDocs = docsCourseDocs(body, c, t);
    return () => { releaseFiles?.(); releaseDocs?.(); };
  } else if (key === 'channel') {
    body.append(node('p', shw('channelP')), chatCourseButton(c));
  } else if (key === 'forum') {
    const releaseForum = typeof forumCourseTab === 'function' ? forumCourseTab(body, c) : null;
    const guide = button(lang === 'el' ? 'Forum · οδηγός' : 'Forum · guide', () => { workspaceOpen('help'); $('guide-forum')?.focus(); });
    guide.className = 'course-guide';
    body.append(guide);
    return releaseForum;
  } else if (key === 'stats') {
    shellStats(body, c);
  }
}
// The grid of exam sessions: rows by year, columns by period; papers and the person's own solutions in each cell.
// D340 (D6): a cell of the grid carries the chip of its session's thread: «💬 Thread · n» (a dot when something is unread). The chip
// shows in a cell that has papers or a solution, and in any cell whose thread has messages; chips are redrawn when the chat's list changes.
const shellThreadChips = new Set(), shellThreadSlots = new Set();
function shellThreadFill(b, info) {
  b.textContent = shw('threadWord') + (info?.count ? ' · ' + info.count : '') + (info?.unread ? ' ●' : '');
  shellIconize(b, 'chat');
  b.classList.toggle('k-has', !!info?.count);
  b.classList.toggle('k-unread', !!info?.unread);
  const label = info?.count ? shw('threadAria', { n: info.count, u: info.unread || 0 }) : shw('threadAriaNone');
  b.setAttribute('aria-label', label);
  b.title = label;
}
function shellThreadChip(c, y, p, ch) {
  const b = button('', () => chatOpenThread(c.id, y, p));
  b.className = 'k-thread';
  b.dataset.thread = ch;
  b.dataset.card = 'thread'; b.dataset.cardId = ch; // D5
  shellThreadFill(b, chatThreadInfo(ch));
  shellThreadChips.add(b);
  return b;
}
function shellThreadsDraw() {
  shellStoriesDraw();
  for (const b of [...shellThreadChips]) {
    if (!b.isConnected) { shellThreadChips.delete(b); continue; }
    shellThreadFill(b, chatThreadInfo(b.dataset.thread));
  }
  for (const slot of [...shellThreadSlots]) { // an empty cell whose thread got its first message
    if (!slot.td.isConnected) { shellThreadSlots.delete(slot); continue; }
    if (!chatThreadInfo(slot.ch)?.count || !slot.td.classList.contains('k-none')) continue;
    const cell = node('div');
    cell.className = 'k-cell';
    cell.dataset.card = 'exam'; cell.dataset.cardId = [slot.c.id, slot.y, slot.p].join('\n');
    cell.append(shellThreadChip(slot.c, slot.y, slot.p, slot.ch));
    slot.td.className = '';
    slot.td.replaceChildren(cell);
    shellThreadSlots.delete(slot);
  }
}
function shellGrid(body, c, exams, folders, artifacts) {
  if (typeof chatThreadsLoad === 'function') chatThreadsLoad(); // D340: the threads' counts, without opening the chat
  const rows = [...exams, ...folders, ...artifacts];
  const years = [...new Set(rows.map((r) => String(r.year ?? '?')))].sort().reverse();
  const periods = [...new Set(rows.map((r) => r.period).filter(Boolean))].sort();
  if (!years.length || !periods.length) { body.append(node('p', shw('none'))); return; }
  const docs = (typeof docsList === 'object' && docsList?.documents || []).filter((d) => d.course_id === c.id);
  const table = node('table'), head = node('tr');
  table.className = 'k-grid';
  table.style.setProperty('--cols', String(periods.length)); // D346: a row of tiles, one per period
  head.append(node('th', shw('year')));
  const labels = {};
  for (const p of periods) {
    const raw = rows.find((r) => r.period === p && r.raw_period)?.raw_period || p;
    labels[p] = raw;
    const th = node('th', raw);
    th.scope = 'col';
    head.append(th);
  }
  const thead = node('thead');
  thead.append(head);
  const tbody = node('tbody'), releaseCells = [];
  for (const y of years) {
    const tr_ = node('tr'), th = node('th', y === '?' ? tr('unknown') : y);
    th.scope = 'row';
    if (!childNonce) orgDropTarget(th, c.id, y === '?' ? null : +y, null);
    tr_.append(th);
    for (const p of periods) {
      const match = (r) => String(r.year ?? '?') === y && r.period === p;
      const td = node('td'), cell = node('div');
      td.dataset.period = labels[p];
      cell.className = 'k-cell';
      for (const a of artifacts.filter(match)) {
        const ref = { snapshot: data.snapshot, path: a.path, blob: a.blob, name: String(a.path).split('/').at(-1) };
        const chip = button(shw('pdf'), () => viewerOpen(ref));
        shellIconize(chip, 'doc');
        chip.className = 'k-pdf';
        chip.title = String(a.path).split('/').at(-1);
        cell.append(chip);
      }
      for (const d of docs.filter((d) => shellDocIn(d, y, p))) {
        const s = button(shw('yours'), () => docsOpenEditor(d.id));
        shellIconize(s, 'pencil');
        s.className = 'k-sol k-own';
        s.title = shw('yoursTitle', { t: d.title });
        s.dataset.card = 'solution'; s.dataset.cardId = d.id; // D5
        cell.append(s);
      }
      const ch = typeof chatThreadChannel === 'function' ? chatThreadChannel(c.id, y, p) : null; // D340: no thread for a session with no year
      if (ch && (cell.children.length || chatThreadInfo(ch)?.count)) cell.append(shellThreadChip(c, y, p, ch));
      if (!cell.children.length) { td.className = 'k-none'; td.textContent = '—'; if (ch) shellThreadSlots.add({ td, c, y, p, ch }); } else { cell.dataset.card = 'exam'; cell.dataset.cardId = [c.id, y, p].join('\n'); td.append(cell); } // D5
      if (!childNonce && typeof wfBoardWatch === 'function') releaseCells.push(wfBoardWatch(td, c, y, p)); // D407: «Λύσεις · n» when the repository has something here
      if (!childNonce) orgDropTarget(td, c.id, y === '?' ? null : +y, p);
      tr_.append(td);
    }
    tbody.append(tr_);
  }
  table.append(thead, tbody);
  const note = node('p', shw('gridNote'));
  note.className = 'k-note';
  body.append(table, note);
  return () => { for (const release of releaseCells) release(); };
}

// ---------------------------------------------------------------- G3: «Στατιστικά» from the infrastructure
const SHELL_SVG = 'http://www.w3.org/2000/svg';
function shellSvg(doc, tag, attrs, text) {
  const e = doc.createElementNS(SHELL_SVG, tag);
  for (const [k, v] of Object.entries(attrs || {})) e.setAttribute(k, String(v));
  if (text !== undefined) e.textContent = text;
  return e;
}
function shellExamName(e) {
  const m = e.month ? shw('month')[e.month] + ' ' : '';
  return `${m}${e.year} · ${shw('p_' + e.period)}`;
}
function shellStats(body, c, state) {
  const box = node('div');
  box.className = 'k-stats';
  box.append(node('h3', shw('statsTitle')));
  body.append(box);
  const status = node('p', '');
  status.className = 'k-stats-state';
  status.setAttribute('role', 'status');
  box.append(status);
  if (childNonce) { status.textContent = shw('statsMain'); return; }
  status.textContent = shw('statsLoading');
  const draw = (r) => { if (box.isConnected || !body.isConnected) shellStatsDraw(box, status, r, c); };
  if (state) return draw(state);
  api('/api/infra/grades', { course: c.id }).then(draw, () => draw({ state: 'unreachable', exams: [] }));
}
function shellStatsDraw(box, status, r, c) {
  const exams = r.exams || [];
  box.dataset.state = r.state;
  if (r.state !== 'found' && !exams.length) {
    status.textContent = '';
    const card = node('div');
    card.className = 'k-noinfra';
    const go = button(shw('toSettings'), () => settingsOpen('settings-infra-url'));
    card.append(node('b', shw('noInfra')), node('p', typeof settingsInfraText === 'function' ? settingsInfraText({ state: r.state === 'no-service' ? 'invalid' : r.state, url: settingsInfraState?.url || '' }) : ''), node('p', shw('noInfraP')), go);
    box.append(card);
    return;
  }
  status.textContent = r.offline ? shw('offlineAt', { d: String(r.fetched || '').slice(0, 10) }) : '';
  if (!exams.length) { box.append(node('p', shw('noData'))); return; }
  const shown = exams.filter((e) => !e.suppressed);
  let period = '', pick = shown[0] || null;
  const chips = node('div'), hist = node('div'), table = node('table'), trend = node('div'), tools = node('div');
  chips.className = 'k-chips'; hist.className = 'k-hist'; table.className = 'k-stats-table'; trend.className = 'k-trend'; tools.className = 'k-stats-tools';
  const redraw = () => {
    const list = exams.filter((e) => !period || e.period === period);
    if (!pick || (period && pick.period !== period)) pick = list.find((e) => !e.suppressed) || null;
    chips.replaceChildren(...[['', shw('allPeriods')], ...['regular', 'resit', 'degree'].filter((p) => exams.some((e) => e.period === p)).map((p) => [p, shw('p_' + p)])].map(([p, label]) => {
      const b = button(label, () => { period = p; redraw(); });
      b.className = 'k-chip';
      b.setAttribute('aria-pressed', String(period === p));
      return b;
    }));
    hist.replaceChildren();
    if (pick) shellHistogram(hist, pick);
    table.replaceChildren(shellStatsTable(table.ownerDocument, list, pick, (e) => { pick = e; redraw(); }));
    trend.replaceChildren();
    shellTrend(trend, list.filter((e) => !e.suppressed));
  };
  const xlsx = button(shw('xlsx'), () => shellXlsx(c, r));
  xlsx.className = 'k-btn';
  xlsx.dataset.tip = 'k-xlsx';
  xlsx.title = shw('xlsxTitle');
  tools.append(xlsx);
  box.append(chips, hist, table, trend, tools);
  redraw();
}
function shellFigures(e) {
  return [[shw('n'), shellNum(e.participants, 0)], [shw('pass'), shellNum(e.pass_rate * 100, 1) + '%'], [shw('mean'), shellNum(e.mean)], [shw('median'), shellNum(e.median)], [shw('sd'), shellNum(e.sd)]];
}
function shellHistogram(host, e) {
  const doc = host.ownerDocument, W = 520, H = 190, L = 34, B = 26, T = 10, R = 8;
  const max = e.scale.max, pts = e.histogram ? e.histogram.map(([g, n]) => [g - e.scale.step / 2, g + e.scale.step / 2, n]) : e.bins;
  const top = Math.max(1, ...pts.map((p) => p[2])), x = (v) => L + (v / max) * (W - L - R), y = (n) => H - B - (n / top) * (H - B - T);
  host.append(node('h4', shw('histTitle', { e: shellExamName(e) })));
  const dl = node('dl');
  dl.className = 'k-figs';
  for (const [k, v] of shellFigures(e)) dl.append(node('dt', k), node('dd', v));
  if (!e.exact) dl.append(node('dd', shw('est')));
  host.append(dl);
  const svg = shellSvg(doc, 'svg', { viewBox: `0 0 ${W} ${H}`, class: 'k-hist-svg', role: 'img', 'aria-label': shw('histTitle', { e: shellExamName(e) }) + ' · ' + shellFigures(e).map(([k, v]) => k + ' ' + v).join(', ') });
  svg.append(shellSvg(doc, 'line', { x1: L, y1: H - B, x2: W - R, y2: H - B, class: 'k-axis' }));
  for (let g = 0; g <= max; g += max <= 10 ? 1 : max / 10) svg.append(shellSvg(doc, 'text', { x: x(g), y: H - 8, class: 'k-tick', 'text-anchor': 'middle' }, shellNum(g, 1)));
  for (const n of [0, Math.round(top / 2), top]) svg.append(shellSvg(doc, 'text', { x: L - 6, y: y(n) + 4, class: 'k-tick', 'text-anchor': 'end' }, String(n)));
  for (const [lo, hi, n] of pts) {
    const r = shellSvg(doc, 'rect', { x: x(lo) + 1, y: y(n), width: Math.max(1, x(hi) - x(lo) - 2), height: Math.max(0, H - B - y(n)), rx: 2, class: lo >= e.scale.pass || (lo + hi) / 2 >= e.scale.pass ? 'k-bar k-bar-pass' : 'k-bar k-bar-fail' });
    r.append(shellSvg(doc, 'title', {}, `${shellNum(lo, 1)}–${shellNum(hi, 1)}: ${n}`));
    svg.append(r);
  }
  const passX = x(e.histogram ? e.scale.pass - e.scale.step / 2 : e.scale.pass); // the pass mark's own bar is on the passing side
  svg.append(shellSvg(doc, 'line', { x1: passX, y1: T, x2: passX, y2: H - B, class: 'k-passline' }));
  host.append(svg);
  const note = node('p', shw('histNote') + ' ' + shw('source', { s: shw('src_' + e.source.kind) + (e.source.date ? ' · ' + e.source.date : '') + (e.source.licence ? ' · ' + e.source.licence : '') }));
  note.className = 'k-note';
  host.append(note);
}
function shellStatsTable(doc, list, pick, choose) {
  const frag = doc.createDocumentFragment(), cap = node('caption', shw('tableCaption')), head = node('tr');
  for (const k of [shw('exam'), shw('n'), shw('pass'), shw('mean'), shw('median'), shw('sd')]) head.append(node('th', k));
  const thead = node('thead');
  thead.append(head);
  const tbody = node('tbody');
  for (const e of list) {
    const row = node('tr'), name = node('th');
    name.scope = 'row';
    if (e.suppressed) {
      name.textContent = shellExamName(e);
      const few = node('td', shw('few'));
      few.colSpan = 5;
      few.className = 'k-few';
      row.append(name, few);
    } else {
      const b = button(shellExamName(e), () => choose(e));
      b.className = 'k-exam';
      b.setAttribute('aria-pressed', String(e === pick));
      name.append(b);
      row.append(name, ...shellFigures(e).map(([, v]) => node('td', v)));
      if (!e.exact) row.lastChild.textContent += ' ≈';
    }
    tbody.append(row);
  }
  frag.append(cap, thead, tbody);
  return frag;
}
function shellTrend(host, list) {
  if (list.length < 2) return;
  const doc = host.ownerDocument, pts = list.slice().reverse(), W = 520, H = 150, L = 34, R = 34, T = 12, B = 26;
  const x = (i) => L + (pts.length === 1 ? 0 : (i / (pts.length - 1)) * (W - L - R)), ym = (v) => H - B - (v / (pts[0].scale.max || 10)) * (H - B - T), yp = (v) => H - B - v * (H - B - T);
  host.append(node('h4', shw('trendTitle')));
  const svg = shellSvg(doc, 'svg', { viewBox: `0 0 ${W} ${H}`, class: 'k-trend-svg', role: 'img', 'aria-label': shw('trendTitle') + ': ' + pts.map((e) => `${shellExamName(e)} ${shw('trendMean')} ${shellNum(e.mean)}, ${shw('trendPass')} ${shellNum(e.pass_rate * 100, 0)}%`).join('; ') });
  svg.append(shellSvg(doc, 'line', { x1: L, y1: H - B, x2: W - R, y2: H - B, class: 'k-axis' }));
  svg.append(shellSvg(doc, 'polyline', { points: pts.map((e, i) => `${x(i)},${ym(e.mean)}`).join(' '), class: 'k-line-mean' }));
  svg.append(shellSvg(doc, 'polyline', { points: pts.map((e, i) => `${x(i)},${yp(e.pass_rate)}`).join(' '), class: 'k-line-pass' }));
  pts.forEach((e, i) => {
    svg.append(shellSvg(doc, 'circle', { cx: x(i), cy: ym(e.mean), r: 3.5, class: 'k-dot-mean' }));
    svg.append(shellSvg(doc, 'rect', { x: x(i) - 3.5, y: yp(e.pass_rate) - 3.5, width: 7, height: 7, class: 'k-dot-pass' }));
    if (pts.length <= 12) svg.append(shellSvg(doc, 'text', { x: x(i), y: H - 8, class: 'k-tick', 'text-anchor': 'middle' }, (e.month ? shw('month')[e.month] + ' ' : '') + String(e.year).slice(2)));
  });
  svg.append(shellSvg(doc, 'text', { x: L - 6, y: T + 4, class: 'k-tick', 'text-anchor': 'end' }, shellNum(pts[0].scale.max || 10, 0)));
  svg.append(shellSvg(doc, 'text', { x: W - R + 6, y: T + 4, class: 'k-tick' }, '100%'));
  host.append(svg);
  const legend = node('p');
  legend.className = 'k-legend';
  const a = node('span', '● ' + shw('trendMean')), b = node('span', '■ ' + shw('trendPass'));
  a.className = 'k-lg-mean'; b.className = 'k-lg-pass';
  legend.append(a, ' ', b);
  host.append(legend);
}

// D324 (USER 19:39): the figures of a course in an .xlsx made here (a minimal Office Open XML workbook, one sheet),
// to analyse or to hand to any LLM the person chooses; nothing is sent anywhere.
function shellXlsxCell(ref, v) {
  if (typeof v === 'number' && Number.isFinite(v)) return `<c r="${ref}"><v>${v}</v></c>`;
  const s = String(v ?? '').replace(/[&<>"]/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[ch])).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f]/g, '');
  return `<c r="${ref}" t="inlineStr"><is><t xml:space="preserve">${s}</t></is></c>`;
}
function shellXlsxRows(c, r) {
  const head = ['course', 'title', 'year', 'period', 'month', 'participants', 'passed', 'pass_rate', 'mean', 'median', 'sd', 'exact', 'source', 'source_date', 'licence', 'distribution'];
  const rows = [head];
  for (const e of r.exams || []) {
    const dist = e.histogram ? e.histogram.map(([g, n]) => `${g}:${n}`).join(' ') : e.bins ? e.bins.map(([a, b, n]) => `${a}-${b}:${n}`).join(' ') : '';
    rows.push([r.course || '', c.title, e.year, e.period, e.month || '', e.suppressed ? '<10' : e.participants, e.suppressed ? '' : e.passed, e.suppressed ? '' : Math.round(e.pass_rate * 1000) / 1000,
      e.suppressed ? '' : e.mean, e.suppressed ? '' : e.median, e.suppressed ? '' : e.sd, e.suppressed ? '' : (e.exact ? 'yes' : 'estimated'), e.source?.kind || '', e.source?.date || '', e.source?.licence || '', dist]);
  }
  return rows;
}
function shellXlsxSheet(rows) {
  const col = (i) => { let s = ''; for (i += 1; i; i = Math.floor((i - 1) / 26)) s = String.fromCharCode(65 + ((i - 1) % 26)) + s; return s; };
  return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
    + rows.map((row, i) => `<row r="${i + 1}">` + row.map((v, j) => shellXlsxCell(col(j) + (i + 1), v)).join('') + '</row>').join('') + '</sheetData></worksheet>';
}
const SHELL_CRC = (() => { const t = new Uint32Array(256); for (let n = 0; n < 256; n++) { let c = n; for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1; t[n] = c >>> 0; } return t; })();
function shellCrc(bytes) { let c = 0xffffffff; for (const b of bytes) c = SHELL_CRC[(c ^ b) & 0xff] ^ (c >>> 8); return (c ^ 0xffffffff) >>> 0; }
// A stored (uncompressed) ZIP of the given files: [[name, string], ...] → Uint8Array.
function shellZip(files) {
  const enc = new TextEncoder(), parts = [], central = [];
  let offset = 0;
  const u16 = (v) => [v & 0xff, (v >>> 8) & 0xff], u32 = (v) => [v & 0xff, (v >>> 8) & 0xff, (v >>> 16) & 0xff, (v >>> 24) & 0xff];
  for (const [name, text] of files) {
    const nameB = enc.encode(name), data = enc.encode(text), crc = shellCrc(data);
    const local = Uint8Array.from([...u32(0x04034b50), ...u16(20), ...u16(0x0800), ...u16(0), ...u16(0), ...u16(0x21), ...u32(crc), ...u32(data.length), ...u32(data.length), ...u16(nameB.length), ...u16(0)]);
    parts.push(local, nameB, data);
    central.push(Uint8Array.from([...u32(0x02014b50), ...u16(20), ...u16(20), ...u16(0x0800), ...u16(0), ...u16(0), ...u16(0x21), ...u32(crc), ...u32(data.length), ...u32(data.length), ...u16(nameB.length), ...u16(0), ...u16(0), ...u16(0), ...u16(0), ...u32(0), ...u32(offset)]), nameB);
    offset += local.length + nameB.length + data.length;
  }
  const size = central.reduce((n, p) => n + p.length, 0);
  const end = Uint8Array.from([...u32(0x06054b50), ...u16(0), ...u16(0), ...u16(files.length), ...u16(files.length), ...u32(size), ...u32(offset), ...u16(0)]);
  const all = [...parts, ...central, end], out = new Uint8Array(all.reduce((n, p) => n + p.length, 0));
  let at = 0;
  for (const p of all) { out.set(p, at); at += p.length; }
  return out;
}
function shellXlsxBytes(c, r) {
  const ns = 'http://schemas.openxmlformats.org';
  return shellZip([
    ['[Content_Types].xml', `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="${ns}/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>`],
    ['_rels/.rels', `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="${ns}/package/2006/relationships"><Relationship Id="rId1" Type="${ns}/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>`],
    ['xl/workbook.xml', `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><workbook xmlns="${ns}/spreadsheetml/2006/main" xmlns:r="${ns}/officeDocument/2006/relationships"><sheets><sheet name="grades" sheetId="1" r:id="rId1"/></sheets></workbook>`],
    ['xl/_rels/workbook.xml.rels', `<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="${ns}/package/2006/relationships"><Relationship Id="rId1" Type="${ns}/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>`],
    ['xl/worksheets/sheet1.xml', shellXlsxSheet(shellXlsxRows(c, r))],
  ]);
}
function shellXlsx(c, r) {
  const blob = new Blob([shellXlsxBytes(c, r)], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = `desmou-grades-${r.course || 'course'}.xlsx`;
  document.body.append(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

// ---------------------------------------------------------------- D324 (USER 19:39, 19:40, 19:51): the Navigator takes you
// to a course's statistics in DesMou (not to another application) and to its chat channel.
// D346: an item shown «in its course» (a file from Search or from the Navigator) lands on the tab that holds it, the course page's
// Files tab, with its row focused (the classic panel listed everything on one page).
function shellFocusArtifact(courseId, artifact) {
  if (!artifact || typeof dockQueryAll !== 'function') return null;
  const find = () => dockQueryAll('[data-artifact]').find((e) => e.dataset.artifact === artifact);
  let el = find();
  if (!el) {
    for (const doc of (typeof windowsDocs === 'function' ? windowsDocs() : [document]))
      for (const b of doc.querySelectorAll(`.k-course[data-course="${CSS.escape(courseId)}"] [role=tab][data-tab=files]`))
        if (b.getAttribute('aria-selected') !== 'true') b.click();
    el = find();
  }
  el?.focus();
  return el;
}
function shellOpenCourse(id, tab) {
  if (SHELL_TABS.includes(tab)) shellCourseTab.set(id, tab);
  workspaceOpen('course', id);
  // An open course page is not drawn again: its tab is chosen in place.
  setTimeout(() => {
    for (const doc of (typeof windowsDocs === 'function' ? windowsDocs() : [document]))
      for (const b of doc.querySelectorAll(`.k-course[data-course="${CSS.escape(id)}"] [role=tab][data-tab="${tab}"]`))
        if (b.getAttribute('aria-selected') !== 'true') b.click();
  }, 0);
}
if (typeof navigatorRegister === 'function' && typeof NAV_WORDS === 'object') {
  Object.assign(NAV_WORDS.en, { stats_open: 'Grade statistics · {n}', stats_short: 'Statistics', chat_course: 'The course’s chat · {n}' });
  Object.assign(NAV_WORDS.el, { stats_open: 'Στατιστικά βαθμολογιών · {n}', stats_short: 'Στατιστικά', chat_course: 'Το chat του μαθήματος · {n}' });
  const STATS = ['στατιστ', 'ποσοστ', 'βαθμολογ', 'βαθμοι', 'βαθμων', 'μεσος ορος', 'περασαν', 'statist', 'grades', 'pass rate', 'passed', 'average'];
  const CHAT = ['chat', 'τσατ', 'καναλ', 'channel', 'συζητ'];
  const pick = (q, make, text) => {
    const cands = navBest(q);
    if (cands.length > 1) return navWhich(cands, make);
    const c = cands[0];
    return { text: nw(text, c.title), items: [navCourseItem(c)], actions: make(c), why: navWhy(q) };
  };
  navigatorRegister({ id: 'course_stats', score: (q) => (navHas(q, STATS) && q.courses.length ? 0.93 : 0),
    answer: (q) => pick(q, (c) => [navAction(nw('stats_open', c.title), () => shellOpenCourse(c.id, 'stats'))], 'stats_open') });
  navigatorRegister({ id: 'course_chat', score: (q) => (navHas(q, CHAT) && q.courses.length ? 0.9 : 0),
    answer: (q) => pick(q, (c) => [navAction(nw('chat_course', c.title), () => chatOpen(c.id))], 'chat_course') });
}

// ---------------------------------------------------------------- D325, D5 (USER 20:01): connections in pop-up cards, as if the
// application mapped itself. Whatever carries data-card="<kind>" and data-card-id="<id>" shows, after 450 ms of hover or by → on it,
// a card of what it connects to with one click to each; Escape or ← goes back to where the person was. Kinds: course (a row of the
// sidebar), exam (a cell of the course page's grid: «year\nperiod» after the course's id), solution (the person's own, ✎), channel and
// person (the chat). Cards come only in «Νέα», in every DesMou window. A card shows only what DesMou already knows on this computer.
const SHELL_CARD_DELAY = 450;
const shellCard = { timer: 0, hide: 0, anchor: null, from: null };
const shellCardAnchor = (el) => el?.closest?.('[data-card]') || null;
const shellCourseOf = (id) => (data?.courses || []).find((x) => x.id === id) || null;
const shellDocsOf = (cid) => (typeof docsList === 'object' && docsList?.documents || []).filter((d) => d.course_id === cid);
// The link to a course's channel of the chat, only where it has one (a course the catalogue has not resolved has none: a link to nothing is not shown).
const shellChatLink = (c) => (typeof chatCourseChannel === 'function' && chatCourseChannel(c?.id) ? [['💬 #' + shellSlug(c.title), () => chatOpen(c.id)]] : []);
// D340 (D6): the link to the thread of an exam session (none where the session has none: no year, no period, a course with no number).
const shellThreadLink = (cid, year, period) => {
  const ch = typeof chatThreadChannel === 'function' ? chatThreadChannel(cid, year, period) : null;
  if (!ch) return [];
  const n = (typeof chatThreadInfo === 'function' && chatThreadInfo(ch)?.count) || 0;
  return [[n ? shw('cardThread', { n }) : shw('cardThreadStart'), () => chatOpenThread(cid, year, period)]];
};
// A document's exam session: its year and period, as the cells of the grid and the exam cards name them (null when it has none).
const shellDocExam = (d) => (d?.year !== '' && d?.year != null && d.period ? [String(d.year), d.period] : null);
const shellDocIn = (d, year, period) => { const e = shellDocExam(d); return !!e && e[0] === year && e[1] === period; };
function shellExamLabel(cid, year, period) {
  const row = [...(data?.exams || []), ...(data?.folders || []), ...(data?.artifacts || [])].find((r) => r.course_id === cid && String(r.year ?? '?') === year && r.period === period && r.raw_period);
  return [row?.raw_period || period, year === '?' ? shw('cardUnknownYear') : year].filter(Boolean).join(' ');
}
function shellPaperOpener(a) {
  const name = String(a.path).split('/').at(-1);
  return ['📄 ' + name, () => viewerOpen({ snapshot: data.snapshot, path: a.path, blob: a.blob, name })];
}
function shellCardSpec(kind, id) {
  if (kind === 'course') {
    const c = shellCourseOf(id);
    if (!c) return null;
    return { label: shw('cardLabel', { t: c.title }), title: c.title, line: shellCourseLine(c), side: 'aside', hint: shw('cardHint'),
      facts: [shw('cardPapers', { n: (data?.artifacts || []).filter((a) => a.course_id === c.id).length }), shw('cardDocs', { n: shellDocsOf(c.id).length }), shw('cardDates', { n: (data?.exams || []).filter((e) => e.course_id === c.id).length })],
      links: [[shw('cardExams'), () => shellOpenCourse(c.id, 'exams')], ...shellChatLink(c),
        ['📊 ' + shw('tabStats'), () => shellOpenCourse(c.id, 'stats')], ['📰 ' + shw('tabForum'), () => shellOpenCourse(c.id, 'forum')]] };
  }
  if (kind === 'exam') {
    const [cid, year, period] = String(id).split('\n'), c = shellCourseOf(cid);
    if (!c) return null;
    const same = (r) => r.course_id === cid && String(r.year ?? '?') === year && r.period === period;
    const papers = (data?.artifacts || []).filter(same), mine = shellDocsOf(cid).filter((d) => shellDocIn(d, year, period)), date = (data?.exams || []).find((e) => same(e) && e.date);
    const title = shellExamLabel(cid, year, period), links = papers.slice(0, 2).map(shellPaperOpener);
    if (connected && !childNonce) {
      const fields = { title: '', course: cid, exam: year + '\n' + period, problem: '' };
      links.push([shw('cardNewHere'), () => docsCreate('markdown', 'solution', fields)],
        [shw('cardImportHere'), () => docsImportMarkdown(fields)]);
    }
    links.push(...shellThreadLink(cid, year, period), ...shellChatLink(c), ['📊 ' + shw('tabStats'), () => shellOpenCourse(cid, 'stats')]);
    return { label: shw('cardLabel', { t: title }), title, line: c.title, side: 'below',
      facts: [shw('cardPapers', { n: papers.length }), shw('cardDocs', { n: mine.length }), ...(date ? [shw('cardDate', { d: [date.date, date.time].filter(Boolean).join(' ') })] : [])], links };
  }
  if (kind === 'solution') {
    const d = (typeof docsList === 'object' && docsList?.documents || []).find((x) => x.id === id);
    if (!d) return null;
    const c = shellCourseOf(d.course_id), [year, period] = shellDocExam(d) || ['', ''];
    const papers = c && period ? (data?.artifacts || []).filter((a) => a.course_id === c.id && String(a.year ?? '?') === year && a.period === period) : [];
    const format = typeof dsw === 'function' ? dsw('f_' + d.format) : d.format;
    const links = [[shw('cardOpenEditor'), () => docsOpenEditor(d.id)]];
    if (papers.length) links.push(shellPaperOpener(papers[0]));
    if (c) links.push([shw('cardCourse'), () => shellOpenCourse(c.id, 'exams')], ...(period ? shellThreadLink(c.id, year, period) : []), ...shellChatLink(c));
    return { label: shw('cardLabel', { t: d.title }), title: d.title, line: [c?.title, c && period ? shellExamLabel(c.id, year, period) : ''].filter(Boolean).join(' · '), side: 'below',
      facts: [shw('cardOwnDoc'), ...(format ? [format] : [])], links };
  }
  if (kind === 'thread') {
    const t = typeof chatThreadParts === 'function' ? chatThreadParts(id) : null, c = t && shellCourseOf(t.course);
    if (!c) return null;
    const info = chatThreadInfo(id), title = shellExamLabel(c.id, t.year, t.period), items = (chat.messages?.get(id)?.items || []).filter((m) => !m.deleted), last = items.at(-1);
    const facts = [info?.count ? shw('cardThreadMsgs', { n: info.count }) : shw('cardThreadNone')];
    if (info?.unread) facts.push(shw('cardUnread', { n: info.unread }));
    if (info?.last_at) facts.push(shw('cardThreadLast', { d: new Date(info.last_at).toLocaleDateString(lang === 'el' ? 'el-GR' : 'en-GB') }));
    if (last) facts.push(shw('cardThreadBy', { w: chatProfile(last.author).name, t: chatExcerpt(last.text, 60) }));
    return { label: shw('cardLabel', { t: title }), title: '💬 ' + title, line: c.title + ' · ' + shw('cardThreadOf'), side: 'below', facts,
      links: [[shw('cardOpenThread'), () => chatOpenThread(c.id, t.year, t.period)], [shw('cardCourse'), () => shellOpenCourse(c.id, 'exams')], ...shellChatLink(c)] };
  }
  if (kind === 'channel') {
    if (typeof chatThreadParts === 'function' && chatThreadParts(id)) return shellCardSpec('thread', id);
    if (typeof chatChannel !== 'function' || typeof chat !== 'object' || !chat?.state) return null;
    const ch = chatChannel(id);
    if (!ch) return null;
    const course = ch.course || chatCourseOf(id), loaded = chat.messages?.get(id), unread = chat.state.stats?.[id]?.unread || 0;
    const title = (ch.kind === 'course' ? '§' : '#') + chatChannelName(ch), topic = chatChannelTopic(ch), links = [[shw('cardOpenChannel'), () => chatSelect(id)]];
    if (course) links.push([shw('cardCourse'), () => shellOpenCourse(course.id, 'exams')], ['📊 ' + shw('tabStats'), () => shellOpenCourse(course.id, 'stats')]);
    return { label: shw('cardLabel', { t: title }), title, line: topic.length > 140 ? topic.slice(0, 139) + '…' : topic, side: 'right',
      facts: [...(course ? [shw('cardCourseChannel')] : []), ...(unread ? [shw('cardUnread', { n: unread })] : []), ...(loaded?.loaded ? [shw('cardMsgs', { n: loaded.items.length + (loaded.more ? '+' : '') })] : [])], links };
  }
  if (kind === 'person') {
    if (typeof chatProfile !== 'function' || typeof chat !== 'object' || !chat?.state) return null;
    const p = chatProfile(id), me = id === chat.state.me.author;
    const items = (chat.messages?.get(chat.current)?.items || []).filter((m) => m.author === id && !m.deleted), last = items.at(-1);
    return { label: shw('cardLabel', { t: p.name }), title: p.name, color: p.color, line: [shw('cardPerson'), p.tag ? '#' + p.tag : '', me ? shw('cardYou') : ''].filter(Boolean).join(' · '), side: 'below',
      facts: items.length ? [shw('cardMsgs', { n: items.length })] : [], links: last ? [[shw('cardLatest'), () => chatJump(last.id)]] : [] };
  }
  return null;
}
function shellCardBox(doc) {
  let b = doc.getElementById('k-card');
  if (!b) {
    b = doc.createElement('div');
    b.id = 'k-card';
    b.className = 'k-card';
    b.setAttribute('role', 'group');
    b.hidden = true;
    b.addEventListener('pointerenter', () => clearTimeout(shellCard.hide));
    b.addEventListener('pointerleave', () => shellCardLater());
    b.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' || e.key === 'ArrowLeft') { e.preventDefault(); e.stopPropagation(); shellCardBack(); }
    });
    doc.body.append(b);
  }
  return b;
}
function shellCardHide() {
  clearTimeout(shellCard.timer); clearTimeout(shellCard.hide);
  const b = shellCard.anchor?.ownerDocument?.getElementById('k-card');
  if (b) b.hidden = true;
  shellCard.anchor = shellCard.from = null;
}
// Escape or ←: the card closes and the focus goes back to where it was (the row or the chip that opened it).
function shellCardBack() {
  const back = shellCard.from?.isConnected ? shellCard.from : shellCard.anchor?.querySelector?.('button,[tabindex]') || shellCard.anchor;
  shellCardHide();
  back?.focus?.();
}
function shellCardLater() { clearTimeout(shellCard.hide); shellCard.hide = setTimeout(shellCardHide, 250); }
function shellCardPlace(box, anchor, side) {
  const doc = anchor.ownerDocument, r = anchor.getBoundingClientRect(), vw = doc.documentElement.clientWidth, vh = doc.documentElement.clientHeight;
  box.style.left = '0px'; box.style.top = '0px';
  const w = box.offsetWidth, h = box.offsetHeight, aside = side === 'aside' ? doc.querySelector('.layout>aside')?.getBoundingClientRect() : null;
  let x, y;
  if (side === 'aside') { x = (aside ? aside.right : r.right) + 8; y = r.top - 8; }
  else if (side === 'right') { x = r.right + 8; y = r.top - 8; if (x + w > vw - 8) x = r.left - w - 8; }
  else { x = r.left; y = r.bottom + 8; if (y + h > vh - 8) y = r.top - h - 8; }
  box.style.left = Math.round(Math.max(8, Math.min(x, vw - w - 8))) + 'px';
  box.style.top = Math.round(Math.max(8, Math.min(y, vh - h - 8))) + 'px';
}
// Shows the card of an anchor; true when there is one (a kind that knows nothing about the id shows none).
function shellCardShow(anchor, focus) {
  const doc = anchor?.ownerDocument;
  if (!doc || !anchor.isConnected) return false;
  const spec = shellCardSpec(anchor.dataset.card, anchor.dataset.cardId);
  if (!spec) return false;
  if (shellCard.anchor && shellCard.anchor !== anchor) shellCardHide();
  const box = shellCardBox(doc), el = (tag, text, cls) => { const e = doc.createElement(tag); if (text) e.textContent = text; if (cls) e.className = cls; return e; };
  box.setAttribute('aria-label', spec.label);
  box.dataset.kind = anchor.dataset.card;
  const head = el('b', spec.title, spec.color ? 'k-card-dot' : ''), parts = [head];
  if (spec.color) head.style.setProperty('--c', spec.color);
  if (spec.line) parts.push(el('p', spec.line, 'k-card-line'));
  if (spec.facts.length) { const f = el('p', '', 'k-card-facts'); for (const t of spec.facts) f.append(el('span', t)); parts.push(f); }
  const links = el('div', '', 'k-card-links');
  for (const [label, run] of spec.links) {
    const b = el('button', label, 'k-card-go');
    b.type = 'button';
    b.addEventListener('click', () => { shellCardHide(); run(); });
    links.append(b);
  }
  if (spec.links.length) parts.push(links);
  parts.push(el('p', spec.hint || shw('cardHintAny'), 'k-card-hint'));
  box.replaceChildren(...parts);
  box.hidden = false;
  shellCardPlace(box, anchor, spec.side);
  shellCard.anchor = anchor;
  shellCard.from = focus ? doc.activeElement : null;
  if (focus) (links.firstChild || box).focus?.();
  return true;
}
function shellCardsInstall(doc) {
  if (!doc || doc.kCards) return;
  doc.kCards = true;
  doc.addEventListener('pointerover', (e) => {
    if (e.pointerType === 'touch') return;
    if (e.target.closest?.('#k-card')) { clearTimeout(shellCard.hide); return; }
    const a = shellCardAnchor(e.target);
    if (!a) { clearTimeout(shellCard.timer); if (shellCard.anchor) shellCardLater(); return; }
    clearTimeout(shellCard.hide);
    clearTimeout(shellCard.timer);
    if (shellCard.anchor !== a) shellCard.timer = setTimeout(() => shellCardShow(a), SHELL_CARD_DELAY);
  });
  doc.addEventListener('pointerout', (e) => {
    if (e.relatedTarget) return; // still inside the window: the next pointerover decides
    clearTimeout(shellCard.timer);
    if (shellCard.anchor) shellCardLater();
  });
  doc.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowRight' && !e.altKey && !e.ctrlKey && !e.metaKey && !e.shiftKey && !e.defaultPrevented && e.target.matches?.('button,a[href],[role=button]')) {
      const a = shellCardAnchor(e.target);
      if (a && shellCardShow(a, true)) e.preventDefault();
    } else if (e.key === 'Escape' && shellCard.anchor) shellCardHide();
  });
  doc.addEventListener('scroll', (e) => { if (shellCard.anchor && !doc.getElementById('k-card')?.contains(e.target)) shellCardHide(); }, true);
}
