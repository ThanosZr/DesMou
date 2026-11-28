'use strict';
// T008/T009 (USER D135): the mplas GitHub workflow inside DesMou, without git. One view (kind
// "github"): sign-in (GitHub App device code or a fine-grained token), the sandbox settings, the
// submission of a solution document as a pull request (preview of every file that becomes public,
// consent, outbox, send), the reviews (two independent reviewers, then the coordinator, pinned to
// the revision the person saw), the coordinator's confirmation key, the publication (merge), the
// Forum post (prepared here, posted by the person in the Forum window) and the key check. Every
// GitHub call is made by the local backend (/api/github/*, /api/workflow/*); this page never sees
// a token and never talks to GitHub. The state shown is GitHub's (an approval made on github.com or
// in GitHub Mobile counts the same).
const wfWords={en:{
    title:'GitHub workflow (mplas)',intro:'Solve, review and publish exam solutions through the mplas Git workflow, without git: DesMou makes the commits and pull requests for you. The rules are enforced by GitHub; DesMou reads GitHub\'s records.',
    account:'Sign-in',signedAs:'Signed in as @{n}',method_app:'GitHub App (device code)',method_token:'fine-grained token',store_windows:'kept in Windows Credential Manager',store_keychain:'kept in the macOS Keychain','store_secret-tool':'kept in the system keyring',store_memory:'kept in memory until DesMou stops (no system keyring found)',
    signOut:'Sign out',signIn:'Sign in with GitHub (device code)',needClient:'The owner has not set the GitHub App\'s client ID yet (Settings below).',codeIs:'Enter this code on GitHub:',openDevice:'Open github.com/login/device',copy:'Copy',copied:'Copied',cancel:'Cancel',waiting:'Waiting for GitHub…',
    l_done:'Signed in.',l_expired:'The code expired; start again.',l_denied:'Cancelled on GitHub.',l_error:'Sign-in failed: {n}',l_cancelled:'Cancelled.',
    withToken:'Or with a fine-grained token',tokenHelp:'Create a token on GitHub (owner: the sandbox\'s owner; repository: the sandbox; contents and pull requests: read and write), then paste it here. GitHub does not let such a token contribute where you are only an outside collaborator: then use the device code.',
    makeToken:'Create the token on GitHub',token:'Token (github_pat_…)',saveToken:'Use this token',
    settings:'Settings (the owner gives these)',repo:'Sandbox repository (owner/name)',client:'GitHub App client ID (public; no secret)',window:'GitHub pages open in',w_browser:'Your browser',w_app:'The DesMou GitHub window (its own profile)',keep:'Keep the GitHub sign-in in the DesMou GitHub window',save:'Save',saved:'Saved.',
    submit:'Submit a solution',document:'Document',noDocs:'No solution documents yet (Documents → New).',folder:'Exam folder in the repository',folderHint:'semester/course/year/period, as in the mplas repository',license:'Licence',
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
    owner:'For the owner: the sandbox files',ownerHint:'Files to upload to the sandbox (Add file → Upload files) and two rulesets to import (Settings → Rules → Rulesets → New ruleset → Import a ruleset). Comma-separated GitHub usernames.',
    maintainer:'Maintainer (you)',coordinators:'Coordinators',reviewersIn:'Reviewers (at least 2)',solvers:'Solvers (empty: anyone with write access)',makeKit:'Create the files',kitDone:'Created in {n}',
    newRepo:'New repository',newOrg:'New organization (free)',newApp:'New GitHub App',rulesets:'Rulesets of the sandbox',access:'Collaborators of the sandbox',
    qr:'QR for a phone',qrHint:'Scan it with the phone: the pull request opens in GitHub Mobile or the browser, where you can review and approve.',
    failed:'Failed: {n}',busy:'Working…'},
el:{
    title:'Ροή GitHub (mplas)',intro:'Λύσε, έλεγξε και δημοσίευσε λύσεις θεμάτων με τη ροή Git του mplas, χωρίς git: το DesMou κάνει για σένα τα commits και τα pull requests. Τους κανόνες τους επιβάλλει το GitHub· το DesMou διαβάζει τα αρχεία του GitHub.',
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
    owner:'Για τον ιδιοκτήτη: τα αρχεία του sandbox',ownerHint:'Αρχεία για ανέβασμα στο sandbox (Add file → Upload files) και δύο rulesets για εισαγωγή (Settings → Rules → Rulesets → New ruleset → Import a ruleset). Usernames του GitHub χωρισμένα με κόμμα.',
    maintainer:'Maintainer (εσύ)',coordinators:'Συντονιστές',reviewersIn:'Ελεγκτές (τουλάχιστον 2)',solvers:'Λύτες (κενό: όποιος έχει δικαίωμα εγγραφής)',makeKit:'Δημιουργία αρχείων',kitDone:'Δημιουργήθηκαν στο {n}',
    newRepo:'Νέο repository',newOrg:'Νέο organization (δωρεάν)',newApp:'Νέο GitHub App',rulesets:'Rulesets του sandbox',access:'Συνεργάτες του sandbox',
    qr:'QR για κινητό',qrHint:'Σκάναρέ το με το κινητό: το pull request ανοίγει στο GitHub Mobile ή στον browser, όπου μπορείς να ελέγξεις και να εγκρίνεις.',
    failed:'Απέτυχε: {n}',busy:'Γίνεται…'}};
