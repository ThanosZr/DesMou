'use strict';
// D377 (P4): private groups in the private area of the chat (web/pm.js), the front end of docs/DESMOU_CHAT_PRIVATE_DESIGN.md §10.
// A group is a place of its own: an invitation to accept, members, channels as tabs, messages that only its members hold the keys to, and keys that
// change when somebody leaves. Everything comes from /api/pm/group/* (desmou/api/pm_groups.py); the page keeps nothing but what it shows.
// Like the rest of the private area it says plainly that the relay is not connected: the groups run between copies of DesMou on this computer.
Object.assign(pmWords.en,{
  groupNew:'New group',groupNewTitle:'New group',groupName:'Group name',groupPick:'Members',groupCreate:'Create group',
  groupHelp:'Only the members can read what is written here. Each member holds a key of their own, and the keys change when somebody leaves or is removed.',
  groupNoFriends:'A group is made of friends. Invite a friend first, or rehearse a group with Despina and Ermioni.',groupTag:'group',groupSub:'{n} members',
  groupLockNote:'Messages in this group are end-to-end encrypted: only its {n} members can read them. New keys are made when somebody leaves.',
  groupInvite:'You are invited to “{g}”',groupInviteBy:'Invitation from {n}',groupInviteBody:'Joining gives you the keys to read what is written from the moment you were added, and nothing before it. Nobody can read your messages until you join.',
  groupJoin:'Join',groupDecline:'Decline',members:'Members',admin:'admin',addMember:'Add a member',addMemberNone:'Every friend of yours is in this group already.',removeMember:'Remove',makeAdmin:'Make admin',
  removeMemberAsk:'Remove {n} from the group? New keys are made, so they cannot read what is written after.',leave:'Leave group',leaveAsk:'Leave this group? You will not be able to read what is written after you leave.',
  leaveLast:'You are the only admin: make somebody else an admin before you leave.',rename:'Rename group',newChannel:'New channel',channelName:'Channel name',nameField:'Name',save:'Save',
  groupOut:'You are no longer in this group. What you already had stays on this computer until you delete it.',groupForget:'Delete group from this computer',groupForgetAsk:'Delete this group and its messages from this computer?',
  groupRekey:'The removal is waiting for new keys: the first remaining admin makes them when they are online. Until then, the old keys are still in use.',
  inChannel:'Message #{c}',groupLimit:'A group holds at most {n} members.',rehearseGroup:'Rehearse a group with Despina and Ermioni',
  chooserTitle:'Create',chooserCategory:'A public category in the chat',chooserCategoryHint:'Visible to everybody who uses this chat.',chooserGroup:'A private group',chooserGroupHint:'End to end: only its members can read it.',
  groupEmptyChannel:'No messages in this channel yet.',likedBy:'Liked by {n}'});
