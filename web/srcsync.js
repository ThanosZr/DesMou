'use strict';
// T007 slice 8 (USER D135 (4), D144): source ↔ preview and source ↔ PDF in the document editor.
//  - Markdown: the preview block of the line at the cursor is marked and kept in view as the
//    cursor moves; a double click on a preview block puts the cursor at its first line.
//  - LaTeX: "⇢ PDF" (Ctrl+J) opens the last compiled PDF at the place the line at the cursor
//    made, marked for a few seconds; a double click on a page of that PDF opens the source file
//    at the line that made the text there (SyncTeX of the last successful compile, read by the
//    backend: POST /api/documents/synctex; nothing leaves the computer).
//  - Ctrl+J in a Markdown document marks the preview block of the cursor's line.
// The source line that is reached is shown by a short-lived band over the textarea; the cursor is
// put at the start of the line (nothing is selected, so typing never replaces text).
const syncWords={en:{toPdf:'⇢ PDF',toPdfTitle:'Show the line at the cursor in the PDF (Ctrl+J)',toPreview:'⇢ Preview',toPreviewTitle:'Show the line at the cursor in the preview (Ctrl+J)',
    compileFirst:'Compile first: the PDF and its map to the source come from the last successful compile.',noMap:'This PDF has no map to the source (compiled before this version of DesMou): compile again.',
    notFound:'Nothing in the PDF comes from this line or the lines near it.',notFoundPdf:'No source line found for that point.',
    pdfHint:'Double click on the page: go to the line of the source.',previewHint:'Double click in the preview: go to the line of the source.',
    atLine:'{f}, line {l}',failed:'The request failed.',stale:'The source changed after the last compile; the PDF shows the compiled version.'},
el:{toPdf:'⇢ PDF',toPdfTitle:'Δείξε τη γραμμή του κέρσορα στο PDF (Ctrl+J)',toPreview:'⇢ Προεπισκόπηση',toPreviewTitle:'Δείξε τη γραμμή του κέρσορα στην προεπισκόπηση (Ctrl+J)',
    compileFirst:'Μεταγλώττισε πρώτα: το PDF και η αντιστοίχισή του με την πηγή βγαίνουν από την τελευταία επιτυχή μεταγλώττιση.',noMap:'Αυτό το PDF δεν έχει αντιστοίχιση με την πηγή (μεταγλωττίστηκε πριν από αυτή την έκδοση του DesMou): μεταγλώττισε ξανά.',
    notFound:'Τίποτα στο PDF δεν προέρχεται από αυτή τη γραμμή ή τις κοντινές της.',notFoundPdf:'Δεν βρέθηκε γραμμή της πηγής για εκείνο το σημείο.',
    pdfHint:'Διπλό κλικ στη σελίδα: μετάβαση στη γραμμή της πηγής.',previewHint:'Διπλό κλικ στην προεπισκόπηση: μετάβαση στη γραμμή της πηγής.',
    atLine:'{f}, γραμμή {l}',failed:'Το αίτημα απέτυχε.',stale:'Η πηγή άλλαξε μετά την τελευταία μεταγλώττιση· το PDF δείχνει τη μεταγλωττισμένη εκδοχή.'}};
const syw=(k,vars)=>{let s=(syncWords[typeof lang==='string'&&lang==='el'?'el':'en'][k])??k;if(vars)for(const [n,v] of Object.entries(vars))s=s.replaceAll('{'+n+'}',String(v));return s;};
const SYNC={follow:90,mark:4000,flash:1600};
const syncPdfMarks=new Map(); // PDF view id -> {page, boxes, until}

