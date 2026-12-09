'use strict';
// D375 (P3): private conversations in the chat's rail, the front end of docs/DESMOU_CHAT_PRIVATE_DESIGN.md.
// A «Private» button under the chat's «M» switches the chat panel to an inbox in the feel of Instagram's
// direct messages (the list of conversations, bubbles, a ♥ on a double click, replies as quotes) beside the
// Discord-like rail. Everything the screen shows comes from /api/pm/* (desmou/api/pm.py): the real
// encryption between this copy and a friend's, today through a LOCAL transport and, for a rehearsal, Despina (D385: the rehearsal partners are Despina and Ermioni, Δέσποινα and Ερμιόνη in Greek).
// The relay is not connected and the page says so, so nothing here claims that a message crossed the
// internet. Nothing is requested until the person opens the private area (or has used it before).
const pmWords={en:{
  title:'Private messages',button:'Private messages',inbox:'Messages',lock:'End-to-end encrypted',
  lockNote:'Messages in this conversation are end-to-end encrypted: only you and {n} can read them. Tap the lock to compare safety numbers.',
  demo:'Rehearsal mode: the relay is not connected yet, so nothing leaves this computer. What you see is real encryption between two copies of DesMou on one disk.',
  demoMore:'What the relay would keep',dismiss:'Got it',loading:'Loading…',error:'Could not load the private messages.',
  emptyTitle:'Private messages, end to end',emptyBody:'Invite a friend with a link, or rehearse with Despina, a second copy of DesMou on this computer. Only the two of you can read what you write.',
  invite:'Invite a friend',acceptLink:'Open an invitation',rehearse:'Rehearse with Despina',stopRehearse:'Send Despina away',
  inviteTitle:'Invite a friend',inviteHelp:'Send this link to the person you want to talk to. It works once. Whoever holds it can ask to be your friend, so send it only to them.',
  inviteLocal:'The relay is not connected yet: an invitation can be opened only by a copy of DesMou on this computer for now.',copy:'Copy link',copied:'Copied',newInvite:'New invitation',revoke:'Revoke',
  open:'Pending invitations',noInvites:'No pending invitations.',
  acceptTitle:'Open an invitation',acceptHelp:'Paste the invitation link a friend sent you.',acceptField:'Invitation link',acceptDo:'Accept',acceptBad:'This is not a valid invitation.',
  you:'You',noMessages:'No messages yet. Say hello.',type:'Message…',send:'Send',reply:'Reply',replying:'Replying to {n}',cancel:'Cancel',like:'Like',liked:'Liked',
  verify:'Verify',verified:'Verified',notVerified:'Not verified',verifyTitle:'Verify {n}',
  verifyHelp:'Compare these 60 digits with {n}, in person or through another channel you trust. If they are the same, nobody sits between you.',
  verifyDo:'They match',verifyUndo:'Remove verification',verifyDone:'Verified',
  changed:'The key of {n} changed. It is not used until you accept it, and a conversation with a changed key is no longer verified.',acceptKey:'Accept the new key',
  menu:'Conversation',block:'Block',unblock:'Unblock',remove:'Delete conversation',removeAsk:'Delete this conversation and its friend from this computer?',blocked:'Blocked: their messages are not read and you cannot write to them.',
  relayTitle:'What the relay keeps',relayHelp:'This is exactly what a transport stores for this conversation: opaque envelopes in mailboxes named by the two keys. No names, no text, no public keys. Today it is a mailbox on this computer, not the relay.',
  relayNone:'Nothing is kept for this conversation yet.',relayOut:'You write to',relayIn:'They write to',relayBytes:'{n} bytes',relayNote:'The relay would also see who writes, when and how much, and from which address: encryption hides the content, not that.',
  gaps:'{n} message(s) did not arrive.',back:'Conversations',close:'Close',unreadN:'{n} unread',
  elenaOn:'Despina is here for a rehearsal.',rehearsalTag:'rehearsal',today:'Today',yesterday:'Yesterday',now:'now'},
 el:{
  title:'Ιδιωτικά μηνύματα',button:'Ιδιωτικά μηνύματα',inbox:'Μηνύματα',lock:'Κρυπτογραφημένο από άκρο σε άκρο',
  lockNote:'Τα μηνύματα αυτής της συνομιλίας είναι κρυπτογραφημένα από άκρο σε άκρο: μόνο εσύ και ο/η {n} μπορείτε να τα διαβάσετε. Πάτα το λουκέτο για να συγκρίνετε αριθμούς ασφαλείας.',
  demo:'Δοκιμαστική λειτουργία: το relay δεν είναι ακόμη συνδεδεμένο, οπότε τίποτα δεν φεύγει από αυτόν τον υπολογιστή. Αυτό που βλέπεις είναι πραγματική κρυπτογράφηση ανάμεσα σε δύο αντίγραφα του DesMou στον ίδιο δίσκο.',
  demoMore:'Τι θα κρατούσε ο relay',dismiss:'Εντάξει',loading:'Φόρτωση…',error:'Δεν φορτώθηκαν τα ιδιωτικά μηνύματα.',
  emptyTitle:'Ιδιωτικά μηνύματα, από άκρο σε άκρο',emptyBody:'Κάλεσε έναν φίλο με ένα link ή κάνε πρόβα με τη Δέσποινα, ένα δεύτερο αντίγραφο του DesMou σε αυτόν τον υπολογιστή. Μόνο εσείς οι δύο διαβάζετε ό,τι γράφετε.',
  invite:'Κάλεσε έναν φίλο',acceptLink:'Άνοιγμα πρόσκλησης',rehearse:'Πρόβα με τη Δέσποινα',stopRehearse:'Αποχαιρετισμός στη Δέσποινα',
  inviteTitle:'Κάλεσε έναν φίλο',inviteHelp:'Στείλε αυτό το link σε αυτόν που θέλεις να μιλήσεις. Ισχύει μία φορά. Όποιος το έχει μπορεί να ζητήσει να γίνει φίλος σου, γι’ αυτό στείλ’ το μόνο σε εκείνον.',
  inviteLocal:'Το relay δεν είναι ακόμη συνδεδεμένο: προς το παρόν μια πρόσκληση ανοίγει μόνο από αντίγραφο του DesMou σε αυτόν τον υπολογιστή.',copy:'Αντιγραφή link',copied:'Αντιγράφηκε',newInvite:'Νέα πρόσκληση',revoke:'Ακύρωση',
  open:'Εκκρεμείς προσκλήσεις',noInvites:'Καμία εκκρεμής πρόσκληση.',
  acceptTitle:'Άνοιγμα πρόσκλησης',acceptHelp:'Επικόλλησε το link πρόσκλησης που σου έστειλε ένας φίλος.',acceptField:'Link πρόσκλησης',acceptDo:'Αποδοχή',acceptBad:'Αυτό δεν είναι έγκυρη πρόσκληση.',
  you:'Εσύ',noMessages:'Δεν υπάρχουν μηνύματα ακόμη. Πες ένα γεια.',type:'Μήνυμα…',send:'Αποστολή',reply:'Απάντηση',replying:'Απάντηση στον/στην {n}',cancel:'Άκυρο',like:'Μου αρέσει',liked:'Σου άρεσε',
  verify:'Επαλήθευση',verified:'Επαληθευμένο',notVerified:'Μη επαληθευμένο',verifyTitle:'Επαλήθευση: {n}',
  verifyHelp:'Σύγκρινε αυτά τα 60 ψηφία με του/της {n}, δια ζώσης ή από άλλο κανάλι που εμπιστεύεσαι. Αν είναι ίδια, κανείς δεν παρεμβάλλεται ανάμεσά σας.',
  verifyDo:'Ταιριάζουν',verifyUndo:'Αναίρεση επαλήθευσης',verifyDone:'Επαληθεύτηκε',
  changed:'Το κλειδί του/της {n} άλλαξε. Δεν χρησιμοποιείται ώσπου να το αποδεχτείς, και μια συνομιλία με αλλαγμένο κλειδί παύει να είναι επαληθευμένη.',acceptKey:'Αποδοχή νέου κλειδιού',
  menu:'Συνομιλία',block:'Φραγή',unblock:'Άρση φραγής',remove:'Διαγραφή συνομιλίας',removeAsk:'Να διαγραφεί αυτή η συνομιλία και ο φίλος από αυτόν τον υπολογιστή;',blocked:'Φραγή: τα μηνύματά τους δεν διαβάζονται και δεν μπορείς να τους γράψεις.',
  relayTitle:'Τι κρατά ο relay',relayHelp:'Αυτό ακριβώς αποθηκεύει ένα transport για αυτή τη συνομιλία: αδιαφανείς φάκελοι σε γραμματοκιβώτια που ονομάζονται από τα δύο κλειδιά. Χωρίς ονόματα, χωρίς κείμενο, χωρίς δημόσια κλειδιά. Σήμερα είναι ένα γραμματοκιβώτιο σε αυτόν τον υπολογιστή, όχι ο relay.',
  relayNone:'Δεν κρατιέται ακόμη τίποτα για αυτή τη συνομιλία.',relayOut:'Εσύ γράφεις στο',relayIn:'Εκείνοι γράφουν στο',relayBytes:'{n} bytes',relayNote:'Ο relay θα έβλεπε επίσης ποιος γράφει, πότε και πόσο, και από ποια διεύθυνση: η κρυπτογράφηση κρύβει το περιεχόμενο, όχι αυτά.',
  gaps:'{n} μήνυμα(τα) δεν έφτασαν.',back:'Συνομιλίες',close:'Κλείσιμο',unreadN:'{n} μη αναγνωσμένα',
  elenaOn:'Η Δέσποινα είναι εδώ για πρόβα.',rehearsalTag:'πρόβα',today:'Σήμερα',yesterday:'Χθες',now:'τώρα'}};
