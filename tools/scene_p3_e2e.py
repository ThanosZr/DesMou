"""D451: P3's and P4's gate for the scene engine (plan §5): the final image and the city, in DesMou's page.

    python -m tools.scene_p3_e2e [--tarballs DIR] [--assets DIR]

Chromium headless with ANGLE on SwiftShader, as P2's gate (tools/scene_p2_e2e.py): the engine's `core` from the npm tarballs in
DIR or registry.npmjs.org, the scene's files (`ocean-assets-v2`) from an installed folder or their Release, each checked. One
mount at High (TAA), a fixed moment of the drive, on the synthetic seeded snapshot. Checked, as the plan's gate for P3 asks ("each
layer can be turned off in the debug overlay and shown to differ; AA measured on edges"), and for P4:
1. each layer of the final image (exposure, bloom, tone mapping, grade, lens) switched off changes the picture by more than twice
   the median change over three all-on pairs (the grain, the water), and on again it differs no more than they do; the debug
   overlay's switches do the same; the waits count the page's frames (a software renderer's rate varies between runners);
2. the anti-aliasing on edges: the high-frequency energy of the picture (the mean of a Laplacian) with each tier's anti-aliasing
   on below the same picture with it off: TAA at High, SMAA at Medium, FXAA at Low (a run-time step: no new program);
3. the hotels and the traffic: blocks along the road, more windows lit and brighter neon by night, the city side brighter than
   the sea side by night, cars that move;
4. every program built before the first frame, and none after any switch or step; no page error, no policy violation, nothing
   fetched from elsewhere.
Frame times on a software renderer are relative only; the owner's card gives the real ones.
"""
import argparse
import io
import json
import shutil
from statistics import median
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, require, running_server
from tools.e2e_engine import chromium, launch as launch_engine
from tools.e2e_wait import wait_js
from tools.scene_p1_e2e import POLICY, choose, local_opener

DRIVE = 40.0  # seconds into the drive: hotels on the left, palms, a car ahead, the sea on the right
LAYERS = ('exposure', 'bloom', 'tonemap', 'grade', 'lens')


def picture(page, frames=10):
    """The canvas after `frames` more frames of the page's own loop (counted, not timed: a software renderer's frame rate varies
    several times between runners, and the TAA's history and the eye's adaptation settle by frames)."""
    from PIL import Image
    start = page.evaluate('() => dmIntroOcean.frames()')
    wait_js(page, '(n) => dmIntroOcean.frames() >= n', start + frames, timeout=240000)
    return Image.open(io.BytesIO(page.locator('#dm-intro canvas.scene-engine').screenshot())).convert('RGB')


def diff(a, b):
    """The mean absolute difference of two pictures (0–255)."""
    from PIL import ImageChops, ImageStat
    return round(sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3, 2)


def baseline(page):
    """Use successive all-on pairs so one transient in the animated water cannot set the threshold."""
    reference = picture(page, 24)
    samples = []
    for _ in range(3):
        frame = picture(page, 8)
        samples.append(diff(reference, frame))
        reference = frame
    return reference, median(samples), samples


def edges(im):
    """The picture's high-frequency energy: the mean of a Laplacian of its luminance (lower is smoother edges)."""
    from PIL import ImageFilter, ImageStat
    return round(ImageStat.Stat(im.convert('L').filter(ImageFilter.Kernel((3, 3), (0, -1, 0, -1, 4, -1, 0, -1, 0), 1, 128))).stddev[0], 3)


