'use strict';
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
class Element{
    constructor(tag,text){this.tag=tag;this.textContent=text||'';this.dataset={};this.children=[];this.hidden=false;}
    append(...items){this.children.push(...items);}
    setAttribute(){}
    removeAttribute(k){delete this[k];}
    remove(){this.removed=true;}
    decode(){return Promise.resolve();}
    get valueAsNumber(){return Number(this.value);}
}
const requests=[],cancellations=[],revoked=[],live=new Set();let changes=0,serial=0,releasedBodies=0;
const context={lang:'en',connected:true,active:null,reading:false,session:'synthetic',AbortController,performance,setTimeout,crypto:require('node:crypto').webcrypto,
    node:(tag,text)=>new Element(tag,text),button:(text,fn)=>Object.assign(new Element('button',text),{onclick:fn}),dockTitle:t=>t.id,dw:k=>k,dockChanged:()=>changes++,runJob:async()=>{},
    URL:{createObjectURL:()=>{const s='blob:'+ ++serial;live.add(s);return s;},revokeObjectURL:s=>{live.delete(s);revoked.push(s);}},
    fetch:(path,options)=>path==='/api/pdf-cancel'?(cancellations.push(JSON.parse(options.body)),Promise.resolve({ok:true,body:{cancel:()=>{releasedBodies++;return Promise.resolve();}}})):new Promise(resolve=>requests.push({path,options,resolve}))};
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
    assert.equal(changes,2);pa.cleanup();pb.cleanup();assert.equal(live.size,0);assert.equal(revoked.length,3);assert.equal(cancellations.length,1);await flush();assert.equal(releasedBodies,1,'cancellation response body released');
    // OPT-030: the <img> leaves the panel on unmount, so a retained image cannot keep the panel alive.
    const deep=(e,pred)=>pred(e)?e:(e.children||[]).filter(c=>c instanceof Element).map(c=>deep(c,pred)).find(Boolean); // T007 slice 5: viewport in .pdf-body, image in .ann-stage
    const image=p=>deep(deep(p,x=>x.className==='pdf-viewport'),x=>x.tag==='img');
    assert.equal(image(pa).removed,true);assert.equal(image(pb).removed,true);
    // A saved position changes page and zoom together without loading an intermediate page.
    const book=view('book'),sheet=new Element('div');
    context.pdfPanel(sheet,book);
    requests.at(-1).resolve(response(1));await flush();
    const beforeJump=requests.length;
    sheet.pdfGoto(2,175);
    assert.equal(requests.length,beforeJump+1);
    const jump=JSON.parse(requests.at(-1).options.body);
    assert.deepEqual([jump.page,jump.zoom],[2,175]);
    requests.at(-1).resolve(response(2,175));await flush();
    assert.equal(sheet.dataset.pdfReady,'2:175');
    sheet.pdfGoto(1);
    assert.equal(JSON.parse(requests.at(-1).options.body).zoom,175);
    requests.at(-1).resolve(response(1,175));await flush();sheet.cleanup();
    // D064: moving the view to another window mid-decode rejects decode(); it is retried.
    const viewportImage=p=>deep(deep(p,x=>x.className==='pdf-viewport'),x=>x.tag==='img');
    const statusOf=p=>p.children.find(x=>x.className==='pdf-status').textContent;
    const c=view('c'),pc=new Element('div');context.pdfPanel(pc,c);
    const moved=viewportImage(pc);let calls=0;moved.ownerDocument='main';
    moved.decode=()=>{calls++;if(calls===1){moved.ownerDocument='aux';return Promise.reject(new Error('EncodingError'));}return Promise.resolve();};
    requests.at(-1).resolve(response(1));for(let i=0;i<4;i++)await flush();
    assert.equal(pc.dataset.pdfReady,'1:100');assert.equal(calls,2);assert.equal(statusOf(pc),'Cached page ready');
    // A raster that really cannot be decoded (no move) is still reported, after one retry.
    const d=view('d'),pd=new Element('div');context.pdfPanel(pd,d);
    const broken=viewportImage(pd);let tries=0;broken.decode=()=>{tries++;return Promise.reject(new Error('EncodingError'));};
    requests.at(-1).resolve(response(1));for(let i=0;i<4;i++)await flush();
    assert.equal(pd.dataset.pdfReady,undefined);assert.equal(tries,2);assert.match(statusOf(pd),/^Preview unavailable/);
    // USER D173 (D176): a renderer that is not installed is named, with what to run; other 503s stay generic.
    // USER D230: the button installs the packages too (pip with pinned hashes); the manual command names requirements-pdf.txt.
    for(const [missing,expected] of [['runtime_asset',/^The PDF renderer is not installed on this computer\. Press “Install the PDF renderer”.*pip install -r requirements-pdf\.txt and python -m tools\.install_pdf_wasm/],['runtime',/^The PDF renderer’s package is not installed for the Python that runs DesMou\. Press “Install the PDF renderer”.*requirements-pdf\.txt/],['asset',/^The PDF renderer \(pdfium\.wasm\) is not installed/],['seccomp',/libseccomp/],['package',/^This packaged DesMou has no PDF renderer yet: .*run DesMou from its source folder/],['bogus',/^Preview unavailable/],[null,/^Preview unavailable/]]){
        const e=view('e-'+missing),pe=new Element('div');context.pdfPanel(pe,e);
        requests.at(-1).resolve({ok:false,status:503,headers:{get:()=>null},json:async()=>missing===null?{error:'request rejected'}:{error:'request rejected',renderer:missing}});for(let i=0;i<4;i++)await flush();
        assert.match(statusOf(pe),expected,String(missing));const named=['runtime_asset','runtime','asset','seccomp','package'].includes(missing);assert.equal(pe.dataset.pdfError,named?'renderer:'+missing:'status:503');
        const controlsOf=pe.children.find(x=>x.className==='pdf-controls').children,installButton=controlsOf.find(x=>x.dataset.pdf==='install'),externalButton=controlsOf.find(x=>x.dataset.pdf==='external');
        assert.equal(installButton.hidden,!['runtime_asset','runtime','asset'].includes(missing),'install button where the packages or the asset are missing: '+missing);
        // USER D231 (3): Chromium's viewer is offered only while DesMou's renderer is missing (a package included).
        assert.equal(externalButton.hidden,!named,'Chromium viewer only when the renderer is missing: '+missing);
        if(missing==='asset'){const jobs=[];context.runJob=async(p,b)=>{jobs.push([p,b]);return {state:'succeeded',result:{sha256:'a'.repeat(64)}};};await installButton.onclick();assert.equal(JSON.stringify(jobs),JSON.stringify([['/api/pdf-renderer/install',{}]]));assert.equal(installButton.hidden,true,'a new preview request hides it');context.runJob=async()=>{};}
        if(missing==='runtime'){
            // A pip failure is a result category: the page says what to do and does not retry by itself.
            for(const [result,state,text] of [[{error:'network'},'succeeded',/^The download failed/],[{error:'pip'},'succeeded',/no pip/],[{error:'weird'},'succeeded',/^The installation did not finish/],[null,'timed_out',/^The installation did not finish/]]){
                const before=requests.length;context.runJob=async()=>({state,result});await installButton.onclick();
                assert.match(statusOf(pe),text,JSON.stringify(result)+state);assert.equal(requests.length,before,'no preview request after a failed install');assert.match(pe.dataset.pdfError,/^install:/);}
            context.runJob=async()=>{};
            // The Chromium window: opened during the click, cut from its opener, sent to the ticket only.
            const opened=[];context.window={open:(url,name,features)=>{const w={opener:'x',closed:false,location:{replace:u=>w.url=u},close:()=>{w.closed=true;}};opened.push([url,name,features,w]);return w;}};
            const ticket='/pdf-external/'+'A'.repeat(43);let asked=null;context.api=async(p,b)=>{asked=[p,b];return {url:ticket};};
            await externalButton.onclick();
            assert.equal(opened.length,1);assert.equal(opened[0][0],'about:blank');assert.match(opened[0][2],/popup/);assert.equal(opened[0][3].opener,null);assert.equal(opened[0][3].url,ticket);
            assert.equal(asked[0],'/api/pdf-external');assert.equal(JSON.stringify(asked[1]),JSON.stringify({ref:e.ref}));
            context.api=async()=>({url:'https://evil.example/x.pdf'});await externalButton.onclick();
            assert.equal(opened[1][3].closed,true,'a URL that is not a ticket closes the window');assert.equal(opened[1][3].url,undefined);assert.match(statusOf(pe),/could not be handed/);
            context.window={open:()=>null};await externalButton.onclick();assert.match(statusOf(pe),/not opened/);
            delete context.window;delete context.api;}
        pe.cleanup();
    }
    context.lang='el';{const e=view('e-el'),pe=new Element('div');context.pdfPanel(pe,e);
        requests.at(-1).resolve({ok:false,status:503,headers:{get:()=>null},json:async()=>({renderer:'runtime'})});for(let i=0;i<4;i++)await flush();
        assert.match(statusOf(pe),/^Το πακέτο του renderer PDF δεν είναι εγκατεστημένο/);pe.cleanup();
        const e2=view('e-el-package'),pp=new Element('div');context.pdfPanel(pp,e2);
        requests.at(-1).resolve({ok:false,status:503,headers:{get:()=>null},json:async()=>({renderer:'package'})});for(let i=0;i<4;i++)await flush();
        assert.match(statusOf(pp),/^Αυτή η πακεταρισμένη έκδοση του DesMou δεν έχει ακόμη renderer PDF/);
        assert.equal(pp.children.find(x=>x.className==='pdf-controls').children.find(x=>x.dataset.pdf==='install').hidden,true,'no install button in a package');pp.cleanup();context.lang='en';}
    pc.cleanup();pd.cleanup();
    console.log('PDF viewer: independent state, stale response, request and URL lifecycle assertions passed');
})().catch(e=>{console.error(e);process.exitCode=1;});
