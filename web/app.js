'use strict';
const $=id=>document.getElementById(id)||auxFindId(id);
const launchParts=location.hash.slice(1).split(':');
const nativeChild=launchParts[0]==='native';
const childNonce=nativeChild?launchParts[1]:null; // aux windows (D064) run no application code
// D080: the launcher passes a one-time ticket (#boot:ticket:lang), exchanged once for the session.
// A plain #session:lang fragment remains for test harnesses that navigate over DevTools.
const launchTicket=launchParts[0]==='boot'?launchParts[1]:null;
let session=nativeChild?childNonce:launchTicket?null:launchParts[0];const initial=childNonce?'en':launchTicket?launchParts[2]:launchParts[1];
history.replaceState(null,'',location.pathname);
const words={en:{exit:'Exit',home:'Home',help:'Help',reload:'Read local cache',sync:'Refresh public sources',cancel:'Cancel',courses:'Courses',search:'Search',semester:'Semester',split:'Panel split',static:'Toggle static home',public:'Public read / local cache',private:'Private: planner pending',portable:'Portable: not enabled',community:'Community: read only',all:'All',unknown:'Unknown',empty:'No validated snapshot. Refresh public sources explicitly.',ready:'Local cache loaded',busy:'Working',error:'Request failed; existing cache remains available.',intro:'Study workspace inspired by the NTUA campus. Browse real course identities and exam observations from the validated local cache.',guide:'Refresh retrieves approved public sources. Read local cache works offline. Open a course, move it between docks or maximize. Schedule observations are not uploaded exam papers. Private planner and document viewer are not enabled yet.',year:'Year',period:'Period',date:'Date / time',papers:'Source files',folders:'Period folders',none:'No matching observations',unresolved:'Unresolved identity',move:'Move to other dock',close:'Close',max:'Maximize / restore',download:'Download',cached:'Download verified in local cache',noFiles:'No files observed',status:'Status',source:'Source',matrix:'Year / period availability',observations:'Schedule observations',waiting:'Connecting to local service',offline:'Last validated snapshot (offline fallback)'},el:{exit:'Έξοδος',home:'Αρχική',help:'Βοήθεια',reload:'Ανάγνωση τοπικής cache',sync:'Ενημέρωση δημόσιων πηγών',cancel:'Ακύρωση',courses:'Μαθήματα',search:'Αναζήτηση',semester:'Εξάμηνο',split:'Πλάτος πάνελ',static:'Στατική αρχική',public:'Δημόσια ανάγνωση / τοπική cache',private:'Ιδιωτικά: εκκρεμεί ο προγραμματισμός',portable:'Φορητό: ανενεργό',community:'Κοινότητα: μόνο ανάγνωση',all:'Όλα',unknown:'Άγνωστο',empty:'Δεν υπάρχει έγκυρο snapshot. Επιλέξτε ενημέρωση δημόσιων πηγών.',ready:'Φορτώθηκε η τοπική cache',busy:'Εκτελείται',error:'Αποτυχία αιτήματος· η υπάρχουσα cache διατηρείται.',intro:'Χώρος μελέτης εμπνευσμένος από την Πολυτεχνειούπολη. Πραγματικά μαθήματα και εγγραφές εξετάσεων από την επαληθευμένη τοπική cache.',guide:'Η ενημέρωση ανακτά εγκεκριμένες δημόσιες πηγές. Η ανάγνωση cache λειτουργεί offline. Ανοίξτε μάθημα, μετακινήστε το σε άλλο πάνελ ή μεγιστοποιήστε. Οι εγγραφές προγράμματος δεν είναι αναρτημένα θέματα. Ο planner και ο viewer εγγράφων δεν έχουν ενεργοποιηθεί.',year:'Έτος',period:'Περίοδος',date:'Ημερομηνία / ώρα',papers:'Αρχεία πηγής',folders:'Φάκελοι περιόδων',none:'Δεν βρέθηκαν εγγραφές',unresolved:'Ανεπίλυτη ταυτότητα',move:'Μετακίνηση στο άλλο πάνελ',close:'Κλείσιμο',max:'Μεγιστοποίηση / επαναφορά',download:'Λήψη',cached:'Επαληθευμένη λήψη στην τοπική cache',noFiles:'Δεν παρατηρήθηκαν αρχεία',status:'Κατάσταση',source:'Πηγή',matrix:'Διαθεσιμότητα ανά έτος / περίοδο',observations:'Εγγραφές προγράμματος',waiting:'Σύνδεση με τοπική υπηρεσία',offline:'Τελευταίο έγκυρο snapshot (offline)'}};
words.en.chat=words.el.chat='Chat'; // USER D186
// D378: the name people see is DesMou, with its line «Connect. Study. Create.» (docs/DESMOU_BRAND_GUIDE.md); the header shows its pictures (web/brand/desmou/), the title
// and the tooltip say it in words. The line is the identity's own and is not translated. «For ECE NTUA students» is no longer under the name (still no claim of an official tie, D298).
words.en.brandName=words.el.brandName='DesMou — Connect. Study. Create.';
function appName(){return 'DesMou';}
function appTitle(){return tr('brandName');}
words.en.features='What DesMou does';words.el.features='Τι κάνει το DesMou'; // USER D216 (Mplas's button)
words.en.connections='Map of connections';words.el.connections='Χάρτης συνδέσεων'; // D7 (D325)
words.en.feed='What’s new';words.el.feed='Τι νέο'; // plan D (D360)
words.en.profile='Profile';words.el.profile='Προφίλ'; // D413 (S1): profiles and posts for chosen friends
words.en.imgtex='Image → equation';words.el.imgtex='Εικόνα → εξίσωση'; // D386
words.en.planner='Personal planner';words.el.planner='Προσωπικός προγραμματισμός';words.en.navigator=words.el.navigator='Navigator';words.en.inbox='Inbox';words.el.inbox='Εισερχόμενα';words.en.docs='Documents · Editor';words.el.docs='Έγγραφα · Editor';/* USER D230 (4): where the editor is */words.en.editor='Document';words.el.editor='Έγγραφο';words.en.forum=words.el.forum='Forum';words.en.coursemap='Course map';words.el.coursemap='Χάρτης μαθημάτων';words.en.organize='Organize';words.el.organize='Οργάνωση';words.en.github='GitHub workflow';words.el.github='Ροή GitHub';words.en.web=words.el.web='Web';words.en.discord='ΣΗΜΜΥ Discord';words.el.discord='Discord ΣΗΜΜΥ';words.en.private='Private: local planner';words.el.private='Ιδιωτικά: τοπικός προγραμματισμός';words.en.guide=words.en.guide.replace('Private planner and document viewer are not enabled yet.','Open the private planner to organize selected courses, exams and study records. Document viewer is pending.');words.el.guide=words.el.guide.replace('Ο planner και ο viewer εγγράφων δεν έχουν ενεργοποιηθεί.','Ανοίξτε τον ιδιωτικό planner για επιλογές μαθημάτων, εξετάσεων και μελέτης. Ο viewer εγγράφων εκκρεμεί.');
let lang=initial==='el'?'el':'en',data=null,connected=false,active=null,revision=0,reading=false,notice='waiting',serial=0,maximized=null,staticHome=false;
let workspaceUsable=false;
const groups=DOCK_AREAS.map(dockArea);
const terminal=new Set(['succeeded','failed','cancelled','timed_out','stale']);
const tr=k=>words[lang][k]||k;
const node=(tag,text)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;return e;};
function button(label,fn){const e=node('button',label);e.onclick=fn;return e;}
function norm(s){return s.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replace(/ς/g,'σ');}
function select(values,current,change){const e=node('select');for(const [v,label] of values){const o=node('option',label);o.value=v;e.append(o);}e.value=current;e.onchange=()=>change(e.value);return e;}
async function api(path,body){const options={headers:{'X-DesMou-Session':session},cache:'no-store',credentials:'omit'};if(body!==undefined){options.method='POST';options.headers['Content-Type']='application/json';options.body=JSON.stringify(body);}const r=await fetch(path,options);if(!r.ok){const error=Error('request failed');error.status=r.status;throw error;}return r.json();}
async function bootstrapAPI(path,body){for(let attempt=0;;attempt++){try{return await api(path,body);}catch(e){if(attempt>=2||e.status&&![429,503].includes(e.status))throw e;await new Promise(resolve=>setTimeout(resolve,100*(attempt+1)));}}}
// The claim also stands for /api/ready (one round trip). A refused claim (403) is final; a shed or
// refused connection was never processed, so it is retried.
async function launchSession(){if(!launchTicket)return bootstrapAPI('/api/ready',{});session=launchTicket;try{const row=await bootstrapAPI('/api/session-claim',{});session=row.session;return row;}catch(e){session=null;throw e;}}
function appStatus(key){notice=key;$('state').textContent=tr(key);$('sync').disabled=!connected||!!active||reading;$('reload').disabled=!connected||!!active||reading;$('cancel').disabled=!active?.id;$('exit').disabled=!connected;$('planner').disabled=!connected;}
function stopMotion(panel){if(panel.cleanup)panel.cleanup();panel.cleanup=null;}
function home(panel){
    const el=lang==='el',hero=node('div');hero.className='hero';
    const card=node('div');card.className='hero-card';const kicker=node('span','Connect. Study. Create.');kicker.className='hero-kicker';
    const name=node('h2');name.className='dm-hero-name';name.append(dmWordmark('dm-wordmark'));kicker.append(dmOrientNode(lang));
    card.append(kicker,name,node('p',el?'Οργάνωσε τη μελέτη σου, εξερεύνησε τα πραγματικά θέματα και εξέλιξε τις λύσεις μαζί με την κοινότητα.':'Organize your study, discover real exam material and improve solutions with the community.'));
    const actions=node('div');actions.className='hero-actions';actions.append(button(el?'Αναζήτηση χώρου εργασίας':'Search workspace',discoveryOpen),button(tr('planner'),()=>workspaceOpen('planner')),button(tr('help'),()=>workspaceOpen('help')),
        button(el?'Οδήγηση στο Ocean Drive':'Drive Ocean Drive',()=>oceanDriveOpen(el)));card.append(actions);hero.append(card);
    if (['film','still'].includes(oceanPresentation())) hero.append(oceanFilmCredit(document));
    panel.append(hero);if(!childNonce)panel.append(homeStories());
    const workflow=node('section');workflow.className='hero-workflow';workflow.append(node('h3',el?'Συνεργατική επίλυση θεμάτων μέσω Git':'Solve exam problems together through Git'),node('p',el?'Ο στόχος του DesMou είναι η οργανωμένη, ελέγξιμη συνεισφορά στη συλλογή θεμάτων και λύσεων της κοινότητας.':'DesMou is built around traceable contributions to the community’s collection of exam problems and solutions.'));
    const steps=node('div');steps.className='work-steps';for(const label of (el?['Επιλογή θέματος','Σύνταξη λύσης','Git branch / PR','Δύο έλεγχοι','Έγκριση']:['Choose problem','Write solution','Git branch / PR','Two reviews','Approval']))steps.append(node('span',label));workflow.append(steps);
    const note=node('p',el?'Η υποβολή μέσω Git και οι κριτικές κοινότητας δεν είναι ακόμη ενεργές. Η αναζήτηση και ο ιδιωτικός planner λειτουργούν τοπικά.':'Git submissions and community reviews are not enabled yet. Search and the private planner work locally.');note.className='workflow-note';workflow.append(note);panel.append(workflow);
    const sky=mountSky(hero,()=>staticHome,()=>workspaceUsable);panel.cleanup=()=>sky.dispose();
}
/* D346 (Instagram): the home's stories: the Navigator first, then the favourite courses as rings (a gradient while the course has something new). */
function homeStories(){
    const el=lang==='el',box=node('div');box.className='home-stories';box.id='home-stories';
    box.append(node('h3',el?'Αγαπημένα':'Favourites'));
    const row=node('div');row.className='home-story-row';
    const ask=button('',()=>{if(typeof navigatorPopToggle==='function')navigatorPopToggle(true);else workspaceOpen('navigator');});ask.className='home-story k-ask-story';ask.dataset.homeAsk='1';
    const ring=node('span');ring.className='home-story-ring';const av=node('span');av.className='home-story-av';if(typeof shellIcon==='function')av.append(shellIcon('compass'));ring.append(av);ask.append(ring,node('span',el?'Ρώτα':'Ask'));ask.lastChild.className='home-story-name';ask.setAttribute('aria-label',el?'Ρώτα το Navigator':'Ask the Navigator');row.append(ask);
    const favs=new Set(settingsValue?.course_list?.favorites||[]),list=(data?.courses||[]).filter(c=>favs.has(c.id));
    for(const c of list){
        const b=button('',()=>workspaceOpen('course',c.id));b.className='home-story';b.dataset.storyCourse=c.id;
        const r=node('span');r.className='home-story-ring';const a=node('span',typeof cmRowOf==='function'?cmRowOf(c):(c.title||'?').slice(0,1));a.className='home-story-av cm-t-'+(typeof cmType==='function'&&typeof cmRowOf==='function'?cmType(cmRowOf(c)):'core');r.append(a);
        const n=node('span',c.title);n.className='home-story-name';b.append(r,n);b.title=c.title;b.setAttribute('aria-label',c.title);row.append(b);
    }
    box.append(row);
    if(typeof feedHome==='function')box.append(feedHome()); // plan D (D360): three rows of what is new and «See all»
    if(!list.length){const p=node('p',el?'Πάτα ☆ σε ένα μάθημα για να το βρίσκεις εδώ.':'Press ☆ on a course to find it here.');p.className='home-stories-empty';box.append(p);}
    if(typeof shellStoriesDraw==='function')setTimeout(shellStoriesDraw,0);
    return box;
}
function coursePanel(panel,t){const c=data?.courses.find(r=>r.id===t.course);if(!c){panel.append(node('p',tr('none')));return;}shellCoursePage(panel,t,c);}/* D3d (USER D318): the mockup's course page; D346: the only one */
function workspaceOpen(kind,course=null){if(childNonce){childSend('open',{kind,ref:course});return;}dockOpen(kind,course);}
function render(){if(childNonce)childRender();else dockRender();}
function browse(){// T007 slice 4 (D120): the course map and the list are drawn by coursemap.js
const shown=cmBrowse();cmDrawPanels();$('counts').textContent=data?.snapshot?`${shown===null?cmw('total',{n:data.courses.length}):shown+' / '+data.courses.length} · ${appCountWords(data.exams.length,data.artifacts.length)}`:tr('empty');}
// D426 (USER 14:35, «να εμφανίζεται σωστά η πληροφορία»): the counts said «1815 Ημερομηνία / ώρα» (a column's header); they name what they count.
function appCountWords(exams,files){const el=lang==='el';return (el?(exams===1?'1 εξέταση':exams+' εξετάσεις'):(exams===1?'1 exam session':exams+' exam sessions'))+' · '+(el?(files===1?'1 αρχείο':files+' αρχεία'):(files===1?'1 file':files+' files'));}
function translate(){document.documentElement.lang=lang;document.title=appTitle();{const b=document.querySelector('header .brand');if(b)b.title=tr('brandName');dmOrientApply(lang);}document.querySelectorAll('[data-label]').forEach(e=>{const ico=e.querySelector(':scope>.k-ico,:scope>.k-home-mark');e.textContent=tr(e.dataset.label);if(ico)e.prepend(ico);});/* D346: a symbol drawn in a button stays when its words change */$('features').title=tr('features');/* D216: its words are also the tooltip */appStatus(notice);browse();discoveryLabels();settingsLabels();inboxLabels();docsLabels();chatLabels();if(typeof featuresLabels==='function')featuresLabels();if(typeof connectionsLabels==='function')connectionsLabels();/* D7 */if(typeof feedLabels==='function')feedLabels();/* plan D (D360) */if(typeof peopleLabels==='function')peopleLabels();/* D413 */if(typeof shellLabels==='function')shellLabels();/* D3b–D3e */render();}
// A profiled smoke start reports just a fixed failure category. Never pass
// exception messages, catalogue contents or arbitrary response codes to logs.
async function readCache(initial=false,profileFailure){
    if(reading){profileFailure?.('catalogue_busy');return;}
    reading=true;appStatus('busy');
    let phase='catalogue_fetch';
    try{
        data=await (initial===true?bootstrapAPI('/api/catalogue'):api('/api/catalogue'));
        phase='catalogue_apply';
        orgApplyData();
        if(typeof navWarm==='function')navWarm(); // D221: Navigator indexes in idle time
        appStatus(data.snapshot?'ready':'empty');
        phase='catalogue_render';
        browse();
        if($('discovery-dialog')?.open)discoveryRender();
        render();
        phase='catalogue_views';
        if(typeof dockGroupingRefresh==='function')dockGroupingRefresh(); // D249: courses are known now
        if(typeof connDrawAll==='function')connDrawAll();
        if(typeof feedChanged==='function')feedChanged(true);
    }catch(error){
        if(profileFailure){
            if(phase==='catalogue_fetch'){
                if(error?.status===429)phase='catalogue_429';
                else if(error?.status===503)phase='catalogue_503';
                else if(error?.status)phase='catalogue_http';
                else if(error instanceof SyntaxError)phase='catalogue_decode';
            }
            profileFailure(phase);
        }
        appStatus('error');
    }finally{
        reading=false;
        try{appStatus(notice);render();}
        catch(error){profileFailure?.('catalogue_finish');throw error;}
    }
}
async function runJob(path,payload){if(nativeChild||active||reading||!connected)return;const job={id:null};let last=null;active=job;appStatus('busy');$('progress').value=0;try{const r=await api(path,payload);job.id=r.id;appStatus('busy');for(;;){const j=await api('/api/jobs/'+job.id);if(active!==job)return;last=j;$('progress').value=j.progress;if(terminal.has(j.state)){active=null;if(j.state==='succeeded'&&j.current){if(path==='/api/public-sync'){await readCache();if(j.result?.offline&&notice!=='error')appStatus('offline');}else appStatus('cached');}else appStatus(j.state==='cancelled'?'cancel':'error');break;}await new Promise(resolve=>setTimeout(resolve,200));}}catch{active=null;appStatus('error');}finally{render();}return last;}  // USER D230: the last job state, for the PDF viewer's install button
document.addEventListener('keydown',e=>{if(!childNonce&&(e.ctrlKey||e.metaKey)&&e.key.toLowerCase()==='k'){e.preventDefault();discoveryOpen();}});
$('lang').value=lang;$('lang').onchange=()=>{lang=$('lang').value;translate();};$('home').onclick=()=>workspaceOpen('home');$('profile').onclick=()=>workspaceOpen('profile');$('help').onclick=()=>workspaceOpen('help');$('planner').onclick=()=>workspaceOpen('planner');$('navigator').onclick=()=>workspaceOpen('navigator');$('forum').onclick=()=>workspaceOpen('forum');$('inbox').onclick=()=>workspaceOpen('inbox');$('docs').onclick=()=>workspaceOpen('docs');$('organize').onclick=()=>workspaceOpen('organize');$('github').onclick=()=>workspaceOpen('github');$('discord').onclick=()=>discordOpen();$('chat').onclick=()=>workspaceOpen('chat');$('feed').onclick=()=>workspaceOpen('feed');$('features').onclick=()=>workspaceOpen('features');$('query').oninput=browse;$('split').oninput=()=>{document.documentElement.style.setProperty('--split',$('split').value+'%');dockChanged();};$('static').onclick=()=>{staticHome=!staticHome;$('static').setAttribute('aria-pressed',String(staticHome));render();};$('reload').onclick=readCache;$('sync').onclick=()=>runJob('/api/public-sync',{revision:++revision});$('cancel').onclick=async()=>{if(active?.id)try{await api('/api/jobs/'+active.id+'/cancel',{});}catch{appStatus('error');}};$('exit').onclick=async()=>{if(childNonce){childReturn();return;}if(groups.some(g=>g.tabs.some(t=>t.kind==='planner'&&!plannerMayClose(t))))return;if(!await docsFlushAll()&&!confirm(dsw('exitUnsaved')))return;if(!await dockFlush()&&!confirm(dw('exitUnsaved')))return;try{windowShutdown();await api('/api/shutdown',{});connected=false;appStatus('waiting');}catch{appStatus('error');}};
window.addEventListener('beforeunload',e=>{if(childNonce)return;if(dockDirty||dockWriting||groups.some(g=>g.tabs.some(t=>t.kind==='planner'&&plannerHasUnsaved(t)))){e.preventDefault();e.returnValue='';}});
if(childNonce){childBoot();}else{dockToolbar();windowMainBoot();discoveryBoot();settingsBoot();inboxDropBoot();orgBoot();workspaceOpen('home');dockTouched=false;translate();launchSession().then(async result=>{connected=true;windowNative=!!result.native_windows;appHost=['app','window','tab'].includes(result.host)?result.host:'app';let stage='layout';try{await dockLoadState(true);if(windowNative)await nativeRecover();if(result.profile_startup&&(!dockReady||dockBlocked))throw Error('layout');stage='catalogue';await readCache(true,result.profile_startup?value=>{stage=value;}:null);if(result.profile_startup){if(!['ready','empty'].includes(notice))throw Error('catalogue');stage='paint';await new Promise((resolve,reject)=>{
    // Smoke profile only. Distinguish a missing first callback from a stalled
    // second one, with visibility sampled at the unchanged five-second limit.
    let first=false;
    const timer=setTimeout(()=>{
        stage='paint_'+(first?'second':'first')+(document.hidden?'_hidden':'_visible');
        reject(Error('paint'));
    },5000);
    requestAnimationFrame(()=>{first=true;requestAnimationFrame(()=>{clearTimeout(timer);resolve();});});
});stage='bootstrap';await api('/api/bootstrap-ready',{});}workspaceUsable=true;document.dispatchEvent(new Event('dm-workspace-ready'));if(typeof histBoot==='function')histBoot();/* S2a: back and forward start here */settingsLoad().then(()=>{inboxRefresh();settingsInfraCheck(false);/* track G (D322): the infrastructure, found or not */});if(typeof navModelLoad==='function')navModelLoad();/* D222 */orgLoad().then(()=>annSummariesLoad());docsRefresh();}catch{if(result.profile_startup)await api('/api/bootstrap-failed',{stage}).catch(()=>{});appStatus('error');}}).catch(()=>appStatus('error'));}
// USER D212: the header's buttons show only their symbol; their words (the accessible name) are also the tooltip.
(function headerTips(){const h=document.querySelector('header');if(!h)return;const sync=()=>{for(const b of h.querySelectorAll('.toolbar>button,.toolbar summary,#exit')){const t=b.textContent.trim();if(b.title!==t)b.title=t;}const l=h.querySelector('label[for=split]'),s=document.getElementById('split');if(l&&s&&s.title!==l.textContent)s.title=l.textContent;};new MutationObserver(sync).observe(h,{childList:true,subtree:true,characterData:true});sync();})();