if(typeof CHAT_ICONS!=='undefined')Object.assign(CHAT_ICONS,{
  lock:['M6 11h12v9H6z','M8.5 11V8a3.5 3.5 0 0 1 7 0v3'],
  userplus:['M10 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8z','M3 20c0-3.3 3.1-6 7-6s7 2.7 7 6','M19 8v6','M16 11h6'],
  link:['M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1','M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1'],
  shield:['M12 3l7 3v5c0 5-3 8.5-7 10-4-1.5-7-5-7-10V6z'],
  shieldcheck:['M12 3l7 3v5c0 5-3 8.5-7 10-4-1.5-7-5-7-10V6z','M9 12l2 2 4-4'],
  heart:['M12 20s-7-4.4-7-10a4 4 0 0 1 7-2.5A4 4 0 0 1 19 10c0 5.6-7 10-7 10z'],
  reply:['M9 8L4 13l5 5','M4 13h9a6 6 0 0 1 6 6'],
  send:['M21 3L3 11l7 2 2 8z','M10 13l11-10']});
const pmState={data:null,current:null,group:null,gch:{},gthread:{id:null,ch:null,messages:[],more:false},thread:{id:null,messages:[],more:false},loading:false,failed:false,reply:null,menu:false,timer:null,draft:new Map(),busy:false,noteGone:false,flash:null};
const PM_SYNC_MS=2500,PM_GROUP_MS=5*60*1000;
const pmw=(k,vars)=>{let s=pmWords[typeof lang==='string'&&lang==='el'?'el':'en'][k];if(s===undefined)s=k;if(vars)for(const [a,b] of Object.entries(vars))s=s.split('{'+a+'}').join(String(b));return s;};
function pmStored(name){try{return localStorage.getItem('desmou.pm.'+name);}catch{return null;}}
function pmStore(name,value){try{localStorage.setItem('desmou.pm.'+name,value);}catch{}}
// ---- pure helpers (the contract test runs them without a page)
function pmUnreadTotal(data){return (data?.friends||[]).reduce((n,f)=>n+(f.blocked?0:f.unread||0),0)+(data?.groups||[]).reduce((n,g)=>n+(g.joined&&!g.out?g.unread||0:g.out?0:1),0);}
function pmSafetyGroups(s){return typeof s==='string'?s.trim().split(/\s+/).filter(Boolean):[];}
// The link is written as desmou://invite/…; links sent before D380 carry the earlier name (character codes), and still work.
const PM_LINK=new RegExp('^(?:desmou|'+String.fromCharCode(107,121,107,108,111,109,97)+')://invite/[A-Za-z0-9_-]{40,4000}$');
function pmLinkLooksRight(text){return typeof text==='string'&&PM_LINK.test(text.trim());}
function pmExcerpt(text,max=90){const s=String(text||'').replace(/\s+/g,' ').trim();return [...s].length>max?[...s].slice(0,max-1).join('')+'…':s;}
// The messages as rows: day dividers, and for each bubble whether it opens or closes a run of one author (a run is at most 5 minutes apart).
function pmPlan(messages,now=Date.now()){
  const rows=[];let day=null,prev=null;
  for(let i=0;i<messages.length;i++){
    const m=messages[i],k=typeof chatDayKey==='function'?chatDayKey(m.at):new Date(m.at).toDateString();
    if(k!==day){rows.push({type:'day',at:m.at,label:typeof chatDayLabel==='function'?chatDayLabel(m.at,now):new Date(m.at).toDateString()});day=k;prev=null;}
    const next=messages[i+1],joinsPrev=prev&&prev.mine===m.mine&&prev.author===m.author&&m.at-prev.at<=PM_GROUP_MS;
    const joinsNext=next&&next.mine===m.mine&&next.author===m.author&&next.at-m.at<=PM_GROUP_MS&&(typeof chatDayKey==='function'?chatDayKey(next.at)===k:true);
    rows.push({type:'msg',m,first:!joinsPrev,last:!joinsNext});prev=m;
  }
  return rows;
}
function pmFriend(id){return (pmState.data?.friends||[]).find(f=>f.id===id)||null;}
// ---- requests
async function pmCall(path,body){try{const r=await api(path,body||{});pmStore('used','1');return r;}catch(e){pmState.failed=true;throw e;}}
async function pmLoad(){
  if(pmState.loading)return;pmState.loading=true;
  try{pmState.data=await pmCall('/api/pm/state');pmState.failed=false;if(pmState.current&&!pmFriend(pmState.current))pmState.current=null;if(pmState.group&&!pmgGroup(pmState.group))pmState.group=null;}
  catch{pmState.failed=true;}
  pmState.loading=false;pmRedraw();
}
async function pmThread(id,quiet){
  try{const page=await pmCall('/api/pm/thread',{id,limit:100});if(pmState.current!==id)return;pmState.thread={id,messages:page.messages,more:page.more,loaded:true};
    const f=pmFriend(id);if(f&&f.unread){f.unread=0;}}catch{}
  pmRedraw(!quiet);
}
async function pmSync(){
  if(pmState.busy||(typeof document!=='undefined'&&document.hidden))return;pmState.busy=true;
  try{const r=await pmCall('/api/pm/sync');
    if(r.received||r.added.length||r.rejected){const before=pmUnreadTotal(pmState.data);pmState.data=await pmCall('/api/pm/state');
      if(pmState.current&&pmFriend(pmState.current)){await pmThread(pmState.current,true);}else if(pmState.group&&pmgGroup(pmState.group)){await pmgThread(true);}else pmRedraw();
      if(pmUnreadTotal(pmState.data)!==before||r.added.length)pmRedraw();}}
  catch{}
  pmState.busy=false;
}
function pmPoll(){
  const want=typeof chat!=='undefined'&&chat.mode==='pm';
  if(!pmState.timer&&(want||pmStored('used')==='1')){pmState.timer=setInterval(()=>{const on=chat.mode==='pm';if(!on&&pmTick%8)return;pmTick++;pmSync();},PM_SYNC_MS);}
}
let pmTick=0;
function pmNarrow(){return [...chatPanels].some(p=>p.isConnected&&p._chat&&p._chat.root.clientWidth>0&&p._chat.root.clientWidth<=700);}
function pmEnter(){chat.mode='pm';chat.side=!pmState.current&&pmNarrow();pmPoll();if(!pmState.data)pmLoad();else pmSync();chatDrawAll();if(typeof histNote==='function')histNote();} // S2a
function pmLeave(){chat.mode='public';chat.side=false;chatDrawAll();if(typeof histNote==='function')histNote();}
// Draws what changed in the private area only: the rail (its badge) always, the two private columns when they are showing.
function pmRedraw(scrollEnd=false){
  if(typeof chatPanels==='undefined')return;
  for(const p of [...chatPanels]){const v=p._chat;if(!p.isConnected||!v)continue;chatDrawRail(v);if(chat.mode==='pm')pmDraw(v,scrollEnd);}
}
function pmOpen(id){pmState.group=null;pmState.current=id;pmState.thread={id,messages:[],more:false,loaded:false};pmState.reply=null;pmState.menu=false;chat.side=false;pmRedraw(true);pmThread(id);if(typeof histNote==='function')histNote();} // S2a: a conversation is a place
// ---- the rail's button (called by chat.js)
function pmRailButton(){
  const b=chatBtn('chat-server pm','',pmw('button'),pmEnter);b.dataset.focus='rail-pm';b.dataset.pmRail='1';
  b.append(chatIcon('lock'));if(chat.mode==='pm')b.setAttribute('aria-current','true');
  const n=pmUnreadTotal(pmState.data);if(n>0){const badge=chatEl('span','pm-rail-badge',n>99?'99+':String(n));badge.setAttribute('aria-label',pmw('unreadN',{n}));b.append(badge);}
  return b;
}
// ---- the two columns
function pmBuild(v){
  const side=chatEl('div','pm-side'),main=chatEl('div','pm-main');
  side.setAttribute('role','navigation');side.setAttribute('aria-label',pmw('title'));main.setAttribute('role','region');main.setAttribute('aria-label',pmw('title'));
  // The skeleton of the main column stays; only its slots are refilled, so a message being typed keeps its focus when a reply arrives.
  const slots={head:chatEl('div','pm-slot'),tabs:chatEl('div','pm-slot'),note:chatEl('div','pm-slot'),warn:chatEl('div','pm-slot'),log:chatEl('div','pm-log'),empty:chatEl('div','pm-empty'),compose:chatEl('div','pm-compose-slot')};
  slots.log.setAttribute('role','log');slots.log.setAttribute('aria-live','polite');slots.log.tabIndex=0;
  main.append(slots.head,slots.tabs,slots.note,slots.warn,slots.log,slots.empty,slots.compose);
  v.root.insertBefore(side,v.side);v.root.insertBefore(main,v.side);
  v.pmSide=side;v.pmMain=main;v.pm=slots;v.pmFor=null;v.pmComposeKey='';
  pmPoll();if(pmStored('used')==='1'&&!pmState.data)pmLoad();
}
function pmDraw(v,scrollEnd=false){
  if(!v.pmSide)return;
  v.pmDrawn=true;v.root.classList.add('pm-mode');v.root.classList.toggle('side-open',chat.side);
  const key=typeof chatFocusKey==='function'?chatFocusKey(v.root):null;
  pmDrawSide(v.pmSide);pmDrawMain(v,scrollEnd);
  if(key&&typeof chatRestoreFocus==='function')chatRestoreFocus(v.root,key);
}
function pmAvatar(f,size){const a=chatEl('span','chat-avatar'+(size?' '+size:''),chatInitials(f.name));a.style.setProperty('--c',f.color);a.setAttribute('aria-hidden','true');if(f.unread)a.dataset.ring='1';return a;}
// Leaving the private mode empties what it drew, so the public columns are the only ones with a head, a log and a composer in the page.
function pmHide(v){
  if(!v.pmSide)return;v.pmDrawn=false;v.pmSide.replaceChildren();for(const e of Object.values(v.pm))e.replaceChildren();v.pmComposeKey='';v.pmFor=null;
}
function pmDrawSide(side){
  const d=pmState.data,head=chatEl('div','pm-side-head');
  head.append(chatEl('h2','pm-side-title',pmw('inbox')));
  const tools=chatEl('div','pm-side-tools');
  const inv=chatBtn('chat-icon-btn visible pm-tool','',pmw('invite'),pmInviteDialog);inv.dataset.focus='pm-invite';inv.dataset.pmInvite='1';inv.append(chatIcon('userplus'));
  const acc=chatBtn('chat-icon-btn visible pm-tool','',pmw('acceptLink'),pmAcceptDialog);acc.dataset.focus='pm-accept';acc.dataset.pmAccept='1';acc.append(chatIcon('link'));
  tools.append(inv,acc);
  if(typeof pmgCreateDialog==='function'){const grp=chatBtn('chat-icon-btn visible pm-tool','',pmw('groupNew'),pmgCreateDialog);grp.dataset.focus='pm-group-new';grp.dataset.pmGroupNew='1';grp.append(chatIcon('users'));tools.append(grp);}
  head.append(tools);
  const list=chatEl('div','pm-list');list.setAttribute('role','list');
  if(!d){list.append(chatEl('p','chat-side-empty',pmState.failed?pmw('error'):pmw('loading')));}
  else{
    for(const it of typeof pmgItems==='function'?pmgItems(d):d.friends.map(f=>({kind:'friend',item:f})))list.append(it.kind==='group'?pmgRow(it.item):pmRow(it.item));
    if(d.invites.length){const h=chatEl('div','pm-section',pmw('open')+' · '+d.invites.length);list.append(h);
      for(const i of d.invites){const r=chatBtn('pm-row pm-invite-row','',pmw('inviteTitle'),pmInviteDialog);r.dataset.focus='pm-inv-'+i.id;
        const ic=chatEl('span','pm-invite-icon');ic.append(chatIcon('link'));r.append(ic,chatEl('span','pm-row-body',pmw('inviteTitle')));list.append(r);}}
    if(!d.friends.length&&!d.invites.length&&!(d.groups||[]).length)list.append(chatEl('p','chat-side-empty',pmw('emptyBody')));
    const el=d.friends.some(f=>f.rehearsal);
    const rb=chatBtn('pm-rehearse','',null,()=>pmRehearse(!el));rb.dataset.focus='pm-rehearse';rb.dataset.pmRehearse=el?'on':'off';rb.append(chatEl('span','',el?pmw('stopRehearse'):pmw('rehearse')));list.append(rb);
    if(typeof pmgRehearse==='function'&&!(d.groups||[]).some(g=>g.rehearsal)){const gb=chatBtn('pm-rehearse','',null,pmgRehearse);gb.dataset.focus='pm-grehearse';gb.dataset.pmgRehearse='side';gb.append(chatEl('span','',pmw('rehearseGroup')));list.append(gb);}
  }
  side.replaceChildren(head,list);
}
function pmRow(f){
  const r=chatBtn('pm-row'+(pmState.current===f.id?' active':'')+(f.unread?' unread':''),'',f.name,()=>pmOpen(f.id));r.dataset.focus='pm-'+f.id;r.dataset.pmFriend=f.id;r.setAttribute('role','listitem');
  if(pmState.current===f.id)r.setAttribute('aria-current','true');
  const body=chatEl('span','pm-row-body'),top=chatEl('span','pm-row-top'),name=chatEl('span','pm-row-name',f.name);
  top.append(name);if(f.verified){const v=chatEl('span','pm-check','✔');v.title=pmw('verified');v.setAttribute('aria-label',pmw('verified'));top.append(v);}
  const when=f.last?chatEl('span','pm-row-when',typeof chatClock==='function'&&chatDayKey(f.last.at)===chatDayKey(Date.now())?chatClock(f.last.at):chatDayLabel(f.last.at)):null;
  if(when)top.append(when);
  const line=chatEl('span','pm-row-line');
  if(f.rehearsal)line.append(chatEl('span','pm-tag',pmw('rehearsalTag')));
  line.append(chatEl('span','pm-row-last',f.blocked?pmw('blocked'):f.last?(f.last.mine?pmw('you')+': ':'')+pmExcerpt(f.last.text,60):pmw('noMessages')));
  body.append(top,line);r.append(pmAvatar(f),body);
  if(f.unread)r.append(chatEl('span','pm-badge',f.unread>99?'99+':String(f.unread)));
  return r;
}
function pmDrawMain(v,scrollEnd){
  const f=pmFriend(pmState.current),d=pmState.data,sl=v.pm;
  sl.note.replaceChildren(...(!pmState.noteGone&&pmStored('note')!=='1'?[pmNote()]:[]));
  const g=pmState.group&&typeof pmgGroup==='function'?pmgGroup(pmState.group):null;
  if(pmState.group&&!g)pmState.group=null;
  if(g){pmgDrawMain(v,g,scrollEnd);return;}
  sl.tabs.replaceChildren();
  if(!f){
    const top=chatEl('div','pm-head');top.append(pmSideToggle(),chatEl('span','pm-head-title',pmw('title')));sl.head.replaceChildren(top);
    sl.warn.replaceChildren();sl.log.hidden=true;sl.compose.hidden=true;sl.empty.hidden=false;v.pmComposeKey='';v.pmFor=null;
    const lock=chatEl('div','pm-empty-lock');lock.append(chatIcon('lock'));
    const act=chatEl('div','pm-empty-actions');
    const a=chatBtn('pm-primary','',null,pmInviteDialog);a.append(chatEl('span','',pmw('invite')));a.dataset.focus='pm-e-invite';a.dataset.pmEmptyInvite='1';
    const b=chatBtn('pm-secondary','',null,pmAcceptDialog);b.append(chatEl('span','',pmw('acceptLink')));b.dataset.focus='pm-e-accept';
    act.append(a,b);
    if(typeof pmgCreateDialog==='function'){const c2=chatBtn('pm-secondary','',null,pmgCreateDialog);c2.append(chatEl('span','',pmw('groupNew')));c2.dataset.focus='pm-e-group';c2.dataset.pmEmptyGroup='1';act.append(c2);
      if(d&&!(d.groups||[]).some(x=>x.rehearsal)){const c3=chatBtn('pm-secondary','',null,pmgRehearse);c3.append(chatEl('span','',pmw('rehearseGroup')));c3.dataset.focus='pm-e-grehearse';c3.dataset.pmgRehearse='start';act.append(c3);}}
    if(d&&!d.friends.some(x=>x.rehearsal)){const c=chatBtn('pm-secondary','',null,()=>pmRehearse(true));c.append(chatEl('span','',pmw('rehearse')));c.dataset.focus='pm-e-rehearse';c.dataset.pmRehearse='start';act.append(c);}
    sl.empty.replaceChildren(lock,chatEl('h2','',pmw('emptyTitle')),chatEl('p','',pmw('emptyBody')),act);
    return;
  }
  sl.empty.hidden=true;sl.log.hidden=false;sl.compose.hidden=false;
  sl.head.replaceChildren(pmHead(f));
  const warn=[];
  if(f.changed){const w=chatEl('div','pm-warn');w.setAttribute('role','alert');w.append(chatEl('span','',pmw('changed',{n:f.name})));const b=chatBtn('pm-warn-btn',pmw('acceptKey'),null,()=>pmDo('/api/pm/trust',{id:f.id}));b.dataset.pmTrust='1';w.append(b);warn.push(w);}
  if(f.blocked)warn.push(chatEl('div','pm-warn pm-blocked',pmw('blocked')));
  sl.warn.replaceChildren(...warn);
  const log=sl.log,t=pmState.thread,wasFor=v.pmFor,top=log.scrollTop,near=log.scrollHeight-top-log.clientHeight<80;
  const rows=[chatEl('p','pm-lock-note',pmw('lockNote',{n:f.name}))];
  const mine=t.id===f.id;
  if(mine&&t.loaded&&!t.messages.length)rows.push(chatEl('p','pm-none',pmw('noMessages')));
  if(f.gaps)rows.push(chatEl('p','pm-gaps',pmw('gaps',{n:f.gaps})));
  for(const row of pmPlan(mine?t.messages:[]))rows.push(row.type==='day'?chatEl('div','pm-day',row.label):pmBubble(row,f));
  log.replaceChildren(...rows);v.pmFor=f.id;
  if(scrollEnd||wasFor!==f.id||near)log.scrollTop=log.scrollHeight;else log.scrollTop=top;
  const key=[f.id,pmState.reply?pmState.reply.id:'',f.blocked?1:0,typeof lang==='string'?lang:''].join('|');
  if(key!==v.pmComposeKey){sl.compose.replaceChildren(pmCompose({key:f.id,blocked:!!f.blocked,name:f.name,ph:pmw('type'),send:ta=>pmSend(f.id,ta)}));v.pmComposeKey=key;}
}
function pmNote(){
  const n=chatEl('div','pm-note');n.setAttribute('role','note');
  n.append(chatEl('span','pm-note-text',pmw('demo')));
  const more=chatBtn('pm-note-btn',pmw('demoMore'),null,()=>{if(pmState.current)pmRelayDialog(pmState.current);else pmInfoDialog();});more.dataset.pmRelay='1';
  const x=chatBtn('pm-note-btn',pmw('dismiss'),null,()=>{pmState.noteGone=true;pmStore('note','1');pmRedraw();});x.dataset.pmNoteDismiss='1';
  n.append(more,x);return n;
}
function pmSideToggle(){const b=chatBtn('chat-icon-btn visible chat-side-toggle','☰',pmw('back'),()=>{chat.side=!chat.side;pmRedraw();});b.dataset.focus='pm-side-toggle';return b;}
function pmHead(f){
  const h=chatEl('div','pm-head');
  const who=chatEl('div','pm-who');who.append(pmAvatar(f,'pm-av'));
  const text=chatEl('div','pm-who-text');text.append(chatEl('span','pm-who-name',f.name+' #'+f.tag));
  const sub=chatEl('span','pm-who-sub');const lock=chatEl('span','pm-lock-ic');lock.append(chatIcon('lock'));sub.append(lock,chatEl('span','',f.verified?pmw('lock')+' · '+pmw('verified'):pmw('lock')));text.append(sub);who.append(text);
  const tools=chatEl('div','pm-head-tools');
  const lk=chatBtn('chat-icon-btn visible pm-lock-btn'+(f.verified?' on':''),'',pmw('lock')+' · '+(f.verified?pmw('verified'):pmw('notVerified')),()=>pmVerifyDialog(f.id));lk.dataset.focus='pm-lock';lk.dataset.pmLock='1';lk.append(chatIcon(f.verified?'shieldcheck':'shield'));
  const menu=chatBtn('chat-icon-btn visible','⋯',pmw('menu'),()=>{pmState.menu=!pmState.menu;pmRedraw();});menu.dataset.focus='pm-menu';menu.dataset.pmMenu='1';menu.setAttribute('aria-expanded',pmState.menu?'true':'false');menu.setAttribute('aria-haspopup','true');
  tools.append(lk,menu);h.append(pmSideToggle(),who,tools);
  if(pmState.menu){
    const pop=chatEl('div','chat-menu pm-menu');pop.setAttribute('role','menu');
    const item=(label,key,fn)=>{const b=chatBtn('chat-menu-item','',null,()=>{pmState.menu=false;pmRedraw();fn();});b.setAttribute('role','menuitem');b.dataset.pmAction=key;b.append(chatEl('span','',label));return b;};
    pop.append(item(pmw('verify'),'verify',()=>pmVerifyDialog(f.id)),item(pmw('relayTitle'),'relay',()=>pmRelayDialog(f.id)),item(f.blocked?pmw('unblock'):pmw('block'),'block',()=>pmDo('/api/pm/block',{id:f.id,on:!f.blocked})),
      item(pmw('remove'),'remove',()=>{if(typeof confirm!=='function'||confirm(pmw('removeAsk')))pmDo('/api/pm/remove',{id:f.id}).then(()=>{pmState.current=null;pmRedraw();});}));
    pop.onkeydown=e=>{if(e.key==='Escape'){pmState.menu=false;pmRedraw();}};h.append(pop);
  }
  return h;
}
function pmBubble(row,f,hooks){
  const m=row.m,doLike=hooks&&hooks.like||(()=>pmLike(f.id,m)),wrap=chatEl('div','pm-msg '+(m.mine?'mine':'theirs')+(row.first?' first':'')+(row.last?' last':''));wrap.dataset.pmMsg=m.id;
  if(!m.mine&&row.last)wrap.append(pmAvatar({...f,unread:0},'pm-av-s'));else if(!m.mine)wrap.append(chatEl('span','pm-av-gap'));
  const col=chatEl('div','pm-col');
  if(row.label&&row.first){const who=chatEl('span','pm-author',row.label);who.style.setProperty('--c',f.color);col.append(who);}
  if(m.reply){const q=chatEl('div','pm-quote'+(m.reply.mine?' mine':''));q.append(chatEl('span','pm-quote-who',m.reply.mine?pmw('you'):(m.reply.name||f.name)),chatEl('span','pm-quote-text',m.reply.text));col.append(q);}
  const b=chatEl('div','pm-bubble',m.text);b.title=chatClock(m.at);
  b.ondblclick=doLike;
  if(m.like_me||m.like_them){const hh=hooks&&hooks.heart,h=chatEl('span','pm-heart',hh?'❤️'+(hh.n>1?' '+hh.n:''):(m.like_me&&m.like_them?'❤️❤️':'❤️'));h.title=hh?hh.title:m.like_me?pmw('liked'):pmw('like');b.classList.add('liked');b.append(h);}
  col.append(b);
  const tools=chatEl('div','pm-msg-tools');
  const like=chatBtn('chat-icon-btn pm-mini','',m.like_me?pmw('liked'):pmw('like'),doLike);like.append(chatIcon('heart'));like.setAttribute('aria-pressed',m.like_me?'true':'false');like.dataset.pmLike=m.id;
  const rep=chatBtn('chat-icon-btn pm-mini','',pmw('reply'),()=>{pmState.reply=m;pmRedraw();pmFocus();});rep.append(chatIcon('reply'));rep.dataset.pmReply=m.id;
  tools.append(like,rep);wrap.append(col,tools);
  return wrap;
}
function pmCompose(t){// t: {key (the draft), blocked, name, ph (the placeholder), send(ta)}: a conversation's composer and a group channel's are the same
  const box=chatEl('div','pm-compose');
  if(pmState.reply){const r=chatEl('div','pm-replybar');r.append(chatEl('span','pm-replybar-text',pmw('replying',{n:pmState.reply.mine?pmw('you'):(pmState.reply.name||t.name||'')})+': '+pmExcerpt(pmState.reply.text,80)),chatBtn('chat-icon-btn visible','✕',pmw('cancel'),()=>{pmState.reply=null;pmRedraw();}));box.append(r);}
  const row=chatEl('div','pm-compose-row'),ta=chatEl('textarea','pm-input');ta.rows=1;ta.placeholder=t.ph;ta.setAttribute('aria-label',t.ph);ta.maxLength=4000;ta.dataset.pmInput='1';ta.disabled=!!t.blocked;
  ta.value=pmState.draft.get(t.key)||'';
  const grow=()=>{ta.style.height='auto';ta.style.height=Math.min(ta.scrollHeight,140)+'px';};
  ta.addEventListener('input',()=>{pmState.draft.set(t.key,ta.value);grow();});
  ta.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();t.send(ta);}else if(e.key==='Escape'&&pmState.reply){pmState.reply=null;pmRedraw();pmFocus();}});
  const send=chatBtn('pm-send','',pmw('send'),()=>t.send(ta));send.append(chatIcon('send'));send.dataset.pmSend='1';send.disabled=!!t.blocked;
  row.append(ta,send);box.append(row);requestAnimationFrame(grow);
  return box;
}
function pmFocus(){requestAnimationFrame(()=>{for(const p of chatPanels){const e=p.querySelector('.pm-input');if(e&&p.isConnected){e.focus();return;}}});}
// ---- actions
async function pmDo(path,body){try{pmState.data=await pmCall(path,body);if(pmState.data&&pmState.data.friends&&pmState.current&&!pmFriend(pmState.current))pmState.current=null;}catch{}pmRedraw();return pmState.data;}
async function pmSend(id,ta){
  const text=ta.value;if(!text.trim()||ta.disabled)return;
  const body={to:id,text,...(pmState.reply?{reply:pmState.reply.id}:{})};ta.disabled=true;
  try{
    const r=await pmCall('/api/pm/send',body);
    pmState.draft.delete(id);pmState.reply=null;ta.value='';ta.style.height='auto';
    if(pmState.thread.id===id)pmState.thread.messages.push(r.message);
    pmState.data=await pmCall('/api/pm/state');
  }catch{ta.disabled=false;return;}
  ta.disabled=false;pmRedraw(true);pmFocus();
  await pmSync();
}
async function pmLike(id,m){
  try{const r=await pmCall('/api/pm/like',{to:id,msg:m.id,on:!m.like_me});const i=pmState.thread.messages.findIndex(x=>x.id===m.id);if(i>=0)pmState.thread.messages[i]=r.message;pmRedraw();}catch{}
}
async function pmRehearse(on){
  try{pmState.data=await pmCall('/api/pm/rehearsal',{on,lang:typeof lang==='string'&&lang==='el'?'el':'en'});if(on){const e=pmState.data.friends.find(f=>f.rehearsal);if(e){pmState.current=null;pmOpen(e.id);return;}}else if(pmState.current&&!pmFriend(pmState.current))pmState.current=null;}catch{}
  pmRedraw();
}
// ---- dialogs (the chat's own dialog frame)
function pmCopy(text,button){
  const done=()=>{const old=button.textContent;button.textContent=pmw('copied');setTimeout(()=>{button.textContent=old;},1500);};
  try{navigator.clipboard.writeText(text).then(done,()=>{});}catch{}
}
async function pmInviteDialog(){
  let data=pmState.data;
  try{if(!data||!data.invites.length)data=pmState.data=await pmCall('/api/pm/invite');}catch{return;}
  pmRedraw();
  chatDialog(pmw('inviteTitle'),(body,d)=>{
    body.append(chatEl('p','pm-help',pmw('inviteHelp')),chatEl('p','pm-help pm-local',pmw('inviteLocal')));
    const list=chatEl('div','pm-invites');
    const draw=()=>{list.replaceChildren();
      for(const i of pmState.data.invites){const row=chatEl('div','pm-invite-box');
        const input=chatEl('input','pm-link');input.type='text';input.readOnly=true;input.value=i.link;input.setAttribute('aria-label',pmw('inviteTitle'));input.dataset.pmLink='1';input.onfocus=()=>input.select();
        const copy=chatBtn('pm-secondary','',null,()=>pmCopy(i.link,copy));copy.append(chatEl('span','',pmw('copy')));copy.dataset.pmCopy='1';
        const rev=chatBtn('pm-secondary danger','',null,async()=>{try{pmState.data=await pmCall('/api/pm/revoke',{id:i.id});}catch{return;}if(!pmState.data.invites.length)d.close();else draw();pmRedraw();});rev.append(chatEl('span','',pmw('revoke')));
        row.append(input,copy,rev);list.append(row);}
      if(!pmState.data.invites.length)list.append(chatEl('p','pm-help',pmw('noInvites')));};
    draw();body.append(list);
    const more=chatBtn('pm-secondary','',null,async()=>{try{pmState.data=await pmCall('/api/pm/invite');}catch{return;}draw();pmRedraw();});more.append(chatEl('span','',pmw('newInvite')));more.dataset.pmNewInvite='1';
    body.append(chatDialogActions(more));
  });
}
function pmAcceptDialog(){
  chatDialog(pmw('acceptTitle'),(body,d)=>{
    body.append(chatEl('p','pm-help',pmw('acceptHelp')));
    const ta=chatEl('textarea','pm-link-in');ta.rows=3;ta.spellcheck=false;ta.setAttribute('aria-label',pmw('acceptField'));ta.dataset.pmLinkIn='1';
    const err=chatEl('p','pm-err');err.setAttribute('role','alert');
    const ok=chatBtn('pm-primary','',null,async()=>{
      err.textContent='';if(!pmLinkLooksRight(ta.value)){err.textContent=pmw('acceptBad');return;}
      try{const r=await pmCall('/api/pm/accept',{link:ta.value.trim()});pmState.data=r;d.close();pmOpen(r.id);}catch{err.textContent=pmw('acceptBad');}});
    ok.append(chatEl('span','',pmw('acceptDo')));ok.dataset.pmAcceptDo='1';
    body.append(chatField(pmw('acceptField'),ta),err,chatDialogActions(ok));ta.focus();
  });
}
function pmVerifyDialog(id){
  const f=pmFriend(id);if(!f)return;
  chatDialog(pmw('verifyTitle',{n:f.name}),(body,d)=>{
    body.append(chatEl('p','pm-help',pmw('verifyHelp',{n:f.name})));
    const grid=chatEl('div','pm-safety');grid.setAttribute('aria-label',pmw('verifyTitle',{n:f.name}));grid.dataset.pmSafety=f.safety;
    for(const g of pmSafetyGroups(f.safety))grid.append(chatEl('span','pm-safety-g',g));
    body.append(grid);
    const act=f.verified?chatBtn('pm-secondary','',null,async()=>{await pmDo('/api/pm/verify',{id,on:false});d.close();}):chatBtn('pm-primary','',null,async()=>{await pmDo('/api/pm/verify',{id,on:true});d.close();});
    act.append(chatEl('span','',f.verified?pmw('verifyUndo'):pmw('verifyDo')));act.dataset.pmVerifyDo=f.verified?'undo':'do';
    body.append(chatDialogActions(act));
  });
}
async function pmRelayDialog(id){
  let r;try{r=await pmCall('/api/pm/relay',{id});}catch{return;}
  chatDialog(pmw('relayTitle'),(body)=>{
    body.append(chatEl('p','pm-help',pmw('relayHelp')));
    if(!r.kept.length)body.append(chatEl('p','pm-help',pmw('relayNone')));
    for(const k of r.kept){const box=chatEl('div','pm-kept');box.dataset.pmKept=k.direction;
      box.append(chatEl('div','pm-kept-head',(k.direction==='out'?pmw('relayOut'):pmw('relayIn'))+' '+k.mailbox+' · '+pmw('relayBytes',{n:k.size})));
      const pre=chatEl('pre','pm-kept-env',k.envelope);box.append(pre);body.append(box);}
    body.append(chatEl('p','pm-help',pmw('relayNote')));
  });
}
function pmInfoDialog(){chatDialog(pmw('relayTitle'),(body)=>{body.append(chatEl('p','pm-help',pmw('relayHelp')),chatEl('p','pm-help',pmw('relayNote')));});}