// ---------------------------------------------------------------- pure helpers
// 1-based line of a position of the text.
function syncLineOf(text,pos){let n=1;const end=Math.min(pos,text.length);for(let k=text.indexOf('\n');k>=0&&k<end;k=text.indexOf('\n',k+1))n++;return n;}
// Position of the start of a 1-based line (the end of the text past the last line).
function syncPosOf(text,line){let pos=0;for(let n=1;n<line;n++){const k=text.indexOf('\n',pos);if(k<0)return text.length;pos=k+1;}return pos;}
// The preview element of a source line: the last block, in document (= source) order, that
// starts at or before the line (the innermost one when several start there).
function syncBlockFor(root,line){let best=null;for(const e of root.querySelectorAll('[data-line]')){if(+e.dataset.line<=line)best=e;else break;}return best;}
// A point of a page image as PDF points from the page's top-left corner: the raster is the
// page at zoom/75 pixels per point (pdf_worker.py, pdf_wasm.py).
function syncPagePoint(fx,fy,naturalWidth,naturalHeight,zoom){const k=75/zoom;return {x:fx*naturalWidth*k,y:fy*naturalHeight*k};}

// ---------------------------------------------------------------- editor
function syncButtons(st){
  const out=[];if(!st.meta)return out;
  if(st.meta.format==='latex'){const b=button(syw('toPdf'),()=>syncToPdf(st));b.title=syw('toPdfTitle');b.dataset.syncPdf='1';out.push(b);}
  else{if(st.preview){const b=button(syw('toPreview'),()=>syncToPreview(st,true));b.title=syw('toPreviewTitle');b.dataset.syncPreview='1';out.push(b);}
    if(typeof mtButton==='function')out.push(mtButton(st));}
  return out;
}
// After every build of an editor view: keys of the panel (once), the cursor-follow of the
// Markdown preview and its double click.
function syncAttach(st){
  const panel=st.panel,ta=st.ui?.ta;if(!panel||!ta)return;
  if(!panel._syncKeys){panel._syncKeys=true;
    panel.addEventListener('keydown',e=>{
      const s=docsEditors.get(st.id)||st;if(e.defaultPrevented||!s.ui?.ta?.isConnected)return;
      if((e.ctrlKey||e.metaKey)&&!e.altKey&&!e.shiftKey&&(e.key.toLowerCase()==='j'||e.code==='KeyJ')){e.preventDefault();if(s.meta?.format==='latex')syncToPdf(s);else syncToPreview(s,true);}});}
  if(st.meta?.format==='markdown'){
    if(!ta._syncFollow){ta._syncFollow=true;const follow=()=>{const s=docsEditors.get(st.id)||st;clearTimeout(s.syncTimer);s.syncTimer=setTimeout(()=>syncToPreview(s,false),SYNC.follow);};
      for(const ev of ['keyup','mouseup','select','focus'])ta.addEventListener(ev,follow);}
    const box=st.ui.preview;
    if(box&&!box._syncClick){box._syncClick=true;box.title=syw('previewHint');
      box.addEventListener('dblclick',e=>{const s=docsEditors.get(st.id)||st,el=e.target.closest?.('[data-line]');if(!el||!box.contains(el))return;e.preventDefault();syncGoto(s,s.path,+el.dataset.line);});}
  }
}
// Marks the preview block of the line at the cursor; `reveal` scrolls it into view even when it
// is partly visible (Ctrl+J), else only when it is out of view (the cursor moves).
function syncToPreview(st,reveal){
  const box=st.ui?.preview,ta=st.ui?.ta;if(!box?.isConnected||!ta)return;
  const line=syncLineOf(ta.value,ta.selectionStart),el=syncBlockFor(box,line);
  for(const old of box.querySelectorAll('.sync-here'))if(old!==el)old.classList.remove('sync-here');
  if(!el)return;el.classList.add('sync-here');box.dataset.syncLine=String(line);
  const top=el.getBoundingClientRect().top-box.getBoundingClientRect().top+box.scrollTop,h=el.offsetHeight;
  if(reveal||top<box.scrollTop||top+Math.min(h,box.clientHeight/2)>box.scrollTop+box.clientHeight)box.scrollTop=Math.max(0,top-box.clientHeight/4);
}
// Puts the cursor at the start of `line` of file `path` (loading that file of a LaTeX project
// first), scrolls the line into view and shows a short band over it.
function syncGoto(st,path,line){
  const go=()=>{const ta=st.ui?.ta;if(!ta)return;const pos=syncPosOf(ta.value,line);
    ta.focus({preventScroll:true});ta.setSelectionRange(pos,pos);st.sel=[pos,pos];
    const top=syncCaretTop(ta,pos);ta.scrollTop=Math.max(0,top-ta.clientHeight/3);syncFlash(st,top);
    st.message=syw('atLine',{f:st.path,l:line});docsEditorUpdate(st);
    if(st.meta?.format==='markdown')syncToPreview(st,false);};
  if(path&&path!==st.path&&st.files.some(f=>f.path===path&&f.kind==='text'))docsFlush(st).then(()=>docsLoad(st,path)).then(()=>requestAnimationFrame(go));else go();
}
// Opens the editor of a document (if needed) and goes to `line` of `path` once it is loaded.
function syncOpenAt(id,path,line){
  docsOpenEditor(id);const st=docsState(id);let tries=0;
  const wait=()=>{if(st.missing)return;if(!st.meta||st.loading||!st.ui?.ta?.isConnected){if(++tries<100)setTimeout(wait,50);return;}syncGoto(st,path,line);};
  wait();
}
// The top of the text line holding `pos`, in pixels from the top of the textarea's content
// (padding included), measured on a hidden copy with the same font, width and wrapping.
function syncCaretTop(ta,pos){
  const doc=ta.ownerDocument;let m=doc.getElementById('sync-measure');
  if(!m){m=doc.createElement('div');m.id='sync-measure';m.setAttribute('aria-hidden','true');doc.body.append(m);}
  const cs=getComputedStyle(ta);
  for(const k of ['fontFamily','fontSize','fontWeight','fontStyle','lineHeight','letterSpacing','wordSpacing','tabSize','textIndent','whiteSpace','overflowWrap','wordBreak','paddingTop','paddingLeft','paddingRight'])m.style[k]=cs[k];
  m.style.width=ta.clientWidth+'px';
  const mark=doc.createElement('span');mark.textContent='​';
  m.replaceChildren(doc.createTextNode(ta.value.slice(0,pos)),mark);
  const top=mark.offsetTop;m.replaceChildren();
  return top;
}
function syncFlash(st,top){
  const ta=st.ui?.ta;if(!ta?.parentElement)return;
  ta.parentElement.querySelector(':scope > .sync-flash')?.remove();
  const cs=getComputedStyle(ta),band=node('div');band.className='sync-flash';band.setAttribute('aria-hidden','true');
  band.style.marginTop=Math.max(0,(parseFloat(cs.borderTopWidth)||0)+top-ta.scrollTop)+'px';band.style.height=(parseFloat(cs.lineHeight)||18)+'px';
  ta.after(band);setTimeout(()=>band.remove(),SYNC.flash);
}

