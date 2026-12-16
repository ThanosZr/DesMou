'use strict';
// T007 slice 2 (USER D109): a viewer for every file type, in the same document views as the
// PDF viewer (so they move to separate windows like any view). PDFs keep the sandboxed PDF
// renderer (pdf_viewer.js); everything else asks /api/file-info what the file is:
// an image (bytes from /api/file-bytes, shown from a blob: URL, zoom and rotate), text
// (decoded on the backend; Markdown rendered by markdown.js; LaTeX and other text as text),
// a ZIP-based archive or Office file (the list of its entries: nothing is extracted), or
// anything else (size, type, SHA-256). Nothing is opened with another program or run.
// T007 slice 7 (D133): an image has the comments panel of the PDF views (annotations.js).
const fvWords={en:{fit:'Fit',actual:'100%',zoomIn:'Zoom in',zoomOut:'Zoom out',rotate:'Rotate',wrap:'Wrap lines',rendered:'Rendered',source:'Source',window:'⧉ New window',windowTitle:'Open in a separate window',
    loading:'Reading the file…',missing:'The file is not in the local cache.',download:'Download the pinned file',failed:'This file cannot be shown.',tooLarge:'Too large to show here (at most 64 MiB; images 32 MiB).',
    image:'Image',text:'Text',archive:'Archive',office:'Office document ({n})',other:'File',size:'Size',type:'Type',sha:'SHA-256',encoding:'Encoding',truncated:'Only the first 1 MiB is shown.',
    entries:'{n} entries',notListed:'Too many entries to list ({n}).',folder:'folder',otherNote:'DesMou cannot show this type of file; it never opens files with other programs or runs them.',
    runnable:'A program or script: DesMou never runs it.',officeNote:'The text of Office files is not shown yet; this is the list of what the file contains.',preview:'Preview'},
el:{fit:'Προσαρμογή',actual:'100%',zoomIn:'Μεγέθυνση',zoomOut:'Σμίκρυνση',rotate:'Περιστροφή',wrap:'Αναδίπλωση γραμμών',rendered:'Απόδοση',source:'Πηγή',window:'⧉ Νέο παράθυρο',windowTitle:'Άνοιγμα σε ξεχωριστό παράθυρο',
    loading:'Ανάγνωση του αρχείου…',missing:'Το αρχείο δεν βρίσκεται στην τοπική cache.',download:'Λήψη του δεσμευμένου αρχείου',failed:'Αυτό το αρχείο δεν μπορεί να εμφανιστεί.',tooLarge:'Πολύ μεγάλο για προβολή εδώ (έως 64 MiB· εικόνες 32 MiB).',
    image:'Εικόνα',text:'Κείμενο',archive:'Συμπιεσμένο',office:'Έγγραφο Office ({n})',other:'Αρχείο',size:'Μέγεθος',type:'Τύπος',sha:'SHA-256',encoding:'Κωδικοποίηση',truncated:'Εμφανίζεται μόνο το πρώτο 1 MiB.',
    entries:'{n} καταχωρίσεις',notListed:'Πάρα πολλές καταχωρίσεις για λίστα ({n}).',folder:'φάκελος',otherNote:'Το DesMou δεν μπορεί να δείξει αυτόν τον τύπο αρχείου· δεν ανοίγει ποτέ αρχεία με άλλα προγράμματα και δεν τα εκτελεί.',
    runnable:'Πρόγραμμα ή script: το DesMou δεν το εκτελεί ποτέ.',officeNote:'Το κείμενο των αρχείων Office δεν εμφανίζεται ακόμη· αυτή είναι η λίστα του περιεχομένου τους.',preview:'Προβολή'}};
