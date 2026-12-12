// OPT-075. Run from the repository root with Node Playwright and installed local assets.
// The main pass submits frames to the GPU. Its intervals include browser scheduling.
// Deliberately keep image readback and recording outside the timed interval.
'use strict';
const fs=require('node:fs'),path=require('node:path'),{spawn}=require('node:child_process'),{chromium}=require('playwright');
if(process.argv.length<4)throw Error('Usage: node tools/street_measure.js ENGINE_DIR EMPTY_OUTPUT_DIR [video]');
const out=path.resolve(process.argv[3]),opt=['bench',...process.argv.slice(4)];
if(fs.existsSync(out)&&fs.readdirSync(out).length)throw Error('Select an empty output directory');
fs.mkdirSync(out,{recursive:true});
const child=spawn(process.env.PYTHON||'python',['-u','-m','tools.street_fixture',process.argv[2]],{stdio:['pipe','pipe','inherit']});
(async()=>{let b;try{
 const first=await require('node:readline').createInterface({input:child.stdout})[Symbol.asyncIterator]().next();
 if(first.done)throw Error('The local scene fixture did not start');
 const {origin,html}=JSON.parse(first.value);

 b=await chromium.launch({executablePath:process.env.CHROME,args:['--ignore-gpu-blocklist','--enable-webgl','--enable-precise-memory-info']});
 for(const level of opt.includes('bench')?[2,0,1,3]:[2]){
 const p=await b.newPage({viewport:{width:1280,height:720}});
 p.setDefaultTimeout(50000);
 p.on('console',m=>{if(m.type()==='error')throw Error(m.text().slice(-800))});p.on('pageerror',e=>{throw e});
 await p.route('**/human-review',r=>r.fulfill({body:html,contentType:'text/html'}));
 await p.goto(origin+'/human-review');
 await p.evaluate(async level=>{
  window.samples=[];window.metrics={level,heapBefore:performance.memory?.usedJSHeapSize};window.frames=0;
  let t0=performance.now();
  const {mountOceanDrive}=await import('/ocean-drive/drive.js');
  const view=document.createElement('div'); view.style.cssText='width:100vw;height:100vh;overflow:hidden'; document.body.append(view);
  window.ctl=new AbortController();
  window.drive=await mountOceanDrive(view,{signal:ctl.signal,quality:level,onAsset:(i,n)=>metrics.assets=[i,n],
   onPhysicsFailure:()=>metrics.failure=true,
   onFrame:({renderer:r,speed,north,x,physicalPose:h,heading,steering,braking})=>{
    frames++;const c=r.domElement,g=r.getContext();
    if(frames===1){
      metrics.gpu=g.getParameter(g.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL);
      metrics.ua=navigator.userAgent;metrics.canvas=[c.width,c.height];metrics.load=performance.now()-t0;
      metrics.data=performance.getEntriesByType('resource').map(e=>[new URL(e.name).pathname,e.decodedBodySize,e.transferSize]);
      metrics.payload=metrics.data.reduce((t,e)=>t+e[1],0);metrics.heapAfter=performance.memory?.usedJSHeapSize;
    }
    const now=performance.now();
    const s={now,speed,north,x,heading,steering,braking,pitch:h?.pitch,roll:h?.roll,heave:h?.heave,ax:h?.longitudinal,ay:h?.lateral,
      wheels:h?.wheels,calls:r.info.render.calls,tris:r.info.render.triangles,...r.info.memory};
    if(window.collect)samples.push(s);
    window.state=s;
    if(window.snap){window.raw=c.toDataURL('image/png').split(',')[1];window.snap=false;}
   }});
 },level);
 await p.waitForFunction(()=>frames>1);
 console.log(level,await p.evaluate(()=>[metrics.gpu,metrics.load,metrics.payload,state.calls,state.tris]));
 const shot=async(name,mode='road',light='day')=>{
  await p.evaluate(([m,l])=>{if(l==='dusk')drive.setDusk(true);else drive.setNight(l==='night');drive.setCamera(m);window.snap=true},[mode,light]);
  await p.waitForFunction(()=>!window.snap);
  fs.writeFileSync(path.join(out,name+'.png'),Buffer.from(await p.evaluate(()=>raw),'base64'));
 };
 await shot('road-'+level);
 if(level===2&& !opt.includes('short')){
  for(const light of ['day','dusk','night'])for(const m of ['road','chase','driver','cockpit','coast'])await shot(light+'-'+m,m,light);
 }
 await shot('chase-'+level,'chase');
 if(opt.includes('bench')||opt.includes('video')){
 await p.evaluate(async()=>{await drive.setPhysics(true);drive.reset();drive.setCamera('chase')});
 await p.waitForFunction(()=>Number.isFinite(state.pitch));
 if(opt.includes('bench')){
  await p.evaluate(()=>{drive.input('forward',true);window.start=frames;});
  await p.waitForFunction(()=>frames>start+15);
  await p.evaluate(()=>{samples.length=0;window.collect=true});
  await p.waitForFunction(()=>samples.length>=181);
  const a=await p.evaluate(()=>{window.collect=false;drive.clear();drive.pause(true);return {metrics,samples}});
  if(a.metrics.failure||!a.samples.every(s=>Number.isFinite(s.pitch)))throw Error('Vehicle worker lost');
  const paused=await p.evaluate(()=>frames);
  const times=a.samples.slice(1).map((s,i)=>s.now-a.samples[i].now).sort((a,b)=>a-b);
  a.summary=[.5,.95,.99].map(q=>times[Math.ceil(q*times.length)-1]);console.log('interval',a.summary);
  fs.writeFileSync(path.join(out,'quality-'+level+'.json'),JSON.stringify(a,null,2));
  await p.waitForTimeout(330);if(paused!==await p.evaluate(()=>frames))throw Error('Frames advanced on pause');
  await p.evaluate(()=>{drive.reset();drive.pause(false)});
 }
 if(level===2&&opt.includes('video')){
  await p.evaluate(async()=>{
    drive.reset();drive.setCamera('chase');drive.setNight(false);
    const canvas=document.querySelector('canvas.od-live');
    const mimeType=['video/mp4;codecs=avc1.42001f','video/mp4;codecs=avc1.4d002a','video/webm;codecs=vp9'].find(t=>MediaRecorder.isTypeSupported(t));
    const rec=new MediaRecorder(canvas.captureStream(30),{mimeType,videoBitsPerSecond:10000000});
    const chunks=[];rec.ondataavailable=e=>chunks.push(e.data);
    window.video=new Promise(resolve=>rec.onstop=()=>{const f=new FileReader();f.onload=()=>resolve(f.result);f.readAsDataURL(new Blob(chunks,{type:mimeType}));});
    window.samples=[];window.collect=true;rec.start();
    const wait=n=>new Promise(r=>setTimeout(r,n));
    await wait(600);drive.input('forward',true);await wait(2140);drive.input('left',true);await wait(185);
    drive.input('left',false);drive.input('right',true);await wait(211);drive.input('right',false);await wait(190);
    drive.setCamera('driver');await wait(1680);drive.setCamera('cockpit');await wait(1280);
    drive.setCamera('chase');await wait(850);drive.input('forward',false);drive.input('brake',true);
    await wait(2270);drive.clear();await wait(520);rec.stop();window.collect=false;
  });
  const a=await p.evaluate(async()=>({video:await window.video,samples,metrics}));const ext=a.video.includes('video/mp4')?'mp4':'webm';
  console.log('video',ext,a.samples.length,a.samples.at(-1).speed,Math.max(...a.samples.map(s=>s.speed)),Math.min(...a.samples.map(s=>s.steering)));
  fs.writeFileSync(path.join(out,'DesMou-045-drive.'+ext),Buffer.from(a.video.split(',')[1],'base64'));delete a.video;
  fs.writeFileSync(path.join(out,'trace.json'),JSON.stringify(a));
 }
 }
 await p.evaluate(()=>{drive.close();ctl.abort()});await p.close();
 }
 }finally{if(b)await b.close();child.stdin.end()}})().catch(e=>{console.error(e);process.exitCode=1})
