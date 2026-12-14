'use strict';
// See tools.study_paint. Timings use two animation callbacks after a DOM
// mutation so a presentation opportunity has elapsed. No application telemetry.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {chromium}=require('playwright');
const {origin,secret}=JSON.parse(fs.readFileSync(0,'utf8'));
async function main(){
    const browser=await chromium.launch({channel:'chrome',headless:true});
    try{
        const page=await browser.newPage({viewport:{width:1440,height:910},reducedMotion:'reduce'});
        const errors=[];
        page.on('pageerror',e=>errors.push(e.message));
        await page.route('**/*',r=>r.request().url().startsWith(origin+'/')?r.continue():r.abort());
        await page.goto(origin+'/#'+secret+':el');
        await page.waitForFunction(()=>connected&&settingsLoaded===true&&!!data?.snapshot,
            null,{timeout:45000}).catch(()=>{throw Error('Local workspace did not become ready');});
        await page.evaluate(()=>workspaceOpen('docs'));
        const box=page.locator('[data-docs-find]').last();
        await box.waitFor();
        const count=await page.evaluate(async()=>{
            if(!docsList)await docsRefresh();
            return docsList?.documents?.length;
        });
        assert.equal(count,64,'The synthetic document store did not load');
        await box.evaluate(el=>el.scrollIntoView({block:'start'}));
        const values=[];
        for(let i=0;i<35;i++){
            const result=await box.evaluate(input=>new Promise((resolve,reject)=>{
                const area=input.closest('.docs-find').querySelector('.docs-find-results');
                const times={},seen=new Set();
                const stop=setTimeout(()=>reject(Error('Both result groups did not finish')),5000);
                const observer=new MutationObserver(()=>{
                    for(const [name,selector] of [['docs','[data-docs-hit]'],['notes','[data-docs-study]']]){
                        const rows=area.querySelectorAll(selector);
                        if(seen.has(name)||rows.length!==16)continue;
                        seen.add(name);
                        const rect=rows[0].getBoundingClientRect();
                        if(!times.first && rect.height && rect.bottom>0 && rect.top<innerHeight){
                            times.first=performance.now()-start;
                            requestAnimationFrame(()=>requestAnimationFrame(()=>{
                                times.frame=performance.now()-start;
                                finish();
                            }));
                        }
                    }
                    if(seen.size===2 && !times.both)times.both=performance.now()-start;
                    finish();
                });
                function finish(){
                    if(!times.both||!times.frame)return;
                    clearTimeout(stop);observer.disconnect();
                    if(area.textContent.includes('omittedattemptword'))reject(Error('Attempt leaked'));
                    else resolve(times);
                }
                observer.observe(area,{childList:true,subtree:true});
                input.value='συνελιξη';
                const start=performance.now();
                input.dispatchEvent(new KeyboardEvent('keydown',{key:'Enter',bubbles:true,cancelable:true}));
            }));
            if(i>=5)values.push(result);
        }
        const report={browser:browser.version(),samples:values.length,warmup:5};
        for(const key of ['first','frame','both']){
            const xs=values.map(x=>x[key]).sort((a,b)=>a-b);
            report[key]=[.5,.95].map(p=>+xs[Math.ceil(p*xs.length)-1].toFixed(2));
        }
        await box.press('Escape');
        assert.equal(await page.locator('[data-docs-study],[data-docs-hit]').count(),0);
        // Hold one real HTTP response. The early note stays in the same place
        // and keeps keyboard focus even when 16 document matches arrive.
        if(await page.evaluate(()=>typeof docsFindNotes==='function')){
            let release;
            const gate=new Promise(resolve=>{release=resolve;});
            await page.route('**/api/search',async route=>{
                await gate;
                await route.continue();
            });
            try{
                await box.fill('συνελιξη');await box.press('Enter');
                const note=page.locator('[data-docs-study] button').first();
                await note.waitFor({timeout:5000});
                assert.equal(await page.locator('[data-docs-hit]').count(),0);
                await note.focus();
                const top=await note.evaluate(e=>e.getBoundingClientRect().top);
                release();
                await page.locator('[data-docs-hit]').first().waitFor({timeout:5000});
                assert.ok(await note.evaluate((e,y)=>document.activeElement===e&&Math.abs(e.getBoundingClientRect().top-y)<2,top));
                report.noteFocusStable=true;
            }finally{release();}
        }
        assert.deepEqual(errors,[]);
        console.log(JSON.stringify(report));
    }finally{await browser.close();}
}
main().catch(e=>{console.error(e.message);process.exitCode=1;});
