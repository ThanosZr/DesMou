'use strict';
// Mounted viewer state is disposable; page/zoom live on the persistent dock view.
const pdfWords={en:{preview:'Preview PDF',page:'Page',zoom:'Zoom (%)',prev:'Previous page',next:'Next page',out:'Zoom out',in:'Zoom in',retry:'Retry preview',download:'Download pinned PDF',loading:'Rendering cached page…',missing:'PDF is not in the local cache',invalid:'Invalid or corrupt pinned PDF',unavailable:'Preview unavailable (renderer, platform or document limit)',ready:'Cached page ready'},el:{preview:'Προβολή PDF',page:'Σελίδα',zoom:'Μεγέθυνση (%)',prev:'Προηγούμενη σελίδα',next:'Επόμενη σελίδα',out:'Σμίκρυνση',in:'Μεγέθυνση',retry:'Επανάληψη προβολής',download:'Λήψη δεσμευμένου PDF',loading:'Απόδοση αποθηκευμένης σελίδας…',missing:'Το PDF δεν βρίσκεται στην τοπική cache',invalid:'Μη έγκυρο ή αλλοιωμένο δεσμευμένο PDF',unavailable:'Μη διαθέσιμη προβολή (renderer, πλατφόρμα ή όριο εγγράφου)',ready:'Η αποθηκευμένη σελίδα είναι έτοιμη'}};
// USER D173 (D176): when the renderer is not installed, say what to install (pdf_preview.renderer_missing).
Object.assign(pdfWords.en,{install:'Install the PDF renderer',r_runtime_asset:'The PDF renderer is not installed on this computer. Press “Install the PDF renderer”: it installs the pinned package into DesMou’s folder and the pinned pdfium.wasm, checking every file. By hand, in DesMou’s folder: python -m pip install -r requirements-pdf.txt and python -m tools.install_pdf_wasm, then “Retry preview”.',
    r_runtime:'The PDF renderer’s package is not installed for the Python that runs DesMou. Press “Install the PDF renderer”: it installs the pinned package into DesMou’s folder, checking every file. By hand, in DesMou’s folder: python -m pip install -r requirements-pdf.txt, then “Retry preview”.',
    r_asset:'The PDF renderer (pdfium.wasm) is not installed on this computer. Press “Install the PDF renderer” (it downloads the pinned file and checks its bytes) or run python -m tools.install_pdf_wasm in DesMou’s folder.',
    r_seccomp:'The system library libseccomp is missing (e.g. sudo apt install libseccomp2); DesMou renders PDFs only in its sandbox.',
    r_platform:'PDF preview is not available on this operating system yet.',
    r_package:'This packaged DesMou has no PDF renderer yet: it is left out until its licence is checked, and nothing can be installed into the package. To view PDFs, run DesMou from its source folder (python run.py); you can still download the PDF.'});
Object.assign(pdfWords.el,{install:'Εγκατάσταση του renderer PDF',r_runtime_asset:'Ο renderer PDF δεν είναι εγκατεστημένος σε αυτόν τον υπολογιστή. Πάτα «Εγκατάσταση του renderer PDF»: βάζει το καρφιτσωμένο πακέτο στον φάκελο του DesMou και το καρφιτσωμένο pdfium.wasm, ελέγχοντας κάθε αρχείο. Με το χέρι, στον φάκελο του DesMou: python -m pip install -r requirements-pdf.txt και python -m tools.install_pdf_wasm, μετά «Επανάληψη προβολής».',
    r_runtime:'Το πακέτο του renderer PDF δεν είναι εγκατεστημένο για την Python που τρέχει το DesMou. Πάτα «Εγκατάσταση του renderer PDF»: βάζει το καρφιτσωμένο πακέτο στον φάκελο του DesMou, ελέγχοντας κάθε αρχείο. Με το χέρι, στον φάκελο του DesMou: python -m pip install -r requirements-pdf.txt, μετά «Επανάληψη προβολής».',
    r_asset:'Ο renderer PDF (pdfium.wasm) δεν είναι εγκατεστημένος σε αυτόν τον υπολογιστή. Πάτα «Εγκατάσταση του renderer PDF» (κατεβάζει το καρφιτσωμένο αρχείο και ελέγχει τα bytes του) ή τρέξε python -m tools.install_pdf_wasm στον φάκελο του DesMou.',
    r_seccomp:'Λείπει η βιβλιοθήκη συστήματος libseccomp (π.χ. sudo apt install libseccomp2)· το DesMou αποδίδει PDF μόνο μέσα στο sandbox του.',
    r_platform:'Η προβολή PDF δεν είναι ακόμη διαθέσιμη σε αυτό το λειτουργικό σύστημα.',
    r_package:'Αυτή η πακεταρισμένη έκδοση του DesMou δεν έχει ακόμη renderer PDF: μένει εκτός μέχρι να ελεγχθεί η άδειά του, και στο πακέτο δεν εγκαθίσταται τίποτα. Για προβολή PDF, τρέξε το DesMou από τον φάκελο του κώδικα (python run.py)· το PDF μπορείς πάντα να το κατεβάσεις.'});
