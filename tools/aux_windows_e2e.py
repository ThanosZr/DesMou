"""Headed Linux/X11 acceptance for D064 single-realm auxiliary windows (R41/R49, OPT-030).

Runs the production launcher command (Chromium --app, fresh profile) under Xvfb and
drives it with trusted input events over a test-only DevTools endpoint. Verifies real
distinct X11 top-level windows without a location bar, drag-out to a new OS window,
moving views between two aux windows, drag-back docking, Escape cancel, pagehide return,
preserved page/zoom/filters and an unsaved planner draft, PDF request continuity on
return and cancel/reap on close, popup denial fallback and no credential in aux URL or
storage. Measures detach latency, process count and aggregate RSS for the aux path and
for the legacy separate-Chromium NativeApp host on the same runner.

This is automated headed evidence on Xvfb (no window manager, one virtual screen). It
does not replace physical multi-monitor, DPI, OS focus or Windows/macOS acceptance.
"""
import json
import os
import re
import signal
import subprocess
import tempfile
import threading
import time
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit

from desmou.api.launcher import NativeApp, command, find_browser
from tools.browser_e2e import course_tab, running_server, list_view
from tools.docking_e2e import distribution
from tools.synthetic_cache import offline_public_sources, seed


def xwindows():
    for attempt in range(5):
        try:  # a window destroyed during the tree query makes xwininfo fail (BadWindow): retry
            raw = subprocess.check_output(['xwininfo', '-root', '-tree'], encoding='utf-8', errors='replace',
                                          stderr=subprocess.DEVNULL)
            break
        except subprocess.CalledProcessError:
            if attempt == 4:
                raise
            time.sleep(.05)
    found = {}
    for line in raw.splitlines():
        line = line.strip()
        if not line.startswith('0x') or '"DesMou' not in line:
            continue
        geometry = re.search(r'(\d+)x(\d+)[+-]-?\d+[+-]-?\d+\s+([+-]-?\d+)([+-]-?\d+)', line)
        found[line.split()[0]] = {'title': line.split('"')[1], 'width': int(geometry[1]), 'height': int(geometry[2]),
                                  'x': int(geometry[3]), 'y': int(geometry[4])} if geometry else {'title': line.split('"')[1]}
    return found


PUMP = []  # a page whose wait_for_timeout dispatches Playwright events (sync API)


def wait(predicate, timeout=20, label='condition'):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = predicate()
        if value:
            return value
        if PUMP:
            PUMP[0].wait_for_timeout(50)
        else:
            time.sleep(.05)
    raise AssertionError('timed out: ' + label)


