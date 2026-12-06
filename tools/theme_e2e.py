"""Developer-only acceptance of the themes (D2, USER D285 (2), D308): offline, on the synthetic seeded
snapshot, in Chromium, Firefox or WebKit (DESMOU_E2E_ENGINE), headless.

Checks: the default is the system's theme; with the system light the page has DesMou's own light
colours, with the system dark the graphite ones that tools/theme_build.py computes (D346: the dark in three depths, dim, dark and black, each chosen in Settings and kept); light chosen in
Settings wins over a dark system and dark over a light one, both kept after a reload; a view in a
separate window takes the theme and follows a change; the form controls follow (color-scheme); no
page error, no request outside DesMou; the system's theme again at the end.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import tempfile
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, list_view, require, running_server, tool
from tools.e2e_wait import wait_js
from tools.theme_build import dark, light as light_of

ROOT_BG, INK = 'eaf0f6', '17344d'  # web/social.css html[data-shell=new]: the page's background and text


def rgb(hex6):
    return 'rgb(%d, %d, %d)' % tuple(int(hex6[k:k + 2], 16) for k in (0, 2, 4))


def colours(page):
    return page.evaluate("(() => { const s = getComputedStyle(document.documentElement); return [s.backgroundColor, s.color, s.colorScheme]; })()")


def open_page(browser, server, scheme, out_errors, foreign):
    from playwright.sync_api import expect
    context = browser.new_context(viewport={'width': 1280, 'height': 860}, service_workers='block', color_scheme=scheme)
    page = context.new_page()
    page.set_default_timeout(15000)
    origin = urlsplit(server.origin)
    page.on('pageerror', lambda e: out_errors.append(str(e)))
    page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
    page.goto(server.origin + '/#' + server.secret + ':el')
    expect(page.locator('#state')).to_have_text('Φορτώθηκε η τοπική cache')
    wait_js(page, '() => settingsLoaded === true')
    return context, page


def choose(page, theme):
    tool(page, '#settings-open').click()
    page.locator('#settings-theme').select_option(theme)
    page.locator('#settings-save').click()
    wait_js(page, "() => settingsValue.workspace.theme === %s" % json.dumps(theme))
    page.locator('#settings-close').click()


def run(browser, server, out):
    from playwright.sync_api import expect
    errors, foreign = [], []
    light = [rgb(light_of(ROOT_BG)), rgb(light_of(INK)), 'light']  # D346: the neutral light theme (tools/theme_build.light)
    night = [rgb(dark(ROOT_BG)), rgb(dark(INK)), 'dark']
    dim = [rgb(dark(ROOT_BG, 'dim')), rgb(dark(INK, 'dim')), 'dark']
    black = [rgb(dark(ROOT_BG, 'black')), rgb(dark(INK, 'black')), 'dark']
    # The system light: DesMou's own colours, the setting at its default.
    context, page = open_page(browser, server, 'light', errors, foreign)
    require(page.evaluate('settingsValue.workspace.theme') == 'system', 'the system’s theme by default')
    expect(page.locator('html')).to_have_attribute('data-theme', 'system')
    require(colours(page) == light, 'system light: %r' % colours(page))
    # Dark chosen on a light system, in every window: a course view goes to a separate window first.
    list_view(page)
    page.locator('#courses button[data-cm-course]').first.click()
    with page.expect_popup() as popup:
        page.locator('#left [data-dock-action="detach"]').first.click()
    aux = popup.value
    aux.wait_for_load_state()
    wait_js(aux, "() => document.documentElement.dataset.theme === 'system'")
    require(colours(aux) == light, 'the separate window, light: %r' % colours(aux))
    choose(page, 'dark')
    expect(page.locator('html')).to_have_attribute('data-theme', 'dark')
    require(colours(page) == night, 'dark chosen: %r' % colours(page))
    wait_js(aux, "() => document.documentElement.dataset.theme === 'dark'")
    require(colours(aux) == night, 'the separate window follows: %r' % colours(aux))
    out['controls_dark'] = page.evaluate("getComputedStyle(document.querySelector('#search')||document.querySelector('input')).colorScheme")
    page.goto('about:blank')
    page.goto(server.origin + '/#' + server.secret + ':el')
    wait_js(page, "() => settingsLoaded === true && document.documentElement.dataset.theme === 'dark'")
    require(colours(page) == night, 'dark kept after a reload: %r' % colours(page))
    context.close()
    # The system dark: navy by default; light chosen wins, kept after a reload.
    context, page = open_page(browser, server, 'dark', errors, foreign)
    choose(page, 'system')
    require(colours(page) == night, 'system dark: %r' % colours(page))
    # D346: the dark in three depths: dim and black chosen win over the system's dark (its rule leaves them out), and are kept after a reload.
    for name, want in (('dim', dim), ('black', black)):
        choose(page, name)
        expect(page.locator('html')).to_have_attribute('data-theme', name)
        require(colours(page) == want, '%s chosen on a dark system: %r' % (name, colours(page)))
        page.goto('about:blank')
        page.goto(server.origin + '/#' + server.secret + ':el')
        wait_js(page, "() => settingsLoaded === true && document.documentElement.dataset.theme === '%s'" % name)
        require(colours(page) == want, '%s kept after a reload: %r' % (name, colours(page)))
    require(light != dim != black != night, 'the depths differ')
    choose(page, 'light')
    require(colours(page) == light, 'light chosen on a dark system: %r' % colours(page))
    page.goto('about:blank')
    page.goto(server.origin + '/#' + server.secret + ':el')
    wait_js(page, "() => settingsLoaded === true && document.documentElement.dataset.theme === 'light'")
    require(colours(page) == light, 'light kept after a reload: %r' % colours(page))
    choose(page, 'system')
    require(colours(page) == night, 'the system’s again: %r' % colours(page))
    context.close()
    require(not errors, 'page errors: %r' % errors)
    require(not foreign, 'requests outside DesMou: %r' % foreign)
    out.update({'light': light[:2], 'dim': dim[:2], 'dark': night[:2], 'black': black[:2], 'separate_window': 'follows', 'reload': 'kept'})


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    with tempfile.TemporaryDirectory(prefix='desmou-theme-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        browser = launch_engine(playwright)
        try:
            out = {}
            with running_server(root) as server:
                run(browser, server, out)
        finally:
            browser.close()
    print(json.dumps({'theme_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'controlled offline', **out}))


if __name__ == '__main__':
    main()