def halves(im):
    """Mean luminance of the city side (the left third) and of the sea side (the right third)."""
    from PIL import ImageStat
    w, h = im.size
    lum = lambda box: round(ImageStat.Stat(im.convert('L').crop(box)).mean[0], 1)
    return lum((0, 0, w // 3, h)), lum((2 * w // 3, 0, w, h))


def run(browser, server):
    sink = {'errors': [], 'foreign': []}
    choose(server, scene=True, scene_engine='deprecated-procedural', scene_quality='high')
    context = browser.new_context(viewport={'width': 640, 'height': 360}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(240000)
    origin = urlsplit(server.origin)
    page.on('pageerror', lambda e: sink['errors'].append(str(e)[:300]))
    page.on('console', lambda m: sink['errors'].append(m.text[:300]) if m.type == 'error' else None)
    page.on('request', lambda r: sink['foreign'].append(r.url[:60]) if foreign_request(r.url, origin) else None)
    response = page.goto(server.origin + '/#' + server.secret + ':el')
    require(response.headers.get('content-security-policy') == POLICY, 'the page\'s policy is as it was')
    page.evaluate("() => { window.__csp = []; document.addEventListener('securitypolicyviolation', (e) => window.__csp.push([e.violatedDirective, (e.blockedURI || '').slice(0, 60)])); }")
    wait_js(page, '() => typeof settingsLoaded !== "undefined" && settingsLoaded === true')
    require(page.evaluate('() => dmIntroPlay(true)') is True, 'the startup picture plays')
    wait_js(page, '() => document.querySelector("#dm-intro.dm-live canvas.scene-engine") !== null', timeout=240000,
            debug='() => typeof dmIntroOcean !== "undefined" && dmIntroOcean && JSON.stringify(dmIntroOcean.info)')
    info = page.evaluate('() => dmIntroOcean.info')
    out = {'build_ms': info.get('buildMs'), 'first_frame_ms': info.get('firstFrameMs'), 'programs': info.get('programsCompiled')}
    require(info.get('programsCompiled') == info.get('programsFirstFrame'), 'every program before the first frame: %r'
            % [info.get('programsCompiled'), info.get('programsFirstFrame')])
    layers = page.evaluate('() => dmIntroOcean.layers()')
    require(layers == {'taa': True, 'exposure': True, 'bloom': True, 'tonemap': True, 'grade': True, 'lens': True, 'smaa': False, 'fxaa': False},
            'High: every layer on, TAA the anti-aliasing: %r' % layers)
    page.evaluate('() => dmIntroOcean.setDrive(%s)' % DRIVE)

    # 1. each layer off differs; night (the bloom of the windows, the neon, the lamps) and day (the exposure of −0.6 stops)
    found = {}
    for hour, names in ((22.5, ('bloom', 'tonemap', 'grade')), (13.0, ('exposure', 'grade', 'lens'))):  # the vignette shows on the day's bright corners
        page.evaluate('(h) => dmIntroOcean.setHour(h)', hour)
        # a jump of the hour is a cut (D451): the adaptation starts from the new picture, the TAA's history again; 24 frames settle both
        base, noise, samples = baseline(page)
        found['motion@%g' % hour] = samples
        for name in names:
            require(page.evaluate('([k]) => dmIntroOcean.setLayer(k, false)', [name]) is True, name + ' switched off')
            off = picture(page, 12)
            d = diff(base, off)
            found['%s@%g' % (name, hour)] = {'off': d, 'noise': noise}
            require(d > max(1.0, 2 * noise), '%s off at %g h changes the picture: %.2f (all-on median: %.2f)' % (name, hour, d, noise))
            page.evaluate('([k]) => dmIntroOcean.setLayer(k, true)', [name])
        again = diff(base, picture(page, 16))
        found['again@%g' % hour] = again
        # the water's waves and the grain go on between the pictures: all on again differs as two pictures on do, not as a layer off
        require(again < max(1.0, 1.6 * noise), 'all on again at %g h: the picture as before (%.2f, all-on median: %.2f): %r' % (hour, again, noise, found))
    out['layers'] = found
    # the debug overlay: its switches are the same layers
    require(page.evaluate('() => dmIntroOcean.debug(true)') is True, 'the debug overlay opens')
    wait_js(page, '() => document.querySelectorAll(".scene-debug input[data-layer]").length >= 6')
    page.locator('.scene-debug input[data-layer="bloom"]').click()
    require(page.evaluate('() => dmIntroOcean.layers().bloom') is False, 'the overlay\'s switch turns the bloom off')
    page.locator('.scene-debug input[data-layer="bloom"]').click()
    require(page.evaluate('() => dmIntroOcean.layers().bloom') is True, 'and on')
    wait_js(page, '() => /tier high/.test(document.querySelector(".scene-debug-stats").textContent)')
    out['overlay'] = page.evaluate('() => document.querySelector(".scene-debug-stats").textContent.split("\\n")[0]')
    page.evaluate('() => dmIntroOcean.debug(false)')

    # 2. the anti-aliasing on edges, the lens off (its grain is high-frequency of its own), each tier's kind on and off
    page.evaluate('() => { dmIntroOcean.setHour(13); dmIntroOcean.setLayer("lens", false); }')
    aa = {}
    for tier, kind in (('high', 'taa'), ('medium', 'smaa'), ('low', 'fxaa')):
        page.evaluate('(t) => dmIntroOcean.setQuality(t)', tier)
        require(page.evaluate('([k]) => dmIntroOcean.layers()[k]', [kind]) is True, '%s: %s on' % (tier, kind))
        on = picture(page, 24 if kind == 'taa' else 8)
        page.evaluate('([k]) => dmIntroOcean.setLayer(k, false)', [kind])
        off = picture(page, 8)
        page.evaluate('([k]) => dmIntroOcean.setLayer(k, true)', [kind])
        aa[kind] = {'on': edges(on), 'off': edges(off)}
        require(aa[kind]['on'] < aa[kind]['off'] * 0.97, '%s smooths the edges: %r' % (kind, aa[kind]))
    out['aa_edges'] = aa
    page.evaluate('() => { dmIntroOcean.setQuality("high"); dmIntroOcean.setLayer("lens", true); }')

    # 3. the city and the traffic
    page.evaluate('() => dmIntroOcean.setHour(13)')
    page.wait_for_timeout(2000)
    day = page.evaluate('() => dmIntroOcean.city()')
    page.evaluate('() => dmIntroOcean.setHour(22.5)')
    night_im = picture(page, 12)
    night = page.evaluate('() => dmIntroOcean.city()')
    require(day['city']['blocks'] > 30 and day['city']['windows'] > 500, 'hotels along the road: %r' % day['city'])
    require(night['city']['lit'] > 3 * max(1, day['city']['lit']) and night['city']['neon'] > 3 * day['city']['neon'],
            'more windows lit and the neon brighter by night: %r -> %r' % (day['city'], night['city']))
    city_side, sea_side = halves(night_im)
    require(city_side > sea_side, 'by night the city side brighter than the sea: %r' % [city_side, sea_side])
    page.evaluate('() => dmIntroOcean.setDrive(null)')
    a = page.evaluate('() => dmIntroOcean.city().traffic.first')
    page.wait_for_timeout(2500)
    b = page.evaluate('() => dmIntroOcean.city().traffic.first')
    require(a and b and (a['z'] != b['z'] or a['x'] != b['x']), 'the cars move: %r -> %r' % (a, b))
    out['city'] = {'day': day['city'], 'night': night['city'], 'night_city_vs_sea': [city_side, sea_side], 'traffic': {k: night['traffic'][k] for k in ('cars', 'drawn')}}

    # 4. no program built by a switch or a step; the frame's numbers
    dbg = page.evaluate('() => dmIntroOcean.debugInfo()')
    require(dbg['programs'] == info.get('programsCompiled'), 'no program after the switches and the steps: %r' % [info.get('programsCompiled'), dbg['programs']])
    out['frame'] = {'draws': dbg['draws'], 'triangles': dbg['triangles'], 'frame_ms': page.evaluate('''async () => { const f0 = dmIntroOcean.frames(), t0 = performance.now();
        await new Promise((ok) => setTimeout(ok, 3000)); const n = dmIntroOcean.frames() - f0; return n > 0 ? Math.round((performance.now() - t0) / n) : null; }''')}
    violations = page.evaluate('() => window.__csp')
    context.close()
    require(not violations, 'no policy violation: %r' % violations[:3])
    require(not sink['errors'], 'no page error: %r' % sink['errors'][:3])
    require(not sink['foreign'], 'nothing fetched from elsewhere: %r' % sink['foreign'][:3])
    out['renderer'] = info.get('renderer')
    return out


def main(argv=None):
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tarballs', help='a folder with the checked npm tarballs of three and postprocessing (else they are fetched)')
    parser.add_argument('--assets', help='a folder with the installed ocean-assets-v2 files (else they are fetched from the Release)')
    args = parser.parse_args(argv)
    if not chromium():
        print(json.dumps({'scene_p3_e2e': 'skipped', 'reason': 'ANGLE on SwiftShader is a Chromium option'}))
        return 0
    with tempfile.TemporaryDirectory(prefix='desmou-scene-p3-') as root, sync_playwright() as pw, offline_public_sources():
        seed(root)
        with running_server(Path(root).resolve()) as server:
            if args.tarballs:
                with local_opener(args.tarballs) as opener:
                    server.scene_engine.opener = opener
            require(server.scene_engine.install(['core'])['groups']['core']['installed'], 'the core installed')
            if args.assets:
                shutil.copytree(args.assets, server.scene_assets.folder)
            else:
                server.scene_assets.install()
            require(server.scene_assets.installed(), 'the scene\'s files installed')
            browser = launch_engine(pw, args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
            try:
                report = run(browser, server)
            finally:
                browser.close()
    print(json.dumps({'scene_p3_e2e': 'passed', 'note': 'software renderer: relative times only', **report}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
