"""Developer-only Chromium acceptance of the search with the person's own names and places of
the exam files and of their comments on PDF pages (T007 slice 6, USER D129, design D131),
headless, fully offline, on the synthetic seeded snapshot (synthetic PDFs, the real local PDF
renderer). Checks: Ctrl+K finds a file under the name the person gave it (and still by its
repository name) right after the change; the Navigator's search lists it under that name at
the person's course, year and period, says what changed, and "Show in the course" opens that
course with the file's row focused; "what did I rename" lists it; a comment written on page 2
is found by the Navigator ("… in my comments") under the file's new name and "Open at page 2"
opens the PDF at page 2 with the comment marked, also when the PDF view is already open on
another page; no page errors, no foreign requests.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import tempfile
from urllib.parse import urlsplit

from tools.browser_e2e import require, running_server
from tools.e2e_wait import wait_js
from tools.navigator_e2e import ask

NEW_NAME = 'Σήματα Φεβρουάριος λυμένα.pdf'


def run(browser, server, root, refs):
    from playwright.sync_api import expect
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(20000)
    errors, foreign = [], []
    origin = urlsplit(server.origin)
    page.on('request', lambda r: foreign.append(r.url[:40]) if not r.url.startswith('blob:') and (urlsplit(r.url).scheme, urlsplit(r.url).netloc) != (origin.scheme, origin.netloc) else None)
    page.on('pageerror', lambda e: errors.append(str(e)))
    server.inbox.revealer = lambda folder: None
    out = {}
    alpha = next(r for r in refs if r['path'].endswith('/alpha.pdf'))
    try:
        page.goto(server.origin + '/#' + server.secret + ':el')
        expect(page.locator('#state')).to_have_text('Φορτώθηκε η τοπική cache')
        wait_js(page, '() => settingsLoaded === true && orgLoaded === true && !!data?.snapshot')
        ids = page.evaluate("() => Object.fromEntries(data.courses.map(c => [c.title, c.id]))")
        target = ids['Γραμμική Άλγεβρα']
        # Ctrl+K before the change: the repository name.
        page.keyboard.press('Control+k')
        page.locator('#discovery-filter').select_option('artifact')
        page.locator('#discovery-query').fill('φεβρουαριος λυμενα')
        expect(page.locator('#discovery-results button[data-kind="artifact"]')).to_have_count(0)
        page.keyboard.press('Escape')
        # The person renames alpha.pdf and moves it to another course, year and period (D122).
        ok = page.evaluate('([path, name, course]) => orgChange(path, {name, course_id: course, year: 2025, period: "ΕΠΑΝ"})', [alpha['path'], NEW_NAME, target])
        require(ok is True, 'organization saved')
        # Ctrl+K at once under the new name, and still by the repository name (D131 index stamp).
        page.keyboard.press('Control+k')
        page.locator('#discovery-filter').select_option('artifact')
        page.locator('#discovery-query').fill('φεβρουαριος λυμενα')
        expect(page.locator('#discovery-results button[data-kind="artifact"]')).to_have_count(1)
        expect(page.locator('#discovery-results button[data-kind="artifact"]').first).to_contain_text(NEW_NAME)
        page.locator('#discovery-query').fill('alpha')
        expect(page.locator('#discovery-results button[data-kind="artifact"]', has_text=NEW_NAME)).to_have_count(1)
        page.keyboard.press('Escape')
        # The Navigator's search: the person's name, course, year, period; what changed.
        page.locator('#navigator').click()
        answer = ask(page, 'ψάξε φεβρουάριος λυμένα')
        expect(answer).to_have_attribute('data-intent', 'search')
        item = answer.locator('.navigator-item', has_text=NEW_NAME).first
        expect(item).to_contain_text('Γραμμική Άλγεβρα · ΕΠΑΝ · 2025')
        expect(item).to_contain_text('το μετακίνησες από «DesMou Synthetic PDF»')
        expect(item).to_contain_text('δικό σου όνομα (στο αποθετήριο: alpha.pdf)')
        answer = ask(page, 'ψάξε alpha')
        expect(answer.locator('.navigator-item', has_text=NEW_NAME)).to_have_count(1)
        answer.locator('.navigator-item', has_text=NEW_NAME).get_by_role('button', name='Εμφάνιση στο μάθημα').click()
        wait_js(page, '([id, art]) => dockTabs().some(t => t.kind === "course" && t.course === id && t.year === "2025" && t.period === "resit")'
                ' && document.activeElement?.dataset?.artifact === art', [target, page.evaluate('p => data.artifacts.find(a => a.path === p).artifact_id', alpha['path'])])
        expect(page.locator('.org-file:focus')).to_contain_text(NEW_NAME)
        # "What did I rename?"
        page.locator('#navigator').click()
        answer = ask(page, 'τι μετονόμασα;')
        expect(answer).to_have_attribute('data-intent', 'organized')
        expect(answer.locator('.navigator-item')).to_have_count(1)
        expect(answer.locator('.navigator-item').first).to_contain_text(NEW_NAME)
        # A comment on page 2 of that PDF, from its view.
        page.locator('.dock-tab', has_text='Γραμμική Άλγεβρα').first.click()
        row = page.locator('.org-file:visible', has_text=NEW_NAME).first
        row.get_by_role('button', name='Προβολή PDF').click()
        viewer = page.locator('.panel[data-pdf-ready]').last
        expect(viewer).to_have_attribute('data-pdf-ready', '1:100')
        viewer.get_by_role('button', name='Επόμενη σελίδα').click()
        expect(viewer).to_have_attribute('data-pdf-ready', '2:100')
        notes = viewer.locator('.ann-notes')
        notes.locator('[data-ann-input]').fill('Η συνέλιξη στο θέμα 2 θέλει προσοχή στα όρια.')
        notes.locator('[data-ann-add]').click()
        expect(notes.locator('.ann-item')).to_have_count(1)
        viewer.get_by_role('button', name='Προηγούμενη σελίδα').click()
        expect(viewer).to_have_attribute('data-pdf-ready', '1:100')
        # Found by the Navigator under the file's new name; opened at page 2 (view already open).
        page.locator('#navigator').click()
        answer = ask(page, 'ψάξε συνέλιξη όρια στα σχόλιά μου')
        expect(answer).to_have_attribute('data-intent', 'search')
        item = answer.locator('.navigator-item').first
        expect(item).to_contain_text(NEW_NAME)
        expect(item).to_contain_text('σχόλιο σε PDF · σελίδα 2 · Γραμμική Άλγεβρα')
        item.get_by_role('button', name='Άνοιγμα στη σελίδα 2').click()
        viewer = page.locator('.panel[data-pdf-ready]').last
        expect(viewer).to_have_attribute('data-pdf-ready', '2:100')
        expect(viewer.locator('.ann-item.ann-found')).to_contain_text('συνέλιξη')
        # The same from a closed view: a new PDF view opens at page 2.
        wait_js(page, '() => { const t = dockTabs().find(v => v.kind === "document"); if (t) dockClose(dockGroupOf(t.id), t); return !dockTabs().some(v => v.kind === "document"); }')
        page.locator('#navigator').click()
        answer = ask(page, 'τα σχόλιά μου')
        expect(answer).to_have_attribute('data-intent', 'comments_mine')
        expect(answer.locator('.navigator-item').first).to_contain_text(NEW_NAME)
        expect(answer.locator('.navigator-item').first).to_contain_text('1 σχόλια · σελίδες 2')
        answer.locator('.navigator-item').first.get_by_role('button', name='Άνοιγμα στη σελίδα 2').click()
        viewer = page.locator('.panel[data-pdf-ready]').last
        expect(viewer).to_have_attribute('data-pdf-ready', '2:100')
        expect(viewer.locator('.ann-item')).to_have_count(1)
        require(not errors, 'page errors %r' % errors[:3])
        require(not foreign, 'non-local requests %r' % foreign[:3])
        out['renamed'] = NEW_NAME
        out['comment_page'] = 2
        return out
    finally:
        context.close()


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    with tempfile.TemporaryDirectory(prefix='desmou-search-organized-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        refs = seed(root)
        browser = launch_engine(playwright)
        try:
            with running_server(root) as server:
                result = run(browser, server, root, refs)
        finally:
            browser.close()
    print(json.dumps({'search_organized_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'controlled offline', **result}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
