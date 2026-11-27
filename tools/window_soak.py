"""OPT-030 long session: repeated detach/return of D064 separate windows.

For each feasible cell of 1/2/4 separate windows x 1/4/8 views (a separate window holds
at least one view, so 2 or 4 windows with one view do not exist) the main window opens
W separate windows by a trusted click on each view's visible ⧉ control (one user
gesture per window, as Chromium requires), distributes the V views over them as tabs, waits until every window
is attached and its active view is rendered, then returns all views. The return method
rotates per cycle over the three user paths: ⇲ default position for each view, ↺ all to
default positions, and closing every OS window (pagehide). Each cycle verifies that no
window, page or browser window id is left behind.

Samples (after a forced GC and a short settle) at cycles 0, 1, 10, 25, 50, 75 and 100:
process count and memory per role (tools.process_tree: browser/renderer/gpu/utility:*,
PDF workers), JS heap, Memory.getDOMCounters (documents, nodes, JS event listeners) of
the main renderer, the main document's element count, workspace bookkeeping (views,
mounts, hosts, groups, frames, focus order), long tasks and free PDF slots. A separate
probe explains extra Chromium processes by role and repeats the measurement with
Chromium's spare renderer disabled (test-only switch, never the production command).

Modes: `headed` runs the production --app command (fresh profile) with a test-only
DevTools port; on Linux use xvfb-run (X11 window identity via xwininfo), on Windows the
top-level windows are enumerated with EnumWindows; `headless` launches Playwright's
Chromium (no OS window identity claimed). Synthetic data only, no network. Automated
evidence; it does not replace the physical multi-monitor, DPI and focus script.
"""
import argparse
from contextlib import contextmanager
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit

from desmou.api.launcher import command, find_browser
from tools.browser_e2e import running_server
from tools.docking_e2e import distribution
from tools.process_tree import NON_BROWSER, browser_subtotal, delta, sample, subtotal
from tools.synthetic_cache import offline_public_sources, seed

CELLS = [(1, 1), (1, 4), (2, 4), (4, 4), (1, 8), (2, 8), (4, 8)]
NOT_APPLICABLE = {'2x1': 'a separate window holds at least one view', '4x1': 'a separate window holds at least one view'}
SAMPLE_AT = (0, 1, 10, 25, 50, 75, 100)
RETURNS = ('default', 'reset', 'os_close')
NO_SPARE = '--disable-features=SpareRendererForSitePerProcess'


class Failure(AssertionError):
    pass


def os_windows():
    """Visible top-level OS windows titled 'DesMou…', or None when not observable."""
    if sys.platform.startswith('linux') and os.environ.get('DISPLAY') and shutil.which('xwininfo'):
        for attempt in range(5):
            try:  # a window destroyed during the tree query makes xwininfo fail (BadWindow): retry
                raw = subprocess.check_output(['xwininfo', '-root', '-tree'], encoding='utf-8', errors='replace',
                                              stderr=subprocess.DEVNULL)
                break
            except subprocess.CalledProcessError:
                if attempt == 4:
                    raise
                time.sleep(.05)
        return sorted(line.split()[0] for line in raw.splitlines() if line.strip().startswith('0x') and '"DesMou' in line)
    if os.name == 'nt':
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        found = []

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def each(hwnd, _):
            if user32.IsWindowVisible(hwnd):
                n = user32.GetWindowTextLengthW(hwnd)
                if n:
                    buf = ctypes.create_unicode_buffer(n + 1)
                    user32.GetWindowTextW(hwnd, buf, n + 1)
                    if buf.value.startswith('DesMou'):
                        found.append(int(hwnd))
            return True
        user32.EnumWindows(each, 0)
        return sorted(found)
    return None


