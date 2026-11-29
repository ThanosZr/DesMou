'use strict';
// T007 slice 8 (USER D135 (4), D144): a Markdown solution exported to LaTeX. The Markdown is read
// by the preview's own parser (web/markdown.js, mdParse), so what is exported is what the person
// sees. This file builds the body only; the preamble is DesMou's LaTeX solution preamble plus the
// packages the export needs, added by the backend (desmou/documents/templates.py,
// latex_from_markdown), so one preamble serves both. The cover page of the Markdown document
// becomes the LaTeX titlepage of web/doctools.js (dtCoverTex).
//   # → \section*, ## → \subsection*, ### → \subsubsection*, #### → \paragraph*, ##### → \subparagraph*
//   paragraphs, hard breaks (\newline), *emphasis* \emph, **strong** \textbf, ~~del~~ \sout,
//   `code` \texttt, $…$ / \(…\) → \(…\), $$…$$ / \[…\] → \[…\] (an AMS environment kept as it is;
//   lines broken with \\ go in a gathered block, as KaTeX shows them), lists itemize/enumerate
//   (start number kept, at most four levels each), quotes, fenced code → verbatim, tables →
//   tabular (alignments kept, header bold), rules, links \href (http, https, mailto only).
//   Images become a labelled placeholder (a Markdown solution has no image files in DesMou).
// Text is escaped for LaTeX; math is copied as written.
const MT_ENVS=/^\\begin\{(equation|align|gather|multline|flalign|alignat|eqnarray)\*?\}/;
const MT_SPECIAL={'\\':'\\textbackslash{}','{':'\\{','}':'\\}','$':'\\$','&':'\\&','#':'\\#','_':'\\_','%':'\\%','~':'\\textasciitilde{}','^':'\\textasciicircum{}','"':'\\textquotedbl{}'};
const mtEscape=(s)=>String(s).replace(/[\\{}$&#_%~^"]/g,c=>MT_SPECIAL[c]);
const MT_HEAD=['section','subsection','subsubsection','paragraph','subparagraph','subparagraph'];
const MT_ENUM=['i','ii','iii','iv'];

// A link target LaTeX may follow: http(s) or mailto, with % # & escaped for \href (a bare &
// in a link inside a table header's \textbf is an alignment tab; hyperref keeps & in the link,
// D156).
function mtUrl(href){
  const h=String(href||'').trim();
  if(!/^(https?:\/\/|mailto:)[^\s{}\\]+$/i.test(h)||h.length>2000)return null;
  return h.replace(/[%#&]/g,c=>'\\'+c);
}
// Text right after \item or after a table row's \\ must not start with [: LaTeX reads it as
// the item's label or the row's spacing ("- [ ] task" lost its box, "[1] ref" in a row did not
// compile; D156). An empty group stops the look-ahead.
const mtGuard=(s)=>s.startsWith('[')?'{}'+s:s;
function mtInline(nodes,ctx,cell=false){
  let out='';
  for(const n of nodes){
    if(n.t==='text')out+=mtEscape(n.v);
    else if(n.t==='br')out+=cell?' ':'\\newline\n';
    else if(n.t==='code')out+='\\texttt{'+mtEscape(n.v)+'}';
    else if(n.t==='math')out+=n.display&&!cell?'\n\\[\n'+mtDisplay(n.v)+'\n\\]\n':'\\('+String(n.v).trim()+'\\)';
    else if(n.t==='em')out+='\\emph{'+mtInline(n.c,ctx,cell)+'}';
    else if(n.t==='strong')out+='\\textbf{'+mtInline(n.c,ctx,cell)+'}';
    else if(n.t==='del')out+='\\sout{'+mtInline(n.c,ctx,cell)+'}';
    else if(n.t==='link'){const u=mtUrl(n.href),label=mtInline(n.c,ctx,cell);
      if(u)out+='\\href{'+u+'}{'+label+'}';else{ctx.notes.links++;out+=label+(n.href?' ('+mtEscape(n.href)+')':'');}}
    else if(n.t==='img'){ctx.notes.images++;out+='[\\emph{'+mtEscape(ctx.words.image)+': '+mtEscape(n.alt||n.src||'')+'}]';}
  }
  return out;
}
// Display math as LaTeX shows it like KaTeX does: lines broken with \\ outside any environment
// are centred one under the other (gathered).
function mtDisplay(tex){
  const t=String(tex).trim();
  if(/\\\\/.test(t)&&!/\\begin\{/.test(t))return '\\begin{gathered}\n'+t+'\n\\end{gathered}';
  return t;
}
function mtMathBlock(tex){
  const t=String(tex).trim();
  if(MT_ENVS.test(t))return t;
  return '\\[\n'+mtDisplay(t)+'\n\\]';
}
function mtVerbatim(text,ctx){
  let t=String(text);
  if(/\\end\{verbatim\}/.test(t)){ctx.notes.verbatim++;t=t.replace(/\\end\{verbatim\}/g,'\\end {verbatim}');}
  return '\\begin{verbatim}\n'+t+'\n\\end{verbatim}';
}
function mtTable(b,ctx){
  const cols=Math.max(1,b.head.length),spec=Array.from({length:cols},(_,k)=>({left:'l',center:'c',right:'r'})[b.align[k]]||'l').join('');
  const row=(cells)=>mtGuard(Array.from({length:cols},(_,k)=>mtInline(cells[k]||[],ctx,true).trim()).join(' & '))+' \\\\';
  const head=Array.from({length:cols},(_,k)=>{const c=mtInline(b.head[k]||[],ctx,true).trim();return c?'\\textbf{'+c+'}':'';}).join(' & ')+' \\\\';
  return ['\\begin{center}','\\begin{tabular}{'+spec+'}','\\hline',head,'\\hline',...b.rows.map(row),'\\hline','\\end{tabular}','\\end{center}'].join('\n');
}
function mtBlocks(blocks,ctx,depth){
  const out=[];
  for(const b of blocks){
    if(b.t==='h')out.push('\\'+MT_HEAD[Math.min(b.level,6)-1]+'*{'+mtInline(b.inl,ctx,true).trim()+'}');
    else if(b.t==='p'){const t=mtInline(b.inl,ctx).trim();if(t)out.push(t);}
    else if(b.t==='code')out.push(mtVerbatim(b.text,ctx));
    else if(b.t==='math')out.push(mtMathBlock(b.tex));
    else if(b.t==='hr')out.push('\\par\\noindent\\rule{\\linewidth}{0.4pt}\\par');
    else if(b.t==='quote')out.push('\\begin{quote}\n'+mtBlocks(b.blocks,ctx,depth)+'\n\\end{quote}');
    else if(b.t==='list')out.push(mtList(b,ctx,depth));
    else if(b.t==='table')out.push(mtTable(b,ctx));
  }
  return out.join('\n\n');
}
// LaTeX nests itemize and enumerate at most four levels each; deeper items become paragraphs
// introduced by a dash (counted in the notes).
function mtList(b,ctx,depth){
  const level=b.ordered?depth.enumerate:depth.itemize;
  if(level>=4){ctx.notes.deep++;return b.items.map((item,k)=>(b.ordered?(b.start+k)+'. ':'— ')+mtBlocks(item,ctx,depth)).join('\n\n');}
  const next=b.ordered?{...depth,enumerate:level+1}:{...depth,itemize:level+1};
  const env=b.ordered?'enumerate':'itemize',lines=['\\begin{'+env+'}'];
  if(b.ordered&&b.start!==1)lines.push('\\setcounter{enum'+MT_ENUM[level]+'}{'+(b.start-1)+'}');
  for(const item of b.items){const body=mtBlocks(item,ctx,next);lines.push('\\item '+(mtGuard(body)||'~'));}
  lines.push('\\end{'+env+'}');
  return lines.join('\n');
}
// The LaTeX body of a Markdown text: {body, notes:{images, links, deep, verbatim}}. `cover`
// (the document's cover record) and `labels` give a titlepage first (web/doctools.js).
function mdToTex(src,opts={}){
  const ctx={notes:{images:0,links:0,deep:0,verbatim:0},words:{image:opts.lang==='en'?'image':'εικόνα'}};
  let body=mtBlocks(mdParse(String(src??'')),ctx,{itemize:0,enumerate:0});
  if(opts.cover&&typeof dtCoverTex==='function')body=dtCoverTex(opts.cover,opts.labels||{})+'\n\n'+body;
  return {body,notes:ctx.notes};
}

// ---------------------------------------------------------------- the editor's "⇢ LaTeX"
const mtWords={en:{open:'⇢ LaTeX',openTitle:'Export this Markdown solution to LaTeX (.tex)',title:'Markdown → LaTeX',close:'Close',
    intro:'The text, the formulas, the tables and the cover page become a LaTeX file with DesMou’s solution preamble. This Markdown document does not change.',
    create:'New LaTeX document from this',copy:'Copy the .tex',copied:'The .tex is on the clipboard.',copyFailed:'Copying was refused; use “New LaTeX document”.',
    created:'Created “{n}”: it opened beside this one; compile it there (XeLaTeX).',working:'Converting…',failed:'The conversion failed.',tooLarge:'The .tex file would be larger than 1 MiB.',
    n_images:'{n} image(s) became a labelled placeholder (a Markdown solution has no image files).',n_links:'{n} link(s) that are not http, https or mailto stayed as text.',
    n_deep:'{n} list(s) nested deeper than LaTeX allows became paragraphs.',n_verbatim:'{n} code block(s) contained \\end{verbatim}; it was changed to \\end {verbatim}.'},
el:{open:'⇢ LaTeX',openTitle:'Εξαγωγή αυτής της λύσης Markdown σε LaTeX (.tex)',title:'Markdown → LaTeX',close:'Κλείσιμο',
    intro:'Το κείμενο, οι τύποι, οι πίνακες και το εξώφυλλο γίνονται αρχείο LaTeX με το preamble λύσης του DesMou. Αυτό το έγγραφο Markdown δεν αλλάζει.',
    create:'Νέο έγγραφο LaTeX από αυτό',copy:'Αντιγραφή του .tex',copied:'Το .tex αντιγράφηκε.',copyFailed:'Η αντιγραφή δεν επιτράπηκε· χρησιμοποίησε το «Νέο έγγραφο LaTeX».',
    created:'Δημιουργήθηκε το «{n}»: άνοιξε δίπλα· μεταγλώττισέ το εκεί (XeLaTeX).',working:'Μετατροπή…',failed:'Η μετατροπή απέτυχε.',tooLarge:'Το αρχείο .tex θα ξεπερνούσε το 1 MiB.',
    n_images:'{n} εικόνα(-ες) έγιναν σημείωση με την περιγραφή τους (μια λύση Markdown δεν έχει αρχεία εικόνων).',n_links:'{n} σύνδεσμος(-οι) που δεν είναι http, https ή mailto έμειναν ως κείμενο.',
    n_deep:'{n} λίστα(-ες) με περισσότερα επίπεδα από όσα δέχεται το LaTeX έγιναν παράγραφοι.',n_verbatim:'{n} μπλοκ κώδικα περιείχαν \\end{verbatim}· άλλαξε σε \\end {verbatim}.'}};
const mtw=(k,n)=>{const s=(mtWords[typeof lang==='string'&&lang==='el'?'el':'en'][k])??k;return n===undefined?s:s.replaceAll('{n}',String(n));};
function mtState(st){if(!st.mt)st.mt={open:false,busy:false,status:'',notes:null};return st.mt;}
function mtButton(st){
  const m=mtState(st),b=button(mtw('open'),()=>{m.open=!m.open;m.status='';mtRedraw(st);if(m.open)st.panel?.querySelector('.mt-panel button')?.focus({preventScroll:true});});
  b.dataset.mtOpen='1';b.title=mtw('openTitle');b.setAttribute('aria-pressed',String(m.open));return b;
}
function mtLabels(){return typeof dtw==='function'?{solver:dtw('solver'),reviewerA:dtw('reviewerA'),reviewerB:dtw('reviewerB'),nobody:dtw('nobody')}:{};}
// The panel (or null when closed); placed after the toolbar and the find bar.
function mtPanel(st){
  const m=mtState(st);if(!m.open||st.meta?.format!=='markdown')return null;
  const box=node('section');box.className='mt-panel';box.dataset.mtPanel='1';
  const head=node('div');head.className='dt-head';const x=button('✕',()=>{m.open=false;mtRedraw(st);st.ui?.ta?.focus();});x.className='dt-x';x.title=mtw('close');x.setAttribute('aria-label',mtw('close'));
  head.append(node('h3',mtw('title')),x);box.append(head,node('p',mtw('intro')));
  const row=node('div');row.className='docs-row';
  const create=button(mtw('create'),()=>mtRun(st,true));create.dataset.mtCreate='1';create.className='primary';
  const copy=button(mtw('copy'),()=>mtRun(st,false));copy.dataset.mtCopy='1';
  create.disabled=copy.disabled=m.busy||!connected;row.append(create,copy);box.append(row);
  const status=node('p',m.status);status.className='docs-message';status.setAttribute('role','status');status.dataset.mtStatus='1';box.append(status);
  if(m.notes){const lines=['images','links','deep','verbatim'].filter(k=>m.notes[k]).map(k=>mtw('n_'+k,m.notes[k]));
    if(lines.length){const ul=node('ul');ul.className='mt-notes';for(const l of lines)ul.append(node('li',l));box.append(ul);}}
  box.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();e.stopPropagation();m.open=false;mtRedraw(st);st.ui?.ta?.focus();}});
  return box;
}
function mtRedraw(st){
  const panel=st.panel;if(!panel?.isConnected)return;
  const old=panel.querySelector(':scope > .mt-panel'),fresh=mtPanel(st);
  if(old&&fresh)old.replaceWith(fresh);else if(old)old.remove();
  else if(fresh)(panel.querySelector(':scope > .fb-bar')||panel.querySelector(':scope > .docs-toolbar'))?.after(fresh);
  for(const b of panel.querySelectorAll(':scope > .docs-toolbar [data-mt-open]'))b.setAttribute('aria-pressed',String(mtState(st).open));
}
async function mtRun(st,create){
  const m=mtState(st),ta=st.ui?.ta;if(!ta||m.busy)return;
  m.busy=true;m.status=mtw('working');mtRedraw(st);
  const out=mdToTex(ta.value,{lang:lang==='el'?'el':'en',cover:st.meta?.cover||null,labels:mtLabels()});m.notes=out.notes;
  try{
    if(create)await docsFlush(st);
    const r=await api('/api/documents/to-latex',{id:st.id,body:out.body,lang:lang==='el'?'el':'en',create});
    if(create&&r.document){m.status=mtw('created',r.document.title);await docsRefresh();docsBeside(st,'editor',r.document.id);}
    else{try{await navigator.clipboard.writeText(r.tex);m.status=mtw('copied');}catch{m.status=mtw('copyFailed');}}
  }catch(e){m.status=mtw(e.status===413?'tooLarge':'failed');}
  finally{m.busy=false;mtRedraw(st);}
}
