'use strict';
// Safe Markdown preview for private study documents (T007 slice 1, USER D099).
// A CommonMark subset parsed to a small tree and built with createElement/textContent only:
// no innerHTML, no raw HTML (shown as text; <!-- comments --> are left out), no network
// (links are shown, not followed; images are a labelled placeholder). Math: $…$ and \(…\)
// inline, $$…$$ and \[…\] as display, rendered by the installed KaTeX (lazy-loaded the first
// time a document has math; trust off, bounded expansion) or shown as TeX when it is absent.
const MD_LIMIT={blocks:20000,depth:12,cache:600};
const mdSplit=(src)=>String(src).replace(/\r\n?/g,'\n').split('\n');
const mdBlank=(l)=>/^\s*$/.test(l);
const mdIndent=(l)=>{let n=0;for(const c of l){if(c===' ')n++;else if(c==='\t')n+=4-(n%4);else break;}return n;};
const mdStrip=(l,n)=>{let i=0,w=0;while(i<l.length&&w<n&&(l[i]===' '||l[i]==='\t')){w+=l[i]==='\t'?4-(w%4):1;i++;}return l.slice(i);};
const MD_FENCE=/^ {0,3}(`{3,}|~{3,})\s*([^`\s]*)[^`]*$/;
const MD_HEADING=/^ {0,3}(#{1,6})(?:[ \t]+(.*?))?(?:[ \t]+#+)?[ \t]*$/;
const MD_HR=/^ {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*$/;
const MD_QUOTE=/^ {0,3}> ?/;
const MD_ITEM=/^( {0,3})([-*+]|\d{1,9}[.)])([ \t]+|$)/;
const MD_TABLE_SEP=/^ {0,3}\|?[ \t]*:?-+:?[ \t]*(\|[ \t]*:?-+:?[ \t]*)*\|?[ \t]*$/;
const MD_MATH_OPEN=/^ {0,3}(\$\$|\\\[)(.*)$/;

function mdStartsBlock(line){return MD_FENCE.test(line)||MD_HEADING.test(line)||MD_HR.test(line)||MD_QUOTE.test(line)||MD_ITEM.test(line)||MD_MATH_OPEN.test(line)||/^ {0,3}<!--/.test(line);}

// Block structure. `depth` bounds nesting (quotes in lists in quotes …). T007 slice 8 (D144):
// every block carries the 1-based source lines it came from (`line`…`end`; `base` is the line
// offset of a nested body), so the preview maps back to the source.
function mdBlocks(lines,depth=0,budget={n:0},base=0){
  const out=[];let i=0;
  const push=(b,from)=>{b.line=base+from+1;b.end=base+Math.max(from+1,i);out.push(b);};
  while(i<lines.length){
    if(++budget.n>MD_LIMIT.blocks){const from=i;i=lines.length;push({t:'p',inl:[{t:'text',v:lines.slice(from).join('\n')}]},from);break;}
    const line=lines[i],from=i;
    if(mdBlank(line)){i++;continue;}
    if(/^ {0,3}<!--/.test(line)){let j=i;while(j<lines.length&&!lines[j].includes('-->'))j++;i=j+1;continue;}
    let m=MD_FENCE.exec(line);
    if(m){const fence=m[1],body=[];let j=i+1;while(j<lines.length&&!(new RegExp('^ {0,3}'+fence[0].replace(/[$^\\.*+?()[\]{}|]/g,'\\$&')+'{'+fence.length+',}[ \\t]*$').test(lines[j]))){body.push(lines[j]);j++;}i=Math.min(j+1,lines.length);push({t:'code',lang:m[2]||'',text:body.join('\n')},from);continue;}
    m=MD_MATH_OPEN.exec(line);
    if(m){const close=m[1]==='$$'?'$$':'\\]',rest=m[2];const one=rest.lastIndexOf(close);
      if(one>=0&&rest.slice(one+close.length).trim()===''){i++;push({t:'math',tex:rest.slice(0,one).trim()},from);continue;}
      const body=[rest];let j=i+1,done=false;while(j<lines.length){const k=lines[j].lastIndexOf(close);if(k>=0&&lines[j].slice(k+close.length).trim()===''){body.push(lines[j].slice(0,k));done=true;break;}body.push(lines[j]);j++;}
      if(done){i=j+1;push({t:'math',tex:body.join('\n').trim()},from);continue;}
    }
    m=MD_HEADING.exec(line);
    if(m){i++;push({t:'h',level:m[1].length,inl:mdInline(m[2]||'')},from);continue;}
    if(MD_HR.test(line)){i++;push({t:'hr'},from);continue;}
    if(MD_QUOTE.test(line)){const body=[];while(i<lines.length&&MD_QUOTE.test(lines[i])){body.push(lines[i].replace(MD_QUOTE,''));i++;}push(depth<MD_LIMIT.depth?{t:'quote',blocks:mdBlocks(body,depth+1,budget,base+from)}:{t:'p',inl:mdInline(body.join('\n'))},from);continue;}
    m=MD_ITEM.exec(line);
    if(m){const ordered=/\d/.test(m[2]),marker=m[2].slice(-1),items=[];let start=ordered?parseInt(m[2],10):1,loose=false;
      while(i<lines.length){const im=MD_ITEM.exec(lines[i]);if(!im||/\d/.test(im[2])!==ordered||im[2].slice(-1)!==marker)break;
        const width=im[1].length+im[2].length+(im[3].length?Math.min(im[3].length,4):1),body=[lines[i].slice(im[0].length)],at=i;i++;
        while(i<lines.length){const l=lines[i];if(mdBlank(l)){if(i+1<lines.length&&mdIndent(lines[i+1])>=width){body.push('');i++;loose=true;continue;}break;}
          if(mdIndent(l)>=width){body.push(mdStrip(l,width));i++;continue;}
          if(MD_ITEM.test(l)||mdStartsBlock(l))break;body.push(l);i++;}
        const item=depth<MD_LIMIT.depth?mdBlocks(body,depth+1,budget,base+at):[{t:'p',inl:mdInline(body.join('\n')),line:base+at+1,end:base+i}];
        item.line=base+at+1;items.push(item);
        if(i<lines.length&&mdBlank(lines[i])&&i+1<lines.length&&MD_ITEM.test(lines[i+1])){i++;loose=true;}}
      push({t:'list',ordered,start,loose,items},from);continue;}
    if(line.includes('|')&&i+1<lines.length&&MD_TABLE_SEP.test(lines[i+1])&&lines[i+1].includes('-')){
      const cells=(l)=>{let s=l.trim();if(s.startsWith('|'))s=s.slice(1);if(s.endsWith('|')&&!s.endsWith('\\|'))s=s.slice(0,-1);const parts=[];let cur='',code=false;for(let k=0;k<s.length;k++){const c=s[k];if(c==='\\'&&s[k+1]==='|'){cur+='|';k++;continue;}if(c==='`')code=!code;if(c==='|'&&!code){parts.push(cur.trim());cur='';continue;}cur+=c;}parts.push(cur.trim());return parts;};
      const head=cells(line),align=cells(lines[i+1]).map(c=>c.startsWith(':')&&c.endsWith(':')?'center':c.endsWith(':')?'right':c.startsWith(':')?'left':'');
      const rows=[];i+=2;while(i<lines.length&&!mdBlank(lines[i])&&lines[i].includes('|')&&!mdStartsBlock(lines[i])){rows.push(cells(lines[i]).slice(0,Math.max(head.length,1)));i++;}
      push({t:'table',align,head:head.map(mdInline),rows:rows.map(r=>r.map(mdInline))},from);continue;}
    const para=[line];i++;
    while(i<lines.length&&!mdBlank(lines[i])){
      // A setext underline (=== or ---) after paragraph text makes a heading, before --- as a rule.
      if(/^ {0,3}=+[ \t]*$/.test(lines[i])||/^ {0,3}-+[ \t]*$/.test(lines[i])){const level=lines[i].trim()[0]==='='?1:2;i++;push({t:'h',level,inl:mdInline(para.join('\n'))},from);para.length=0;break;}
      if(mdStartsBlock(lines[i]))break;
      para.push(lines[i]);i++;}
    if(para.length)push({t:'p',inl:mdInline(para.join('\n'))},from);
  }
  return out;
}

