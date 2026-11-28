'use strict';
// Private workspace settings v1 (desmou/core/settings.py). Each open decision of T006-A
// iteration 09 is a setting with its alternatives (USER, 28/11/2026): R57 course list,
// R-18 crash-safe planner drafts, the PROPOSED D087/D081/D076 switches (defaults: current
// behaviour) and the R58 contribution route. Only the authenticated local API is called;
// nothing here sends data anywhere else.
const SETTINGS_DEFAULTS={"schema_version":1,"course_list":{"group":"none","year_basis":"study","filter":"all","favorites":[],"view":"map"},"planner":{"crash_safe_drafts":true},"experimental":{"attach_render":"full","static_cache":false,"native_omnibox":false},"contribution":{"route":"maintainer","relay_url":"","license":"CC-BY-SA-4.0"},"forum":{"url":"https://shmmy.ntua.gr/forum/","search":"","courses":{},"window":"browser","keep_signin":false}}; // = desmou.core.settings.DEFAULTS (tests/test_settings.py)
const SETTINGS_LICENSES=['CC-BY-SA-4.0','CC-BY-4.0','CC0-1.0'];
const SETTINGS_RELAY=/^https:\/\/(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}(?::[0-9]{1,5})?(?:\/[A-Za-z0-9._~-]+)*\/?$/;
const settingsWords={en:{open:'Settings',title:'Workspace settings',local:'Private · stored only on this device',courses:'Course list (R57)',group:'Grouping',g_none:'None',g_semester:'By semester',g_year:'By year',basis:'“Year” means',b_study:'Year of study (semesters 1–2 → year 1)',b_exam:'Academic year / exam year (as recorded by the source)',filter:'Show',f_all:'All courses',f_favorites:'Favourites only',f_material:'Courses with exams or files',favHint:'Mark a favourite with ☆ on the course page.',planner:'Planner (R-18)',drafts:'Keep unsaved planner changes after a crash or restart (this device only)',experimental:'Experimental (PROPOSED, without the Windows/macOS CI before/after)',attach:'Separate window attach (D087)',a_full:'Full render (current)',a_targeted:'Render only the new window',cache:'Cacheable static files (D081, next start)',omnibox:'Native omnibox popup in Chromium (D076, next start)',contribution:'Contribution (R58)',route:'Route of a reviewed package',r_maintainer:'Approved maintainer (R37)',r_relay:'Relay without a GitHub account (D088)',relay:'Relay address (https, after deployment)',license:'License you offer for submissions',contribHint:'Nothing is sent from here; the submit action comes with T006-D/T009, with a preview and consent.',forum:'Forum (links only)',forumUrl:'Forum address (https)',forumSearch:'Search address with {q} for the words (optional, same host)',forumHint:'DesMou does not read, index or post to the Forum. Course discussion links are set in the Forum view.',forumWindow:'Forum links open in (R56)',w_browser:'Your browser (current)',w_app:'The DesMou Forum window: its own profile, downloads go to the Inbox',forumKeep:'Keep the Forum sign-in in the Forum window (stored on this device; otherwise a temporary profile, removed when the window closes)',forumInvalid:'The Forum address must be https without credentials; the search address must contain {q} once and be on the same host.',forumDropped:'Saved; {n} course link(s) on another host were removed.',save:'Save',defaults:'Defaults',close:'Close',saved:'Saved locally',conflict:'Settings changed elsewhere; reloaded. Review and save again.',error:'Settings could not be saved.',invalid:'The relay route needs an https address.',unsupported:'Stored settings are from a newer version; defaults shown.',favorite:'Favourite course',group_unknown:'Unknown',year_n:'Year {n}',semester_n:'Semester {n}',exam_year:'Latest exams {n}',recovered:'{n} unsaved planner change(s) recovered after a restart.',discard:'Discard recovered'},el:{open:'Ρυθμίσεις',title:'Ρυθμίσεις χώρου εργασίας',local:'Ιδιωτικό · αποθήκευση μόνο στη συσκευή',courses:'Λίστα μαθημάτων (R57)',group:'Ομαδοποίηση',g_none:'Καμία',g_semester:'Ανά εξάμηνο',g_year:'Ανά έτος',basis:'Το «έτος» σημαίνει',b_study:'Έτος σπουδών (εξάμηνα 1–2 → 1ο έτος)',b_exam:'Ακαδημαϊκό έτος / έτος εξέτασης (όπως το καταγράφει η πηγή)',filter:'Εμφάνιση',f_all:'Όλα τα μαθήματα',f_favorites:'Μόνο αγαπημένα',f_material:'Μαθήματα με εξετάσεις ή αρχεία',favHint:'Ορίστε αγαπημένο με το ☆ στη σελίδα του μαθήματος.',planner:'Planner (R-18)',drafts:'Διατήρηση μη αποθηκευμένων αλλαγών του planner μετά από κατάρρευση ή επανεκκίνηση (μόνο σε αυτή τη συσκευή)',experimental:'Πειραματικά (PROPOSED, χωρίς το CI before/after σε Windows/macOS)',attach:'Σύνδεση ξεχωριστού παραθύρου (D087)',a_full:'Πλήρης απόδοση (τρέχουσα)',a_targeted:'Απόδοση μόνο του νέου παραθύρου',cache:'Cacheable στατικά αρχεία (D081, από την επόμενη εκκίνηση)',omnibox:'Native omnibox popup του Chromium (D076, από την επόμενη εκκίνηση)',contribution:'Συνεισφορά (R58)',route:'Διαδρομή ελεγμένου πακέτου',r_maintainer:'Εγκεκριμένος maintainer (R37)',r_relay:'Relay χωρίς λογαριασμό GitHub (D088)',relay:'Διεύθυνση relay (https, μετά το deploy)',license:'Άδεια που προσφέρετε για τις υποβολές',contribHint:'Τίποτα δεν αποστέλλεται από εδώ· η υποβολή έρχεται με το T006-D/T009, με προεπισκόπηση και συναίνεση.',forum:'Forum (μόνο σύνδεσμοι)',forumUrl:'Διεύθυνση Forum (https)',forumSearch:'Διεύθυνση αναζήτησης με {q} για τις λέξεις (προαιρετικά, ίδιο host)',forumHint:'Το DesMou δεν διαβάζει, δεν ευρετηριάζει και δεν δημοσιεύει στο Forum. Οι σύνδεσμοι συζήτησης ανά μάθημα ορίζονται στο view Forum.',forumWindow:'Οι σύνδεσμοι του Forum ανοίγουν (R56)',w_browser:'Στον browser σου (όπως τώρα)',w_app:'Στο παράθυρο Forum του DesMou: δικό του profile, οι λήψεις πηγαίνουν στα Εισερχόμενα',forumKeep:'Διατήρηση της σύνδεσης στο Forum στο παράθυρο Forum (αποθηκεύεται σε αυτή τη συσκευή· αλλιώς προσωρινό profile που διαγράφεται όταν κλείσει το παράθυρο)',forumInvalid:'Η διεύθυνση Forum πρέπει να είναι https χωρίς διαπιστευτήρια· η διεύθυνση αναζήτησης πρέπει να έχει μία φορά το {q} και να είναι στο ίδιο host.',forumDropped:'Αποθηκεύτηκε· αφαιρέθηκαν {n} σύνδεσμοι μαθημάτων άλλου host.',save:'Αποθήκευση',defaults:'Προεπιλογές',close:'Κλείσιμο',saved:'Αποθηκεύτηκε τοπικά',conflict:'Οι ρυθμίσεις άλλαξαν αλλού· επαναφορτώθηκαν. Ελέγξτε και αποθηκεύστε ξανά.',error:'Οι ρυθμίσεις δεν αποθηκεύτηκαν.',invalid:'Η διαδρομή relay χρειάζεται διεύθυνση https.',unsupported:'Οι αποθηκευμένες ρυθμίσεις είναι νεότερης έκδοσης· εμφανίζονται οι προεπιλογές.',favorite:'Αγαπημένο μάθημα',group_unknown:'Άγνωστο',year_n:'{n}ο έτος',semester_n:'{n}ο εξάμηνο',exam_year:'Τελευταία εξέταση {n}',recovered:'Ανακτήθηκαν {n} μη αποθηκευμένες αλλαγές του planner μετά από επανεκκίνηση.',discard:'Απόρριψη ανακτημένων'}};
const sw=(k,n)=>{const s=(settingsWords[typeof lang==='string'&&lang==='el'?'el':'en'][k])||k;return n===undefined?s:s.replace('{n}',String(n));};
const settingsDroppedOf=new WeakMap();let settingsMessageN=0,settingsValue=JSON.parse(JSON.stringify(SETTINGS_DEFAULTS)),settingsRevision=null,settingsStatus='default',settingsLoaded=false,settingsBusy=false,settingsMessage='';

