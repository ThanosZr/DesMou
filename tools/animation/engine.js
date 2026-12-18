// DesMou • Canvas 2D studio. Scenes specify absolute time and bind to one canvas.
'use strict';
function createAnimation(canvas, {simple=false}={}){
const g=canvas.getContext('2d');
if(!g) throw Error('Canvas 2D unavailable');
const ink="#172f42",paper="#fff9ea",sky="#bfe5e3",mint="#68d5b5",orange="#ff7047",sun="#ffc558",red="#bc4136",teal="#117268",blue="#397893",navy="#234962",bone="#f3dfbb",stone="#dbb987",white="#ffffff",shade="#112c3930",dark="#102734";
const PI=Math.PI,{sin,cos,abs,max,min,sqrt,atan2}=Math;
function sat(a){return max(0,min(1,a))}
function ramp(t,a,d){return sat((t-a)/d)}
function ease(t,a,d){let x=ramp(t,a,d);return x*x*(3-2*x)}
function pop(t,a,d=.46){let x=ramp(t,a,d);return 1+(x-1)**2*(2.6*(x-1)+1.6)}
function bump(t,a,d){return sin(PI*ramp(t,a,d))}
function move(x,y,r=0,sx=1,sy=sx){g.save();g.translate(x,y);g.rotate(r);g.scale(sx,sy)}
function end(){g.restore()}
function paint(c,b=0){if(c){g.fillStyle=c;g.fill()}if(b){g.strokeStyle=ink;g.lineWidth=b;g.stroke()}}
function box(x,y,w,h,c,r=0,b=0){g.beginPath();g.roundRect(x,y,w,h,r);paint(c,b)}
function oval(x,y,rx,ry,c,b=0){g.beginPath();g.ellipse(x,y,max(.01,rx),max(.01,ry),0,0,2*PI);paint(c,b)}
function poly(p,c,b=0){g.beginPath();g.moveTo(p[0],p[1]);for(let i=2;i<p.length;i+=2)g.lineTo(p[i],p[i+1]);g.closePath();paint(c,b)}
function ln(c,w,...p){g.beginPath();g.moveTo(p[0],p[1]);for(let j=2;j<p.length;j+=2)g.lineTo(p[j],p[j+1]);g.strokeStyle=c;g.lineWidth=w;g.stroke()}
function curve(c,w,x,y,u,v,a,b){g.beginPath();g.moveTo(x,y);g.quadraticCurveTo(u,v,a,b);g.strokeStyle=c;g.lineWidth=w;g.stroke()}

const tau=2*PI, butter='#ffe7a4',plum='#9b4e56',fog='#daefe8',rust='#db5538',light='#ffefd2',sea='#2b9689';
function word(s,x,y,n=25,c=ink,a='left',bold=700){
 g.font=bold+' '+n+'px "Segoe UI", "Arial",sans-serif';g.fillStyle=c;g.textAlign=a;g.textBaseline='middle';g.fillText(s,x,y)
}
function path(d,c,b=0,line=ink){let p=new Path2D(d);if(c){g.fillStyle=c;g.fill(p)}if(b){g.lineWidth=b;g.strokeStyle=line;g.stroke(p)}}
function fade(q){g.save();g.globalAlpha*=sat(q)}
function lerp(x,y,k){return x+(y-x)*k}
function gradient(y,h,...cs){let l=g.createLinearGradient(0,y,0,y+h);cs.forEach((v,i)=>l.addColorStop(i/(cs.length-1),v));return l}
function wash(...cs){box(-40,-40,1360,800,gradient(0,720,...cs))}
function ping(t,a,d=.45){let v=ramp(t,a,d);return 4*v*(1-v)}
function between(t,a,b,d=.25){return ease(t,a,d)*(1-ease(t,b,d))}
function rays(x,y,s,c=ink,n=3){if(s<.01)return;move(x,y,0,s);for(let i=0;i<n;i++){move(0,0,i*.49-.44);ln(c,6,0,-13,0,-32-(i%2)*11);end()}end()}
function star(x,y,s,c){if(s<.01)return;move(x,y,0,s);poly([0,-1,.22,-.24,1,0,.22,.22,0,1,-.22,.22,-1,0,-.22,-.24],c);end()}
function card(x,y,w,h,c=paper,r=18){box(x+8,y+10,w,h,shade,r);box(x,y,w,h,c,r,3)}
function leaf(x,y,z,s){move(x,y,z,s);ln(ink,5,0,0,0,-90);for(let i=0;i<5;i++){move(0,-14*i-10,(i%2?-1:1)*.8);oval(0,-20,12,25,i%2?teal:mint,2);end()}end()}
function pencil(x,y,r,s){move(x,y,r,s);box(-6,-72,12,62,sun,3,2);poly([-6,-10,6,-10,0,0],bone,2);ln(ink,3,0,0,0,-3);box(-6,-80,12,10,orange,2,2);end()}
function tick(x,y,s){move(x,y,0,s);oval(0,0,24,24,teal);ln(white,5,-11,0,-3,9,13,-10);end()}
function cloud(x,y,s){move(x,y,0,s);box(-92,0,184,31,paper,16);oval(-47,1,30,29,paper);oval(3,-9,44,44,paper);oval(42,2,26,28,paper);end()}
function tree(x,y,s){move(x,y,0,s);oval(0,-124,44,115,teal,3);oval(-12,-146,24,79,mint);ln(ink,6,0,0,0,-151);ln(ink,4,0,-78,24,-110);ln(ink,4,0,-118,-22,-144);end()}
function limb(x,y,u,v,l,bend,width,col){
 let dx=u-x,dy=v-y,d=max(1,Math.hypot(dx,dy)),h=sqrt(max(0,l*l-d*d*.25))*bend;
 let hx=(x+u)/2-dy*h/d,hy=(y+v)/2+dx*h/d;
 ln(ink,width+6,x,y,hx,hy,u,v);ln(col,width,x,y,hx,hy,u,v)
}

function flutter(x,y,q,t,c){move(x,y,.06*sin(t),q);curve(c,4,-21,-8-6*cos(10*t),-5,-10,0,0);curve(c,4,0,0,5,-12,21,-8-6*cos(10*t));end()}
function sparkle(x,y,s,t,c){star(x,y,s*(.88+.12*sin(6*t)),c);star(x+21,y-20,s*.42,c)}
function icon(x,y,s,c=paper){
 move(x,y,0,s);path('M-28 -18 Q-14 -23 0 -12 Q14 -23 28 -18 L28 17 Q14 13 0 23 Q-14 13 -28 17Z',c);
 ln(teal,5,-11,-1,-3,7,12,-8);end()
}


// The foot stays still in world coordinates during stance. A cubic return
// joins the two stance velocities. The camera tracks the same world distance.
const strideLength=168;
function foot(phase,f){
 const h=((phase+(f>0?.5:0))%1+1)%1, q=max(0,(h-.5)*2), lift=sin(PI*q)**2;
 return [strideLength*(.25-h+q*q*(3-2*q)), -12-40*lift, .42*sin(tau*q)*sin(PI*q)+.17*lift]
}
function shoe(x,y,a,f){move(x,y,a);path('M-16 0 Q-16 -14 -7 -14 L4 -14 Q11 -8 19 -8 Q29 -7 29 5 L26 10 L-13 10 Q-17 8 -16 0Z',f>0?orange:rust,4);ln(paper,3,7,-9,4,-5,9,-4,12,-7);
 box(-17,3,47,9,paper,4,3);ln(ink,2,-10,8,2,8);end()}
function bag(t,phase,w,offset){
 move(-36,-166+offset, .10+w*.09*sin(phase*tau-.98)+.025*sin(t*4));
 curve(ink,6,-18,-25,-7,-55,5,-27);
 box(-37,-28,55,91,rust,19,5);box(-32,-28,43,86,orange,16,3);ln('#ffb06b',5,-24,-14,-24,5);
 box(-45,10,37,37,rust,10,4);ln(ink,3,-43,21,-10,21);ln(butter,4,-35,23,-35,28);
 oval(-11,-9,6,6,butter,2);end()
}
function blinkAt(t){let bl=1;for(let a of [.74,1.97,3.98,5.63,7.36,8.85,10.68,11.37,12.76,14.1,15.46,17.04,18.64,19.36,21.82,23.91,25.08,27.67,28.6,30.54])bl*=1-.97*ping(t,a,.145);return bl}
function head(t,m,look,dy,tilt,o){
 move(0,0,tilt);
 // warm rim, single loose curl, moving brows and pupils
 oval(-2,3,68,67,ink,4);oval(0,0,67,66,'#ffdea6',5);oval(3,-4,62,60,paper);
 path('M-25 -62 Q-21 -81 -5 -77 Q8 -72 -1 -64 Q-10 -59 -12 -68',null,5);
 let bl=blinkAt(t);
 const gasp=o.gasp||0,joy=o.joy||0,brow=o.brow||0;
 move(look*21,dy*14);
 for(let f of [-1,1]){
  const a=f*20, ang=f*min(0,m)*5, h=-25-7*gasp-6*brow*f-3*joy;
  curve(ink,4,a-8,h+ang,a,h-5,a+8,h-ang);
  oval(f*35,15,11,5.8,'#ffab89');
  if(joy>.62)curve(ink,5,a-8,1,a,-13,a+8,1);
  else {let hh=(11+3*gasp)*bl;oval(a,-2,6.6,hh,ink);if(bl>.4)oval(a+2,-2-hh*.48,2.1,2.3,white)}
 }
 if(gasp>.36){oval(0,24,5+5*gasp,4+9*gasp,ink);oval(0,28,5*gasp,3*gasp,'#ff947b')}
 else if(m>.56){move(0,22,0,.68+.37*m+.25*joy);path('M-15 -1 Q0 4 15 -2 Q13 14 0 15 Q-12 15 -15 -1Z',ink,3);path('M-8 9 Q0 4 8 9 Q0 16 -8 9','#ff9079');end()}
 else curve(ink,4,-12,23,0,23+m*20,12,23);
 end();
 if(o.sweat>.02){move(-52,2+sin(t*6)*4,.16,o.sweat);path('M0 -15 Q19 5 6 11 Q-4 16 -8 7 Q-11 0 0 -15Z','#70d7ef',3);ln(white,3,-4,2,-3,6);end()}
 end()
}

// The simple figure shares the student's gaze, blink, stance and hand anchors.
function roundFace(t,m,look,dy,tilt,o){
 move(0,0,tilt);
 oval(0,0,63,63,'#fffdf5',5);
 move(look*18,dy*14);
 const smile=o.joy||0, gasp=o.gasp||0;
 const blink=blinkAt(t);
 for(const side of [-1,1]){
  const x=side*18;
  if(smile>.58)curve(ink,5,x-7,-3,x,-14,x+7,-3);
  else oval(x,-7+side*(o.brow||0)*2,5.5,(10+gasp*3)*blink,ink);
  if(m<-.1||gasp>.4){
   const slope=side*min(m,0)*5, h=-25-(o.brow||0)*side*5;
   curve(ink,3.8,x-7,h+slope,x,h-4,x+7,h-slope)
  }
 }
 if(gasp>.36)oval(0,17,5+gasp*2,5+gasp*5,ink);
 else if(smile>.58)path('M-16 12 Q0 16 16 12 Q12 30 0 30 Q-12 30 -16 12Z',ink,2);
 else curve(ink,4.5,-15,14,0,14+m*21,15,14);
 end();
 if(o.sweat>.02){
  move(-54,5+sin(t*6)*4,.16,o.sweat);
  path('M0 -15 Q19 5 6 11 Q-4 16 -8 7 Q-11 0 0 -15Z','#70d7ef',3);
  ln(white,3,-4,2,-3,6);end()
 }
 end()
}
function hero(t,x,y,s,o={}){
 const {phase=0,walk:w=0,seat=0,m=0,look=.58,dy=0,lean=0,crouch=0,raise=0,tilt=0,jump=0}=o;
 const stick=o.simple??simple;
 const line=o.line||ink;
 const a=tau*phase, bob=w*(5-7*cos(2*a))+(1-w)*sin(4*t)*1.9;
 const hip=-126+8*w-bob+seat*14+crouch, neck=hip-82+raise, ax=lean+w*8;
 move(x,y,0,s);if(!seat)oval(-1,4,82-jump*.22,10-jump*.04,'#13253c30');
 g.translate(0,-jump);
 if(seat){
  ln(ink,8,-45,-89,-59,0);ln(ink,8,22,-89,38,0);box(-74,-186,25,100,teal,11,4);box(-69,-98,114,16,mint,7,5)
 }
 for(let f of [-1,1]){
  let [u,v,r]=foot(phase,f),fx=f*12+(o.stance??w)*u+seat*63+(o.spread||0)*f,fy=-12+w*(v+12)-(f<0?(o.closeLift||0):0)-jump*(f<0?.35:.14);
  limb(f*(stick?2:12),hip,fx,fy,seat?67:59,-1,stick?(line===ink?6:9):22,stick?line:(f<0?navy:blue));
  shoe(fx,fy,r*w+f*min(1,jump/44)*.35,f)
 }
 if(!seat){
  const shift=hip+126-8*w+w*(6*cos(2*a-1)-3*cos(2*a))+(o.drag||0);
  if(stick){
   move(.5*ax,hip+126);
   move(0,-158,0,.81);g.translate(0,158);
   bag(t,phase,w,shift-hip-126);
   end();end()
  }else bag(t,phase,w,shift)
 }
 const swing=cos(a-.19)*w,high=abs(swing);
 const far=o.far||[36-54*swing,hip-7-35*high], near=o.near||[-20+66*swing,hip-4-42*high];
 function arm(f,p){
  let [u,v]=p,sx=ax+f*(stick?1:24),sy=neck+19;
  // Elbows stay outside the torso when the hands rise to the chin.
  const dx=u-sx,dd=v-sy,dist=Math.hypot(dx,dd),bend=sqrt(max(0,44*44-dist*dist*.25));
  const e=atan2(dd,dx),wrist=sat((sy+51-v)/51);
  let ex=(u+sx)/2 + f*bend*lerp(sin(e),.65,wrist),ey=(v+sy)/2+bend*lerp(-f*cos(e),.79,wrist);
  let reach=seat||o.hold||0;
  if(reach){ex=lerp(ex,lerp(ex,min(sx,u)-6,.8),reach);ey=lerp(ey,(sy+v)*.5+bend*.74+9,reach)}
  if(stick){
   if(line!==ink)ln(ink,15,sx,sy,ex,ey,u,v);
   ln(line,10,sx,sy,ex,ey,u,v);
   oval(u,v,8,8,line,line===ink?0:3)
  }else{
   ln(ink,23,sx,sy,ex,ey,u,v);ln(f>0?'#e98a36':sun,17,sx,sy,ex,ey,u,v);
   oval(u,v,12.8,12.8,paper,4);oval(u+5,v-6,5,4,paper)
  }
 }
 arm(1,far);
 move(0,hip);let sh=neck-hip;
 if(stick){
  if(line!==ink)curve(ink,20,0,0,ax*.4,sh*.5,ax,sh+3);
  curve(line,15,0,0,ax*.4,sh*.5,ax,sh+3);
  if(!seat)curve(line,5,ax*.5-21,sh+17,ax+14,sh+21,-6,-13);
 }
 else {
 poly([-42,2,ax-31,sh+14,ax,sh-5,ax+32,sh+12,41,2],sun,5);
 box(-42,-9,84,15,'#ed9038',6,4);ln('#e59534',3,-11,-19,18,-19,13,-30);
 move(ax,sh+6);path('M-36 11 Q-49 -7 -23 -12 L19 -11 Q38 -4 30 9 Q10 26 -6 15Z',orange,4);
 ln(ink,3,10,12,9,38);ln(ink,3,21,12,23,32);end()
 if(!seat){curve(ink,12,ax-28,sh+10,ax+1,sh+13,-9,-22);curve(rust,6,ax-28,sh+10,ax+1,sh+13,-9,-22)}
 }
 end();
 move(ax+3,neck-48+(o.nod||0));(stick?roundFace:head)(t,m,look,dy,tilt+.06*w*sin(a-.55),o);end();
 arm(-1,near);
 if(o.prop)o.prop(near,far);
 if(o.frontHand&&stick)oval(...near,9,9,line,line===ink?0:3);
 else if(o.frontHand){oval(...near,13,13,paper,4);oval(near[0]+7,near[1]-5,6,6,paper)}
 end()
}



// Reveal the frame below from the spine out. Each half gets its own clipping region.
function splitPages(progress,draw){
 const half=690*sat(progress);
 for(const side of [-1,1]){
  g.save();
  try{
   g.beginPath();
   g.rect(side<0?-15:640+half,0,max(0,655-half),720);
   g.clip();
   draw(640+side*half,side);
  }finally{g.restore()}
 }
}
function render(t,scene){
 if(!Number.isFinite(t)||t<0) throw RangeError('Time must be finite and nonnegative');
 g.save();
 try{
  g.setTransform(canvas.width/1280,0,0,canvas.height/720,0,0);
  g.lineJoin='round';g.lineCap='round';g.globalAlpha=1;
  g.clearRect(0,0,1280,720);
  scene(t,api);
 }finally{g.restore()}
}
const api=Object.freeze({
 render,splitPages,ink,paper,sky,mint,orange,sun,red,teal,blue,navy,bone,stone,white,shade,dark,PI,tau,
 sin,cos,abs,max,min,sqrt,atan2,butter,plum,fog,rust,light,sea,strideLength,sat,ramp,
 ease,pop,bump,move,end,paint,box,oval,poly,ln,curve,word,path,fade,lerp,gradient,wash,
 ping,between,rays,star,card,leaf,pencil,tick,cloud,tree,limb,flutter,sparkle,icon,
 foot,shoe,bag,head,hero,g
});
return api
}
if(typeof module!=='undefined')module.exports={createAnimation};
