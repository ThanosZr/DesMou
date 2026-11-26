# DesMou · Απαιτήσεις και workflow · v0.4

## Βάση
Προέλευση: Οδηγός Επίλυσης & Διόρθωσης Θεμάτων v1.0 (23/10/2026), συζητήσεις για mplas/Discord, συνομιλία 25–26/11/2026. Ο mplas επιδιώκει λειτουργική, διαφανή διαδικασία και δυνατότητα συντήρησης· το GUI/engine είναι μέσο. Δεν απαιτείται ανταγωνισμός με άλλες ομάδες. Ο αρχικός οδηγός αναφέρει Trello, η μεταγενέστερη συζήτηση KanbanFlow· δεν κλειδώνουμε εξωτερικό Kanban.

| ID | Απαίτηση | Κριτήριο αποδοχής |
|---|---|---|
| R01 | Ελεύθερη ανάγνωση και τοπική χρήση | Χωρίς λογαριασμό ή δίκτυο ανοίγουν τα ήδη κατεβασμένα θέματα. |
| R02 | Κατάλογος ανά μάθημα/εξάμηνο/έτος/περίοδο | Πραγματικές διαδρομές mplas, ομαδοποίηση χωρίς απώλεια raw path, ελληνική αναζήτηση. |
| R03 | Προσωπικός χώρος | Δημιουργία, save/open, backup/restore, notes/λύσεις· κανένα upload χωρίς ενέργεια. |
| R04 | Συγχρονισμός | Επιλογή μαθημάτων, incremental update, checksum, ακύρωση, offline fallback, ιδιωτικά αρχεία αμετάβλητα. |
| R05 | Επεξεργασία | Markdown/LaTeX, τύποι, εικόνες, χειρόγραφες λύσεις/PDF, κοινό πρότυπο, οπτικός έλεγχος. Δεν απαιτείται γνώση LaTeX. |
| R06 | Κοινοτικές προτάσεις | Κάθε φοιτητής μπορεί να προετοιμάσει λύση/αίτημα/αναφορά και να το κοινοποιήσει με εγκεκριμένο μηχανισμό· διακριτή ένδειξη μη ελεγμένης. |
| R07 | Επιστημονικός έλεγχος | Δύο διαφορετικοί εξουσιοδοτημένοι reviewers, όχι ο λύτης, στην ίδια revision· νέα αλλαγή περιεχομένου ακυρώνει τις σχετικές εγκρίσεις. |
| R08 | Συντονισμός | Ανάθεση, Kanban, επίλυση σοβαρών ενστάσεων, τελική δημοσίευση από εξουσιοδοτημένο συντονιστή. Όχι αυθαίρετη αλλαγή επιστημονικού περιεχομένου. |
| R09 | Git integration | Read χωρίς Git executable· authenticated submission χωρίς εγκατεστημένο Git ή GitHub CLI ως υποχρεωτική απαίτηση. PR και όχι direct main write για contributors. |
| R10 | Διαφάνεια | Ιστορικό εκδόσεων/εγκρίσεων, provenance, αναφορές λαθών. Όχι πλασματική επίσημη λύση ή αφαίρεση συνεισφορών. |
| R11 | Forum/Discord | Οργανωμένη καρτέλα Forum στο workspace, σύνδεσμοι ανά μάθημα/θέμα, αιτήματα, ρητή εισαγωγή/εξαγωγή υλικού με δικαιώματα. Ενσωμάτωση μόνον αν επιτρέπεται· ασφαλές εξωτερικό παράθυρο ως fallback. Αυτόματες εγγραφές μόνο με άδεια και υποστηριζόμενο API. |
| R12 | EL/EN | Μεταφράσεις UI, σωστά ελληνικά, fallback, keyboard/accessibility. |
| R13 | Ιδιωτικότητα | Εμφανής διάκριση local/private vs public, opt-in κοινοποίηση, preview αρχείων και metadata, tokens OS keyring. |
| R14 | Ψευδωνυμία/ανωνυμία | Σαφής διάκριση identity λογαριασμού από public display. Ανώνυμη προς κοινότητα χωρίς λογαριασμό μόνο με εγκεκριμένο relay, rate limiting/moderation και πολιτική απορρήτου. Δεν υπόσχεται απόλυτη ανωνυμία. |
| R15 | Συντήρηση από mplas | Admin GUI, οδηγός, δικαιώματα, ανάκτηση, CI, handover χωρίς κοινόχρηστα credentials. |
| R16 | Διανομή | Python run.py αρχικά, self-contained package αργότερα· Windows πρώτα ως πρόταση, Linux/macOS δοκιμές ανά δυνατότητα. |
| R17 | Αξιοπιστία | Regression, integration, UI, security, concurrency/failure/recovery scenarios, πραγματική τεκμηρίωση. |

