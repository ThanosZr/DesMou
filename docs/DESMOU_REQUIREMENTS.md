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

## S004 — Personal-first and Mobile Lite requirements (26/11/2026)
Source: user-supplied DESMOU_REQUIREMENTS_ADDENDUM.md, sections 2–10. User sets MVP goal; architecture mechanisms below are proposed until tested/approved. This extends R01–R28 rather than replacing the original community workflow.
| ID | Priority | Requirement | Acceptance / task |
|---|---|---|---|
| R29 | P0 | Private, Portable, Community scopes | T004/T006: local-only private records, explicit projection into portable snapshots and separately selected community candidate; negative tests prevent cross-scope publication; no login/telemetry. |
| R30 | P0 | Personal Planner | T003/T004/T006-A: course/period selection from verified Exam Atlas/Flow Map, personal exam/read schedule, tasks, priorities, progress, optional notes; save/open offline and display schedule changes without silently overwriting personal edits. |
| R31 | P0 | Versioned portable JSON | T003 contract/T004 persistence/T006-B: bundle ID, type, schema version, revision/parent, timezone-aware export time, stable entity IDs, data and optional integrity hash; validation, migrations, limits, filtered export preview and safe default omit notes; no private identifiers in filename. |
| R32 | P0 | Mobile Lite B (primary) | T006-C: public static viewer, File API local JSON import, filters/calendar/checklists/progress display, optional IndexedDB local copy/reopen/delete, offline after successful asset cache where supported; no payload outbound or URL, no third-party scripts; no login. |
| R33 | P0 | Mobile Lite A (parallel) | T006-C: single HTML with embedded assets/data, responsive and interactive filters; safe JSON encoding, no external dependencies/network, no dependence on file storage; explicit JSON export if edits supported. Actual Android/iOS compatibility matrix, fallback to B on unsupported preview/browser. |
| R34 | P0 | Send to mobile | T006-B: select interval/courses/fields, preview exact data, choose JSON/HTML, create file, reveal folder/copy path and OS share when supported; email/messaging manual attachment always available, URL/QR points only to viewer. No automatic delivery or upload. |
| R35 | P1 (P0 foundations) | Safe manual round-trip | T004/T006-B version metadata, safe import and duplicate detection; T006-E mobile edits/export, conflict preview/keep/merge/backup/undo, no timestamp-only overwrite. P0 does not claim mobile editing if unavailable. |
| R36 | P0 | Accountless public catalogue/read/update | T003/T005/T006-A: course/type/period/tags/version/license/provenance, public read without token, bounded cache/refresh and offline last-good data; unknown rights/metadata shown explicitly. |
| R37 | P0/P1 | Optional community contribution | T006-D P0 explicit package export for approved maintainer channel with redaction/rights preview and local random reference ID, no implied receipt; T008–T010 authenticated PR, trusted moderation/publication; P1 status evidence where actual channel exists. |
| R38 | P0 | Portable privacy and mobile compatibility | T006-B/C/D: malicious JSON/HTML/Markdown, size/schema, no outbound payload, IndexedDB quota/eviction/shared device warnings, real-device E2E or explicit blocker/emulation, no misleading offline or anonymity claim. |
| R39 | P2 | Optional encrypted export / advanced sync | Only after threat model, reviewed crypto/key handling, pairing/conflict model and approval; no account requirement, no home-grown crypto. |
R31 does not require ZIP in P0: single JSON baseline; bounded ZIP attachments optional after archive security audit. R37 does not relax R07/R08 or require maintainer to publish unreviewed submissions.
## S004 traceability audit
Live Git branch lab-desmou-0.2.0-foundation HEAD 1433fa1533e9f83e67463142c4b6cb3aae9a776b (T001); run 45801332514 is success for that same baseline, not T002. Candidate tree 1494abb331b8f29280e3f64c78d48f822d02e3d1 inspected, not a commit. Prior local evidence in T002_FOUNDATION, not rerun by S004.
| Scope | State | Evidence / gap |
|---|---|---|
| Desktop/accountless/offline assets | PARTIAL | Candidate desmou/api/launcher.py, server.py, web/app.js; demo-only, real browser readiness blocked locally. |
| Bounded engine | PARTIAL / prior local tested | Candidate desmou/workers/scheduler.py and tests/test_foundation.py; trusted cooperative jobs only. No planner/sync/portable handlers. |
| Privacy developer gate | PARTIAL / prior local tested | Candidate tools/privacy_check.py; source scan only; not runtime publication redaction or mobile network audit. |
| Catalogue/public read/cache | PLANNED | T001 aggregate fixture, T003/T005 docs; catalogue/sync namespaces placeholders; no actual application fetch. |
| Private storage/planner | PLANNED/MISSING | T004 SQLite planned; library namespace placeholder, no persistence in candidate. Planner is new scope. |
| Portable JSON/HTML/Pages/share/round-trip | MISSING | Candidate contains only demo UI/HTTP APIs, no portable module, File API, IndexedDB, service worker or native sharing. |
| Contributions/review/publication | PLANNED | T008–T010 docs, workflow/community namespaces placeholders; no app auth, PR, status or live review gate. Package route new. |

