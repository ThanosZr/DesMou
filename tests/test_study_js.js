'use strict';
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const context=vm.createContext({});
vm.runInContext(fs.readFileSync('web/markdown.js','utf8')+`\nconst lang='el';const wfNorm=t=>String(t).normalize('NFD').replace(/[̀-ͯ]/g,'').toLowerCase();\n`+fs.readFileSync('web/study.js','utf8'),context);
const parse=text=>JSON.parse(vm.runInContext('JSON.stringify(studySections('+JSON.stringify(text)+'))',context));
const normal=parse('# Πρόβλημα 2\n\n## Εκφώνηση\nΠόση είναι η ενέργεια;\n\n## Λύση\n### Βήμα 1\nΤετράγωνο.\n### Βήμα 2\nΆθροισμα.');
assert.equal(normal.title,'Πρόβλημα 2');assert.equal(normal.statement.length,1);
assert.deepEqual(normal.steps.map(s=>[s.title,s.line]),[['Βήμα 1',7],['Βήμα 2',9]]);
const fence=parse('# Example\n## Statement\nQuestion\n## Solution\n```md\n## Statement\n### Step 2\n```\n### Step 1\nAnswer');
assert.equal(fence.statement.length,1);assert.equal(fence.steps.length,2);assert.equal(fence.steps[0].blocks[0].t,'code');
const old=parse('# Legacy solution\n\n$E=4/3$\n\nA complete answer.');
assert.equal(old.statement.length,0);assert.equal(old.steps.length,1);assert.equal(old.steps[0].line,3);
const ordered=parse('# Answer\n\n1. Square\n2. Add\n3. Check units');
assert.deepEqual(ordered.steps.map(s=>s.line),[3,4,5]);
const statement=parse('# Question\n## Statement\nNo solution is published.');assert.equal(statement.steps.length,0);
assert.deepEqual(parse('# Q\r\n## Εκφώνηση\r\nQ\r\n## Λύση\r\n### Βήμα 1\r\nA').steps.map(s=>s.line),[5]);
console.log('study: statement, legacy, exact source lines and code-fence boundaries passed');

// Keep an older query or one that completed after Escape from repopulating Documents.
async function studySearchRace(){
    const requests=[],notes=[];
    const search=vm.createContext({clearTimeout,setTimeout,docsPanels:[],
        api:(path,body)=>new Promise((resolve,reject)=>requests.push({path,body,resolve,reject})),
        wfApi:(path,body)=>new Promise((resolve,reject)=>notes.push({path,body,resolve,reject}))});
    const docs=fs.readFileSync('web/docs.js','utf8');
    vm.runInContext('const docsFind={q:"",result:null,timer:0,seq:0};'+
        docs.slice(docs.indexOf('function docsFindChange('),docs.indexOf('function docsFindDraw(')),search);
    const start=q=>search.docsFindChange(q,false),result=()=>vm.runInContext('docsFind.result',search);
    const first=start('alpha'),second=start('beta');
    assert.equal(requests[0].path,'/api/search');
    assert.equal(JSON.stringify(requests[0].body.scopes),'["private"]');
    assert.equal(notes[1].path,'/api/workflow/study/search');
    assert.equal(notes[1].body.query,'beta');
    notes[1].resolve({items:[1],next:19});await new Promise(setImmediate);
    assert.equal(result().notesFirst,true);
    assert.equal(result().notes.next,19);assert.equal(result().documents,null);
    requests[1].resolve({results:[]});await second;
    notes[0].resolve({items:[],next:null});requests[0].resolve({results:[]});await first;
    assert.equal(result().q,'beta');assert.equal(result().notes.next,19);assert.equal(result().notesFirst,true);
    const cancelled=start('late');start('');
    notes[2].resolve({items:[]});requests[2].resolve({results:[]});await cancelled;
    assert.equal(result(),null);
    const partial=start('gamma');
    notes[3].reject(Error('offline'));requests[3].resolve({results:[1]});await partial;
    assert.equal(result().notes.error,'notesFail');assert.equal(result().documents.results.length,1);
    const longer=start('a'.repeat(161));requests[4].resolve({results:[]});await longer;
    assert.equal(notes.length,4);assert.equal(result().notes.error,'notesLimit');
    const slow=start('delta');
    requests[5].resolve({results:[1]});await new Promise(setImmediate);
    assert.equal(result().documents.results.length,1);assert.equal(result().notes,null);
    assert.equal(result().notesFirst,false);
    start('');notes[4].resolve({items:[1]});await slow;assert.equal(result(),null);
    const busy=start('epsilon');requests[6].reject({status:429});notes[5].resolve({items:[2]});await busy;
    assert.equal(result().documents.error,'busy');assert.equal(result().notes.items[0],2);
    console.log('study: private mixed search, cursor, stale responses, Escape and partial errors passed');
}
studySearchRace().catch(error=>{console.error(error);process.exitCode=1;});