Object.assign(pmWords.el,{
  groupNew:'Νέα ομάδα',groupNewTitle:'Νέα ομάδα',groupName:'Όνομα ομάδας',groupPick:'Μέλη',groupCreate:'Δημιουργία ομάδας',
  groupHelp:'Μόνο τα μέλη μπορούν να διαβάσουν ό,τι γράφεται εδώ. Κάθε μέλος έχει δικό του κλειδί, και τα κλειδιά αλλάζουν όταν κάποιος φεύγει ή αφαιρείται.',
  groupNoFriends:'Μια ομάδα φτιάχνεται από φίλους. Κάλεσε πρώτα έναν φίλο ή κάνε πρόβα ομάδας με τη Δέσποινα και την Ερμιόνη.',groupTag:'ομάδα',groupSub:'{n} μέλη',
  groupLockNote:'Τα μηνύματα αυτής της ομάδας είναι κρυπτογραφημένα από άκρο σε άκρο: μόνο τα {n} μέλη της μπορούν να τα διαβάσουν. Όταν κάποιος φεύγει, φτιάχνονται νέα κλειδιά.',
  groupInvite:'Σε προσκαλούν στην ομάδα «{g}»',groupInviteBy:'Πρόσκληση από τον/την {n}',groupInviteBody:'Η συμμετοχή σου δίνει τα κλειδιά για να διαβάζεις ό,τι γράφεται από τη στιγμή που προστέθηκες, και τίποτα πριν. Κανείς δεν μπορεί να διαβάσει τα μηνύματά σου ώσπου να συμμετάσχεις.',
  groupJoin:'Συμμετοχή',groupDecline:'Απόρριψη',members:'Μέλη',admin:'διαχειριστής',addMember:'Πρόσθεση μέλους',addMemberNone:'Όλοι οι φίλοι σου είναι ήδη σε αυτή την ομάδα.',removeMember:'Αφαίρεση',makeAdmin:'Να γίνει διαχειριστής',
  removeMemberAsk:'Να αφαιρεθεί ο/η {n} από την ομάδα; Φτιάχνονται νέα κλειδιά, οπότε δεν θα διαβάζει ό,τι γράφεται μετά.',leave:'Αποχώρηση από την ομάδα',leaveAsk:'Να αποχωρήσεις από αυτή την ομάδα; Δεν θα μπορείς να διαβάσεις ό,τι γράφεται μετά την αποχώρησή σου.',
  leaveLast:'Είσαι ο μόνος διαχειριστής: κάνε πρώτα κάποιον άλλον διαχειριστή και μετά φύγε.',rename:'Μετονομασία ομάδας',newChannel:'Νέο κανάλι',channelName:'Όνομα καναλιού',nameField:'Όνομα',save:'Αποθήκευση',
  groupOut:'Δεν είσαι πια σε αυτή την ομάδα. Ό,τι είχες μένει σε αυτόν τον υπολογιστή ώσπου να το διαγράψεις.',groupForget:'Διαγραφή ομάδας από αυτόν τον υπολογιστή',groupForgetAsk:'Να διαγραφεί αυτή η ομάδα και τα μηνύματά της από αυτόν τον υπολογιστή;',
  groupRekey:'Η αφαίρεση περιμένει νέα κλειδιά: τα φτιάχνει ο πρώτος διαχειριστής που μένει, όταν συνδεθεί. Ως τότε χρησιμοποιούνται ακόμη τα παλιά.',
  inChannel:'Μήνυμα στο #{c}',groupLimit:'Μια ομάδα χωράει το πολύ {n} μέλη.',rehearseGroup:'Πρόβα ομάδας με τη Δέσποινα και την Ερμιόνη',
  chooserTitle:'Δημιουργία',chooserCategory:'Μια δημόσια κατηγορία στο chat',chooserCategoryHint:'Την βλέπει όποιος χρησιμοποιεί αυτό το chat.',chooserGroup:'Μια ιδιωτική ομάδα',chooserGroupHint:'Από άκρο σε άκρο: μόνο τα μέλη της τη διαβάζουν.',
  groupEmptyChannel:'Δεν υπάρχουν μηνύματα σε αυτό το κανάλι ακόμη.',likedBy:'Του άρεσε σε {n}'});
if(typeof CHAT_ICONS!=='undefined')Object.assign(CHAT_ICONS,{
  users:['M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7z','M2.5 20c0-3.2 2.9-5.5 6.5-5.5s6.5 2.3 6.5 5.5','M16 4.5a3.3 3.3 0 0 1 0 6.3','M18 14.8c2 .6 3.5 2.2 3.5 5.2'],
  hash:['M5 9h14','M5 15h14','M10 4L8 20','M16 4l-2 16'],
  plus:['M12 5v14','M5 12h14']});
