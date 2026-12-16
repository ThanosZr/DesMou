'use strict';
// USER D230 (5), D231 (4): the editor's abilities in every PDF view, over the page image of
// pdf_viewer.js (the sandboxed raster):
//  - Find (Ctrl+F): the page's text comes from the same sandboxed renderer (/api/pdf-text, a box
//    per character); matches are found as in the editor's find bar (findbar.js: accents ignored by
//    default, match case), highlighted on the page; Enter/F3 and Shift+Enter/Shift+F3 go to the
//    next/previous match, on later/earlier pages too (their texts are read 25 pages at a time).
//  - Select and copy: an invisible text layer over the page, one line per span, so a drag selects
//    the page's text and Ctrl+C copies it; "Copy the page's text" copies all of it.
//  - Drawings: highlighter, pen and text boxes on the page, an eraser and Undo; private, one record
//    per PDF (/api/ink, desmou/core/ink.py); the PDF is never changed.
//  - Pictures (D397, S2 of D264): a PNG or JPEG chosen, dropped or pasted on the page, kept in the private store by its
//    SHA-256 and named by an item of the same record (kind `image`, two corners); moved, resized, erased, undone.
//  - "📄 Export PDF": a new PDF of this one's pages with the drawings and pictures on them (each page is a picture of the page,
//    so the text of the new file is not selectable); the PDF itself is never changed.
//  - "✍️ New solution beside": a Markdown solution of this PDF's course, with this PDF as its
//    statement, opened in the editor beside the PDF (docs.js).
// Nothing runs by itself; nothing leaves this computer. DOM built with createElement/textContent.
const ptWords={en:{find:'🔍 Find',findTitle:'Find in this PDF (Ctrl+F)',findPh:'Find in the PDF',prevMatch:'Previous match (Shift+Enter)',nextMatch:'Next match (Enter)',close:'Close',
    matchCase:'Aa',matchCaseTitle:'Match case',accents:'ά=α',accentsTitle:'Ignore accents',count:'{i}/{n} on page {p}',none:'Not found in this PDF.',searching:'Searching page {p}…',noText:'This page has no text (a scan?): nothing to find or copy here.',
    select:'𝙸 Text',selectTitle:'Select the page’s text with the mouse; Ctrl+C copies it',copyPage:'📋 Copy page',copyPageTitle:'Copy all the text of this page',copied:'The page’s text was copied.',copyFailed:'The text could not be copied.',
    highlight:'🖍 Highlighter',pen:'✏️ Pen',text:'🔤 Text box',erase:'🧽 Eraser',undo:'↶ Undo',color:'Colour',drawTitle:'Private: kept on this computer; the PDF itself is not changed',
    textPh:'Text… (Enter keeps it, Shift+Enter a new line, Esc cancels)',saveFailed:'The drawing was not saved.',
    solution:'✍️ New solution beside',solutionTitle:'A Markdown solution of this course with this PDF as its statement, opened beside it',solutionFailed:'The solution could not be created.',
    ocr:'∑ Image → LaTeX',ocrTitle:'Drag a box around a formula: a local model reads it as LaTeX, for you to check (nothing leaves this computer)',ocrPick:'Drag a box around the formula on the page.',ocrReading:'Reading the formula…',
    ocrReview:'LaTeX to check (the model can make mistakes):',ocrCopy:'📋 Copy',ocrInsert:'✍️ Into the solution',ocrInserted:'Inserted into the open solution.',ocrNoEditor:'No solution is open: copy it instead.',ocrCopied:'Copied.',
    ocrInstall:'Install image → LaTeX ({mb} MB: the runtime and the model, each file checked)',ocrNotYet:'The image → LaTeX model is not available in this version yet (its files are not pinned yet).',
    ocrInstalling:'Installing… {p}%',ocrFailed:'The installation did not finish ({e}). Press the button again.',ocrError:'The formula could not be read.',ocrBusy:'Another formula is being read; try again in a moment.'},
el:{find:'🔍 Εύρεση',findTitle:'Εύρεση σε αυτό το PDF (Ctrl+F)',findPh:'Εύρεση στο PDF',prevMatch:'Προηγούμενο (Shift+Enter)',nextMatch:'Επόμενο (Enter)',close:'Κλείσιμο',
    matchCase:'Aa',matchCaseTitle:'Διάκριση πεζών/κεφαλαίων',accents:'ά=α',accentsTitle:'Χωρίς τόνους',count:'{i}/{n} στη σελίδα {p}',none:'Δεν βρέθηκε σε αυτό το PDF.',searching:'Αναζήτηση στη σελίδα {p}…',noText:'Αυτή η σελίδα δεν έχει κείμενο (σκαναρισμένη;): εδώ δεν υπάρχει τι να βρεθεί ή να αντιγραφεί.',
    select:'𝙸 Κείμενο',selectTitle:'Επίλεξε το κείμενο της σελίδας με το ποντίκι· το Ctrl+C το αντιγράφει',copyPage:'📋 Αντιγραφή σελίδας',copyPageTitle:'Αντιγραφή όλου του κειμένου της σελίδας',copied:'Το κείμενο της σελίδας αντιγράφηκε.',copyFailed:'Το κείμενο δεν αντιγράφηκε.',
    highlight:'🖍 Μαρκαδόρος',pen:'✏️ Πένα',text:'🔤 Πλαίσιο κειμένου',erase:'🧽 Γόμα',undo:'↶ Αναίρεση',color:'Χρώμα',drawTitle:'Ιδιωτικά: μένουν σε αυτόν τον υπολογιστή· το ίδιο το PDF δεν αλλάζει',
    textPh:'Κείμενο… (Enter το κρατά, Shift+Enter νέα γραμμή, Esc ακύρωση)',saveFailed:'Το σχέδιο δεν αποθηκεύτηκε.',
    solution:'✍️ Νέα λύση δίπλα',solutionTitle:'Λύση Markdown αυτού του μαθήματος με αυτό το PDF ως εκφώνηση, ανοιχτή δίπλα του',solutionFailed:'Η λύση δεν δημιουργήθηκε.',
    ocr:'∑ Εικόνα → LaTeX',ocrTitle:'Σύρε ένα πλαίσιο γύρω από έναν τύπο: ένα τοπικό μοντέλο τον διαβάζει ως LaTeX, για να τον ελέγξεις (τίποτα δεν φεύγει από τον υπολογιστή)',ocrPick:'Σύρε ένα πλαίσιο γύρω από τον τύπο στη σελίδα.',ocrReading:'Ανάγνωση του τύπου…',
    ocrReview:'LaTeX για έλεγχο (το μοντέλο μπορεί να κάνει λάθη):',ocrCopy:'📋 Αντιγραφή',ocrInsert:'✍️ Στη λύση',ocrInserted:'Μπήκε στην ανοιχτή λύση.',ocrNoEditor:'Δεν υπάρχει ανοιχτή λύση: αντέγραψέ το.',ocrCopied:'Αντιγράφηκε.',
    ocrInstall:'Εγκατάσταση εικόνας → LaTeX ({mb} MB: runtime και μοντέλο, κάθε αρχείο ελεγμένο)',ocrNotYet:'Το μοντέλο εικόνας → LaTeX δεν είναι ακόμη διαθέσιμο σε αυτή την έκδοση (τα αρχεία του δεν έχουν ακόμη pins).',
    ocrInstalling:'Εγκατάσταση… {p}%',ocrFailed:'Η εγκατάσταση δεν ολοκληρώθηκε ({e}). Πάτα ξανά το κουμπί.',ocrError:'Ο τύπος δεν διαβάστηκε.',ocrBusy:'Διαβάζεται άλλος τύπος· δοκίμασε σε λίγο.'}};