## Ρόλοι (πρόταση εφαρμογής αρχικού οδηγού)
Reader: ανώνυμη ανάγνωση/τοπικά notes. Contributor: προτάσεις, αιτήματα, διορθώσεις. Solver: αναλαμβάνει και υποβάλλει. Reviewer: ανεξάρτητος έλεγχος. Coordinator: αναθέτει, επιβεβαιώνει διαδικασία και δημοσιεύει. Maintainer: λειτουργία/τεχνική διαχείριση, όχι αυτόματα reviewer. Δικαιώματα online επιβάλλονται στον έμπιστο μηχανισμό (GitHub permissions/branch protection/CI ή backend), όχι μόνο στο GUI.

## Κατάσταση λύσης
`LOCAL_DRAFT → PROPOSED → ASSIGNED/IN_PROGRESS → SUBMITTED → IN_REVIEW → CHANGES_REQUESTED ή READY_FOR_PUBLICATION → PUBLISHED → SUPERSEDED/WITHDRAWN`.
- Το αίτημα επίλυσης έχει δικό του state (OPEN/ASSIGNED/RESOLVED/CLOSED), ανεξάρτητο της λύσης. Η ανάθεση είναι προαιρετική για αυθόρμητη πρόταση.
- Κάθε submission έχει content hash + revision ID και immutable review records. Οι εγκρίσεις αφορούν το συγκεκριμένο περιεχόμενο. Δύο ανεξάρτητοι reviewers και κανένα ανοικτό blocking comment πριν την τελική έγκριση. Έλεγχος membership/ρόλου/identity στο server-side gate και αντιστοίχιση PR head με hash. Ο συντονιστής δεν παρακάμπτει τον έλεγχο.
- Αλλαγή σε δημοσιευμένη λύση: νέα revision, νέο review, προηγούμενη έκδοση διατηρείται με ένδειξη superseded. Αναφορά λάθους δεν αφαιρεί αυτόματα έγκριση· σοβαρό λάθος μπορεί να επισημανθεί/αποσυρθεί από συντονιστή.
- Αρχικός οδηγός: μία κύρια εγκεκριμένη λύση και ενσωματωμένες εναλλακτικές με credit. Νεότερη κατεύθυνση: πολλές εμφανείς μη ελεγμένες προτάσεις. Διατηρούνται χωριστά· ο κανόνας της εγκεκριμένης συλλογής αλλάζει μόνο με συμφωνία.
- Καμία διακίνηση θεμάτων ενόσω διεξάγεται εξέταση. Δεν παρουσιάζονται οι λύσεις ως επίσημες χωρίς πηγή. Δικαιώματα περιεχομένου και διαδικασία takedown πριν τη δημόσια διάθεση.

## Scope πρώτης έκδοσης
Προτεραιότητα: Chromium app-mode desktop shell, read-only catalogue + offline cache, προσωπικές λύσεις, Markdown/PDF, workflow, authenticated contribution σε test repo, admin handover. Ανώνυμο relay, automatic forum posting, AI/OCR inference, flow map/exam atlas/drive hub και άλλα εκπαιδευτικά εργαλεία ως σταδιακά modules του ενιαίου καταλόγου (R26–R28). Δεν απαιτείται να υλοποιηθούν όλα στην πρώτη έκδοση.
## Ρητές απαιτήσεις S001 (26/11/2026)
| ID | Απαίτηση | Κριτήριο αποδοχής |
|---|---|---|
| R18 | Παράθυρο εφαρμογής τύπου PCL | `python run.py` εκκινεί loopback backend και ανιχνεύει υπάρχον Chromium browser σε `--app` με ανεξάρτητο προφίλ, χωρίς browser chrome. Ελάχιστες εξαρτήσεις, χωρίς δημόσιο site ή CDN. Δηλωμένο fallback όταν λείπει browser. |
| R19 | Οργανωμένο ενιαίο workspace | Εσωτερικές καρτέλες Library, Editor, LaTeX, Forum, ομάδα/υποβολές, Help· πολλαπλά έγγραφα, κοινό menu/toolbar, προβολή PDF, preview, panels και κατάσταση offline/sync. Δεν είναι native browser tabs. |
| R20 | Ενιαίος χώρος επεξεργασίας | Εργαλεία Markdown, LaTeX, εικόνας/PDF, templates, export/import και διαθέσιμα πρόσθετα προσβάσιμα από editor με κοινό document context και save/undo· δεν απαιτείται εκκίνηση ανεξάρτητων εργαλείων από terminal. |
| R21 | Οδηγίες εντός εφαρμογής | Offline δίγλωσση Help καρτέλα, quickstart, context help ανά εργαλείο, role guides και οδηγοί GitHub/Forum· σαφή errors και βήματα ανάκτησης. |
| R22 | Ξεχωριστό LaTeX tool | Repo `ThanosZr/ntua-ece-thesis-template` παρέχεται. Υποχρεωτικό integration στη συνολική εφαρμογή, contract/audit και συμβατότητα στο T007, όχι υποκατάσταση με απλό MathJax preview. Πραγματικό compile και diagnostics· ελεγχόμενη ισοδυναμία επιμέρους features στο T007. |

