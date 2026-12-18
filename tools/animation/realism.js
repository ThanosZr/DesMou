// Regression tests for the joint model used in the film. No external files.
'use strict';
const assert=require('node:assert/strict');
const {humanMotion}=require('./human.js');
function check(){
 const b=humanMotion(),{abs,hypot,sqrt,min,max,acos,PI}=Math;
 const dist=(a,c)=>hypot(a[0]-c[0],a[1]-c[1]);
 const flex=(a,c,d)=>180-acos((a*a+c*c-d*d)/(2*a*c))*180/PI;
 const stats={poses:0,stanceSamples:0,contactError:0,groundError:0,lengthError:0,
              bindingError:0,kneeMin:180,kneeMax:0,clearance:0,cadence:120/b.period,
              stride:b.stride,period:b.period,verticalExcursion:0,cycleMismatch:0};
 let lo=Infinity,hi=-Infinity;
 function validate(a,c,len){
  stats.lengthError=max(stats.lengthError,abs(dist(a,c)-len));
  let u=[7,-34],v=[-2,124];
  let [x,y,ox,oy,r,k]=b.attach(a,c,u,v);
  let e=b.add([x,y],b.rot([(v[0]-ox)*k,(v[1]-oy)*k],r));
  stats.bindingError=max(stats.bindingError,dist(e,c))
 }
 for(let rate of [60,240]){
  for(let n=0;n<rate*5;n++){
   const t=n/rate+.18,p=b.pose(t),q=b.pose(t+b.period);
   lo=min(lo,p.root[1]);hi=max(hi,p.root[1]);stats.poses++;
   stats.cycleMismatch=max(stats.cycleMismatch,dist(p.root,b.add(q.root,[b.stride,0])));
   for(let i=0;i<2;i++){
    let f=p.legs[i],arm=p.arms[i],offset=i?0:.5;
    for(let k of ['hip','knee','ankle','heel','toe'])stats.cycleMismatch=max(stats.cycleMismatch,dist(f[k],q.legs[i][k]));
    validate(f.hip,f.knee,b.upper);validate(f.knee,f.ankle,b.lower);
    validate(arm.shoulder,arm.elbow,154);validate(arm.elbow,arm.wrist,133);
    let angle=flex(b.upper,b.lower,dist(f.hip,f.ankle));
    stats.kneeMin=min(angle,stats.kneeMin);stats.kneeMax=max(angle,stats.kneeMax);
    const y=max(f.heel[1],f.toe[1]);
    stats.groundError=max(stats.groundError,abs(y-b.floor+f.lift));
    stats.clearance=max(stats.clearance,b.floor-y);
    assert(y<=b.floor+1e-8);
    if(f.h<=.58){
     let axis=f.angle<0?f.toe[0]+86:f.heel[0]-32;
     let anchor=b.stride*(offset-.29-Math.floor(t/b.period+offset));
     stats.contactError=max(stats.contactError,abs(axis+p.root[0]-anchor));
     stats.stanceSamples++;
     assert(abs(y-b.floor)<1e-8)
    }
   }
  }
 }
 stats.verticalExcursion=hi-lo;
 for(let k of ['lengthError','bindingError','contactError','groundError','cycleMismatch'])assert(stats[k]<1e-7,k);
 assert(stats.clearance>67.9&&stats.clearance<=68.01);
 assert(stats.kneeMin>0&&stats.kneeMax<95);
 assert(stats.cadence>105&&stats.cadence<125);
 assert(stats.stanceSamples>1600);
 assert.throws(()=>b.joint([0,0],[4,0],1,1),RangeError);
 assert.throws(()=>b.joint([0,0],[1,0],4,1),RangeError);
 assert.throws(()=>b.attach([0,0],[1,0],[0,0],[0,0]),RangeError);
 assert.throws(()=>b.pose(NaN),RangeError);
 assert.throws(()=>humanMotion({period:0}));
 return stats;
}
if(require.main===module)console.log(JSON.stringify(check(),null,2));
module.exports={check};