// ---------------------------------------------------------------- R57 course list (pure)
const settingsCourseIndexes=new WeakMap();
function settingsCourseIndex(snapshot){
    // course id -> {years:Set of exam years, material:bool}; derived once per catalogue object.
    if(!snapshot)return new Map();
    let index=settingsCourseIndexes.get(snapshot);if(index)return index;
    index=new Map();
    for(const rows of [snapshot.exams||[],snapshot.folders||[],snapshot.artifacts||[]])for(const r of rows){
        if(typeof r?.course_id!=='string')continue;
        let e=index.get(r.course_id);if(!e)index.set(r.course_id,e={years:new Set(),material:false});
        e.material=true;if(Number.isInteger(r.year))e.years.add(r.year);
    }
    settingsCourseIndexes.set(snapshot,index);return index;
}
// Groups of the already searched rows: [{key, kind, courses}] in display order. key null =
// one ungrouped list; kind is 'semester' | 'year' | 'exam_year' | 'unknown'. A course with
// several semesters appears under each of them; by exam year a course appears once, under
// its newest exam year (under every year it would repeat up to one entry per year).
function settingsCourseGroups(rows,snapshot,cfg){
    // The per-course index is built only when a choice needs it (not for the default list).
    const favorites=new Set(cfg.favorites),needs=cfg.filter==='material'||(cfg.group==='year'&&cfg.year_basis==='exam');
    const index=needs?settingsCourseIndex(snapshot):new Map();
    const shown=rows.filter(c=>cfg.filter==='favorites'?favorites.has(c.id):cfg.filter==='material'?!!index.get(c.id)?.material:true);
    if(cfg.group==='none')return [{key:null,kind:null,courses:shown}];
    const groups=new Map(),unknown=[];
    const add=(key,c)=>{let g=groups.get(key);if(!g)groups.set(key,g=[]);if(g.at(-1)!==c)g.push(c);};
    for(const c of shown){
        let keys;
        if(cfg.group==='semester')keys=[...new Set((c.semesters||[]).filter(Number.isInteger))];
        else if(cfg.year_basis==='study')keys=[...new Set((c.semesters||[]).filter(Number.isInteger).map(s=>Math.ceil(s/2)))];
        else{const years=index.get(c.id)?.years;keys=years?.size?[Math.max(...years)]:[];}
        if(!keys.length)unknown.push(c);else for(const k of keys)add(k,c);
    }
    const kind=cfg.group==='semester'?'semester':cfg.year_basis==='study'?'year':'exam_year';
    const order=[...groups.keys()].sort((a,b)=>kind==='exam_year'?b-a:a-b);
    const out=order.map(k=>({key:k,kind,courses:groups.get(k)}));
    if(unknown.length)out.push({key:'?',kind:'unknown',courses:unknown});
    return out;
}
function settingsGroupLabel(g){return g.kind==='unknown'?sw('group_unknown'):sw(g.kind==='semester'?'semester_n':g.kind==='year'?'year_n':'exam_year',g.key);}
// Renders the left course list; returns the number of distinct courses shown.
function settingsCourseList(target,rows,open){
    const cfg=settingsValue.course_list,favorites=new Set(cfg.favorites),groups=settingsCourseGroups(rows,data,cfg),seen=new Set(),out=[];
    const item=c=>{seen.add(c.id);const b=button((favorites.has(c.id)?'★ ':'')+c.title+(c.unresolved?' · ?':''),()=>open(c));b.dataset.cmCourse=c.id;return b;}; // data-cm-course: drop target (slice 4)
    for(const g of groups){
        if(g.key!==null){const h=node('h3',settingsGroupLabel(g));h.className='course-group';out.push(h);}
        out.push(...g.courses.map(item));
    }
    target.replaceChildren(...out);
    return seen.size;
}
function settingsIsFavorite(id){return settingsValue.course_list.favorites.includes(id);}
function settingsFavoriteButton(id){
    const b=button('',()=>settingsToggleFavorite(id,b));b.className='course-favorite';b.dataset.favoriteCourse=id;settingsFavoriteDraw(b,settingsIsFavorite(id));return b;
}
function settingsFavoriteDraw(b,on){b.textContent=on?'★':'☆';b.setAttribute('aria-pressed',String(on));b.setAttribute('aria-label',sw('favorite'));b.title=sw('favorite');}
async function settingsToggleFavorite(id,b){
    if(settingsBusy||!settingsLoaded)return false;
    const next=settingsCopy(),list=next.course_list.favorites,on=!list.includes(id);
    if(on){if(list.length>=1000)return false;list.push(id);}else list.splice(list.indexOf(id),1);
    if(b)settingsFavoriteDraw(b,on);
    const ok=await settingsSave(next);
    if(!ok&&b)settingsFavoriteDraw(b,settingsIsFavorite(id));
    for(const doc of (typeof windowsDocs==='function'?windowsDocs():[document]))doc.querySelectorAll?.('[data-favorite-course]').forEach(x=>{if(x!==b&&x.dataset.favoriteCourse===id)settingsFavoriteDraw(x,settingsIsFavorite(id));});
    return ok;
}

