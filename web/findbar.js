'use strict';
// T007 slice 8 (USER D135 (4), D144): find and replace in the document editor, the first of the
// Markdown Studio commands that DesMou lacked. Markdown Studio 10.0.1 is a functional reference
// only (D103: no licence, no code used).
//  - Ctrl+F opens the bar (the selected text, one line, becomes the query), Ctrl+H opens it with
//    the replace row; Enter / F3 next, Shift+Enter / Shift+F3 previous, Esc closes and leaves the
//    current match selected in the source.
//  - Options: match case, whole word, regular expression (JavaScript syntax, Unicode; $1, $<name>,
//    $& in the replacement) and "ignore accents" (on by default: ά = α, ϊ = ι), with matches mapped
//    back to the exact characters of the source.
//  - Every match is highlighted on a backdrop behind the textarea (same font and wrapping), the
//    current one stronger; the source scrolls to it.
//  - Replace and "Replace all" go through the textarea, each one undo step (Ctrl+Z), and the
//    editor's autosave and SHA-256 guard apply as for typing.
// One file at a time (a LaTeX project's other files: Documents → search). DOM built with
// createElement/textContent only; positions through the CSSOM (CSP style-src 'self').
const fbWords={en:{open:'🔍 Find',openTitle:'Find and replace (Ctrl+F, Ctrl+H)',title:'Find and replace',query:'Find',queryPh:'Find in this file',repl:'Replace with',replPh:'Replacement (empty: delete)',
    next:'Next match (Enter, F3)',prev:'Previous match (Shift+Enter, Shift+F3)',close:'Close (Esc)',
    matchCase:'Match case',word:'Whole word',regex:'Regular expression',accents:'Ignore accents (ά = α)',
    toggleReplace:'Show the replace row (Ctrl+H)',replaceOne:'Replace',replaceAll:'Replace all',
    count:'{n} of {m}',countOnly:'{m} matches',none:'No match',badRegex:'Invalid expression: {n}',tooMany:'{m}+ matches (the first {m} are shown)',
    replaced:'Replaced {n}. Ctrl+Z undoes it.',replacedOne:'Replaced 1.',nothing:'Nothing to replace.',scope:'In {n}',
    tooLarge:'Too many changes at once (over {n}); narrow the search.',moved:'The text changed; the next match is selected.'},
el:{open:'🔍 Εύρεση',openTitle:'Εύρεση και αντικατάσταση (Ctrl+F, Ctrl+H)',title:'Εύρεση και αντικατάσταση',query:'Εύρεση',queryPh:'Εύρεση σε αυτό το αρχείο',repl:'Αντικατάσταση με',replPh:'Αντικατάσταση (κενό: διαγραφή)',
    next:'Επόμενο (Enter, F3)',prev:'Προηγούμενο (Shift+Enter, Shift+F3)',close:'Κλείσιμο (Esc)',
    matchCase:'Ταίριασμα πεζών/κεφαλαίων',word:'Ολόκληρη λέξη',regex:'Κανονική έκφραση (regex)',accents:'Χωρίς τόνους (ά = α)',
    toggleReplace:'Εμφάνιση αντικατάστασης (Ctrl+H)',replaceOne:'Αντικατάσταση',replaceAll:'Αντικατάσταση όλων',
    count:'{n} από {m}',countOnly:'{m} αποτελέσματα',none:'Κανένα αποτέλεσμα',badRegex:'Μη έγκυρη έκφραση: {n}',tooMany:'{m}+ αποτελέσματα (φαίνονται τα πρώτα {m})',
    replaced:'Αντικαταστάθηκαν {n}. Το Ctrl+Z το αναιρεί.',replacedOne:'Αντικαταστάθηκε 1.',nothing:'Τίποτα για αντικατάσταση.',scope:'Στο {n}',
    tooLarge:'Πάρα πολλές αλλαγές μαζί (πάνω από {n})· περιόρισε την αναζήτηση.',moved:'Το κείμενο άλλαξε· επιλέχθηκε το επόμενο αποτέλεσμα.'}};
const fbw=(k,vars)=>{let s=(fbWords[typeof lang==='string'&&lang==='el'?'el':'en'][k])??k;if(vars)for(const [n,v] of Object.entries(vars))s=s.replaceAll('{'+n+'}',String(v));return s;};
const FB_LIMIT={query:1000,repl:10000,matches:20000,mirror:5000,debounce:120};
const FB_DEFAULTS={matchCase:false,word:false,regex:false,accents:true};

