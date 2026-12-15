'use strict';
const fs = require('node:fs'), assert = require('node:assert/strict');
const {chromium} = require('playwright');
const {origin,secret,phase} = JSON.parse(fs.readFileSync(0,'utf8'));
async function main() {
  const b = await chromium.launch({channel:'chrome',headless:true,args:['--autoplay-policy=user-gesture-required']});
  const errors = [];
  try {
    async function open(w, reduce=false, policy=false) {
      const p = await b.newPage({viewport:{width:w,height:w===390?844:920},hasTouch:w===390,
        reducedMotion:reduce?'reduce':'no-preference',colorScheme:'light'});
      p.setDefaultTimeout(11000);
      p.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
      p.on('response',r=>{if(r.status()>=400)console.log(r.status(),new URL(r.url()).pathname)});
      await p.route('**/*',r=>r.request().url().startsWith(origin+'/')?r.continue():r.abort());
      await p.addInitScript(()=>{
        Object.defineProperty(navigator,'webdriver',{get:()=>false});
        window.clocks=[];
        window.gains=[];
        const gain=AudioContext.prototype.createGain;
        AudioContext.prototype.createGain=function(...args){
          const node=gain.apply(this,args);
          gains.push(node);
          return node;
        };
        const original=AudioBufferSourceNode.prototype.start;
        AudioBufferSourceNode.prototype.start=function(...args){
          clocks.push([args[0],args[1],this.buffer.duration,this.buffer.numberOfChannels]);
          return original.apply(this,args);
        };
      });
      if(policy)await p.addInitScript(()=>{
        const play=HTMLMediaElement.prototype.play;
        HTMLMediaElement.prototype.play=function(){
          if(!navigator.userActivation.hasBeenActive)return Promise.reject(new DOMException('Gesture required','NotAllowedError'));
          return play.call(this);
        };
      });
      await p.goto(origin+'/#'+secret+':el');
      await p.waitForSelector('#dm-intro .dm-enter');
      return p;
    }
    const snap=async(p,name)=>{
      if(process.env.DESMOU_SHOTS) {
        await p.waitForTimeout(330);
        await p.screenshot({path:process.env.DESMOU_SHOTS+'/'+name+'.png'});
      }
    };
    const saved=p=>p.waitForFunction(()=>!flightSaving&&!settingsBusy);
    const p=await open(1440);
    const entry=p.locator('#dm-intro'), home=p.locator('.hero');
    if(phase==='restart'){
      await entry.locator('img[src$="toast.png"]').waitFor();
      assert(await entry.locator('.dm-stack').isHidden());
      assert.equal(await p.locator('video').count(),0);
      assert(await p.evaluate(()=>{const w=settingsValue.workspace;return !w.flight_loop&&w.flight_sound&&!w.flight_music&&w.flight_effects}));
      await p.keyboard.press('Enter');
      await home.locator('img[src$="toast.png"]').waitFor();
      if(process.env.DESMOU_HD_FIXTURE)assert(await p.evaluate(()=>settingsValue.workspace.flight_hd));
      console.log('Restart persisted photo, mode, sound, channels and repeat.');
      return;
    }
    await p.waitForFunction(()=>document.querySelector('#dm-intro video')?.currentTime>.4);
    assert(await entry.locator('.flight-sound').isVisible());
    assert(await entry.locator('.flight-loop').isVisible());
    assert.equal(await entry.locator('.flight-panel').isVisible(),false);
    assert.equal(await p.locator('video').count(),1);
    await snap(p,'entry-closed');
    await p.keyboard.press('Tab');
    assert(await entry.locator('.flight-toggle').evaluate(n=>n===document.activeElement));
    await p.keyboard.press('Enter');
    await snap(p,'entry-open');
    const activate=(parent,id)=>parent.locator('.flight-'+id).click();
    const mix=()=>p.evaluate(()=>gains.slice(-2).map(g=>g.gain.value));
    await activate(entry,'music');
    await p.waitForFunction(()=>clocks.length>=2);
    const clocks=await p.evaluate(()=>window.clocks.slice(0,2));
    assert.deepEqual(clocks[0],clocks[1]);
    assert.deepEqual(clocks[0].slice(2),[30,2]);
    assert.deepEqual(await mix(),[1,0]);
    await activate(entry,'sound');
    assert.equal(await entry.locator('.flight-music').getAttribute('aria-pressed'),'false');
    await activate(entry,'sound');
    assert.deepEqual(await mix(),[1,0]);
    await activate(entry,'effects');
    assert.deepEqual(await mix(),[1,1]);
    await activate(entry,'music');
    assert.deepEqual(await mix(),[0,1]);
    const beforeRepeat=await entry.locator('video').evaluate(v=>v.currentTime);
    await activate(entry,'loop');
    assert(await entry.locator('video').evaluate((v,t)=>!v.loop&&!v.paused&&v.currentTime>=t,beforeRepeat));
    await saved(p);
    await p.keyboard.press('Escape');
    assert(await entry.locator('.flight-panel').isHidden());
    await entry.locator('.dm-enter').click();
    await home.locator('video.is-playing').waitFor();
    await snap(p,'home-closed');
    await activate(home,'toggle');
    await snap(p,'home-open');
    await activate(home,'play');
    const v=home.locator('video');
    const pos=await v.evaluate(v=>v.currentTime);
    assert(pos>0 && await v.evaluate(v=>v.paused&&!v.loop&&v.muted));
    await p.evaluate(()=>{const tab=dockTabs().find(t=>t.kind==='home');dockUnmount(tab.id);render()});
    await p.waitForTimeout(400);
    assert(Math.abs(await v.evaluate(v=>v.currentTime)-pos)<.08);
    if(await home.locator('.flight-panel').isHidden())await activate(home,'toggle');
    await activate(home,'play');
    await v.evaluate(v=>v.currentTime=v.duration-.35);
    await home.locator('img[src$="toast.png"]').waitFor();
    assert(await v.evaluate(v=>v.ended));
    await activate(home,'loop');
    assert(await v.evaluate(v=>v.paused && v.currentTime>29));
    await activate(home,'loop');
    assert(await v.evaluate(v=>v.paused && v.currentTime>29));
    await activate(home,'play');
    await p.waitForFunction(()=>{const v=document.querySelector('.hero video');return !v.paused&&v.currentTime<2});
    if (process.env.DESMOU_HD_FIXTURE) {
      await v.evaluate(v=>v.currentTime=12);
      await activate(home,'play');
      const held=await v.evaluate(v=>v.currentTime);
      const verifySize=async width=>{
        await p.waitForFunction(w=>{const v=document.querySelector('.hero video');return v.videoWidth===w&&v.readyState>=2&&!v.seeking},width);
        assert(await v.evaluate((v,t)=>v.muted&&v.paused&&!v.loop&&Math.abs(v.currentTime-t)<.1,held));
      };
      await home.locator('.flight-file').setInputFiles({name:'wrong.mp4',mimeType:'video/mp4',buffer:Buffer.from('bad')});
      await p.waitForFunction(()=>flightHD.error==='file');
      await p.route('**/api/flight-hd/install',r=>r.fulfill({status:503,body:'{}'}),{times:1});
      await activate(home,'hd');
      await p.waitForFunction(()=>flightHD.error==='network');
      await verifySize(1280);
      await activate(home,'hd');
      await verifySize(1920);
      assert.equal(await home.locator('.flight-download').getAttribute('download'),'DesMou-Sirtaki-Final.mp4');
      const download=p.waitForEvent('download');
      await activate(home,'download');
      const path=await (await download).path();
      const sum=require('node:crypto').createHash('sha256');
      for await(const data of fs.createReadStream(path))sum.update(data);
      assert.equal(sum.digest('hex'),'dce252cb955e8856dc6dbaf1f13caeccc9c19cd1ceb85371634d9ecd52320445');
      await snap(p,'home-hd');
      await activate(home,'standard');
      await verifySize(1280);
      await activate(home,'hd');
      await verifySize(1920);
      await activate(home,'play');
      await p.waitForFunction(t=>document.querySelector('.hero video').currentTime>t+.2,held);
      await activate(home,'standard');
      await p.waitForFunction(t=>{const v=document.querySelector('.hero video');return v.videoWidth===1280&&!v.paused&&v.currentTime>t},held);
      await activate(home,'hd');
      await p.waitForFunction(t=>{const v=document.querySelector('.hero video');return v.videoWidth===1920&&!v.paused&&v.currentTime>t},held);
      await saved(p);
      console.log('Verified local master, paused and playing 720p / 1080p switching.');
    }
    await activate(home,'toggle');
    await home.locator('.flight-stop').click();
    assert(await v.evaluate(v=>v.paused));
    await home.locator('img[src$="toast.png"]').waitFor();
    assert(await home.locator('.flight-stop').isHidden());
    await snap(p,'stopped');
    await activate(home,'toggle');
    await activate(home,'photo');
    assert(await v.evaluate(v=>v.paused));
    await activate(home,'toast');
    await saved(p);
    await activate(home,'film');
    await saved(p);
    await p.close();
    const denied=await open(1440,false,true);
    await denied.locator('#dm-intro .flight-toggle').click();
    assert(await denied.locator('#dm-intro video').evaluate(v=>v.paused));
    await denied.locator('#dm-intro .flight-play').click();
    await denied.waitForFunction(()=>document.querySelector('#dm-intro video')?.currentTime>.1);
    await denied.locator('#dm-intro .flight-toggle').click();
    await denied.locator('#dm-intro .flight-stop').focus();
    await denied.keyboard.press('Enter');
    await denied.locator('#dm-intro img[src$="toast.png"]').waitFor();
    assert(await denied.locator('#dm-intro video').evaluate(v=>v.paused));
    assert(await denied.locator('#dm-intro .dm-enter').isVisible());
    await denied.close();
    const m=await open(390,true);
    const enter=m.locator('#dm-intro'), hero=m.locator('.hero');
    assert.equal(await m.locator('video').count(),0);
    await enter.locator('.flight-toggle').tap();
    for (const width of [320,390]) {
      await m.setViewportSize({width,height:720});
      assert(await enter.locator('.flight-tools').evaluate(el=>el.getBoundingClientRect().left>=0&&el.scrollWidth<=el.clientWidth+1));
    }
    await snap(m,'mobile-video');
    await enter.locator('.flight-play').tap();
    await enter.locator('.flight-toggle').tap();
    await enter.locator('.flight-stop').tap();
    await enter.locator('img[src$="toast.png"]').waitFor();
    await enter.locator('.flight-toggle').tap();
    await enter.locator('.flight-photo').tap();
    await enter.locator('img[src$="toast.png"]').waitFor();
    await enter.locator('.flight-toggle').tap();
    await snap(m,'mobile-entry');
    await enter.locator('.dm-enter').tap();
    await hero.locator('img[src$="toast.png"]').waitFor();
    await hero.locator('.flight-toggle').tap();
    await hero.locator('.flight-panorama').tap();
    await saved(m);
    await snap(m,'mobile-open');
    await hero.locator('.flight-toggle').tap();
    await snap(m,'mobile-closed');
    assert(await hero.locator('.flight-tools').evaluate(t=>t.getBoundingClientRect().bottom<=t.parentNode.querySelector('img').getBoundingClientRect().top));
    assert(await hero.locator('.sky-ibiza-photo').evaluate(i=>Math.abs(i.height-i.width*682/2048)<1));
    await hero.locator('.flight-toggle').tap();
    await hero.locator('.flight-toast').tap();
    await saved(m);
    assert.deepEqual(errors,[]);
    console.log('Chrome passed desktop, touch, keyboard, reduced motion, AV clock, remount, end and replay.');
  } finally {await b.close()}
}
main().catch(e=>{console.error(e.stack);process.exitCode=1});
