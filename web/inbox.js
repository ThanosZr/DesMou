'use strict';
// R56 downloads Inbox (T006-A iteration 11, USER choice). One private folder that the DesMou
// Forum window downloads into, and that a person can drop or import files into. DesMou lists
// it (desmou/api/inbox.py) and never opens or runs a file by itself: each action is explicit:
// preview a PDF in the sandboxed renderer, attach a file to a course (a private copy), or
// discard it. File names are shown as text only. Polling is bounded: every 3 s while the
// Forum window is open, every 10 s while an Inbox view is shown, otherwise not at all.
const INBOX_MAX=64*1024*1024; // = desmou.api.inbox.MAX_FILE
const inboxWords={en:{title:'Inbox',intro:'Files you download in the DesMou Forum window, or drop here. DesMou never opens or runs a file by itself: preview a PDF, attach a file to a course, or discard it.',
    drop:'Drop files here, or choose files…',dropHint:'You can also drop files anywhere in DesMou.',choose:'Choose files',folder:'Folder',reveal:'Show folder',refresh:'Refresh',empty:'The Inbox is empty.',
    modeBrowser:'Forum links open in your browser. Files you download there can be dropped here.',useWindow:'Use the DesMou Forum window',
    running:'Forum window: open ({n} profile). Its downloads come here.',closed:'Forum window: closed.',p_temporary:'temporary',p_kept:'kept sign-in',
    openForum:'Open the Forum window',forget:'Forget the Forum sign-in',forgotten:'The stored Forum sign-in was deleted.',forgetBusy:'Close the Forum window first.',noBrowser:'The Forum window needs the Chromium browser that DesMou started with; links open in your browser instead.',
    preview:'Preview',attach:'Attach to a course…',attachNow:'Attach',cancel:'Cancel',discard:'Discard',confirm:'Discard for good?',keep:'Keep',
    course:'Course',year:'Year',period:'Period',problem:'Problem (optional, e.g. Θέμα 3)',any:'—',attached:'Attached: {n}',attachedOk:'Attached as a private copy.',duplicate:'Already attached there.',
    discarded:'Discarded.',imported:'Added to the Inbox: {n}',tooLarge:'Too large for the Inbox (at most 64 MiB): {n}',error:'The Inbox request failed.',busy:'Busy, try again.',
    s_settling:'still being written…',s_pending:'checking…',s_too_large:'over 64 MiB: listed only',s_unreadable:'cannot be read',s_empty:'empty file',
    w_runnable:'a program or script: DesMou never runs it',w_mismatch:'the name and the content disagree (PDF)',
    m_pdf:'PDF',m_image:'image',m_document:'document',m_archive:'archive',m_text:'text',m_program:'program',m_other:'file',
    from:'from {n}',fromForum:'from the Forum',skipped:'{n} other file(s) not listed (name not valid text, or over the limit).',
    yourFiles:'Your files',noFiles:'No files yet. Attach files from the Inbox.',openInbox:'Open the Inbox',remove:'Remove',removeConfirm:'Remove the private copy?',removed:'Removed.',privateSource:'File on this device (Inbox, attached, or opened from the GitHub list)',deviceSource:'File on this device (Inbox or attached)',
    forumCard:'Inbox',forumCardText:'Downloads of the Forum window go to the Inbox; you can also drop files there.',forumCardBrowser:'Choose the DesMou Forum window in Settings to have downloads go to the Inbox, or drop files into the Inbox.',
    asStatement:'Statement of a solution…',toFigures:'Into a LaTeX solution…',mdNew:'New Markdown solution…',document:'Document',setStatement:'Use as statement',addFigure:'Add to figures/',create:'Create',
    noDocs:'No documents yet: create one in Documents.',noLatex:'No LaTeX solution yet: create one in Documents.',statementOk:'Statement of “{n}” set; it opens beside the editor.',figureOk:'Added {n}.',mdOk:'New solution: {n}',
    mdTooLarge:'Too large to edit (at most 1 MiB).',statementOf:'Statement of: {n}',optional:'(optional)'},
el:{title:'Εισερχόμενα (Inbox)',intro:'Αρχεία που κατεβάζεις στο παράθυρο Forum του DesMou ή που αφήνεις εδώ. Το DesMou δεν ανοίγει και δεν εκτελεί ποτέ μόνο του ένα αρχείο: προβολή PDF, επισύναψη σε μάθημα ή απόρριψη.',
    drop:'Άφησε αρχεία εδώ ή διάλεξε αρχεία…',dropHint:'Μπορείς να αφήσεις αρχεία και οπουδήποτε στο DesMou.',choose:'Επιλογή αρχείων',folder:'Φάκελος',reveal:'Εμφάνιση φακέλου',refresh:'Ανανέωση',empty:'Τα Εισερχόμενα είναι άδεια.',
    modeBrowser:'Οι σύνδεσμοι του Forum ανοίγουν στον browser σου. Όσα κατεβάζεις εκεί μπορείς να τα αφήσεις εδώ.',useWindow:'Χρήση του παραθύρου Forum του DesMou',
    running:'Παράθυρο Forum: ανοιχτό (profile: {n}). Οι λήψεις του έρχονται εδώ.',closed:'Παράθυρο Forum: κλειστό.',p_temporary:'προσωρινό',p_kept:'με αποθηκευμένη σύνδεση',
    openForum:'Άνοιγμα του παραθύρου Forum',forget:'Διαγραφή της σύνδεσης στο Forum',forgotten:'Η αποθηκευμένη σύνδεση στο Forum διαγράφηκε.',forgetBusy:'Κλείσε πρώτα το παράθυρο Forum.',noBrowser:'Το παράθυρο Forum χρειάζεται τον Chromium browser με τον οποίο ξεκίνησε το DesMou· οι σύνδεσμοι ανοίγουν στον browser σου.',
    preview:'Προβολή',attach:'Επισύναψη σε μάθημα…',attachNow:'Επισύναψη',cancel:'Άκυρο',discard:'Απόρριψη',confirm:'Οριστική απόρριψη;',keep:'Κράτησέ το',
    course:'Μάθημα',year:'Έτος',period:'Περίοδος',problem:'Θέμα (προαιρετικά, π.χ. Θέμα 3)',any:'—',attached:'Επισυνάφθηκε: {n}',attachedOk:'Επισυνάφθηκε ως ιδιωτικό αντίγραφο.',duplicate:'Είναι ήδη επισυναμμένο εκεί.',
    discarded:'Απορρίφθηκε.',imported:'Προστέθηκε στα Εισερχόμενα: {n}',tooLarge:'Πολύ μεγάλο για τα Εισερχόμενα (έως 64 MiB): {n}',error:'Το αίτημα των Εισερχομένων απέτυχε.',busy:'Απασχολημένο, δοκίμασε ξανά.',
    s_settling:'γράφεται ακόμη…',s_pending:'έλεγχος…',s_too_large:'πάνω από 64 MiB: μόνο στη λίστα',s_unreadable:'δεν διαβάζεται',s_empty:'κενό αρχείο',
    w_runnable:'πρόγραμμα ή script: το DesMou δεν το εκτελεί ποτέ',w_mismatch:'το όνομα και το περιεχόμενο διαφωνούν (PDF)',
    m_pdf:'PDF',m_image:'εικόνα',m_document:'έγγραφο',m_archive:'συμπιεσμένο',m_text:'κείμενο',m_program:'πρόγραμμα',m_other:'αρχείο',
    from:'από {n}',fromForum:'από το Forum',skipped:'{n} ακόμη αρχείο(α) δεν εμφανίζονται (όνομα μη έγκυρο κείμενο ή πάνω από το όριο).',
    yourFiles:'Τα αρχεία σου',noFiles:'Δεν υπάρχουν ακόμη αρχεία. Επισύναψε αρχεία από τα Εισερχόμενα.',openInbox:'Άνοιγμα των Εισερχομένων',remove:'Αφαίρεση',removeConfirm:'Αφαίρεση του ιδιωτικού αντιγράφου;',removed:'Αφαιρέθηκε.',privateSource:'Αρχείο σε αυτή τη συσκευή (Εισερχόμενα, επισύναψη ή άνοιγμα από τη λίστα του GitHub)',deviceSource:'Αρχείο σε αυτή τη συσκευή (Εισερχόμενα ή επισύναψη)',
    forumCard:'Εισερχόμενα',forumCardText:'Οι λήψεις του παραθύρου Forum πηγαίνουν στα Εισερχόμενα· μπορείς επίσης να αφήσεις αρχεία εκεί.',forumCardBrowser:'Διάλεξε το παράθυρο Forum του DesMou στις Ρυθμίσεις για να πηγαίνουν οι λήψεις στα Εισερχόμενα, ή άφησε αρχεία στα Εισερχόμενα.',
    asStatement:'Εκφώνηση λύσης…',toFigures:'Σε λύση LaTeX…',mdNew:'Νέα λύση Markdown…',document:'Έγγραφο',setStatement:'Ορισμός ως εκφώνηση',addFigure:'Προσθήκη στο figures/',create:'Δημιουργία',
    noDocs:'Δεν υπάρχουν ακόμη έγγραφα: φτιάξε ένα στα Έγγραφα.',noLatex:'Δεν υπάρχει ακόμη λύση LaTeX: φτιάξε μία στα Έγγραφα.',statementOk:'Ορίστηκε η εκφώνηση της «{n}»· ανοίγει δίπλα στον editor.',figureOk:'Προστέθηκε το {n}.',mdOk:'Νέα λύση: {n}',
    mdTooLarge:'Πολύ μεγάλο για επεξεργασία (έως 1 MiB).',statementOf:'Εκφώνηση της: {n}',optional:'(προαιρετικά)'}};