const fvw=(k,n)=>{const s=fvWords[typeof lang==='string'&&lang==='el'?'el':'en'][k]??k;return n===undefined?s:s.replace('{n}',String(n));};
const fvIsPdf=ref=>!!ref&&(!!ref.doc||String(ref.path||ref.name||'').toLowerCase().endsWith('.pdf'));
function fvSize(n){return n<1024?n+' B':n<1048576?(n/1024).toFixed(n<10240?1:0)+' KiB':(n/1048576).toFixed(1)+' MiB';}
// Opens a file in a document view; with `separate`, also in its own window. The window must be
// opened inside the same click (user activation), so this runs synchronously.
function viewerOpen(ref,separate=false){
    if(typeof childNonce!=='undefined'&&childNonce){workspaceOpen('document',ref);return;}
    dockOpen('document',ref);
    if(!separate)return;
    const t=dockTabs().find(v=>v.id===dockFocus&&v.kind==='document');
    if(t&&typeof windowsCanOpen==='function'&&windowsCanOpen(t))windowsDetach(t);
}
// "Preview" and "⧉ New window" buttons for a list row.
function viewerButtons(ref,label){
    const a=button(label||fvw('preview'),()=>viewerOpen(ref));a.dataset.viewerOpen='1';
    const b=button(fvw('window'),()=>viewerOpen(ref,true));b.title=fvw('windowTitle');b.setAttribute('aria-label',fvw('windowTitle')+': '+(ref.name||String(ref.path||'').split('/').at(-1)));b.dataset.viewerWindow='1';
    return [a,b];
}
async function fvPost(path,ref,signal){
    return fetch(path,{method:'POST',headers:{'X-DesMou-Session':session,'Content-Type':'application/json'},credentials:'omit',cache:'no-store',signal,body:JSON.stringify({ref})});
}
function filePanel(panel,t){
    let objectURL=null,disposed=false,controller=new AbortController(),info=null,fit=true,rotate=0,rendered=true,wrap=true;
    const source=t.ref.file?iw('deviceSource'):dw('source')+': '+t.ref.path;
    panel.append(node('h2',dockTitle(t)),node('p',source));
    const controls=node('div');controls.className='pdf-controls';
    const status=node('p');status.className='pdf-status';status.setAttribute('role','status');
    const body=node('div');body.className='fv-body';
    panel.append(controls,status,body);
    const clear=()=>{if(objectURL){URL.revokeObjectURL(objectURL);objectURL=null;}};
    function facts(extra=[]){
        const dl=node('dl');dl.className='fv-facts';
        const row=(k,v)=>{dl.append(node('dt',k),node('dd',v));};
        row(fvw('size'),fvSize(info.size));row(fvw('type'),[info.media?iw('m_'+info.media):'',info.mime||info.encoding||''].filter(Boolean).join(' · '));
        for(const [k,v] of extra)row(k,v);
        row(fvw('sha'),info.sha256);
        return dl;
    }
    let notes=null;
    function drawImage(){
        const img=node('img');img.alt=dockTitle(t);img.draggable=false;img.className='fv-image';img.hidden=true;/* shown once decoded (no pins on an empty stage) */
        // T007 slice 7 (D133): the image sits in a stage with the comment pins; the stage turns,
        // so the pins stay on their place of the image (their labels are turned back upright).
        const stage=node('div');stage.className='ann-stage fv-stage';stage.append(img);
        const box=node('div');box.className='pdf-viewport fv-viewport';box.append(stage);
        notes=typeof annMount==='function'?annMount(panel,t,{stage,image:img,goto:()=>{},media:'image',rotation:()=>rotate}):null;
        const apply=()=>{img.style.width=fit?'':Math.round(img.naturalWidth*t.zoom/100)+'px';img.style.maxWidth=fit?'100%':'none';stage.style.transform=rotate?'rotate('+rotate+'deg)':'';
            // A quarter turn swaps the visible width and height around the centre: room for the
            // turned image, else its top and left were cut off by the view (slice 2 defect, D133).
            const w=img.offsetWidth,h=img.offsetHeight,side=rotate%180?[Math.max(0,(w-h)/2),Math.max(0,(h-w)/2)]:[0,0];
            stage.style.margin=side[0]||side[1]?Math.round(side[0])+'px '+Math.round(side[1])+'px':'';
            stage.dataset.rotate=String(rotate);panel.dataset.fileZoom=fit?'fit':String(t.zoom);panel.dataset.fileRotate=String(rotate);};
        const set=(f,z)=>{fit=f;if(z!==undefined){t.zoom=Math.max(10,Math.min(1000,z));dockChanged();}apply();};
        const ctl=(label,run,key)=>{const b=button(label,run);b.dataset.fv=key;return b;};
        controls.replaceChildren(ctl(fvw('fit'),()=>set(true),'fit'),ctl(fvw('actual'),()=>set(false,100),'actual'),ctl(fvw('zoomOut'),()=>set(false,(fit?100:t.zoom)-25),'out'),
            ctl(fvw('zoomIn'),()=>set(false,(fit?100:t.zoom)+25),'in'),ctl('⟳ '+fvw('rotate'),()=>{rotate=(rotate+90)%360;apply();},'rotate'),...fvWindowButton());
        const row=node('div');row.className='pdf-body';row.append(box);if(notes)row.append(notes.element);
        body.replaceChildren(row,facts());
        fvPost('/api/file-bytes',t.ref,controller.signal).then(async r=>{
            if(!r.ok)throw Object.assign(Error('bytes'),{status:r.status});
            const blob=await r.blob();if(disposed)return;
            if(!/^image\/(png|jpeg|gif|webp)$/.test(r.headers.get('Content-Type')||''))throw Error('type');
            objectURL=URL.createObjectURL(blob);img.src=objectURL;await img.decode().catch(()=>{});if(disposed)return;
            img.hidden=false;apply();status.textContent=fvw('image')+' · '+img.naturalWidth+' × '+img.naturalHeight;panel.dataset.fileReady='image';notes?.draw();
        }).catch(e=>{if(!disposed){status.textContent=fvw(e.status===413?'tooLarge':'failed');panel.dataset.fileError=String(e.status||'decode');}});
    }
    function drawText(){
        const md=info.format==='markdown'&&typeof mdRender==='function';
        const out=node('div');out.className='fv-text';
        const draw=async()=>{
            out.replaceChildren();
            if(md&&rendered){const box=node('div');box.className='md-preview';box.append(mdRender(info.text,box.ownerDocument));out.append(box);if(typeof mdMath==='function')await mdMath(box);}
            else{const pre=node('pre',info.text);pre.className='fv-pre'+(wrap?' fv-wrap':'');pre.tabIndex=0;out.append(pre);}
        };
        const btns=[];
        if(md){const b=button(rendered?fvw('source'):fvw('rendered'),()=>{rendered=!rendered;b.textContent=rendered?fvw('source'):fvw('rendered');draw();});b.dataset.fv='toggle';btns.push(b);}
        const w=button(fvw('wrap'),()=>{wrap=!wrap;w.setAttribute('aria-pressed',String(wrap));draw();});w.setAttribute('aria-pressed','true');w.dataset.fv='wrap';btns.push(w);
        controls.replaceChildren(...btns,...fvWindowButton());
        body.replaceChildren(out,...(info.truncated?[node('p',fvw('truncated'))]:[]),facts([[fvw('encoding'),info.encoding]]));
        draw().then(()=>{if(!disposed){status.textContent=fvw('text');panel.dataset.fileReady='text';}});
    }
    function drawArchive(){
        controls.replaceChildren(...fvWindowButton());
        const parts=[];
        if(info.office)parts.push(node('p',fvw('officeNote')));
        if(!info.listed)parts.push(node('p',fvw('notListed',info.total)));
        else{const table=node('table');table.className='fv-entries';
            for(const e of info.entries){const tr=node('tr');tr.append(node('td',e.name),node('td',e.folder?fvw('folder'):fvSize(e.size)));table.append(tr);}
            parts.push(node('p',fvw('entries',info.total)),table);}
        body.replaceChildren(...parts,facts());
        status.textContent=info.office?fvw('office',info.office):fvw('archive');panel.dataset.fileReady='archive';
    }
    function drawOther(){
        controls.replaceChildren(...fvWindowButton());
        body.replaceChildren(node('p',info.warning==='runnable'?fvw('runnable'):fvw('otherNote')),facts());
        status.textContent=fvw('other');panel.dataset.fileReady='other';
    }
    function fvWindowButton(){
        if(!windowsCanOpen?.(t)||dockGroupOf(t.id)?.place==='window')return [];
        const b=button(fvw('window'),()=>windowsDetach(t));b.title=fvw('windowTitle');b.dataset.fv='window';return [b];
    }
    async function load(){
        status.textContent=fvw('loading');controls.replaceChildren();body.replaceChildren();delete panel.dataset.fileError;
        try{
            const r=await fvPost('/api/file-info',t.ref,controller.signal);if(disposed)return;
            if(r.status===404&&t.ref.snapshot){status.textContent=fvw('missing');const b=button(fvw('download'),async()=>{if(!connected||active||reading)return;await runJob('/api/public-download',{snapshot:t.ref.snapshot,path:t.ref.path});if(!disposed)load();});controls.append(b);panel.dataset.fileError='404';return;}
            if(!r.ok){status.textContent=fvw(r.status===413?'tooLarge':'failed');panel.dataset.fileError=String(r.status);return;}
            info=await r.json();if(disposed)return;
            panel.dataset.fileKind=info.kind;
            if(info.kind==='image')drawImage();else if(info.kind==='text')drawText();else if(info.kind==='archive')drawArchive();
            else if(info.kind==='pdf'){panel.replaceChildren();pdfPanel(panel,t);}else drawOther();
        }catch(e){if(!disposed&&e?.name!=='AbortError'){status.textContent=fvw('failed');panel.dataset.fileError='network';}}
    }
    panel.cleanup=()=>{disposed=true;controller.abort();notes?.cleanup();clear();};
    load();
}