// ---------------------------------------------------------------- search core (no DOM)
// The text with its accents (combining marks after NFD) removed, and for every UTF-16 unit of
// the folded text the range of the source it came from: [map[k], end[k]). A mark that stands
// alone (decomposed source) joins the previous character, so a match covers it too. OPT-038:
// each character is folded once (a cache by code point; ASCII as it is) and the last text's
// folding is kept, so typing a query or changing an option does not fold the text again.
const fbChars=new Map();let fbLast={text:null,fold:null};
function fbFold(text){
  text=String(text);if(fbLast.text===text)return fbLast.fold;
  const map=[],end=[],parts=[];let i=0;
  while(i<text.length){
    const cp=text.codePointAt(i),len=cp>0xffff?2:1,next=i+len;
    let f;
    if(cp<0x80)f=text[i];
    else{f=fbChars.get(cp);if(f===undefined){f=String.fromCodePoint(cp).normalize('NFD').replace(/\p{M}/gu,'');if(fbChars.size<65536)fbChars.set(cp,f);}}
    if(!f.length){if(end.length)end[end.length-1]=next;}
    else{for(let u=0;u<f.length;u++){map.push(i);end.push(next);}parts.push(f);}
    i=next;
  }
  const fold={text:parts.join(''),map,end,length:text.length};
  fbLast={text,fold};
  return fold;
}
const fbStrip=(s)=>String(s).normalize('NFD').replace(/\p{M}/gu,'');
const fbEscape=(s)=>String(s).replace(/[.*+?^${}()|[\]\\/]/g,'\\$&');
// The RegExp of a query (throws SyntaxError for an invalid regular expression).
function fbRegex(query,opts){
  let src=opts.regex?String(query):fbEscape(query);
  if(opts.accents)src=fbStrip(src);
  if(opts.word)src='(?<![\\p{L}\\p{N}_])(?:'+src+')(?![\\p{L}\\p{N}_])';
  return new RegExp(src,'gud'+(opts.matchCase?'':'i'));
}
// Every non-empty match of `query` in `text`, in source positions: {a, b, groups:[[a,b]|null…],
// named:{name:[a,b]|null}}; at most `limit` (then more = true). An invalid regular expression
// gives {error}. Empty matches (e.g. /x*/) are skipped: there is nothing to show or replace.
function fbScan(text,query,opts=FB_DEFAULTS,limit=FB_LIMIT.matches){
  text=String(text);opts={...FB_DEFAULTS,...opts};
  if(!query)return {matches:[],more:false,error:''};
  if(String(query).length>FB_LIMIT.query)return {matches:[],more:false,error:'length'};
  let re;try{re=fbRegex(query,opts);}catch(e){return {matches:[],more:false,error:String(e?.message||e).replace(/^Invalid regular expression: /,'').slice(0,160)};}
  const f=opts.accents?fbFold(text):null,hay=f?f.text:text;
  const back=f?(([a,b])=>b>a?[f.map[a],f.end[b-1]]:[a<f.map.length?f.map[a]:f.length,a<f.map.length?f.map[a]:f.length]):(r=>[r[0],r[1]]);
  const out=[];let m,more=false;
  while((m=re.exec(hay))!==null){
    if(!m[0].length){re.lastIndex=m.index+((hay.codePointAt(m.index)??0)>0xffff?2:1);if(re.lastIndex>hay.length)break;continue;}
    if(out.length>=limit){more=true;break;}
    const [a,b]=back(m.indices[0]);
    out.push({a,b,groups:m.indices.slice(1).map(r=>r?back(r):null),named:m.indices.groups?Object.fromEntries(Object.entries(m.indices.groups).map(([k,r])=>[k,r?back(r):null])):null});
  }
  return {matches:out,more,error:''};
}
// The replacement of one match. Literal unless `regex`: then $$, $&, $1–$99, $<name>, $` and $'
// as in String.prototype.replace, the groups read from the source (with its accents).
function fbExpand(repl,match,text,regex){
  repl=String(repl);if(!regex)return repl;
  const part=(r)=>r?text.slice(r[0],r[1]):'';let out='';
  for(let k=0;k<repl.length;k++){
    const c=repl[k];if(c!=='$'||k+1>=repl.length){out+=c;continue;}
    const n=repl[k+1];
    if(n==='$'){out+='$';k++;}
    else if(n==='&'){out+=text.slice(match.a,match.b);k++;}
    else if(n==='`'){out+=text.slice(0,match.a);k++;}
    else if(n==="'"){out+=text.slice(match.b);k++;}
    else if(n==='<'&&match.named){const e=repl.indexOf('>',k+2);if(e<0){out+=c;continue;}const name=repl.slice(k+2,e);out+=name in match.named?part(match.named[name]):'';k=e;}
    else if(/[0-9]/.test(n)){
      const two=repl.slice(k+1,k+3),g=match.groups.length;
      if(/^[0-9]{2}$/.test(two)&&+two>=1&&+two<=g){out+=part(match.groups[+two-1]);k+=2;}
      else if(+n>=1&&+n<=g){out+=part(match.groups[+n-1]);k++;}
      else out+=c;}
    else out+=c;
  }
  return out;
}
// The text with every match replaced: {text, count}.
function fbReplaceAllText(text,query,repl,opts=FB_DEFAULTS,limit=FB_LIMIT.matches){
  text=String(text);const s=fbScan(text,query,opts,limit);
  if(s.error)return {text,count:0,error:s.error,more:false};
  let out='',at=0;for(const m of s.matches){out+=text.slice(at,m.a)+fbExpand(repl,m,text,!!opts.regex);at=m.b;}
  return {text:out+text.slice(at),count:s.matches.length,error:'',more:s.more};
}
// The index of the first match that starts at or after `pos` (wrapping to 0).
function fbIndexAt(matches,pos){if(!matches.length)return -1;const k=matches.findIndex(m=>m.a>=pos);return k<0?0:k;}