// ---------------------------------------------------------------- load / save
function settingsCopy(){return JSON.parse(JSON.stringify(settingsValue));}
function settingsValid(v){
    if((v.contribution.route==='relay'&&!SETTINGS_RELAY.test(v.contribution.relay_url))||!(v.contribution.relay_url===''||SETTINGS_RELAY.test(v.contribution.relay_url)))return false;
    const f=v.forum,host=f.url?forumHost(f.url):null;
    if(f.url&&!host)return false;
    if(f.search&&!(host&&f.search.split('{q}').length===2&&forumHost(f.search.replace('{q}','q'))===host))return false;
    return Object.values(f.courses).every(x=>host&&forumHost(x)===host);
}
function settingsInvalidKey(v){return v.forum.url&&!settingsValidForum(v)?'forumInvalid':'invalid';}
function settingsValidForum(v){const f=v.forum,host=forumHost(f.url);return !!host&&(!f.search||(f.search.split('{q}').length===2&&forumHost(f.search.replace('{q}','q'))===host));}
function settingsApply(previous){
    if(typeof browse==='function'&&$('courses'))browse();
    if(previous&&previous.planner.crash_safe_drafts&&!settingsValue.planner.crash_safe_drafts)plannerDraftsClear();
    plannerDraftsSchedule();
    if(typeof forumDrawAll==='function')forumDrawAll();
    if(typeof inboxDrawAll==='function'&&inboxPanels.size)inboxDrawAll();
}
async function settingsLoad(){
    try{const r=await api('/api/settings');const previous=settingsValue;settingsValue=r.value;settingsRevision=r.revision;settingsStatus=r.status;settingsLoaded=true;settingsApply(previous);}
    catch{settingsMessage='error';}
    if($('settings-dialog')?.open)settingsFill();
}
async function settingsSave(next){
    if(settingsBusy)return false;
    if(!settingsValid(next)){settingsMessage=settingsInvalidKey(next);settingsStatusDraw();return false;}
    settingsBusy=true;settingsMessage='';settingsStatusDraw();
    try{
        const r=await api('/api/settings',{expected:settingsRevision,value:next});
        const previous=settingsValue;settingsValue=next;settingsRevision=r.revision;settingsStatus='saved';settingsMessageN=settingsDroppedOf.get(next)||0;settingsMessage=settingsMessageN?'forumDropped':'saved';settingsApply(previous);return true;
    }catch(e){
        settingsMessage=e.status===409?'conflict':e.status===400?'invalid':'error';
        if(e.status===409){settingsBusy=false;await settingsLoad();settingsMessage='conflict';}
        return false;
    }finally{settingsBusy=false;settingsStatusDraw();}
}

