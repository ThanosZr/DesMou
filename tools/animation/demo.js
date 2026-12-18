'use strict';
const canvas=document.querySelector('canvas'), D=8;
const stage=createAnimation(canvas);
let simple=true,pcm;
function frame(t){stage.render(t,coast)}
function coast(t,{sky,paper,white,teal,ink,sun,butter,mint,blue,orange,navy,
    abs,min,max,sin,cos,ease,ping,lerp,box,oval,ln,curve,poly,cloud,star,tree,
    flutter,wash,gradient,hero,strideLength,leaf,move,end,pop,sparkle}){
 const phase=min(t,2.4)*2.5/2.4,stop=ease(t,2.4,.28);
 const scale=1.36,day=ease(t,2.9,2.2);
 const travel=phase*strideLength*scale,cam=travel*.51;
 const x=184+travel-cam-33*scale*stop;
 wash('#82d4e5','#fff4c2');
 oval(1009,170,86,86,'#fff0bd');oval(1009,170,65,65,sun);
 for(let i=0;i<5;i++)cloud(15+i*348-cam*.14-t*12,105+i%3*49,.71);
 for(let i=0;i<3;i++)flutter(625+66*i-cam*.2+23*t,136+25*sin(i*3+t),.6,t+i,ink);
 box(0,359,1280,270,gradient(359,230,'#72d6cf','#207994'));
 for(let i=0;i<24;i++){
  const y=370+6*i;
  ln(butter,3,945+51*sin(i*5+t)-i*2,y,1009+61*sin(i*5+t)+i*2,y)
 }
 move(1130-cam*.19,366);
 poly([-67,0,-42,-35,-5,-56,13,-100,56,-82,119,-48,190,-38,297,0],navy);
 poly([14,-100,56,-82,119,-48,190,-38,239,0,84,0,63,-38],blue);end();
 for(let i=0;i<18;i++){
  let a=24+i*87-cam*.23+sin(t+i)*11,y=392+24*(i%4);
  ln('#b7ede2',3,a,y,a+18+i%4*11,y)
 }
 move(761+19*t,414+2*sin(4*t),.04*sin(3*t));
 poly([-36,-2,32,-2,21,10,-22,10],orange,3);
 ln(ink,3,0,-75,0,-3);poly([4,-70,29,-10,4,-10],paper,2);poly([-5,-60,-5,-10,-31,-10],butter,2);end();
 for(let i=0;i<24;i++)oval(85*i-cam,538,58,27+19*sin(i*7),i%2?teal:mint);
 box(-10,538,1300,200,gradient(538,170,'#ebc98d','#fff1c6'));
 ln(paper,7,-10,545,1300,545);
 for(let i=0;i<13;i++)ln('#d2ac70',2,164*i-cam+31,547,164*i-cam-19,729);
 tree(91-cam*.7,542,1.3);tree(1487-cam*.7,542,1.44);
 leaf(52-cam*.11,735,.33,1.61);leaf(1265,740,-.39,1.67);
 const lift=ease(t,2.82,.55),wave=lift*(1-ease(t,6.45,.69)),hop=ping(t,5.63,.65);
 const s=cos(phase*Math.PI*2-.19)*(1-stop);
 hero(t,x,636,scale,{simple,walk:1-stop,phase,stance:1-stop*33/42,closeLift:24*ping(t,2.4,.28),
  m:.95,look:.72-.36*day,dy:-.09-.53*day,tilt:-.14+.09*hop,
  joy:hop,jump:42*hop,crouch:12*ping(t,5.51,.12)+13*ping(t,6.28,.2),
  far:[lerp(36-54*s,87+12*sin(10*t),wave),lerp(-125-35*abs(s),-232+8*sin(10*t),wave)]});
 const knots=[[608,270],[743,209],[838,279],[925,209],[1009,170]];
 for(let i=0;i<knots.length;i++){
  const [a,b]=knots[i],start=3.23+i*.45;
  if(i){
   const [u,v]=knots[i-1],z=ease(t,start-.34,.38);
   if(z){ln(paper,9,u,v,lerp(u,a,z),lerp(v,b,z));ln(teal,4,u,v,lerp(u,a,z),lerp(v,b,z))}
  }
  const q=pop(t,start,.35);
  if(q>0){oval(a,b,15*q,15*q,paper,4);oval(a,b,8*q,8*q,i%2?teal:orange)}
 }
 for(let i=0;i<5;i++){
  const q=ping(t,5.24+i*.15,1.36);
  if(q)sparkle(knots[i][0]+24,knots[i][1]-29,22*q,t,orange)
 }
}
function soundtrack(){
 if(!pcm)pcm=synthesize(D,({boom,note,chord,wind})=>{
  for(let i=0;i<5;i++)boom(.02+i*.48,.09,186,.14,.1);
  chord(.05,[48,60,67],.044,1.2);
  chord(1.63,[53,60,69],.043,1.18);wind(2.78,.66,.08,.23);
  [60,64,67,72,76].forEach((n,j)=>note(3.23+.45*j,n,.085,.96,-.3+.14*j,3));
  chord(5.77,[48,60,64,67],.045,1.76);note(6.31,72,.067,1.6,.18)
 });
 return pcm
}
const Q=s=>document.querySelector(s),play=Q('#play'),seek=Q('#seek'),again=Q('#again'),out=Q('output'),sound=Q('#sound'),full=Q('#full');
let t=0,running=false,zero=0,ctx,buf,voice,enabled=false;
function show(){
 frame(t);seek.value=t;out.textContent=Math.floor(t)+' / '+D;play.textContent=running?'Παύση':t>=D?'Επανάληψη':'Αναπαραγωγή';
 sound.textContent='Ήχος '+(enabled?'ανοιχτός':'κλειστός');sound.setAttribute('aria-pressed',String(enabled))
}
function run(state){
 if(voice){voice.stop();voice.disconnect();voice=null}
 if(state&&t>=D)t=0;running=state;
 if(enabled&&state){
  ctx=ctx||new AudioContext();ctx.resume();
  if(!buf){const a=soundtrack();buf=ctx.createBuffer(2,a[0].length,48000);a.forEach((v,i)=>buf.copyToChannel(v,i))}
  voice=ctx.createBufferSource();voice.buffer=buf;voice.connect(ctx.destination);voice.start(0,t)
 }
 zero=performance.now()-1000*t;show()
}
function cycle(now){if(running){t=Math.max(0,Math.min(D,(now-zero)/1000));if(t>=D)run(false);else show()}requestAnimationFrame(cycle)}
play.onclick=()=>run(!running);canvas.onclick=play.onclick;again.onclick=()=>{t=0;run(true)};
sound.onclick=()=>{enabled=!enabled;run(running)};
seek.oninput=()=>{t=+seek.value;run(false)};
full.onclick=()=>{if(document.fullscreenElement)document.exitFullscreen();else canvas.requestFullscreen?.()};
if(!document.fullscreenEnabled)full.hidden=true;
document.addEventListener('keydown',e=>{if(e.code==='Space'&&!e.repeat&&e.target.tagName!=='BUTTON'){e.preventDefault();run(!running)}});
document.addEventListener('visibilitychange',()=>{if(document.hidden&&running)run(false)});
Q('#model').onclick=()=>{
 simple=!simple;Q('#model').textContent=simple?'Φιγούρα με φούτερ':'Απλή φιγούρα';show()
};
run(false);requestAnimationFrame(cycle);
