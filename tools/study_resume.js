'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict');
const {chromium}=require('playwright');
const {origin,secret,exam,phase}=JSON.parse(fs.readFileSync(0,'utf8'));

async function run(){
    const browser=await chromium.launch({channel:'chrome',headless:true});
    const errors=[];
    try{
        const ctx=await browser.newContext({hasTouch:true,viewport:{width:390,height:844},reducedMotion:'reduce'});
        await ctx.route('**/*',r=>r.request().url().startsWith(origin+'/')?r.continue():r.abort());
        async function open(){
            const p=await ctx.newPage();
            p.setDefaultTimeout(12000);
            p.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
            await p.goto(origin+'/#'+secret+':el');
            await p.waitForFunction(()=>settingsLoaded&&connected&&!!data?.snapshot);
            return p;
        }
        const snap=async(p,name)=>{
            if(process.env.DESMOU_SHOTS)await p.screenshot({path:process.env.DESMOU_SHOTS+'/'+name+'.png'});
        };
        const p=await open();
        for(const width of [320,390,430,768,1440,390]){
            await p.setViewportSize({width,height:844});
            const tab=p.locator('.dock-head .dock-tab[aria-pressed=true]:visible').first();
            await tab.waitFor();
            await tab.focus();
            await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
            const layout=await tab.evaluate(n=>{
                const rect=n.getBoundingClientRect(),box=n.parentElement.getBoundingClientRect();
                const actions=n.closest('.dock-head').querySelector('.dock-actions');
                return {label:n.textContent,left:Math.round(rect.left-box.left),right:Math.round(box.right-rect.right),
                    clipped:n.scrollWidth-n.clientWidth,actions:actions.scrollWidth-actions.clientWidth};
            });
            console.log(width,layout);
            assert(layout.left>=-1&&layout.right>=-1&&layout.clipped<=1&&layout.actions<=1);
            if(width===390)await snap(p,'home');
        }
        const study=q=>q.evaluate(e=>studyOpen(document,e.solutions[0],e),exam);
        await study(p);
        const draft=p.locator('[data-study-attempt]'),auto=p.locator('[data-study-autosave]');
        const state=p.locator('.study-attempt [role=status]');
        await p.locator('.study-try').tap();
        assert(await p.locator('[data-study-steps]').isHidden());
        assert(!(await auto.isChecked()));
        const pdf=p.locator('.study-pdf');
        const ready=async value=>p.locator('.study-pdf[data-pdf-ready="'+value+'"]').waitFor();
        const mark=p.getByRole('button',{name:'Αποθήκευση σελίδας',exact:true});
        if(phase==='first'){
            const b=await open();
            await study(b);
            await b.locator('.study-try').click();
            await draft.fill('Πρώτη δοκιμή');
            await auto.check();
            await state.filter({hasText:'Αποθηκεύτηκε'}).waitFor();
            await b.locator('[data-study-attempt]').fill('άλλο κείμενο');
            await b.locator('[data-study-autosave]').check();
            await b.locator('.study-attempt [role=status]').filter({hasText:'άλλο παράθυρο'}).waitFor();
            assert(await b.locator('[data-study-autosave]').isDisabled());
            assert.equal(await b.locator('[data-study-attempt]').inputValue(),'άλλο κείμενο');
            await b.close();
            // The first acknowledgement cannot mark later edits as saved.
            let saves=0;
            await p.route('**/api/workflow/study/attempt',async r=>{
                saves++;
                const response=await r.fetch();
                if(saves===1)await draft.fill('Ενέργεια = 4/3');
                await r.fulfill({response});
            });
            await draft.fill('Ενέργεια = ');
            await state.filter({hasText:'Αποθηκεύτηκε'}).waitFor();
            assert.equal(saves,2);
            await draft.fill('');
            await p.waitForTimeout(1450);
            assert.equal(saves,2);
            await draft.fill('Ενέργεια = 4/3');
            await snap(p,'attempt');
            await p.locator('.study-pdf-open').click();
            await ready('1:90');
            const number=pdf.locator('[data-pdf=page]');
            await number.fill('768');await number.press('Tab');await ready('768:90');
            await pdf.locator('[data-pdf=in]').click();await ready('768:115');
            await mark.click();
            await p.getByText('Σελιδοδείκτης στη σελίδα 768 · 115%').waitFor();
            assert(await p.locator('[data-study-steps]').isHidden());
            assert(await p.locator('dialog[data-study]').evaluate(d=>d.scrollWidth<=d.clientWidth+1));
            // Simulate process loss without clicking the dialog's save or close controls.
        }else{
            assert.equal(await draft.inputValue(),'Ενέργεια = 4/3');
            await p.locator('.study-pdf-open').click();
            await ready('768:115');
            assert.equal(await pdf.locator('[data-pdf=page]').inputValue(),'768');
            assert.equal(await pdf.locator('[data-pdf=zoom]').inputValue(),'115');
            await snap(p,'resume');
            const viewer=pdf.locator('.pdf-viewport');
            await viewer.scrollIntoViewIfNeeded();
            assert(await viewer.locator('img').evaluate(n=>n.complete&&n.naturalWidth>800));
            await snap(p,'scan');
            await p.getByRole('button',{name:'Αφαίρεση σελιδοδείκτη'}).click();
            await p.getByText('Δεν υπάρχει σελιδοδείκτης.').waitFor();
            await p.keyboard.press('Escape');
            await p.locator('dialog[data-study]').waitFor({state:'detached'});
            await study(p);
            await p.locator('.study-pdf-open').click();
            await ready('1:90');
            // Repeated offline mounts exercise listener, URL and dialog cleanup.
            for(let i=0;i<24;i++){
                await p.keyboard.press('Escape');
                await p.locator('dialog[data-study]').waitFor({state:'detached'});
                await study(p);
                assert.equal(await draft.inputValue(),'Ενέργεια = 4/3');
                assert(!(await auto.isChecked()));
                assert(await p.locator('[data-study-steps]').isHidden());
            }
        }
        assert.deepEqual(errors,[]);
        console.log('Study',phase,'passed.');
    }finally{await browser.close();}
}
run().catch(error=>{console.error(error);process.exitCode=1;});
