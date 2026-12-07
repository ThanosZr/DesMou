'use strict';
// Bundled private planner. No network destination other than the authenticated local API.
const plannerWords={en:{title:'Personal planner',local:'Private · stored only on this device',schedule:'Schedule',study:'Study plan',notes:'Notes',favorites:'Favorites',refresh:'Reload planner',selectCourse:'Select course',selectExam:'Select exam',unselect:'Remove selection',save:'Save',remove:'Delete',new:'New',name:'Name',course:'Course',date:'Date',time:'Time',from:'From',to:'To',priority:'Priority',done:'Done',text:'Note',percent:'Progress (%)',topic:'Topic',item:'Item',category:'Collections',tags:'Tags',label:'Label',plans:'Study plans',tasks:'Tasks',progress:'Study progress',collections:'Collections',recommend:'Recommended source material',missing:'No items available',unknown:'Unknown',sourceChanged:'Source changed or missing',sameDay:'Same-day exams',consecutive:'Consecutive-day exams',privateEdit:'Personal override',sourceUnavailable:'Public cache unavailable; private records remain accessible.',conflict:'Data changed. Reload and review before retrying; draft preserved.',error:'Operation failed. No automatic retry or upload.',saved:'Saved locally',loading:'Loading private planner…',choose:'Choose…',all:'All',rating:'No rating evidence',create:'Create / update',topicProgress:'Topic progress',artifactProgress:'Problem progress',search:'Filter favorites',phone:'📱 HTML for your phone',phoneTitle:'My plan',phoneSaved:'Saved to your Downloads as an HTML file. Send it to your phone (e-mail, Viber, Telegram, Bluetooth) and open it: it works offline and has no scripts.',phoneMade:'Made with DesMou',readOnly:'A read-only copy: change it in DesMou and make a new one.',today:'today',tomorrow:'tomorrow',inDays:'in {n} days',past:'past',noExams:'No exams selected yet.',pri:'priority'},el:{title:'Προσωπικός προγραμματισμός',local:'Ιδιωτικό · αποθήκευση μόνο στη συσκευή',schedule:'Εξετάσεις',study:'Πλάνο μελέτης',notes:'Σημειώσεις',favorites:'Αγαπημένα',refresh:'Επαναφόρτωση planner',selectCourse:'Επιλογή μαθήματος',selectExam:'Επιλογή εξέτασης',unselect:'Αφαίρεση επιλογής',save:'Αποθήκευση',remove:'Διαγραφή',new:'Νέο',name:'Όνομα',course:'Μάθημα',date:'Ημερομηνία',time:'Ώρα',from:'Από',to:'Έως',priority:'Προτεραιότητα',done:'Ολοκληρώθηκε',text:'Σημείωση',percent:'Πρόοδος (%)',topic:'Θέμα',item:'Στοιχείο',category:'Συλλογές',tags:'Ετικέτες',label:'Όνομα',plans:'Πλάνα μελέτης',tasks:'Εργασίες',progress:'Πρόοδος μελέτης',collections:'Συλλογές',recommend:'Προτεινόμενο υλικό πηγών',missing:'Δεν υπάρχουν διαθέσιμες εγγραφές',unknown:'Άγνωστο',sourceChanged:'Η πηγή άλλαξε ή λείπει',sameDay:'Εξετάσεις ίδιας ημέρας',consecutive:'Εξετάσεις διαδοχικών ημερών',privateEdit:'Προσωπική διόρθωση',sourceUnavailable:'Μη διαθέσιμη δημόσια cache· τα ιδιωτικά δεδομένα παραμένουν προσβάσιμα.',conflict:'Τα δεδομένα άλλαξαν. Επαναφορτώστε και ελέγξτε πριν την επανάληψη· το προσχέδιο διατηρείται.',error:'Αποτυχία ενέργειας. Καμία αυτόματη επανάληψη ή αποστολή.',saved:'Αποθηκεύτηκε τοπικά',loading:'Φόρτωση προσωπικού planner…',choose:'Επιλογή…',all:'Όλα',rating:'Χωρίς τεκμηριωμένη αξιολόγηση',create:'Δημιουργία / ενημέρωση',topicProgress:'Πρόοδος θέματος',artifactProgress:'Πρόοδος προβλήματος',search:'Φίλτρο αγαπημένων',phone:'📱 HTML για το κινητό',phoneTitle:'Το πρόγραμμά μου',phoneSaved:'Αποθηκεύτηκε στις Λήψεις ως αρχείο HTML. Στείλ’ το στο κινητό σου (email, Viber, Telegram, Bluetooth) και άνοιξέ το: δουλεύει χωρίς internet και δεν έχει scripts.',phoneMade:'Φτιάχτηκε με το DesMou',readOnly:'Αντίγραφο μόνο για ανάγνωση: οι αλλαγές γίνονται στο DesMou, και μετά φτιάχνεις νέο.',today:'σήμερα',tomorrow:'αύριο',inDays:'σε {n} ημέρες',past:'πέρασε',noExams:'Δεν έχεις επιλέξει ακόμα εξετάσεις.',pri:'προτεραιότητα'}};
// USER D293, D294 (P3 (a)): the plan in any calendar, with no account: a calendar file (.ics), and Google
// Calendar's own page filled in for one exam (the address built by the backend, desmou/core/calendar.py).
Object.assign(plannerWords.en,{ics:'📅 Calendar file (.ics)',icsSaved:'Saved to your Downloads as a calendar file (.ics): your exams, study plans and dated tasks. Import it in Google Calendar (Settings → Import & export), Apple Calendar or Outlook; importing it again updates the same events.',
    icsExam:'Exam',icsStudy:'Study',icsTask:'Task',icsDuration:'The 3 hours are an estimate: change them in your calendar.',icsCalendar:'DesMou · My plan',
    google:'＋ Google Calendar',googleWhat:'Opens Google Calendar’s own page in your browser with this exam’s title and time filled in. Nothing else is sent, and nothing is saved until you save it there.',
    googleOpened:'Google Calendar opened in your browser: check the event and save it there.'});