const iw=(k,n)=>{const s=(inboxWords[typeof lang==='string'&&lang==='el'?'el':'en'][k])||k;return n===undefined?s:s.replace('{n}',String(n));};
Object.assign(inboxWords.en,{asEquation:'Read as an equation'});  // D395
Object.assign(inboxWords.el,{asEquation:'Διάβασέ το ως εξίσωση'});
const inboxPanels=new Set(),inboxCourseBoxes=new Set();
let inboxState=null,inboxFiles=null,inboxMessage='',inboxMessageN='',inboxLoading=null,inboxTimer=0,inboxConfirm=null,inboxForm=null;

function inboxSize(n){return n<1024?n+' B':n<1048576?(n/1024).toFixed(n<10240?1:0)+' KiB':(n/1048576).toFixed(n<10485760?1:0)+' MiB';}
function inboxKey(e){return e.sha256+'\n'+e.name;}
function inboxSay(key,n=''){inboxMessage=key;inboxMessageN=n;}
function inboxLive(set){for(const p of [...set]){if(!p.isConnected&&!(p.dataset.panelView&&dockMounts.has(p.dataset.panelView))){set.delete(p);continue;}}return set.size>0;}

// One listing at a time (the backend serves one Inbox request at a time); a refresh asked
// for meanwhile runs once after it.
async function inboxRefresh(){
    if(typeof childNonce!=='undefined'&&childNonce)return;
    if(!connected){inboxSchedule();return;}
    if(inboxLoading){inboxLoading.again=true;return inboxLoading.done;}
    const job={again:false};
    job.done=(async()=>{
        try{inboxState=await api('/api/inbox');inboxFiles=await api('/api/attachments');}
        catch(e){inboxSay(e.status===429?'busy':'error');}
        finally{inboxLoading=null;}
        inboxDrawAll();
        if(typeof dockGroupingRefresh==='function')dockGroupingRefresh(); // USER D249: a private file's course
        if(job.again)return inboxRefresh();
        inboxSchedule();
    })();
    inboxLoading=job;
    return job.done;
}
function inboxSchedule(){
    clearTimeout(inboxTimer);inboxTimer=0;
    const running=!!inboxState?.forum_window?.running,shown=inboxLive(inboxPanels);
    const delay=running?3000:shown?10000:0;
    if(delay)inboxTimer=setTimeout(()=>{inboxTimer=0;inboxRefresh();},delay);
}
function inboxDrawAll(){
    for(const p of [...inboxPanels]){if(!p.isConnected&&!dockMounts.has(p.dataset.panelView)){inboxPanels.delete(p);continue;}inboxDraw(p);}
    for(const box of [...inboxCourseBoxes]){if(!box.isConnected){inboxCourseBoxes.delete(box);continue;}inboxCourseDraw(box);}
    inboxLabels();
    if(typeof forumDrawAll==='function')forumDrawAll();
}
function inboxLabels(){const b=$('inbox');if(!b)return;const n=inboxState?.entries?.length||0;b.textContent=tr('inbox')+(n?' ('+n+')':'');}