Object.assign(ptWords.en,{image:'🖼 Picture',imageTitle:'Put a picture on the page: choose, drop or paste a PNG or JPEG. Private: kept on this computer; the PDF itself is not changed',
    imageChoose:'Choose a picture…',imageChooseTitle:'Choose a PNG or JPEG picture to put on this page',imageHint:'Drag the picture to move it, a corner to resize it; Delete removes it.',
    imageBad:'Only PNG or JPEG pictures, up to 8 MB.',imageFailed:'The picture was not added.',imageMissing:'The picture’s file is missing.',imageMany:'At most 100 pictures per PDF.',
    export:'📄 Export PDF',exportTitle:'Make a new PDF of this one with the drawings and pictures on its pages (the pages become pictures: their text cannot be selected). This PDF is not changed',
    exportCancel:'Stop the export',exporting:'Exporting page {i} of {n}…',exported:'The new PDF ({n} pages) was saved.',exportFailed:'The PDF was not exported.',exportStopped:'The export was stopped.',
    exportMany:'A PDF of more than {n} pages is not exported here.'});
Object.assign(ptWords.el,{image:'🖼 Εικόνα',imageTitle:'Βάλε μια εικόνα στη σελίδα: διάλεξε, σύρε ή κάνε επικόλληση PNG ή JPEG. Ιδιωτικά: μένει σε αυτόν τον υπολογιστή· το ίδιο το PDF δεν αλλάζει',
    imageChoose:'Επιλογή εικόνας…',imageChooseTitle:'Διάλεξε μια εικόνα PNG ή JPEG για αυτή τη σελίδα',imageHint:'Σύρε την εικόνα για να τη μετακινήσεις, μια γωνία για να αλλάξεις μέγεθος· το Delete την αφαιρεί.',
    imageBad:'Μόνο εικόνες PNG ή JPEG, έως 8 MB.',imageFailed:'Η εικόνα δεν προστέθηκε.',imageMissing:'Λείπει το αρχείο της εικόνας.',imageMany:'Έως 100 εικόνες ανά PDF.',
    export:'📄 Εξαγωγή PDF',exportTitle:'Φτιάχνει νέο PDF από αυτό, με τα σχέδια και τις εικόνες πάνω στις σελίδες (οι σελίδες γίνονται εικόνες: το κείμενό τους δεν επιλέγεται). Αυτό το PDF δεν αλλάζει',
    exportCancel:'Διακοπή εξαγωγής',exporting:'Εξαγωγή σελίδας {i} από {n}…',exported:'Το νέο PDF ({n} σελίδες) αποθηκεύτηκε.',exportFailed:'Το PDF δεν εξήχθη.',exportStopped:'Η εξαγωγή διακόπηκε.',
    exportMany:'PDF με περισσότερες από {n} σελίδες δεν εξάγεται εδώ.'});
const ptWord=(k,v={})=>String(ptWords[lang]?.[k]??ptWords.en[k]).replace(/\{(\w+)\}/g,(_,n)=>v[n]??'');
const PT_COLORS={yellow:'#ffd60a',green:'#38b000',pink:'#ff5fa2',blue:'#2f80ed',red:'#d62828',black:'#1d1d1f'};
const PT_WIDTH={highlight:180,pen:25,text:180};  // 1/10000 of the page's width
const PT_RANGE=25,PT_MAX_POINTS=4000;
const PT_PIC_MAX=8*1024*1024,PT_PIC_TYPES=['image/png','image/jpeg'],PT_PICS=100,PT_EXPORT_PAGES=200,PT_EXPORT_ZOOM=150;  // = desmou.core.ink.MAX_IMAGE_BYTES, MAX_IMAGES
const ptPics=new Map();     // SHA-256 -> {blob, url}: the bytes stay here, so an undo can put back a file the server released
const ptReleased=new Set(); // SHA-256s a removal may have released on the server (put back before the next write that names them)
const ptInk=new Map();  // key -> {items, revision, views:Set, ready:Promise, saving, again, deleted:Set}

// ------------------------------------------------------------------ text: find, select, copy
// Lines of a page: runs of characters with boxes on the same line, left to right; a generated line
// break or a jump back ends a run. Each run: [start, end) in the text and its box (1/10000).
function ptRuns(text,boxes){
    const runs=[];let run=null;
    const end=()=>{if(run&&run.b>run.a)runs.push(run);run=null;};
    for(let i=0;i<text.length;i++){
        const c=text[i],l=boxes[4*i],t=boxes[4*i+1],r=boxes[4*i+2],b=boxes[4*i+3],has=r>l&&b>t;  // a space's box has no height: it joins the line
        if(c==='\r'||c==='\n'){end();continue;}
        if(!has){if(run){run.b=i+1;}continue;}
        const h=b-t;
        if(run&&(Math.abs(t-run.t)>Math.max(h,run.h)*0.6||l<run.r-Math.max(h,run.h)*1.5)) end();
        if(!run)run={a:i,b:i+1,l,t,r,bt:b,h};
        else{run.b=i+1;run.l=Math.min(run.l,l);run.t=Math.min(run.t,t);run.r=Math.max(run.r,r);run.bt=Math.max(run.bt,b);run.h=Math.max(run.h,h);}
    }
    end();
    return runs.map(x=>({a:x.a,b:x.b,l:x.l,t:x.t,r:x.r,bt:x.bt}));
}
// The boxes of [a, b) in the text, one per line (for the highlights of a match).
function ptRects(text,boxes,a,b){
    const out=[];let cur=null;
    for(let i=a;i<b&&i<text.length;i++){
        const l=boxes[4*i],t=boxes[4*i+1],r=boxes[4*i+2],bt=boxes[4*i+3];
        if(!(r>l&&bt>t))continue;
        if(cur&&Math.abs(t-cur.t)<=Math.max(bt-t,cur.bt-cur.t)*0.6&&l>=cur.l-1){cur.r=Math.max(cur.r,r);cur.t=Math.min(cur.t,t);cur.bt=Math.max(cur.bt,bt);}
        else{if(cur)out.push(cur);cur={l,t,r,bt};}
    }
    if(cur)out.push(cur);
    return out;
}
// Matches of the query in a text, as the editor's find bar finds them (findbar.js), else a plain search.
function ptMatches(text,query,opts){
    if(!query)return [];
    if(typeof fbScan==='function'){const r=fbScan(text,query,{regex:false,word:false,matchCase:!!opts.matchCase,accents:!!opts.accents},2000);return r.error?[]:r.matches.map(m=>[m.a,m.b]);}
    const hay=opts.matchCase?text:text.toLowerCase(),q=opts.matchCase?query:query.toLowerCase(),out=[];
    for(let i=hay.indexOf(q);i>=0&&out.length<2000;i=hay.indexOf(q,i+Math.max(1,q.length)))out.push([i,i+q.length]);
    return out;
}
const ptPageText=(text)=>String(text).replace(/\r\n/g,'\n').replace(/\r/g,'\n');