// ---------------------------------------------------------------- state and bar
function fbState(st){
  if(!st.fb)st.fb={open:false,replace:false,q:'',r:'',opts:{...FB_DEFAULTS},scan:null,cur:-1,note:'',timer:0,ui:null,mirror:null,observer:null,text:null};
  return st.fb;
}
// The toolbar button of an editor view.
function fbButton(st){
  const f=fbState(st),b=button(fbw('open'),()=>{if(f.open)fbClose(st,false);else fbOpen(st,false);});
  b.dataset.fbOpen='1';b.title=fbw('openTitle');b.setAttribute('aria-pressed',String(f.open));return b;
}
// Keys of an editor panel (installed once per panel; the panel is kept across rebuilds and
// windows). Returns nothing; handled keys are prevented.
function fbPanelKeys(panel,st){
  if(panel._fbKeys)return;panel._fbKeys=true;
  panel.addEventListener('keydown',e=>{
    const s=docsEditors.get(st.id)||st;if(e.defaultPrevented||!s.ui?.ta?.isConnected)return;
    const mod=(e.ctrlKey||e.metaKey)&&!e.altKey,key=e.key.toLowerCase(),code=e.code;
    if(mod&&!e.shiftKey&&(key==='f'||code==='KeyF')){e.preventDefault();fbOpen(s,false,true);}
    else if(mod&&!e.shiftKey&&(key==='h'||code==='KeyH')){e.preventDefault();fbOpen(s,true,true);}
    else if(e.key==='F3'&&fbState(s).q){e.preventDefault();if(!fbState(s).open)fbOpen(s,fbState(s).replace,false);fbGo(s,e.shiftKey?-1:1,true);}
  });
}
function fbOpen(st,replace,fromSelection=true){
  const f=fbState(st),ta=st.ui?.ta;if(!ta)return;
  const sel=ta.value.slice(ta.selectionStart,ta.selectionEnd);
  if(fromSelection&&sel&&!sel.includes('\n')&&sel.length<=200)f.q=sel;
  f.open=true;if(replace)f.replace=true;f.note='';
  fbRedraw(st);fbRun(st,ta.selectionStart);
  const input=replace&&f.q?f.ui?.r:f.ui?.q;
  if(input){input.focus({preventScroll:true});input.select();}
}
function fbClose(st,focusSource=true){
  const f=fbState(st);f.open=false;f.note='';clearTimeout(f.timer);
  fbMirrorOff(st);fbRedraw(st);
  const ta=st.ui?.ta;
  if(focusSource&&ta){const m=f.scan?.matches?.[f.cur];ta.focus({preventScroll:true});if(m){ta.setSelectionRange(m.a,m.b);st.sel=[m.a,m.b];}}
}
// Puts the bar after the toolbar (or removes it) without rebuilding the editor, so the
// textarea and its undo history stay.
function fbRedraw(st){
  const panel=st.panel;if(!panel?.isConnected)return;
  const old=panel.querySelector(':scope > .fb-bar'),fresh=fbBar(st);
  if(old&&fresh)old.replaceWith(fresh);else if(old)old.remove();else if(fresh)panel.querySelector(':scope > .docs-toolbar')?.after(fresh);
  for(const b of panel.querySelectorAll(':scope > .docs-toolbar [data-fb-open]'))b.setAttribute('aria-pressed',String(fbState(st).open));
  if(fresh)fbAttach(st);
}
// The bar of an editor view (or null when closed). Called by docsEditorBuild too; the focused
// field and its caret come back after a rebuild.
function fbBar(st){
  const f=fbState(st);
  const prev=f.ui,act=prev?.q?.ownerDocument?.activeElement,which=act&&prev?(act===prev.q?'q':act===prev.r?'r':null):null,caret=which?[act.selectionStart,act.selectionEnd]:null;
  f.ui=null;if(!f.open)return null;
  const bar=node('section');bar.className='fb-bar';bar.setAttribute('role','search');bar.setAttribute('aria-label',fbw('title'));
  const row=(cls)=>{const r=node('div');r.className='fb-row '+cls;return r;};
  const input=(value,ph,label,key,max)=>{const e=node('input');e.type='text';e.value=value;e.placeholder=ph;e.maxLength=max;e.spellcheck=false;e.setAttribute('aria-label',label);e.dataset.fb=key;e.autocomplete='off';return e;};
  const q=input(f.q,fbw('queryPh'),fbw('query'),'q',FB_LIMIT.query),r=input(f.r,fbw('replPh'),fbw('repl'),'r',FB_LIMIT.repl);
  const count=node('span');count.className='fb-count';count.setAttribute('role','status');count.setAttribute('aria-live','polite');count.dataset.fbCount='1';
  const small=(text,title,fn,key)=>{const b=button(text,fn);b.title=title;b.setAttribute('aria-label',title);b.className='fb-btn';if(key)b.dataset.fbAction=key;return b;};
  const prevB=small('↑',fbw('prev'),()=>fbGo(st,-1,false),'prev'),nextB=small('↓',fbw('next'),()=>fbGo(st,1,false),'next');
  const toggle=(text,key)=>{const b=small(text,fbw(key),()=>{f.opts[key]=!f.opts[key];b.setAttribute('aria-pressed',String(f.opts[key]));fbRun(st,null);},null);b.dataset.fbOpt=key;b.setAttribute('aria-pressed',String(f.opts[key]));return b;};
  const showR=small('⇄',fbw('toggleReplace'),()=>{f.replace=!f.replace;fbRedraw(st);(f.replace?f.ui?.r:f.ui?.q)?.focus();},'toggle');showR.setAttribute('aria-pressed',String(f.replace));
  const x=small('✕',fbw('close'),()=>fbClose(st,true),'close');
  const one=row('fb-find');one.append(showR,q,count,prevB,nextB,toggle('Aa','matchCase'),toggle('ab|','word'),toggle('.*','regex'),toggle('ά=α','accents'),x);
  const two=row('fb-replace');two.hidden=!f.replace;
  const rOne=button(fbw('replaceOne'),()=>fbReplaceOne(st));rOne.dataset.fbAction='replace';
  const rAll=button(fbw('replaceAll'),()=>fbReplaceAll(st));rAll.dataset.fbAction='replace-all';
  two.append(r,rOne,rAll);
  const note=node('p');note.className='fb-note';note.dataset.fbNote='1';
  bar.append(one,two,note);
  q.addEventListener('input',()=>{f.q=q.value;f.note='';clearTimeout(f.timer);f.timer=setTimeout(()=>fbRun(st,f.cur>=0&&f.scan?.matches?.[f.cur]?f.scan.matches[f.cur].a:st.ui?.ta?.selectionStart??0),FB_LIMIT.debounce);});
  r.addEventListener('input',()=>{f.r=r.value;});
  const keys=(e,field)=>{
    if(e.key==='Enter'&&!e.isComposing){e.preventDefault();e.stopPropagation();
      if(field==='r'&&(e.ctrlKey||e.metaKey)&&e.altKey)fbReplaceAll(st);else if(field==='r'&&!e.shiftKey)fbReplaceOne(st);else{clearTimeout(f.timer);if(f.q!==f.scanQ)fbRun(st,null);fbGo(st,e.shiftKey?-1:1,false);}}
    else if(e.key==='Escape'){e.preventDefault();e.stopPropagation();fbClose(st,true);}
    else if(e.key==='F3'){e.preventDefault();e.stopPropagation();fbGo(st,e.shiftKey?-1:1,false);}
  };
  q.addEventListener('keydown',e=>keys(e,'q'));r.addEventListener('keydown',e=>keys(e,'r'));
  f.ui={bar,q,r,count,note,prev:prevB,next:nextB,one:rOne,all:rAll};
  fbUpdate(st);
  if(which)requestAnimationFrame(()=>{const e=f.ui?.[which];if(e?.isConnected){e.focus({preventScroll:true});try{e.setSelectionRange(caret[0],caret[1]);}catch{}}});
  return bar;
}
// Counter, note and buttons of the bar.
function fbUpdate(st){
  const f=fbState(st),u=f.ui;if(!u)return;
  const s=f.scan,n=s?.matches?.length||0;let text='';
  if(!f.q)text='';else if(s?.error)text=fbw('badRegex',{n:s.error==='length'?'> '+FB_LIMIT.query:s.error});
  else if(!n)text=fbw('none');else if(s.more)text=(f.cur>=0?fbw('count',{n:f.cur+1,m:n})+' · ':'')+fbw('tooMany',{m:n});
  else text=f.cur>=0?fbw('count',{n:f.cur+1,m:n}):fbw('countOnly',{m:n});
  u.count.textContent=text;u.count.dataset.n=String(n);u.count.dataset.cur=String(f.cur+1);u.count.classList.toggle('fb-bad',!!(f.q&&(s?.error||!n)));
  u.prev.disabled=u.next.disabled=!n;u.one.disabled=u.all.disabled=!n||!connected;
  const where=st.meta?.format==='latex'&&st.files?.filter(x=>x.kind==='text').length>1?fbw('scope',{n:st.path}):'';
  u.note.textContent=[f.note,where].filter(Boolean).join(' · ');
}
// Finds again in the current text; the current match becomes the first at or after `pos`
// (null: keep the current index if it still exists).
function fbRun(st,pos){
  const f=fbState(st),ta=st.ui?.ta;if(!ta)return;
  const keep=pos===null?f.cur:-1;
  f.scan=fbScan(ta.value,f.q,f.opts);f.scanQ=f.q;f.text=ta.value;
  const n=f.scan.matches.length;
  f.cur=!n?-1:pos===null?Math.min(Math.max(keep,0),n-1):fbIndexAt(f.scan.matches,pos);
  fbUpdate(st);fbMirror(st);
  if(f.cur>=0)fbShow(st,false);
}
function fbGo(st,dir,focusSource){
  const f=fbState(st),ta=st.ui?.ta;if(!ta)return;
  if(f.text!==ta.value||f.scanQ!==f.q)fbRun(st,ta.selectionStart);
  const n=f.scan?.matches?.length||0;if(!n)return;
  f.cur=f.cur<0?(dir>0?0:n-1):(f.cur+dir+n)%n;
  fbUpdate(st);fbMirror(st);fbShow(st,focusSource);
}
// Selects the current match in the source and scrolls it into view.
function fbShow(st,focusSource){
  const f=fbState(st),ta=st.ui?.ta,m=f.scan?.matches?.[f.cur];if(!ta||!m)return;
  if(focusSource)ta.focus({preventScroll:true});
  ta.setSelectionRange(m.a,m.b);st.sel=[m.a,m.b];
  const mark=f.mirror?.querySelector('.fb-cur');
  if(mark){const top=mark.offsetTop,h=mark.offsetHeight||16;if(top<ta.scrollTop+4||top+h>ta.scrollTop+ta.clientHeight-4)ta.scrollTop=Math.max(0,top-ta.clientHeight/3);}
  else{const line=ta.value.slice(0,m.a).split('\n').length,lh=parseFloat(getComputedStyle(ta).lineHeight)||18;ta.scrollTop=Math.max(0,(line-4)*lh);}
  fbScrollSync(st);
}
// The source changed (typing, an insert of a tool, Undo): matches are found again shortly.
function fbChanged(st){
  const f=fbState(st);if(!f.open||!f.q)return;
  clearTimeout(f.timer);f.timer=setTimeout(()=>{const ta=st.ui?.ta;if(!ta)return;const m=f.scan?.matches?.[f.cur];fbRun(st,m?m.a:ta.selectionStart);},FB_LIMIT.debounce*2);
}
// Puts `text` over [a, b] of the source through the textarea: one undo step.
function fbPut(st,a,b,text){
  const ta=st.ui?.ta;if(!ta)return;ta.focus({preventScroll:true});ta.setSelectionRange(a,b);
  const doc=ta.ownerDocument;let done=false;
  if(text===''&&b>a)done=!!doc.execCommand?.('delete',false);else if(text!=='')done=!!doc.execCommand?.('insertText',false,text);else done=true;
  if(!done)ta.setRangeText(text,a,b,'end');
  st.content=ta.value;docsDirty(st);if(st.meta?.format!=='latex'&&st.preview&&typeof docsPreview==='function')docsPreview(st);
}
function fbReplaceOne(st){
  const f=fbState(st),ta=st.ui?.ta;if(!ta||!connected)return;
  const old=f.scan?.matches?.[f.cur],fresh=fbScan(ta.value,f.q,f.opts);
  if(fresh.error||!fresh.matches.length){f.scan=fresh;f.cur=-1;f.note=fbw('nothing');fbUpdate(st);fbMirror(st);return;}
  const m=old&&fresh.matches.find(x=>x.a===old.a&&x.b===old.b);
  if(!m){f.scan=fresh;f.cur=fbIndexAt(fresh.matches,old?old.a:ta.selectionStart);f.note=fbw('moved');fbUpdate(st);fbMirror(st);fbShow(st,false);return;}
  const text=fbExpand(f.r,m,ta.value,f.opts.regex);
  fbPut(st,m.a,m.b,text);
  f.note=fbw('replacedOne');fbRun(st,m.a+text.length);
  f.ui?.r?.focus({preventScroll:true});
}
function fbReplaceAll(st){
  const f=fbState(st),ta=st.ui?.ta;if(!ta||!connected)return;
  const res=fbReplaceAllText(ta.value,f.q,f.r,f.opts);
  if(res.error||!res.count){f.note=fbw('nothing');fbRun(st,ta.selectionStart);return;}
  if(res.more){f.note=fbw('tooLarge',{n:FB_LIMIT.matches});fbUpdate(st);return;}
  const cur=ta.value,next=res.text;
  let p=0;while(p<cur.length&&p<next.length&&cur[p]===next[p])p++;
  let s=0;while(s<cur.length-p&&s<next.length-p&&cur[cur.length-1-s]===next[next.length-1-s])s++;
  fbPut(st,p,cur.length-s,next.slice(p,next.length-s));
  f.note=fbw('replaced',{n:res.count});fbRun(st,p);
  f.ui?.r?.focus({preventScroll:true});
}

