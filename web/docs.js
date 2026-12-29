'use strict';
// T007 slice 1 (USER D099): the study workspace's private documents. A "Documents" view
// (kind docs) lists the person's solution drafts and LaTeX projects, creates new ones
// (Markdown or LaTeX solution, NTUA ECE thesis template), shows whether LaTeX is installed
// with install guides, and installs the pinned offline assets (KaTeX, thesis template) only
// on an explicit click. An editor view (kind editor, ref = document id) edits one document:
// autosave with a SHA-256 guard (a stale write is a conflict, never an overwrite), Markdown
// preview with offline math (web/markdown.js), LaTeX compile only on the person's click with
// errors at file:line, and the PDF and the exam statement in views beside it.
const docsWords={en:{title:'Documents',
    importMd:'Import Markdown file',importFile:'Markdown file (.md or .markdown)',importCreate:'Open as a draft',importCancel:'Cancel',
    importInvalid:'Choose a nonempty UTF-8 Markdown file up to 1 MiB.',
intro:'Your private solution drafts and LaTeX projects. They stay on this computer; nothing is sent anywhere.',
    newTitle:'New document',titleLabel:'Title',titlePh:'e.g. Circuits I — February 2024, Problem 2',course:'Course (optional)',none:'—',exam:'Exam (optional)',problem:'Problem (optional)',problemPh:'e.g. Problem 2',
    newMd:'New solution · Markdown',newTex:'New solution · LaTeX',newThesis:'New thesis · NTUA ECE template',thesisMissing:'The thesis template is not installed yet (see Offline files).',
    yours:'Your documents',empty:'No documents yet. Create one above, or from a course page.',open:'Open',del:'Delete',delConfirm:'Delete for good?',keep:'Keep',deleted:'Deleted.',
    f_markdown:'Markdown',f_latex:'LaTeX',t_solution:'solution',t_thesis:'thesis',t_blank:'document',updated:'edited {n}',hasPdf:'PDF ready',
    tex:'LaTeX on this computer',texFound:'Found: {n}',texNone:'No LaTeX found. Markdown drafts work without it; LaTeX documents need it to compile.',recheck:'Check again',bib:'BibTeX',
    guide:'How to install LaTeX',g_windows:'Windows',g_macos:'macOS',g_linux:'Linux',
    gw1:'MiKTeX (smaller, installs missing packages itself): during setup choose “Install missing packages on-the-fly: Yes”.',gw2:'or TeX Live (complete, about 8 GB).',
    gm1:'MacTeX (complete TeX Live for macOS). After installing, open DesMou again.',
    gl1:'Debian / Ubuntu (enough for the solution templates and the thesis template):',gl2:'Fedora:',gl3:'Arch:',
    gnote:'The thesis template also needs the extra fonts (Libertinus, Bera Mono): texlive-fonts-extra on Debian/Ubuntu, included in MiKTeX/MacTeX/full TeX Live. After installing, press “Check again”.',
    openSite:'Open {n}',copy:'Copy',copied:'Copied.',
    assets:'Offline files',assetsIntro:'Math preview (KaTeX {v}, MIT) and the NTUA ECE thesis template (MIT, pinned commit {c}). Installed once, checked by their digests, then fully offline.',
    katex:'Math preview (KaTeX)',thesis:'Thesis template',installed:'installed',missing:'not installed',
    install:'Install offline files',installNote:'Downloads about {n} from {h}. Nothing about you is sent.',installing:'Installing… ({n})',installDone:'Offline files installed.',installFailed:'Installation failed ({n}). Check the connection and try again.',
    loading:'Loading…',error:'The request failed.',busy:'Busy, try again.',
    saved:'Saved',saving:'Saving…',unsaved:'Not saved yet',saveFailed:'Could not save; retrying…',tooLarge:'Too large to save (at most 1 MiB).',
    conflict:'This file changed elsewhere (another window or program).',reloadDisk:'Load the saved version',keepMine:'Keep my version',
    preview:'Preview',previewHide:'Hide preview',previewShow:'Show preview',print:'Print / PDF',mathRaw:'Math is shown as TeX until the math preview is installed (once; offline afterwards).',mathInstall:'Install the math preview now',mathNote:'about {n} from {h}; nothing about you is sent',
    statement:'Statement…',statementNone:'No PDF of this course in the local cache or your files.',file:'File',
    compile:'Compile',clean:'Clean compile',stop:'Stop',engine:'Engine',pdf:'Show PDF',addImage:'Add image…',imageAdded:'Added {n}. Insert it with the button or write \\includegraphics{…}.',insert:'Insert at cursor',imageFailed:'Only .png, .jpg or .pdf up to 16 MiB.',
    running:'Compiling: {n}',ok:'✓ Done in {n} s ({s})',failed:'✗ The compile stopped ({n} s)',errors:'Errors',warnings:'Warnings',log:'Full log',noTex:'Install LaTeX to compile (see Documents → LaTeX on this computer).',
    stale:'Edited since the last compile.',where:'{f}, line {l}',shortcuts:'Ctrl+S save · Ctrl+Enter {n} · Ctrl+F find · Ctrl+J {s}',refresh:'refresh preview',docMissing:'This document no longer exists.',
    courseDocs:'Your solutions',courseNone:'No solution drafts for this course yet.',courseMd:'New solution (Markdown)',courseTex:'New solution (LaTeX)',pdfName:'PDF',pdfSource:'Compiled PDF of your private document (last successful compile)',
    exitUnsaved:'A document could not be saved. Exit anyway?',thesisDefault:'Diploma thesis',
    statementOf:'📌 Statement: {n}',statementClear:'— no statement',statementGone:'The statement file is not available any more.',statementFact:'statement: {n}',
    search:'Search documents and saved study notes',documentsGroup:'Documents',notesGroup:'Study notes and progress',notesLimit:'Use up to 160 characters to search study notes too.',notesFail:'Study notes are temporarily unavailable.',searchPh:'e.g. fourier, συνέλιξη, kuklwmata',searchNone:'Nothing found in your documents.',didYouMean:'Did you mean “{n}”?',lineN:'line {n}',syncPdf:'line in the PDF',syncPreview:'line in the preview'},
el:{title:'Έγγραφα',
    importMd:'Εισαγωγή αρχείου Markdown',importFile:'Αρχείο Markdown (.md ή .markdown)',importCreate:'Άνοιγμα ως πρόχειρο',importCancel:'Ακύρωση',
    importInvalid:'Διάλεξε ένα αρχείο Markdown σε UTF-8 με κείμενο, έως 1 MiB.',
intro:'Τα ιδιωτικά σου πρόχειρα λύσεων και έργα LaTeX. Μένουν σε αυτόν τον υπολογιστή· τίποτα δεν στέλνεται πουθενά.',
    newTitle:'Νέο έγγραφο',titleLabel:'Τίτλος',titlePh:'π.χ. Κυκλώματα Ι — Φεβρουάριος 2024, Θέμα 2',course:'Μάθημα (προαιρετικά)',none:'—',exam:'Εξέταση (προαιρετικά)',problem:'Θέμα (προαιρετικά)',problemPh:'π.χ. Θέμα 2',
    newMd:'Νέα λύση · Markdown',newTex:'Νέα λύση · LaTeX',newThesis:'Νέα διπλωματική · πρότυπο ΣΗΜΜΥ',thesisMissing:'Το πρότυπο διπλωματικής δεν έχει εγκατασταθεί ακόμη (δες Offline αρχεία).',
    yours:'Τα έγγραφά σου',empty:'Δεν υπάρχουν ακόμη έγγραφα. Φτιάξε ένα παραπάνω ή από τη σελίδα ενός μαθήματος.',open:'Άνοιγμα',del:'Διαγραφή',delConfirm:'Οριστική διαγραφή;',keep:'Κράτησέ το',deleted:'Διαγράφηκε.',
    f_markdown:'Markdown',f_latex:'LaTeX',t_solution:'λύση',t_thesis:'διπλωματική',t_blank:'έγγραφο',updated:'αλλαγή {n}',hasPdf:'υπάρχει PDF',
    tex:'LaTeX στον υπολογιστή σου',texFound:'Βρέθηκε: {n}',texNone:'Δεν βρέθηκε LaTeX. Τα πρόχειρα Markdown δουλεύουν χωρίς αυτό· τα έγγραφα LaTeX το χρειάζονται για μεταγλώττιση.',recheck:'Έλεγχος ξανά',bib:'BibTeX',
    guide:'Πώς εγκαθιστώ LaTeX',g_windows:'Windows',g_macos:'macOS',g_linux:'Linux',
    gw1:'MiKTeX (μικρότερο, εγκαθιστά μόνο του όσα πακέτα λείπουν): στην εγκατάσταση διάλεξε «Install missing packages on-the-fly: Yes».',gw2:'ή TeX Live (πλήρες, περίπου 8 GB).',
    gm1:'MacTeX (πλήρες TeX Live για macOS). Μετά την εγκατάσταση άνοιξε ξανά το DesMou.',
    gl1:'Debian / Ubuntu (αρκούν για τα πρότυπα λύσης και το πρότυπο διπλωματικής):',gl2:'Fedora:',gl3:'Arch:',
    gnote:'Το πρότυπο διπλωματικής θέλει και τις επιπλέον γραμματοσειρές (Libertinus, Bera Mono): texlive-fonts-extra σε Debian/Ubuntu· περιλαμβάνονται στο MiKTeX/MacTeX/πλήρες TeX Live. Μετά την εγκατάσταση πάτα «Έλεγχος ξανά».',
    openSite:'Άνοιγμα {n}',copy:'Αντιγραφή',copied:'Αντιγράφηκε.',
    assets:'Offline αρχεία',assetsIntro:'Προεπισκόπηση μαθηματικών (KaTeX {v}, MIT) και το πρότυπο διπλωματικής ΣΗΜΜΥ (MIT, σταθερό commit {c}). Εγκαθίστανται μία φορά, ελέγχονται με τα αποτυπώματά τους και μετά δουλεύουν εντελώς offline.',
    katex:'Μαθηματικά (KaTeX)',thesis:'Πρότυπο διπλωματικής',installed:'εγκατεστημένο',missing:'δεν έχει εγκατασταθεί',
    install:'Εγκατάσταση offline αρχείων',installNote:'Κατεβαίνουν περίπου {n} από {h}. Δεν στέλνεται τίποτα για σένα.',installing:'Εγκατάσταση… ({n})',installDone:'Τα offline αρχεία εγκαταστάθηκαν.',installFailed:'Η εγκατάσταση απέτυχε ({n}). Έλεγξε τη σύνδεση και δοκίμασε ξανά.',
    loading:'Φόρτωση…',error:'Το αίτημα απέτυχε.',busy:'Απασχολημένο, δοκίμασε ξανά.',
    saved:'Αποθηκεύτηκε',saving:'Αποθήκευση…',unsaved:'Δεν έχει αποθηκευτεί ακόμη',saveFailed:'Η αποθήκευση απέτυχε· νέα προσπάθεια…',tooLarge:'Πολύ μεγάλο για αποθήκευση (έως 1 MiB).',
    conflict:'Το αρχείο άλλαξε αλλού (άλλο παράθυρο ή πρόγραμμα).',reloadDisk:'Φόρτωσε την αποθηκευμένη',keepMine:'Κράτα τη δική μου',
    preview:'Προεπισκόπηση',previewHide:'Απόκρυψη προεπισκόπησης',previewShow:'Εμφάνιση προεπισκόπησης',print:'Εκτύπωση / PDF',mathRaw:'Τα μαθηματικά φαίνονται ως TeX μέχρι να εγκατασταθεί η προεπισκόπηση μαθηματικών (μία φορά· μετά δουλεύει offline).',mathInstall:'Εγκατάσταση προεπισκόπησης μαθηματικών τώρα',mathNote:'περίπου {n} από {h}· δεν στέλνεται τίποτα για σένα',
    statement:'Εκφώνηση…',statementNone:'Δεν υπάρχει PDF αυτού του μαθήματος στην τοπική cache ή στα αρχεία σου.',file:'Αρχείο',
    compile:'Μεταγλώττιση',clean:'Καθαρή μεταγλώττιση',stop:'Διακοπή',engine:'Μηχανή',pdf:'Προβολή PDF',addImage:'Προσθήκη εικόνας…',imageAdded:'Προστέθηκε το {n}. Βάλ’ το με το κουμπί ή γράψε \\includegraphics{…}.',insert:'Εισαγωγή στη θέση του κέρσορα',imageFailed:'Μόνο .png, .jpg ή .pdf έως 16 MiB.',
    running:'Μεταγλώττιση: {n}',ok:'✓ Έτοιμο σε {n} s ({s})',failed:'✗ Η μεταγλώττιση σταμάτησε ({n} s)',errors:'Σφάλματα',warnings:'Προειδοποιήσεις',log:'Πλήρες log',noTex:'Εγκατάστησε LaTeX για μεταγλώττιση (Έγγραφα → LaTeX στον υπολογιστή σου).',
    stale:'Έχει αλλάξει από την τελευταία μεταγλώττιση.',where:'{f}, γραμμή {l}',shortcuts:'Ctrl+S αποθήκευση · Ctrl+Enter {n} · Ctrl+F εύρεση · Ctrl+J {s}',refresh:'ανανέωση προεπισκόπησης',docMissing:'Αυτό το έγγραφο δεν υπάρχει πια.',
    courseDocs:'Οι λύσεις σου',courseNone:'Δεν υπάρχουν ακόμη πρόχειρα λύσεων για αυτό το μάθημα.',courseMd:'Νέα λύση (Markdown)',courseTex:'Νέα λύση (LaTeX)',pdfName:'PDF',pdfSource:'PDF του ιδιωτικού σου εγγράφου (τελευταία επιτυχής μεταγλώττιση)',
    exitUnsaved:'Κάποιο έγγραφο δεν αποθηκεύτηκε. Έξοδος παρ’ όλα αυτά;',thesisDefault:'Διπλωματική εργασία',
    statementOf:'📌 Εκφώνηση: {n}',statementClear:'— χωρίς εκφώνηση',statementGone:'Το αρχείο της εκφώνησης δεν είναι πια διαθέσιμο.',statementFact:'εκφώνηση: {n}',
    search:'Αναζήτηση σε έγγραφα και αποθηκευμένες σημειώσεις',documentsGroup:'Έγγραφα',notesGroup:'Σημειώσεις και πρόοδος μελέτης',notesLimit:'Για αναζήτηση και στις σημειώσεις γράψε έως 160 χαρακτήρες.',notesFail:'Οι σημειώσεις δεν είναι προσωρινά διαθέσιμες.',searchPh:'π.χ. fourier, συνέλιξη, kuklwmata',searchNone:'Δεν βρέθηκε τίποτα στα έγγραφά σου.',didYouMean:'Μήπως εννοείς «{n}»;',lineN:'γραμμή {n}',syncPdf:'γραμμή στο PDF',syncPreview:'γραμμή στην προεπισκόπηση'}};
