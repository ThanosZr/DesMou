"""Real Chromium static PDF acceptance; synthetic overlay in disposable cache only."""
import json
from pathlib import Path
import runpy
import sys
import time
from urllib.parse import urlsplit
from tools.pdf_mixed import chromium_rss, observe_mixed_job
from tools.docking_e2e import assert_clean, confirm_click, distribution, state, wait_state
from tools.browser_e2e import course_tab, list_view, tool
from tools.e2e_wait import page_job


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


def prove_backend_cancellation(page, server, ref, ready):
    """Fault-injection: pause a real child so cancellation cannot race its normal exit."""
    import os
    import signal
    import sys
    import subprocess
    import threading
    from unittest.mock import patch

    def exercise(action, cancel):
        spawned = threading.Event()
        children = []
        popen = subprocess.Popen

        def observed(command, *args, **kwargs):
            child = popen(command, *args, **kwargs)
            if not spawned.is_set() and any(str(arg).endswith(('pdf_worker.py', 'pdf_wasm_worker.py')) for arg in command):
                children.append(child)
                if sys.platform == 'win32':
                    import psutil
                    psutil.Process(child.pid).suspend()
                else:
                    os.kill(child.pid, signal.SIGSTOP)
                spawned.set()
            return child

        try:
            with patch('desmou.api.pdf_process.subprocess.Popen', side_effect=observed):
                value = action()
                assert spawned.wait(5), 'real raster child not observed'
                start = time.perf_counter()
                cancel(value)
                assert children[0].poll() is not None, 'raster child not reaped'
                elapsed = round((time.perf_counter()-start)*1000, 2)
            deadline = time.monotonic()+3
            while time.monotonic() < deadline:
                first = server.pdf_slot.acquire(blocking=False)
                second = first and server.pdf_slot.acquire(blocking=False)
                if second:
                    server.pdf_slot.release()
                if first:
                    server.pdf_slot.release()
                if second:
                    return elapsed
                time.sleep(.01)
            raise AssertionError('PDF slots not reclaimed')
        finally:
            for child in children:
                if child.poll() is None:
                    child.kill()
                    child.wait()

    def start_direct():
        return page.evaluate("""ref=>{
            const request_id=crypto.randomUUID().replaceAll('-','');
            const headers={'Content-Type':'application/json','X-DesMou-Session':session};
            window.__desmouCancelTest=fetch('/api/pdf-preview',{method:'POST',headers,body:JSON.stringify({ref,page:1,zoom:100,request_id})}).then(r=>r.status);
            return request_id;
        }""", ref)

    def cancel_direct(key):
        result = page.evaluate("""async request_id=>{
            const response=await fetch('/api/pdf-cancel',{method:'POST',headers:{'Content-Type':'application/json','X-DesMou-Session':session},body:JSON.stringify({request_id})});
            const ack=await response.json();
            return [response.status,ack.active,await window.__desmouCancelTest];
        }""", key)
        assert result == [200, True, 409], result

    direct_ms = exercise(start_direct, cancel_direct)
    calls = []
    def observed_request(request):
        if urlsplit(request.url).path == '/api/pdf-cancel':
            calls.append(True)
    page.on('request', observed_request)
    try:
        def start_ui():
            page.locator('#left [data-pdf="next"]').click()
        def cancel_ui(_):
            page.locator('#left [data-pdf="prev"]').click()
            assert ready('left', 1, 150) == [480, 360]
        ui_ms = exercise(start_ui, cancel_ui)
        assert calls, 'viewer did not send explicit cancellation'
    finally:
        page.remove_listener('request', observed_request)
    return {'direct_cancel_to_reap_ms': direct_ms, 'ui_cancel_to_recovery_ms': ui_ms,
            'real_child_reaped': True, 'both_slots_reclaimed': True, 'fault_injection': 'process suspension'}