// ---------------------------------------------------------------- highlight backdrop
// A copy of the source text behind the textarea (same cell of the editor grid, same font,
// padding and wrapping, transparent text) with a <mark> per match; the textarea is made
// transparent while it is shown. At most FB_LIMIT.mirror matches are marked.
function fbAttach(st){
  const f=fbState(st),ta=st.ui?.ta;if(!f.open||!ta?.isConnected)return;
  if(f.mirror&&f.mirror.isConnected&&f.mirror.nextSibling===ta){fbMirror(st);return;}
  fbMirrorOff(st);
  const m=node('div');m.className='fb-mirror';m.setAttribute('aria-hidden','true');m.dataset.fbMirror='1';
  ta.before(m);f.mirror=m;ta.classList.add('fb-on');
  if(typeof ResizeObserver==='function'){f.observer=new ResizeObserver(()=>fbMirrorStyle(st));f.observer.observe(ta);}
  if(!ta._fbScroll){ta._fbScroll=true;ta.addEventListener('scroll',()=>fbScrollSync(docsEditors.get(st.id)||st));}
  fbMirror(st);
}
function fbMirrorOff(st){
  const f=fbState(st);f.observer?.disconnect();f.observer=null;
  if(f.mirror){f.mirror.remove();f.mirror=null;}
  st.ui?.ta?.classList.remove('fb-on');
}
function fbMirrorStyle(st){
  const f=fbState(st),ta=st.ui?.ta,m=f.mirror;if(!ta||!m)return;
  const cs=getComputedStyle(ta);
  for(const k of ['fontFamily','fontSize','fontWeight','fontStyle','lineHeight','letterSpacing','wordSpacing','tabSize','textIndent','whiteSpace','overflowWrap','wordBreak','paddingTop','paddingBottom','paddingLeft','borderTopWidth','borderBottomWidth','borderLeftWidth','borderRightWidth','boxSizing','borderRadius'])m.style[k]=cs[k];
  const bars=ta.offsetWidth-ta.clientWidth-(parseFloat(cs.borderLeftWidth)||0)-(parseFloat(cs.borderRightWidth)||0);
  m.style.paddingRight=((parseFloat(cs.paddingRight)||0)+Math.max(0,bars))+'px';
  fbScrollSync(st);
}
function fbScrollSync(st){const f=fbState(st),ta=st.ui?.ta;if(f.mirror&&ta){f.mirror.scrollTop=ta.scrollTop;f.mirror.scrollLeft=ta.scrollLeft;}}
function fbMirror(st){
  const f=fbState(st),ta=st.ui?.ta,m=f.mirror;if(!m||!ta)return;
  const text=ta.value,doc=m.ownerDocument,frag=doc.createDocumentFragment(),list=f.scan&&f.text===text&&f.q?f.scan.matches:[];
  let at=0;
  for(let k=0;k<list.length&&k<FB_LIMIT.mirror;k++){
    const x=list[k];if(x.a<at)continue;
    if(x.a>at)frag.append(doc.createTextNode(text.slice(at,x.a)));
    const e=doc.createElement('mark');e.className=k===f.cur?'fb-hit fb-cur':'fb-hit';e.textContent=text.slice(x.a,x.b);frag.append(e);at=x.b;
  }
  frag.append(doc.createTextNode(text.slice(at)+(text.endsWith('\n')||!text?' ':'')));
  m.replaceChildren(frag);m.dataset.marks=String(Math.min(list.length,FB_LIMIT.mirror));
  fbMirrorStyle(st);
}
if(typeof navigatorGuide==='function'){
  const S=(en,el,target)=>({en,el,target});
  navigatorGuide({id:'find',cues:['ευρεσ','αντικατασ','αντικατεστ','find','replace','ctrl f','ctrl+f','ctrl h','βρες και','αλλαξε παντου'],title:{en:'Find and replace in a document',el:'Εύρεση και αντικατάσταση σε έγγραφο'},steps:[
    S('In a document press Ctrl+F (or “🔍 Find”); Ctrl+H opens the replace row too. The selected text becomes what you look for.','Σε ένα έγγραφο πάτα Ctrl+F (ή «🔍 Εύρεση»)· το Ctrl+H ανοίγει και την αντικατάσταση. Το επιλεγμένο κείμενο γίνεται αυτό που ψάχνεις.','[data-fb-open]'),
    S('Enter goes to the next match, Shift+Enter to the previous one; every match is marked in the source. “ά=α” finds words with or without accents; “.*” takes a regular expression.','Το Enter πάει στο επόμενο, το Shift+Enter στο προηγούμενο· κάθε αποτέλεσμα σημειώνεται στο κείμενο. Το «ά=α» βρίσκει λέξεις με ή χωρίς τόνους· το «.*» δέχεται κανονική έκφραση.','[data-fb="q"]'),
    S('“Replace” changes the current match, “Replace all” every one; Ctrl+Z undoes it in one step.','Η «Αντικατάσταση» αλλάζει το τρέχον, η «Αντικατάσταση όλων» όλα· το Ctrl+Z τα αναιρεί σε ένα βήμα.','[data-fb-action="replace-all"]')]});
}