// Navigating the recovery list reads only metadata, including across sparse groups.
async function draftGroups(){
    const calls=[];
    let active=true;
    context.wfApi=async(path,{before})=>{
        assert.equal(path,'/api/workflow/study/drafts');
        calls.push(before);
        return {items:before===10?[{id:'one'}]:[],next:before===1?null:(before??20)-1};
    };
    const load=(before,skip=true)=>context.studyDraftGroup(before,skip,()=>active);
    const first=await load(null);
    assert.equal(first.page.items.length,0);
    assert.equal(first.page.next,12);
    assert.equal(calls.length,8);
    const second=await load(first.page.next);
    assert.equal(second.before,10);
    assert.equal(second.page.items.length,1);
    assert.equal(calls.length,11);
    assert.equal((await load(12,false)).before,12);
    assert.equal((await load(2)).page.next,null);
    active=false;
    assert.equal(await load(null),null);
    assert.equal(calls.length,15);
    console.log('study: bounded draft navigation, back, end and cancellation passed');
}
draftGroups().catch(error=>{console.error(error);process.exitCode=1;});

const positions=context.studyPositions();
assert.equal(positions.request(-1),null);
for(let n=1;n<=20;n++)positions.displayed(n+':90');
for(let n=19;n>=4;n--){
    assert.deepEqual([...positions.request(-1)],[n,90]);
    positions.displayed(n+':90');
}
assert(!positions.can(-1)&&positions.can(1));
assert.deepEqual([...positions.request(1)],[5,90]);
assert(!positions.can(-1)); // no image yet
positions.displayed('5:90');
assert(positions.can(-1)&&positions.can(1));
positions.request(1);
positions.displayed('5:115'); // superseded by a zoom
assert(!positions.can(1));
assert.deepEqual([...positions.request(-1)],[5,90]);
positions.displayed('5:90');
positions.displayed('5:90');
assert.deepEqual([...positions.request(1)],[5,115]);
console.log('Study PDF: bounded Back and Forward, duplicate, superseded and pending renders passed.');

async function studyOriginalBytes(){
    const crypto=require('node:crypto');
    Object.assign(context,{crypto:crypto.webcrypto,TextEncoder,TextDecoder,Uint8Array});
    async function read(data,sha){
        const bytes=Buffer.from(data);
        const blob=crypto.createHash('sha1').update('blob '+bytes.length+'\0').update(bytes).digest('hex');
        const file={size:bytes.length,arrayBuffer:async()=>Uint8Array.from(bytes).buffer};
        return context.studyLocalSource(file,sha||blob);
    }
    const original='\ufeff# Πρόβλημα\r\nΠρώτο βήμα\r\n';
    assert.equal(await read(original),original.slice(1));
    assert.equal((await read('X'.repeat(1048576))).length,1048576);
    await assert.rejects(read('X'.repeat(1048577)),/sourceSize/);
    await assert.rejects(read(''),/sourceSize/);
    await assert.rejects(read('same name','a'.repeat(40)),/sourceMismatch/);
    for(const bad of ['\ufeff \r\n','a\0b',Buffer.from([0xff,0xff])])
        await assert.rejects(read(bad),/sourceInvalid/);
    console.log('Local study: exact Git bytes, BOM, CRLF, UTF-8 and size boundaries passed.');
}
studyOriginalBytes().catch(error=>{console.error(error);process.exitCode=1;});

