"""OPT-030 long session: repeated detach/return of D064 separate windows.

For each feasible cell of 1/2/4 separate windows x 1/4/8 views (a separate window holds
at least one view, so 2 or 4 windows with one view do not exist) the main window opens
W separate windows by a trusted click on each view's visible ⧉ control (one user
gesture per window, as Chromium requires), distributes the V views over them as tabs, waits until every window
is attached and its active view is rendered, then returns all views. The return method
rotates per cycle over the three user paths: ⇲ default position for each view, ↺ all to
default positions, and closing every OS window (pagehide). Each cycle verifies that no
window, page or browser window id is left behind.

Samples (after a forced GC and a short settle) at cycles 0, 1, 10, 25, 50, 75, 100 and
every 100th cycle after that (long runs, e.g. --cycles 500), plus the last:
process count and memory per role (tools.process_tree: browser/renderer/gpu/utility:*,
PDF workers), JS heap, Memory.getDOMCounters (documents, nodes, JS event listeners) of
the main renderer, the main document's element count, workspace bookkeeping (views,
mounts, hosts, groups, frames, focus order), long tasks and free PDF slots. A separate
probe explains extra Chromium processes by role and repeats the measurement with
Chromium's spare renderer disabled (test-only switch, never the production command).

OPT-030 attribution options (test-only, nothing changes in the product):
`--views courses|documents` opens only course views or only PDF views instead of the
alternating mix, so the two kinds of moved content can be compared.
The independent 0x8 cell cycles the same eight tabs inside a single group, with
no popups. It is never included in the original all-cells matrix.
`--memory-infra` adds to every closed-state sample a Chromium memory dump per process role
(allocators and private footprint, tools.memory_infra) and, on Linux, PSS by mapping
class, and reports their trend per 100 cycles; `--idle-probe S` samples the process roles
of an idle session (views open, no window cycles) every 30 s for S seconds, to tell
processes that Chromium starts on a timer from those caused by the cycles.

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
from tools.memory_infra import failed_dumps, memory_trend, renderer_classes, renderer_trend, slope_per_100
from tools.process_tree import NON_BROWSER, browser_subtotal, delta, sample, subtotal
from tools.synthetic_cache import offline_public_sources, seed

CELLS = [(1, 1), (1, 4), (2, 4), (4, 4), (1, 8), (2, 8), (4, 8)]
NOT_APPLICABLE = {'2x1': 'a separate window holds at least one view', '4x1': 'a separate window holds at least one view'}
SAMPLE_AT = (0, 1, 10, 25, 50, 75, 100)
VIEW_KINDS = ('mixed', 'courses', 'documents')
RETURNS = ('default', 'reset', 'os_close')
NO_SPARE = '--disable-features=SpareRendererForSitePerProcess'
# Test-only experiment arms (never the production command). `no_occlusion` keeps occluded
# windows foreground for rendering: Chromium on Windows marks a window that other windows
# cover completely as hidden (native occlusion tracking) and stops producing its frames.
ARMS = {
    'default': (),
    'no_spare': (NO_SPARE,),
    'no_occlusion': ('--disable-backgrounding-occluded-windows', '--disable-features=CalculateNativeWinOcclusion'),
    # OPT-030: Chromium draws the omnibox popup of each browser window as WebUI in the shared
    # top-chrome renderer (renderer:top_chrome); this arm uses the native popup instead.
    'no_webui_omnibox': ('--disable-features=WebUIOmniboxPopup,WebUIOmniboxAimPopup,WebUIOmniboxFullPopup',),
}


# What each test-only arm must change in the process roles of every sample; an arm whose
# switch a newer Chromium ignores would otherwise look like "no difference" (review R-11).
ARM_EXPECT = {
    'no_spare': lambda roles: roles.get('renderer', 0) <= 1,
    'no_webui_omnibox': lambda roles: 'renderer:top_chrome' not in roles,
}


def arm_effective(arm, samples):
    """True/False when the arm has an observable effect to check, else None."""
    check = ARM_EXPECT.get(arm)
    return None if check is None else all(check(x.get('by_role') or {}) for x in samples)


class Failure(AssertionError):
    pass


def sample_points(cycles):
    """Closed-state sample cycles: 1, 10, 25, 50, 75, 100, then every 100th, and the last."""
    return {n for n in SAMPLE_AT if 1 <= n <= cycles} | set(range(200, cycles + 1, 100)) | {cycles}


def os_windows():
    """Visible top-level OS windows titled 'DesMou…', or None when not observable."""
    if sys.platform.startswith('linux') and os.environ.get('DISPLAY') and shutil.which('xwininfo'):
        for attempt in range(5):
            try:  # a window destroyed during the tree query makes xwininfo fail (BadWindow): retry
                raw = subprocess.check_output(['xwininfo', '-root', '-tree'], encoding='utf-8', errors='replace',
                                              stderr=subprocess.DEVNULL, timeout=10)
                break
            except subprocess.TimeoutExpired as exc:
                raise Failure('xwininfo did not report window identities within 10 s') from exc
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

    def __init__(self, pw, server, mode, extra_args=(), memory_infra=False):
        self.server, self.mode, self.memory_infra = server, mode, memory_infra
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
        url = server.origin + '/#boot:' + server.issue_launch_ticket() + ':en'  # D080: launcher path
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
            elements:document.getElementsByTagName("*").length,long_tasks:window.__soakLong,
            detached:{
                annotations:[...annViews].filter(v=>!v.element.isConnected).length,
                discussions:[...threadsBoxes.keys()].filter(b=>!b.isConnected).length,
                chips:[...shellThreadChips].filter(b=>!b.isConnected).length,
                slots:[...shellThreadSlots].filter(s=>!s.td.isConnected).length,
                cells:[...wfBoardCells].filter(s=>!s.td.isConnected).length,
                boards:[...wfBoardMounts].filter(m=>!m.el.isConnected).length,
                forums:[...forumTabs.keys()].filter(b=>!b.isConnected).length,
                files:[...inboxCourseBoxes].filter(b=>!b.isConnected).length,
                docs:[...docsCourseBoxes].filter(b=>!b.isConnected).length
            }})''')
        tree = sample([os.getpid()])
        memory = {f: {r: v for r, v in (tree[f + '_by_role_kib'] or {}).items() if r not in NON_BROWSER}
                  for f in ('pss', 'uss', 'private', 'rss') if tree[f + '_by_role_kib'] is not None}
        visible = os_windows()
        shot = {'label': label, 'heap_used_bytes': heap, 'dom_counters': dom, 'app': app,
                'browser': browser_subtotal(tree), 'browser_kib_by_role': memory,
                'pdf_workers': subtotal(tree, lambda r: r == 'pdf_worker')['processes'],
                'by_role': {r: n for r, n in tree['by_role'].items() if r not in ('python', 'driver', 'other')},
                'pages': len(self.context.pages), 'os_windows': None if visible is None else len(visible)}
        if self.memory_infra:
            shot['memory_infra'] = self.memory_attribution()
        return shot

    def memory_attribution(self):
        """Chromium memory dump per process role (tools.memory_infra), with Linux mapping
        classes; the browser tree is the descendants of this harness, as in sample()."""
        import psutil
        from tools.memory_infra import attribute, memory_dump, unmatched
        dump = memory_dump(self.browser, self.page.wait_for_timeout)
        if 'error' in dump:
            return {'error': dump['error']}
        pids = {p.pid: p for p in psutil.Process(os.getpid()).children(recursive=True)}
        return {'success': dump['success'], 'unmatched_processes': unmatched(dump, pids),
                'by_role': attribute(dump, pids, smaps=sys.platform.startswith('linux'))}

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


def open_views(s, refs, count, kinds='mixed'):
    """Open `count` views in the main window: alternating pinned PDF documents and courses
    (mixed, the default), only courses, or only documents (alternating the cached PDFs)."""
    # USER D249: by course or kind a PDF opened again shows the open view; this soak measures N
    # independent views and windows (OPT-030), so it groups by hand, as before D249.
    s.page.evaluate('''async ()=>{
        for (let i = 0; i < 200 && !(typeof settingsLoaded !== "undefined" && settingsLoaded); i++) await new Promise(r=>setTimeout(r,50));
        if (dockGrouping() !== "manual" && !(await dockSetGrouping({grouping: "manual"}))) throw Error("grouping by hand not saved");
    }''')
    ids = s.page.evaluate('''([n, paths, kinds])=>{
        const docs = data.artifacts.filter(a=>paths.includes(a.path)), courses = data.courses.slice(0, n);
        for (let i = 0; i < n; i++) {
          const doc = kinds === "documents" || (kinds === "mixed" && i % 2 === 0);
          const a = docs[i % docs.length];
          if (doc) workspaceOpen("document", {snapshot: data.snapshot, path: a.path, blob: a.blob});
          else workspaceOpen("course", courses[kinds === "courses" ? i % courses.length : i].id);
        }
        const opened = dockTabs().filter(t=>t.kind!=="home");
        const pdfs = opened.filter(t=>t.kind==="document").length;
        const expected = kinds==="courses" ? 0 : kinds==="documents" ? n : Math.ceil(n/2);
        if (pdfs!==expected || opened.filter(t=>t.kind==="course").length!==n-expected)
            throw Error("unexpected course/PDF split");
        return opened.map(t=>t.id);
    }''', [count, [r['path'] for r in refs], kinds])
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


# OPT-093. No additional windows. Return to the reference tab after eight
# ordinary tab switches, checking actual teardown, remount and page decoding.
TAB_SETUP_JS = '''ids=>{
    for(const id of ids)if(dockGroupOf(id).id!=="left" && !dockPlace(id,"tab",{group:"left"}))
        throw Error("cannot group tabs");
    dockActivate("left",ids[0]);
}'''
TAB_LAP_JS = '''async ids=>{
    if (dockGroupOf(ids[0])?.active!==ids[0] || !ids.every(id=>dockGroupOf(id).id==="left"))
        throw Error("expected a single active tab group");
    let previous=ids[0], mounts=0, rasters=0;
    for (const id of [...ids.slice(1),ids[0]]) {
        if (dockMounts.has(id)) throw Error("target was already mounted");
        dockActivate("left",id);
        const panel=dockMounts.get(id)?.panel;
        if (!panel?.isConnected || panel.ownerDocument!==document || dockMounts.has(previous) || auxHosts.size)
            throw Error("tab lifecycle changed");
        mounts++;
        if (dockTabs().find(v=>v.id===id).kind==="document") {
            const start=performance.now();
            while (!panel.dataset.pdfReady) {
                if (panel.dataset.pdfError || performance.now()-start>30000) throw Error("PDF not ready");
                await new Promise(resolve=>setTimeout(resolve,10));
            }
            rasters++;
        }
        previous=id;
    }
    return [mounts,rasters];
}'''


def tab_lap(s, ids, kinds):
    start = time.perf_counter()
    counts = s.page.evaluate(TAB_LAP_JS, ids)
    if counts != [8, 8 if kinds == 'documents' else 0] or len(s.context.pages) != 1:
        raise Failure('unexpected tab or page count')
    return (time.perf_counter() - start) * 1000


def cycle(s, ids, windows, method, base_windows, while_open=None, n=0, stats=None, cascade=False):
    """Detach all views into `windows` separate windows, verify, return them by `method`.

    Returns (detach_ms, return_ms); `while_open(session, distinct_window_ids)` runs while
    the windows are open and is excluded from both timings. `stats` collects the main
    window's visibility/focus at each click and each window's open-to-ready time.
    `cascade` (harness experiment) moves each new window 40 px further than the previous one
    right after it is created, so that no separate window covers another one completely;
    the product opens every ⧉ window at the same offset from the main window.
    """
    t0 = time.perf_counter()
    groups = []
    for w in range(windows):
        # Open each window the way a user does: activate the view's tab in the main window and
        # press its visible ⧉ control (a trusted click). A script-level CDP gesture let only
        # one popup per cycle through on Windows CI (4e946a5, 2e0131f: "Window unavailable").
        s.page.bring_to_front()
        s.page.evaluate('id=>{const g=dockGroupOf(id); dockActivate(g.id, id)}', ids[w])
        hidden, focused = s.page.evaluate('()=>[document.visibilityState==="hidden", document.hasFocus()]')
        if stats is not None:
            stats['main_hidden_at_click'] += hidden
            stats['main_unfocused_at_click'] += not focused
        area = s.page.evaluate('id=>dockGroupOf(id).id', ids[w])
        s.page.locator(f'#{area} [data-dock-action="detach"][data-action-view="{ids[w]}"]').click()
        try:
            s.poll('(id)=>dockGroupOf(id)?.place==="window"', ids[w], 10, 'view placed in a separate window')
        except Failure:
            raise Failure('cycle %d, window %d: separate window refused (popup or limit): %r' % (n, w + 1, diagnose(s)))
        groups.append(s.page.evaluate('id=>dockGroupOf(id).id', ids[w]))
        if cascade and w:
            s.page.evaluate('([g, d])=>{const h=auxHosts.get(g); try{h.win.moveTo(h.win.screenX+d, h.win.screenY+d)}catch{}}',
                            [groups[-1], 40 * w])
    try:
        s.poll('(w)=>auxHosts.size===w && [...auxHosts.values()].every(h=>h.state==="open")', windows, 20, 'windows open')
    except Failure:
        raise Failure('cycle %d: windows not open after 20 s: %r' % (n, diagnose(s)))
    if stats is not None:
        stats['aux_ready_ms'] += s.page.evaluate('()=>[...auxHosts.values()].map(h=>h.readyMs)')
    for i in range(windows, len(ids)):
        if not s.page.evaluate('([id, g])=>dockPlace(id, "tab", {group: g})', [ids[i], groups[i % windows]]):
            raise Failure('cycle %d: tab move into a separate window refused' % n)
    try:
        s.poll(ATTACHED_JS, [ids, windows], 30, 'views attached and rendered')
    except Failure:
        raise Failure('cycle %d: views not attached and rendered after 30 s: %r' % (n, diagnose(s)))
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


DIAGNOSE_JS = '''()=>{
    // [visibilityState, hasFocus, screenX, screenY, outerWidth, outerHeight] of a window
    const win=(w)=>{try{const d=w.document; return [d.visibilityState, d.hasFocus(), w.screenX, w.screenY, w.outerWidth, w.outerHeight]}catch{return null}};
    const docs=dockTabs().filter(t=>t.kind==="document").map(t=>{
      const g=dockGroupOf(t.id), p=dockMounts.get(t.id)?.panel, text=p?.querySelector(".pdf-status")?.textContent ?? null;
      const status=text===null?null:text===pdfWord("ready")?"ready":text===pdfWord("loading")?"loading":text===pdfWord("unavailable")?"unavailable":"other";
      return {place:g?.place ?? null, active:g?.active===t.id, ready:!!p?.dataset.pdfReady, status,
              decode_pending:!!p && !p.dataset.pdfReady && !!p.querySelector(".pdf-viewport img")?.getAttribute("src"),
              error:p?.dataset.pdfError ?? null,
              visibility:p ? p.ownerDocument.visibilityState : null}});
    return {hosts:[...auxHosts.values()].map(h=>{
              let closed="?", ready="?";
              try{closed=h.win.closed}catch{}
              try{ready=h.win.document.readyState}catch{}
              return {state:h.state, closed, ready, ms:Math.round(performance.now()-h.started), ready_ms:h.readyMs, window:win(h.win)}}),
            main:win(window), screen:[screen.availLeft, screen.availTop, screen.availWidth, screen.availHeight],
            failures:auxFailures, documents:docs, status:document.getElementById("window-status")?.textContent || null}}'''


def diagnose(s):
    """Hosts, window visibility/focus/geometry, document views, failure causes, pages, OS
    windows and shed server connections at a failure (states and sizes only, no URLs)."""
    state = s.page.evaluate(DIAGNOSE_JS)
    windows = os_windows()
    state.update(pages=len(s.context.pages), os_windows=None if windows is None else len(windows),
                 shed_connections=s.server.shed_connections, pdf_failures=dict(s.server.pdf_failures))
    return state


def slots_free(server):
    first = server.pdf_slot.acquire(blocking=False)
    second = first and server.pdf_slot.acquire(blocking=False)
    if second:
        server.pdf_slot.release()
    if first:
        server.pdf_slot.release()
    return bool(second)


def settled_snapshot(s, ids, label):
    """Closed-state sample with the same view (the first one: a PDF document unless only
    courses are open) active and rendered, so that DOM/listener/heap growth compares the
    same mounted content every time."""
    s.page.evaluate('id=>dockActivate(dockGroupOf(id).id, id)', ids[0])
    s.poll('''id=>{const t=dockTabs().find(v=>v.id===id), p=dockMounts.get(id)?.panel;
        return !!p && (t?.kind!=="document" || !!p.dataset.pdfReady)}''', ids[0], 30, 'reference view rendered')
    return s.snapshot(label)


def open_sampler(samples, n, windows):
    def hook(session, distinct):
        shot = session.snapshot('cycle %d, %d windows open' % (n, windows))
        shot['distinct_browser_windows'] = distinct
        samples.append(shot)
    return hook


def start_session(pw, server, mode, extra_args=(), memory_infra=False):
    """Launch with one visible retry: a start that is not ready in 60 s is recorded with what
    the window showed (startup evidence), not hidden, and the soak goes on with a new start."""
    try:
        return Session(pw, server, mode, extra_args, memory_infra), None
    except Failure as first:
        return Session(pw, server, mode, extra_args, memory_infra), str(first)


def write_report(path, report, running=None):
    """Write the report atomically (a partial file never replaces a complete one). While a cell
    runs, its samples so far go into `running_cell`, so an interrupted or killed run keeps its
    evidence up to the last sample (iteration 08 review R-07)."""
    data = report if running is None else dict(report, running_cell=running)
    part = path.with_name(path.name + '.part')
    part.write_text(json.dumps(data), encoding='utf-8')
    os.replace(part, path)


def run_cell(pw, server, refs, mode, windows, views, cycles, extra_args=(), cascade=False, kinds='mixed',
             memory_infra=False, on_sample=None):
    """`on_sample(samples)` runs after every closed-state sample (incremental report)."""
    s, failed_start = start_session(pw, server, mode, extra_args, memory_infra)
    try:
        ids = open_views(s, refs, views, kinds)
        if not windows:
            s.page.evaluate(TAB_SETUP_JS, ids)
        s.poll(RENDERED_JS, None, 30, 'first view rendered')
        visible = os_windows()
        base_windows = None if visible is None else len(visible)
        samples, detach, back, methods = [settled_snapshot(s, ids, 'cycle 0')], [], [], {m: 0 for m in RETURNS}

        def checkpoint(n):
            # Attribute the existing long-run trend without changing the app,
            # forcing allocator dumps, or sampling the open popup interval.
            if sys.platform.startswith('linux') and cycles >= 500 and n >= 100:
                import psutil
                from tools.process_tree import role
                shot = samples[-1]
                try:
                    children = psutil.Process(os.getpid()).children(recursive=True)
                    shot['renderer_classes_kib'] = renderer_classes(children, role, shot['by_role'].get('renderer', 0))
                except (psutil.Error, OSError):
                    shot['renderer_classes_kib'] = None
            if on_sample:
                on_sample(samples)
            shot = samples[-1]
            stale = shot['app']['detached']
            if cycles >= 500:
                print(json.dumps({'cell_sampled': '%dx%d' % (windows, views), 'cycle': n,
                                  'documents': shot['dom_counters']['documents'], 'heap_bytes': shot['heap_used_bytes'],
                                  'detached': stale}), flush=True)
            if any(stale.values()):
                raise Failure('cycle %d: detached panel registrations %r' % (n, stale))

        checkpoint(0)
        stats = {'main_hidden_at_click': 0, 'main_unfocused_at_click': 0, 'aux_ready_ms': []}
        sample_at = sample_points(cycles)
        laps = []
        for n in range(1, cycles + 1):
            if not windows:
                laps.append(tab_lap(s, ids, kinds))
                if n in sample_at:
                    samples.append(settled_snapshot(s, ids, 'cycle %d' % n))
                    checkpoint(n)
                continue
            method = RETURNS[(n - 1) % len(RETURNS)]
            # One sample while the separate windows are open, in the first and last cycle.
            hook = open_sampler(samples, n, windows) if n in (1, cycles) else None
            d, r = cycle(s, ids, windows, method, base_windows, hook, n, stats, cascade)
            detach.append(d)
            back.append(r)
            methods[method] += 1
            if cycles >= 500 and (n in sample_at or n % 25 == 0):
                print(json.dumps({'cell_progress': '%dx%d' % (windows, views), 'cycle': n,
                                  'returned_by': method}), flush=True)
            if n in sample_at:
                samples.append(settled_snapshot(s, ids, 'cycle %d' % n))
                checkpoint(n)
        if s.errors or s.foreign:
            raise Failure('page errors %r / foreign requests %r' % (s.errors[:3], s.foreign[:3]))
        closed = [x for x in samples if 'windows open' not in x['label']]
        first, warm, last = closed[0], closed[1], closed[-1]
        return {
            'cell': '%dx%d' % (windows, views), 'windows': windows, 'views': views, 'cycles': cycles,
            'view_kinds': kinds, 'browser_version': s.browser.version,
            'return_methods': methods,
            **({'tab_lap_ms': distribution(laps), 'remounts': len(laps)*views,
                'decoded': len(laps)*views if kinds == 'documents' else 0} if not windows else
               {'detach_all_ms': distribution(detach), 'return_all_ms': distribution(back)}),
            'samples': samples,
            # One-time growth of the first cycle (registry, caches, first window) is reported
            # apart from the steady state after it, which is what a leak would show.
            'warmup_cycle0_to_1': growth(first, warm),
            'growth_cycle1_to_last': growth(warm, last),
            'long_trend': long_trend(samples),
            'orphans_after_last_cycle': {'pages': last['pages'] - 1, 'hosts': last['app']['hosts'],
                                         'pdf_workers': last['pdf_workers'],
                                         'os_windows': None if base_windows is None else last['os_windows'] - base_windows},
            'pdf_slots_free': slots_free(server), 'long_tasks': last['app']['long_tasks'],
            'session_launch_to_ready_ms': s.ready_ms, 'failed_session_start': failed_start,
            'main_hidden_at_click': stats['main_hidden_at_click'], 'main_unfocused_at_click': stats['main_unfocused_at_click'],
            'aux_open_to_ready_ms': distribution([x for x in stats['aux_ready_ms'] if x is not None]) if windows else None,
            'aux_failures': s.page.evaluate('()=>auxFailures'), 'shed_connections': server.shed_connections,
            'pdf_failures': dict(server.pdf_failures),
            'switches': list(extra_args), 'layout': 'cascade' if cascade else 'stacked',
        }
    finally:
        s.close()


def diff(a, b):
    return None if a is None or b is None else a - b


def long_trend(samples, start=100):
    """Steady-state trend of closed-state samples from cycle `start` on (needs at least three
    such samples, e.g. --cycles 500): browser memory per 100 cycles, total and by role
    (PSS where the platform has it, else USS, else RSS), DOM nodes, listeners and heap."""
    closed = [(int(x['label'].split()[1]), x) for x in samples if 'windows open' not in x['label']]
    points = [(n, x) for n, x in closed if n >= start]
    if len(points) < 3:
        return None
    metric = next((f for f in ('pss', 'uss', 'rss') if all(x['browser'][f + '_kib'] is not None for _, x in points)), None)
    roles = set.intersection(*(set((x['browser_kib_by_role'].get(metric) or {})) for _, x in points)) if metric else set()
    every = set().union(*(set((x['browser_kib_by_role'].get(metric) or {})) for _, x in points)) if metric else set()
    return {
        'from_cycle': start, 'cycles': [n for n, _ in points], 'metric': metric,
        'browser_kib_per_100_cycles': slope_per_100([(n, x['browser'][metric + '_kib']) for n, x in points]) if metric else None,
        'by_role_kib_per_100_cycles': {r: slope_per_100([(n, x['browser_kib_by_role'][metric][r]) for n, x in points])
                                       for r in sorted(roles)},
        'browser_kib': [x['browser'][metric + '_kib'] for _, x in points] if metric else None,
        'dom_nodes_per_100_cycles': slope_per_100([(n, x['dom_counters']['nodes']) for n, x in points]),
        'js_listeners_per_100_cycles': slope_per_100([(n, x['dom_counters']['jsEventListeners']) for n, x in points]),
        'heap_bytes_per_100_cycles': slope_per_100([(n, x['heap_used_bytes']) for n, x in points]),
        'processes': [x['browser']['processes'] for _, x in points],
        # Every role at every point (0 where absent), so that a process that starts during
        # the run is attributed instead of only inflating the total slope.
        'by_role_kib': {r: [(x['browser_kib_by_role'].get(metric) or {}).get(r, 0) for _, x in points]
                        for r in sorted(every)},
        'roles_entering': sorted(every - roles),
        'renderer_pss_classes': renderer_trend(points),
        'memory_infra': memory_trend(points),
        'memory_infra_failed_samples': failed_dumps(points),
    }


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


def idle_probe(pw, server, refs, mode, seconds, kinds='mixed'):
    """Process roles and browser memory of an idle session (8 views open, no window cycles)
    every 30 s: a role that appears here starts on Chromium's own schedule, not because of
    the separate-window cycles."""
    s, failed_start = start_session(pw, server, mode)
    try:
        ids = open_views(s, refs, 8, kinds)
        s.poll(RENDERED_JS, None, 30, 'first view rendered')
        points, t0 = [], time.monotonic()
        while True:
            elapsed = time.monotonic() - t0
            tree = sample([os.getpid()])
            points.append({'s': round(elapsed), 'by_role': {r: n for r, n in tree['by_role'].items() if r not in NON_BROWSER},
                           'browser': browser_subtotal(tree)})
            if elapsed >= seconds:
                break
            s.page.wait_for_timeout(int(min(30, seconds - elapsed) * 1000))
        first = points[0]['by_role']
        appeared = {}
        for p in points:
            for r, n in p['by_role'].items():
                if n > first.get(r, 0) and r not in appeared:
                    appeared[r] = p['s']
        return {'seconds': seconds, 'views': len(ids), 'failed_session_start': failed_start,
                'browser_version': s.browser.version, 'samples': points,
                'roles_appeared_at_s': appeared}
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
    parser.add_argument('--cells', default='all', help='comma list WxV, e.g. 1x1,4x8 or 0x8 for the separate tab control')
    parser.add_argument('--probe', action='store_true', help='also run the process-role / spare-renderer probe')
    parser.add_argument('--arm', choices=sorted(ARMS), default='default',
                        help='test-only Chromium switches for an experiment (never the production command)')
    parser.add_argument('--layout', choices=('stacked', 'cascade'), default='stacked',
                        help='stacked: windows where the product opens them; cascade: harness offsets each new one')
    parser.add_argument('--continue', dest='keep_going', action='store_true',
                        help='record a failed cell and go on with the next one; exit 1 at the end')
    parser.add_argument('--views', choices=VIEW_KINDS, default='mixed',
                        help='kind of the opened views (OPT-030 attribution: courses vs documents)')
    parser.add_argument('--memory-infra', action='store_true',
                        help='add a Chromium memory dump per role (and Linux mapping classes) to each sample')
    parser.add_argument('--idle-probe', type=int, default=0, metavar='SECONDS',
                        help='also sample the process roles of an idle session every 30 s for SECONDS')
    parser.add_argument('--out', type=Path)
    args = parser.parse_args(argv)
    if not 0 <= args.idle_probe <= 1800:
        parser.error('idle probe out of range')
    if not 1 <= args.cycles <= 1000:
        parser.error('cycles out of range')
    cells = CELLS if args.cells == 'all' else [tuple(int(x) for x in c.split('x')) for c in args.cells.split(',')]
    for c in cells:
        if cells == [(0, 8)] and args.views != 'mixed' and args.layout == 'stacked' and not args.probe:
            continue
        if c not in CELLS:
            parser.error('unsupported cell %dx%d' % c)
    from playwright.sync_api import sync_playwright
    # The in-process server's portable worker writes redacted failure categories (stage,
    # exception class, trap/OS code); no effect on the Linux native worker.
    os.environ['DESMOU_PDF_DIAGNOSTICS'] = '1'
    started = time.perf_counter()
    report = {'window_soak': 'running', 'mode': args.mode, 'platform': platform.platform(), 'python': platform.python_version(),
              'arm': args.arm, 'switches': list(ARMS[args.arm]), 'layout': args.layout, 'not_applicable': NOT_APPLICABLE, 'cells': [],
              'view_kinds': args.views, 'memory_infra': args.memory_infra, 'failed_cells': [], 'os_window_identity': None}
    with offline_public_sources(), sync_playwright() as pw:
        # Each cell (and each probe) gets a fresh data root and server: a saved layout of
        # the previous session must not leak views into the next one.
        for windows, views in cells:
            t = time.perf_counter()
            progress = {'cell': '%dx%d' % (windows, views), 'samples': []}

            def checkpoint(samples, progress=progress, t=t):
                progress['samples'], progress['wall_s'] = samples, round(time.perf_counter() - t, 1)
                if args.out:
                    write_report(args.out, report, progress)
            try:
                with fresh_server() as (server, refs):
                    cell = run_cell(pw, server, refs, args.mode, windows, views, args.cycles, ARMS[args.arm],
                                    args.layout == 'cascade', args.views, args.memory_infra, checkpoint)
            except Failure as failure:
                if args.out:  # keep the failed cell's samples up to the failure next to the report
                    write_report(args.out, report, dict(progress, failure=str(failure)[:4000]))
                if not args.keep_going:
                    raise
                record = {'cell': '%dx%d' % (windows, views), 'failure': str(failure)[:4000],
                          'wall_s': round(time.perf_counter() - t, 1), 'samples_before_failure': progress['samples']}
                report['failed_cells'].append(record)
                print(json.dumps({'cell_failed': record['cell'], 'arm': args.arm, 'layout': args.layout, 'failure': record['failure']}), flush=True)
                continue
            cell['wall_s'] = round(time.perf_counter() - t, 1)
            cell['arm_effective'] = arm_effective(args.arm, cell['samples'])
            if cell['arm_effective'] is False:
                # Kept with its data (the report is still written); the run exits 1 at the end.
                report['failed_cells'].append({'cell': cell['cell'], 'wall_s': cell['wall_s'],
                                               'failure': 'test-only arm %s had no effect on the process roles (switch ignored?)' % args.arm})
            report['cells'].append(cell)
            if args.out:
                write_report(args.out, report)
            print(json.dumps({'cell_done': cell['cell'], 'arm': args.arm, 'layout': args.layout, 'views': args.views,
                              'browser_version': cell['browser_version'], 'wall_s': cell['wall_s'], 'warmup': cell['warmup_cycle0_to_1'],
                              'steady_growth': cell['growth_cycle1_to_last'], **({'tab_lap_ms': cell['tab_lap_ms']} if not windows else {'detach_ms': cell['detach_all_ms']}),
                              'launch_to_ready_ms': cell['session_launch_to_ready_ms'], 'failed_start': cell['failed_session_start'],
                              'orphans': cell['orphans_after_last_cycle'], 'aux_open_to_ready_ms': cell['aux_open_to_ready_ms'],
                              'long_trend': cell['long_trend'],
                              'aux_failures': cell['aux_failures'], 'shed_connections': cell['shed_connections'],
                              'pdf_failures': cell['pdf_failures'],
                              'main_hidden_at_click': cell['main_hidden_at_click'],
                              'main_unfocused_at_click': cell['main_unfocused_at_click']}), flush=True)
        if args.idle_probe:
            with fresh_server() as (server, refs):
                report['idle_probe'] = idle_probe(pw, server, refs, args.mode, args.idle_probe, args.views)
            print(json.dumps({'idle_probe': {k: v for k, v in report['idle_probe'].items() if k != 'samples'}}), flush=True)
        if args.probe:
            report['process_probe'] = []
            for switches, label in (((), 'default switches'), ((NO_SPARE,), 'spare renderer disabled (test only)')):
                with fresh_server() as (server, refs):
                    report['process_probe'].append(process_probe(pw, server, refs, args.mode, switches, label))
    report['os_window_identity'] = ('xwininfo' if sys.platform.startswith('linux') and args.mode == 'headed'
                                    else 'EnumWindows' if os.name == 'nt' and args.mode == 'headed' else 'not observed')
    report['window_soak'] = 'failed' if report['failed_cells'] else 'passed'
    report['wall_s'] = round(time.perf_counter() - started, 1)
    text = json.dumps(report)
    if args.out:
        # The full report (all samples) goes to the file; CI log lines are length-limited,
        # so print a compact summary without the per-sample records.
        write_report(args.out, report)
        compact = dict(report, cells=[{k: v for k, v in c.items() if k != 'samples'} for c in report['cells']],
                       failed_cells=[{k: v for k, v in c.items() if k != 'samples_before_failure'} for c in report['failed_cells']])
        text = json.dumps(compact)
    print(text)
    if report['failed_cells']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