// ---------------------------------------------------------------- LaTeX → PDF
async function syncToPdf(st){
  const ta=st.ui?.ta;if(!ta||st.meta?.format!=='latex')return;
  const pdf=st.result?.pdf||st.meta.pdf;
  if(!pdf){st.message=syw('compileFirst');docsEditorUpdate(st);return;}
  const line=syncLineOf(ta.value,ta.selectionStart);
  let r;try{r=await api('/api/documents/synctex',{id:st.id,pdf,op:'view',path:st.path,line});}
  catch(e){st.message=syw(e.status===404?'noMap':'failed');docsEditorUpdate(st);return;}
  if(!r.found){st.message=syw('notFound');docsEditorUpdate(st);return;}
  st.message=st.dirty||st.editedSince?syw('stale'):'';docsEditorUpdate(st);
  docsShowPdf(st);
  const t=dockTabs().find(v=>v.kind==='document'&&v.ref?.doc===st.id&&v.ref?.pdf===pdf);if(!t)return;
  syncPdfMarks.set(t.id,{page:r.page,boxes:r.boxes,until:Date.now()+SYNC.mark});
  const panel=dockMounts.get(t.id)?.panel;
  if(t.page!==r.page){if(panel?.pdfGoto)panel.pdfGoto(r.page);else{t.page=r.page;dockChanged();}}
  else panel?.pdfSync?.draw();
}