// ------------------------------------------------------------------ drawings store (/api/ink)
function ptId(){const b=new Uint8Array(8);crypto.getRandomValues(b);return [...b].map(x=>x.toString(16).padStart(2,'0')).join('');}
function ptStore(key){
    let s=ptInk.get(key);
    if(!s){s={items:[],revision:null,views:new Set(),ready:null,saving:false,again:false,deleted:new Set(),failed:false};ptInk.set(key,s);
        s.ready=api('/api/ink/read',{key}).then(r=>{s.items=r.value?.items||[];s.revision=r.revision;}).catch(()=>{s.failed=true;});}
    return s;
}
async function ptUpload(blob){
    const r=await fetch('/api/ink/image',{method:'POST',headers:{'X-DesMou-Session':session,'Content-Type':'application/octet-stream'},credentials:'omit',cache:'no-store',body:blob});
    if(!r.ok){const e=Error('upload');e.status=r.status;throw e;}
    return r.json();
}
// The picture of a stored file, from this window's memory or from the private store (the same route the image viewer uses).
async function ptPicture(sha){
    const have=ptPics.get(sha);if(have)return have;
    const r=await fvPost('/api/file-bytes',{file:sha,name:'picture'});if(!r.ok)throw Error('missing');
    const blob=await r.blob(),made={blob,url:URL.createObjectURL(blob)};
    ptPics.set(sha,made);return made;
}
function ptNoteRemoved(before,after){
    const keep=new Set(after.filter(i=>i.kind==='image').map(i=>i.file));
    for(const i of before)if(i.kind==='image'&&!keep.has(i.file))ptReleased.add(i.file);
}
async function ptSave(key,ref){
    const s=ptInk.get(key);if(!s)return;
    if(s.saving){s.again=true;return;}
    s.saving=true;
    try{
        for(let tries=0;tries<3;tries++){
            for(const i of s.items)if(i.kind==='image'&&ptReleased.has(i.file)){const held=ptPics.get(i.file);if(held)await ptUpload(held.blob);ptReleased.delete(i.file);}
            const name=typeof annName==='function'?annName(ref):String(ref.path||'PDF').split('/').at(-1);
            const value=s.items.length?{ref,name:String(name).slice(0,255).replace(/[/\\]/g,'_')||'PDF',items:s.items}:null;
            try{const r=await api('/api/ink/write',{key,expected:s.revision,value});s.revision=r.revision;s.deleted.clear();break;}
            catch(e){
                if(e?.status!==409||tries===2)throw e;
                // Another view of this PDF wrote first: keep its items, add ours, drop what we erased.
                const r=await api('/api/ink/read',{key});const mine=new Map(s.items.map(i=>[i.id,i]));
                const theirs=(r.value?.items||[]).filter(i=>!s.deleted.has(i.id));
                s.items=[...theirs,...[...mine.values()].filter(i=>!theirs.some(x=>x.id===i.id))];s.revision=r.revision;
            }
        }
    }catch{for(const v of s.views)v.say(ptWord('saveFailed'));}
    finally{s.saving=false;for(const v of s.views)v.drawInk();if(s.again){s.again=false;ptSave(key,ref);}}
}

