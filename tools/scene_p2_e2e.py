"""D449: P2's gate for the scene engine (plan §5): the sky, the light, the ground's materials and the water, in DesMou's page.

    python -m tools.scene_p2_e2e [--tarballs DIR] [--assets DIR] [--tiers low,medium,high,ultra]

Chromium headless with ANGLE on SwiftShader. The engine's `core` group comes from the npm tarballs in DIR (D440) or from
registry.npmjs.org; the scene's files (`ocean-assets-v2`, D449) from a folder that holds them installed (`--assets`, the
`scene-ocean-v2` folder of a data root) or from their GitHub Release, each checked by its pinned SHA-256. On the synthetic
seeded snapshot, with the scene and the new engine chosen. Checked, as the plan's gate asks ("pixel checks per tier"):
1. each key time of the day's cycle on the first tier (dawn, day, dusk, night) and one hour between two keys: the sky's
   brightness and colour in their order (the day's sky brighter than the dusk's and far brighter than the night's; the dusk
   warmer than the day; the blend between its two keys), the sun lighting the street by day and the moon by night, the lamps'
   light on the road by night only;
2. every tier: the profile's cascades, map size and reach, the lamps' lights and shadows, the water's planar reflection and the
   textures' size as plan §3 says; the picture neither black nor flat; every program built before the first frame;
3. no page error, no policy violation, nothing fetched from elsewhere.
The frame times printed are a software renderer's, relative only; the owner's card gives the real ones (the harness, OPT-067).
"""
import argparse
import io
import json
import shutil
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, require, running_server
from tools.e2e_engine import chromium, launch as launch_engine
from tools.e2e_wait import wait_js
from tools.scene_p1_e2e import POLICY, choose, local_opener

# the hours of the check: the keys of ocean-drive.json's timecycle (dawn 6.5, day 13, dusk 19.5, night 22), a little after each,
# and one between the day and the dusk
HOURS = {'dawn': 6.6, 'day': 13.0, 'dusk': 19.6, 'night': 23.0, 'between': 16.25}
PROFILE = {  # what plan §3 (ocean-drive.json's profiles) asks of each tier
    'low': {'cascades': 1, 'size': 1024, 'far': 60, 'lamps': 2, 'shadows': 0, 'planar': 0, 'textures': '1k'},
    'medium': {'cascades': 2, 'size': 2048, 'far': 100, 'lamps': 2, 'shadows': 2, 'planar': 0, 'textures': '1k'},
    'high': {'cascades': 3, 'size': 2048, 'far': 150, 'lamps': 4, 'shadows': 4, 'planar': 0.5, 'textures': '2k'},
    'ultra': {'cascades': 4, 'size': 4096, 'far': 250, 'lamps': 8, 'shadows': 8, 'planar': 1, 'textures': '4k'},
}


# D451: P4's hotels stand on the left and the palms on the right, so the sky is read over the road's vanishing point (the top fifth of
# the middle band) at a fixed moment of the drive (the traffic and the city the same in every picture)
DRIVE = 40.0