// ---------------------------------------------------------------- actions
async function inboxCall(path,body,ok,n){
    try{const r=await api(path,body);inboxSay(r?.duplicate?'duplicate':ok,n);return r;}
    catch(e){inboxSay(e.status===429?'busy':e.status===409&&path==='/api/forum-window/forget'?'forgetBusy':'error');return null;}
    finally{await inboxRefresh();}
}
async function inboxImport(files){
    const list=[...(files||[])];if(!list.length)return;
    if(typeof workspaceOpen==='function'&&!inboxLive(inboxPanels))workspaceOpen('inbox');
    const added=[];
    for(const f of list){
        if(!f.size||f.size>INBOX_MAX){inboxSay('tooLarge',f.name);inboxDrawAll();continue;}
        try{
            const r=await fetch('/api/inbox/import',{method:'POST',headers:{'X-DesMou-Session':session,'Content-Type':'application/octet-stream','X-DesMou-Name':encodeURIComponent(f.name)},body:f,credentials:'omit',cache:'no-store'});
            if(!r.ok)throw Object.assign(Error('import failed'),{status:r.status});
            added.push((await r.json()).name);inboxSay('imported',added.join(', '));
        }catch(e){inboxSay(e.status===429?'busy':'error');}
    }
    await inboxRefresh();
}
function inboxFilesDropped(e){return [...(e.dataTransfer?.types||[])].includes('Files');}
// A file dropped anywhere in DesMou goes to the Inbox (and never navigates the app window
// away to the file, which Chromium would otherwise do).
function inboxDropBoot(doc=document){
    doc.addEventListener('dragover',e=>{if(inboxFilesDropped(e)){e.preventDefault();e.dataTransfer.dropEffect='copy';}});
    doc.addEventListener('drop',e=>{if(!inboxFilesDropped(e))return;e.preventDefault();if(typeof childNonce!=='undefined'&&childNonce)return;inboxImport(e.dataTransfer.files);});
}
function inboxPreview(sha,name){workspaceOpen('document',{file:sha,name});}