// Inline content: escapes, code, math, emphasis, links/images (as text), soft/hard breaks.
const MD_PUNCT='\\`*_{}[]()#+-.!|~<>$"\'&:;,/=?@^';
function mdInline(src,depth=0){
  const out=[];let text='',i=0;
  const flush=()=>{if(text){out.push({t:'text',v:text});text='';}};
  const find=(needle,from)=>{for(let k=from;k<src.length;k++){if(src[k]==='\\'){k++;continue;}if(src.startsWith(needle,k))return k;}return -1;};
  while(i<src.length){
    const c=src[i];
    if(c==='\\'){
      const n=src[i+1];
      if(n==='('||n==='['){const close=n==='('?'\\)':'\\]',k=src.indexOf(close,i+2);if(k>0){flush();out.push({t:'math',v:src.slice(i+2,k).trim(),display:n==='['});i=k+2;continue;}}
      if(n==='\n'){flush();out.push({t:'br'});i+=2;continue;}
      if(n!==undefined&&MD_PUNCT.includes(n)){text+=n;i+=2;continue;}
      text+=c;i++;continue;}
    if(c==='\n'){if(/ {2,}$/.test(text)){text=text.replace(/ +$/,'');flush();out.push({t:'br'});}else{text=text.replace(/ +$/,'')+' ';}i++;while(src[i]===' ')i++;continue;}
    if(c==='<'&&src.startsWith('<!--',i)){const k=src.indexOf('-->',i+4);i=k<0?src.length:k+3;continue;}
    if(c==='`'){let n=0;while(src[i+n]==='`')n++;const tick='`'.repeat(n);let k=src.indexOf(tick,i+n);while(k>=0&&src[k+n]==='`'){k=src.indexOf(tick,k+n+1);}
      if(k>=0){flush();let v=src.slice(i+n,k).replace(/\n/g,' ');if(/^ .*[^ ] $/.test(v))v=v.slice(1,-1);out.push({t:'code',v});i=k+n;continue;}
      text+=tick;i+=n;continue;}
    if(c==='$'){
      if(src[i+1]==='$'){const k=find('$$',i+2);if(k>0){flush();out.push({t:'math',v:src.slice(i+2,k).trim(),display:true});i=k+2;continue;}}
      else if(src[i+1]!==undefined&&!/\s/.test(src[i+1])){let k=i+1;for(;k<src.length;k++){if(src[k]==='\\'){k++;continue;}if(src[k]==='$')break;}
        if(k<src.length&&!/\s/.test(src[k-1])&&!/[0-9]/.test(src[k+1]||'')){flush();out.push({t:'math',v:src.slice(i+1,k),display:false});i=k+1;continue;}}
      text+=c;i++;continue;}
    if((c==='*'||c==='_'||c==='~')&&depth<MD_LIMIT.depth){
      let n=0;while(src[i+n]===c)n++;const run=Math.min(n,c==='~'?2:3);
      const prev=src[i-1]||' ',next=src[i+n]||' ';
      const intraword=c==='_'&&/[\p{L}\p{N}]/u.test(prev);
      if(!(c==='~'&&run<2)&&!/\s/.test(next)&&!intraword){
        const delim=c.repeat(run);let k=i+run;
        for(;k<src.length;k++){if(src[k]==='\\'){k++;continue;}if(src[k]==='`'){const e=src.indexOf('`',k+1);if(e>0)k=e;continue;}
          if(src.startsWith(delim,k)&&!/\s/.test(src[k-1])&&!(c==='_'&&/[\p{L}\p{N}]/u.test(src[k+run]||''))&&src[k+run]!==c)break;}
        if(k<src.length&&k>i+run){flush();const inner=mdInline(src.slice(i+run,k),depth+1);
          out.push(c==='~'?{t:'del',c:inner}:run===3?{t:'strong',c:[{t:'em',c:inner}]}:run===2?{t:'strong',c:inner}:{t:'em',c:inner});i=k+run;continue;}}
      text+=src.slice(i,i+n);i+=n;continue;}
    if((c==='['||(c==='!'&&src[i+1]==='['))&&depth<MD_LIMIT.depth){
      const img=c==='!',open=i+(img?1:0);let level=0,k=open;for(;k<src.length;k++){if(src[k]==='\\'){k++;continue;}if(src[k]==='[')level++;else if(src[k]===']'&&--level===0)break;}
      if(k<src.length&&src[k+1]==='('){let e=k+2,open_=1;for(;e<src.length;e++){if(src[e]==='\\'){e++;continue;}if(src[e]==='(')open_++;else if(src[e]===')'&&--open_===0)break;}if(e>=src.length)e=-1;if(e>0){const label=src.slice(open+1,k),target=src.slice(k+2,e).trim().split(/\s+/)[0]||'';flush();
        out.push(img?{t:'img',alt:label,src:target}:{t:'link',c:mdInline(label,depth+1),href:target});i=e+1;continue;}}
      text+=c;i++;continue;}
    text+=c;i++;
  }
  flush();return out;
}
function mdParse(src){return mdBlocks(mdSplit(src));}

