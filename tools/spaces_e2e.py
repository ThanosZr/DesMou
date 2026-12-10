"""Developer-only browser acceptance of S2b (D415, D420; docs/DESMOU_NAVIGATION_SPACES_DESIGN.md §3, §7) and of D426's display choices,
offline on the synthetic seeded snapshot.

Checks: «Όλα μαζί» at the first start, as before; «Μαθήματα» and «Κοινότητα» filter the views without closing any (the other space's tab
comes back as it was), the rail follows (Forum and Discord in both), the sidebar of «Κοινότητα» lists people and places where the courses
were; Alt+1/2/3; a course's channel from «Μαθήματα» switches to «Κοινότητα» and says so, and back returns; the space is saved and the next
load is served in it; a phone has the switch at the bottom; Settings ▸ «Τι εμφανίζεται» hides the parts the person unticks (the home's
picture here) and keeps the choice. Greek; light, dark and 390 px; no page error, nothing leaves DesMou.
"""
from tools.e2e_engine import launch as launch_engine  # chromium, firefox or webkit (USER D257)
import json
import time
import tempfile
from urllib.parse import urlsplit

from tools.browser_e2e import course_tab, foreign_request, require, running_server, list_view
from tools.e2e_wait import wait_js


def open_page(browser, server, scheme='light', width=1440):
    context = browser.new_context(viewport={'width': width, 'height': 900}, color_scheme=scheme, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(15000)
    errors, foreign = [], []
    origin = urlsplit(server.origin)
    page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(server.origin + '/#' + server.secret + ':el')
    wait_js(page, "() => typeof settingsLoaded !== 'undefined' && settingsLoaded === true")
    return context, page, errors, foreign


def shown_kinds(page):
    return page.evaluate("groups.filter(g => g.place !== 'window').flatMap(g => dockVisible(g).map(t => t.kind))")


def run(browser, root, out):
    from playwright.sync_api import expect
    with running_server(root) as server:
        server.opener = lambda url: None
        context, page, errors, foreign = open_page(browser, server)
        try:
            sw = page.locator('#k-spaces')
            for b, name in zip(('courses', 'community', 'all'), ('Μαθήματα', 'Κοινότητα', 'Όλα μαζί')):
                expect(sw.locator('[data-space=%s]' % b)).to_have_attribute('aria-label', name)
            expect(sw.locator('[aria-pressed=true]')).to_have_attribute('aria-label', 'Όλα μαζί')
            require(page.evaluate('document.documentElement.dataset.space') is None, 'no space attribute at the first start')
            list_view(page)
            page.locator('#courses [data-cm-course]', has_text='Γραμμική Άλγεβρα').first.click()
            expect(page.locator('.k-course:visible')).to_have_count(1)
            page.locator('#chat').click()
            expect(page.locator('.chat-root')).to_be_visible()
            views = page.evaluate('dockTabs().length')
            # «Μαθήματα»: the chat filtered out, not closed; the rail without the chat, with the Forum and Discord.
            sw.locator('[data-space=courses]').click()
            wait_js(page, "() => document.documentElement.dataset.space === 'courses'")
            require('chat' not in shown_kinds(page) and 'course' in shown_kinds(page), 'the chat behind, the course shown: %r' % shown_kinds(page))
            require(page.evaluate('dockTabs().length') == views, 'nothing closed')
            expect(page.locator('#chat')).to_be_hidden()
            for b in ('#planner', '#forum', '#discord', '#docs'):
                expect(page.locator(b)).to_be_visible()
            expect(page.locator('#courses')).to_be_visible()
            # Alt+2: «Κοινότητα»: the chat as it was, the course behind; people and places in the sidebar.
            page.locator('body').press('Alt+2')
            wait_js(page, "() => document.documentElement.dataset.space === 'community'")
            require('chat' in shown_kinds(page) and 'course' not in shown_kinds(page), 'the chat shown, the course behind: %r' % shown_kinds(page))
            expect(page.locator('.chat-root')).to_be_visible()
            for b in ('#chat', '#feed', '#profile', '#forum', '#discord'):
                expect(page.locator(b)).to_be_visible()
            expect(page.locator('#planner')).to_be_hidden()
            expect(page.locator('#courses')).to_be_hidden()
            side = page.locator('#k-community')
            expect(side.locator('h2')).to_have_text('Κοινότητα')
            expect(side.locator('.k-cat')).to_have_text(['Φίλοι', 'Συνομιλίες', 'Ομάδες', 'Κανάλια μαθημάτων', 'Γενικά κανάλια'])
            expect(side.locator('.k-comm-row', has_text='#γενικά')).to_be_visible()
            # Alt+1, then a course's channel crosses into «Κοινότητα», says so, and back returns.
            page.locator('body').press('Alt+1')
            wait_js(page, "() => document.documentElement.dataset.space === 'courses'")
            expect(page.locator('.k-course:visible')).to_have_count(1)
            panel = course_tab(page, 'channel')
            panel.locator('.course-chat').click()
            wait_js(page, "() => document.documentElement.dataset.space === 'community'")
            expect(page.locator('#k-space-say')).to_have_text('→ Κοινότητα')
            expect(page.locator('.chat-root')).to_be_visible()
            page.locator('#k-back').click()
            wait_js(page, "() => document.documentElement.dataset.space === 'courses'", debug="() => [document.documentElement.dataset.space, histState ? JSON.stringify(histState).slice(0, 300) : null]")
            expect(page.locator('.k-course:visible')).to_have_count(1)
            out['crossing'] = 'course channel -> «Κοινότητα», said; back -> «Μαθήματα»'
            # «Όλα μαζί» as before; the space is saved, and the next load is served in it.
            page.locator('body').press('Alt+3')
            wait_js(page, "() => document.documentElement.dataset.space === undefined")
            require('chat' in shown_kinds(page) and 'course' in shown_kinds(page), 'everything shown: %r' % shown_kinds(page))
            page.locator('body').press('Alt+2')
            wait_js(page, "() => settingsValue.workspace.space === 'community'")
            # D434: the page holds the new value before its save has reached the server (Firefox in the CI read it in between)
            deadline = time.monotonic() + 10
            while server.settings.read()['value']['workspace']['space'] != 'community' and time.monotonic() < deadline:
                page.wait_for_timeout(100)
            require(server.settings.read()['value']['workspace']['space'] == 'community', 'stored')
            require(not errors and not foreign, 'no page error, nothing outside DesMou: %r %r' % (errors[:3], foreign[:3]))
        finally:
            context.close()
        context, page, errors, foreign = open_page(browser, server, 'dark')
        try:
            require(page.evaluate('document.documentElement.dataset.space') == 'community', 'served in «Κοινότητα»')
            expect(page.locator('#k-spaces [aria-pressed=true]')).to_have_attribute('aria-label', 'Κοινότητα')
            # Settings ▸ «Τι εμφανίζεται»: the home's picture unticked and saved is hidden; ticked again it is back.
            page.locator('body').press('Alt+3')
            wait_js(page, "() => document.documentElement.dataset.space === undefined")
            wait_js(page, "() => settingsValue.workspace.space === 'all'")  # D434: the page shows the space at once; its save may wait 150 ms behind another
            page.evaluate("settingsOpen('settings-space')")
            dialog = page.locator('#settings-dialog')
            expect(dialog.locator('#settings-display legend')).to_have_text('Τι εμφανίζεται')
            expect(dialog.locator('#settings-space')).to_have_value('all')
            expect(dialog.locator('#settings-courses-panel')).to_have_value('pinned')
            box = dialog.locator('#settings-show-home-hero')
            expect(box).to_be_checked()
            box.uncheck()
            dialog.locator('#settings-save').click()
            wait_js(page, "() => settingsValue.workspace.hide.includes('home.hero')")
            dialog.locator('#settings-close').click()
            page.locator('#home').click()
            expect(page.locator('.hero').first).to_be_hidden()
            require(server.settings.read()['value']['workspace']['hide'] == ['home.hero'], 'stored')
            page.evaluate("settingsOpen('settings-space')")
            dialog.locator('#settings-show-home-hero').check()
            dialog.locator('#settings-save').click()
            wait_js(page, "() => !settingsValue.workspace.hide.length")
            dialog.locator('#settings-close').click()
            expect(page.locator('.hero').first).to_be_visible()
            out['display'] = 'the home picture hidden and shown again from Settings'
            require(not errors and not foreign, 'dark: %r %r' % (errors[:3], foreign[:3]))
        finally:
            context.close()
        context, page, errors, foreign = open_page(browser, server, 'light', 390)
        try:
            expect(page.locator('#k-spaces')).to_be_hidden()
            bar = page.locator('#k-spacebar')
            expect(bar).to_be_visible()
            bar.locator('[data-space=community]').click()
            wait_js(page, "() => document.documentElement.dataset.space === 'community'")
            expect(bar.locator('[aria-pressed=true]')).to_have_text('Κοινότητα')
            bar.locator('[data-space=all]').click()
            wait_js(page, "() => document.documentElement.dataset.space === undefined")
            require(not errors and not foreign, '390: %r %r' % (errors[:3], foreign[:3]))
            out['phone'] = 'the switch at the bottom'
        finally:
            context.close()


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    out = {}
    with tempfile.TemporaryDirectory(prefix='desmou-spaces-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        browser = launch_engine(playwright)
        try:
            run(browser, root, out)
        finally:
            browser.close()
    print(json.dumps({'spaces_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'none', **out}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