def tree_metrics(*roots):
    import psutil
    procs, seen = [], set()
    for root in roots:
        try:
            parent = psutil.Process(root)
            for p in [parent, *parent.children(recursive=True)]:
                if p.pid not in seen:
                    seen.add(p.pid)
                    procs.append(p)
        except psutil.NoSuchProcess:
            pass
    rss = 0
    for p in procs:
        try:
            rss += p.memory_info().rss
        except psutil.NoSuchProcess:
            pass
    return {'processes': len(procs), 'aggregate_rss_kib': rss // 1024}


def settle_metrics(*roots):
    time.sleep(1.0)  # let renderer/GPU processes settle before sampling
    return tree_metrics(*roots)


def origin(page):
    # Exact viewport origin on screen: the window's frame is measured, not assumed.
    return page.evaluate('() => ({x: screenX + (outerWidth - innerWidth) / 2, y: screenY + outerHeight - innerHeight - (outerWidth - innerWidth) / 2})')


def set_bounds(context, page, left, top, width, height):
    cdp = context.new_cdp_session(page)
    try:
        window = cdp.send('Browser.getWindowForTarget')['windowId']
        cdp.send('Browser.setWindowBounds', {'windowId': window, 'bounds': {'windowState': 'normal'}})
        cdp.send('Browser.setWindowBounds', {'windowId': window, 'bounds': {'left': left, 'top': top, 'width': width, 'height': height}})
    finally:
        cdp.detach()
    wait(lambda: page.evaluate('[screenX, screenY, outerWidth, outerHeight]') == [left, top, width, height], 5, 'window bounds')


def drag(page, start, end_screen, steps=12, escape_before_release=False, source_closes=False, redraw=False):
    """Trusted press on a client point, moves in screen space, release (pointer captured).

    source_closes: the drop empties and closes the source window, which may close before
    Playwright acknowledges the release (TargetClosedError, CI at 184617d); only that error
    is tolerated, and the caller asserts the effect (window closed, view moved).
    """
    o = origin(page)
    page.mouse.move(*start)
    page.mouse.down()
    if redraw:
        assert page.evaluate('''() => {
            const held = dockDrag;
            if (!held) return false;
            render();
            return held === dockDrag && held.el.isConnected && held.el.hasPointerCapture(held.pointer);
        }'''), 'background redraw must preserve pointer capture'
    ex, ey = end_screen[0] - o['x'], end_screen[1] - o['y']
    for i in range(1, steps + 1):
        page.mouse.move(start[0] + (ex - start[0]) * i / steps, start[1] + (ey - start[1]) * i / steps)
    if escape_before_release:
        page.keyboard.press('Escape')
    if not source_closes:
        page.mouse.up()
        return
    from playwright.sync_api import Error
    try:
        page.mouse.up()
    except Error as exc:
        if 'closed' not in str(exc).lower():
            raise


def click_closing(locator):
    """Click a control whose action closes its own window (an emptied aux window closes).

    Playwright may report the target as closed while finishing the click; the effect is
    verified by the caller's next assertion, so only that specific error is tolerated.
    """
    from playwright.sync_api import Error
    try:
        locator.click()
    except Error as exc:
        if 'closed' not in str(exc).lower():
            raise


def centre(locator):
    box = locator.bounding_box()
    return box['x'] + box['width'] / 2, box['y'] + box['height'] / 2


class PausedRaster:
    """Pauses the first real raster child so a request is genuinely in flight."""
    def __init__(self, page, zoom):
        self.target = (str(page), str(zoom))
        self.lock = threading.Lock()
        self.spawned = threading.Event()
        self.children = []
        self.popen = subprocess.Popen

    def __call__(self, cmd, *args, **kwargs):
        child = self.popen(cmd, *args, **kwargs)
        # Page readiness can race with the preceding page's text/texts
        # worker. Only stop the selected raster, including the WASM cache form.
        if (isinstance(cmd, (list, tuple)) and len(cmd) >= 5 and cmd[1] == '-I'
                and Path(cmd[2]).name in ('pdf_worker.py', 'pdf_wasm_worker.py')
                and tuple(cmd[3:]) in (self.target, (*self.target, 'compiled'))):
            with self.lock:
                if not self.spawned.is_set():
                    os.kill(child.pid, signal.SIGSTOP)
                    self.children.append(child)
                    self.spawned.set()
        return child


def slots_free(server):
    first = server.pdf_slot.acquire(blocking=False)
    second = first and server.pdf_slot.acquire(blocking=False)
    if second:
        server.pdf_slot.release()
    if first:
        server.pdf_slot.release()
    return bool(second)


def main():
    from playwright.sync_api import expect, sync_playwright
    exe = find_browser()
    assert exe, 'Chromium executable absent'
    result = {}
    with tempfile.TemporaryDirectory(prefix='desmou-aux-e2e-') as root, tempfile.TemporaryDirectory(prefix='desmou-aux-profile-') as profile, offline_public_sources():
        root = Path(root).resolve()
        refs = seed(root)
        with running_server(root) as server:
            from desmou.api.pdf_raster_cache import RasterCache
            server.pdf_rasters = RasterCache(max_entries=0, max_bytes=0)  # every render is a real child
            # Test-only DevTools endpoint; the production command has no debugging port.
            args = command(exe, server.origin + '/#boot:' + server.issue_launch_ticket() + ':en', profile) + ['--remote-debugging-port=0']
            assert not any(a.startswith(('--window-position', '--window-size')) for a in args)
            proc = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            native = None
            try:
                port_file = Path(profile) / 'DevToolsActivePort'
                port = wait(lambda: port_file.exists() and port_file.read_text().split()[:1], 20, 'DevTools port')[0]
                with sync_playwright() as pw:
                    browser = pw.chromium.connect_over_cdp('http://127.0.0.1:' + port)
                    context = browser.contexts[0]
                    errors, foreign = [], []
                    host = urlsplit(server.origin).netloc

                    def watch(page):
                        page.on('pageerror', lambda e: errors.append(str(e)))
                    def inspect(request):
                        target = urlsplit(request.url.removeprefix('blob:'))
                        if target.scheme not in ('data', 'about') and target.netloc != host:
                            foreign.append(target.scheme + '://' + target.netloc)
                    context.on('page', watch)
                    context.on('request', inspect)
                    main = wait(lambda: next((p for p in context.pages if p.url.startswith(server.origin)), None), 20, 'app page')
                    watch(main)
                    PUMP.append(main)
                    main.set_default_timeout(20000)
                    expect(main.locator('#state')).to_have_text('Local cache loaded')
                    list_view(main)
                    set_bounds(context, main, 0, 0, 1100, 860)
                    main_ids = set(xwindows())
                    assert len(main_ids) >= 1, 'main app window absent on X11'
                    main_frame = main.evaluate('[outerWidth - innerWidth, outerHeight - innerHeight, locationbar.visible]')
                    before = settle_metrics(proc.pid)

                    # Course with year filter, then a pinned PDF view rendered in the main window.
                    course_id = main.evaluate('(p)=>data.artifacts.find(a=>a.path===p)?.course_id', refs[0]['path'])
                    # D346: the course page has no year select; a view's year comes from the exam session it was opened on (as Search opens it)
                    selected_year = str(main.evaluate('id => data.exams.find(e => e.course_id === id)?.year ?? ""', course_id))
                    main.evaluate("([id, y]) => dockOpen('course', id, {year: y, period: ''})", [course_id, selected_year])
                    course = main.locator('#left .panel').get_attribute('data-panel-view')
                    view_year = lambda: str(main.evaluate('id => dockTabs().find(t => t.id === id)?.year ?? null', course))
                    assert view_year() == selected_year, (view_year(), selected_year)
                    course_tab(main, 'files')  # D346: the files are on the course page's own tab
                    main.locator('#left .org-file').filter(has_text='alpha.pdf').get_by_role('button', name='Preview PDF').click()
                    expect(main.locator('#left .panel')).to_have_attribute('data-pdf-ready', '1:100')
                    doc = main.locator('#left .panel').get_attribute('data-panel-view')
                    main.evaluate('id=>{const p=dockMounts.get(id).panel;p.__desmouNode="same";window.__src=p.querySelector("img").src}', doc)

                    # 1) Drag the PDF tab out of the main window: a real OS window opens there.
                    start = centre(main.locator(f'#left [data-view="{doc}"]'))
                    with context.expect_page() as info:
                        t0 = time.perf_counter()
                        drag(main, start, (1500, 260), redraw=True)
                    aux1 = info.value
                    watch(aux1)
                    aux1.set_default_timeout(20000)
                    expect(aux1.locator(f'.panel[data-panel-view="{doc}"]')).to_be_attached()
                    detach_ms = round((time.perf_counter() - t0) * 1000, 2)
                    wait(lambda: len(set(xwindows()) - main_ids) == 1, 10, 'aux X11 window')
                    aux_id = (set(xwindows()) - main_ids).pop()
                    x11_aux = xwindows()[aux_id]
                    assert x11_aux['title'] == 'DesMou — Document · alpha.pdf', x11_aux
                    aux_frame = aux1.evaluate('[outerWidth - innerWidth, outerHeight - innerHeight, locationbar.visible, location.pathname, location.search, location.hash, sessionStorage.length, localStorage.length, document.cookie, window.name]')
                    assert aux_frame[:2] == main_frame[:2] and aux_frame[2] is False, (aux_frame, main_frame)
                    assert aux_frame[3:9] == ['/viewhost.html', '', '', 0, 0, ''], aux_frame
                    assert server.secret not in aux_frame[9] and server.secret not in aux1.content()
                    moved = main.evaluate('id=>{const p=dockMounts.get(id).panel;return [p.__desmouNode, p.ownerDocument!==document, p.querySelector("img").src===window.__src, p.dataset.pdfReady]}', doc)
                    assert moved == ['same', True, True, '1:100'], moved  # moved, not copied or re-rendered
                    timing = main.evaluate('auxMeasure')
                    after_aux = settle_metrics(proc.pid)
                    aux1.locator('[data-pdf="next"]').click()
                    expect(aux1.locator('.panel')).to_have_attribute('data-pdf-ready', '2:100')
                    aux1.locator('[data-pdf="in"]').click()
                    expect(aux1.locator('.panel')).to_have_attribute('data-pdf-ready', '2:125')
                    set_bounds(context, aux1, 1150, 40, 740, 500)

                    # 2) Second window from the placement menu, then move a view between windows.
                    main.locator(f'#left [data-dock-action="menu"][data-action-view="{course}"]').click()
                    with context.expect_page() as info:
                        main.locator('.dock-menu [data-place="window"]').click()
                    aux2 = info.value
                    watch(aux2)
                    aux2.set_default_timeout(20000)
                    expect(aux2.locator(f'.panel[data-panel-view="{course}"]')).to_be_attached()
                    assert view_year() == selected_year
                    set_bounds(context, aux2, 1150, 600, 740, 500)
                    assert len(set(xwindows()) - main_ids) == 2
                    o1 = origin(aux1)
                    tx, ty = centre(aux1.locator('.dock-head > .tabs:not(.dock-actions)'))
                    drag(aux2, centre(aux2.locator(f'[data-view="{course}"]')), (o1['x'] + tx + 120, o1['y'] + ty), source_closes=True)
                    wait(lambda: aux2.is_closed(), 10, 'emptied window closes')
                    expect(aux1.locator('.dock-head [data-view]')).to_have_count(2)
                    assert view_year() == selected_year
                    assert len(set(xwindows()) - main_ids) == 1

                    # 3) Drag the PDF back from its window onto the main left edge zone.
                    o_main = origin(main)
                    docks = main.locator('#docks').bounding_box()
                    aux1.locator(f'.dock-head [data-view="{doc}"]').click()  # inactive tabs unmount; state lives on the view
                    expect(aux1.locator(f'.panel[data-panel-view="{doc}"]')).to_have_attribute('data-pdf-ready', '2:125')
                    main.evaluate('id=>{dockMounts.get(id).panel.__desmouNode="back"}', doc)
                    drag(aux1, centre(aux1.locator(f'.dock-head [data-view="{doc}"]')),
                         (o_main['x'] + docks['x'] + 25, o_main['y'] + docks['y'] + docks['height'] / 2))
                    expect(main.locator(f'#left .panel[data-panel-view="{doc}"]')).to_have_attribute('data-pdf-ready', '2:125')
                    assert main.evaluate('id=>dockMounts.get(id).panel.__desmouNode', doc) == 'back'

                    # 4) Escape cancels a drag that already left the window.
                    pages = len(context.pages)
                    drag(main, centre(main.locator(f'#left [data-view="{doc}"]')), (1300, 820), escape_before_release=True)
                    main.wait_for_timeout(600)
                    assert len(context.pages) == pages and main.evaluate('id=>dockGroupOf(id).id', doc) == 'left'

                    # 5) Closing the OS window returns its view to the default position.
                    aux1.close()
                    expect(main.locator(f'#left [data-view="{course}"]')).to_have_count(1)
                    main.locator(f'#left [data-view="{course}"]').click()
                    assert view_year() == selected_year
                    wait(lambda: not set(xwindows()) - main_ids, 10, 'aux X11 window removed')
                    returned = main.evaluate('auxMeasure')

                    # 6) Unsaved planner draft survives detach and return (same realm, no transfer).
                    main.locator('#planner').click()
                    planner = main.locator('#left .planner-root')
                    planner.get_by_role('button', name='Notes', exact=True).click()
                    planner.locator('textarea').fill('Unsaved synthetic draft')
                    plan = main.locator('#left .panel').get_attribute('data-panel-view')
                    main.locator(f'#left [data-dock-action="menu"][data-action-view="{plan}"]').click()
                    with context.expect_page() as info:
                        main.locator('.dock-menu [data-place="window"]').click()
                    aux3 = info.value
                    watch(aux3)
                    aux3.set_default_timeout(20000)
                    expect(aux3.locator('textarea')).to_have_value('Unsaved synthetic draft')
                    aux3.locator('textarea').press('End')
                    aux3.locator('textarea').type(' + typed in window')
                    click_closing(aux3.locator('[data-dock-action="home"]'))
                    expect(main.locator('#left textarea')).to_have_value('Unsaved synthetic draft + typed in window')
                    assert main.evaluate("()=>plannerHasUnsaved(dockTabs().find(t=>t.kind==='planner'))")
                    wait(lambda: aux3.is_closed(), 10, 'planner window closes after return')

                    # 7) Popup denied: visible docked fallback, no ownership change.
                    main.evaluate('()=>{window.__open=window.open;window.open=()=>null}')
                    main.locator(f'#left [data-view="{doc}"]').click()
                    main.locator('#left [data-dock-action="detach"]').click()
                    expect(main.locator('#window-status')).to_have_text('Window unavailable; view retained in dock')
                    assert main.evaluate('id=>dockGroupOf(id).id', doc) == 'left' and main.evaluate('auxHosts.size') == 0
                    main.evaluate('()=>{window.open=window.__open}')

                    # 8) PDF in flight: return keeps the same request; closing the view cancels and reaps.
                    paused = PausedRaster(1, 100)
                    with patch('desmou.api.pdf_process.subprocess.Popen', side_effect=paused):
                        main.locator(f'#left [data-view="{course}"]').click()
                        course_tab(main, 'files')  # D346: the files are on the course page's own tab
                        main.locator('#left .org-file').filter(has_text='beta.pdf').get_by_role('button', name='Preview PDF').click()
                        assert paused.spawned.wait(15), 'raster child not started'
                        beta = main.locator('#left .panel').get_attribute('data-panel-view')
                        with context.expect_page() as info:
                            main.locator('#left [data-dock-action="detach"]').click()
                        aux4 = info.value
                        expect(aux4.locator(f'.panel[data-panel-view="{beta}"]')).to_be_attached()
                        assert paused.children[0].poll() is None, 'move must not cancel the in-flight render'
                        aux4.close()
                        expect(main.locator(f'#left .panel[data-panel-view="{beta}"]')).to_be_attached()
                        assert paused.children[0].poll() is None
                        os.kill(paused.children[0].pid, signal.SIGCONT)
                        expect(main.locator(f'#left .panel[data-panel-view="{beta}"]')).to_have_attribute('data-pdf-ready', '1:100')
                    paused = PausedRaster(2, 100)
                    with patch('desmou.api.pdf_process.subprocess.Popen', side_effect=paused):
                        with context.expect_page() as info:
                            main.locator('#left [data-dock-action="detach"]').click()
                        aux5 = info.value
                        aux5.locator('[data-pdf="next"]').click()
                        assert paused.spawned.wait(15), 'second raster child not started'
                        t1 = time.perf_counter()
                        with patch.object(server.pdf_requests, 'cancel', wraps=server.pdf_requests.cancel) as cancel:
                            click_closing(aux5.locator('[data-dock-action="close"]'))
                            try:
                                wait(lambda: paused.children[0].poll() is not None, 5, 'closed view reaps its raster child')
                            finally:
                                # Keep the original assertion and deadline. Never log request IDs or document references.
                                print(json.dumps({'aux_pdf_close': {'window_closed': aux5.is_closed(),
                                      'cancel_calls': cancel.call_count, 'reaped': paused.children[0].poll() is not None,
                                      'elapsed_ms': round((time.perf_counter() - t1) * 1000)}}), flush=True)
                        reap_ms = round((time.perf_counter() - t1) * 1000, 2)
                        wait(lambda: slots_free(server), 5, 'PDF slots reclaimed')
                        wait(lambda: aux5.is_closed(), 10, 'empty window closes')

                    # 9) Detach latency distribution (menu path) for OPT-030.
                    samples = []
                    for _ in range(5):
                        main.locator(f'#left [data-view="{course}"]').click()
                        t2 = time.perf_counter()
                        with context.expect_page() as info:
                            main.locator('#left [data-dock-action="detach"]').click()
                        aux = info.value
                        expect(aux.locator(f'.panel[data-panel-view="{course}"]')).to_be_attached()
                        samples.append((time.perf_counter() - t2) * 1000)
                        click_closing(aux.locator('[data-dock-action="home"]'))
                        wait(lambda: aux.is_closed(), 10, 'returned window closes')
                    assert main.evaluate('auxHosts.size') == 0 and not set(xwindows()) - main_ids
                    end_aux = settle_metrics(proc.pid)

                    # 10) Legacy separate-Chromium host (flag) on the same runner, for comparison.
                    server.native_windows.launch = lambda ticket, geometry: NativeApp(exe, server.origin, ticket, geometry)
                    view = {'id': 'legacy-native', 'kind': 'course', 'ref': main.evaluate('id=>dockTabs().find(t=>t.id===id).course', course),
                            'visible': True, 'page': 1, 'zoom': 100, 'year': '', 'period': ''}
                    t3 = time.perf_counter()
                    server.native_windows.create({'view': view, 'geometry': {'x': 1150, 'y': 40, 'width': 740, 'height': 500}, 'lang': 'en'})
                    wait(lambda: server.native_windows.list()['windows'][0]['state'] == 'active', 30, 'legacy child claimed')
                    wait(lambda: len(set(xwindows()) - main_ids) >= 1, 10, 'legacy X11 window')
                    native_ms = round((time.perf_counter() - t3) * 1000, 2)
                    native = server.native_windows.records['legacy-native']['host']
                    with_native = settle_metrics(proc.pid, native.proc.pid)
                    server.native_windows.close('legacy-native')
                    assert native.exited()
                    native = None
                    assert not errors, errors
                    assert not foreign, foreign
                    result = {
                        'aux_windows_linux_x11': 'passed', 'browser': browser.version,
                        'distinct_os_window': True, 'location_bar': False, 'aux_frame_equals_app_frame': aux_frame[:2],
                        'x11_aux_geometry': x11_aux, 'drag_out_to_window_ms': detach_ms,
                        'open_to_first_render_ms': timing.get('open_to_first_render_ms') if timing else None,
                        'close_to_return_render_ms': returned.get('close_to_return_render_ms') if returned else None,
                        'menu_detach_to_attached': distribution(samples),
                        'moved_not_copied': True, 'view_between_windows': True, 'drag_back_to_left_edge': True,
                        'escape_cancel': True, 'pagehide_return': True, 'filters_page_zoom_preserved': True,
                        'unsaved_planner_draft_preserved': True, 'popup_denied_fallback': True,
                        'pdf_request_survives_return': True, 'closed_view_reap_ms': reap_ms, 'both_slots_reclaimed': True,
                        'credential_in_aux_url_or_storage': False,
                        'opt030_processes_kib': {'before': before, 'one_aux_window': after_aux, 'after_aux_cycles': end_aux,
                                                  'legacy_native_one_window': with_native},
                        'legacy_native_create_to_active_ms': native_ms,
                        'physical_multimonitor_dpi_focus': 'open',
                    }
            finally:
                if native is not None:
                    native.close()
                proc.terminate()
                try:
                    proc.wait(5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
    print(json.dumps(result))


if __name__ == '__main__':
    main()
