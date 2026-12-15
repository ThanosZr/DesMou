'use strict';
const fs = require('node:fs'), assert = require('node:assert/strict');
const {chromium} = require('playwright');
const {origin,secret,exam,tex} = JSON.parse(fs.readFileSync(0,'utf8'));

async function run(){
  const browser=await chromium.launch({channel:'chrome',headless:true});
  try {
    const errors=[];
    const context=await browser.newContext({viewport:{width:1440,height:910},reducedMotion:'reduce'});
    await context.route('**/*',r=>r.request().url().startsWith(origin+'/')?r.continue():r.abort());
    async function open(){
      const p=await context.newPage();
      p.setDefaultTimeout(9000);
      p.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
      await p.goto(origin+'/#'+secret+':en');
      await p.waitForFunction(()=>settingsLoaded&&connected&&!!data?.snapshot);
      await p.evaluate(e=>studyOpen(document,e.solutions[0],e),exam);
      await p.locator('.study-try').click();
      assert(await p.locator('[data-study-steps]').isHidden());
      assert(await p.locator('[data-study-attempt]').evaluate(n=>n===document.activeElement));
      return p;
    }
    const a=await open(), b=await open();
    const draft=p=>p.locator('[data-study-attempt]');
    const note=p=>p.locator('[data-study-note]').first();
    const save=async(input,text)=>{await input.fill(text);await input.press('Control+s')};
    await save(draft(a),'secret-answer-a');
    await a.locator('.study-attempt [role=status]').filter({hasText:'Saved on this revision.'}).waitFor();
    await save(draft(b),'secret-answer-b');
    await b.locator('.study-attempt [role=status]').filter({hasText:'another window'}).waitFor();
    assert.equal(await draft(b).inputValue(),'secret-answer-b');
    assert(await a.locator('[data-study-steps]').isHidden());
    await a.locator('[data-study-reveal]').click();
    await save(note(a),'revision one');
    await a.locator('[data-study-step] [role=status]').filter({hasText:'Saved on this revision.'}).waitFor();
    await b.getByRole('button',{name:'Read saved draft'}).click();
    await b.locator('.study-attempt pre').filter({hasText:'secret-answer-a'}).waitFor();
    assert.equal(await draft(b).inputValue(),'secret-answer-b');
    b.on('dialog',d=>d.accept());
    await b.locator('dialog[data-study]').getByRole('button',{name:'Close',exact:true}).click();
    await b.evaluate(()=>workspaceOpen('docs'));
    const search=b.locator('[data-docs-find]').last();
    await search.waitFor();
    await b.waitForFunction(()=>!!docsList);
    await search.fill('secret-answer');
    await search.press('Enter');
    await b.waitForFunction(()=>!!docsFind.result?.documents&&!!docsFind.result?.notes);
    assert.equal(await b.locator('[data-docs-hit],[data-docs-study]').count(),0);
    await search.fill('revision one');
    await search.press('Enter');
    const req=b.waitForResponse(r=>r.url().endsWith('/study/notes'));
    await b.locator('[data-docs-study] button').first().click();
    assert.deepEqual(Object.keys(await (await req).json()).sort(),['id','notes','revision']);
    const copy=b.getByRole('button',{name:'Copy to Documents'});
    await copy.waitFor();
    const write=a.waitForResponse(r=>r.url().endsWith('/study/note'));
    await save(note(a),'revision two');
    assert.equal((await write).status(),200);
    const conflict=b.waitForResponse(r=>r.url().endsWith('/study/document'));
    await copy.click();
    assert.equal((await conflict).status(),409);
    await b.waitForFunction(()=>document.activeElement?.hasAttribute('data-read-notes'));
    assert(await copy.isDisabled());
    await b.locator('[data-read-notes]').click();
    await b.locator('.study-library-notes pre').filter({hasText:'revision two'}).waitFor();
    await copy.click();
    await b.locator('[data-study-library-dialog]').waitFor({state:'detached'});
    for(let i=0;i<8;i++){
      await b.locator('#k-courses-tab').waitFor();
      await b.locator('#k-courses-tab').press('Enter');
      await b.locator('.layout.k-side-open').waitFor();
      await b.waitForFunction(()=>document.activeElement===document.querySelector('#query'));
      await b.keyboard.press('Escape');
      await b.locator('.layout.k-side-open').waitFor({state:'detached'});
    }
    await b.evaluate(id=>docsOpenEditor(id),tex);
    await b.locator('[data-dt-open=cover]').last().click();
    await b.locator('[data-dt-cover=author]').fill('Α. Φοιτητής & Σία');
    await b.locator('[data-dt-cover-save]').click();
    await b.waitForFunction(()=>[...document.querySelectorAll('.docs-source')].some(s=>s.value.includes('Α. Φοιτητής \\& Σία')));
    await b.locator('#k-courses-tab').press('Enter');
    await b.locator('#k-courses-pin').click();
    await b.waitForFunction(()=>settingsValue.workspace.courses_panel==='pinned');
    const tab=b.locator('#left [data-view]').first();
    const r=await tab.boundingBox();
    await b.mouse.move(r.x+10,r.y+r.height/2);
    await b.mouse.down();
    assert(await b.evaluate(()=>{const d=dockDrag;render();return !!d&&d===dockDrag&&d.el.hasPointerCapture(d.pointer)}));
    await b.mouse.move(r.x+80,r.y+80,{steps:5});
    await b.keyboard.press('Escape');
    await b.mouse.up();
    assert(await b.evaluate(()=>!dockDrag));
    assert.deepEqual(errors,[]);
    console.log('Chrome passed two windows, attempt first, conflict, private query, guarded copy, 8 drawer cycles, cover and drag capture.');
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e.stack);process.exitCode=1});