// ---------------------------------------------------------------- PDF view (compiled documents)
// Called by pdfPanel (pdf_viewer.js) with the page stage; returns {draw} for a compiled
// document's PDF (ref.doc), else null.
function syncPdfMount(panel,t,ctx){
  if(!t.ref?.doc||!t.ref?.pdf)return null;
  const layer=node('div');layer.className='sync-layer';layer.setAttribute('aria-hidden','true');ctx.stage.append(layer);
  const hint=node('p',syw('pdfHint'));hint.className='sync-hint';ctx.status.after(hint);
  let timer=0;
  const view={draw(){
    layer.replaceChildren();clearTimeout(timer);
    const m=syncPdfMarks.get(t.id),img=ctx.image;
    if(!m||m.page!==t.page||img.hidden||!img.naturalWidth)return;
    const left=m.until-Date.now();if(left<=0){syncPdfMarks.delete(t.id);return;}
    const k=75/t.zoom,W=img.naturalWidth*k,H=img.naturalHeight*k;
    for(const [x,y,w,h] of m.boxes){const e=node('div');e.className='sync-mark';
      e.style.left=(100*x/W)+'%';e.style.top=(100*y/H)+'%';e.style.width=(100*w/W)+'%';e.style.height=(100*h/H)+'%';layer.append(e);}
    // The panel (or the viewport, whichever scrolls) brings the first mark into view.
    const first=layer.firstElementChild;if(first&&m.reveal!==false){m.reveal=false;first.scrollIntoView({block:'center',inline:'nearest'});}
    timer=setTimeout(()=>{layer.replaceChildren();syncPdfMarks.delete(t.id);},left);
  }};
  ctx.stage.addEventListener('dblclick',async e=>{
    const img=ctx.image;if(img.hidden||!img.naturalWidth)return;
    const box=img.getBoundingClientRect();if(!box.width||!box.height)return;
    e.preventDefault();
    const p=syncPagePoint((e.clientX-box.left)/box.width,(e.clientY-box.top)/box.height,img.naturalWidth,img.naturalHeight,t.zoom);
    let r;try{r=await api('/api/documents/synctex',{id:t.ref.doc,pdf:t.ref.pdf,op:'edit',page:t.page,x:Math.max(0,Math.round(p.x*100)),y:Math.max(0,Math.round(p.y*100))});}
    catch(err){hint.textContent=syw(err.status===404?'noMap':'failed');return;}
    if(!r.found){hint.textContent=syw('notFoundPdf');return;}
    hint.textContent=syw('pdfHint');syncOpenAt(t.ref.doc,r.path,r.line);
  });
  panel.pdfSync=view;
  return view;
}

if(typeof navigatorGuide==='function'){
  const S=(en,el,target)=>({en,el,target});
  navigatorGuide({id:'sync',cues:['συγχρον','synctex','απο το pdf','στο pdf','αντιστοιχ','pdf στην πηγη','πηγη στο pdf','inverse search','forward search','ctrl j','ctrl+j','προεπισκοπηση στην πηγη'],title:{en:'Source ↔ PDF',el:'Πηγή ↔ PDF'},steps:[
    S('LaTeX: put the cursor on a line and press “⇢ PDF” (Ctrl+J): the last compiled PDF opens at what that line made, marked for a few seconds.','LaTeX: βάλε τον κέρσορα σε μια γραμμή και πάτα «⇢ PDF» (Ctrl+J): ανοίγει το τελευταίο PDF εκεί που έβγαλε η γραμμή, σημειωμένο για λίγα δευτερόλεπτα.','[data-sync-pdf]'),
    S('Double click on a page of that PDF: the source opens at the line that made the text there.','Διπλό κλικ σε μια σελίδα εκείνου του PDF: ανοίγει η πηγή στη γραμμή που έβγαλε το κείμενο εκεί.','.sync-hint'),
    S('Markdown: the preview follows the cursor (the block is marked); a double click in the preview puts the cursor at its line.','Markdown: η προεπισκόπηση ακολουθεί τον κέρσορα (το block σημειώνεται)· διπλό κλικ στην προεπισκόπηση βάζει τον κέρσορα στη γραμμή του.','.md-preview')]});
}
