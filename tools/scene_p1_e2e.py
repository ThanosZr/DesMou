"""D446: P1's gate for the scene engine (plan §5): the Ocean Drive scene on the render backend, in DesMou's startup picture.

    python -m tools.scene_p1_e2e [--tarballs DIR] [--assets DIR]

Chromium headless with ANGLE on SwiftShader. The engine's `core` group comes from the npm tarballs in DIR (D440) or from
registry.npmjs.org; the scene's files (`ocean-assets-v2` since D449) from a folder that holds them installed (`--assets`, the
`scene-ocean-v2` folder of a data root) or from their GitHub Release, each checked by its pinned SHA-256. On the synthetic seeded
snapshot. Checked, as the plan's gate asks:
1. the opt-in gate: by default the page loads no engine module and makes no canvas; with the scene chosen and the new engine
   chosen, still none while the engine's core is missing, and none while the scene's files are missing;
2. with both installed, the startup picture stays until the first frame and the canvas replaces it then (`dm-live`); the
   picture's pixels are neither black nor flat; the palms and the parked cars are drawn;
3. the tiers switch: the chosen tier (Settings) sets the drawing buffer's scale (Low 0.6, Ultra 1.0) and the palms drawn, and
   a tier asked at run time does the same without a new build;
4. no page error, no policy violation, nothing fetched from elsewhere.
The times printed are a software renderer's, relative only.
"""
import argparse
import io
import json
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, require, running_server
from tools.e2e_engine import chromium, launch as launch_engine
from tools.e2e_wait import wait_js

POLICY = ("default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; connect-src 'self'; img-src 'self' blob:; media-src 'self'; "
          "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")


@contextmanager
def local_opener(folder):
    from desmou.scene_engine import PACKAGES
    files = {url: Path(folder) / url.rsplit('/', 1)[1] for _g, _s, url, _n, _i in PACKAGES.values()}

    @contextmanager
    def opener(url, timeout):
        yield io.BytesIO(files[url].read_bytes())
    yield opener


def choose(server, **workspace):
    """Write the person's settings as Settings would (the server writes data-scene* on the page from them)."""
    cur = server.settings.read()
    value = cur['value']
    value['workspace'].update(workspace)
    server.settings.write({'expected': cur['revision'], 'value': value})


