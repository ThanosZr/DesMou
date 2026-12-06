"""Cross-platform Chromium acceptance of the v4 placement model and D064 aux windows.

Headless (popups are pages; no OS window identity, focus or multi-monitor claim): runs on
Linux, Windows and macOS. Covers the separate-window path through the visible controls
(⧉, ▾ menu, ⇲), moving views between the main window and a separate window, in-app
floating windows with edge resize, maximize and Escape, the bottom area, reset of all
positions, saved layouts with a separate window restored as an explicit reopen action,
popup denial fallback and no credential in the auxiliary page. Real OS windows, drag-out
and X11 identity are tools/aux_windows_e2e.py (headed Linux).
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import platform
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import course_tab, running_server, list_view, tool, tools_close
from tools.docking_e2e import wait_state
from tools.synthetic_cache import offline_public_sources, seed


def main():
    from playwright.sync_api import expect, sync_playwright
    out = {}
    with tempfile.TemporaryDirectory(prefix='desmou-window-e2e-') as directory, sync_playwright() as pw, offline_public_sources():
        root = Path(directory).resolve(strict=True)
        refs = seed(root)
        browser = launch_engine(pw)
        try:
            errors, foreign = [], []

            # D306: WebKit and Chromium report «ResizeObserver loop completed with undelivered notifications»
            # as an error event when a ResizeObserver's callback changes the layout; the notifications come in
            # the next frame. It is the browser's notice, not a script error: it alone is left out, said here.
            def record(error):
                text = str(error)
                if text.strip() != 'ResizeObserver loop completed with undelivered notifications.':
                    errors.append(text)

            def session_page(server):
                context = browser.new_context(viewport={'width': 1400, 'height': 900}, service_workers='block')
                origin = urlsplit(server.origin)

                def inspect(request):
                    target = urlsplit(request.url.removeprefix('blob:'))
                    if (target.scheme, target.netloc) != (origin.scheme, origin.netloc):
                        foreign.append(True)
                context.on('page', lambda p: p.on('pageerror', lambda e: record(e)))
                context.on('request', inspect)
                page = context.new_page()
                page.on('pageerror', lambda e: record(e))
                page.set_default_timeout(40000)
                page.goto(server.origin + '/#' + server.secret + ':en')
                expect(page.locator('#state')).to_have_text('Local cache loaded')
                list_view(page)
                return context, page

            with running_server(root) as server:
                context, page = session_page(server)
                assert page.evaluate('()=>window.open!==workspaceOpen')
                # R49 "/#popout tab" regression, in the real browser realm: no script
                # declaration may replace a native Window method (tests/test_web_globals_js.js
                # checks every member statically) and window.status stays the native string.
                replaced = page.evaluate('''()=>["open","close","stop","focus","blur","print","alert","confirm","prompt",
                  "find","postMessage","scroll","scrollTo","scrollBy","moveTo","moveBy","resizeTo","resizeBy",
                  "getComputedStyle","getSelection","matchMedia","requestAnimationFrame","setTimeout","fetch",
                  "addEventListener"].filter(n=>typeof window[n]!=="function"||
                  !Function.prototype.toString.call(window[n]).includes("[native code]"))''')
                assert replaced == [], replaced
                assert page.evaluate('typeof window.status') == 'string'
                # The removed child-realm URL: no tab, no window, no session, fragment erased.
                stale = context.new_page()
                stale.goto(server.origin + '/#popout:' + 'a' * 16 + ':en')
                expect(stale.locator('#state')).to_have_text('Request failed; existing cache remains available.')
                assert stale.evaluate('[location.hash, dockTabs().map(t=>t.kind), auxHosts.size, connected]') == ['', ['home'], 0, False]
                assert 'popout' not in stale.title().lower() and len(context.pages) == 2
                stale.close()
                out['popout_fragment'] = 'no tab, no window, unauthenticated, fragment erased'
                index = page.evaluate('(p)=>data.courses.findIndex(c=>c.id===data.artifacts.find(a=>a.path===p).course_id)', refs[0]['path'])
                # D346: the course page has no year select (its exam grid replaced the filters); a view's year comes from the exam it was
                # opened on, as Search opens it. The view keeps it through the moves between windows and the restart.
                cid = page.evaluate('i => data.courses[i].id', index)
                year = str(page.evaluate('id => data.artifacts.find(a => a.course_id === id).year', cid))
                page.evaluate("([id, y]) => dockOpen('course', id, {year: y, period: ''})", [cid, year])
                course = page.locator('#left .panel').get_attribute('data-panel-view')
                course_tab(page, 'files')
                page.locator('#left .org-file').filter(has_text='alpha.pdf').get_by_role('button', name='Preview PDF').click()
                expect(page.locator('#left .panel')).to_have_attribute('data-pdf-ready', '1:100', timeout=40000)
                doc = page.locator('#left .panel').get_attribute('data-panel-view')
                page.evaluate('id=>{dockMounts.get(id).panel.__desmouNode="same"}', doc)

                # Separate window via ⧉: the same mounted view moves into /viewhost.html.
                start = time.perf_counter()
                with page.expect_popup() as popup:
                    page.locator('#left [data-dock-action="detach"]').click()
                aux = popup.value
                expect(aux.locator(f'.panel[data-panel-view="{doc}"]')).to_have_attribute('data-pdf-ready', '1:100')
                out['detach_to_attached_ms'] = round((time.perf_counter() - start) * 1000, 2)
                assert page.evaluate('id=>dockMounts.get(id).panel.__desmouNode', doc) == 'same'
                state = aux.evaluate('[location.pathname,location.search,location.hash,sessionStorage.length,localStorage.length,document.cookie]')
                assert state == ['/viewhost.html', '', '', 0, 0, ''], state
                assert server.secret not in aux.content()
                tool(page, '#window-menu summary').click()
                expect(page.locator(f'#window-list [data-window-view="{doc}"]')).to_contain_text('Separate window')
                tool(page, '#window-menu summary').click()  # close the registry popover
                tools_close(page)
                aux.locator('[data-pdf="next"]').click()
                expect(aux.locator('.panel')).to_have_attribute('data-pdf-ready', '2:100', timeout=40000)
                aux.locator('[data-pdf="in"]').click()
                expect(aux.locator('.panel')).to_have_attribute('data-pdf-ready', '2:125', timeout=40000)
                group = page.evaluate('id=>dockGroupOf(id).id', doc)

                # Placement menu: the course goes as a tab into the separate window.
                page.locator(f'#left [data-dock-action="menu"][data-action-view="{course}"]').click()
                page.locator(f'.dock-menu [data-place="tab:{group}"]').click()
                expect(aux.locator('.dock-head [data-view]')).to_have_count(2)
                assert page.evaluate('id => dockTabs().find(t => t.id === id).year', course) == year
                # ⇲ returns the PDF to its default position with page/zoom.
                aux.locator(f'.dock-head [data-view="{doc}"]').click()
                aux.locator('[data-dock-action="home"]').click()
                expect(page.locator(f'#left .panel[data-panel-view="{doc}"]')).to_have_attribute('data-pdf-ready', '2:125', timeout=40000)
                wait_state(page, '()=>!dockDirty&&!dockWriting')
                saved = page.evaluate("api('/api/layout')")['current']
                assert saved['schema_version'] == 4 and [g['place'] for g in saved['groups']][3:] == ['window'], saved['groups']
                tool(page, '#window-menu summary').click()
                expect(page.locator('#window-list .window-group[data-window-group="' + group + '"]')).to_be_visible()
                tool(page, '#window-menu summary').click()
                tools_close(page)
                wait_state(page, '()=>!dockDirty&&!dockWriting')
                persisted = page.evaluate("api('/api/layout')")['current']
                assert persisted == page.evaluate('dockSnapshot()')
                context.close()

            # Restart: the separate window restores as a visible, explicit reopen action.
            with running_server(root) as server:
                context, page = session_page(server)
                assert page.evaluate('dockSnapshot()') == persisted
                frame = page.locator(f'#floats [data-group="{group}"]')
                expect(frame.locator('.frame-banner')).to_contain_text('Saved separate window')
                # D355: the placeholder of a closed window never covers the header, even when its saved place is the window's very top
                # (WebKit's popups report such a place; the ☰ of the narrow layout sat under it).
                page.evaluate("id => { const g = dockGroup(id); g.geometry = {...g.geometry, y: windowsOrigin(window).y}; dockFrameApply(g); }", group)
                head_bottom = page.evaluate("document.querySelector('body>header').getBoundingClientRect().bottom")
                frame_top = page.locator(f'#floats > section[data-group="{group}"]').bounding_box()['y']
                assert frame_top >= head_bottom - 1, ('the saved window\'s frame covers the header', frame_top, head_bottom)
                expect(frame.locator(f'.panel[data-panel-view="{course}"]')).to_be_attached()
                with page.expect_popup() as popup:
                    frame.locator('[data-dock-action="reopen"]').click()
                aux = popup.value
                expect(aux.locator(f'.panel[data-panel-view="{course}"]')).to_be_attached()
                assert page.evaluate('id => dockTabs().find(t => t.id === id).year', course) == year
                expect(frame).to_have_count(0)
                aux.close()  # closing the window returns its views to their default position
                expect(page.locator(f'#left [data-view="{course}"]')).to_have_count(1)
                wait_state(page, '()=>auxHosts.size===0')

                # Popup denied: visible docked fallback, no ownership change.
                page.evaluate('()=>{window.__open=window.open;window.open=()=>null}')
                page.locator(f'#left [data-view="{course}"]').click()
                page.locator('#left [data-dock-action="detach"]').click()
                expect(page.locator('#window-status')).to_have_text('Window unavailable; view retained in dock')
                assert page.evaluate('id=>dockGroupOf(id).id', course) == 'left' and page.evaluate('auxHosts.size') == 0
                # Recorded as popup blocking, not as a window that did not load.
                assert page.evaluate('()=>[auxFailures.last.reason, auxFailures.load_timeout]') == ['blocked', 0]
                page.evaluate('()=>{window.open=window.__open}')

                # In-app window: ⇱, resize from an edge, ⛶ maximize, Escape, dock bottom.
                page.locator(f'#left [data-dock-action="float"][data-action-view="{course}"]').click()
                frame = page.locator('#floats .dock-float').first
                expect(frame.locator(f'.panel[data-panel-view="{course}"]')).to_be_attached()
                fid = frame.get_attribute('data-group')
                before = page.evaluate('id=>({...dockGroup(id).geometry})', fid)
                handle = frame.locator('.frame-se').bounding_box()
                page.mouse.move(handle['x'] + 5, handle['y'] + 5)
                page.mouse.down()
                page.mouse.move(handle['x'] + 85, handle['y'] + 65, steps=6)
                page.mouse.up()
                after = page.evaluate('id=>({...dockGroup(id).geometry})', fid)
                assert after['width'] == before['width'] + 80 and after['height'] == before['height'] + 60, (before, after)
                frame.locator('[data-dock-action="max"]').click()
                expect(frame).to_have_class('dock-group dock-float maximized')
                page.keyboard.press('Escape')
                expect(frame).not_to_have_class('dock-group dock-float maximized')
                frame.locator('[data-dock-action="menu"]').click()
                page.locator('.dock-menu [data-place="bottom"]').click()
                expect(page.locator(f'#bottom .panel[data-panel-view="{course}"]')).to_be_attached()
                expect(page.locator('#floats .dock-float')).to_have_count(0)
                tool(page, '#view-menu summary').click()
                page.locator('#reset-positions').click()
                expect(page.locator(f'#left [data-view="{course}"]')).to_have_count(1)
                expect(page.locator('#bottom')).to_be_hidden()

                # Real race (Windows CI flake at 9f83183): the view moves back to the main
                # window while its raster decodes. Chromium rejects the pending decode()
                # (EncodingError) on adoption; the viewer must retry, not show "unavailable".
                # The hook starts the real move synchronously right after the real decode().
                page.locator(f'#left [data-view="{doc}"]').click()
                expect(page.locator(f'#left .panel[data-panel-view="{doc}"]')).to_have_attribute('data-pdf-ready', '2:125', timeout=40000)
                with page.expect_popup() as popup:
                    page.locator('#left [data-dock-action="detach"]').click()
                aux = popup.value
                expect(aux.locator(f'.panel[data-panel-view="{doc}"]')).to_have_attribute('data-pdf-ready', '2:125', timeout=40000)
                # The same patch in both windows: Firefox gives an adopted image the prototype of
                # its new window, Chromium and WebKit keep the first one (USER D257).
                patch = '''([id,main])=>{const w=main?window:window.opener;const original=HTMLImageElement.prototype.decode;
                  HTMLImageElement.prototype.decode=function(){const p=original.call(this);
                    if(this.closest(".panel")?.dataset.panelView===id&&!w.__moved){w.__moved=true;w.dockPlace(id,"default");}
                    return p;}}'''
                page.evaluate(patch, [doc, True])
                aux.evaluate(patch, [doc, False])
                aux.locator('[data-pdf="in"]').click()
                expect(page.locator(f'#left .panel[data-panel-view="{doc}"]')).to_have_attribute('data-pdf-ready', '2:150', timeout=40000)
                assert page.evaluate('window.__moved') is True
                assert page.locator(f'#left .panel[data-panel-view="{doc}"] .pdf-status').text_content() == 'Cached page ready'
                out['move_during_decode'] = 'recovered'
                assert not errors, errors
                assert not foreign, 'non-local request'
                context.close()
            out.update({'aux_windows_headless': 'passed', 'platform': platform.platform(), 'browser': browser.version,
                        'moved_not_copied': True, 'credential_in_aux': False, 'saved_window_reopen': True,
                        'popup_denied_fallback': True, 'in_app_resize_max_escape_bottom_reset': True,
                        'os_window_identity': 'not claimed (headless)'})
        finally:
            browser.close()
    print(json.dumps(out))


if __name__ == '__main__':
    main()
