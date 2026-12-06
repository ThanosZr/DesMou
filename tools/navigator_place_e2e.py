"""D365 browser acceptance of the Navigator pop-up's place and of the text size (USER 20:26), fully offline, on the synthetic seeded snapshot.
Checked, with the real pointer: the pop-up opens at the corner and floating; its head is dragged anywhere and the place is kept through a reload; dragged to
the content's right edge it shows where it would stand (the landing frame) and docks there, the content making room (the box beside it, never over it, the
content's rect shrunk by the box's width); dragged away from the dock it floats and the content has its room back; the button docks it on the left; the
grip on the side facing the content changes the width, by the pointer and by the arrow keys (steps of one rem); the docked place is kept through a reload;
a narrow window, or a content that would keep less than 22 rem, floats it; Escape closes it and the content has its room back. Then Settings ▸ Open views ▸ Text size «Largest»: the root's size is 24 px, the
Navigator's width and its text scale by the same 1.5 (at 1440 px there is no room beside the content and it floats; at 1920 px it docks again), and «Normal» brings it back. The page makes no request outside its
own origin and raises no error.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import tempfile
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, list_view, require, running_server, tool
from tools.e2e_wait import wait_js  # D130: no eval in the page (strict CSP)

RECT = """(s) => { const r = document.querySelector(s).getBoundingClientRect(); return {left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width, height: r.height}; }"""


def rect(page, selector):
    return page.evaluate(RECT, selector)


def near(a, b, tolerance, what):
    require(abs(a - b) <= tolerance, '%s: %.1f is not within %.1f of %.1f' % (what, a, tolerance, b))


def pick_up(page, steps=12):
    """Press on the head, on the title (not on a button), and return where; the caller moves and lets go."""
    head = rect(page, '.navigator-pop-head')
    x, y = head['left'] + 60, head['top'] + head['height'] / 2
    page.mouse.move(x, y)
    page.mouse.down()
    return x, y


def run(browser, root, out):
    from playwright.sync_api import expect
    with running_server(root) as server:
        context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
        page = context.new_page()
        page.set_default_timeout(15000)
        errors, foreign = [], []
        origin = urlsplit(server.origin)
        page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
        page.on('pageerror', lambda e: errors.append(str(e)))
        try:
            def load():
                page.goto('about:blank')  # a reload as the other tools make it: the page reads the secret from the address
                page.goto(server.origin + '/#' + server.secret + ':en')
                expect(page.locator('#state')).to_have_text('Local cache loaded')
                list_view(page)

            load()
            def settle():  # the opening animation scales the box a little, and plays once
                wait_js(page, "() => document.getElementById('navigator-pop').getAnimations().length === 0")

            pop, fab, root_el = page.locator('#navigator-pop'), page.locator('#k-nav-fab'), page.locator('html')
            content0 = rect(page, '.layout>main')

            # --- Opens floating, at the corner.
            fab.click()
            expect(pop).to_be_visible()
            expect(pop).to_have_attribute('data-place', 'float')
            settle()
            box = rect(page, '#navigator-pop')
            near(box['right'], 1440 - 22, 2, 'the corner, right')
            near(box['bottom'], 900 - 22, 2, 'the corner, bottom')
            near(box['width'], 27 * 16, 2, 'the width, 27 rem')
            require(page.evaluate('() => document.documentElement.dataset.navDock') is None, 'floating: the content keeps its room')
            out['opens'] = 'floating at the corner, 27 rem wide'

            # --- A click on the head moves nothing; the head dragged moves the box and the place is kept.
            x, y = pick_up(page)
            page.mouse.up()
            near(rect(page, '#navigator-pop')['left'], box['left'], 1, 'a click is not a drag')
            x, y = pick_up(page)
            page.mouse.move(x - 300, y - 120, steps=12)
            page.mouse.up()
            require(page.evaluate("() => document.getElementById('navigator-pop').getAnimations().length") == 0, 'a drag does not play the opening animation again')
            moved = rect(page, '#navigator-pop')
            near(moved['left'], box['left'] - 300, 2, 'dragged left')
            near(moved['top'], box['top'] - 120, 2, 'dragged up')
            expect(pop).to_have_attribute('data-place', 'float')
            expect(fab).to_be_hidden()
            stored = json.loads(page.evaluate("() => localStorage.getItem('desmou.navigator.place')"))
            require(stored['mode'] == 'float' and abs(stored['x'] - moved['left']) <= 2, 'the place is kept: %r' % stored)
            load()
            fab.click()
            expect(pop).to_be_visible()
            settle()
            again = rect(page, '#navigator-pop')
            near(again['left'], moved['left'], 2, 'the place after a reload, left')
            near(again['top'], moved['top'], 2, 'the place after a reload, top')
            out['drag'] = 'a click moves nothing; the head dragged anywhere; kept through a reload'

            # --- Dragged to the content's right edge: the landing frame, then docked there; the content makes room, nothing is covered.
            content = rect(page, '.layout>main')
            near(content['right'], content0['right'], 1, 'the content before docking')
            x, y = pick_up(page)
            page.mouse.move(content['right'] - 30, 420, steps=15)
            expect(root_el).to_have_attribute('data-nav-zone', 'right')
            frame = page.evaluate("() => ({x: document.documentElement.style.getPropertyValue('--k-nav-zx'), w: document.documentElement.style.getPropertyValue('--k-nav-zw')})")
            near(float(frame['x'].rstrip('px')), content['right'] - 27 * 16, 2, 'the landing frame stands where the box will')
            page.mouse.up()
            expect(root_el).not_to_have_attribute('data-nav-zone', 'right')
            expect(pop).to_have_attribute('data-place', 'right')
            expect(root_el).to_have_attribute('data-nav-dock', 'right')
            docked, shrunk = rect(page, '#navigator-pop'), rect(page, '.layout>main')
            near(shrunk['right'], content['right'] - docked['width'], 2, 'the content gave the box its width')
            near(docked['left'], shrunk['right'], 2, 'the box stands beside the content')
            near(docked['right'], content['right'], 2, 'at the content’s right edge')
            near(docked['top'], content['top'], 2, 'as high as the content')
            near(docked['height'], content['height'], 2, 'and as tall')
            require(rect(page, '#docks')['right'] <= docked['left'] + 1, 'nothing of the views lies under the box')
            expect(pop.locator('[data-nav-place="right"]')).to_have_attribute('aria-pressed', 'true')
            expect(pop.locator('.navigator-pop-grip')).to_be_visible()
            out['dock_right'] = 'dragged to the right edge: the landing frame, then docked beside the content (no overlap, same height)'

            # --- A question still works while docked (the rules and answers are the Navigator's own).
            pop.locator('#navigator-input').fill('where are my favourite courses?')
            pop.locator('#navigator-input').press('Enter')
            expect(pop.locator('.navigator-a[data-intent]').last).to_be_visible()

            # --- Dragged away from the dock it floats and the content has its room back.
            x, y = pick_up(page)
            page.mouse.move(x - 500, y + 150, steps=12)
            expect(pop).to_have_attribute('data-place', 'float')
            expect(root_el).not_to_have_attribute('data-nav-dock', 'right')
            page.mouse.up()
            near(rect(page, '.layout>main')['right'], content['right'], 2, 'the content has its room back')
            out['undock'] = 'dragged away from the dock it floats; the content has its room back'

            # --- The button docks it on the left; the box stands between the sidebar and the content.
            pop.locator('[data-nav-place="left"]').click()
            expect(pop).to_have_attribute('data-place', 'left')
            expect(root_el).to_have_attribute('data-nav-dock', 'left')
            left_dock, pushed = rect(page, '#navigator-pop'), rect(page, '.layout>main')
            near(pushed['left'], content['left'] + left_dock['width'], 2, 'the content moved right by the box’s width')
            near(left_dock['right'], pushed['left'], 2, 'the box stands beside the content')
            near(left_dock['left'], content['left'], 2, 'where the content began')
            expect(pop.locator('[data-nav-place="left"]')).to_have_attribute('aria-pressed', 'true')
            out['dock_left'] = 'the button docks it on the left, between the sidebar and the content'

            # --- The grip: the pointer, then the arrow keys (one rem a step).
            grip = pop.locator('.navigator-pop-grip')
            gr = rect(page, '.navigator-pop-grip')
            gx, gy = gr['left'] + gr['width'] / 2, gr['top'] + gr['height'] / 2
            page.mouse.move(gx, gy)
            page.mouse.down()
            page.mouse.move(gx + 96, gy, steps=8)
            page.mouse.up()
            wider = rect(page, '#navigator-pop')
            near(wider['width'], left_dock['width'] + 96, 3, 'the grip widened the box')
            near(rect(page, '.layout>main')['left'], wider['right'], 2, 'the content followed')
            grip.focus()
            page.keyboard.press('ArrowLeft')
            narrower = rect(page, '#navigator-pop')
            near(narrower['width'], wider['width'] - 16, 2, 'an arrow key is one rem')
            require(page.evaluate("() => document.documentElement.style.getPropertyValue('--k-nav-w')").endswith('rem'), 'the width is kept in rem')
            out['grip'] = 'the width changed by the pointer and by the arrow keys, in rem'

            # --- Kept through a reload, docked.
            load()
            fab.click()
            expect(pop).to_have_attribute('data-place', 'left')
            settle()
            kept = rect(page, '#navigator-pop')
            near(kept['width'], narrower['width'], 2, 'the width after a reload')
            near(rect(page, '.layout>main')['left'], kept['right'], 2, 'the content beside it after a reload')
            out['kept'] = 'the docked place and its width are kept through a reload'

            # --- The text size of the whole interface (Settings ▸ Open views ▸ Text size): the Navigator follows.
            before_text = page.evaluate("() => parseFloat(getComputedStyle(document.querySelector('.navigator-pop-head strong')).fontSize)")
            require(page.evaluate("() => parseFloat(getComputedStyle(document.documentElement).fontSize)") == 16, 'normal is the browser’s own size')
            tool(page, '#settings-open').click()
            page.locator('#settings-textsize').select_option('largest')
            page.locator('#settings-save').click()
            wait_js(page, "() => settingsValue.workspace.text_size === 'largest'")
            page.locator('#settings-close').click()
            expect(root_el).to_have_attribute('data-size', 'largest')
            require(page.evaluate("() => parseFloat(getComputedStyle(document.documentElement).fontSize)") == 24, 'largest: 24 px')
            expect(pop).to_have_attribute('data-place', 'float')  # at 1440 px and the largest text the content would keep less than 22 rem: no room beside it
            require(page.evaluate('() => document.documentElement.dataset.navDock') is None, 'no room: the page keeps its own')
            page.set_viewport_size({'width': 1920, 'height': 1000})  # with room, it docks again, its place kept
            expect(pop).to_have_attribute('data-place', 'left')
            big = rect(page, '#navigator-pop')
            near(big['width'] / kept['width'], 1.5, 0.03, 'the Navigator’s width scales with the text')
            after_text = page.evaluate("() => parseFloat(getComputedStyle(document.querySelector('.navigator-pop-head strong')).fontSize)")
            near(after_text / before_text, 1.5, 0.03, 'and its own text')
            wait_js(page, "() => Math.abs(document.querySelector('.layout>main').getBoundingClientRect().left - document.querySelector('#navigator-pop').getBoundingClientRect().right) <= 2")
            require(rect(page, '#docks')['left'] >= big['right'] - 1, 'the content still lies beside it, not under it')
            tool(page, '#settings-open').click()
            page.locator('#settings-textsize').select_option('normal')
            page.locator('#settings-save').click()
            wait_js(page, "() => settingsValue.workspace.text_size === 'normal'")
            page.locator('#settings-close').click()
            expect(root_el).to_have_attribute('data-size', 'normal')
            near(rect(page, '#navigator-pop')['width'], kept['width'], 2, 'back to the first size')
            page.set_viewport_size({'width': 1440, 'height': 900})
            expect(pop).to_have_attribute('data-place', 'left')
            out['text_size'] = 'Largest: root 24 px, the Navigator 1.5 times wider with its text, the content beside it; Normal brings it back'

            # --- A narrow window, or a content that would keep less than 22 rem, has no room beside it: the box floats; with room again, it docks again.
            for width in (960, 640):
                page.set_viewport_size({'width': width, 'height': 900})
                expect(pop).to_have_attribute('data-place', 'float')
                require(page.evaluate('() => document.documentElement.dataset.navDock') is None, 'narrow: the page keeps its room')
                require(rect(page, '#navigator-pop')['right'] <= width + 1, 'and the box is inside the window')
            page.set_viewport_size({'width': 1440, 'height': 900})
            expect(pop).to_have_attribute('data-place', 'left')
            out['narrow'] = 'floats in a narrow window, docks again when it is wide'

            # --- Escape closes it and the content has its room back.
            pop.locator('#navigator-input').focus()
            page.keyboard.press('Escape')
            expect(pop).to_be_hidden()
            expect(fab).to_be_visible()
            require(page.evaluate('() => document.documentElement.dataset.navDock') is None, 'closed: the content has its room back')
            near(rect(page, '.layout>main')['left'], content0['left'], 2, 'the content’s left edge after closing')
            near(rect(page, '.layout>main')['right'], content0['right'], 2, 'and its right edge')

            require(not errors, 'browser errors %r' % errors[:3])
            require(not foreign, 'requests outside the page\'s origin: %r' % foreign[:3])
        finally:
            context.close()


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    out = {}
    with tempfile.TemporaryDirectory(prefix='desmou-navplace-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        browser = launch_engine(playwright)
        try:
            run(browser, root, out)
        finally:
            browser.close()
    print(json.dumps({'navigator_place_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'none', **out}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
