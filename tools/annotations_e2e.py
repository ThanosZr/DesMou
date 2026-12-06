"""Developer-only Chromium acceptance of the comments on PDF pages (T007 slice 5, D127) and on
images (T007 slice 7, D133), headless, fully offline, on the synthetic seeded snapshot
(synthetic PDFs, the real local PDF renderer, one synthetic scanned-exam PNG). Checks: the
comments panel beside a rendered page; a comment on the page; a comment pinned to a point (a
numbered pin over the page at that place); "All pages"; editing; deleting with Undo; the comment
count on the course page's file row; the Organize overview; the copy in the course folder
(Σχόλια/<file>.md); for the image: no pages, a pin at the clicked point, the pin following a
rotation (and placed while rotated), the count, the overview, the folder copy, the Navigator
search opening a closed image view with the comment marked, the image view in a separate
window; the comments after a new page
load; no page errors, no foreign requests.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import struct
import tempfile
import zlib
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import course_tab, require, running_server
from tools.e2e_wait import wait_js  # D130: no eval in the page (strict CSP)
from tools.navigator_e2e import ask

SCAN = '1o_Εξάμηνο/DesMou_Synthetic_PDF/2004/ΚΑΝ/scan_2004.png'


def png(width=400, height=300):
    """A synthetic grey 'scan' with darker text-like bands (no upstream bytes)."""
    rows = b''.join(b'\x00' + bytes((90 if (y // 12) % 3 == 0 and 40 <= x < width - 40 else 235) for x in range(width) for _ in range(3)) for y in range(height))
    chunk = lambda kind, data: struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xffffffff)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(rows, 6)) + chunk(b'IEND', b'')


def seed_image(root):
    """Add the synthetic scan to the seeded snapshot (published like tools.pdf_e2e.seed_pdf)."""
    from desmou.sync import PublicCache, git_hash
    class Context:
        def checkpoint(self): pass
        def commit(self, action): action()
    cache = PublicCache(root); old, manifest = cache.head(); ctx = Context()
    data = png()
    manifest['mplas']['entries'].append({'path': SCAN.rsplit('/', 1)[0], 'type': 'tree', 'mode': '040000', 'sha': 'a' * 40, 'size': None})
    manifest['mplas']['entries'].append({'path': SCAN, 'type': 'blob', 'mode': '100644', 'sha': git_hash(data), 'size': len(data)})
    cache.put(git_hash(data), data, ctx)
    return {'snapshot': cache.publish(old, manifest, ctx), 'path': SCAN, 'blob': git_hash(data)}


def tip(page, pin, image):
    """The pin's tip (bottom centre) as fractions of the shown image box."""
    pb, ib = pin.bounding_box(), image.bounding_box()
    return ((pb['x'] + pb['width'] / 2 - ib['x']) / ib['width'], (pb['y'] + pb['height'] - ib['y']) / ib['height'])


def near(a, b, what):
    require(abs(a[0] - b[0]) < 0.02 and abs(a[1] - b[1]) < 0.02, '%s: %r, expected %r' % (what, a, b))