const dsw=(k,n)=>{const s=(docsWords[typeof lang==='string'&&lang==='el'?'el':'en'][k])??k;return n===undefined?s:s.replace('{n}',String(n));};
// D395: a Markdown solution takes pictures as figures.
Object.assign(docsWords.en,{pictureAsk:'Picture «{n}»: ',asFigure:'Put it in the solution as a figure',asEquation:'Read it as an equation',cancel:'Cancel',figureMissing:'This picture is not in the solution’s folder.'});
Object.assign(docsWords.el,{pictureAsk:'Εικόνα «{n}»: ',asFigure:'Βάλ’ την στη λύση ως εικόνα',asEquation:'Διάβασέ την ως εξίσωση',cancel:'Άκυρο',figureMissing:'Αυτή η εικόνα δεν είναι στον φάκελο της λύσης.'});
const DOCS_SAVE={debounce:700,maxWait:4000,retry:3000};
const DOCS_LINUX=[['Debian / Ubuntu','sudo apt install texlive-xetex texlive-lang-greek texlive-latex-extra texlive-fonts-extra texlive-science texlive-pictures latexmk'],
    ['Fedora','sudo dnf install texlive-scheme-full'],['Arch','sudo pacman -S texlive texlive-langgreek']];
const docsPanels=new Set(),docsCourseBoxes=new Set(),docsEditors=new Map();
let docsList=null,docsTex=null,docsProbing=null,docsLoading=null,docsMessage='',docsConfirm=null,docsInstallTimer=0;
const docsForm={title:'',course:'',exam:'',problem:''};
// USER D249: Documents · Editor of one course has its own form and lists that course's
// documents, so using it for course B never changes what course A's shows.
const docsForms=new Map();
const docsOwnForms=new WeakSet([docsForm]);
function docsFormOf(course){if(!course)return docsForm;let f=docsForms.get(course);if(!f){f={title:'',course,exam:'',problem:''};docsForms.set(course,f);docsOwnForms.add(f);}return f;}
const docsOwnForm=f=>docsOwnForms.has(f);
Object.assign(docsWords.en,{ofCourse:'Documents · {n}',allDocs:'All documents',courseOnly:'Only this course’s documents. Its form keeps its own choices.',courseView:'🗂 Documents · Editor of this course'});
Object.assign(docsWords.el,{ofCourse:'Έγγραφα · {n}',allDocs:'Όλα τα έγγραφα',courseOnly:'Μόνο τα έγγραφα αυτού του μαθήματος. Η φόρμα του κρατά τις δικές της επιλογές.',courseView:'🗂 Έγγραφα · Editor του μαθήματος'});
// T007 slice 2: search in the person's documents (POST /api/search, private scope).
const docsFind={q:'',result:null,timer:0,seq:0};

function docsSay(key,n){docsMessage=n===undefined?dsw(key):dsw(key,n);}
function docsLive(set){for(const p of [...set])if(!p.isConnected&&!(p.dataset.panelView&&dockMounts.has(p.dataset.panelView)))set.delete(p);return set.size>0;}
function docsWhen(seconds){if(!seconds)return '';try{return new Date(seconds*1000).toLocaleString(lang==='el'?'el-GR':'en-GB',{dateStyle:'short',timeStyle:'short'});}catch{return '';}}
function docsSize(n){return n<1048576?Math.round(n/1024)+' KiB':(n/1048576).toFixed(1)+' MiB';}
function docsCourseTitle(id){return data?.courses?.find(c=>c.id===id)?.title||'';}
function docsMeta(id){return docsEditors.get(id)?.meta||docsList?.documents?.find(d=>d.id===id)||null;}
function docsTitle(id){return docsMeta(id)?.title||dsw('title');}

async function docsRefresh(){
    if(typeof childNonce!=='undefined'&&childNonce)return;
    if(!connected)return;
    if(docsLoading)return docsLoading;
    docsLoading=(async()=>{
        // An optional TeX probe must never suppress the local document list.
        if(!docsProbing){
            docsProbing=bootstrapAPI('/api/tex').then(tex=>{
                docsTex=tex;
                if(!docsLoading)docsDrawAll();
            }).catch(()=>{}).finally(()=>{docsProbing=null;});
        }
        try{docsList=await bootstrapAPI('/api/documents');}
        catch(e){docsSay(e.status===429?'busy':'error');}
        finally{docsLoading=null;}
        docsDrawAll();
        if(dockTabs().some(t=>t.kind==='editor'))render(); // tab titles of editors not loaded yet
        if(typeof dockGroupingRefresh==='function')dockGroupingRefresh(); // USER D249: an editor's course is known now
    })();
    return docsLoading;
}
function docsDrawAll(){
    if(typeof connDrawAll==='function')connDrawAll(); // D7: the map of connections shows the person's own documents
    if(docsLive(docsPanels))for(const p of docsPanels)docsDraw(p);
    if(docsLive(docsCourseBoxes))for(const b of docsCourseBoxes)docsCourseDraw(b);
    for(const st of docsEditors.values())docsEditorUpdate(st);
}

