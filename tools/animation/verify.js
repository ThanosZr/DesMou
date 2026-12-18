// Standalone inspection for this project's two-track MP4 writer.
// Reads the encoded samples back out of the MP4, decodes all of them and plays the file end-to-end.
const fs=require('node:fs'),{chromium}=require('playwright'),{pathToFileURL}=require('node:url');
const file=process.argv[2]||'build/demo.mp4', data=fs.readFileSync(file);
function children(b,offset=0){
 const ret=[];for(let i=offset;i<b.length;){
  const n=b.readUInt32BE(i);if(n<8||i+n>b.length)throw Error('Box size');
  ret.push({id:b.toString('latin1',i+4,i+8),b:b.subarray(i+8,i+n)});i+=n
 }return ret
}
function sub(b,id){return children(b).find(o=>o.id===id).b}
fs.mkdirSync('build',{recursive:true});
const moov=sub(data,'moov'),tr=children(moov).filter(t=>t.id==='trak');
const samples=tr.map(({b},index)=>{
 const stbl=sub(sub(sub(b,'mdia'),'minf'),'stbl'),sizes=sub(stbl,'stsz'),offs=sub(stbl,'stco'),desc=sub(stbl,'stsd'),dt=sub(stbl,'stts').readUInt32BE(12);
 const type=desc.toString('ascii',12,16),config=index?Buffer.from([0x11,0x90]):sub(desc.subarray(16+78),'avcC');
 const sync=index?null:sub(stbl,'stss'),keys=new Set();
 if(sync)for(let k=8;k<sync.length;k+=4)keys.add(sync.readUInt32BE(k)-1);
 const chunks=Array.from({length:sizes.readUInt32BE(8)},(_,i)=>{
 const start=offs.readUInt32BE(8+i*4),size=sizes.readUInt32BE(12+i*4);
 if(!size||start+size>data.length)throw Error('Bad sample '+i);
 return {type:index||keys.has(i)?'key':'delta',timestamp:Math.round(1e6*dt*i/48000),data:data.subarray(start,start+size)}
 });
 console.log(type,chunks.length,dt,config.length);return {chunks,config:config.toString('base64'),dt}
});
(async()=>{
 const b=await chromium.launch({channel:'chrome',headless:true,args:['--disable-gpu','--autoplay-policy=no-user-gesture-required','--mute-audio']});
 try{
 const p=await b.newPage({reducedMotion:'reduce'});p.on('pageerror',console.error);
 await p.goto(pathToFileURL('demo.html').href);
 const seconds=samples[0].chunks.length*samples[0].dt/48000;
 const play=async()=>{
  const vp=await b.newPage();await vp.goto(pathToFileURL(file).href);
  const a=await vp.evaluate(async()=>{
    const v=document.querySelector('video');v.muted=true;v.currentTime=0;
    await new Promise((ok,fail)=>{v.onended=ok;v.onerror=()=>fail(v.error.message);v.play().catch(fail);setTimeout(()=>fail(Error('Timeout')),60000)});
    const quality=v.getVideoPlaybackQuality();return {size:[v.videoWidth,v.videoHeight],duration:v.duration,played:v.played.end(v.played.length-1),total:quality.totalVideoFrames,dropped:quality.droppedVideoFrames,ended:v.ended}
  });console.log('Playback',a);if(a.duration!==seconds||!a.ended||a.size.join()!=='1920,1080')throw Error('Playback validation failed')
 };
 await p.exposeFunction('packets',(idx,start)=>samples[idx].chunks.slice(start,start+36).map(s=>({...s,data:s.data.toString('base64')})));
 await p.exposeFunction('saveReview',(i,jpg)=>fs.writeFileSync('build/review-'+i+'.jpg',Buffer.from(jpg,'base64')));
 await p.exposeFunction('saveAudio',q=>fs.writeFileSync('build/listen.pcm',Buffer.from(q,'base64')));
 const inspect=()=>p.evaluate(async tracks=>{
  const from64=x=>Uint8Array.from(atob(x),c=>c.charCodeAt(0));
  const seconds=tracks[0].count*tracks[0].dt/48000;
  const result={};for(const idx of [1,0]){
   const {count,config,dt}=tracks[idx], fps=48000/dt;let i=0,error=null;
   const canv=(w,h)=>{let o=document.createElement('canvas');o.width=w;o.height=h;return o};
   const sheet=canv(1600,1080),g=sheet.getContext('2d'),thumb=canv(128,72),h=thumb.getContext('2d',{willReadFrequently:true});
   const changes=[],blanks=[],frozen=[],pending=[],snd=new Float32Array(Math.ceil(seconds*48000/1024)*1024);
   let prev,peak=0,power=0,n=0,same=0;
   function output(s){
    if(idx){
     let a=new Float32Array(s.numberOfFrames);s.copyTo(a,{planeIndex:0,format:'f32-planar'});
     for(let v of a){if(n<snd.length)snd[n]=v;n++;peak=Math.max(peak,Math.abs(v));power+=v*v}
    }else{
     if(s.displayWidth!==1920||s.displayHeight!==1080||Math.abs(s.timestamp-i*1e6/fps)>2)error=Error('Bad geometry or time '+i);
     h.drawImage(s,0,0,128,72);
     const px=h.getImageData(0,0,128,72).data;let delta=0,light=0;
     for(let j=0;j<px.length;j+=4){
      light+=px[j+1];if(prev)delta+=Math.abs(px[j]-prev[j])+Math.abs(px[j+1]-prev[j+1])+Math.abs(px[j+2]-prev[j+2])
     }
     light/=128*72;delta/=128*72*3;if(light<10||light>253)blanks.push(i);
     if(delta<.003)same++;else same=0;if(same>fps*.2)frozen.push(i);prev=px;
     changes.push([i,Math.round(delta*10)/10]);
     const pos=Math.floor(i/(fps/5))%30;
     if(i%(fps/5)===0){
      if(!pos){g.fillStyle="#13263a";g.fillRect(0,0,1600,1080)}g.drawImage(s,320*(pos%5),180*Math.floor(pos/5),320,180);
      if(pos===29||i>=count-fps/5)pending.push(saveReview(Math.floor(i/(6*fps)),sheet.toDataURL('image/jpeg',.95).split(',')[1]));
     }
    }
    s.close();i++
   }
   const d=idx?new AudioDecoder({output,error:e=>{error=e}}):new VideoDecoder({output,error:e=>{error=e}});
   d.configure(idx?{codec:'mp4a.40.2',sampleRate:48000,numberOfChannels:2,description:from64(config)}:
     {codec:'avc1.64002a',description:from64(config),hardwareAcceleration:'prefer-software'});
   for(let j=0;j<count;j+=36){
    const list=await packets(idx,j);
    for(let s of list){
     s.data=from64(s.data);d.decode(idx?new EncodedAudioChunk(s):new EncodedVideoChunk(s));
     if(d.decodeQueueSize>9)await new Promise(r=>d.addEventListener('dequeue',r,{once:true}));if(error)throw error
    }
   }
   await d.flush();d.close();if(error)throw error;
   if(idx){
    const pcm=new Int16Array(Math.round(seconds*16000));for(let j=0;j<pcm.length;j++)pcm[j]=(snd[3*j]+snd[3*j+1]+snd[3*j+2])*10922;
    let str='';let z=new Uint8Array(pcm.buffer);for(let k=0;k<z.length;k+=16000)str+=String.fromCharCode(...z.subarray(k,k+16000));await saveAudio(btoa(str));
    result.audio={packets:i,samples:n,peak,rms:Math.sqrt(power/n)};
    if(peak>=1||!peak||n!==snd.length)throw Error('AAC check '+JSON.stringify(result.audio))
   }else{
    await Promise.all(pending);result.video={frames:i,blanks,freezeCount:frozen.length,top:changes.sort((a,b)=>b[1]-a[1]).slice(0,14)};
    if(blanks.length||changes[0][1]>100||frozen.length>0||i!==count||i!==fps*seconds)throw Error('Video check')
   }
  }
  // Stance in world coordinates before applying camera pan.
  const {foot,strideLength}=stage;
  let worst=0;
  for(let f of [-1,1])for(let n=0;n<4;n++){
    let fixed=null;for(let i=0;i<60;i++){
     let phase=n+(f===1?.5:0)+i/120;let [x,y,a]=foot(phase,f);x+=phase*strideLength;
     if(fixed===null)fixed=x;worst=Math.max(worst,Math.abs(x-fixed),Math.abs(y+12),Math.abs(a))
    }
  }
  result.contactError=worst;
  if(worst>1e-6)throw Error('Foot contact');
  return result
 },samples.map(t=>({count:t.chunks.length,dt:t.dt,config:t.config})));
 const r=await inspect();await play();console.log(JSON.stringify(r));
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exit(1)})