// ---------------------------------------------------------------- dialog
function settingsBoot(){
    const launcher=button('',settingsOpen);launcher.id='settings-open';document.querySelector('.toolbar').append(launcher);
    const dialog=node('dialog');dialog.id='settings-dialog';dialog.setAttribute('aria-labelledby','settings-title');
    const form=node('form');form.method='dialog';form.id='settings-form';form.onsubmit=e=>{e.preventDefault();settingsSave(settingsRead());};
    const heading=node('h2');heading.id='settings-title';const local=node('p');local.id='settings-local';
    const fieldset=(id,...children)=>{const f=node('fieldset');f.id=id;f.append(node('legend'),...children);return f;};
    const choice=(id)=>{const label=node('label'),s=node('select');s.id=id;label.htmlFor=id;label.id=id+'-label';return [label,s];};
    const check=(id)=>{const label=node('label'),c=node('input');c.type='checkbox';c.id=id;label.prepend(c);label.append(node('span'));label.id=id+'-label';return label;};
    const hint=id=>{const p=node('p');p.id=id;p.className='settings-hint';return p;};
    const text=(id,type,placeholder)=>{const label=node('label'),i=node('input');i.id=id;i.type=type;i.maxLength=500;i.placeholder=placeholder;i.autocomplete='off';i.spellcheck=false;label.htmlFor=id;label.id=id+'-label';return [label,i];};
    const relay=node('input');relay.id='settings-relay';relay.type='url';relay.maxLength=300;relay.placeholder='https://desmou-submit.example.workers.dev';relay.autocomplete='off';relay.spellcheck=false;
    const relayLabel=node('label');relayLabel.htmlFor='settings-relay';relayLabel.id='settings-relay-label';
    form.append(heading,local,
        fieldset('settings-courses',...choice('settings-group'),...choice('settings-basis'),...choice('settings-filter'),hint('settings-fav-hint')),
        fieldset('settings-planner',check('settings-drafts')),
        fieldset('settings-experimental',...choice('settings-attach'),check('settings-cache'),check('settings-omnibox')),
        fieldset('settings-contribution',...choice('settings-route'),relayLabel,relay,...choice('settings-license'),hint('settings-contrib-hint')),
        fieldset('settings-forum',...text('settings-forum-url','url','https://forum.example.org'),...text('settings-forum-search','url','https://forum.example.org/search?q={q}'),...choice('settings-forum-window'),check('settings-forum-keep'),hint('settings-forum-hint')));
    const status=node('p');status.id='settings-status';status.setAttribute('role','status');
    const actions=node('div');actions.className='settings-actions';
    const save=button('',e=>{e.preventDefault();settingsSave(settingsRead());});save.id='settings-save';
    const defaults=button('',e=>{e.preventDefault();const d=JSON.parse(JSON.stringify(SETTINGS_DEFAULTS));d.course_list.favorites=[...settingsValue.course_list.favorites];settingsFill(d);});defaults.id='settings-defaults';
    const close=button('',e=>{e.preventDefault();dialog.close();});close.id='settings-close';
    for(const b of [save,defaults,close])b.type='button';
    actions.append(save,defaults,close);form.append(status,actions);dialog.append(form);document.body.append(dialog);
    $('settings-route').onchange=()=>settingsRelayState();
    settingsLabels();
}
function settingsOptions(id,values,current){const s=$(id);if(!s)return;s.replaceChildren(...values.map(([v,l])=>{const o=node('option',l);o.value=v;return o;}));s.value=current;}
function settingsLabels(){
    if(!$('settings-dialog'))return;
    $('settings-open').textContent='⚙ '+sw('open');
    $('settings-title').textContent=sw('title');$('settings-local').textContent=sw('local');
    for(const [id,key] of [['settings-courses','courses'],['settings-planner','planner'],['settings-experimental','experimental'],['settings-contribution','contribution'],['settings-forum','forum']])$(id).querySelector('legend').textContent=sw(key);
    for(const [id,key] of [['settings-group','group'],['settings-basis','basis'],['settings-filter','filter'],['settings-attach','attach'],['settings-route','route'],['settings-license','license'],['settings-forum-window','forumWindow']])$(id+'-label').textContent=sw(key);
    for(const [id,key] of [['settings-drafts','drafts'],['settings-cache','cache'],['settings-omnibox','omnibox'],['settings-forum-keep','forumKeep']])$(id+'-label').querySelector('span').textContent=' '+sw(key);
    $('settings-relay-label').textContent=sw('relay');$('settings-forum-url-label').textContent=sw('forumUrl');$('settings-forum-search-label').textContent=sw('forumSearch');$('settings-forum-hint').textContent=sw('forumHint');$('settings-fav-hint').textContent=sw('favHint');$('settings-contrib-hint').textContent=sw('contribHint');
    $('settings-save').textContent=sw('save');$('settings-defaults').textContent=sw('defaults');$('settings-close').textContent=sw('close');
    settingsFill($('settings-dialog').open?settingsRead():settingsValue);
    settingsStatusDraw();
}
function settingsFill(v=settingsValue){
    if(!$('settings-dialog'))return;
    settingsOptions('settings-group',[['none',sw('g_none')],['semester',sw('g_semester')],['year',sw('g_year')]],v.course_list.group);
    settingsOptions('settings-basis',[['study',sw('b_study')],['exam',sw('b_exam')]],v.course_list.year_basis);
    settingsOptions('settings-filter',[['all',sw('f_all')],['favorites',sw('f_favorites')],['material',sw('f_material')]],v.course_list.filter);
    $('settings-drafts').checked=v.planner.crash_safe_drafts;
    settingsOptions('settings-attach',[['full',sw('a_full')],['targeted',sw('a_targeted')]],v.experimental.attach_render);
    $('settings-cache').checked=v.experimental.static_cache;$('settings-omnibox').checked=v.experimental.native_omnibox;
    settingsOptions('settings-route',[['maintainer',sw('r_maintainer')],['relay',sw('r_relay')]],v.contribution.route);
    $('settings-relay').value=v.contribution.relay_url;
    settingsOptions('settings-license',SETTINGS_LICENSES.map(x=>[x,x]),v.contribution.license);
    $('settings-forum-url').value=v.forum.url;$('settings-forum-search').value=v.forum.search;
    settingsOptions('settings-forum-window',[['browser',sw('w_browser')],['app',sw('w_app')]],v.forum.window);$('settings-forum-keep').checked=v.forum.keep_signin;
    settingsRelayState();
}
function settingsRelayState(){const on=$('settings-route')?.value==='relay';$('settings-relay').required=on;}
function settingsRead(){
    const v=settingsCopy();
    v.course_list.group=$('settings-group').value;v.course_list.year_basis=$('settings-basis').value;v.course_list.filter=$('settings-filter').value;
    v.planner.crash_safe_drafts=$('settings-drafts').checked;
    v.experimental.attach_render=$('settings-attach').value;v.experimental.static_cache=$('settings-cache').checked;v.experimental.native_omnibox=$('settings-omnibox').checked;
    v.contribution.route=$('settings-route').value;v.contribution.relay_url=$('settings-relay').value.trim();v.contribution.license=$('settings-license').value;
    v.forum.url=$('settings-forum-url').value.trim();v.forum.search=$('settings-forum-search').value.trim();
    v.forum.window=$('settings-forum-window').value;v.forum.keep_signin=$('settings-forum-keep').checked;
    // Course links on another host than the (new) Forum address are dropped, and said so.
    const host=forumHost(v.forum.url);let dropped=0;
    for(const [id,link] of Object.entries(v.forum.courses))if(!host||forumHost(link)!==host){delete v.forum.courses[id];dropped++;}
    settingsDroppedOf.set(v,dropped);
    return v;
}
function settingsStatusDraw(){const s=$('settings-status');if(s)s.textContent=settingsMessage?sw(settingsMessage,settingsMessageN):settingsStatus==='unsupported'?sw('unsupported'):'';}
function settingsOpen(focus){const d=$('settings-dialog');if(!d)return;settingsMessage='';settingsFill();settingsStatusDraw();if(!d.open)d.showModal();($(typeof focus==='string'&&focus)||$('settings-group')).focus();}

