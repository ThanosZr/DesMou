'use strict';
// Mounted viewer state is disposable; page/zoom live on the persistent dock view.
const pdfWords={en:{preview:'Preview PDF',page:'Page',zoom:'Zoom (%)',prev:'Previous page',next:'Next page',out:'Zoom out',in:'Zoom in',retry:'Retry preview',download:'Download pinned PDF',loading:'Rendering cached page…',missing:'PDF is not in the local cache',invalid:'Invalid or corrupt pinned PDF',unavailable:'Preview unavailable (renderer, platform or document limit)',ready:'Cached page ready'},el:{preview:'Προβολή PDF',page:'Σελίδα',zoom:'Μεγέθυνση (%)',prev:'Προηγούμενη σελίδα',next:'Επόμενη σελίδα',out:'Σμίκρυνση',in:'Μεγέθυνση',retry:'Επανάληψη προβολής',download:'Λήψη δεσμευμένου PDF',loading:'Απόδοση αποθηκευμένης σελίδας…',missing:'Το PDF δεν βρίσκεται στην τοπική cache',invalid:'Μη έγκυρο ή αλλοιωμένο δεσμευμένο PDF',unavailable:'Μη διαθέσιμη προβολή (renderer, πλατφόρμα ή όριο εγγράφου)',ready:'Η αποθηκευμένη σελίδα είναι έτοιμη'}};
// USER D173 (D176): when the renderer is not installed, say what to install (pdf_preview.renderer_missing).
Object.assign(pdfWords.en,{install:'Install the PDF renderer',r_runtime_asset:'The PDF renderer is not installed on this computer. In DesMou’s folder run python -m pip install ".[pdf]", then press “Install the PDF renderer” (or run python -m tools.install_pdf_wasm) and “Retry preview”.',
    r_runtime:'The PDF renderer’s package is not installed on this computer. In DesMou’s folder run python -m pip install ".[pdf]", then press “Retry preview”.',
    r_asset:'The PDF renderer (pdfium.wasm) is not installed on this computer. Press “Install the PDF renderer” (it downloads the pinned file and checks its bytes) or run python -m tools.install_pdf_wasm in DesMou’s folder.',
    r_seccomp:'The system library libseccomp is missing (e.g. sudo apt install libseccomp2); DesMou renders PDFs only in its sandbox.',
    r_platform:'PDF preview is not available on this operating system yet.',
    r_package:'This packaged DesMou has no PDF renderer yet: it is left out until its licence is checked, and nothing can be installed into the package. To view PDFs, run DesMou from its source folder (python run.py); you can still download the PDF.'});
Object.assign(pdfWords.el,{install:'Εγκατάσταση του renderer PDF',r_runtime_asset:'Ο renderer PDF δεν είναι εγκατεστημένος σε αυτόν τον υπολογιστή. Στον φάκελο του DesMou τρέξε python -m pip install ".[pdf]", μετά πάτα «Εγκατάσταση του renderer PDF» (ή τρέξε python -m tools.install_pdf_wasm) και «Επανάληψη προβολής».',
    r_runtime:'Το πακέτο του renderer PDF δεν είναι εγκατεστημένο σε αυτόν τον υπολογιστή. Στον φάκελο του DesMou τρέξε python -m pip install ".[pdf]" και πάτα «Επανάληψη προβολής».',
    r_asset:'Ο renderer PDF (pdfium.wasm) δεν είναι εγκατεστημένος σε αυτόν τον υπολογιστή. Πάτα «Εγκατάσταση του renderer PDF» (κατεβάζει το καρφιτσωμένο αρχείο και ελέγχει τα bytes του) ή τρέξε python -m tools.install_pdf_wasm στον φάκελο του DesMou.',
    r_seccomp:'Λείπει η βιβλιοθήκη συστήματος libseccomp (π.χ. sudo apt install libseccomp2)· το DesMou αποδίδει PDF μόνο μέσα στο sandbox του.',
    r_platform:'Η προβολή PDF δεν είναι ακόμη διαθέσιμη σε αυτό το λειτουργικό σύστημα.',
    r_package:'Αυτή η πακεταρισμένη έκδοση του DesMou δεν έχει ακόμη renderer PDF: μένει εκτός μέχρι να ελεγχθεί η άδειά του, και στο πακέτο δεν εγκαθίσταται τίποτα. Για προβολή PDF, τρέξε το DesMou από τον φάκελο του κώδικα (python run.py)· το PDF μπορείς πάντα να το κατεβάσεις.'});