// ------------------------------------------------------------------ the tools of one PDF view
function ptMount(panel,t,ctx){
    const doc=()=>panel.ownerDocument||document;
    const el=(tag,text,cls)=>{const e=node(tag,text);if(cls)e.className=cls;return e;};
    const key=typeof annKey==='function'?annKey(t.ref,'pdf'):null;
    const state={mode:'select',color:'yellow',query:'',opts:{matchCase:false,accents:true},hits:[],current:-1,undo:[],pending:null,disposed:false,selected:null};
    const pages=new Map();   // page -> {text, boxes}
    const texts=new Map();   // page -> text (find on other pages)
    // Toolbar
    const bar=el('div','','pt-bar');bar.setAttribute('role','toolbar');
    const tool=(k,title,fn)=>{const b=button(ptWord(k),fn);b.dataset.pt=k;if(title)b.title=ptWord(title);return b;};
    const findButton=tool('find','findTitle',()=>openFind());
    const modes=['select','highlight','pen','text','image','erase','ocr'].map(m=>{const b=tool(m,m==='select'?'selectTitle':m==='ocr'?'ocrTitle':m==='image'?'imageTitle':'drawTitle',()=>setMode(m));b.dataset.ptMode=m;return b;});
    const color=node('select');color.className='pt-color';color.setAttribute('aria-label',ptWord('color'));color.dataset.pt='color';
    for(const c of Object.keys(PT_COLORS)){const o=node('option','●');o.value=c;o.style.color=PT_COLORS[c];color.append(o);}
    color.onchange=()=>{state.color=color.value;color.style.color=PT_COLORS[color.value];};color.style.color=PT_COLORS.yellow;
    const undo=tool('undo',null,()=>undoLast());
    const copy=tool('copyPage','copyPageTitle',()=>copyPage());
    const solution=tool('solution','solutionTitle',()=>newSolution());
    // D397: the picture's file chooser (shown in the picture mode) and the export of a new PDF.
    const fileInput=node('input');fileInput.type='file';fileInput.accept='image/png,image/jpeg';fileInput.hidden=true;fileInput.dataset.pt='imageFile';fileInput.setAttribute('aria-label',ptWord('imageChoose'));
    fileInput.onchange=()=>{const f=fileInput.files?.[0];fileInput.value='';if(f)addPicture(f,null);};
    const imageChoose=tool('imageChoose','imageChooseTitle',()=>fileInput.click());imageChoose.hidden=true;
    const exportButton=tool('export','exportTitle',()=>exportPdf());
    const canSolve=typeof docsCreate==='function'&&!(typeof nativeChild!=='undefined'&&nativeChild)&&!t.ref?.doc;
    solution.hidden=!canSolve;
    const drawing=!!key&&!(typeof nativeChild!=='undefined'&&nativeChild);
    for(const b of modes.slice(1))b.hidden=!drawing;color.hidden=undo.hidden=exportButton.hidden=!drawing;
    modes.at(-1).hidden=typeof nativeChild!=='undefined'&&!!nativeChild;  // USER D240: image → LaTeX (a local model)
    bar.append(findButton,...modes,imageChoose,fileInput,color,undo,copy,exportButton,solution);
    // Find row
    const find=el('div','','pt-find');find.hidden=true;
    const input=node('input');input.type='search';input.placeholder=ptWord('findPh');input.setAttribute('aria-label',ptWord('findPh'));input.dataset.pt='query';
    const toggle=(k,title,opt)=>{const b=tool(k,title,()=>{state.opts[opt]=!state.opts[opt];b.setAttribute('aria-pressed',String(state.opts[opt]));search(0);});b.setAttribute('aria-pressed',String(state.opts[opt]));return b;};
    const prev=tool('prevMatch',null,()=>step(-1));prev.textContent='↑';prev.title=ptWord('prevMatch');
    const next=tool('nextMatch',null,()=>step(1));next.textContent='↓';next.title=ptWord('nextMatch');
    const info=el('span','','pt-info');info.setAttribute('role','status');info.dataset.pt='info';
    const close=tool('close',null,()=>closeFind());close.textContent='×';close.title=ptWord('close');
    find.append(input,prev,next,toggle('matchCase','matchCaseTitle','matchCase'),toggle('accents','accentsTitle','accents'),info,close);
    // Layers over the page (in the stage of pdf_viewer.js, with the comment pins)
    const textLayer=el('div','','pt-text');textLayer.dataset.ptLayer='text';
    const hitLayer=el('div','','pt-hits');
    const svg=doc().createElementNS('http://www.w3.org/2000/svg','svg');svg.setAttribute('class','pt-ink');svg.setAttribute('viewBox','0 0 10000 10000');svg.setAttribute('preserveAspectRatio','none');
    const notes=el('div','','pt-notes');
    const pics=el('div','','pt-pics');pics.dataset.ptLayer='pictures';  // D397: under the text layer and the strokes
    ctx.stage.append(pics,hitLayer,textLayer,svg,notes);
    let timer=null,editor=null;
    input.oninput=()=>{clearTimeout(timer);timer=setTimeout(()=>search(0),180);};
    input.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();step(e.shiftKey?-1:1);}else if(e.key==='Escape'){e.preventDefault();closeFind();}};
    const keys=e=>{
        if((e.ctrlKey||e.metaKey)&&!e.altKey&&(e.key==='f'||e.key==='F')){e.preventDefault();e.stopPropagation();openFind();}
        else if(e.key==='F3'){e.preventDefault();step(e.shiftKey?-1:1);}
        else if((e.ctrlKey||e.metaKey)&&(e.key==='z'||e.key==='Z')&&state.mode!=='select'&&!editor){e.preventDefault();undoLast();}
        else if(state.mode==='image'&&state.selected&&!editor&&!['INPUT','TEXTAREA','SELECT'].includes(e.target?.tagName)&&pageItems().some(i=>i.id===state.selected)){
            if(e.key==='Delete'||e.key==='Backspace'){e.preventDefault();erase(state.selected);}
            else if(e.key==='Escape'){e.preventDefault();state.selected=null;drawPics();}
        }
    };
    panel.addEventListener('keydown',keys);
    // Ctrl+F with nothing focused (after a click on the page's margin): the focused view's find.
    const loose=e=>{if((e.ctrlKey||e.metaKey)&&!e.altKey&&(e.key==='f'||e.key==='F')&&(!e.target||e.target===doc().body||e.target===doc().documentElement)&&typeof dockFocus!=='undefined'&&dockFocus===t.id&&panel.isConnected){e.preventDefault();openFind();}};
    // Adoption changes ownerDocument. Unsubscribe from the document we actually
    // registered with, including when a popup closes before the next render.
    let keyDoc;
    panel.onDocumentChange=()=>{
        if(keyDoc===doc())return;
        if(keyDoc)pictureUp();
        keyDoc?.removeEventListener?.('keydown',loose);
        keyDoc=doc();
        keyDoc.addEventListener?.('keydown',loose);
        watch();
    };
    const say=(text)=>{ctx.status.textContent=text;};
    const ocr=el('div','','pt-ocr');ocr.hidden=true;ocr.dataset.pt='ocrPanel';ocr.setAttribute('role','region');
    let ocrReady=false,ocrBusy=false,ocrSize=384;
    setMode('select');
    // A view drawn while hidden (an inactive tab, a restored layout) has no size: when the page
    // image gets one, or another, draw the text layer and the drawings again.
    // USER D257: drawn after the observer's callback (a task of this window, which is never
    // closed under the view), so drawing never resizes what is observed while its notifications
    // are delivered; and observed by the observer of the window the image is in now (a view moves
    // between windows, D064), made again after a move (`watch`, also from `draw`).
    let shown='',later=0,observer=null,watched=null;
    const resized=()=>{
        if(later||state.disposed)return;
        later=setTimeout(()=>{later=0;
            const s=size(),k=s?Math.round(s.w)+'x'+Math.round(s.h):'';
            if(k===shown||state.disposed)return;shown=k;
            if(!s||ctx.image.hidden)return;
            drawInk();const v=pages.get(t.page);if(v)buildText(v);
        },0);
    };
    const watch=()=>{
        const d=ctx.image.ownerDocument,RO=d?.defaultView?.ResizeObserver;
        if(state.disposed||d===watched||typeof RO!=='function')return;
        observer?.disconnect();watched=d;observer=new RO(resized);observer.observe(ctx.image);
    };
    panel.onDocumentChange();

    function setMode(m){
        state.mode=m;for(const b of modes)b.setAttribute('aria-pressed',String(b.dataset.ptMode===m));
        ctx.stage.dataset.ptMode=m;closeEditor(true);
        imageChoose.hidden=m!=='image'||!drawing;if(m!=='image'&&state.selected){state.selected=null;drawPics();}
        if(m==='ocr')ocrOpen();else if(ocr.isConnected&&!ocrBusy)ocr.hidden=true;
    }
    // -- page text
    async function pageText(p){
        if(pages.has(p))return pages.get(p);
        const r=await api('/api/pdf-text',{ref:t.ref,page:p});
        const v={text:String(r.text||''),boxes:Array.isArray(r.boxes)?r.boxes:[]};
        if(pages.size>=40)pages.delete(pages.keys().next().value);
        pages.set(p,v);texts.set(r.page,v.text);return v;
    }
    async function rangeTexts(first){
        const last=Math.min(first+PT_RANGE-1,ctx.pages()??first);
        const r=await api('/api/pdf-text',{ref:t.ref,first,last});
        (r.texts||[]).forEach((x,i)=>texts.set(first+i,String(x)));
    }
    function size(){const box=ctx.image.getBoundingClientRect?.();return box&&box.width>0?{w:box.width,h:box.height}:null;}
    // The invisible text layer: one span per line, stretched to the line's box.
    function buildText(v){
        textLayer.replaceChildren();
        const s=size();if(!s||!v.text)return;
        let measure=null;try{measure=doc().createElement('canvas').getContext('2d');}catch{}
        for(const run of ptRuns(v.text,v.boxes)){
            const span=el('span',v.text.slice(run.a,run.b));
            const w=(run.r-run.l)/10000*s.w,h=(run.bt-run.t)/10000*s.h;
            Object.assign(span.style,{left:run.l/100+'%',top:run.t/100+'%',fontSize:Math.max(1,h*0.92).toFixed(2)+'px',lineHeight:h.toFixed(2)+'px'});
            if(measure){measure.font=Math.max(1,h*0.92).toFixed(2)+'px sans-serif';const m=measure.measureText(span.textContent).width;if(m>0)span.style.transform='scaleX('+(w/m).toFixed(4)+')';}
            textLayer.append(span,doc().createTextNode('\n'));
        }
    }
    function drawHits(){
        hitLayer.replaceChildren();
        const v=pages.get(t.page);if(!v)return;
        state.hits.forEach(([a,b],i)=>{for(const r of ptRects(v.text,v.boxes,a,b)){const d=el('div','',i===state.current?'pt-hit pt-current':'pt-hit');Object.assign(d.style,{left:r.l/100+'%',top:r.t/100+'%',width:(r.r-r.l)/100+'%',height:(r.bt-r.t)/100+'%'});hitLayer.append(d);}});
        hitLayer.querySelector?.('.pt-current')?.scrollIntoView?.({block:'nearest',inline:'nearest'});
    }
    function report(){
        if(!state.query){info.textContent='';return;}
        info.textContent=state.hits.length?ptWord('count',{i:state.current+1,n:state.hits.length,p:t.page}):ptWord('none');
    }
    // Matches on the shown page; `at` 0: the first, -1: the last.
    async function search(at){
        state.query=input.value;state.hits=[];state.current=-1;
        if(!state.query){drawHits();report();return;}
        try{const v=await pageText(t.page);state.hits=ptMatches(v.text,state.query,state.opts);}catch{state.hits=[];}
        if(state.hits.length){state.current=at<0?state.hits.length-1:0;drawHits();report();return;}
        drawHits();await step(1,true);
    }
    // The next (+1) or previous (−1) match: on this page, else on the nearest page that has one.
    async function step(dir,fromSearch=false){
        if(!state.query)return;
        if(!fromSearch&&state.hits.length){const n=state.current+dir;if(n>=0&&n<state.hits.length){state.current=n;drawHits();report();return;}}
        const total=ctx.pages();if(!total){report();return;}
        for(let k=1;k<=total;k++){
            const p=((t.page-1+dir*k)%total+total)%total+1;
            if(!texts.has(p)){info.textContent=ptWord('searching',{p});try{await rangeTexts(dir>0?p:Math.max(1,p-PT_RANGE+1));}catch{break;}}
            if(state.disposed)return;
            if(ptMatches(texts.get(p)??'',state.query,state.opts).length){
                if(p===t.page&&fromSearch)break;
                state.pending=dir;ctx.goto(p);return;
            }
        }
        state.hits=[];state.current=-1;drawHits();report();
    }
    function openFind(){
        if(!find.isConnected)bar.after(find);
        find.hidden=false;
        const sel=String(doc().getSelection?.()||'').trim();if(sel&&!sel.includes('\n')&&sel.length<=200)input.value=sel;
        input.focus();input.select?.();if(input.value)search(0);
    }
    function closeFind(){find.hidden=true;state.query='';state.hits=[];state.current=-1;drawHits();info.textContent='';}
    async function copyPage(){
        try{const v=await pageText(t.page);if(!v.text.trim()){say(ptWord('noText'));return;}await navigator.clipboard.writeText(ptPageText(v.text));say(ptWord('copied'));}
        catch{say(ptWord('copyFailed'));}
    }
    // -- drawings
    const store=drawing?ptStore(key):null;
    const view={say,drawInk:()=>drawInk()};
    if(store){store.views.add(view);store.ready.then(()=>{if(!state.disposed)drawInk();});}
    function pageItems(){return store?store.items.filter(i=>i.page===t.page):[];}
    function strokeWidth(item,s){return Math.max(1,item.width/10000*s.w);}
    function drawInk(){
        svg.replaceChildren();notes.replaceChildren();pics.replaceChildren();
        const s=size();if(!s||!store||ctx.image.hidden)return;
        drawPics();
        for(const item of pageItems()){
            if(item.kind==='image')continue;
            if(item.kind==='text'){
                const d=el('div',item.text,'pt-note');d.dataset.ptItem=item.id;
                Object.assign(d.style,{left:item.points[0]/100+'%',top:item.points[1]/100+'%',color:PT_COLORS[item.color],fontSize:(item.width/10000*s.w).toFixed(2)+'px'});
                d.onclick=e=>{if(state.mode==='erase'){e.stopPropagation();erase(item.id);}};
                notes.append(d);continue;
            }
            const path=doc().createElementNS('http://www.w3.org/2000/svg','path');
            path.setAttribute('d',ptPath(item.points));path.setAttribute('class','pt-stroke pt-'+item.kind);
            path.setAttribute('stroke',PT_COLORS[item.color]);path.setAttribute('stroke-width',strokeWidth(item,s).toFixed(2));
            path.setAttribute('vector-effect','non-scaling-stroke');path.dataset.ptItem=item.id;
            svg.append(path);
        }
    }
    function remember(){state.undo.push(store.items.slice());if(state.undo.length>50)state.undo.shift();}
    function add(item){remember();store.items=[...store.items,item];drawInk();ptSave(key,t.ref);}
    function erase(id){
        remember();store.deleted.add(id);const before=store.items;store.items=store.items.filter(i=>i.id!==id);ptNoteRemoved(before,store.items);
        if(state.selected===id)state.selected=null;drawInk();ptSave(key,t.ref);
    }
    function undoLast(){
        if(!store||!state.undo.length)return;
        const before=state.undo.pop(),now=new Set(before.map(i=>i.id));
        for(const i of store.items)if(!now.has(i.id))store.deleted.add(i.id);
        ptNoteRemoved(store.items,before);store.items=before;
        if(state.selected&&!now.has(state.selected))state.selected=null;drawInk();ptSave(key,t.ref);
    }
    // -- pictures (D397, S2 of D264): a box of two corners (1/10000 of the page), drawn under the strokes
    function drawPics(){
        pics.replaceChildren();
        if(!store)return;
        for(const item of pageItems()){
            if(item.kind!=='image')continue;
            const [x1,y1,x2,y2]=item.points,box=el('div','','pt-pic');box.dataset.ptItem=item.id;box.dataset.ptFile=item.file;
            Object.assign(box.style,{left:x1/100+'%',top:y1/100+'%',width:(x2-x1)/100+'%',height:(y2-y1)/100+'%'});
            const img=node('img');img.alt='';img.draggable=false;box.append(img);
            ptPicture(item.file).then(made=>{if(!state.disposed)img.src=made.url;},()=>{box.className+=' pt-missing';box.append(el('span',ptWord('imageMissing'),'pt-pic-note'));});
            if(state.selected===item.id){box.className+=' pt-selected';for(const c of ['nw','ne','sw','se']){const h=el('span','','pt-handle');h.dataset.ptHandle=c;box.append(h);}}
            box.addEventListener('pointerdown',e=>pictureDown(e,item));
            pics.append(box);
        }
    }
    const PIC_MIN=100;  // = desmou.core.ink.MIN_BOX
    let moving=null;
    function pictureDown(e,item){
        if(e.button!==0||!store)return;
        if(state.mode==='erase'){e.preventDefault();e.stopPropagation();erase(item.id);return;}
        if(state.mode!=='image')return;
        e.preventDefault();e.stopPropagation();
        (ctx.stage.parentElement||ctx.stage).focus?.();   // the Delete key reaches this view
        const handle=e.target?.dataset?.ptHandle||null;
        if(state.selected!==item.id){state.selected=item.id;drawPics();}
        const box=[...pics.children].find(c=>c.dataset?.ptItem===item.id);
        moving={owner:doc(),item,handle,box,start:point(e),origin:item.points.slice(),points:item.points.slice()};
        doc().addEventListener?.('pointermove',pictureMove);doc().addEventListener?.('pointerup',pictureUp);doc().addEventListener?.('pointercancel',pictureUp);
    }
    function pictureMove(e){
        if(!moving)return;
        const [px,py]=point(e),[x1,y1,x2,y2]=moving.origin,w=x2-x1,h=y2-y1,clamp=(v,lo,hi)=>Math.max(lo,Math.min(hi,v));
        let next;
        if(!moving.handle){
            const dx=clamp(px-moving.start[0],-x1,10000-x2),dy=clamp(py-moving.start[1],-y1,10000-y2);
            next=[x1+dx,y1+dy,x2+dx,y2+dy];
        }else{   // a corner: the opposite one stays, the picture keeps its proportions
            const west=moving.handle.includes('w'),north=moving.handle.includes('n'),ax=west?x2:x1,ay=north?y2:y1;
            const room=[west?ax:10000-ax,north?ay:10000-ay];
            let nw=clamp(Math.abs(px-ax),PIC_MIN,Math.max(PIC_MIN,room[0])),nh=nw*h/w;
            if(nh>room[1]){nh=Math.max(PIC_MIN,room[1]);nw=nh*w/h;}
            if(nh<PIC_MIN){nh=PIC_MIN;nw=nh*w/h;}
            nw=Math.round(nw);nh=Math.round(nh);
            next=[west?ax-nw:ax,north?ay-nh:ay,west?ax:ax+nw,north?ay:ay+nh];
        }
        moving.points=next;
        if(moving.box)Object.assign(moving.box.style,{left:next[0]/100+'%',top:next[1]/100+'%',width:(next[2]-next[0])/100+'%',height:(next[3]-next[1])/100+'%'});
    }
    function pictureUp(){
        const m=moving;moving=null;
        if(!m)return;
        m.owner.removeEventListener?.('pointermove',pictureMove);m.owner.removeEventListener?.('pointerup',pictureUp);m.owner.removeEventListener?.('pointercancel',pictureUp);
        if(!store||m.points.every((v,i)=>v===m.origin[i]))return;
        remember();store.deleted.add(m.item.id);   // our version wins over another view's older one when the write conflicts
        store.items=store.items.map(i=>i.id===m.item.id?{...i,points:m.points}:i);drawInk();ptSave(key,t.ref);
    }
    async function addPicture(file,at){
        if(!store||!file)return;
        if(!PT_PIC_TYPES.includes(file.type)||file.size>PT_PIC_MAX||file.size<24){say(ptWord('imageBad'));return;}
        if(store.items.filter(i=>i.kind==='image').length>=PT_PICS){say(ptWord('imageMany'));return;}
        let info;
        try{info=await ptUpload(file);}catch(e){say(ptWord(e?.status===400?'imageBad':'imageFailed'));return;}
        if(state.disposed)return;
        if(!ptPics.has(info.sha256))ptPics.set(info.sha256,{blob:file,url:URL.createObjectURL(file)});
        ptReleased.delete(info.sha256);
        const s=size(),aspect=s?s.h/s.w:1.414;   // the page's height over its width, so the picture keeps its own proportions
        let w=4000,h=Math.round(w*info.height/info.width/aspect);
        if(h>6000){h=6000;w=Math.round(h*aspect*info.width/info.height);}
        w=Math.max(PIC_MIN,Math.min(10000,w));h=Math.max(PIC_MIN,Math.min(10000,h));
        const cx=at?at[0]:5000,cy=at?at[1]:5000,x1=Math.max(0,Math.min(10000-w,Math.round(cx-w/2))),y1=Math.max(0,Math.min(10000-h,Math.round(cy-h/2)));
        const item={id:ptId(),page:t.page,kind:'image',color:'black',width:5,points:[x1,y1,x1+w,y1+h],text:'',created:Math.floor(Date.now()/1000),file:info.sha256};
        state.selected=item.id;setMode('image');add(item);say(ptWord('imageHint'));
    }
    // A picture dropped on the page goes onto it (a file of another kind keeps going to the Inbox); a pasted one goes to its middle.
    const pictureOf=files=>[...(files||[])].find(f=>PT_PIC_TYPES.includes(f.type));
    const hasPicture=e=>drawing&&[...(e.dataTransfer?.items||[])].some(i=>i.kind==='file'&&PT_PIC_TYPES.includes(i.type));
    ctx.stage.addEventListener('dragover',e=>{if(hasPicture(e)){e.preventDefault();e.stopPropagation();}});
    ctx.stage.addEventListener('drop',e=>{
        const f=drawing?pictureOf(e.dataTransfer?.files):null;if(!f)return;
        e.preventDefault();e.stopPropagation();addPicture(f,point(e));
    });
    const pasted=e=>{
        if(!drawing||['INPUT','TEXTAREA'].includes(e.target?.tagName))return;
        const f=pictureOf(e.clipboardData?.files);if(!f)return;
        e.preventDefault();addPicture(f,null);
    };
    panel.addEventListener('paste',pasted);
    ctx.stage.addEventListener('pointerdown',e=>{if(state.selected&&!e.target?.closest?.('.pt-pic')){state.selected=null;drawPics();}});
    // -- a new PDF with the drawings and pictures (each page is rendered by the sandboxed renderer, as for the view)
    let exporting=null;
    async function exportPdf(){
        if(exporting){exporting.abort();return;}
        const total=ctx.pages();if(!total||!store)return;
        if(total>PT_EXPORT_PAGES){say(ptWord('exportMany',{n:PT_EXPORT_PAGES}));return;}
        const run=new AbortController();exporting=run;exportButton.textContent=ptWord('exportCancel');
        try{
            await store.ready;
            const out=[];
            for(let page=1;page<=total;page++){
                say(ptWord('exporting',{i:page,n:total}));
                out.push(await ptExportPage(t.ref,page,store.items.filter(i=>i.page===page),run.signal,doc()));
            }
            const base=String(typeof annName==='function'?annName(t.ref):'PDF').replace(/\.pdf$/i,'').replace(/[\\/:*?"<>|\u0000-\u001f]/g,'_').trim().slice(0,120)||'PDF';
            ptDownload(ptPdfBuild(out,base),base+' (DesMou).pdf',doc());
            say(ptWord('exported',{n:total}));
        }catch{say(ptWord(run.signal.aborted?'exportStopped':'exportFailed'));}
        finally{exporting=null;exportButton.textContent=ptWord('export');}
    }
    const point=(e)=>{const b=ctx.image.getBoundingClientRect();const c=v=>Math.max(0,Math.min(10000,Math.round(v*10000)));return [c((e.clientX-b.left)/b.width),c((e.clientY-b.top)/b.height)];};
    let live=null;
    let box=null;
    svg.addEventListener('pointerdown',e=>{
        if(state.mode==='ocr'&&e.button===0&&ocrReady){e.preventDefault();svg.setPointerCapture?.(e.pointerId);const p=point(e);box={a:p,b:p,el:el('div','','pt-rect')};ctx.stage.append(box.el);drawBox();return;}
        if(store&&state.mode==='erase'&&e.button===0){e.preventDefault();const s=size(),hit=s&&(ptNearest(pageItems(),point(e),s)||ptPictureAt(pageItems(),point(e)));if(hit)erase(hit);return;}
        if(!store||!['highlight','pen','text'].includes(state.mode)||e.button!==0)return;
        e.preventDefault();
        if(state.mode==='text'){openEditor(point(e));return;}
        svg.setPointerCapture?.(e.pointerId);
        const s=size();if(!s)return;
        live={points:point(e),path:doc().createElementNS('http://www.w3.org/2000/svg','path'),kind:state.mode};
        live.path.setAttribute('class','pt-stroke pt-'+state.mode);live.path.setAttribute('stroke',PT_COLORS[state.color]);
        live.path.setAttribute('stroke-width',strokeWidth({width:PT_WIDTH[state.mode]},s).toFixed(2));live.path.setAttribute('vector-effect','non-scaling-stroke');
        live.path.setAttribute('d',ptPath(live.points));svg.append(live.path);
    });
    svg.addEventListener('pointermove',e=>{
        if(box){box.b=point(e);drawBox();return;}
        if(!live)return;const [x,y]=point(e),n=live.points.length;
        if(Math.hypot(x-live.points[n-2],y-live.points[n-1])<12||n>=2*PT_MAX_POINTS)return;
        live.points.push(x,y);live.path.setAttribute('d',ptPath(live.points));
    });
    const finish=()=>{
        if(box){const b=box;box=null;b.el.remove();ocrRead(b.a,b.b);return;}
        if(!live)return;const l=live;live=null;
        const points=l.points.length===2?[...l.points,Math.min(10000,l.points[0]+1),l.points[1]]:l.points;
        add({id:ptId(),page:t.page,kind:l.kind,color:state.color,width:PT_WIDTH[l.kind],points,text:'',created:Math.floor(Date.now()/1000)});
    };
    svg.addEventListener('pointerup',finish);svg.addEventListener('pointercancel',finish);
    function openEditor(at){
        closeEditor(true);
        const area=node('textarea');area.className='pt-editor';area.placeholder=ptWord('textPh');area.dataset.pt='note';
        Object.assign(area.style,{left:at[0]/100+'%',top:at[1]/100+'%',color:PT_COLORS[state.color]});
        editor={area,at,color:state.color};
        area.onkeydown=e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();closeEditor(false);}else if(e.key==='Escape'){e.preventDefault();closeEditor(true);}e.stopPropagation();};
        area.onblur=()=>closeEditor(false);
        ctx.stage.append(area);area.focus();
    }
    function closeEditor(cancel){
        if(!editor)return;const e=editor;editor=null;
        const text=e.area.value.replace(/\r/g,'').slice(0,2000);e.area.remove();
        if(!cancel&&text.trim())add({id:ptId(),page:t.page,kind:'text',color:e.color,width:PT_WIDTH.text,points:e.at,text,created:Math.floor(Date.now()/1000)});
    }
    // -- image → LaTeX (USER D240; desmou/ocr_model.py): a box on the page, read by a local model
    function drawBox(){const l=Math.min(box.a[0],box.b[0]),t=Math.min(box.a[1],box.b[1]);Object.assign(box.el.style,{left:l/100+'%',top:t/100+'%',width:Math.abs(box.b[0]-box.a[0])/100+'%',height:Math.abs(box.b[1]-box.a[1])/100+'%'});}
    function ocrShow(...items){if(!ocr.isConnected)(find.isConnected?find:bar).after(ocr);ocr.hidden=false;ocr.replaceChildren(...items);}
    async function ocrOpen(){
        ocrReady=false;ocrShow(el('p',ptWord('ocrReading'),'pt-info'));
        let st;try{st=await api('/api/ocr-model');}catch{ocrShow(el('p',ptWord('ocrError'),'pt-info'));return;}
        if(state.disposed||state.mode!=='ocr')return;
        ocrSize=st.size||384;
        if(st.installed&&!st.runtime_missing?.length){ocrReady=true;ocrShow(el('p',ptWord('ocrPick'),'pt-info'));return;}
        if(!st.pinned){ocrShow(el('p',ptWord('ocrNotYet'),'pt-info'));return;}
        const go=button(ptWord('ocrInstall',{mb:Math.round((st.bytes||0)/1e6)+(st.runtime_missing?.length?110:0)}),()=>ocrInstall());go.dataset.pt='ocrInstall';
        ocrShow(go,el('p',st.licence||'','pt-info'));
    }
    async function ocrInstall(){
        try{await api('/api/ocr-model/install',{});}catch(e){if(e?.status!==409){ocrShow(el('p',ptWord('ocrFailed',{e:e?.status||'?'}),'pt-info'));return;}}
        for(;;){
            let st;try{st=await api('/api/ocr-model');}catch{break;}
            const job=st.job;if(state.disposed)return;
            if(!job||job.state!=='running'){if(job?.state==='succeeded'||st.installed)return ocrOpen();ocrShow(el('p',ptWord('ocrFailed',{e:job?.error||job?.state||'?'}),'pt-info'));return;}
            ocrShow(el('p',ptWord('ocrInstalling',{p:job.progress||0}),'pt-info'));
            await new Promise(r=>setTimeout(r,500));
        }
    }
    // The box's pixels from the shown raster, resized to the model's input (as tools/ocr_model_eval.py does).
    // D386: the shared piece (web/imgtex.js) does the drawing and the bytes; this box only turns its 0..10000 box into the page raster's pixels.
    function ocrPixels(a,b){
        const img=ctx.image,W=img.naturalWidth,H=img.naturalHeight;
        return imgtexPixels(img,{x:Math.min(a[0],b[0])/10000*W,y:Math.min(a[1],b[1])/10000*H,w:Math.abs(b[0]-a[0])/10000*W,h:Math.abs(b[1]-a[1])/10000*H},ocrSize,doc());
    }
    async function ocrRead(a,b){
        const pixels=ocrPixels(a,b);if(!pixels||ocrBusy)return;
        ocrBusy=true;ocrShow(el('p',ptWord('ocrReading'),'pt-info'));
        try{
            const r=await api('/api/ocr-model/recognize',{pixels,width:ocrSize,height:ocrSize});if(state.disposed)return;
            const area=node('textarea');area.className='pt-latex';area.value=r.latex||'';area.dataset.pt='latex';area.rows=3;
            const copyIt=button(ptWord('ocrCopy'),async()=>{try{await navigator.clipboard.writeText(area.value);say(ptWord('ocrCopied'));}catch{say(ptWord('copyFailed'));}});copyIt.dataset.pt='ocrCopy';
            const insert=button(ptWord('ocrInsert'),()=>ocrInsert(area.value));insert.dataset.pt='ocrInsert';
            ocrShow(el('p',ptWord('ocrReview'),'pt-info'),area,copyIt,insert);
        }catch(e){ocrShow(el('p',ptWord(e?.status===429?'ocrBusy':'ocrError'),'pt-info'));}
        finally{ocrBusy=false;}
    }
    // Into the open solution, at its caret: $$…$$ in Markdown, \[…\] in LaTeX (docs.js; one undo step).
    function ocrInsert(latex){say(ptWord(imgtexInsert(latex)?'ocrInserted':'ocrNoEditor'));}  // D386: web/imgtex.js
    // -- a new solution beside this PDF (docs.js)
    async function newSolution(){
        const ref=t.ref,a=ref.path&&typeof data!=='undefined'?(data?.artifacts||[]).find(x=>x.path===ref.path):null;
        const course=a?.course_id||(typeof annCourseOf==='function'?annCourseOf(ref):null)||'';
        const created=await docsCreate('markdown','solution',{course,exam:a?a.year+'\n'+a.period:'',title:'',problem:''});
        if(!created){say(ptWord('solutionFailed'));return;}
        const source=ref.file?{file:{sha256:ref.file,name:ref.name||(typeof annName==='function'?annName(ref):'statement.pdf')}}:ref.path?{public:{path:ref.path,blob:ref.blob}}:null;
        if(source)await docsSetStatement(created.id,source);
        // The editor goes to the other side of the PDF.
        const editorTab=dockTabs().find(x=>x.kind==='editor'&&x.ref===created.id),pdfGroup=dockGroupOf(t.id)?.id;
        if(editorTab&&['left','right'].includes(pdfGroup)){const side=pdfGroup==='right'?'left':'right';if(dockGroupOf(editorTab.id)?.id!==side)dockMove(editorTab.id,side);}
    }
    return {
        element:bar,
        // After each raster (pdf_viewer.js): the page's text layer, the matches, the drawings.
        async draw(){
            watch();drawInk();
            if(ctx.image.hidden){textLayer.replaceChildren();hitLayer.replaceChildren();return;}
            const page=t.page;
            try{const v=await pageText(page);if(state.disposed||page!==t.page)return;buildText(v);
                if(state.query){state.hits=ptMatches(v.text,state.query,state.opts);state.current=state.hits.length?(state.pending<0?state.hits.length-1:0):-1;state.pending=null;drawHits();report();}}
            catch{textLayer.replaceChildren();}
        },
        clear(){textLayer.replaceChildren();hitLayer.replaceChildren();svg.replaceChildren();notes.replaceChildren();pics.replaceChildren();},
        cleanup(){state.disposed=true;exporting?.abort();panel.removeEventListener('paste',pasted);pictureUp();observer?.disconnect();clearTimeout(later);clearTimeout(timer);panel.removeEventListener('keydown',keys);keyDoc?.removeEventListener?.('keydown',loose);keyDoc=null;delete panel.onDocumentChange;if(store)store.views.delete(view);closeEditor(true);},
        state,ptRuns,ptRects
    };
}
// An SVG path through the points (x, y, x, y, … in 1/10000).
function ptPath(points){let d='';for(let i=0;i+1<points.length;i+=2)d+=(i?'L':'M')+points[i]+' '+points[i+1];return d;}
// The stroke nearest to a point (1/10000 of the page), if within a few pixels of it (the eraser).
function ptNearest(items,[x,y],size){
    let best=null,bestD=Infinity;
    const px=(ax,ay)=>[ax/10000*size.w,ay/10000*size.h],[qx,qy]=px(x,y);
    for(const item of items){
        if(item.kind==='text'||item.kind==='image')continue;
        const pts=item.points,reach=Math.max(8,item.width/10000*size.w/2+4);
        for(let i=0;i+1<pts.length;i+=2){
            const [ax,ay]=px(pts[i],pts[i+1]),[bx,by]=i+3<pts.length?px(pts[i+2],pts[i+3]):[ax,ay];
            const dx=bx-ax,dy=by-ay,len=dx*dx+dy*dy,u=len?Math.max(0,Math.min(1,((qx-ax)*dx+(qy-ay)*dy)/len)):0;
            const d=Math.hypot(qx-ax-u*dx,qy-ay-u*dy);
            if(d<=reach&&d<bestD){bestD=d;best=item.id;}
        }
    }
    return best;
}

