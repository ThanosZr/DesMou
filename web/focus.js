// Full keeps its docks alive while the selected layout uses one reading surface.
const dmFocus = (() => {
  'use strict';
  const t=(el,en)=>lang==='el'?el:en;
  const $id=id=>document.getElementById(id);
  const el=(tag,cls='',text='')=>{
    const a=document.createElement(tag); if(cls)a.className=cls;
    if(text!==undefined)a.textContent=text; return a;
  };
  const box=(...items)=>{const a=el('div','fq-row');a.append(...items);return a;};
  const note=text=>el('p','fq-note',text);
  const title=text=>el('h2','',text);
  const names={
    student:['Φοιτητής','Student'],solver:['Λύτες ΣΗΜΜΥ','ECE solvers'],review:['Αξιολόγηση','Review'],
    community:['Κοινότητα','Community'],full:['Πλήρης εφαρμογή','Full workspace'],custom:['Δική μου διάταξη','Custom layout'],
    papers:['Θέματα και λύσεις','Papers and solutions'],mine:['Οι υποβολές μου','My submissions'],
    reviews:['Προς αξιολόγηση','For review'],updates:['Ενημερώσεις','Updates'],courses:['Μαθήματα','Courses'],
    docs:['Έγγραφα','Documents'],planner:['Πρόγραμμα','Planner'],forum:['Forum','Forum'],campus:['Κοινότητες','Communities'],
    chat:['Συζητήσεις','Chats'],feed:['Νέα','Feed'],inbox:['Εισερχόμενα','Inbox'],navigator:['Navigator','Navigator'],
    organize:['Οργάνωση','Organize'],help:['Βοήθεια','Help'],github:['GitHub','GitHub'],
    settings:['Διαμόρφωση','Layout'],exit:['Έξοδος','Exit']
  };
  const name=k=>t(...names[k]);
  const icons={
    papers:'M3 5h7l2 2 2-2h7v14h-7l-2 2-2-2H3z M12 7v14',
    mine:'M5 5h7 M5 5v15h14v-7 M10 15l3-1 8-8-3-3-8 8z',
    reviews:'M4 13l5 5L21 5 M4 5h5 M15 19h6',
    updates:'M20 6v5h-5 M4 18v-5h5 M20 11a8 8 0 0 0-15-3 M4 13a8 8 0 0 0 15 3',
    settings:'M3 7h6m4 0h8M3 17h10m4 0h4 M9 4h4v6H9z M13 14h4v6h-4z',
    github:'M6 3a3 3 0 1 1 0 6 3 3 0 1 1 0-6 M6 15a3 3 0 1 1 0 6 3 3 0 1 1 0-6 M6 9v6 M9 16c9 0 9-5 9-7 M18 3a3 3 0 1 1 0 6 3 3 0 1 1 0-6',
    exit:'M10 4H4v16h6 M10 12h11m-5-5 5 5-5 5', full:'M3 4h18v16H3z M10 4v16 M10 11h11',
    dot:'M5 5h14v14H5z M9 10h6 M9 14h4'
  };
  function icon(id){
    const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
    svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');
    const p=document.createElementNS(svg.namespaceURI,'path');p.setAttribute('d',icons[id]||icons.dot);svg.append(p);return svg;
  }
  let state,root,side,view,alert,entry,mode='papers',current,filter='',only='all',pageUrl,
      onLeave=null,epoch=0,writing=false,returnTo=null,courseList,editor,hasBooted=false;
  const positions=new Map();
  let recent=[];
  function shortcuts(){
    const area=side.querySelector('.fq-shortcuts');
    if(!area)return;
    area.replaceChildren();
    const group=(heading,ids)=>{
      if(!ids.length)return;
      area.append(el('div','fq-caption',heading));
      for(const id of ids){
        const row=state.rows.find(r=>r.id===id);
        if(!row)continue;
        const a=btn(row.title,()=>{filter='';only='all';return backTo(row);},'fq-shortcut');
        a.title=row.title+' · '+when(row);
        a.append(el('span','',row.id));
        if(id===current&&mode==='papers')a.setAttribute('aria-current','location');
        area.append(a);
      }
    };
    const now=mode==='papers'&&current?[current]:[];
    group(t('Τώρα','Now'),now);
    group(t('Καρφιτσωμένα','Pinned'),state.pins.filter(k=>!now.includes(k)));
    group(t('Πρόσφατα','Recent'),recent.filter(k=>!state.pins.includes(k)&&!now.includes(k)).slice(0,3));
  }
  function focusToggle(){
    const a=btn('',()=>{root.classList.toggle('fq-quiet');refresh();},'fq-hide-menu');
    function refresh(){
      const quiet=root.classList.contains('fq-quiet');
      a.textContent=quiet?t('Μενού','Menu'):t('Εστίαση','Focus');
      a.setAttribute('aria-expanded',String(!quiet));
    }
    refresh();return a;
  }
  let openButton;
  const visible=()=>root&&!root.hidden;
  function show(msg,kind=''){
    alert.textContent=msg;alert.className='fq-alert '+kind;alert.hidden=!msg;
  }
  function failed(e){
    const messages={
      401:t('Συνδέσου πρώτα στο GitHub.','Sign in to GitHub first.'),
      403:t('Ο λογαριασμός ή η εφαρμογή δεν έχει το απαιτούμενο δικαίωμα. Έλεγξε την πρόσβαση στο αποθετήριο.','Check account and app permissions for this repository.'),
      404:t('Το GitHub δεν βρήκε το ιδιωτικό αποθετήριο ή την υποβολή. Έλεγξε την πρόσβαση.','Private repository or submission unavailable. Check access.'),
      409:t('Η έκδοση άλλαξε. Έλεγξε τις ενημερώσεις και ξαναδιάβασε την πρόταση.','The revision changed. Refresh and review it again.'),
      429:t('Πολλά αιτήματα. Περίμενε λίγο πριν ξαναδοκιμάσεις.','Too many requests. Try again shortly.'),
      author:t('Δεν μπορείς να αξιολογήσεις δική σου λύση.','You cannot review your own solution.'),
      unchanged:t('Κάνε πρώτα μια αλλαγή στο κείμενο.','Edit the text first.'),
      expired:t('Η προεπισκόπηση έληξε. Άνοιξέ την ξανά.','Preview expired. Open it again.'),
      text_size:t('Χρειάζεται κείμενο έως 48 KB.','Enter up to 48 KB of text.'),
      token:t('Έλεγξε το προσωπικό διακριτικό GitHub.','Check the personal GitHub token.'),
      damaged:t('Το αντίγραφο δεν συμφωνεί με το πρωτότυπο.','The copy does not match the original.'),
      comment_required:t('Γράψε τι χρειάζεται αλλαγή.','Describe the change.'),
      private_only:t('Η σύνδεση διακόπηκε. Χρειάζεται το συγκεκριμένο ιδιωτικό αποθετήριο.','Connection stopped. The specified private repository is required.'),
      removed:t('Λείπει γνωστή λύση από το GitHub. Το τοπικό αντίγραφο διατηρήθηκε.','A known solution is missing on GitHub. Local copy kept.'),
      unrelated:t('Αυτή η υποβολή περιέχει αλλαγές που δεν μπορούν να ελεγχθούν εδώ.','This proposal contains changes that cannot be reviewed here.')
    };
    show(messages[e.code]||messages[e.status]||t('Η ενέργεια δεν ολοκληρώθηκε. Έλεγξε τη σύνδεση και ξαναδοκίμασε.','Action failed. Check your connection and retry.'),'fail');
  }
  async function request(path,data,bytes=false){
    const r=await fetch(path,{method:'POST',cache:'no-store',credentials:'omit',
      headers:{'X-DesMou-Session':session,'Content-Type':'application/json'},body:JSON.stringify(data)});
    if(!r.ok){const err=await r.json().catch(()=>({}));throw Object.assign(Error('request'),{status:r.status,code:err.error});}
    return bytes?r.blob():r.json();
  }
  const ask=(op,fields={},bytes=false)=>request('/api/workflow/focus',{...fields,op},bytes);
  const gh=(op,fields={})=>request('/api/github/'+op,fields);
  const btn=(label,action,cls='',glyph)=>{
    const a=el('button',cls);a.type='button';
    if(glyph)a.append(icon(glyph));a.append(document.createTextNode(label));
    a.onclick=async()=>{
      if(writing||a.disabled)return;
      a.disabled=true;const id=epoch;
      try{await action(a);}catch(e){if(id===epoch||visible())failed(e);}
      finally{a.disabled=false;}
    };
    return a;
  };
  const primary=(text,action)=>btn(text,action,'fq-primary');
  function stopPage(){if(pageUrl){URL.revokeObjectURL(pageUrl);pageUrl=null;}}
  async function leave(){
    if(onLeave){clearTimeout(editor?.timer);await onLeave();onLeave=null;}
    clearTimeout(editor?.timer);editor=null;stopPage();
  }
  function reset(){
    root.classList.remove('fq-quiet');
    epoch++;view.classList.remove("fq-papers");view.replaceChildren();view.scrollTop=0;show('');stopPage();
    return epoch;
  }
  function nav(){
    const logo=el('div','fq-logo'),im=el('img');im.src='/brand/desmou/icon.svg';im.alt='';
    logo.append(im,el('b','','DesMou'));
    const layout=btn(name(state.settings.preset)+'   ▾',()=>go('settings'),'fq-choose');
    layout.setAttribute('aria-label',name('settings')+' · '+name(state.settings.preset));
    const links=el('div','fq-links');
    const add=(id,label=name(id),fn=()=>go(id))=>{
      const b=btn(label,fn,'fq-item',id);b.dataset.focus=id;
      if(mode===id)b.setAttribute('aria-current','page');
      return b;
    };
    const tools=state.settings.preset==='full'?state.presets.solver:state.settings.tools;
    for(const id of tools)if(id!=='github')links.append(add(id));
    const foot=el('div','fq-foot');
    if(tools.includes('github')||(state.repo&&tools.some(k=>['papers','reviews','mine','updates'].includes(k))))foot.append(add('github',state.account.login||t('Σύνδεση GitHub','GitHub sign in')));
    layout.dataset.focus='settings';
    foot.append(add('full',name('full'),()=>full()),add('exit',name('exit'),exit));
    side.replaceChildren(logo,layout,links,foot);
    if(tools.includes('papers')&&state.repo){
      foot.before(el('div','fq-shortcuts'));shortcuts();
    }
  }
  function reveal(){
    root.hidden=false;
    for(const e of document.querySelectorAll('body>header,body>.layout'))e.inert=true;
    nav();
  }
  async function full(target){
    await leave();epoch++;root.hidden=true;
    for(const e of document.querySelectorAll('body>header,body>.layout'))e.inert=false;
    if(target==='courses'){$id('home').click();$id('query').focus();}
    else if(target)$id(target)?.click();
    else (entry.closest('#k-more-pop')?$id('k-more'):entry).focus();
  }
  async function exit(){await leave();$id('exit').click();}
  function startAt(){
    const p=state.settings;
    if(p.preset==='full')return full();
    if(p.preset==='student'||p.preset==='community'||p.preset==='custom')return go('hub');
    return go(p.tools[0]||'hub');
  }
  async function go(to){
    if(writing)return;
    await leave();
    if(to==='campus'&&$id('nt-switch')){$id('nt-switch').click();return;}
    if(to==='campus')to='forum';
    if(!['papers','mine','reviews','updates','settings','github','hub'].includes(to))return full(to);
    if(to!=='github')returnTo=null;
    mode=to;reveal();reset();
    if(to==='hub'){
      view.append(title(name(state.settings.preset)),note(t('Διάλεξε πού θα συνεχίσεις.','Choose where to continue.')));
      const grid=el('div','fq-grid');
      for(const id of state.settings.tools)grid.append(btn(name(id),()=>go(id),'fq-tile',id));
      view.append(grid);return;
    }
    if(to==='settings')return configure();
    if(to==='papers')return papers();
    if(to==='github')return account();
    if(to==='updates')return updates();
    return queue(to);
  }
  function configure(){
    const copy=state.settings;
    view.append(title(name('settings')),note(t('Η διάταξη αλλάζει μόνο τι βλέπεις. Τα έγγραφά σου παραμένουν ανοιχτά.','Layouts only change what you see. Open documents are preserved.')));
    const toggle=btn(copy.list?t('Εμφάνιση καρτελών','Show tabs'):t('Λίστα αντί για καρτέλες','List instead of tabs'),async()=>{
      await apply(copy.preset,copy.tools,copy.compact,!copy.list);
      await full();
    });
    toggle.id='fq-list-toggle';
    view.append(box(toggle,note(t('Στην πλήρη εφαρμογή, βρες κάθε εργασία από τα «Ανοιχτά».','In Full, find your work under Open views.'))));
    const grid=el('div','fq-grid');
    async function apply(preset,tools,compact,list=preset!=='full'){
      state.settings=await ask('settings',{preset,tools,compact,list});
      if(preset==='custom')state.custom=tools;
      setList(list);
      document.documentElement.dataset.compactEditor=compact?'yes':'no';
      entry.textContent=preset==='full'?t('Διάταξη','Layout'):name(preset);
      await startAt();
    }
    for(const [p,ids] of Object.entries(state.presets)){
      if(p==='custom')continue;
      const tile=btn(name(p),()=>apply(p,ids,p!=='full'),'fq-tile',ids[0]||'full');
      tile.setAttribute('aria-pressed',String(copy.preset===p));
      tile.append(el('small','',ids.map(name).join(' · ')||t('Όλες οι λειτουργίες και τα παράθυρα','Every tool and window')));
      grid.append(tile);
    }
    view.append(grid,el('h3','',name('custom')));
    const pick=el('div','fq-checks'),selected=[];
    function check(id,label,on){
      const a=el('label'),c=el('input');c.type='checkbox';c.checked=on;
      c.value=id;a.append(c,document.createTextNode(label));pick.append(a);return c;
    }
    const ids=[...new Set([...Object.values(state.presets).flat(),'inbox','navigator','organize','help','github'])];
    for(const id of ids)selected.push(check(id,name(id),(state.custom||copy.tools).includes(id)));
    const listMode=check('list',t('Λίστα αντί για καρτέλες','List instead of tabs'),copy.list??true);
    const compact=check('compact',t('Σύμπτυξη εργαλείων editor','Collapse editor tools'),copy.compact);
    const save=primary(t('Χρήση της διάταξής μου','Use my layout'),()=>{
      const tools=selected.filter(c=>c.checked).map(c=>c.value);
      if(!tools.length)return show(t('Διάλεξε τουλάχιστον μία λειτουργία.','Select at least one tool.'),'fail');
      return apply('custom',tools,compact.checked,listMode.checked);
    });
    view.append(pick,box(save,btn(t('Πίσω','Back'),startAt),btn(lang==='el'?'English':'Ελληνικά',()=>{
      $id('lang').value=lang==='el'?'en':'el';$id('lang').dispatchEvent(new Event('change'));return go('settings');
    })));
  }
  const norm=s=>s.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().trim();
  const when=r=>(r.slot.startsWith('K')?t('Κανονική','Regular'):t('Επαναληπτική','Resit'))+' 20'+r.slot.slice(1)+(r.group?' · '+r.group:'');
  const label=r=>lang==='el'?r.label:({draft:'Draft or analysis',ready:'Unsolved paper',partial:'Partial paper',evidence:'Incomplete source',unconfirmed:'Unconfirmed date'}[r.state]||r.label);
  function papers(){
    const list=el('div','fq-list'),panel=el('div','fq-panel'),split=el('div','fq-split');
    view.classList.add('fq-papers');
    const search=el('input','fq-search');search.type='search';search.placeholder=t('Μάθημα ή κωδικός','Course or code');
    search.setAttribute('aria-label',search.placeholder);search.value=filter;
    const count=el('small','fq-count'),results=el('div','fq-results');
    const choice=el('select');choice.setAttribute('aria-label',t('Κατάσταση','Status'));
    for(const [id,caption] of [['all',t('Όλα τα θέματα','All papers')],['yes',t('Με λύση','With solution')],['no',t('Χωρίς λύση','Unsolved')]]){
      const o=el('option','',caption);o.value=id;choice.append(o);
    }
    choice.value=only;
    const head=el('div','fq-list-head');
    head.append(title(name('papers')),count,search,choice);
    list.append(head,results);
    split.append(list,panel);view.append(split);
    courseList={split,panel,results,search};
    const draw=()=>{
      const dict=new Map();
      for(const r of state.rows){
        if(!norm([r.title,r.code,r.id,when(r)].join(' ')).includes(norm(filter))||only!=='all'&&r.answer!==(only==='yes'))continue;
        if(!dict.has(r.code))dict.set(r.code,[]);
        dict.get(r.code).push(r);
      }
      const groups=[...dict.values()].sort((a,b)=>a[0].title.localeCompare(b[0].title,'el'));
      count.textContent=groups.length+t(' μαθήματα · ',' courses · ')+groups.flat().filter(x=>x.answer).length+t(' λύσεις ή αναλύσεις',' solutions or analyses');
      results.replaceChildren();
      for(const group of groups){
        const r=group[0],b=btn(r.title,()=>openRow(group,group[0],true),'fq-course');
        b.dataset.code=r.code;
        const n=group.filter(x=>x.answer).length;
        b.append(el('small','',r.id.split('-')[0]+'   ·   '+n+'/'+group.length+t(' με λύση',' solved')));
        results.append(b);
      }
      if(!groups.length){
        epoch++;stopPage();panel.replaceChildren(note(state.repo?t('Δεν βρέθηκε μάθημα.','No matching course.'):t('Δεν υπάρχει τοπική συλλογή. Άνοιξε τον πίνακα GitHub της εφαρμογής.','No local collection. Open the GitHub board.')));
        if(!state.repo)panel.append(primary('GitHub',()=>full('github')));
        return;
      }
      const group=groups.find(a=>a.some(x=>x.id===current))||groups[0];
      const row=group.find(x=>x.id===current)||group.find(x=>x.answer)||group[0];
      openRow(group,row,false).catch(failed);
    };
    search.oninput=()=>{filter=search.value;draw();};
    choice.onchange=()=>{only=choice.value;draw();};draw();
  }
  // Offline study copies use the same PDF writer as the document editor.
  async function pageCopy(requestDoc,total,label,button){
    const pages=[],caption=button.textContent;
    try{
      for(let i=1;i<=total;i++){
        button.textContent=i+' / '+total;
        const bitmap=await createImageBitmap(await requestDoc(i));
        const canvas=el('canvas'),width=canvas.width=bitmap.width,height=canvas.height=bitmap.height;
        try{
          const ctx=canvas.getContext('2d',{alpha:false});
          ctx.drawImage(bitmap,0,0);
          const jpeg=await new Promise(resolve=>canvas.toBlob(resolve,'image/jpeg',.94));
          if(!jpeg||jpeg.type!=='image/jpeg')throw Error('JPEG');
          const scale=842/Math.max(width,height);
          pages.push({width,height,wpt:scale*width,hpt:scale*height,jpeg:new Uint8Array(await jpeg.arrayBuffer())});
        }finally{bitmap.close();canvas.width=canvas.height=0;}
      }
      return new Blob([ptPdfBuild(pages,label)],{type:'application/pdf'});
    }finally{button.textContent=caption;}
  }
  async function openRow(group,row,select,part=null){
    const {panel,split,results}=courseList;
    const id=++epoch;
    current=row.id;show('');stopPage();panel.replaceChildren();
    if(select)split.classList.add('fq-selected');
    if(select||!recent.length)recent=[row.id,...recent.filter(k=>k!==row.id)].slice(0,8);
    shortcuts();
    for(const b of results.children)b.setAttribute('aria-pressed',String(b.dataset.code===row.code));
    const head=el('div','fq-reader-head');
    const selectPaper=el('select');selectPaper.setAttribute('aria-label',t('Εξεταστική','Exam session'));
    for(const r of group){
      const o=el('option','',when(r));o.value=r.id;selectPaper.append(o);
    }
    selectPaper.value=row.id;selectPaper.onchange=()=>openRow(group,group.find(x=>x.id===selectPaper.value),true).catch(failed);
    const details=el('div','fq-reader-title');
    const tag=el('span','fq-badge',row.changed?t('Ενημερωμένο κείμενο','Updated text'):label(row));
    details.append(el('small','',row.code+'   /   '+row.id),title(row.title));
    const pin=btn('',async()=>{
      state.pins=(await ask('pin',{item:row.id,on:!state.pins.includes(row.id)})).pins;
      updatePin();shortcuts();
    },'fq-pin');
    function updatePin(){
      const on=state.pins.includes(row.id);
      pin.textContent=on?t('Ξεκαρφίτσωμα','Unpin'):t('Καρφίτσωμα','Pin');
      pin.setAttribute('aria-pressed',String(on));
    }
    updatePin();
    head.append(btn('‹ '+name('courses'),()=>split.classList.remove('fq-selected'),'fq-mobile'),details,box(selectPaper,tag,pin,focusToggle()));
    const bar=el('div','fq-actions'),stage=el('div','fq-stage'),tools=el('div','fq-docbar');
    panel.append(head,bar,tools,stage);
    const contents=row.docs.map((d,i)=>[i,d.answer?t('Λύση','Solution'):i===0?t('Εκφώνηση','Paper'):d.label]);
    if(row.changed)contents.unshift([-1,t('Νέο κείμενο','New text')]);
    const pick=el('select');pick.setAttribute('aria-label',t('Έγγραφο','Document'));
    for(const [i,s] of contents){
      const o=el('option','',row.changed&&row.docs[i]?.answer?t('Αρχική λύση PDF','Original PDF'):s);
      o.value=i;pick.append(o);
    }
    const tabs=[];
    if(contents.length>2){bar.append(pick);pick.onchange=()=>loadPart(+pick.value).catch(failed);}
    else for(const [i,s] of contents){
      const a=btn(s,()=>loadPart(i),'fq-segment');tabs.push([i,a]);bar.append(a);
    }
    const edit=primary(row.answer?t('Πρόταση διόρθωσης','Propose correction'):t('Γράψε λύση','Write solution'),()=>editRow(row));
    edit.dataset.action='edit';bar.append(edit);
    const mark=positions.get(row.id);
    let load=0,zoom=mark?.zoom||0;
    async function loadPart(n,p=1){
      const pos={part:n,page:p,scroll:0,zoom};
      positions.set(row.id,pos);
      stage.onscroll=()=>{pos.scroll=stage.scrollTop;};
      const pass=++load;stopPage();tools.replaceChildren();stage.replaceChildren(note(t('Φόρτωση…','Loading…')));stage.scrollTop=0;
      for(const [i,b] of tabs)b.setAttribute('aria-pressed',String(i===n));
      pick.value=n;
      if(n===-1){
        const read=await ask('read',{item:row.id});if(id!==epoch||load!==pass)return;
        stage.replaceChildren(markdown(read.text));return;
      }
      const doc=row.docs[n];
      const requestDoc=page=>ask('document',{item:row.id,part:n,page},true);
      const blob=await requestDoc(p);if(id!==epoch||load!==pass)return;
      const photo=el('img','fq-page');photo.alt=row.title+' · '+contents.find(c=>c[0]===n)[1]+' '+p;
      pageUrl=URL.createObjectURL(blob);photo.src=pageUrl;stage.replaceChildren(photo);
      const prev=btn('‹',()=>loadPart(n,p-1)),next=btn('›',()=>loadPart(n,p+1));
      prev.disabled=p===1;next.disabled=p===doc.pages;
      prev.setAttribute('aria-label',t('Προηγούμενη σελίδα','Previous page'));next.setAttribute('aria-label',t('Επόμενη σελίδα','Next page'));
      const scale=btn('＋',()=>{zoom=(zoom+1)%3;pos.zoom=zoom;photo.dataset.zoom=zoom;scale.textContent=zoom===2?'−':'＋';});
      scale.setAttribute('aria-label',t('Μεγέθυνση ή επαναφορά','Zoom or reset'));photo.dataset.zoom=zoom;
      tools.append(prev,el('span','',p+' / '+doc.pages),next,scale,btn(doc.pagesOnly?t('Αντίγραφο PDF ↓','PDF copy ↓'):'PDF ↓',async button=>{
        const pdf=doc.pagesOnly?await pageCopy(requestDoc,doc.pages,row.title,button):await requestDoc(0);
        const url=URL.createObjectURL(pdf),a=el('a');
        a.href=url;a.download=row.id+'-'+(n+1)+(doc.pagesOnly?'-copy':'')+'.pdf';a.click();setTimeout(()=>URL.revokeObjectURL(url),20000);
      }));
      if(doc.answer)tools.append(el('small','',t('Προσχέδιο · χωρίς έγκριση','Draft · not approved')));
    }
    const selected=part??(mark?.part===-1&&!row.changed?0:mark?.part)??(row.changed?-1:0);
    await loadPart(selected,part===null&&mark?mark.page:1);
    if(part===null&&mark&&id===epoch){
      const image=stage.querySelector('img');
      if(image)await image.decode().catch(()=>{});
      stage.scrollTop=mark.scroll;
    }
  }
  function markdown(text){
    const page=el('article','fq-prose md-preview');page.append(mdRender(text));mdMath(page).catch(()=>{});return page;
  }
  function backTo(row){
    current=row.id;
    return go('papers').then(()=>{
      courseList.split.classList.add('fq-selected');
      courseList.results.querySelector('[aria-pressed=true]')?.scrollIntoView({block:'nearest'});
    });
  }
  function reviewDiff(old,next){
    const group=el('div','fq-diff'),a=old.split(/\r?\n/),b=next.split(/\r?\n/);
    let i=0,j=0;
    while(i<a.length&&i<b.length&&a[i]===b[i])i++;
    while(j<a.length-i&&j<b.length-i&&a[a.length-1-j]===b[b.length-1-j])j++;
    group.append(el('strong','',t('Αλλαγές από τη γραμμή ','Changes from line ')+(i+1)));
    if(i<a.length-j&&old)group.append(el('pre','fq-was',a.slice(i,a.length-j).map(x=>'− '+x).join('\n')));
    if(i<b.length-j)group.append(el('pre','fq-now',b.slice(i,b.length-j).map(x=>'+ '+x).join('\n')));
    return group;
  }
  function goLogin(fn){
    returnTo=fn;return go('github');
  }
  async function editRow(row,d=null){
    const quiet=root.classList.contains('fq-quiet');
    await leave();const id=reset(),item=row.id,number=d?.pr.number||0,head=d?.pr.head||null;
    root.classList.toggle('fq-quiet',quiet);
    const saved=await ask('read',{item,number});if(epoch!==id)return;
    const sha=d?d.sha:saved.sha,original=d?d.text:saved.text;
    const content=el('textarea','fq-editor');content.setAttribute('aria-label',t('Κείμενο λύσης','Solution text'));
    content.spellcheck=false;content.value=saved.draft?.text??original;
    content.placeholder=t('Γράψε εδώ τα βήματα της λύσης σε Markdown.','Write the solution steps here in Markdown.');
    const outdated=saved.draft&&(saved.draft.sha!==sha||(saved.draft.head||null)!==head);
    const status=el('small','',saved.draft?t('Τοπικό προσχέδιο','Local draft'):t('Ιδιωτική επεξεργασία','Private editing'));
    const area=el('div','fq-edit'),bar=el('div','fq-actions'),body=el('div','fq-edit-body');
    const cancel=()=>d?detail(number):backTo(row);current=item;
    const top=box(btn('‹ '+t('Πίσω','Back'),cancel),status,focusToggle());
    area.append(top,title(row.title),note(when(row)+' · '+item+(number?' · #'+number:'')),bar,body);
    view.append(area);
    const ed={timer:null,dirty:()=>last!==content.value};editor=ed;
    let last=content.value,resolved=!outdated,chain=Promise.resolve();
    function save(){
      const text=content.value;
      if(text===last)return chain;
      const base=resolved?{sha,head}:{sha:saved.draft.sha,head:saved.draft.head};
      chain=chain.catch(()=>{}).then(async()=>{
        await ask('draft',{item,number,...base,text});
        last=text;if(text===content.value)status.textContent=t('Αποθηκεύτηκε τοπικά','Saved on this device');
      });
      return chain;
    }
    onLeave=save;
    content.oninput=()=>{
      status.textContent=t('Αποθήκευση…','Saving…');clearTimeout(ed.timer);
      ed.timer=setTimeout(()=>save().catch(failed),450);
    };
    if(outdated){
      const warning=el('div','fq-warning');
      warning.append(note(t('Η λύση άλλαξε από τότε που αποθήκευσες το προσχέδιο. Σύγκρινέ τα πριν συνεχίσεις.','The source has changed since this draft. Compare before continuing.')),
        reviewDiff(original,content.value),btn(t('Έλεγξα τις διαφορές','I checked the differences'),async()=>{
          resolved=true;last=null;await save();warning.remove();
        }));
      area.insertBefore(warning,bar);
    }
    let sideBySide=false,refPage=1,refPart=0,sequence=0;
    async function compare(){
      const seq=++sequence,doc=row.docs[refPart];
      const pane=el('div','fq-compare-right'),bar=box(),img=el('img');
      img.alt=doc.label+' '+refPage;
      const picker=el('select');picker.setAttribute('aria-label',t('Πηγή','Source'));
      row.docs.forEach((v,i)=>{const o=el('option','',v.label);o.value=i;picker.append(o);});
      picker.value=refPart;
      picker.onchange=()=>{refPart=+picker.value;refPage=1;compare().catch(failed);};
      const prev=btn('‹',()=>{refPage--;return compare();}),next=btn('›',()=>{refPage++;return compare();});
      prev.disabled=refPage===1;next.disabled=refPage>=doc.pages;
      prev.setAttribute('aria-label',t('Προηγούμενη σελίδα','Previous page'));
      next.setAttribute('aria-label',t('Επόμενη σελίδα','Next page'));
      bar.append(picker,prev,el('small','',refPage+' / '+doc.pages),next);
      pane.append(bar,img);body.replaceChildren(content,pane);
      const blob=await ask('document',{item,part:refPart,page:refPage},true);
      if(seq!==sequence||!pane.isConnected)return;
      stopPage();pageUrl=URL.createObjectURL(blob);img.src=pageUrl;
    }
    function edit(){
      show('');bar.replaceChildren(btn(t('Προεπισκόπηση','Preview'),preview),primary(t('Έλεγχος αλλαγών','Check changes'),confirmSend));
      bar.prepend(btn(sideBySide?t('Μόνο κείμενο','Text only'):t('Δίπλα δίπλα','Side by side'),()=>{sideBySide=!sideBySide;edit();}));
      body.classList.toggle('fq-compare',sideBySide);
      if(sideBySide)compare().catch(failed);else {stopPage();body.replaceChildren(content);}
      content.focus();
    }
    function preview(){
      body.classList.remove('fq-compare');stopPage();
      bar.replaceChildren(btn(t('Επεξεργασία','Edit'),edit),primary(t('Έλεγχος αλλαγών','Check changes'),confirmSend));
      body.replaceChildren(markdown(content.value));
    }
    async function confirmSend(){
      if(!resolved)return show(t('Έλεγξε πρώτα τις διαφορές.','Review the changes first.'),'fail');
      await save();
      const text=content.value;
      const receipt=await ask('preview',{item,sha,text,number:number||null,head});
      if(epoch!==id||content.value!==text)return;
      body.classList.remove('fq-compare');stopPage();
      const target=el('div','fq-target');
      target.append(el('b','',t('Ιδιωτικό GitHub','Private GitHub')+' · '+receipt.repo),el('code','',receipt.path),
        note(t('Αποστέλλεται μόνο το παρακάτω αρχείο. Έλεγξε για προσωπικά στοιχεία.','Only the file below will be sent. Check it for personal details.')));
      const details=el('details');details.append(el('summary','',t('Ολόκληρο το αρχείο','Entire file')),el('pre','',text));
      body.replaceChildren(target,reviewDiff(original,text),details);
      const send=async()=>{
        if(!state.account.signed_in)return goLogin(()=>editRow(row,d));
        writing=true;show(t('Υποβολή στο GitHub…','Submitting to GitHub…'));
        try{
          const answer=await ask('send',{ticket:receipt.ticket,text});
          onLeave=null;clearTimeout(ed.timer);editor=null;
          reset();
          view.append(title(t('Υποβλήθηκε η πρόταση #','Submitted proposal #')+answer.number),
            note(row.title+' · '+when(row)+' · '+answer.head.slice(0,8)),
            box(primary(t('Προβολή υποβολής','View submission'),()=>detail(answer.number)),btn(name('papers'),()=>backTo(row))));
        }finally{writing=false;}
      };
      bar.replaceChildren(btn(t('Επεξεργασία','Edit'),edit),primary(!state.account.signed_in?t('Σύνδεση για υποβολή','Sign in to submit'):
        number?t('Ενημέρωση υποβολής','Update proposal'):t('Υποβολή στο GitHub','Submit to GitHub'),send));
    }
    edit();
  }
  function account(){
    const a=state.account,accountEpoch=epoch;
    view.append(title('GitHub'));
    if(!state.repo){
      view.append(note(t('Άνοιξε τη σύνδεση του πλήρους χώρου.','Use the full workspace sign-in.')),primary('GitHub',()=>full('github')));return;
    }
    view.append(el('p','fq-target',state.repo+'  ·  '+t('Ιδιωτικό','Private')));
    const after=async()=>{
      state=await ask('start');nav();
      const check=await ask('connect');
      if(epoch!==accountEpoch)return;
      const resume=returnTo;returnTo=null;
      if(resume){reset();return resume();}
      view.replaceChildren();account();
      show(check.roles?t('Η σύνδεση επαληθεύτηκε.','Connection checked.'):t('Η σύνδεση έγινε. Εκκρεμεί ο ορισμός ρόλων για επίσημη έγκριση.','Connected. Formal approvals require a roles file.'));
    };
    if(a.signed_in){
      view.append(el('h3','','@'+a.login),box(primary(t('Έλεγχος πρόσβασης','Check access'),after),
        btn(t('Αποσύνδεση','Sign out'),async()=>{
          await ask('forget');await gh('logout');state=await ask('start');return go('github');
        })));
    }
    const card=el('div','fq-card');
    card.append(el('h3','',t('Σύνδεση με κωδικό συσκευής','Sign in with a device code')),
      note(t('Χρησιμοποίησε δικό σου λογαριασμό με πρόσβαση στο αποθετήριο. Χρειάζεται εγκατάσταση του GitHub App στο συγκεκριμένο αποθετήριο.','Use your own account. The GitHub App needs access to this repository.')));
    const auth=el('div','fq-sign');
    const start=async()=>{
      const reply=await gh('login/start');if(accountEpoch!==epoch)return;
      const code=el('code','fq-code',reply.user_code);
      const next=async()=>{
        const s=await gh('login/state');
        if(s?.status==='done'){await ask('forget');return after();}
        show(s?.status==='waiting'?t('Ολοκλήρωσε τη σύνδεση στο GitHub και ξαναπάτησε έλεγχο.','Finish on GitHub, then check again.'):t('Ο κωδικός έληξε. Δοκίμασε ξανά.','Code expired. Try again.'));
      };
      auth.replaceChildren(note(t('Πληκτρολόγησε τον κωδικό στο github.com/login/device.','Enter this code at github.com/login/device.')),code,
        box(btn(t('Άνοιγμα GitHub','Open GitHub'),()=>gh('open',{what:'device'})),primary(t('Έλεγχος σύνδεσης','Check sign-in'),next),
          btn(t('Ακύρωση','Cancel'),async()=>{await gh('login/cancel');return go('github');})));
    };
    auth.append(primary(t('Σύνδεση GitHub','Sign in to GitHub'),start));card.append(auth);view.append(card);
    const alt=el('details','fq-card'),pass=el('input');pass.type='password';pass.autocomplete='off';pass.placeholder='GitHub token';
    pass.setAttribute('aria-label','GitHub token');
    alt.append(el('summary','',t('Σύνδεση με προσωπικό διακριτικό','Use a personal access token')),
      note(t('Μόνο για αυτή τη συνεδρία. Χρειάζεται πρόσβαση σε Contents και Pull requests για ανάγνωση και εγγραφή. Μην κοινοποιήσεις το διακριτικό.','Session only. Requires Contents and Pull requests read and write permissions. Keep your token private.')),
      box(pass,primary(t('Σύνδεση','Connect'),async()=>{
        const token=pass.value.trim();pass.value='';await ask('token',{token});return after();
      })));view.append(alt);
  }
  function gate(resume){
    if(state.account.signed_in&&state.repo)return false;
    view.append(note(t('Η ανάγνωση λειτουργεί και εκτός σύνδεσης. Για συνεργασία χρειάζεται ο δικός σου λογαριασμός.','Read offline. Sign in with your account to collaborate.')),
      primary(t('Σύνδεση GitHub','Sign in to GitHub'),()=>goLogin(resume)));return true;
  }
  async function queue(which){
    const mine=which==='mine',id=epoch;
    view.append(title(name(which)));
    if(gate(()=>go(which)))return;
    const list=el('div','fq-queue');
    view.append(box(btn(t('Ανανέωση','Refresh'),()=>go(which)),note(state.repo)),list);
    list.append(note(t('Ανάκτηση υποβολών…','Retrieving proposals…')));
    const data=await ask('queue');if(id!==epoch)return;
    const rows=data.list.filter(p=>(p.author.toLowerCase()===data.login.toLowerCase())===mine);
    list.replaceChildren();
    if(!rows.length)list.append(note(t('Δεν υπάρχουν ανοιχτές υποβολές εδώ.','No open proposals here.')));
    for(const p of rows){
      const row=state.rows.find(r=>r.id===p.item);
      const b=btn('#'+p.number+'   '+row.title,()=>detail(p.number),'fq-proposal');
      b.append(el('small','',when(row)+'  ·  @'+p.author+'  ·  '+p.head.slice(0,8)));list.append(b);
    }
  }
  async function detail(number){
    await leave();const id=reset();
    const previous=mode==='reviews'?'reviews':'mine';
    view.append(btn('‹ '+name(previous),()=>go(previous)),note(t('Έλεγχος έκδοσης…','Checking revision…')));
    const d=await ask('detail',{number});if(epoch!==id)return;
    const row=state.rows.find(r=>r.id===d.item),head=d.pr.head,ev=d.evaluation;
    const author=d.owner,who=ev?.reviewers.join(', ')||'—';
    view.replaceChildren(box(btn('‹ '+name(previous),()=>go(previous)),btn(t('Ανανέωση','Refresh'),()=>detail(number))),
      title('#'+number+'   '+row.title),note(when(row)+'  ·  @'+d.pr.author+'  ·  '+head.slice(0,8)+'  ·  '+state.repo));
    if(ev){
      view.append(el('p','fq-target',t('Έλεγχοι ','Reviews ')+ev.reviewers.length+'/'+ev.required_reviews+' · '+who+
          t('   /   Συντονιστής ','   /   Coordinator ')+(ev.coordinator||'—')));
      if(ev.blocking.length)view.append(note(t('Ζητήθηκαν αλλαγές από ','Changes requested by ')+ev.blocking.map(x=>x.login).join(', ')));
    }else view.append(el('p','fq-warning',t('Λείπει το .desmou/roles.json από τη main. Επιτρέπονται προτάσεις και σχόλια. Η επίσημη έγκριση και ενσωμάτωση μένουν κλειστές.','Missing .desmou/roles.json on main. Suggestions and comments are available. Approval and merge are locked.')));
    const all=el('details','fq-card');all.append(el('summary','',t('Ολόκληρη η πρόταση','Full proposal')),markdown(d.text));
    view.append(reviewDiff(d.previous,d.text),all);
    const feedback=el('div','fq-card');
    feedback.append(el('h3','',t('Αξιολόγηση και σχόλια','Review and comments')));
    for(const r of d.reviews){
      const label={COMMENTED:t('Σχόλιο','Comment'),APPROVED:t('Έγκριση','Approval'),CHANGES_REQUESTED:t('Αλλαγές','Changes')};
      feedback.append(el('b','','@'+r.user+' · '+(label[r.state]||r.state)+(r.commit_id!==head?t(' · παλαιότερη έκδοση',' · older version'):'')),el('p','fq-comment',r.body));
    }
    const input=el('textarea');input.placeholder=t('Πρόσθεσε σχόλιο ή εξήγησε τη διόρθωση…','Add a comment or explain the change…');
    input.maxLength=4000;input.setAttribute('aria-label',t('Σχόλιο','Comment'));
    const actions=box(),confirm=el('div');
    const action=(caption,event,cls='')=>btn(caption,()=>{
      const body=input.value;
      if(event!=='APPROVE'&&event!=='merge'&&!body.trim())return show(t('Γράψε σχόλιο πρώτα.','Write a comment first.'),'fail');
      confirm.replaceChildren(el('p','fq-target',caption+'  ·  '+state.repo+'  ·  #'+number+'  ·  '+head.slice(0,8)),
        el('p','fq-comment',event==='merge'?t('Θα αλλάξει η main του ιδιωτικού αποθετηρίου.','Changes the private repository’s main branch.'):body),
        box(primary(t('Επιβεβαίωση','Confirm'),async()=>{
          writing=true;
          try{await ask(event==='merge'?'merge':'review',{number,head,body,event});}finally{writing=false;}
          if(event==='merge'){await go('updates');show(t('Έγινε η ενσωμάτωση. Λάβε το νέο κείμενο.','Merged. Get the new version.'));return;}
          await detail(number);
        }),btn(t('Ακύρωση','Cancel'),()=>confirm.replaceChildren())));
    },cls);
    actions.append(action(t('Σχόλιο','Comment'),'COMMENT'));
    if(author)actions.append(primary(t('Αναθεώρηση λύσης','Revise solution'),()=>editRow(row,d)));
    else if(d.roles.some(x=>['coordinators','reviewers'].includes(x))){
      actions.append(action(t('Ζήτησε αλλαγές','Request changes'),'REQUEST_CHANGES'),action(t('Έγκριση','Approve'),'APPROVE','fq-primary'));
      if(ev.ready&&ev.coordinator.toLowerCase()===d.me.toLowerCase())actions.append(action(t('Ενσωμάτωση','Merge'),'merge','fq-primary'));
    }
    feedback.append(input,actions,confirm);view.append(feedback);
  }
  function updates(){
    view.append(title(name('updates')),note(t('Ενημερώνεται το κείμενο των λύσεων από την ιδιωτική main. Τα αρχικά PDF και τα δικά σου προσχέδια διατηρούνται.','Refresh solution text from private main. The bundled PDFs and your drafts are kept.')));
    if(state.checked)view.append(note(new Date(state.checked.time*1000).toLocaleString(lang)+'  ·  '+state.checked.sha.slice(0,8)));
    const changed=state.rows.filter(r=>r.changed);
    if(!gate(()=>go('updates')))view.append(primary(t('Έλεγχος και λήψη','Check for updates'),async()=>{
      const id=epoch;show(t('Έλεγχος εκδόσεων…','Checking revisions…'));
      const r=await ask('update');state=r;for(const item of r.updates)positions.delete(item);
      if(id===epoch){await go('updates');show(r.updates.length?t('Ενημερώθηκαν ','Updated ')+r.updates.length:t('Έχεις την τελευταία έκδοση.','Up to date.'));}
    }));
    for(const row of changed)view.append(btn(row.title+'  ·  '+when(row),()=>{filter='';only='all';positions.delete(row.id);return backTo(row);},'fq-proposal'));
  }
  function course(body,c){
    if(!state?.rows.length)return;
    const item=state.rows.find(r=>c.codes?.includes(r.code));
    if(item)body.append(btn(name('solver'),()=>{filter=item.code;only='all';return backTo(item);},'fq-course-link'));
  }
  function setList(enabled){
    document.documentElement.dataset.focusNav=enabled?'list':'tabs';
    openButton.hidden=!enabled;
  }
  function listViews(){
    const dialog=el('dialog','fq-open-views'),search=el('input'),list=el('div');
    dialog.setAttribute('aria-label',t('Ανοιχτά','Open views'));
    search.type='search';search.placeholder=t('Αναζήτηση στα ανοιχτά','Find an open view');search.setAttribute('aria-label',search.placeholder);
    const draw=()=>{
      list.replaceChildren();
      for(const v of dockTabs().filter(x=>!x.detached&&norm(dockTitle(x)).includes(norm(search.value)))){
        const line=box(btn(dockTitle(v),()=>{dialog.close();dockShowView(v.id);},'fq-open-item'));
        const close=btn('×',()=>{dockClose(dockGroupOf(v.id),v);draw();});
        close.setAttribute('aria-label',t('Κλείσιμο ','Close ')+dockTitle(v));line.append(close);list.append(line);
      }
      if(!list.children.length)list.append(note(t('Δεν βρέθηκε ανοιχτή εργασία.','No matching open view.')));
    };
    search.oninput=draw;search.onkeydown=e=>{if(e.key==='Enter')list.querySelector('button')?.click();};
    dialog.append(box(search,btn(t('Κλείσιμο','Close'),()=>dialog.close())),list);
    draw();document.body.append(dialog);dialog.onclose=()=>{dialog.remove();(openButton.closest('#k-more-pop')?$id('k-more'):openButton).focus();};
    dialog.showModal();search.focus();
  }
  function placeLayoutActions(){
    const header=document.querySelector('body>header'),brand=header.querySelector('.brand');
    const small=matchMedia('(max-width:1240px)');
    const arrange=()=>{
      const menu=$id('k-more-pop');
      const actions=[entry,openButton,...header.querySelectorAll('[data-layout-tool]')];
      const compact=menu&&(small.matches||!state.settings.list)&&document.documentElement.dataset.shell==='new';
      const target=compact?menu:header;
      if(actions.every(a=>a.parentElement===target))return;
      if(compact)menu.prepend(...actions);
      else brand.after(...actions);
    };
    header.addEventListener('click',e=>{
      if(e.target.closest('#k-more-pop')&&e.target.closest('#fq-launch,#fq-open,[data-layout-tool]'))shellMoreToggle(false);
    });
    small.addEventListener('change',arrange);
    const observer=new MutationObserver(arrange);
    observer.observe(header,{childList:true});
    observer.observe(document.documentElement,{attributes:true,attributeFilter:['data-shell','data-focus-nav']});
    arrange();
  }
  async function boot(){
    if(hasBooted||childNonce)return;
    hasBooted=true;
    state=await ask('start');
    current=[...state.rows].sort((a,b)=>a.title.localeCompare(b.title,'el')).find(x=>x.answer&&x.state==='draft')?.id;
    root=el('section');root.id='dm-focus';root.hidden=true;
    root.setAttribute('aria-label',name('settings'));
    side=el('div','fq-side');side.setAttribute('role','navigation');
    const work=el('div','fq-work');alert=el('div');alert.setAttribute('role','status');alert.hidden=true;
    view=el('div','fq-view');work.append(alert,view);root.append(side,work);document.body.append(root);
    entry=btn(t('Διάταξη','Layout'),()=>state.settings.preset==='full'?go('settings'):startAt());
    entry.id='fq-launch';
    if(state.settings.preset!=='full')entry.textContent=name(state.settings.preset);
    openButton=btn(t('Ανοιχτά','Open views'),listViews);
    openButton.id='fq-open';openButton.setAttribute('aria-haspopup','dialog');
    placeLayoutActions();
    setList(state.settings.list);
    document.documentElement.dataset.compactEditor=state.settings.compact?'yes':'no';
    root.addEventListener('keydown',e=>{
      if(e.key==='Escape'&&!writing&&e.target.tagName!=='TEXTAREA'){
        if(editor){e.preventDefault();backTo(state.rows.find(r=>r.id===current)).catch(failed);}
        else if(mode==='settings')startAt().catch(failed);
        else if(mode==='papers')courseList.split.classList.remove('fq-selected');
      }
      e.stopPropagation();
    });
    window.addEventListener('beforeunload',e=>{if(writing||editor?.dirty()){e.preventDefault();e.returnValue='';}});
    if(state.settings.preset!=='full'){
      if($id('dm-intro'))document.addEventListener('dm-intro-closed',()=>startAt().catch(failed),{once:true});
      else await startAt();
    }
  }
  if(typeof childNonce!=='undefined'&&!childNonce){
    const init=()=>boot().catch(()=>{hasBooted=false;});
    if(workspaceUsable)init();else document.addEventListener('dm-workspace-ready',init,{once:true});
  }
  return {course,open:(item,part=0)=>{
    filter='';only='all';current=item;
    return go('papers').then(()=>{
      const r=state.rows.find(x=>x.id===item);
      if(r)return openRow(state.rows.filter(x=>x.code===r.code),r,true,part);
    });
  }};
})();