// ---------------------------------------------------------------- DOM building
function mdEl(doc,tag,cls,text){const e=doc.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;}
function mdInlineDom(doc,parent,nodes){
  for(const n of nodes){
    if(n.t==='text')parent.append(doc.createTextNode(n.v));
    else if(n.t==='br')parent.append(doc.createElement('br'));
    else if(n.t==='code')parent.append(mdEl(doc,'code','',n.v));
    else if(n.t==='math'){const e=mdEl(doc,n.display?'div':'span','md-math'+(n.display?' md-display':''),n.v);e.dataset.tex=n.v;parent.append(e);}
    else if(n.t==='em'||n.t==='strong'||n.t==='del'){const e=doc.createElement(n.t);mdInlineDom(doc,e,n.c);parent.append(e);}
    else if(n.t==='link'){const e=mdEl(doc,'span','md-link');e.title=n.href;mdInlineDom(doc,e,n.c);parent.append(e);}
    else if(n.t==='img'){const e=mdEl(doc,'span','md-img','🖼 '+(n.alt||n.src));
      // D395: a picture of the solution's own folder (`![](figures/x.png)`) is named for the page that can fetch it (web/docs.js); anywhere else it stays a label.
      const f=/^(?:\.\/)?(figures\/[^\/\\\u0000-\u001f]+\.(?:png|jpe?g))$/i.exec(n.src||'');if(f)e.dataset.figure=f[1];parent.append(e);}
  }
}
// T007 slice 8 (D144): every block element carries data-line / data-line-end (1-based source
// lines) for the source ↔ preview mapping (web/srcsync.js).
const mdLines=(e,b)=>{if(b.line){e.dataset.line=String(b.line);e.dataset.lineEnd=String(b.end||b.line);}return e;};
function mdBlocksDom(doc,parent,blocks){
  for(const b of blocks){
    if(b.t==='h'){const e=doc.createElement('h'+b.level);mdInlineDom(doc,e,b.inl);parent.append(mdLines(e,b));}
    else if(b.t==='p'){const e=doc.createElement('p');mdInlineDom(doc,e,b.inl);parent.append(mdLines(e,b));}
    else if(b.t==='code'){const pre=mdEl(doc,'pre','md-code'),code=mdEl(doc,'code','',b.text);if(b.lang)pre.dataset.lang=b.lang;pre.append(code);parent.append(mdLines(pre,b));}
    else if(b.t==='math'){const e=mdEl(doc,'div','md-math md-display',b.tex);e.dataset.tex=b.tex;parent.append(mdLines(e,b));}
    else if(b.t==='hr')parent.append(mdLines(doc.createElement('hr'),b));
    else if(b.t==='quote'){const e=doc.createElement('blockquote');mdBlocksDom(doc,e,b.blocks);parent.append(mdLines(e,b));}
    else if(b.t==='list'){const e=doc.createElement(b.ordered?'ol':'ul');if(b.ordered&&b.start!==1)e.start=b.start;
      for(const item of b.items){const li=doc.createElement('li');if(item.line){li.dataset.line=String(item.line);}if(!b.loose&&item.length===1&&item[0].t==='p')mdInlineDom(doc,li,item[0].inl);else mdBlocksDom(doc,li,item);e.append(li);}parent.append(mdLines(e,b));}
    else if(b.t==='table'){const wrap=mdEl(doc,'div','md-table'),table=doc.createElement('table'),thead=doc.createElement('thead'),tr=doc.createElement('tr');
      if(b.line)tr.dataset.line=String(b.line);
      b.head.forEach((cell,k)=>{const th=doc.createElement('th');if(b.align[k])th.className='md-'+b.align[k];mdInlineDom(doc,th,cell);tr.append(th);});thead.append(tr);table.append(thead);
      const tbody=doc.createElement('tbody');b.rows.forEach((row,n)=>{const r=doc.createElement('tr');if(b.line)r.dataset.line=String(b.line+2+n);for(let k=0;k<b.head.length;k++){const td=doc.createElement('td');if(b.align[k])td.className='md-'+b.align[k];mdInlineDom(doc,td,row[k]||[]);r.append(td);}tbody.append(r);});
      table.append(tbody);wrap.append(table);parent.append(mdLines(wrap,b));}
  }
}
function mdRender(src,doc=document){const frag=doc.createDocumentFragment();mdBlocksDom(doc,frag,mdParse(src));return frag;}