const PDF_RENDERER_MISSING=['runtime_asset','runtime','asset','seccomp','platform','package'];  // 'package': T014-A build
const pdfWord=k=>pdfWords[lang][k];
const pdfBound=(value,low,high,fallback)=>Number.isSafeInteger(value)?Math.max(low,Math.min(high,value)):fallback;
function pdfPanel(panel,t){
    let controller=null,objectURL=null,pages=null,disposed=false,release=null;
    // Settles on unmount. Chromium can keep an image decode() pending forever after the
    // view moved between windows and was unmounted (heap snapshots, OPT-030); awaiting it
    // alone would keep this whole panel alive through the suspended load().
    const unmounted=new Promise(resolve=>{release=resolve;});
    panel.append(node('h2',dockTitle(t)),node('p',t.ref.file?iw('privateSource'):t.ref.doc?dsw('pdfSource'):dw('source')+': '+t.ref.path));
    const controls=node('div');controls.className='pdf-controls';
    const status=node('p');status.className='pdf-status';status.setAttribute('role','status');
    const viewport=node('div');viewport.className='pdf-viewport';
    const image=node('img');image.alt=pdfWord('preview');image.hidden=true;image.draggable=false;
    // T007 slice 5 (D127): the page image sits in a stage that also holds the comment pins.
    const stage=node('div');stage.className='ann-stage';stage.append(image);viewport.append(stage);
    const input=(key,min,max,value,change)=>{const e=node('input');e.type='number';e.min=String(min);e.max=String(max);e.value=String(value);e.setAttribute('aria-label',pdfWord(key));e.dataset.pdf=key;e.onchange=()=>change(e.valueAsNumber);return e;};
    const page=input('page',1,100000,t.page,v=>change(v,t.zoom));
    const zoom=input('zoom',10,1000,t.zoom,v=>change(t.page,v));
    const control=(key,action)=>{const b=button(pdfWord(key),action);b.dataset.pdf=key;return b;};
    const prev=control('prev',()=>change(t.page-1,t.zoom)),next=control('next',()=>change(t.page+1,t.zoom));
    const out=control('out',()=>change(t.page,t.zoom-25)),inn=control('in',()=>change(t.page,t.zoom+25));
    const retry=control('retry',()=>load());
    // D179: the pinned renderer asset, installed on this click only (a job, POST /api/pdf-renderer/install).
    const install=control('install',async()=>{if(!connected||active||reading)return;await runJob('/api/pdf-renderer/install',{});if(!disposed)load();});install.hidden=true;
    const download=control('download',async()=>{if(!connected||active||reading)return;await runJob('/api/public-download',{snapshot:t.ref.snapshot,path:t.ref.path});if(!disposed)load();});
    const counter=node('span');counter.className='pdf-counter';
    controls.append(prev,page,counter,next,out,zoom,inn,retry,install);if(!t.ref.file&&!t.ref.doc)controls.append(download);/* a private file (R56) or a compiled document (T007) has no public download */
    const body=node('div');body.className='pdf-body';body.append(viewport);
    const notes=typeof annMount==='function'?annMount(panel,t,{stage,image,goto:p=>change(p,t.zoom)}):null;if(notes)body.append(notes.element);
    panel.append(controls,status,body);
    // T007 slice 8 (D144): SyncTeX of a compiled document (web/srcsync.js): marks and double click.
    const sync=typeof syncPdfMount==='function'?syncPdfMount(panel,t,{stage,image,status}):null;
    panel.pdfGoto=p=>change(p,t.zoom);
    function syncControls(){page.value=String(t.page);page.max=String(pages??100000);zoom.value=String(t.zoom);counter.textContent='/ '+(pages??'?');prev.disabled=t.page<=1;next.disabled=pages!==null&&t.page>=pages;out.disabled=t.zoom<=10;inn.disabled=t.zoom>=1000;download.disabled=!connected||!!active||reading;}
    function clearImage(){image.hidden=true;image.removeAttribute('src');if(objectURL){URL.revokeObjectURL(objectURL);objectURL=null;}delete panel.dataset.pdfReady;notes?.draw();sync?.draw();}
    function change(p,z){const nextPage=pdfBound(p,1,pages??100000,t.page),nextZoom=pdfBound(z,10,1000,t.zoom);if(nextPage===t.page&&nextZoom===t.zoom){syncControls();return;}t.page=nextPage;t.zoom=nextZoom;syncControls();dockChanged();load();}
    // Moving the view into another window (D064 adoptNode) while its raster decodes rejects
    // the pending decode() with EncodingError and reloads the same blob URL in the new
    // document (HTML adopting steps). Retry a few times while the request is still current
    // instead of reporting the page as unavailable.
    async function decoded(current){
        for(let attempt=0;;attempt++){
            const owner=image.ownerDocument;
            try{await Promise.race([image.decode(),unmounted]);return;}
            catch(error){if(attempt>=3||!current()||(image.ownerDocument===owner&&attempt>0))throw error;}
        }
    }
    // The cancellation response is not needed, but an unread body keeps its fetch loader
    // and stream alive in the renderer (OPT-030 heap snapshots): release it.
    function cancelRequest(){
        if(!controller)return;
        const previous=controller;controller=null;
        fetch('/api/pdf-cancel',{method:'POST',headers:{'X-DesMou-Session':session,'Content-Type':'application/json'},credentials:'omit',cache:'no-store',keepalive:true,body:JSON.stringify({request_id:previous.requestId})}).then(r=>r.body?.cancel()).catch(()=>{});
        previous.abort();
    }
    async function load(){
        if(disposed)return;
        cancelRequest();const request=new AbortController();request.requestId=crypto.randomUUID().replaceAll('-','');controller=request;
        clearImage();delete panel.dataset.pdfError;install.hidden=true;syncControls();status.textContent=pdfWord('loading');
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
            if(!response.ok){panel.dataset.pdfError='status:'+response.status;const missing=response.status===503?(await response.json().catch(()=>null))?.renderer:null;if(!current())return;
                if(PDF_RENDERER_MISSING.includes(missing)){panel.dataset.pdfError='renderer:'+missing;status.textContent=pdfWord('r_'+missing);install.hidden=!['asset','runtime_asset'].includes(missing);return;}
                status.textContent=pdfWord(response.status===404?'missing':response.status===400?'invalid':'unavailable');return;}
            const count=Number(response.headers.get('X-DesMou-Pages')),actual=Number(response.headers.get('X-DesMou-Page'));
            if(!Number.isSafeInteger(count)||count<1||count>100000||actual!==Math.min(requestedPage,count)||response.headers.get('Content-Type')!=='image/png')throw Error('invalid raster response');
            const blob=await response.blob();if(!current())return;
            if(blob.size<8||blob.size>32*1024*1024)throw Error('invalid raster length');
            objectURL=URL.createObjectURL(blob);image.src=objectURL;
            await decoded(current);if(!current())return;
            pages=count;if(t.page!==actual){t.page=actual;dockChanged();}syncControls();image.hidden=false;status.textContent=pdfWord('ready');panel.dataset.pdfReady=actual+':'+requestedZoom;notes?.draw();sync?.draw();
        // Kind of failure only (diagnostics): a fetch network error, a decode error or an invalid response.
        }catch(error){if(current()){clearImage();panel.dataset.pdfError=error?.name==='TypeError'?'network':error?.name==='EncodingError'?'decode':'invalid';status.textContent=pdfWord('unavailable');}}
        finally{if(controller===request)controller=null;}
    }
    // An <img> that has lived in another document (a separate window, D064) stays
    // registered as a viewport listener of the main document's media query matcher after
    // it is removed (observed in Chromium heap snapshots, OPT-030). Detach it from the
    // panel on unmount so that only this empty element, not the whole panel, is retained.
    panel.cleanup=()=>{disposed=true;release();cancelRequest();clearImage();image.remove();};
    syncControls();load();
}
