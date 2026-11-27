'use strict';
// Main window owns placement and saved layout. Detached windows never write the layout.
const windowRecords=new Map(),windowHints=new Map(),windowLimit=4;
let windowClosing=false,childView=null,childParent=null,childKey=null,childTimer=null,childLast=null,childReturning=false;
const windowWords={en:{menu:'Windows / open views',detach:'Open in separate window',dock:'Return to dock',focus:'Focus',saved:'Reopen saved window',opening:'Opening',floating:'Separate window',tab:'Tab',hidden:'Hidden tab',failed:'Window unavailable; view retained in dock',returnFirst:'Return separate windows to dock before replacing the layout',limit:'Four separate windows maximum',waiting:'Waiting for main workspace',closed:'Main workspace unavailable'},el:{menu:'Παράθυρα / ανοιχτές προβολές',detach:'Άνοιγμα σε ξεχωριστό παράθυρο',dock:'Επιστροφή στο dock',focus:'Εστίαση',saved:'Άνοιγμα αποθηκευμένου παραθύρου',opening:'Ανοίγει',floating:'Ξεχωριστό παράθυρο',tab:'Καρτέλα',hidden:'Κρυφή καρτέλα',failed:'Το παράθυρο δεν άνοιξε· η προβολή παραμένει στο dock',returnFirst:'Επιστρέψτε τα παράθυρα στο dock πριν αλλάξετε διάταξη',limit:'Έως τέσσερα ξεχωριστά παράθυρα',waiting:'Αναμονή κεντρικού χώρου εργασίας',closed:'Ο κεντρικός χώρος εργασίας δεν είναι διαθέσιμος'}};
const ww=k=>windowWords[lang][k]||k;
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
        const state=rec?(rec.ready?'floating':'opening'):t.visible===false?'hidden':'tab';
        const focus=button(dockTitle(t)+' · '+ww(state),()=>{
            if(rec){try{rec.win.focus();}catch{windowStatus('failed');}return;}
            const i=groups.findIndex(g=>g.tabs.includes(t));if(i<0)return;t.visible=true;maximized=null;dockActivate(i,t.id);
        });focus.dataset.windowAction='focus';focus.dataset.windowId=t.id;row.append(focus);
        if(rec){const b=button(ww('dock'),()=>windowRedock(rec));b.dataset.windowAction='dock';b.dataset.windowId=t.id;row.append(b);}
        else if(windowCanDetach(t)){const b=button(ww(windowHints.has(t.id)?'saved':'detach'),()=>windowDetach(t));b.dataset.windowAction='detach';b.dataset.windowId=t.id;row.append(b);}
        list.append(row);
    }
    if(old&&oldId)for(const b of list.querySelectorAll('button'))if(b.dataset.windowAction===old&&b.dataset.windowId===oldId)b.focus({preventScroll:true});
}
function windowDetach(t){
    if(!windowCanDetach(t)||windowRecords.has(t.id))return;
    if(windowRecords.size>=windowLimit||(!windowHints.has(t.id)&&windowHints.size>=windowLimit)){windowStatus('limit');return;}
    const nonce=crypto.randomUUID().replaceAll('-','');let popup;
    try{popup=window.open(location.origin+'/#popout:'+nonce,'_blank',windowFeatures(windowHints.get(t.id)));}catch{}
    if(!popup){windowStatus('failed');return;}
    windowRecords.set(t.id,{win:popup,nonce,t,deadline:performance.now()+15000,handed:false,ready:false});
    windowMenuUpdate();
}
function windowRedock(rec,failed=false){
    if(windowRecords.get(rec.t.id)!==rec)return;
    windowRecords.delete(rec.t.id);if(!failed)windowHints.delete(rec.t.id);
    try{rec.win.close();}catch{}
    rec.t.detached=false;rec.t.visible=true;
    const i=groups.findIndex(g=>g.tabs.includes(rec.t));
    if(i>=0){groups[i].active=rec.t.id;dockFocus=rec.t.id;maximized=null;render();dockChanged();}
    if(failed)windowStatus('failed');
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
        for(const rec of [...windowRecords.values()]){
            let closed=true;try{closed=rec.win.closed;}catch{}
            if(closed||(!rec.ready&&performance.now()>rec.deadline))windowRedock(rec,!rec.ready);
        }
    },500);
    window.addEventListener('pagehide',windowShutdown);
}
function windowShutdown(){
    windowClosing=true;for(const rec of windowRecords.values())try{rec.win.close();}catch{}
    windowRecords.clear();
}
function childSend(type,payload={}){
    if(childParent&&!childParent.closed)childParent.postMessage({channel:'desmou-window',type,nonce:childNonce,...payload},location.origin);
}
function childState(){return {view:{id:childView.id,page:childView.page,zoom:childView.zoom,year:childView.year,period:childView.period},geometry:windowGeometry()};}
function childChanged(){
    if(!childView||childReturning)return;const value=childState(),key=JSON.stringify(value);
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
function childReturn(){
    if(!childView||childReturning)return;
    childReturning=true;stopMotion($('left'));childSend('return',childState());session=null;window.close();
}
function childBoot(){
    document.body.classList.add('detached-workspace');$('docks').classList.add('single');$('right').hidden=true;
    $('left').append(node('p',ww('waiting')));$('exit').disabled=true;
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
