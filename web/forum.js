'use strict';
// R11/R43/R54 Forum view, links only (USER choice, iteration 10). The Forum address, its
// optional search address ({q}) and the course -> discussion links are private settings
// (forum section of desmou/core/settings.py), all on the Forum's own host. DesMou never reads,
// indexes or posts to the Forum: a click asks the local backend to open the link in the
// system browser (/api/open-external, only for that host), where the user's own Forum
// sign-in is, and nothing of the Forum is loaded inside DesMou. R56 (iteration 11): with the
// setting forum.window = app the backend opens the link in the DesMou Forum window instead (an
// isolated browser profile whose downloads go to the Inbox, web/inbox.js).
const forumWords={en:{title:'Forum',local:'Links only: DesMou does not read, index or post to the Forum. Links open in your browser.',none:'No Forum address yet.',settings:'Set it in Settings',open:'Open the Forum',localWindow:'Links only: DesMou does not read, index or post to the Forum. Links open in the DesMou Forum window (its own browser profile); its downloads go to the Inbox.',openedWindow:'Opened in the Forum window. Its downloads go to the Inbox.',search:'Search the Forum',query:'Search words',courses:'Your courses',coursesHint:'Favourite courses and open course views. A discussion link of a course must be on {n}.',discuss:'Discussions',link:'Discussion link',save:'Save link',remove:'Remove link',opened:'Opened in your browser.',error:'The link could not be opened.',invalid:'The link must be an https address on {n}.',noCourses:'No favourite or open courses yet.',kindDefault:'(reviewed default)',kindSearch:'(Forum search)',toDefault:'Back to the default',mapTitle:'Course ↔ Forum mapping',mapHint:'Paste lines “course | link” (a title or code, then a link on {n}), for example from a table your fellow students share. DesMou never reads the Forum. You see the matches before anything is saved; your links win over the reviewed defaults.',mapPlaceholder:'Σήματα και Συστήματα | https://{n}/…',mapPreview:'Show the matches',mapCopy:'📋 Copy the mapping',mapCounts:'{m} matched · {u} without a course · {i} not a link on the Forum',mapApply:'Save {n} links',mapApplied:'Saved.',mapCopied:'Copied.',mapCopyFailed:'Copy failed.',course:'Forum discussions'},
el:{title:'Forum',local:'Μόνο σύνδεσμοι: το DesMou δεν διαβάζει, δεν ευρετηριάζει και δεν δημοσιεύει στο Forum. Οι σύνδεσμοι ανοίγουν στον browser σου.',none:'Δεν έχει οριστεί ακόμη διεύθυνση Forum.',settings:'Ορισμός στις Ρυθμίσεις',open:'Άνοιγμα του Forum',localWindow:'Μόνο σύνδεσμοι: το DesMou δεν διαβάζει, δεν ευρετηριάζει και δεν δημοσιεύει στο Forum. Οι σύνδεσμοι ανοίγουν στο παράθυρο Forum του DesMou (δικό του profile browser)· οι λήψεις του πηγαίνουν στα Εισερχόμενα.',openedWindow:'Άνοιξε στο παράθυρο Forum. Οι λήψεις του πηγαίνουν στα Εισερχόμενα.',search:'Αναζήτηση στο Forum',query:'Λέξεις αναζήτησης',courses:'Τα μαθήματά σου',coursesHint:'Αγαπημένα μαθήματα και ανοιχτά views μαθημάτων. Ο σύνδεσμος συζήτησης ενός μαθήματος πρέπει να είναι στο {n}.',discuss:'Συζητήσεις',link:'Σύνδεσμος συζήτησης',save:'Αποθήκευση συνδέσμου',remove:'Αφαίρεση συνδέσμου',opened:'Άνοιξε στον browser σου.',error:'Ο σύνδεσμος δεν άνοιξε.',invalid:'Ο σύνδεσμος πρέπει να είναι διεύθυνση https στο {n}.',noCourses:'Δεν υπάρχουν ακόμη αγαπημένα ή ανοιχτά μαθήματα.',kindDefault:'(ελεγμένη προεπιλογή)',kindSearch:'(αναζήτηση στο Forum)',toDefault:'Επιστροφή στην προεπιλογή',mapTitle:'Αντιστοίχιση μαθημάτων ↔ Forum',mapHint:'Επικόλλησε γραμμές «μάθημα | σύνδεσμος» (τίτλος ή κωδικός, μετά σύνδεσμος στο {n}), π.χ. από έναν πίνακα που μοιράζονται οι συμφοιτητές σου. Το DesMou δεν διαβάζει ποτέ το Forum. Βλέπεις τις αντιστοιχίσεις πριν αποθηκευτεί οτιδήποτε· οι δικοί σου σύνδεσμοι υπερισχύουν των ελεγμένων προεπιλογών.',mapPlaceholder:'Σήματα και Συστήματα | https://{n}/…',mapPreview:'Εμφάνιση αντιστοιχίσεων',mapCopy:'📋 Αντιγραφή αντιστοίχισης',mapCounts:'{m} αντιστοιχίστηκαν · {u} χωρίς μάθημα · {i} δεν είναι σύνδεσμος του Forum',mapApply:'Αποθήκευση {n} συνδέσμων',mapApplied:'Αποθηκεύτηκε.',mapCopied:'Αντιγράφηκε.',mapCopyFailed:'Η αντιγραφή απέτυχε.',course:'Συζητήσεις στο Forum'}};
const fw=(k,n)=>{const s=(forumWords[typeof lang==='string'&&lang==='el'?'el':'en'][k])||k;return n===undefined?s:s.replace('{n}',String(n));};
const forumPanels=new Set();
let forumMessage='';
// USER D180: the ΣΗΜΜΥ Discord in its own DesMou window (desmou/api/forum_window.py DiscordWindow):
// the person signs in to Discord there with their own account; DesMou reads and posts nothing.
Object.assign(forumWords.en,{d_title:'ΣΗΜΜΥ Discord',d_text:'The students’ Discord of the School, in its own DesMou window: sign in there with your Discord account as usual. DesMou does not read or post anything of Discord; your sign-in stays in that window’s own profile on this computer only if you choose so.',
    d_open:'Open the ΣΗΜΜΥ Discord',d_keep:'Stay signed in to Discord on this computer',d_forget:'Forget the Discord sign-in',d_opened:'The Discord window is open.',d_browser:'Discord opened in your browser.',d_forgot:'The Discord sign-in on this computer was deleted.',d_busy:'Close the Discord window first.',d_error:'Discord could not be opened.'});
