"""Real Chromium static PDF acceptance; synthetic overlay in disposable cache only."""
import json
from pathlib import Path
import runpy
import time
from urllib.parse import urlsplit
from tools.docking_e2e import BrowserRSS, assert_clean, confirm_click, distribution, state, wait_state


def seed_pdf(root):
    from desmou.sync import PublicCache, git_hash
    class Context:
        def checkpoint(self): pass
        def commit(self, action): action()
    cache = PublicCache(root); old, manifest = cache.head(); ctx = Context()
    assert old and manifest
    fixture = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'tests/test_pdf_preview.py'))['fixture']
    prefix = '1o_Εξάμηνο/DesMou_Synthetic_PDF'
    folder = prefix + '/2026/KΑΝ'
    entries = manifest['mplas']['entries']
    for path in (prefix, folder):
        entries.append({'path': path, 'type': 'tree', 'mode': '040000', 'sha': 'a'*40, 'size': None})
    refs = []
    for name, data, save in [('alpha', fixture(), True), ('beta', fixture().replace(b'1 0 0 rg', b'0 1 0 rg'), True), ('missing', fixture()+b'\n', False)]:
        path = folder + '/' + name + '.pdf'; sha = git_hash(data)
        entries.append({'path': path, 'type': 'blob', 'mode': '100644', 'sha': sha, 'size': len(data)})
        if save: cache.put(sha, data, ctx)
        refs.append({'path': path, 'blob': sha})
    sid = cache.publish(old, manifest, ctx)
    return [dict(ref, snapshot=sid) for ref in refs]


def run_pdf(browser, server, refs, expected=None):
    from playwright.sync_api import expect
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
    page = context.new_page(); page.set_default_timeout(20000)
    origin = urlsplit(server.origin); errors, foreign = [], []
    def inspect(request):
        url = urlsplit(request.url[5:] if request.url.startswith('blob:') else request.url)
        if (url.scheme, url.netloc) != (origin.scheme, origin.netloc): foreign.append(True)
    page.on('pageerror', lambda _: errors.append(True)); page.on('request', inspect)
    def ready(side, p, z):
        panel = page.locator('#'+side+' .panel')
        expect(panel).to_have_attribute('data-pdf-ready', f'{p}:{z}')
        expect(panel.locator('img')).to_be_visible()
        return panel.locator('img').evaluate('(img)=>[img.naturalWidth,img.naturalHeight]')
    try:
        page.goto(server.origin + '/#' + server.secret + ':en')
        expect(page.locator('#state')).to_have_text('Local cache loaded')
        if expected is not None:
            assert state(page) == expected
            assert ready('left', 1, 150) == [480, 360]
            assert ready('right', 2, 125) == [400, 300]
            assert not errors and not foreign
            return {'restart': 'passed'}
        page.locator('#view-menu summary').click(); confirm_click(page, '#reset-layout'); assert_clean(page)
        page.locator('#view-menu summary').click()
        index = page.evaluate('(path)=>data.courses.findIndex(c=>c.id===data.artifacts.find(a=>a.path===path).course_id)', refs[0]['path'])
        assert index >= 0
        page.locator('#courses button').nth(index).click()
        page.locator('#left p').filter(has_text='alpha.pdf').get_by_role('button', name='Preview PDF').click()
        assert ready('left', 1, 100) == [320, 240]
        page.locator('#left [data-dock-action="move"]').click()
        assert ready('right', 1, 100) == [320, 240]
        page.locator('#left p').filter(has_text='beta.pdf').get_by_role('button', name='Preview PDF').click()
        assert ready('left', 1, 100) == [320, 240]
        page.locator('#right [data-pdf="next"]').click(); assert ready('right', 2, 100) == [320, 240]
        page.locator('#right [data-pdf="in"]').click(); assert ready('right', 2, 125) == [400, 300]
        for z in (125, 150):
            page.locator('#left [data-pdf="in"]').click(); ready('left', 1, z)
        assert ready('left', 1, 150) == [480, 360]
        assert ready('right', 2, 125) == [400, 300]
        denied = page.evaluate('''async refs=>{
            const post=(ref,token)=>fetch('/api/pdf-preview',{method:'POST',headers:{'Content-Type':'application/json',...(token?{'X-DesMou-Session':session}:{})},body:JSON.stringify({ref,page:1,zoom:100})}).then(r=>r.status);
            return [await post(refs[0],false),await post({...refs[0],blob:'a'.repeat(40)},true),await post(refs[2],true)];
        }''', refs)
        assert denied == [403, 400, 404], denied
        cdp = context.new_cdp_session(page)
        try:
            cdp.send('HeapProfiler.collectGarbage'); heap_before = cdp.send('Runtime.getHeapUsage')['usedSize']; dom_before = cdp.send('Memory.getDOMCounters')
            job = page.evaluate("api('/api/jobs',{revision:1,steps:80})")['id']
            with BrowserRSS() as rss:
                results = page.evaluate('''async()=>{
                    const samples=[],longTasks=[];const observer=new PerformanceObserver(list=>longTasks.push(...list.getEntries().map(e=>e.duration)));observer.observe({entryTypes:['longtask']});
                    const panel=document.querySelector('#left .panel'),paint=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
                    for(let i=0;i<12;i++){
                        const p=i%2?1:2,start=performance.now();panel.querySelector('[data-pdf="'+(p===2?'next':'prev')+'"]').click();
                        while(panel.dataset.pdfReady!==p+':150'){if(performance.now()-start>18000)throw Error('PDF render timeout');await new Promise(r=>setTimeout(r,20));}
                        await paint();samples.push(performance.now()-start);
                    }
                    observer.disconnect();return {samples,longTasks};
                }''')
            assert_clean(page); cdp.send('HeapProfiler.collectGarbage'); heap_after = cdp.send('Runtime.getHeapUsage')['usedSize']; dom_after = cdp.send('Memory.getDOMCounters')
            job_state = page.evaluate("id=>api('/api/jobs/'+id)", job)['state']; assert job_state == 'succeeded', job_state
            assert ready('left', 1, 150) == [480, 360] and ready('right', 2, 125) == [400, 300]
            saved = state(page); assert not errors and not foreign, (errors, foreign)
            return {'layout': saved, 'page_to_decoded_double_raf': distribution(results['samples']), 'long_tasks':len(results['longTasks']), 'heap_before_bytes':heap_before, 'heap_after_bytes':heap_after, 'dom_before':dom_before, 'dom_after':dom_after, 'peak_chromium_rss_kib':max(rss.values,default=None),'mixed_job':job_state}
        finally:
            cdp.detach()
    finally:
        context.close()