Object.assign(plannerWords.el,{ics:'📅 Αρχείο ημερολογίου (.ics)',icsSaved:'Αποθηκεύτηκε στις Λήψεις ως αρχείο ημερολογίου (.ics): οι εξετάσεις, τα πλάνα μελέτης και οι εργασίες με ημερομηνία. Φόρτωσέ το στο Google Calendar (Ρυθμίσεις → Εισαγωγή και εξαγωγή), στο Apple Calendar ή στο Outlook· αν το φορτώσεις ξανά, ενημερώνει τα ίδια γεγονότα.',
    icsExam:'Εξέταση',icsStudy:'Μελέτη',icsTask:'Εργασία',icsDuration:'Οι 3 ώρες είναι εκτίμηση: άλλαξέ τες στο ημερολόγιό σου.',icsCalendar:'DesMou · Το πρόγραμμά μου',
    google:'＋ Google Calendar',googleWhat:'Ανοίγει τη σελίδα του Google Calendar στον browser σου με τον τίτλο και την ώρα αυτής της εξέτασης. Τίποτα άλλο δεν στέλνεται, και τίποτα δεν αποθηκεύεται πριν το αποθηκεύσεις εκεί.',
    googleOpened:'Το Google Calendar άνοιξε στον browser σου: έλεγξε το γεγονός και αποθήκευσέ το εκεί.'});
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
        if(r.date){const g=button(pw('google'),()=>plannerGoogle(p,courses.get(r.course_id)||r.course_id,r.date,r.time));g.className='planner-google';g.title=pw('googleWhat');g.setAttribute('aria-description',pw('googleWhat'));box.append(g);}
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
    const head=node('div');head.className='planner-head';head.append(node('h2',pw('title')),node('p',pw('local')),button(pw('refresh'),()=>plannerLoad(p)));if(p.record){const phone=button(pw('phone'),()=>plannerPhoneExport(p));phone.className='planner-phone';const ics=button(pw('ics'),()=>plannerIcsExport(p));ics.className='planner-ics';head.append(phone,ics);}root.append(head);
    const message=node('p',p.message?pw(p.message):'');message.setAttribute('role','status');message.className='planner-status';root.append(message);plannerDraftsNotice(root,p);
    if(!p.record){if(p.pending)root.append(node('p',pw('loading')));return;}
    if(p.record.source_error)root.append(node('p',pw('sourceUnavailable')));
    const nav=node('div');nav.className='planner-nav';for(const k of ['schedule','study','notes','favorites']){const b=button(pw(k),()=>{p.section=k;plannerDraw(p);});b.setAttribute('aria-pressed',String(p.section===k));nav.append(b);}root.append(nav);
    ({schedule:plannerSchedule,study:plannerStudy,notes:plannerNotes,favorites:plannerFavorites}[p.section])(root,p);
    if(p.pending)root.querySelectorAll('button').forEach(b=>b.disabled=true);panel.scrollTop=scroll;
}
// USER D213: the plan as one HTML file to send to a phone. Self-contained and inert: inline style, no
// script, no link or image to load, a Content-Security-Policy that forbids everything else; every
// value is escaped. Built from the planner's own records (nothing is fetched or sent).
function plannerPhoneHtml({schedule=[],plans=[],tasks=[],notes=[],courses={},language='el',now=new Date()}){
    const w=k=>(plannerWords[language]||plannerWords.en)[k]||k;
    const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    const locale=language==='el'?'el-GR':'en-GB';
    const day=s=>{const m=/^(\d{4})-(\d{2})-(\d{2})$/.exec(s||'');return m?new Date(+m[1],+m[2]-1,+m[3]):null;};
    const fmt=(d,o)=>new Intl.DateTimeFormat(locale,o).format(d);
    const midnight=new Date(now.getFullYear(),now.getMonth(),now.getDate());
    const until=d=>{const n=Math.round((d-midnight)/86400000);return n<0?w('past'):n===0?w('today'):n===1?w('tomorrow'):w('inDays').replace('{n}',n);};
    const course=id=>courses[id]||id||'';
    const dateText=s=>{const d=day(s);return d?fmt(d,{weekday:'short',day:'numeric',month:'short',year:'numeric'}):(s||w('unknown'));};
    const exams=[...schedule].sort((a,b)=>((a.date||'9999')+(a.time||'')).localeCompare((b.date||'9999')+(b.time||'')));
    const examHtml=exams.length?exams.map(r=>{const d=day(r.date),soon=d&&d>=midnight&&(d-midnight)/86400000<=7;
        const flags=[r.overridden&&w('privateEdit'),r.source_status&&r.source_status!=='current'&&w('sourceChanged'),r.same_day&&w('sameDay'),r.consecutive_day&&w('consecutive')].filter(Boolean);
        return `<article class="exam${soon?' soon':''}${d&&d<midnight?' past':''}"><div class="when">${d?`<b>${esc(fmt(d,{day:'numeric'}))}</b><span>${esc(fmt(d,{month:'short'}))}</span>`:'<b>?</b>'}</div><div class="what"><h3>${esc(course(r.course_id))}</h3><p>${esc(dateText(r.date))} · ${esc(r.time||w('unknown'))}${d?` · <em>${esc(until(d))}</em>`:''}</p>${flags.length?`<p class="warn">${esc(flags.join(' · '))}</p>`:''}</div></article>`;}).join(''):`<p class="none">${esc(w('noExams'))}</p>`;
    const planHtml=plans.map(v=>`<div class="row"><b>${esc(v.title)}</b><span>${esc([v.date_from&&dateText(v.date_from),v.date_to&&dateText(v.date_to)].filter(Boolean).join(' – '))}</span></div>`).join('');
    const taskRows=[...tasks].sort((a,b)=>(a.done-b.done)||((a.date||'9999').localeCompare(b.date||'9999'))||((b.priority||0)-(a.priority||0)));
    const taskHtml=taskRows.map(v=>`<li class="${v.done?'done':''}"><span class="box">${v.done?'✓':''}</span><span><b>${esc(v.title)}</b><small>${esc([course(v.course_id),v.date&&dateText(v.date),v.priority&&w('pri')+' '+v.priority].filter(Boolean).join(' · '))}</small></span></li>`).join('');
    const noteHtml=notes.map(v=>`<article class="note">${v.course_id?`<h3>${esc(course(v.course_id))}</h3>`:''}<p>${esc(v.text).replace(/\n/g,'<br>')}</p></article>`).join('');
    const section=(icon,title,body)=>body?`<section><h2>${icon} ${esc(title)}</h2>${body}</section>`:'';
    const css='*{box-sizing:border-box}body{margin:0;font:16px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:#17344d;background:linear-gradient(180deg,#e6f4fd,#f6fafd 240px)}main{max-width:640px;margin:0 auto;padding:16px 14px 40px}'
        +'header{display:flex;align-items:center;gap:12px;margin:6px 0 18px}.logo{width:44px;height:44px;border-radius:13px;display:grid;place-items:center;font-weight:800;font-size:22px;color:#fff;background:linear-gradient(180deg,#fbcfe8,#f472b6 55%,#db2777);box-shadow:0 4px 0 #9d174d,0 8px 14px #9d174d40}'
        +'h1{margin:0;font-size:1.45rem;letter-spacing:-.02em}header p{margin:2px 0 0;color:#5b7b94;font-size:.85rem}h2{font-size:1.05rem;margin:22px 0 10px}h3{margin:0 0 2px;font-size:1rem}'
        +'.exam{display:flex;gap:12px;align-items:stretch;background:#fff;border:1px solid #d3e3f0;border-radius:14px;padding:10px 12px;margin:8px 0;box-shadow:0 1px 3px #17344d14}.exam.soon{border-color:#f472b6;box-shadow:0 0 0 2px #fbcfe8}.exam.past{opacity:.55}'
        +'.when{flex:none;width:54px;border-radius:10px;background:#e6f4fd;display:flex;flex-direction:column;align-items:center;justify-content:center}.when b{font-size:1.35rem;line-height:1}.when span{font-size:.75rem;text-transform:uppercase;color:#2b4a63}'
        +'.what p{margin:0;color:#2b4a63;font-size:.9rem}.what em{font-style:normal;font-weight:700;color:#db2777}.warn{color:#9a3412!important;font-size:.82rem!important}'
        +'.row{display:flex;justify-content:space-between;gap:10px;background:#fff;border:1px solid #d3e3f0;border-radius:12px;padding:10px 12px;margin:6px 0}.row span{color:#5b7b94;font-size:.85rem;text-align:right}'
        +'ul{list-style:none;margin:0;padding:0}li{display:flex;gap:10px;align-items:flex-start;background:#fff;border:1px solid #d3e3f0;border-radius:12px;padding:10px 12px;margin:6px 0}li small{display:block;color:#5b7b94}.box{flex:none;width:22px;height:22px;border:2px solid #9cc7e6;border-radius:6px;display:grid;place-items:center;font-weight:800;color:#fff}li.done .box{background:#16a34a;border-color:#16a34a}li.done b{text-decoration:line-through;color:#5b7b94}'
        +'.note{background:#fff;border:1px solid #d3e3f0;border-radius:12px;padding:10px 12px;margin:6px 0}.note p{margin:0;overflow-wrap:anywhere}.none{color:#5b7b94}footer{margin-top:28px;color:#7a8fa1;font-size:.8rem;text-align:center}'
        +'@media(prefers-color-scheme:dark){body{color:#e2eef8;background:#0f1d2a}.exam,.row,li,.note{background:#162a3b;border-color:#24425a}.when{background:#1f3a52}.what p,.when span{color:#b7cde0}header p,.row span,li small,.none{color:#8fb0c9}}';
    const title=w('phoneTitle'),stamp=fmt(now,{day:'numeric',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit'});
    return '<!doctype html>\n<html lang="'+(language==='el'?'el':'en')+'"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        +'<meta http-equiv="Content-Security-Policy" content="default-src \'none\'; style-src \'unsafe-inline\'"><meta name="referrer" content="no-referrer">'
        +'<title>DesMou · '+esc(title)+'</title><style>'+css+'</style></head><body><main>'
        +'<header><div class="logo">M</div><div><h1>'+esc(title)+'</h1><p>DesMou · '+esc(stamp)+'</p></div></header>'
        +section('📅',w('schedule'),examHtml)+section('🗓️',w('plans'),planHtml)+section('✅',w('tasks'),taskHtml)+section('📝',w('notes'),noteHtml)
        +'<footer>'+esc(w('phoneMade'))+' · '+esc(w('readOnly'))+'</footer></main></body></html>\n';
}
// The calendar file (RFC 5545): one VEVENT per exam with a date (a floating local time, 3 hours long,
// or the whole day when the time is unknown), per study plan (whole days, from and to) and per task with
// a date that is not done. Each UID is the record's own id, so importing a newer file updates the same
// events instead of adding copies. Lines end in CRLF and are folded at 75 octets; text is escaped.
// An event's UID must never change (a phone calendar that already has it would show every event twice), so its domain
// stays what it was before the rename (character codes: the earlier name is not written anywhere).
const PL_UID_DOMAIN=String.fromCharCode(107,121,107,108,111,109,97);
function plannerIcs({schedule=[],plans=[],tasks=[],courses={},language='el',now=new Date()}){
    const w=k=>(plannerWords[language]||plannerWords.en)[k]||k;
    const text=v=>String(v??'').replace(/[\u0000-\u0008\u000b-\u001f\u007f]/g,'').replace(/\\/g,'\\\\').replace(/;/g,'\;').replace(/,/g,'\\,').replace(/\r?\n/g,'\\n');
    const valid=s=>{const m=/^(\d{4})-(\d{2})-(\d{2})$/.exec(s||'');if(!m)return null;const d=new Date(Date.UTC(+m[1],+m[2]-1,+m[3]));return d.getUTCMonth()===+m[2]-1&&d.getUTCDate()===+m[3]?d:null;};
    const ymd=d=>d.toISOString().slice(0,10).replace(/-/g,'');
    const after=d=>new Date(d.getTime()+86400000);
    const clock=s=>/^([01]\d|2[0-3]):([0-5]\d)$/.test(s||'')?s.replace(':','')+'00':null;
    const uid=(kind,id)=>kind+'-'+String(id).replace(/[^A-Za-z0-9._-]/g,'_').slice(0,120)+'@'+PL_UID_DOMAIN;
    const stamp=now.toISOString().replace(/[-:]/g,'').replace(/\.\d+/,'');
    const out=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//DesMou//Planner//'+(language==='el'?'EL':'EN'),'CALSCALE:GREGORIAN','METHOD:PUBLISH','X-WR-CALNAME:'+text(w('icsCalendar'))];
    const add=(id,summary,start,end,description)=>{out.push('BEGIN:VEVENT','UID:'+id,'DTSTAMP:'+stamp,...start,...end,'SUMMARY:'+text(summary));if(description)out.push('DESCRIPTION:'+text(description));out.push('END:VEVENT');};
    for(const r of schedule){const d=valid(r.date);if(!d||!r.id)continue;const t=clock(r.time),title=w('icsExam')+' · '+(courses[r.course_id]||r.course_id||'');
        if(t)add(uid('exam',r.id),title,['DTSTART:'+ymd(d)+'T'+t],['DURATION:PT3H'],w('icsDuration'));
        else add(uid('exam',r.id),title,['DTSTART;VALUE=DATE:'+ymd(d)],['DTEND;VALUE=DATE:'+ymd(after(d))]);}
    for(const r of plans){const v=r.value||{},from=valid(v.date_from);if(!from||!r.entity_id)continue;let to=valid(v.date_to)||from;if(to<from)to=from;
        add(uid('plan',r.entity_id),w('icsStudy')+' · '+(v.title||''),['DTSTART;VALUE=DATE:'+ymd(from)],['DTEND;VALUE=DATE:'+ymd(after(to))]);}
    for(const r of tasks){const v=r.value||{},d=valid(v.date);if(!d||v.done||!r.entity_id)continue;const c=v.course_id?courses[v.course_id]||v.course_id:'';
        add(uid('task',r.entity_id),w('icsTask')+' · '+(v.title||'')+(c?' ('+c+')':''),['DTSTART;VALUE=DATE:'+ymd(d)],['DTEND;VALUE=DATE:'+ymd(after(d))]);}
    out.push('END:VCALENDAR');
    const enc=new TextEncoder();
    const fold=line=>{const parts=[];let cur='',size=0,limit=75;for(const ch of line){const n=enc.encode(ch).length;if(size+n>limit){parts.push(cur);cur=' ';size=1;limit=75;}cur+=ch;size+=n;}parts.push(cur);return parts.join('\r\n');};
    return out.map(fold).join('\r\n')+'\r\n';
}
function plannerIcsExport(p){
    if(!p.record)return;
    const stored=new Set(plannerRecords(p,'exam').map(r=>r.entity_id));
    const ics=plannerIcs({schedule:p.record.schedule.filter(r=>stored.has(r.id)),plans:plannerRecords(p,'plan'),tasks:plannerRecords(p,'task'),
        courses:Object.fromEntries(plannerCourseOptions(p)),language:lang,now:new Date()});
    const d=new Date(),pad=n=>String(n).padStart(2,'0');
    const a=node('a');a.href=URL.createObjectURL(new Blob([ics],{type:'text/calendar'}));a.download=`desmou-calendar-${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}.ics`;
    document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),10000);
    p.message='icsSaved';plannerDraw(p);
}
// One exam on Google Calendar's own page: the backend builds the address from the title and the start.
async function plannerGoogle(p,course,date,time){
    try{await api('/api/open-calendar',{title:pw('icsExam')+' · '+course,start:date+(/^([01]\d|2[0-3]):[0-5]\d$/.test(time||'')?'T'+time:''),hours:3});p.message='googleOpened';}
    catch{p.message='error';}
    plannerDraw(p);
}
function plannerPhoneExport(p){
    if(!p.record)return;
    const stored=new Set(plannerRecords(p,'exam').map(r=>r.entity_id));
    const html=plannerPhoneHtml({schedule:p.record.schedule.filter(r=>stored.has(r.id)),plans:plannerRecords(p,'plan').map(r=>r.value),tasks:plannerRecords(p,'task').map(r=>r.value),
        notes:plannerRecords(p,'note').map(r=>r.value),courses:Object.fromEntries(plannerCourseOptions(p)),language:lang,now:new Date()});
    const d=new Date(),pad=n=>String(n).padStart(2,'0');
    const a=node('a');a.href=URL.createObjectURL(new Blob([html],{type:'text/html'}));a.download=`desmou-planner-${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}.html`;
    document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),10000);
    p.message='phoneSaved';plannerDraw(p);
}