// ---------------------------------------------------------------- Inbox view
function inboxPanel(panel,t){inboxPanels.add(panel);inboxDraw(panel);if(!inboxState&&!inboxLoading)inboxRefresh();else inboxSchedule();}
function inboxCourses(){
    const all=(data?.courses||[]).slice().sort((a,b)=>a.title.localeCompare(b.title,'el'));
    const first=new Set([...(settingsValue?.course_list?.favorites||[]),...dockTabs().filter(t=>t.kind==='course').map(t=>t.course)]);
    return [...all.filter(c=>first.has(c.id)),...all.filter(c=>!first.has(c.id))];
}
function inboxCourseRows(id){const r=data||{};return [...(r.exams||[]),...(r.folders||[]),...(r.artifacts||[])].filter(x=>x.course_id===id);}
function inboxAttachedTo(sha){
    const titles=(inboxFiles?.attachments||[]).filter(a=>a.sha256===sha).map(a=>(data?.courses||[]).find(c=>c.id===a.course_id)?.title||a.course_id);
    return [...new Set(titles)];
}
function inboxDraw(panel){
    const s=inboxState,root=node('div');root.className='inbox-root';
    const head=node('div');head.className='planner-head';head.append(node('h2',iw('title')),node('p',iw('intro')));root.append(head);
    const status=node('p',inboxMessage?iw(inboxMessage,inboxMessageN):'');status.className='planner-status';status.setAttribute('role','status');root.append(status);
    const forum=settingsValue?.forum,fwin=s?.forum_window,line=node('div');line.className='inbox-forum';
    if(forum?.window==='app'){
        line.append(node('p',!fwin?'':!fwin.available?iw('noBrowser'):fwin.running?iw('running',iw('p_'+fwin.profile)):iw('closed')));
        const open=button(iw('openForum'),()=>forumOpen(forum.url));open.disabled=!forum.url;line.append(open);
        if(fwin?.kept_signin_stored){const f=button(iw('forget'),()=>inboxCall('/api/forum-window/forget',{},'forgotten'));f.disabled=!!fwin.running&&fwin.profile==='kept';line.append(f);}
    }else{line.append(node('p',iw('modeBrowser')),button(iw('useWindow'),()=>settingsOpen('settings-forum-window')));}
    root.append(line);
    const drop=node('div');drop.className='inbox-drop';drop.tabIndex=0;drop.setAttribute('role','button');drop.setAttribute('aria-label',iw('drop'));
    const input=node('input');input.type='file';input.multiple=true;input.hidden=true;input.onchange=()=>{inboxImport(input.files);input.value='';};
    drop.append(node('strong',iw('drop')),node('span',iw('dropHint')),input);
    drop.onclick=()=>input.click();drop.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();input.click();}};
    drop.ondragenter=drop.ondragover=e=>{if(inboxFilesDropped(e))drop.classList.add('over');};
    drop.ondragleave=()=>drop.classList.remove('over');
    drop.ondrop=()=>drop.classList.remove('over'); // the document handler imports
    root.append(drop);
    const tools=node('div');tools.className='inbox-tools';
    if(s)tools.append(node('span',iw('folder')+': '),Object.assign(node('code',s.folder),{className:'inbox-folder'}));
    tools.append(button(iw('reveal'),()=>inboxCall('/api/inbox/reveal',{},'')),button(iw('refresh'),()=>{inboxSay('');inboxRefresh();}));
    root.append(tools);
    const list=node('div');list.className='inbox-list';
    if(s&&!s.entries.length)list.append(node('p',iw('empty')));
    for(const e of s?.entries||[])list.append(inboxEntry(e));
    if(s?.skipped)list.append(node('p',iw('skipped',s.skipped)));
    root.append(list);
    panel.replaceChildren(root);
}
function inboxEntry(e){
    const row=node('article');row.className='inbox-entry';row.dataset.inboxName=e.name;if(e.sha256)row.dataset.inboxSha=e.sha256;
    row.append(node('strong',e.name));
    const meta=[inboxSize(e.size),e.media?iw('m_'+e.media):null,e.forum?iw('fromForum'):e.source?iw('from',e.source):null].filter(Boolean).join(' · ');
    row.append(Object.assign(node('span',meta),{className:'inbox-meta'}));
    const notes=[e.state!=='ready'?iw('s_'+e.state):null,e.warning?iw('w_'+e.warning):null].filter(Boolean);
    if(notes.length){const w=node('p',notes.join(' · '));w.className=e.warning==='runnable'?'inbox-warning strong':'inbox-warning';row.append(w);}
    const usable=e.state==='ready'&&!!e.sha256,key=inboxKey(e);
    const to=e.sha256?inboxAttachedTo(e.sha256):[];
    if(to.length)row.append(Object.assign(node('p',iw('attached',to.join(', '))),{className:'inbox-attached'}));
    const of=e.sha256&&typeof docsList!=='undefined'?(docsList?.documents||[]).filter(d=>d.statement?.sha256===e.sha256).map(d=>d.title):[];
    if(of.length)row.append(Object.assign(node('p',iw('statementOf',of.join(', '))),{className:'inbox-attached'}));
    const actions=node('div');actions.className='inbox-actions';
    // T007 slice 2 (D109): every file has a viewer (a program only its facts), also in a new window.
    if(usable&&e.warning!=='mismatch'&&e.media!=='program')actions.append(...viewerButtons({file:e.sha256,name:e.name},iw('preview')));
    if(usable)actions.append(button(iw('attach'),()=>{inboxForm={key,mode:'attach',course:'',year:'',period:'',problem:''};inboxConfirm=null;inboxDrawAll();}));
    // T007 slice 2 (D107): a PDF as the statement of a solution, an image into a LaTeX
    // solution's figures/, a Markdown/text file as a new solution. Each needs a choice and a click.
    const docForm=mode=>()=>{inboxForm={key,mode,doc:'',course:''};inboxConfirm=null;if(typeof docsList!=='undefined'&&!docsList&&typeof docsRefresh==='function')docsRefresh().then(inboxDrawAll);inboxDrawAll();};
    if(usable&&e.media==='pdf'&&e.warning!=='mismatch'){const b=button(iw('asStatement'),docForm('statement'));b.dataset.inboxAction='statement';actions.append(b);}
    if(usable&&inboxFigureOk(e)){const b=button(iw('toFigures'),docForm('figure'));b.dataset.inboxAction='figure';actions.append(b);}
    if(usable&&inboxTextOk(e)){const b=button(iw('mdNew'),docForm('markdown'));b.dataset.inboxAction='markdown';actions.append(b);}
    if(usable&&inboxEquationOk(e)){const b=button(iw('asEquation'),()=>inboxReadEquation(e));b.dataset.inboxAction='equation';actions.append(b);}  // D395 (I3, D370 §3.3 entry 5)
    if(e.sha256){
        if(inboxConfirm===key){actions.append(node('span',iw('confirm')+' '),button(iw('discard'),()=>{inboxConfirm=null;inboxCall('/api/inbox/discard',{name:e.name,sha256:e.sha256},'discarded');}),button(iw('keep'),()=>{inboxConfirm=null;inboxDrawAll();}));}
        else actions.append(button(iw('discard'),()=>{inboxConfirm=key;inboxForm=null;inboxDrawAll();}));
    }
    row.append(actions);
    if(usable&&inboxForm?.key===key)row.append(inboxForm.mode==='attach'?inboxAttachForm(e):inboxDocForm(e));
    return row;
}
const INBOX_ASSET=16*1024*1024,INBOX_TEXT=1024*1024; // = desmou.documents.MAX_ASSET, MAX_TEXT
function inboxFigureOk(e){return (e.media==='image'||e.media==='pdf')&&e.warning!=='mismatch'&&/\.(png|jpe?g|pdf)$/i.test(e.name)&&e.size<=INBOX_ASSET;}
// D395: an image of the Inbox is read as an equation in the box «Εικόνα → εξίσωση» (web/imgtex.js), like a dropped or pasted one. The bytes come
// from the same route the image viewer uses (the Inbox or private copy by its SHA-256); nothing is saved, attached or sent anywhere.
const INBOX_EQUATION_TYPES={png:'image/png',jpg:'image/jpeg',jpeg:'image/jpeg',webp:'image/webp',gif:'image/gif',bmp:'image/bmp'};
function inboxEquationOk(e){return typeof imgtexOpenWith==='function'&&e.media==='image'&&e.warning!=='mismatch'&&e.size>0&&e.size<=INBOX_ASSET&&!!INBOX_EQUATION_TYPES[(/\.([a-z0-9]+)$/i.exec(e.name)||[])[1]?.toLowerCase()];}
async function inboxReadEquation(e){
    try{
        const r=await fvPost('/api/file-bytes',{file:e.sha256,name:e.name});if(!r.ok)throw Error('bytes');
        const blob=await r.blob(),type=INBOX_EQUATION_TYPES[/\.([a-z0-9]+)$/i.exec(e.name)[1].toLowerCase()];
        imgtexOpenWith([new File([blob],e.name,{type:blob.type||type})]);
    }catch{inboxSay('error');inboxDrawAll();}
}
function inboxTextOk(e){return e.media==='text'&&/\.(md|markdown|txt)$/i.test(e.name)&&e.size<=INBOX_TEXT;}
function inboxDocForm(e){
    const f=inboxForm,form=node('form');form.className='inbox-attach';form.dataset.inboxForm=f.mode;
    const field=(label,control)=>{const l=node('label');l.append(node('span',label),control);return l;};
    const cancel=button(iw('cancel'),ev=>{ev.preventDefault();inboxForm=null;inboxDrawAll();});cancel.type='button';
    let go;
    if(f.mode==='markdown'){
        const courses=inboxCourses();
        const course=select([['',iw('any')],...courses.map(c=>[c.id,c.title])],f.course,v=>{f.course=v;});
        go=button(iw('create'),async ev=>{ev.preventDefault();inboxForm=null;await inboxNewMarkdown(e,f.course||null);});
        form.append(field(iw('course')+' '+iw('optional'),course));
    }else{
        const all=(typeof docsList!=='undefined'&&docsList?.documents||[]).filter(d=>f.mode!=='figure'||d.format==='latex').slice().sort((a,b)=>(b.updated||0)-(a.updated||0));
        if(!all.length){form.append(node('p',typeof docsList!=='undefined'&&!docsList?iw('busy'):iw(f.mode==='figure'?'noLatex':'noDocs')),cancel);return form;}
        const current=typeof navCurrentEditor==='function'?navCurrentEditor(f.mode==='figure'?'latex':null):null;
        if(!f.doc)f.doc=all.some(d=>d.id===current?.id)?current.id:all[0].id;
        const label=d=>[d.title,(data?.courses||[]).find(c=>c.id===d.course_id)?.title].filter(Boolean).join(' · ');
        const doc=select(all.map(d=>[d.id,label(d)]),f.doc,v=>{f.doc=v;});
        go=button(iw(f.mode==='figure'?'addFigure':'setStatement'),async ev=>{ev.preventDefault();inboxForm=null;
            if(f.mode==='figure')await inboxToFigures(e,f.doc);else await inboxUseAsStatement(e,f.doc);});
        form.append(field(iw('document'),doc));
    }
    go.type='submit';form.onsubmit=ev=>{ev.preventDefault();go.click();};form.append(go,cancel);
    return form;
}
async function inboxUseAsStatement(e,docId){
    if(typeof docsSetStatement!=='function')return false;
    const r=await docsSetStatement(docId,{inbox:{name:e.name,sha256:e.sha256}});
    if(!r){inboxSay('error');inboxDrawAll();return false;}
    inboxSay('statementOk',r.title);docsOpenEditor(docId);docsOpenStatementOf(r);
    await inboxRefresh();return true;
}
async function inboxToFigures(e,docId){
    try{const r=await api('/api/documents/import-inbox',{id:docId,name:e.name,sha256:e.sha256});inboxSay('figureOk',r.path);
        const st=typeof docsEditors!=='undefined'?docsEditors.get(docId):null;
        if(st?.meta){st.image=r.path;st.message='';try{st.files=(await api('/api/documents/files',{id:docId})).files;}catch{}docsEditorUpdate(st);}
        inboxDrawAll();return true;}
    catch(err){inboxSay(err.status===429?'busy':'error');inboxDrawAll();return false;}
}
async function inboxNewMarkdown(e,course=null){
    const title=course?(data?.courses||[]).find(c=>c.id===course)?.title||'':'';
    try{const d=await api('/api/documents/from-inbox',{name:e.name,sha256:e.sha256,title:'',course_id:course,course_title:title,year:'',period:'',exam_label:'',problem:'',lang:lang==='el'?'el':'en'});
        inboxSay('mdOk',d.title);if(typeof docsRefresh==='function')await docsRefresh();docsOpenEditor(d.id);inboxDrawAll();return true;}
    catch(err){inboxSay(err.status===429?'busy':err.status===413?'mdTooLarge':'error');inboxDrawAll();return false;}
}
function inboxAttachForm(e){
    const f=inboxForm,form=node('form');form.className='inbox-attach';
    const field=(label,control)=>{const l=node('label');l.append(node('span',label),control);return l;};
    const courses=inboxCourses();
    if(!f.course&&courses.length)f.course=courses[0].id;
    const course=select(courses.map(c=>[c.id,c.title]),f.course,v=>{f.course=v;f.year='';f.period='';inboxDrawAll();});
    const rows=inboxCourseRows(f.course);
    const years=[...new Set(rows.map(r=>String(r.year??'?')))].sort().reverse(),periods=[...new Set(rows.map(r=>r.period).filter(Boolean))].sort();
    const year=select([['',iw('any')],...years.map(y=>[y,y==='?'?tr('unknown'):y])],f.year,v=>{f.year=v;});
    const period=select([['',iw('any')],...periods.map(p=>[p,p])],f.period,v=>{f.period=v;});
    const problem=node('input');problem.maxLength=120;problem.value=f.problem;problem.oninput=()=>{f.problem=problem.value;};
    const go=button(iw('attachNow'),async ev=>{ev.preventDefault();if(!f.course)return;const body={name:e.name,sha256:e.sha256,course_id:f.course,year:f.year,period:f.period.slice(0,80),problem:f.problem.trim().slice(0,120)};inboxForm=null;await inboxCall('/api/inbox/attach',body,'attachedOk');});
    go.type='submit';go.disabled=!courses.length;
    const cancel=button(iw('cancel'),ev=>{ev.preventDefault();inboxForm=null;inboxDrawAll();});cancel.type='button';
    form.onsubmit=ev=>{ev.preventDefault();go.click();};
    form.append(field(iw('course'),course),field(iw('year'),year),field(iw('period'),period),field(iw('problem'),problem),go,cancel);
    return form;
}

