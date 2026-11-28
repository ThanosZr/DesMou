'use strict';
// R11/R43/R54 Forum view, links only (USER choice, iteration 10). The Forum address, its
// optional search address ({q}) and the course -> discussion links are private settings
// (forum section of desmou/core/settings.py), all on the Forum's own host. DesMou never reads,
// indexes or posts to the Forum: a click asks the local backend to open the link in the
// system browser (/api/open-external, only for that host), where the user's own Forum
// sign-in is, and nothing of the Forum is loaded inside DesMou. R56 (iteration 11): with the
// setting forum.window = app the backend opens the link in the DesMou Forum window instead (an
// isolated browser profile whose downloads go to the Inbox, web/inbox.js).
const forumWords={en:{title:'Forum',local:'Links only: DesMou does not read, index or post to the Forum. Links open in your browser.',none:'No Forum address yet.',settings:'Set it in Settings',open:'Open the Forum',localWindow:'Links only: DesMou does not read, index or post to the Forum. Links open in the DesMou Forum window (its own browser profile); its downloads go to the Inbox.',openedWindow:'Opened in the Forum window. Its downloads go to the Inbox.',search:'Search the Forum',query:'Search words',courses:'Your courses',coursesHint:'Favourite courses and open course views. A discussion link of a course must be on {n}.',discuss:'Discussions',link:'Discussion link',save:'Save link',remove:'Remove link',opened:'Opened in your browser.',error:'The link could not be opened.',invalid:'The link must be an https address on {n}.',noCourses:'No favourite or open courses yet.',course:'Forum discussions'},
el:{title:'Forum',local:'Μόνο σύνδεσμοι: το DesMou δεν διαβάζει, δεν ευρετηριάζει και δεν δημοσιεύει στο Forum. Οι σύνδεσμοι ανοίγουν στον browser σου.',none:'Δεν έχει οριστεί ακόμη διεύθυνση Forum.',settings:'Ορισμός στις Ρυθμίσεις',open:'Άνοιγμα του Forum',localWindow:'Μόνο σύνδεσμοι: το DesMou δεν διαβάζει, δεν ευρετηριάζει και δεν δημοσιεύει στο Forum. Οι σύνδεσμοι ανοίγουν στο παράθυρο Forum του DesMou (δικό του profile browser)· οι λήψεις του πηγαίνουν στα Εισερχόμενα.',openedWindow:'Άνοιξε στο παράθυρο Forum. Οι λήψεις του πηγαίνουν στα Εισερχόμενα.',search:'Αναζήτηση στο Forum',query:'Λέξεις αναζήτησης',courses:'Τα μαθήματά σου',coursesHint:'Αγαπημένα μαθήματα και ανοιχτά views μαθημάτων. Ο σύνδεσμος συζήτησης ενός μαθήματος πρέπει να είναι στο {n}.',discuss:'Συζητήσεις',link:'Σύνδεσμος συζήτησης',save:'Αποθήκευση συνδέσμου',remove:'Αφαίρεση συνδέσμου',opened:'Άνοιξε στον browser σου.',error:'Ο σύνδεσμος δεν άνοιξε.',invalid:'Ο σύνδεσμος πρέπει να είναι διεύθυνση https στο {n}.',noCourses:'Δεν υπάρχουν ακόμη αγαπημένα ή ανοιχτά μαθήματα.',course:'Συζητήσεις στο Forum'}};
const fw=(k,n)=>{const s=(forumWords[typeof lang==='string'&&lang==='el'?'el':'en'][k])||k;return n===undefined?s:s.replace('{n}',String(n));};
const forumPanels=new Set();
let forumMessage='';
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
function forumCourseLink(c){const f=settingsValue.forum;return f.courses[c.id]||(f.search?f.search.replace('{q}',encodeURIComponent(c.title)):null);}
async function forumOpen(url){
    try{const r=await api('/api/open-external',{url});forumMessage=r.where==='window'?'openedWindow':'opened';}catch{forumMessage='error';}
    forumDrawAll();
    // R56: the Inbox is listed every 3 s while the Forum window is open.
    if(forumMessage==='openedWindow'&&typeof inboxRefresh==='function')inboxRefresh();
    return forumMessage!=='error';
}
// Course page control: opens the course's discussion link or search, else the Forum view.
function forumCourseButton(c){const b=button(fw('course'),()=>{const link=settingsValue.forum.url&&forumCourseLink(c);if(link)forumOpen(link);else workspaceOpen('forum');});b.className='course-forum';return b;}
function forumPanel(panel,t){forumPanels.add(panel);forumDraw(panel);}
function forumDrawAll(){for(const p of [...forumPanels]){if(!p.isConnected&&!dockMounts.has(p.dataset.panelView)){forumPanels.delete(p);continue;}forumDraw(p);}}
function forumCourses(){
    const ids=[...settingsValue.course_list.favorites,...dockTabs().filter(t=>t.kind==='course').map(t=>t.course)];
    return [...new Set(ids)].map(id=>(data?.courses||[]).find(c=>c.id===id)).filter(Boolean);
}
function forumDraw(panel){
    const f=settingsValue.forum,host=forumHost(f.url);
    const root=node('div');root.className='forum-root';
    const head=node('div');head.className='planner-head';head.append(node('h2',fw('title')),node('p',fw(f.window==='app'?'localWindow':'local')));root.append(head);
    const status=node('p',forumMessage?fw(forumMessage,host||''):'');status.className='planner-status';status.setAttribute('role','status');root.append(status);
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
        const link=forumCourseLink(c);
        row.append(node('strong',c.title));
        const open=button(fw('discuss'),()=>forumOpen(link));open.disabled=!link;row.append(open);
        const input=node('input');input.type='url';input.maxLength=500;input.value=f.courses[c.id]||'';input.placeholder='https://'+host+'/…';input.setAttribute('aria-label',fw('link')+' · '+c.title);
        const save=button(fw('save'),()=>{const v=input.value.trim();if(forumHost(v)!==host){forumMessage='invalid';forumDrawAll();return;}forumMessage='';settingsSet(s=>{s.forum.courses[c.id]=v;});});
        row.append(input,save);
        if(f.courses[c.id])row.append(button(fw('remove'),()=>settingsSet(s=>{delete s.forum.courses[c.id];})));
        card.append(row);
    }
    panel.replaceChildren(root);
}