def regions(png):
    """Mean linear-ish RGB of the sky (the top fifth of the middle band), of the road (the bottom third's middle) and the picture's spread."""
    from PIL import Image, ImageStat
    im = Image.open(io.BytesIO(png)).convert('RGB')
    w, h = im.size
    sky = ImageStat.Stat(im.crop((int(w * 0.38), 0, int(w * 0.58), h // 5))).mean
    road = ImageStat.Stat(im.crop((w // 4, 2 * h // 3, 3 * w // 4, h))).mean
    whole = ImageStat.Stat(im.convert('L'))
    lum = lambda c: round(0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2], 1)
    return {'sky': [round(v, 1) for v in sky], 'skyLum': lum(sky), 'road': [round(v, 1) for v in road], 'roadLum': lum(road),
            'mean': round(whole.mean[0], 1), 'sd': round(whole.stddev[0], 1)}


def mount(browser, server, sink, quality):
    """A page with the startup picture's scene at `quality`; returns (context, page, ready info)."""
    choose(server, scene=True, scene_engine='deprecated-procedural', scene_quality=quality)
    context = browser.new_context(viewport={'width': 640, 'height': 360}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(180000)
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
    return context, page, page.evaluate('() => dmIntroOcean.info')


def at(page, hour, frames=6):
    # D451: a jump of the hour is a cut (the eye's adaptation starts from the new picture); a few frames, counted, not timed
    page.evaluate('([h, t]) => { dmIntroOcean.setDrive(t); dmIntroOcean.setHour(h); }', [hour, DRIVE])
    start = page.evaluate('() => dmIntroOcean.frames()')
    wait_js(page, '(n) => dmIntroOcean.frames() >= n', start + frames, timeout=240000)
    shot = regions(page.locator('#dm-intro canvas.scene-engine').screenshot())
    return {**shot, 'light': page.evaluate('() => dmIntroOcean.lighting()')}


def frame_ms(page, seconds=3):
    """Frames drawn over a few seconds of the page's own loop: the mean frame time (software: relative only)."""
    return page.evaluate('''async (s) => { const f0 = dmIntroOcean.frames(), t0 = performance.now();
        await new Promise((ok) => setTimeout(ok, s * 1000));
        const n = dmIntroOcean.frames() - f0; return n > 0 ? Math.round((performance.now() - t0) / n) : null; }''', seconds)


def run(browser, server, tiers):
    sink = {'errors': [], 'foreign': []}
    out, violations = {'tiers': {}}, []
    first = tiers[0]
    context, page, info = mount(browser, server, sink, first)
    keys = {name: at(page, hour) for name, hour in HOURS.items()}
    out['hours'] = {k: {'sky': v['sky'], 'skyLum': v['skyLum'], 'roadLum': v['roadLum'], 'by': v['light']['by']} for k, v in keys.items()}
    day, dusk, night, dawn, mid = keys['day'], keys['dusk'], keys['night'], keys['dawn'], keys['between']
    require(day['skyLum'] > dusk['skyLum'] * 0.8 and day['skyLum'] > 3 * max(1.0, night['skyLum']), 'the day\'s sky bright, the night\'s dark: %r' % out['hours'])
    require(dawn['skyLum'] > 3 * max(1.0, night['skyLum']), 'the dawn\'s sky brighter than the night\'s: %r' % out['hours'])
    warm = lambda r: r['sky'][0] / max(1.0, r['sky'][2])
    require(warm(dusk) > warm(day), 'the dusk warmer than the day: %.2f vs %.2f' % (warm(dusk), warm(day)))
    lo, hi = sorted((day['skyLum'], dusk['skyLum']))
    require(lo - 25 <= mid['skyLum'] <= hi + 25, 'between the day and the dusk, the sky between theirs: %r' % [day['skyLum'], mid['skyLum'], dusk['skyLum']])
    require([day['light']['by'], dusk['light']['by'], night['light']['by']] == ['sun', 'sun', 'moon'], 'the sun by day, the moon by night')
    require(night['roadLum'] < day['roadLum'], 'the road darker by night')
    violations += page.evaluate('() => window.__csp')
    context.close()
    for tier in tiers:
        context, page, info = mount(browser, server, sink, tier)
        want = PROFILE[tier]
        d, n = at(page, 13.0), at(page, 22.5)
        light = d['light']
        got = {'cascades': light['shadow']['cascades'], 'size': light['shadow']['size'], 'far': light['shadow']['far'], 'lamps': light['lamps']['count'],
               'shadows': light['lamps']['shadows'], 'planar': light['water']['planar'], 'textures': light['textures']}
        require(light['tier'] == tier and got == want, '%s as plan §3: %r' % (tier, got))
        for label, shot in (('day', d), ('night', n)):
            require(shot['sd'] > 6 and (shot['mean'] > 12 if label == 'day' else shot['mean'] > 1), '%s at %s: neither black nor flat: %r' % (tier, label, shot))
        require(info.get('programsCompiled') == info.get('programsFirstFrame'), '%s: every program built before the first frame: %r'
                % (tier, [info.get('programsCompiled'), info.get('programsFirstFrame')]))
        ms = frame_ms(page)
        out['tiers'][tier] = {'buildMs': info.get('buildMs'), 'firstFrameMs': info.get('firstFrameMs'), 'readyMs': info.get('readyMs'),
                              'programs': info.get('programsCompiled'), 'frameMs': ms, 'day': {'mean': d['mean'], 'sd': d['sd']},
                              'night': {'mean': n['mean'], 'sd': n['sd']}}
        violations += page.evaluate('() => window.__csp')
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
    parser.add_argument('--tiers', default='low,medium,high,ultra')
    args = parser.parse_args(argv)
    tiers = [t for t in args.tiers.split(',') if t in PROFILE]
    if not chromium():
        print(json.dumps({'scene_p2_e2e': 'skipped', 'reason': 'ANGLE on SwiftShader is a Chromium option'}))
        return 0
    with tempfile.TemporaryDirectory(prefix='desmou-scene-p2-') as root, sync_playwright() as pw, offline_public_sources():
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
                report = run(browser, server, tiers)
            finally:
                browser.close()
    print(json.dumps({'scene_p2_e2e': 'passed', 'note': 'software renderer: relative times only', **report}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