class Session:
    """One fresh browser + app session on a running synthetic server."""

    def __init__(self, pw, server, mode, extra_args=()):
        self.server, self.mode = server, mode
        self.proc = self.browser = None
        self.started = time.perf_counter()  # launch to "Local cache loaded" (startup evidence)
        # Windows may still hold profile files briefly after the browser exits.
        self.profile = tempfile.TemporaryDirectory(prefix='desmou-soak-profile-', ignore_cleanup_errors=True)
        try:
            self._start(pw, server, mode, extra_args)
        except BaseException:
            self.close()  # a start that failed must not leave its browser tree running
            raise

    def _start(self, pw, server, mode, extra_args):
        url = server.origin + '/#' + server.secret + ':en'
        if mode == 'headed':
            exe = find_browser()
            if not exe:
                raise Failure('Chromium executable absent')
            # Test-only additions to the production command: the DevTools port, and on macOS
            # CI a mock keychain (a fresh profile must not block on a keychain prompt).
            test_only = ['--remote-debugging-port=0'] + (['--use-mock-keychain'] if sys.platform == 'darwin' else [])
            args = command(exe, url, self.profile.name) + test_only + list(extra_args)
            assert not any(a.startswith(('--window-position', '--window-size')) for a in args)
            self.proc = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            port_file = Path(self.profile.name) / 'DevToolsActivePort'
            deadline = time.monotonic() + 30
            port = None
            while port is None:
                try:  # Windows: the browser may still hold the file open (sharing violation)
                    port = (port_file.read_text().split() or [None])[0]
                except OSError:
                    port = None
                if port is None:
                    if time.monotonic() > deadline or self.proc.poll() is not None:
                        raise Failure('DevTools endpoint of the app window unavailable')
                    time.sleep(.05)
            self.browser = pw.chromium.connect_over_cdp('http://127.0.0.1:' + port)
            self.context = self.browser.contexts[0]
            self.page = self.wait_page(lambda p: p.url.startswith(server.origin))
        else:
            self.browser = pw.chromium.launch(headless=True, args=list(extra_args))
            self.context = self.browser.new_context(viewport={'width': 1280, 'height': 860}, service_workers='block')
            self.page = self.context.new_page()
            self.page.goto(url)
        self.errors, self.foreign = [], []
        host = urlsplit(server.origin).netloc
        self.context.on('page', lambda p: p.on('pageerror', lambda e: self.errors.append(str(e))))
        self.page.on('pageerror', lambda e: self.errors.append(str(e)))

        def inspect(request):
            target = urlsplit(request.url.removeprefix('blob:'))
            if target.scheme not in ('data', 'about') and target.netloc != host:
                self.foreign.append(target.scheme)
        self.context.on('request', inspect)
        self.page.set_default_timeout(30000)
        try:
            self.poll('()=>typeof connected!=="undefined" && connected && document.getElementById("state")?.textContent==="Local cache loaded"',
                      None, 60, 'app ready')
        except Failure:  # report what the window showed (UI text and path only, no fragment)
            state = self.page.evaluate('()=>[location.pathname, typeof connected!=="undefined" && connected, document.readyState, document.getElementById("state")?.textContent || null]')
            raise Failure('app not ready after 60 s: %r' % (state,))
        self.ready_ms = round((time.perf_counter() - self.started) * 1000, 2)
        self.cdp = self.context.new_cdp_session(self.page)
        self.page.evaluate('()=>{window.__soakLong=0;try{new PerformanceObserver(l=>{window.__soakLong+=l.getEntries().length}).observe({entryTypes:["longtask"]})}catch{}}')

    def wait_page(self, predicate, timeout=30):
        """The sync API only learns about new pages and navigations while it is called:
        pump events (a page wait, or waiting for the 'page' event) instead of sleeping."""
        from playwright.sync_api import TimeoutError as PlaywrightTimeout
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            page = next((p for p in self.context.pages if predicate(p)), None)
            if page:
                return page
            if self.context.pages:
                self.context.pages[0].wait_for_timeout(50)
            else:
                try:
                    self.context.wait_for_event('page', timeout=500)
                except PlaywrightTimeout:
                    pass
        raise Failure('app page absent')

    def poll(self, js, arg=None, timeout=20, label='condition'):
        deadline = time.monotonic() + timeout
        while True:
            value = self.page.evaluate(js, arg)
            if value:
                return value
            if time.monotonic() > deadline:
                raise Failure('timed out: ' + label)
            self.page.wait_for_timeout(10)  # dispatches Playwright events (sync API)

    def browser_window_ids(self):
        """Browser window id of every page; a tab would share the main window's id."""
        ids = []
        for p in self.context.pages:
            cdp = self.context.new_cdp_session(p)
            try:
                ids.append(cdp.send('Browser.getWindowForTarget')['windowId'])
            finally:
                cdp.detach()
        return ids

    def snapshot(self, label):
        self.page.wait_for_timeout(500)  # let process launches/exits settle before sampling
        # Purge caches first, so memory trends show retention rather than cache high-water marks.
        self.cdp.send('HeapProfiler.collectGarbage')
        self.cdp.send('Memory.simulatePressureNotification', {'level': 'critical'})
        self.page.wait_for_timeout(500)
        self.cdp.send('HeapProfiler.collectGarbage')
        heap = self.cdp.send('Runtime.getHeapUsage')['usedSize']
        dom = self.cdp.send('Memory.getDOMCounters')
        app = self.page.evaluate('''()=>({views:dockTabs().length,mounts:dockMounts.size,hosts:auxHosts.size,
            groups:groups.length,frames:dockFrames.size,focus_order:auxOrder.length,documents:windowsDocs().length,
            elements:document.getElementsByTagName("*").length,long_tasks:window.__soakLong})''')
        tree = sample([os.getpid()])
        memory = {f: {r: v for r, v in (tree[f + '_by_role_kib'] or {}).items() if r not in NON_BROWSER}
                  for f in ('pss', 'uss', 'private', 'rss') if tree[f + '_by_role_kib'] is not None}
        return {'label': label, 'heap_used_bytes': heap, 'dom_counters': dom, 'app': app,
                'browser': browser_subtotal(tree), 'browser_kib_by_role': memory,
                'pdf_workers': subtotal(tree, lambda r: r == 'pdf_worker')['processes'],
                'by_role': {r: n for r, n in tree['by_role'].items() if r not in ('python', 'driver', 'other')},
                'pages': len(self.context.pages), 'os_windows': None if os_windows() is None else len(os_windows())}

    def close(self):
        try:
            if self.browser is not None:
                self.browser.close()
        finally:
            if self.proc is not None:
                import psutil
                try:  # the whole browser tree, so the next cell starts from a clean process set
                    family = psutil.Process(self.proc.pid).children(recursive=True)
                except psutil.Error:
                    family = []
                if self.proc.poll() is None:
                    self.proc.terminate()
                    try:
                        self.proc.wait(10)
                    except subprocess.TimeoutExpired:
                        self.proc.kill()
                        self.proc.wait()
                _, alive = psutil.wait_procs(family, timeout=10)
                for p in alive:
                    try:
                        p.kill()
                    except psutil.Error:
                        pass
            self.profile.cleanup()