// USER D230: what a failed install means (categories from desmou/api/pdf_runtime.py); USER D231 (3): Chromium's viewer.
Object.assign(pdfWords.en,{installing:'Installing the PDF renderer: pinned files, each one checked…',external:'Open in Chromium’s viewer',externalTitle:'Opens this PDF in a window of its own with Chromium’s built-in PDF viewer. It runs in Chromium’s sandbox, not DesMou’s; your comments, drawings and SyncTeX are not shown there.',externalBlocked:'The window was not opened.',externalFailed:'The PDF could not be handed to Chromium’s viewer.',
    i_pip:'This Python has no pip, so nothing was installed. Install Python from python.org (it includes pip) or run python -m ensurepip, then press the button again.',i_network:'The download failed (no connection, or a proxy refused it). Check the connection and press the button again.',i_hash:'A downloaded file did not match its pinned SHA-256, so nothing was installed.',
    i_wheel:'There is no ready-made package of the renderer for this Python (for example a 32-bit Python on Windows). Use a 64-bit Python 3.11 or newer.',i_space:'The disk is full; nothing was installed.',i_permission:'DesMou’s folder cannot be written to, so nothing was installed. Move DesMou to a folder of yours (e.g. Documents) and try again.',
    i_versions:'pip finished, but the versions were not the pinned ones, so they were removed.',i_pip_failed:'pip could not install the renderer. In DesMou’s folder run python -m pip install -r requirements-pdf.txt to see why.',i_failed:'The installation did not finish (stopped, or took longer than a minute). Press the button again.'});
Object.assign(pdfWords.el,{installing:'Εγκατάσταση του renderer PDF: καρφιτσωμένα αρχεία, το καθένα ελεγμένο…',external:'Άνοιγμα στον viewer του Chromium',externalTitle:'Ανοίγει αυτό το PDF σε δικό του παράθυρο με τον ενσωματωμένο viewer PDF του Chromium. Τρέχει στο sandbox του Chromium, όχι του DesMou· εκεί δεν φαίνονται τα σχόλια, τα σχέδια και το SyncTeX σου.',externalBlocked:'Το παράθυρο δεν άνοιξε.',externalFailed:'Το PDF δεν δόθηκε στον viewer του Chromium.',
    i_pip:'Αυτή η Python δεν έχει pip, οπότε δεν εγκαταστάθηκε τίποτα. Εγκατάστησε την Python από το python.org (περιέχει το pip) ή τρέξε python -m ensurepip, και πάτα ξανά το κουμπί.',i_network:'Η λήψη απέτυχε (χωρίς σύνδεση ή την αρνήθηκε proxy). Έλεγξε τη σύνδεση και πάτα ξανά το κουμπί.',i_hash:'Ένα αρχείο που κατέβηκε δεν ταίριαξε με το καρφιτσωμένο SHA-256, οπότε δεν εγκαταστάθηκε τίποτα.',
    i_wheel:'Δεν υπάρχει έτοιμο πακέτο του renderer για αυτή την Python (π.χ. Python 32-bit στα Windows). Χρησιμοποίησε Python 64-bit, έκδοση 3.11 ή νεότερη.',i_space:'Ο δίσκος γέμισε· δεν εγκαταστάθηκε τίποτα.',i_permission:'Ο φάκελος του DesMou δεν επιτρέπει εγγραφή, οπότε δεν εγκαταστάθηκε τίποτα. Μετακίνησε το DesMou σε δικό σου φάκελο (π.χ. Έγγραφα) και ξαναδοκίμασε.',
    i_versions:'Το pip τελείωσε, αλλά οι εκδόσεις δεν ήταν οι καρφιτσωμένες, οπότε αφαιρέθηκαν.',i_pip_failed:'Το pip δεν μπόρεσε να εγκαταστήσει τον renderer. Στον φάκελο του DesMou τρέξε python -m pip install -r requirements-pdf.txt για να δεις γιατί.',i_failed:'Η εγκατάσταση δεν ολοκληρώθηκε (σταμάτησε ή κράτησε πάνω από ένα λεπτό). Πάτα ξανά το κουμπί.'});