// ------------------------------------------------------------------ Documents view
function docsPanel(panel,t){panel._course=t?.course||null;docsPanels.add(panel);docsDraw(panel);if(!docsList)docsRefresh();}
function docsExamOptions(courseId){
    const rows=[...(data?.exams||[]),...(data?.artifacts||[]),...(data?.folders||[])].filter(r=>r.course_id===courseId);
    const seen=new Map();
    for(const r of rows){const year=String(r.year??'?'),key=year+'\n'+(r.period||'');if(!seen.has(key))seen.set(key,{year,period:r.period||'',label:[r.raw_period||r.period,year==='?'?'':year].filter(Boolean).join(' ')});}
    return [...seen.values()].sort((a,b)=>b.year.localeCompare(a.year)||a.period.localeCompare(b.period));
}
function docsCourses(){return (typeof inboxCourses==='function'?inboxCourses():(data?.courses||[]));}
function docsDraftFields(fields){
    const course=fields.course||null,exam=course?docsExamOptions(course).find(e=>e.year+'\n'+e.period===fields.exam):null;
    return {title:(fields.title||'').trim(),course_id:course,course_title:course?docsCourseTitle(course):'',
        year:exam?.year||'',period:exam?.period||'',exam_label:exam?.label||'',problem:(fields.problem||'').trim(),lang:lang==='el'?'el':'en'};
}
async function docsCreate(format,template,fields=docsForm){
    const draft=docsDraftFields(fields);
    draft.title=draft.title||[draft.course_title,draft.exam_label,draft.problem].filter(Boolean).join(' — ')||(template==='thesis'?dsw('thesisDefault'):dsw('newTitle'));
    try{
        const doc=await api('/api/documents/create',{...draft,format,template});
        if(docsOwnForm(fields)){fields.title='';fields.problem='';}
        docsMessage='';await docsRefresh();docsOpenEditor(doc.id);return doc;
    }catch(e){docsSay(e.status===404&&template==='thesis'?'thesisMissing':e.status===429?'busy':'error');docsDrawAll();return null;}
}
function docsImportMarkdown(fields,owner=document){
    const draft=docsDraftFields(fields);
    const dialog=owner.createElement('dialog');dialog.className='docs-import';dialog.setAttribute('aria-label',dsw('importMd'));
    const form=node('form'),file=node('input'),problem=node('input');
    file.type='file';file.accept='.md,.markdown,text/markdown';file.required=true;file.autofocus=true;
    problem.type='text';problem.maxLength=40;problem.value=draft.problem;problem.placeholder=dsw('problemPh');
    const fileLabel=node('label',dsw('importFile')),problemLabel=node('label',dsw('problem'));
    fileLabel.append(file);problemLabel.append(problem);
    const say=node('p');say.setAttribute('role','status');say.className='docs-message';
    const action=node('div');action.className='docs-actions';
    const submit=button(dsw('importCreate')),cancel=button(dsw('importCancel'),()=>dialog.close());
    submit.type='submit';cancel.type='button';action.append(submit,cancel);
    form.append(node('h2',dsw('importMd')));
    const place=[draft.course_title,draft.exam_label].filter(Boolean).join(' · ');
    if(place)form.append(node('p',place));
    form.append(fileLabel,problemLabel,say,action);
    dialog.addEventListener('cancel',e=>{if(submit.disabled)e.preventDefault();});
    dialog.addEventListener('close',()=>dialog.remove(),{once:true});
    form.onsubmit=async e=>{
        e.preventDefault();
        if(submit.disabled)return;
        const chosen=file.files[0];
        if(!chosen||!/\.(?:md|markdown)$/i.test(chosen.name)||!chosen.size||chosen.size>1048576){
            say.textContent=dsw('importInvalid');return;
        }
        submit.disabled=cancel.disabled=true;say.textContent=dsw('loading');
        try{
            let text;
            try{text=new TextDecoder('utf-8',{fatal:true}).decode(await chosen.arrayBuffer());}
            catch{say.textContent=dsw('importInvalid');return;}
            if(!text.trim()||text.includes('\0')){say.textContent=dsw('importInvalid');return;}
            const title=draft.title||Array.from(chosen.name.replace(/\.(?:md|markdown)$/i,'').trim()).slice(0,200).join('')||dsw('newTitle');
            const saved=await api('/api/documents/from-text',{...draft,title,problem:problem.value.trim(),text});
            if(docsOwnForm(fields)){fields.title='';fields.problem='';}
            docsMessage='';dialog.close();await docsRefresh();docsOpenEditor(saved.id);
        }catch(e){say.textContent=dsw(e.status===429?'busy':'error');}
        finally{submit.disabled=cancel.disabled=false;}
    };
    dialog.append(form);owner.body.append(dialog);dialog.showModal();
}
function docsOpenEditor(id){
    const open=dockTabs().find(t=>t.kind==='editor'&&t.ref===id);
    if(open){open.visible=true;dockActivate(dockGroupOf(open.id).id,open.id);return;}
    dockOpen('editor',id);
}
function docsDraw(panel){
    const fresh=panel.ownerDocument.createDocumentFragment(),el=(tag,text,cls)=>{const e=node(tag,text);if(cls)e.className=cls;return e;};
    const only=panel._course||null,docsForm=docsFormOf(only); // USER D249: this panel's form
    const head=el('div','','docs-head');head.append(el('h2',only?dsw('ofCourse',docsCourseTitle(only)||only):dsw('title')),el('p',dsw('intro'),'docs-intro'));
    head.append(studyLibraryButton(panel.ownerDocument));
    if(only){const p=el('p',dsw('courseOnly')+' ','docs-intro');const all=button(dsw('allDocs'),()=>workspaceOpen('docs'));all.dataset.docsAll='1';p.append(all);head.append(p);}
    fresh.append(head);
    if(docsMessage)fresh.append(el('p',docsMessage,'docs-message'));
    // New document
    const form=el('div','','docs-card docs-new');form.append(el('h3',dsw('newTitle')));
    const title=node('input');title.type='text';title.maxLength=200;title.placeholder=dsw('titlePh');title.value=docsForm.title;title.oninput=()=>{docsForm.title=title.value;};
    const lt=el('label',dsw('titleLabel'));lt.append(title);
    const course=select([['',dsw('none')],...docsCourses().map(c=>[c.id,c.title])],docsForm.course,v=>{docsForm.course=v;docsForm.exam='';docsDraw(panel);});
    const lc=el('label',dsw('course'));lc.append(course);
    const exams=docsForm.course?docsExamOptions(docsForm.course):[];
    const exam=select([['',dsw('none')],...exams.map(e=>[e.year+'\n'+e.period,e.label])],docsForm.exam,v=>{docsForm.exam=v;});exam.disabled=!docsForm.course;
    const le=el('label',dsw('exam'));le.append(exam);
    const problem=node('input');problem.type='text';problem.maxLength=120;problem.placeholder=dsw('problemPh');problem.value=docsForm.problem;problem.oninput=()=>{docsForm.problem=problem.value;};
    const lp=el('label',dsw('problem'));lp.append(problem);
    const grid=el('div','','docs-form');grid.append(lt,lc,le,lp);form.append(grid);
    const actions=el('div','','docs-actions');
    const thesisReady=!!docsTex?.assets?.thesis?.installed;
    const bMd=button(dsw('newMd'),()=>docsCreate('markdown','solution',docsForm)),bTex=button(dsw('newTex'),()=>docsCreate('latex','solution',docsForm)),bTh=button(dsw('newThesis'),()=>docsCreate('latex','thesis',docsForm));
    bMd.dataset.docsNew='markdown';bTex.dataset.docsNew='latex';bTh.dataset.docsNew='thesis';bTh.disabled=!thesisReady;if(!thesisReady)bTh.title=dsw('thesisMissing');
    for(const b of [bMd,bTex,bTh])b.disabled=b.disabled||!connected;
    const imp=button(dsw('importMd'),e=>docsImportMarkdown(docsForm,e.currentTarget.ownerDocument));imp.disabled=!connected;
    imp.dataset.docsImport='1';
    actions.append(bMd,imp,bTex,bTh);form.append(actions);fresh.append(form);
    // List
    const list=el('div','','docs-card');list.append(el('h3',dsw('yours')));
    const docs=(docsList?.documents||[]).filter(d=>!only||d.course_id===only).sort((a,b)=>(b.updated||0)-(a.updated||0));
    if(!docsList)list.append(el('p',dsw('loading')));else if(!docs.length)list.append(el('p',dsw('empty'),'docs-empty'));
    const ul=el('ul','','docs-list');
    for(const d of docs){
        const li=el('li');li.dataset.doc=d.id;
        const name=el('span',d.title,'docs-name');
        const facts=[dsw('f_'+d.format)+' · '+dsw('t_'+d.template),docsCourseTitle(d.course_id),[d.period,d.year].filter(Boolean).join(' '),d.problem,d.statement?dsw('statementFact',docsStatementName(d)):'',d.updated?dsw('updated',docsWhen(d.updated)):'',d.pdf?dsw('hasPdf'):''].filter(Boolean).join(' · ');
        const open=button(dsw('open'),()=>docsOpenEditor(d.id));open.dataset.docsOpen=d.id;
        const confirming=docsConfirm===d.id;
        const del=button(confirming?dsw('delConfirm'):dsw('del'),async()=>{
            if(!confirming){docsConfirm=d.id;docsDraw(panel);return;}
            docsConfirm=null;
            try{await api('/api/documents/delete',{id:d.id,expected:d.revision});docsSay('deleted');
                const st=docsEditors.get(d.id);if(st){clearTimeout(st.timer);clearTimeout(st.pollTimer);docsEditors.delete(d.id);}
                for(const t of dockTabs().filter(t=>t.kind==='editor'&&t.ref===d.id||t.kind==='document'&&t.ref?.doc===d.id)){const g=dockGroupOf(t.id);if(g)dockClose(g,t);}}
            catch(e){docsSay(e.status===409?'conflict':'error');}
            docsRefresh();});
        del.className=confirming?'danger':'';del.dataset.docsDelete=d.id;
        const row=el('div','','docs-row');row.append(open);
        if(d.statement&&docsStatementRef(d)){const sb=button(dsw('statement').replace('…',''),()=>docsOpenStatementOf(d));sb.dataset.docsStatementOpen=d.id;row.append(sb);}
        row.append(del);
        if(confirming){const keep=button(dsw('keep'),()=>{docsConfirm=null;docsDraw(panel);});row.append(keep);}
        li.append(name,el('span',facts,'docs-facts'),row);ul.append(li);
    }
    list.append(ul);
    list.insertBefore(docsFindBox(panel),ul);
    fresh.append(list);
    fresh.append(docsTexCard(panel),docsAssetsCard(panel));
    const focused=panel.ownerDocument.activeElement?.dataset?.docsFind==='1'?panel.ownerDocument.activeElement:null,caret=focused?[focused.selectionStart,focused.selectionEnd]:null;
    // Keep an active private search in place when optional tools or the
    // document list finish loading. Do not lose focus in a result group.
    const live=panel.querySelector('.docs-find'),replacement=fresh.querySelector('.docs-find');
    const active=panel.ownerDocument.activeElement;
    const restore=live?.contains(active)?active:null;
    if(live&&replacement&&docsFind.q)replacement.replaceWith(live);
    panel.replaceChildren(fresh);
    if(restore?.isConnected)restore.focus({preventScroll:true});
    if(caret){const input=panel.querySelector('[data-docs-find="1"]');if(input){input.focus({preventScroll:true});try{input.setSelectionRange(caret[0],caret[1]);}catch{}}}
}
// The search box of the Documents view and its results (each opens the document at the line).
function docsFindBox(panel){
    const box=node('div');box.className='docs-find';
    const input=node('input');input.type='search';input.maxLength=200;input.placeholder=dsw('searchPh');input.value=docsFind.q;input.dataset.docsFind='1';input.setAttribute('aria-label',dsw('search'));
    const out=node('div');out.className='docs-find-results';out.setAttribute('aria-live','polite');
    input.oninput=()=>docsFindChange(input.value,true);
    input.onkeydown=e=>{
        if(e.key==='Enter'||e.key==='Escape'){
            e.preventDefault();
            docsFindChange(e.key==='Escape'?'':input.value,false);
        }
    };
    const label=node('label',dsw('search'));label.append(input);box.append(label,out);docsFindDraw(out);
    return box;
}
// One local query. Each section keeps its own request contract and failure state.
// Invalidate pending requests immediately, including while the debounce is running.
function docsFindChange(value,delay){
    clearTimeout(docsFind.timer);
    docsFind.seq++;
    docsFind.q=value;
    docsFind.result=null;
    for(const panel of docsPanels){
        const field=panel.querySelector?.('[data-docs-find]');
        if(field&&field.value!==value)field.value=value;
        panel.querySelector?.('.docs-find-results')?.replaceChildren();
    }
    if(!value.trim())return;
    if(delay)docsFind.timer=setTimeout(docsFindRun,250);
    else return docsFindRun();
}
async function docsFindRun(){
    const q=docsFind.q.trim(),seq=++docsFind.seq;
    if(!q)return;
    const searchNotes=q.length<=160;
    const state=docsFind.result={q,documents:null,notes:searchNotes?null:{error:'notesLimit'},notesFirst:false};
    const draw=part=>{
        for(const panel of docsPanels){
            const out=panel.querySelector?.('.docs-find-results');
            if(out)docsFindDraw(out,part);
        }
    };
    draw();
    // Both stores are private. A late reply must not replace the other group's
    // buttons, including an already focused note or a suggestion in another panel.
    async function read(part,request){
        let value;
        try{value=await request();}
        catch(error){value={error:part==='notes'?'notesFail':error?.status===429?'busy':'error'};}
        if(seq!==docsFind.seq)return;
        // A slow document list must not push an early, clickable note off screen.
        if(part==='notes'&&!state.documents&&value?.items?.length)state.notesFirst=true;
        state[part]=value;
        draw(part);
    }
    await Promise.all([
        read('documents',()=>api('/api/search',{q,scopes:['private'],kinds:['document'],limit:20})),
        searchNotes&&read('notes',()=>wfApi('/api/workflow/study/search',{query:q,before:null}))
    ]);
}
function docsFindDraw(out,part){
    const state=docsFind.result;
    if(!part)out.replaceChildren();
    if(!state)return;
    const order=state.notesFirst?['notes','documents']:['documents','notes'];
    for(const name of part?[part]:order){
        let group=out.querySelector('[data-docs-group="'+name+'"]');
        if(!group){
            group=node('div');group.dataset.docsGroup=name;out.append(group);
        }
        if(name==='notes'&&state.notesFirst&&group!==out.firstChild)out.prepend(group);
        group.replaceChildren();
        const value=state[name];
        group.setAttribute('aria-busy',String(!value));
        if(!value)group.append(node('h4',dsw(name+'Group')),node('p',dsw('loading')));
        else if(name==='documents')docsFindDocuments(group,value);
        else docsFindNotes(group,state.q,value);
    }
}
function docsFindDocuments(out,r){
    out.append(node('h4',dsw('documentsGroup')));
    if(r.error)out.append(node('p',dsw(r.error)));
    else if(!r.results.length)out.append(node('p',dsw('searchNone')));
    if(r.corrected){
        const b=button(dsw('didYouMean',r.corrected),()=>docsFindChange(r.corrected,false));
        b.className='docs-suggest';out.append(b);
    }
    const ul=node('ul');ul.className='docs-hits';
    for(const h of r.results||[]){
        const li=node('li');li.dataset.docsHit=h.ref.id;li.dataset.line=String(h.line||'');
        const b=button(h.title,()=>docsOpenAt(h.ref.id,h.ref.path,h.line||0));b.className='docs-hit';
        li.append(b,node('small',' '+[h.ref.path,h.line?dsw('lineN',h.line):''].filter(Boolean).join(' · ')));
        if(h.snippet)li.append(docsSnippet(h.snippet,h.marks));
        ul.append(li);
    }
    if(ul.childElementCount)out.append(ul);
}
function docsFindNotes(out,q,notes){
    out.append(node('h4',dsw('notesGroup')));
    if(notes.error){out.append(node('p',dsw(notes.error)));return;}
    if(!notes.items.length&&notes.next===null)out.append(node('p',studyWord('libraryEmpty')));
    const list=node('ul');list.className='docs-hits docs-study-hits';
    for(const item of notes.items){
        const row=node('li');row.dataset.docsStudy=item.id;
        const open=button(item.title,()=>studyLibrary(out.ownerDocument,{query:q,id:item.id,before:notes.before}));
        open.className='docs-hit';
        const ref=node('small',item.path+' · '+item.sha.slice(0,10)+' · '+studyWord('notes',item.notes));
        if(item.figure_set)ref.append(' · '+studySetLabel(item));
        ref.title=item.repo+' · '+studySourceLabel(item);
        ref.id='study-hit-'+crypto.randomUUID();
        open.setAttribute('aria-describedby',ref.id);
        row.append(open,ref);
        for(const hit of item.snippets){
            const snippet=node('div',studyWord('line')+' '+hit.line+' · '+hit.text+(hit.truncated?'…':''));
            snippet.className='docs-hit-snippet';row.append(snippet);
        }
        list.append(row);
    }
    if(list.childElementCount)out.append(list);
    // A sparse page may have no matches and still carry a valid cursor.
    const state=docsFind.result;
    const nav=node('div');
    async function page(before){
        if(state!==docsFind.result||notes!==state.notes||state.paging)return;
        state.paging=true;
        out.setAttribute('aria-busy','true');
        try{
            const value=await wfApi('/api/workflow/study/search',{query:q,before});
            if(state!==docsFind.result)return;
            state.notes={...value,before};
            for(const p of docsPanels){
                const results=p.querySelector?.('.docs-find-results');
                if(results)docsFindDraw(results,'notes');
            }
            if(out.isConnected)out.querySelector('button')?.focus();
        }catch{
            if(state===docsFind.result){
                out.setAttribute('aria-busy','false');
                message.textContent=dsw('notesFail');
            }
        }finally{state.paging=false;}
    }
    const message=node('span');message.setAttribute('role','status');
    if(notes.before!=null)nav.append(button(studyWord('libraryStart'),()=>page(null)));
    if(notes.next!=null)nav.append(button(studyWord('libraryMore'),()=>page(notes.next)));
    nav.append(message);out.append(nav);
}
function docsSnippet(text,marks){
    const box=node('div');box.className='docs-hit-snippet';let at=0;
    for(const [a,b] of (marks||[]).filter(m=>Array.isArray(m)&&m[0]>=0&&m[1]<=text.length&&m[0]<m[1]).sort((x,y)=>x[0]-y[0])){
        if(a<at)continue;if(a>at)box.append(document.createTextNode(text.slice(at,a)));box.append(node('mark',text.slice(a,b)));at=b;}
    if(at<text.length)box.append(document.createTextNode(text.slice(at)));
    return box;
}
// Opens a document's editor and, once it is loaded, the file `path` at `line` (1-based).
function docsOpenAt(id,path,line){
    docsOpenEditor(id);
    const st=docsState(id);let tries=0;
    const go=()=>{
        if(st.missing)return;
        if(!st.meta||st.loading||!st.ui?.ta?.isConnected){if(++tries<100)setTimeout(go,50);return;}
        if(line>0)docsGoto(st,path||st.path,line);
        else if(path&&path!==st.path&&st.files.some(f=>f.path===path&&f.kind==='text'))docsFlush(st).then(()=>docsLoad(st,path));
    };
    go();
}
function docsTexCard(panel){
    const card=node('div');card.className='docs-card docs-tex';card.append(node('h3',dsw('tex')));
    const tex=docsTex?.tex;
    if(!tex){card.append(node('p',dsw('loading')));return card;}
    const names={xelatex:'XeLaTeX',pdflatex:'pdfLaTeX',lualatex:'LuaLaTeX'};
    const found=tex.engines.length>0;
    const p=node('p',found?dsw('texFound',[tex.distribution,tex.engines.map(e=>names[e]||e).join(', '),tex.bibtex?dsw('bib')+' ✓':''].filter(Boolean).join(' · ')):dsw('texNone'));
    p.className=found?'docs-ok':'docs-warn';p.dataset.texState=found?'found':'none';card.append(p);
    const again=button(dsw('recheck'),async()=>{again.disabled=true;try{const r=await api('/api/tex/detect',{});docsTex={...docsTex,tex:r.tex};}catch{docsSay('error');}docsDrawAll();});
    card.append(again);
    const guide=node('details');guide.open=!found;guide.append(node('summary',dsw('guide')));
    const order=[tex.platform,...['windows','macos','linux'].filter(x=>x!==tex.platform)];
    for(const os of order){
        const box=node('div');box.className='docs-guide';box.dataset.os=os;box.append(node('h4',dsw('g_'+os)));
        if(os==='windows'){box.append(node('p',dsw('gw1')),docsSite('miktex','miktex.org'),node('p',dsw('gw2')),docsSite('texlive-windows','tug.org/texlive'));}
        else if(os==='macos'){box.append(node('p',dsw('gm1')),docsSite('mactex','tug.org/mactex'));}
        else for(const [label,cmd] of DOCS_LINUX){box.append(node('p',label+':'),docsCommand(cmd));}
        guide.append(box);
    }
    guide.append(node('p',dsw('gnote')));card.append(guide);
    return card;
}
function docsSite(key,label){const b=button(dsw('openSite',label),async()=>{try{await api('/api/open-guide',{key});}catch{docsSay('error');docsDrawAll();}});b.dataset.guide=key;return b;}
function docsCommand(cmd){
    const wrap=node('div');wrap.className='docs-command';const code=node('code',cmd);
    const b=button(dsw('copy'),async()=>{try{await navigator.clipboard.writeText(cmd);b.textContent=dsw('copied');}catch{const r=document.createRange();r.selectNodeContents(code);getSelection().removeAllRanges();getSelection().addRange(r);}});
    wrap.append(code,b);return wrap;
}
function docsAssetsCard(){
    const card=node('div');card.className='docs-card docs-assets';card.append(node('h3',dsw('assets')));
    const a=docsTex?.assets;if(!a){card.append(node('p',dsw('loading')));return card;}
    card.append(node('p',dsw('assetsIntro').replace('{v}',a.katex.version).replace('{c}',a.thesis.commit.slice(0,7))));
    const ul=node('ul');for(const [k,v] of [['katex',a.katex],['thesis',a.thesis]]){const li=node('li',dsw(k)+': '+(v.installed?'✓ '+dsw('installed'):dsw('missing')));li.dataset.asset=k;li.dataset.installed=String(v.installed);ul.append(li);}card.append(ul);
    const job=a.job;
    if(job?.state==='running')card.append(node('p',dsw('installing',job.step||'…')));
    else if(job?.state==='failed')card.append(node('p',dsw('installFailed',job.error||'?')));
    else if(job?.state==='succeeded'&&a.katex.installed&&a.thesis.installed)card.append(node('p',dsw('installDone')));
    if(!a.katex.installed||!a.thesis.installed){
        const b=button(dsw('install'),docsInstall);b.dataset.docsInstall='1';b.disabled=job?.state==='running'||!connected;
        card.append(b,node('p',dsw('installNote').replace('{n}',docsSize(a.download_bytes)).replace('{h}',a.hosts.join(', '))));
    }
    return card;
}
async function docsInstall(){
    try{await api('/api/assets/install',{});}catch(e){docsSay(e.status===429?'busy':'error');}
    clearTimeout(docsInstallTimer);
    const poll=async()=>{try{docsTex=await api('/api/tex');}catch{}docsDrawAll();if(docsTex?.assets?.job?.state==='running')docsInstallTimer=setTimeout(poll,500);
        else if(docsTex?.assets?.katex?.installed)for(const st of docsEditors.values())if(st.meta?.format==='markdown')docsPreview(st,true);};
    poll();
}

