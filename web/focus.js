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
      practice_one:t('Μία πρόταση ανά δοκιμή. Συνέχισε από τις υποβολές ή ξεκίνα νέα δοκιμή.','One proposal per rehearsal. Open My submissions or start over.'),
      practice_expired:t('Ο ρόλος ή η δοκιμή άλλαξε. Άνοιξε ξανά την εφαρμογή.','Role or rehearsal changed. Reopen the app.'),
      team_incomplete:t('Χρειάζονται λύτης, δύο αξιολογητές και συντονιστής.','Include a solver, two reviewers and a coordinator.'),
      team_login:t('Έλεγξε τα ονόματα χρηστών GitHub.','Check GitHub usernames.'),
      team_duplicate:t('Δώσε ξεχωριστά ονόματα για κάθε μέλος χωρίς ψευδώνυμα της δοκιμής.','Use distinct usernames without rehearsal aliases.'),
      invalid_roles:t('Το αρχείο ρόλων δεν είναι έγκυρο. Έλεγξε τη σύνθεση της ομάδας.','Invalid roles file. Check the team configuration.'),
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
  const ask=(op,fields={},bytes=false)=>request('/api/workflow/focus',{...fields,op,...(state?.practice?{practice:state.practice,asActor:state.actor}:{})},bytes);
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
    if(tools.includes('github')||tools.some(k=>['papers','reviews','mine','updates'].includes(k)))foot.append(add('github',state.account.login||t('Σύνδεση GitHub','GitHub sign in')));
    layout.dataset.focus='settings';
    foot.append(add('full',name('full'),()=>full()),add('exit',name('exit'),exit));
    side.replaceChildren(logo,layout,links,foot);exerciseTools();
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
    const help=el('details','fq-card');
    const status=note('');
    help.append(el('summary','',t('Οδηγίες και έλεγχος','Help and checks')),
      note(t('Στη διάταξη «Λύτες ΣΗΜΜΥ» διάλεξε «Σύνδεση GitHub» για την ομάδα ή «Δοκιμή με 4 ρόλους» για τοπική πρόβα.',
        'In ECE solvers choose GitHub sign in for your team, or Try all 4 roles for a local rehearsal.')),
      note(t('Στην επεξεργασία λύσης διάλεξε «OCR τύπου». Έλεγξε το LaTeX και σύγκρινε με την εικόνα πριν από την εισαγωγή.',
        'In the solution editor choose Formula OCR. Check the LaTeX against the image before inserting.')),
      note(state.repo?t('Η τοπική συλλογή είναι διαθέσιμη.','Local collection available.'):
        t('Χωρίς τοπική συλλογή. Υπάρχει ένα παράδειγμα για δοκιμή.','No local collection. A practice example is available.')),
      btn(t('Έλεγχος OCR στη συσκευή','Check OCR on this device'),async()=>{
        const info=await imgtexModel(true);
        status.textContent=imgtexReady(info)?t('Το μοντέλο LaTeX είναι διαθέσιμο.','The LaTeX model is available.'):
          t('Χρειάζεται η προαιρετική εγκατάσταση από το «OCR τύπου».','Optional setup is available under Formula OCR.');
      }),status);
    view.append(help);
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
  const when=r=>state.synthetic?t('Δοκιμαστικό παράδειγμα','Practice example'):(r.slot.startsWith('K')?t('Κανονική','Regular'):t('Επαναληπτική','Resit'))+' 20'+r.slot.slice(1)+(r.group?' · '+r.group:'');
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
        epoch++;stopPage();panel.replaceChildren(note(state.repo?t('Δεν βρέθηκε μάθημα.','No matching course.'):t('Δεν υπάρχει τοπική συλλογή. Δοκίμασε τη συνεργασία με ένα παράδειγμα.','No local collection. Try the workflow with an example.')));
        if(!state.repo)panel.append(primary(t('Δοκιμή με 4 ρόλους','Try all 4 roles'),beginPractice));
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
    if(row.changed||!row.docs.length)contents.unshift([-1,row.changed?t('Νέο κείμενο','New text'):t('Κείμενο','Text')]);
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
    const selected=!row.docs.length?-1:part??(mark?.part===-1&&!row.changed?0:mark?.part)??(row.changed?-1:0);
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
  // Fit a single line of ink to the PP-OCRv6 recognizer without changing aspect ratio.
  function formulaLine(img){
    const canvas=el('canvas'),s=Math.min(1,2048/Math.max(img.width,img.height));
    const w=canvas.width=Math.max(1,Math.round(img.width*s));
    const h=canvas.height=Math.max(1,Math.round(img.height*s));
    const c=canvas.getContext('2d',{willReadFrequently:true});
    c.fillStyle='white';c.fillRect(0,0,w,h);c.drawImage(img,0,0,w,h);
    const image=c.getImageData(0,0,w,h),pixels=image.data;
    const light=i=>pixels[i]*3+pixels[i+1]*6+pixels[i+2];
    const border=[];
    for(let x=0;x<w;x++)border.push(light(4*x),light(4*(w*(h-1)+x)));
    for(let y=0;y<h;y++)border.push(light(4*y*w),light(4*(y*w+w-1)));
    border.sort((a,b)=>a-b);
    const bg=border[border.length>>1],dark=bg<1280;
    const threshold=Math.min(2000,(dark?2550-bg:bg)-320);
    let l=w,r=0,a=h,b=0,previous=-1,gap=0;
    for(let i=0;i<pixels.length;i+=4){
      if((dark?2550-light(i):light(i))>=threshold)continue;
      const x=(i/4)%w,y=Math.floor(i/4/w);
      if(previous>=0)gap=Math.max(gap,y-previous);
      previous=y;
      l=Math.min(l,x);r=Math.max(r,x+1);a=Math.min(a,y);b=Math.max(b,y+1);
    }
    if(b-a<4||r-l<3||gap>Math.max(4,(b-a)*.30))return null;
    if(dark){
      const rgba=pixels;
      for(let i=0;i<rgba.length;i+=4){
        rgba[i]=255-rgba[i];rgba[i+1]=255-rgba[i+1];rgba[i+2]=255-rgba[i+2];
      }
      c.putImageData(image,0,0);
    }
    const pad=Math.max(1,Math.round((b-a)*.14)),height=b-a+2*pad;
    const width=Math.ceil((r-l+2*pad)*48/height);
    if(width<4||width>1280)return null;
    const preview=el('canvas','fq-scan');
    preview.width=width;preview.height=48;
    preview.setAttribute('role','img');
    preview.setAttribute('aria-label',t('Αρχική εικόνα τύπου','Original formula'));
    const p=preview.getContext('2d');
    p.fillStyle='white';p.fillRect(0,0,width,48);
    const padX=pad*width/(r-l+2*pad),padY=pad*48/height;
    p.drawImage(canvas,l,a,r-l,b-a,padX,padY,width-2*padX,48-2*padY);
    const data=p.getImageData(0,0,width,48).data;
    let bytes='';
    for(let i=0;i<data.length;i+=4)bytes+=String.fromCharCode(data[i],data[i+1],data[i+2]);
    return {preview,width,rgb:btoa(bytes)};
  }
  function formulaButton(content,body,bar){
    const remove=()=>{bar.parentElement?.querySelector('.fq-formula')?.remove();};
    remove();
    return btn(t('OCR τύπου','Formula OCR'),async()=>{
      if(bar.parentElement.querySelector('.fq-formula')){remove();return;}
      const dock=el('div','fq-card fq-formula');
      const info=note(t('Έλεγχος μοντέλου…','Checking model…'));
      const controls=box(),result=box();
      const sessionId=epoch;
      const active=()=>dock.isConnected&&epoch===sessionId&&content.isConnected;
      const fail=()=>{info.textContent=t('Η αναγνώριση δεν ολοκληρώθηκε. Δοκίμασε μια καθαρή εικόνα ενός τύπου.','Try a clear image of a single formula.')};
      dock.append(box(info,btn(t('Κλείσιμο','Close'),remove)),controls,result);
      body.before(dock);
      const choose=()=>{
        info.textContent=t('Ένας τύπος ανά εικόνα. Επίλεξε αρχείο ή πάτησε Ctrl+V εδώ.','One formula per image. Choose a file or paste here.');
        const file=el('input');file.type='file';file.accept='image/png,image/jpeg,image/webp';
        file.setAttribute('aria-label',t('Εικόνα μαθηματικού τύπου','Formula image'));
        const second=box();result.after(second);
        let reading=false,serial=0;
        const read=async(blob)=>{
          if(reading||!blob)return;
          const current=++serial;
          result.replaceChildren();second.replaceChildren();
          if(!['image/png','image/jpeg','image/webp'].includes(blob.type)||blob.size>12*1024*1024){fail();return;}
          reading=true;file.disabled=true;
          info.textContent=t('Ανάγνωση στη συσκευή…','Reading on device…');
          let img;
          try{
            img=await imgtexDecode(blob);
            const line=formulaLine(img);
            let value;
            try{value=await imgtexRecognize(img,null,document);}
            catch(e){if(!line)throw e;value={latex:''};}
            if(!active())return;
            const latex=el('input');latex.type='text';latex.setAttribute('aria-label','LaTeX');latex.value=value.latex||'';
            info.textContent=t('Έλεγξε ψηφία, σύμβολα και δείκτες πριν την εισαγωγή.','Review digits, symbols and indices before inserting.');
            const insert=btn(t('Εισαγωγή τύπου','Insert formula'),()=>{
              const x=latex.value.trim();
              if(!x||!active())return;
              content.setRangeText('\n$$\n'+x+'\n$$\n',content.selectionStart,content.selectionEnd,'end');
              content.dispatchEvent(new Event('input',{bubbles:true}));remove();content.focus();
            });
            result.replaceChildren(latex,insert);latex.focus();
            if(!line)return;
            if(!latex.value)info.textContent=t('Δεν προέκυψε LaTeX. Δοκίμασε τον έλεγχο γραμμής.','No LaTeX returned. Try the line check.');
            const {preview,width,rgb}=line;
            const check=btn(t('Έλεγχος γραμμής','Check single line'),()=>compare(false));
            const compare=async(install)=>{
              second.replaceChildren(preview,note(t('Έλεγχος στη συσκευή…','Checking locally…')));
              try{
                const res=await api('/api/ocr-line',{width,rgb,install});
                if(!active()||current!==serial)return;
                if(res.missing){
                  second.replaceChildren(preview,note(t('RapidOCR για μονή γραμμή. Η εικόνα μένει εδώ.','RapidOCR for one line. The image stays local.')),
                    btn(t('Λήψη 21 MB από ModelScope','Download 21 MB from ModelScope'),()=>compare(true)));
                  return;
                }
                const alt=(res.text||'').trim();
                if(!alt)throw Error('empty');
                const same=alt.replace(/\s/g,'')===latex.value.replace(/\s/g,'');
                const label=note(t('Ανάγνωση γραμμής','Line reading')+'   ');
                label.append(el('strong','fq-suggestion',alt));
                second.replaceChildren(preview,label);
                // Plain text isn't structured LaTeX. Leave unusual symbols for manual typing.
                const simple=x=>/^[a-zA-Z0-9 .,+*()=<>:/\-]*$/.test(x);
                if(!same&&simple(alt)&&simple(latex.value)){
                  let previous=null;
                  const swap=btn(t('Χρήση γραμμής','Use line'),()=>{
                    if(previous===null){
                      if(!simple(latex.value))return;
                      previous=latex.value;latex.value=alt;
                      swap.textContent=t('Αναίρεση επιλογής','Undo selection');
                    }else{
                      latex.value=previous;previous=null;
                      swap.textContent=t('Χρήση γραμμής','Use line');
                    }
                    latex.focus();
                  });
                  latex.oninput=()=>{previous=null;swap.remove();};
                  second.append(swap);
                }
                info.textContent=same?t('Οι αναγνώσεις συμφωνούν. Έλεγξε τον τύπο στην εικόνα.','Both readings agree. Verify against the image.'):
                  t('Οι αναγνώσεις διαφέρουν. Έλεγξε ψηφία, μονάδες και εκθέτες στην εικόνα.','Readings differ. Check digits, units and exponents against the image.');
              }catch{
                if(active()&&current===serial)second.replaceChildren(preview,note(t('Η δεύτερη ανάγνωση δεν ολοκληρώθηκε. Το LaTeX παραμένει διαθέσιμο.','Line check unavailable. You can still edit the LaTeX.')),check);
              }
            };
            second.replaceChildren(preview,check);
          }catch{if(active())fail()}finally{reading=false;file.disabled=false;img?.close?.();}
        };
        file.onchange=()=>{const blob=file.files[0];file.value='';read(blob);};dock.tabIndex=0;
        dock.onpaste=e=>{const f=e.clipboardData?.files?.[0];if(f){e.preventDefault();read(f);}};
        controls.replaceChildren(file);dock.focus();
      };
      const install=async()=>{
        const status=await imgtexModel(true);
        if(!active())return;
        if(imgtexReady(status))return choose();
        info.textContent=t('Pix2Text-MFR · Μία λήψη από PyPI και Hugging Face. Η εικόνα μένει εδώ.','Pix2Text-MFR · One download from PyPI and Hugging Face. Images stay local.');
        const size=Math.ceil(((status.installed?0:status.bytes)+(status.runtime_missing?.length?29000000:0))/1e6);
        controls.replaceChildren(btn(t('Εγκατάσταση','Install')+' · ~'+size+' MB',async()=>{
          try{
            const now=await imgtexModel(true);
            if(now.job?.state!=='running')await api('/api/ocr-model/install',{});
            controls.replaceChildren(btn(t('Ακύρωση','Cancel'),()=>api('/api/ocr-model/cancel',{})));
            while(active()){
              const state=await imgtexModel(true);
              if(imgtexReady(state))return choose();
              if(state.job?.state!=='running'){await install();info.textContent=t('Η λήψη δεν ολοκληρώθηκε. Έλεγξε Internet και χώρο.','Download interrupted. Check network and space.');return;}
              info.textContent=t('Εγκατάσταση… ','Installing… ')+(state.job.progress||0)+'%';
              await new Promise(resolve=>setTimeout(resolve,750));
            }
          }catch{if(active())fail()}
        }));
      };
      try{await install()}catch{if(active())fail()}
    });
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
    let last=content.value,resolved=!outdated,chain=Promise.resolve(),saving=0;
    const ed={timer:null,dirty:()=>saving>0||last!==content.value};editor=ed;
    function save(){
      const text=content.value;
      const base=resolved?{sha,head}:{sha:saved.draft.sha,head:saved.draft.head};
      saving++;
      chain=chain.catch(()=>{}).then(async()=>{
        // Compare after earlier saves finish, including when a quick undo restores the old text.
        if(text!==last){
          await ask('draft',{item,number,...base,text});
          last=text;
        }
        if(text===content.value)status.textContent=t('Αποθηκεύτηκε τοπικά','Saved on this device');
      }).finally(()=>{saving--;});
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
      if(row.docs.length)bar.prepend(btn(sideBySide?t('Μόνο κείμενο','Text only'):t('Δίπλα δίπλα','Side by side'),()=>{sideBySide=!sideBySide;edit();}));
      bar.append(formulaButton(content,body,bar));
      body.classList.toggle('fq-compare',sideBySide);
      if(sideBySide)compare().catch(failed);else {stopPage();body.replaceChildren(content);}
      content.focus();
    }
    function preview(){
      area.querySelector('.fq-formula')?.remove();
      body.classList.remove('fq-compare');stopPage();
      bar.replaceChildren(btn(t('Επεξεργασία','Edit'),edit),primary(t('Έλεγχος αλλαγών','Check changes'),confirmSend));
      body.replaceChildren(markdown(content.value));
    }
    async function confirmSend(){
      area.querySelector('.fq-formula')?.remove();
      if(!resolved)return show(t('Έλεγξε πρώτα τις διαφορές.','Review the changes first.'),'fail');
      await save();
      const text=content.value;
      const receipt=await ask('preview',{item,sha,text,number:number||null,head});
      if(epoch!==id||content.value!==text)return;
      body.classList.remove('fq-compare');stopPage();
      const target=el('div','fq-target');
      target.append(el('b','',(state.practice?t('Τοπικό αντίγραφο','Local copy'):t('Ιδιωτικό GitHub','Private GitHub'))+' · '+receipt.repo),el('code','',receipt.path),
        note((state.practice?t('Η πρόταση μένει στην τοπική δοκιμή.','This proposal stays in the rehearsal.'):t('Αποστέλλεται μόνο το παρακάτω αρχείο. Έλεγξε για προσωπικά στοιχεία.','Only the file below will be sent. Check it for personal details.'))));
      const details=el('details');details.append(el('summary','',t('Ολόκληρο το αρχείο','Entire file')),el('pre','',text));
      body.replaceChildren(target,reviewDiff(original,text),details);
      const send=async()=>{
        if(!state.account.signed_in)return goLogin(()=>editRow(row,d));
        writing=true;show((state.practice?t('Τοπική υποβολή…','Submitting locally…'):t('Υποβολή στο GitHub…','Submitting to GitHub…')));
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
        number?t('Ενημέρωση υποβολής','Update proposal'):(state.practice?t('Υποβολή στη δοκιμή','Submit locally'):t('Υποβολή στο GitHub','Submit to GitHub')),send));
    }
    edit();
  }
  function account(){
    const a=state.account,accountEpoch=epoch;
    view.append(title('GitHub'));offerPractice();teamEditor();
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
      const assigned=check.assigned.map(k=>k==='maintainers'?t('Διαχειριστής','Maintainer'):roleLabel(k));
      const details=check.roles?(assigned.join(', ')||t('Χωρίς ανάθεση','No assigned role'))+
        t(' · Απαιτούμενες αξιολογήσεις ',' · Required reviews ')+check.required:
        t('Χωρίς αρχείο ρόλων. Η επίσημη έγκριση είναι κλειδωμένη.','Missing roles file. Formal approval is locked.');
      show('@'+check.login+' · main '+check.base.slice(0,8)+' · '+details+
        (check.canPush===false?t(' · Χωρίς δικαίωμα εγγραφής.',' · No push access.'):''));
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
        el('p','fq-comment',event==='merge'?(state.practice?t('Θα αλλάξει μόνο το δοκιμαστικό αντίγραφο.','Only the rehearsal copy changes.'):t('Θα αλλάξει η main του ιδιωτικού αποθετηρίου.','Changes the private repository’s main branch.')):body),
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
    view.append(title(name('updates')),note((state.practice?t('Ανανέωσε το κείμενο από τη δοκιμαστική ενσωμάτωση.','Refresh the text from the local rehearsal.'):t('Ενημερώνεται το κείμενο των λύσεων από την ιδιωτική main. Τα αρχικά PDF και τα δικά σου προσχέδια διατηρούνται.','Refresh solution text from private main. The bundled PDFs and your drafts are kept.'))));
    if(state.checked)view.append(note(new Date(state.checked.time*1000).toLocaleString(lang)+'  ·  '+state.checked.sha.slice(0,8)));
    const changed=state.rows.filter(r=>r.changed);
    if(!gate(()=>go('updates')))view.append(primary(t('Έλεγχος και λήψη','Check for updates'),async()=>{
      const id=epoch;show(t('Έλεγχος εκδόσεων…','Checking revisions…'));
      const r=await ask('update');if(id!==epoch||state.practice!==r.practice)return;
      state=r;for(const item of r.updates)positions.delete(item);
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
  let exerciseBar;
  function exerciseTools(){
    if(!exerciseBar){
      exerciseBar=el('div','fq-row fq-exercise');
      root.querySelector('.fq-work').prepend(exerciseBar);
    }
    const active=!!state.practice;
    exerciseBar.hidden=!active;exerciseBar.replaceChildren();
    root.classList.toggle('practice-active',active);
    if(!active)return;
    const role=el('select');role.id='practice-role';role.setAttribute('aria-label',t('Ρόλος δοκιμής','Practice role'));
    const counts={};
    state.people.forEach((v,i)=>{
      const kind=state.kinds[i];
      counts[kind]=(counts[kind]||0)+1;
      const a=el('option','',roleLabel(kind)+' '+counts[kind]+' · '+v);
      a.value=i;role.append(a);
    });
    role.value=state.actor;
    role.onchange=async()=>{
      if(writing){role.value=state.actor;return;}
      const actor=+role.value;
      role.disabled=true;
      try{
        await leave();
        state=await ask('switchActor',{actor});
        current=undefined;filter='';only='all';recent=[];positions.clear();returnTo=null;
        const mine=state.kinds[actor]==='solvers';
        await go(mine?(state.practiceOpen?'mine':'papers'):'reviews');
      }catch(e){role.value=state.actor;role.disabled=false;failed(e);}
    };
    const close=btn(t('Λήξη δοκιμής','End rehearsal'),async()=>{
      await leave();
      state=await ask('endPractice');
      current=undefined;filter='';only='all';recent=[];positions.clear();returnTo=null;
      setList(state.settings.list);
      await go('github');
    });
    const add=el('details','fq-actor'),kind=roleSelector();
    add.append(el('summary','',t('Προσθήκη μέλους','Add member')),box(kind,btn(t('Προσθήκη','Add'),async()=>{
      state=await ask('addActor',{role:kind.value});
      exerciseTools();
      show(t('Προστέθηκε στη δοκιμή το ','Added to rehearsal ')+state.people.at(-1));
    })));
    if(state.people.length>=32)add.hidden=true;
    exerciseBar.append(el('strong','',t('Τοπική δοκιμή · εκτός GitHub','Local rehearsal · offline')),role,add,close);
  }
  async function beginPractice(){
      await leave();
      state=await ask('beginPractice');
      current=state.rows.find(r=>r.answer&&r.state==='draft')?.id;
      filter='';only='all';recent=[];positions.clear();returnTo=null;
      await go('papers');
      if(state.synthetic)courseList.split.classList.add('fq-selected');
      show(state.synthetic?t('Διόρθωσε το δοκιμαστικό λάθος x = 0. Υπόβαλε την πρόταση τοπικά και άλλαξε ρόλο από πάνω.',
        'Correct the example error x = 0. Submit locally and switch roles above.'):
        t('Άλλαξε μία λύση και υπόβαλέ την στη δοκιμή. Μετά άλλαξε ρόλο από πάνω.','Edit one answer, submit locally, then switch roles above.'));
  }
  function offerPractice(){
    const a=el('div','fq-card');
    const start=primary(t('Δοκιμή με 4 ρόλους','Try all 4 roles'),beginPractice);
    start.id='practice-start';
    a.append(start,note(t('Μία πρόταση με τέσσερα φανταστικά ονόματα. Δοκίμασε και τους δύο αξιολογητές πριν από τον συντονιστή. Η δοκιμή διαγράφεται στη λήξη. Δεν στέλνεται τίποτα.','One proposal with four fictional accounts. Try both reviewers before the coordinator. Everything stays offline and is discarded on exit.')));
    view.append(a);
  }

  const kinds=['solvers','reviewers','coordinators'];
  function roleLabel(kind){
    return {solvers:t('Λύτης','Solver'),reviewers:t('Αξιολογητής','Reviewer'),coordinators:t('Συντονιστής','Coordinator')}[kind];
  }
  function roleSelector(selected='solvers'){
    const select=el('select');select.setAttribute('aria-label',t('Ρόλος','Role'));
    for(const k of kinds){const opt=el('option','',roleLabel(k));opt.value=k;select.append(opt);}
    select.value=selected;return select;
  }
  // An explicit local draft. Do not copy test accounts or install it on GitHub.
  function teamEditor(){
    const card=el('details','fq-card fq-team'),members=el('div','fq-members'),result=el('div');
    let revision=0;
    const clear=()=>{revision++;result.replaceChildren();};
    const add=(role)=>{
      clear();
      const login=el('input');login.type='text';login.placeholder='GitHub username';login.autocomplete='off';login.maxLength=39;
      login.setAttribute('aria-label',t('Όνομα χρήστη GitHub','GitHub username'));
      const select=roleSelector(role);
      const row=box(select,login,btn(t('Αφαίρεση','Remove'),()=>{row.remove();clear();}));
      login.oninput=select.onchange=clear;members.append(row);
      return login;
    };
    ['solvers','reviewers','reviewers','coordinators'].forEach(add);
    card.append(el('summary','',t('Ομάδα GitHub και ρόλοι','GitHub team and roles')),
      note(t('Πρόταση για έλεγχο από τον διαχειριστή. Συμπλήρωσε τέσσερις διαφορετικούς λογαριασμούς. Η προσθήκη εδώ δεν δίνει πρόσβαση ούτε στέλνει πρόσκληση.',
        'Local proposal for administrator review. Enter four distinct accounts. Adding names here does not grant access or send invitations.')),
      members,box(btn(t('Προσθήκη μέλους','Add member'),()=>add('solvers').focus()),
        primary(t('Έλεγχος ρόλων','Check roles'),async()=>{
          clear();
          const seq=revision;
          const people=Array.from(members.children,row=>({login:row.querySelector('input').value.trim(),role:row.querySelector('select').value}));
          const rules=await ask('teamProposal',{people});
          if(seq!==revision||!card.isConnected)return;
          show('');
          const text=JSON.stringify(rules,null,2)+'\n';
          result.append(el('pre','',text),note(t('Έλεγξε την πρόταση μαζί με τους υπάρχοντες ρόλους πριν από οποιαδήποτε αλλαγή στο αποθετήριο.',
            'Compare this proposal with existing roles before changing the repository.')),
            btn(t('Λήψη πρότασης','Download proposal'),()=>{
              const a=el('a');a.download='roles.proposed.json';
              a.href=URL.createObjectURL(new Blob([text],{type:'application/json'}));a.click();
              setTimeout(()=>URL.revokeObjectURL(a.href),20000);
            }));
        })),result);
    view.append(card);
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

