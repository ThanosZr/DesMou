'use strict';
// Read-only discovery over the already-authorized public catalogue and bundled help.
// No planner records, network requests, arbitrary URLs, or executable commands.
const Discovery=(()=>{
    const normalize=value=>String(value??'').normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replace(/ς/g,'σ').replace(/[_/.-]+/g,' ').replace(/\s+/g,' ').trim();
    const guides=[{id:'study',en:'Find past exams and study material',el:'Βρες παλιά θέματα και υλικό μελέτης',aliases:'exam exams previous past study θέματα εξεταστική'},{id:'git',en:'Contribute a solution through Git',el:'Συνεισφορά λύσης μέσω Git',aliases:'git branch commit review pr solution λύσεις υποβολή'},{id:'planner',en:'Private planner and notes',el:'Ιδιωτικός planner και σημειώσεις',aliases:'planner progress notes πρόγραμμα μελέτη'},{id:'pdf',en:'PDF previews and separate windows',el:'Προβολή PDF και ξεχωριστά παράθυρα',aliases:'pdf document docking windows έγγραφα παράθυρα'},{id:'forum',en:'Forum and course discussions',el:'Forum και συζητήσεις μαθημάτων',aliases:'forum discord community discussions questions συζητήσεις ερωτήσεις κοινότητα'}];
    // Lazy derived index, independent of planner state. The app replaces its
    // public projection on cache refresh; never persist this derived index.
    const indexes=new WeakMap();
    function index(snapshot){
        if(!snapshot?.snapshot)return [];
        const stamp=snapshot.snapshot+'|'+(snapshot.organized??0);/* slice 6 (D131): the person's organization changes the files in place */const previous=indexes.get(snapshot);if(previous?.stamp===stamp)return previous.rows;
        const rows=[],courses=new Map(snapshot.courses.map(c=>[c.id,c]));
        const add=(kind,id,title,detail,terms,source,course)=>{if(typeof id!=='string'||!id)return;rows.push({kind,id,title,detail,source,course,revision:snapshot.snapshot,name:normalize(title),hay:normalize(terms)});};
        const courseTerms=c=>`${c.title} ${(c.titles||[]).join(' ')} ${c.id}`;
        for(const c of snapshot.courses)add('course',c.id,c.title,c.unresolved?'?':c.semesters.join(' / '),courseTerms(c),'catalogue',c.id);
        for(const e of snapshot.exams){const c=courses.get(e.course_id);if(!c)continue;const detail=[e.year,e.raw_period,e.date].filter(Boolean).join(' · ');add('exam',e.observation_id,c.title+' · '+detail,detail,`${courseTerms(c)} ${detail} ${e.period}`,e.source?.kind||'atlas',c.id);}
        for(const a of snapshot.artifacts||[]){const c=courses.get(a.course_id);if(!c||typeof a.path!=='string')continue;const title=a.org?.name||a.path.split('/').at(-1),/* slice 4: the person's name for the file (D122) */detail=[c.title,a.year,a.raw_period].filter(Boolean).join(' · ');add('artifact',a.artifact_id,title,detail,`${courseTerms(c)} ${title} ${a.org?.name?a.path.split('/').at(-1):''} ${a.year??''} ${a.raw_period??''} ${a.period??''}`,a.source?.kind||'mplas',c.id);}
        indexes.set(snapshot,{revision:snapshot.snapshot,stamp,rows});return rows;
    }
    function search(snapshot,query,language='en',filter='all'){
        const q=normalize(String(query??'').slice(0,200)),tokens=q.split(/\s+/).filter(Boolean).slice(0,12);const hits=[];
        const add=row=>{
            const {kind,name,hay}=row;
            if(filter!=='all'&&filter!==kind)return;
            if(tokens.some(t=>!hay.includes(t)))return;
            const match=q&&name===q?'exact':q&&name.startsWith(q)?'prefix':q&&name.includes(q)?'title':'keywords';
            const score=({exact:100,prefix:60,title:30,keywords:0})[match]+(kind==='course'?5:kind==='guide'?(q?2:10):0);
            const {name:_name,hay:_hay,...result}=row;
            hits.push({...result,score,match});
        };
        for(const g of guides){const title=g[language]||g.en;add({kind:'guide',id:g.id,title,detail:language==='el'?'Ενσωματωμένος οδηγός':'Bundled guide',source:'bundled',revision:null,name:normalize(title),hay:normalize(`${g.en} ${g.el} ${g.aliases}`)});}
        for(const row of index(snapshot))if(q||row.kind==='course'||filter===row.kind)add(row);
        hits.sort((a,b)=>b.score-a.score||a.title.localeCompare(b.title)||a.id.localeCompare(b.id));
        if(filter!=='all')return hits.slice(0,60);
        // Reserve space for each matching type before filling the remaining
        // slots by score; a prolific exam period must not hide every file.
        const counts=new Map(),chosen=[],rest=[];
        for(const hit of hits){const n=counts.get(hit.kind)||0;if(n<15){chosen.push(hit);counts.set(hit.kind,n+1);}else rest.push(hit);}
        return chosen.concat(rest.slice(0,60-chosen.length));
    }
    function resolve(snapshot,result){
        if(!result||typeof result.id!=='string')return null;
        if(result.kind==='guide'&&guides.some(g=>g.id===result.id))return {kind:'help',section:result.id};
        if(!snapshot?.snapshot||result.revision!==snapshot.snapshot)return null;
        if(result.kind==='course'&&snapshot.courses.some(c=>c.id===result.id))return {kind:'course',ref:result.id};
        if(result.kind==='exam'){const e=snapshot.exams.find(e=>e.observation_id===result.id);if(e&&snapshot.courses.some(c=>c.id===e.course_id))return {kind:'course',ref:e.course_id,year:String(e.year??'?'),period:e.period};}
        if(result.kind==='artifact'){
            const a=(snapshot.artifacts||[]).find(a=>a.artifact_id===result.id);
            if(!a||!snapshot.courses.some(c=>c.id===a.course_id)||typeof a.path!=='string'||!(/^[a-f0-9]{40}$/).test(a.blob))return null;
            if(a.path.toLowerCase().endsWith('.pdf'))return {kind:'document',ref:{snapshot:snapshot.snapshot,path:a.path,blob:a.blob}};
            return {kind:'course',ref:a.course_id,year:String(a.year??'?'),period:a.period,artifact:a.artifact_id};
        }
        return null;
    }
    return {search,resolve,guides};
})();
if(typeof module!=='undefined')module.exports=Discovery;

