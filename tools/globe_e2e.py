"""D443: the Navigator's globe in DesMou's page, end to end (Chromium, headless, ANGLE on SwiftShader).

    python -m tools.globe_e2e [--tarballs DIR]

On the synthetic seeded snapshot, with nothing of a real person. The engine's `core` group is installed by the Settings
press itself (from the two npm tarballs in DIR when given, the ones of D440; otherwise from registry.npmjs.org, as in
Settings). Checked: off by default (the Navigator's view is its conversation, no canvas anywhere); choosing «Αντί» in
Settings ▸ Navigator starts the core's install at once, and while it runs the view shows the list and the install's state
but no canvas; once installed, the globe is drawn (a picture neither black nor flat, one label per anchor, the list with every
open view and the recent places); a click on the list and a click on the globe's course anchor go there; a drag and the
arrow keys turn it; the switch shows the conversation and back; a question asked from elsewhere shows the conversation;
«Δίπλα» shows both; no page error, no policy violation, nothing fetched from elsewhere. The times are a software
renderer's, never a claim about a card.
"""
import argparse
import io
import json
import tempfile
import threading
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, list_view, require, running_server, tool
from tools.e2e_engine import chromium, launch as launch_engine
from tools.e2e_wait import wait_js

POLICY = ("default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; connect-src 'self'; img-src 'self' blob:; media-src 'self'; "
          "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")


def picture(png):
    """Mean and spread of the luminance of a screenshot (PNG bytes)."""
    from PIL import Image, ImageStat
    img = Image.open(io.BytesIO(png)).convert('L')
    st = ImageStat.Stat(img)
    return {'mean': round(st.mean[0], 1), 'sd': round(st.stddev[0], 1)}


@contextmanager
def held_opener(folder, gate):
    """npm's tarballs from `folder` (or the registry), each read only once `gate` is set: the install waits while the test looks."""
    from urllib.request import urlopen
    from desmou.scene_engine import PACKAGES
    files = {url: Path(folder) / url.rsplit('/', 1)[1] for _g, _s, url, _n, _i in PACKAGES.values()} if folder else {}

    @contextmanager
    def opener(url, timeout):
        gate.wait(120)
        if url in files:
            yield io.BytesIO(files[url].read_bytes())
        else:
            with urlopen(url, timeout=timeout) as r:
                yield r
    yield opener


def settings_globe(page, value):
    tool(page, '#settings-open').click()
    page.locator('#settings-globe').select_option(value)
    page.locator('#settings-save').click()
    wait_js(page, "v => settingsValue.workspace.globe === v", value)
    page.locator('#settings-close').click()


def focused_kind(page):
    return page.evaluate('() => { const t = dockTabs().find(v => v.id === dockFocus); return t ? t.kind + (t.course ? ":" + t.course : "") : null; }')


def label_at(page, key_class):
    """The screen point of the first visible label of an anchor kind (its transform is the anchor's projection)."""
    return page.evaluate('''(cls) => { const host = document.querySelector('.globe-host'); const r = host.getBoundingClientRect();
        const el = [...host.querySelectorAll('.globe-label[data-kind=' + cls + ']')].find(e => !e.hidden && e.style.transform);
        if (!el) return null; const m = el.style.transform.match(/translate\\((-?\\d+)px,\\s*(-?\\d+)px\\)/);
        return { x: r.left + +m[1], y: r.top + +m[2], text: el.textContent }; }''', key_class)


# where the first anchor is on the canvas now, by the view's own globe (its tab state holds the mount)
WHERE = '() => { const g = dockTabs().find(t => t.kind === "navigator").globe.mount; const w = g.where(g.layout().anchors[0].key); return [Math.round(w.x), Math.round(w.y)]; }'


