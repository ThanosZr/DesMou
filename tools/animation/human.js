/* DesMou Canvas — articulated human motion, units in source pixels.
   Deterministic output. The renderer and the tests share the same poses. */
'use strict';
function humanMotion(options={}){
 const M=Math, {cos,sin,PI,atan2,hypot,sqrt,min,max}=M,T=2*PI;
 const mod=x=>x-M.floor(x),sat=x=>min(1,max(0,x)),smooth=x=>(x=sat(x),x*x*(3-2*x));
 const {stride=688,period=1.054,upper=239,lower=251,floor=1000}=options;
 if(!Number.isFinite(floor)||![period,stride,upper,lower].every(x=>Number.isFinite(x)&&x>0))throw Error('Invalid segment length or time');
 // Solve the two rigid links, rejecting impossible input instead of stretching them.
 function joint(a,b,l,r,side=-1){
  if(![...a,...b,l,r].every(Number.isFinite)||l<=0||r<=0||Math.abs(side)!==1)throw RangeError('Bad joint input');
  const u=b[0]-a[0],v=b[1]-a[1],d=hypot(u,v);
  if(!d||d>l+r+1e-6||d<Math.abs(l-r)-1e-6)throw RangeError('Outside reach '+d);
  let p=(l*l-r*r+d*d)/(2*d),q=side*sqrt(max(0,l*l-p*p));
  return [a[0]+(p*u+q*v)/d,a[1]+(p*v-q*u)/d]
 }
 function rot(p,theta){let [x,y]=p;return [x*cos(theta)-y*sin(theta),x*sin(theta)+y*cos(theta)]}
 function add([x,y],[u,v]){return [x+u,y+v]}
 function foot(h){
  const swing=sat((h-.58)/.42);
  const x=stride*(h-.29-smooth(swing)),lift=68*sin(PI*swing)**2;
  const angle=.142*(1-smooth(h/.101))-.50*smooth((h-.446)/.16)+.642*smooth((h-.654)/.309);
  let toe=angle<0,local=[toe?-86:32,40],offset=rot(local,angle);
  const ankle=[x+local[0]-offset[0],floor-offset[1]-lift];
  return {ankle,angle,h,lift,toe:add(ankle,rot([-86,40],angle)),heel:add(ankle,rot([32,40],angle))}
 }
 function pose(time){
  if(!Number.isFinite(time))throw RangeError("Invalid time");
  let q=time/period,u=mod(q),p=u*T,feet=[foot(mod(q+.5)),foot(u)];
  const turn=sin(p-.2),strideWave=cos(p);
  let rootY=490.5+13*cos(2*p+.03);
  for(let i=0;i<2;i++){
   let f=feet[i],x=(i?1:-1)*10*strideWave;
   rootY=max(rootY,f.ankle[1]-sqrt(max(0,(upper+lower-2)**2-(f.ankle[0]-x)**2)))
  }
  let root=[-stride*q,rootY];
  let legs=feet.map((f,i)=>{
   let hip=[(i?1:-1)*10*strideWave,rootY],knee=joint(hip,f.ankle,upper,lower);
   return {...f,hip,knee}
  });
  const lean=.035+.016*cos(2*p-.3),body=[0,rootY];
  const arms=[-1,1].map(f=>{
   const shoulder=add(body,rot([10-11*f*strideWave,-231],lean));
   const a=-f*.308*cos(p-.21)-.046;
   const elbow=add(shoulder,rot([0,154],a));
   const wrist=add(elbow,rot([0,133],a+.207+.087*cos(p+(f<0?PI:0))));
   return {shoulder,elbow,wrist}
  });
  return {root,legs,arms,lean,neck:lean-.029+.018*sin(p*2-.5),turn};
 }
 // A rigid sprite attachment. Map the source endpoints u,v to the joint
 // positions a,b. The scale is constant for all poses of a given limb.
 function attach(a,b,u,v){
  const dx=b[0]-a[0],dy=b[1]-a[1],sx=v[0]-u[0],sy=v[1]-u[1];
  const k=hypot(dx,dy)/hypot(sx,sy);
  if(!Number.isFinite(k)||k<=0)throw RangeError('Degenerate binding');
  return [a[0],a[1],u[0],u[1],atan2(dy,dx)-atan2(sy,sx),k];
 }
 return Object.freeze({pose,foot,add,rot,joint,attach,upper,lower,stride,period,floor});
}
if(typeof module!=='undefined')module.exports={humanMotion};
