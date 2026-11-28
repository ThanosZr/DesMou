'use strict';
// T007 slice 1 (USER D099): the study workspace's private documents. A "Documents" view
// (kind docs) lists the person's solution drafts and LaTeX projects, creates new ones
// (Markdown or LaTeX solution, NTUA ECE thesis template), shows whether LaTeX is installed
// with install guides, and installs the pinned offline assets (KaTeX, thesis template) only
// on an explicit click. An editor view (kind editor, ref = document id) edits one document:
// autosave with a SHA-256 guard (a stale write is a conflict, never an overwrite), Markdown
// preview with offline math (web/markdown.js), LaTeX compile only on the person's click with
// errors at file:line, and the PDF and the exam statement in views beside it.
const docsWords={en:{title:'Documents',intro:'Your private solution drafts and LaTeX projects. They stay on this computer; nothing is sent anywhere.',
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
    preview:'Preview',previewHide:'Hide preview',previewShow:'Show preview',print:'Print / PDF',mathRaw:'Math shown as TeX: install the offline files in Documents.',
    statement:'Statement…',statementNone:'No PDF of this course in the local cache or your files.',file:'File',
    compile:'Compile',clean:'Clean compile',stop:'Stop',engine:'Engine',pdf:'Show PDF',addImage:'Add image…',imageAdded:'Added {n}. Insert it with the button or write \\includegraphics{…}.',insert:'Insert at cursor',imageFailed:'Only .png, .jpg or .pdf up to 16 MiB.',
    running:'Compiling: {n}',ok:'✓ Done in {n} s ({s})',failed:'✗ The compile stopped ({n} s)',errors:'Errors',warnings:'Warnings',log:'Full log',noTex:'Install LaTeX to compile (see Documents → LaTeX on this computer).',
    stale:'Edited since the last compile.',where:'{f}, line {l}',shortcuts:'Ctrl+S save · Ctrl+Enter {n}',refresh:'refresh preview',docMissing:'This document no longer exists.',
    courseDocs:'Your solutions',courseNone:'No solution drafts for this course yet.',courseMd:'New solution (Markdown)',courseTex:'New solution (LaTeX)',pdfName:'PDF',pdfSource:'Compiled PDF of your private document (last successful compile)',
    exitUnsaved:'A document could not be saved. Exit anyway?',thesisDefault:'Diploma thesis'},
el:{title:'Έγγραφα',intro:'Τα ιδιωτικά σου πρόχειρα λύσεων και έργα LaTeX. Μένουν σε αυτόν τον υπολογιστή· τίποτα δεν στέλνεται πουθενά.',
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
    preview:'Προεπισκόπηση',previewHide:'Απόκρυψη προεπισκόπησης',previewShow:'Εμφάνιση προεπισκόπησης',print:'Εκτύπωση / PDF',mathRaw:'Τα μαθηματικά φαίνονται ως TeX: εγκατάστησε τα offline αρχεία στα Έγγραφα.',
    statement:'Εκφώνηση…',statementNone:'Δεν υπάρχει PDF αυτού του μαθήματος στην τοπική cache ή στα αρχεία σου.',file:'Αρχείο',
    compile:'Μεταγλώττιση',clean:'Καθαρή μεταγλώττιση',stop:'Διακοπή',engine:'Μηχανή',pdf:'Προβολή PDF',addImage:'Προσθήκη εικόνας…',imageAdded:'Προστέθηκε το {n}. Βάλ’ το με το κουμπί ή γράψε \\includegraphics{…}.',insert:'Εισαγωγή στη θέση του κέρσορα',imageFailed:'Μόνο .png, .jpg ή .pdf έως 16 MiB.',
    running:'Μεταγλώττιση: {n}',ok:'✓ Έτοιμο σε {n} s ({s})',failed:'✗ Η μεταγλώττιση σταμάτησε ({n} s)',errors:'Σφάλματα',warnings:'Προειδοποιήσεις',log:'Πλήρες log',noTex:'Εγκατάστησε LaTeX για μεταγλώττιση (Έγγραφα → LaTeX στον υπολογιστή σου).',
    stale:'Έχει αλλάξει από την τελευταία μεταγλώττιση.',where:'{f}, γραμμή {l}',shortcuts:'Ctrl+S αποθήκευση · Ctrl+Enter {n}',refresh:'ανανέωση προεπισκόπησης',docMissing:'Αυτό το έγγραφο δεν υπάρχει πια.',
    courseDocs:'Οι λύσεις σου',courseNone:'Δεν υπάρχουν ακόμη πρόχειρα λύσεων για αυτό το μάθημα.',courseMd:'Νέα λύση (Markdown)',courseTex:'Νέα λύση (LaTeX)',pdfName:'PDF',pdfSource:'PDF του ιδιωτικού σου εγγράφου (τελευταία επιτυχής μεταγλώττιση)',
    exitUnsaved:'Κάποιο έγγραφο δεν αποθηκεύτηκε. Έξοδος παρ’ όλα αυτά;',thesisDefault:'Διπλωματική εργασία'}};