// ---- pure helpers (the contract test runs them without a page)
function pmgGroup(id){return (pmState.data?.groups||[]).find(g=>g.id===id)||null;}
// The friends and the groups as one list, the most recently active first (the inbox of a messenger).
function pmgItems(data){
  const items=[];
  for(const f of data?.friends||[])items.push({kind:'friend',item:f,at:f.last?f.last.at:f.added||0});
  for(const g of data?.groups||[])items.push({kind:'group',item:g,at:g.last?g.last.at:g.at||0});
  return items.sort((a,b)=>b.at-a.at||(a.item.name<b.item.name?-1:a.item.name>b.item.name?1:0));
}
function pmgChannel(g){return g.channels.find(c=>c.id===pmState.gch[g.id])||g.channels[0]||null;}
// A group message in the shape the bubble of a conversation draws (the heart: mine, or somebody else's).
function pmgMessage(m){return {...m,like_them:m.likes-(m.like_me?1:0)>0};}
function pmgPending(data){return (data?.groups||[]).filter(g=>!g.joined&&!g.out).length;}
// ---- opening, reading
function pmgOpen(id){
  pmState.group=id;pmState.current=null;pmState.reply=null;pmState.menu=false;chat.side=false;
  pmState.gthread={id,ch:null,messages:[],more:false,loaded:false};pmRedraw(true);pmgThread();
  if(typeof histNote==='function')histNote(); // S2a: a group is a place
}
async function pmgThread(quiet){
  const g=pmgGroup(pmState.group);if(!g||!g.joined&&!g.out)return;
  const ch=pmgChannel(g);if(!ch)return;
  try{
    const page=await pmCall('/api/pm/group/thread',{id:g.id,ch:ch.id,limit:100});
    const now=pmgGroup(pmState.group);if(!now||now.id!==g.id||pmgChannel(now).id!==ch.id)return;
    pmState.gthread={id:g.id,ch:ch.id,messages:page.messages.map(pmgMessage),more:page.more,loaded:true};
    ch.unread=0;g.unread=g.channels.reduce((n,c)=>n+c.unread,0);
  }catch{}
  pmRedraw(!quiet);
}
function pmgPick(g,ch){pmState.gch[g.id]=ch.id;pmState.reply=null;pmState.gthread={id:g.id,ch:ch.id,messages:[],more:false,loaded:false};pmRedraw(true);pmgThread();}
// ---- the inbox row
function pmgAvatar(g,size){const a=chatEl('span','chat-avatar pm-group-av'+(size?' '+size:''),chatInitials(g.name));a.style.setProperty('--c',g.color);a.setAttribute('aria-hidden','true');if(g.unread)a.dataset.ring='1';return a;}
function pmgRow(g){
  const r=chatBtn('pm-row'+(pmState.group===g.id?' active':'')+(g.unread||!g.joined&&!g.out?' unread':''),'',g.name,()=>pmgOpen(g.id));
  r.dataset.focus='pmg-'+g.id;r.dataset.pmgGroup=g.id;r.setAttribute('role','listitem');if(pmState.group===g.id)r.setAttribute('aria-current','true');
  const body=chatEl('span','pm-row-body'),top=chatEl('span','pm-row-top');top.append(chatEl('span','pm-row-name',g.name));
  if(g.last)top.append(chatEl('span','pm-row-when',chatDayKey(g.last.at)===chatDayKey(Date.now())?chatClock(g.last.at):chatDayLabel(g.last.at)));
  const line=chatEl('span','pm-row-line');line.append(chatEl('span','pm-tag',g.rehearsal?pmw('rehearsalTag'):pmw('groupTag')));
  const text=!g.joined&&!g.out?pmw('groupInviteBy',{n:g.by}):g.out?pmw('groupOut'):g.last?(g.last.mine?pmw('you'):g.last.name)+': '+pmExcerpt(g.last.text,50):pmw('noMessages');
  line.append(chatEl('span','pm-row-last',text));body.append(top,line);r.append(pmgAvatar(g),body);
  const n=!g.joined&&!g.out?1:g.unread;if(n)r.append(chatEl('span','pm-badge',n>99?'99+':String(n)));
  return r;
}
// ---- the group in the main column
function pmgDrawMain(v,g,scrollEnd){
  const sl=v.pm;sl.empty.hidden=true;
  if(!g.joined&&!g.out){pmgDrawInvite(v,g);return;}
  sl.empty.replaceChildren();
  sl.head.replaceChildren(pmgHead(g));sl.log.hidden=false;
  const ch=pmgChannel(g);
  sl.tabs.replaceChildren(pmgTabs(g,ch));
  const warn=[];
  if(g.rekey){const w=chatEl('div','pm-warn');w.setAttribute('role','status');w.append(chatEl('span','',pmw('groupRekey')));warn.push(w);}
  if(g.out){const w=chatEl('div','pm-warn pm-blocked');w.setAttribute('role','status');w.append(chatEl('span','',pmw('groupOut')));
    const b=chatBtn('pm-warn-btn',pmw('groupForget'),null,()=>{if(typeof confirm!=='function'||confirm(pmw('groupForgetAsk')))pmgForget(g);});b.dataset.pmgForget='1';w.append(b);warn.push(w);}
  sl.warn.replaceChildren(...warn);
  const log=sl.log,t=pmState.gthread,wasFor=v.pmFor,top=log.scrollTop,near=log.scrollHeight-top-log.clientHeight<80;
  const rows=[chatEl('p','pm-lock-note',pmw('groupLockNote',{n:g.members.length}))];
  const mine=ch&&t.id===g.id&&t.ch===ch.id;
  if(mine&&t.loaded&&!t.messages.length)rows.push(chatEl('p','pm-none',pmw('groupEmptyChannel')));
  for(const row of pmPlan(mine?t.messages:[]))rows.push(row.type==='day'?chatEl('div','pm-day',row.label):pmgBubble(row,g));
  log.replaceChildren(...rows);v.pmFor=g.id+'|'+(ch?ch.id:'');
  if(scrollEnd||wasFor!==v.pmFor||near)log.scrollTop=log.scrollHeight;else log.scrollTop=top;
  sl.compose.hidden=!!g.out;
  const key=['g',g.id,ch?ch.id:'',pmState.reply?pmState.reply.id:'',g.out?1:0,typeof lang==='string'?lang:''].join('|');
  if(key!==v.pmComposeKey){sl.compose.replaceChildren(g.out||!ch?chatEl('span'):pmCompose({key:g.id+'|'+ch.id,blocked:false,ph:pmw('inChannel',{c:ch.name}),send:ta=>pmgSend(g,ch,ta)}));v.pmComposeKey=key;}
}
function pmgDrawInvite(v,g){
  const sl=v.pm;sl.head.replaceChildren(pmgHead(g));sl.tabs.replaceChildren();sl.warn.replaceChildren();sl.log.replaceChildren();sl.log.hidden=true;sl.compose.replaceChildren();sl.compose.hidden=true;v.pmComposeKey='';v.pmFor=null;
  const card=chatEl('div','pm-group-card');card.dataset.pmgInvite=g.id;
  const ic=chatEl('div','pm-empty-lock');ic.append(chatIcon('users'));
  const names=chatEl('div','pm-chips');for(const m of g.members){const c=chatEl('span','pm-chip',m.name);names.append(c);}
  const act=chatEl('div','pm-empty-actions');
  const yes=chatBtn('pm-primary','',null,()=>pmgAnswer(g,'accept'));yes.append(chatEl('span','',pmw('groupJoin')));yes.dataset.pmgAccept='1';yes.dataset.focus='pmg-accept';
  const no=chatBtn('pm-secondary','',null,()=>pmgAnswer(g,'decline'));no.append(chatEl('span','',pmw('groupDecline')));no.dataset.pmgDecline='1';no.dataset.focus='pmg-decline';
  act.append(yes,no);card.append(ic,chatEl('h2','',pmw('groupInvite',{g:g.name})),chatEl('p','pm-help',pmw('groupInviteBy',{n:g.by})),names,chatEl('p','',pmw('groupInviteBody')),act);
  sl.empty.replaceChildren(card);sl.empty.hidden=false;
}
function pmgTabs(g,ch){
  const bar=chatEl('div','pm-tabs');bar.setAttribute('role','tablist');bar.setAttribute('aria-label',pmw('members'));
  for(const c of g.channels){
    const t=chatBtn('pm-tab'+(ch&&c.id===ch.id?' active':''),'',c.name,()=>pmgPick(g,c));t.setAttribute('role','tab');t.setAttribute('aria-selected',ch&&c.id===ch.id?'true':'false');
    t.dataset.pmgChannel=c.id;t.dataset.focus='pmg-ch-'+c.id;t.append(chatIcon('hash'),chatEl('span','',c.name));
    if(c.unread&&!(ch&&c.id===ch.id))t.append(chatEl('span','pm-badge',c.unread>99?'99+':String(c.unread)));bar.append(t);
  }
  if(g.admin&&!g.out&&g.channels.length<(pmState.data?.limits?.channels||20)){const add=chatBtn('pm-tab pm-tab-add','',pmw('newChannel'),()=>pmgNameDialog(pmw('newChannel'),pmw('channelName'),'',name=>pmgDo('/api/pm/group/channel',{id:g.id,name})));
    add.dataset.pmgChannelAdd='1';add.dataset.focus='pmg-ch-add';add.append(chatIcon('plus'));bar.append(add);}
  return bar;
}
function pmgHead(g){
  const h=chatEl('div','pm-head');
  const who=chatEl('div','pm-who');who.append(pmgAvatar({...g,unread:0},'pm-av'));
  const text=chatEl('div','pm-who-text');text.append(chatEl('span','pm-who-name',g.name));
  const sub=chatEl('span','pm-who-sub');const lock=chatEl('span','pm-lock-ic');lock.append(chatIcon('lock'));sub.append(lock,chatEl('span','',pmw('groupSub',{n:g.members.length})+' · '+pmw('lock')));text.append(sub);who.append(text);
  const tools=chatEl('div','pm-head-tools');
  if(g.joined||g.out){
    const mem=chatBtn('chat-icon-btn visible',' ',pmw('members'),()=>pmgMembersDialog(g.id));mem.dataset.pmgMembers='1';mem.dataset.focus='pmg-members';mem.append(chatIcon('users'));
    const menu=chatBtn('chat-icon-btn visible','⋯',pmw('menu'),()=>{pmState.menu=!pmState.menu;pmRedraw();});menu.dataset.focus='pm-menu';menu.dataset.pmMenu='1';menu.setAttribute('aria-expanded',pmState.menu?'true':'false');menu.setAttribute('aria-haspopup','menu');
    tools.append(mem,menu);
  }
  h.append(pmSideToggle(),who,tools);
  if(pmState.menu&&(g.joined||g.out)){
    const pop=chatEl('div','chat-menu pm-menu');pop.setAttribute('role','menu');
    const item=(label,key,fn)=>{const b=chatBtn('chat-menu-item','',null,()=>{pmState.menu=false;pmRedraw();fn();});b.setAttribute('role','menuitem');b.dataset.pmAction=key;b.append(chatEl('span','',label));return b;};
    pop.append(item(pmw('members'),'members',()=>pmgMembersDialog(g.id)));
    if(g.admin&&!g.out)pop.append(item(pmw('addMember'),'add',()=>pmgAddDialog(g.id)),item(pmw('rename'),'rename',()=>pmgNameDialog(pmw('rename'),pmw('nameField'),g.name,name=>pmgDo('/api/pm/group/rename',{id:g.id,name}))),
      item(pmw('newChannel'),'channel',()=>pmgNameDialog(pmw('newChannel'),pmw('channelName'),'',name=>pmgDo('/api/pm/group/channel',{id:g.id,name}))));
    if(g.out)pop.append(item(pmw('groupForget'),'forget',()=>{if(typeof confirm!=='function'||confirm(pmw('groupForgetAsk')))pmgForget(g);}));
    else pop.append(item(pmw('leave'),'leave',()=>pmgLeave(g)));
    pop.onkeydown=e=>{if(e.key==='Escape'){pmState.menu=false;pmRedraw();}};h.append(pop);
  }
  return h;
}
// A message of the group: the bubble of a conversation with the author's name on the first of a run.
function pmgBubble(row,g){
  const m=row.m,f={name:m.name,color:m.color,unread:0};
  return pmBubble({...row,label:m.mine?null:m.name},f,{like:()=>pmgLike(g,m),heart:m.likes>0?{n:m.likes,title:pmw('likedBy',{n:m.likers.length?m.likers.join(', '):m.likes})}:null});
}
// ---- actions
async function pmgDo(path,body){const r=await pmDo(path,body);if(pmState.group&&!pmgGroup(pmState.group)){pmState.group=null;pmRedraw();}else pmgThread(true);return r;}
function pmgLeave(g){
  // the only admin cannot leave a group that has others in it: the page says so before the server has to refuse
  if(g.admin&&g.members.filter(m=>m.admin).length===1&&g.members.length>1){chatDialog(pmw('leave'),body=>{const p=chatEl('p','pm-help',pmw('leaveLast'));p.dataset.pmgLeaveLast='1';body.append(p);});return;}
  if(typeof confirm!=='function'||confirm(pmw('leaveAsk')))pmgDo('/api/pm/group/leave',{id:g.id});
}
async function pmgAnswer(g,what){
  try{pmState.data=await pmCall('/api/pm/group/'+what,{id:g.id});}catch{return;}
  if(what==='decline'||!pmgGroup(g.id)){pmState.group=null;pmRedraw();}else{pmgOpen(g.id);await pmSync();}
}
async function pmgForget(g){await pmgDo('/api/pm/group/forget',{id:g.id});}
async function pmgSend(g,ch,ta){
  const text=ta.value;if(!text.trim()||ta.disabled)return;
  const body={id:g.id,ch:ch.id,text,...(pmState.reply?{reply:pmState.reply.id}:{})};ta.disabled=true;const key=g.id+'|'+ch.id;
  try{
    const r=await pmCall('/api/pm/group/send',body);
    pmState.draft.delete(key);pmState.reply=null;ta.value='';ta.style.height='auto';
    if(pmState.gthread.id===g.id&&pmState.gthread.ch===ch.id)pmState.gthread.messages.push(pmgMessage(r.message));
    pmState.data=await pmCall('/api/pm/state');
  }catch{ta.disabled=false;return;}
  ta.disabled=false;pmRedraw(true);pmFocus();
  await pmSync();
}
async function pmgLike(g,m){
  try{const r=await pmCall('/api/pm/group/like',{id:g.id,msg:m.id,on:!m.like_me});const i=pmState.gthread.messages.findIndex(x=>x.id===m.id);if(i>=0)pmState.gthread.messages[i]=pmgMessage(r.message);pmRedraw();}catch{}
}
async function pmgRehearse(){
  try{pmState.data=await pmCall('/api/pm/group/rehearsal',{lang:typeof lang==='string'&&lang==='el'?'el':'en'});}catch{return;}
  const g=pmState.data.groups.find(x=>x.rehearsal);if(g){pmgOpen(g.id);return;}
  pmRedraw();
}
// ---- dialogs
function pmgNameDialog(title,label,initial,done){
  chatDialog(title,(body,d)=>{
    const input=chatEl('input','pm-name-in');input.type='text';input.maxLength=60;input.value=initial;input.setAttribute('aria-label',label);input.dataset.pmgNameIn='1';
    const save=chatBtn('pm-primary','',null,()=>{const name=input.value.trim();if(!name)return;d.close();done(name);});save.append(chatEl('span','',pmw('save')));save.dataset.pmgNameSave='1';
    input.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.isComposing){e.preventDefault();save.click();}});
    body.append(chatField(label,input),chatDialogActions(save));input.focus();input.select();
  });
}
async function pmgCreateDialog(){
  if(!pmState.data){try{pmState.data=await pmCall('/api/pm/state');}catch{return;}}
  const d0=pmState.data,friends=(d0?.friends||[]).filter(f=>!f.blocked);
  chatDialog(pmw('groupNewTitle'),(body,d)=>{
    body.append(chatEl('p','pm-help',pmw('groupHelp')));
    const name=chatEl('input','pm-name-in');name.type='text';name.maxLength=60;name.setAttribute('aria-label',pmw('groupName'));name.dataset.pmgName='1';
    body.append(chatField(pmw('groupName'),name));
    const list=chatEl('div','pm-pick');list.setAttribute('role','group');list.setAttribute('aria-label',pmw('groupPick'));
    const chosen=new Set();
    for(const f of friends){const row=chatEl('label','pm-pick-row');const box=chatEl('input','');box.type='checkbox';box.dataset.pmgPick=f.id;
      box.addEventListener('change',()=>{if(box.checked)chosen.add(f.id);else chosen.delete(f.id);go.disabled=!(name.value.trim()&&chosen.size);});
      const av=pmAvatar({...f,unread:0},'pm-av-s');row.append(box,av,chatEl('span','pm-pick-name',f.name));list.append(row);}
    if(!friends.length)list.append(chatEl('p','pm-help',pmw('groupNoFriends')));
    body.append(list,chatEl('p','pm-help',pmw('groupLimit',{n:d0?.limits?.members||16})));
    const go=chatBtn('pm-primary','',null,async()=>{
      const n=name.value.trim();if(!n||!chosen.size)return;go.disabled=true;
      try{const r=await pmCall('/api/pm/group/create',{name:n,members:[...chosen]});pmState.data=r;d.close();pmgOpen(r.id);}catch{go.disabled=false;}});
    go.append(chatEl('span','',pmw('groupCreate')));go.dataset.pmgCreate='1';go.disabled=true;
    name.addEventListener('input',()=>{go.disabled=!(name.value.trim()&&chosen.size);});
    body.append(chatDialogActions(go));name.focus();
  });
}
function pmgMembersDialog(id){
  const g=pmgGroup(id);if(!g)return;
  chatDialog(pmw('members')+' · '+g.name,(body,d)=>{
    const list=chatEl('div','pm-members');list.setAttribute('role','list');
    for(const m of g.members){
      const row=chatEl('div','pm-member');row.setAttribute('role','listitem');row.dataset.pmgMember=m.id;
      row.append(pmAvatar({name:m.name,color:m.color,unread:0},'pm-av-s'),chatEl('span','pm-member-name',m.name+(m.me?' · '+pmw('you'):'')));
      if(m.admin)row.append(chatEl('span','pm-tag',pmw('admin')));
      if(g.admin&&!g.out&&!m.me){
        if(!m.admin){const b=chatBtn('pm-secondary','',null,async()=>{d.close();await pmgDo('/api/pm/group/admin',{id:g.id,member:m.id});});b.append(chatEl('span','',pmw('makeAdmin')));b.dataset.pmgMakeAdmin=m.id;row.append(b);}
        const rm=chatBtn('pm-secondary danger','',null,async()=>{if(typeof confirm==='function'&&!confirm(pmw('removeMemberAsk',{n:m.name})))return;d.close();await pmgDo('/api/pm/group/remove',{id:g.id,member:m.id});});
        rm.append(chatEl('span','',pmw('removeMember')));rm.dataset.pmgRemove=m.id;row.append(rm);}
      list.append(row);
    }
    body.append(list);
    if(g.admin&&!g.out){const add=chatBtn('pm-secondary','',null,()=>{d.close();pmgAddDialog(g.id);});add.append(chatEl('span','',pmw('addMember')));add.dataset.pmgAdd='1';body.append(chatDialogActions(add));}
  });
}
function pmgAddDialog(id){
  const g=pmgGroup(id);if(!g)return;
  const inside=new Set(g.members.map(m=>m.id)),friends=(pmState.data?.friends||[]).filter(f=>!f.blocked&&!inside.has(f.id));
  chatDialog(pmw('addMember'),(body,d)=>{
    if(!friends.length)body.append(chatEl('p','pm-help',pmw('addMemberNone')));
    for(const f of friends){const b=chatBtn('pm-row','',f.name,async()=>{d.close();await pmgDo('/api/pm/group/add',{id:g.id,friend:f.id});});b.dataset.pmgAddFriend=f.id;
      b.append(pmAvatar({...f,unread:0}),chatEl('span','pm-row-body',f.name));body.append(b);}
  });
}
// The rail's «+»: a public category as before, or a private group.
function pmgChooser(){
  chatDialog(pmw('chooserTitle'),(body,d)=>{
    const opt=(label,hint,fn,key)=>{const b=chatBtn('pm-choice','',null,()=>{d.close();fn();});b.dataset.pmgChoose=key;b.append(chatEl('strong','',label),chatEl('span','',hint));return b;};
    body.append(opt(pmw('chooserCategory'),pmw('chooserCategoryHint'),()=>chatCategoryDialog(null),'category'),opt(pmw('chooserGroup'),pmw('chooserGroupHint'),()=>{chat.mode!=='pm'?pmEnter():0;pmgCreateDialog();},'group'));
  });
}