// ---------------------------------------------------------------- math (KaTeX)
let mdKatexPromise=null;
const mdMathCache=new Map(); // display+tex -> rendered element (cloned on use), bounded
function mdKatexLoad(){
  if(typeof katex!=='undefined')return Promise.resolve(katex);
  if(mdKatexPromise)return mdKatexPromise;
  mdKatexPromise=new Promise((resolve,reject)=>{
    mdEnsureCss(document);
    const s=document.createElement('script');s.src='/vendor/katex/katex.min.js';
    s.onload=()=>typeof katex!=='undefined'?resolve(katex):reject(Error('katex'));
    s.onerror=()=>{mdKatexPromise=null;s.remove();reject(Error('katex'));};
    document.head.append(s);});
  return mdKatexPromise;
}
function mdEnsureCss(doc){if(!doc.querySelector('link[data-katex]')){const l=doc.createElement('link');l.rel='stylesheet';l.href='/vendor/katex/katex.min.css';l.dataset.katex='1';doc.head.append(l);}}
// The KaTeX options of every formula DesMou renders: no \href/\url/\includegraphics or other
// trusted commands, bounded macro expansion and sizes, errors shown in place.
const mdKatexOptions=(display)=>({displayMode:display,throwOnError:false,strict:'ignore',trust:false,maxSize:50,maxExpand:1000,output:'htmlAndMathml'});
// One formula into `box` (T007 slice 3: the equation and table builders); not cached, since
// a builder renders every keystroke. Resolves to {katex, failed}; without KaTeX the TeX is
// shown as text.
async function mdMathOne(box,tex,display=true){
  const doc=box.ownerDocument,out=doc.createElement(display?'div':'span');
  let k;try{k=await mdKatexLoad();}catch{out.className='md-raw';out.textContent=tex;box.replaceChildren(out);return {katex:false,failed:false};}
  if(doc!==document)mdEnsureCss(doc);
  try{k.render(tex,out,mdKatexOptions(display));}catch{out.className='md-raw';out.textContent=tex;}
  box.replaceChildren(out);
  return {katex:true,failed:!!out.querySelector('.katex-error')||out.className==='md-raw'};
}
// Renders every math placeholder below `root`; resolves to {math, failed} counts.
async function mdMath(root){
  const items=[...root.querySelectorAll('.md-math')];
  if(!items.length)return {math:0,failed:0,katex:typeof katex!=='undefined'};
  let k;try{k=await mdKatexLoad();}catch{for(const e of items)e.classList.add('md-raw');return {math:items.length,failed:items.length,katex:false};}
  if(root.ownerDocument!==document)mdEnsureCss(root.ownerDocument);
  let failed=0;
  for(const e of items){
    if(!e.isConnected&&!root.contains(e))continue;
    const display=e.classList.contains('md-display'),key=(display?'D':'I')+e.dataset.tex;
    let done=mdMathCache.get(key);
    if(!done){done=e.ownerDocument.createElement(display?'div':'span');
      try{k.render(e.dataset.tex,done,mdKatexOptions(display));}
      catch{done.textContent=e.dataset.tex;done.className='md-raw';}
      mdMathCache.set(key,done);if(mdMathCache.size>MD_LIMIT.cache)mdMathCache.delete(mdMathCache.keys().next().value);}
    else{mdMathCache.delete(key);mdMathCache.set(key,done);}
    if(done.querySelector('.katex-error')||done.className==='md-raw')failed++;
    e.replaceChildren(...[...done.childNodes].map(n=>e.ownerDocument.importNode(n,true)));e.classList.add('md-done');
  }
  return {math:items.length,failed,katex:true};
}
