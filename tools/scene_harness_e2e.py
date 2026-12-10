"""D443 (P0.6): the scene engine's harness in DesMou's page, through Settings, on a software renderer.

    python -m tools.scene_harness_e2e [--tarballs DIR]

The engine's `core` group is installed from the npm tarballs in DIR when given (D440), else from registry.npmjs.org. Then
Settings ▸ Ανοιχτές προβολές ▸ «Μέτρηση της κάρτας γραφικών» runs the measurement the owner runs on his own card: the test
scene of the target's complexity at High (first, cold), Low, Medium and Ultra, and the globe. Checked: every tier and the
globe built and drawn, the numbers present and in order (the tiers' scenes grow from Low to Ultra), the table shown, the
result copied only on the press, no page error, no policy violation, nothing fetched from elsewhere. The times printed are
a software renderer's (ANGLE on SwiftShader, or llvmpipe), so they are relative, never a claim about a card.
"""
import argparse
import io
import json
import tempfile
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, list_view, require, running_server, tool
from tools.e2e_engine import chromium, launch as launch_engine
from tools.e2e_wait import wait_js

FRAMES = 24  # per tier here; 120 on the owner's card (the page's default)


@contextmanager
def local_opener(folder):
    from desmou.scene_engine import PACKAGES
    files = {url: Path(folder) / url.rsplit('/', 1)[1] for _g, _s, url, _n, _i in PACKAGES.values()}

    @contextmanager
    def opener(url, timeout):
        yield io.BytesIO(files[url].read_bytes())
    yield opener


def run(browser, server):
    from playwright.sync_api import expect
    errors, foreign = [], []
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block', permissions=['clipboard-read', 'clipboard-write'])
    page = context.new_page()
    page.set_default_timeout(60000)
    origin = urlsplit(server.origin)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
    page.goto(server.origin + '/#' + server.secret + ':el')
    page.evaluate("() => { window.__csp = []; document.addEventListener('securitypolicyviolation', (e) => window.__csp.push([e.violatedDirective, (e.blockedURI || '').slice(0, 60)])); }")
    wait_js(page, '() => typeof data === "object" && data && settingsLoaded === true')
    list_view(page)
    status = server.scene_engine.install(['core'])
    require(status['groups']['core']['installed'], 'the core installed')
    page.evaluate('n => { globeHarnessFrames = n; }', FRAMES)  # a software renderer draws Ultra's 2 million triangles slowly
    tool(page, '#settings-open').click()
    run_button = page.locator('#settings-harness-run')
    expect(run_button).to_have_text('⏱ Μέτρηση της κάρτας γραφικών')
    run_button.click()
    dialog = page.locator('#harness-dialog')
    expect(dialog).to_be_visible()
    require(page.locator('#harness-copy').is_disabled(), 'nothing to copy before the result')
    wait_js(page, '() => document.getElementById("harness-dialog").dataset.done === "1"', timeout=900000,
            debug='() => document.getElementById("harness-status").textContent')
    result = json.loads(page.locator('#harness-json').text_content())
    tiers = result['tiers']
    require(sorted(tiers) == ['high', 'low', 'medium', 'ultra'], 'every tier measured: %r' % sorted(tiers))
    for name, t in tiers.items():
        require(t['buildMs'] > 0 and t['readyMs'] >= t['buildMs'] and t['frame']['n'] == FRAMES and t['frame']['p95'] >= t['frame']['p50'] > 0
                and t['draws'] > 10 and t['triangles'] > 10000, 'a tier built and drawn: %s %r' % (name, t))
    require(tiers['low']['triangles'] < tiers['medium']['triangles'] < tiers['high']['triangles'] < tiers['ultra']['triangles'],
            'the scene grows from Low to Ultra: %r' % [tiers[k]['triangles'] for k in ('low', 'medium', 'high', 'ultra')])
    require(result['globe'] and result['globe'].get('readyMs', 0) > 0 and result['globe']['frame']['n'] == FRAMES, 'the globe measured: %r' % result.get('globe'))
    require(result['gate']['highReadyMs'] == tiers['high']['readyMs'], 'the gate reads High')
    rows = page.locator('#harness-result table tr').count()
    require(rows == 6, 'the table: a head, four tiers and the globe: %d' % rows)
    page.locator('#harness-copy').click()
    expect(page.locator('#harness-copy')).to_have_text('Αντιγράφηκε')
    copied = page.evaluate('() => navigator.clipboard.readText()')
    require(json.loads(copied) == result, 'the copy is the result')
    page.locator('#harness-close').click()
    expect(dialog).to_be_hidden()
    violations = page.evaluate('() => window.__csp')
    require(not violations, 'no policy violation: %r' % violations)
    require(not errors, 'no page error: %r' % errors[:3])
    require(not foreign, 'nothing fetched from elsewhere: %r' % foreign[:3])
    context.close()
    short = {k: {'readyMs': t['readyMs'], 'buildMs': t['buildMs'], 'p50': t['frame']['p50'], 'p95': t['frame']['p95'], 'draws': t['draws'], 'triangles': t['triangles'],
                 'programs': t['programs']} for k, t in tiers.items()}
    return {'renderer': result['renderer'], 'tiers': short, 'globe': {k: result['globe'][k] for k in ('readyMs', 'buildMs', 'draws', 'triangles')} | {'p50': result['globe']['frame']['p50'], 'p95': result['globe']['frame']['p95']}}


def main(argv=None):
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tarballs', help='a folder with the checked npm tarballs of three and postprocessing (else they are fetched)')
    args = parser.parse_args(argv)
    if not chromium():
        print(json.dumps({'scene_harness_e2e': 'skipped', 'reason': 'ANGLE on SwiftShader is a Chromium option'}))
        return 0
    with tempfile.TemporaryDirectory(prefix='desmou-harness-e2e-') as root, sync_playwright() as pw, offline_public_sources():
        seed(root)
        with running_server(Path(root).resolve()) as server:
            if args.tarballs:
                with local_opener(args.tarballs) as opener:
                    server.scene_engine.opener = opener
            browser = launch_engine(pw, args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'])
            try:
                report = run(browser, server)
            finally:
                browser.close()
    print(json.dumps({'scene_harness_e2e': 'passed', 'note': 'software renderer: relative times only', **report}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
