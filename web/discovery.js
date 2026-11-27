'use strict';
// Read-only discovery over the already-authorized public catalogue and bundled help.
// No planner records, network requests, arbitrary URLs, or executable commands.
const Discovery=(()=>{
    const normalize=value=>String(value??'').normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replace(/ς/g,'σ').trim();
    const guides=[{id:'study',en:'Find past exams and study material',el:'Βρες παλιά θέματα και υλικό μελέτης',aliases:'exam exams previous past study θέματα εξεταστική'},{id:'git',en:'Contribute a solution through Git',el:'Συνεισφορά λύσης μέσω Git',aliases:'git branch commit review pr solution λύσεις υποβολή'},{id:'planner',en:'Private planner and notes',el:'Ιδιωτικός planner και σημειώσεις',aliases:'planner progress notes πρόγραμμα μελέτη'},{id:'pdf',en:'PDF previews and separate windows',el:'Προβολή PDF και ξεχωριστά παράθυρα',aliases:'pdf document docking windows έγγραφα παράθυρα'}];
    function search(snapshot,query,language='en',filter='all'){
        const q=normalize(String(query??'').slice(0,200)),tokens=q.split(/\s+/).filter(Boolean).slice(0,12);const hits=[];
        const add=(kind,id,title,detail,terms,revision=null)=>{
            if(filter!=='all'&&filter!==kind)return;
            const name=normalize(title),hay=normalize(terms);
            if(tokens.some(t=>!hay.includes(t)))return;
            const score=(q&&name===q?100:q&&name.startsWith(q)?60:q&&name.includes(q)?30:0)+(kind==='course'?5:kind==='guide'?(q?2:10):0);
            hits.push({kind,id,title,detail,revision,score});
        };
        for(const g of guides)add('guide',g.id,g[language]||g.en,language==='el'?'Ενσωματωμένος οδηγός':'Bundled guide',`${g.en} ${g.el} ${g.aliases}`);
        if(snapshot?.snapshot){
            const courses=new Map(snapshot.courses.map(c=>[c.id,c]));
            for(const c of snapshot.courses)add('course',c.id,c.title,c.unresolved?'?':c.semesters.join(' / '),`${c.title} ${(c.titles||[]).join(' ')} ${c.id}`,snapshot.snapshot);
            if(q||filter==='exam')for(const e of snapshot.exams){const c=courses.get(e.course_id);if(!c||!e.observation_id)continue;const detail=[e.year,e.raw_period,e.date].filter(Boolean).join(' · ');add('exam',e.observation_id,c.title+' · '+detail,language==='el'?'Εγγραφή προγράμματος — όχι αρχείο θέματος':'Schedule observation — not an exam paper',`${(c.titles||[]).join(' ')} ${c.title} ${detail} ${e.period}`,snapshot.snapshot);}
        }
        return hits.sort((a,b)=>b.score-a.score||a.title.localeCompare(b.title)||a.id.localeCompare(b.id)).slice(0,60);
    }
    function resolve(snapshot,result){
        if(!result||typeof result.id!=='string')return null;
        if(result.kind==='guide'&&guides.some(g=>g.id===result.id))return {kind:'help',section:result.id};
        if(!snapshot?.snapshot||result.revision!==snapshot.snapshot)return null;
        if(result.kind==='course'&&snapshot.courses.some(c=>c.id===result.id))return {kind:'course',ref:result.id};
        if(result.kind==='exam'){const e=snapshot.exams.find(e=>e.observation_id===result.id);if(e&&snapshot.courses.some(c=>c.id===e.course_id))return {kind:'course',ref:e.course_id,year:String(e.year??'?'),period:e.period};}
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
    $('discovery-query').setAttribute('aria-label',el?'Αναζήτηση μαθημάτων, εξετάσεων και οδηγών':'Find courses, exams and guides');$('discovery-filter').setAttribute('aria-label',el?'Τύπος αποτελέσματος':'Result type');
    filter.replaceChildren(...select([['all',el?'Όλα':'All'],['course',el?'Μαθήματα':'Courses'],['exam',el?'Εξετάσεις':'Exams'],['guide',el?'Οδηγοί':'Guides']],old||'all',()=>{}).children);filter.value=old||'all';$('discovery-close').textContent=el?'Κλείσιμο':'Close';
    if(dialog.open)discoveryRender();
}
function discoveryOpen(){const dialog=$('discovery-dialog');if(!dialog)return;if(!dialog.open)dialog.showModal();discoveryRender();$('discovery-query').focus();}
function discoveryRender(){
    const el=lang==='el',target=$('discovery-results');if(!target)return;
    const rows=Discovery.search(data,$('discovery-query').value,lang,$('discovery-filter').value);target.replaceChildren();
    if(!rows.length)target.append(node('p',el?'Δεν βρέθηκε αποτέλεσμα':'No matching result'));
    for(const row of rows){const b=button('',()=>{
        const route=Discovery.resolve(data,row);if(!route){discoveryRender();return;}
        $('discovery-dialog').close();if(route.kind==='help'){workspaceOpen('help');$('guide-'+route.section)?.focus();}else dockOpen('course',route.ref,route);
    });b.className='discovery-result';b.dataset.kind=row.kind;const kind={course:el?'Μάθημα':'Course',exam:el?'Εξέταση':'Exam',guide:el?'Οδηγός':'Guide'}[row.kind];b.append(node('strong',row.title),node('span',kind+' · '+row.detail));target.append(b);}
}
function helpPanel(panel){
    const el=lang==='el';panel.append(node('h2',tr('help')));
    const descriptions={study:el?'Ενημέρωσε τις δημόσιες πηγές ρητά ή διάβασε την τοπική cache. Αναζήτησε μάθημα/εξέταση και προσπάθησε πρώτα να λύσεις το θέμα. Οι εγγραφές προγράμματος δεν είναι αρχεία θεμάτων.':'Refresh approved public sources explicitly or read the local cache. Find a course or exam and attempt the problem first. Schedule observations are not exam files.',git:el?'Μελλοντική ροή: επιλογή θέματος, σύνταξη λύσης, Git branch/PR, δύο ανεξάρτητοι έλεγχοι και έγκριση συντονιστή. Η υποβολή δεν είναι ακόμη ενεργή.':'Planned flow: choose a problem, write a solution, Git branch/PR, two independent reviews, and coordinator approval. Submission is not enabled yet.',planner:el?'Ο planner αποθηκεύει επιλογές, πρόοδο και σημειώσεις τοπικά. Δεν δημοσιεύει τα δεδομένα σου.':'The planner stores selections, progress, and notes locally. It does not publish your records.',pdf:el?'Από το μάθημα, κατέβασε διαθέσιμο PDF και άνοιξε το preview. Μετακίνησε την προβολή στο dock ή σε ξεχωριστό παράθυρο, όταν υποστηρίζεται.':'From a course, download an available PDF and open its preview. Move the view between docks or into a separate window where supported.'};
    for(const g of Discovery.guides){const h=node('h3',el?g.el:g.en);h.id='guide-'+g.id;h.tabIndex=-1;panel.append(h,node('p',descriptions[g.id]));if(g.id==='study')panel.append(button(el?'Αναζήτηση':'Search',discoveryOpen));if(g.id==='planner')panel.append(button(tr('planner'),()=>workspaceOpen('planner')));}
}
