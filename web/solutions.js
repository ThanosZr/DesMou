'use strict';
// A separate document and launch ticket. No Home, account UI or automatic refresh.
const $=id=>document.getElementById(id);
const demo=document.documentElement.dataset.demo==='true';
let session=null, lang='el';
const node=(tag,text)=>{const el=document.createElement(tag);if(text!==undefined)el.textContent=text;return el;};
function button(label,fn){const b=node('button',label);b.type='button';b.onclick=fn;return b;}
const words={
    el:{
        title:'Θέματα και λύσεις',privacy:'Δεδομένα',exit:'Έξοδος',close:'Κλείσιμο',code:'Κώδικας στο GitHub ↗',
        demo:'Δοκιμαστικό υλικό και έλεγχοι. Τα πρόχειρα διαγράφονται στο τέλος της δοκιμής.',
        course:'Μάθημα',period:'Εξεταστική',search:'Αναζήτηση',placeholder:'Τίτλος ή αριθμός',
        filter:'Κατάσταση',saved:'Αποθηκευμένα',all:'Όλα',published:'Δημοσιευμένα',waiting:'Σε έλεγχο',rows:'Αποτελέσματα',
        cached:'Τοπική λίστα',updated:'Ενημερώθηκε',read:'Ανανέωση από GitHub',refresh:'Ανανέωση',
        noItems:'Δεν υπάρχουν διαθέσιμα θέματα στη λίστα.',noList:'Δεν υπάρχει τοπική λίστα. Με την ανανέωση το DesMou θα ζητήσει τη δημόσια λίστα από το GitHub.',
        noRepo:'Επίλεξε αποθετήριο στις ρυθμίσεις GitHub του πλήρους DesMou.',
        noMatch:'Δεν βρέθηκε θέμα με αυτά τα κριτήρια.',reset:'Καθαρισμός φίλτρων',noPdf:'Χωρίς PDF εκφώνησης',
        statement:'Εκφώνηση PDF',pdf:'Λύση PDF',review:'Στοιχεία ελέγχου',proposal:'Πρόταση',open:'Μελέτη',preview:'Προβολή πρότασης',
        prev:'Προηγούμενα',next:'Επόμενα',file:'Τοπικό αντίγραφο',large:'Το αρχείο υπερβαίνει το όριο ανάγνωσης.',
        login:'Ανάγνωση χωρίς λογαριασμό. Η ανανέωση και το άνοιγμα αρχείων που λείπουν από τη συσκευή χρησιμοποιούν το GitHub.',
        local:'Τοπική δοκιμή χωρίς λογαριασμό. Το αποθετήριο λειτουργεί σε αυτόν τον υπολογιστή.',
        device:'Η λίστα, τα αντίγραφα δημοσιευμένων αρχείων και οι εικόνες αποθηκεύονται σε αυτή τη συσκευή. Η τοπική βιβλιοθήκη κρατά αναζητήσιμες μελέτες, πρόχειρα, σημειώσεις, πρόοδο και σελιδοδείκτες. Όποιος χρησιμοποιεί το ίδιο προφίλ μπορεί να τα δει.',
        network:'Η εκκίνηση διαβάζει την τοπική λίστα. Η ανανέωση, η αποθήκευση εκτός σύνδεσης, η επιδιόρθωση, οι προτάσεις και τα αρχεία ή οι εικόνες που λείπουν ζητούνται από το API του GitHub. Το GitHub βλέπει τη διεύθυνση IP και τα αιτήματα για το αποθετήριο και τα αρχεία. Η προβολή δεν χρησιμοποιεί αποθηκευμένη σύνδεση.',
        actions:'Η αναζήτηση και οι σημειώσεις μένουν εδώ. Η προβολή δεν στέλνει τηλεμετρία ή υποβολές. Ο σύνδεσμος κώδικα ανοίγει το github.com. Η πραγματική υποβολή και αξιολόγηση γίνονται στο πλήρες DesMou με GitHub και τις κατάλληλες άδειες.',
        invalid:'Η συνεδρία δεν είναι διαθέσιμη. Άνοιξε ξανά την εφαρμογή.',loading:'Φόρτωση…',
        failed:'Η ανάγνωση απέτυχε. Έλεγξε τη σύνδεση και ανανέωσε τη λίστα. Τα πρόχειρά σου παραμένουν διαθέσιμα.',
        stale:'Το αρχείο άλλαξε. Ανανέωσε τη λίστα πριν συνεχίσεις.',pending:'Η λίστα είναι μερική. Δοκίμασε ξανά την ανανέωση.'
    },
    en:{
        title:'Problems and solutions',privacy:'Privacy',exit:'Exit',close:'Close',code:'Code on GitHub ↗',
        demo:'Sample problems and simulated reviews. Drafts are deleted when this exercise ends.',
        course:'Course',period:'Exam session',search:'Search',placeholder:'Title or number',
        filter:'Status',saved:'Saved',all:'All',published:'Published',waiting:'In review',rows:'Results',
        cached:'Local list',updated:'Updated',read:'Refresh from GitHub',refresh:'Refresh',
        noItems:'There are no problems in this list.',noList:'No local list yet. Refresh to request the public list from GitHub.',
        noRepo:'Choose a repository in the full DesMou GitHub settings.',
        noMatch:'No problems match these filters.',reset:'Clear filters',noPdf:'No statement PDF',
        statement:'Statement PDF',pdf:'Solution PDF',review:'Review details',proposal:'Proposal',open:'Study',preview:'View proposal',
        prev:'Previous',next:'Next',file:'Local copy',large:'This file exceeds the reading limit.',
        login:'No account required. Refreshing or opening files missing on this device uses GitHub.',
        local:'Signed-out exercise. The simulated repository runs on this computer.',
        device:'This device stores the list and cached published files and images. The local library holds searchable studies, drafts, notes, progress and bookmarks. Anyone using the same profile can read them.',
        network:'Startup reads the local list. Refreshes, offline saves, repairs, submissions for reading and missing files or images use the GitHub API. GitHub sees your IP address and requests for the repository and files. This reader does not use a saved login.',
        actions:'Searches and notes stay here. The reader sends no telemetry or submissions. The code link opens github.com. Actual submissions and reviews require GitHub and appropriate permissions in the full DesMou.',
        invalid:'Session unavailable. Reopen the application.',loading:'Loading…',
        failed:'Could not read the file or list. Check your connection and refresh. Your drafts are still available.',
        stale:'File changed. Refresh the list before continuing.',pending:'This list is incomplete. Try refreshing again.'
    }
};
const word=key=>words[lang][key];
// The shared PDF panel uses file references only. Changes belong to this dialog.
const dockTitle=view=>view.ref.name,iw=()=>word('file'),dockChanged=()=>{};
const api=wfApi;
let board=null,filter='all',page=0,busy=false;
const size=12;
let allSaved=false;
const browseState=[{query:'',page:0},{query:'',page:0}];
function setBusy(value){
    busy=value;
    $('reader').inert=value;
    $('reader').setAttribute('aria-busy',String(value));
}
function message(text){$('message').textContent=text;}
async function task(action){
    if(busy)return;
    const origin=document.activeElement;
    setBusy(true);message(word('loading'));
    try{
        await action();
        message(board?.truncated||board?.pending?word('pending'):'');
    }catch(error){
        message(wfRateText(error.message)||word(error.status===409?'stale':'failed'));
    }finally{
        setBusy(false);
        const opened=document.querySelector('dialog[open]');
        const restore=()=>{if(origin?.isConnected)origin.focus({preventScroll:true});};
        if(opened)opened.addEventListener('close',restore,{once:true});
        else restore();
    }
}
function pdfButton(label,file,number){
    const b=button(label,()=>task(async()=>{
        const req={path:file.path,...(number?{number}:{sha:file.sha})};
        const ref=await wfApi(number?'/api/workflow/board/open':'/api/workflow/published/open',req);
        if(!ref.file)throw Error('PDF');
        const dialog=node('dialog'),panel=node('section');
        dialog.className='study-dialog sheet';dialog.setAttribute('aria-label',ref.name);
        dialog.append(button(word('close'),()=>dialog.close()),panel);
        dialog.addEventListener('close',()=>{panel.cleanup?.();dialog.remove();},{once:true});
        document.body.append(dialog);dialog.showModal();
        try{pdfPanel(panel,{id:crypto.randomUUID(),kind:'document',ref,page:1,zoom:90});}
        catch(error){dialog.close();throw error;}
    }));
    if(file.size>board.max_pdf){b.disabled=true;b.title=word('large');}
    return b;
}
function entry(exam,row){
    const r=row.item,published=row.kind==='solution',number=published?undefined:r.number;
    const article=node('article'),heading=node('div'),actions=node('div');
    heading.className='line';actions.className='actions';article.dataset.stage=row.stage;
    article.dataset.kind=row.kind;
    const name=published?(r.problem?wfw('pubProblem',r.problem):wfw('pubSolution')):r.title;
    heading.append(node('h2',name),node('span',wfStageText(row)));
    if(allSaved){
        const source=node('p',wfCourseTitle(exam.folder)+' · '+exam.year+'\u00a0·\u00a0'+exam.period.replaceAll('_',' '));
        source.className='source-course';article.append(source);
        if(exam.statement)actions.append(pdfButton(word('statement'),exam.statement));
    }
    article.append(heading);
    const files=published?wfRepresentations(r):[...(r.markdowns||[]),...r.pdfs];
    const statement=published?null:r.pdfs.find(f=>f.name==='thema.pdf');
    const source=statement?{...exam,statement,statementNumber:number}:exam;
    for(const file of files){
        if(file.format==='markdown'){
            const label=published?word('open'):files.length===1?word('preview'):wfProblemLabel(file,word('preview'));
            const b=button(label,()=>task(()=>studyOpen(document,file,source,r,number)));
            b.dataset.studyOpen=file.path;
            if(file.size>WF_MD_MAX){b.disabled=true;b.title=word('large');}
            actions.append(b);
        }else{
            const label=file===statement?word('statement'):published?word('pdf'):wfProblemLabel(file,word('pdf'));
            actions.append(pdfButton(label,file,number));
        }
    }
    const meta=node('details');
    meta.append(node('summary',word('review')));
    if(r.stamp)meta.append(node('p',wfStampText(r.stamp)),node('code',r.stamp.line));
    else if(published)meta.append(node('p',studyWord('unreviewed')));
    else meta.append(node('p',word('proposal')+' #'+number+' · @'+r.author+' · '+wfSummary({
        reviewers:r.reviewers,required_reviews:r.required,coordinator:r.coordinator,
        stale:r.stale.map(login=>({login})),blocking:r.blocking.map(login=>({login})),objections:r.objections.map(login=>({login}))})));
    actions.append(meta);
    if(r.comments?.length)actions.append(wfBoardComments(r.comments,JSON.stringify([board.repo,exam.folder,r.path||number])));
    article.append(actions);
    if(published&&r.offline){
        const owner=board;
        article.append(wfCopyControls(owner.repo,r,null,()=>{if(board===owner)show();}));
    }
    return article;
}
function options(select,items){
    const value=select.value;
    select.replaceChildren(...items.map(([id,text])=>new Option(text,id)));
    if(items.some(([id])=>id===value))select.value=value;
}
function render(){
    $('browse').hidden=!board?.items.length;
    $('empty').hidden=!$('browse').hidden;
    $('empty').textContent=word(!board?'noRepo':board.read_at?'noItems':'noList');
    $('unlisted').replaceChildren(...wfOrphanCopies(board));
    if(!board)return;
    $('origin').textContent=[board.repo,board.published_only?wfPublishedOnly():'',board.read_at?
        word(board.fresh?'updated':'cached')+' · '+wfWhen(board.read_at):''].filter(Boolean).join(' · ');
    const courses=new Map(board.items.map(x=>[x.course_key,wfCourseTitle(x.folder)]));
    if(!courses.size){
        $('list').replaceChildren();$('statement').replaceChildren();
        $('filters').replaceChildren();$('pages').replaceChildren();
        $('count').textContent='';
    }
    options($('course'),[...courses]);
    periods();
}
function periods(){
    const sessions=board.items.filter(x=>x.course_key===$('course').value);
    options($('exam'),sessions.map(x=>[x.folder,x.year+' · '+x.period.replaceAll('_',' ')]));
    show();
}
function candidatesFor(exams){
    const query=wfNorm($('query').value.trim()).replaceAll('_',' ');
    return exams.flatMap(exam=>wfBoardRows(exam).filter(({kind,item:r})=>{
        if(!query)return true;
        const files=kind==='solution'?wfRepresentations(r):[...(r.markdowns||[]),...r.pdfs];
        const course=allSaved?[wfCourseTitle(exam.folder),exam.year,exam.period]:[];
        return wfNorm([...course,r.title,r.problem,r.number,...files.map(f=>f.name)].join(' ')).replaceAll('_',' ').includes(query);
    }).map(row=>({...row,exam})));
}
function switchScope(){
    browseState[Number(allSaved)]={query:$('query').value,page};
    allSaved=!allSaved;
    const state=browseState[Number(allSaved)];
    $('query').value=state.query;page=state.page;
    show();
}
function show(){
    const exam=board?.items.find(x=>x.folder===$('exam').value);
    if(!exam)return;
    const saved=wfSavedExams(board);
    $('by-exam').textContent=lang==='el'?'Ανά εξεταστική':'By exam';
    $('by-exam').setAttribute('aria-pressed',String(!allSaved));
    $('all-saved').textContent=wfSavedLabel(saved);
    $('all-saved').setAttribute('aria-pressed',String(allSaved));
    $('pickers').classList.toggle('saved-search',allSaved);
    $('course').parentElement.hidden=$('exam').parentElement.hidden=$('filters').parentElement.hidden=allSaved;
    $('query').placeholder=allSaved?(lang==='el'?'Μάθημα, έτος ή αριθμός θέματος':'Course, year or problem number'):word('placeholder');
    $('statement').replaceChildren(exam.statement?pdfButton(word('statement'),exam.statement):node('span',word('noPdf')));
    const candidates=candidatesFor(allSaved?saved:[exam]);
    const matches=(row,key)=>key==='saved'?!!row.item.offline?.saved:
        key==='all'||(key==='published')===(row.kind==='solution');
    const filters=['all','published','waiting','saved'].map(key=>{
        const count=candidates.filter(r=>matches(r,key)).length;
        const b=button(word(key)+' · '+count,()=>{
            filter=key;page=0;show();$('filters').querySelector('[aria-pressed=true]').focus();
        });
        b.dataset.filter=key;b.setAttribute('aria-pressed',String(filter===key));return b;
    });
    $('filters').replaceChildren(...filters);
    const rows=allSaved?candidates:candidates.filter(row=>matches(row,filter));
    const last=Math.max(0,Math.ceil(rows.length/size)-1);
    page=Math.min(last,page);
    const start=page*size;
    $('count').classList.toggle('quiet',!!rows.length);
    $('count').textContent=rows.length?word('rows')+' · '+rows.length:word('noMatch');
    $('list').replaceChildren(...rows.slice(start,start+size).map(r=>entry(r.exam,r)));
    if(allSaved&&!saved.length){
        $('count').textContent=lang==='el'?'Δεν υπάρχουν αποθηκευμένες λύσεις.':'No saved solutions.';
        $('list').append(button(lang==='el'?'Επιστροφή στα θέματα':'Browse problems',()=>{
            switchScope();$('by-exam').focus();
        }));
    }else if(!rows.length)$('list').append(button(word('reset'),()=>{
        $('query').value='';if(!allSaved)filter='all';show();$('query').focus();
    }));
    const jump=n=>{page=n;show();$('list').querySelector('button:not(:disabled),summary')?.focus();};
    $('pages').replaceChildren();
    if(last){
        const back=button(word('prev'),()=>jump(page-1)),next=button(word('next'),()=>jump(page+1));
        back.disabled=!page;next.disabled=page===last;
        $('pages').append(back,node('span',(page+1)+' / '+(last+1)),next);
    }
}
function translate(){
    document.documentElement.lang=lang;
    document.title=word('title')+' · DesMou';
    for(const el of document.querySelectorAll('[data-word]'))el.textContent=word(el.dataset.word);
    $('locale').textContent=lang==='el'?'EN':'ΕΛ';
    $('locale').setAttribute('aria-label',lang==='el'?'English':'Ελληνικά');
    $('query').placeholder=word('placeholder');
    $('filters').setAttribute('aria-label',word('filter'));
    $('demo').hidden=!demo;
    $('hint').textContent=word(demo?'local':'login');
    $('policy').replaceChildren(...['device',demo?'local':'network','actions'].map(k=>node('p',word(k))));
    $('refresh').textContent=word(demo?'refresh':'read');
    $('shelf').replaceChildren(button(studyWord('drafts'),()=>studyDrafts(document)),studyLibraryButton());
}
async function load(refresh){
    const next=await wfApi('/api/workflow/board',{refresh});
    board=next;page=0;
    if(refresh)wfBoardOpen.clear();
    render();
}
async function boot(){
    const [,ticket,initial]=location.hash.match(/^#boot:([0-9a-f]{64}):(el|en)$/)||[];
    history.replaceState(null,'',location.pathname);
    lang=initial==='en'?'en':'el';
    translate();
    $('privacy').onclick=()=>$('data').showModal();
    $('data').querySelector('button').onclick=()=>$('data').close();
    $('locale').onclick=()=>{
        lang=lang==='el'?'en':'el';translate();
        if(session)render();else message(word('invalid'));
    };
    $('shelf').hidden=true;
    try{
        if(!ticket)throw Error('ticket');
        session=ticket;
        const result=await wfApi('/api/session-claim',{});
        session=result.session;
    }catch{
        session=null;message(word('invalid'));return;
    }
    $('shelf').hidden=false;
    $('quit').hidden=demo;
    $('quit').onclick=async()=>{
        try{await wfApi('/api/shutdown',{});session=null;$('reader').replaceChildren(node('h1','DesMou'));}
        catch{message(word('invalid'));}
    };
    $('all-saved').onclick=()=>{if(!allSaved)switchScope();};
    $('by-exam').onclick=()=>{if(allSaved)switchScope();};
    $('list').addEventListener('copychange',event=>{
        $('all-saved').textContent=wfSavedLabel(wfSavedExams(board));
        if(allSaved){
            if(event.target.dataset.copyState==='new'){show();$('all-saved').focus();}
            return;
        }
        if(filter==='saved'&&event.target.dataset.copyState==='new'){show();$('filters').querySelector('[aria-pressed=true]')?.focus();return;}
        // Recompute the count with the current search and session, including other pages.
        const saved=$('filters').querySelector('[data-filter=saved]');
        if(saved)saved.textContent=word('saved')+' · '+candidatesFor(board.items.filter(x=>x.folder===$('exam').value)).filter(row=>row.item.offline?.saved).length;
    });
    $('query').oninput=()=>{page=0;show();};
    $('course').onchange=()=>{page=0;periods();};
    $('exam').onchange=()=>{page=0;show();};
    $('refresh').onclick=()=>task(()=>load(true));
    $('refresh').disabled=false;
    await task(async()=>{
        try{await load(false);}
        catch(error){render();if(error.status!==409)throw error;}
    });
}
boot();