// The top-most picture whose box holds a point (1/10000 of the page), for the eraser.
function ptPictureAt(items,[x,y]){
    for(let i=items.length-1;i>=0;i--){const it=items[i];if(it.kind==='image'&&x>=it.points[0]&&x<=it.points[2]&&y>=it.points[1]&&y<=it.points[3])return it.id;}
    return null;
}
// ------------------------------------------------------------------ export: a new PDF (D397; D248 A (8))
// Lines of a text box as the page shows it: the saved line breaks, and words wrapped at 60% of the page's width.
function ptWrap(measure,text,width){
    const lines=[];
    for(const raw of String(text).split('\n')){
        let line='';
        for(const word of raw.split(/(?<= )/)){
            if(line&&measure(line+word)>width){lines.push(line.replace(/ +$/,''));line=word;}else line+=word;
        }
        lines.push(line.replace(/ +$/,''));
    }
    return lines;
}
// The items of one page onto a 2D context of the page's raster (W × H pixels): pictures, then strokes, then text, as the view stacks them.
// `pictures` maps a picture's SHA-256 to a drawable (an ImageBitmap).
function ptPaint(c,W,H,items,pictures){
    for(const it of items){
        if(it.kind!=='image')continue;
        const d=pictures.get(it.file);if(!d)continue;
        c.drawImage(d,it.points[0]/10000*W,it.points[1]/10000*H,(it.points[2]-it.points[0])/10000*W,(it.points[3]-it.points[1])/10000*H);
    }
    for(const it of items){
        if(it.kind!=='highlight'&&it.kind!=='pen')continue;
        c.save();c.globalAlpha=it.kind==='highlight'?0.38:1;c.strokeStyle=PT_COLORS[it.color];c.lineWidth=Math.max(1,it.width/10000*W);
        c.lineCap=it.kind==='highlight'?'butt':'round';c.lineJoin='round';c.beginPath();
        for(let i=0;i+1<it.points.length;i+=2){const x=it.points[i]/10000*W,y=it.points[i+1]/10000*H;if(i)c.lineTo(x,y);else c.moveTo(x,y);}
        c.stroke();c.restore();
    }
    for(const it of items){
        if(it.kind!=='text')continue;
        const size=Math.max(1,it.width/10000*W);
        c.save();c.font=size.toFixed(2)+'px sans-serif';c.fillStyle=PT_COLORS[it.color];c.textBaseline='top';
        ptWrap(x=>c.measureText(x).width,it.text,W*0.6).forEach((line,n)=>c.fillText(line,it.points[0]/10000*W,it.points[1]/10000*H+n*size*1.2));
        c.restore();
    }
}
// One page of the export: the page's raster from the sandboxed renderer with its items painted on it, as a JPEG and its size in points.
async function ptExportPage(ref,page,items,signal,d){
    let response;const deadline=performance.now()+30000;
    do{
        response=await fetch('/api/pdf-preview',{method:'POST',headers:{'X-DesMou-Session':session,'Content-Type':'application/json'},credentials:'omit',cache:'no-store',signal,body:JSON.stringify({ref,page,zoom:PT_EXPORT_ZOOM,request_id:crypto.randomUUID().replaceAll('-','')})});
        if(response.status!==429)break;
        await new Promise(r=>setTimeout(r,200));
    }while(performance.now()<deadline&&!signal.aborted);
    if(!response.ok||response.headers.get('Content-Type')!=='image/png')throw Error('page');
    const raster=await createImageBitmap(await response.blob()),W=raster.width,H=raster.height;
    const pictures=new Map();
    for(const it of items)if(it.kind==='image'&&!pictures.has(it.file))pictures.set(it.file,await createImageBitmap((await ptPicture(it.file)).blob));
    const canvas=d.createElement('canvas');canvas.width=W;canvas.height=H;
    const c=canvas.getContext('2d');c.fillStyle='#ffffff';c.fillRect(0,0,W,H);c.drawImage(raster,0,0);
    ptPaint(c,W,H,items,pictures);
    raster.close?.();for(const b of pictures.values())b.close?.();
    const jpeg=await new Promise((resolve,reject)=>canvas.toBlob(b=>b?resolve(b):reject(Error('jpeg')),'image/jpeg',0.9));
    // The renderer draws at zoom/75 pixels per point (75% is one pixel per point).
    return {jpeg:new Uint8Array(await jpeg.arrayBuffer()),width:W,height:H,wpt:W*75/PT_EXPORT_ZOOM,hpt:H*75/PT_EXPORT_ZOOM};
}
// A PDF 1.4 file of pages that are each one JPEG (DCTDecode): catalog, page tree, the info with the title, a page, its picture and its
// drawing instruction per page, the cross-reference table. Nothing but bytes: no library, nothing read from another file.
function ptPdfBuild(pages,title){
    const enc=new TextEncoder(),parts=[],offsets=[];let length=0;
    const put=x=>{const b=typeof x==='string'?enc.encode(x):x;parts.push(b);length+=b.length;};
    const obj=(n,body,stream)=>{offsets[n]=length;put(n+' 0 obj\n'+body);if(stream){put('\nstream\n');put(stream);put('\nendstream');}put('\nendobj\n');};
    const num=n=>String(Math.round(n*100)/100);
    const text=s=>'<FEFF'+[...String(s)].map(ch=>{const cp=ch.codePointAt(0),u=cp>0xFFFF?[0xD800+((cp-0x10000)>>10),0xDC00+((cp-0x10000)&0x3FF)]:[cp];return u.map(v=>v.toString(16).padStart(4,'0')).join('');}).join('').toUpperCase()+'>';
    put('%PDF-1.4\n%âãÏÓ\n');
    obj(1,'<< /Type /Catalog /Pages 2 0 R >>');
    obj(2,'<< /Type /Pages /Kids ['+pages.map((_,k)=>(4+3*k)+' 0 R').join(' ')+'] /Count '+pages.length+' >>');
    obj(3,'<< /Title '+text(title||'DesMou')+' /Producer '+text('DesMou')+' >>');
    pages.forEach((pg,k)=>{
        const page=4+3*k,image=5+3*k,content=6+3*k,w=num(pg.wpt),h=num(pg.hpt),draw='q '+w+' 0 0 '+h+' 0 0 cm /Im0 Do Q';
        obj(page,'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 '+w+' '+h+'] /Resources << /XObject << /Im0 '+image+' 0 R >> >> /Contents '+content+' 0 R >>');
        obj(image,'<< /Type /XObject /Subtype /Image /Width '+pg.width+' /Height '+pg.height+' /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length '+pg.jpeg.length+' >>',pg.jpeg);
        obj(content,'<< /Length '+draw.length+' >>',draw);
    });
    const count=3+3*pages.length+1,start=length;
    put('xref\n0 '+count+'\n0000000000 65535 f \n');
    for(let n=1;n<count;n++)put(String(offsets[n]).padStart(10,'0')+' 00000 n \n');
    put('trailer\n<< /Size '+count+' /Root 1 0 R /Info 3 0 R >>\nstartxref\n'+start+'\n%%EOF\n');
    const out=new Uint8Array(length);let at=0;for(const b of parts){out.set(b,at);at+=b.length;}
    return out;
}
// The bytes as a file of the person's downloads (an anchor on a blob: nothing is uploaded).
function ptDownload(bytes,name,d){
    const url=URL.createObjectURL(new Blob([bytes],{type:'application/pdf'})),a=d.createElement('a');
    a.href=url;a.download=name;a.hidden=true;(d.body||d.documentElement).append(a);a.click();a.remove();
    setTimeout(()=>URL.revokeObjectURL(url),30000);
}