const dsw=(k,n)=>{const s=(docsWords[typeof lang==='string'&&lang==='el'?'el':'en'][k])??k;return n===undefined?s:s.replace('{n}',String(n));};
const DOCS_SAVE={debounce:700,maxWait:4000,retry:3000};
const DOCS_LINUX=[['Debian / Ubuntu','sudo apt install texlive-xetex texlive-lang-greek texlive-latex-extra texlive-fonts-extra texlive-science texlive-pictures latexmk'],
    ['Fedora','sudo dnf install texlive-scheme-full'],['Arch','sudo pacman -S texlive texlive-langgreek']];
const docsPanels=new Set(),docsCourseBoxes=new Set(),docsEditors=new Map();
let docsList=null,docsTex=null,docsLoading=null,docsMessage='',docsConfirm=null,docsInstallTimer=0;
const docsForm={title:'',course:'',exam:'',problem:''};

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
        try{const [list,tex]=await Promise.all([api('/api/documents'),api('/api/tex')]);docsList=list;docsTex=tex;}
        catch(e){docsSay(e.status===429?'busy':'error');}
        finally{docsLoading=null;}
        docsDrawAll();
        if(dockTabs().some(t=>t.kind==='editor'))render(); // tab titles of editors not loaded yet
    })();
    return docsLoading;
}
function docsDrawAll(){
    if(docsLive(docsPanels))for(const p of docsPanels)docsDraw(p);
    if(docsLive(docsCourseBoxes))for(const b of docsCourseBoxes)docsCourseDraw(b);
    for(const st of docsEditors.values())docsEditorUpdate(st);
}