// --------------------------------------------------------------- course page
function docsCourseDocs(panel,c,t){
    if(typeof childNonce!=='undefined'&&childNonce)return;
    const box=node('div');box.className='docs-course';box.dataset.course=c.id;box._course=c;box._tab=t;
    docsCourseBoxes.add(box);panel.append(box);docsCourseDraw(box);if(!docsList)docsRefresh();
    return ()=>docsCourseBoxes.delete(box);
}
function docsCourseDraw(box){
    const c=box._course,t=box._tab;box.replaceChildren(node('h2',dsw('courseDocs')));
    const docs=(docsList?.documents||[]).filter(d=>d.course_id===c.id);
    if(!docs.length)box.append(node('p',dsw('courseNone')));
    for(const d of docs){const p=node('p',d.title+' · '+dsw('f_'+d.format)+' ');p.append(button(dsw('open'),()=>docsOpenEditor(d.id)));box.append(p);}
    const exam=docsExamOptions(c.id).find(e=>e.year===t?.year&&(!t.period||e.period===t.period));
    const fields={title:'',course:c.id,exam:exam?exam.year+'\n'+exam.period:'',problem:''};
    const md=button(dsw('courseMd'),()=>docsCreate('markdown','solution',fields)),tex=button(dsw('courseTex'),()=>docsCreate('latex','solution',fields));
    md.dataset.courseNew='markdown';tex.dataset.courseNew='latex';md.disabled=tex.disabled=!connected;
    const view=button(dsw('courseView'),()=>workspaceOpen('docs',c.id));view.dataset.courseDocs=c.id; // USER D249
    const row=node('div');row.className='docs-row';row.append(md,tex,view);box.append(row);
}

