import { offsetX } from './route.js';

const clamp=(v,l,h)=>Math.max(l,Math.min(v,h));
export const lookout=Object.freeze({x:offsetX(52,-3.6),y:1.13,north:52});

// A fixed observer at a bend. Smoothly release the car into the sunset view
// after it clears the near shoulder. Keep angular continuity around south.
export function passBy(x,north,heading,speed,time,reduced=false){
  const dx=x-lookout.x,dn=north-lookout.north;
  const distance=Math.hypot(dx,dn,.53);
  const approach=-speed*(dx*Math.sin(heading)+dn*Math.cos(heading))/distance;
  const a=clamp((dn-9)/42,0,1),blend=a*a*(3-2*a);
  let bearing=Math.atan2(dx,dn);
  if(dn<0&&bearing<0)bearing+=2*Math.PI;
  const yaw=bearing*(1-blend)+1.085*blend;
  const shake=reduced?0:.0023*Math.exp(-Math.abs(dn)/3.6)*Math.min(1,Math.abs(speed)/12);
  return {yaw,lift:blend,pitch:-Math.atan2(.31,distance)*(1-blend)-.168*blend,
    shake:shake*(.72*Math.sin(time*84)+.28*Math.sin(time*53)),
    doppler:343/(343-clamp(approach,-55,55)),gain:Math.min(1,4/distance),
    pan:clamp(.65*Math.sin(bearing-yaw)-.46*Math.tanh(dn/6),-1,1),distance};
}

// A procedural engine and tyre layer. No sample files, microphone, or network.
// The graph is only created by a user's audio gesture.
export function makeMotor(){
  const ctx=new AudioContext(), master=ctx.createGain(),panner=ctx.createStereoPanner();
  const lowpass=ctx.createBiquadFilter();lowpass.type='lowpass';lowpass.Q.value=.54;
  master.gain.value=0;
  lowpass.connect(panner).connect(master).connect(ctx.destination);
  const tones=[.5,1,1.5,2,3,4,6,8,11].map((multiple,i)=>{
    const source=ctx.createOscillator(),level=ctx.createGain();
    level.gain.value=[.21,.6,.16,.41,.27,.12,.08,.063,.029][i];
    source.connect(level).connect(lowpass);source.start();
    return {source,multiple};
  });
  const noise=ctx.createBuffer(1,ctx.sampleRate*2,ctx.sampleRate);
  const data=noise.getChannelData(0);
  for(let i=0;i<data.length;i++)data[i]=Math.random()*2-1;
  const tyre=ctx.createBufferSource(),road=ctx.createGain(),band=ctx.createBiquadFilter();
  band.type='bandpass';band.frequency.value=1050;band.Q.value=.57;
  tyre.buffer=noise;tyre.loop=true;tyre.connect(band).connect(road).connect(lowpass);tyre.start();
  let rpm=900;
  ctx.resume().catch(()=>{});
  return {
    mute(){master.gain.setTargetAtTime(0,ctx.currentTime,.022);},
    update(dt,speed,throttle,point){
      const v=Math.abs(speed), gear=v>18?2:v>9.6?1:0;
      const goal=890+v*[476,275,197][gear]+(throttle?370:0);
      rpm+=(goal-rpm)*(1-Math.exp(-dt*12));
      const t=ctx.currentTime,base=rpm/15*(point?.doppler??1);
      for(const {source,multiple} of tones)source.frequency.setTargetAtTime(base*multiple,t,.033);
      master.gain.setTargetAtTime((point?.gain??.44)*(throttle ? .156 : .069),t,.039);
      panner.pan.setTargetAtTime(point?.pan??0,t,.044);
      road.gain.setTargetAtTime(Math.min(.64,v*.032),t,.081);
      lowpass.frequency.setTargetAtTime(780+v*75+(point?.gain??.34)*1600,t,.049);
    },
    close(){ctx.close().catch(()=>{});},
  };
}