def open_views(s, refs, count):
    """Open `count` views (alternating pinned PDF documents and courses) in the main window."""
    ids = s.page.evaluate('''([n, paths])=>{
        const docs = data.artifacts.filter(a=>paths.includes(a.path)), courses = data.courses.slice(0, n);
        for (let i = 0; i < n; i++) {
          const a = docs[i % docs.length];
          if (i % 2 === 0) workspaceOpen("document", {snapshot: data.snapshot, path: a.path, blob: a.blob});
          else workspaceOpen("course", courses[i].id);
        }
        return dockTabs().filter(t=>t.kind!=="home").map(t=>t.id);
    }''', [count, [r['path'] for r in refs]])
    if len(ids) != count:
        raise Failure('views not opened: %r' % ids)
    return ids


ATTACHED_JS = '''([ids, w])=>auxHosts.size===w && [...auxHosts.values()].every(h=>h.state==="open" && h.doc) &&
    ids.every(id=>{const g=dockGroupOf(id); return g && g.place==="window" && auxHosts.get(g.id)?.state==="open"}) &&
    [...auxHosts.values()].every(h=>{const g=dockGroup(h.g), t=g && dockTabs().find(v=>v.id===g.active);
      const p=t && dockMounts.get(t.id)?.panel;
      return p && p.ownerDocument===h.doc && p.isConnected && (t.kind!=="document" || !!p.dataset.pdfReady)})'''
RETURNED_JS = '''(ids)=>auxHosts.size===0 && groups.length===3 &&
    ids.every(id=>{const g=dockGroupOf(id); return g && ["left","right","bottom"].includes(g.id)})'''
RENDERED_JS = '''()=>{const t=dockTabs().find(v=>v.kind==="document"), p=t && dockMounts.get(t.id)?.panel;
    return !t || !p || !!p.dataset.pdfReady}'''