def open_page(browser, server, sink):
    context = browser.new_context(viewport={'width': 1280, 'height': 720}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(60000)
    origin = urlsplit(server.origin)
    page.on('pageerror', lambda e: sink['errors'].append(str(e)))
    page.on('request', lambda r: sink['foreign'].append(r.url[:60]) if foreign_request(r.url, origin) else None)
    page.on('request', lambda r: sink['engine'].append(urlsplit(r.url).path) if urlsplit(r.url).path.startswith(('/scene-lib/', '/scene/', '/scene-world/ocean')) else None)
    response = page.goto(server.origin + '/#' + server.secret + ':el')
    require(response.headers.get('content-security-policy') == POLICY, 'the page\'s policy is as it was')
    page.evaluate("() => { window.__csp = []; document.addEventListener('securitypolicyviolation', (e) => window.__csp.push([e.violatedDirective, (e.blockedURI || '').slice(0, 60)])); }")
    wait_js(page, '() => typeof settingsLoaded !== "undefined" && settingsLoaded === true')
    # the startup picture does not play under automation by itself (dmIntroWanted): played here as DesMou plays it, so its gate is the one tested
    require(page.evaluate('() => dmIntroPlay(true)') is True, 'the startup picture plays')
    return context, page


def no_engine(page, sink, label):
    page.wait_for_timeout(1500)
    canvases = page.evaluate('() => document.querySelectorAll("canvas").length')
    require(canvases == 0, label + ': no canvas (%d)' % canvases)
    modules = [p for p in sink['engine'] if p.startswith(('/scene/', '/scene-lib/three', '/scene-lib/post', '/scene-world/'))]
    require(not modules, label + ': no engine module or world fetched: %r' % modules)


def live(page):
    """Waits for the startup picture's scene to be drawn; returns what the page shows of it."""
    wait_js(page, '() => document.querySelector("#dm-intro.dm-live canvas.scene-engine") !== null', timeout=120000,
            debug='() => [!!document.getElementById("dm-intro"), typeof dmIntroOcean !== "undefined" && dmIntroOcean && JSON.stringify(dmIntroOcean.info)]')
    page.wait_for_timeout(600)
    return page.evaluate('''() => { const c = document.querySelector("#dm-intro canvas.scene-engine"), r = c.getBoundingClientRect();
        return { tier: dmIntroOcean.tier(), drawn: dmIntroOcean.drawn(), width: c.width, height: c.height, css: [Math.round(r.width), Math.round(r.height)],
                 dpr: devicePixelRatio, info: dmIntroOcean.info, picture: !!document.querySelector("#dm-intro .dm-scene") }; }''')


def picture(png):
    from PIL import Image, ImageStat
    st = ImageStat.Stat(Image.open(io.BytesIO(png)).convert('L'))
    return {'mean': round(st.mean[0], 1), 'sd': round(st.stddev[0], 1)}


def run(browser, server, assets):
    sink = {'errors': [], 'foreign': [], 'engine': []}
    out = {}
    # 1. the gate: a photo background; chosen but the core missing; core there but the scene's files missing
    choose(server, scene=False, scene_engine='photo-film')
    context, page = open_page(browser, server, sink)
    no_engine(page, sink, 'photo film')
    context.close()
    choose(server, scene=True, scene_engine='deprecated-procedural', scene_quality='low')
    sink['engine'].clear()
    context, page = open_page(browser, server, sink)
    require(page.evaluate('() => [document.documentElement.dataset.scene, document.documentElement.dataset.sceneEngine, document.documentElement.dataset.sceneQuality]') == ['on', 'new', 'low'],
            'the page says what was chosen')
    no_engine(page, sink, 'chosen, the core missing')
    context.close()
    status = server.scene_engine.install(['core'])
    require(status['groups']['core']['installed'], 'the core installed')
    sink['engine'].clear()
    context, page = open_page(browser, server, sink)
    no_engine(page, sink, 'chosen, the scene\'s files missing')
    context.close()
    # 2. both there: the picture until the first frame, then the scene
    assets()
    require(server.scene_assets.installed(), 'the scene\'s files installed')
    sink['engine'].clear()
    context, page = open_page(browser, server, sink)
    require(page.locator('#dm-intro .dm-scene').count() == 1, 'the startup picture is there first')
    low = live(page)
    require(low['tier'] == 'low' and low['drawn'].get('vegetation', 0) > 10 and low['drawn'].get('parked', 0) > 10, 'palms and parked cars drawn: %r' % low)
    require(abs(low['width'] / (low['css'][0] * low['dpr']) - 0.6) < 0.02, 'Low draws at 0.6: %r' % low)
    shot = picture(page.locator('#dm-intro canvas.scene-engine').screenshot())
    require(shot['mean'] > 10 and shot['sd'] > 8, 'a scene, neither black nor flat: %r' % shot)
    out['low'] = {'readyMs': low['info'].get('readyMs'), 'buildMs': low['info'].get('buildMs'), 'firstFrameMs': low['info'].get('firstFrameMs'),
                  'buffer': [low['width'], low['height']], 'drawn': low['drawn'], 'picture': shot}
    # 3. a tier asked at run time: the same canvas, a new scale and more palms, no new build
    builds = page.evaluate('() => dmIntroOcean.info.buildMs')
    page.evaluate('() => dmIntroOcean.setQuality("high")')
    page.wait_for_timeout(800)
    high = page.evaluate('''() => { const c = document.querySelector("#dm-intro canvas.scene-engine"), r = c.getBoundingClientRect();
        return { tier: dmIntroOcean.tier(), drawn: dmIntroOcean.drawn(), width: c.width, css: Math.round(r.width), dpr: devicePixelRatio, buildMs: dmIntroOcean.info.buildMs }; }''')
    require(high['tier'] == 'high' and abs(high['width'] / (high['css'] * high['dpr']) - 1.0) < 0.02 and high['buildMs'] == builds
            and high['drawn']['vegetation'] > low['drawn']['vegetation'], 'High at run time: scale 1.0, more palms, no new build: %r' % high)
    out['runtime_high'] = {'buffer_width': high['width'], 'drawn': high['drawn']}
    violations = page.evaluate('() => window.__csp')
    context.close()
    # the chosen tier from Settings on the next start: Ultra
    choose(server, scene_quality='ultra')
    context, page = open_page(browser, server, sink)
    ultra = live(page)
    require(ultra['tier'] == 'ultra' and abs(ultra['width'] / (ultra['css'][0] * ultra['dpr']) - 1.0) < 0.02, 'Ultra chosen: %r' % ultra)
    out['ultra'] = {'readyMs': ultra['info'].get('readyMs'), 'buffer': [ultra['width'], ultra['height']], 'drawn': ultra['drawn']}
    violations += page.evaluate('() => window.__csp')
    # «Είσοδος» ends the picture and the scene with it. D449: on a CI runner's software renderer, under P2's Ultra scene, a mouse
    # click waited 60 s for the button to hold still (Playwright's check over animation frames), even with the scene paused (twice,
    # runs 48767199187 and 48771770668): the button's own click event is dispatched instead; what is checked is unchanged
    page.evaluate('() => dmIntroOcean.pause(true)')
    require(page.locator('.dm-enter').is_visible(), 'the «Είσοδος» button is there')
    page.locator('.dm-enter').dispatch_event('click')
    wait_js(page, '() => !document.getElementById("dm-intro")')
    page.wait_for_timeout(300)
    require(page.evaluate('() => document.querySelectorAll("#dm-intro canvas").length') == 0, 'the scene ends with the picture')
    context.close()
    require(not violations, 'no policy violation: %r' % violations)
    require(not sink['errors'], 'no page error: %r' % sink['errors'][:3])
    require(not sink['foreign'], 'nothing fetched from elsewhere: %r' % sink['foreign'][:3])
    out['renderer'] = low['info'].get('renderer')
    return out


def main(argv=None):
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tarballs', help='a folder with the checked npm tarballs of three and postprocessing (else they are fetched)')
    parser.add_argument('--assets', help='a folder with the installed ocean-assets-v2 files (else they are fetched from the Release)')
    args = parser.parse_args(argv)
    if not chromium():
        print(json.dumps({'scene_p1_e2e': 'skipped', 'reason': 'ANGLE on SwiftShader is a Chromium option'}))
        return 0
    with tempfile.TemporaryDirectory(prefix='desmou-scene-p1-') as root, sync_playwright() as pw, offline_public_sources():
        seed(root)
        with running_server(Path(root).resolve()) as server:
            if args.tarballs:
                with local_opener(args.tarballs) as opener:
                    server.scene_engine.opener = opener

            def assets():
                if args.assets:
                    shutil.copytree(args.assets, server.scene_assets.folder)
                else:
                    server.scene_assets.install()
            browser = launch_engine(pw, args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
            try:
                report = run(browser, server, assets)
            finally:
                browser.close()
    print(json.dumps({'scene_p1_e2e': 'passed', 'note': 'software renderer: relative times only', **report}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
