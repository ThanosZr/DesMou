"""Developer-only Chromium acceptance of the tab strip at the top (USER D188), offline, on the
synthetic seeded snapshot (headless; no OS window identity claimed; the physical R49 gates stay
open).

Checks: the strip with its Workspace tab and the drop hint; a view moved to the strip from its
placement menu and by dragging its tab onto the strip; the strip page covering the workspace and
the Workspace tab bringing the areas back; a new view opening as the next strip tab while a strip
tab is shown; tab groups from a tab's menu (new group, join), the group's name and colour from its
chip's menu, collapse and expand; Ctrl+PageDown/PageUp; "⇲" back to the view's area; close with
✕; the layout (strip, groups, the shown page) after a reload; no browser error, no request
outside DesMou.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import tempfile
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, list_view, require, running_server
from tools.docking_e2e import assert_clean, state
from tools.e2e_wait import wait_js


def drag(page, source, target):
    a, b = source.bounding_box(), target.bounding_box()
    page.mouse.move(a['x'] + a['width'] / 2, a['y'] + a['height'] / 2)
    page.mouse.down()
    page.mouse.move(b['x'] + b['width'] / 2, b['y'] + b['height'] / 2, steps=8)
    page.mouse.up()


def run(browser, server, out, reload_expected=None):
    from playwright.sync_api import expect
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(15000)
    errors, foreign = [], []
    origin = urlsplit(server.origin)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
    try:
        page.goto(server.origin + '/#' + server.secret + ':en')
        expect(page.locator('#state')).to_have_text('Local cache loaded')
        list_view(page)
        # The strip's own tab groups (D188) are the "by hand" grouping since USER D249; by course
        # the strip groups itself (tools/grouping_e2e.py).
        if reload_expected is None:
            page.evaluate("dockSetGrouping({grouping: 'manual'})")
            wait_js(page, "() => settingsValue.workspace.grouping === 'manual'")
        strip = page.locator('#strip')
        if reload_expected is not None:
            expect(strip.locator('.strip-chip')).to_have_text('Exams')
            assert_clean(page)
            snap = state(page)
            require(snap.get('strip') == reload_expected['strip'], 'strip after reload: %r' % snap.get('strip'))
            require([g['tabs'] for g in snap['groups']] == [g['tabs'] for g in reload_expected['groups']], 'groups after reload')
            expect(page.locator('#strip-page')).to_be_visible()
            out['reload'] = 'passed'
            require(not errors and not foreign, 'errors %r / requests %r' % (errors[:2], foreign[:2]))
            return
        expect(strip.locator('[data-strip="workspace"]')).to_have_attribute('aria-selected', 'true')
        expect(strip.locator('.strip-hint')).to_have_text('Drag a view here to keep it as a tab at the top')
        expect(page.locator('#strip-page')).to_be_hidden()
        # From the placement menu: the Chat view becomes a tab at the top and fills the main area.
        page.locator('#chat').click()
        expect(page.locator('.chat-root')).to_be_visible()
        page.locator('#left [data-dock-action="menu"]').click()
        page.locator('.dock-menu [data-place="strip"]').click()
        expect(strip.locator('.strip-item .strip-tab')).to_have_text(['Chat'])
        expect(strip.locator('.strip-item.current .strip-tab')).to_have_text('Chat')
        expect(page.locator('#strip-page .chat-root')).to_be_visible()
        expect(page.locator('#left')).to_be_hidden()  # covered: the docks are not visible
        # The Workspace tab brings the areas back.
        strip.locator('[data-strip="workspace"]').click()
        expect(page.locator('#strip-page')).to_be_hidden()
        expect(page.locator('#left')).to_be_visible()
        # Drag a docked tab onto the strip.
        page.locator('#planner').click()
        tab = page.locator('#left .dock-tab', has_text='Personal planner')
        drag(page, tab, strip.locator('.strip-item').first)
        expect(strip.locator('.strip-item .strip-tab')).to_have_text(['Personal planner', 'Chat'])
        expect(strip.locator('.strip-item.current .strip-tab')).to_have_text('Personal planner')
        # While a strip tab is shown, a new view opens as the next tab at the top.
        page.locator('#courses button[data-cm-course]', has_text='Σήματα και Συστήματα').first.click()
        page.locator('#courses button[data-cm-course]', has_text='Γραμμική Άλγεβρα').first.click()
        expect(strip.locator('.strip-item .strip-tab')).to_have_text(['Personal planner', 'Σήματα και Συστήματα', 'Γραμμική Άλγεβρα', 'Chat'])
        # Tab groups: a new group from a tab's menu, then a second tab joins it.
        strip.locator('.strip-tab', has_text='Σήματα και Συστήματα').click(button='right')
        page.locator('.dock-menu [data-place="strip-new-group"]').click()
        chip = strip.locator('.strip-chip')
        expect(chip).to_have_count(1)
        chip.click(button='right')
        menu = page.locator('.strip-group-menu')
        menu.locator('input').fill('Exams')
        menu.locator('input').press('Enter')
        expect(chip).to_have_text('Exams')
        chip.click(button='right')
        page.locator('.strip-group-menu [data-strip-color="red"]').click()
        expect(chip).to_have_class('strip-chip tg-red')
        strip.locator('.strip-tab', has_text='Γραμμική Άλγεβρα').click(button='right')
        page.locator('.dock-menu [data-place^="strip-join:"]').click()
        expect(strip.locator('.strip-item.grouped .strip-tab')).to_have_text(['Σήματα και Συστήματα', 'Γραμμική Άλγεβρα'])
        # Collapse: the group's tabs hide; the shown tab moves outside the group.
        strip.locator('.strip-tab', has_text='Γραμμική Άλγεβρα').click()
        chip.click()
        expect(chip).to_have_attribute('aria-expanded', 'false')
        expect(strip.locator('.strip-item.grouped')).to_have_count(0)
        expect(strip.locator('.strip-item.current .strip-tab')).not_to_have_text('Γραμμική Άλγεβρα')
        chip.click()
        expect(strip.locator('.strip-item.grouped')).to_have_count(2)
        # Ctrl+PageDown / Ctrl+PageUp go through the pages (the workspace first).
        strip.locator('[data-strip="workspace"]').click()
        page.keyboard.press('Control+PageDown')
        expect(strip.locator('.strip-item.current .strip-tab')).to_have_text('Personal planner')
        page.keyboard.press('Control+PageUp')
        expect(strip.locator('[data-strip="workspace"]')).to_have_attribute('aria-selected', 'true')
        # Dragging a strip tab to the right edge of the main area docks it there and shows the workspace.
        strip.locator('.strip-tab', has_text='Chat').click()
        docks = page.locator('#docks').bounding_box()
        chat_tab = strip.locator('.strip-tab', has_text='Chat')
        a = chat_tab.bounding_box()
        page.mouse.move(a['x'] + a['width'] / 2, a['y'] + a['height'] / 2)
        page.mouse.down()
        page.mouse.move(docks['x'] + docks['width'] - 20, docks['y'] + docks['height'] / 3, steps=10)
        page.mouse.up()
        expect(page.locator('#right .dock-tab', has_text='Chat')).to_have_count(1)
        expect(strip.locator('[data-strip="workspace"]')).to_have_attribute('aria-selected', 'true')
        expect(strip.locator('.strip-item .strip-tab')).to_have_text(['Personal planner', 'Σήματα και Συστήματα', 'Γραμμική Άλγεβρα'])
        # "⇲" sends a strip tab back to its area and shows the workspace.
        strip.locator('.strip-tab', has_text='Personal planner').click()
        page.locator('#strip-page [data-dock-action="home"]').click()
        expect(page.locator('#left .dock-tab', has_text='Personal planner')).to_have_count(1)
        expect(strip.locator('[data-strip="workspace"]')).to_have_attribute('aria-selected', 'true')
        # ✕ closes a strip tab (Help opened while a strip tab is shown, so it is a strip tab).
        strip.locator('.strip-tab', has_text='Γραμμική Άλγεβρα').click()
        page.locator('#help').click()
        expect(strip.locator('.strip-item .strip-tab')).to_have_text(['Σήματα και Συστήματα', 'Γραμμική Άλγεβρα', 'Help'])
        strip.locator('[data-strip-close]').last.click()
        expect(strip.locator('.strip-item .strip-tab')).to_have_text(['Σήματα και Συστήματα', 'Γραμμική Άλγεβρα'])
        strip.locator('.strip-tab', has_text='Σήματα και Συστήματα').click()
        assert_clean(page)
        snap = state(page)
        require(snap['strip']['shown'] and snap['strip']['groups'][0]['name'] == 'Exams' and snap['strip']['groups'][0]['color'] == 'red', 'saved strip %r' % snap['strip'])
        out['session'] = {'strip_tabs': 2, 'groups': 1, 'moves': 5}
        require(not errors, 'browser errors %r' % errors[:3])
        require(not foreign, 'non-local requests %r' % foreign[:3])
        return snap
    finally:
        context.close()


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    out = {}
    with tempfile.TemporaryDirectory(prefix='desmou-strip-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        browser = launch_engine(playwright)
        try:
            with running_server(root) as server:
                snap = run(browser, server, out)
            with running_server(root) as server:  # a restart on the same folder
                run(browser, server, out, reload_expected=snap)
        finally:
            browser.close()
    print(json.dumps({'strip_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'controlled offline', **out}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
