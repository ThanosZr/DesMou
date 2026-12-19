'use strict';
// T008/T009 (USER D135): the Mplas GitHub workflow inside DesMou, without git. One view (kind
// "github"): sign-in (GitHub App device code or a fine-grained token), the sandbox settings, the
// submission of a solution document as a pull request (preview of every file that becomes public,
// consent, outbox, send), the reviews (two independent reviewers, then the coordinator, pinned to
// the revision the person saw), the coordinator's confirmation key, the publication (merge), the
// Forum post (prepared here, posted by the person in the Forum window) and the key check. Every
// GitHub call is made by the local backend (/api/github/*, /api/workflow/*); this page never sees
// a token and never talks to GitHub. The state shown is GitHub's (an approval made on github.com or
// in GitHub Mobile counts the same).
const wfWords={en:{
    title:'GitHub workflow (Mplas)',intro:'Solve, review and publish exam solutions through the Mplas Git workflow, without git: DesMou makes the commits and pull requests for you. The rules are enforced by GitHub; DesMou reads GitHub\'s records.',
    account:'Sign-in',signedAs:'Signed in as @{n}',method_app:'GitHub App (device code)',method_token:'fine-grained token',store_windows:'kept in Windows Credential Manager',store_keychain:'kept in the macOS Keychain','store_secret-tool':'kept in the system keyring',store_memory:'kept in memory until DesMou stops (no system keyring found)',
    signOut:'Sign out',signIn:'Sign in with GitHub (device code)',needClient:'The owner has not set the GitHub App\'s client ID yet (Settings below).',codeIs:'Enter this code on GitHub:',openDevice:'Open github.com/login/device',copy:'Copy',copied:'Copied',cancel:'Cancel',waiting:'Waiting for GitHub…',
    l_done:'Signed in.',l_expired:'The code expired; start again.',l_denied:'Cancelled on GitHub.',l_error:'Sign-in failed: {n}',l_cancelled:'Cancelled.',
    withToken:'Or with a fine-grained token',tokenHelp:'Create a token on GitHub (owner: the sandbox\'s owner; repository: the sandbox; contents and pull requests: read and write), then paste it here. GitHub does not let such a token contribute where you are only an outside collaborator: then use the device code.',
    makeToken:'Create the token on GitHub',token:'Token (github_pat_…)',saveToken:'Use this token',
    settings:'Settings (the owner gives these)',repo:'Sandbox repository (owner/name)',client:'GitHub App client ID (public; no secret)',window:'GitHub pages open in',w_browser:'Your browser',w_app:'The DesMou GitHub window (its own profile)',keep:'Keep the GitHub sign-in in the DesMou GitHub window',save:'Save',saved:'Saved.',
    submit:'Submit a solution',document:'Document',noDocs:'No solution documents yet (Documents → New).',folder:'Exam folder in the repository',folderHint:'semester/course/year/period, as in the Mplas repository',license:'Licence',
    pdf:'PDF of the solution',pdf_compiled:'the last compile',pdf_chosen:'the PDF you chose',choosePdf:'Choose the PDF (Print / PDF → Save as PDF)',preview:'Preview what will be sent',
    willSend:'These files will become public on GitHub ({n} bytes):',problems:'Cannot be sent:',warnings:'Read before sending:',
    w_pdf_stale:'The PDF is older than a source file: compile or print again.',w_ai_unchecked:'Unchecked AI text in {n}: check it or remove the note.',w_email:'An e-mail address in {n}.',w_local_path:'A path of your computer in {n}.',
    w_cover_names:'The cover page has names: they become public.',w_pdf_author:'The PDF names an author in its metadata.',w_statement_private:'The exam statement is a private file: it is not sent.',w_no_statement:'No exam statement is set for this document.',w_skipped:'Not sent (type not allowed): {n}',
    consent:'I understand that these files become public on GitHub under {n}, with my GitHub account as the author.',prepare:'Prepare (outbox)',
    outbox:'My submissions',empty:'Nothing prepared yet.',s_prepared:'prepared, not sent',s_sent:'sent · pull request #{n}',send:'Send as pull request',sendUpdate:'Send the new version',openPr:'Open on GitHub',status:'State',newVersion:'New version',discard:'Remove from the list',
    review:'For review',refresh:'Refresh',noPulls:'No open submissions.',open:'Open',
    st_SUBMITTED:'submitted',st_IN_REVIEW:'in review',st_CHANGES_REQUESTED:'changes requested',st_READY_FOR_PUBLICATION:'ready for publication',st_PUBLISHED:'published',st_WITHDRAWN:'withdrawn',
    reviewers:'Reviewers {a}/{b}',coordinator:'Coordinator',ok:'✓',missing:'missing',stale:'approved an older version: {n}',blocking:'requests changes: {n}',objections:'objections (not reviewers): {n}',
    files:'Files',reviewsTitle:'Reviews',myRoles:'Your roles: {n}',r_coordinators:'coordinator',r_reviewers:'reviewer',r_solvers:'solver',r_maintainers:'maintainer',r_none:'reader',
    approve:'Approve this version',requestChanges:'Request changes',comment:'Comment',reviewText:'What to change, or a note',merge:'Publish (merge)',
    keyTitle:'Confirmation key',forum:'Forum post',makePost:'Prepare the Forum post',openFolder:'Show the folder',openForum:'Open the Forum',postHint:'Attach the PDF from the folder and paste the text; DesMou does not post to the Forum.',
    verify:'Check a key',verifyHint:'Paste a key line or a Forum post; DesMou checks it against GitHub.',check:'Check',valid:'Valid: {n}',invalid:'Not valid: {n}',
    owner:'For the owner: setting up the sandbox, step by step',ownerHint:'The same steps as docs/DESMOU_SANDBOX_SETUP.md. The buttons open the exact GitHub page; nothing secret goes into DesMou. Steps marked github.com are done on GitHub, the rest here in DesMou.',
    s0t:'Before you start',s0:'You need 4 different people, each with their own GitHub account: you (maintainer and coordinator), a solver and two reviewers. GitHub\'s terms allow one free account per person, so no test accounts made by one person. You do steps 1–8 alone; the others are needed in steps 9–10. Before step 4, though, you need the usernames of the two reviewers and their agreement: they go into .desmou/roles.json, which is public.',
    s1t:'Organization (github.com)',s1:'Organization name, e.g. desmou-sandbox · Contact email: yours · «My personal account» → Next → members: «Skip this step». Done when you see github.com/<name>.',
    s2t:'Repository (github.com)',s2:'Owner: the organization · Repository name: desmou-solutions-sandbox · Public · Add README: On → Create repository. If the repository is already in Settings (step 3), the form opens filled in. It is public: synthetic or licensed content only.',
    s3t:'The repository in DesMou',s3:'Above, in the box «Settings (the owner gives these)» → «Sandbox repository (owner/name)»: e.g. desmou-sandbox/desmou-solutions-sandbox → Save. The client ID comes in step 7.',
    s4t:'The sandbox files (DesMou → github.com)',s4:'Fill in here: Maintainer your own username (not the organization), Coordinators yours, Reviewers the usernames of the two reviewers separated by commas (not yours: a coordinator never counts as a reviewer), Solvers empty. Press «Create the files»: the sandbox-kit folder opens. Then «Upload files» → drag README.md, .desmou and .github together (not rulesets; the new README replaces the old one) → «Commit directly to the main branch» → Commit changes. Done when the repository shows .github, .desmou and README.md. If folders starting with a dot do not upload: Add file → Create new file, name .desmou/roles.json, paste the content (the same for the other two). Before step 5: after the rules not even you can write to main directly.',
    s5t:'Rules (github.com)',s5:'New ruleset ▾ → Import a ruleset → sandbox-kit/rulesets/desmou-default-branch.json → check Enforcement: Active and an empty Bypass list → Create. Again with desmou-submission-branches.json; there the Bypass list has «Repository admin» → Create. Done when the list shows «DesMou: default branch» and «DesMou: submission branches», both Active. Note for the development session whether Import took both files (if it showed an error, its exact text) and what the Bypass list of the second shows: someone reading without signing in cannot see these. To change something later (e.g. roles): ruleset → Disabled → change → Active.',
    s6t:'GitHub App (github.com)',s6:'The button opens the organization\'s form filled in (name, homepage, webhook off, Contents and Pull requests: Read and write, Only on this account). You only tick «Enable Device Flow» (a link cannot fill it) and leave «Expire user authorization tokens» ticked → Create GitHub App. Copy the Client ID (Iv…). Do not press «Generate a new client secret» or «Generate a private key»; ignore a note about a private key. Then: Install App → Install → Only select repositories → the sandbox → Install.',
    s7t:'Client ID and sign-in (DesMou)',s7:'Settings → «GitHub App client ID» → Save. Then in the «Sign-in» box: «Sign in with GitHub (device code)» → «Copy» → paste at github.com/login/device in the window that opened → Continue → Authorize. Done when it says «Signed in as @…».',
    s8t:'First real pull request (DesMou)',s8:'Documents → «New document» with synthetic text → «Print / PDF» → Save as PDF. Then «⇪ Submit» → exam folder → «Choose PDF» → «Preview what will be sent» → «I understand…» → «Prepare (outbox)» → «My submissions» → «Send as a pull request». The merge must be blocked (3 approvals; the author never counts). Do not close it: give its link to the development session to check.',
    s9t:'The other people (github.com)',s9:'People → Invite member (role Member); once they accept: Collaborators of the sandbox → Add people → role Write. The usernames must be those of roles.json (step 4). If someone uses a token and it shows pending: the organization\'s Settings → Personal access tokens → approve.',
    s10t:'Full test',s10:'Solver: DesMou 0.9.0, the same repository and client ID, sign-in, «⇪ Submit». Reviewers need no DesMou: on the pull request (link or QR) → Files changed → Review changes → Approve. Coordinator: «To review» → «Approve this version» (the key goes in) → «Publish (merge)» → «Prepare the Forum post» (no Forum post in a test). Anyone: «Check a key».',
    afterT:'What you send to the development session',after:'After step 8: the link of the pull request; the roles (who is the solver, the reviewers, the coordinator); what you noted in step 5; and whether the session may read the sandbox through GitHub or you send it the report of python -m tools.sandbox_readback --pull <link> --out report.json (reads only, no token), run in DesMou\'s folder. Never a token, client secret or private key; the client ID is public. The session signs in as no account and writes to the sandbox only with your explicit approval.',
    upload:'Upload files',appPersonal:'App for a personal account\'s sandbox',apps:'The organization\'s Apps',people:'People of the organization',openRepo:'The sandbox on GitHub',
    panelCheck:'Check roles',panelOpen:'An independent panel is possible for an author outside the team.',
    panelNone:'These roles cannot form an independent panel.',panelCount:'Solvers with an independent panel',
    panelHint:'Each author needs two other reviewers and a separate coordinator. This local check does not verify permissions or approvals.',
    maintainer:'Maintainer (you)',coordinators:'Coordinators',reviewersIn:'Reviewers (at least 2)',solvers:'Solvers (empty: anyone with write access)',makeKit:'Create the files',kitDone:'Created in {n}',
    newRepo:'New repository',newOrg:'New organization (free)',newApp:'New GitHub App (in the organization)',rulesets:'Rulesets of the sandbox',access:'Collaborators of the sandbox',
    qr:'QR for a phone',qrHint:'Scan it with the phone: the pull request opens in GitHub Mobile or the browser, where you can review and approve.',
    appName:'GitHub App name (the one in github.com/apps/<name>; the owner gives it)',
    routeTitle:'Sending through your own fork',routeWhy:'You have no role in the sandbox, so your solution is sent from your own copy (a fork) of the repository. The two steps below are done once.',
    rs1:'Make your own fork',rs1h:'Press the button, then «Create fork» on the GitHub page.',rs1b:'Open the Fork page on GitHub',
    rs2:'Let the App work on your fork',rs2h:'On the GitHub page choose your account, then «Only select repositories», your fork and «Install».',rs2b:'Open the App\'s installation page',
    rs3:'Press «Send as pull request» above',noAppName:'First write the GitHub App\'s name in the Settings (the owner gives it).',
    routeReady:'Everything is ready: your solution will be sent from your fork {n}.',checkAgain:'Check again',viaFork:'from the fork {n}',
    published:'Published solutions',pubHint:'What other people have published in the sandbox. To read it and open a solution you do not need to sign in.',pubFilter:'Filter: course, year, period',
    pubCount:'Solutions: {n} · exams: {b}',pubNone:'Nothing has been published yet.',pubNoMatch:'Nothing matches the filter.',pubTruncated:'The repository is too large for GitHub to list in one answer: this list is incomplete.',
    pubStatement:'Statement',pubSolution:'Solution',pubProblem:'Problem {n}',pubSources:'{n} source files',pubOnGitHub:'On GitHub',pubMore:'Show more',pubError:'The list could not be read: {n}',
    pullsHint:'The open submissions of everyone; yours are marked.',mine:'yours',
    failed:'Failed: {n}',busy:'Working…'},
el:{
    title:'Ροή GitHub (Mplas)',intro:'Λύσε, έλεγξε και δημοσίευσε λύσεις θεμάτων με τη ροή Git του Mplas, χωρίς git: το DesMou κάνει για σένα τα commits και τα pull requests. Τους κανόνες τους επιβάλλει το GitHub· το DesMou διαβάζει τα αρχεία του GitHub.',
    account:'Σύνδεση',signedAs:'Συνδεδεμένος ως @{n}',method_app:'GitHub App (κωδικός συσκευής)',method_token:'fine-grained token',store_windows:'φυλάσσεται στη Διαχείριση διαπιστευτηρίων των Windows',store_keychain:'φυλάσσεται στο Keychain του macOS','store_secret-tool':'φυλάσσεται στο keyring του συστήματος',store_memory:'φυλάσσεται στη μνήμη μέχρι να κλείσει το DesMou (δεν βρέθηκε keyring)',
    signOut:'Αποσύνδεση',signIn:'Σύνδεση με GitHub (κωδικός συσκευής)',needClient:'Ο ιδιοκτήτης δεν έχει ορίσει ακόμη το client ID του GitHub App (Ρυθμίσεις παρακάτω).',codeIs:'Γράψε αυτόν τον κωδικό στο GitHub:',openDevice:'Άνοιγμα github.com/login/device',copy:'Αντιγραφή',copied:'Αντιγράφηκε',cancel:'Ακύρωση',waiting:'Αναμονή για το GitHub…',
    l_done:'Συνδέθηκες.',l_expired:'Ο κωδικός έληξε· ξεκίνα ξανά.',l_denied:'Ακυρώθηκε στο GitHub.',l_error:'Η σύνδεση απέτυχε: {n}',l_cancelled:'Ακυρώθηκε.',
    withToken:'Ή με fine-grained token',tokenHelp:'Φτιάξε token στο GitHub (owner: ο ιδιοκτήτης του sandbox· repository: το sandbox· contents και pull requests: read and write) και επικόλλησέ το εδώ. Το GitHub δεν επιτρέπει σε τέτοιο token να συνεισφέρει όπου είσαι μόνο εξωτερικός συνεργάτης: τότε χρησιμοποίησε τον κωδικό συσκευής.',
    makeToken:'Δημιουργία token στο GitHub',token:'Token (github_pat_…)',saveToken:'Χρήση αυτού του token',
    settings:'Ρυθμίσεις (τις δίνει ο ιδιοκτήτης)',repo:'Sandbox repository (owner/όνομα)',client:'Client ID του GitHub App (δημόσιο· όχι μυστικό)',window:'Οι σελίδες του GitHub ανοίγουν',w_browser:'Στον browser σου',w_app:'Στο παράθυρο GitHub του DesMou (δικό του profile)',keep:'Διατήρηση της σύνδεσης GitHub στο παράθυρο GitHub του DesMou',save:'Αποθήκευση',saved:'Αποθηκεύτηκε.',
    submit:'Υποβολή λύσης',document:'Έγγραφο',noDocs:'Δεν υπάρχουν ακόμη έγγραφα λύσεων (Έγγραφα → Νέο).',folder:'Φάκελος θέματος στο repository',folderHint:'εξάμηνο/μάθημα/έτος/περίοδος, όπως στο repository του mplas',license:'Άδεια',
    pdf:'PDF της λύσης',pdf_compiled:'η τελευταία μεταγλώττιση',pdf_chosen:'το PDF που διάλεξες',choosePdf:'Επιλογή PDF (Εκτύπωση / PDF → Αποθήκευση ως PDF)',preview:'Προεπισκόπηση όσων θα σταλούν',
    willSend:'Αυτά τα αρχεία θα γίνουν δημόσια στο GitHub ({n} bytes):',problems:'Δεν μπορεί να σταλεί:',warnings:'Διάβασε πριν από την αποστολή:',
    w_pdf_stale:'Το PDF είναι παλιότερο από αρχείο της πηγής: μεταγλώττισε ή τύπωσε ξανά.',w_ai_unchecked:'Μη ελεγμένο κείμενο AI στο {n}: έλεγξέ το ή αφαίρεσε τη σημείωση.',w_email:'Διεύθυνση e-mail στο {n}.',w_local_path:'Διαδρομή του υπολογιστή σου στο {n}.',
    w_cover_names:'Το εξώφυλλο έχει ονόματα: γίνονται δημόσια.',w_pdf_author:'Τα metadata του PDF γράφουν συγγραφέα.',w_statement_private:'Η εκφώνηση είναι ιδιωτικό αρχείο: δεν στέλνεται.',w_no_statement:'Δεν έχει οριστεί εκφώνηση για αυτό το έγγραφο.',w_skipped:'Δεν στέλνεται (μη επιτρεπτός τύπος): {n}',
    consent:'Κατάλαβα ότι αυτά τα αρχεία γίνονται δημόσια στο GitHub με άδεια {n}, με συγγραφέα τον λογαριασμό μου στο GitHub.',prepare:'Προετοιμασία (outbox)',
    outbox:'Οι υποβολές μου',empty:'Τίποτα σε αναμονή.',s_prepared:'έτοιμο, δεν στάλθηκε',s_sent:'στάλθηκε · pull request #{n}',send:'Αποστολή ως pull request',sendUpdate:'Αποστολή της νέας έκδοσης',openPr:'Άνοιγμα στο GitHub',status:'Κατάσταση',newVersion:'Νέα έκδοση',discard:'Αφαίρεση από τη λίστα',
    review:'Για έλεγχο',refresh:'Ανανέωση',noPulls:'Καμία ανοιχτή υποβολή.',open:'Άνοιγμα',
    st_SUBMITTED:'υποβλήθηκε',st_IN_REVIEW:'σε έλεγχο',st_CHANGES_REQUESTED:'ζητήθηκαν αλλαγές',st_READY_FOR_PUBLICATION:'έτοιμο για δημοσίευση',st_PUBLISHED:'δημοσιεύτηκε',st_WITHDRAWN:'αποσύρθηκε',
    reviewers:'Ελεγκτές {a}/{b}',coordinator:'Συντονιστής',ok:'✓',missing:'λείπει',stale:'ενέκρινε παλιότερη έκδοση: {n}',blocking:'ζητά αλλαγές: {n}',objections:'ενστάσεις (όχι ελεγκτές): {n}',
    files:'Αρχεία',reviewsTitle:'Έλεγχοι',myRoles:'Οι ρόλοι σου: {n}',r_coordinators:'συντονιστής',r_reviewers:'ελεγκτής',r_solvers:'λύτης',r_maintainers:'maintainer',r_none:'αναγνώστης',
    approve:'Έγκριση αυτής της έκδοσης',requestChanges:'Ζητώ αλλαγές',comment:'Σχόλιο',reviewText:'Τι να αλλάξει, ή σημείωση',merge:'Δημοσίευση (merge)',
    keyTitle:'Κλειδί επιβεβαίωσης',forum:'Ανάρτηση στο Forum',makePost:'Ετοιμασία της ανάρτησης',openFolder:'Εμφάνιση του φακέλου',openForum:'Άνοιγμα του Forum',postHint:'Επισύναψε το PDF από τον φάκελο και επικόλλησε το κείμενο· το DesMou δεν δημοσιεύει στο Forum.',
    verify:'Έλεγχος κλειδιού',verifyHint:'Επικόλλησε τη γραμμή του κλειδιού ή την ανάρτηση· το DesMou την ελέγχει στο GitHub.',check:'Έλεγχος',valid:'Έγκυρο: {n}',invalid:'Μη έγκυρο: {n}',
    owner:'Για τον ιδιοκτήτη: στήσιμο του sandbox, βήμα-βήμα',ownerHint:'Τα ίδια βήματα με το docs/DESMOU_SANDBOX_SETUP.md. Τα κουμπιά ανοίγουν την ακριβή σελίδα του GitHub· τίποτα μυστικό δεν μπαίνει στο DesMou. Όσα γράφουν github.com γίνονται στο GitHub, τα υπόλοιπα εδώ στο DesMou.',
    s0t:'Πριν ξεκινήσεις',s0:'Χρειάζονται 4 διαφορετικά άτομα, το καθένα με τον δικό του λογαριασμό GitHub: εσύ (maintainer και συντονιστής), ένας λύτης και δύο ελεγκτές. Οι όροι του GitHub επιτρέπουν έναν δωρεάν λογαριασμό ανά άτομο, άρα όχι λογαριασμοί δοκιμής από το ίδιο άτομο. Τα βήματα 1–8 τα κάνεις μόνος σου· τους άλλους τους χρειάζεσαι στα βήματα 9–10. Πριν από το βήμα 4 όμως χρειάζεσαι τα usernames των δύο ελεγκτών και τη συναίνεσή τους: μπαίνουν στο .desmou/roles.json, που είναι δημόσιο.',
    s1t:'Organization (github.com)',s1:'Organization name π.χ. desmou-sandbox · Contact email: το δικό σου · «My personal account» → Next → στα μέλη «Skip this step». Έτοιμο όταν βλέπεις τη σελίδα github.com/<όνομα>.',
    s2t:'Repository (github.com)',s2:'Owner: το organization · Repository name: desmou-solutions-sandbox · Public · Add README: On → Create repository. Αν το repository είναι ήδη στις Ρυθμίσεις (βήμα 3), η φόρμα ανοίγει συμπληρωμένη. Είναι δημόσιο: μόνο συνθετικό ή αδειοδοτημένο περιεχόμενο.',
    s3t:'Το repository στο DesMou',s3:'Πιο πάνω, στο κουτί «Ρυθμίσεις (τις δίνει ο ιδιοκτήτης)» → «Sandbox repository (owner/όνομα)»: π.χ. desmou-sandbox/desmou-solutions-sandbox → «Αποθήκευση». Το Client ID μπαίνει στο βήμα 7.',
    s4t:'Τα αρχεία του sandbox (DesMou → github.com)',s4:'Συμπλήρωσε εδώ: Maintainer το δικό σου username (όχι το organization), Συντονιστές το δικό σου, Ελεγκτές τα usernames των δύο ελεγκτών χωρισμένα με κόμμα (όχι το δικό σου: ο συντονιστής δεν μετρά ποτέ και ως ελεγκτής), Λύτες κενό. Πάτα «Δημιουργία αρχείων»: ανοίγει ο φάκελος sandbox-kit. Μετά «Ανέβασμα αρχείων» → σύρε μαζί README.md, .desmou και .github (όχι το rulesets· το νέο README αντικαθιστά το παλιό) → «Commit directly to the main branch» → Commit changes. Έτοιμο όταν το repository δείχνει .github, .desmou και README.md. Αν οι φάκελοι με τελεία δεν ανεβαίνουν: Add file → Create new file, όνομα .desmou/roles.json, επικόλληση του περιεχομένου (το ίδιο για τα άλλα δύο). Πριν από το βήμα 5: μετά τους κανόνες ούτε εσύ δεν γράφεις απευθείας στο main.',
    s5t:'Κανόνες (github.com)',s5:'New ruleset ▾ → Import a ruleset → sandbox-kit/rulesets/desmou-default-branch.json → έλεγξε Enforcement: Active και κενό Bypass list → Create. Ξανά με το desmou-submission-branches.json· εκεί το Bypass list έχει «Repository admin» → Create. Έτοιμο όταν η λίστα δείχνει «DesMou: default branch» και «DesMou: submission branches», και τα δύο Active. Σημείωσε για τη συνεδρία ανάπτυξης αν το Import δέχτηκε και τα δύο αρχεία (αν έβγαλε σφάλμα, το κείμενό του αυτούσιο) και τι δείχνει το Bypass list του δεύτερου: αυτά δεν τα βλέπει όποιος διαβάζει χωρίς σύνδεση. Για αλλαγή αργότερα (π.χ. ρόλοι): ruleset → Disabled → αλλαγή → Active.',
    s6t:'GitHub App (github.com)',s6:'Το κουμπί ανοίγει τη φόρμα του organization συμπληρωμένη (όνομα, homepage, webhook off, Contents και Pull requests: Read and write, Only on this account). Εσύ τσεκάρεις μόνο το «Enable Device Flow» (δεν συμπληρώνεται από link) και αφήνεις τσεκαρισμένο το «Expire user authorization tokens» → Create GitHub App. Αντέγραψε το Client ID (Iv…). Μην πατήσεις «Generate a new client secret» ή «Generate a private key»· αγνόησε μήνυμα για private key. Μετά: Install App → Install → Only select repositories → το sandbox → Install.',
    s7t:'Client ID και σύνδεση (DesMou)',s7:'Ρυθμίσεις → «Client ID του GitHub App» → «Αποθήκευση». Μετά στο κουτί «Σύνδεση»: «Σύνδεση με GitHub (κωδικός συσκευής)» → «Αντιγραφή» → επικόλληση στο github.com/login/device που άνοιξε → Continue → Authorize. Έτοιμο όταν γράφει «Συνδεδεμένος ως @…».',
    s8t:'Πρώτο πραγματικό pull request (DesMou)',s8:'Έγγραφα → «Νέο έγγραφο» με συνθετικό κείμενο → «Εκτύπωση / PDF» → Αποθήκευση ως PDF. Μετά «⇪ Υποβολή» → φάκελος θέματος → «Επιλογή PDF» → «Προεπισκόπηση όσων θα σταλούν» → «Κατάλαβα ότι…» → «Προετοιμασία (outbox)» → «Οι υποβολές μου» → «Αποστολή ως pull request». Το merge πρέπει να είναι μπλοκαρισμένο (3 εγκρίσεις· ο συντάκτης δεν μετρά). Μην το κλείσεις: δώσε το link στη συνεδρία ανάπτυξης για έλεγχο.',
    s9t:'Τα άλλα άτομα (github.com)',s9:'People → Invite member (ρόλος Member)· όταν αποδεχτούν: «Συνεργάτες του sandbox» → Add people → ρόλος Write. Τα usernames πρέπει να είναι αυτά του roles.json (βήμα 4). Αν κάποιος χρησιμοποιήσει token και φαίνεται pending: Settings του organization → Personal access tokens → έγκριση.',
    s10t:'Πλήρης δοκιμή',s10:'Λύτης: DesMou 0.9.0, ίδιο repository και Client ID, σύνδεση, «⇪ Υποβολή». Οι ελεγκτές δεν χρειάζονται DesMou: στο pull request (link ή QR) → Files changed → Review changes → Approve. Συντονιστής: «Για έλεγχο» → «Έγκριση αυτής της έκδοσης» (μπαίνει το κλειδί) → «Δημοσίευση (merge)» → «Ετοιμασία της ανάρτησης» (όχι ανάρτηση στο Forum σε δοκιμή). Οποιοσδήποτε: «Έλεγχος κλειδιού».',
    afterT:'Τι στέλνεις στη συνεδρία ανάπτυξης',after:'Μετά το βήμα 8: το link του pull request· τους ρόλους (ποιος είναι λύτης, ποιοι ελεγκτές, ποιος συντονιστής)· όσα σημείωσες στο βήμα 5· και αν η συνεδρία μπορεί να διαβάζει το sandbox μέσω του GitHub ή αν θα της στείλεις εσύ την αναφορά του python -m tools.sandbox_readback --pull <link> --out αναφορά.json (μόνο αναγνώσεις, χωρίς token), από τον φάκελο του DesMou. Ποτέ token, client secret ή private key· το Client ID είναι δημόσιο. Η συνεδρία δεν συνδέεται ως κανένας λογαριασμός και γράφει στο sandbox μόνο με ρητή έγκρισή σου.',
    upload:'Ανέβασμα αρχείων',appPersonal:'App για sandbox σε προσωπικό λογαριασμό',apps:'Τα Apps του organization',people:'Άτομα του organization',openRepo:'Το sandbox στο GitHub',
    panelCheck:'Έλεγχος ρόλων',panelOpen:'Μπορεί να σχηματιστεί ανεξάρτητη ομάδα για λύτη εκτός της ομάδας.',
    panelNone:'Με αυτούς τους ρόλους δεν σχηματίζεται ανεξάρτητη ομάδα ελέγχου.',panelCount:'Λύτες με ανεξάρτητη ομάδα ελέγχου',
    panelHint:'Κάθε λύτης χρειάζεται δύο άλλους ελεγκτές και χωριστό συντονιστή. Ο τοπικός έλεγχος δεν επαληθεύει δικαιώματα ή εγκρίσεις.',
    maintainer:'Maintainer (εσύ)',coordinators:'Συντονιστές',reviewersIn:'Ελεγκτές (τουλάχιστον 2)',solvers:'Λύτες (κενό: όποιος έχει δικαίωμα εγγραφής)',makeKit:'Δημιουργία αρχείων',kitDone:'Δημιουργήθηκαν στο {n}',
    newRepo:'Νέο repository',newOrg:'Νέο organization (δωρεάν)',newApp:'Νέο GitHub App (στο organization)',rulesets:'Rulesets του sandbox',access:'Συνεργάτες του sandbox',
    qr:'QR για κινητό',qrHint:'Σκάναρέ το με το κινητό: το pull request ανοίγει στο GitHub Mobile ή στον browser, όπου μπορείς να ελέγξεις και να εγκρίνεις.',
    appName:'Όνομα του GitHub App (αυτό που φαίνεται στο github.com/apps/<όνομα>· το δίνει ο ιδιοκτήτης)',
    routeTitle:'Αποστολή μέσω του δικού σου fork',routeWhy:'Δεν έχεις ρόλο στο sandbox, οπότε η λύση σου θα σταλεί από ένα δικό σου αντίγραφο (fork) του repository. Τα δύο βήματα παρακάτω γίνονται μία φορά.',
    rs1:'Φτιάξε το δικό σου fork',rs1h:'Πάτα το κουμπί και, στη σελίδα του GitHub, πάτα «Create fork».',rs1b:'Άνοιγμα της σελίδας Fork στο GitHub',
    rs2:'Άφησε το App να δουλεύει στο fork σου',rs2h:'Στη σελίδα του GitHub διάλεξε τον λογαριασμό σου, μετά «Only select repositories», το fork σου και «Install».',rs2b:'Άνοιγμα της σελίδας εγκατάστασης του App',
    rs3:'Πάτα «Αποστολή ως pull request» πιο πάνω',noAppName:'Γράψε πρώτα στις Ρυθμίσεις το όνομα του GitHub App (το δίνει ο ιδιοκτήτης).',
    routeReady:'Όλα έτοιμα: η λύση σου θα σταλεί από το fork σου, {n}.',checkAgain:'Έλεγχος ξανά',viaFork:'από το fork {n}',
    published:'Δημοσιευμένες λύσεις',pubHint:'Ό,τι έχουν δημοσιεύσει οι άλλοι στο sandbox. Για να το δεις και να ανοίξεις μια λύση δεν χρειάζεται σύνδεση.',pubFilter:'Φίλτρο: μάθημα, έτος, περίοδος',
    pubCount:'Λύσεις: {n} · εξετάσεις: {b}',pubNone:'Δεν έχει δημοσιευτεί τίποτα ακόμη.',pubNoMatch:'Τίποτα δεν ταιριάζει με το φίλτρο.',pubTruncated:'Το repository είναι πολύ μεγάλο για να το δώσει το GitHub σε μία απάντηση: η λίστα είναι ελλιπής.',
    pubStatement:'Θέμα',pubSolution:'Λύση',pubProblem:'Πρόβλημα {n}',pubSources:'{n} αρχεία πηγής',pubOnGitHub:'Στο GitHub',pubMore:'Περισσότερα',pubError:'Δεν διαβάστηκε η λίστα: {n}',
    pullsHint:'Οι ανοιχτές υποβολές όλων· οι δικές σου έχουν σήμανση.',mine:'δική σου',
    failed:'Απέτυχε: {n}',busy:'Γίνεται…'}};
