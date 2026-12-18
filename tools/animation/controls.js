const {chromium}=require('playwright'),{pathToFileURL}=require('node:url'),assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({channel:'chrome',args:['--disable-gpu','--mute-audio']});
 try{
  const p=await browser.newPage({viewport:{width:1280,height:850}});
  const errors=[];p.on('pageerror',e=>errors.push(String(e)));
  await p.goto(pathToFileURL('demo.html').href);
  console.log('Chrome',browser.version());
  assert.equal(await p.locator('#play').innerText(),'Αναπαραγωγή');
  await p.click('#model');assert.equal(await p.evaluate(()=>simple),false);
  await p.click('#model');assert.equal(await p.evaluate(()=>simple),true);
  const check=await p.evaluate(()=>{
   const fingerprint=()=>canvas.toDataURL();
   frame(3.21);const a=fingerprint();frame(7.7);frame(3.21);
   const stable=a===fingerprint();
   simple=false;frame(3.21);const distinct=a!==fingerprint();
   simple=true;frame(0);return stable&&distinct
  });
  assert(check);
  await p.click('#sound');await p.click('#play');
  await p.waitForTimeout(700);const state=await p.evaluate(()=>[t,ctx.state,buf.duration,running]);
  console.log('Audio and play',state);assert(state[0]>.25&&state[1]==='running'&&state[2]===8&&state[3]);
  await p.click('canvas');assert.equal(await p.evaluate(()=>running),false);
  const position=async a=>p.locator('#seek').evaluate((e,a)=>{e.value=a;e.dispatchEvent(new Event('input'))},a);
  await position(4.65);assert.equal(await p.evaluate(()=>t),4.65);
  await p.click('#play');await p.waitForTimeout(300);await p.click('#sound');
  assert(await p.evaluate(()=>running&&!enabled&&t>4.7));await position(7.82);
  await p.click('#play');await p.waitForTimeout(600);assert.equal(await p.evaluate(()=>t),8);
  await p.click('#again');await p.waitForTimeout(260);assert(await p.evaluate(()=>t<1&&running));
  await p.click('canvas');assert.deepEqual(errors,[]);
  console.log('Pause, seek, mute, ending and replay OK')
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exit(1)})