def run_pdf(browser, server, refs, expected=None):
    from playwright.sync_api import expect
    from desmou.api.pdf_raster_cache import RasterCache
    # Preserve the historical cold-render and real child cancellation benchmark.
    # The separate raster_cache_e2e runs the default production cache.
    server.pdf_rasters = RasterCache(max_entries=0, max_bytes=0)
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
    page = context.new_page(); page.set_default_timeout(20000)
    origin = urlsplit(server.origin); errors, foreign = [], []
    def inspect(request):
        url = urlsplit(request.url[5:] if request.url.startswith('blob:') else request.url)
        if (url.scheme, url.netloc) != (origin.scheme, origin.netloc): foreign.append(True)
    page.on('pageerror', lambda _: errors.append(True)); page.on('request', inspect)
    def ready(side, p, z):
        panel = page.locator('#'+side+' .panel')
        expect(panel).to_have_attribute('data-pdf-ready', f'{p}:{z}', timeout=35000)
        expect(panel.locator('img')).to_be_visible()
        return panel.locator('img').evaluate('(img)=>[img.naturalWidth,img.naturalHeight]')
    try:
        page.goto(server.origin + '/#' + server.secret + ':en')
        expect(page.locator('#state')).to_have_text('Local cache loaded')
        list_view(page)
        if expected is not None:
            assert state(page) == expected
            assert ready('left', 1, 150) == [480, 360]
            assert ready('right', 2, 125) == [400, 300]
            assert not errors and not foreign, {'page_errors': len(errors), 'foreign_requests': len(foreign)}
            return {'restart': 'passed'}
        tool(page, '#view-menu summary').click(); confirm_click(page, '#reset-layout'); assert_clean(page)
        tool(page, '#view-menu summary').click()
        course_id = page.evaluate('(path)=>data.artifacts.find(a=>a.path===path)?.course_id', refs[0]['path'])
        assert course_id
        page.locator('#courses button[data-cm-course="%s"]' % course_id).click()  # by id: the list is grouped and folded now
        # R50: discover a real revision-bound artifact, not a guessed URL.
        page.keyboard.press('Control+k')
        page.locator('#discovery-filter').select_option('artifact')
        page.locator('#discovery-query').fill('DesMou Synthetic PDF alpha.pdf')
        result = page.locator('#discovery-results button[data-kind="artifact"]')
        expect(result).to_have_count(1)
        start = time.monotonic()
        result.click()
        assert ready('left', 1, 100) == [320, 240]
        page.evaluate("() => new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))")
        discovery_route_ms = round((time.monotonic()-start)*1000,2)
        page.locator('#left [data-dock-action="move"]').click()
        assert ready('right', 1, 100) == [320, 240]
        course_tab(page, 'files')  # D346: the course page's files are on their own tab
        page.locator('#left .org-file').filter(has_text='beta.pdf').get_by_role('button', name='Preview PDF').click()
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
        cancellation = prove_backend_cancellation(page, server, refs[0], ready)
        from tools.e2e_engine import chromium, engine
        # USER D257: heap and DOM counters from Chromium's DevTools protocol only; elsewhere not measured.
        cdp = context.new_cdp_session(page) if chromium() else None
        send = (lambda method: cdp.send(method)) if cdp else (lambda method: None)
        try:
            send('HeapProfiler.collectGarbage'); heap_before = (send('Runtime.getHeapUsage') or {}).get('usedSize'); dom_before = send('Memory.getDOMCounters')
            control = sys.platform == 'darwin' and engine() == 'webkit'
            with observe_mixed_job(server.scheduler, control=control) as timing:
                mixed_start = time.monotonic()
                job = page.evaluate("api('/api/jobs',{revision:1,steps:80})")['id']
                timing.key = job
                with chromium_rss() as rss:
                    timing.frames_start = timing.timer()
                    results = page.evaluate('''async()=>{
                        const samples=[],longTasks=[];const observer=new PerformanceObserver(list=>longTasks.push(...list.getEntries().map(e=>e.duration)));const timed=PerformanceObserver.supportedEntryTypes.includes('longtask');if(timed)observer.observe({entryTypes:['longtask']});
                        const panel=document.querySelector('#left .panel'),paint=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
                        for(let i=0;i<12;i++){
                            const p=i%2?1:2,start=performance.now();panel.querySelector('[data-pdf="'+(p===2?'next':'prev')+'"]').click();
                            while(panel.dataset.pdfReady!==p+':150'){if(performance.now()-start>35000)throw Error('PDF render timeout');await new Promise(r=>setTimeout(r,20));}
                            await paint();samples.push(performance.now()-start);
                        }
                        observer.disconnect();return {samples,longTasks:timed?longTasks:null};
                    }''')
                    timing.frames_end = timing.timer()
                    timing.frame_count = len(results['samples'])
                assert_clean(page); send('HeapProfiler.collectGarbage'); heap_after = (send('Runtime.getHeapUsage') or {}).get('usedSize'); dom_after = send('Memory.getDOMCounters')
                # The twelve frames and the concurrent job end in either order. Wait on the job's own state (USER D343 (A)): a state that is
                # not an end (queued, running, cancelling) is waited through, an end that is not `succeeded` (failed, cancelled, timed_out
                # on the scheduler's own 10 s deadline, stale) fails at once with what the backend said, and a job that never ends fails
                # after its bound with its last state. The bound is the scheduler's kind of job (JOB_TIMEOUT), not a sleep made longer.
                frames_ms = round((time.monotonic()-mixed_start)*1000, 2)
                job_state = page_job(page, '/api/jobs/'+job, 'the mixed workload job (80 steps, beside twelve PDF frames that took %.0f ms)' % frames_ms,
                                     kind='scheduler')['state']
                assert job_state == 'succeeded', job_state
            assert ready('left', 1, 150) == [480, 360] and ready('right', 2, 125) == [400, 300]
            saved = state(page); assert not errors and not foreign, (errors, foreign)
            return {'layout': saved, 'backend_cancellation': cancellation, 'discovery_pdf_route_to_paint_ms':discovery_route_ms, 'page_to_decoded_double_raf': distribution(results['samples']), 'long_tasks':(None if results['longTasks'] is None else len(results['longTasks'])), 'heap_before_bytes':heap_before, 'heap_after_bytes':heap_after, 'dom_before':dom_before, 'dom_after':dom_after, 'peak_chromium_rss_kib':max(rss.values, default=None) if rss is not None else None,'mixed_job':job_state, 'mixed_job_frames_ms':frames_ms}
        finally:
            if cdp:
                cdp.detach()
    finally:
        context.close()
