'use strict';
// Mounted viewer state is disposable; page/zoom live on the persistent dock view.
const pdfWords={en:{preview:'Preview PDF',page:'Page',zoom:'Zoom (%)',prev:'Previous page',next:'Next page',out:'Zoom out',in:'Zoom in',retry:'Retry preview',download:'Download pinned PDF',loading:'Rendering cached page…',missing:'PDF is not in the local cache',invalid:'Invalid or corrupt pinned PDF',unavailable:'Preview unavailable (renderer, platform or document limit)',ready:'Cached page ready'},el:{preview:'Προβολή PDF',page:'Σελίδα',zoom:'Μεγέθυνση (%)',prev:'Προηγούμενη σελίδα',next:'Επόμενη σελίδα',out:'Σμίκρυνση',in:'Μεγέθυνση',retry:'Επανάληψη προβολής',download:'Λήψη δεσμευμένου PDF',loading:'Απόδοση αποθηκευμένης σελίδας…',missing:'Το PDF δεν βρίσκεται στην τοπική cache',invalid:'Μη έγκυρο ή αλλοιωμένο δεσμευμένο PDF',unavailable:'Μη διαθέσιμη προβολή (renderer, πλατφόρμα ή όριο εγγράφου)',ready:'Η αποθηκευμένη σελίδα είναι έτοιμη'}};
const pdfWord=k=>pdfWords[lang][k];
const pdfBound=(value,low,high,fallback)=>Number.isSafeInteger(value)?Math.max(low,Math.min(high,value)):fallback;
function pdfPanel(panel,t){
    let controller=null,objectURL=null,pages=null,disposed=false;
    panel.append(node('h2',dockTitle(t)),node('p',dw('source')+': '+t.ref.path));
    const controls=node('div');controls.className='pdf-controls';
    const status=node('p');status.className='pdf-status';status.setAttribute('role','status');
    const viewport=node('div');viewport.className='pdf-viewport';
    const image=node('img');image.alt=pdfWord('preview');image.hidden=true;image.draggable=false;viewport.append(image);
    const input=(key,min,max,value,change)=>{const e=node('input');e.type='number';e.min=String(min);e.max=String(max);e.value=String(value);e.setAttribute('aria-label',pdfWord(key));e.dataset.pdf=key;e.onchange=()=>change(e.valueAsNumber);return e;};
    const page=input('page',1,100000,t.page,v=>change(v,t.zoom));
    const zoom=input('zoom',10,1000,t.zoom,v=>change(t.page,v));
    const control=(key,action)=>{const b=button(pdfWord(key),action);b.dataset.pdf=key;return b;};
    const prev=control('prev',()=>change(t.page-1,t.zoom)),next=control('next',()=>change(t.page+1,t.zoom));
    const out=control('out',()=>change(t.page,t.zoom-25)),inn=control('in',()=>change(t.page,t.zoom+25));
    const retry=control('retry',()=>load());
    const download=control('download',async()=>{if(!connected||active||reading)return;await runJob('/api/public-download',{snapshot:t.ref.snapshot,path:t.ref.path});if(!disposed)load();});
    const counter=node('span');counter.className='pdf-counter';
    controls.append(prev,page,counter,next,out,zoom,inn,retry,download);panel.append(controls,status,viewport);
    function syncControls(){page.value=String(t.page);page.max=String(pages??100000);zoom.value=String(t.zoom);counter.textContent='/ '+(pages??'?');prev.disabled=t.page<=1;next.disabled=pages!==null&&t.page>=pages;out.disabled=t.zoom<=10;inn.disabled=t.zoom>=1000;download.disabled=!connected||!!active||reading;}
    function clearImage(){image.hidden=true;image.removeAttribute('src');if(objectURL){URL.revokeObjectURL(objectURL);objectURL=null;}delete panel.dataset.pdfReady;}
    function change(p,z){const nextPage=pdfBound(p,1,pages??100000,t.page),nextZoom=pdfBound(z,10,1000,t.zoom);if(nextPage===t.page&&nextZoom===t.zoom){syncControls();return;}t.page=nextPage;t.zoom=nextZoom;syncControls();dockChanged();load();}
    function cancelRequest(){
        if(!controller)return;
        const previous=controller;controller=null;
        fetch('/api/pdf-cancel',{method:'POST',headers:{'X-DesMou-Session':session,'Content-Type':'application/json'},credentials:'omit',cache:'no-store',keepalive:true,body:JSON.stringify({request_id:previous.requestId})}).catch(()=>{});
        previous.abort();
    }
    async function load(){
        if(disposed)return;
        cancelRequest();const request=new AbortController();request.requestId=crypto.randomUUID().replaceAll('-','');controller=request;
        clearImage();syncControls();status.textContent=pdfWord('loading');
        const requestedPage=t.page,requestedZoom=t.zoom;
        const current=()=>!disposed&&controller===request&&!request.signal.aborted;
        try{
            let response;const deadline=performance.now()+15000;
            do{
                if(!current())return;
                response=await fetch('/api/pdf-preview',{method:'POST',headers:{'X-DesMou-Session':session,'Content-Type':'application/json'},credentials:'omit',cache:'no-store',signal:request.signal,body:JSON.stringify({ref:t.ref,page:requestedPage,zoom:requestedZoom,request_id:request.requestId})});
                if(response.status!==429)break;
                await new Promise(resolve=>setTimeout(resolve,200));
            }while(performance.now()<deadline);
            if(!current())return;
            if(!response.ok){status.textContent=pdfWord(response.status===404?'missing':response.status===400?'invalid':'unavailable');return;}
            const count=Number(response.headers.get('X-DesMou-Pages')),actual=Number(response.headers.get('X-DesMou-Page'));
            if(!Number.isSafeInteger(count)||count<1||count>100000||actual!==Math.min(requestedPage,count)||response.headers.get('Content-Type')!=='image/png')throw Error('invalid raster response');
            const blob=await response.blob();if(!current())return;
            if(blob.size<8||blob.size>32*1024*1024)throw Error('invalid raster length');
            objectURL=URL.createObjectURL(blob);image.src=objectURL;
            await image.decode();if(!current())return;
            pages=count;if(t.page!==actual){t.page=actual;dockChanged();}syncControls();image.hidden=false;status.textContent=pdfWord('ready');panel.dataset.pdfReady=actual+':'+requestedZoom;
        }catch{if(current()){clearImage();status.textContent=pdfWord('unavailable');}}
        finally{if(controller===request)controller=null;}
    }
    panel.cleanup=()=>{disposed=true;cancelRequest();clearImage();};
    syncControls();load();
}