// ------------------------------------------------------------------- editor view
function docsState(id){
    let st=docsEditors.get(id);
    if(!st){st={id,meta:null,files:[],path:null,content:'',base:null,dirty:false,saving:null,again:false,conflict:false,error:'',firstDirty:0,timer:0,
        preview:true,previewTimer:0,math:null,engine:'xelatex',job:null,compiling:false,step:'',result:null,compiledAt:null,editedSince:false,pollTimer:0,
        loading:null,missing:false,sel:[0,0],scroll:0,ui:null,image:null,message:''};docsEditors.set(id,st);}
    return st;
}
function docsEditorPanel(panel,t){
    const st=docsState(t.ref);st.panel=panel;docsEditorBuild(panel,st);
    if(!st.meta&&!st.loading)docsLoad(st);
}
async function docsLoad(st,path=null){
    st.loading=(async()=>{
        try{const info=await api('/api/documents/files',{id:st.id});st.meta=info;st.files=info.files;
            const target=path||st.path||info.main;const r=await api('/api/documents/read',{id:st.id,path:target});
            st.path=r.path;st.content=r.content;st.base=r.sha256;st.dirty=false;st.conflict=false;st.sel=[0,0];st.scroll=0;
            if(info.format==='latex'){const engines=docsTex?.tex?.engines||[];if(engines.length&&!engines.includes(st.engine))st.engine=engines[0];
                const s=await api('/api/documents/compile-status',{id:st.id}).catch(()=>null);if(s?.result)st.result=s.result;}
        }catch(e){if(e.status===404)st.missing=true;else st.error='error';}
        finally{st.loading=null;}
        if(st.panel)docsEditorBuild(st.panel,st);render();
        if(st.meta?.format==='markdown')docsPreview(st,true);
    })();
    return st.loading;
}
function docsEditorBuild(panel,st){
    const el=(tag,text,cls)=>{const e=node(tag,text);if(cls)e.className=cls;return e;};
    panel.classList.add('docs-editor-panel');
    if(st.missing){panel.replaceChildren(el('p',dsw('docMissing')));return;}
    if(!st.meta){panel.replaceChildren(el('p',dsw('loading')));return;}
    const m=st.meta,latex=m.format==='latex',ui={},hadFocus=!!st.ui?.ta&&st.ui.ta.ownerDocument.activeElement===st.ui.ta;
    const head=el('div','','docs-ed-head');
    ui.title=el('h2',m.title);
    const facts=[dsw('f_'+m.format)+' · '+dsw('t_'+m.template),docsCourseTitle(m.course_id),[m.period,m.year].filter(Boolean).join(' '),m.problem].filter(Boolean).join(' · ');
    ui.status=el('span','','docs-status');ui.status.setAttribute('role','status');ui.status.setAttribute('aria-live','polite');
    head.append(ui.title,el('span',facts,'docs-facts'),ui.status);
    const bar=el('div','','docs-toolbar');
    if(latex&&st.files.filter(f=>f.kind==='text').length>1){
        ui.file=select(st.files.filter(f=>f.kind==='text').map(f=>[f.path,f.path]),st.path,async v=>{await docsFlush(st);await docsLoad(st,v);});
        ui.file.setAttribute('aria-label',dsw('file'));ui.file.dataset.docsFile='1';bar.append(ui.file);
    }
    if(latex){
        const names={xelatex:'XeLaTeX',pdflatex:'pdfLaTeX',lualatex:'LuaLaTeX'},engines=docsTex?.tex?.engines?.length?docsTex.tex.engines:['xelatex','pdflatex','lualatex'];
        ui.engine=select(['xelatex','lualatex','pdflatex'].filter(e=>engines.includes(e)).map(e=>[e,names[e]]),st.engine,v=>{st.engine=v;});ui.engine.setAttribute('aria-label',dsw('engine'));
        ui.compile=button('▶ '+dsw('compile'),()=>docsCompile(st,false));ui.compile.dataset.docsCompile='1';
        ui.clean=button(dsw('clean'),()=>docsCompile(st,true));
        ui.stop=button('■ '+dsw('stop'),()=>docsStop(st));ui.stop.dataset.docsStop='1';
        ui.pdf=button(dsw('pdf'),()=>docsShowPdf(st));ui.pdf.dataset.docsPdf='1';
        const input=node('input');input.type='file';input.accept='.png,.jpg,.jpeg,.pdf';input.hidden=true;input.onchange=()=>{if(input.files[0])docsAddImage(st,input.files[0]);input.value='';};
        ui.image=button(dsw('addImage'),()=>input.click());
        bar.append(ui.engine,ui.compile,ui.clean,ui.stop,ui.pdf,ui.image,input);
    }else{
        ui.toggle=button(st.preview?dsw('previewHide'):dsw('previewShow'),()=>{st.preview=!st.preview;docsEditorBuild(panel,st);if(st.preview)docsPreview(st,true);});ui.toggle.dataset.docsToggle='1';
        ui.print=button(dsw('print'),()=>docsPrint(st));
        bar.append(ui.toggle,ui.print);
    }
    for(const c of docsStatementControls(st))bar.append(c);
    if(typeof wfSubmitButton==='function')bar.append(wfSubmitButton(st)); // T008/T009 (D135): submit as a pull request
    // T007 slice 8 (D144): find/replace (web/findbar.js), source ↔ preview/PDF and Markdown → .tex (web/srcsync.js, web/mdtex.js).
    if(typeof fbButton==='function')bar.append(fbButton(st));
    if(typeof syncButtons==='function')for(const b of syncButtons(st))bar.append(b);
    // T007 slice 3 (D114): equation and table builders, cover page (web/doctools.js).
    if(typeof dtToolButtons==='function')for(const b of dtToolButtons(st))bar.append(b);
    if(document.documentElement.dataset.compactEditor==='yes'){
        const more=el('details','','dm-editor-more'),summary=el('summary',lang==='el'?'Εργαλεία':'Tools');
        const list=el('div','','dm-editor-list');
        for(const item of [...bar.children]){
            if(![ui.toggle,ui.compile,ui.stop,ui.file].includes(item))list.append(item);
        }
        more.append(summary,list);bar.append(more);
        list.addEventListener('click',e=>{if(e.target.closest('button'))more.open=false;});
        more.onkeydown=e=>{if(e.key==='Escape'){more.open=false;summary.focus();}};
    }
    const findBar=typeof fbBar==='function'?fbBar(st):null,exportBox=typeof mtPanel==='function'?mtPanel(st):null;
    const tool=typeof dtPanel==='function'?dtPanel(st):null;
    ui.conflict=el('div','','docs-conflict');ui.conflict.setAttribute('role','alert');
    ui.message=el('div','','docs-message');
    const body=el('div','','docs-body'+(latex?' docs-latex':st.preview?' docs-split':''));
    const ta=node('textarea');ta.className='docs-source';ta.spellcheck=false;ta.value=st.content;ta.setAttribute('aria-label',m.title+' · '+st.path);ta.dataset.docsSource=st.path;
    ta.addEventListener('input',()=>{st.content=ta.value;docsDirty(st);if(!latex&&st.preview)docsPreview(st);if(typeof fbChanged==='function')fbChanged(st);});
    ta.addEventListener('keydown',e=>{
        if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='s'){e.preventDefault();docsSave(st);}
        else if((e.ctrlKey||e.metaKey)&&e.key==='Enter'){e.preventDefault();if(latex)docsCompile(st,false);else docsPreview(st,true);}});
    const remember=()=>{st.sel=[ta.selectionStart,ta.selectionEnd];st.scroll=ta.scrollTop;};
    ta.addEventListener('select',remember);ta.addEventListener('keyup',remember);ta.addEventListener('mouseup',remember);ta.addEventListener('scroll',()=>{st.scroll=ta.scrollTop;});
    if(latex){ta.addEventListener('dragover',e=>{if([...(e.dataTransfer?.types||[])].includes('Files')){e.preventDefault();e.stopPropagation();e.dataTransfer.dropEffect='copy';}});
        ta.addEventListener('drop',e=>{if(!e.dataTransfer?.files?.length)return;e.preventDefault();e.stopPropagation();docsAddImage(st,e.dataTransfer.files[0]);});}
    // D386 (USER D262, D264 S1): a picture dropped on a Markdown source, or pasted on any source, is read as an equation in «Εικόνα → εξίσωση»
    // (web/imgtex.js), whose «Insert» comes back to this solution's caret. A LaTeX source keeps taking a dropped picture as a figure, and offers the reading.
    else{ta.addEventListener('dragover',e=>{if(typeof imgtexHasFiles==='function'&&imgtexHasFiles(e)){e.preventDefault();e.stopPropagation();e.dataTransfer.dropEffect='copy';}});
        ta.addEventListener('drop',e=>{if(typeof imgtexFiles!=='function'||!imgtexHasFiles(e))return;e.preventDefault();e.stopPropagation();const r=imgtexFiles(e.dataTransfer);
            docsPicture(st,r.files);}); }  // D395: «as a figure» or «as an equation», asked in the message line
    ta.addEventListener('paste',e=>{if(typeof imgtexFiles!=='function')return;const r=imgtexFiles(e.clipboardData);if(!r.files.length)return;e.preventDefault();docsPicture(st,r.files);});
    ui.ta=ta;body.append(ta);
    if(latex){ui.results=el('div','','docs-results');ui.results.setAttribute('aria-label',dsw('compile'));body.append(ui.results);}
    else if(st.preview){ui.preview=el('div','','md-preview docs-print');ui.preview.setAttribute('aria-label',dsw('preview'));ui.preview.tabIndex=0;body.append(ui.preview);}
    const foot=el('p',dsw('shortcuts',latex?dsw('compile').toLowerCase():dsw('refresh')).replace('{s}',latex?dsw('syncPdf'):dsw('syncPreview')),'docs-foot');
    panel.replaceChildren(head,bar,...(findBar?[findBar]:[]),...(exportBox?[exportBox]:[]),...(tool?[tool]:[]),ui.conflict,ui.message,body,foot);
    st.ui=ui;
    if(typeof fbPanelKeys==='function'){fbPanelKeys(panel,st);fbAttach(st);}
    if(typeof syncAttach==='function')syncAttach(st);
    requestAnimationFrame(()=>{if(ta.isConnected){ta.scrollTop=st.scroll;try{ta.setSelectionRange(st.sel[0],st.sel[1]);}catch{}if(hadFocus)ta.focus({preventScroll:true});}});
    docsEditorUpdate(st);
    if(!latex&&st.preview)docsPreview(st,true);
}
// The statement of a document (T007 slice 2, D107): the PDF it solves, kept with the
// document. "📌 Statement: …" opens it beside the editor; choosing a PDF in "Statement…"
// opens it and keeps it as the statement; "— no statement" clears it.
function docsStatementRef(meta){
    const s=meta?.statement;if(!s)return null;
    if(s.sha256)return {file:s.sha256,name:s.name};
    const a=(data?.artifacts||[]).find(x=>x.path===s.path);
    return data?.snapshot&&a?{snapshot:data.snapshot,path:a.path,blob:a.blob}:null;
}
function docsStatementName(meta){const s=meta?.statement;return s?(s.name||String(s.path).split('/').at(-1)):'';}
function docsOpenStatementOf(d){
    const meta=typeof d==='string'?docsMeta(d):d,ref=docsStatementRef(meta);if(!ref)return false;
    if(dockTabs().some(t=>t.kind==='editor'&&t.ref===meta.id))docsBeside({id:meta.id},'document',ref);else workspaceOpen('document',ref);
    return true;
}
async function docsSetStatement(id,source){
    let meta=docsMeta(id);if(!meta){await docsRefresh();meta=docsMeta(id);}if(!meta)return null;
    try{const r=await api('/api/documents/statement',{id,expected:meta.revision,source});
        const st=docsEditors.get(id);if(st?.meta){Object.assign(st.meta,{revision:r.revision,statement:r.statement});if(st.panel?.isConnected)docsEditorBuild(st.panel,st);}
        await docsRefresh();return r;}
    catch(e){docsNote(id,e.status===409?'conflict':e.status===429?'busy':'error');if(e.status===409)await docsRefresh();return null;}
}
function docsNote(id,key){const st=docsEditors.get(id);if(st){st.message=dsw(key);docsEditorUpdate(st);}else{docsSay(key);docsDrawAll();}}
function docsStatementControls(st){
    const m=st.meta,cid=m.course_id,out=[];
    if(m.statement){const ref=docsStatementRef(m),b=button(dsw('statementOf',docsStatementName(m)),()=>{if(!docsOpenStatementOf(m)){st.message=dsw('statementGone');docsEditorUpdate(st);}});
        b.dataset.docsStatementOpen=st.id;b.disabled=!ref;if(!ref)b.title=dsw('statementGone');out.push(b);}
    const items=[];
    if(cid){
        for(const a of (data?.artifacts||[]))if(a.course_id===cid&&a.path.toLowerCase().endsWith('.pdf'))items.push({score:(String(a.year)===m.year?2:0)+(a.period===m.period?1:0),label:a.path.split('/').slice(-2).join('/'),ref:{snapshot:data.snapshot,path:a.path,blob:a.blob},source:{public:{path:a.path,blob:a.blob}}});
        for(const f of (typeof inboxFiles!=='undefined'&&inboxFiles?.attachments)||[])if(f.course_id===cid&&f.media==='pdf')items.push({score:3,label:'★ '+f.name,ref:{file:f.sha256,name:f.name},source:{file:{sha256:f.sha256,name:f.name}}});
    }
    if(!items.length&&!m.statement)return cid?[docsStatementEmpty()]:out;
    items.sort((a,b)=>b.score-a.score||a.label.localeCompare(b.label));
    const s=node('select');s.setAttribute('aria-label',dsw('statement'));s.dataset.docsStatement='1';
    const first=node('option',items.length?dsw('statement'):dsw('statementNone'));first.value='';s.append(first);
    items.slice(0,200).forEach((it,k)=>{const o=node('option',it.label);o.value=String(k);s.append(o);});
    if(m.statement){const o=node('option',dsw('statementClear'));o.value='clear';s.append(o);}
    s.onchange=()=>{const v=s.value;s.value='';if(v==='clear'){docsSetStatement(st.id,null);return;}const it=items[+v];if(!it)return;docsBeside(st,'document',it.ref);docsSetStatement(st.id,it.source);};
    out.push(s);return out;
}
function docsStatementEmpty(){const s=node('select');s.setAttribute('aria-label',dsw('statement'));s.dataset.docsStatement='1';const o=node('option',dsw('statementNone'));o.value='';s.append(o);s.disabled=true;return s;}
// Opens a view in the dock group next to the editor (or brings an open one forward).
function docsBeside(st,kind,ref){
    const editor=dockTabs().find(t=>t.kind==='editor'&&t.ref===st.id);
    const side=editor&&dockGroupOf(editor.id)?.id==='right'?'left':'right';
    dockOpen(kind,ref);
    const opened=dockFocus;
    if(editor&&opened&&dockGroupOf(opened)?.id!==side&&['left','right'].includes(dockGroupOf(editor.id)?.id))dockMove(opened,side);
}
function docsEditorUpdate(st){
    const ui=st.ui;if(!ui||!ui.ta?.isConnected)return;
    let text,cls='';
    if(st.conflict){text=dsw('conflict');cls='docs-bad';}
    else if(st.error==='tooLarge'){text=dsw('tooLarge');cls='docs-bad';}
    else if(st.error==='saveFailed'){text=dsw('saveFailed');cls='docs-bad';}
    else if(st.saving)text=dsw('saving');
    else if(st.dirty)text=dsw('unsaved');
    else text=dsw('saved')+(st.path?' · '+st.path:'');
    ui.status.textContent=text;ui.status.className='docs-status '+cls;ui.status.dataset.state=st.conflict?'conflict':st.saving?'saving':st.dirty?'dirty':'saved';
    ui.conflict.replaceChildren();
    if(st.conflict){ui.conflict.append(node('span',dsw('conflict')+' '),button(dsw('reloadDisk'),()=>docsResolve(st,false)),button(dsw('keepMine'),()=>docsResolve(st,true)));}
    ui.message.replaceChildren();
    if(st.message)ui.message.append(node('span',st.message));
    // KaTeX is installed only on an explicit click (D102); the click can happen right here.
    if(st.mathMissing&&st.meta?.format==='markdown'&&st.preview){
        const job=docsTex?.assets?.job,a=docsTex?.assets;
        if(job?.state==='running')ui.message.append(node('span',dsw('installing',job.step||'…')));
        else{const b=button(dsw('mathInstall'),docsInstall);b.dataset.docsMathInstall='1';b.disabled=!connected;
            ui.message.append(node('span',(st.message?' ':'')+dsw('mathRaw')+' '),b);
            if(a)ui.message.append(node('small',' '+dsw('mathNote').replace('{n}',docsSize(a.download_bytes)).replace('{h}',a.hosts.join(', '))));
            if(job?.state==='failed')ui.message.append(node('span',' '+dsw('installFailed',job.error||'?')));}
    }
    if(st.picture)docsPictureAsk(st,ui);  // D395
    if(st.image){ui.message.append(node('span',dsw('imageAdded',st.image)+' '),button(dsw('insert'),()=>docsInsert(st,'\\includegraphics[width=0.7\\textwidth]{'+st.image+'}')));
        if(st.imageFile&&typeof imgtexOpenWith==='function'){const r=button(itw('asEquation'),()=>imgtexOpenWith([st.imageFile],st));r.dataset.docsReadEquation='1';ui.message.append(' ',r);}}  // D386
    if(st.meta?.format==='latex'){
        const tex=docsTex?.tex,none=tex&&!tex.engines.length;
        ui.compile.disabled=st.compiling||!connected||none;ui.clean.disabled=ui.compile.disabled;ui.stop.disabled=!st.compiling;
        ui.pdf.disabled=!(st.result?.pdf||st.meta.pdf);ui.engine.disabled=st.compiling;
        docsResults(st,none);
    }
}
function docsResults(st,none){
    const box=st.ui.results;box.replaceChildren();
    const el=(tag,text,cls)=>{const e=node(tag,text);if(cls)e.className=cls;return e;};
    if(none){box.append(el('p',dsw('noTex'),'docs-warn'));}
    if(st.compiling){const p=el('p',dsw('running',st.step||'…'),'docs-running');p.dataset.compileState='running';box.append(p);return;}
    const r=st.result;if(!r)return;
    const steps=r.steps.join(' → ');
    const p=el('p',r.ok?dsw('ok',r.seconds).replace('{s}',steps):dsw('failed',r.seconds),r.ok?'docs-ok':'docs-bad');p.dataset.compileState=r.ok?'ok':'failed';box.append(p);
    if(st.editedSince)box.append(el('p',dsw('stale'),'docs-facts'));
    if(r.errors.length){box.append(el('h4',dsw('errors')));const ul=el('ul','','docs-errors');
        for(const e of r.errors){const li=el('li');li.dataset.line=e.line||'';
            if(e.file&&e.line){const where=button(dsw('where').replace('{f}',e.file).replace('{l}',e.line),()=>docsGoto(st,e.file,e.line));where.className='docs-where';li.append(where);}
            li.append(el('div',e.message,'docs-msg'));if(e.context)li.append(el('code',e.context));
            const hint=e.hint?.[lang==='el'?'el':'en'];if(hint)li.append(el('div',hint,'docs-hint'));ul.append(li);}
        box.append(ul);}
    if(r.warnings.length){const d=node('details');d.append(node('summary',dsw('warnings')+' ('+r.warnings.length+')'));const ul=node('ul');for(const w of r.warnings)ul.append(node('li',w));d.append(ul);box.append(d);}
    if(r.log){const d=node('details');d.append(node('summary',dsw('log')));const pre=el('pre',r.log,'docs-log');d.append(pre);box.append(d);}
}