const wfw=(k,n,m)=>{const s=(wfWords[typeof lang==='string'&&lang==='el'?'el':'en'][k])??wfWords.en[k]??k;return s.replace('{n}',n===undefined?'':String(n)).replace('{a}',n===undefined?'':String(n)).replace('{b}',m===undefined?'':String(m));};
// The backend's reasons are English (logs, tests); in Greek they are shown with these renderings.
const WF_EL=[
    [/^no PDF: compile the LaTeX document or choose the PDF you printed \(Print \/ PDF\)$/,'Δεν υπάρχει PDF: μεταγλώττισε το LaTeX ή διάλεξε το PDF που τύπωσες (Εκτύπωση / PDF)'],
    [/^the chosen PDF is not a PDF file$/,'Το αρχείο που διάλεξες δεν είναι PDF'],[/^the PDF is larger than 10 MiB$/,'Το PDF είναι μεγαλύτερο από 10 MiB'],
    [/^choose a licence$/,'Διάλεξε άδεια'],[/^choose the exam folder of the repository \(e\.g\. (.*)\)$/,'Γράψε τον φάκελο του θέματος στο repository (π.χ. $1)'],
    [/^the problem label can only have letters, digits, - and _ \(up to 40\)$/,'Η ετικέτα θέματος έχει μόνο γράμματα, ψηφία, - και _ (έως 40)'],
    [/^file name not allowed in the repository: (.*) \(letters, digits, spaces, _ - \. \( \) only\)$/,'Όνομα αρχείου που δεν επιτρέπεται στο repository: $1 (μόνο γράμματα, ψηφία, κενά, _ - . ( ))'],
    [/^two files differ only in case: (.*)$/,'Δύο αρχεία διαφέρουν μόνο στα κεφαλαία/πεζά: $1'],[/^(.*) is larger than 10 MiB$/,'Το $1 είναι μεγαλύτερο από 10 MiB'],
    [/^the main file of the document is missing$/,'Λείπει το κύριο αρχείο του εγγράφου'],[/^more than ([0-9]+) files$/,'Περισσότερα από $1 αρχεία'],[/^more than 25 MiB in all$/,'Πάνω από 25 MiB συνολικά'],
    [/^sign in to GitHub first$/,'Συνδέσου πρώτα στο GitHub'],[/^no sandbox repository set .*$/,'Δεν έχει οριστεί sandbox repository (Ροή GitHub → Ρυθμίσεις)'],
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
];
function wfTr(text){if(typeof text!=='string'||lang!=='el')return text;for(const [re,el] of WF_EL)if(re.test(text))return text.replace(re,el);return text;}
const wfPanels=new Set();
const wf={status:null,docs:null,doc:null,folder:'',license:'',preview:null,consent:false,outbox:null,pulls:null,detail:null,message:'',busy:false,post:null,verify:null,kit:null,login:null,timer:null,update:null,reviewText:'',verifyText:'',tokenText:'',settingsDraft:null,qr:null};
// Typed text lives here, not only in the inputs: the view is drawn again on every change.
// The local API with the reason of a refusal (the shared api() keeps only the status).
async function wfApi(path,body){
    const r=await fetch(path,{method:'POST',headers:{'X-DesMou-Session':session,'Content-Type':'application/json'},cache:'no-store',credentials:'omit',body:JSON.stringify(body||{})});
    let value=null;try{value=await r.json();}catch{value=null;}
    if(!r.ok){const e=Error(value?.error||('HTTP '+r.status));e.status=r.status;e.details=value?.details||null;throw e;}
    return value;
}
function wfPanel(panel){wfPanels.add(panel);wfDraw();if(!wf.status)wfRefreshStatus();}
function wfDraw(){for(const p of [...wfPanels]){if(!p.isConnected&&!dockMounts.has(p.dataset.panelView)){wfPanels.delete(p);continue;}wfRender(p);}}
async function wfRun(fn){if(wf.busy)return;wf.busy=true;wf.message=wfw('busy');wfDraw();try{await fn();if(wf.message===wfw('busy'))wf.message='';}catch(e){wf.message=wfw('failed',wfTr(e.message))+(e.details&&Array.isArray(e.details)?' · '+e.details.map(wfTr).join(' · '):'');}finally{wf.busy=false;wfDraw();}}
async function wfRefreshStatus(){try{wf.status=await wfApi('/api/github/status');wf.login=wf.status.login;}catch(e){wf.message=wfw('failed',e.message);}wfDraw();if(wf.login?.status==='waiting')wfPoll();}
function wfPoll(){clearTimeout(wf.timer);wf.timer=setTimeout(async()=>{try{wf.login=await wfApi('/api/github/login/state');}catch{wf.login=null;}if(wf.login?.status==='waiting')wfPoll();else await wfRefreshStatus();wfDraw();},2000);}
// The editor's "Submit" button opens this view with the document chosen.
function wfSubmitButton(st){const b=button('⇪ '+(lang==='el'?'Υποβολή':'Submit'),()=>wfSubmitDoc(st.id));b.dataset.wfSubmit='1';b.title=wfw('submit');return b;}
async function wfSubmitDoc(id){if(typeof docsFlushAll==='function')await docsFlushAll();wf.doc=id;wf.preview=null;wf.consent=false;wf.update=null;wf.folder='';workspaceOpen('github');await wfLoadDocs();wfDraw();}
async function wfLoadDocs(){try{wf.docs=(await api('/api/documents')).documents.filter(d=>!d.missing);}catch{wf.docs=[];}if(!wf.doc&&wf.docs.length)wf.doc=wf.docs[0].id;if(!wf.folder)wf.folder=wfDefaultFolder(wf.docs.find(d=>d.id===wf.doc));}
// The exam folder a document most likely belongs to (desmou.workflow.package.default_folder).
function wfDefaultFolder(d){
    if(!d)return '';
    if(d.statement?.path&&d.statement.path.includes('/'))return d.statement.path.slice(0,d.statement.path.lastIndexOf('/'));
    if(d.course_id&&d.year&&/^[0-9]{4}$/.test(d.year)&&d.period&&typeof orgCourseKey==='function'&&data)return orgCourseKey(d.course_id,data).key+'/'+d.year+'/'+d.period;
    return '';
}
function wfField(label,input){const l=node('label');l.className='wf-field';l.append(node('span',label),input);return l;}
function wfInput(value,max,onInput,type='text'){const i=node('input');i.type=type;i.maxLength=max;i.value=value||'';i.oninput=()=>onInput(i.value);return i;}
function wfSelect(options,value,onChange){const s=node('select');for(const [v,t] of options){const o=node('option',t);o.value=v;o.selected=v===value;s.append(o);}s.onchange=()=>onChange(s.value);return s;}
function wfOpen(what,number){return wfRun(async()=>{await wfApi('/api/github/open',number?{what,number}:{what});});}
function wfCopy(text){try{navigator.clipboard.writeText(text);wf.message=wfw('copied');}catch{wf.message='';}wfDraw();}
function wfRender(panel){
    const root=node('div');root.className='wf-root';root.dataset.wfRoot='1';
    const head=node('div');head.className='planner-head';head.append(node('h2',wfw('title')),node('p',wfw('intro')));root.append(head);
    const status=node('p',wf.message);status.className='planner-status';status.setAttribute('role','status');status.dataset.wfMessage='1';root.append(status);
    const s=wf.status;
    if(!s){root.append(node('p',wfw('busy')));panel.replaceChildren(root);return;}
    wfAccountCard(root,s);wfSettingsCard(root,s);wfSubmitCard(root,s);wfOutboxCard(root,s);wfReviewCard(root,s);wfVerifyCard(root);wfOwnerCard(root,s);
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
        const row=node('div');row.className='wf-actions';row.append(button(wfw('openDevice'),()=>wfOpen('device')),button(wfw('copy'),()=>wfCopy(l.user_code)),
            button(wfw('cancel'),()=>wfRun(async()=>{await wfApi('/api/github/login/cancel');wf.login=null;})));card.append(row,node('p',wfw('waiting')));
    }else{
        if(l&&l.status!=='done')card.append(node('p',wfw('l_'+l.status,l.reason||'')));
        const start=button(wfw('signIn'),()=>wfRun(async()=>{wf.login=await wfApi('/api/github/login/start');wfPoll();}));start.dataset.wfSignin='1';
        start.disabled=!s.config.client_id;card.append(start);if(!s.config.client_id)card.append(node('p',wfw('needClient')));
    }
    const t=node('details');t.append(node('summary',wfw('withToken')),node('p',wfw('tokenHelp')));
    t.open=!!wf.tokenText;
    const input=wfInput(wf.tokenText,300,x=>{wf.tokenText=x;},'password');input.autocomplete='off';input.setAttribute('aria-label',wfw('token'));
    t.append(button(wfw('makeToken'),()=>wfOpen('token')),wfField(wfw('token'),input),
        button(wfw('saveToken'),()=>wfRun(async()=>{const token=wf.tokenText.trim();wf.tokenText='';await wfApi('/api/github/token',{token});await wfRefreshStatus();})));
    card.append(t);
}
function wfSettingsCard(root,s){
    const card=node('details');card.className='planner-card wf-settings';card.open=!s.config.repo||!!wf.settingsDraft;card.append(node('summary',wfw('settings')));root.append(card);
    const v=wf.settingsDraft||(wf.settingsDraft=null,{...s.config});const edit=()=>{wf.settingsDraft=v;};
    card.append(wfField(wfw('repo'),wfInput(v.repo,141,x=>{v.repo=x.trim();edit();})),wfField(wfw('client'),wfInput(v.client_id,60,x=>{v.client_id=x.trim();edit();})),
        wfField(wfw('window'),wfSelect([['browser',wfw('w_browser')],['app',wfw('w_app')]],v.window,x=>{v.window=x;edit();})));
    const keep=node('input');keep.type='checkbox';keep.checked=v.keep_signin;keep.onchange=()=>{v.keep_signin=keep.checked;edit();};
    const kl=node('label');kl.append(keep,node('span',' '+wfw('keep')));card.append(kl);
    card.append(button(wfw('save'),()=>wfRun(async()=>{await wfApi('/api/github/config',{value:v,expected:s.revision});wf.settingsDraft=null;await wfRefreshStatus();wf.message=wfw('saved');})));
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
    const pv=button(wfw('preview'),()=>wfRun(wfPreview));pv.dataset.wfPreview='1';
    actions.append(button(wfw('choosePdf'),()=>file.click()),pv,file);card.append(actions);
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
    prep.disabled=!wf.consent||!s.config.repo;prep.dataset.wfPrepare='1';card.append(prep);
}
async function wfPreview(){if(typeof docsFlushAll==='function')await docsFlushAll();wf.preview=await wfApi('/api/workflow/preview',{doc:wf.doc,folder:wf.folder,license:wf.license});}
async function wfLoadOutbox(){wf.outbox=(await wfApi('/api/workflow/outbox')).items;}
function wfOutboxCard(root,s){
    const card=plannerCard(root,wfw('outbox'));card.dataset.wfOutbox='1';
    if(wf.outbox===null){wfLoadOutbox().then(wfDraw,()=>{});return;}
    if(!wf.outbox.length){card.append(node('p',wfw('empty')));return;}
    for(const item of wf.outbox){
        const row=node('div');row.className='wf-row';row.dataset.wfItem=item.id;
        row.append(node('strong',item.doc_title||item.title),node('span',' · '+item.folder+' · '+(item.state==='sent'||item.pull?wfw('s_sent',item.pull.number):wfw('s_prepared'))));
        const actions=node('div');actions.className='wf-actions';
        if(item.state==='prepared'){const b=button(item.pull?wfw('sendUpdate'):wfw('send'),()=>wfRun(async()=>{const r=await wfApi('/api/workflow/send',{id:item.id,fingerprint:item.fingerprint});await wfLoadOutbox();await wfShow(r.pull.number);}));b.dataset.wfSend='1';b.disabled=!s.account.signed_in;actions.append(b);}
        if(item.pull){actions.append(button(wfw('status'),()=>wfRun(()=>wfShow(item.pull.number))),button(wfw('openPr'),()=>wfOpen('pull',item.pull.number)));
            if(item.state==='sent')actions.append(button(wfw('newVersion'),()=>{wf.doc=item.doc_id;wf.folder=item.folder;wf.update=item.id;wf.preview=null;wfDraw();}));}
        actions.append(button(wfw('discard'),()=>wfRun(async()=>{await wfApi('/api/workflow/discard',{id:item.id});await wfLoadOutbox();})));
        row.append(actions);card.append(row);
    }
}
async function wfShow(number){wfSetDetail(await wfApi('/api/workflow/pull',{number}));wf.post=null;}
// The list row of a pull request follows its detail (one source: GitHub's records just read).
function wfSetDetail(d){wf.detail=d;const row=wf.pulls?.find(x=>x.pull.number===d.pull.number);if(row){row.pull=d.pull;row.evaluation=d.evaluation;}}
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
    card.append(button(wfw('refresh'),()=>wfRun(async()=>{wf.pulls=(await wfApi('/api/workflow/pulls')).items;})));
    if(wf.pulls){if(!wf.pulls.length)card.append(node('p',wfw('noPulls')));
        for(const it of wf.pulls){const row=node('div');row.className='wf-row';row.dataset.wfPull=String(it.pull.number);
            row.append(node('strong','#'+it.pull.number+' '+it.pull.title),wfStateChip(it.evaluation),node('small',' @'+it.pull.author+' · '+wfSummary(it.evaluation)),button(wfw('open'),()=>wfRun(()=>wfShow(it.pull.number))));card.append(row);}}
    const d=wf.detail;if(!d)return;
    const box=node('section');box.className='wf-detail';box.dataset.wfDetail=String(d.pull.number);
    box.append(node('h4','#'+d.pull.number+' '+d.pull.title),wfStateChip(d.evaluation),node('p',wfSummary(d.evaluation)),
        node('p',wfw('myRoles',(d.my_roles.length?d.my_roles:['none']).map(r=>wfw('r_'+r)).join(', '))));
    const top=node('div');top.className='wf-actions';top.append(button(wfw('openPr'),()=>wfOpen('pull',d.pull.number)),button(wfw('refresh'),()=>wfRun(()=>wfShow(d.pull.number))),
        button(wfw('qr'),()=>wfRun(async()=>{wf.qr=wf.qr?.number===d.pull.number?null:{number:d.pull.number,...await wfApi('/api/workflow/qr',{number:d.pull.number})};})));box.append(top);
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
        if(wf.post){const p=node('div');p.className='wf-post';p.dataset.wfPost='1';const pre=node('pre',wf.post.text);p.append(node('strong',wfw('forum')),pre,node('p',wfw('postHint')));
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
    const card=node('details');card.className='planner-card wf-owner';card.append(node('summary',wfw('owner')),node('p',wfw('ownerHint')));root.append(card);
    const k=wf.kitForm||(wf.kitForm={maintainer:s.config.repo?s.config.repo.split('/')[0]:'',coordinators:'',reviewers:'',solvers:''});
    const list=x=>x.split(/[\s,;]+/).map(y=>y.replace(/^@/,'')).filter(Boolean);
    card.append(wfField(wfw('maintainer'),wfInput(k.maintainer,39,x=>{k.maintainer=x.trim();})),wfField(wfw('coordinators'),wfInput(k.coordinators,400,x=>{k.coordinators=x;})),
        wfField(wfw('reviewersIn'),wfInput(k.reviewers,2000,x=>{k.reviewers=x;})),wfField(wfw('solvers'),wfInput(k.solvers,2000,x=>{k.solvers=x;})));
    card.append(button(wfw('makeKit'),()=>wfRun(async()=>{const r=await wfApi('/api/workflow/kit',{maintainer:k.maintainer,coordinators:list(k.coordinators),reviewers:list(k.reviewers),solvers:list(k.solvers),reveal:true});wf.message=wfw('kitDone',r.folder);})));
    const links=node('div');links.className='wf-actions';links.append(button(wfw('newOrg'),()=>wfOpen('new-org')),button(wfw('newRepo'),()=>wfOpen('new-repo')),button(wfw('newApp'),()=>wfOpen('new-app')));
    if(s.config.repo)links.append(button(wfw('rulesets'),()=>wfOpen('rulesets')),button(wfw('access'),()=>wfOpen('collaborators')));
    card.append(links);
}