async function studyPdfMatch(){
    const crypto=require('node:crypto');
    const pdf=Buffer.from('%PDF-1.4\n');
    const file=bytes=>({size:bytes.length,arrayBuffer:async()=>Uint8Array.from(bytes).buffer});
    const max=Buffer.alloc(10*1024*1024);pdf.copy(max);
    const match=await context.studyPdfBytes(file(max));
    assert.equal(match.digest,crypto.createHash('sha256').update(max).digest('hex'));
    await assert.rejects(context.studyPdfBytes({size:max.length+1}),/pdfSize/);
    await assert.rejects(context.studyPdfBytes(file(Buffer.alloc(0))),/pdfSize/);
    await assert.rejects(context.studyPdfBytes(file(Buffer.from('not pdf'))),/pdfSize/);
    await assert.rejects(context.studyPdfBytes({...file(pdf),size:41}),/pdfSize/);
    console.log('Study statement: exact SHA-256, header and 10 MiB boundary passed.');
}
studyPdfMatch().catch(error=>{console.error(error);process.exitCode=1;});

async function studyImageMatch(){
    const crypto=require('node:crypto');
    const file=bytes=>({size:bytes.length,name:'same.png',type:'text/plain',arrayBuffer:async()=>Uint8Array.from(bytes).buffer});
    const git=b=>crypto.createHash('sha1').update('blob '+b.length+'\0').update(b).digest('hex');
    const png=Buffer.from('89504e470d0a1a0a','hex'),jpeg=Buffer.from('ffd8ff','hex');
    const pins=new Set([git(png),git(jpeg)]);
    assert.equal((await context.studyImageBytes(file(png),pins)).type,'image/png');
    assert.equal((await context.studyImageBytes(file(jpeg),pins)).type,'image/jpeg');
    const svg=Buffer.from('<svg/>');
    await assert.rejects(context.studyImageBytes(file(svg),new Set([git(svg)])),/imageMismatch/);
    await assert.rejects(context.studyImageBytes(file(Buffer.concat([png,Buffer.from('x')])),pins),/imageMismatch/);
    await assert.rejects(context.studyImageBytes({...file(png),size:7},pins),/imageMismatch/);
    await assert.rejects(context.studyImageBytes({size:0},pins),/imageLimit/);
    const max=Buffer.alloc(10*1024*1024);png.copy(max);
    assert.equal((await context.studyImageBytes(file(max),new Set([git(max)]))).sha,git(max));
    await assert.rejects(context.studyImageBytes({size:max.length+1},pins),/imageLimit/);
    console.log('Study images: Git identity, PNG/JPEG signatures and 10 MiB boundary passed.');
}
studyImageMatch().catch(error=>{console.error(error);process.exitCode=1;});

