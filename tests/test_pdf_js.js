'use strict';
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
class Element{
    constructor(tag,text){this.tag=tag;this.textContent=text||'';this.dataset={};this.children=[];this.hidden=false;}
    append(...items){this.children.push(...items);}
    setAttribute(){}
    removeAttribute(k){delete this[k];}
    decode(){return Promise.resolve();}
    get valueAsNumber(){return Number(this.value);}
}
const requests=[],cancellations=[],revoked=[],live=new Set();let changes=0,serial=0;
const context={lang:'en',connected:true,active:null,reading:false,session:'synthetic',AbortController,performance,setTimeout,crypto:require('node:crypto').webcrypto,
    node:(tag,text)=>new Element(tag,text),button:(text,fn)=>Object.assign(new Element('button',text),{onclick:fn}),dockTitle:t=>t.id,dw:k=>k,dockChanged:()=>changes++,runJob:async()=>{},
    URL:{createObjectURL:()=>{const s='blob:'+ ++serial;live.add(s);return s;},revokeObjectURL:s=>{live.delete(s);revoked.push(s);}},
    fetch:(path,options)=>path==='/api/pdf-cancel'?(cancellations.push(JSON.parse(options.body)),Promise.resolve({ok:true})):new Promise(resolve=>requests.push({path,options,resolve}))};
vm.createContext(context);vm.runInContext(fs.readFileSync('web/pdf_viewer.js','utf8'),context);
const view=id=>({id,ref:{snapshot:'a'.repeat(64),path:id+'.pdf',blob:'b'.repeat(40)},page:1,zoom:100});
const response=(page,zoom=100)=>({ok:true,status:200,headers:{get:k=>({'X-DesMou-Pages':'2','X-DesMou-Page':String(page),'Content-Type':'image/png'})[k]},blob:async()=>({size:8,zoom})});
const flush=()=>new Promise(resolve=>setImmediate(resolve));
(async()=>{
    const a=view('a'),b=view('b'),pa=new Element('div'),pb=new Element('div');context.pdfPanel(pa,a);context.pdfPanel(pb,b);
    assert.equal(requests.length,2);assert.equal(requests[0].path,'/api/pdf-preview');
    const first=JSON.parse(requests[0].options.body);assert.match(first.request_id,/^[0-9a-f]{32}$/);assert.deepEqual(first,{ref:a.ref,page:1,zoom:100,request_id:first.request_id});
    requests[0].resolve(response(1));requests[1].resolve(response(1));await flush();
    assert.equal(pa.dataset.pdfReady,'1:100');assert.equal(pb.dataset.pdfReady,'1:100');
    const controls=pa.children.find(x=>x.className==='pdf-controls');
    controls.children.find(x=>x.dataset.pdf==='next').onclick();
    const prior=requests.at(-1);controls.children.find(x=>x.dataset.pdf==='in').onclick();
    assert.deepEqual(cancellations,[{request_id:JSON.parse(prior.options.body).request_id}]);
    assert.equal(prior.options.signal.aborted,true);assert.equal(a.page,2);assert.equal(a.zoom,125);assert.equal(b.page,1);assert.equal(b.zoom,100);
    prior.resolve(response(2));await flush();assert.equal(pa.dataset.pdfReady,undefined);
    requests.at(-1).resolve(response(2));await flush();assert.equal(pa.dataset.pdfReady,'2:125');assert.equal(pb.dataset.pdfReady,'1:100');
    assert.equal(changes,2);pa.cleanup();pb.cleanup();assert.equal(live.size,0);assert.equal(revoked.length,3);assert.equal(cancellations.length,1);
    console.log('PDF viewer: independent state, stale response, request and URL lifecycle assertions passed');
})().catch(e=>{console.error(e);process.exitCode=1;});
