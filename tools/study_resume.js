'use strict';
const fs=require('node:fs'),assert=require('node:assert/strict');
const {chromium}=require('playwright');
const {origin,secret,exam,phase,target,expected}=JSON.parse(fs.readFileSync(0,'utf8'));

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
            await p.waitForFunction(recovered=>settingsLoaded&&connected&&(recovered||!!data?.snapshot),phase==='recovered'||phase==='sparse');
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
        if(phase==='sparse'){
            const routes=[];
            p.on('request',r=>{if(r.url().includes('/study/'))routes.push(r.url().split('/').pop());});
            await p.setViewportSize({width:320,height:345});
            await p.evaluate(()=>studyDrafts(document));
            const dialog=p.locator('.study-drafts');
            const button=name=>dialog.getByRole('button',{name,exact:true});
            const older=button('Παλαιότερες μελέτες'),back=button('Νεότερη ομάδα');
            const read=button('Ανάγνωση αποθηκευμένου προχείρου');
            const at=async n=>{
                await dialog.getByText('Org/Sandbox · course/'+n+'.md',{exact:true}).waitFor();
                assert((await read.getAttribute('aria-describedby')).split(' ').length===3);
                assert(!(await dialog.textContent()).includes('private-'));
            };
            await at(160);
            await older.press('Enter');
            await dialog.getByText('Συνέχισε στις παλαιότερες μελέτες.',{exact:false}).waitFor();
            assert.equal(routes.length,9);
            assert(await older.evaluate(b=>b===document.activeElement));
            await p.route('**/study/drafts',r=>r.fulfill({status:503,json:{error:'offline'}}),{times:1});
            await older.press('Enter');
            await button('Νέα προσπάθεια').press('Enter');
            await at(12);
            assert(routes.every(r=>r==='drafts'));
            await read.press('Enter');
            const region=dialog.getByRole('region',{name:'Δική μου λύση'});
            await region.waitFor();
            assert((await region.textContent()).startsWith('private-12'));
            assert(!await region.evaluate(n=>!!n.closest('[aria-live],[role=status],[role=alert]')));
            assert(!await dialog.getByText('Φόρτωση…',{exact:true}).count());
            await region.press('End');
            await snap(p,'sparse');
            assert(await dialog.evaluate(d=>{
                const r=d.querySelector('header button').getBoundingClientRect();
                return r.top>=0&&r.bottom<=innerHeight&&d.scrollWidth<=d.clientWidth+1;
            }));
            await button('Ανανέωση λίστας').press('Enter');
            await at(12);
            await back.press('Enter');
            await dialog.getByText('Συνέχισε στις παλαιότερες μελέτες.',{exact:false}).waitFor();
            await back.press('Enter');
            await at(160);
            // A late reply cannot pull the reader back from Close.
            let release;
            const hold=new Promise(r=>{release=r;});
            await p.route('**/study/draft',async r=>{await hold;await r.continue();});
            const request=p.waitForRequest('**/study/draft');
            await read.press('Enter');await request;
            const close=button('Κλείσιμο');
            await close.focus();release();
            await region.waitFor();
            assert(await close.evaluate(b=>b===document.activeElement));
            await p.keyboard.press('Escape');
            await dialog.waitFor({state:'detached'});
            assert.deepEqual(errors,[]);
            console.log('Sparse draft navigation, retry, keyboard, refresh and delayed focus passed.');
            return;
        }
        if(phase==='recovered'){
            const routes=[];
            p.on('request',r=>{if(r.url().includes('/study/'))routes.push(r.url().split('/').pop());});
            await p.evaluate(()=>workspaceOpen('docs'));
            await p.locator('[data-study-library]').last().click();
            const parent=p.locator('[data-study-library-dialog]');
            await parent.locator('[data-study-drafts]').click();
            const box=p.locator('dialog.study-drafts'),row=box.locator('article');
            await row.waitFor();
            assert.equal(await row.locator('code').textContent(),exam.solutions[0].sha);
            const saved='Ενέργεια = 4/3';
            assert(!(await parent.textContent()).includes(saved));
            assert(!(await box.textContent()).includes(saved));
            assert.deepEqual(routes,['search','drafts']);
            await row.getByRole('button',{name:'Ανάγνωση αποθηκευμένου προχείρου'}).click();
            await row.locator('pre').waitFor();
            assert.equal(await row.locator('pre').textContent(),saved);
            assert(await row.locator('pre').evaluate(n=>n===document.activeElement));
            assert.equal(await box.locator('input,textarea,a').count(),0);
            for(const width of [320,390,768,1440]){
                await p.setViewportSize({width,height:844});
                assert(await box.evaluate(n=>n.scrollWidth<=n.clientWidth+1));
                if(width===390)await snap(p,'recovered');
            }
            await row.getByRole('button',{name:'Απόκρυψη προχείρου'}).click();
            assert(!(await box.textContent()).includes(saved));
            await p.keyboard.press('Escape');
            await box.waitFor({state:'detached'});
            assert(await parent.isVisible());
            assert.deepEqual(routes,['search','drafts','draft']);
            assert.deepEqual(errors,[]);
            await p.keyboard.press('Escape');
            await parent.waitFor({state:'detached'});
            // Force a missing published source through the ordinary study button.
            await p.route('**/study/open',r=>r.fulfill({status:404,json:{error:'missing'}}));
            await p.evaluate(e=>studyButton(e.solutions[0],e).click(),exam);
            await box.waitFor();
            assert.equal(await box.locator('article').count(),0);
            assert.deepEqual(routes,['search','drafts','draft','open']);
            await box.getByRole('button',{name:'Τα πρόχειρά μου',exact:true}).click();
            await row.waitFor();
            assert(!(await box.textContent()).includes(saved));
            let finish;
            const hold=new Promise(resolve=>{finish=resolve;});
            await p.route('**/study/draft',async r=>{await hold;await r.continue();});
            const pending=p.waitForRequest('**/study/draft');
            await row.getByRole('button',{name:'Ανάγνωση αποθηκευμένου προχείρου'}).click();
            await pending;
            await row.getByRole('button',{name:'Απόκρυψη προχείρου'}).click();
            const late=p.waitForResponse('**/study/draft');
            finish();
            await (await late).finished();
            await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
            assert(!(await box.textContent()).includes(saved));
            assert.deepEqual(errors,[]);
            await p.unroute('**/study/draft');
            await row.getByRole('button',{name:'Ανάγνωση αποθηκευμένου προχείρου'}).click();
            await row.getByRole('button',{name:'Επεξεργασία προχείρου'}).press('Enter');
            const editor=p.locator('dialog.study-edit'),input=editor.locator('textarea');
            await p.setViewportSize({width:320,height:345});
            assert.equal(await input.inputValue(),saved);
            assert(await input.evaluate(n=>n===document.activeElement));
            assert(await editor.evaluate(n=>n.scrollWidth<=n.clientWidth+1&&n.querySelector('section').scrollWidth<=n.clientWidth+1));
            await input.fill('Ενέργεια = 4/3 + 0');
            p.once('dialog',d=>d.dismiss());
            await input.press('Escape');
            assert(await editor.isVisible());
            const save=editor.getByRole('button',{name:'Αποθήκευση προχείρου',exact:true});
            assert(await save.evaluate(n=>{
                const rect=n.getBoundingClientRect();
                return rect.height>=40&&rect.bottom<=innerHeight&&rect.top>=0;
            }));
            await snap(p,'edit-draft');
            const sent=p.waitForResponse('**/study/edit');
            await input.press('Control+s');
            const response=await (await sent).json();
            assert.deepEqual(Object.keys(response).sort(),['revision','text']);
            await editor.getByText('Αποθηκεύτηκε σε αυτή την έκδοση.').waitFor();
            await input.press('Escape');
            await editor.waitFor({state:'detached'});
            await row.getByRole('button',{name:'Ανάγνωση αποθηκευμένου προχείρου'}).press('Enter');
            await row.getByText('Ενέργεια = 4/3 + 0',{exact:true}).waitFor();
            assert.deepEqual(errors,[]);
            await p.keyboard.press('Escape');
            await box.waitFor({state:'detached'});
            await p.locator('[data-study-library]').last().click();
            await parent.getByRole('button',{name:'Ανάγνωση σημειώσεων'}).press('Enter');
            await parent.getByRole('button',{name:/Επεξεργασία σημείωσης/}).press('Enter');
            assert.equal(await input.inputValue(),'Πριν την επαναφορά');
            await input.fill('Μετά την επαναφορά');
            await input.press('Control+s');
            await editor.getByText('Αποθηκεύτηκε σε αυτή την έκδοση.').waitFor();
            await input.press('Escape');
            await editor.waitFor({state:'detached'});
            await parent.getByRole('button',{name:'Ανάγνωση σημειώσεων'}).press('Enter');
            await parent.locator('pre').filter({hasText:'Μετά την επαναφορά'}).waitFor();
            assert(!(await parent.textContent()).includes(saved));
            assert.deepEqual(errors,[]);
            console.log('Restored and edited draft and note without board, cache or source.');
            return;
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
            // A failed bookmark read must not disable the PDF or allow blind writes.
            await b.route('**/study/page',r=>r.fulfill({status:503,json:{error:'offline'}}),{times:1});
            await b.locator('.study-pdf-open').click();
            await b.locator('.study-pdf[data-pdf-ready="1:90"]').waitFor();
            const stale=b.getByRole('button',{name:'Αποθήκευση σελίδας',exact:true});
            assert(await stale.isDisabled());
            await b.getByRole('button',{name:'Ανανέωση σελιδοδείκτη'}).click();
            await b.getByText('Δεν υπάρχει σελιδοδείκτης.').waitFor();
            assert(await stale.isEnabled());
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
            await number.fill(String(target));await number.press('Tab');await ready(target+':90');
            await pdf.locator('[data-pdf=in]').click();await ready(target+':115');
            await mark.click();
            await p.getByText('Σελιδοδείκτης στη σελίδα '+target+' · 115%').waitFor();
            const conflict=b.waitForResponse('**/study/page');
            await stale.click();
            assert.equal((await conflict).status(),409);
            await b.getByText('Ο σελιδοδείκτης άλλαξε',{exact:false}).waitFor();
            const jump=b.getByRole('button',{name:'Μετάβαση στον σελιδοδείκτη'});
            const rasters=[];
            b.on('request',r=>{if(r.url().endsWith('/pdf-preview'))rasters.push(r.postDataJSON());});
            await b.route('**/api/pdf-preview',r=>r.fulfill({status:503,json:{}}),{times:1});
            await jump.press('Enter');
            await b.locator('.study-pdf[data-pdf-error="status:503"]').waitFor();
            assert(await stale.isDisabled());
            assert.deepEqual(rasters.map(r=>[r.page,r.zoom]),[[target,115]]);
            await b.locator('.study-pdf [data-pdf=retry]').click();
            await b.locator('.study-pdf[data-pdf-ready="'+target+':115"]').waitFor();
            assert(await jump.isDisabled());
            const back=b.getByRole('button',{name:'Επιστροφή στην προηγούμενη θέση'});
            await back.press('Enter');
            await b.locator('.study-pdf[data-pdf-ready="1:90"]').waitFor();
            assert(await back.isDisabled());
            await jump.press('Enter');
            await b.locator('.study-pdf[data-pdf-ready="'+target+':115"]').waitFor();
            assert.deepEqual(rasters.map(r=>[r.page,r.zoom]),[[target,115],[target,115],[1,90],[target,115]]);
            await b.getByRole('button',{name:'Στην εκφώνηση PDF'}).tap();
            assert(await b.locator('.study-pdf .pdf-viewport').evaluate(n=>n===document.activeElement));
            await b.getByRole('button',{name:'Στο κείμενό μου'}).tap();
            assert(await b.locator('[data-study-attempt]').evaluate(n=>n===document.activeElement));
            assert.equal(await b.locator('[data-study-attempt]').inputValue(),'άλλο κείμενο');
            assert(await b.locator('[data-study-steps]').isHidden());
            await b.close();
            assert(await p.locator('[data-study-steps]').isHidden());
            assert(await p.locator('dialog[data-study]').evaluate(d=>d.scrollWidth<=d.clientWidth+1));
            await p.locator('[data-study-reveal]').click();
            const step=p.locator('[data-study-step]').first();
            const note=step.locator('textarea');
            await note.fill('Πριν την επαναφορά');
            await note.press('Control+s');
            await step.getByText('Αποθηκεύτηκε σε αυτή την έκδοση.').waitFor();
            await p.getByRole('button',{name:'Στην εκφώνηση PDF'}).press('Enter');
            await p.getByRole('button',{name:'Στο κείμενό μου'}).press('Enter');
            assert(await note.evaluate(n=>n===document.activeElement));
            await p.locator('[data-study-reveal]').click();
            await p.getByRole('button',{name:'Στο κείμενό μου'}).press('Enter');
            assert(await draft.evaluate(n=>n===document.activeElement));
            assert(await p.locator('[data-study-steps]').isHidden());
            // Simulate process loss without clicking the dialog's save or close controls.
        }else{
            assert.equal(await draft.inputValue(),'Ενέργεια = 4/3');
            const preview=p.waitForResponse(r=>r.url().endsWith('/api/pdf-preview')&&r.status()===200);
            await p.locator('.study-pdf-open').click();
            await ready(target+':115');
            assert.equal(await pdf.locator('[data-pdf=page]').inputValue(),String(target));
            assert.equal(await pdf.locator('[data-pdf=zoom]').inputValue(),'115');
            await snap(p,'resume-'+target);
            await p.setViewportSize({width:320,height:345});
            const bar=p.locator('.study-bookmark');
            assert(await bar.evaluate(n=>n.scrollWidth<=n.clientWidth+1&&
                [...n.querySelectorAll('button')].every(b=>b.offsetHeight>=40)));
            await p.setViewportSize({width:390,height:844});
            const viewer=pdf.locator('.pdf-viewport');
            await viewer.scrollIntoViewIfNeeded();
            const raster=await viewer.locator('img').evaluate(n=>[n.complete,n.naturalWidth,n.naturalHeight]);
            assert.deepEqual(raster,target===768?[true,913,1292]:[true,154,307]);
            const digest=require('node:crypto').createHash('sha256').update(await (await preview).body()).digest('hex');
            assert.equal(digest,expected);
            await snap(p,target===768?'scan':'rotated');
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
