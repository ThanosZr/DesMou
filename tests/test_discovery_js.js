'use strict';
const assert=require('node:assert/strict'),{search,resolve}=require('../web/discovery.js');
const snapshot={snapshot:'synthetic-revision',courses:[{id:'one',title:'Ηλεκτρονικά Ισχύος',titles:['Power Electronics','Ηλεκτρονικά Ισχύος'],semesters:[7]},{id:'two',title:'Ηλεκτρονικά Ισχύος',titles:['Ηλεκτρονικά Ισχύος'],semesters:[8]}],exams:[{observation_id:'exam-one',course_id:'one',year:2026,raw_period:'Winter',period:'winter',date:'2026-01-20'}],private_records:[{title:'not-searchable'}]};
assert.equal(search(snapshot,'ηλεκτρονικα ισχυος','el','course').length,2);
assert.equal(search(snapshot,'power electronics','en','course')[0].id,'one');
const exam=search(snapshot,'Power 2026','en','exam')[0];assert.equal(exam.id,'exam-one');
assert.deepEqual(resolve(snapshot,exam),{kind:'course',ref:'one',year:'2026',period:'winter'});
assert.equal(resolve({...snapshot,snapshot:'changed'},exam),null);
assert.equal(resolve(snapshot,{kind:'course',id:'not-found',revision:snapshot.snapshot}),null);
assert.equal(resolve(snapshot,{kind:'external',id:'https://invalid.example',revision:snapshot.snapshot}),null);
assert.equal(search(snapshot,'not-searchable').length,0);
assert.deepEqual(resolve(null,search(null,'git')[0]),{kind:'help',section:'git'});
assert.equal(search(null,'power').length,0);
const artifacts=[
    {artifact_id:'artifact-one',course_id:'one',path:'synthetic/Power_Electronics.pdf',blob:'a'.repeat(40),year:2026,raw_period:'Winter',period:'winter',source:{kind:'mplas'}},
    {artifact_id:'artifact-two',course_id:'two',path:'synthetic/Power_Electronics.pdf',blob:'a'.repeat(40),year:2026,raw_period:'Winter',period:'winter'},
    {artifact_id:'artifact-three',course_id:'one',path:'synthetic/notes.txt',blob:'b'.repeat(40),year:2026,period:'winter'},
    {artifact_id:'orphan',course_id:'unknown',path:'orphan.pdf',blob:'c'.repeat(40)}];
const withArtifacts={...snapshot,artifacts};
const results=search(withArtifacts,'power electronics.pdf','en','artifact');
assert.equal(results.length,2);
const artifact=results.find(r=>r.id==='artifact-one');
assert.equal(artifact.source,'mplas');
assert.equal(artifact.match,'exact');
assert.deepEqual(resolve(withArtifacts,artifact),{kind:'document',ref:{snapshot:snapshot.snapshot,path:artifacts[0].path,blob:artifacts[0].blob}});
assert.equal(resolve({...withArtifacts,snapshot:'new-revision'},artifact),null);
assert.equal(resolve({...withArtifacts,artifacts:artifacts.slice(1)},artifact),null);
assert.equal(search({...withArtifacts,artifacts:artifacts.slice(1)},'power electronics.pdf','en','artifact').length,1);
assert.equal(search(withArtifacts,'orphan','en','artifact').length,0);
assert.deepEqual(resolve(withArtifacts,search(withArtifacts,'notes.txt','en','artifact')[0]),{kind:'course',ref:'one',year:'2026',period:'winter',artifact:'artifact-three'});
assert.deepEqual(resolve(null,search(null,'forum','en','guide')[0]),{kind:'help',section:'forum'});
const large={...snapshot,courses:Array.from({length:200},(_,i)=>({id:'c'+i,title:'Synthetic course '+i,titles:['Synthetic course '+i],semesters:[7]})),exams:Array.from({length:5000},(_,i)=>({observation_id:'o'+i,course_id:'c'+(i%200),year:2026,raw_period:'Winter',period:'winter',date:'2026-01-20'}))};
const mixed={...large,artifacts:[{artifact_id:'file',course_id:'c0',path:'synthetic/course.pdf',blob:'a'.repeat(40),year:2026,period:'winter'}]};
assert.equal(search(mixed,'synthetic','en','all').length,60);
assert.ok(search(mixed,'synthetic','en','all').some(r=>r.id==='file'));
const start=performance.now();search(large,'synthetic 2026','en','exam');const cold_ms=performance.now()-start;
const samples=[];for(let i=0;i<25;i++){const start=performance.now(),rows=search(large,'synthetic 2026','en','exam');assert.equal(rows.length,60);samples.push(performance.now()-start);}samples.sort((a,b)=>a-b);
// T007 slice 6 (D131): the person's organization changes the files of the same snapshot object in
// place; the index follows `organized` and still finds a renamed file by its repository name.
{
    const live={...snapshot,artifacts:artifacts.map(a=>({...a}))};
    assert.equal(search(live,'mine renamed','en','artifact').length,0);
    live.artifacts[0]={...live.artifacts[0],org:{name:'Mine renamed.pdf',changed:['name']}};
    assert.equal(search(live,'mine renamed','en','artifact').length,0,'cached until the organization stamp changes');
    live.organized=1;
    assert.deepEqual(search(live,'mine renamed','en','artifact').map(r=>[r.id,r.title]),[['artifact-one','Mine renamed.pdf']]);
    assert.ok(search(live,'power_electronics','en','artifact').some(r=>r.id==='artifact-one'),'the repository name still finds it');
}
console.log(JSON.stringify({discovery_contract:'passed',synthetic_courses:200,synthetic_exams:5000,cold_ms,samples:samples.length,p50_ms:samples[12],p95_ms:samples[23],max_ms:samples.at(-1)}));
