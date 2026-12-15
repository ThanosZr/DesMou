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
      console.log('Restart persisted photo, mode, sound, channels and repeat.');
      return;
    }
    await p.waitForFunction(()=>document.querySelector('#dm-intro video')?.currentTime>.4);
    assert.equal(await p.locator('video').count(),1);
    await snap(p,'entry-closed');
    await p.keyboard.press('Tab');
    assert(await entry.locator('.flight-toggle').evaluate(n=>n===document.activeElement));
    await p.keyboard.press('Enter');
    await snap(p,'entry-open');
    const activate=(parent,id)=>parent.locator('.flight-'+id).click();
    await activate(entry,'sound');
    await p.waitForFunction(()=>clocks.length>=2);
    const clocks=await p.evaluate(()=>window.clocks.slice(0,2));
    assert.deepEqual(clocks[0],clocks[1]);
    assert.deepEqual(clocks[0].slice(2),[30,2]);
    await activate(entry,'music');
    await activate(entry,'loop');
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
    await activate(home,'replay');
    await p.waitForFunction(()=>{const v=document.querySelector('.hero video');return !v.paused&&v.currentTime<2});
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
    await denied.close();
    const m=await open(390,true);
    const enter=m.locator('#dm-intro'), hero=m.locator('.hero');
    assert.equal(await m.locator('video').count(),0);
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
main().catch(e=>{console.error(e.message);process.exitCode=1});
