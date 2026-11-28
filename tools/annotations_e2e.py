"""Developer-only Chromium acceptance of the comments on PDF pages (T007 slice 5, D127),
headless, fully offline, on the synthetic seeded snapshot (synthetic PDFs, the real local PDF
renderer). Checks: the comments panel beside a rendered page; a comment on the page; a comment
pinned to a point (a numbered pin over the page at that place); "All pages"; editing; deleting
with Undo; the comment count on the course page's file row; the Organize overview; the copy in
the course folder (Σχόλια/<file>.md); the comments after a new page load; no page errors, no
foreign requests.
"""
import json
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import require, running_server
from tools.e2e_wait import wait_js  # D130: no eval in the page (strict CSP)


def run(browser, server, root, refs):
    from playwright.sync_api import expect
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(20000)
    errors, foreign = [], []
    origin = urlsplit(server.origin)
    # blob: URLs are the page's own rasters (object URLs), not network requests.
    page.on('request', lambda r: foreign.append(r.url[:40]) if not r.url.startswith('blob:') and (urlsplit(r.url).scheme, urlsplit(r.url).netloc) != (origin.scheme, origin.netloc) else None)
    page.on('pageerror', lambda e: errors.append(str(e)))
    server.inbox.revealer = lambda folder: None
    out = {}

    def open_pdf():
        page.locator('#query').fill('synthetic pdf')
        page.locator('#courses button[data-cm-course]').first.click()
        row = page.locator('.org-files').last.locator('.org-file', has_text='alpha.pdf')
        row.get_by_role('button', name='Προβολή PDF').click()
        viewer = page.locator('.panel[data-pdf-ready]').last
        expect(viewer).to_have_attribute('data-pdf-ready', '1:100')
        return viewer

    try:
        page.goto(server.origin + '/#' + server.secret + ':el')
        expect(page.locator('#state')).to_have_text('Φορτώθηκε η τοπική cache')
        wait_js(page, '() => settingsLoaded === true && orgLoaded === true')
        viewer = open_pdf()
        notes = viewer.locator('.ann-notes')
        expect(notes.locator('.ann-head strong')).to_have_text('Σχόλια (0)')
        notes.locator('[data-ann-input]').fill('Η άσκηση 1 θέλει ολοκλήρωση κατά παράγοντες.')
        notes.locator('[data-ann-add]').click()
        expect(notes.locator('.ann-item')).to_have_count(1)
        # A comment pinned to a point: 📍, then a click on the page image.
        notes.locator('[data-ann-point]').click()
        image = viewer.locator('.ann-stage img')
        box = image.bounding_box()
        page.mouse.click(box['x'] + box['width'] * 0.5, box['y'] + box['height'] * 0.25)
        expect(notes.locator('.ann-hint')).to_have_text('Σημείο: 50%, 25%')
        notes.locator('[data-ann-input]').fill('Εδώ λείπει μονάδα μέτρησης.')
        notes.locator('[data-ann-input]').press('Control+Enter')
        expect(notes.locator('.ann-item')).to_have_count(2)
        pin = viewer.locator('.ann-pin[data-ann-pin]')
        expect(pin).to_have_count(1)
        expect(pin).to_have_text('1')
        pb, ib = pin.bounding_box(), image.bounding_box()
        tip_x, tip_y = pb['x'] + pb['width'] / 2 - ib['x'], pb['y'] + pb['height'] - ib['y']
        require(abs(tip_x / ib['width'] - 0.5) < 0.02 and abs(tip_y / ib['height'] - 0.25) < 0.02, 'pin at the clicked point: %r' % ((tip_x / ib['width'], tip_y / ib['height']),))
        expect(notes.locator('.ann-item').first).to_contain_text('📍1')  # pinned comments first
        # Edit, delete with Undo.
        item = notes.locator('.ann-item', has_text='ολοκλήρωση')
        item.get_by_role('button', name='✎').click()
        notes.locator('[data-ann-edit]').fill('Η άσκηση 1: ολοκλήρωση κατά παράγοντες (δύο φορές).')
        notes.get_by_role('button', name='Αποθήκευση').click()
        expect(notes.locator('.ann-item', has_text='δύο φορές')).to_have_count(1)
        notes.locator('.ann-item', has_text='δύο φορές').get_by_role('button', name='Διαγραφή του σχολίου').click()
        expect(notes.locator('.ann-item')).to_have_count(1)
        page.locator('#org-toast').get_by_role('button', name='Αναίρεση').click()
        expect(notes.locator('.ann-item')).to_have_count(2)
        notes.locator('[data-ann-mode]').click()
        expect(notes.locator('[data-ann-mode]')).to_have_text('Όλες οι σελίδες')
        # The file row shows the count; the Organize view lists the PDF; the course folder copy.
        wait_js(page, "() => annSummaries.size === 1 && [...annSummaries.values()][0].count === 2")
        page.locator('.dock-tab', has_text='DesMou Synthetic PDF').first.click()
        expect(page.locator('.org-files').last.locator('.org-file', has_text='alpha.pdf').locator('.org-comments')).to_have_text('💬 2')
        page.locator('#organize').click()
        expect(page.locator('.panel').filter(has=page.locator('#org-proposal')).locator('.org-change', has_text='alpha.pdf')).to_contain_text('2 σχόλια · σελίδες 1')
        report = page.evaluate("() => api('/api/course-folders/build', {course: null})")
        copy = Path(root) / 'Μαθήματα' / '1ο εξάμηνο' / 'DesMou Synthetic PDF' / 'Σχόλια' / 'alpha.md'
        text = copy.read_text(encoding='utf-8')
        require('## Σελίδα 1' in text and '- Εδώ λείπει μονάδα μέτρησης. (σημείο 50%, 25%)' in text and 'δύο φορές' in text, 'folder copy: %r' % text[:300])
        out['folder_written'] = report['written']
        # A new page load: the comments are still there (private store).
        page.goto(server.origin + '/#' + server.secret + ':el')
        wait_js(page, '() => settingsLoaded === true && orgLoaded === true && !!data?.snapshot')
        tab = page.locator('.dock-tab', has_text='alpha.pdf')
        if tab.count():
            tab.first.click()
            viewer = page.locator('.panel[data-pdf-ready]').last
            expect(viewer).to_have_attribute('data-pdf-ready', '1:100')
        else:
            viewer = open_pdf()
        expect(viewer.locator('.ann-head strong')).to_have_text('Σχόλια (2)')
        expect(viewer.locator('.ann-pin[data-ann-pin]')).to_have_count(1)
        require(not errors, 'page errors %r' % errors[:3])
        require(not foreign, 'non-local requests %r' % foreign[:3])
        out['comments'] = 2
        return out
    finally:
        context.close()


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    with tempfile.TemporaryDirectory(prefix='desmou-annotations-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        refs = seed(root)
        browser = playwright.chromium.launch(headless=True)
        try:
            with running_server(root) as server:
                result = run(browser, server, root, refs)
        finally:
            browser.close()
    print(json.dumps({'annotations_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'controlled offline', **result}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