// ------------------------------------------------------------------ saving
function docsDirty(st){
    st.dirty=true;st.editedSince=!!st.result;if(!st.firstDirty)st.firstDirty=Date.now();
    clearTimeout(st.timer);
    const wait=Math.max(0,Math.min(DOCS_SAVE.debounce,DOCS_SAVE.maxWait-(Date.now()-st.firstDirty)));
    st.timer=setTimeout(()=>docsSave(st),wait);docsEditorUpdate(st);
}
async function docsSave(st){
    clearTimeout(st.timer);
    if(st.saving){st.again=true;return st.saving;}
    if(!st.dirty||st.conflict||!st.path||st.base===null)return;
    const sent=st.content,path=st.path;
    st.saving=(async()=>{
        try{const r=await api('/api/documents/write',{id:st.id,path,content:sent,base:st.base});
            if(st.path===path){st.base=r.sha256;st.dirty=st.content!==sent;}st.error='';if(!st.dirty)st.firstDirty=0;}
        catch(e){if(e.status===409)st.conflict=true;else if(e.status===413)st.error='tooLarge';else{st.error='saveFailed';clearTimeout(st.timer);st.timer=setTimeout(()=>docsSave(st),DOCS_SAVE.retry);}}
        finally{st.saving=null;}
        docsEditorUpdate(st);
        if(st.again){st.again=false;if(st.dirty&&!st.conflict)return docsSave(st);}
    })();
    return st.saving;
}
async function docsFlush(st){if(st.saving)await st.saving;if(st.dirty&&!st.conflict)await docsSave(st);if(st.saving)await st.saving;return !st.dirty;}
async function docsFlushAll(){let ok=true;for(const st of docsEditors.values())if(!(await docsFlush(st)))ok=false;return ok;}
function docsUnsaved(){return [...docsEditors.values()].some(st=>st.dirty||st.saving);}
// dockClose asks first: an editor with unsaved text saves, then closes itself.
function docsMayClose(t){
    const st=docsEditors.get(t.ref);if(!st||(!st.dirty&&!st.saving))return true;
    docsFlush(st).then(ok=>{if(ok){const g=dockGroupOf(t.id);if(g)dockClose(g,t);}else docsEditorUpdate(st);});
    return false;
}
async function docsResolve(st,keepMine){
    try{const r=await api('/api/documents/read',{id:st.id,path:st.path});
        st.base=r.sha256;st.conflict=false;
        if(keepMine){st.dirty=true;await docsSave(st);}
        else{st.content=r.content;st.dirty=false;if(st.ui?.ta)st.ui.ta.value=r.content;if(st.meta.format==='markdown')docsPreview(st,true);}
    }catch{st.error='saveFailed';}
    docsEditorUpdate(st);
}
function docsInsert(st,text){
    const ta=st.ui?.ta;if(!ta)return;ta.focus();
    if(!ta.ownerDocument.execCommand?.('insertText',false,text))ta.setRangeText(text,ta.selectionStart,ta.selectionEnd,'end');
    st.content=ta.value;docsDirty(st);
}
function docsGoto(st,file,line){
    const go=()=>{const ta=st.ui?.ta;if(!ta)return;const lines=ta.value.split('\n');let pos=0;for(let k=0;k<Math.min(line-1,lines.length);k++)pos+=lines[k].length+1;
        ta.focus();ta.setSelectionRange(pos,pos+(lines[line-1]||'').length);
        const h=parseFloat(getComputedStyle(ta).lineHeight)||18;ta.scrollTop=Math.max(0,(line-4)*h);st.sel=[ta.selectionStart,ta.selectionEnd];};
    if(file!==st.path&&st.files.some(f=>f.path===file&&f.kind==='text'))docsFlush(st).then(()=>docsLoad(st,file)).then(go);else go();
}