function discoveryBoot(){
    const launcher=button('',discoveryOpen);launcher.id='discovery-launch';document.querySelector('.toolbar').prepend(launcher);
    const dialog=node('dialog');dialog.id='discovery-dialog';dialog.setAttribute('aria-labelledby','discovery-title');
    const heading=node('h2');heading.id='discovery-title';const query=node('input');query.id='discovery-query';query.type='search';query.maxLength=200;
    const filter=node('select');filter.id='discovery-filter';const results=node('div');results.id='discovery-results';results.setAttribute('aria-live','polite');
    const close=button('',()=>dialog.close());close.id='discovery-close';dialog.append(heading,query,filter,results,close);document.body.append(dialog);
    query.oninput=discoveryRender;filter.onchange=discoveryRender;
    // Search inputs may consume the first Escape to clear text. The command
    // palette owns Escape explicitly, so it always dismisses the modal.
    dialog.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();dialog.close();}},true);
    query.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key==='ArrowDown'){e.preventDefault();results.querySelector('button')?.focus();}});
    discoveryLabels();
}
function discoveryLabels(){
    const dialog=$('discovery-dialog');if(!dialog)return;const el=lang==='el',filter=$('discovery-filter'),old=filter.value;
    $('discovery-launch').textContent=el?'Αναζήτηση · Ctrl+K':'Search workspace · Ctrl+K';$('discovery-title').textContent=el?'Αναζήτηση χώρου εργασίας':'Search workspace';
    $('discovery-query').setAttribute('aria-label',el?'Αναζήτηση μαθημάτων, εξετάσεων, αρχείων και οδηγών':'Find courses, exams, files and guides');$('discovery-filter').setAttribute('aria-label',el?'Τύπος αποτελέσματος':'Result type');
    filter.replaceChildren(...select([['all',el?'Όλα':'All'],['course',el?'Μαθήματα':'Courses'],['exam',el?'Εξετάσεις':'Exams'],['artifact',el?'Αρχεία':'Files'],['guide',el?'Οδηγοί':'Guides'],['message',el?'Μηνύματα':'Messages']],old||'all',()=>{}).children);filter.value=old||'all';$('discovery-close').textContent=el?'Κλείσιμο':'Close';
    if(dialog.open)discoveryRender();
}
// D356 (plan C, step 1): the chat's messages in the same box, from the backend's local, read-only search (nothing is sent anywhere); the
// words go after a short pause so that typing does not ask at every key, and an answer that arrives late for older words is dropped.
let discoveryMsgTimer=0,discoveryMsgSeq=0;
function discoveryMessages(target,query,filter){
    clearTimeout(discoveryMsgTimer);const n=++discoveryMsgSeq,el=lang==='el';
    if((filter!=='all'&&filter!=='message')||typeof chatSearchRun!=='function')return;
    const terms=chatSearchTerms(query);
    if(!terms.length){if(filter==='message')target.append(node('p',el?'Γράψε λέξεις για να ψάξεις στα μηνύματα του chat.':'Type words to search the chat’s messages.'));return;}
    const section=node('section');section.className='discovery-group';section.dataset.group='message';section.hidden=true;section.append(node('h3',el?'Μηνύματα chat':'Chat messages'));target.append(section);
    discoveryMsgTimer=setTimeout(async()=>{
        const r=await chatSearchRun(query,null,filter==='message'?30:6);
        if(n!==discoveryMsgSeq||!section.isConnected)return;
        if(r.messages.length&&!chat.state)await chatLoad();  // the log exists (a copy that never used the chat has no hit): the names come from its state
        if(n!==discoveryMsgSeq||!section.isConnected)return;
        for(const m of r.messages){
            const c=chatChannel(m.ch),b=button('',()=>{$('discovery-dialog').close();chatGoto(m.ch,m.id);});b.className='discovery-result';b.dataset.kind='message';b.dataset.msgId=m.id;
            const words=node('span');chatMarked(words,chatSnippet(m.text,terms,140),terms);words.append(' · '+chatDayLabel(m.at)+' '+chatClock(m.at));
            b.append(node('strong',chatProfile(m.author).name+' · '+(c?chatChannelName(c):m.ch)),words);section.append(b);
        }
        section.hidden=!r.messages.length;
        if(r.messages.length)$('discovery-none')?.remove();
        else if(filter==='message')target.append(node('p',el?'Δεν βρέθηκε μήνυμα.':'No message found.'));
    },180);
}
function discoveryOpen(){const dialog=$('discovery-dialog');if(!dialog)return;if(!dialog.open)dialog.showModal();discoveryRender();$('discovery-query').focus();}
function discoveryRender(){
    const el=lang==='el',target=$('discovery-results');if(!target)return;
    const rows=Discovery.search(data,$('discovery-query').value,lang,$('discovery-filter').value);target.replaceChildren();
    // U2 (D272): a menu button the person hid stays reachable here, and does what its button does.
    const hiddenMenu=typeof settingsMenuHiddenButtons==='function'?settingsMenuHiddenButtons($('discovery-query').value):[];
    if(hiddenMenu.length){const section=node('section');section.className='discovery-group';section.append(node('h3',el?'Κρυμμένα κουμπιά του μενού':'Hidden menu buttons'));
        for(const m of hiddenMenu){const b=button('',()=>{$('discovery-dialog').close();$(m.id)?.click();});b.className='discovery-result';b.dataset.kind='menu';b.dataset.menuId=m.id;
            b.append(node('strong',m.label),node('span',el?'Κρυμμένο από το μενού · κάνει ό,τι και το κουμπί του':'Hidden from the menu · does what its button does'));section.append(b);}
        target.append(section);}
    const msgFilter=$('discovery-filter').value==='message';
    if(!rows.length&&!hiddenMenu.length&&!msgFilter){const none=node('p',el?'Δεν βρέθηκε αποτέλεσμα':'No matching result');none.id='discovery-none';target.append(none);}
    const labels={course:el?'Μάθημα':'Course',exam:el?'Πρόγραμμα εξέτασης (όχι αρχείο θέματος)':'Schedule observation (not an exam paper)',artifact:el?'Καταχωρισμένο αρχείο (όχι επαληθευμένη λύση)':'Listed file (not a verified solution)',guide:el?'Οδηγός':'Guide'};
    const matches={exact:el?'ακριβής τίτλος':'exact title',prefix:el?'αρχή τίτλου':'title prefix',title:el?'μέρος τίτλου':'title match',keywords:el?'λέξεις-κλειδιά':'keywords'};
    if(rows.length)target.append(node('p',el?`Εμφανίζονται ${rows.length} αποτελέσματα (έως 60)`:`Showing ${rows.length} results (up to 60)`));
    const sections=new Map();
    for(const row of rows){if(!sections.has(row.kind)){const section=node('section');section.className='discovery-group';section.append(node('h3',labels[row.kind]));sections.set(row.kind,section);target.append(section);}const b=button('',()=>{
        const route=Discovery.resolve(data,row);if(!route){discoveryRender();return;}
        $('discovery-dialog').close();if(route.kind==='help'){workspaceOpen('help');$('guide-'+route.section)?.focus();}else if(route.kind==='document'){dockOpen('document',route.ref);}else{dockOpen('course',route.ref,route);if(route.artifact&&typeof shellFocusArtifact==='function')shellFocusArtifact(route.ref,route.artifact);}
    });b.className='discovery-result';b.dataset.kind=row.kind;b.append(node('strong',row.title),node('span',[row.detail,row.source,matches[row.match]].filter(Boolean).join(' · ')));sections.get(row.kind).append(b);}
    discoveryMessages(target,$('discovery-query').value,$('discovery-filter').value);
    // R53: the same words as a question to the local Navigator (iteration 10).
    const q=$('discovery-query').value.trim();
    if(q&&typeof navAsk==='function'){const ask=button('',()=>{$('discovery-dialog').close();navAsk(q);});ask.id='discovery-ask';ask.dataset.kind='navigator';ask.append(node('strong',(el?'🧭 Ρώτα τον Navigator: «':'🧭 Ask the Navigator: “')+q.slice(0,120)+(el?'»':'”')),node('span',el?'Τοπικά, χωρίς αποστολή δεδομένων· προτείνει ενέργειες με «Κάνε το».':'Local, nothing is sent; proposes actions with “Do it”.'));target.append(ask);}
}
function helpPanel(panel){
    const el=lang==='el';panel.append(node('h2',tr('help')));
    // USER D216: "What DesMou does" lists every feature with its state on this computer; the Help
    // keeps the longer guides, and its Git and Forum paragraphs say what the registry says.
    if(typeof featuresOpen==='function'){const f=button('✨ '+tr('features'),featuresOpen);f.className='help-features';f.dataset.helpFeatures='1';panel.append(f);}
    const reg=id=>typeof featureText==='function'?featureText(id):'';
    const descriptions={study:el?'Ενημέρωσε τις δημόσιες πηγές ρητά ή διάβασε την τοπική cache. Αναζήτησε μάθημα/εξέταση και προσπάθησε πρώτα να λύσεις το θέμα. Οι εγγραφές προγράμματος δεν είναι αρχεία θεμάτων.':'Refresh approved public sources explicitly or read the local cache. Find a course or exam and attempt the problem first. Schedule observations are not exam files.',git:(el?'Επιλογή θέματος, σύνταξη λύσης, Git branch/PR, δύο ανεξάρτητοι έλεγχοι και έγκριση συντονιστή. ':'Choose a problem, write a solution, Git branch/PR, two independent reviews and coordinator approval. ')+(reg('github')||(el?'Η υποβολή δεν είναι ακόμη ενεργή.':'Submission is not enabled yet.')),planner:el?'Ο planner αποθηκεύει επιλογές, πρόοδο και σημειώσεις τοπικά. Δεν δημοσιεύει τα δεδομένα σου.':'The planner stores selections, progress, and notes locally. It does not publish your records.',pdf:el?'Από το μάθημα, κατέβασε διαθέσιμο PDF και άνοιξε το preview. Μετακίνησε την προβολή στο dock ή σε ξεχωριστό παράθυρο, όταν υποστηρίζεται.':'From a course, download an available PDF and open its preview. Move the view between docks or into a separate window where supported.'};
    descriptions.forum=(reg('forum')||(el?'Η σύνδεση με το Forum δεν έχει ακόμη ενεργοποιηθεί.':'The Forum connection is not enabled yet.'))+(el?' Οι συζητήσεις δεν υποκαθιστούν τους επιστημονικούς ελέγχους μιας λύσης μέσω Git.':' Discussion does not replace scientific review of a Git solution.');
    for(const g of Discovery.guides){const h=node('h3',el?g.el:g.en);h.id='guide-'+g.id;h.tabIndex=-1;panel.append(h,node('p',descriptions[g.id]));if(g.id==='study')panel.append(button(el?'Αναζήτηση':'Search',discoveryOpen));if(g.id==='planner')panel.append(button(tr('planner'),()=>workspaceOpen('planner')));}
    // D216: the executable (T014-A); the step-by-step guide is in the repository.
    if(reg('package')){const h=node('h3',el?'Το εκτελέσιμο':'The executable');h.id='guide-package';h.tabIndex=-1;
        panel.append(h,node('p',reg('package')),node('p',el?'Οδηγός βήμα-βήμα (EL/EN): docs/DESMOU_BUILD_APP.md στο repository· τα builds του CI κρατιούνται 14 ημέρες. Η άδεια του DesMou και η υπογραφή είναι αποφάσεις του ιδιοκτήτη.':'Step-by-step guide (EN/EL): docs/DESMOU_BUILD_APP.md in the repository; the CI builds are kept 14 days. DesMou’s licence and signing are the owner’s decisions.'));}
}
