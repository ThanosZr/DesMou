'use strict';
const test=require('node:test');
const assert=require('node:assert/strict');
const {createAnimation}=require('./engine');
const {synthesize}=require('./sound');

test('foot is fixed during support, through repeated gait cycles',()=>{
 const {foot,strideLength}=createAnimation({getContext:()=>({})});
 for(const side of [-1,1]){
  for(let n=0;n<4;n++){
   const start=n+(side===1?.5:0);
   const anchor=foot(start,side)[0]+strideLength*start;
   for(let i=0;i<=120;i++){
    const phase=start+i/240;
    const [x,y,turn]=foot(phase,side);
    assert.ok(Math.abs(x+phase*strideLength-anchor)<1e-8);
    assert.equal(y,-12);
    assert.ok(Math.abs(turn)<1e-8);
   }
   assert.ok(foot(start+.75,side)[1]<-40);
  }
 }
});

test('scene and clipped page transforms are balanced on error',()=>{
 let depth=0;
 const ctx={save(){depth++},restore(){depth--},setTransform(){},
  clearRect(){},beginPath(){},rect(){},clip(){}};
 const stage=createAnimation({width:1920,height:1080,getContext:()=>ctx});
 assert.throws(()=>stage.render(-1,()=>{}),RangeError);
 assert.throws(()=>stage.render(1,(t,s)=>s.splitPages(.3,()=>{throw Error('draw')})),/draw/);
 assert.equal(depth,0);
});

test('stereo output is deterministic and bounded, including silence',()=>{
 const score=({note,wind})=>{note(.01,67);wind(.02,.1,.25)};
 const a=synthesize(.15,score), b=synthesize(.15,score);
 assert.deepEqual(a,b);
 for(const channel of a){
  assert.equal(channel.length,7200);
  assert.ok(channel.some(v=>Math.abs(v)>.2));
  assert.ok(channel.every(v=>Math.abs(v)<=.84));
 }
 assert.ok(synthesize(.1,()=>{}).every(ch=>ch.every(v=>v===0)));
});
