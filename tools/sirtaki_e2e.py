"""D496: real-browser acceptance of the approved Entry/Home presentation controls.

Fully local, seeded workspace. The separate intro_e2e covers the startup overlay; this
checks the Home player's same-origin assets, two stills, left-opening accessible menu,
workspace persistence across a new browser session and reduced-motion behavior.
Run with the project's installed Playwright browser: python -m tools.sirtaki_e2e.
"""
from pathlib import Path
import re
import tempfile
from urllib.parse import urlsplit

from tools.browser_e2e import running_server, foreign_request, require
from tools.e2e_engine import launch as launch_engine
from tools.e2e_wait import wait_js
from tools.synthetic_cache import seed, offline_public_sources


def run(browser, server):
    from playwright.sync_api import expect
    foreign, errors = [], []
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, reduced_motion='no-preference', service_workers='block')
    page = context.new_page()
    origin = urlsplit(server.origin)
    page.on('request', lambda r: foreign.append(r.url) if foreign_request(r.url, origin) else None)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(server.origin + '/#' + server.secret + ':en')
    wait_js(page, '() => typeof settingsLoaded !== "undefined" && settingsLoaded === true')
    video_icon = page.locator('.hero .sirtaki-mode').first
    photo_icon = page.locator('.hero .sirtaki-mode').nth(1)
    arrow = page.locator('.hero .sirtaki-arrow')
    expect(video_icon).to_be_visible(timeout=20000)
    expect(photo_icon).to_be_visible()
    expect(arrow).to_have_text('←')
    expect(arrow).to_have_attribute('aria-expanded', 'false')
    expect(video_icon).to_have_attribute('aria-pressed', 'true')
    # The approved still must be derived from the genuine 1080p final frame.
    arrow.click()
    expect(arrow).to_have_attribute('aria-expanded', 'true')
    panel = page.locator('.hero .sirtaki-panel')
    expect(panel).to_be_visible()
    require(page.evaluate('''() => {
      const p=document.querySelector('.hero .sirtaki-panel').getBoundingClientRect();
      const q=document.querySelector('.hero .sirtaki-quick').getBoundingClientRect();
      return p.right <= q.left + 12;
    }'''), 'expanded settings panel opens to the LEFT')
    panel.get_by_role('button', name='Ibiza panorama').click()
    expect(photo_icon).to_have_attribute('aria-pressed', 'true')
    expect(arrow).to_have_attribute('aria-expanded', 'true')  # mode change retains menu
    expect(page.locator('.hero .sirtaki-image')).to_have_attribute('src', '/ocean-drive/media/ibiza-home.webp')
    panel.get_by_role('button', name='Toast · final Full HD frame').click()
    photo = page.locator('.hero .sirtaki-image')
    expect(photo).to_have_attribute('src', '/ocean-drive/media/sirtaki-frame-0719.webp')
    wait_js(page, '() => document.querySelector(".hero .sirtaki-image")?.naturalWidth === 1920')
    require(photo.evaluate('i=>i.naturalHeight===1080'), 'still comes from the full 1920x1080 source')
    wait_js(page, '() => settingsValue.workspace.home_photo === "toast" && settingsValue.workspace.scene_engine === "ibiza-poster"')
    require(server.settings.read()['value']['workspace']['home_photo'] == 'toast', 'photo choice saved in server store')
    context.close()

    # New context has no browser-local state; server-side settings must reconstruct it from first HTML byte.
    context = browser.new_context(viewport={'width': 390, 'height': 844}, service_workers='block')
    page = context.new_page()
    page.on('request', lambda r: foreign.append(r.url) if foreign_request(r.url, origin) else None)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(server.origin + '/#' + server.secret + ':en')
    require(page.evaluate('document.documentElement.dataset.sceneEngine') == 'poster', 'saved photo mode in HTML')
    require(page.evaluate('document.documentElement.dataset.flightPhoto') == 'toast', 'saved frame in HTML')
    wait_js(page, '() => typeof settingsLoaded !== "undefined" && settingsLoaded === true')
    expect(page.locator('.hero .sirtaki-image')).to_have_attribute('src', '/ocean-drive/media/sirtaki-frame-0719.webp')
    arrow = page.locator('.hero .sirtaki-arrow')
    arrow.click()
    panel = page.locator('.hero .sirtaki-panel')
    panel.get_by_role('button', name='Video').click()
    expect(page.locator('.hero .sirtaki-mode').first).to_have_attribute('aria-pressed', 'true')
    expect(panel).to_be_visible()
    # Explicit, independent user choices (not an unversioned localStorage preference).
    panel.get_by_role('button', name='Master sound').click()
    panel.get_by_role('button', name='Music').click()
    panel.get_by_role('button', name='Effects').click()
    panel.get_by_role('button', name='Auto repeat').click()
    wait_js(page, '() => { const w=settingsValue.workspace; return w.scene_engine==="street" && w.flight_sound===true && w.flight_music===false && w.flight_effects===false && w.flight_loop===false; }')
    saved = server.settings.read()['value']['workspace']
    require((saved['flight_sound'], saved['flight_music'], saved['flight_effects'], saved['flight_loop']) == (True, False, False, False), 'all audio/loop settings persisted')
    expect(page.locator('.hero .sirtaki-panel').get_by_role('button', name=re.compile(r'^(Play|Pause|Replay)$'))).to_be_visible()
    expect(page.locator('.hero .sirtaki-panel').get_by_role('button', name='Replay from start')).to_be_visible()
    arrow.focus()
    page.keyboard.press('Escape')
    expect(arrow).to_have_attribute('aria-expanded', 'false')
    require(not errors and not foreign, f'page errors/network leaks: {errors[:2]} {foreign[:2]}')
    context.close()
    quiet = browser.new_context(viewport={'width': 390, 'height': 844}, reduced_motion='reduce', service_workers='block')
    page = quiet.new_page()
    page.goto(server.origin + '/#' + server.secret + ':en')
    wait_js(page, '() => typeof settingsLoaded !== "undefined" && settingsLoaded === true')
    expect(page.locator('.hero .sirtaki-image')).to_be_visible()
    expect(page.locator('.hero video.sirtaki-video')).to_have_count(0)  # reduced motion avoids decoder/autoplay
    quiet.close()
    return 'Home video/photo rail, left menu, full-HD final photo, persisted audio choices, reduced motion and same-origin assets'


def main():
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory(prefix='desmou-sirtaki-') as tmp, sync_playwright() as pw, offline_public_sources():
        root = Path(tmp).resolve()
        seed(root)
        browser = launch_engine(pw)
        try:
            with running_server(root) as server:
                report = run(browser, server)
        finally:
            browser.close()
    print('sirtaki_e2e: PASS —', report)


if __name__ == '__main__':
    main()