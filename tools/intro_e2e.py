"""Developer-only acceptance of the startup picture's off switch (D384), in a real Chromium (DESMOU_E2E_ENGINE), headless, offline.

    python -m tools.intro_e2e

Automation hides the picture (navigator.webdriver, D378), so the page is given a script that says it is no automation before
any of its own runs. Checks: by default the picture is on the page at once and plays until «Είσοδος» (D428), shown once DesMou has loaded; Settings ▸ Open views has
the box, checked; unchecking it and saving writes `workspace.intro: false` in the stored settings; the next load of the page is
served with data-intro="off" and shows no picture at all (not even for an instant: it is looked for from the first frame);
checking it again brings the picture back. (A separate window and automation never show it: tests/test_brand_js.js.) The page contacts nothing outside DesMou.
"""
import tempfile
import time
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, require, running_server, tool
from tools.e2e_engine import launch as launch_engine
from tools.e2e_wait import wait_js
from tools.synthetic_cache import offline_public_sources, seed

HUMAN = "Object.defineProperty(Navigator.prototype, 'webdriver', {get: () => false, configurable: true});"
WATCH = ("window.__dmSeen = false; new MutationObserver(() => { if (document.getElementById('dm-intro')) window.__dmSeen = true; })"
         ".observe(document, {childList: true, subtree: true});")


def open_page(browser, server):
    errors, foreign = [], []
    context = browser.new_context(viewport={'width': 1280, 'height': 800}, service_workers='block', color_scheme='light')
    context.add_init_script(HUMAN + WATCH)
    page = context.new_page()
    page.set_default_timeout(15000)
    origin = urlsplit(server.origin)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
    page.goto(server.origin + '/#' + server.secret + ':en')
    return context, page, errors, foreign


def run(browser, server):
    from playwright.sync_api import expect
    report = {}
    # 1. By default: the picture is on the page at once; D428: it keeps playing after DesMou has loaded, and «Enter» (Είσοδος) lets the person in.
    context, page, errors, foreign = open_page(browser, server)
    require(page.evaluate("document.documentElement.getAttribute('data-intro')") is None, 'no data-intro by default')
    require(page.evaluate('window.__dmSeen') is True, 'the startup picture was on the page by default')
    wait_js(page, '() => settingsLoaded === true')
    enter = page.locator('#dm-intro .dm-enter')
    expect(enter).to_have_text('Enter', timeout=20000)
    require(page.evaluate("!!document.getElementById('dm-intro')"), 'still playing after the load')
    require(page.evaluate("oceanPresentation() === 'street'"), '7th Street is the startup default')
    require(page.locator('#dm-intro .dm-scene').count() == 1 and page.locator('#dm-intro .ocean-film-poster').count() == 0,
            'the classic art backs the animation while it starts')
    report['scene'] = 'the startup uses the Classic artwork while 7th Street is unavailable'
    page.keyboard.press('Enter')
    wait_js(page, "() => !document.getElementById('dm-intro')")
    expect(page.locator('.hero .sky-still')).to_have_count(1)
    expect(page.locator('.hero .ocean-film-poster')).to_have_count(0)
    report['default'] = 'picture shown, kept after the load, «Enter» lets in; no data-intro on <html>'
    # 2. The box in Settings ▸ Open views: checked; unchecked and saved.
    tool(page, '#settings-open').click()
    box = page.locator('#settings-intro')
    expect(box).to_be_checked()
    expect(page.locator('#settings-workspace')).to_contain_text('startup picture')
    box.uncheck()
    page.locator('#settings-save').click()
    expect(page.locator('#settings-status')).to_have_text('Saved locally')
    require(page.evaluate('settingsValue.workspace.intro') is False, 'the saved value says intro: false')
    stored = server.settings.read()
    require(stored['status'] == 'saved' and stored['value']['workspace']['intro'] is False, 'the stored settings say intro: false: %r' % stored['status'])
    page.locator('#settings-close').click()
    report['switch'] = 'box checked by default; unchecked and saved -> workspace.intro false in the store'
    require(not errors and not foreign, 'no page error, no foreign request: %r %r' % (errors, foreign))
    context.close()
    # 3. The next load: served with data-intro="off", no picture, not even for one frame.
    context, page, errors, foreign = open_page(browser, server)
    require(page.evaluate("document.documentElement.getAttribute('data-intro')") == 'off', 'the page is served with data-intro="off"')
    require(page.evaluate('window.__dmSeen') is False, 'the picture was never on the page')
    time.sleep(0.5)
    require(page.evaluate('window.__dmSeen') is False and page.evaluate("!document.getElementById('dm-intro')"), 'still no picture after half a second')
    wait_js(page, '() => settingsLoaded === true')
    tool(page, '#settings-open').click()
    expect(page.locator('#settings-intro')).not_to_be_checked()
    report['off'] = 'next load: data-intro="off", the picture never on the page, the box unchecked'
    # 4. Back on.
    page.locator('#settings-intro').check()
    page.locator('#settings-save').click()
    expect(page.locator('#settings-status')).to_have_text('Saved locally')
    page.locator('#settings-close').click()
    require(not errors and not foreign, 'no page error, no foreign request (off): %r %r' % (errors, foreign))
    context.close()
    context, page, errors, foreign = open_page(browser, server)
    require(page.evaluate("document.documentElement.getAttribute('data-intro')") is None, 'on again: no data-intro')
    require(page.evaluate('window.__dmSeen') is True, 'on again: the picture is back')
    context.close()
    report['on_again'] = 'checked and saved: the picture is back on the next load'
    return report


def main():
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory(prefix='desmou-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        browser = launch_engine(playwright)
        try:
            with running_server(root) as server:
                report = run(browser, server)
        finally:
            browser.close()
    for key, line in report.items():
        print('%s: %s' % (key, line))
    print('intro_e2e: ok')


if __name__ == '__main__':
    main()