def cycle(s, ids, windows, method, base_windows, while_open=None):
    """Detach all views into `windows` separate windows, verify, return them by `method`.

    Returns (detach_ms, return_ms); `while_open(session, distinct_window_ids)` runs while
    the windows are open and is excluded from both timings.
    """
    t0 = time.perf_counter()
    groups = []
    for w in range(windows):
        # Open each window the way a user does: activate the view's tab in the main window and
        # press its visible ⧉ control (a trusted click). A script-level CDP gesture let only
        # one popup per cycle through on Windows CI (4e946a5, 2e0131f: "Window unavailable").
        s.page.bring_to_front()
        s.page.evaluate('id=>{const g=dockGroupOf(id); dockActivate(g.id, id)}', ids[w])
        area = s.page.evaluate('id=>dockGroupOf(id).id', ids[w])
        s.page.locator(f'#{area} [data-dock-action="detach"][data-action-view="{ids[w]}"]').click()
        try:
            s.poll('(id)=>dockGroupOf(id)?.place==="window"', ids[w], 10, 'view placed in a separate window')
        except Failure:
            raise Failure('separate window refused (popup or limit): %r' % (diagnose(s),))
        groups.append(s.page.evaluate('id=>dockGroupOf(id).id', ids[w]))
    try:
        s.poll('(w)=>auxHosts.size===w && [...auxHosts.values()].every(h=>h.state==="open")', windows, 20, 'windows open')
    except Failure:
        raise Failure('windows not open after 20 s: %r' % (diagnose(s),))
    for i in range(windows, len(ids)):
        if not s.page.evaluate('([id, g])=>dockPlace(id, "tab", {group: g})', [ids[i], groups[i % windows]]):
            raise Failure('tab move into a separate window refused')
    s.poll(ATTACHED_JS, [ids, windows], 30, 'views attached and rendered')
    detach_ms = (time.perf_counter() - t0) * 1000
    if len(s.context.pages) != 1 + windows:
        raise Failure('expected %d pages, got %d' % (1 + windows, len(s.context.pages)))
    win_ids = s.browser_window_ids()
    if len(set(win_ids)) != 1 + windows:  # a tab would share its browser window id
        raise Failure('each separate view group must have its own browser window')
    if while_open is not None:
        while_open(s, len(set(win_ids)))
    t1 = time.perf_counter()
    if method == 'default':
        for id_ in ids:
            s.page.evaluate('id=>dockPlace(id, "default")', id_)
    elif method == 'reset':
        s.page.evaluate('()=>dockResetPositions()')
    else:  # closing each OS window (pagehide returns its views)
        for p in [p for p in s.context.pages if p is not s.page]:
            p.close()
    s.poll(RETURNED_JS, ids, 20, 'views returned')
    return_ms = (time.perf_counter() - t1) * 1000
    deadline = time.monotonic() + 10
    while len(s.context.pages) != 1 or (base_windows is not None and len(os_windows()) != base_windows):
        if time.monotonic() > deadline:
            raise Failure('separate window left open after return (%s)' % method)
        s.page.wait_for_timeout(20)
    return detach_ms, return_ms


def diagnose(s):
    """States of the separate-window hosts, pages and OS windows at a failure (no URLs)."""
    hosts = s.page.evaluate('''()=>[...auxHosts.values()].map(h=>{
        let closed='?', ready='?';
        try{closed=h.win.closed}catch{}
        try{ready=h.win.document.readyState}catch{}
        return {state:h.state, closed, ready, ms:Math.round(performance.now()-h.started)}})''')
    windows = os_windows()
    return {'hosts': hosts, 'pages': len(s.context.pages), 'os_windows': None if windows is None else len(windows),
            'status': s.page.evaluate('()=>document.getElementById("window-status")?.textContent || null')}


def slots_free(server):
    first = server.pdf_slot.acquire(blocking=False)
    second = first and server.pdf_slot.acquire(blocking=False)
    if second:
        server.pdf_slot.release()
    if first:
        server.pdf_slot.release()
    return bool(second)


def settled_snapshot(s, ids, label):
    """Closed-state sample with the same view (the first PDF document) active and rendered,
    so that DOM/listener/heap growth compares the same mounted content every time."""
    s.page.evaluate('id=>dockActivate(dockGroupOf(id).id, id)', ids[0])
    s.poll('id=>!!dockMounts.get(id)?.panel?.dataset.pdfReady', ids[0], 30, 'reference view rendered')
    return s.snapshot(label)


def open_sampler(samples, n, windows):
    def hook(session, distinct):
        shot = session.snapshot('cycle %d, %d windows open' % (n, windows))
        shot['distinct_browser_windows'] = distinct
        samples.append(shot)
    return hook


