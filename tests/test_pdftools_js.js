'use strict';
// USER D231 (4): the editor's abilities in the PDF preview (web/pdftools.js) on a small fake DOM:
// lines of the text layer, match boxes, find across pages (accents ignored as in the editor's find
// bar), drawings saved with the expected revision and merged after a conflict, eraser and Undo, text
// boxes, copy, and a new solution beside the PDF.
const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
class Element{
    constructor(tag,text){this.tag=tag;this.textContent=text||'';this.dataset={};this.children=[];this.hidden=false;this.style={};this.attributes={};this.listeners={};this.isConnected=false;this.value='';}
    append(...items){for(const i of items){if(typeof i==='object')i.parent=this;}this.children.push(...items);}
    after(x){this.afterNode=x;x.isConnected=true;}
    replaceChildren(...items){this.children=[];this.append(...items);}
    setAttribute(k,v){this.attributes[k]=String(v);}
    getAttribute(k){return this.attributes[k];}
    addEventListener(k,f){(this.listeners[k]??=[]).push(f);}
    removeEventListener(k,f){this.listeners[k]=(this.listeners[k]||[]).filter(x=>x!==f);}
    fire(k,e){for(const f of this.listeners[k]||[])f(e);}
    querySelector(){return null;}
    remove(){this.removed=true;if(this.parent)this.parent.children=this.parent.children.filter(c=>c!==this);}
    focus(){this.focused=true;}select(){}setPointerCapture(){}
    getBoundingClientRect(){return {left:0,top:0,width:1000,height:1400};}
}
let canvas2d=null;
const doc={createElement:(tag)=>tag==='canvas'?{getContext:()=>canvas2d}:new Element(tag),createElementNS:(ns,tag)=>new Element(tag),createTextNode:(t)=>t,getSelection:()=>''};
const ocrSent=[];let ocrState={installed:true,runtime_missing:[],pinned:true,size:4,bytes:0};
const calls=[];let ink={revision:null,items:[]},texts={},conflictOnce=false,clipboard=null;
const api=async(path,body)=>{
    calls.push([path,body===undefined?null:JSON.parse(JSON.stringify(body))]);
    if(path==='/api/pdf-text'){
        if('page' in body)return {pages:5,page:body.page,...(texts[body.page]||{text:'',boxes:[]})};
        const out=[];for(let p=body.first;p<=Math.min(body.last,5);p++)out.push((texts[p]||{text:''}).text);return {pages:5,first:body.first,texts:out};
    }
    if(path==='/api/ocr-model')return ocrState;
    if(path==='/api/ocr-model/recognize'){ocrSent.push(body);return {latex:'\\frac{1}{2}',tokens:5,model:'p2t-mfr',ms:9,review:true};}
    if(path==='/api/ink/read')return {key:body.key,value:ink.items.length?{ref:{},name:'x',items:ink.items}:null,revision:ink.revision};
    if(path==='/api/ink/write'){
        if(conflictOnce){conflictOnce=false;ink={revision:'00000000-0000-4000-8000-000000000009',items:[...ink.items,{id:'aaaaaaaaaaaaaaaa',page:1,kind:'pen',color:'red',width:25,points:[1,1,2,2],text:'',created:1}]};const e=new Error('conflict');e.status=409;throw e;}
        assert.equal(body.expected,ink.revision,'written with the expected revision');
        ink={revision:'00000000-0000-4000-8000-00000000000'+(Number(ink.revision?.slice(-1)||0)+1),items:body.value?body.value.items:[]};
        return {key:body.key,value:body.value,revision:ink.revision};
    }
    throw new Error('unexpected '+path);
};
const moved=[],statements=[];
const context={lang:'en',api,crypto:require('node:crypto').webcrypto,console,setTimeout,clearTimeout,document:doc,
    navigator:{clipboard:{writeText:async t=>{clipboard=t;}}},
    node:(tag,text)=>new Element(tag,text),button:(text,fn)=>Object.assign(new Element('button',text),{onclick:fn}),
    annKey:(ref)=>'pdf:'+ref.blob,annName:()=>'Θέμα 1.pdf',annCourseOf:()=>null,
    data:{artifacts:[{path:'1o/Κυκλώματα/2024/Θέμα 1.pdf',course_id:'circuits',year:'2024',period:'Φεβρουάριος'}]},
    docsCreate:async(format,template,fields)=>{calls.push(['docsCreate',format,template,fields]);return {id:'doc-'+'1'.repeat(32)};},
    docsSetStatement:async(id,source)=>{statements.push([id,source]);return {};},
    dockTabs:()=>[{id:'v-editor',kind:'editor',ref:'doc-'+'1'.repeat(32)}],dockGroupOf:(id)=>({id:id==='v-pdf'?'left':'left'}),dockMove:(id,side)=>moved.push([id,side])};