// D404: the view's bar (where to go, who you are, what GitHub still allows), the published card's new words, the rate limit.
Object.assign(wfWords.en,{navLabel:'Sections of this view',navSubmit:'Submit',navMine:'My submissions',navPublished:'Published',navReview:'To review',navSettings:'Settings',
    signedOutChip:'Not signed in',repoChip:'The sandbox on GitHub',rateChip:'GitHub: {n} of {b} readings left this hour',rateChipUser:'GitHub: {n} of {b} calls left this hour',
    rateLimited:'Without a sign-in GitHub accepts no more readings from this network until {n}. Sign in to go on now (5,000 an hour).',rateLimitedUser:'GitHub accepts no more calls from your account until {n}.',
    pubLoading:'Reading the list from GitHub…',pubNoneHint:'An approved submission appears here once the coordinator publishes it.',pubBig:'over {n} MB: opens on GitHub',
    pubOne:'1 solution',pubMany:'{n} solutions',pubStatementOnly:'statement only',sizeMB:'{n} MB',sizeKB:'{n} KB',openTitle:'Open in the PDF viewer',onGitHubTitle:'The exam\'s folder on GitHub'});
Object.assign(wfWords.el,{navLabel:'Ενότητες της προβολής',navSubmit:'Υποβολή',navMine:'Οι υποβολές μου',navPublished:'Δημοσιευμένες',navReview:'Για έλεγχο',navSettings:'Ρυθμίσεις',
    signedOutChip:'Χωρίς σύνδεση',repoChip:'Το sandbox στο GitHub',rateChip:'GitHub: απομένουν {n} από {b} αναγνώσεις αυτή την ώρα',rateChipUser:'GitHub: απομένουν {n} από {b} κλήσεις αυτή την ώρα',
    rateLimited:'Χωρίς σύνδεση το GitHub δεν δέχεται άλλες αναγνώσεις από αυτό το δίκτυο έως τις {n}. Συνδέσου για να συνεχίσεις τώρα (5.000 την ώρα).',rateLimitedUser:'Το GitHub δεν δέχεται άλλες κλήσεις από τον λογαριασμό σου έως τις {n}.',
    pubLoading:'Διαβάζω τη λίστα από το GitHub…',pubNoneHint:'Μια εγκεκριμένη υποβολή εμφανίζεται εδώ μόλις τη δημοσιεύσει ο συντονιστής.',pubBig:'πάνω από {n} MB: ανοίγει στο GitHub',
    pubOne:'1 λύση',pubMany:'{n} λύσεις',pubStatementOnly:'μόνο εκφώνηση',sizeMB:'{n} MB',sizeKB:'{n} KB',openTitle:'Άνοιγμα στον προβολέα PDF',onGitHubTitle:'Ο φάκελος της εξέτασης στο GitHub'});