async function studyStatementChoices(){
    const crypto=require('node:crypto'),id='study-'+'a'.repeat(64);
    const q='figures/q.png',s='figures/a.png',a='a'.repeat(40),b='b'.repeat(40);
    const slot=path=>crypto.createHash('sha256').update(id+'\0'+path).digest('hex');
    const variant={fingerprint:'f'.repeat(64),exists:true};
    async function check(paths,figures,matched,options={}){
        const imageEvidence={valid:true,complete:true,slots:[slot(q),slot(s)],...options};
        const choice=await context.studyImageDecision({study:{id},figures,studyFigures:matched,
            imageEvidence,variant},new Set(paths));
        return choice&&JSON.parse(JSON.stringify(choice));
    }
    const changed={imageComparison:'different',variant},unknown={imageComparison:'unknown',variant};
    // Solution only, unused addition, removed answer, no statement, or a label missing in both.
    assert.equal(await check([q],{[q]:a,[s]:b},{[q]:a}),null);
    assert.equal(await check([q],{[q]:a,'figures/unused.png':b},{[q]:a}),null);
    assert.equal(await check([q],{[q]:a},{[q]:a}),null);
    assert.equal(await check([],{[s]:b},{}),null);
    assert.equal(await check(['figures/Missing.png'],{[s]:b},{}),null);
    assert.deepEqual(await check([q,q],{[q]:b},{}),changed);
    assert.deepEqual(await check([q],{[q]:b},{},{slots:[]}),unknown);
    assert.deepEqual(await check([q],{[q]:b},{},{slots:[slot(s)]}),unknown);
    assert.deepEqual(await check([q],{[s]:a},{[s]:a}),{...changed,variant:null});
    assert.deepEqual(await check([q,s],{[q]:b},{}),{...changed,variant:null});
    assert.deepEqual(await check([q],{[s]:a},{},{complete:false}),{omitted:true});
    assert.deepEqual(await check([q],{[q]:b},{},{complete:false}),{...changed,variant:null});
    assert.deepEqual(await check([q],{[q]:b},{},{valid:false}),{...unknown,variant:null});
    assert.deepEqual(await check(Array.from({length:61},(_,i)=>'figures/'+i+'.png'),{},{}),{...unknown,variant:null});
    console.log('Study statement: exact slots, unrelated images, partial submissions, legacy and limits passed.');
}
studyStatementChoices().catch(error=>{console.error(error);process.exitCode=1;});

async function studyMatchScope(){
    const crypto=require('node:crypto'),id='study-'+'b'.repeat(64),fingerprint='a'.repeat(64);
    const q='figures/Question.png',q2='figures/second.png',a='figures/answer.png';
    const slot=name=>crypto.createHash('sha256').update(id+'\0'+name).digest('hex');
    const ctx=vm.createContext({crypto:crypto.webcrypto,TextEncoder});
    vm.runInContext(fs.readFileSync('web/study.js','utf8'),ctx);
    let response,request,fail;
    ctx.studySections=()=>({statement:[]});
    ctx.studyStatementTargets=()=>new Set([q,q2,q]);
    ctx.studyImageChoice=(_,ref)=>{response=ref;};
    ctx.wfApi=async(route,payload)=>{
        if(route.endsWith('/open'))return source;
        assert.equal(route,'/api/workflow/study/matches');
        request=JSON.parse(JSON.stringify(payload));
        if(fail)throw Object.assign(Error('stale'),{status:409});
        return {items:[],next:null};
    };
    const source={format:'markdown',imagesChanged:true,study:{id,revision:'r'},
        figures:{[q]:'1',[q2]:'2',[a]:'3'},studyFigures:{[q2]:'2'},
        variant:{fingerprint,exists:true},imageEvidence:{complete:true,valid:true,slots:[slot(q),slot(q2)]}};
    await ctx.studyOpen(null,{},null);
    assert.deepEqual(request,{id,expected:'r',fingerprint,slots:[slot(q),slot(q2)],before:null});
    assert.equal(response.matches.next,null);
    request=null;
    await ctx.studyOpen(null,{},null,{},7);
    assert.equal(request,null);
    assert.equal(response.variant,null);
    source.imageEvidence.complete=false;
    await ctx.studyOpen(null,{},null);
    assert.equal(request,null);
    source.imageEvidence.complete=true;
    delete source.figures[q2];
    await ctx.studyOpen(null,{},null);
    assert.equal(request,null);
    source.figures[q2]='2';fail=true;
    await ctx.studyOpen(null,{},null);
    assert.equal(response.variant.fingerprint,fingerprint);
    assert.equal(response.query.expected,'r');
    assert.equal(response.lookupError,'listChanged');
    console.log('Study matches: statement slots only, PR and partial exclusions, stale listing passed.');
}
studyMatchScope().catch(error=>{console.error(error);process.exitCode=1;});
