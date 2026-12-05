"""Developer-only acceptance of the new DesMou shell (D3, USER D274, D285 (2), D290, D308): offline, on the
synthetic seeded snapshot, in Chromium, Firefox or WebKit (DESMOU_E2E_ENGINE), headless.

Checks: DesMou's own layout by default; «Νέα» chosen in Settings puts the left menu's buttons in a rail of
tiles at the window's left edge (each the same button: its accessible name and action unchanged, its words
its tooltip), the main area beside the rail, never under it; the DesMou mark, the name and who it is for in
the top bar, in Greek and in English, and in the window's title; a course from the sidebar and a view from a
tile open as before; U2's ▾ at the foot of the rail, its menu inside the window; a separate window takes the
shell and the name; the dark theme colours the rail; kept after a reload; a narrow window keeps the menu in
the sidebar; «Κλασική» again gives DesMou's layout and title back; no page error, no request outside DesMou.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import tempfile
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, list_view, require, running_server
from tools.e2e_wait import wait_js
from tools.theme_build import dark

RAIL = 70  # web/shell.css: the rail's width


def rgb(hex6):
    return 'rgb(%d, %d, %d)' % tuple(int(hex6[k:k + 2], 16) for k in (0, 2, 4))


def choose(page, shell):
    page.locator('#settings-open').click()
    page.locator('#settings-shell').select_option(shell)
    page.locator('#settings-save').click()
    wait_js(page, "() => settingsValue.workspace.shell === %s && document.documentElement.dataset.shell === %s" % (json.dumps(shell), json.dumps(shell)))
    page.locator('#settings-close').click()


def tiles(page):
    return page.evaluate("""() => [...document.querySelectorAll('aside nav > button')].filter(b => !b.hidden).map(b => {
        const r = b.getBoundingClientRect(); return {id: b.id, x: r.x, y: r.y, w: r.width, h: r.height, title: b.title, words: b.textContent.trim()}; })""")


def run(browser, server, out):
    from playwright.sync_api import expect
    errors, foreign = [], []
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block', color_scheme='light')
    page = context.new_page()
    page.set_default_timeout(15000)
    origin = urlsplit(server.origin)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
    url = server.origin + '/#' + server.secret + ':el'
    page.goto(url)
    expect(page.locator('#state')).to_have_text('Φορτώθηκε η τοπική cache')
    wait_js(page, '() => settingsLoaded === true')
    classic_title = page.title()
    # DesMou's own layout by default.
    require(page.evaluate('settingsValue.workspace.shell') == 'classic', 'Κλασική by default')
    expect(page.locator('html')).to_have_attribute('data-shell', 'classic')
    expect(page.locator('header .brand-word')).to_be_visible()
    expect(page.locator('header .brand-k')).to_be_hidden()
    require(page.evaluate("getComputedStyle(document.querySelector('aside nav')).position") != 'fixed', 'the menu in the sidebar')
    before = tiles(page)
    # «Νέα»: the rail, the mark, the name.
    choose(page, 'new')
    expect(page.locator('header .brand-word')).to_be_hidden()
    expect(page.locator('header .brand-k')).to_be_visible()
    expect(page.locator('header .brand-k .kgrad')).to_have_text('DesMou')
    expect(page.locator('header .brand-k .k3')).to_have_text('για φοιτητές ΣΗΜΜΥ ΕΜΠ')
    require(page.title() == 'DesMou — για φοιτητές ΣΗΜΜΥ ΕΜΠ', 'the window title: %r' % page.title())
    require(page.evaluate("getComputedStyle(document.querySelector('aside nav')).position") == 'fixed', 'the rail is fixed')
    rail = tiles(page)
    require([t['id'] for t in rail] == [t['id'] for t in before], 'the same buttons in the same order')
    shown = [t for t in rail if t['y'] + t['h'] <= 900 - 38]  # the rail scrolls; the tiles in view are checked
    require(len(shown) >= 8, 'tiles in view: %d' % len(shown))
    for t in shown:
        require(0 <= t['x'] and t['x'] + t['w'] <= RAIL and 40 <= t['w'] <= 52 and abs(t['w'] - t['h']) <= 1, 'a square tile in the rail: %r' % t)
        require(t['title'] == t['words'] and t['words'], 'its words are its tooltip: %r' % t)
    require(all(b['y'] > a['y'] for a, b in zip(shown, shown[1:])), 'tiles in a column')
    # The same accessible name as in «Κλασική» (the words, hidden by size, are still read; Chromium's tree).
    if browser.browser_type.name == 'chromium':
        ax = page.accessibility.snapshot(root=page.locator('aside nav > #inbox').element_handle())
        require(ax and ax.get('role') == 'button' and ax.get('name') == 'Εισερχόμενα', 'the accessible name: %r' % ax)
        out['accessible_name'] = ax['name']
    main_left = page.evaluate("document.querySelector('.layout > main').getBoundingClientRect().left")
    aside = page.evaluate("(() => { const r = document.querySelector('aside').getBoundingClientRect(); return [r.left, r.width]; })()")
    require(aside[0] >= RAIL - 1 and main_left >= aside[0] + aside[1] - 1, 'the sidebar and the main area beside the rail: %r %r' % (aside, main_left))
    # The same actions: a course from the sidebar, the Inbox from its tile.
    list_view(page)
    page.locator('#courses button[data-cm-course]').first.click()
    expect(page.locator('#left .panel').first).to_be_visible()
    page.locator('aside nav > #inbox').click()
    expect(page.locator('.inbox-root').first).to_be_visible()
    # U2's ▾ at the foot of the rail; its menu opens inside the window.
    more = page.locator('#menu-more').bounding_box()
    require(more['x'] + more['width'] <= RAIL and more['y'] + more['height'] <= 900, 'the ▾ at the foot of the rail: %r' % more)
    page.locator('#menu-more').click()
    pop = page.locator('#menu-more-pop').bounding_box()
    require(pop['x'] >= RAIL - 1 and pop['y'] >= 0 and pop['y'] + pop['height'] <= 900, 'its menu inside the window: %r' % pop)
    page.keyboard.press('Escape')
    expect(page.locator('#menu-more-pop')).to_have_count(0)
    # English.
    page.locator('#lang').select_option('en')
    expect(page.locator('header .brand-k .k3')).to_have_text('for ECE NTUA students')
    require(page.title() == 'DesMou — for ECE NTUA students', 'the title in English: %r' % page.title())
    page.locator('#lang').select_option('el')
    # A separate window takes the shell and the name.
    page.locator('#courses button[data-cm-course]').first.click()
    with page.expect_popup() as popup:
        page.locator('#left [data-dock-action="detach"]').first.click()
    aux = popup.value
    aux.wait_for_load_state()
    wait_js(aux, "() => document.documentElement.dataset.shell === 'new' && document.title.startsWith('DesMou — ')", debug='() => [document.documentElement.dataset.shell, document.title]')
    # The dark theme colours the rail as the mockup does.
    page.evaluate("settingsWorkspaceSave({theme: 'dark'})")
    wait_js(page, "() => document.documentElement.dataset.theme === 'dark'")
    require(page.evaluate("getComputedStyle(document.querySelector('aside nav')).backgroundColor") == rgb(dark('d3e6f5')) == rgb('0a1824'), 'the dark rail')
    page.evaluate("settingsWorkspaceSave({theme: 'system'})")
    wait_js(page, "() => document.documentElement.dataset.theme === 'system'")
    # Kept after a reload.
    page.goto('about:blank')
    page.goto(url)
    wait_js(page, "() => settingsLoaded === true && document.documentElement.dataset.shell === 'new'")
    require(page.title().startswith('DesMou'), 'the title after a reload')
    # A narrow window: the menu stays in the sidebar, the name stays.
    page.set_viewport_size({'width': 860, 'height': 900})
    require(page.evaluate("getComputedStyle(document.querySelector('aside nav')).position") != 'fixed', 'no rail under 900 px')
    expect(page.locator('header .brand-k')).to_be_visible()
    page.set_viewport_size({'width': 1440, 'height': 900})
    # «Κλασική» again.
    choose(page, 'classic')
    expect(page.locator('header .brand-word')).to_be_visible()
    expect(page.locator('header .brand-k')).to_be_hidden()
    require(page.title() == classic_title, 'DesMou’s title again: %r' % page.title())
    require(page.evaluate("getComputedStyle(document.querySelector('aside nav')).position") != 'fixed', 'the menu back in the sidebar')
    context.close()
    require(not errors, 'page errors: %r' % errors)
    require(not foreign, 'requests outside DesMou: %r' % foreign)
    out.update({'tiles': len(rail), 'tiles_in_view': len(shown), 'title': 'DesMou — για φοιτητές ΣΗΜΜΥ ΕΜΠ', 'separate_window': 'follows', 'reload': 'kept'})


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    with tempfile.TemporaryDirectory(prefix='desmou-shell-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        browser = launch_engine(playwright)
        try:
            out = {}
            with running_server(root) as server:
                run(browser, server, out)
        finally:
            browser.close()
    print(json.dumps({'shell_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'controlled offline', **out}, ensure_ascii=False))


if __name__ == '__main__':
    main()