def start_session(pw, server, mode, extra_args=()):
    """Launch with one visible retry: a start that is not ready in 60 s is recorded with what
    the window showed (startup evidence), not hidden, and the soak goes on with a new start."""
    try:
        return Session(pw, server, mode, extra_args), None
    except Failure as first:
        return Session(pw, server, mode, extra_args), str(first)


def run_cell(pw, server, refs, mode, windows, views, cycles):
    s, failed_start = start_session(pw, server, mode)
    try:
        ids = open_views(s, refs, views)
        s.poll(RENDERED_JS, None, 30, 'first view rendered')
        base_windows = None if os_windows() is None else len(os_windows())
        samples, detach, back, methods = [settled_snapshot(s, ids, 'cycle 0')], [], [], {m: 0 for m in RETURNS}
        for n in range(1, cycles + 1):
            method = RETURNS[(n - 1) % len(RETURNS)]
            # One sample while the separate windows are open, in the first and last cycle.
            hook = open_sampler(samples, n, windows) if n in (1, cycles) else None
            d, r = cycle(s, ids, windows, method, base_windows, hook)
            detach.append(d)
            back.append(r)
            methods[method] += 1
            if n in SAMPLE_AT or n == cycles:
                samples.append(settled_snapshot(s, ids, 'cycle %d' % n))
        if s.errors or s.foreign:
            raise Failure('page errors %r / foreign requests %r' % (s.errors[:3], s.foreign[:3]))
        closed = [x for x in samples if 'windows open' not in x['label']]
        first, warm, last = closed[0], closed[1], closed[-1]
        return {
            'cell': '%dx%d' % (windows, views), 'windows': windows, 'views': views, 'cycles': cycles,
            'return_methods': methods, 'detach_all_ms': distribution(detach), 'return_all_ms': distribution(back),
            'samples': samples,
            # One-time growth of the first cycle (registry, caches, first window) is reported
            # apart from the steady state after it, which is what a leak would show.
            'warmup_cycle0_to_1': growth(first, warm),
            'growth_cycle1_to_last': growth(warm, last),
            'orphans_after_last_cycle': {'pages': last['pages'] - 1, 'hosts': last['app']['hosts'],
                                         'pdf_workers': last['pdf_workers'],
                                         'os_windows': None if base_windows is None else last['os_windows'] - base_windows},
            'pdf_slots_free': slots_free(server), 'long_tasks': last['app']['long_tasks'],
            'session_launch_to_ready_ms': s.ready_ms, 'failed_session_start': failed_start,
        }
    finally:
        s.close()


def diff(a, b):
    return None if a is None or b is None else a - b


def growth(first, last):
    return {
        'browser_processes': last['browser']['processes'] - first['browser']['processes'],
        'browser_roles': delta({'by_role': first['by_role']}, {'by_role': last['by_role']}),
        'heap_bytes': last['heap_used_bytes'] - first['heap_used_bytes'],
        'dom_documents': last['dom_counters']['documents'] - first['dom_counters']['documents'],
        'dom_nodes': last['dom_counters']['nodes'] - first['dom_counters']['nodes'],
        'js_event_listeners': last['dom_counters']['jsEventListeners'] - first['dom_counters']['jsEventListeners'],
        'main_elements': last['app']['elements'] - first['app']['elements'],
        'browser_pss_kib': diff(last['browser']['pss_kib'], first['browser']['pss_kib']),
        'browser_uss_kib': diff(last['browser']['uss_kib'], first['browser']['uss_kib']),
        'browser_private_kib': diff(last['browser']['private_kib'], first['browser']['private_kib']),
        'browser_rss_kib': last['browser']['rss_kib'] - first['browser']['rss_kib'],
    }