## S005 — Calendar interoperability
USER requirement: from exported exam schedule HTML on Android/iPhone, the user can add selected exam events to a calendar and configure reminders. Include in both Mobile Lite modes. Provide per-event and bulk export, preset/custom multiple reminder offsets (e.g. 7 days, 1 day, 2 hours), explicit preview and manual confirmation. Accountless/offline ICS generation is required; external provider interaction is opt-in. No personal notes or identity by default. Unknown date/time must be visible and excluded from timed export until user explicitly resolves it; never invent exam duration, date or time. Provider notification permissions and calendar settings remain under user control. No silent duplicate/update claim or automatic network transfer.

## S006 — Configurable workspace (USER, 2026-11-26)
R41: T006-A shall have a simple default layout focused on exam problems and solutions, with View > Panels controls to show/hide optional panels, drag-and-drop docking, resizing, tab groups, maximize/restore, local named layout presets, reset to default and persistence across restarts without an account. Floating windows where supported, with a documented docked fallback. All optional planner/tool panels may be hidden; inactive modules are lazy-loaded. Keyboard-accessible alternatives are required. Three clicks from the default home view to an available solution is a proposed usability target, not a measured result. Do not present an empty foundation screen or a mockup as working catalogue UI. No premature T003 GUI implementation or public deployment.

## S007 — Exam-first experience and interactive identity (26/11/2026)
R42 USER: Keep the default exam-first experience simple; use the provided exetastiki.com screenshots as a visual/usability reference, not source code or a dependency. PROPOSED: year/period matrix, actual problem counts, per-problem private study progress, topic tags, visible missing content, global course/problem/concept search (Ctrl+K). Do not infer availability from empty folders.
R43 USER: Forum integration remains required; investigate authorized automatic reading, search and course/problem/solution links via official API, RSS or permitted indexing. Fallback to organized navigation or isolated browser window if read integration is unsupported. No login bypass, private post replication or unauthorized write; T011 owns the actual adapter.
R44 USER: Include student evaluation of solutions alongside Git-based contribution and scientific review. PROPOSED: clarity/usefulness/completeness ratings, alternative solutions and error reports tied to revision; two independent reviewers and coordinator remain the separate scientific certification gate. AI provenance must be visible if applicable; popularity is not certification. Authentication, moderation and abuse controls before public ratings.
R45 USER: Distinctive home visual identity with an NTUA-inspired campus image, soft sky-blue palette, clouds, geometric engineering shapes and interactive mouse-driven parallax. PROPOSED: multi-depth cloud layers with eased pointer response, optional slow ambient drift, tasteful transitions, static and reduced-motion modes, no heavy graphics dependency; keep reading/editor panels distraction-free. Only original or rights-cleared assets; no assumption of official university endorsement. T006-A implementation, T012 measured review.

### S007 — Multi-document study and personalization
R46 USER: Open multiple problems, exam papers, solution revisions, notes and related Forum references at the same time; independent docked/tabbed/floating views where supported, resizing, maximize/restore and saved study layouts. Keep the default exam-first view simple. No fabricated content or forced preload.
R47 USER: Save favorites with user-defined categories and tags; one item may belong to several collections. Persist locally and support offline access when content is cached; show missing/stale content clearly. PROPOSED: search/filter/sort, pin, rename, remove and restore; bookmarking does not imply download or scientific approval.
R48 USER: Personalized recommended problems and solutions based on student-selected courses and solution ratings. PROPOSED: local explainable ranking using verified status, rating count/confidence, exam proximity, progress and topic coverage; optional ranking filters, cold-start fallback, no invented ratings, no claim of exam prediction. Student course selections stay private; manual selection first, no implied official enrollment integration. Ratings are community usefulness, not scientific certification.


### S006/S007 clarification — detachable workspace windows (USER, 2026-11-27)
R49: A course, exam/problem/solution, document or supported tool panel shall be detachable from the main application into a separate real desktop window, independently movable/resizable, including to another monitor. The main application shall list open views in both tabs and separate windows; activating a listed view shall focus it, and a detached view shall be re-dockable. All windows belong to one DesMou session and share the catalogue, private library and job scheduler; moving a view preserves its identity, page/zoom, navigation and unsaved work. No second independent engine, forced external browser navigation or duplicate private workspace. Provide keyboard-accessible commands and a visible docked fallback if window creation fails. This makes the earlier R41/R46 floating-window provision a concrete functional requirement, not an aesthetic change.


