'use strict';
// Bundled private planner. No network destination other than the authenticated local API.
const plannerWords={en:{title:'Personal planner',local:'Private · stored only on this device',schedule:'Schedule',study:'Study plan',notes:'Notes',favorites:'Favorites',refresh:'Reload planner',selectCourse:'Select course',selectExam:'Select exam',unselect:'Remove selection',save:'Save',remove:'Delete',new:'New',name:'Name',course:'Course',date:'Date',time:'Time',from:'From',to:'To',priority:'Priority',done:'Done',text:'Note',percent:'Progress (%)',topic:'Topic',item:'Item',category:'Collections',tags:'Tags',label:'Label',plans:'Study plans',tasks:'Tasks',progress:'Study progress',collections:'Collections',recommend:'Recommended source material',missing:'No items available',unknown:'Unknown',sourceChanged:'Source changed or missing',sameDay:'Same-day exams',consecutive:'Consecutive-day exams',privateEdit:'Personal override',sourceUnavailable:'Public cache unavailable; private records remain accessible.',conflict:'Data changed. Reload and review before retrying; draft preserved.',error:'Operation failed. No automatic retry or upload.',saved:'Saved locally',loading:'Loading private planner…',choose:'Choose…',all:'All',rating:'No rating evidence',create:'Create / update',topicProgress:'Topic progress',artifactProgress:'Problem progress',search:'Filter favorites'},el:{title:'Προσωπικός προγραμματισμός',local:'Ιδιωτικό · αποθήκευση μόνο στη συσκευή',schedule:'Εξετάσεις',study:'Πλάνο μελέτης',notes:'Σημειώσεις',favorites:'Αγαπημένα',refresh:'Επαναφόρτωση planner',selectCourse:'Επιλογή μαθήματος',selectExam:'Επιλογή εξέτασης',unselect:'Αφαίρεση επιλογής',save:'Αποθήκευση',remove:'Διαγραφή',new:'Νέο',name:'Όνομα',course:'Μάθημα',date:'Ημερομηνία',time:'Ώρα',from:'Από',to:'Έως',priority:'Προτεραιότητα',done:'Ολοκληρώθηκε',text:'Σημείωση',percent:'Πρόοδος (%)',topic:'Θέμα',item:'Στοιχείο',category:'Συλλογές',tags:'Ετικέτες',label:'Όνομα',plans:'Πλάνα μελέτης',tasks:'Εργασίες',progress:'Πρόοδος μελέτης',collections:'Συλλογές',recommend:'Προτεινόμενο υλικό πηγών',missing:'Δεν υπάρχουν διαθέσιμες εγγραφές',unknown:'Άγνωστο',sourceChanged:'Η πηγή άλλαξε ή λείπει',sameDay:'Εξετάσεις ίδιας ημέρας',consecutive:'Εξετάσεις διαδοχικών ημερών',privateEdit:'Προσωπική διόρθωση',sourceUnavailable:'Μη διαθέσιμη δημόσια cache· τα ιδιωτικά δεδομένα παραμένουν προσβάσιμα.',conflict:'Τα δεδομένα άλλαξαν. Επαναφορτώστε και ελέγξτε πριν την επανάληψη· το προσχέδιο διατηρείται.',error:'Αποτυχία ενέργειας. Καμία αυτόματη επανάληψη ή αποστολή.',saved:'Αποθηκεύτηκε τοπικά',loading:'Φόρτωση προσωπικού planner…',choose:'Επιλογή…',all:'Όλα',rating:'Χωρίς τεκμηριωμένη αξιολόγηση',create:'Δημιουργία / ενημέρωση',topicProgress:'Πρόοδος θέματος',artifactProgress:'Πρόοδος προβλήματος',search:'Φίλτρο αγαπημένων'}};
const pw=k=>plannerWords[lang][k]||k;
const plannerId=()=>crypto.randomUUID();
function plannerPanel(panel,t){
    const p=t.planner||(t.planner={section:'schedule',record:null,forms:new Map(),baselines:new Map(),editing:{},pending:false,message:''});
    p.panel=panel;
    const seen=data?.snapshot??null;
    if((!p.record||p.cacheSeen!==seen)&&!p.pending)plannerLoad(p);else plannerDraw(p);
}
async function plannerLoad(p){
    if(p.pending)return;
    p.pending=true;p.cacheSeen=data?.snapshot??null;
    if(!p.record&&p.panel?.isConnected)p.panel.replaceChildren(node('p',pw('loading')));
    try{p.record=await api('/api/planner');p.message='';}catch{p.message='error';}
    finally{p.pending=false;if(p.panel?.isConnected)plannerDraw(p);}
    if(p.record)plannerDraftsRestore(p); // R-18: offer drafts kept before a crash or restart
}
async function plannerWrite(p,request,after){
    if(p.pending)return;
    p.pending=true;
    if(p.panel?.isConnected)p.panel.querySelectorAll('button').forEach(b=>b.disabled=true);
    try{
        const response=await api('/api/planner',request);
        if(after)after(response);
        p.message='saved';
        plannerDraftsTick(); // R-18: the saved form is no longer a draft
        try{p.record=await api('/api/planner');}catch{p.message='error';p.record=null;}
    }catch(e){p.message=e.status===409?'conflict':'error';}
    finally{p.pending=false;if(p.panel?.isConnected)plannerDraw(p);}
}
function plannerCard(root,title){const e=node('article');e.className='planner-card';e.append(node('h3',title));root.append(e);return e;}
function plannerField(root,label,control){const el=node('label');el.className='planner-field';el.append(node('span',label),control);root.append(el);return control;}
function plannerInput(type,value,change){const e=node('input');e.type=type;if(type==='checkbox')e.checked=!!value;else e.value=value??'';e.oninput=()=>change(type==='checkbox'?e.checked:e.value);return e;}
function plannerChoice(options,value,change){return select([['',pw('choose')],...options],value??'',change);}
function plannerRecords(p,kind){return p.record?.records[kind]||[];}
function plannerCourseOptions(p,selected=false){
    const rows=new Map((data?.courses||[]).map(c=>[c.id,c.title]));
    for(const r of plannerRecords(p,'course'))if(!rows.has(r.entity_id))rows.set(r.entity_id,r.value.title);
    const chosen=new Set(plannerRecords(p,'course').filter(r=>r.value.selected).map(r=>r.entity_id));
    return [...rows].filter(([id])=>!selected||chosen.has(id)).sort((a,b)=>a[1].localeCompare(b[1],lang));
}
function plannerForm(p,key,initial){if(!p.forms.has(key)){p.forms.set(key,{...initial});p.baselines.set(key,JSON.stringify(initial));}return p.forms.get(key);}
function plannerHasUnsaved(t){const p=t.planner;return !!p&&(p.pending||[...p.forms].some(([k,v])=>!['choices','favoriteFilter'].includes(k)&&p.baselines.get(k)!==JSON.stringify(v)));}
function plannerMayClose(t){return !plannerHasUnsaved(t)||windowsWindowOf(t).confirm(lang==='el'?'Υπάρχουν μη αποθηκευμένες αλλαγές ή ενεργή εργασία. Κλείσιμο;':'Unsaved changes or an active operation. Close?');}
function plannerSelect(p,kind,id){
    if(!id||!data?.snapshot)return;
    const old=plannerRecords(p,kind).find(r=>r.entity_id===id);
    plannerWrite(p,{kind,action:'select',id,expected:old?.revision??null,snapshot:data.snapshot});
}
function plannerUnselect(p,kind,row){plannerWrite(p,{kind,action:'unselect',id:row.entity_id,expected:row.revision});}
function plannerSchedule(root,p){
    const choices=plannerCard(root,pw('selectCourse')),state=plannerForm(p,'choices',{course:'',examCourse:'',period:'',exam:''});
    const all=plannerCourseOptions(p).filter(([id])=>data?.courses.some(c=>c.id===id));
    const course=plannerField(choices,pw('course'),plannerChoice(all,state.course,v=>state.course=v));
    choices.append(button(pw('selectCourse'),()=>plannerSelect(p,'course',course.value)));
    const chosen=plannerRecords(p,'course').filter(r=>r.value.selected);
    const list=node('div');list.className='planner-list';
    for(const r of chosen){const line=node('div');line.append(node('span',r.value.title),button(pw('unselect'),()=>plannerUnselect(p,'course',r)));list.append(line);}choices.append(list);
    const examCard=plannerCard(root,pw('selectExam'));
    const opts=plannerCourseOptions(p,true);
    if(!opts.some(([id])=>id===state.examCourse))state.examCourse=opts[0]?.[0]||'';
    plannerField(examCard,pw('course'),plannerChoice(opts,state.examCourse,v=>{state.examCourse=v;state.period='';state.exam='';plannerDraw(p);}));
    const exams=(data?.exams||[]).filter(e=>e.course_id===state.examCourse&&e.exam_id);
    const periods=[...new Set(exams.map(e=>`${e.year} · ${e.period}`))].sort().reverse();
    const period=select([['',pw('all')],...periods.map(x=>[x,x])],state.period,v=>{state.period=v;state.exam='';plannerDraw(p);});
    plannerField(examCard,tr('period'),period);
    const observations=exams.filter(e=>!state.period||`${e.year} · ${e.period}`===state.period);
    const ex=plannerField(examCard,pw('selectExam'),plannerChoice(observations.map(e=>[e.observation_id,`${e.year} · ${e.raw_period} · ${e.date||pw('unknown')} ${e.time||pw('unknown')} · ${e.source_cell||e.observation_id}`]),state.exam,v=>state.exam=v));
    examCard.append(button(pw('selectExam'),()=>plannerSelect(p,'exam',ex.value)));
    const sched=plannerCard(root,pw('schedule'));
    const courses=new Map(plannerCourseOptions(p));
    if(!p.record.schedule.length)sched.append(node('p',pw('missing')));
    for(const r of p.record.schedule){const stored=plannerRecords(p,'exam').find(x=>x.entity_id===r.id);if(!stored)continue;
        const box=node('article');box.className='planner-exam';box.append(node('strong',courses.get(r.course_id)||r.course_id),node('p',`${r.date||pw('unknown')} · ${r.time||pw('unknown')} · ${r.timezone}`));
        const flags=[r.overridden&&pw('privateEdit'),r.source_status!=='current'&&pw('sourceChanged'),r.same_day&&pw('sameDay'),r.consecutive_day&&pw('consecutive')].filter(Boolean);
        if(flags.length){const warn=node('p',flags.join(' · '));warn.className='planner-warning';box.append(warn);}
        const draft=plannerForm(p,'exam:'+r.id,{override_date:stored.value.override_date||'',override_time:stored.value.override_time||''});
        const fields=node('div');fields.className='planner-fields';plannerField(fields,pw('date'),plannerInput('date',draft.override_date,v=>draft.override_date=v));plannerField(fields,pw('time'),plannerInput('time',draft.override_time,v=>draft.override_time=v));box.append(fields);
        box.append(button(pw('save'),()=>plannerWrite(p,{action:'save',kind:'exam',id:r.id,expected:stored.revision,value:{override_date:draft.override_date||null,override_time:draft.override_time||null}},()=>p.forms.delete('exam:'+r.id))),button(pw('unselect'),()=>plannerUnselect(p,'exam',stored)));sched.append(box);
    }
    const rec=plannerCard(root,pw('recommend'));
    if(!p.record.recommendations.length)rec.append(node('p',pw('missing')));
    for(const r of p.record.recommendations){const line=node('p',`${r.path} · ${pw('rating')} `);line.append(button(pw('course'),()=>workspaceOpen('course',r.course_id)));rec.append(line);}
}
function plannerEditor(root,p,kind,title,initial,fields,encode=x=>x,customLabel){
    const card=plannerCard(root,title),rows=plannerRecords(p,kind);
    let id=p.editing[kind]||'';if(id&&!rows.some(r=>r.entity_id===id))id='';
    const row=rows.find(r=>r.entity_id===id),key=kind+':'+(id||'new');
    const label=r=>customLabel?customLabel(r.value):r.value.title||r.value.name||r.value.label||r.value.text?.slice(0,70)||r.entity_id;
    const pick=select([['',pw('new')],...rows.map(r=>[r.entity_id,label(r)])],id,v=>{p.editing[kind]=v;plannerDraw(p);});
    plannerField(card,title,pick);
    const draft=plannerForm(p,key,row?{...row.value}:{...initial});
    for(const f of fields){const [name,caption,type,options]=f;let input;
        if(type==='select')input=plannerChoice(options,draft[name],v=>draft[name]=v);
        else if(type==='multiple'){input=node('select');input.multiple=true;input.size=Math.min(5,Math.max(2,options.length));for(const [v,l] of options){const option=node('option',l);option.value=v;option.selected=(draft[name]||[]).includes(v);input.append(option);}input.onchange=()=>draft[name]=[...input.selectedOptions].map(x=>x.value);}
        else if(type==='textarea'){input=node('textarea');input.value=draft[name]??'';input.oninput=()=>draft[name]=input.value;}
        else input=plannerInput(type,draft[name],v=>draft[name]=v);
        plannerField(card,caption,input);
    }
    card.append(button(pw('save'),()=>{let value;try{value=encode({...draft},row);}catch{p.message='error';plannerDraw(p);return;}plannerWrite(p,{kind,action:'save',id:id||plannerId(),expected:row?.revision??null,value},res=>{p.forms.delete(key);p.editing[kind]=res.entity_id;});}));
    if(row)card.append(button(pw('remove'),()=>plannerWrite(p,{kind,action:'save',id,expected:row.revision,value:null},()=>{p.forms.delete(key);p.editing[kind]='';})));
}
function plannerStudy(root,p){
    const courses=plannerCourseOptions(p),courseField=['course_id',pw('course'),'select',courses];
    plannerEditor(root,p,'plan',pw('plans'),{title:'',date_from:'',date_to:''},[['title',pw('name'),'text'],['date_from',pw('from'),'date'],['date_to',pw('to'),'date']],v=>({...v,date_from:v.date_from||null,date_to:v.date_to||null}));
    plannerEditor(root,p,'task',pw('tasks'),{title:'',course_id:'',date:'',priority:1,done:false},[['title',pw('name'),'text'],courseField,['date',pw('date'),'date'],['priority',pw('priority'),'number'],['done',pw('done'),'checkbox']],v=>({...v,course_id:v.course_id||null,date:v.date||null,priority:Number(v.priority)}));
    const tags=plannerRecords(p,'tag').map(r=>[r.entity_id,r.value.name]);
    const artifacts=(data?.artifacts||[]).filter(a=>a.course_id);
    const options=[...tags.map(([id,label])=>['topic:'+id,pw('topic')+': '+label]),...artifacts.map(a=>['blob:'+a.blob,pw('artifactProgress')+': '+a.path])];
    plannerEditor(root,p,'progress',pw('progress'),{course_id:'',subject:'',percent:0},[courseField,['subject',pw('item'),'select',options],['percent',pw('percent'),'number']],(v,row)=>{
        if(!v.subject&&row)return {...row.value,course_id:v.course_id||null,percent:Number(v.percent)};
        const [type,...parts]=(v.subject||'').split(':');const id=parts.join(':');
        if(type==='topic'&&tags.some(([key])=>key===id))return {course_id:v.course_id||null,subject_kind:'topic',subject_id:id,sources:[],percent:Number(v.percent),topic_ids:[id]};
        const a=artifacts.find(a=>type==='blob'&&a.blob===id);if(!a)throw Error('missing');
        return {course_id:a.course_id,subject_kind:'problem',subject_id:a.blob,sources:[a.source],percent:Number(v.percent),topic_ids:[]};
    },v=>`${v.subject_kind} · ${v.percent}% · ${v.subject_id}`);
}
function plannerNotes(root,p){plannerEditor(root,p,'note',pw('notes'),{course_id:'',text:''},[['course_id',pw('course'),'select',plannerCourseOptions(p)],['text',pw('text'),'textarea']],v=>({course_id:v.course_id||null,text:v.text}));}
function plannerFavorites(root,p){
    plannerEditor(root,p,'collection',pw('collections'),{name:''},[['name',pw('name'),'text']]);
    plannerEditor(root,p,'tag',pw('tags'),{name:''},[['name',pw('name'),'text']]);
    const collections=plannerRecords(p,'collection').map(r=>[r.entity_id,r.value.name]),tags=plannerRecords(p,'tag').map(r=>[r.entity_id,r.value.name]);
    const choices=new Map();
    for(const r of plannerRecords(p,'course'))choices.set('course|'+r.entity_id,{item_kind:'course',item_id:r.entity_id,label:r.value.title,sources:r.value.sources,pinned_revision:null});
    for(const r of plannerRecords(p,'exam'))choices.set('exam|'+r.entity_id,{item_kind:'exam',item_id:r.entity_id,label:r.value.date||r.entity_id,sources:r.value.sources,pinned_revision:null});
    for(const a of data?.artifacts||[])choices.set('document|'+a.blob,{item_kind:'document',item_id:a.blob,label:a.path,sources:[a.source],pinned_revision:a.blob});
    plannerEditor(root,p,'favorite',pw('favorites'),{item:'',label:'',collection_ids:[],tag_ids:[]},[['item',pw('item'),'select',[...choices].map(([k,v])=>[k,v.label])],['label',pw('label'),'text'],['collection_ids',pw('category'),'multiple',collections],['tag_ids',pw('tags'),'multiple',tags]],(v,row)=>{
        const item=v.item?choices.get(v.item):row?.value;if(!item)throw Error('missing');
        return {item_kind:item.item_kind,item_id:item.item_id,sources:item.sources,pinned_revision:item.pinned_revision,label:v.label||item.label,collection_ids:v.collection_ids,tag_ids:v.tag_ids};
    });
    const filter=plannerCard(root,pw('search')),state=plannerForm(p,'favoriteFilter',{query:'',collection:'',tag:''}),list=node('div');
    function display(){list.replaceChildren(...plannerRecords(p,'favorite').filter(r=>(!state.collection||r.value.collection_ids.includes(state.collection))&&(!state.tag||r.value.tag_ids.includes(state.tag))&&norm(r.value.label).includes(norm(state.query))).map(r=>node('p',r.value.label)));}
    plannerField(filter,pw('search'),plannerInput('search',state.query,v=>{state.query=v;display();}));
    plannerField(filter,pw('category'),select([['',pw('all')],...collections],state.collection,v=>{state.collection=v;display();}));
    plannerField(filter,pw('tags'),select([['',pw('all')],...tags],state.tag,v=>{state.tag=v;display();}));filter.append(list);display();
}
function plannerDraw(p){
    const panel=p.panel;if(!panel?.isConnected)return;const scroll=panel.scrollTop;panel.replaceChildren();
    const root=node('div');root.className='planner-root';panel.append(root);
    const head=node('div');head.className='planner-head';head.append(node('h2',pw('title')),node('p',pw('local')),button(pw('refresh'),()=>plannerLoad(p)));root.append(head);
    const message=node('p',p.message?pw(p.message):'');message.setAttribute('role','status');message.className='planner-status';root.append(message);plannerDraftsNotice(root,p);
    if(!p.record){if(p.pending)root.append(node('p',pw('loading')));return;}
    if(p.record.source_error)root.append(node('p',pw('sourceUnavailable')));
    const nav=node('div');nav.className='planner-nav';for(const k of ['schedule','study','notes','favorites']){const b=button(pw(k),()=>{p.section=k;plannerDraw(p);});b.setAttribute('aria-pressed',String(p.section===k));nav.append(b);}root.append(nav);
    ({schedule:plannerSchedule,study:plannerStudy,notes:plannerNotes,favorites:plannerFavorites}[p.section])(root,p);
    if(p.pending)root.querySelectorAll('button').forEach(b=>b.disabled=true);panel.scrollTop=scroll;
}