Object.assign(forumWords.el,{d_title:'Discord ΣΗΜΜΥ',d_text:'Το Discord των φοιτητών της Σχολής, σε δικό του παράθυρο του DesMou: συνδέεσαι εκεί κανονικά με τον λογαριασμό σου στο Discord. Το DesMou δεν διαβάζει και δεν δημοσιεύει τίποτα από το Discord· η σύνδεσή σου μένει στο δικό του profile σε αυτόν τον υπολογιστή μόνο αν το επιλέξεις.',
    d_open:'Άνοιγμα του Discord της ΣΗΜΜΥ',d_keep:'Να μένω συνδεδεμένος στο Discord σε αυτόν τον υπολογιστή',d_forget:'Διαγραφή της σύνδεσης Discord',d_opened:'Το παράθυρο Discord είναι ανοιχτό.',d_browser:'Το Discord άνοιξε στον browser σου.',d_forgot:'Η σύνδεση Discord σε αυτόν τον υπολογιστή διαγράφηκε.',d_busy:'Κλείσε πρώτα το παράθυρο Discord.',d_error:'Δεν άνοιξε το Discord.'});
let discordMessage='',discordState=null;
// The choice to stay signed in is a per-device convenience (browser storage may be unavailable).
// D330: this browser's keys are 'desmou.<name>'; a value saved before under the earlier name
// (written here as character codes) is moved once.
function forumStored(name){try{const k='desmou.'+name,old=String.fromCharCode(109,97,114,118,108)+'.'+name;let v=localStorage.getItem(k);if(v===null&&(v=localStorage.getItem(old))!==null){localStorage.setItem(k,v);localStorage.removeItem(old);}return v;}catch{return null;}}
function discordKeep(){return forumStored('discord.keep')!=='false';}
function discordSetKeep(on){try{localStorage.setItem('desmou.discord.keep',on?'true':'false');}catch{}}
async function discordOpen(keep=discordKeep()){
    try{const r=await api('/api/discord/open',{keep});discordMessage=r.where==='window'?'d_opened':'d_browser';}catch{discordMessage='d_error';}
    forumDrawAll();
    if(typeof onlineNotice==='function'){
        const state=await api('/api/discord/status',{}).catch(()=>null);
        onlineNotice(fw(discordMessage),state?.url,discordMessage==='d_error');
    }
    if(discordMessage==='d_opened'&&typeof inboxRefresh==='function')inboxRefresh();
    return discordMessage!=='d_error';
}
async function discordForget(){try{await api('/api/discord/forget',{});discordMessage='d_forgot';}catch(e){discordMessage=e?.status===409?'d_busy':'d_error';}await discordRefresh();}
async function discordRefresh(){try{discordState=await api('/api/discord/status',{});}catch{discordState=null;}forumDrawAll();}
function discordCard(root){
    const card=node('section');card.className='discord-card';card.dataset.discord='1';
    card.append(node('h3',fw('d_title')),node('p',fw('d_text')));
    const keep=node('input');keep.type='checkbox';keep.id='discord-keep';keep.checked=discordKeep();keep.onchange=()=>discordSetKeep(keep.checked);
    const label=node('label',fw('d_keep'));label.htmlFor='discord-keep';
    const row=node('div');row.className='forum-actions';
    const open=button(fw('d_open'),()=>discordOpen(keep.checked));open.dataset.discordOpen='1';row.append(open,keep,label);
    if(discordState?.kept_signin_stored){const forget=button(fw('d_forget'),discordForget);forget.dataset.discordForget='1';row.append(forget);}
    card.append(row);
    if(discordMessage){const st=node('p',fw(discordMessage));st.className='discord-status';st.setAttribute('role','status');card.append(st);}
    root.append(card);
}
// Host of an https link without credentials (mirror of desmou.core.settings.forum_host).
function forumHost(url){
    if(typeof url!=='string'||url.length<9||url.length>500||/[\s\x00-\x1f\x7f]/.test(url))return null;
    const raw=url.match(/^https:\/\/([^/?#]*)/i);if(!raw)return null;
    let u;try{u=new URL(url);}catch{return null;}
    if(u.protocol!=='https:'||u.username||u.password||raw[1].includes('@'))return null;
    if(!/^(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/.test(u.hostname))return null;
    if(raw[1].toLowerCase()!==u.host)return null; // IDN, brackets, :443 and other forms are refused
    if(u.port&&!(+u.port>=1&&+u.port<=65535))return null;
    return u.host;
}
// T007 slice 4 (USER D111(c), D126): the course -> Forum mapping has a reviewed default table
// and the person's own links (settings forum.courses), which win. The table is filled only from
// addresses that people give and someone reviews (never by reading the Forum: R54/D092); empty
// until such a review. A default counts only on the configured Forum host.
const FORUM_DEFAULTS={}; // {course id: discussion link}; reviewed (date, reviewer) in DESMOU_DECISIONS_02.md D126
// D426 (USER 10/12/2026 14:35 and 14:4x, «χαρτογράφηση με το forum των μαθημάτων με προεπιλογή αλλά και τρόπο ρύθμισης από το χρήστη»; his
// yes to look once at the Forum's public pages): the boards of shmmy.ntua.gr/forum as its index listed them on 10/12/2026 (phpBB; read once,
// by hand, with no sign-in: DESMOU_SOURCES.md R012/D426). Each course's default is the board of its semester (1–5), of its flow (Υ … Ι, Μ, Φ),
// the core courses of later semesters, or «Μη εντασσόμενα»; with its «Σημειώσεις» and «Παλιά θέματα». A table, not a reading: DesMou fetches
// nothing from the Forum (its robots.txt is «Disallow: /»), and a link the person sets for a course wins.
const FORUM_HOST='shmmy.ntua.gr';
const FORUM_BOARDS={s1:[6,41,42,'1ο Εξάμηνο'],s2:[7,46,47,'2ο Εξάμηνο'],s3:[8,51,52,'3ο Εξάμηνο'],s4:[9,56,57,'4ο Εξάμηνο'],s5:[10,61,62,'5ο Εξάμηνο'],
    core:[346,347,348,'Μαθήματα κορμού μεγαλύτερων εξαμήνων'],'Υ':[11,66,67,'Ροή Υ'],'Λ':[12,71,73,'Ροή Λ'],'Η':[13,78,79,'Ροή Η'],'Δ':[14,83,84,'Ροή Δ'],
    'Τ':[15,88,89,'Ροή Τ'],'Σ':[16,93,94,'Ροή Σ'],'Ζ':[17,98,99,'Ροή Ζ'],'Ε':[18,103,104,'Ροή Ε'],'Ο':[19,108,109,'Ροή Ο'],'Ι':[20,113,114,'Ροή Ι'],
    'Μ':[31,118,120,'Ροή Μ'],'Φ':[32,119,121,'Ροή Φ'],other:[34,128,127,'Μη Εντασσόμενα στις Ροές']};
// The board a course belongs to (a key of FORUM_BOARDS) by its semester and its row of the course map, or null.
function forumBoardKey(c){
    if(!c)return null;
    const sem=Math.min(...(c.semesters||[]).filter(n=>Number.isInteger(n)&&n>=1&&n<=10));
    if(sem>=1&&sem<=5)return 's'+sem;
    const row=c.map_row;
    if(row&&FORUM_BOARDS[row])return row;
    if(row==='Κ'&&sem>=6)return 'core';
    if(Number.isFinite(sem)||(row&&row!=='?'))return 'other';
    return null;
}
// {board, notes, old, name, search} on the configured Forum when it is shmmy.ntua.gr, else null.
function forumBoardOf(c){
    const f=settingsValue.forum,base=f.url&&forumHost(f.url)===FORUM_HOST?f.url.replace(/[?#].*$/,'').replace(/\/?$/,'/'):null,key=forumBoardKey(c);
    if(!base||!key)return null;
    const [board,notes,old,name]=FORUM_BOARDS[key],at=(id)=>base+'viewforum.php?f='+id;
    const words=String(c.title||'').replace(/\([^)]*\)/g,' ').replace(/\s+/g,' ').trim().slice(0,80);
    return {key,name,board:at(board),notes:at(notes),old:at(old),search:base+'search.php?keywords='+encodeURIComponent(words)+'&terms=all&sf=titleonly&sr=topics&fid%5B%5D='+board+'&sc=1'};
}
function forumDefaultLink(id){const f=settingsValue.forum,link=FORUM_DEFAULTS[id];if(link&&f.url&&forumHost(link)===forumHost(f.url))return link;
    const c=(typeof data!=='undefined'&&data?.courses||[]).find(x=>x.id===id);return forumBoardOf(c)?.board||null;}
// {link, kind: 'yours'|'default'|'search'|null}
function forumCourseLinkOf(c){const f=settingsValue.forum;if(f.courses[c.id])return {link:f.courses[c.id],kind:'yours'};const d=forumDefaultLink(c.id);if(d)return {link:d,kind:'default'};return f.search?{link:f.search.replace('{q}',encodeURIComponent(c.title)),kind:'search'}:{link:null,kind:null};}
function forumCourseLink(c){return forumCourseLinkOf(c).link;}
// Pasted lines "<course title or code> | <link>" (also tab or ";" separated, or the link first)
// -> {matched:[{id,title,link,line}], unmatched:[line], invalid:[line]}. A course matches by a
// code, by its normalized title, or as the only course whose title words all start with the
// typed words (greeklish too). Links must be https on `host`.
function forumParseMapping(text,courses,host){
    const out={matched:[],unmatched:[],invalid:[]},norm=s=>String(s).normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replace(/ς/g,'σ').replace(/[^\p{L}\p{N}]+/gu,' ').trim();
    for(const raw of String(text||'').split(/\r?\n/).slice(0,2000)){
        const line=raw.trim();if(!line||line.startsWith('#'))continue;
        const parts=line.split(/\s*[|\t;]\s*/).filter(Boolean);
        let at=parts.findIndex(p=>/^https:\/\//i.test(p));
        if(at>=0&&/\s/.test(parts[at])){const [l,...rest]=parts[at].split(/\s+/);parts.splice(at,1,l,rest.join(' '));}
        if(at<0){const m=line.match(/https:\/\/\S+/i);if(m){parts.splice(0,parts.length,line.replace(m[0],'').trim(),m[0]);at=1;}}
        const link=at>=0?parts[at]:null,name=parts.filter((_,i)=>i!==at).join(' ').trim();
        if(!link||!name||forumHost(link)!==host){out.invalid.push(line);continue;}
        const names=parts.filter((_,i)=>i!==at).map(p=>p.trim()),keys=names.map(norm);
        let found=courses.filter(c=>(c.codes||[]).some(code=>names.some(n=>code===n||code.split('.')[2]===n)));
        if(!found.length)found=courses.filter(c=>(c.titles||[c.title]).some(t=>keys.includes(norm(t))));
        if(!found.length&&typeof cmQueryMatch==='function'){const tokens=cmTokens(name);found=courses.filter(c=>cmQueryMatch(c,tokens));}
        if(found.length===1)out.matched.push({id:found[0].id,title:found[0].title,link,line});else out.unmatched.push(line);
    }
    return out;
}
function forumMappingText(courses){
    const f=settingsValue.forum,lines=['# DesMou: course | Forum link ('+(forumHost(f.url)||'')+')'];
    for(const c of courses){const l=f.courses[c.id]||forumDefaultLink(c.id);if(l)lines.push((c.codes?.[0]?c.codes[0]+' | ':'')+c.title+' | '+l);}
    return lines.join('\n')+'\n';
}
async function forumOpen(url){
    try{const r=await api('/api/open-external',{url});forumMessage=r.where==='window'?'openedWindow':'opened';}catch{forumMessage='error';}
    forumDrawAll();
    // R56: the Inbox is listed every 3 s while the Forum window is open.
    if(typeof onlineNotice==='function'&&forumHost(url)&&forumHost(url)===forumHost(settingsValue?.forum?.url))
        onlineNotice(fw(forumMessage),url,forumMessage==='error');
    if(forumMessage==='openedWindow'&&typeof inboxRefresh==='function')inboxRefresh();
    return forumMessage!=='error';
}
// Course page control: opens the course's discussion link or search, else the Forum view.
function forumCourseButton(c){const b=button(fw('course'),()=>{const link=settingsValue.forum.url&&forumCourseLink(c);if(link)forumOpen(link);else workspaceOpen('forum');});b.className='course-forum';return b;}
function forumPanel(panel,t){forumPanels.add(panel);forumDraw(panel);if(discordState===null)discordRefresh();}
function forumDrawAll(){for(const p of [...forumPanels]){if(!p.isConnected&&!dockMounts.has(p.dataset.panelView)){forumPanels.delete(p);continue;}forumDraw(p);}}
function forumCourses(){
    const ids=[...settingsValue.course_list.favorites,...dockTabs().filter(t=>t.kind==='course').map(t=>t.course),...Object.keys(settingsValue.forum.courses)];
    return [...new Set(ids)].map(id=>(data?.courses||[]).find(c=>c.id===id)).filter(Boolean);
}
function forumDraw(panel){
    const f=settingsValue.forum,host=forumHost(f.url);
    const root=node('div');root.className='forum-root';
    const head=node('div');head.className='planner-head';head.append(node('h2',fw('title')),node('p',fw(f.window==='app'?'localWindow':'local')));root.append(head);
    const status=node('p',forumMessage?fw(forumMessage,host||''):'');status.className='planner-status';status.setAttribute('role','status');root.append(status);
    discordCard(root); // D180: available without a Forum address
    if(!host){root.append(node('p',fw('none')),button(fw('settings'),()=>settingsOpen()));panel.replaceChildren(root);return;}
    const top=node('div');top.className='forum-actions';top.append(button(fw('open')+' · '+host,()=>forumOpen(f.url)));root.append(top);
    if(f.search){
        const form=node('form');form.className='forum-search';const q=node('input');q.type='search';q.maxLength=200;q.setAttribute('aria-label',fw('query'));q.placeholder=fw('query');
        const go=button(fw('search'),e=>{e.preventDefault();const words=q.value.trim();if(words)forumOpen(f.search.replace('{q}',encodeURIComponent(words)));});go.type='submit';
        form.onsubmit=e=>{e.preventDefault();go.click();};form.append(q,go);root.append(form);
    }
    if(typeof inboxForumCard==='function')inboxForumCard(root);
    const card=plannerCard(root,fw('courses'));card.append(node('p',fw('coursesHint',host)));
    const courses=forumCourses();
    if(!courses.length)card.append(node('p',fw('noCourses')));
    for(const c of courses){
        const row=node('div');row.className='forum-course';row.dataset.forumCourse=c.id;
        const {link,kind}=forumCourseLinkOf(c);
        row.append(node('strong',c.title));
        if(kind==='default'||kind==='search'){const k=node('small',fw(kind==='default'?'kindDefault':'kindSearch'));k.className='forum-kind';row.append(k);}
        const open=button(fw('discuss'),()=>forumOpen(link));open.disabled=!link;row.append(open);
        const input=node('input');input.type='url';input.maxLength=500;input.value=f.courses[c.id]||'';input.placeholder='https://'+host+'/…';input.setAttribute('aria-label',fw('link')+' · '+c.title);
        const save=button(fw('save'),()=>{const v=input.value.trim();if(forumHost(v)!==host){forumMessage='invalid';forumDrawAll();return;}forumMessage='';settingsSet(s=>{s.forum.courses[c.id]=v;});});
        row.append(input,save);
        if(f.courses[c.id])row.append(button(fw(forumDefaultLink(c.id)?'toDefault':'remove'),()=>settingsSet(s=>{delete s.forum.courses[c.id];})));
        card.append(row);
    }
    forumMappingCard(root,host);
    panel.replaceChildren(root);
}
// T007 slice 4 (D126): many course links at once, pasted as lines (from a table people share),
// shown before anything is saved; and the current mapping copied as the same lines.
let forumPaste='',forumPreview=null;
function forumMappingCard(root,host){
    const card=plannerCard(root,fw('mapTitle'));card.append(node('p',fw('mapHint',host)));
    const area=node('textarea');area.rows=5;area.value=forumPaste;area.placeholder=fw('mapPlaceholder',host);area.setAttribute('aria-label',fw('mapTitle'));area.className='forum-map-input';
    area.oninput=()=>{forumPaste=area.value;forumPreview=null;};
    const preview=button(fw('mapPreview'),()=>{forumPaste=area.value;forumPreview=forumParseMapping(forumPaste,data?.courses||[],host);forumDrawAll();});
    const copy=button(fw('mapCopy'),async()=>{try{await navigator.clipboard.writeText(forumMappingText(data?.courses||[]));forumMessage='mapCopied';}catch{forumMessage='mapCopyFailed';}forumDrawAll();});
    const actions=node('div');actions.className='forum-actions';actions.append(preview,copy);card.append(area,actions);
    if(!forumPreview)return;
    const p=forumPreview,room=500-Object.keys(settingsValue.forum.courses).length;
    card.append(node('p',fw('mapCounts').replace('{m}',p.matched.length).replace('{u}',p.unmatched.length).replace('{i}',p.invalid.length)));
    const list=node('ul');list.className='forum-map-list';
    for(const m of p.matched.slice(0,50)){const li=node('li',m.title+' → '+m.link);list.append(li);}
    for(const line of p.unmatched.slice(0,20)){const li=node('li','? '+line);li.className='forum-map-miss';list.append(li);}
    for(const line of p.invalid.slice(0,20)){const li=node('li','✕ '+line);li.className='forum-map-miss';list.append(li);}
    card.append(list);
    const apply=button(fw('mapApply').replace('{n}',p.matched.length),async()=>{
        const ok=await settingsSet(s=>{for(const m of p.matched){if(!(m.id in s.forum.courses)&&Object.keys(s.forum.courses).length>=500)break;s.forum.courses[m.id]=m.link;}});
        if(ok){forumPaste='';forumPreview=null;forumMessage='mapApplied';}forumDrawAll();});
    apply.disabled=!p.matched.length||room<=0;apply.className='forum-map-apply';card.append(apply);
}
// ---------------------------------------------------------------- D426: the Forum tab of a course page
// The course's board by default (forumBoardOf) or the person's own link, with its «Παλιά θέματα», «Σημειώσεις» and a search of the
// course's title there; and the Forum threads the person keeps for the course (forum.topics), which the related-discussions engine
// (web/threads.js) joins with the chat's threads. Every link opens in the Forum window; nothing is read from the Forum.
Object.assign(forumWords.en,{t_where:'On the Forum',t_default:'default',t_yours:'your link',t_board:'Discussions',t_old:'Past exams',t_notes:'Notes',
    t_find:'Find this course on the Forum',t_change:'Change',t_reset:'Back to the default',t_set:'Use this link',t_linkPh:'Link to a board or a topic of the Forum',
    t_threads:'Your Forum threads',t_threadsHint:'Keep the topics you follow for this course; they show among the related discussions too.',
    t_title:'Title',t_add:'Add',t_none:'None yet.',t_bad:'A link on {n} is needed.',t_full:'At most 12 threads per course.',
    t_note:'DesMou does not read the Forum: its links open in the Forum window.',t_noBoard:'No board of the Forum is known for this course; set one below.',t_remove:'Remove'});
Object.assign(forumWords.el,{t_where:'Στο Forum',t_default:'προεπιλογή',t_yours:'δικός σου σύνδεσμος',t_board:'Συζητήσεις',t_old:'Παλιά θέματα',t_notes:'Σημειώσεις',
    t_find:'Αναζήτηση του μαθήματος στο Forum',t_change:'Αλλαγή',t_reset:'Επαναφορά της προεπιλογής',t_set:'Χρήση αυτού του συνδέσμου',t_linkPh:'Σύνδεσμος σε ενότητα ή θέμα του Forum',
    t_threads:'Τα νήματά σου στο Forum',t_threadsHint:'Κράτα τα θέματα που παρακολουθείς για το μάθημα· φαίνονται και στις σχετικές συζητήσεις.',
    t_title:'Τίτλος',t_add:'Προσθήκη',t_none:'Κανένα ακόμη.',t_bad:'Χρειάζεται σύνδεσμος στο {n}.',t_full:'Έως 12 νήματα ανά μάθημα.',
    t_note:'Το DesMou δεν διαβάζει το Forum: οι σύνδεσμοί του ανοίγουν στο παράθυρο Forum.',t_noBoard:'Δεν είναι γνωστή ενότητα του Forum για αυτό το μάθημα· όρισε μία παρακάτω.',t_remove:'Αφαίρεση'});
const forumTabs=new Map(); // body -> course, redrawn when the settings change
function forumCourseTab(body,c){forumTabs.set(body,c);forumCourseTabDraw(body,c);return ()=>forumTabs.delete(body);}
function forumTabsDraw(){for(const [b,c] of [...forumTabs]){if(!b.isConnected){forumTabs.delete(b);continue;}forumCourseTabDraw(b,c);}}
function forumCourseTabDraw(body,c){
    const f=settingsValue.forum,host=forumHost(f.url),root=node('div');root.className='forum-tab';root.dataset.forumTab=c.id;
    const say=node('p',forumMessage&&forumMessage.startsWith('t_')?fw(forumMessage,host||''):'');say.className='forum-tab-say';say.setAttribute('role','status');
    if(!host){root.append(node('p',fw('none')),button(fw('settings'),()=>settingsOpen('settings-forum-url')));body.replaceChildren(root);return;}
    const own=f.courses[c.id]||null,def=forumBoardOf(c);
    // where: the board (or the person's link) and its parts
    const where=node('section');where.className='forum-tab-where';
    const head=node('div');head.className='forum-tab-head';
    const title=node('h3',fw('t_where'));const kind=node('span',own?fw('t_yours'):def?fw('t_default')+' · '+def.name:'');kind.className='forum-tab-kind';kind.dataset.kind=own?'yours':def?'default':'none';
    head.append(title,kind);where.append(head);
    const links=node('div');links.className='forum-tab-links';
    const link=(label,url,icon,attr)=>{const b=button(label,()=>forumOpen(url));b.className='forum-tab-link';b.dataset.forumLink=attr;if(typeof shellIconize==='function')shellIconize(b,icon);b.title=url;return b;};
    if(own)links.append(link(fw('t_board'),own,'forum','own'));
    else if(def)links.append(link(fw('t_board'),def.board,'forum','board'));
    if(def){links.append(link(fw('t_old'),def.old,'doc','old'),link(fw('t_notes'),def.notes,'folder','notes'),link(fw('t_find'),def.search,'search','search'));}
    if(!own&&!def)where.append(node('p',fw('t_noBoard')));
    where.append(links);
    // change the link: hidden until asked
    const edit=node('details');edit.className='forum-tab-edit';const sum=node('summary',fw('t_change'));edit.append(sum);
    const input=node('input');input.type='url';input.maxLength=500;input.placeholder=fw('t_linkPh');input.value=own||'';input.setAttribute('aria-label',fw('t_linkPh')+' · '+c.title);
    const set=button(fw('t_set'),async()=>{const v=input.value.trim();if(forumHost(v)!==host){forumMessage='t_bad';forumCourseTabDraw(body,c);return;}forumMessage='';await settingsSet(s=>{s.forum.courses[c.id]=v;});});
    set.dataset.forumSet='1';
    const row=node('div');row.className='forum-tab-row';row.append(input,set);
    if(own){const reset=button(fw('t_reset'),()=>settingsSet(s=>{delete s.forum.courses[c.id];}));reset.dataset.forumReset='1';row.append(reset);}
    edit.append(row);where.append(edit);
    // the person's threads of this course
    const threads=node('section');threads.className='forum-tab-threads';
    threads.append(node('h3',fw('t_threads')));const hint=node('p',fw('t_threadsHint'));hint.className='forum-tab-hint';threads.append(hint);
    const mine=f.topics?.[c.id]||[],list=node('ul');list.className='forum-tab-list';
    for(const [i,[t,url]] of mine.entries()){
        const li=node('li');li.dataset.forumTopic=String(i);
        const open=button(t,()=>forumOpen(url));open.className='forum-tab-topic';open.title=url;if(typeof shellIconize==='function')shellIconize(open,'forum');
        const del=button('✕',()=>settingsSet(s=>{const l=s.forum.topics[c.id]||[];l.splice(i,1);if(l.length)s.forum.topics[c.id]=l;else delete s.forum.topics[c.id];}));
        del.className='forum-tab-del';del.setAttribute('aria-label',fw('t_remove')+' · '+t);
        li.append(open,del);list.append(li);
    }
    if(!mine.length){const none=node('li',fw('t_none'));none.className='forum-tab-none';list.append(none);}
    threads.append(list);
    const form=node('form');form.className='forum-tab-row forum-tab-add';
    const tt=node('input');tt.type='text';tt.maxLength=200;tt.placeholder=fw('t_title');tt.setAttribute('aria-label',fw('t_title'));
    const tu=node('input');tu.type='url';tu.maxLength=500;tu.placeholder='https://'+host+'/…/viewtopic.php?t=…';tu.setAttribute('aria-label',fw('t_linkPh'));
    const add=button(fw('t_add'),async e=>{e.preventDefault();const t=tt.value.trim().slice(0,200),u=tu.value.trim();
        if(!t||forumHost(u)!==host){forumMessage='t_bad';forumCourseTabDraw(body,c);return;}
        if(mine.length>=12){forumMessage='t_full';forumCourseTabDraw(body,c);return;}
        forumMessage='';await settingsSet(s=>{s.forum.topics=s.forum.topics||{};s.forum.topics[c.id]=[...(s.forum.topics[c.id]||[]),[t,u]];});});
    add.type='submit';add.dataset.forumAdd='1';form.onsubmit=e=>{e.preventDefault();add.click();};form.append(tt,tu,add);threads.append(form);
    const note=node('p',fw('t_note'));note.className='forum-tab-note';
    root.append(say,where,threads,note);
    body.replaceChildren(root);
}
