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
const ptWord=(k,v={})=>String(ptWords[lang]?.[k]??ptWords.en[k]).replace(/\{(\w+)\}/g,(_,n)=>v[n]??'');
const PT_COLORS={yellow:'#ffd60a',green:'#38b000',pink:'#ff5fa2',blue:'#2f80ed',red:'#d62828',black:'#1d1d1f'};
const PT_WIDTH={highlight:180,pen:25,text:180};  // 1/10000 of the page's width
const PT_RANGE=25,PT_MAX_POINTS=4000;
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
async function ptSave(key,ref){
    const s=ptInk.get(key);if(!s)return;
    if(s.saving){s.again=true;return;}
    s.saving=true;
    try{
        for(let tries=0;tries<3;tries++){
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
    const state={mode:'select',color:'yellow',query:'',opts:{matchCase:false,accents:true},hits:[],current:-1,undo:[],pending:null,disposed:false};
    const pages=new Map();   // page -> {text, boxes}
    const texts=new Map();   // page -> text (find on other pages)
    // Toolbar
    const bar=el('div','','pt-bar');bar.setAttribute('role','toolbar');
    const tool=(k,title,fn)=>{const b=button(ptWord(k),fn);b.dataset.pt=k;if(title)b.title=ptWord(title);return b;};
    const findButton=tool('find','findTitle',()=>openFind());
    const modes=['select','highlight','pen','text','erase','ocr'].map(m=>{const b=tool(m,m==='select'?'selectTitle':m==='ocr'?'ocrTitle':'drawTitle',()=>setMode(m));b.dataset.ptMode=m;return b;});
    const color=node('select');color.className='pt-color';color.setAttribute('aria-label',ptWord('color'));color.dataset.pt='color';
    for(const c of Object.keys(PT_COLORS)){const o=node('option','●');o.value=c;o.style.color=PT_COLORS[c];color.append(o);}
    color.onchange=()=>{state.color=color.value;color.style.color=PT_COLORS[color.value];};color.style.color=PT_COLORS.yellow;
    const undo=tool('undo',null,()=>undoLast());
    const copy=tool('copyPage','copyPageTitle',()=>copyPage());
    const solution=tool('solution','solutionTitle',()=>newSolution());
    const canSolve=typeof docsCreate==='function'&&!(typeof nativeChild!=='undefined'&&nativeChild)&&!t.ref?.doc;
    solution.hidden=!canSolve;
    const drawing=!!key&&!(typeof nativeChild!=='undefined'&&nativeChild);
    for(const b of modes.slice(1))b.hidden=!drawing;color.hidden=undo.hidden=!drawing;
    modes.at(-1).hidden=typeof nativeChild!=='undefined'&&!!nativeChild;  // USER D240: image → LaTeX (a local model)
    bar.append(findButton,...modes,color,undo,copy,solution);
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
    ctx.stage.append(hitLayer,textLayer,svg,notes);
    let timer=null,editor=null;
    input.oninput=()=>{clearTimeout(timer);timer=setTimeout(()=>search(0),180);};
    input.onkeydown=e=>{if(e.key==='Enter'){e.preventDefault();step(e.shiftKey?-1:1);}else if(e.key==='Escape'){e.preventDefault();closeFind();}};
    const keys=e=>{
        if((e.ctrlKey||e.metaKey)&&!e.altKey&&(e.key==='f'||e.key==='F')){e.preventDefault();e.stopPropagation();openFind();}
        else if(e.key==='F3'){e.preventDefault();step(e.shiftKey?-1:1);}
        else if((e.ctrlKey||e.metaKey)&&(e.key==='z'||e.key==='Z')&&state.mode!=='select'&&!editor){e.preventDefault();undoLast();}
    };
    panel.addEventListener('keydown',keys);
    // Ctrl+F with nothing focused (after a click on the page's margin): the focused view's find.
    const loose=e=>{if((e.ctrlKey||e.metaKey)&&!e.altKey&&(e.key==='f'||e.key==='F')&&(!e.target||e.target===doc().body||e.target===doc().documentElement)&&typeof dockFocus!=='undefined'&&dockFocus===t.id&&panel.isConnected){e.preventDefault();openFind();}};
    doc().addEventListener?.('keydown',loose);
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
    watch();

    function setMode(m){
        state.mode=m;for(const b of modes)b.setAttribute('aria-pressed',String(b.dataset.ptMode===m));
        ctx.stage.dataset.ptMode=m;closeEditor(true);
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
        svg.replaceChildren();notes.replaceChildren();
        const s=size();if(!s||!store||ctx.image.hidden)return;
        for(const item of pageItems()){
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
    function erase(id){remember();store.deleted.add(id);store.items=store.items.filter(i=>i.id!==id);drawInk();ptSave(key,t.ref);}
    function undoLast(){
        if(!store||!state.undo.length)return;
        const before=state.undo.pop(),now=new Set(before.map(i=>i.id));
        for(const i of store.items)if(!now.has(i.id))store.deleted.add(i.id);
        store.items=before;drawInk();ptSave(key,t.ref);
    }
    const point=(e)=>{const b=ctx.image.getBoundingClientRect();const c=v=>Math.max(0,Math.min(10000,Math.round(v*10000)));return [c((e.clientX-b.left)/b.width),c((e.clientY-b.top)/b.height)];};
    let live=null;
    let box=null;
    svg.addEventListener('pointerdown',e=>{
        if(state.mode==='ocr'&&e.button===0&&ocrReady){e.preventDefault();svg.setPointerCapture?.(e.pointerId);const p=point(e);box={a:p,b:p,el:el('div','','pt-rect')};ctx.stage.append(box.el);drawBox();return;}
        if(store&&state.mode==='erase'&&e.button===0){e.preventDefault();const s=size(),hit=s&&ptNearest(pageItems(),point(e),s);if(hit)erase(hit);return;}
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
    function ocrPixels(a,b){
        const img=ctx.image,W=img.naturalWidth,H=img.naturalHeight,S=ocrSize;
        const x0=Math.min(a[0],b[0])/10000*W,y0=Math.min(a[1],b[1])/10000*H,w=Math.abs(b[0]-a[0])/10000*W,h=Math.abs(b[1]-a[1])/10000*H;
        if(w<4||h<4)return null;
        const canvas=doc().createElement('canvas');canvas.width=canvas.height=S;const c=canvas.getContext('2d');
        c.fillStyle='#fff';c.fillRect(0,0,S,S);c.imageSmoothingEnabled=true;c.drawImage(img,x0,y0,w,h,0,0,S,S);
        const rgba=c.getImageData(0,0,S,S).data,rgb=new Uint8Array(S*S*3);
        for(let i=0,j=0;i<rgba.length;i+=4,j+=3){rgb[j]=rgba[i];rgb[j+1]=rgba[i+1];rgb[j+2]=rgba[i+2];}
        let bin='';for(let i=0;i<rgb.length;i+=32768)bin+=String.fromCharCode(...rgb.subarray(i,i+32768));
        return btoa(bin);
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
    function ocrInsert(latex){
        const tab=typeof dockTabs==='function'?dockTabs().filter(x=>x.kind==='editor').at(-1):null;
        const st=tab&&typeof docsEditors!=='undefined'?docsEditors.get(tab.ref):null;
        if(!st?.ui?.ta||typeof docsInsert!=='function'){say(ptWord('ocrNoEditor'));return;}
        docsInsert(st,st.meta?.format==='latex'?'\\[\n'+latex+'\n\\]\n':'$$\n'+latex+'\n$$\n');say(ptWord('ocrInserted'));
    }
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
        clear(){textLayer.replaceChildren();hitLayer.replaceChildren();svg.replaceChildren();notes.replaceChildren();},
        cleanup(){state.disposed=true;observer?.disconnect();clearTimeout(later);clearTimeout(timer);panel.removeEventListener('keydown',keys);doc().removeEventListener?.('keydown',loose);if(store)store.views.delete(view);closeEditor(true);},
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
        if(item.kind==='text')continue;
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
