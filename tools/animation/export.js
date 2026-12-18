// Offline deterministic renderer. Requires Node.js 20+, playwright and installed Google Chrome.
// Usage: node export.js [output.mp4] [fps] [seconds] [source.html]
const fs=require('node:fs'), {pathToFileURL}=require('node:url'), {chromium}=require('playwright');
const [out='build/demo.mp4',rate='60',length='8',src='demo.html']=process.argv.slice(2);
const fps=Number(rate), seconds=Number(length);
if(![30,60].includes(fps)||!(seconds>0&&seconds<=32&&Number.isInteger(seconds)))throw Error('Use 30 or 60 fps, a whole number of seconds up to 32 s');
// Small ISO BMFF writer for two tracks, one sample per interleaved chunk.
// AVC is encoded in display order. Samples carry length-prefixed NALs.
const cat=(...arr)=>Buffer.concat(arr), str=s=>Buffer.from(s,'latin1'), z=n=>Buffer.alloc(n);
const u32=(...ints)=>cat(...ints.map(v=>{const b=z(4);b.writeUInt32BE(v>>>0);return b}));
const u16=(...ints)=>cat(...ints.map(v=>{const b=z(2);b.writeUInt16BE(v);return b}));
const box=(n,...buf)=>{const a=cat(...buf);return cat(u32(a.length+8),str(n),a)};
const full=(n,...buf)=>box(n,u32(0),...buf);
const matrix=u32(65536,0,0,0,65536,0,0,0,1073741824);
const movieScale=48000,dur=Math.round(seconds*movieScale);
function movie(tracks){
 const mvhd=full('mvhd',u32(0,0,movieScale,dur,65536),u16(256,0),z(8),matrix,z(24),u32(3));
 const trak=({video,samples,config},index)=>{
   const w=video?1920:0,h=video?1080:0,delta=video?48000/fps:1024;
   const tkhd=box('tkhd',u32(7,0,0,index+1,0,dur),z(8),u16(0,0,video?0:256,0),matrix,u32(w*65536,h*65536));
   const mdhd=full('mdhd',u32(0,0,48000,samples.length*delta),u16(0x15a8,0));
   const hdlr=full('hdlr',u32(0),str(video?'vide':'soun'),z(12),str(video?'Video\0':'Sound\0'));
   const minHeader=video?box('vmhd',u32(1),z(8)):full('smhd',z(4));
   const dinf=box('dinf',full('dref',u32(1),box('url ',u32(1))));
   const desc=(tag,...data)=>{let b=cat(...data);return cat(Buffer.from([tag,b.length]),b)};
   const header=cat(z(6),u16(1));
   const entry=video?
     box('avc1',header,z(16),u16(w,h),u32(4718592,4718592,0),u16(1),z(32),u16(24,65535),box('avcC',config)):
     box('mp4a',header,z(8),u16(2,16,0,0),u32(48000*65536),
      full('esds',desc(3,u16(2),z(1),desc(4,Buffer.from([64,21,0,16,0]),u32(192000,192000),desc(5,config)),desc(6,Buffer.from([2])))));
   const keys=samples.flatMap((s,i)=>s.key?[i+1]:[]);
   const stbl=box('stbl',full('stsd',u32(1),entry),full('stts',u32(1,samples.length,delta)),
     video?full('stss',u32(keys.length,...keys)):z(0),full('stsc',u32(1,1,1,1)),
     full('stsz',u32(0,samples.length,...samples.map(s=>s.data.length))),
     full('stco',u32(samples.length,...samples.map(s=>s.offset||0))));
   return box('trak',tkhd,box('mdia',mdhd,hdlr,box('minf',minHeader,dinf,stbl)));
 };
 const ftyp=box('ftyp',str('isom'),u32(512),str('isomiso2avc1mp41'));
 const moov=()=>box('moov',mvhd,...tracks.map(trak));
 const chunks=tracks.flatMap(t=>t.samples).sort((a,b)=>a.t-b.t);
 let off=ftyp.length+moov().length+8;
 for(const chunk of chunks){chunk.offset=off;off+=chunk.data.length}
 return cat(ftyp,moov(),box('mdat',...chunks.map(c=>c.data)));
}
(async()=>{
 const browser=await chromium.launch({channel:'chrome',headless:true,args:['--disable-gpu','--disable-background-timer-throttling']});
 try{
 const p=await browser.newPage({reducedMotion:'reduce'}); p.on('pageerror',console.error);p.on('console',m=>console.log(m.text()));
 await p.goto(pathToFileURL(src).href); await p.evaluate(()=>document.fonts.ready.then(()=>true));
 const tracks=[{video:true,samples:[]},{video:false,samples:[]}];
 await p.exposeFunction('sendPacketBatch',(i,list,cfg)=>{
  if(cfg)tracks[i].config=Buffer.from(cfg,'base64');
  for(const s of list)tracks[i].samples.push({...s,data:Buffer.from(s.data,'base64')})
 });
 await p.evaluate(async ({fps,seconds})=>{
  const b64=buf=>{let s='';let b=new Uint8Array(buf);for(let i=0;i<b.length;i+=16384)s+=String.fromCharCode(...b.subarray(i,i+16384));return btoa(s)};
  const n=Math.round(seconds*fps), sr=48000;
  for(let id of [1,0]){
   let list=[],cfg,error=null;
   const output=(c,meta)=>{
    if(meta?.decoderConfig?.description)cfg=b64(meta.decoderConfig.description);
    let bytes=new Uint8Array(c.byteLength);c.copyTo(bytes);
    list.push({t:c.timestamp,key:c.type==='key',data:b64(bytes)});
   };
   const submit=async()=>{if(error)throw error;const batch=list;list=[];await sendPacketBatch(id,batch,cfg)};
   const E=id?AudioEncoder:VideoEncoder;
   const opt=id?{codec:'mp4a.40.2',sampleRate:sr,numberOfChannels:2,bitrate:192000}:
    {codec:'avc1.64002a',width:1920,height:1080,bitrate:14000000,framerate:fps,hardwareAcceleration:'prefer-software',latencyMode:'quality',avc:{format:'avc'}};
   if(!(await E.isConfigSupported(opt)).supported)throw Error('Use Chrome with H.264 and AAC WebCodecs support');
   const encoder=new E({output,error:e=>{error=e;console.error(String(e))}});encoder.configure(opt);
   if(id){
    const music=soundtrack();
    if(music.length!==2||music.some(c=>c.length<sr*seconds))throw Error('Expected two 48 kHz channels covering this duration');
    for(let i=0;i<sr*seconds;i+=1024){
     const data=new Float32Array(2048);for(let j=0;j<2;j++)data.set(music[j].subarray(i,i+1024),1024*j);
     const block=new AudioData({format:'f32-planar',sampleRate:sr,numberOfFrames:1024,numberOfChannels:2,timestamp:Math.round(i*1e6/sr),data});
     encoder.encode(block);block.close();
     if(encoder.encodeQueueSize>50)await new Promise(r=>encoder.addEventListener('dequeue',r,{once:true}));
    }
   }else{
    const c=document.querySelector('canvas');
    for(let i=0;i<n;i++){
     frame(i/fps);
     const img=new VideoFrame(c,{timestamp:Math.round(i*1e6/fps),duration:Math.round(1e6/fps)});
     encoder.encode(img,{keyFrame:i%(fps*2)===0});img.close();
     if(encoder.encodeQueueSize>7)await new Promise(r=>encoder.addEventListener('dequeue',r,{once:true}));
     if(error)throw error;
     if(i%fps===fps-1){await submit();console.log((i+1)+' / '+n)}
    }
   }
   await encoder.flush();encoder.close();await submit();
  }
 },{fps,seconds});
 console.log(tracks.map(t=>[t.samples.length,t.config?.length,t.samples[0]?.t,t.samples.at(-1)?.t]));
 const [v,a]=tracks;
 if(!a.config)a.config=Buffer.from([0x11,0x90]);
 if(!v.config||v.samples.length!==seconds*fps||v.samples.some((s,i)=>Math.abs(s.t-i*1e6/fps)>2)||a.samples.length<Math.ceil(dur/1024))throw Error('Check AVC timestamps and AAC length');
 a.samples=a.samples.slice(0,Math.ceil(dur/1024));
 fs.mkdirSync(require('node:path').dirname(out),{recursive:true});fs.writeFileSync(out,movie(tracks));console.log('Saved',out,fs.statSync(out).size);
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exit(1)})
