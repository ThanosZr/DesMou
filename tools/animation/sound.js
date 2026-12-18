'use strict';
// Reproducible stereo audio. Compose with times in seconds and MIDI pitches.
function synthesize(seconds,score){
 if(!Number.isFinite(seconds)||seconds<=0||seconds>32)throw RangeError('Invalid duration');
 const {sin,cos,max,min,sqrt,abs}=Math, PI=Math.PI,tau=2*PI;
 const lerp=(a,b,u)=>a+(b-a)*u;
 const sr=48000,N=Math.round(seconds*sr),L=new Float32Array(N),R=new Float32Array(N);
 let seed=21771;
 function rand(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2147483648-1}
 const hz=n=>440*2**((n-69)/12);
 function mix(at,len,vol,pan,fn){
  const first=Math.round(sr*at),total=Math.min(N-first,Math.ceil(len*sr)),vl=vol*sqrt(1-pan),vr=vol*sqrt(1+pan);
  for(let i=0;i<total;i++){let s=fn(i/sr,i/(sr*len));L[first+i]+=s*vl;R[first+i]+=s*vr}
 }
 function note(at,n,vol=.09,d=.65,pan=.06,mode=0){
  let w=tau*hz(n);
  mix(at,d,vol,pan,(x,u)=>{
   let a=x*w,e=Math.exp(-5*u)*min(1,x/.006)*(1-u*u);
   if(mode===1)return (sin(a)+.31*sin(2*a+.13*sin(3*a))+.16*sin(a*3.001)+.09*sin(4*a))*e;
   if(mode===2)return (sin(a)+.16*sin(2*a)+.11*sin(1.005*a))*sin(PI*u)**1.5;
   if(mode===3)return (sin(a)+.45*sin(a*2.002)*Math.exp(-9*u)+.18*sin(a*4.11)*Math.exp(-16*u))*e;
   return (sin(a)+.24*sin(2.01*a)+.2*sin(3.96*a)*Math.exp(-9*u))*e
  })
 }
 function chord(at,notes,vol=.034,len=.55){notes.forEach((v,j)=>note(at+.014*j,v,vol,len,-.38+j*.19,1))}
 function wind(a,len,vol,cut=.15,pan=0){
  let l=0,h=0;mix(a,len,.73*vol,pan,(t,u)=>{l+=(rand()-l)*cut;h+=(l-h)*.025;return (l-h)*sin(PI*u)**1.6})
 }
 function boom(at,vol=.18,f=132,len=.18,pan=0){
  mix(at,len,vol,pan,(x,u)=>sin(tau*f*x*(.39+.72*Math.exp(-10*u)))*min(1,x*550)*Math.exp(-6*u));
  wind(at,.05,vol*.65,.39,pan)
 }
 function whistle(at,len,f1,f2,vol=.045,pan=0,wobble=0){
  let a=0;mix(at,len,vol,pan,(x,u)=>{a+=tau*lerp(f1,f2,u)*(1+wobble*sin(tau*x*13)*Math.exp(-3*u))/sr;return (sin(a)+.12*sin(2*a))*sin(PI*u)**.69})
 }
 function tune(at,beat,list,vol=.1){for(let [pos,n,d=1] of list)note(at+pos*beat,n,vol,.38+.31*d,.2,3)}

 score({hz,boom,wind,whistle,chord,note,tune});
 let peak=0;for(let i=0;i<N;i++){
  if(i>=5951){L[i]+=R[i-5951]*.104;R[i]+=L[i-4853]*.101}
  L[i]=Math.tanh(2.9*L[i]);R[i]=Math.tanh(2.9*R[i]);peak=max(peak,abs(L[i]),abs(R[i]))
 }
 for(let i=0;i<N;i++){let k=.83/Math.max(peak,.001)*min(1,i/360,(N-1-i)/11400);L[i]*=k;R[i]*=k}
 return [L,R]
}



if(typeof module!=='undefined')module.exports={synthesize};