vm.createContext(context);
vm.runInContext(fs.readFileSync('web/findbar.js','utf8'),context);
vm.runInContext(fs.readFileSync('web/imgtex.js','utf8'),context); // D386: the shared image → model pixels piece
vm.runInContext(fs.readFileSync('web/pdftools.js','utf8'),context);
const flush=async()=>{for(let i=0;i<20;i++)await new Promise(r=>setImmediate(r));};
const box=(l,t,r,b)=>[l,t,r,b];
const plain=x=>JSON.parse(JSON.stringify(x));  // values of the vm realm compared by value
(async()=>{
    let checks=0;
    // Lines: a generated line break ends a run; a space (a box without height, lower) and a box-less character stay in their run.
    const text='Ohm law\r\nV = IR';
    const boxes=[...box(100,100,150,140),...box(150,100,200,140),...box(200,100,250,140),...box(250,139,260,139),...box(260,100,300,140),...box(300,100,340,140),...box(340,100,380,140),
        0,0,0,0,0,0,0,0,...box(100,200,140,240),...[0,0,0,0],...box(150,200,190,240),...[0,0,0,0],...box(200,200,230,240),...box(230,200,260,240)];
    assert.equal(boxes.length,4*text.length);
    const runs=context.ptRuns(text,boxes);
    assert.equal(runs.length,2);assert.equal(text.slice(runs[0].a,runs[0].b),'Ohm law');assert.equal(text.slice(runs[1].a,runs[1].b),'V = IR');
    assert.deepEqual([runs[0].l,runs[0].t,runs[0].r,runs[0].bt],[100,100,380,140]);checks+=5;
    // A match over a line break gives one box per line.
    const rects=context.ptRects(text,boxes,4,text.length);assert.equal(rects.length,2);assert.deepEqual([rects[1].l,rects[1].r],[100,260]);checks+=2;
    // Matches as in the editor: accents ignored by default, final sigma, match case on demand.
    assert.deepEqual(plain(context.ptMatches('Νόμος του Ωμ, νομος',  'νομος',{accents:true,matchCase:false})),[[0,5],[14,19]]);
    assert.deepEqual(plain(context.ptMatches('Νόμος του Ωμ',  'νομος',{accents:false,matchCase:false})),[]);
    assert.deepEqual(plain(context.ptMatches('Kirchhoff kirchhoff','Kirchhoff',{accents:true,matchCase:true})),[[0,9]]);checks+=3;
    assert.equal(context.ptPath([1,2,3,4,5,6]),'M1 2L3 4L5 6');checks++;

    // A mounted PDF view.
    const t={id:'v-pdf',page:1,zoom:100,ref:{snapshot:'a'.repeat(64),path:'1o/Κυκλώματα/2024/Θέμα 1.pdf',blob:'b'.repeat(40)}};
    const panel=new Element('div');panel.ownerDocument=doc;const stage=new Element('div'),image=new Element('img'),status=new Element('p');
    const gone=[];
    const tools=context.ptMount(panel,t,{stage,image,status,goto:p=>gone.push(p),pages:()=>5});
    await flush();
    const bar=tools.element,byKey=k=>bar.children.find(x=>x.dataset?.pt===k);
    assert.ok(['find','select','highlight','pen','text','erase','undo','copyPage','solution'].every(k=>byKey(k)),'toolbar');
    assert.equal(stage.dataset.ptMode,'select');assert.equal(byKey('solution').hidden,false);checks+=3;
    const [hits,layer,svg,notes]=stage.children;
    // Find: nothing on page 1, the next page with a match is read in a range and shown.
    texts={1:{text:'Thevenin',boxes:[...Array(32)].map((_,i)=>[100,100,120,140][i%4]+(i%4%2?0:20*Math.floor(i/4)))},3:{text:'Νόμος Νομος',boxes:Array(44).fill(0).map((_,i)=>[100,100,120,140][i%4]+(i%4%2?0:20*Math.floor(i/4)))}};
    await tools.draw();
    assert.ok(layer.children.length>=1,'the text layer has the page line');checks++;
    byKey('find').onclick();const find=bar.afterNode;assert.equal(find.hidden,false);
    const input=find.children.find(x=>x.dataset.pt==='query');input.value='νομος';
    await new Promise(r=>input.oninput()||setTimeout(r,250));await flush();
    assert.deepEqual(gone,[3],'goes to the next page with a match');
    assert.ok(calls.some(([p,b])=>p==='/api/pdf-text'&&b.first===2&&b.last===5),'later pages read in one range');checks+=2;
    t.page=3;await tools.draw();
    const info=find.children.find(x=>x.dataset.pt==='info');
    assert.equal(info.textContent,'1/2 on page 3');assert.equal(hits.children.length,2);assert.equal(hits.children[0].className,'pt-hit pt-current');checks+=3;
    find.children.find(x=>x.textContent==='↓').onclick();await flush();assert.equal(info.textContent,'2/2 on page 3');checks++;
    // Copy the page's text (generated line breaks as \n).
    texts[3]={text:'a\r\nb',boxes:Array(16).fill(0)};
    await byKey('copyPage').onclick();assert.equal(clipboard,'Νόμος Νομος');checks++;
    // Pen: a stroke of three points, saved as integers in 1/10000 with the expected revision.
    t.page=1;bar.children.find(x=>x.dataset.ptMode==='pen').onclick();assert.equal(stage.dataset.ptMode,'pen');
    svg.fire('pointerdown',{button:0,clientX:100,clientY:140,preventDefault(){},pointerId:1});
    svg.fire('pointermove',{clientX:200,clientY:280});svg.fire('pointermove',{clientX:201,clientY:280});svg.fire('pointermove',{clientX:300,clientY:420});
    svg.fire('pointerup',{});await flush();
    assert.equal(ink.items.length,1);assert.deepEqual(plain(ink.items[0].points),[1000,1000,2000,2000,3000,3000]);assert.equal(ink.items[0].kind,'pen');assert.equal(ink.items[0].width,25);checks+=4;
    // A text box: Enter keeps it.
    bar.children.find(x=>x.dataset.ptMode==='text').onclick();
    svg.fire('pointerdown',{button:0,clientX:500,clientY:700,preventDefault(){}});
    const area=stage.children.find(x=>x.dataset.pt==='note');area.value='Λάθος πρόσημο';area.onkeydown({key:'Enter',shiftKey:false,preventDefault(){},stopPropagation(){}});await flush();
    assert.equal(ink.items.length,2);assert.equal(ink.items[1].text,'Λάθος πρόσημο');assert.deepEqual(plain(ink.items[1].points),[5000,5000]);checks+=3;
    // Another view wrote first (409): its item is kept, ours added.
    conflictOnce=true;bar.children.find(x=>x.dataset.ptMode==='highlight').onclick();
    svg.fire('pointerdown',{button:0,clientX:10,clientY:14,preventDefault(){},pointerId:2});svg.fire('pointerup',{});await flush();
    assert.equal(ink.items.length,4,'merged after a conflict');assert.ok(ink.items.some(i=>i.id==='aaaaaaaaaaaaaaaa'));assert.equal(ink.items.at(-1).kind,'highlight');checks+=3;
    // Eraser on the pen stroke, then Undo brings it back.
    bar.children.find(x=>x.dataset.ptMode==='erase').onclick();
    // A click a few pixels off the 2-pixel pen line still erases it; far from every line, nothing.
    svg.fire('pointerdown',{button:0,clientX:900,clientY:30,preventDefault(){}});await flush();assert.equal(ink.items.length,4,'nothing near: nothing erased');
    svg.fire('pointerdown',{button:0,clientX:205,clientY:286,preventDefault(){}});await flush();
    assert.equal(ink.items.filter(i=>i.kind==='pen').length,1,'the erased stroke is gone, the other view’s stays');checks++;
    byKey('undo').onclick();await flush();assert.equal(ink.items.filter(i=>i.kind==='pen').length,2,'Undo');checks+=2;
    // A new solution beside: the course and exam of the file, the PDF as its statement, the editor on the other side.
    await byKey('solution').onclick();
    const created=calls.find(c=>c[0]==='docsCreate');assert.equal(created[1],'markdown');assert.equal(created[3].course,'circuits');assert.equal(created[3].exam,'2024\nΦεβρουάριος');
    assert.deepEqual(plain(statements[0][1]),{public:{path:t.ref.path,blob:t.ref.blob}});assert.deepEqual(moved,[['v-editor','right']]);checks+=5;
    // Image → LaTeX (USER D240): a box on the page; its pixels at the model's size (RGB, base64); the answer to check; into the open solution.
    canvas2d={fillRect(){},drawImage(...a){this.drawn=a;},getImageData:(x,y,w,h)=>({data:new Uint8ClampedArray(w*h*4).fill(200)})};
    image.naturalWidth=800;image.naturalHeight=1120;context.btoa=s=>Buffer.from(s,'binary').toString('base64');
    const inserted=[];context.docsEditors=new Map([['doc-'+'1'.repeat(32),{ui:{ta:{}},meta:{format:'markdown'}}]]);context.docsInsert=(st,text)=>inserted.push(text);
    bar.children.find(x=>x.dataset.ptMode==='ocr').onclick();await flush();
    assert.equal(stage.dataset.ptMode,'ocr');
    svg.fire('pointerdown',{button:0,clientX:100,clientY:140,preventDefault(){},pointerId:3});svg.fire('pointermove',{clientX:300,clientY:280});svg.fire('pointerup',{});await flush();
    assert.equal(ocrSent.length,1);assert.equal(ocrSent[0].width,4);assert.equal(Buffer.from(ocrSent[0].pixels,'base64').length,4*4*3,'RGB at the model size');
    assert.equal(canvas2d.drawn.slice(1).map(Math.round).join(','),'80,112,160,112,0,0,4,4','the box in the raster’s own pixels');
    const ocrPanel=bar.afterNode&&bar.afterNode.dataset.pt==='ocrPanel'?bar.afterNode:find.afterNode;
    const latex=ocrPanel.children.find(x=>x.dataset?.pt==='latex');assert.equal(latex.value,'\\frac{1}{2}');
    ocrPanel.children.find(x=>x.dataset?.pt==='ocrInsert').onclick();assert.deepEqual(inserted,['$$\n\\frac{1}{2}\n$$\n']);checks+=5;
    // Not pinned yet: it says so, and no box is read.
    ocrState={installed:false,runtime_missing:['onnxruntime'],pinned:false,size:384};bar.children.find(x=>x.dataset.ptMode==='select').onclick();bar.children.find(x=>x.dataset.ptMode==='ocr').onclick();await flush();
    assert.match(ocrPanel.children[0].textContent,/not available in this version yet/);svg.fire('pointerdown',{button:0,clientX:1,clientY:1,preventDefault(){}});svg.fire('pointerup',{});await flush();assert.equal(ocrSent.length,1);checks+=2;
    tools.cleanup();
    // In a separate window (native child) there is no drawing or solution; a compiled document has no solution.
    context.nativeChild=true;const p2=new Element('div');p2.ownerDocument=doc;
    const t2=context.ptMount(p2,{id:'w',page:1,ref:{doc:'doc-'+'2'.repeat(32),pdf:'x'}},{stage:new Element('div'),image:new Element('img'),status:new Element('p'),goto(){},pages:()=>1});
    assert.equal(t2.element.children.find(x=>x.dataset.pt==='solution').hidden,true);assert.equal(t2.element.children.find(x=>x.dataset.ptMode==='pen').hidden,true);checks+=2;
    console.log(`PDF tools: ${checks} checks passed`);
})().catch(e=>{console.error(e);process.exit(1);});