R09/R11/R18–R22 είναι δεσμευτικές λειτουργικές απαιτήσεις. Η επιλογή συγκεκριμένων APIs, browser embedding και βιβλιοθηκών είναι υπό διερεύνηση. Χωρίς Git installation δεν σημαίνει χωρίς authentication για online writes. Ψευδωνυμία και accountless relay παραμένουν διαφορετικά ζητήματα.
## Απαιτήσεις S002
| ID | Απαίτηση | Acceptance |
|---|---|---|
| R23 | Κοινό engine/workers κατά το πρότυπο PCL | Κοινή ουρά, όρια CPU/RAM και concurrency, ακύρωση, progress, σφάλματα, revision guard· πραγματική ταυτόχρονη χρήση editor/compile/sync/search χωρίς blocking. |
| R24 | Native LaTeX compiler | Ανίχνευση TeX Live/MiKTeX/MacTeX, XeLaTeX κατά προτίμηση, pdfLaTeX/LuaLaTeX όπου διαθέσιμα, πολλαπλά περάσματα, bibliography, diagnostics με file/line, cancel, PDF preview και ασφαλής export. Offline compile μόνο με εγκατεστημένα απαιτούμενα πακέτα, όχι silent downloads. |
| R25 | Συστηματική βελτιστοποίηση | Ζωντανό μητρώο SOL/Opus/Fable, πραγματικές μετρήσεις πριν/μετά, regression invariants. Κάθε task αναφέρει νέες ευκαιρίες και blockers. |
## Απαιτήσεις S003
| ID | Απαίτηση | Κριτήριο αποδοχής |
|---|---|---|
| R26 | Ενιαίος κατάλογος Tools & Materials | Όλα τα γνωστά συναφή εργαλεία/πηγές καταγράφονται, έχουν κατηγορία, περιγραφή EL/EN, σύνδεσμο, provenance, κατάσταση και αναζήτηση/φίλτρα μαθήματος όπου υπάρχει τεκμηριωμένη αντιστοίχιση. Κάθε νέα πηγή προστίθεται στο registry. |
| R27 | Πρόσβαση μέσω εφαρμογής | Native editor plugins, τοπικά adapters ή ελεγχόμενοι launchers, και ασφαλείς external links όπου απαιτείται. Κοινό workspace και σαφές local/online/offline/not installed. Κάθε εργαλείο έχει κριτήρια πραγματικής λειτουργίας και οδηγίες· απλός σύνδεσμος δεν ισοδυναμεί με πλήρη ενσωμάτωση. |
| R28 | Modular lazy loading και διανομή | Βαριά εργαλεία προαιρετικά και κατά ζήτηση, versioned interfaces, resource limits, dependency/license audit, κανένα αυτόματο execute/download από άγνωστη πηγή· offline διαθέσιμα εγκατεστημένα modules. Προσωπικά αρχεία δεν μεταφέρονται σε άλλα εργαλεία χωρίς ρητή επιλογή. |

## T001 scope note
No R01–R28 feature is claimed complete by the bootstrap skeleton; source mapping and bilingual CLI status are preliminary evidence only. See DESMOU_T001_BASELINE.md.