// ---------------------------------------------------------------- R-18 crash-safe drafts
// Unsaved planner forms (the same test as plannerHasUnsaved) are written to the private
// store at most every 2 s while they change, and removed when nothing is unsaved. They are
// offered again in the first planner view that loads after a restart.
const PLANNER_DRAFT_MS=2000;
let plannerDraftTimer=0,plannerDraftLast='{}',plannerDraftWriting=false,plannerDraftAgain=false,plannerDraftsRestored=false;
function plannerDraftsCollect(){
    const forms={};
    for(const t of (typeof dockTabs==='function'?dockTabs():[]))if(t.kind==='planner'&&t.planner)
        for(const [k,v] of t.planner.forms)if(!['choices','favoriteFilter'].includes(k)&&t.planner.baselines.get(k)!==JSON.stringify(v))forms[k]=v;
    return forms;
}
function plannerDraftsSchedule(){
    const on=settingsLoaded&&settingsValue.planner.crash_safe_drafts&&!childNonce;
    if(on&&!plannerDraftTimer)plannerDraftTimer=setInterval(plannerDraftsTick,PLANNER_DRAFT_MS);
    if(!on&&plannerDraftTimer){clearInterval(plannerDraftTimer);plannerDraftTimer=0;}
}
// Also called right after a planner save, so a saved form does not come back as a draft.
async function plannerDraftsTick(){
    if(!settingsLoaded||!settingsValue.planner.crash_safe_drafts||childNonce||!connected)return;
    if(plannerDraftWriting){plannerDraftAgain=true;return;}
    const forms=plannerDraftsCollect(),raw=JSON.stringify(forms);
    if(raw===plannerDraftLast)return;
    plannerDraftWriting=true;
    try{await api('/api/planner-drafts',{forms:Object.keys(forms).length?forms:null});plannerDraftLast=raw;}catch{}
    finally{plannerDraftWriting=false;if(plannerDraftAgain){plannerDraftAgain=false;plannerDraftsTick();}}
}
async function plannerDraftsClear(){plannerDraftLast='{}';try{await api('/api/planner-drafts',{forms:null});}catch{}}
// Called by plannerLoad after the first successful read of the private planner.
async function plannerDraftsRestore(p){
    if(plannerDraftsRestored||childNonce)return;
    plannerDraftsRestored=true;
    let stored;try{stored=(await api('/api/planner-drafts')).forms;}catch{return;}
    const keys=[];
    for(const [key,draft] of Object.entries(stored||{})){
        const [kind,id]=key.split(':');
        const row=id==='new'?null:(p.record?.records[kind]||[]).find(r=>r.entity_id===id);
        if(id!=='new'&&!row)continue; // the record was deleted meanwhile
        if(row&&JSON.stringify(row.value)===JSON.stringify(draft))continue; // saved after all
        p.forms.set(key,draft);p.baselines.set(key,'"recovered"');keys.push(key);
        if(id!=='new'&&!p.editing[kind])p.editing[kind]=id;
    }
    plannerDraftLast=JSON.stringify(plannerDraftsCollect());
    if(keys.length){p.recovered=keys;if(p.panel?.isConnected)plannerDraw(p);}
}
function plannerDraftsNotice(root,p){
    p.recovered=p.recovered?.filter(k=>p.forms.has(k));
    if(!p.recovered?.length)return;
    const box=node('p');box.className='planner-recovered';box.setAttribute('role','status');
    box.append(node('span',sw('recovered',p.recovered.length)+' '),button(sw('discard'),()=>{for(const k of p.recovered){p.forms.delete(k);p.baselines.delete(k);}p.recovered=null;plannerDraw(p);plannerDraftsTick();}));
    root.append(box);
}

// ---------------------------------------------------------------- D087 targeted attach render
// Opt-in (PROPOSED): when a separate window attaches, render only its group; the main
// window was already re-rendered when the view left it. A saved window reopened from its
// frame, or a missing view, falls back to the full render.
function settingsAttachRender(host){
    if(settingsValue.experimental.attach_render!=='targeted'||dockFrames.has(host.g))return render();
    const g=dockGroup(host.g),t=g&&dockVisible(g).find(v=>v.id===g.active);
    if(!t||!host.section)return render();
    host.section.dataset.group=g.id;
    dockRenderGroup(g,host.section,t);
    windowsRenderTitles();
    windowMenuUpdate();
}