// ------------------------------------------------------------------ Documents view
function docsPanel(panel){docsPanels.add(panel);docsDraw(panel);if(!docsList)docsRefresh();}
function docsExamOptions(courseId){
    const rows=[...(data?.exams||[]),...(data?.artifacts||[])].filter(r=>r.course_id===courseId);
    const seen=new Map();
    for(const r of rows){const year=String(r.year??'?'),key=year+'\n'+(r.period||'');if(!seen.has(key))seen.set(key,{year,period:r.period||'',label:[r.raw_period||r.period,year==='?'?'':year].filter(Boolean).join(' ')});}
    return [...seen.values()].sort((a,b)=>b.year.localeCompare(a.year)||a.period.localeCompare(b.period));
}
function docsCourses(){return (typeof inboxCourses==='function'?inboxCourses():(data?.courses||[]));}
async function docsCreate(format,template,fields=docsForm){
    const course=fields.course||null,exam=course?docsExamOptions(course).find(e=>e.year+'\n'+e.period===fields.exam):null;
    const courseTitle=course?docsCourseTitle(course):'';
    const title=(fields.title||'').trim()||[courseTitle,exam?.label,fields.problem].filter(Boolean).join(' — ')||(template==='thesis'?dsw('thesisDefault'):dsw('newTitle'));
    try{
        const doc=await api('/api/documents/create',{title,format,template,course_id:course,course_title:courseTitle,year:exam?.year||'',period:exam?.period||'',
            exam_label:exam?.label||'',problem:(fields.problem||'').trim(),lang:lang==='el'?'el':'en'});
        if(fields===docsForm){docsForm.title='';docsForm.problem='';}
        docsMessage='';await docsRefresh();docsOpenEditor(doc.id);return doc;
    }catch(e){docsSay(e.status===404&&template==='thesis'?'thesisMissing':e.status===429?'busy':'error');docsDrawAll();return null;}
}
function docsOpenEditor(id){
    const open=dockTabs().find(t=>t.kind==='editor'&&t.ref===id);
    if(open){open.visible=true;dockActivate(dockGroupOf(open.id).id,open.id);return;}
    dockOpen('editor',id);
}
function docsDraw(panel){
    const fresh=panel.ownerDocument.createDocumentFragment(),el=(tag,text,cls)=>{const e=node(tag,text);if(cls)e.className=cls;return e;};
    const head=el('div','','docs-head');head.append(el('h2',dsw('title')),el('p',dsw('intro'),'docs-intro'));fresh.append(head);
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
    const bMd=button(dsw('newMd'),()=>docsCreate('markdown','solution')),bTex=button(dsw('newTex'),()=>docsCreate('latex','solution')),bTh=button(dsw('newThesis'),()=>docsCreate('latex','thesis'));
    bMd.dataset.docsNew='markdown';bTex.dataset.docsNew='latex';bTh.dataset.docsNew='thesis';bTh.disabled=!thesisReady;if(!thesisReady)bTh.title=dsw('thesisMissing');
    for(const b of [bMd,bTex,bTh])b.disabled=b.disabled||!connected;
    actions.append(bMd,bTex,bTh);form.append(actions);fresh.append(form);
    // List
    const list=el('div','','docs-card');list.append(el('h3',dsw('yours')));
    const docs=(docsList?.documents||[]).slice().sort((a,b)=>(b.updated||0)-(a.updated||0));
    if(!docsList)list.append(el('p',dsw('loading')));else if(!docs.length)list.append(el('p',dsw('empty'),'docs-empty'));
    const ul=el('ul','','docs-list');
    for(const d of docs){
        const li=el('li');li.dataset.doc=d.id;
        const name=el('span',d.title,'docs-name');
        const facts=[dsw('f_'+d.format)+' · '+dsw('t_'+d.template),docsCourseTitle(d.course_id),[d.period,d.year].filter(Boolean).join(' '),d.problem,d.updated?dsw('updated',docsWhen(d.updated)):'',d.pdf?dsw('hasPdf'):''].filter(Boolean).join(' · ');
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
        const row=el('div','','docs-row');row.append(open,del);
        if(confirming){const keep=button(dsw('keep'),()=>{docsConfirm=null;docsDraw(panel);});row.append(keep);}
        li.append(name,el('span',facts,'docs-facts'),row);ul.append(li);
    }
    list.append(ul);fresh.append(list);
    fresh.append(docsTexCard(panel),docsAssetsCard(panel));
    panel.replaceChildren(fresh);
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
    const row=node('div');row.className='docs-row';row.append(md,tex);box.append(row);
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
    ui.statement=docsStatementSelect(st);if(ui.statement)bar.append(ui.statement);
    ui.conflict=el('div','','docs-conflict');ui.conflict.setAttribute('role','alert');
    ui.message=el('div','','docs-message');
    const body=el('div','','docs-body'+(latex?' docs-latex':st.preview?' docs-split':''));
    const ta=node('textarea');ta.className='docs-source';ta.spellcheck=false;ta.value=st.content;ta.setAttribute('aria-label',m.title+' · '+st.path);ta.dataset.docsSource=st.path;
    ta.addEventListener('input',()=>{st.content=ta.value;docsDirty(st);if(!latex&&st.preview)docsPreview(st);});
    ta.addEventListener('keydown',e=>{
        if((e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='s'){e.preventDefault();docsSave(st);}
        else if((e.ctrlKey||e.metaKey)&&e.key==='Enter'){e.preventDefault();if(latex)docsCompile(st,false);else docsPreview(st,true);}});
    const remember=()=>{st.sel=[ta.selectionStart,ta.selectionEnd];st.scroll=ta.scrollTop;};
    ta.addEventListener('select',remember);ta.addEventListener('keyup',remember);ta.addEventListener('mouseup',remember);ta.addEventListener('scroll',()=>{st.scroll=ta.scrollTop;});
    if(latex){ta.addEventListener('dragover',e=>{if([...(e.dataTransfer?.types||[])].includes('Files')){e.preventDefault();e.stopPropagation();e.dataTransfer.dropEffect='copy';}});
        ta.addEventListener('drop',e=>{if(!e.dataTransfer?.files?.length)return;e.preventDefault();e.stopPropagation();docsAddImage(st,e.dataTransfer.files[0]);});}
    ui.ta=ta;body.append(ta);
    if(latex){ui.results=el('div','','docs-results');ui.results.setAttribute('aria-label',dsw('compile'));body.append(ui.results);}
    else if(st.preview){ui.preview=el('div','','md-preview docs-print');ui.preview.setAttribute('aria-label',dsw('preview'));ui.preview.tabIndex=0;body.append(ui.preview);}
    const foot=el('p',dsw('shortcuts',latex?dsw('compile').toLowerCase():dsw('refresh')),'docs-foot');
    panel.replaceChildren(head,bar,ui.conflict,ui.message,body,foot);
    st.ui=ui;
    requestAnimationFrame(()=>{if(ta.isConnected){ta.scrollTop=st.scroll;try{ta.setSelectionRange(st.sel[0],st.sel[1]);}catch{}if(hadFocus)ta.focus({preventScroll:true});}});
    docsEditorUpdate(st);
    if(!latex&&st.preview)docsPreview(st,true);
}
function docsStatementSelect(st){
    const cid=st.meta.course_id;if(!cid)return null;
    const items=[];
    for(const a of (data?.artifacts||[]))if(a.course_id===cid&&a.path.toLowerCase().endsWith('.pdf'))items.push({score:(String(a.year)===st.meta.year?2:0)+(a.period===st.meta.period?1:0),label:a.path.split('/').slice(-2).join('/'),ref:{snapshot:data.snapshot,path:a.path,blob:a.blob}});
    for(const f of (typeof inboxFiles!=='undefined'&&inboxFiles?.attachments)||[])if(f.course_id===cid&&f.media==='pdf')items.push({score:3,label:'★ '+f.name,ref:{file:f.sha256,name:f.name}});
    items.sort((a,b)=>b.score-a.score||a.label.localeCompare(b.label));
    const s=node('select');s.setAttribute('aria-label',dsw('statement'));s.dataset.docsStatement='1';
    const first=node('option',items.length?dsw('statement'):dsw('statementNone'));first.value='';s.append(first);
    items.slice(0,200).forEach((it,k)=>{const o=node('option',it.label);o.value=String(k);s.append(o);});
    s.disabled=!items.length;
    s.onchange=()=>{const it=items[+s.value];s.value='';if(it)docsBeside(st,'document',it.ref);};
    return s;
}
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
    if(st.image){ui.message.append(node('span',dsw('imageAdded',st.image)+' '),button(dsw('insert'),()=>docsInsert(st,'\\includegraphics[width=0.7\\textwidth]{'+st.image+'}')));}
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
        const t0=performance.now();box.replaceChildren(mdRender(st.content,box.ownerDocument));
        const r=await mdMath(box);st.math={...r,ms:Math.round(performance.now()-t0)};box.dataset.math=String(r.math);box.dataset.katex=String(r.katex);
        st.message=r.math&&!r.katex?dsw('mathRaw'):'';docsEditorUpdate(st);};
    if(now)run();else st.previewTimer=setTimeout(run,200);
}
function docsPrint(st){
    const box=st.ui?.preview;if(!box)return;const doc=box.ownerDocument,win=doc.defaultView;
    doc.body.classList.add('docs-printing');box.classList.add('docs-print-target');
    const done=()=>{doc.body.classList.remove('docs-printing');box.classList.remove('docs-print-target');win.removeEventListener('afterprint',done);};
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
async function docsAddImage(st,file){
    st.image=null;
    if(!file||file.size>16*1024*1024||!/\.(png|jpe?g|pdf)$/i.test(file.name)){st.message=dsw('imageFailed');docsEditorUpdate(st);return;}
    try{const r=await fetch('/api/documents/import',{method:'POST',cache:'no-store',credentials:'omit',body:file,
            headers:{'X-DesMou-Session':session,'Content-Type':'application/octet-stream','X-DesMou-Name':encodeURIComponent(file.name),'X-DesMou-Document':st.id}});
        if(!r.ok)throw Error('import');const out=await r.json();st.image=out.path;st.message='';
        const info=await api('/api/documents/files',{id:st.id});st.files=info.files;}
    catch{st.message=dsw('imageFailed');}
    docsEditorUpdate(st);
}
function docsLabels(){if(docsLive(docsPanels)||docsLive(docsCourseBoxes))docsDrawAll();for(const st of docsEditors.values())if(st.panel?.isConnected)docsEditorBuild(st.panel,st);}
