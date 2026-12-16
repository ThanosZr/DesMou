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
    const compare=b.getByRole('button',{name:'Read saved draft',exact:true});
    const apply=b.getByRole('button',{name:'Use saved text',exact:true});
    const reads=[],writes=[];
    b.on('request',r=>{
      if(r.url().endsWith('/study/read'))reads.push(r.postDataJSON());
      if(r.url().endsWith('/study/attempt')||r.url().endsWith('/study/note'))writes.push(r.url());
    });
    const first=b.waitForResponse('**/study/read');
    await compare.click();
    assert.deepEqual(Object.keys(await (await first).json()).sort(),['revision','text']);
    await b.locator('.study-attempt pre').filter({hasText:'secret-answer-a'}).waitFor();
    assert.equal(await draft(b).inputValue(),'secret-answer-b');
    assert.equal(reads[0].field,'attempt');
    await draft(b).press('Control+s');
    b.once('dialog',d=>d.dismiss());
    await apply.click();
    assert.equal(await draft(b).inputValue(),'secret-answer-b');
    assert.equal(reads.length,1);
    const acceptDialog=d=>d.accept();
    b.on('dialog',acceptDialog);
    let releaseApply;
    const holding=new Promise(resolve=>{releaseApply=resolve;});
    await b.route('**/study/read',async r=>{await holding;await r.continue();},{times:1});
    const applying=b.waitForRequest('**/study/read');
    await apply.click();
    await applying;
    await draft(b).fill('edited while waiting');
    releaseApply();
    await compare.waitFor();
    assert.equal(await draft(b).inputValue(),'edited while waiting');
    await compare.click();
    await apply.waitFor();
    const update=a.waitForResponse('**/study/note');
    await save(note(a),'intervening note');
    assert.equal((await update).status(),200);
    const changed=b.waitForResponse('**/study/read');
    await apply.click();
    assert.equal((await changed).status(),409);
    await compare.waitFor();
    assert.equal(await draft(b).inputValue(),'edited while waiting');
    await compare.click();
    await apply.press('Enter');
    await b.locator('.study-attempt [role=status]').filter({hasText:'Saved version loaded'}).waitFor();
    assert.equal(await draft(b).inputValue(),'secret-answer-a');
    assert(await draft(b).evaluate(n=>n===document.activeElement));
    assert(await b.locator('[data-study-steps]').isHidden());
    assert(reads.at(-1).expected);
    assert.deepEqual(writes,[]);
    const back=a.waitForResponse('**/study/note');
    await save(note(a),'revision one');
    assert.equal((await back).status(),200);
    await b.locator('[data-study-reveal]').click();
    await save(note(b),'local note');
    await b.getByRole('button',{name:'Read saved note',exact:true}).click();
    await apply.waitFor();
    assert.equal(reads.at(-1).field,Number(await note(b).getAttribute('data-study-note')));
    await draft(b).fill('unsaved in the other field');
    await apply.click();
    await b.locator('.study-notes [role=status]').filter({hasText:'Saved version loaded'}).waitFor();
    assert.equal(await note(b).inputValue(),'revision one');
    assert.equal(await draft(b).inputValue(),'unsaved in the other field');
    assert.equal(writes.length,1); // only the rejected save
    console.log('Field recovery passed cancellation, typing during read, 409, isolated note and draft.');
    // Model a missing native dialog cancel only for the note. For the draft
    // use an ordinary Escape. Both paths must ask once before discarding.
    b.off('dialog',acceptDialog);
    const prompts=[];
    b.on('dialog',d=>{
      prompts.push(d.type());
      return prompts.length===1?d.dismiss():d.accept();
    });
    const studyDialog=b.locator('dialog[data-study]');
    await b.setViewportSize({width:320,height:345});
    await note(b).focus();
    const ax=await context.newCDPSession(b);
    try {
      const {nodes}=await ax.send('Accessibility.getFullAXTree');
      const fields=nodes.filter(n=>!n.ignored&&n.role.value==='textbox');
      assert(fields.some(n=>n.name.value==='Markdown'));
      assert(fields.some(n=>n.name.value==='Note for this step'&&
        n.properties.some(p=>p.name==='focused'&&p.value.value)));
    } finally { await ax.detach(); }
    await studyDialog.evaluate(n=>n.addEventListener('keydown',e=>{
      if(e.key==='Escape'&&e.target.hasAttribute('data-study-note'))e.preventDefault();
    }));
    await note(b).evaluate(n=>{
      for(const props of [{isComposing:true},{repeat:true},{ctrlKey:true}]){
        n.dispatchEvent(new KeyboardEvent('keydown',{key:'Escape',bubbles:true,cancelable:true,...props}));
      }
    });
    assert.deepEqual(prompts,[]);
    await note(b).press('Escape');
    assert.deepEqual(prompts,['confirm']);
    assert(await studyDialog.isVisible());
    assert(await note(b).evaluate(n=>n===document.activeElement));
    assert.equal(await draft(b).inputValue(),'unsaved in the other field');
    assert.equal(await note(b).inputValue(),'revision one');
    await draft(b).press('Escape');
    assert.deepEqual(prompts,['confirm','confirm']);
    await studyDialog.waitFor({state:'detached'});
    await b.setViewportSize({width:1440,height:910});
    console.log('Escape asked once with native cancel suppressed on the note and normally on the draft.');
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
    const show=b.getByRole('button',{name:'My saved drafts',exact:true});
    await show.click();
    const sheet=b.locator('dialog.study-drafts'),read=sheet.getByRole('button',{name:'Read saved draft'});
    await read.waitFor();
    assert(!(await sheet.textContent()).includes('secret-answer'));
    const write=a.waitForResponse(r=>r.url().endsWith('/study/note'));
    await save(note(a),'revision two');
    assert.equal((await write).status(),200);
    const stale=b.waitForResponse(r=>r.url().endsWith('/study/draft'));
    await read.click();
    assert.equal((await stale).status(),409);
    await sheet.getByText('This draft changed or was removed.',{exact:false}).waitFor();
    assert(!(await sheet.textContent()).includes('secret-answer'));
    await sheet.getByRole('button',{name:'Refresh list'}).click();
    await read.click();
    await sheet.locator('pre').filter({hasText:'secret-answer-a'}).waitFor();
    await b.keyboard.press('Escape');
    await sheet.waitFor({state:'detached'});
    assert(await show.evaluate(n=>n===document.activeElement));
    assert(!(await b.locator('[data-study-library-dialog]').textContent()).includes('secret-answer'));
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
    // The local rehearsal also works without optional math fonts or a compiler.
    const editor=b.locator('.docs-editor-panel').filter({hasText:'Λύση LaTeX'}).last();
    const source=editor.locator('.docs-source');
    await source.evaluate(ta=>{
      const end=ta.value.indexOf('\\end{document}');
      ta.focus();ta.setSelectionRange(end,end);ta.dispatchEvent(new Event('select'));
    });
    await editor.locator('[data-dt-open=eq]').click();
    await editor.locator('[data-dt-eq-search]').fill('συνάρτηση μεταφοράς');
    const firstBlock=editor.locator('[data-dt-block]').first();
    assert.equal(await firstBlock.textContent(),'Transfer function');
    await firstBlock.click();
    assert.match(await editor.locator('[data-dt-eq-code]').inputValue(),/^H\(s\) = /);
    await editor.locator('[data-dt-eq-preview][data-katex]').waitFor();
    await editor.locator('[data-dt-eq-mode]').selectOption('numbered');
    await editor.locator('[data-dt-eq-insert]').click();
    await b.waitForFunction(()=>[...document.querySelectorAll('.docs-source')].some(s=>s.value.includes('\\begin{equation}\nH(s) = ')));
    console.log('Transfer function inserted in a numbered equation.');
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
    await inspectHistory(a,b);
    await checkHome(context,errors);
    assert.deepEqual(errors,[]);
    console.log('Chrome passed two windows, attempt first, conflict, private query, guarded copy, 8 drawer cycles, cover and drag capture.');
  }finally{await browser.close()}
}
async function checkHome(context,errors){
  const p=await context.newPage();
  p.setDefaultTimeout(10000);
  p.on('pageerror',e=>errors.push(e.message));
  await p.goto(origin+'/#'+secret+':el');
  await p.waitForFunction(()=>settingsLoaded&&connected&&!!data?.snapshot);
  await p.evaluate(()=>workspaceOpen('home'));
  const bar=p.locator('.hero .flight-bar');
  await bar.waitFor();
  for(const width of [1440,768,390,320]){
    await p.setViewportSize({width,height:844});
    await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
    assert(await bar.evaluate(n=>{
      const bounds=n.closest('.hero').getBoundingClientRect();
      return [...n.querySelectorAll('button')].every(b=>{
        const r=b.getBoundingClientRect();
        return r.left>=bounds.left&&r.right<=bounds.right;
      });
    }));
    if(process.env.DESMOU_SHOTS)await p.screenshot({path:process.env.DESMOU_SHOTS+'/home-'+width+'.png'});
  }
  await p.close();
  console.log('Home controls fit all four widths.');
}
async function inspectHistory(a,b){
  const history=a.locator('.study-history'),rows=history.locator('.study-version');
  const key=name=>history.getByRole('button',{name,exact:true});
  const turn=async(name,n)=>{
    await key(name).press('Enter');
    await history.getByText('Page '+n+' · ',{exact:false}).waitFor();
    assert.equal(await rows.count(),n===3?3:24);
  };
  const requests=[];
  a.on('request',r=>{if(r.url().includes('/study/'))requests.push(r.url().split('/').pop());});
  await a.setViewportSize({width:320,height:345});
  await history.locator('summary').press('Enter');
  await rows.first().waitFor();
  await a.route('**/study/history',r=>r.fulfill({status:503,json:{error:'offline'}}),{times:1});
  await key('Older revisions').press('Enter');
  await turn('Try again',2);
  await turn('Newer revisions',1);
  await turn('Older revisions',2);
  await turn('Older revisions',3);
  assert(requests.every(x=>x==='history'));
  assert.equal(await rows.last().locator('code').textContent(),'0'.repeat(40));
  assert(!(await history.textContent()).includes('old answer'));
  const notes=a.waitForResponse('**/study/notes');
  await key('Read notes').press('Enter');
  const saved=await (await notes).json();
  assert.deepEqual(Object.keys(saved).sort(),['id','notes','revision']);
  await history.getByText('old note <script>',{exact:true}).waitFor();
  assert.equal(await history.locator('script').count(),0);
  assert(!requests.includes('draft'));
  await b.evaluate(r=>wfApi('/api/workflow/study/note',
    {id:r.id,expected:r.revision,line:1,text:'updated elsewhere'}),saved);
  const stale=a.waitForResponse('**/study/draft');
  await key('Read saved draft').press('Enter');
  assert.equal((await stale).status(),409);
  await history.getByRole('alert').waitFor();
  await turn('Refresh list',3);
  await key('Read saved draft').press('Enter');
  await history.locator('pre').filter({hasText:'old answer'}).waitFor();
  assert(!await history.locator('[role=status]').evaluate(n=>n.textContent.includes('old answer')));
  assert(await a.locator('dialog[data-study]').evaluate(d=>d.scrollWidth<=d.clientWidth+1));
  await key('Hide draft').press('Enter');
  let release;
  const hold=new Promise(resolve=>{release=resolve;});
  await a.route('**/study/draft',async r=>{await hold;await r.continue();},{times:1});
  const pending=a.waitForRequest('**/study/draft');
  await key('Read saved draft').press('Enter');
  await pending;
  await history.locator('summary').press('Enter');
  await rows.first().waitFor({state:'detached'});
  const response=a.waitForResponse('**/study/draft');
  release();
  assert.equal((await response).status(),200);
  await history.locator('summary').press('Enter');
  await rows.first().waitFor();
  assert(!(await history.textContent()).includes('old answer'));
  assert.equal(await a.locator('[data-study-attempt]').inputValue(),'secret-answer-a');
  console.log('History passed 51 revisions, keyboard, 503, 409, delayed collapse and independent draft.');
}
run().catch(e=>{console.error(e.stack);process.exitCode=1});
