'use strict';
// View identity and local layout persistence are independent of mounted DOM.
const dockWords={en:{view:'View',panels:'Panels',sidebar:'Course sidebar',planner:'Planner',help:'Help',presets:'Saved layouts',name:'Layout name',save:'Save preset',load:'Load preset',remove:'Delete preset',reset:'Reset layout',saveCurrent:'Save current layout',reload:'Reload saved layout',saved:'Layout saved locally',unsaved:'Layout not yet saved',loading:'Loading layout',error:'Layout save failed; retry or reload',conflict:'Layout changed elsewhere; reload before saving',unsupported:'Unsupported layout preserved; reset explicitly to replace',pending:'Wait for the active planner operation to finish',exitUnsaved:'Exit without saving the current layout?',limit:'View limit reached',choose:'Choose a layout',confirm:'Replace the current layout?',delete:'Delete this preset?',unavailable:'Unavailable saved layouts',document:'Document',renderer:'Document renderer not yet available',source:'Pinned source'},el:{view:'Προβολή',panels:'Πάνελ',sidebar:'Πλευρική λίστα μαθημάτων',planner:'Planner',help:'Βοήθεια',presets:'Αποθηκευμένες διατάξεις',name:'Όνομα διάταξης',save:'Αποθήκευση προτύπου',load:'Φόρτωση προτύπου',remove:'Διαγραφή προτύπου',reset:'Επαναφορά διάταξης',saveCurrent:'Αποθήκευση διάταξης',reload:'Επαναφόρτωση διάταξης',saved:'Η διάταξη αποθηκεύτηκε τοπικά',unsaved:'Η διάταξη δεν έχει αποθηκευτεί',loading:'Φόρτωση διάταξης',error:'Αποτυχία αποθήκευσης· επανάληψη ή επαναφόρτωση',conflict:'Η διάταξη άλλαξε αλλού· απαιτείται επαναφόρτωση',unsupported:'Η παλιά διάταξη διατηρείται· ρητή επαναφορά για αντικατάσταση',pending:'Αναμένεται ολοκλήρωση ενεργής εργασίας του planner',exitUnsaved:'Έξοδος χωρίς αποθήκευση της διάταξης;',limit:'Μέγιστος αριθμός προβολών',choose:'Επιλογή διάταξης',confirm:'Αντικατάσταση της τρέχουσας διάταξης;',delete:'Διαγραφή αυτού του προτύπου;',unavailable:'Μη διαθέσιμες διατάξεις',document:'Έγγραφο',renderer:'Η προβολή εγγράφου δεν είναι ακόμη διαθέσιμη',source:'Δεσμευμένη πηγή'}};
const dw=k=>dockWords[lang][k]||k;
let dockFocus=null,dockSidebar=true,dockDrag=null,dockReady=false,dockDirty=false,dockTimer=0,dockWriting=null,dockBlocked=false,dockRevision=null,dockPresets=[],dockUnavailable=0,dockMessage='loading',dockPresetBusy=false,dockTouched=false;
const dockTabs=()=>groups.flatMap(g=>g.tabs);
let dockNativeCancel=null;
const dockVisible=g=>g.tabs.filter(t=>t.visible!==false&&!t.detached);
function dockNew(kind,ref=null){let id;do{id='view-'+(++serial);}while(dockTabs().some(t=>t.id===id));return {id,kind,course:kind==='course'?ref:null,ref:kind==='document'?ref:null,visible:true,year:'',period:'',page:1,zoom:100};}
function dockNormalize(){
    for(const g of groups){const tabs=dockVisible(g);if(!tabs.some(t=>t.id===g.active))g.active=tabs.at(-1)?.id??null;}
    if(!groups.some(g=>g.active!==null)){
        let t=dockTabs().find(t=>t.kind==='home'&&!t.detached)||dockTabs().find(t=>!t.detached);
        if(!t){t=dockNew('home');groups[0].tabs.push(t);}
        t.visible=true;groups.find(g=>g.tabs.includes(t)).active=t.id;
    }
    if(maximized!==null&&!groups[maximized]?.active)maximized=null;
    if(maximized!==null)dockFocus=groups[maximized].active;
    else if(dockFocus===null||!groups.some(g=>g.active===dockFocus))dockFocus=groups.find(g=>g.active!==null).active;
}
function dockOpen(kind,ref=null,selection=null){
    let t=['home','planner','help'].includes(kind)?dockTabs().find(v=>v.kind===kind):null;
    if(t){t.visible=true;const g=groups.find(g=>g.tabs.includes(t));g.active=t.id;}
    else{if(dockTabs().length>=32){dockMessage='limit';dockStatus();return;}t=dockNew(kind,ref);groups[0].tabs.push(t);groups[0].active=t.id;}
    if(kind==='course'&&selection){t.year=selection.year||'';t.period=selection.period||'';}
    dockFocus=t.id;maximized=null;dockNormalize();render();dockChanged();
}
function dockMove(id,target,before=null){
    const from=groups.find(g=>g.tabs.some(t=>t.id===id)),to=groups[target];if(!from||!to||before===id)return false;
    const t=from.tabs.find(t=>t.id===id);if(t.visible===false||t.detached)return false;
    from.tabs=from.tabs.filter(v=>v!==t);if(from.active===id)from.active=null;
    const index=before===null?-1:to.tabs.findIndex(v=>v.id===before);to.tabs.splice(index<0?to.tabs.length:index,0,t);to.active=id;dockFocus=id;maximized=null;dockNormalize();render();dockChanged();return true;
}
function dockActivate(i,id){groups[i].active=id;dockFocus=id;dockNormalize();render();dockChanged();}
function dockClose(i,t){if(windowRecords.has(t.id)){windowStatus('returnFirst');return;}windowHints.delete(t.id);if(t.planner?.pending){dockMessage='pending';dockStatus();return;}if(t.kind==='planner'&&!plannerMayClose(t))return;groups[i].tabs=groups[i].tabs.filter(v=>v!==t);groups[i].active=null;maximized=null;dockNormalize();render();dockChanged();}
function dockToggle(kind){const tabs=dockTabs().filter(t=>t.kind===kind);if(!tabs.length){dockOpen(kind);return;}const show=!tabs.some(t=>t.visible!==false);for(const t of tabs)t.visible=show;if(show){const t=tabs[0];groups.find(g=>g.tabs.includes(t)).active=t.id;dockFocus=t.id;maximized=null;}dockNormalize();render();dockChanged();}
function dockSnapshot(name='Current'){
    dockNormalize();const snapshot={schema_version:2,name,views:dockTabs().map(t=>({id:t.id,kind:t.kind,ref:t.kind==='course'?t.course:t.kind==='document'?t.ref:null,visible:t.visible!==false,year:t.year,period:t.period,page:t.page,zoom:t.zoom})),groups:groups.map(g=>({tabs:g.tabs.map(t=>t.id),active:g.active})),split:Number($('split').value),maximized,active_view:dockFocus,sidebar_visible:dockSidebar};
    // A persisted snapshot is always restorable as docked tabs, even if popups are blocked.
    for(let i=0;i<2;i++){const g=snapshot.groups[i];if(!g.active)g.active=groups[i].tabs.filter(t=>t.visible!==false).at(-1)?.id??null;}
    const floating=[...windowHints].filter(([id])=>dockTabs().some(t=>t.id===id)).map(([id,geometry])=>({id,...geometry}));
    if(floating.length){snapshot.schema_version=3;snapshot.floating=floating;}
    return snapshot;
}
function dockRestore(value){
    if(![2,3].includes(value?.schema_version)||!Array.isArray(value.views)||value.groups?.length!==2)throw Error('unsupported layout');
    const views=new Map(value.views.map(v=>[v.id,{id:v.id,kind:v.kind,course:v.kind==='course'?v.ref:null,ref:v.kind==='document'?v.ref:null,visible:v.visible,year:v.year,period:v.period,page:v.page,zoom:v.zoom}]));
    const next=value.groups.map(g=>({tabs:g.tabs.map(id=>{const t=views.get(id);if(!t)throw Error('missing view');return t;}),active:g.active}));
    for(let i=0;i<2;i++){groups[i].tabs=next[i].tabs;groups[i].active=next[i].active;}
    windowHints.clear();for(const hint of value.floating||[]){const {id,...geometry}=hint;windowHints.set(id,geometry);}
    dockFocus=value.active_view;dockSidebar=value.sidebar_visible;maximized=value.maximized;serial=0;$('split').value=String(value.split);document.documentElement.style.setProperty('--split',value.split+'%');dockNormalize();render();
}
function dockStatus(){const e=$('dock-status');if(e)e.textContent=dw(dockMessage)+(dockUnavailable?' · '+dw('unavailable')+': '+dockUnavailable:'');}
function dockChanged(){if(childNonce){childChanged();return;}dockTouched=true;if(!dockReady)return;dockDirty=true;if(dockBlocked){dockStatus();return;}dockMessage='unsaved';dockStatus();clearTimeout(dockTimer);dockTimer=setTimeout(()=>{dockFlush();},300);}
async function dockFlush(){
    clearTimeout(dockTimer);if(!dockReady||dockBlocked)return !dockDirty;if(dockPresetBusy)return false;
    if(dockWriting){const ok=await dockWriting;return ok&&(!dockDirty||await dockFlush());}
    if(!dockDirty)return true;dockDirty=false;const value=dockSnapshot();
    dockWriting=(async()=>{try{const row=await api('/api/layout',{id:'current-layout',expected:dockRevision,value});dockRevision=row.revision;dockMessage=dockDirty?'unsaved':'saved';return true;}catch(e){dockDirty=true;dockBlocked=e.status===409;dockMessage=dockBlocked?'conflict':'error';return false;}finally{dockStatus();}})();
    const ok=await dockWriting;dockWriting=null;if(ok&&dockDirty&&!dockPresetBusy){clearTimeout(dockTimer);dockTimer=setTimeout(()=>{dockFlush();},300);}return ok&&!dockDirty;
}
function dockMayReplace(){if(windowRecords.size){windowStatus('returnFirst');return false;}if(dockTabs().some(t=>t.planner?.pending)){dockMessage='pending';dockStatus();return false;}return !dockTabs().some(t=>t.kind==='planner'&&!plannerMayClose(t))&&confirm(dw('confirm'));}
async function dockLoadState(initial=false){
    if(!initial&&!dockMayReplace())return;clearTimeout(dockTimer);if(dockWriting)await dockWriting;
    try{const result=await (initial?bootstrapAPI('/api/layout'):api('/api/layout'));dockRevision=result.revision;dockPresets=result.presets;dockUnavailable=result.unavailable;dockReady=true;dockBlocked=result.status==='unsupported';dockDirty=false;dockMessage=dockBlocked?'unsupported':'saved';if(!initial||!dockTouched)dockRestore(result.current);else{dockDirty=true;dockBlocked=true;dockMessage='conflict';}}
    catch{dockReady=false;dockBlocked=true;dockMessage='error';}dockToolbarUpdate();dockStatus();
}
async function dockSavePreset(){
    const name=$('layout-name').value.trim();if(!name||!dockReady||dockBlocked||dockPresetBusy||!await dockFlush())return;dockPresetBusy=true;dockToolbarUpdate();
    try{const row=await api('/api/layout',{id:crypto.randomUUID(),expected:null,value:dockSnapshot(name)});dockPresets.push(row);$('layout-name').value='';dockMessage='saved';dockToolbarUpdate();$('layout-presets').value=row.entity_id;}
    catch{dockMessage='error';}finally{dockPresetBusy=false;dockToolbarUpdate();dockStatus();if(dockDirty)dockChanged();}
}
async function dockDeletePreset(){const row=dockPresets.find(r=>r.entity_id===$('layout-presets').value);if(!row||dockPresetBusy||!confirm(dw('delete'))||!await dockFlush())return;dockPresetBusy=true;dockToolbarUpdate();try{await api('/api/layout',{id:row.entity_id,expected:row.revision,value:null});dockPresets=dockPresets.filter(r=>r!==row);dockMessage='saved';}catch{dockMessage='error';}finally{dockPresetBusy=false;dockToolbarUpdate();dockStatus();if(dockDirty)dockChanged();}}
function dockLoadPreset(){const row=dockPresets.find(r=>r.entity_id===$('layout-presets').value);if(!row||!dockMayReplace())return;dockRestore(row.value);dockChanged();}
function dockReset(){if(!dockReady||!dockMayReplace())return;if(dockBlocked&&dockMessage==='conflict')return;dockBlocked=false;windowHints.clear();groups.forEach(g=>{g.tabs=[];g.active=null;});dockSidebar=true;maximized=null;serial=0;$('split').value='50';document.documentElement.style.setProperty('--split','50%');dockFocus=null;dockOpen('home');}
function dockToolbar(){
    const menu=node('details');menu.id='view-menu';const summary=node('summary');summary.dataset.dockLabel='view';menu.append(summary);const body=node('div');body.className='view-menu-body';menu.append(body);
    const heading=node('strong');heading.dataset.dockLabel='panels';body.append(heading);
    for(const [id,label,fn] of [['toggle-sidebar','sidebar',()=>{dockSidebar=!dockSidebar;render();dockChanged();}],['toggle-planner','planner',()=>dockToggle('planner')],['toggle-help','help',()=>dockToggle('help')]]){const b=button('',fn);b.id=id;b.dataset.dockLabel=label;body.append(b);}
    const label=node('label');label.htmlFor='layout-presets';label.dataset.dockLabel='presets';const presets=node('select');presets.id='layout-presets';body.append(label,presets);
    const name=node('input');name.id='layout-name';name.maxLength=100;body.append(name);
    const actions=node('div');actions.className='view-menu-actions';for(const [id,label,fn] of [['save-layout','save',dockSavePreset],['load-layout','load',dockLoadPreset],['delete-layout','remove',dockDeletePreset],['reset-layout','reset',dockReset],['save-current','saveCurrent',dockFlush],['reload-layout','reload',()=>dockLoadState()]]){const b=button('',fn);b.id=id;b.dataset.dockLabel=label;actions.append(b);}body.append(actions);
    const status=node('span');status.id='dock-status';status.setAttribute('role','status');document.querySelector('.toolbar').append(menu,status);
}
function dockToolbarUpdate(){if(!$('view-menu'))return;document.querySelectorAll('[data-dock-label]').forEach(e=>e.textContent=dw(e.dataset.dockLabel));$('layout-name').placeholder=dw('name');$('layout-name').setAttribute('aria-label',dw('name'));const p=$('layout-presets'),old=p.value;p.replaceChildren(...select([['',dw('choose')],...dockPresets.map(r=>[r.entity_id,r.value.name])],old,()=>{}).children);p.value=old;for(const id of ['save-layout','load-layout','delete-layout','save-current'])$(id).disabled=!dockReady||dockBlocked||dockPresetBusy;$('reset-layout').disabled=!dockReady||dockPresetBusy||(dockBlocked&&dockMessage==='conflict');$('reload-layout').disabled=dockPresetBusy;for(const [id,on] of [['toggle-sidebar',dockSidebar],['toggle-planner',dockTabs().some(t=>t.kind==='planner'&&t.visible!==false)],['toggle-help',dockTabs().some(t=>t.kind==='help'&&t.visible!==false)]])$(id).setAttribute('aria-pressed',String(on));dockStatus();}
function dockTitle(t){return t.kind==='course'?(data?.courses.find(c=>c.id===t.course)?.title||tr('unknown')):t.kind==='document'?dw('document')+' · '+t.ref.path.split('/').at(-1):tr(t.kind);}
function dockDocument(panel,t){pdfPanel(panel,t);}
function nativeTabDrag(button,t){
    // Pointer capture preserves the release outside the app surface; no popup
    // user-activation tricks or browser-global drag-to-new-tab behavior.
    let drag=null,ghost=null,suppress=false;
    button.draggable=false;
    const cleanup=()=>{if(!drag)return;const pointer=drag.pointer;drag=null;dockNativeCancel=null;if(button.hasPointerCapture(pointer))button.releasePointerCapture(pointer);ghost?.remove();ghost=null;$('docks').classList.remove('dragging');document.removeEventListener('keydown',escape,true);};
    const escape=e=>{if(e.key==='Escape'&&drag){e.preventDefault();suppress=drag.active;cleanup();render();}};
    button.addEventListener('click',e=>{if(suppress){suppress=false;e.preventDefault();e.stopImmediatePropagation();}},true);
    button.addEventListener('pointerdown',e=>{if(e.button!==0||!e.isPrimary||!windowCanDetach(t))return;dockNativeCancel?.();drag={pointer:e.pointerId,x:e.screenX,y:e.screenY,active:false};suppress=false;try{button.setPointerCapture(e.pointerId);}catch{drag=null;return;}dockNativeCancel=cleanup;document.addEventListener('keydown',escape,true);});
    button.addEventListener('pointermove',e=>{if(!drag||e.pointerId!==drag.pointer)return;if(!drag.active&&Math.hypot(e.screenX-drag.x,e.screenY-drag.y)<9)return;if(!drag.active){drag.active=true;suppress=true;ghost=node('div',dockTitle(t));ghost.className='native-drag-ghost';document.body.append(ghost);$('docks').classList.add('dragging');$('left').hidden=$('right').hidden=false;}ghost.style.left=Math.max(5,e.clientX+14)+'px';ghost.style.top=Math.max(5,e.clientY+12)+'px';});
    button.addEventListener('pointerup',e=>{if(!drag||e.pointerId!==drag.pointer)return;const active=drag.active;cleanup();if(!active)return;e.preventDefault();const x=e.screenX,y=e.screenY,outside=x<window.screenX||x>window.screenX+window.outerWidth||y<window.screenY||y>window.screenY+window.outerHeight;if(outside){windowDetach(t,{x:boundedInt(Math.round(x-150),-32768,32768,0),y:boundedInt(Math.round(y-30),-32768,32768,0),width:960,height:720});render();return;}const hit=document.elementFromPoint(e.clientX,e.clientY),dock=hit?.closest('#docks section'),before=hit?.closest('[data-view]')?.dataset.view??null;if(dock&&dockMove(t.id,dock.id==='right'?1:0,before))return;render();});
    button.addEventListener('pointercancel',()=>{if(drag){suppress=drag.active;cleanup();render();}});
    button.addEventListener('lostpointercapture',()=>{if(drag){suppress=drag.active;cleanup();render();}});
}
function dockEndDrag(e){const id=dockDrag;dockDrag=null;$('docks').classList.remove('dragging');const t=dockTabs().find(v=>v.id===id);const x=e?.screenX,y=e?.screenY;const outside=Number.isFinite(x)&&Number.isFinite(y)&&(x!==0||y!==0)&&(x<window.screenX||x>window.screenX+window.outerWidth||y<window.screenY||y>window.screenY+window.outerHeight);if(windowNative&&t&&outside&&e.dataTransfer?.dropEffect==='none'&&windowCanDetach(t))windowDetach(t,{x:boundedInt(Math.round(x-150),-32768,32768,0),y:boundedInt(Math.round(y-30),-32768,32768,0),width:960,height:720});render();}
function dockDrop(e,i,before=null){if(!dockDrag){nativeDrop(e,i,before);return;}e.preventDefault();e.stopPropagation();const id=dockDrag;dockDrag=null;$('docks').classList.remove('dragging');if(!dockMove(id,i,before))render();}
function dockRender(){
    dockNativeCancel?.();
    dockNormalize();const oldFocus=document.activeElement;const focusId=oldFocus?.dataset?.view;const action=oldFocus?.dataset?.dockAction,actionView=oldFocus?.dataset?.actionView;const panelView=oldFocus?.closest?.('.panel')?.dataset?.panelView,field=oldFocus?.getAttribute?.('aria-label');
    for(let i=0;i<2;i++){
        const dock=$(i?'right':'left'),g=groups[i],visible=dockVisible(g),t=visible.find(v=>v.id===g.active);
        dock.hidden=(maximized!==null&&maximized!==i)||!t;dock.ondragover=e=>{if(dockDrag||nativeDropType(e)){e.preventDefault();e.dataTransfer.dropEffect='move';}};dock.ondrop=e=>dockDrop(e,i);dock.onfocusin=()=>{if(g.active&&dockFocus!==g.active&&(maximized===null||maximized===i)){dockFocus=g.active;dockChanged();}};
        if(dock.hidden){stopMotion(dock);dock.replaceChildren();dock.panel=null;dock.key=null;continue;}
        const key=[t,lang,data,t.year,t.period,connected,active,reading,staticHome],same=dock.key?.every((v,j)=>v===key[j]);
        const tabs=node('div');tabs.className='tabs';for(const v of visible){const b=button(dockTitle(v),()=>dockActivate(i,v.id));b.dataset.view=v.id;b.setAttribute('aria-pressed',String(v===t));b.draggable=true;b.ondragstart=e=>{dockDrag=v.id;e.dataTransfer.setData('application/x-desmou-view',v.id);e.dataTransfer.effectAllowed='move';$('docks').classList.add('dragging');$('left').hidden=$('right').hidden=false;};b.ondragover=e=>{if(dockDrag)e.preventDefault();};b.ondrop=e=>dockDrop(e,i,v.id);b.ondragend=dockEndDrag;if(windowNative&&windowCanDetach(v))nativeTabDrag(b,v);tabs.append(b);}
        const actions=node('div');actions.className='tabs dock-actions';for(const [id,fn] of [['move',()=>dockMove(t.id,1-i)],['max',()=>{maximized=maximized===i?null:i;dockFocus=t.id;render();dockChanged();}],['close',()=>dockClose(i,t)]]){const b=button(tr(id),fn);b.dataset.dockAction=id;b.dataset.actionView=t.id;actions.append(b);}
        if(windowCanDetach(t)){const b=button(ww('detach'),()=>windowDetach(t));b.dataset.dockAction='detach';b.dataset.actionView=t.id;actions.append(b);}
        if(!same||!dock.panel){stopMotion(dock);const panel=node('div');panel.className='panel';panel.dataset.panelView=t.id;dock.panel=panel;dock.key=key;dock.replaceChildren(tabs,actions,panel);if(t.kind==='home'){home(panel);dock.cleanup=panel.cleanup;}else if(t.kind==='help')helpPanel(panel);else if(t.kind==='planner')plannerPanel(panel,t);else if(t.kind==='document'){dockDocument(panel,t);dock.cleanup=panel.cleanup;}else coursePanel(panel,t);}
        else{dock.replaceChild(tabs,dock.firstChild);dock.replaceChild(actions,dock.children[1]);}
    }
    $('docks').classList.toggle('single',maximized!==null||groups.some(g=>!g.active));const sidebar=document.querySelector('aside');sidebar.hidden=!dockSidebar;document.querySelector('.layout').classList.toggle('sidebar-hidden',!dockSidebar);dockToolbarUpdate();windowMenuUpdate();
    if(oldFocus&&!oldFocus.isConnected){let next=[...document.querySelectorAll('[data-view]')].find(b=>b.dataset.view===focusId);if(!next&&action)next=[...document.querySelectorAll('[data-dock-action]')].find(b=>b.dataset.dockAction===action&&b.dataset.actionView===actionView);if(!next&&panelView&&field){const panel=[...document.querySelectorAll('[data-panel-view]')].find(p=>p.dataset.panelView===panelView);next=[...(panel?.querySelectorAll('[aria-label]')||[])].find(e=>e.getAttribute('aria-label')===field);}if(!next&&(action||focusId))next=[...document.querySelectorAll('[data-view]')].find(b=>b.dataset.view===dockFocus);next?.focus({preventScroll:true});}
}
