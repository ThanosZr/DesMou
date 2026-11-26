/* Portable v1 pure validator. No DOM, storage, execution or network. */
'use strict';
const MAX_BYTES = 5 * 1024 * 1024, MAX_DEPTH = 32, MAX_ENTITIES = 10000;
const FIELDS = {courses:['id','title','semester','sources'],exams:['id','exam_id','course_id','year','period','date','time','timezone','sources'],tasks:['id','course_id','title','date','priority','done'],notes:['id','course_id','text'],progress:['id','course_id','percent']};
const collections = Object.keys(FIELDS), bad = new Set(['__proto__','prototype','constructor']);
const check = v => { if (!v) throw new Error('invalid portable v1 data'); };
const match = (re,v) => typeof v === 'string' && re.test(v);
const id = v => match(/^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$(?![\s\S])/,v);
const uuid = v => match(/^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$(?![\s\S])/,v);
const integer = (v,l,h) => Number.isSafeInteger(v) && l <= v && v <= h;
const string = v => typeof v === 'string' && /[^ \t\r\n]/.test(v);
const fields = (v,ks) => check(v && typeof v === 'object' && !Array.isArray(v) && Object.keys(v).length === ks.length && ks.every(k=>Object.hasOwn(v,k)));
function day(v) {
  if (v === null) return;
  check(match(/^[0-9]{4}-[0-9]{2}-[0-9]{2}$(?![\s\S])/,v));
  const [y,m,d]=v.split('-').map(Number), leap=y%4===0&&(y%100!==0||y%400===0);
  check(y>=1 && m>=1 && m<=12 && d>=1 && d<=[31,leap?29:28,31,30,31,30,31,31,30,31,30,31][m-1]);
}
function sources(v) {
  check(Array.isArray(v)&&v.length>0);
  for(const s of v){ fields(s,['kind','url','revision','locator','year']); check(['guide','flow','atlas','mplas','synthetic'].includes(s.kind)&&string(s.url)&&s.url.startsWith('https://')&&string(s.revision)&&string(s.locator)&&typeof s.year==='string'); }
}
// Bounded recursive parser detects duplicate keys before object construction.
function parse(text) {
  let i=0;
  const ws=()=>{while(i<text.length&&/[\x20\t\r\n]/.test(text[i]))i++;};
  const take=c=>{ws();check(text[i++]===c);};
  function str(){ws(); const m=/^"(?:[^"\\\x00-\x1f]|\\(?:["\\/bfnrt]|u[0-9a-fA-F]{4}))*"/.exec(text.slice(i));check(m);i+=m[0].length;const v=JSON.parse(m[0]);for(const c of v){const n=c.codePointAt(0);check(n<0xd800||n>0xdfff);}return v;}
  function val(depth){
    check(depth<=MAX_DEPTH);ws();const c=text[i];
    if(c==='"')return str();
    if(c==='{'){i++;const o=Object.create(null);ws();if(text[i]==='}'){i++;return o;}for(;;){check(depth<MAX_DEPTH);const k=str();check(!bad.has(k)&&!Object.hasOwn(o,k));take(':');o[k]=val(depth+1);ws();if(text[i]==='}'){i++;return o;}take(',');}}
    if(c==='['){i++;const a=[];ws();if(text[i]===']'){i++;return a;}for(;;){a.push(val(depth+1));ws();if(text[i]===']'){i++;return a;}take(',');}}
    for(const [s,v] of [['true',true],['false',false],['null',null]])if(text.startsWith(s,i)){i+=s.length;return v;}
    const m=/^-?(?:0|[1-9][0-9]*)/.exec(text.slice(i));check(m);i+=m[0].length;const n=Number(m[0]);check(Number.isSafeInteger(n));return n;
  }
  const v=val(0);ws();check(i===text.length);return v;
}
function loads(bytes){
  check(bytes instanceof Uint8Array && bytes.length<=MAX_BYTES);
  const text=new TextDecoder('utf-8',{fatal:true,ignoreBOM:true}).decode(bytes);
  const b=parse(text);fields(b,['schema_version','bundle_type','bundle_id','revision','parent_revision','exported_at','scope','payload']);
  check(b.schema_version===1&&['study_plan','exam_schedule'].includes(b.bundle_type)&&uuid(b.bundle_id)&&uuid(b.revision)&&(b.parent_revision===null||(uuid(b.parent_revision)&&b.parent_revision!==b.revision)));
  check(match(/^[0-9]{4}-[0-9]{2}-[0-9]{2}T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])$(?![\s\S])/,b.exported_at));day(b.exported_at.slice(0,10));
  const s=b.scope;fields(s,['included','omitted','course_ids','date_from','date_to']);
  for(const k of ['included','omitted'])check(Array.isArray(s[k])&&s[k].every(x=>collections.includes(x))&&new Set(s[k]).size===s[k].length);
  check(s.included.length>0&&s.included.length+s.omitted.length===collections.length&&s.included.every(x=>!s.omitted.includes(x)));
  check(b.bundle_type!=='exam_schedule'||s.included.every(x=>['courses','exams'].includes(x)));
  const rawFilter=s.course_ids;check(rawFilter===null||(Array.isArray(rawFilter)&&rawFilter.every(id)&&new Set(rawFilter).size===rawFilter.length));const f=rawFilter===null?null:new Set(rawFilter);day(s.date_from);day(s.date_to);check(s.date_from===null||s.date_to===null||s.date_from<=s.date_to);
  fields(b.payload,s.included);const ids=new Set(),cs=new Set(),refs=new Set();let count=0;
  for(const [k,rows] of Object.entries(b.payload)){
    check(Array.isArray(rows));count+=rows.length;check(count<=MAX_ENTITIES);
    for(const r of rows){fields(r,FIELDS[k]);check(id(r.id)&&!ids.has(r.id));ids.add(r.id);const cid=k==='courses'?r.id:r.course_id;check(id(cid)&&(f===null||f.has(cid)));(k==='courses'?cs:refs).add(cid);
      if(k==='courses'){check(string(r.title)&&(r.semester===null||integer(r.semester,1,10)));sources(r.sources);}
      else if(k==='exams'){check(id(r.exam_id)&&integer(r.year,1900,2200)&&string(r.period)&&r.timezone==='Europe/Athens'&&(r.time===null||match(/^(?:[01][0-9]|2[0-3]):[0-5][0-9]$(?![\s\S])/,r.time)));day(r.date);sources(r.sources);}
      else if(k==='tasks'){check(string(r.title)&&integer(r.priority,0,3)&&typeof r.done==='boolean');day(r.date);}
      else if(k==='notes')check(typeof r.text==='string');else check(integer(r.percent,0,100));
      if(Object.hasOwn(r,'date')&&r.date!==null)check((s.date_from===null||s.date_from<=r.date)&&(s.date_to===null||r.date<=s.date_to));
    }
  }
  check(!s.included.includes('courses')||[...refs].every(x=>cs.has(x)));return b;
}
if(typeof module!=='undefined'&&module.exports)module.exports={loads};
