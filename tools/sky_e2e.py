"""Offline visual lifecycle smoke of the home hero's living scene (D390); software/GPU availability is reported honestly.

The optional Classic hero is the startup picture's Miami scene in four SVG files (web/brand/desmou/hero-miami-*.svg): a still twin that is always there, and three layers
(sky, city, street) that move on their own and shift with the pointer. The test checks, in the real page and the engine's own browser, that: the poster
is in CSS at once; reduced motion shows the still twin and no layer; with motion the layers sit ABOVE the still twin (a still painted over them hides the
motion, which is how D390's first build looked) and the hero's pixels really change from one moment to the next; the pointer moves the layers; a redraw of the
home keeps the very same scene; the static home takes the layers out and keeps the still; nothing is fetched from elsewhere.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import tempfile
from pathlib import Path
from tools.browser_e2e import running_server, tool
from tools.scene_p1_e2e import choose

ORDER = "()=>[...document.querySelector('.hero .sky-scene').children].map(e=>e.className.replace(/\\s*\\bon\\b/,'').trim())"


def distinct_frames(page, count=6, gap=500):
    """How many different pictures of the hero the engine produced over count*gap ms (the same bytes twice in a row mean nothing moved)."""
    shots = []
    for _ in range(count):
        shots.append(page.locator('.hero').screenshot())
        page.wait_for_timeout(gap)
    return len(set(shots))


def main():
    from playwright.sync_api import sync_playwright, expect
    with tempfile.TemporaryDirectory(prefix='desmou-sky-e2e-') as root, sync_playwright() as pw, running_server(Path(root).resolve()) as server:
        browser = launch_engine(pw)
        try:
            errors = []
            foreign = []
            fetched = []

            def watch(page):
                page.on('pageerror', lambda _: errors.append(True))
                page.on('request', lambda r: foreign.append(r.url) if not r.url.startswith(server.origin + '/') else fetched.append(r.url.rsplit('/', 1)[-1]) if '/brand/desmou/hero-miami' in r.url else None)

            # Old profiles must not request the flight or preload the new film.
            first = browser.new_page(viewport={'width': 1280, 'height': 800})
            watch(first)
            requests = []
            first.on('request', lambda r: requests.append(r.url))
            first.goto(server.origin + '/#' + server.secret + ':el')
            poster = first.locator('.hero .ff-poster')
            expect(poster).to_be_visible(timeout=12000)
            expect(poster).to_have_attribute('src', '/ocean-drive/media/nephele.webp')
            expect(first.locator('.hero video')).to_have_count(0)
            first.locator('.hero .ff-toggle').click()
            expect(first.locator('.hero .ff-play')).to_contain_text('Μία θέση')
            assert not any('ibiza-flight' in url or 'Mia-Thesi-Final' in url for url in requests)
            first.close()
            # Retain regression coverage for the opt-in legacy player.
            server.legacy_ibiza = True
            default = browser.new_context(viewport={'width': 1280, 'height': 800}, reduced_motion='no-preference')
            page = default.new_page()
            watch(page)
            page.goto(server.origin + '/#' + server.secret + ':el')
            expect(page.locator('.hero.sky-live .sky-ibiza-photo')).to_be_visible(timeout=12000)
            expect(page.locator('.hero.sky-live .sky-wide')).to_have_count(1)
            media = page.evaluate("""() => {
                const v = document.createElement('video');
                return v.canPlayType('video/mp4; codecs="avc1.64001f, mp4a.40.2"') ||
                       v.canPlayType('video/webm; codecs="vp9, opus"');
            }""")
            if media:
                player = page.locator('.hero video.flight-video')
                expect(player).to_have_count(1, timeout=15000)
                assert player.evaluate("v=>v.muted && v.loop && /ibiza-flight[.](mp4|webm)$/.test(v.src)")
                page.locator('.hero .flight-toggle').click()
                expect(page.locator('.hero .flight-music')).to_have_attribute('aria-pressed', 'false')
                expect(page.locator('.hero .flight-effects')).to_have_attribute('aria-pressed', 'false')
                sound = page.locator('.hero .flight-sound')
                expect(sound).to_have_attribute('aria-pressed', 'false')
                sound.hover()
                expect(sound).to_have_css('background-color', 'rgb(37, 65, 87)')
                expect(sound).to_have_css('color', 'rgb(255, 255, 255)')
                expect(page.locator('.hero .flight-loop')).to_have_attribute('aria-pressed', 'true')
                # Rapidly returning to Home must not start a decoder per redraw.
                # Keep the actual element and its choice of controls.
                kept = player.evaluate("""v => {
                    const home = dockTabs().find(t => t.kind === 'home');
                    for (let i = 0; i < 5; ++i) {
                        dockUnmount(home.id);
                        render();
                        if (document.querySelector('.hero video.flight-video') !== v || !v.paused) return false;
                    }
                    return v.loop && v.muted && document.querySelectorAll('.hero .flight-tools').length === 1;
                }""")
                assert kept, 'One paused flight and one set of controls across immediate reattachments'
            choose(server, scene=False, scene_engine='ibiza-poster')
            page.close()
            page = default.new_page()
            watch(page)
            page.goto(server.origin + '/#' + server.secret + ':el')
            photo = page.locator('.hero.sky-live .sky-ibiza-photo')
            expect(photo).to_be_visible(timeout=12000)
            expect(photo).to_have_attribute('src', '/ocean-drive/media/ibiza-home.webp')
            page.wait_for_timeout(1200)
            assert photo.evaluate('i=>i.complete && i.naturalWidth===2048 && i.naturalHeight===682')
            for w in (1280, 390):
                page.set_viewport_size({'width': w, 'height': 800})
                box = photo.bounding_box()
                card = page.locator('.hero-card').bounding_box()
                assert abs(box['height'] - box['width'] * 682 / 2048) < 1 and card['y'] >= box['y'] + box['height'] - 1
                assert page.locator('.hero-actions button').evaluate_all('bs=>bs.length===4 && bs.every(b=>b.scrollWidth<=b.clientWidth+1)')
                expect(page.locator('.hero :is(canvas,video,.sky-layer,.od-background-status)')).to_have_count(0)
            assert not fetched, fetched
            default.close()
            server.legacy_ibiza = False
            # Exercise the original D390 checks under the explicit Classic setting.
            choose(server, scene=True, scene_engine='classic-scene')
            # 1. Reduce motion: the poster in CSS at once, the still twin over it, no layer, nothing moves.
            quiet = browser.new_context(viewport={'width': 1280, 'height': 800}, reduced_motion='reduce')
            page = quiet.new_page()
            watch(page)
            page.goto(server.origin + '/#' + server.secret + ':en')
            expect(page.locator('.hero-card')).to_be_visible()
            assert page.evaluate("()=>getComputedStyle(document.querySelector('.hero')).backgroundImage.includes('gradient')"), 'the poster is there before the picture'
            expect(page.locator('.hero.sky-live .sky-scene > img.sky-still')).to_have_count(1, timeout=8000)
            page.wait_for_timeout(1500)  # the fade lasts 1.2 s (none under reduce motion)
            # (an SVG that has only a viewBox has no natural size in Firefox, so the picture's presence is its load, its box and the request, not naturalWidth)
            still = page.evaluate("()=>{const s=document.querySelector('.hero .sky-scene');const i=s.querySelector('img.sky-still');const r=i.getBoundingClientRect();return {opacity:+getComputedStyle(s).opacity,loaded:i.complete,src:i.currentSrc.split('/').pop(),box:r.width>0&&r.height>0,layers:s.querySelectorAll('.sky-layer').length,canvas:document.querySelectorAll('canvas.sky-clouds').length}}")
            assert still['opacity'] > 0.95 and still['loaded'] and still['src'] == 'hero-miami-still.svg' and still['box'] and still['layers'] == 0 and still['canvas'] == 0, still
            assert 'hero-miami-still.svg' in fetched and not any('hero-miami-sky' in f for f in fetched), fetched  # reduce motion asks for the twin and for no layer
            assert distinct_frames(page, 3, 400) == 1, 'reduce motion: the hero holds still'
            assert page.evaluate("()=>document.querySelector('.hero .sky-scene').style.getPropertyValue('--px')") == ''
            quiet.close()

            # 2. Motion: three layers over the still twin, in order; the picture changes; the pointer moves them.
            context = browser.new_context(viewport={'width': 1280, 'height': 800}, reduced_motion='no-preference')
            page = context.new_page()
            watch(page)
            page.goto(server.origin + '/#' + server.secret + ':en')
            expect(page.locator('.hero-card')).to_be_visible()
            expect(page.locator('.hero.sky-live .sky-layer.on')).to_have_count(3, timeout=12000)
            page.wait_for_timeout(1500)  # the fades
            order = page.evaluate(ORDER)
            # the still twin first (beneath), then back to front; whichever the page reached first, the layers are never under the still
            assert order == ['sky-still', 'sky-layer', 'sky-layer', 'sky-layer'], order
            assert page.evaluate("()=>[...document.querySelectorAll('.hero .sky-layer')].map(i=>i.currentSrc.split('/').pop())") == ['hero-miami-sky.svg', 'hero-miami-city.svg', 'hero-miami-street.svg']
            opaque = page.evaluate("()=>{const s=document.querySelector('.hero .sky-scene');return {scene:+getComputedStyle(s).opacity,layers:[...s.querySelectorAll('.sky-layer')].map(i=>+getComputedStyle(i).opacity)}}")
            assert opaque['scene'] > 0.95 and min(opaque['layers']) > 0.95, opaque
            moving = distinct_frames(page)
            assert moving >= 2, 'the hero must change from one moment to the next (' + str(moving) + ' different pictures; a still hero gives 1)'
            box = page.locator('.hero').bounding_box()
            before = page.evaluate("()=>getComputedStyle(document.querySelector('.hero .sky-layer:last-of-type')).transform")
            page.mouse.move(box['x'] + 40, box['y'] + 40)
            page.mouse.move(box['x'] + 60, box['y'] + 50)
            page.wait_for_timeout(900)
            after = page.evaluate("()=>({t:getComputedStyle(document.querySelector('.hero .sky-layer:last-of-type')).transform,px:document.querySelector('.hero .sky-scene').style.getPropertyValue('--px')})")
            assert after['px'] != '' and float(after['px']) < 0 and after['t'] != before, (before, after)  # pointer at the left: the near layer leans the other way
            page.mouse.move(box['x'] + box['width'] + 5, box['y'] + box['height'] + 5)
            page.wait_for_timeout(700)
            assert page.evaluate("()=>document.querySelector('.hero .sky-scene').style.getPropertyValue('--px')") == '', 'the layers come back to rest when the pointer leaves'

            # The scene is the identity's picture (the same dusk in every theme); the card over it follows the theme and stays legible.
            posters = {}
            cards = {}
            for theme in ('light', 'dim', 'dark', 'black'):
                page.evaluate("t=>{document.documentElement.dataset.theme=t}", theme)
                page.wait_for_timeout(250)
                posters[theme] = page.locator('.hero').evaluate("e=>getComputedStyle(e).backgroundImage")
                cards[theme] = page.locator('.hero-card').evaluate("e=>getComputedStyle(e).backgroundColor")
            assert len(set(posters.values())) == 1 and 'gradient' in posters['light'], posters
            assert cards['light'] != cards['dark'], cards
            page.evaluate("t=>{document.documentElement.dataset.theme=t}", 'system')

            # 3. A redraw of the home takes the scene over: the same elements, already live, nothing restarts (D346, D390). The static home takes the layers out
            #    and leaves the still twin; leaving the static home brings them back.
            page.evaluate("()=>{window.__sky=document.querySelector('.hero .sky-scene');window.__still=document.querySelector('.hero .sky-still')}")
            tool(page, '#static').click()
            expect(page.locator('#static')).to_have_attribute('aria-pressed', 'true')
            expect(page.locator('.hero .sky-layer')).to_have_count(0, timeout=5000)
            kept = page.evaluate("()=>{const e=document.querySelector('.hero');const s=e.querySelector('.sky-scene');return {same:s===window.__sky,still:e.querySelector('.sky-still')===window.__still,live:e.classList.contains('sky-live'),opacity:+getComputedStyle(s).opacity}}")
            assert kept['same'] and kept['still'] and kept['live'] and kept['opacity'] > 0.95, kept
            page.wait_for_timeout(1300)  # the card's own entrance (.7 s after .15 s) runs again after every redraw of the home
            assert distinct_frames(page, 3, 400) == 1, 'the static home holds still'
            tool(page, '#static').click()
            expect(page.locator('#static')).to_have_attribute('aria-pressed', 'false')
            expect(page.locator('.hero .sky-layer.on')).to_have_count(3, timeout=12000)
            assert page.evaluate(ORDER) == ['sky-still', 'sky-layer', 'sky-layer', 'sky-layer'], 'the order after the static home'
            page.locator('#help').click()
            expect(page.locator('.hero')).to_have_count(0)
            page.locator('#home').click()
            expect(page.locator('.hero-card')).to_be_visible()
            expect(page.locator('.hero .sky-still')).to_have_count(1, timeout=8000)
            context.close()

            assert not errors, 'page errors'
            assert not foreign, foreign
            assert sorted(set(fetched)) == ['hero-miami-city.svg', 'hero-miami-sky.svg', 'hero-miami-still.svg', 'hero-miami-street.svg'], fetched
            print(json.dumps({'sky_ui': 'passed', 'layers': 3, 'distinct_frames_in_3s': moving, 'reduced_motion_holds_still': True, 'static_home_holds_still': True, 'css_poster': True, 'external_requests': 0}))
        finally:
            browser.close()


if __name__ == '__main__':
    main()
