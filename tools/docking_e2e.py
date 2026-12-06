"""Actual Chromium docking acceptance and measured lifecycle baseline (Linux CI)."""
import json
import platform
import statistics
import subprocess
import threading
import time
from urllib.parse import urlsplit
from tools.browser_e2e import foreign_request, list_view, tool


def distribution(values):
    ordered = sorted(values)
    return {'samples': len(ordered), 'p50_ms': round(statistics.median(ordered), 2),
            'p95_ms': round(ordered[(95 * len(ordered) + 99) // 100 - 1], 2), 'max_ms':round(ordered[-1],2)}


class BrowserRSS:
    """Sample aggregate Chromium descendant RSS; shared pages can be counted twice."""
    def __init__(self):
        self.stop = threading.Event()
        self.values = []
        self.thread = threading.Thread(target=self.sample, daemon=True)

    def sample(self):
        import os
        root = os.getpid()
        while not self.stop.is_set():
            try:
                if os.name == 'nt':
                    import psutil
                    total = 0; found = False
                    for proc in psutil.Process(root).children(recursive=True):
                        try:
                            if any(name in proc.name().lower() for name in ('chrome','chromium','headless_shell','msedge')):
                                total += proc.memory_info().rss // 1024; found = True
                        except (psutil.NoSuchProcess, psutil.AccessDenied): pass
                    if found: self.values.append(total)
                    self.stop.wait(.1)
                    continue
                rows = [line.split(maxsplit=3) for line in subprocess.check_output(
                    ['ps', '-eo', 'pid=,ppid=,rss=,comm='], text=True).splitlines()]
                descendants = {root}
                while True:
                    updated = descendants | {int(pid) for pid, ppid, rss, name in rows if int(ppid) in descendants}
                    if updated == descendants:
                        break
                    descendants = updated
                self.values.append(sum(int(rss) for pid, _, rss, name in rows
                                       if int(pid) in descendants and ('chrome' in name or 'chromium' in name or 'headless_shell' in name)))
            except (ImportError, OSError, ValueError, subprocess.SubprocessError):
                pass
            self.stop.wait(.1)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.stop.set()
        self.thread.join()


def wait_state(page, predicate):
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        if page.evaluate(predicate):
            return
        page.wait_for_timeout(50)
    raise AssertionError('Docking state did not settle: ' + predicate)


def assert_clean(page):
    wait_state(page, '() => !dockDirty && !dockWriting')


def state(page):
    return page.evaluate('dockSnapshot()')


def confirm_click(page, selector):
    page.once('dialog', lambda dialog: dialog.accept())
    page.locator(selector).click()


def lifecycle(page, course_id):
    from tools.e2e_engine import chromium
    # USER D257: the heap and DOM counters come from Chromium's DevTools protocol; other engines
    # run the same 100 cycles and report those counters as not measured.
    cdp = page.context.new_cdp_session(page) if chromium() else None
    send = (lambda method: cdp.send(method)) if cdp else (lambda method: None)
    try:
        send('HeapProfiler.collectGarbage')
        heap_before = (send('Runtime.getHeapUsage') or {}).get('usedSize')
        dom_before = send('Memory.getDOMCounters')
        with BrowserRSS() as rss:
            samples = page.evaluate('''async (id) => {
                const results=[], longTasks=[];
                const observer=new PerformanceObserver(list=>longTasks.push(...list.getEntries().map(e=>e.duration)));
                const timed=PerformanceObserver.supportedEntryTypes.includes('longtask'); // Chromium only (USER D257)
                if(timed)observer.observe({entryTypes:['longtask']});
                const paint=()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
                for(let i=0;i<100;i++){
                    const t=performance.now();
                    document.querySelector('#courses button[data-cm-course="'+CSS.escape(id)+'"]').click();
                    await paint();results.push(performance.now()-t);
                    document.querySelector('#left [data-dock-action="close"]').click();
                    await paint();
                }
                observer.disconnect();return {results,longTasks:timed?longTasks:null};
            }''', course_id)
        assert_clean(page)
        send('HeapProfiler.collectGarbage')
        heap_after = (send('Runtime.getHeapUsage') or {}).get('usedSize')
        dom_after = send('Memory.getDOMCounters')
        return {'course_open_to_double_raf': distribution(samples['results']),
                'cycles': 100, 'long_tasks': None if samples['longTasks'] is None else len(samples['longTasks']),
                'js_heap_before_bytes': heap_before, 'js_heap_after_bytes': heap_after,
                'dom_before': dom_before, 'dom_after': dom_after,
                'sampled_chromium_peak_aggregate_rss_kib': max(rss.values, default=None)}
    finally:
        if cdp:
            cdp.detach()


def run_docking(browser, server, expected=None):
    from playwright.sync_api import expect
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(15000)
    errors, foreign = [], []
    origin = urlsplit(server.origin)
    page.on('pageerror', lambda _: errors.append(True))
    page.on('request', lambda req: foreign.append(True) if foreign_request(req.url, origin) else None)
    try:
        page.goto(server.origin + '/#' + server.secret + ':en')
        expect(page.locator('#state')).to_have_text('Local cache loaded')
        list_view(page)
        tool(page, '#view-menu summary').click()
        if expected is not None:
            assert state(page) == expected, 'persisted layout differs after restart'
            assert abs(page.locator('aside').bounding_box()['width'] - expected['sidebar_width']) < 2, 'sidebar width after restart'
            expect(page.locator('#layout-presets option').filter(has_text='Synthetic study layout')).to_have_count(1)
            assert not errors and not foreign
            return {'restart': 'passed'}
        wait_state(page, '() => !dockTabs().some(t=>t.planner?.pending)')
        # This walk checks the placement model as it was before USER D249 ("by hand": a course
        # opened twice gives two views); grouping by course is tools/grouping_e2e.py.
        page.locator('#dock-grouping').select_option('manual')
        wait_state(page, "() => settingsValue.workspace.grouping === 'manual'")
        confirm_click(page, '#reset-layout')
        assert_clean(page)
        tool(page, '#view-menu summary').click()
        expect(page.locator('#left [data-view]')).to_have_count(1)
        course_id = page.evaluate('data.courses.find(c=>data.exams.some(e=>e.course_id===c.id))?.id')
        assert course_id
        bench = lifecycle(page, course_id)
        expect(page.locator('#left [data-view]')).to_have_count(1)
        # D346: the course page has no year select (its exam grid replaced the filters); a view's year comes from the exam it was opened on,
        # as Search opens it, so the first view is opened on one and the layout keeps it.
        selected_year = str(page.evaluate('id => data.exams.find(e => e.course_id === id).year', course_id))
        page.evaluate("([id, y]) => dockOpen('course', id, {year: y, period: ''})", [course_id, selected_year])
        first = state(page)['groups'][0]['active']
        page.locator('#courses button[data-cm-course="%s"]' % course_id).click()
        second = state(page)['groups'][0]['active']
        assert first != second
        page.locator('#left [data-dock-action="move"]').click()
        expect(page.locator('#right [data-view]')).to_have_count(1)
        page.locator(f'#left [data-view="{first}"]').drag_to(page.locator(f'#right [data-view="{second}"]'))
        expect(page.locator('#right [data-view]')).to_have_count(2)
        page.locator(f'#right [data-view="{second}"]').drag_to(page.locator('#left [data-view]').first)
        expect(page.locator('#left [data-view]')).to_have_count(2)
        page.locator('#right [data-dock-action="max"]').click()
        expect(page.locator('#left')).to_be_hidden()
        page.locator('#right [data-dock-action="max"]').click()
        expect(page.locator('#left')).to_be_visible()
        # USER D173 (D175): the edge between the left and right areas and the course sidebar's
        # edge are dragged with the mouse or moved with the arrow keys, and saved in the layout.
        def drag(handle, x):
            box = page.locator(handle).bounding_box()
            y = box['y'] + min(box['height'] / 2, 300)
            page.mouse.move(box['x'] + box['width'] / 2, y)
            page.mouse.down()
            page.mouse.move(x, y, steps=6)
            page.mouse.up()
        expect(page.locator('#split-resize')).to_be_visible()
        docks = page.locator('#docks').bounding_box()
        drag('#split-resize', docks['x'] + docks['width'] * 0.35)
        assert_clean(page)
        assert 33 <= state(page)['split'] <= 37, state(page)['split']
        left_width = page.locator('#left').bounding_box()['width']
        assert abs(left_width - docks['width'] * 0.35) < 12, (left_width, docks['width'])
        page.locator('#split-resize').focus()
        before = state(page)['split']
        page.keyboard.press('ArrowRight')
        assert state(page)['split'] == before + 2 and page.locator('#split').input_value() == str(before + 2)
        layout_x = page.locator('aside').bounding_box()['x']  # D346: the sidebar's own left edge (the rail is before it)
        drag('#sidebar-resize', layout_x + 400)
        assert_clean(page)
        assert state(page)['sidebar_width'] == 400, state(page)['sidebar_width']
        assert abs(page.locator('aside').bounding_box()['width'] - 400) < 2
        page.locator('#sidebar-resize').focus()
        page.keyboard.press('Home')
        assert state(page)['sidebar_width'] == 180 and abs(page.locator('aside').bounding_box()['width'] - 180) < 2
        page.keyboard.press('End')
        assert state(page)['sidebar_width'] == 560
        page.keyboard.press('Shift+ArrowLeft')
        assert state(page)['sidebar_width'] == 520
        drag('#sidebar-resize', layout_x + 400)
        assert_clean(page)
        tool(page, '#split').focus()
        page.locator('#split').press('End')
        tool(page, '#view-menu summary').click()
        page.locator('#toggle-sidebar').click()
        expect(page.locator('aside')).to_be_hidden()
        page.keyboard.press('Control+k')
        expect(page.locator('#discovery-dialog')).to_be_visible()
        page.locator('#discovery-filter').select_option('guide')
        page.locator('#discovery-query').fill('Git')
        expect(page.locator('#discovery-results .discovery-result')).to_have_count(1)
        page.keyboard.press('Escape')
        expect(page.locator('#discovery-dialog')).to_be_hidden()
        page.locator('#toggle-sidebar').click()
        expect(page.locator('aside')).to_be_visible()
        page.locator('#toggle-planner').click()
        page.locator('#toggle-planner').click()
        assert any(v['kind']=='planner' and not v['visible'] for v in state(page)['views'])
        page.locator('#layout-name').fill('Synthetic study layout')
        assert_clean(page)
        page.locator('#save-layout').click()
        expect(page.locator('#layout-presets option').filter(has_text='Synthetic study layout')).to_have_count(1)
        saved = state(page)
        views = {v['id']:v for v in saved['views']}
        assert views[first]['year'] == selected_year and views[second]['year'] == '', (first, second, selected_year, {k: v.get('year') for k, v in views.items()})
        assert saved['split'] == 75 and saved['sidebar_width'] == 400, (saved['split'], saved['sidebar_width'])
        wait_state(page, '() => !dockTabs().some(t=>t.planner?.pending)')
        confirm_click(page, '#reset-layout')
        assert_clean(page)
        expect(page.locator('#left [data-view]')).to_have_count(1)
        assert state(page)['sidebar_width'] == 270 and abs(page.locator('aside').bounding_box()['width'] - 270) < 2
        page.locator('#layout-presets').select_option(label='Synthetic study layout')
        confirm_click(page, '#load-layout')
        assert_clean(page)
        assert state(page) == saved, 'preset restore differs'
        assert abs(page.locator('aside').bounding_box()['width'] - 400) < 2, 'the preset restores the sidebar width'
        assert not errors and not foreign, 'browser errors or non-local requests'
        return {'layout': saved, 'benchmark': bench, 'browser': browser.version,
                'platform': platform.platform(), 'machine': platform.machine()}
    finally:
        context.close()
