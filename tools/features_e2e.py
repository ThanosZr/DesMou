"""Developer-only Chromium acceptance of "What DesMou does" and the Greek Navigator (USER D216),
fully offline, on the synthetic seeded snapshot (headless; no OS window identity claimed).

The sidebar button (its symbol is not part of its name; its words are its tooltip) opens one
docked view with every section and feature of web/features.js, each with "Open" and, where
there is a tour, "Show me"; the state of this computer is read (the GitHub workflow is MOCK);
"Open" goes to its view; "Show me" lights up the steps (the view of a step is opened first),
by keyboard: → and ← between steps, Tab stays in the bubble, Esc closes it and the focus
returns. In Greek: the view and the button; the Navigator corrects a typo and says so ("Μήπως
εννοείς…;"), answers as written on request, names a feature, proposes the next steps, which ask
again; nothing changes before a click. No request leaves DesMou's origin, no page error.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import tempfile
from urllib.parse import urlsplit

from tools.browser_e2e import require, running_server, list_view
from tools.e2e_wait import wait_js


def ask(page, text):
    box = page.locator('#navigator-input')
    before = page.locator('.navigator-a[data-intent]').count()
    box.fill(text)
    box.press('Enter')
    wait_js(page, 'n => document.querySelectorAll(".navigator-a[data-intent]").length > n', arg=before)
    return page.locator('.navigator-a[data-intent]').last


def run(browser, server):
    from playwright.sync_api import expect
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(15000)
    errors, foreign = [], []
    origin = urlsplit(server.origin)
    page.on('request', lambda r: foreign.append(r.url[:40]) if (urlsplit(r.url).scheme, urlsplit(r.url).netloc) != (origin.scheme, origin.netloc) else None)
    page.on('pageerror', lambda e: errors.append(str(e)))
    server.opener = lambda url: None
    out = {}
    try:
        page.goto(server.origin + '/#' + server.secret + ':en')
        expect(page.locator('#state')).to_have_text('Local cache loaded')
        list_view(page)
        tabs = lambda kind: page.evaluate('k => dockTabs().filter(t => t.kind === k && t.visible !== false).length', kind)
        # The sidebar button: a name without its symbol (Chromium's own accessibility tree: the CI's
        # Playwright 1.51.0 counts a decorative ::before in its own name algorithm, D208), its words as tooltip.
        button = page.locator('aside nav #features')
        expect(button).to_have_count(1)
        from tools.e2e_engine import chromium
        if chromium():  # USER D257: Chromium's own accessibility tree (DevTools protocol), Chromium only
            cdp = page.context.new_cdp_session(page)
            root = cdp.send('DOM.getDocument', {'depth': 0})['root']['nodeId']
            node = cdp.send('DOM.querySelector', {'nodeId': root, 'selector': '#features'})['nodeId']
            ax = cdp.send('Accessibility.getPartialAXTree', {'nodeId': node, 'fetchRelatives': False})['nodes']
            name = next((n.get('name', {}).get('value') for n in ax if n.get('role', {}).get('value') == 'button'), None)
            cdp.detach()
            require(name == 'What DesMou does', 'accessible name %r' % name)
        require(page.evaluate('() => document.getElementById("features").title') == 'What DesMou does', 'tooltip')
        require(page.evaluate('() => getComputedStyle(document.getElementById("features"), "::before").content').startswith('"✨"'), 'the symbol')
        button.click()
        view = page.locator('.feat-root')
        expect(view).to_be_visible()
        require(tabs('features') == 1, 'one features view')
        n = page.evaluate('() => FEATURES.length')
        expect(view.locator('.feat-section')).to_have_count(8)
        expect(view.locator('.feat-item')).to_have_count(n)
        expect(view.locator('[data-feat-open]')).to_have_count(n)
        require(view.locator('[data-feat-show]').count() == page.evaluate('() => FEATURES.filter(f => f.tour || f.guide).length'), 'Show me where there is a tour')
        expect(view.locator('.feat-formats th', has_text='.pdf')).to_have_count(1)
        # The state of this computer, read once; the GitHub workflow says MOCK.
        wait_js(page, '() => featState !== null && !document.querySelector(".feat-badge[data-feat-state=checking]")')
        expect(view.locator('[data-feature=github] .feat-badge')).to_have_text('Test (MOCK)')
        states = page.evaluate('() => Object.fromEntries([...document.querySelectorAll(".feat-item")].map(e => [e.dataset.feature, e.querySelector(".feat-badge").dataset.featState]))')
        require(states['github'] == 'mock' and states['package'] == 'info', 'states %r' % states)
        out['states'] = states
        # "Open": the view of the feature.
        view.get_by_role('button', name='Open: Markdown → LaTeX (.tex)').click()
        wait_js(page, '() => dockTabs().some(t => t.kind === "docs" && t.visible !== false)')
        # "Show me" by keyboard: the step's view is opened first, the ring finds its element.
        page.locator('#features').click()
        show = page.locator('.feat-root').get_by_role('button', name='Show me: Bringing files in')
        show.focus()
        page.keyboard.press('Enter')
        spot = page.locator('#navigator-spot')
        expect(spot).to_have_attribute('data-step', '1')
        expect(spot).to_have_attribute('data-found', '1')
        expect(spot.get_by_role('button', name='Next', exact=True)).to_be_focused()  # the spotlight's own words
        page.keyboard.press('ArrowRight')
        expect(spot).to_have_attribute('data-step', '2')
        wait_js(page, '() => dockTabs().some(t => t.kind === "inbox" && t.visible !== false)')
        expect(spot).to_have_attribute('data-found', '1')
        require(not page.evaluate('() => document.querySelector("#navigator-spot .navigator-ring").hidden'), 'the ring is on the drop zone')
        for _ in range(5):
            page.keyboard.press('Tab')
            require(page.evaluate('() => !!document.activeElement.closest("#navigator-spot")'), 'Tab stays in the bubble')
        page.keyboard.press('ArrowLeft')
        expect(spot).to_have_attribute('data-step', '1')
        page.keyboard.press('Escape')
        expect(spot).to_have_count(0)
        require(page.evaluate('() => document.activeElement.isConnected && !document.activeElement.closest("#navigator-spot")'), 'no focus on a removed element')
        # A tour that stays in this view: Esc returns the focus to its "Show me".
        page.locator('#features').click()
        page.locator('.feat-root').get_by_role('button', name='Show me: Course map').click()
        expect(spot).to_have_attribute('data-found', '1')
        page.keyboard.press('Escape')
        expect(spot).to_have_count(0)
        require(page.evaluate('() => document.activeElement?.dataset.featShow') == 'coursemap', 'the focus returns to "Show me"')
        # In Greek: the view and the button.
        page.locator('#lang').select_option('el')
        expect(page.locator('#features')).to_have_text('Τι κάνει το DesMou')
        expect(page.locator('.feat-root h2')).to_have_text('✨ Τι κάνει το DesMou')
        expect(page.locator('[data-feature=github] .feat-badge')).to_have_text('Δοκιμαστικό (MOCK)')
        # The Navigator in Greek: a typo corrected and said, as written on request; nothing runs.
        page.locator('#navigator').click()
        planners = tabs('planner')
        answer = ask(page, 'ανιξε τον planner')
        expect(answer).to_have_attribute('data-intent', 'open_view')
        expect(answer.locator('.navigator-corrected')).to_have_text('Μήπως εννοείς «άνοιξε τον planner»; Απαντώ σε αυτό.')
        require(tabs('planner') == planners, 'an answer opens nothing')
        answer.locator('.navigator-as-typed button').click()
        wait_js(page, '() => document.querySelectorAll(".navigator-a[data-intent]").length >= 2')
        require(page.locator('.navigator-a[data-intent]').last.locator('.navigator-corrected').count() == 0, 'as written: no correction')
        answer = ask(page, 'σμήατα και συστήματα')
        expect(answer).to_have_attribute('data-intent', 'course')
        expect(answer.locator('.navigator-corrected')).to_contain_text('σήματα')
        expect(answer.locator('.navigator-item')).to_have_count(1)
        answer = ask(page, 'anoixe ta eiserxomena')
        require(answer.locator('.navigator-corrected').count() == 0, 'greeklish is not a typo')
        # What DesMou does, a feature by name, the next steps (they ask again).
        answer = ask(page, 'τι κάνει το desmou;')
        expect(answer).to_have_attribute('data-intent', 'features')
        answer = ask(page, 'πώς ανεβάζω pdf;')
        expect(answer).to_have_attribute('data-feature', 'import')
        chip = answer.locator('.navigator-next button').first
        expect(chip).to_be_visible()
        wanted = chip.get_attribute('data-nav-next')
        chip.click()
        wait_js(page, 'f => document.querySelector(".navigator-a[data-intent]:last-of-type")?.dataset.feature === f', arg=wanted)
        answer = ask(page, 'μετατροπή markdown σε latex')
        expect(answer).to_have_attribute('data-intent', 'feature')
        expect(answer).to_have_attribute('data-feature', 'md2tex')
        answer.get_by_role('button', name='Δείξε μου: Markdown → LaTeX (.tex)').click()
        expect(page.locator('#navigator-spot')).to_be_visible()
        page.keyboard.press('Escape')
        expect(page.locator('#navigator-spot')).to_have_count(0)
        require(not errors, 'page errors %r' % errors[:3])
        require(not foreign, 'non-local requests %r' % foreign[:3])
        out.update(features=n, answers=page.locator('.navigator-a[data-intent]').count())
        return out
    finally:
        context.close()


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    with tempfile.TemporaryDirectory(prefix='desmou-features-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        browser = launch_engine(playwright)
        try:
            with running_server(root) as server:
                result = run(browser, server)
        finally:
            browser.close()
    print(json.dumps({'features_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'controlled offline', **result}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
