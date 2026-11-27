'use strict';
// Main window owns placement and saved layout. Detached windows never write the layout.
const windowRecords=new Map(),windowHints=new Map(),windowLimit=4;
let windowClosing=false,childView=null,childParent=null,childKey=null,childTimer=null,childLast=null,childReturning=false;
let windowNative=false,nativePolling=false,nativeDrag=null,nativeFocus=0,nativeWrites=null,nativeErrors=0,nativeChildPolling=false;
const windowWords={en:{menu:'Windows / open views',detach:'Open in separate window',dock:'Return to dock',focus:'Focus',saved:'Reopen saved window',opening:'Opening',floating:'Separate window',tab:'Tab',hidden:'Hidden tab',failed:'Window unavailable; view retained in dock',returnFirst:'Return separate windows to dock before replacing the layout',limit:'Four separate windows maximum',waiting:'Waiting for main workspace',closed:'Main workspace unavailable'},el:{menu:'Παράθυρα / ανοιχτές προβολές',detach:'Άνοιγμα σε ξεχωριστό παράθυρο',dock:'Επιστροφή στο dock',focus:'Εστίαση',saved:'Άνοιγμα αποθηκευμένου παραθύρου',opening:'Ανοίγει',floating:'Ξεχωριστό παράθυρο',tab:'Καρτέλα',hidden:'Κρυφή καρτέλα',failed:'Το παράθυρο δεν άνοιξε· η προβολή παραμένει στο dock',returnFirst:'Επιστρέψτε τα παράθυρα στο dock πριν αλλάξετε διάταξη',limit:'Έως τέσσερα ξεχωριστά παράθυρα',waiting:'Αναμονή κεντρικού χώρου εργασίας',closed:'Ο κεντρικός χώρος εργασίας δεν είναι διαθέσιμος'}};
const ww=k=>windowWords[lang][k]||k;
windowWords.en.returning='Returning to dock';windowWords.el.returning='Επιστρέφει στο dock';
windowWords.en.returned='View returned to dock';windowWords.el.returned='Η προβολή επέστρεψε στο dock';
windowWords.en.returnSlow='Window has not acknowledged return; view remains separate. Retry or close it normally.';windowWords.el.returnSlow='Δεν επιβεβαιώθηκε η επιστροφή· η προβολή παραμένει ξεχωριστή. Δοκιμάστε ξανά ή κλείστε το παράθυρο.';
const windowCanDetach=t=>connected&&['course','document'].includes(t.kind)&&t.visible!==false&&!t.detached;
const boundedInt=(v,min,max,fallback)=>Number.isSafeInteger(v)?Math.max(min,Math.min(max,v)):fallback;
function windowGeometry(){return {x:boundedInt(window.screenX,-32768,32768,0),y:boundedInt(window.screenY,-32768,32768,0),width:boundedInt(window.outerWidth,320,8192,960),height:boundedInt(window.outerHeight,240,8192,720)};}
function windowFeatures(h){
    const s=window.screen,w=Math.max(320,Math.min(h?.width||960,s.availWidth||960)),height=Math.max(240,Math.min(h?.height||720,s.availHeight||720));
    const left=s.availLeft||0,top=s.availTop||0;
    return 'popup=yes,width='+w+',height='+height+',left='+Math.max(left,Math.min(h?.x??left,left+Math.max(0,(s.availWidth||w)-w)))+',top='+Math.max(top,Math.min(h?.y??top,top+Math.max(0,(s.availHeight||height)-height)));
}
function windowStatus(key){const e=$('window-status');if(e)e.textContent=ww(key);}
function windowMenuUpdate(){
    const list=$('window-list');if(!list)return;$('window-summary').textContent=ww('menu')+' ('+dockTabs().length+')';
    const old=document.activeElement?.dataset?.windowAction,oldId=document.activeElement?.dataset?.windowId;
    list.replaceChildren();
    for(const t of dockTabs()){
        const rec=windowRecords.get(t.id),row=node('div');row.className='window-row';row.dataset.windowView=t.id;
        const state=rec?(rec.requestedAt?'returning':rec.ready?'floating':'opening'):t.visible===false?'hidden':'tab';
        const focus=button(dockTitle(t)+' · '+ww(state),()=>{
            if(rec){if(rec.native){api('/api/windows/focus',{id:t.id}).catch(()=>windowStatus('failed'));}else try{rec.win.focus();}catch{windowStatus('failed');}return;}
            const i=groups.findIndex(g=>g.tabs.includes(t));if(i<0)return;t.visible=true;maximized=null;dockActivate(i,t.id);
        });focus.dataset.windowAction='focus';focus.dataset.windowId=t.id;row.append(focus);
        if(rec){const b=button(ww('dock'),()=>rec.native?nativeRequestReturn(rec):windowRedock(rec));b.dataset.windowAction='dock';b.dataset.windowId=t.id;row.append(b);}
        else if(windowCanDetach(t)){const b=button(ww(windowHints.has(t.id)?'saved':'detach'),()=>windowDetach(t));b.dataset.windowAction='detach';b.dataset.windowId=t.id;row.append(b);}
        list.append(row);
    }
    if(old&&oldId)for(const b of list.querySelectorAll('button'))if(b.dataset.windowAction===old&&b.dataset.windowId===oldId)b.focus({preventScroll:true});
}
function windowDetach(t,geometry=null){
    if(!windowCanDetach(t)||windowRecords.has(t.id))return;
    if(windowRecords.size>=windowLimit||(!windowHints.has(t.id)&&windowHints.size>=windowLimit)){windowStatus('limit');return;}
    if(windowNative){nativeDetach(t,geometry);return;}
    const nonce=crypto.randomUUID().replaceAll('-','');let popup;
    try{popup=window.open(location.origin+'/#popout:'+nonce,'_blank',windowFeatures(windowHints.get(t.id)));}catch{}
    if(!popup){windowStatus('failed');return;}
    windowRecords.set(t.id,{win:popup,nonce,t,deadline:performance.now()+15000,handed:false,ready:false});
    windowMenuUpdate();
}
function nativeView(t){return {id:t.id,kind:t.kind,ref:t.kind==='course'?t.course:t.ref,visible:true,year:t.year,period:t.period,page:t.page,zoom:t.zoom};}
async function nativeRecover(){
    if(!windowNative)return;
    try{const result=await api('/api/windows');for(const row of result.windows){const t=dockTabs().find(v=>v.id===row.view.id);if(t)windowUpdate({t},row);await api('/api/windows/close',{id:row.view.id}).catch(e=>{if(e.status!==404)throw e;});}render();}catch{windowStatus('failed');}
}
async function nativeDetach(t,geometry){
    const rec={native:true,t,ready:false,pending:true};windowRecords.set(t.id,rec);windowMenuUpdate();
    try{const response=await api('/api/windows/create',{view:nativeView(t),geometry:geometry||windowHints.get(t.id)||{x:window.screenX+40,y:window.screenY+40,width:960,height:720},lang});rec.drag=response.drag;rec.pending=false;}
    catch{windowRecords.delete(t.id);windowStatus('failed');windowMenuUpdate();}
}
async function nativePoll(){
    if(!windowNative||windowClosing||nativePolling||!windowRecords.size)return;nativePolling=true;
    try{
        const result=await api('/api/windows');
        for(const rec of [...windowRecords.values()]){
            if(!rec.native||rec.pending||rec.returning||rec.requesting)continue;
            const row=result.windows.find(w=>w.view.id===rec.t.id);
            if(!row){windowRedock(rec,true);continue;}
            if(row.state==='active'){
                windowUpdate(rec,row);if(!rec.ready){rec.ready=true;rec.t.detached=true;maximized=null;render();dockChanged();}
                if(rec.requestedAt&&performance.now()-rec.requestedAt>10000){rec.requestedAt=null;windowStatus('returnSlow');windowMenuUpdate();}
                if(row.open){const result=await api('/api/windows/consume',{id:rec.t.id});const r=result.ref;if(r&&data?.snapshot===r.snapshot&&data.artifacts.some(a=>a.path===r.path&&a.blob===r.blob))dockOpen('document',r);}
            }else if(row.state==='closed'){windowUpdate(rec,row);windowRedock(rec,!rec.ready,rec.destination);}
        }
    }catch{windowStatus('failed');}finally{nativePolling=false;}
}
async function nativeRequestReturn(rec,destination=null){
    if(rec.pending||rec.returning||rec.requesting)return;
    rec.requesting=true;
    try{
        const row=await api('/api/windows/return',{id:rec.t.id,...(destination?{drag:destination.drag}:{})});
        rec.destination=destination||rec.destination;
        if(row.state!=='active'){windowUpdate(rec,row);await windowRedock(rec,!rec.ready,rec.destination);}
        else{rec.requestedAt=performance.now();windowStatus('returning');windowMenuUpdate();}
    }catch{windowStatus('failed');}finally{rec.requesting=false;}
}
async function windowRedock(rec,failed=false,destination=null){
    if(windowRecords.get(rec.t.id)!==rec)return;
    if(rec.native){
        if(rec.returning)return;rec.returning=true;
        try{const row=await api('/api/windows/close',{id:rec.t.id});windowUpdate(rec,row);}
        catch(e){if(e.status!==404){rec.returning=false;windowStatus('failed');return;}}
    }
    windowRecords.delete(rec.t.id);if(!failed)windowHints.delete(rec.t.id);
    try{rec.win.close();}catch{}
    rec.t.detached=false;rec.t.visible=true;
    const i=groups.findIndex(g=>g.tabs.includes(rec.t));
    if(i>=0){groups[i].active=rec.t.id;dockFocus=rec.t.id;maximized=null;render();dockChanged();}
    if(destination)dockMove(rec.t.id,destination.target,destination.before);
    windowStatus(failed?'failed':'returned');
}
function windowUpdate(rec,msg){
    const t=rec.t,v=msg.view,h=msg.geometry;if(!v||!h||v.id!==t.id)return false;
    const page=boundedInt(v.page,1,100000,t.page),zoom=boundedInt(v.zoom,10,1000,t.zoom);
    const year=typeof v.year==='string'&&/^(?:[0-9]{4}|\?|)$/.test(v.year)?v.year:t.year;
    const period=typeof v.period==='string'&&v.period.length<=80&&!/[\x00-\x1f\x7f]/.test(v.period)?v.period:t.period;
    const geometry={x:boundedInt(h.x,-32768,32768,0),y:boundedInt(h.y,-32768,32768,0),width:boundedInt(h.width,320,8192,960),height:boundedInt(h.height,240,8192,720)};
    const previous=windowHints.get(t.id);
    let changed=JSON.stringify(previous)!==JSON.stringify(geometry);
    windowHints.set(t.id,geometry);
    if(t.kind==='document'){changed=changed||t.page!==page||t.zoom!==zoom;t.page=page;t.zoom=zoom;}
    if(t.kind==='course'){changed=changed||t.year!==year||t.period!==period;t.year=year;t.period=period;}
    if(changed)dockChanged();return true;
}
function windowMainBoot(){
    const menu=node('details');menu.id='window-menu';const summary=node('summary');summary.id='window-summary';menu.append(summary);
    const body=node('div');body.className='view-menu-body';const list=node('div');list.id='window-list';const status=node('span');status.id='window-status';status.setAttribute('role','status');body.append(list,status);menu.append(body);document.querySelector('.toolbar').append(menu);
    window.addEventListener('message',event=>{
        if(windowClosing||event.origin!==location.origin)return;
        const m=event.data;if(!m||m.channel!=='desmou-window')return;
        const rec=[...windowRecords.values()].find(r=>r.win===event.source&&r.nonce===m.nonce);
        if(!rec)return;
        if(m.type==='hello'&&!rec.handed&&performance.now()<=rec.deadline){
            if(!dockTabs().includes(rec.t)){windowRedock(rec,true);return;}rec.handed=true;rec.t.detached=true;maximized=null;
            windowHints.set(rec.t.id,windowHints.get(rec.t.id)||{x:0,y:0,width:960,height:720});
            render();dockChanged();
            rec.win.postMessage({channel:'desmou-window',type:'init',nonce:rec.nonce,session,lang,view:{...rec.t,detached:false}},location.origin);
        }else if(rec.handed&&m.type==='ready'&&!rec.ready){
            if(!windowUpdate(rec,m))return;rec.ready=true;windowMenuUpdate();
        }else if(rec.ready&&m.type==='state'){windowUpdate(rec,m);}
        else if(rec.ready&&m.type==='return'){windowUpdate(rec,m);windowRedock(rec);}
        else if(rec.ready&&m.type==='open'&&m.kind==='document'){
            const r=m.ref;if(r&&data?.artifacts.some(a=>a.path===r.path&&a.blob===r.blob)&&data.snapshot===r.snapshot)dockOpen('document',{snapshot:r.snapshot,path:r.path,blob:r.blob});
        }
    });
    setInterval(()=>{
        if(windowClosing)return;
        nativePoll();
        for(const rec of [...windowRecords.values()]){
            if(rec.native)continue;
            let closed=true;try{closed=rec.win.closed;}catch{}
            if(closed||(!rec.ready&&performance.now()>rec.deadline))windowRedock(rec,!rec.ready);
        }
    },500);
    window.addEventListener('pagehide',windowShutdown);
}
function windowShutdown(){
    windowClosing=true;for(const rec of windowRecords.values())if(rec.native){fetch('/api/windows/close',{method:'POST',headers:{'X-DesMou-Session':session,'Content-Type':'application/json'},body:JSON.stringify({id:rec.t.id}),keepalive:true,credentials:'omit'}).catch(()=>{});}else try{rec.win.close();}catch{}
    windowRecords.clear();
}
function childSend(type,payload={}){
    if(nativeChild){
        if(type==='state'&&!nativeWrites){nativeWrites=api('/api/window-state',payload).then(row=>{if(row.focus!==nativeFocus){nativeFocus=row.focus;window.focus();}}).catch(()=>{childLast=null;}).finally(()=>{nativeWrites=null;});}
        if(type==='open'&&payload.kind==='document')api('/api/window-open',payload.ref).catch(()=>windowStatus('failed'));
        return;
    }
    if(childParent&&!childParent.closed)childParent.postMessage({channel:'desmou-window',type,nonce:childNonce,...payload},location.origin);
}
function childState(){return {view:{id:childView.id,page:childView.page,zoom:childView.zoom,year:childView.year,period:childView.period},geometry:windowGeometry()};}
function childChanged(){
    if(!childView||childReturning||(nativeChild&&nativeWrites))return;const value=childState(),key=JSON.stringify(value);
    if(key!==childLast){childLast=key;childSend('state',value);}
}
function childRender(){
    if(!childView)return;
    document.title='DesMou — '+dockTitle(childView);$('exit').textContent=ww('dock');
    const target=$('left'),t=childView,key=[t,lang,data,t.year,t.period,connected,active,reading];
    if(childKey?.every((v,i)=>v===key[i]))return;
    stopMotion(target);const panel=node('div');panel.className='panel';panel.dataset.panelView=t.id;target.replaceChildren(panel);childKey=key;
    if(t.kind==='course')coursePanel(panel,t);else{pdfPanel(panel,t);target.cleanup=panel.cleanup;}
}
async function childReturn(){
    if(!childView||childReturning)return;
    childReturning=true;stopMotion($('left'));
    if(nativeChild){try{await nativeWrites;await api('/api/window-return',childState());}catch{childReturning=false;childLast=null;windowStatus('failed');childKey=null;childRender();return;}}
    else childSend('return',childState());session=null;window.close();
}
function nativeDropType(event){return windowNative&&[...windowRecords.values()].some(r=>r.native&&r.ready)&&Array.from(event.dataTransfer?.types||[]).some(t=>t==='application/x-desmou-native-dock'||t==='text/plain');}
function nativeDrop(event,target,before){
    if(!nativeDropType(event))return false;
    const value=event.dataTransfer.getData('application/x-desmou-native-dock')||event.dataTransfer.getData('text/plain');
    const [prefix,id,drag]=value.split('|'),rec=windowRecords.get(id);
    if(prefix!=='DESMOU-DOCK'||!rec?.native||rec.drag!==drag)return false;
    event.preventDefault();event.stopPropagation();nativeRequestReturn(rec,{target,before,drag});return true;
}
async function nativeChildBoot(){
    try{
        const row=await api('/api/window-claim',{});session=row.session;nativeDrag=row.drag;nativeFocus=row.focus;
        const v=row.view;lang=row.lang==='el'?'el':'en';$('lang').value=lang;connected=true;
        // Bootstrap catalogue before mounting the child viewer. Otherwise
        // translate/readCache remounts and cancels the first raster unnecessarily.
        await readCache();childView={...v,course:v.kind==='course'?v.ref:null,ref:v.kind==='document'?v.ref:null};
        const handle=button(lang==='el'?'⇤ Σύρετε στο dock':'⇤ Drag to dock',childReturn);handle.id='native-drag';handle.draggable=true;handle.ondragstart=e=>{const payload='DESMOU-DOCK|'+childView.id+'|'+nativeDrag;e.dataTransfer.setData('application/x-desmou-native-dock',payload);e.dataTransfer.setData('text/plain',payload);e.dataTransfer.effectAllowed='move';childChanged();};document.querySelector('header').insertBefore(handle,$('exit'));
        translate();childTimer=setInterval(async()=>{
            if(childReturning||nativeChildPolling)return;nativeChildPolling=true;
            childChanged();try{const info=await api('/api/window-self');nativeErrors=0;if(info.focus!==nativeFocus){nativeFocus=info.focus;window.focus();}if(info.return_requested)await childReturn();}
            catch(e){if(e.status===403||++nativeErrors>=3){clearInterval(childTimer);stopMotion($('left'));session=null;document.querySelector('#left').textContent=ww('closed');window.close();}}
            finally{nativeChildPolling=false;}
        },500);
        window.addEventListener('pagehide',()=>{clearInterval(childTimer);if(childView&&!childReturning&&session){const body=JSON.stringify(childState());fetch('/api/window-return',{method:'POST',headers:{'X-DesMou-Session':session,'Content-Type':'application/json'},body,keepalive:true,credentials:'omit'}).catch(()=>{});}stopMotion($('left'));session=null;});
    }catch{session=null;$('left').textContent=ww('closed');}
}
function childBoot(){
    document.body.classList.add('detached-workspace');$('docks').classList.add('single');$('right').hidden=true;
    $('left').append(node('p',ww('waiting')));$('exit').disabled=true;
    if(nativeChild){nativeChildBoot();return;}
    if(!/^[0-9a-f]{32}$/.test(childNonce)||!window.opener){$('left').textContent=ww('closed');return;}
    childParent=window.opener;
    const onInit=event=>{
        const m=event.data;if(event.origin!==location.origin||event.source!==childParent||m?.channel!=='desmou-window'||m.nonce!==childNonce||m.type!=='init'||childView)return;
        if(typeof m.session!=='string'||!['course','document'].includes(m.view?.kind))return;
        window.removeEventListener('message',onInit);session=m.session;childView=m.view;lang=m.lang==='el'?'el':'en';$('lang').value=lang;connected=true;
        childSend('ready',childState());translate();readCache();childTimer=setInterval(()=>{
            if(childParent.closed){clearInterval(childTimer);stopMotion($('left'));session=null;window.close();$('left').textContent=ww('closed');return;}childChanged();
        },1000);
    };
    window.addEventListener('message',onInit);
    window.addEventListener('pagehide',()=>{clearInterval(childTimer);if(childView&&!childReturning){stopMotion($('left'));childSend('return',childState());}session=null;});
    childSend('hello');
    setTimeout(()=>{if(!childView){window.removeEventListener('message',onInit);$('left').textContent=ww('closed');}},15000);
}