// ---------------------------------------------------------------- course page: your files
function inboxCourseFiles(panel,c){
    if(typeof childNonce!=='undefined'&&childNonce)return;
    const box=node('div');box.className='course-files';box.dataset.courseFiles=c.id;
    inboxCourseBoxes.add(box);inboxCourseDraw(box);panel.append(box);
    if(!inboxFiles&&!inboxLoading)inboxRefresh();
    return ()=>inboxCourseBoxes.delete(box);
}
function inboxCourseDraw(box){
    const id=box.dataset.courseFiles,rows=(inboxFiles?.attachments||[]).filter(a=>a.course_id===id);
    const out=[node('h2',iw('yourFiles'))];
    if(inboxFiles&&!rows.length){const p=node('p',iw('noFiles')+' ');p.append(button(iw('openInbox'),()=>workspaceOpen('inbox')));out.push(p);}
    const stored=new Set(inboxFiles?.stored||[]);
    for(const a of rows.sort((x,y)=>(y.year||'').localeCompare(x.year||'')||x.name.localeCompare(y.name))){
        const p=node('p');p.className='course-file';p.dataset.attachment=a.id;
        p.append(node('strong',a.name),node('span',' · '+[a.year,a.period,a.problem].filter(Boolean).join(' · ')+(a.year||a.period||a.problem?' · ':'')+inboxSize(a.size)+' '));
        if(stored.has(a.sha256))p.append(...viewerButtons({file:a.sha256,name:a.name},iw('preview')));
        const key='file:'+a.id;
        if(inboxConfirm===key)p.append(node('span',iw('removeConfirm')+' '),button(iw('remove'),()=>{inboxConfirm=null;inboxCall('/api/attachments/remove',{id:a.id,expected:a.revision},'removed');}),button(iw('keep'),()=>{inboxConfirm=null;inboxDrawAll();}));
        else p.append(button(iw('remove'),()=>{inboxConfirm=key;inboxDrawAll();}));
        out.push(p);
    }
    box.replaceChildren(...out);
}

// ---------------------------------------------------------------- Forum view card
function inboxForumCard(root){
    const card=plannerCard(root,iw('forumCard'));
    card.append(node('p',settingsValue.forum.window==='app'?iw('forumCardText'):iw('forumCardBrowser')));
    const n=inboxState?.entries?.length||0;
    card.append(button(iw('openInbox')+(n?' ('+n+')':''),()=>workspaceOpen('inbox')));
}