// --------------------------------------------------------------- Markdown preview
function docsPreview(st,now=false){
    clearTimeout(st.previewTimer);
    const run=async()=>{const box=st.ui?.preview;if(!box||!box.isConnected)return;
        const t0=performance.now(),cover=typeof dtCoverShown==='function'?dtCoverShown(st):null;
        box.replaceChildren(...(cover?[dtCoverSheet(box.ownerDocument,cover)]:[]),mdRender(st.content,box.ownerDocument));
        docsFigures(st,box);  // D395: the pictures of the solution's folder, loaded beside the math
        const r=await mdMath(box);st.math={...r,ms:Math.round(performance.now()-t0)};box.dataset.math=String(r.math);box.dataset.katex=String(r.katex);
        st.mathMissing=!!(r.math&&!r.katex);docsEditorUpdate(st);};
    if(now)run();else st.previewTimer=setTimeout(run,200);
}
// "Print / PDF" prints a copy of the preview (cover sheet first, T007 slice 3) in a container
// of its own at the top of the page, with everything else hidden: printed in place, the
// preview was clipped by the dock group (position:relative, overflow:hidden) to one page
// (found in slice 3 with a real print to PDF).
function docsPrint(st){
    const box=st.ui?.preview;if(!box)return;const doc=box.ownerDocument,win=doc.defaultView;
    doc.getElementById('docs-print-root')?.remove();
    const root=doc.createElement('div');root.id='docs-print-root';root.className='md-preview';
    root.append(...[...box.childNodes].map(n=>n.cloneNode(true)));
    doc.body.append(root);doc.body.classList.add('docs-printing');
    const done=()=>{doc.body.classList.remove('docs-printing');root.remove();win.removeEventListener('afterprint',done);};
    win.addEventListener('afterprint',done);win.print();
}