def process_probe(pw, server, refs, mode, extra_args, label):
    """Per-role process deltas: base, one separate window open, after return, after 10 cycles."""
    s, failed_start = start_session(pw, server, mode, extra_args)
    try:
        ids = open_views(s, refs, 1)
        s.poll(RENDERED_JS, None, 30, 'view rendered')
        s.page.wait_for_timeout(1500)
        base = s.snapshot('base')
        s.page.bring_to_front()
        if not s.page.evaluate('id=>dockPlace(id, "window", {x: 100, y: 80, width: 640, height: 480})', ids[0]):
            raise Failure('separate window refused')
        s.poll(ATTACHED_JS, [ids, 1], 30, 'attached')
        s.page.wait_for_timeout(1500)
        opened = s.snapshot('one window open')
        s.page.evaluate('id=>dockPlace(id, "default")', ids[0])
        s.poll(RETURNED_JS, ids, 20, 'returned')
        s.page.wait_for_timeout(1500)
        after = s.snapshot('after return')
        for n in range(10):
            cycle(s, ids, 1, RETURNS[n % 3], None)
        s.page.wait_for_timeout(1500)
        after10 = s.snapshot('after 10 cycles')
        return {'label': label, 'switches': list(extra_args), 'failed_session_start': failed_start,
                'roles': {x['label']: x['by_role'] for x in (base, opened, after, after10)},
                'delta_open_vs_base': delta({'by_role': base['by_role']}, {'by_role': opened['by_role']}),
                'delta_after_return_vs_base': delta({'by_role': base['by_role']}, {'by_role': after['by_role']}),
                'delta_after_10_cycles_vs_base': delta({'by_role': base['by_role']}, {'by_role': after10['by_role']}),
                'browser_pss_kib': [x['browser']['pss_kib'] for x in (base, opened, after, after10)],
                'browser_uss_kib': [x['browser']['uss_kib'] for x in (base, opened, after, after10)],
                'browser_rss_kib': [x['browser']['rss_kib'] for x in (base, opened, after, after10)]}
    finally:
        s.close()


@contextmanager
def fresh_server():
    with tempfile.TemporaryDirectory(prefix='desmou-soak-') as root:
        root = Path(root).resolve(strict=True)
        refs = seed(root)[:2]  # alpha and beta are cached; the third reference is deliberately missing
        with running_server(root) as server:
            yield server, refs


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--mode', choices=('headed', 'headless'), default='headed')
    parser.add_argument('--cycles', type=int, default=100)
    parser.add_argument('--cells', default='all', help='comma list WxV, e.g. 1x1,4x8')
    parser.add_argument('--probe', action='store_true', help='also run the process-role / spare-renderer probe')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args(argv)
    if not 1 <= args.cycles <= 1000:
        parser.error('cycles out of range')
    cells = CELLS if args.cells == 'all' else [tuple(int(x) for x in c.split('x')) for c in args.cells.split(',')]
    for c in cells:
        if c not in CELLS:
            parser.error('unsupported cell %dx%d' % c)
    from playwright.sync_api import sync_playwright
    started = time.perf_counter()
    report = {'window_soak': 'running', 'mode': args.mode, 'platform': platform.platform(), 'python': platform.python_version(),
              'not_applicable': NOT_APPLICABLE, 'cells': [], 'os_window_identity': None}
    with offline_public_sources(), sync_playwright() as pw:
        # Each cell (and each probe) gets a fresh data root and server: a saved layout of
        # the previous session must not leak views into the next one.
        for windows, views in cells:
            t = time.perf_counter()
            with fresh_server() as (server, refs):
                cell = run_cell(pw, server, refs, args.mode, windows, views, args.cycles)
            cell['wall_s'] = round(time.perf_counter() - t, 1)
            report['cells'].append(cell)
            print(json.dumps({'cell_done': cell['cell'], 'wall_s': cell['wall_s'], 'warmup': cell['warmup_cycle0_to_1'],
                              'steady_growth': cell['growth_cycle1_to_last'], 'detach_ms': cell['detach_all_ms'],
                              'launch_to_ready_ms': cell['session_launch_to_ready_ms'], 'failed_start': cell['failed_session_start'],
                              'orphans': cell['orphans_after_last_cycle']}), flush=True)
        if args.probe:
            report['process_probe'] = []
            for switches, label in (((), 'default switches'), ((NO_SPARE,), 'spare renderer disabled (test only)')):
                with fresh_server() as (server, refs):
                    report['process_probe'].append(process_probe(pw, server, refs, args.mode, switches, label))
    report['os_window_identity'] = ('xwininfo' if sys.platform.startswith('linux') and args.mode == 'headed'
                                    else 'EnumWindows' if os.name == 'nt' and args.mode == 'headed' else 'not observed')
    report['window_soak'] = 'passed'
    report['wall_s'] = round(time.perf_counter() - started, 1)
    text = json.dumps(report)
    if args.out:
        # The full report (all samples) goes to the file; CI log lines are length-limited,
        # so print a compact summary without the per-sample records.
        args.out.write_text(text, encoding='utf-8')
        compact = dict(report, cells=[{k: v for k, v in c.items() if k != 'samples'} for c in report['cells']])
        text = json.dumps(compact)
    print(text)


if __name__ == '__main__':
    main()