def image_comments(page, root, out):
    """D133: comments on a scanned exam image of the course."""
    from playwright.sync_api import expect
    page.locator('.dock-tab', has_text='DesMou Synthetic PDF').first.click()
    course_tab(page, 'files')
    page.locator('.org-files').last.locator('.org-file', has_text='scan_2004.png').locator('[data-viewer-open]').click()
    viewer = page.locator('.panel[data-file-ready=image]').last
    expect(viewer).to_have_attribute('data-file-ready', 'image')
    notes = viewer.locator('.ann-notes')
    expect(notes.locator('.ann-head strong')).to_have_text('Σχόλια (0)')
    expect(notes.locator('[data-ann-mode]')).to_have_count(0)  # one page: no page filter
    expect(notes.locator('.ann-empty')).to_have_text('Κανένα σχόλιο στην εικόνα ακόμη.')
    expect(notes.locator('[data-ann-add]')).to_have_text('Προσθήκη στην εικόνα')
    notes.locator('[data-ann-input]').fill('Ο πίνακας μετάβασης Markov είναι δυσανάγνωστος στο σκανάρισμα.')
    notes.locator('[data-ann-add]').click()
    expect(notes.locator('.ann-item')).to_have_count(1)
    expect(notes.locator('.ann-item .ann-page')).to_have_count(0)
    image = viewer.locator('.ann-stage img')
    # A pinned comment at (25%, 75%) of the image.
    notes.locator('[data-ann-point]').click()
    expect(notes.locator('.ann-hint')).to_have_text('Κάνε κλικ στην εικόνα εκεί που ανήκει το σχόλιο.')
    box = image.bounding_box()
    page.mouse.click(box['x'] + box['width'] * 0.25, box['y'] + box['height'] * 0.75)
    expect(notes.locator('.ann-hint')).to_have_text('Σημείο: 25%, 75%')
    notes.locator('[data-ann-input]').fill('Θέμα 2: λείπει η αρχική κατάσταση.')
    notes.locator('[data-ann-input]').press('Control+Enter')
    expect(notes.locator('.ann-item')).to_have_count(2)
    pins = viewer.locator('.ann-pin[data-ann-pin]')
    expect(pins).to_have_count(1)
    near(tip(page, pins.first, image), (0.25, 0.75), 'pin at the clicked point')
    # Turned 90° clockwise: the pin follows its place on the image; its label stays upright.
    viewer.locator('[data-fv=rotate]').click()
    expect(viewer).to_have_attribute('data-file-rotate', '90')
    page.wait_for_timeout(400)  # the .15 s turn
    near(tip(page, pins.first, image), (0.25, 0.25), 'pin after a 90° turn')
    matrix = page.evaluate("() => getComputedStyle(document.querySelector('.fv-stage .ann-pin[data-ann-pin]')).transform")
    out['image_pin_transform'] = matrix
    require(matrix.startswith('matrix(') and [round(float(v)) for v in matrix[7:-1].split(',')[:4]] == [0, -1, 1, 0], 'pin label turned back: %r' % matrix)
    # A point chosen while the image is turned is kept in the image's own frame.
    notes.locator('[data-ann-point]').click()
    box = image.bounding_box()
    page.mouse.click(box['x'] + box['width'] * 0.8, box['y'] + box['height'] * 0.1)
    expect(notes.locator('.ann-hint')).to_have_text('Σημείο: 10%, 20%')
    notes.locator('[data-ann-input]').fill('Εδώ η πιθανότητα μετάβασης 0,3.')
    notes.locator('[data-ann-add]').click()
    expect(notes.locator('.ann-item')).to_have_count(3)
    expect(pins).to_have_count(2)
    for _ in range(3):
        viewer.locator('[data-fv=rotate]').click()
    expect(viewer).to_have_attribute('data-file-rotate', '0')
    page.wait_for_timeout(400)
    near(tip(page, viewer.locator('.ann-pin[data-ann-pin]', has_text='1'), image), (0.1, 0.2), 'pin placed while turned, back at 0°')
    near(tip(page, viewer.locator('.ann-pin[data-ann-pin]', has_text='2'), image), (0.25, 0.75), 'first pin back at 0°')
    # The count on the file row, the Organize overview and the course folder copy.
    wait_js(page, "() => [...annSummaries.values()].some(s => s.key.startsWith('img:') && s.count === 3)")
    page.locator('.dock-tab', has_text='DesMou Synthetic PDF').first.click()
    expect(page.locator('.org-files').last.locator('.org-file', has_text='scan_2004.png').locator('.org-comments')).to_have_text('💬 3')
    page.locator('#organize').click()
    organize = page.locator('.panel').filter(has=page.locator('#org-proposal'))
    expect(organize.locator('h3', has_text='Σχόλια σε PDF και εικόνες')).to_have_text('Σχόλια σε PDF και εικόνες (2)')
    expect(organize.locator('.org-change', has_text='scan_2004.png')).to_contain_text('3 σχόλια · εικόνα')
    page.evaluate("() => api('/api/course-folders/build', {course: null})")
    copy = Path(root) / 'Μαθήματα' / '1ο εξάμηνο' / 'DesMou Synthetic PDF' / 'Σχόλια' / 'scan_2004.md'
    text = copy.read_text(encoding='utf-8')
    require('## Σελίδα' not in text and '- Εδώ η πιθανότητα μετάβασης 0,3. (σημείο 10%, 20%)' in text
            and '- Θέμα 2: λείπει η αρχική κατάσταση. (σημείο 25%, 75%)' in text and 'Markov' in text, 'image folder copy: %r' % text[:400])
    # Found by the Navigator; "Άνοιγμα" opens the closed image view with the comment marked.
    wait_js(page, '() => { const t = dockTabs().find(v => v.kind === "document"); if (t) dockClose(dockGroupOf(t.id), t); return !dockTabs().some(v => v.kind === "document"); }')
    page.locator('#navigator').click()
    answer = ask(page, 'ψάξε markov στα σχόλιά μου')
    expect(answer).to_have_attribute('data-intent', 'search')
    item = answer.locator('.navigator-item').first
    expect(item).to_contain_text('scan_2004.png')
    expect(item).to_contain_text('σχόλιο σε εικόνα · DesMou Synthetic PDF')
    item.get_by_role('button', name='Άνοιγμα', exact=True).click()
    viewer = page.locator('.panel[data-file-ready=image]').last
    expect(viewer).to_have_attribute('data-file-ready', 'image')
    expect(viewer.locator('.ann-item.ann-found')).to_contain_text('Markov')
    expect(viewer.locator('.ann-pin[data-ann-pin]')).to_have_count(2)
    # The same view in a separate window (D064): comments, pins and a new comment there.
    with page.expect_popup() as popup:
        viewer.locator('[data-fv=window]').click()
    aux = popup.value
    moved = aux.locator('.panel[data-file-kind=image]')
    expect(moved.locator('.ann-head strong')).to_have_text('Σχόλια (3)')
    expect(moved.locator('.ann-pin[data-ann-pin]')).to_have_count(2)
    moved.locator('[data-ann-input]').fill('Από το ξεχωριστό παράθυρο.')
    moved.locator('[data-ann-add]').click()
    expect(moved.locator('.ann-item')).to_have_count(4)
    out['image_window'] = aux.evaluate('location.pathname')
    aux.close()
    out['image_comments'] = 4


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
        course_tab(page, 'files')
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
        image_comments(page, root, out)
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
        refs.append(seed_image(root))  # D133
        browser = launch_engine(playwright)
        try:
            with running_server(root) as server:
                result = run(browser, server, root, refs)
        finally:
            browser.close()
    print(json.dumps({'annotations_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'controlled offline', **result}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