// ------------------------------------------------------------------ LaTeX
async function docsCompile(st,clean){
    if(st.compiling)return;
    if(!(await docsFlush(st)))return;
    st.compiling=true;st.step='';docsEditorUpdate(st);
    try{const r=await api('/api/documents/compile',{id:st.id,engine:st.engine,clean});st.job=r.id;docsPoll(st);}
    catch(e){st.compiling=false;st.message=dsw(e.status===429?'busy':'error');docsEditorUpdate(st);}
}
function docsPoll(st){
    clearTimeout(st.pollTimer);
    st.pollTimer=setTimeout(async()=>{
        let s=null;try{s=await api('/api/documents/compile-status',{id:st.id});}catch{}
        if(s?.running&&s.running.id===st.job){st.step=s.running.step+' · '+s.running.elapsed+' s';docsEditorUpdate(st);docsPoll(st);return;}
        if(s?.result&&s.result.job===st.job){st.result=s.result;st.compiling=false;st.message='';st.editedSince=st.dirty;
            if(s.result.pdf){st.meta.pdf=s.result.pdf;docsShowPdf(st);}docsEditorUpdate(st);docsRefresh();return;}
        docsPoll(st);
    },400);
}
async function docsStop(st){if(st.job)try{await api('/api/documents/compile-cancel',{job:st.job});}catch{}}
function docsShowPdf(st){
    const sha=st.result?.pdf||st.meta.pdf;if(!sha)return;
    const ref={doc:st.id,pdf:sha,name:(st.meta.title.replace(/[\\/\u0000-\u001f\u007f]/g,'-').trim().slice(0,200)||'main')+'.pdf'};
    const open=dockTabs().find(t=>t.kind==='document'&&t.ref?.doc===st.id);
    if(open){if(open.ref.pdf!==sha){open.ref=ref;open.page=Math.max(1,open.page||1);dockUnmount(open.id);}open.visible=true;dockActivate(dockGroupOf(open.id).id,open.id);return;}
    docsBeside(st,'document',ref);
}
// D395 (I3, D370 §3.3 entry 2): the pictures of a Markdown solution. `![](figures/x.png)` is drawn in the preview from the document's own
// folder (POST /api/documents/figure: PNG or JPEG only, the type sniffed by the engine), kept as a blob URL for the life of the page.
const docsFigureUrls=new Map();  // `${doc}/${path}` -> {at, url, promise}
function docsFigureUrl(id,path){
    const key=id+'/'+path,hit=docsFigureUrls.get(key);
    if(hit&&(hit.url||Date.now()-hit.at<5000))return hit.promise;  // a missing file is asked again after 5 s, not at every key stroke
    const entry={at:Date.now(),url:null};
    entry.promise=fetch('/api/documents/figure',{method:'POST',cache:'no-store',credentials:'omit',body:JSON.stringify({id,path}),
        headers:{'X-DesMou-Session':session,'Content-Type':'application/json'}}).then(async r=>{if(!r.ok)throw Error('figure');entry.url=URL.createObjectURL(await r.blob());return entry.url;});
    entry.promise.catch(()=>{});docsFigureUrls.set(key,entry);return entry.promise;
}
async function docsFigures(st,box){
    for(const span of [...box.querySelectorAll('[data-figure]')]){
        const path=span.dataset.figure;
        try{
            const url=await docsFigureUrl(st.id,path);
            if(!span.isConnected)continue;  // the preview was drawn again meanwhile
            const img=box.ownerDocument.createElement('img');img.className='md-figure';img.src=url;img.dataset.figure=path;
            img.alt=span.textContent.replace(/^🖼 /,'');if(span.dataset.line)img.dataset.line=span.dataset.line;
            span.replaceWith(img);
        }catch{span.title=dsw('figureMissing');span.classList.add('md-missing');}
    }
    box.dataset.figures=String(box.querySelectorAll('img.md-figure').length);
}
// A picture dropped on a Markdown source, or pasted on any source, asks one small question: a figure of the solution, or an equation to read.
function docsPicture(st,files){
    const file=files?.[0];if(!file){st.message=itw('notImage');st.picture=null;docsEditorUpdate(st);return;}
    st.picture=file;st.message='';docsEditorUpdate(st);
}
function docsPictureAsk(st,ui){
    const file=st.picture;if(!file)return;
    const box=node('span');box.className='docs-picture';box.dataset.docsPicture='1';
    box.append(node('span',dsw('pictureAsk').replace('{n}',()=>file.name||'image')+' '));
    if(/^image\/(png|jpeg)$/.test(file.type||'')){  // the engine keeps PNG and JPEG; a WebP, GIF or BMP can only be read as an equation
        const f=button(dsw('asFigure'),()=>{st.picture=null;docsAddFigure(st,file);});f.dataset.docsAsFigure='1';box.append(f,' ');}
    if(typeof imgtexOpenWith==='function'){const r=button(dsw('asEquation'),()=>{st.picture=null;imgtexOpenWith([file],st);docsEditorUpdate(st);});r.dataset.docsAsEquation='1';box.append(r,' ');}
    box.append(button(dsw('cancel'),()=>{st.picture=null;docsEditorUpdate(st);}));
    ui.message.append(' ',box);
}
// Save the picture beside the document and, in a Markdown solution, put `![](figures/…)` at the caret (a LaTeX one offers the Insert button, as before).
async function docsAddFigure(st,file){
    await docsAddImage(st,file);
    if(st.image&&st.meta?.format==='markdown'){const path=st.image;st.image=null;
        const ta=st.ui?.ta,before=ta?ta.value.slice(0,ta.selectionStart):'';  // a picture is a paragraph of its own: a blank line before and after
        docsInsert(st,(before===''||before.endsWith('\n\n')?'':before.endsWith('\n')?'\n':'\n\n')+'![]('+path+')\n\n');if(st.preview)docsPreview(st,true);docsEditorUpdate(st);}
}
async function docsAddImage(st,file){
    st.image=null;st.imageFile=/^image\//.test(file?.type||'')?file:null;  // D386: kept for «read it as an equation»
    if(!file||file.size>16*1024*1024||!/\.(png|jpe?g|pdf)$/i.test(file.name)){st.message=dsw('imageFailed');docsEditorUpdate(st);return;}
    try{const r=await fetch('/api/documents/import',{method:'POST',cache:'no-store',credentials:'omit',body:file,
            headers:{'X-DesMou-Session':session,'Content-Type':'application/octet-stream','X-DesMou-Name':encodeURIComponent(file.name),'X-DesMou-Document':st.id}});
        if(!r.ok)throw Error('import');const out=await r.json();st.image=out.path;st.message='';
        const info=await api('/api/documents/files',{id:st.id});st.files=info.files;}
    catch{st.message=dsw('imageFailed');}
    docsEditorUpdate(st);
}
function docsLabels(){if(docsLive(docsPanels)||docsLive(docsCourseBoxes))docsDrawAll();for(const st of docsEditors.values())if(st.panel?.isConnected)docsEditorBuild(st.panel,st);}
