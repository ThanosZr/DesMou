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
const docListeners={};
const doc={createElement:(tag)=>tag==='canvas'?{getContext:()=>canvas2d}:new Element(tag),createElementNS:(ns,tag)=>new Element(tag),createTextNode:(t)=>t,getSelection:()=>'',
    addEventListener:(k,f)=>{(docListeners[k]??=[]).push(f);},removeEventListener:(k,f)=>{docListeners[k]=(docListeners[k]||[]).filter(x=>x!==f);},fire:(k,e)=>{for(const f of [...(docListeners[k]||[])])f(e);}};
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
const moved=[],statements=[],uploads=[],PICTURE_SHA='e'.repeat(64);
const fetchStub=async(path,options)=>{
    if(path==='/api/ink/image'){uploads.push(options.body);return {ok:true,status:200,json:async()=>({sha256:PICTURE_SHA,mime:'image/png',width:400,height:300})};}
    throw new Error('unexpected fetch '+path);
};
const context={lang:'en',api,TextEncoder,fetch:fetchStub,session:'s',URL:{createObjectURL:()=>'blob:x',revokeObjectURL(){}},fvPost:async()=>({ok:true,blob:async()=>({size:1})}),crypto:require('node:crypto').webcrypto,console,setTimeout,clearTimeout,document:doc,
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
    const [pics,hits,layer,svg,notes]=stage.children;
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
    // Pictures (D397): chosen, placed in the middle with their own proportions, moved, resized, deleted, put back by Undo.
    bar.children.find(x=>x.dataset.ptMode==='select').onclick();
    assert.equal(byKey('imageChoose').hidden,true,'the chooser is for the picture mode');
    bar.children.find(x=>x.dataset.ptMode==='image').onclick();assert.equal(stage.dataset.ptMode,'image');assert.equal(byKey('imageChoose').hidden,false);checks+=3;
    const chooser=byKey('imageFile'),before=ink.items.length;
    chooser.files=[{type:'image/webp',size:100}];chooser.onchange();await flush();
    assert.match(status.textContent,/Only PNG or JPEG/);assert.equal(ink.items.length,before,'a WebP is refused');assert.equal(uploads.length,0);
    chooser.files=[{type:'image/png',size:9*1024*1024}];chooser.onchange();await flush();assert.equal(ink.items.length,before,'over 8 MB is refused');checks+=3;
    chooser.files=[{type:'image/png',size:100}];chooser.onchange();await flush();
    const picture=ink.items.find(i=>i.kind==='image');
    assert.ok(picture,'the picture is an item of the record');assert.equal(picture.file,PICTURE_SHA);assert.equal(picture.color,'black');assert.equal(picture.width,5);assert.equal(picture.text,'');
    assert.deepEqual(plain(picture.points),[3000,3929,7000,6072],'4000 wide, 400:300 on a 1000×1400 page, centred');assert.equal(uploads.length,1);checks+=6;
    const shown=()=>pics.children.find(c=>c.dataset.ptItem===picture.id);
    assert.ok(shown().children.some(c=>c.dataset?.ptHandle==='se'),'a new picture is selected, with its corners');assert.equal(shown().style.left,'30%');checks++;
    // Moving the panel out of its document during a grab releases all three
    // pointer listeners. No movement means no edit.
    const originalRevision=ink.revision;
    shown().fire('pointerdown',{button:0,clientX:500,clientY:700,target:{dataset:{}},preventDefault(){},stopPropagation(){}});
    assert.equal(docListeners.pointermove.length,1);
    panel.ownerDocument=new Element('document');panel.onDocumentChange();
    for(const k of ['pointermove','pointerup','pointercancel'])assert.equal(docListeners[k].length,0);
    panel.ownerDocument=doc;panel.onDocumentChange();
    assert.equal(ink.revision,originalRevision);checks+=5;
    // Move: the box keeps its size and stays inside the page.
    shown().fire('pointerdown',{button:0,clientX:500,clientY:700,target:{dataset:{}},preventDefault(){},stopPropagation(){}});
    doc.fire('pointermove',{clientX:600,clientY:700});assert.equal(shown().style.left,'40%','live while dragging');doc.fire('pointerup',{});await flush();
    assert.deepEqual(plain(ink.items.find(i=>i.id===picture.id).points),[4000,3929,8000,6072]);
    shown().fire('pointerdown',{button:0,clientX:500,clientY:700,target:{dataset:{}},preventDefault(){},stopPropagation(){}});
    doc.fire('pointermove',{clientX:5000,clientY:-5000});doc.fire('pointerup',{});await flush();
    assert.deepEqual(plain(ink.items.find(i=>i.id===picture.id).points),[6000,0,10000,2143],'never outside the page');checks+=3;
    // Resize by a corner: the opposite corner stays, the proportions stay.
    shown().fire('pointerdown',{button:0,clientX:500,clientY:700,target:{dataset:{}},preventDefault(){},stopPropagation(){}});doc.fire('pointermove',{clientX:100,clientY:0});doc.fire('pointerup',{});await flush();
    const handle=shown().children.find(c=>c.dataset?.ptHandle==='sw');
    shown().fire('pointerdown',{button:0,clientX:600,clientY:300,target:handle,preventDefault(){},stopPropagation(){}});
    doc.fire('pointermove',{clientX:100,clientY:300});doc.fire('pointerup',{});await flush();
    const grown=ink.items.find(i=>i.id===picture.id).points;
    assert.equal(grown[2]-grown[0],5000,'the corner followed the pointer');assert.deepEqual([grown[1],grown[2]],[0,6000],'the opposite corner stayed');assert.equal(Math.round((grown[3]-grown[1])*4000/ (grown[2]-grown[0])),2143,'the proportions are kept');checks+=3;
    // A pointer that did not move changes nothing; the Delete key removes the selected picture, Undo brings it back (and puts a released file back).
    const revision=ink.revision;shown().fire('pointerdown',{button:0,clientX:300,clientY:300,target:{dataset:{}},preventDefault(){},stopPropagation(){}});doc.fire('pointerup',{});await flush();assert.equal(ink.revision,revision);checks++;
    panel.fire('keydown',{key:'Delete',target:{tagName:'DIV'},preventDefault(){}});await flush();
    assert.ok(!ink.items.some(i=>i.kind==='image'),'deleted');checks++;
    byKey('undo').onclick();await flush();assert.ok(ink.items.some(i=>i.kind==='image'&&i.id===picture.id),'Undo brings it back');
    assert.equal(uploads.length,2,'its file was put back before the write that names it again');checks+=2;
    // The eraser takes a picture by its box when no stroke is near; the Delete key is for the shown page only.
    assert.equal(context.ptPictureAt(plain(ink.items.filter(i=>i.page===1)),[ink.items.find(i=>i.kind==='image').points[0]+10,ink.items.find(i=>i.kind==='image').points[1]+10]),picture.id);
    assert.equal(context.ptPictureAt(plain(ink.items),[1,9999]),null);checks+=2;
    bar.children.find(x=>x.dataset.ptMode==='select').onclick();assert.ok(!shown()?.children.some(c=>c.dataset?.ptHandle),'leaving the picture mode deselects');checks++;
    assert.ok(context.ptNearest([picture],[picture.points[0],picture.points[1]],{w:1000,h:1400})===null,'a picture is not a stroke');checks++;
    // Export (D397): the writer's bytes are a PDF whose offsets are right, whose pages have the sizes and pictures given; the paint order is
    // pictures, strokes, text; text is wrapped at 60% of the page.
    const jpegs=[Uint8Array.from([0xff,0xd8,1,2,3,0xff,0xd9]),Uint8Array.from([0xff,0xd8,9,8,0xff,0xd9])];
    const bytes=Buffer.from(context.ptPdfBuild([{jpeg:jpegs[0],width:20,height:30,wpt:595.28,hpt:841.89},{jpeg:jpegs[1],width:40,height:10,wpt:300,hpt:75}],'Θέμα 1'));
    const asText=bytes.toString('latin1');
    assert.ok(asText.startsWith('%PDF-1.4\n')&&asText.endsWith('%%EOF\n'));assert.match(asText,/\/Count 2 /);assert.match(asText,/\/MediaBox \[0 0 595\.28 841\.89\]/);assert.match(asText,/\/MediaBox \[0 0 300 75\]/);
    assert.match(asText,/\/Title <FEFF039803AD03BC03B100200031>/);checks+=5;
    const startxref=Number(/startxref\n(\d+)\n/.exec(asText)[1]);assert.equal(asText.slice(startxref,startxref+5),'xref\n');
    const size=Number(/\/Size (\d+)/.exec(asText)[1]),table=asText.slice(startxref).split('\n').slice(3,3+size-1);
    assert.equal(size,3+3*2+1);assert.equal(table.length,size-1);
    table.forEach((line,i)=>{assert.equal(line.length,19);assert.equal(line.slice(11),'00000 n ');const at=Number(line.slice(0,10));assert.equal(asText.slice(at,at+((i+1)+' 0 obj').length),(i+1)+' 0 obj','offset of object '+(i+1));});checks+=4;
    for(const j of jpegs)assert.ok(bytes.indexOf(Buffer.from(j))>0,'the JPEG bytes are in the file, whole');checks++;
    assert.ok(/\/Length 7 >>\nstream\n\xff\xd8\x01\x02\x03\xff\xd9\nendstream/.test(asText),'stream length is the JPEG’s');checks++;
    const log=[],c2={save(){log.push('save');},restore(){log.push('restore');},beginPath(){},moveTo(x,y){log.push('M'+x+','+y);},lineTo(x,y){log.push('L'+x+','+y);},stroke(){log.push('stroke '+this.globalAlpha+' '+this.strokeStyle+' '+this.lineWidth+' '+this.lineCap);},
        drawImage(d,...a){log.push('image '+d+' '+a.join(','));},fillText(x,px,py){log.push('text '+x+' '+px+','+Math.round(py));},measureText:x=>({width:x.length*60}),set font(v){this._font=v;},get font(){return this._font;}};
    context.ptPaint(c2,1000,1400,plain([{id:'1',page:1,kind:'text',color:'blue',width:200,points:[100,100],text:'aaa bbb ccc ddd\nx',created:0},
        {id:'2',page:1,kind:'highlight',color:'yellow',width:180,points:[1000,1000,2000,1000],text:'',created:0},
        {id:'3',page:1,kind:'image',color:'black',width:5,points:[0,0,5000,5000],text:'',created:0,file:'f'.repeat(64)},
        {id:'4',page:1,kind:'pen',color:'red',width:25,points:[0,0,10000,10000],text:'',created:0}]),new Map([['f'.repeat(64),'PIC']]));
    assert.deepEqual(log.filter(x=>!/^(save|restore|M|L)/.test(x)).map(x=>x.split(' ')[0]),['image','stroke','stroke','text','text','text'],'pictures, strokes, then text');
    assert.equal(log[0],'image PIC 0,0,500,700');assert.ok(log.includes('stroke 0.38 #ffd60a 18 butt'),'the highlighter is translucent, 1.8% of the width');assert.ok(log.includes('stroke 1 #d62828 2.5 round'));
    assert.ok(log.includes('text aaa bbb 10,14')&&log.includes('text ccc ddd 10,38')&&log.includes('text x 10,62'),'wrapped at 60% of the page, lines 1.2 apart');checks+=4;
    assert.deepEqual(plain(context.ptWrap(x=>x.length,'one two three',9)),['one two','three']);assert.deepEqual(plain(context.ptWrap(x=>x.length,'a\n\nb',9)),['a','','b']);checks+=2;
    // A docked PDF may cross documents several times without being remounted.
    const aux=new Element('document');
    assert.equal(docListeners.keydown.length,1);
    panel.ownerDocument=aux;
    panel.onDocumentChange();panel.onDocumentChange();
    assert.equal(docListeners.keydown.length,0);
    assert.equal(aux.listeners.keydown.length,1);
    context.dockFocus=t.id;panel.isConnected=true;
    let handled=0;
    const shortcut={ctrlKey:true,key:'f',preventDefault(){handled++;}};
    doc.fire('keydown',shortcut);assert.equal(handled,0);
    aux.fire('keydown',shortcut);assert.equal(handled,1);
    panel.ownerDocument=doc;panel.onDocumentChange();
    assert.equal(aux.listeners.keydown.length,0);
    assert.equal(docListeners.keydown.length,1);
    panel.ownerDocument=aux; // disposal must still remove the actual subscription
    tools.cleanup();
    assert.equal(docListeners.keydown.length,0);
    assert.equal(panel.onDocumentChange,undefined);checks+=9;
    // In a separate window (native child) there is no drawing or solution; a compiled document has no solution.
    context.nativeChild=true;const p2=new Element('div');p2.ownerDocument=doc;
    const t2=context.ptMount(p2,{id:'w',page:1,ref:{doc:'doc-'+'2'.repeat(32),pdf:'x'}},{stage:new Element('div'),image:new Element('img'),status:new Element('p'),goto(){},pages:()=>1});
    assert.equal(t2.element.children.find(x=>x.dataset.pt==='solution').hidden,true);assert.equal(t2.element.children.find(x=>x.dataset.ptMode==='pen').hidden,true);checks+=2;
    console.log(`PDF tools: ${checks} checks passed`);
})().catch(e=>{console.error(e);process.exit(1);});