Object.assign(wfWords.en,{chooseOptionalPdf:'Attach PDF (optional)',removePdf:'Remove attached PDF',
    pdf_null:'no attachment',openMarkdown:'Read the solution in DesMou',readerClose:'Close solution',
    postMarkdownHint:'Paste the text into the Forum. It includes a link to the approved Markdown solution.'});
Object.assign(wfWords.el,{chooseOptionalPdf:'Επισύναψη PDF (προαιρετικά)',removePdf:'Αφαίρεση του PDF',
    pdf_null:'χωρίς συνημμένο',openMarkdown:'Ανάγνωση της λύσης στο DesMou',readerClose:'Κλείσιμο λύσης',
    postMarkdownHint:'Επικόλλησε το κείμενο στο Forum. Περιέχει σύνδεσμο προς την εγκεκριμένη λύση Markdown.'});
Object.assign(wfWords.el,{
    demoOnly:'Δοκιμή με εικονικό GitHub. Κλείσε τη δοκιμή και άνοιξε το DesMou-Full.cmd για σύνδεση με πραγματικό λογαριασμό.',
    deviceHelp:'Στη σελίδα του GitHub βάλε τον κωδικό, έλεγξε την εφαρμογή και τα δικαιώματα και επίστρεψε εδώ. Μην κοινοποιήσεις τον κωδικό.',
    noBrowser:'Δεν άνοιξε ο περιηγητής. Πάτησε τον σύνδεσμο ή πληκτρολόγησε τη διεύθυνση στον περιηγητή σου.',
    reopen:'Άνοιγμα ξανά',copyFailed:'Επίλεξε το κείμενο και αντίγραψέ το χειροκίνητα.',
    autoDevice:'Θα ανοίξει το github.com/login/device στον περιηγητή σου.'
});
Object.assign(wfWords.en,{
    demoOnly:'This demo uses a simulated GitHub. Close it and open DesMou-Full.cmd to sign in with a real account.',
    deviceHelp:'Enter the code on GitHub, check the app and permissions, then return here. Keep this code private.',
    noBrowser:'The browser did not open. Click the link or enter the address in your browser.',
    reopen:'Open again',copyFailed:'Select the text and copy it manually.',
    autoDevice:'Your browser will open github.com/login/device.'
});
const wfw=(k,n,m)=>{const s=(wfWords[typeof lang==='string'&&lang==='el'?'el':'en'][k])??wfWords.en[k]??k;return s.replace('{n}',n===undefined?'':String(n)).replace('{a}',n===undefined?'':String(n)).replace('{b}',m===undefined?'':String(m));};
// The backend's reasons are English (logs, tests); in Greek they are shown with these renderings.
const WF_EL=[
    [/^GitHub sign-in is unavailable in the demo$/,'Η σύνδεση στο GitHub δεν διατίθεται στη δοκιμή.'],
    [/^unsupported selection$/,'Η επιλογή υπερβαίνει τα όρια αποθήκευσης ή έχει ελλιπή στοιχεία αρχείων.'],
    [/^reading storage full$/,'Δεν υπάρχει αρκετός χώρος. Αφαίρεσε ένα αποθηκευμένο αντίγραφο.'],
    [/^invalid reading copy$/,'Το αντίγραφο είναι ελλιπές ή έχει αλλοιωθεί. Δοκίμασε επιδιόρθωση.'],
    [/^file too large$/,'Το αρχείο υπερβαίνει το όριο λήψης.'],
    [/^no saved notes$/,'Δεν υπάρχουν αποθηκευμένες σημειώσεις'],
    [/^only Markdown solutions can remove their PDF$/,'Η αφαίρεση του PDF γίνεται στις λύσεις Markdown'],
    [/^the figure is not a PNG or JPEG$/,'Το σχήμα δεν είναι PNG ή JPEG'],
    [/^the submission must have exactly one solution$/,'Η υποβολή πρέπει να περιέχει ακριβώς μία λύση'],
    [/^the solution is too large: open it on GitHub$/,'Η λύση υπερβαίνει το όριο μεγέθους. Άνοιξέ την στο GitHub.'],
    [/^the Markdown solution must be nonempty UTF-8 text$/,'Η λύση Markdown πρέπει να περιέχει κείμενο UTF-8'],
    [/^choose the original file$/,'Διάλεξε το αρχικό αρχείο.'],
    [/^no matching local source$/,'Δεν βρέθηκε τοπικό αντίγραφο αυτής της έκδοσης.'],
    [/^expected a Markdown solution$/,'Επίλεξε μια λύση σε Markdown.'],
    [/^the Markdown solution is larger than 1 MiB$/,'Η λύση Markdown είναι μεγαλύτερη από 1 MiB'],
    [/^a Markdown solution needs a folder with semester, course, year and period$/,'Η λύση Markdown χρειάζεται φάκελο με εξάμηνο, μάθημα, έτος και περίοδο'],
    [/^the file changed; update the list and open it again$/,'Το αρχείο άλλαξε. Ενημέρωσε τη λίστα και άνοιξέ το ξανά.'],
    [/^no PDF: compile the LaTeX document or choose the PDF you printed \(Print \/ PDF\)$/,'Δεν υπάρχει PDF: μεταγλώττισε το LaTeX ή διάλεξε το PDF που τύπωσες (Εκτύπωση / PDF)'],
    [/^the chosen PDF is not a PDF file$/,'Το αρχείο που διάλεξες δεν είναι PDF'],[/^the PDF is larger than 10 MiB: send one solution per problem \(each is its own pull request\) or lower the resolution of scanned pages$/,'Το PDF είναι μεγαλύτερο από 10 MB· στείλε μία λύση ανά πρόβλημα (η καθεμία με δικό της pull request, «Πρόβλημα» στο έγγραφο) ή μείωσε την ανάλυση των σαρωμένων σελίδων'],
    [/^choose a licence$/,'Διάλεξε άδεια'],[/^choose the exam folder of the repository \(e\.g\. (.*)\)$/,'Γράψε τον φάκελο του θέματος στο repository (π.χ. $1)'],
    [/^the problem label can only have letters, digits, - and _ \(up to 40\)$/,'Η ετικέτα θέματος έχει μόνο γράμματα, ψηφία, - και _ (έως 40)'],
    [/^file name not allowed in the repository: (.*) \(letters, digits, spaces, _ - \. \( \) only\)$/,'Όνομα αρχείου που δεν επιτρέπεται στο repository: $1 (μόνο γράμματα, ψηφία, κενά, _ - . ( ))'],
    [/^two files differ only in case: (.*)$/,'Δύο αρχεία διαφέρουν μόνο στα κεφαλαία/πεζά: $1'],[/^(.*) is larger than 10 MiB$/,'Το $1 είναι μεγαλύτερο από 10 MiB'],
    [/^the main file of the document is missing$/,'Λείπει το κύριο αρχείο του εγγράφου'],[/^more than ([0-9]+) files$/,'Περισσότερα από $1 αρχεία'],[/^more than 25 MiB in all$/,'Πάνω από 25 MiB συνολικά'],
    [/^sign in to GitHub first$/,'Συνδέσου πρώτα στο GitHub'],[/^invalid maintainer$/,'Γράψε στο «Maintainer (εσύ)» το δικό σου username (όχι το organization)'],
    [/^the roles file names no coordinator$/,'Το αρχείο ρόλων δεν έχει συντονιστή (στο «Συντονιστές» γράψε το username σου)'],
    [/^the roles file names fewer reviewers than it requires$/,'Το αρχείο ρόλων έχει λιγότερους ελεγκτές από όσους ζητά (τουλάχιστον 2 usernames στο «Ελεγκτές», χωρισμένα με κόμμα)'],
    [/^no listed solver has an independent review panel$/,'Κανένας από τους δηλωμένους λύτες δεν έχει δύο ανεξάρτητους ελεγκτές και χωριστό συντονιστή'],
    [/^the reviewers must be at least ([0-9]+) people other than the coordinator$/,'Οι ελεγκτές πρέπει να είναι τουλάχιστον $1 άτομα εκτός από τον συντονιστή (ο συντονιστής δεν μετρά και ως ελεγκτής)'],
    [/^invalid roles file$/,'Το αρχείο ρόλων δεν είναι έγκυρο: κάθε username μία φορά, μόνο γράμματα, ψηφία και - (έως 39), χωρίς e-mail'],[/^no sandbox repository set .*$/,'Δεν έχει οριστεί sandbox repository (Ροή GitHub → Ρυθμίσεις)'],
    [/^no GitHub App client ID set .*$/,'Δεν έχει οριστεί client ID του GitHub App (Ροή GitHub → Ρυθμίσεις)'],
    [/^the files changed since the preview; look at the preview again$/,'Τα αρχεία άλλαξαν μετά την προεπισκόπηση· δες ξανά την προεπισκόπηση'],
    [/^the files changed since "Prepare"; look at the preview again$/,'Τα αρχεία άλλαξαν μετά την «Προετοιμασία»· δες ξανά την προεπισκόπηση'],
    [/^no write access to the repository \(accept the invitation first\)$/,'Δεν έχεις δικαίωμα εγγραφής στο repository (αποδέξου πρώτα την πρόσκληση στο GitHub)'],
    [/^the solver cannot review their own submission$/,'Ο λύτης δεν ελέγχει τη δική του υποβολή'],
    [/^the submission changed while you were reading it; look at the new version$/,'Η υποβολή άλλαξε όσο τη διάβαζες· δες τη νέα έκδοση'],
    [/^the submission changed; look at it again$/,'Η υποβολή άλλαξε· δες την ξανά'],[/^only a coordinator publishes$/,'Μόνο ο συντονιστής δημοσιεύει'],
    [/^not ready for publication yet$/,'Δεν είναι ακόμη έτοιμο για δημοσίευση'],[/^write what should change$/,'Γράψε τι πρέπει να αλλάξει'],
    [/^this is not a GitHub token .*$/,'Αυτό δεν είναι token του GitHub (αρχίζει με github_pat_)'],[/^GitHub refused the token \((.*)\)$/,'Το GitHub απέρριψε το token ($1)'],
    [/^not approved yet$/,'Δεν έχει εγκριθεί ακόμη'],[/^the submission must have exactly one lysi\*\.pdf$/,'Η υποβολή πρέπει να έχει ακριβώς ένα lysi*.pdf'],
    [/^the package cannot be sent$/,'Το πακέτο δεν μπορεί να σταλεί'],[/^this submission was already published; prepare a new one$/,'Η υποβολή έχει ήδη δημοσιευτεί· ετοίμασε νέα'],
    [/^the sandbox repository changed since this was prepared; prepare it again$/,'Το sandbox repository άλλαξε μετά την προετοιμασία· ετοίμασέ το ξανά'],
    [/^the repository has no \.desmou\/roles\.json$/,'Το repository δεν έχει .desmou/roles.json (ο ιδιοκτήτης το ανεβάζει)'],
    [/^no key$/,'δεν βρέθηκε κλειδί'],[/^the post does not say where to check .*$/,'η ανάρτηση δεν λέει πού να ελεγχθεί (owner/repo#αριθμός)'],
    [/^no coordinator approved the current revision$/,'κανένας συντονιστής δεν ενέκρινε την τρέχουσα έκδοση'],
    [/^the key does not match the approved revision on GitHub .*$/,'το κλειδί δεν αντιστοιχεί στην εγκεκριμένη έκδοση στο GitHub (άλλαξε μετά το κλειδί ή είναι άλλο pull request)'],
    [/^([0-9]+) independent reviewer approval\(s\) of this revision missing$/,'λείπουν $1 εγκρίσεις ανεξάρτητων ελεγκτών αυτής της έκδοσης'],
    [/^a reviewer requests changes$/,'ελεγκτής ζητά αλλαγές'],[/^the PDF is not one of the approved files$/,'το PDF δεν είναι ένα από τα εγκεκριμένα αρχεία'],
    [/^published \(merged\)$/,'δημοσιεύτηκε (merge)'],[/^approved, not merged yet$/,'εγκρίθηκε, δεν έγινε ακόμη merge'],
    [/^coordinator approval of ([0-9a-f]+) by (.*)$/,'έγκριση του $1 από τον συντονιστή @$2'],[/^([0-9]+) independent reviewer approvals of the same revision$/,'$1 εγκρίσεις ανεξάρτητων ελεγκτών της ίδιας έκδοσης'],
    [/^the PDF is the approved file (.*)$/,'το PDF είναι το εγκεκριμένο αρχείο $1'],
    [/^choose a PDF file of at most 10 MiB$/,'Διάλεξε αρχείο PDF έως 10 MiB'],[/^the pull request is not open$/,'Το pull request δεν είναι ανοιχτό'],
    [/^the pull request was closed without merging$/,'Το pull request έκλεισε χωρίς merge'],
    [/^network: .*$/,'δεν υπάρχει σύνδεση με το GitHub'],[/^HTTP 429$/,'πολλά αιτήματα μαζί· δοκίμασε ξανά'],
    [/^the App has no device flow \(owner: enable it\)$/,'Το GitHub App δεν έχει Device Flow (ο ιδιοκτήτης τσεκάρει «Enable Device Flow» στις ρυθμίσεις του App)'],
    [/^wrong client ID$/,'Λάθος client ID του GitHub App (Ροή GitHub → Ρυθμίσεις· ξεκινά με Iv και δεν είναι το App ID)'],
    [/^GitHub refused the sign-in \((.*)\)$/,'Το GitHub αρνήθηκε τη σύνδεση ($1)'],[/^the code expired; start again$/,'ο κωδικός έληξε· ξεκίνα ξανά'],
    [/^the fork route needs the sign-in with the GitHub App \(device code\), not a token$/,'Η αποστολή μέσω fork θέλει σύνδεση με το GitHub App (κωδικός συσκευής), όχι με token'],
    [/^make your own fork of (.*) on GitHub, then send again$/,'Φτιάξε πρώτα το δικό σου fork του $1 στο GitHub και μετά ξαναπάτα την αποστολή'],
    [/^install the GitHub App on your fork (.*), then send again$/,'Εγκατάστησε το GitHub App στο fork σου $1 και μετά ξαναπάτα την αποστολή'],
    [/^your fork's (.*) has changes of its own that conflict with the sandbox's: make a new fork$/,'Το fork σου έχει δικές του αλλαγές στον κλάδο $1 που συγκρούονται με το sandbox: διέγραψε το fork στο GitHub και φτιάξε νέο'],
    [/^your fork's (.*) differs from the sandbox's \(it has changes of its own, or the sandbox has just changed\): send again, and if it repeats make a new fork$/,'Ο κλάδος $1 του fork σου διαφέρει από του sandbox (έχει δικές του αλλαγές ή το sandbox μόλις άλλαξε): ξαναπάτα την αποστολή· αν επαναληφθεί, φτιάξε νέο fork'],
    [/^GitHub could not bring your fork up to date \((.*)\)$/,'Το GitHub δεν μπόρεσε να ενημερώσει το fork σου ($1)'],
    [/^you cannot write to your fork$/,'Δεν μπορείς να γράψεις στο fork σου'],[/^this submission lives in a fork of another account$/,'Αυτή η υποβολή βρίσκεται σε fork άλλου λογαριασμού'],
    [/^GitHub did not let the App open the pull request on (.*) from your fork \(the owner has to install the App on the sandbox and allow it on any account\)$/,'Το GitHub δεν άφησε το App να ανοίξει το pull request στο $1 από το fork σου (ο ιδιοκτήτης πρέπει να έχει εγκαταστήσει το App στο sandbox και να το επιτρέπει σε οποιονδήποτε λογαριασμό)'],
    [/^the GitHub App's name is not set \(GitHub workflow → Settings; the owner gives it\)$/,'Δεν έχει οριστεί το όνομα του GitHub App (Ροή GitHub → Ρυθμίσεις· το δίνει ο ιδιοκτήτης)'],
    [/^that file is not in the repository any more$/,'Αυτό το αρχείο δεν υπάρχει πια στο repository· πάτα «Ανανέωση»'],
    [/^the file is not a PDF$/,'Το αρχείο δεν είναι PDF'],[/^that folder is not in the last list$/,'Αυτός ο φάκελος δεν είναι στην τελευταία λίστα· πάτα «Ανανέωση»'],
    [/^not available$/,'Δεν είναι διαθέσιμο εδώ'],
    [/^the file is larger than 10 MiB: open it on GitHub$/,'Το αρχείο είναι μεγαλύτερο από 10 MB· άνοιξέ το στο GitHub'],[/^that file is not in the last list$/,'Αυτό το αρχείο δεν είναι στην τελευταία λίστα· πάτα «Ανανέωση»'],
    [/^start again$/,'ξεκίνα ξανά'],[/^refused$/,'απορρίφθηκε'],[/^no answer$/,'καμία απάντηση από το GitHub'],
];
// D404: GitHub's rate limit, said with the time it ends (the backend sends it as seconds since 1970), in both languages.
const WF_RATE=/^GitHub rate limit reached \(resets at ([0-9]{1,12})\)$/;
function wfClock(seconds){return new Date(seconds*1000).toLocaleTimeString(lang==='el'?'el-GR':'en-GB',{hour:'2-digit',minute:'2-digit',hourCycle:'h23'});}
// The application's own symbols (web/shell.js) where the page has them; the contract tests load this file alone.
function wfIco(el,name){if(typeof shellIconize==='function')shellIconize(el,name);return el;}
function wfRateText(text){const m=WF_RATE.exec(text);return m?wfw(wf.status?.account?.signed_in?'rateLimitedUser':'rateLimited',wfClock(+m[1])):null;}
function wfTr(text){if(typeof text!=='string')return text;const rate=wfRateText(text);if(rate)return rate;if(lang!=='el')return text;for(const [re,el] of WF_EL)if(re.test(text))return text.replace(re,el);return text;}
const wfPanels=new Set();
const wf={status:null,docs:null,doc:null,folder:'',license:'',preview:null,consent:false,outbox:null,pulls:null,detail:null,message:'',busy:false,post:null,verify:null,kit:null,login:null,timer:null,update:null,reviewText:'',verifyText:'',tokenText:'',settingsDraft:null,qr:null,ownerOpen:false,route:undefined,routeTimer:null,published:null,pubAuto:false,pubError:'',pubFilter:'',pubLimit:60,pullsAuto:false,pullsError:'',rate:null,settingsOpen:false,pubLimited:false};
// Typed text lives here, not only in the inputs: the view is drawn again on every change.
// The local API with the reason of a refusal (the shared api() keeps only the status).
async function wfApi(path,body){
    const r=await fetch(path,{method:'POST',headers:{'X-DesMou-Session':session,'Content-Type':'application/json'},cache:'no-store',credentials:'omit',body:JSON.stringify(body||{})});
    let value=null;try{value=await r.json();}catch{value=null;}
    if(!r.ok){const e=Error(value?.error||('HTTP '+r.status));e.status=r.status;e.details=value?.details||null;throw e;}
    // A chooser in another window can discard the superseded revision.
    // Send only its random UUID. Notification failure cannot fail a save.
    if(/^\/api\/workflow\/study\/(attempt|edit|note)$/.test(path)&&body?.expected&&
        value?.revision&&body.expected!==value.revision&&typeof BroadcastChannel==='function'){
        try{
            const channel=new BroadcastChannel('desmou-study-changed');
            channel.postMessage(body.expected);
            channel.close();
        }catch{/* Selection still checks the server revision. */}
    }
    return value;
}
function wfPanel(panel){wfPanels.add(panel);wfDraw();if(!wf.status)wfRefreshStatus();}
function wfDraw(){for(const p of [...wfPanels]){if(!p.isConnected&&!dockMounts.has(p.dataset.panelView)){wfPanels.delete(p);continue;}wfRender(p);}}
async function wfRun(fn){if(wf.busy)return;wf.busy=true;wf.message=wfw('busy');wfDraw();try{await fn();if(wf.message===wfw('busy'))wf.message='';}catch(e){wf.message=wfw('failed',wfTr(e.message))+(e.details&&Array.isArray(e.details)?' · '+e.details.map(wfTr).join(' · '):'');}finally{wf.busy=false;wfDraw();}}
async function wfRefreshStatus(){wf.route=undefined;try{wf.status=await wfApi('/api/github/status');wf.login=wf.status.login;if(wf.status.rate)wf.rate=wf.status.rate;}catch(e){wf.message=wfw('failed',e.message);}wfDraw();if(wf.login?.status==='waiting')wfPoll();}
function wfPoll(){clearTimeout(wf.timer);wf.timer=setTimeout(async()=>{try{wf.login=await wfApi('/api/github/login/state');}catch{wf.login=null;}if(wf.login?.status==='waiting')wfPoll();else await wfRefreshStatus();},2000);}
// The editor's "Submit" button opens this view with the document chosen.
function wfSubmitButton(st){const b=button('⇪ '+(lang==='el'?'Υποβολή':'Submit'),()=>wfSubmitDoc(st.id));b.dataset.wfSubmit='1';b.title=wfw('submit');return b;}
async function wfSubmitDoc(id){if(typeof docsFlushAll==='function')await docsFlushAll();wf.doc=id;wf.preview=null;wf.consent=false;wf.update=null;wf.folder='';wf.docs=null;/* a list read earlier may not hold a document made since: the card would fall back to the first one */workspaceOpen('github');await wfLoadDocs();wfDraw();}
async function wfLoadDocs(){try{wf.docs=(await api('/api/documents')).documents.filter(d=>!d.missing);}catch{wf.docs=[];}if(!wf.doc&&wf.docs.length)wf.doc=wf.docs[0].id;if(!wf.folder)wf.folder=wfDefaultFolder(wf.docs.find(d=>d.id===wf.doc));}
// The exam folder a document most likely belongs to (desmou.workflow.package.default_folder).
function wfDefaultFolder(d){
    if(!d)return '';
    if(d.statement?.path&&d.statement.path.includes('/'))return d.statement.path.slice(0,d.statement.path.lastIndexOf('/'));
    if(d.course_id&&d.year&&/^[0-9]{4}$/.test(d.year)&&d.period&&typeof orgCourseKey==='function'&&data){
        const known=(data.folders||[]).find(f=>f.course_id===d.course_id&&String(f.year)===d.year&&(f.period===d.period||f.raw_period===d.period));
        if(known)return known.path;
        const period=typeof ORG_PERIOD_RAW==='object'&&Object.hasOwn(ORG_PERIOD_RAW,d.period)?ORG_PERIOD_RAW[d.period]:d.period;
        return orgCourseKey(d.course_id,data).key+'/'+d.year+'/'+period;
    }
    return '';
}
function wfField(label,input){const l=node('label');l.className='wf-field';l.append(node('span',label),input);return l;}
function wfInput(value,max,onInput,type='text'){const i=node('input');i.type=type;i.maxLength=max;i.value=value||'';i.oninput=()=>onInput(i.value);return i;}
function wfSelect(options,value,onChange){const s=node('select');for(const [v,t] of options){const o=node('option',t);o.value=v;o.selected=v===value;s.append(o);}s.onchange=()=>onChange(s.value);return s;}
function wfOpen(what,number){return wfRun(async()=>{await wfApi('/api/github/open',number?{what,number}:{what});});}
async function wfCopy(text){
    try{await navigator.clipboard.writeText(text);wf.message=wfw('copied');}
    catch{wf.message=wfw('copyFailed');}
    wfDraw();
}
async function wfDevicePage(){
    // Only the server chooses the destination. The code never goes in the URL.
    try{await wfApi('/api/github/open',{what:'device'});}
    catch{wf.message=wfw('noBrowser');}
}
async function wfBeginLogin(){
    wf.login=await wfApi('/api/github/login/start');
    if(wf.login?.status!=='waiting')return;
    wfDraw();
    wfPoll();
    await wfDevicePage();
}
function wfRender(panel){
    const root=node('div');root.className='wf-root';root.dataset.wfRoot='1';
    const head=node('div');head.className='planner-head';head.append(node('h2',wfw('title')),node('p',wfw('intro')));root.append(head);
    head.append(studyLibraryButton(panel.ownerDocument));
    const status=node('p',wf.message);status.className='planner-status';status.setAttribute('role','status');status.dataset.wfMessage='1';root.append(status);  // moved under the bar once the status is known
    const s=wf.status;
    if(!s){root.append(node('p',wfw('busy')));panel.replaceChildren(root);return;}
    if(s.demo){
        head.querySelector('p')?.remove();
        const note=plannerCard(root,wfw('account'));note.dataset.wfDemo='1';
        note.append(node('p',wfw('demoOnly')));
        panel.replaceChildren(root);return;
    }
    wfBar(root,s);root.append(status);  // D404: the bar under the title, the status line under it
    // What the person does comes first (send, see what others published, review); the one-time setup (settings, the owner's guide) comes last,
    // except while no sandbox is set, when the settings are the first thing needed.
    wfAccountCard(root,s);if(!s.config.repo)wfSettingsCard(root,s);wfSubmitCard(root,s);wfOutboxCard(root,s);wfPublishedCard(root,s);wfReviewCard(root,s);wfVerifyCard(root);if(s.config.repo)wfSettingsCard(root,s);wfOwnerCard(root,s);
    // While an action runs its buttons are disabled (a click is never dropped silently), and the
    // field being typed in keeps the focus and the caret across the new drawing.
    if(wf.busy)for(const b of root.querySelectorAll('button'))b.disabled=true;
    const fields=e=>[...e.querySelectorAll('input,textarea,select')];
    const active=panel.ownerDocument.activeElement,at=active&&panel.contains(active)?fields(panel).indexOf(active):-1;
    const caret=at>=0&&typeof active.selectionStart==='number'?[active.selectionStart,active.selectionEnd]:null;
    panel.replaceChildren(root);
    if(at>=0){const f=fields(root)[at];if(f){f.focus({preventScroll:true});if(caret&&typeof f.setSelectionRange==='function')try{f.setSelectionRange(...caret);}catch{}}}
}
function wfAccountCard(root,s){
    const card=plannerCard(root,wfw('account'));card.dataset.wfAccount='1';const a=s.account;
    if(a.signed_in){
        card.append(node('p',wfw('signedAs',a.login)+' · '+wfw('method_'+a.method)+' · '+wfw('store_'+a.store)));
        card.append(button(wfw('signOut'),()=>wfRun(async()=>{await wfApi('/api/github/logout');await wfRefreshStatus();})));
        return;
    }
    const l=wf.login;
    if(l&&l.status==='waiting'){
        card.append(node('p',wfw('codeIs')));const code=node('p',l.user_code);code.className='wf-code';code.dataset.wfCode='1';card.append(code);
        if(l.verification_uri==='https://github.com/login/device'){
            const link=node('a',l.verification_uri);
            link.href=l.verification_uri;link.target='_blank';link.rel='noopener noreferrer';link.dataset.wfDevice='1';
            card.append(link,node('p',wfw('deviceHelp')));
        }
        const row=node('div');row.className='wf-actions';row.append(button(wfw('copy'),()=>wfCopy(l.user_code)),
            button(wfw('reopen'),()=>wfRun(wfDevicePage)),
            button(wfw('cancel'),()=>wfRun(async()=>{await wfApi('/api/github/login/cancel');wf.login=null;})));card.append(row,node('p',wfw('waiting')));
    }else{
        if(l&&l.status!=='done')card.append(node('p',wfw('l_'+l.status,wfTr(l.reason||''))));
        const start=button(wfw('signIn'),()=>wfRun(wfBeginLogin));start.dataset.wfSignin='1';start.classList.add('wf-primary');
        start.disabled=!s.config.client_id;card.append(start,node('p',wfw(s.config.client_id?'autoDevice':'needClient')));
    }
    const t=node('details');t.append(node('summary',wfw('withToken')),node('p',wfw('tokenHelp')));
    t.open=!!wf.tokenText;
    const input=wfInput(wf.tokenText,300,x=>{wf.tokenText=x;},'password');input.autocomplete='off';input.setAttribute('aria-label',wfw('token'));
    t.append(button(wfw('makeToken'),()=>wfOpen('token')),wfField(wfw('token'),input),
        button(wfw('saveToken'),()=>wfRun(async()=>{const token=wf.tokenText.trim();wf.tokenText='';await wfApi('/api/github/token',{token});await wfRefreshStatus();})));
    card.append(t);
}
function wfSettingsCard(root,s){
    const card=node('details');card.className='planner-card wf-settings';card.dataset.wfSettings='1';card.open=!s.config.repo||!!wf.settingsDraft||wf.settingsOpen;card.append(node('summary',wfw('settings')));root.append(card);
    card.addEventListener('toggle',()=>{wf.settingsOpen=card.open;});
    const v=wf.settingsDraft||(wf.settingsDraft=null,{...s.config});const edit=()=>{wf.settingsDraft=v;};
    card.append(wfField(wfw('repo'),wfInput(v.repo,141,x=>{v.repo=x.trim();edit();})),wfField(wfw('client'),wfInput(v.client_id,60,x=>{v.client_id=x.trim();edit();})),
        wfField(wfw('appName'),wfInput(v.app||'',63,x=>{v.app=x.trim().toLowerCase();edit();})),
        wfField(wfw('window'),wfSelect([['browser',wfw('w_browser')],['app',wfw('w_app')]],v.window,x=>{v.window=x;edit();})));
    const keep=node('input');keep.type='checkbox';keep.checked=v.keep_signin;keep.onchange=()=>{v.keep_signin=keep.checked;edit();};
    const kl=node('label');kl.append(keep,node('span',' '+wfw('keep')));card.append(kl);
    card.append(button(wfw('save'),()=>wfRun(async()=>{await wfApi('/api/github/config',{value:v,expected:s.revision});
        if(v.repo!==s.config.repo)wfResetBoard();
        wf.settingsDraft=null;wf.published=null;wf.pubAuto=false;wf.pubError='';wf.pulls=null;wf.pullsAuto=false;wf.pullsError='';await wfRefreshStatus();wf.message=wfw('saved');})));
}
function wfWarning(w){const i=w.indexOf(':');return i<0?wfw('w_'+w):wfw('w_'+w.slice(0,i),w.slice(i+1));}
function wfSubmitCard(root,s){
    const card=plannerCard(root,wfw('submit'));card.dataset.wfSubmitCard='1';
    if(wf.docs===null){wfLoadDocs().then(wfDraw);card.append(node('p',wfw('busy')));return;}
    if(!wf.docs.length){card.append(node('p',wfw('noDocs')));return;}
    const doc=wf.docs.find(d=>d.id===wf.doc)||wf.docs[0];wf.doc=doc.id;
    const licenses=['CC-BY-SA-4.0','CC-BY-4.0','CC0-1.0'];if(!wf.license)wf.license=(typeof settingsValue==='object'&&settingsValue?.contribution?.license)||'CC-BY-SA-4.0';
    const reset=()=>{wf.preview=null;wf.consent=false;};
    card.append(wfField(wfw('document'),wfSelect(wf.docs.map(d=>[d.id,d.title]),doc.id,x=>{wf.doc=x;wf.folder=wfDefaultFolder(wf.docs.find(d=>d.id===x));wf.update=null;reset();wfDraw();})));
    const folder=wfInput(wf.folder,600,x=>{wf.folder=x.trim();reset();});folder.placeholder=wfw('folderHint');folder.dataset.wfFolder='1';card.append(wfField(wfw('folder'),folder));
    card.append(wfField(wfw('license'),wfSelect(licenses.map(x=>[x,x]),wf.license,x=>{wf.license=x;reset();wfDraw();})));
    const file=node('input');file.type='file';file.accept='application/pdf,.pdf';file.hidden=true;file.dataset.wfPdfInput='1';
    file.onchange=()=>{const f=file.files[0];file.value='';if(!f)return;wfRun(async()=>{const r=await fetch('/api/workflow/pdf',{method:'POST',headers:{'X-DesMou-Session':session,'Content-Type':'application/pdf','X-DesMou-Doc':doc.id},body:f,cache:'no-store',credentials:'omit'});if(!r.ok){let v=null;try{v=await r.json();}catch{}throw Error(v?.error||'HTTP '+r.status);}reset();await wfPreview();});};
    const actions=node('div');actions.className='wf-actions';
    const pv=button(wfw('preview'),()=>wfRun(wfPreview));pv.dataset.wfPreview='1';if(!wf.preview)pv.classList.add('wf-primary');
    const markdown=doc.format==='markdown';
    actions.append(button(wfw(markdown?'chooseOptionalPdf':'choosePdf'),()=>file.click()));
    if(markdown&&wf.preview?.pdf==='chosen')actions.append(button(wfw('removePdf'),()=>wfRun(async()=>{
        await wfApi('/api/workflow/pdf/remove',{doc:doc.id});reset();await wfPreview();
    })));
    actions.append(pv,file);card.append(actions);
    const p=wf.preview;if(!p)return;
    if(!p.ok){const box=node('div');box.className='wf-problems';box.append(node('strong',wfw('problems')));const ul=node('ul');for(const x of p.problems)ul.append(node('li',wfTr(x)));box.append(ul);card.append(box);return;}
    card.append(node('p',wfw('pdf')+': '+wfw('pdf_'+p.pdf)));
    if(p.warnings.length){const box=node('div');box.className='wf-warnings';box.dataset.wfWarnings='1';box.append(node('strong',wfw('warnings')));const ul=node('ul');for(const w of p.warnings)ul.append(node('li',wfWarning(w)));box.append(ul);card.append(box);}
    card.append(node('p',wfw('willSend',p.total)));
    const table=node('table');table.className='wf-files';table.dataset.wfFiles='1';
    for(const f of p.files){const tr=node('tr');tr.append(node('td',f.path),node('td',String(f.size)),node('td',f.sha256.slice(0,12)));table.append(tr);}card.append(table);
    const c=node('input');c.type='checkbox';c.checked=wf.consent;c.dataset.wfConsent='1';c.onchange=()=>{wf.consent=c.checked;wfDraw();};
    const cl=node('label');cl.className='wf-consent';cl.append(c,node('span',' '+wfw('consent',p.license)));card.append(cl);
    const prep=button(wfw('prepare'),()=>wfRun(async()=>{const body={doc:doc.id,folder:wf.folder,license:p.license,fingerprint:p.fingerprint};if(wf.update)body.id=wf.update;await wfApi('/api/workflow/prepare',body);wf.preview=null;wf.consent=false;wf.update=null;await wfLoadOutbox();}));
    prep.disabled=!wf.consent||!s.config.repo;prep.dataset.wfPrepare='1';prep.classList.add('wf-primary');card.append(prep);
}
async function wfPreview(){if(typeof docsFlushAll==='function')await docsFlushAll();wf.preview=await wfApi('/api/workflow/preview',{doc:wf.doc,folder:wf.folder,license:wf.license});}
// D387 (slice G1): without a role the solution goes through the person's own fork. The route is asked with reads only, and
// while a step is still theirs the question is asked again every few seconds, so the steps tick themselves.
async function wfLoadRoute(){
    clearTimeout(wf.routeTimer);
    try{wf.route=await wfApi('/api/workflow/route');}catch(e){wf.route={route:'error',error:wfTr(e.message)};}
    if(wf.route?.route==='fork'&&wf.route.step)wf.routeTimer=setTimeout(()=>{if([...wfPanels].some(p=>p.isConnected))wfLoadRoute().then(wfDraw);},4000);
}
function wfRouteBox(card,s){
    if(!s.account.signed_in||!s.config.repo||!wf.outbox?.some(i=>i.state==='prepared'))return;
    if(wf.route===undefined){wf.route=null;wfLoadRoute().then(wfDraw);}
    const r=wf.route;if(!r||r.route==='direct')return;
    const box=node('section');box.className='wf-route';box.dataset.wfRoute=r.route==='error'?'error':(r.step||'ready');card.append(box);
    if(r.route==='error'){box.append(node('p',r.error));return;}
    box.append(node('h4',wfw('routeTitle')),node('p',wfw('routeWhy')));
    const list=node('ol');list.className='wf-steps';
    const step=(n,done,title,hint,action)=>{const li=node('li');li.className='wf-step'+(done?' wf-done':'');li.dataset.wfRouteStep=String(n);li.dataset.done=done?'1':'';
        const t=node('strong',(done?'✓ ':'○ ')+title);li.append(t,node('p',hint));if(action&&!done)li.append(action);list.append(li);};
    const fork=button(wfw('rs1b'),()=>wfOpen('fork'));fork.dataset.wfOpenFork='1';
    const install=button(wfw('rs2b'),()=>wfOpen('install'));install.dataset.wfOpenInstall='1';install.disabled=!r.fork||!r.app;
    step(1,!!r.fork,wfw('rs1'),wfw('rs1h'),fork);
    step(2,!!r.fork&&!r.step,wfw('rs2'),r.app?wfw('rs2h'):wfw('noAppName'),install);
    step(3,false,wfw('rs3'),r.step?'':wfw('routeReady',r.fork),null);
    box.append(list,button(wfw('checkAgain'),()=>wfRun(async()=>{await wfLoadRoute();})));
}
async function wfLoadOutbox(){wf.outbox=(await wfApi('/api/workflow/outbox')).items;}
function wfOutboxCard(root,s){
    const card=plannerCard(root,wfw('outbox'));card.dataset.wfOutbox='1';
    if(wf.outbox===null){wfLoadOutbox().then(wfDraw,()=>{});return;}
    if(!wf.outbox.length){card.append(node('p',wfw('empty')));return;}
    wfRouteBox(card,s);
    for(const item of wf.outbox){
        const row=node('div');row.className='wf-row';row.dataset.wfItem=item.id;
        row.append(node('strong',item.doc_title||item.title),node('span',' · '+item.folder+' · '+(item.state==='sent'||item.pull?wfw('s_sent',item.pull.number):wfw('s_prepared'))+(item.pull?.fork?' · '+wfw('viaFork',item.pull.fork):'')));
        const actions=node('div');actions.className='wf-actions';
        if(item.state==='prepared'){const b=button(item.pull?wfw('sendUpdate'):wfw('send'),()=>wfRun(async()=>{let r;
            try{r=await wfApi('/api/workflow/send',{id:item.id,fingerprint:item.fingerprint});}
            catch(e){if(e.details?.step){await wfLoadRoute();wf.message=wfTr(e.message);return;}throw e;}  // a step that is the person's: the box above shows it
            wf.route=undefined;await wfLoadOutbox();await wfShow(r.pull.number);}));b.dataset.wfSend='1';b.disabled=!s.account.signed_in;actions.append(b);}
        if(item.pull){actions.append(button(wfw('status'),()=>wfRun(()=>wfShow(item.pull.number))),button(wfw('openPr'),()=>wfOpen('pull',item.pull.number)));
            if(item.state==='sent')actions.append(button(wfw('newVersion'),()=>{wf.doc=item.doc_id;wf.folder=item.folder;wf.update=item.id;wf.preview=null;wfDraw();}));}
        actions.append(button(wfw('discard'),()=>wfRun(async()=>{await wfApi('/api/workflow/discard',{id:item.id});await wfLoadOutbox();})));
        row.append(actions);card.append(row);
    }
}
// USER 08/12/2026 (D401): what other people have published, from GitHub's tree of the sandbox (no sign-in). A solution opens in
// the PDF viewer through the backend's bounded public cache; the page never talks to GitHub.
async function wfLoadPublished(){wf.published=await wfApi('/api/workflow/published');wf.rate=wf.published.rate||wf.rate;wf.pubError='';}
// A refusal is said in the card itself (GitHub's rate limit with the time it ends), not only in the view's status line.
async function wfReloadPublished(){try{await wfLoadPublished();wf.pubLimited=false;}catch(e){const rate=wfRateText(e.message);wf.pubLimited=!!rate;wf.pubError=rate||wfw('pubError',wfTr(e.message));if(e.status===429)await wfRefreshRate();}}
const wfNorm=t=>String(t).normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase();
function wfCourseTitle(folder){const [semester,course]=folder.split('/');return semester.replace(/_/g,' ')+' · '+(course||'').replace(/_/g,' ');}
const WF_MD_MAX=1048576; // desmou.workflow.package.MAX_MARKDOWN
function wfRepresentations(solution){return solution.markdown?[solution.markdown,solution]:[solution];}
function wfProblemLabel(item,label){return item.problem?label+' · '+wfw('pubProblem',item.problem):label;}
async function wfReadFile(doc,route,request){
    const ref=await wfApi(route,request);
    if(ref.format==='markdown')wfMarkdownReader(doc,ref,route,request);
    else workspaceOpen('document',ref);
}
function wfOpenFile(item,doc,number){
    const route=number?'/api/workflow/board/open':'/api/workflow/published/open';
    const request={path:item.path};
    if(number)request.number=number;
    if(item.format==='markdown'||(!number&&item.sha))request.sha=item.sha;
    return wfReadFile(doc,route,request);
}
function wfMarkdownReader(doc,ref,route,request){
    const dialog=doc.createElement('dialog');dialog.className='wf-reader';dialog.setAttribute('aria-label',ref.name);dialog.dataset.wfMarkdown='1';
    const head=node('header'),body=node('article'),close=button(wfw('readerClose'),()=>dialog.close());
    close.autofocus=true;head.append(node('h2',ref.name),close);
    body.className='md-preview';body.append(mdRender(ref.text,doc));
    const reading=new AbortController(),urls=new Map();
    dialog.addEventListener('close',()=>{
        reading.abort();for(const url of urls.values())URL.revokeObjectURL(url);dialog.remove();
    },{once:true});
    dialog.append(head,body);doc.body.append(dialog);dialog.showModal();
    mdMath(body);
    wfMarkdownFigures(body,ref.figures,route,request,reading.signal,urls);
}
async function wfMarkdownFigures(body,figures,route,request,signal,urls){
    for(const span of body.querySelectorAll('[data-figure]')){
        if(signal.aborted)return;
        const figure=span.dataset.figure;
        if(!Object.hasOwn(figures,figure))continue;
        try{
            let url=urls.get(figure);
            if(!url){
                const response=await fetch(route,{method:'POST',signal,cache:'no-store',credentials:'omit',
                    headers:{'X-DesMou-Session':session,'Content-Type':'application/json'},
                    body:JSON.stringify({...request,figure,sha:figures[figure]})});
                if(!response.ok)throw Error('figure');
                const image=await response.blob();
                if(signal.aborted)return;
                url=URL.createObjectURL(image);urls.set(figure,url);
            }
            const img=body.ownerDocument.createElement('img');img.className='md-figure';img.alt=span.textContent;img.src=url;span.replaceWith(img);
        }catch{span.classList.add('md-missing');}
    }
}
// D404: a small round letter in one of six soft colours chosen by the text (a course, an author): the feed's avatars, without a profile.
const WF_AV=6;
function wfHue(text){let h=0;for(const c of String(text))h=(Math.imul(h,31)+c.codePointAt(0))>>>0;return h%WF_AV;}
function wfAvatar(text,extra){const a=node('span',(String(text).trim()[0]||'?').toLocaleUpperCase(lang==='el'?'el':'en'));a.className='wf-av wf-av-'+wfHue(text)+(extra?' '+extra:'');a.setAttribute('aria-hidden','true');return a;}
function wfSize(bytes){const loc=lang==='el'?'el-GR':'en-GB';return bytes>=1048576?wfw('sizeMB',(bytes/1048576).toLocaleString(loc,{maximumFractionDigits:1})):wfw('sizeKB',Math.max(1,Math.round(bytes/1024)).toLocaleString(loc));}
function wfPubFile(item,label,kind,max){
    const markdown=item.format==='markdown';
    if(markdown)max=WF_MD_MAX;
    const big=item.size>max;
    const b=button(label,big?()=>wfRun(async()=>{await wfApi('/api/github/open',{what:'file',path:item.path});}):e=>{const doc=e.currentTarget.ownerDocument;return wfRun(()=>wfOpenFile(item,doc));});
    b.className='wf-file wf-file-'+kind+(big?' wf-file-big':'');b.dataset.wfOpenPublished=item.path;if(big)b.dataset.wfBig='1';
    const size=node('small',big?wfw('pubBig',Math.round(max/1048576)):wfSize(item.size));b.append(' ',size);
    b.title=big?wfw('pubBig',Math.round(max/1048576)):(item.sources?wfw('pubSources',item.sources)+' · ':'')+wfw(markdown?'openMarkdown':'openTitle');
    return b;
}
function wfPublishedCard(root,s){
    const card=plannerCard(root,wfw('published'));card.dataset.wfPublished='1';card.classList.add('wf-pub-card');
    if(!s.config.repo)return;
    card.append(node('p',wfw('pubHint')));
    const filter=wfInput(wf.pubFilter,60,x=>{wf.pubFilter=x;wf.pubLimit=60;wfDraw();},'search');filter.placeholder=wfw('pubFilter');filter.setAttribute('aria-label',wfw('pubFilter'));filter.dataset.wfPubFilter='1';
    const search=node('label');search.className='wf-search';search.append(filter);wfIco(search,'search');
    const refresh=wfIco(button(wfw('refresh'),()=>wfRun(wfReloadPublished)),'refresh');refresh.className='wf-refresh';refresh.dataset.wfPubRefresh='1';
    const bar=node('div');bar.className='wf-actions wf-pub-bar';bar.append(search,refresh);card.append(bar);
    if(wf.published===null&&!wf.pubAuto){wf.pubAuto=true;wfReloadPublished().then(wfDraw);}
    if(wf.pubError){const n=node('div');n.className='wf-notice';n.dataset.wfPubError='1';n.append(node('span',wf.pubError));
        // GitHub's limit without a sign-in: the way on is to sign in (5,000 an hour), one click away.
        if(wf.pubLimited&&!s.account.signed_in){const go=button(wfw('signIn'),wfJump('[data-wf-account]'));go.className='wf-notice-act';n.append(go);}
        card.append(n);}
    const p=wf.published;
    if(!p){if(!wf.pubError){const sk=node('div');sk.className='wf-skeleton';sk.setAttribute('aria-hidden','true');for(let i=0;i<3;i++)sk.append(node('span'));
        const l=node('p',wfw('pubLoading'));l.className='wf-muted';card.append(l,sk);}return;}
    if(p.truncated){const n=node('p',wfw('pubTruncated'));n.className='wf-notice';card.append(n);}
    if(!p.exams.length){const e=node('div');e.className='wf-empty';e.append(node('strong',wfw('pubNone')),node('span',wfw('pubNoneHint')));card.append(e);return;}
    const q=wfNorm(wf.pubFilter).trim();
    const shown=p.exams.filter(e=>!q||wfNorm(wfCourseTitle(e.folder)+' '+e.year+' '+e.period).includes(q));
    const count=node('p',wfw('pubCount',shown.reduce((n,e)=>n+e.solutions.length,0),shown.length));count.className='wf-count';card.append(count);
    if(!shown.length){const e=node('div');e.className='wf-empty';e.append(node('strong',wfw('pubNoMatch')));card.append(e);return;}
    const max=p.max_pdf||10485760,visible=shown.slice(0,wf.pubLimit);
    let course=null,grid=null;
    for(const e of visible){
        const title=wfCourseTitle(e.folder);
        if(title!==course){
            course=title;const name=e.course.replace(/_/g,' '),n=visible.filter(x=>wfCourseTitle(x.folder)===title).reduce((k,x)=>k+x.solutions.length,0);
            const group=node('section');group.className='wf-pub-group';group.dataset.wfCourse=e.semester+'/'+e.course;
            const head=node('div');head.className='wf-pub-ghead';
            const names=node('div');names.className='wf-pub-names';names.append(node('small',e.semester.replace(/_/g,' ')),node('h4',name));  // the title last: no fold arrow (web/docking.js foldEnhance)
            const pill=node('span',n===1?wfw('pubOne'):wfw('pubMany',n));pill.className='wf-pill';
            head.append(wfAvatar(name),names,pill);grid=node('div');grid.className='wf-pub-grid';group.append(head,grid);card.append(group);
        }
        const tile=node('article');tile.className='wf-pub';tile.dataset.wfExam=e.folder;
        const when=node('div');when.className='wf-pub-when';const period=node('span',e.period.replace(/_/g,' '));period.className='wf-pill';when.append(node('strong',e.year),period);
        const files=node('div');files.className='wf-pub-files';
        if(e.statement)files.append(wfPubFile(e.statement,wfw('pubStatement'),'statement',max));
        for(const solution of e.solutions){
            for(const rep of wfRepresentations(solution)){
                const label=wfProblemLabel(rep,rep.format==='markdown'?'Markdown':wfw('pubSolution'));
                files.append(wfPubFile(rep,label,'solution',max));
                if(rep.format==='markdown'&&rep.size<=WF_MD_MAX)files.append(studyButton(rep,e));
            }
        }
        if(!e.solutions.length){const only=node('span',wfw('pubStatementOnly'));only.className='wf-muted';files.append(only);}
        const gh=button(wfw('pubOnGitHub'),()=>wfRun(async()=>{await wfApi('/api/github/open',{what:'folder',path:e.folder});}));gh.className='wf-link';gh.title=wfw('onGitHubTitle');wfIco(gh,'external');
        tile.append(when,files,gh);grid.append(tile);
    }
    if(shown.length>wf.pubLimit){const more=button(wfw('pubMore'),()=>{wf.pubLimit+=60;wfDraw();});more.className='wf-more';more.dataset.wfPubMore='1';card.append(more);}
}
// D404: the bar under the title: the sandbox, who is signed in, what GitHub still allows, and the view's sections (one click to each card).
async function wfRefreshRate(){try{const s=await wfApi('/api/github/status');wf.rate=s.rate||wf.rate;if(wf.status)wf.status.rate=s.rate;}catch{}}
function wfJump(selector,open){return e=>{const target=e.currentTarget.closest('.wf-root')?.querySelector(selector);if(!target)return;
    if(open&&target.tagName==='DETAILS'){target.open=true;wf.settingsOpen=true;}
    target.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'});};}
function wfBar(root,s){
    const bar=node('div');bar.className='wf-bar';bar.dataset.wfBar='1';
    const chips=node('div');chips.className='wf-chips';
    if(s.config.repo){const repo=wfIco(button(s.config.repo,()=>wfOpen('repo')),'branch');repo.className='wf-chip wf-chip-repo';repo.title=wfw('repoChip');chips.append(repo);}
    const a=s.account,who=button(a.signed_in?'@'+a.login:wfw('signedOutChip'),wfJump('[data-wf-account]'));who.className='wf-chip wf-chip-who'+(a.signed_in?' wf-on':'');who.dataset.wfWho=a.signed_in?a.login:'';chips.append(who);
    const r=wf.rate||s.rate;
    if(r&&typeof r.remaining==='number'&&typeof r.limit==='number'){
        const c=node('span',wfw(r.signed_in?'rateChipUser':'rateChip',r.remaining.toLocaleString(lang==='el'?'el-GR':'en-GB'),r.limit.toLocaleString(lang==='el'?'el-GR':'en-GB')));
        c.className='wf-chip wf-chip-rate'+(r.remaining===0?' wf-empty-rate':r.remaining*6<=r.limit?' wf-low':'');c.dataset.wfRate=String(r.remaining);c.title='↻ '+wfClock(r.reset);chips.append(c);
    }
    const nav=node('nav');nav.className='wf-nav';nav.setAttribute('aria-label',wfw('navLabel'));
    for(const [k,sel] of [['navSubmit','[data-wf-submit-card]'],['navMine','[data-wf-outbox]'],['navPublished','[data-wf-published]'],['navReview','[data-wf-review]'],['navSettings','[data-wf-settings]']]){
        const b=button(wfw(k),wfJump(sel,k==='navSettings'));b.className='wf-navpill';b.dataset.wfNav=k;nav.append(b);}
    bar.append(chips,nav);root.append(bar);
}
async function wfShow(number){wfSetDetail(await wfApi('/api/workflow/pull',{number}));wf.post=null;}
// The list row of a pull request follows its detail (one source: GitHub's records just read).
function wfSetDetail(d){wf.detail=d;const row=wf.pulls?.find(x=>x.pull.number===d.pull.number);if(row){row.pull=d.pull;row.evaluation=d.evaluation;}}
// A submission of a person without a role has its head in their fork: said where it is read from.
function wfFromFork(pull,s){return pull.head_repo&&s.config.repo&&pull.head_repo.toLowerCase()!==s.config.repo.toLowerCase()?' · '+wfw('viaFork',pull.head_repo):'';}
function wfStateChip(e){const c=node('span',wfw('st_'+e.state));c.className='wf-state wf-'+e.state.toLowerCase();return c;}
function wfSummary(e){
    const out=[wfw('reviewers',e.reviewers.length,e.required_reviews)+(e.reviewers.length?' ('+e.reviewers.map(x=>'@'+x).join(', ')+')':''),wfw('coordinator')+': '+(e.coordinator?'@'+e.coordinator+' '+wfw('ok'):wfw('missing'))];
    if(e.stale.length)out.push(wfw('stale',e.stale.map(x=>'@'+x.login).join(', ')));
    if(e.blocking.length)out.push(wfw('blocking',e.blocking.map(x=>'@'+x.login).join(', ')));
    if(e.objections?.length)out.push(wfw('objections',e.objections.map(x=>'@'+x.login).join(', ')));
    return out.join(' · ');
}
function wfReviewCard(root,s){
    const card=plannerCard(root,wfw('review'));card.dataset.wfReview='1';
    if(!s.config.repo)return;
    card.append(node('p',wfw('pullsHint')));
    // Reading needs no sign-in: the list is loaded once when the view opens, and again when the person asks.
    if(wf.pulls===null&&!wf.pullsAuto){wf.pullsAuto=true;wfApi('/api/workflow/pulls').then(r=>{wf.pulls=r.items;wf.rate=r.rate||wf.rate;wf.pullsError='';wfDraw();},async e=>{wf.pullsError=wfw('failed',wfTr(e.message));if(e.status===429)await wfRefreshRate();wfDraw();});}
    const refresh=wfIco(button(wfw('refresh'),()=>wfRun(async()=>{try{const r=await wfApi('/api/workflow/pulls');wf.pulls=r.items;wf.rate=r.rate||wf.rate;wf.pullsError='';}catch(e){if(e.status===429)await wfRefreshRate();throw e;}})),'refresh');
    refresh.className='wf-refresh';card.append(refresh);
    if(wf.pullsError){const n=node('p',wf.pullsError);n.className='wf-notice';card.append(n);}
    const myLogin=(s.account.login||'').toLowerCase();
    if(wf.pulls){if(!wf.pulls.length)card.append(node('p',wfw('noPulls')));
        for(const it of wf.pulls){const row=node('div');row.className='wf-row';row.dataset.wfPull=String(it.pull.number);
            const mine=!!myLogin&&it.pull.author.toLowerCase()===myLogin;if(mine){row.classList.add('wf-mine');row.dataset.wfMine='1';}
            const body=node('div');body.className='wf-pull-body';const top=node('div');top.className='wf-pull-top';top.append(node('strong','#'+it.pull.number+' '+it.pull.title),wfStateChip(it.evaluation));
            if(mine){const m=node('span',wfw('mine'));m.className='wf-pill wf-pill-mine';top.append(m);}
            body.append(top,node('small','@'+it.pull.author+' · '+wfSummary(it.evaluation)+wfFromFork(it.pull,s)));
            row.classList.add('wf-pull');row.append(wfAvatar(it.pull.author),body,button(wfw('open'),()=>wfRun(()=>wfShow(it.pull.number))));card.append(row);}}
    const d=wf.detail;if(!d)return;
    const box=node('section');box.className='wf-detail';box.dataset.wfDetail=String(d.pull.number);
    box.append(node('h4','#'+d.pull.number+' '+d.pull.title),wfStateChip(d.evaluation),node('p',wfSummary(d.evaluation)+wfFromFork(d.pull,s)),
        node('p',wfw('myRoles',(d.my_roles.length?d.my_roles:['none']).map(r=>wfw('r_'+r)).join(', '))));
    const top=node('div');top.className='wf-actions';top.append(button(wfw('openPr'),()=>wfOpen('pull',d.pull.number)),button(wfw('refresh'),()=>wfRun(()=>wfShow(d.pull.number))),
        button(wfw('qr'),()=>wfRun(async()=>{wf.qr=wf.qr?.number===d.pull.number?null:{number:d.pull.number,...await wfApi('/api/workflow/qr',{number:d.pull.number})};})));
    for(const markdown of d.markdowns||[]){
        const request={number:d.pull.number,head:d.pull.head,path:markdown.path,sha:markdown.sha};
        const read=button(wfProblemLabel(markdown,'Markdown'),e=>{
            const doc=e.currentTarget.ownerDocument;
            return wfRun(()=>wfReadFile(doc,'/api/workflow/pull/open',request));
        });
        read.dataset.wfReviewMarkdown=markdown.path;
        read.title=wfw('openMarkdown');top.append(read);
    }
    box.append(top);
    if(wf.qr?.number===d.pull.number){const q=node('figure');q.className='wf-qr';q.dataset.wfQr='1';q.append(wfQrCanvas(wf.qr.rows),node('figcaption',wfw('qrHint')+' '+wf.qr.url));box.append(q);}
    const files=node('details');files.append(node('summary',wfw('files')+' ('+d.files.length+')'));const fl=node('ul');for(const f of d.files)fl.append(node('li',f.status+' · '+f.path));files.append(fl);box.append(files);
    const rv=node('details');rv.append(node('summary',wfw('reviewsTitle')+' ('+d.reviews.length+')'));const rl=node('ul');for(const r of d.reviews)rl.append(node('li','@'+r.user+' · '+r.state+' · '+(r.commit_id||'').slice(0,7)+(r.commit_id===d.pull.head?'':' (old)')+(r.body?' · '+r.body.slice(0,200):'')));rv.append(rl);box.append(rv);
    const me=s.account.login,author=d.pull.author;
    if(d.pull.state==='open'&&s.account.signed_in&&me&&me.toLowerCase()!==author.toLowerCase()&&(d.my_roles.includes('reviewers')||d.my_roles.includes('coordinators'))){
        const text=node('textarea');text.rows=3;text.maxLength=20000;text.value=wf.reviewText;text.setAttribute('aria-label',wfw('reviewText'));text.placeholder=wfw('reviewText');text.oninput=()=>{wf.reviewText=text.value;};
        const go=ev=>wfRun(async()=>{wfSetDetail(await wfApi('/api/workflow/review',{number:d.pull.number,event:ev,body:wf.reviewText,head:d.pull.head}));wf.reviewText='';});
        const row=node('div');row.className='wf-actions';const ap=button(wfw('approve'),()=>go('APPROVE'));ap.dataset.wfApprove='1';
        row.append(ap,button(wfw('requestChanges'),()=>go('REQUEST_CHANGES')),button(wfw('comment'),()=>go('COMMENT')));box.append(text,row);
    }
    if(d.my_roles.includes('coordinators')&&d.pull.state==='open'&&d.evaluation.ready){const m=button(wfw('merge'),()=>wfRun(async()=>{wfSetDetail(await wfApi('/api/workflow/merge',{number:d.pull.number,head:d.pull.head}));}));m.dataset.wfMerge='1';const row=node('div');row.className='wf-actions';row.append(m);box.append(row);}
    if(d.key){
        const k=node('div');k.className='wf-key';k.dataset.wfKey=d.key.key;k.append(node('strong',wfw('keyTitle')),node('code',d.key.line),button(wfw('copy'),()=>wfCopy(d.key.line)));box.append(k);
        const f=node('div');f.className='wf-actions';const mk=button(wfw('makePost'),()=>wfRun(async()=>{wf.post=await wfApi('/api/workflow/forum',{number:d.pull.number,reveal:false});}));mk.dataset.wfMakePost='1';f.append(mk);box.append(f);
        if(wf.post){const p=node('div');p.className='wf-post';p.dataset.wfPost='1';const pre=node('pre',wf.post.text);p.append(node('strong',wfw('forum')),pre,node('p',wfw(wf.post.pdf_name?'postHint':'postMarkdownHint')));
            const pa=node('div');pa.className='wf-actions';pa.append(button(wfw('copy')+' (text)',()=>wfCopy(wf.post.text)),button(wfw('copy')+' (BBCode)',()=>wfCopy(wf.post.bbcode)),
                button(wfw('openFolder'),()=>wfRun(async()=>{await wfApi('/api/workflow/forum',{number:d.pull.number,reveal:true});})));
            if(typeof forumOpen==='function'&&typeof settingsValue==='object'&&settingsValue?.forum?.url)pa.append(button(wfw('openForum'),()=>forumOpen(settingsValue.forum.url)));
            p.append(pa);box.append(p);}
    }
    card.append(box);
}
// The QR modules (rows of '1'/'0' from the backend) on a canvas, with the quiet zone of four.
function wfQrCanvas(rows){
    const n=rows.length,scale=6,quiet=4,c=node('canvas');c.width=c.height=(n+2*quiet)*scale;c.setAttribute('role','img');c.setAttribute('aria-label',wfw('qr'));
    const g=c.getContext('2d');if(!g)return c;g.fillStyle='#fff';g.fillRect(0,0,c.width,c.height);g.fillStyle='#000';
    rows.forEach((row,y)=>{for(let x=0;x<n;x++)if(row[x]==='1')g.fillRect((x+quiet)*scale,(y+quiet)*scale,scale,scale);});
    return c;
}
function wfVerifyCard(root){
    const card=plannerCard(root,wfw('verify'));card.dataset.wfVerify='1';card.append(node('p',wfw('verifyHint')));
    const t=node('textarea');t.rows=3;t.maxLength=2000;t.value=wf.verifyText;t.oninput=()=>{wf.verifyText=t.value;};t.setAttribute('aria-label',wfw('verify'));card.append(t);
    const go=button(wfw('check'),()=>wfRun(async()=>{wf.verify=await wfApi('/api/workflow/verify',{text:wf.verifyText});}));go.dataset.wfCheck='1';card.append(go);
    const v=wf.verify;if(v){const r=node('p',(v.valid?wfw('valid',wfTr(v.reason)):wfw('invalid',wfTr(v.reason)))+(v.checks?.length?' · '+v.checks.map(wfTr).join(' · '):''));r.className=v.valid?'wf-valid':'wf-invalid';r.dataset.wfVerdict=v.valid?'valid':'invalid';card.append(r);}
}
function wfOwnerCard(root,s){
    // The owner's setup guide, step by step (DESMOU_SANDBOX_SETUP.md, D143): each GitHub page by a fixed kind.
    const card=node('details');card.className='planner-card wf-owner';card.open=!!wf.ownerOpen;card.ontoggle=()=>{wf.ownerOpen=card.open;};card.append(node('summary',wfw('owner')),node('p',wfw('ownerHint')));root.append(card);
    // The maintainer is a person (your username), not the repository's owner, which may be an organization.
    const k=wf.kitForm||(wf.kitForm={maintainer:'',coordinators:'',reviewers:'',solvers:''});if(!k.maintainer&&s.account?.login)k.maintainer=s.account.login;
    const list=x=>x.split(/[\s,;]+/).map(y=>y.replace(/^@/,'')).filter(Boolean);
    const first=node('p');first.append(node('strong',wfw('s0t')+': '),wfw('s0'));card.append(first);
    const ol=node('ol');ol.className='wf-guide';card.append(ol);
    const go=(label,what)=>button(label,()=>wfOpen(what));
    const step=(n,...parts)=>{const li=node('li');li.dataset.wfStep=String(n);li.append(node('strong',wfw('s'+n+'t')),node('p',wfw('s'+n)));
        const acts=parts.filter(p=>p.tagName==='BUTTON');for(const p of parts.filter(p=>p.tagName!=='BUTTON'))li.append(p);
        if(acts.length){const row=node('div');row.className='wf-actions';row.append(...acts);li.append(row);}ol.append(li);};
    step(1,go(wfw('newOrg'),'new-org'));
    step(2,go(wfw('newRepo'),'new-repo'));
    step(3);
    const fields=node('div');fields.append(wfField(wfw('maintainer'),wfInput(k.maintainer,39,x=>{k.maintainer=x.trim();})),wfField(wfw('coordinators'),wfInput(k.coordinators,400,x=>{k.coordinators=x;})),
        wfField(wfw('reviewersIn'),wfInput(k.reviewers,2000,x=>{k.reviewers=x;})),wfField(wfw('solvers'),wfInput(k.solvers,2000,x=>{k.solvers=x;})));
    const roles=()=>({maintainer:k.maintainer,coordinators:list(k.coordinators),reviewers:list(k.reviewers),solvers:list(k.solvers)});
    const result=node('p');result.setAttribute('role','status');result.dataset.wfPanel='1';
    const panelText=panel=>!panel.possible?wfw('panelNone'):panel.hypothetical?wfw('panelOpen'):
        wfw('panelCount')+' · '+panel.possible+' / '+panel.checked;
    let checkId=0;
    fields.addEventListener('input',()=>{checkId++;result.textContent='';});
    const check=button(wfw('panelCheck'),async()=>{
        const id=++checkId;
        result.textContent=wfw('busy');
        try{
            const r=await wfApi('/api/workflow/kit',{...roles(),check:true});
            if(id===checkId&&result.isConnected)result.textContent=panelText(r.panel);
        }catch(e){if(id===checkId&&result.isConnected)result.textContent=wfw('failed',wfTr(e.message));}
    });
    const make=button(wfw('makeKit'),()=>wfRun(async()=>{
        const r=await wfApi('/api/workflow/kit',{...roles(),reveal:true});
        wf.message=wfw('kitDone',r.folder)+' · '+panelText(r.panel);
    }));
    step(4,fields,node('p',wfw('panelHint')),result,check,make,go(wfw('upload'),'upload'));
    step(5,go(wfw('rulesets'),'rulesets'));
    step(6,go(wfw('newApp'),'new-app'),go(wfw('apps'),'apps'),go(wfw('appPersonal'),'new-app-personal'));
    step(7);
    step(8);
    step(9,go(wfw('people'),'people'),go(wfw('access'),'collaborators'));
    step(10,go(wfw('openRepo'),'repo'));
    const after=node('p');after.dataset.wfAfter='1';after.append(node('strong',wfw('afterT')+': '),wfw('after'));card.append(after);
}
// ---------------------------------------------------------------- D407: the solutions repository on the course pages
// USER 09/12/2026 (D406 (a)): «να διαβάζεται το repo και να ενημερώνονται τα μαθήματα με και χωρίς σφραγίδα λύτη ή κάποιο στάδιο,
// σχόλια λύσης», «απλώς να πατά αρχεία». The board (/api/workflow/board) is what the backend last read from GitHub, kept on this
// device: a course page draws it with no call to GitHub, and it is read again once per page load (and on «Ενημέρωση»), where only
// what changed costs calls. Every text in it is somebody else's (titles, logins, comments): it is put on the page as text only.
Object.assign(wfWords.en,{bTitle:'Solutions in the repository',bIntro:'What {n} holds for this course: published solutions with or without a solver’s stamp, and submissions at every stage with the reviews’ comments. No git: press a file to open it.',
    bRead:'Read from GitHub {n}',bNever:'Not read from GitHub yet.',bRefresh:'Update from GitHub',bReading:'Reading the repository…',bFailed:'Not read: {n}',
    bAll:'All',bStampedF:'With a stamp',bUnstampedF:'Without a stamp',bWaitingF:'In review',bFilterLabel:'Show',
    b_stamped:'✓ Stamped',b_published:'Published · no stamp',b_ready:'Approved · awaiting publication',b_changes:'Changes requested',b_review:'In review · {n}/{b}',b_submitted:'Submitted',
    bSolver:'Solver',bReviewers:'Reviewers',bCoordinator:'Coordinator',bKey:'Key',bCopyKey:'Copy the key line',bNoPull:'No approved submission brought this file: it was put in the repository without one, or changed after it.',
    bMergedNoStamp:'Published by #{n} without the approvals of the published version.',bComments:'Comments ({n})',bOld:'on an earlier version',
    c_APPROVED:'approved',c_CHANGES_REQUESTED:'requested changes',c_COMMENTED:'commented',c_DISMISSED:'dismissed',
    bPull:'On GitHub',bPullTitle:'The submission’s pull request on GitHub',bEmpty:'Nothing for this course in the repository yet.',bEmptyHint:'Write a solution («New solution») and press «Publish»: it shows here from its submission on.',
    bNoMatch:'Nothing with this filter.',bPending:'{n} submissions were not read this time (GitHub’s limit). Press «Update» later, or sign in.',bOutdated:'older picture',
    bSignIn:'Sign in to GitHub',bSignHint:'Without a sign-in GitHub allows 60 readings an hour per network; signed in, 5,000.',bNoCatalogue:'No course catalogue here yet: refresh the public sources first, then the solutions find their courses.',
    bChip:'Solutions · {n}',bChipTitle:'{n} published, {b} in review: open the course’s «Solutions»',bTruncated:'GitHub sent only part of the repository’s list: some files may be missing.',
    bCopied:'Copied.',bBig:'over {n} MB: opens on GitHub',bExam:'{n} · {b}'});
Object.assign(wfWords.el,{bTitle:'Λύσεις στο repository',bIntro:'Ό,τι έχει το {n} για αυτό το μάθημα: δημοσιευμένες λύσεις με ή χωρίς σφραγίδα λύτη, και υποβολές σε κάθε στάδιο με τα σχόλια των ελέγχων. Χωρίς git: πάτα ένα αρχείο για να ανοίξει.',
    bRead:'Διαβάστηκε από το GitHub {n}',bNever:'Δεν έχει διαβαστεί ακόμη από το GitHub.',bRefresh:'Ενημέρωση από το GitHub',bReading:'Διαβάζω το repository…',bFailed:'Δεν διαβάστηκε: {n}',
    bAll:'Όλες',bStampedF:'Με σφραγίδα',bUnstampedF:'Χωρίς σφραγίδα',bWaitingF:'Σε έλεγχο',bFilterLabel:'Εμφάνιση',
    b_stamped:'✓ Με σφραγίδα',b_published:'Δημοσιευμένη · χωρίς σφραγίδα',b_ready:'Εγκρίθηκε · περιμένει δημοσίευση',b_changes:'Ζητήθηκαν αλλαγές',b_review:'Υπό έλεγχο · {n}/{b}',b_submitted:'Υποβλήθηκε',
    bSolver:'Λύτης',bReviewers:'Έλεγχος',bCoordinator:'Συντονιστής',bKey:'Κλειδί',bCopyKey:'Αντιγραφή της γραμμής του κλειδιού',bNoPull:'Καμία εγκεκριμένη υποβολή δεν έφερε αυτό το αρχείο: μπήκε στο repository χωρίς υποβολή ή άλλαξε μετά.',
    bMergedNoStamp:'Δημοσιεύτηκε από το #{n} χωρίς τις εγκρίσεις της έκδοσης που δημοσιεύτηκε.',bComments:'Σχόλια ({n})',bOld:'σε παλιότερη έκδοση',
    c_APPROVED:'ενέκρινε',c_CHANGES_REQUESTED:'ζήτησε αλλαγές',c_COMMENTED:'σχόλιο',c_DISMISSED:'αποσύρθηκε',
    bPull:'Στο GitHub',bPullTitle:'Το pull request της υποβολής στο GitHub',bEmpty:'Δεν υπάρχει ακόμη τίποτα για αυτό το μάθημα στο repository.',bEmptyHint:'Γράψε μια λύση («Νέα λύση») και πάτα «Δημοσίευση»: εμφανίζεται εδώ από την υποβολή της.',
    bNoMatch:'Τίποτα με αυτό το φίλτρο.',bPending:'{n} υποβολές δεν διαβάστηκαν αυτή τη φορά (όριο του GitHub). Πάτα «Ενημέρωση» αργότερα ή συνδέσου.',bOutdated:'παλιότερη εικόνα',
    bSignIn:'Σύνδεση στο GitHub',bSignHint:'Χωρίς σύνδεση το GitHub δίνει 60 αναγνώσεις την ώρα ανά δίκτυο· με σύνδεση 5.000.',bNoCatalogue:'Δεν υπάρχει ακόμη κατάλογος μαθημάτων εδώ: ενημέρωσε πρώτα τις δημόσιες πηγές και οι λύσεις θα βρουν τα μαθήματά τους.',
    bChip:'Λύσεις · {n}',bChipTitle:'{n} δημοσιευμένες, {b} σε έλεγχο: άνοιγμα των «Λύσεων» του μαθήματος',bTruncated:'Το GitHub έστειλε μόνο μέρος της λίστας του repository: μπορεί να λείπουν αρχεία.',
    bCopied:'Αντιγράφηκε.',bBig:'πάνω από {n} MB: ανοίγει στο GitHub',bExam:'{n} · {b}'});
Object.assign(wf,{board:null,boardLoading:false,boardAuto:false,boardWant:false,boardError:'',boardFilter:'all',boardMsg:'',boardFocus:null});
const WF_STAGES=['stamped','published','ready','changes','review','submitted'];
const WF_WAITING=new Set(['ready','changes','review','submitted']);
const wfBoardMounts=new Set(),wfBoardCells=new Set();
let wfBoardGeneration=0;
function wfResetBoard(){
    // A previous request may still finish after a repository switch.
    wfBoardGeneration++;
    Object.assign(wf,{board:null,boardLoading:false,boardAuto:false,boardWant:false,
        boardError:'',boardFilter:'all',boardMsg:'',boardFocus:null});
    wfBoardOpen.clear();
    for(const {el} of wfBoardMounts)delete el.dataset.allSaved;
    wfBoardDrawAll();
    if(wfBoardMounts.size||wfBoardCells.size)wfBoardEnsure(false);
}
function wfSavedExams(board){
    const exams=[];
    for(const exam of board?.items||[]){
        const solutions=exam.solutions.filter(row=>row.offline?.saved);
        if(solutions.length)exams.push({...exam,solutions,submissions:[]});
    }
    return exams;
}
function wfSavedLabel(exams){
    const count=exams.reduce((n,e)=>n+e.solutions.length,0);
    return (lang==='el'?'Αποθηκευμένα όλων των μαθημάτων':'Saved across courses')+' · '+count;
}
function wfPublishedOnly(){
    return lang==='el'?'Τοπικός κατάλογος δημοσιεύσεων. Ανανέωσε για να δεις και τις προτάσεις.':
        'Local publications only. Refresh to include proposals.';
}
// The same explicit actions on each published row in either view. No request on render.
function wfCopyMissing(text,row,doc){
    if(!text)return 0;
    const listed=new Set();
    for(const file of wfRepresentations(row)){
        if(file.format!=='markdown')continue;
        const root=file.path.slice(0,file.path.lastIndexOf('/')+1);
        for(const f of file.figures||[])if(f.path.startsWith(root))listed.add(f.path.slice(root.length));
    }
    const missing=new Set();
    for(const img of mdRender(text,doc).querySelectorAll('[data-figure]')){
        if(!listed.has(img.dataset.figure))missing.add(img.dataset.figure);
    }
    return missing.size;
}
function wfCopyControls(repo,row,orphan=null,redraw=null){
    const info=row.offline,el=node('div'),choices=node('div'),notice=node('span');
    const t=(el,en)=>lang==='el'?el:en;
    el.className='wf-copy';el.dataset.copy=row.path;
    notice.setAttribute('role','status');choices.className='wf-copy-actions';
    let busy=false;
    const label=()=>info.saved===info.version?t('Αποθηκευμένο','Saved'):
        info.saved?t('Άλλαξε η έκδοση','Version changed'):t('Διαθέσιμο για λήψη','Available to save');
    function draw(message){
        const same=info.saved===info.version;
        el.dataset.copyState=orphan?'absent':same?'saved':info.saved?'changed':'new';
        const bytes=info.size>=1048576?(info.size/1048576).toFixed(1)+' MiB':Math.ceil(info.size/1024)+' KiB';
        const size=info.count+' '+(info.count===1?t('αρχείο','file'):t('αρχεία','files'))+' · '+bytes;
        const blocked=info.partial?t('Ανανέωσε την πλήρη λίστα','Refresh the complete list'):
            t('Έλεγξε το μέγεθος των αρχείων','Check the file sizes');
        notice.textContent=message||(orphan?row.path:label()+' · '+(info.allowed&&!info.partial?size:blocked));
        choices.replaceChildren();
        const add=(action,name)=>{
            const b=button(name,()=>run(action));
            b.dataset.copyAction=action;
            b.title=action==='save'?t('Λήψη από το GitHub όσων αρχείων λείπουν από τη συσκευή','Download missing published files from GitHub'):name;
            choices.append(b);
        };
        if(!orphan&&info.allowed&&!info.partial){
            if(same)add('check',t('Έλεγχος αντιγράφου','Check copy'));
            add('save',same?t('Επιδιόρθωση','Repair'):info.saved?t('Ενημέρωση αντιγράφου','Update copy'):
                t('Αποθήκευση εκτός σύνδεσης','Save offline'));
        }
        if(info.saved)add('remove',t('Αφαίρεση αντιγράφου','Remove copy'));
    }
    async function run(action){
        if(busy||!el.isConnected)return;
        const doc=el.ownerDocument;
        if(action==='remove'&&!doc.defaultView.confirm(t(
            'Να αφαιρεθεί το επιλεγμένο αντίγραφο; Οι μελέτες και η προσωρινή μνήμη παραμένουν.',
            'Remove the selected copy? Studies and temporary caches will stay on this device.')))return;
        const expected=info.saved,remove=action==='remove';
        const source=row.path.replace(/(?:\/main\.md|\.pdf)$/,'');
        const request={repo,action,path:remove?source:row.path,version:remove?expected:info.version,expected};
        busy=true;
        const focused=choices.contains(doc.activeElement);
        choices.querySelectorAll('button').forEach(b=>b.disabled=true);
        notice.textContent=action==='save'?t('Αποθήκευση αρχείων…','Saving files…'):t('Έλεγχος…','Checking…');
        try{
            const result=await wfApi('/api/workflow/offline',request);
            info.saved=result.saved;
            if(orphan){el.remove();orphan();return;}
            const missing=wfCopyMissing(result.text,row,doc);
            el.classList?.toggle('wf-copy-warning',missing>0);
            draw(remove?t('Το αντίγραφο αφαιρέθηκε.','Copy removed.'):
                missing?t('Λείπουν εικόνες από τη δημοσίευση','Images missing from publication')+' · '+missing:
                t('Επαληθευμένα αρχεία','Verified files')+' · '+result.count+'/'+info.count);
            if(action!=='check'){
                // The user can change course, page or scope while the request runs.
                if(el.isConnected)el.dispatchEvent(new doc.defaultView.Event('copychange',{bubbles:true}));
                else redraw?.();
            }
        }catch(error){
            el.classList?.toggle('wf-copy-warning',true);
            draw(error.status===409?t('Η λίστα ή το αντίγραφο άλλαξε. Άνοιξε ξανά τη λίστα.','The list or copy changed. Reopen the list.'):
                 error.status===507?t('Δεν υπάρχει αρκετός χώρος. Αφαίρεσε ένα αποθηκευμένο αντίγραφο.','Storage full. Remove one saved copy.'):
                 error.status===413?t('Η επιλογή υπερβαίνει τα όρια λήψης.','This selection exceeds the download limits.'):
                 action==='check'?t('Το αντίγραφο είναι ελλιπές. Δοκίμασε επιδιόρθωση.','Copy incomplete. Try Repair.'):
                 wfRateText(error.message)||t('Η ενέργεια απέτυχε. Έλεγξε τα αρχεία και τη σύνδεση.','Action failed. Check files and connection.'));
        }finally{
            busy=false;
            if(focused&&el.isConnected&&doc.activeElement===doc.body)choices.querySelector('button')?.focus({preventScroll:true});
        }
    }
    draw();el.append(notice,choices);
    return el;
}
function wfOrphanCopies(board){
    const rows=Object.entries(board?.orphaned||{});
    if(!rows.length)return [];
    const panel=node('details');
    panel.className='wf-orphans';
    const summary=node('summary');
    function update(){
        const count=Object.keys(board.orphaned).length;
        if(!count)panel.remove();
        summary.textContent=(lang==='el'?'Αντίγραφα εκτός λίστας':'Unlisted copies')+' · '+count;
    }
    update();panel.append(summary);
    for(const [path,saved] of rows){
        const record={path,offline:{saved}};
        panel.append(wfCopyControls(board.repo,record,()=>{delete board.orphaned[path];update();}));
    }
    return [panel];
}
// The items of one course, and the rows of one exam (its published solutions, then its open submissions), approved first (D301).
function wfBoardItems(board,courseId){return(board?.items||[]).filter(i=>i.course_id&&i.course_id===courseId);}
function wfBoardRows(item){
    const rows=[...item.solutions.map(s=>({kind:'solution',stage:s.stage,item:s})),...item.submissions.map(s=>({kind:'submission',stage:s.stage,item:s}))];
    return rows.sort((a,b)=>WF_STAGES.indexOf(a.stage)-WF_STAGES.indexOf(b.stage)||(a.kind===b.kind?0:a.kind==='solution'?-1:1));
}
function wfBoardKeep(row,filter){return filter==='stamped'?row.stage==='stamped':filter==='unstamped'?row.stage==='published':filter==='waiting'?WF_WAITING.has(row.stage):true;}
function wfStageText(row){return row.stage==='review'?wfw('b_review',row.item.reviewers.length,row.item.required):wfw('b_'+row.stage);}
// One cell of the course page's grid (a year and a catalogue period): how much is published and how much waits.
function wfBoardCount(items,year,periodId){let published=0,waiting=0;for(const i of items){if(String(i.year)!==String(year)||i.period_id!==periodId)continue;published+=i.solutions.length;waiting+=i.submissions.length;}return{published,waiting};}
function wfWhen(seconds){const d=new Date(seconds*1000),loc=lang==='el'?'el-GR':'en-GB';return d.toLocaleDateString(loc,{day:'numeric',month:'numeric'})+' '+d.toLocaleTimeString(loc,{hour:'2-digit',minute:'2-digit',hourCycle:'h23'});}
function wfStampText(s){return wfw('bSolver')+' @'+s.solver+' · '+wfw('bReviewers')+' '+s.reviewers.map(x=>'@'+x).join(', ')+' · '+wfw('bCoordinator')+' @'+s.coordinator;}
// Loading: what is kept (no call to GitHub), then, once per page load, a refresh in the background.
// `auto`: the «Λύσεις» tab was opened, the person's own act of looking at the repository (as the GitHub view's «Για έλεγχο»): then,
// once per page load, GitHub is read again. The grid's chips only draw what is kept: drawing a course page calls nobody.
async function wfBoardEnsure(auto){
    const generation=wfBoardGeneration;
    if(auto)wf.boardWant=true;
    if(!wf.board&&!wf.boardError){
        if(wf.boardLoading)return;  // the reading in flight sees boardWant when it ends
        wf.boardLoading=true;
        try{
            const board=await wfApi('/api/workflow/board',{refresh:false});
            if(generation!==wfBoardGeneration)return;
            wf.board=board;wf.boardError='';
        }catch(e){
            if(generation!==wfBoardGeneration)return;
            wf.boardError=wfw('bFailed',wfTr(e.message));
        }finally{if(generation===wfBoardGeneration)wf.boardLoading=false;}
        wfBoardDrawAll();
    }
    if(wf.boardWant&&!wf.boardAuto&&wf.board&&!wf.boardLoading){
        wf.boardAuto=true;
        // A saved reading set makes refresh an explicit action on this board.
        if(!wf.board.items.some(e=>e.solutions.some(s=>s.offline?.saved))&&!Object.keys(wf.board.orphaned||{}).length)wfBoardRefresh();
    }
}
async function wfBoardRefresh(){
    if(wf.boardLoading)return;
    const generation=wfBoardGeneration;
    wf.boardLoading=true;wfBoardDrawAll();
    try{
        const b=await wfApi('/api/workflow/board',{refresh:true});
        if(generation!==wfBoardGeneration)return;
        wf.board=b;wf.rate=b.rate||wf.rate;wf.boardError='';
    }catch(e){
        if(generation!==wfBoardGeneration)return;
        wf.boardError=wfRateText(e.message)||wfw('bFailed',wfTr(e.message));
        if(e.status===429)await wfRefreshRate();
    }finally{if(generation===wfBoardGeneration)wf.boardLoading=false;}
    wfBoardDrawAll();
}
function wfBoardRun(fn){return(async()=>{wf.boardMsg='';try{await fn();}catch(e){wf.boardMsg=wfRateText(e.message)||wfw('failed',wfTr(e.message));}wfBoardDrawAll();})();}
function wfBoardDrawAll(){
    for(const m of [...wfBoardMounts]){if(!m.el.isConnected){wfBoardMounts.delete(m);continue;}wfBoardDraw(m.el,m.c);}
    for(const s of [...wfBoardCells]){if(!s.td.isConnected){wfBoardCells.delete(s);continue;}wfBoardCellFill(s);}
}
// The course page's tab (web/shell.js shellTabDraw 'solutions').
function wfBoardTab(body,c){
    const el=node('section');el.className='wf-board';el.dataset.wfBoard=c.id;body.append(el);
    el.addEventListener('copychange',event=>{
        for(const view of wfBoardMounts){
            if(view.el===el&&(el.dataset.allSaved!=='1'||event.target.dataset.copyState!=='new')){
                const toggle=el.querySelector('[data-wf-saved]');
                if(toggle)toggle.textContent=wfSavedLabel(wfSavedExams(wf.board));
            }else if(view.el.isConnected){
                wfBoardDraw(view.el,view.c);
                if(view.el===el)el.querySelector('[data-wf-saved]')?.focus();
            }
        }
    });
    const mount={el,c};
    wfBoardMounts.add(mount);wfBoardDraw(el,c);wfBoardEnsure(true);
    return ()=>wfBoardMounts.delete(mount);
}
function wfBoardFile(item,label,kind,max,number){
    const markdown=item.format==='markdown';
    if(markdown)max=WF_MD_MAX;
    const big=item.size>max;
    const onGitHub=()=>wfApi('/api/github/open',number?{what:'pull',number}:{what:'file',path:item.path});
    const b=button(label,e=>{const doc=e.currentTarget.ownerDocument;return wfBoardRun(big?onGitHub:()=>wfOpenFile(item,doc,number));});
    b.className='wf-file wf-file-'+kind+(big?' wf-file-big':'');b.dataset.wfOpenFile=item.path;
    if(big){b.dataset.wfBig='1';b.append(' ',node('small',wfw('bBig',Math.round(max/1048576))));}
    b.title=big?wfw('bBig',Math.round(max/1048576)):wfw(markdown?'openMarkdown':'openTitle');return b;
}
const wfBoardOpen=new Set();  // which comment lists are open: kept across the redraws of the board
function wfBoardComments(list,key){
    const d=node('details');d.className='wf-bcomments';d.dataset.wfComments=String(list.length);d.open=wfBoardOpen.has(key);d.ontoggle=()=>{if(d.open)wfBoardOpen.add(key);else wfBoardOpen.delete(key);};
    d.append(node('summary',wfw('bComments',list.length)));
    const ul=node('ul');
    for(const c of list){const li=node('li'),head=node('div');head.className='wf-bc-head';
        const who=node('strong','@'+c.user),state=node('span',wfw('c_'+c.state));state.className='wf-pill wf-bc-'+c.state.toLowerCase();
        head.append(wfAvatar(c.user,'wf-av-s'),who,state);if(c.at){const t=node('time',wfWhen(Date.parse(c.at)/1000));t.dateTime=c.at;head.append(t);}
        if(!c.current){const o=node('small',wfw('bOld'));o.className='wf-muted';head.append(o);}
        li.append(head);if(c.body){const p=node('p',c.body);p.className='wf-bc-body';li.append(p);}ul.append(li);}
    d.append(ul);return d;
}
function wfBoardRow(row,item,max){
    const r=row.item,el=node('div');el.className='wf-brow';el.dataset.wfStage=row.stage;el.dataset.wfKind=row.kind;
    const stage=node('span',wfStageText(row));stage.className='wf-bstage wf-b-'+row.stage;
    const body=node('div');body.className='wf-brow-body';const top=node('div');top.className='wf-brow-top';
    const files=node('div');files.className='wf-pub-files';
    if(row.kind==='solution'){
        el.dataset.wfPath=r.path;
        top.append(node('strong',r.problem?wfw('pubSolution')+' · '+wfw('pubProblem',r.problem):wfw('pubSolution')),stage);
        for(const rep of wfRepresentations(r)){
            files.append(wfBoardFile(rep,rep.format==='markdown'?'Markdown':wfw('pubSolution'),'solution',max));
            if(rep.format==='markdown'&&rep.size<=WF_MD_MAX)files.append(studyButton(rep,item,r));
        }
        body.append(top);
        if(r.stamp){const s=node('small',wfStampText(r.stamp));s.className='wf-bstamp';s.dataset.wfStamp=r.stamp.key;body.append(s);
            const k=node('div');k.className='wf-bkey';const code=node('code',r.stamp.key);code.title=r.stamp.line;
            const copy=button(wfw('copy'),()=>wfBoardRun(async()=>{await navigator.clipboard.writeText(r.stamp.line);wf.boardMsg=wfw('bCopied');}));copy.className='wf-link';copy.title=wfw('bCopyKey');
            k.append(node('span',wfw('bKey')+':'),code,copy);body.append(k);}
        else{const n=node('small',r.pull?wfw('bMergedNoStamp',r.pull):wfw('bNoPull'));n.className='wf-muted';body.append(n);}
        if(r.offline){
            const owner=wf.board;
            files.append(wfCopyControls(owner.repo,r,null,()=>{if(wf.board===owner)wfBoardDrawAll();}));
        }
        el.append(r.stamp?wfAvatar(r.stamp.solver):wfAvatar('·','wf-av-none'),body);
    }else{
        el.dataset.wfPull=String(r.number);
        top.append(node('strong','#'+r.number+' · '+r.title),stage);
        if(r.outdated){const o=node('span',wfw('bOutdated'));o.className='wf-pill';top.append(o);}
        body.append(top,node('small','@'+r.author+' · '+wfSummary({reviewers:r.reviewers,required_reviews:r.required,coordinator:r.coordinator,
            stale:r.stale.map(login=>({login})),blocking:r.blocking.map(login=>({login})),objections:r.objections.map(login=>({login}))})));
        for(const p of r.markdowns||[]){
            files.append(wfBoardFile(p,wfProblemLabel(p,'Markdown'),'solution',max,r.number));
            const statement=r.pdfs.find(f=>f.name==='thema.pdf');
            const exam=statement?{...item,statement,statementNumber:r.number}:item;
            if(p.size<=WF_MD_MAX)files.append(studyButton(p,exam,r,r.number));
        }
        for(const p of r.pdfs)files.append(wfBoardFile(p,p.name==='thema.pdf'?wfw('pubStatement'):wfProblemLabel(p,wfw('pubSolution')),
            p.name==='thema.pdf'?'statement':'solution',max,r.number));
        el.append(wfAvatar(r.author),body);
    }
    const number=row.kind==='solution'?r.pull:r.number;
    if(number){const gh=button(wfw('bPull'),()=>wfBoardRun(()=>wfApi('/api/github/open',{what:'pull',number})));gh.className='wf-link';gh.title=wfw('bPullTitle');wfIco(gh,'external');files.append(gh);}
    body.append(files);
    if(r.comments?.length)body.append(wfBoardComments(r.comments,row.kind==='solution'?'s:'+r.path:'p:'+r.number));
    return el;
}
function wfBoardDraw(el,c){
    const b=wf.board,saved=wfSavedExams(b),allSaved=el.dataset.allSaved==='1';
    const items=allSaved?saved:wfBoardItems(b,c.id),max=b?.max_pdf||10485760;
    const head=node('div');head.className='wf-bhead';
    const titles=node('div');titles.append(node('h3',wfw('bTitle')),node('p',wfw('bIntro',b?.repo||'GitHub')));
    const when=node('p',wf.boardLoading?wfw('bReading'):b?.read_at?wfw('bRead',wfWhen(b.read_at)):wfw('bNever'));when.className='wf-muted';when.dataset.wfRead=b?.read_at?'1':'';titles.append(when);
    const refresh=wfIco(button(wfw('bRefresh'),()=>wfBoardRefresh()),'refresh');refresh.className='wf-refresh';refresh.dataset.wfBoardRefresh='1';refresh.disabled=wf.boardLoading;
    head.append(titles,refresh);
    const parts=[head,...wfOrphanCopies(b)];
    const toggle=button(wfSavedLabel(saved),()=>{
        el.dataset.allSaved=allSaved?'0':'1';wfBoardDraw(el,c);el.querySelector('[data-wf-saved]').focus();
    });
    toggle.dataset.wfSaved='1';toggle.className='wf-saved-toggle';
    toggle.setAttribute('aria-pressed',String(allSaved));
    parts.push(toggle);
    const filters=node('div');filters.className='wf-chips wf-bfilters';filters.setAttribute('role','group');filters.setAttribute('aria-label',wfw('bFilterLabel'));
    for(const [k,w] of [['all','bAll'],['stamped','bStampedF'],['unstamped','bUnstampedF'],['waiting','bWaitingF']]){
        const f=button(wfw(w),()=>{wf.boardFilter=k;wfBoardDrawAll();});f.className='wf-chip';f.dataset.wfFilter=k;f.setAttribute('aria-pressed',String(wf.boardFilter===k));filters.append(f);}
    if(!allSaved)parts.push(filters);
    const notice=(text,act)=>{const n=node('div');n.className='wf-notice';n.append(node('span',text));if(act)n.append(act);parts.push(n);return n;};
    if(wf.boardError){const n=notice(wf.boardError,!wf.status?.account?.signed_in?(()=>{const s=button(wfw('bSignIn'),()=>workspaceOpen('github'));s.className='wf-notice-act';return s;})():null);n.dataset.wfBoardError='1';}
    if(wf.boardMsg){const n=notice(wf.boardMsg);n.dataset.wfBoardMsg='1';}
    if(b&&b.pending){const n=notice(wfw('bPending',b.pending));n.dataset.wfPending=String(b.pending);}
    if(b?.published_only)notice(wfPublishedOnly());
    if(b?.truncated)notice(wfw('bTruncated'));
    if(b&&!b.catalogue&&b.read_at)notice(wfw('bNoCatalogue'));
    if(b&&!b.me&&b.read_at){const n=node('p',wfw('bSignHint'));n.className='wf-muted';parts.push(n);}
    if(!b&&wf.boardLoading){const sk=node('div');sk.className='wf-skeleton';sk.setAttribute('aria-hidden','true');for(let i=0;i<2;i++)sk.append(node('span'));parts.push(sk);}
    else if(allSaved&&!items.length)notice(lang==='el'?'Δεν υπάρχουν αποθηκευμένες λύσεις.':'No saved solutions.');
    else if(!items.length){const e=node('div');e.className='wf-empty';e.dataset.wfBoardEmpty='1';e.append(node('strong',wfw('bEmpty')),node('span',wfw('bEmptyHint')));parts.push(e);}
    else{
        let shown=0;
        for(const item of items){
            const rows=wfBoardRows(item).filter(r=>allSaved||wfBoardKeep(r,wf.boardFilter));
            if(!rows.length&&!(wf.boardFilter==='all'&&item.statement))continue;
            shown++;
            const ex=node('article');ex.className='wf-bexam';ex.dataset.wfBexam=item.folder;
            const eh=node('div');eh.className='wf-pub-when';const period=node('span',item.period.replace(/_/g,' '));period.className='wf-pill';eh.append(node('strong',item.year),period);
            if(allSaved)eh.prepend(node('strong',wfCourseTitle(item.folder)));
            if(item.statement)eh.append(wfBoardFile(item.statement,wfw('pubStatement'),'statement',max));
            ex.append(eh);for(const r of rows)ex.append(wfBoardRow(r,item,max));parts.push(ex);
            const f=wf.boardFocus;if(f&&f.course===c.id&&String(item.year)===String(f.year)&&item.period_id===f.period){ex.classList.add('wf-focus');wf.boardFocus=null;requestAnimationFrame(()=>ex.scrollIntoView({behavior:matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth',block:'start'}));}
        }
        if(!shown){const e=node('div');e.className='wf-empty';e.append(node('strong',wfw('bNoMatch')));parts.push(e);}
    }
    el.replaceChildren(...parts);
}
// The grid of the course page (web/shell.js shellGrid): a chip in a cell that has something in the repository; drawn again when the board changes.
function wfBoardWatch(td,c,y,p){const s={td,c,y,p};wfBoardCells.add(s);wfBoardCellFill(s);wfBoardEnsure(false);return ()=>wfBoardCells.delete(s);}
function wfBoardCellFill(s){
    const old=s.td.querySelector(':scope .k-repo');if(old)old.remove();
    const n=wfBoardCount(wfBoardItems(wf.board,s.c.id),s.y,s.p);if(!n.published&&!n.waiting)return;
    const chip=button(wfw('bChip',n.published+n.waiting),()=>{wf.boardFocus={course:s.c.id,year:s.y,period:s.p};if(typeof shellOpenCourse==='function')shellOpenCourse(s.c.id,'solutions');});
    chip.className='k-repo'+(n.waiting?' k-repo-waiting':'');chip.dataset.repo=n.published+'/'+n.waiting;chip.title=wfw('bChipTitle',n.published,n.waiting);wfIco(chip,'branch');
    let cell=s.td.querySelector(':scope>.k-cell');
    if(!cell){cell=node('div');cell.className='k-cell';cell.dataset.card='exam';cell.dataset.cardId=[s.c.id,s.y,s.p].join('\n');s.td.className='';s.td.replaceChildren(cell);}
    cell.append(chip);
}