def run(browser, server, gate):
    from playwright.sync_api import expect
    errors, foreign = [], []
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(30000)
    origin = urlsplit(server.origin)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
    response = page.goto(server.origin + '/#' + server.secret + ':el')
    require(response.headers.get('content-security-policy') == POLICY, 'the page\'s policy is as it was')
    page.evaluate("() => { window.__csp = []; document.addEventListener('securitypolicyviolation', (e) => window.__csp.push([e.violatedDirective, (e.blockedURI || '').slice(0, 60)])); }")
    expect(page.locator('#state')).not_to_have_text('')
    wait_js(page, '() => typeof data === "object" && data && data.courses && data.courses.length > 1 && settingsLoaded === true')
    list_view(page)
    out = {}
    ids = page.evaluate('() => data.courses.slice(0, 2).map(c => c.id)')
    page.evaluate('ids => { workspaceOpen("course", ids[0]); workspaceOpen("course", ids[1]); workspaceOpen("planner"); workspaceOpen("inbox"); workspaceOpen("help"); workspaceOpen("home"); }', ids)
    # off by default: the Navigator's view is its conversation, and no canvas is made for it
    require(page.evaluate('() => settingsValue.workspace.globe') == 'off', 'off by default')
    page.evaluate('() => workspaceOpen("navigator")')
    expect(page.locator('.panel .navigator-root').first).to_be_visible()
    require(page.locator('.globe-view').count() == 0 and page.locator('.globe-host canvas').count() == 0, 'no globe, no canvas, when it is not chosen')
    require(page.evaluate('async () => (await (await fetch("/scene-lib/")).json()).core') is False, 'the core is not installed yet')
    # the first choice installs the core; while it runs the list shows the places, and no canvas is made
    settings_globe(page, 'instead')
    wait_js(page, '() => !!document.querySelector(".panel .globe-view .globe-list button")')
    wait_js(page, 'async () => (await api("/api/scene-engine")).job?.state === "running"')
    require(page.locator('.globe-host canvas').count() == 0, 'no canvas while the core is being installed')
    listed = page.locator('.globe-list button').count()
    require(listed >= 7, 'the list has the anchors and the open views: %d' % listed)
    out['list_before_core'] = listed
    out['note_while_installing'] = page.locator('.globe-note').inner_text()
    gate.set()
    wait_js(page, 'async () => (await api("/api/scene-engine")).groups.core.installed === true', timeout=120000)
    host = page.locator('.globe-host[data-globe="ready"]')
    expect(host).to_have_count(1, timeout=60000)
    out['build_ms'] = int(host.get_attribute('data-globe-build-ms'))
    canvas = page.locator('.globe-host canvas')
    expect(canvas).to_have_attribute('aria-label', 'Σφαίρα με τα ανοιχτά μέρη· η λίστα δίπλα έχει τα ίδια.')
    page.wait_for_timeout(300)
    px = picture(canvas.screenshot())
    require(px['mean'] > 5 and px['sd'] > 4, 'a globe, neither black nor flat: %r' % px)
    out['picture'] = px
    anchors = page.evaluate('() => document.querySelectorAll(".globe-label").length')
    require(anchors == page.locator('.globe-list [data-what=anchor]').count() and anchors >= 4, 'one label per anchor: %d' % anchors)
    out['anchors'] = anchors
    out['labels_in_front'] = page.evaluate('() => [...document.querySelectorAll(".globe-label")].filter(e => !e.hidden).length')
    # the list goes there
    shot = __import__('os').environ.get('DESMOU_GLOBE_SHOT')
    if shot:
        page.locator('.panel .globe-view').screenshot(path=shot)
    planner = page.evaluate('() => dockTabs().find(t => t.kind === "planner").id')
    page.locator('.globe-list [data-globe-key="view:%s"]' % planner).click()
    wait_js(page, 'id => dockFocus === id', planner)
    out['list_click'] = focused_kind(page)
    # back to the globe: a click on a course anchor opens that course
    page.evaluate('() => workspaceOpen("navigator")')
    expect(page.locator('.globe-host[data-globe="ready"]')).to_have_count(1)
    page.wait_for_timeout(250)
    turned = None
    for _ in range(12):  # turn until a course's label is in front
        point = label_at(page, 'course')
        if point:
            break
        page.locator('.globe-host canvas').focus()
        page.keyboard.press('ArrowLeft')
        page.wait_for_timeout(120)
    require(point is not None, 'a course anchor in front')
    before = page.evaluate('() => dockFocus')
    page.mouse.click(point['x'], point['y'] + 1)
    wait_js(page, 'b => dockFocus !== b', before)
    kind = focused_kind(page)
    require(kind and kind.startswith('course:'), 'the globe\'s click opened the course: %r (%s)' % (kind, point['text']))
    out['globe_click'] = {'label': point['text'], 'opened': kind}
    # a drag and the arrow keys turn it
    page.evaluate('() => workspaceOpen("navigator")')
    expect(page.locator('.globe-host[data-globe="ready"]')).to_have_count(1)
    page.wait_for_timeout(250)
    box = page.locator('.globe-host canvas').bounding_box()
    a = page.evaluate(WHERE)
    page.mouse.move(box['x'] + box['width'] / 2, box['y'] + box['height'] / 2)
    page.mouse.down()
    page.mouse.move(box['x'] + box['width'] / 2 + 120, box['y'] + box['height'] / 2 + 30, steps=6)
    page.mouse.up()
    page.wait_for_timeout(200)
    b = page.evaluate(WHERE)
    require(a != b, 'a drag turns the globe')
    require(page.evaluate('() => { const t = dockTabs().find(v => v.id === dockFocus); return t && t.kind; }') == 'navigator', 'a drag opens nothing')
    page.locator('.globe-host canvas').focus()
    page.keyboard.press('ArrowRight')
    page.wait_for_timeout(200)
    c = page.evaluate(WHERE)
    require(c != b, 'an arrow key turns it')
    # the switch: the conversation and back; a question from elsewhere shows the conversation
    page.locator('.globe-switch').click()
    expect(page.locator('.panel .navigator-root').first).to_be_visible()
    require(page.locator('.globe-host canvas').count() == 0, 'the conversation alone: the globe stopped')
    page.locator('.globe-switch').click()
    expect(page.locator('.globe-host[data-globe="ready"]')).to_have_count(1)
    page.evaluate('() => navAsk("βοήθεια")')
    expect(page.locator('.panel .navigator-root .navigator-q').first).to_be_visible()
    out['ask_shows_conversation'] = True
    # beside: both
    settings_globe(page, 'beside')
    page.evaluate('() => workspaceOpen("navigator")')
    expect(page.locator('.globe-both .globe-host[data-globe="ready"]')).to_have_count(1)
    expect(page.locator('.globe-both .globe-chat .navigator-root')).to_have_count(1)
    out['beside'] = True
    settings_globe(page, 'off')
    page.evaluate('() => workspaceOpen("navigator")')
    expect(page.locator('.panel .navigator-root').first).to_be_visible()
    require(page.locator('.globe-host canvas').count() == 0, 'off again: no canvas')
    out['policy_violations'] = page.evaluate('() => window.__csp')
    require(not out['policy_violations'], 'no policy violation: %r' % out['policy_violations'])
    require(not errors, 'no page error: %r' % errors[:3])
    require(not foreign, 'nothing fetched from elsewhere: %r' % foreign[:3])
    out['renderer'] = 'ANGLE on SwiftShader (software)'
    context.close()
    return out


def main(argv=None):
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tarballs', help='a folder with the checked npm tarballs of three and postprocessing (else they are fetched)')
    args = parser.parse_args(argv)
    if not chromium():
        print(json.dumps({'globe_e2e': 'skipped', 'reason': 'ANGLE on SwiftShader is a Chromium option'}))
        return 0
    gate = threading.Event()
    with tempfile.TemporaryDirectory(prefix='desmou-globe-e2e-') as root, sync_playwright() as pw, offline_public_sources():
        seed(root)
        with running_server(Path(root).resolve()) as server, held_opener(args.tarballs, gate) as opener:
            server.scene_engine.opener = opener
            browser = launch_engine(pw, args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
            try:
                report = run(browser, server, gate)
            finally:
                gate.set()
                browser.close()
    print(json.dumps({'globe_e2e': 'passed', **report}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