## R49 — OPUS follow-up: true drag-to-detach desktop docking (USER, 2026-11-27)
User tested the application and reported that the current pop-out does NOT open a separate desktop window: the UI instead shows a new tab with a truncated loopback URL /#popout fragment. This is user-reported actual behavior, not a reproduced diagnosis; the tested commit is not established. Treat R49 as OPEN even if headless popup CI passes. The intended interaction is IDE-style: drag an existing course/PDF/tool tab out of the main window and release outside the main window to create a real independently movable/resizable OS window; drag it back onto a dock/tab group to reattach. Explicit detach/return commands remain keyboard-accessible alternatives, not substitutes. Do not create a URL-labeled workspace tab or a second engine. Main Windows/Open views registry must list the actual detached view by title, activate it and support safe return; preserve view ID, page/zoom, filters and unsaved work. Opus is assigned the redesign/implementation and optimization of this behavior (OPT-030), including Chromium app-mode/native window lifecycle, drag threshold/preview/drop semantics, shared authenticated backend and worker budget, safe ownership transfer and platform-specific focus/geometry. Evaluate a dedicated desktop window host or controlled Chromium child-window launch if browser popup behavior cannot meet the requirement; do not weaken sandbox or introduce external browser navigation. Real headed OS tests: drag outside main, verify distinct OS window identity (not just a Playwright page/tab), move to another display, drag back, cancel drag, reject duplicate ownership, close/restart recovery, negative coordinates/DPI and unplugged monitor, active PDF cancellation and dirty editor preservation. Record exact OS/browser/HEAD and latency/RSS; headless tests alone are insufficient. No R49 completion or release bump implied. Defer this work to Opus per explicit user request; SOL may continue independent tasks on the current isolated branch with this gate retained.

## S007 clarification — Git-first learning and contribution hub (USER, 27/11/2026)
Primary purpose: collaboratively solve and improve exam problems through the mplas Git workflow, with stable problem identity, reviewable changes, two independent scientific checks and coordinator approval. Complementary student features: how-to guidance, topic explanations, course opinions/ratings, proposal/question/error-report space, alternative approaches, favorites/progress and explainable discovery. Keep feedback separate from validated solutions, guard privacy/moderation and explicit publication consent. Preserve T007–T011 gates and private/public separation. Visual quality: realistic clean atmospheric sky, separate multi-layer transparent cloud rendering with directional light and parallax, GPU where available and accessible reduced-motion/static fallback. Do not introduce unrelated mandatory CAD/3D dependencies.

## S007 extension — unified UX and study guidance (USER, 27/11/2026)
See `DESMOU_UX_SEARCH_GUIDANCE.md`: R50 unified scoped search and typed deep links; R51 guided study and walkthrough; R52 integrated Docs/Tools with contextual help; R53 lightweight app-native Navigator and source-grounded routing; R54 approved Forum/Discord adapters and indicative bot ZIPs adapted to the app; R55 optional later external AI consultation side-by-side, no mandatory model, no automatic private context transfer. The primary product remains Git-first exam solutions with review/publication enforcement, not a general chatbot. Preserve S004–S007, phased gates, accessibility, source/privacy boundaries and no fabricated content.

## R41/R49 — Power Control Lab card model for every panel (USER, 27/11/2026)
USER: each panel (course, exam/problem, document/PDF, solutions, planner, editor, Forum panel, tools) has the PCL tools: ⠿ drag (edges = dock left/right/bottom; onto another panel's title = tab; centre = default position; elsewhere = own in-app window; outside the app = real OS window; Esc cancels), ⇱/⇲ float in an in-app window ↔ back to the default position, ⛶ maximize (Esc), ▾ placement menu (default position · dock left/right/bottom · own in-app window · second screen / separate window · as tab next to … · side by side · maximize · close). Each panel keeps an anchor (default position); "↺ Όλα στη θέση τους" resets all; named layouts include window/screen placement; several windows, each with tab groups, and views move between any of them. Physical multi-monitor, DPI, focus and Windows/macOS acceptance remain required (R49). Iteration 04 implements this for every existing view kind (home, course, document, planner, help); solutions/editor/Forum/tool views do not exist yet and inherit the generic tools when created. See DESMOU_T006_WORK_ITERATION_04.md.

## R56 — Forum window and downloads Inbox (USER idea 27/11/2026, PROPOSED; T011 + T007, not implemented)
PROPOSED: the Forum (external origin) opens in an isolated app-mode window with its own opt-in persistent profile (sign-in stays there; never the privileged local API). Its download directory is a DesMou-managed Inbox folder; DesMou watches only that folder (bounded polling while the Forum window is open, ignore partial downloads), records hash/size/type sniff/source hint, never auto-opens or executes, and lets the user explicitly attach a file to a course/exam/problem (copy into managed private storage), open it in the sandboxed PDF renderer, or discard it. Drag-and-drop and file import as alternatives; no whole-Downloads scanning without consent; no login automation, scraping or posting; publication only via rights check and PR. Requires Forum terms/permission review, threat model and tests before implementation. Linux spike (outside repo, 27/11): a synthetic PDF downloaded by an isolated `--app` profile landed in the Inbox folder; not evidence for other platforms.