const PDF_INSTALL_ERRORS=['pip','network','hash','wheel','space','permission','versions','pip_failed'];
const PDF_INSTALLABLE=['asset','runtime_asset','runtime'];  // USER D230: the packages too, not only the asset (D179)
const PDF_RENDERER_MISSING=['runtime_asset','runtime','asset','seccomp','platform','package'];  // 'package': T014-A build
const pdfWord=k=>pdfWords[lang][k];
const pdfBound=(value,low,high,fallback)=>Number.isSafeInteger(value)?Math.max(low,Math.min(high,value)):fallback;
function pdfPanel(panel,t,onPageState){
    let controller=null,objectURL=null,pages=null,disposed=false,release=null;
    // Settles on unmount. Chromium can keep an image decode() pending forever after the
    // view moved between windows and was unmounted (heap snapshots, OPT-030); awaiting it
    // alone would keep this whole panel alive through the suspended load().
    const unmounted=new Promise(resolve=>{release=resolve;});
    panel.append(node('h2',dockTitle(t)),node('p',t.ref.file?iw('privateSource'):t.ref.doc?dsw('pdfSource'):dw('source')+': '+t.ref.path));
    const controls=node('div');controls.className='pdf-controls';
    const status=node('p');status.className='pdf-status';status.setAttribute('role','status');
    const viewport=node('div');viewport.className='pdf-viewport';viewport.tabIndex=0;  // D231: focusable, so Ctrl+F and the arrow keys reach this view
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
    const install=control('install',async()=>{if(!connected||active||reading)return;status.textContent=pdfWord('installing');const job=await runJob('/api/pdf-renderer/install',{});if(disposed)return;
        const error=job?.result?.error;if(error||(job&&job.state!=='succeeded')){panel.dataset.pdfError='install:'+(error||job.state);status.textContent=pdfWord('i_'+(PDF_INSTALL_ERRORS.includes(error)?error:'failed'));return;}load();});install.hidden=true;
    // USER D231 (3): Chromium's own viewer, in a window of its own, offered only while DesMou's renderer is missing.
    // The window is opened during the click (a popup needs it), then sent to the ticket's URL.
    const external=control('external',async()=>{const w=window.open('about:blank','_blank','popup,width=980,height=1100');if(!w){status.textContent=pdfWord('externalBlocked');return;}
        try{w.opener=null;const r=await api('/api/pdf-external',{ref:t.ref});if(typeof r?.url!=='string'||!/^\/pdf-external\/[A-Za-z0-9_-]{43}$/.test(r.url))throw Error('invalid');w.location.replace(r.url);}
        catch{try{w.close();}catch{}status.textContent=pdfWord('externalFailed');}});external.hidden=true;external.title=pdfWord('externalTitle');
    const download=control('download',async()=>{if(!connected||active||reading)return;await runJob('/api/public-download',{snapshot:t.ref.snapshot,path:t.ref.path});if(!disposed)load();});
    const counter=node('span');counter.className='pdf-counter';
    controls.append(prev,page,counter,next,out,zoom,inn,retry,install,external);if(!t.ref.file&&!t.ref.doc)controls.append(download);/* a private file (R56) or a compiled document (T007) has no public download */
    const body=node('div');body.className='pdf-body';body.append(viewport);
    const notes=typeof annMount==='function'?annMount(panel,t,{stage,image,goto:p=>change(p,t.zoom)}):null;if(notes)body.append(notes.element);
    // USER D231 (4): find, select and copy, drawings and a solution beside (web/pdftools.js).
    const tools=typeof ptMount==='function'?ptMount(panel,t,{stage,image,status,goto:p=>change(p,t.zoom),pages:()=>pages}):null;
    panel.append(controls,...(tools?[tools.element]:[]),status,body);
    // T007 slice 8 (D144): SyncTeX of a compiled document (web/srcsync.js): marks and double click.
    const sync=typeof syncPdfMount==='function'?syncPdfMount(panel,t,{stage,image,status}):null;
    panel.pdfGoto=(p,z=t.zoom)=>change(p,z);
    function syncControls(){page.value=String(t.page);page.max=String(pages??100000);zoom.value=String(t.zoom);counter.textContent='/ '+(pages??'?');prev.disabled=t.page<=1;next.disabled=pages!==null&&t.page>=pages;out.disabled=t.zoom<=10;inn.disabled=t.zoom>=1000;if(!t.ref.file&&!t.ref.doc)download.disabled=!connected||!!active||reading;}
    function clearImage(){image.hidden=true;image.removeAttribute('src');if(objectURL){URL.revokeObjectURL(objectURL);objectURL=null;}delete panel.dataset.pdfReady;onPageState?.();notes?.draw();sync?.draw();tools?.clear();}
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
        clearImage();delete panel.dataset.pdfError;install.hidden=true;external.hidden=true;syncControls();status.textContent=pdfWord('loading');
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
                if(PDF_RENDERER_MISSING.includes(missing)){panel.dataset.pdfError='renderer:'+missing;status.textContent=typeof runJob!=='function'&&PDF_INSTALLABLE.includes(missing)?
                    (lang==='el'?'Ο προβολέας PDF δεν είναι εγκατεστημένος. Άνοιξε το τοπικό αντίγραφο στο πρόγραμμα περιήγησης ή εγκατάστησε τον προβολέα στο πλήρες DesMou.':
                    'The PDF renderer is unavailable. Open the local copy in your browser or install the renderer in the full DesMou.'):pdfWord('r_'+missing);
                    install.hidden=typeof runJob!=='function'||!PDF_INSTALLABLE.includes(missing);external.hidden=false;return;}
                status.textContent=pdfWord(response.status===404?'missing':response.status===400?'invalid':'unavailable');return;}
            const count=Number(response.headers.get('X-DesMou-Pages')),actual=Number(response.headers.get('X-DesMou-Page'));
            if(!Number.isSafeInteger(count)||count<1||count>100000||actual!==Math.min(requestedPage,count)||response.headers.get('Content-Type')!=='image/png')throw Error('invalid raster response');
            const blob=await response.blob();if(!current())return;
            if(blob.size<8||blob.size>32*1024*1024)throw Error('invalid raster length');
            objectURL=URL.createObjectURL(blob);image.src=objectURL;
            await decoded(current);if(!current())return;
            pages=count;if(t.page!==actual){t.page=actual;dockChanged();}syncControls();image.hidden=false;status.textContent=pdfWord('ready');panel.dataset.pdfReady=actual+':'+requestedZoom;onPageState?.();notes?.draw();sync?.draw();tools?.draw();
        // Kind of failure only (diagnostics): a fetch network error, a decode error or an invalid response.
        }catch(error){if(current()){clearImage();panel.dataset.pdfError=error?.name==='TypeError'?'network':error?.name==='EncodingError'?'decode':'invalid';status.textContent=pdfWord('unavailable');}}
        finally{if(controller===request)controller=null;}
    }
    // An <img> that has lived in another document (a separate window, D064) stays
    // registered as a viewport listener of the main document's media query matcher after
    // it is removed (observed in Chromium heap snapshots, OPT-030). Detach it from the
    // panel on unmount so that only this empty element, not the whole panel, is retained.
    panel.cleanup=()=>{disposed=true;release();cancelRequest();tools?.cleanup();notes?.cleanup();clearImage();image.remove();};
    syncControls();load();
}
