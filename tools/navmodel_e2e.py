"""Developer-only Chromium acceptance of the Navigator's optional model (USER D222, D223), fully
offline, on the synthetic seeded snapshot, with the service's MOCK model
(DESMOU_NAVIGATOR_FAKE_MODEL=1: a deterministic word hash, no weights, no download; it proves
the wiring of the page and the service, not the quality of a real model, which
tools/navigator_model_eval.py measures in the navigator-model CI workflow).

The Navigator's head shows the model choice: the rules by default, the three E5 models (pinned;
offered for download only where the runtime is installed; never downloaded here) and the MOCK model; GPU
acceleration is shown greyed out, as planned (D223). A request the rules understand is answered
as before; with the MOCK model chosen, a request the rules do not understand is answered by
meaning, says so, and opens only on a click; back to the rules, the fallback returns. The choice
is kept in private/navigator.json. No request leaves DesMou's origin, no page error.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import os
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, require, running_server, list_view
from tools.e2e_wait import wait_js
from tools.features_e2e import ask


def run(browser, server, root):
    from playwright.sync_api import expect
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(15000)
    errors, foreign, model_posts = [], [], []
    origin = urlsplit(server.origin)
    page.on('request', lambda r: foreign.append(r.url[:40]) if foreign_request(r.url, origin) else None)
    page.on('request', lambda r: model_posts.append(urlsplit(r.url).path) if urlsplit(r.url).path in ('/api/navigator-model/targets', '/api/navigator-model/rank') else None)
    page.on('pageerror', lambda e: errors.append(str(e)))
    server.opener = lambda url: None
    out = {}
    try:
        page.goto(server.origin + '/#' + server.secret + ':el')
        expect(page.locator('#state')).to_have_text('Φορτώθηκε η τοπική cache')
        list_view(page)
        page.locator('#navigator').click()
        # D426: the Navigator keeps one chip with the model's name; the controls are in Settings ▸ Navigator.
        chip = page.locator('.navigator-root [data-nm-settings]').first
        expect(chip).to_have_text('Μοντέλο: Κανόνες')
        expect(page.locator('.navigator-root [data-nm-bar]')).to_have_count(0)
        chip.click()
        dialog = page.locator('#settings-dialog')
        expect(dialog).to_be_visible()
        bar = dialog.locator('#settings-navigator [data-nm-bar]')
        expect(bar).to_be_visible()
        expect(dialog.locator('#settings-navigator legend')).to_have_text('Navigator')
        expect(bar.locator('[data-nm-select]')).to_be_focused()
        pick = bar.locator('[data-nm-select]')
        expect(pick).to_have_value('rules')
        values = pick.locator('option').evaluate_all('os => os.map(o => o.value)')
        require(values == ['rules', 'e5-small', 'e5-base', 'e5-large', 'test-fake'], 'options %r' % values)
        # D223: GPU acceleration in the plan, greyed out and not selectable.
        gpu = bar.locator('[data-nm-gpu=planned]')
        expect(gpu).to_be_visible()
        expect(gpu).to_contain_text('μελλοντική επέκταση')
        expect(gpu.locator('input[type=checkbox]')).to_be_disabled()
        require(float(gpu.evaluate('e => getComputedStyle(e).opacity')) < 0.7, 'greyed out')
        expect(bar.locator('.nm-device')).to_have_text('Εκτέλεση στον επεξεργαστή (CPU)')
        if os.environ.get('DESMOU_E2E_SHOT'):
            page.locator('[data-nm-bar]').screenshot(path=os.environ['DESMOU_E2E_SHOT'])
        # The E5 models: pinned; offered for download only with the runtime (never clicked here).
        pick.select_option('e5-small')
        from desmou.navigator_model import runtime_missing
        if runtime_missing():
            expect(bar.locator('.nm-status')).to_contain_text('runtime')
            expect(bar.locator('[data-nm-install]')).to_have_count(0)
            out['e5_small'] = 'needs the runtime'
        else:
            expect(bar.locator('[data-nm-install=e5-small]')).to_contain_text('MB')
            expect(bar.locator('.nm-status')).to_contain_text('SHA-256')
            out['e5_small'] = 'offered for download, not clicked'
        pick.select_option('rules')
        dialog.locator('#settings-close').click()
        expect(dialog).to_be_hidden()
        # The rules: a request they do not understand stays the fallback, no model request.
        answer = ask(page, 'ζζζζ ξξξξ')
        expect(answer).to_have_attribute('data-intent', 'fallback')
        require(not model_posts, 'no model request with the rules: %r' % model_posts)
        # The MOCK model chosen: the choice is kept privately.
        # The Navigator may redraw its bar right after the previous answer; a choice made on the
        # bar it replaces is lost, so the choice is made again on the current bar (at most 3 times).
        page.locator('.navigator-root [data-nm-settings]').first.click()
        for attempt in range(3):
            page.locator('[data-nm-select]').select_option('test-fake')
            try:
                wait_js(page, '() => nmState && nmState.selected === "test-fake"', timeout=10000 if attempt < 2 else 30000,
                        debug='() => ({selected: nmState && nmState.selected, value: document.querySelector("[data-nm-select]")?.value, bars: document.querySelectorAll("[data-nm-select]").length, models: nmState && nmState.models.map(m => [m.id, m.installed])})')
                break
            except TimeoutError as error:
                print('model choice not kept, attempt %d: %s' % (attempt + 1, error), flush=True)  # recorded, not hidden
                out['choice_retries'] = attempt + 1
                if attempt == 2:
                    raise
        prefs = json.loads((Path(root) / 'private' / 'navigator.json').read_text(encoding='utf-8'))
        require(prefs == {'v': 1, 'model': 'test-fake'}, 'prefs %r' % prefs)
        expect(page.locator('[data-nm-select]')).to_have_value('test-fake')
        dialog.locator('#settings-close').click()
        expect(page.locator('.navigator-root [data-nm-settings]').first).to_contain_text('Μοντέλο: ')
        expect(page.locator('.navigator-root [data-nm-settings]').first).not_to_have_text('Μοντέλο: Κανόνες')
        # Understood by the rules: answered as before.
        answer = ask(page, 'μετατροπή markdown σε latex')
        expect(answer).to_have_attribute('data-feature', 'md2tex')
        require(not any(p.endswith('/rank') for p in model_posts), 'a sure answer does not ask the model')
        # Not understood by the rules: by meaning (MOCK), said, and nothing opened by itself.
        tabs_before = page.evaluate('() => dockTabs().length')
        answer = ask(page, 'κελιών πλέγμα επικόλληση')
        wait_js(page, '() => document.querySelector(".navigator-a[data-intent]:last-of-type")?.dataset.semantic')
        answer = page.locator('.navigator-a[data-intent]').last
        expect(answer).to_have_attribute('data-semantic', 'test-fake')
        expect(answer).to_contain_text('Κατά το νόημα')
        require(page.evaluate('() => dockTabs().length') == tabs_before, 'nothing opened by itself')
        # A choice made again (the retry above) asks for the targets again: one request per choice
        # is right, so repeats of the same request count once; the order must still be targets, then rank.
        steps = [p for i, p in enumerate(model_posts) if i == 0 or p != model_posts[i - 1]]
        require(steps[:2] == ['/api/navigator-model/targets', '/api/navigator-model/rank'], 'targets then rank: %r' % model_posts)
        require(model_posts.count('/api/navigator-model/targets') <= out.get('choice_retries', 0) + 1, 'one targets request per choice: %r' % model_posts)
        out['semantic_feature'] = answer.get_attribute('data-feature')
        require(out['semantic_feature'] in json.loads(page.evaluate('() => JSON.stringify(FEATURES.map(f => f.id))')), 'a feature of the registry: %r' % out['semantic_feature'])
        expect(answer.get_by_role('button').first).to_be_visible()  # opened only by its own button
        # Back to the rules.
        page.locator('.navigator-root [data-nm-settings]').first.click()
        page.locator('[data-nm-select]').select_option('rules')
        wait_js(page, '() => nmState && nmState.selected === "rules"')
        dialog.locator('#settings-close').click()
        expect(page.locator('.navigator-root [data-nm-settings]').first).to_have_text('Μοντέλο: Κανόνες')
        n = len(model_posts)
        answer = ask(page, 'ζζζζ ξξξξ')
        expect(answer).to_have_attribute('data-intent', 'fallback')
        require(len(model_posts) == n, 'no model request after going back to the rules')
        require(not errors, 'page errors %r' % errors[:3])
        require(not foreign, 'non-local requests %r' % foreign[:3])
        out.update(model_requests=len(model_posts))
        return out
    finally:
        context.close()


def main():
    os.environ['DESMOU_NAVIGATOR_FAKE_MODEL'] = '1'
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    with tempfile.TemporaryDirectory(prefix='desmou-navmodel-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        browser = launch_engine(playwright)
        try:
            with running_server(root) as server:
                result = run(browser, server, root)
        finally:
            browser.close()
    print(json.dumps({'navmodel_e2e': 'passed', 'model': 'MOCK (test-fake)', 'source': 'synthetic seeded snapshot', 'network': 'controlled offline', **result}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
