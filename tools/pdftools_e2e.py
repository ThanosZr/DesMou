"""Developer-only Chromium acceptance of the editor's abilities in the PDF preview and of the
renderer install from inside DesMou (USER D230, D231), offline, on the synthetic seeded snapshot
plus a synthetic three-page text PDF (Helvetica, no upstream bytes), with the real local renderer.

Checks: the toolbar; Ctrl+F finds a word with its accents ignored on the shown page and a word on a
later page (the view goes there, the match is marked); the text layer selects the page's text and
"Copy page" copies it; pen, highlighter and a text box saved privately and shown again after a
reload; the eraser and Undo; "New solution beside" makes a Markdown solution of the course with this
PDF as its statement, beside the PDF; with the renderer missing (simulated on the server): the
message, "Install the PDF renderer" (pip replaced by a fake) and "Open in Chromium's viewer" (the
PDF served once to a window of its own as application/pdf); after the install the page renders.
No page errors, no foreign requests.
"""
from tools.e2e_engine import clipboard_permissions, launch as launch_engine  # USER D257: chromium, firefox or webkit
import io
import json
import os
import re
from pathlib import Path
import tempfile
from urllib.parse import urlsplit

from tools.browser_e2e import require, running_server, course_tab
from tools.e2e_wait import wait_js

FOLDER = '1o_Εξάμηνο/DesMou_Synthetic_PDF/2026/KΑΝ'
PAGES = [[(60, 700, 20, 'Th\xe9venin equivalent'), (60, 660, 14, 'Source and series resistance')],
         [(60, 700, 20, 'Norton equivalent')],
         [(60, 700, 20, 'Kirchhoff current law'), (60, 400, 14, 'Sum of currents is zero')]]


def text_pdf(pages, salt=b''):
    """A synthetic PDF: one Helvetica line list [(x, y, size, text)] per page."""
    objs = [b'<< /Type /Catalog /Pages 2 0 R >>', None, b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>']
    kids = []
    for lines in pages:
        stream = b''.join(b'BT /F1 %d Tf %d %d Td (%s) Tj ET\n' % (s, x, y, t.encode('cp1252')) for x, y, s, t in lines) + salt
        objs.append(b'<< /Length %d >>\nstream\n' % len(stream) + stream + b'\nendstream')
        objs.append(b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 800] /Contents %d 0 R /Resources << /Font << /F1 3 0 R >> >> >>' % (len(objs)))
        kids.append(len(objs))
    objs[1] = b'<< /Type /Pages /Kids [%s] /Count %d >>' % (b' '.join(b'%d 0 R' % k for k in kids), len(kids))
    out = io.BytesIO()
    out.write(b'%PDF-1.4\n')
    offsets = []
    for i, o in enumerate(objs, 1):
        offsets.append(out.tell())
        out.write(b'%d 0 obj\n' % i + o + b'\nendobj\n')
    xref = out.tell()
    out.write(b'xref\n0 %d\n0000000000 65535 f \n' % (len(objs) + 1))
    for o in offsets:
        out.write(b'%010d 00000 n \n' % o)
    out.write(b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objs) + 1, xref))
    return out.getvalue()


def seed_text(root):
    """Add notes.pdf and later.pdf to the seeded snapshot (published like tools.pdf_e2e.seed_pdf)."""
    from desmou.sync import PublicCache, git_hash
    class Context:
        def checkpoint(self): pass
        def commit(self, action): action()
    cache = PublicCache(root)
    old, manifest = cache.head()
    ctx = Context()
    for name, data in (('notes.pdf', text_pdf(PAGES)), ('later.pdf', text_pdf(PAGES[:1], b'% later\n'))):
        manifest['mplas']['entries'].append({'path': FOLDER + '/' + name, 'type': 'blob', 'mode': '100644', 'sha': git_hash(data), 'size': len(data)})
        cache.put(git_hash(data), data, ctx)
    cache.publish(old, manifest, ctx)


def run(browser, server, root, headed=False):
    from playwright.sync_api import expect
    from unittest.mock import patch
    context = browser.new_context(viewport={'width': 1500, 'height': 1000}, service_workers='block')
    if clipboard_permissions():  # USER D257: Chromium only in the test library
        context.grant_permissions(clipboard_permissions(), origin=server.origin)
    page = context.new_page()
    page.set_default_timeout(20000)
    errors, foreign, served = [], [], []
    origin = urlsplit(server.origin)
    context.on('request', lambda r: foreign.append(r.url[:40]) if not r.url.startswith(('blob:', 'about:', 'data:', 'chrome-extension:', 'chrome:', 'chrome-untrusted:')) and (urlsplit(r.url).scheme, urlsplit(r.url).netloc) != (origin.scheme, origin.netloc) else None)
    context.on('response', lambda r: served.append((r.status, r.headers.get('content-type'))) if '/pdf-external/' in r.url else None)
    page.on('pageerror', lambda e: errors.append(str(e)))
    out = {}

    def open_pdf(name):
        page.locator('#query').fill('synthetic pdf')
        page.locator('#courses button[data-cm-course]').first.click()
        course_tab(page, 'files')  # D346: the course page's files are on their own tab
        page.locator('.org-files').last.locator('.org-file', has_text=name).get_by_role('button', name='Προβολή PDF').click()
        return page.locator('.panel', has=page.locator('h2', has_text=name)).last

    def stable(locator):
        """The box once it stops moving (a scroll or a layout change may still be going on)."""
        last = None
        for _ in range(40):
            box = locator.bounding_box()
            if box == last:
                return box
            last = box
            page.wait_for_timeout(50)
        return last

    def ink(key):
        return page.evaluate("k => api('/api/ink/read', {key: k}).then(r => r.value ? r.value.items : [])", key)

    try:
        page.goto(server.origin + '/#' + server.secret + ':el')
        expect(page.locator('#state')).to_have_text('Φορτώθηκε η τοπική cache')
        wait_js(page, '() => settingsLoaded === true && orgLoaded === true')
        viewer = open_pdf('notes.pdf')
        expect(viewer).to_have_attribute('data-pdf-ready', '1:100')
        bar = viewer.locator('.pt-bar')
        for key in ('find', 'select', 'highlight', 'pen', 'text', 'erase', 'undo', 'copyPage', 'solution'):
            expect(bar.locator(f'[data-pt="{key}"]')).to_be_visible()
        # Find: accents ignored on this page, then a word of page 3.
        viewer.locator('.pdf-viewport').focus()
        page.keyboard.press('Control+f')
        query = viewer.locator('[data-pt=query]')
        expect(query).to_be_focused()
        query.fill('thevenin')
        info = viewer.locator('[data-pt=info]')
        expect(info).to_have_text('1/1 στη σελίδα 1')
        expect(viewer.locator('.pt-hit.pt-current')).to_have_count(1)
        query.fill('kirchhoff')
        expect(viewer).to_have_attribute('data-pdf-ready', '3:100')
        expect(info).to_have_text('1/1 στη σελίδα 3')
        hit, image = viewer.locator('.pt-hit.pt-current').bounding_box(), viewer.locator('.ann-stage img').bounding_box()
        require(abs((hit['x'] - image['x']) / image['width'] - 0.1) < 0.03 and (hit['y'] - image['y']) / image['height'] < 0.15, 'the match is marked where the word is: %r' % hit)
        query.press('Shift+Enter')
        expect(info).to_have_text('1/1 στη σελίδα 3')  # the only match: it stays
        query.press('Escape')
        expect(viewer.locator('.pt-find')).to_be_hidden()
        # Select with the mouse and copy; "Copy page".
        line = viewer.locator('.pt-text span', has_text='Sum of currents')
        line.evaluate("e => e.scrollIntoView({block: 'center'})")  # not near an edge: a drag there scrolls the view
        box = stable(line)
        page.mouse.move(box['x'] + 2, box['y'] + box['height'] / 2)
        page.mouse.down()
        page.mouse.move(box['x'] + box['width'] - 2, box['y'] + box['height'] / 2, steps=8)
        page.mouse.up()
        selected = page.evaluate('() => String(getSelection())')
        require('currents' in selected, 'the text layer selects the page text: %r' % selected)
        bar.locator('[data-pt=copyPage]').click()
        expect(viewer.locator('.pdf-status')).to_have_text('Το κείμενο της σελίδας αντιγράφηκε.')
        if clipboard_permissions():  # USER D257: read back only where the test library may
            copied = page.evaluate('() => navigator.clipboard.readText()')
            require(copied == 'Kirchhoff current law\nSum of currents is zero', 'copied page text: %r' % copied)
            out['copied_chars'] = len(copied)
        # Drawings: pen, highlighter, a text box; saved privately.
        key = page.evaluate("() => annKey(dockTabs().find(t => t.kind === 'document' && String(t.ref.path).endsWith('notes.pdf')).ref)")
        img = viewer.locator('.ann-stage img')

        def centred():
            img.evaluate("i => i.scrollIntoView({block: 'center', inline: 'nearest'})")
            return stable(img)

        def at(box, fx, fy):
            x, y = box['x'] + box['width'] * fx, box['y'] + box['height'] * fy
            inside = page.evaluate("([x, y]) => !!document.elementFromPoint(x, y)?.closest('.ann-stage')", [x, y])
            require(inside, 'the point (%.2f, %.2f) is on the page' % (fx, fy))
            return x, y

        def stroke(mode, y):
            bar.locator(f'[data-pt-mode={mode}]').click()
            image = centred()
            at(image, 0.1, y)
            at(image, 0.5, y)
            page.mouse.move(image['x'] + image['width'] * 0.1, image['y'] + image['height'] * y)
            page.mouse.down()
            for k in range(1, 9):
                page.mouse.move(image['x'] + image['width'] * (0.1 + 0.05 * k), image['y'] + image['height'] * (y + 0.01 * (k % 2)))
            page.mouse.up()
        stroke('pen', 0.5)
        wait_js(page, "k => api('/api/ink/read', {key: k}).then(r => r.value?.items?.length === 1)", key)
        stroke('highlight', 0.56)
        wait_js(page, "k => api('/api/ink/read', {key: k}).then(r => r.value?.items?.length === 2)", key)
        bar.locator('[data-pt-mode=text]').click()
        page.mouse.click(*at(centred(), 0.6, 0.62))
        note = viewer.locator('textarea[data-pt=note]')
        expect(note).to_be_focused()
        note.fill('Λάθος πρόσημο εδώ')
        note.press('Enter')
        wait_js(page, "k => api('/api/ink/read', {key: k}).then(r => r.value?.items?.length === 3)", key)
        items = ink(key)
        require([i['kind'] for i in items] == ['pen', 'highlight', 'text'] and all(i['page'] == 3 for i in items), 'drawings: %r' % [(i['kind'], i['page']) for i in items])
        require(items[2]['text'] == 'Λάθος πρόσημο εδώ' and abs(items[2]['points'][0] - 6000) < 60, 'text box: %r' % items[2])
        expect(viewer.locator('.pt-stroke')).to_have_count(2)
        expect(viewer.locator('.pt-note')).to_have_text('Λάθος πρόσημο εδώ')
        viewer.locator('.pdf-viewport').evaluate('v => { v.scrollTop = 0; }')
        viewer.screenshot(path=str(Path(tempfile.gettempdir()) / 'desmou-pdftools-view.png'))
        # Eraser on the pen stroke, then Undo.
        bar.locator('[data-pt-mode=erase]').click()
        image = centred()
        page.mouse.click(image['x'] + image['width'] * 0.3, image['y'] + image['height'] * 0.5 + 3)  # 3 px beside the pen line
        wait_js(page, "k => api('/api/ink/read', {key: k}).then(r => r.value?.items?.length === 2)", key)
        bar.locator('[data-pt=undo]').click()
        wait_js(page, "k => api('/api/ink/read', {key: k}).then(r => r.value?.items?.length === 3)", key)
        out['drawings'] = len(ink(key))
        # Another page has none of them; back on page 3 after a reload they are there.
        viewer.locator('[data-pdf=prev]').click()
        expect(viewer).to_have_attribute('data-pdf-ready', '2:100')
        expect(viewer.locator('.pt-stroke')).to_have_count(0)
        viewer.locator('[data-pdf=next]').click()
        expect(viewer).to_have_attribute('data-pdf-ready', '3:100')
        page.wait_for_timeout(600)  # the layout's debounced save
        page.goto('about:blank')  # a real new page load (the same URL with a fragment would not reload)
        page.goto(server.origin + '/#' + server.secret + ':el')
        wait_js(page, '() => settingsLoaded === true && orgLoaded === true && !!data?.snapshot')
        tab = page.locator('.dock-tab', has_text='notes.pdf')
        viewer = page.locator('.panel', has=page.locator('h2', has_text='notes.pdf')).last if tab.count() else open_pdf('notes.pdf')
        if tab.count():
            tab.first.click()
            # Restored by the layout on the page it was left on, drawn while hidden: shown now.
            expect(viewer).to_have_attribute('data-pdf-ready', '3:100')
            expect(viewer.locator('.pt-stroke')).to_have_count(2)
            expect(viewer.locator('.pt-text span')).to_have_count(2)
        viewer.locator('[data-pdf=page]').fill('3')
        viewer.locator('[data-pdf=page]').press('Enter')
        expect(viewer).to_have_attribute('data-pdf-ready', '3:100')
        expect(viewer.locator('.pt-stroke')).to_have_count(2)
        expect(viewer.locator('.pt-note')).to_have_count(1)
        # A new solution beside the PDF, with the PDF as its statement.
        viewer.locator('.pt-bar [data-pt=solution]').click()
        wait_js(page, """() => { const e = dockTabs().find(t => t.kind === 'editor'), p = dockTabs().find(t => t.kind === 'document' && String(t.ref.path).endsWith('notes.pdf'));
            return e && p && dockGroupOf(e.id)?.id !== dockGroupOf(p.id)?.id; }""")
        sides = page.evaluate("""() => { const e = dockTabs().find(t => t.kind === 'editor'), p = dockTabs().find(t => t.kind === 'document' && String(t.ref.path).endsWith('notes.pdf'));
            return [dockGroupOf(e.id)?.id, dockGroupOf(p.id)?.id, e.ref]; }""")
        require(sides[0] != sides[1] and sides[0] in ('left', 'right'), 'editor beside the PDF: %r' % sides)
        wait_js(page, "id => (docsList?.documents || []).some(d => d.id === id && d.statement && String(d.statement.path).endsWith('notes.pdf') && d.format === 'markdown' && d.course_id)", sides[2])
        out['solution_beside'] = sides[:2]
        # Image → LaTeX (USER D240) with the MOCK model: a box around the formula, the LaTeX to check,
        # into the open solution at its caret.
        viewer = page.locator('.panel', has=page.locator('h2', has_text='notes.pdf')).last
        viewer.locator('.pt-bar [data-pt-mode=ocr]').click()
        expect(viewer.locator('[data-pt=ocrPanel]')).to_contain_text('Σύρε ένα πλαίσιο γύρω από τον τύπο')
        image = stable(viewer.locator('.ann-stage img'))
        page.mouse.move(*at(image, 0.08, 0.10))
        page.mouse.down()
        page.mouse.move(*at(image, 0.6, 0.16), steps=6)
        page.mouse.up()
        latex = viewer.locator('[data-pt=latex]')
        expect(latex).to_have_value(re.compile(r'^\\frac\{a\}\{b\} \+ [0-9]$'))
        viewer.locator('[data-pt=ocrInsert]').click()
        expect(viewer.locator('.pdf-status')).to_have_text('Μπήκε στην ανοιχτή λύση.')
        source = page.locator('.docs-editor-panel .docs-source').last.input_value()
        require('$$\n\\frac{a}{b} + ' in source, 'formula in the solution: %r' % source[-120:])
        out['ocr'] = 'MOCK model: box, LaTeX, into the solution'
        # The renderer missing (simulated on the server); install with pip replaced; Chromium's viewer.
        from desmou.api import pdf_http, pdf_runtime, server as server_module
        state = {'installed': False}
        real_render = pdf_http.render

        def render(*args, **kwargs):
            if not state['installed']:
                raise OSError('renderer missing (simulated)')
            return real_render(*args, **kwargs)

        def missing():
            return None if state['installed'] else 'runtime'

        def install(checkpoint=lambda progress=None: None, **kwargs):
            checkpoint(50)
            state['installed'] = True
            return 'simulated'
        with patch.object(pdf_http, 'render', side_effect=render), patch.object(pdf_http, 'renderer_missing', side_effect=missing), \
                patch.object(server_module, 'renderer_missing', side_effect=missing), patch.object(pdf_runtime, 'install', side_effect=install):
            later = open_pdf('later.pdf')
            status = later.locator('.pdf-status')
            expect(status).to_contain_text('Το πακέτο του renderer PDF δεν είναι εγκατεστημένο για την Python που τρέχει το DesMou')
            expect(later).to_have_attribute('data-pdf-error', 'renderer:runtime')
            external, installer = later.locator('[data-pdf=external]'), later.locator('[data-pdf=install]')
            expect(external).to_be_visible()
            expect(installer).to_be_visible()
            with context.expect_page() as opened:
                external.click()
            window = opened.value
            wait_js(page, '() => true')
            page.wait_for_timeout(1500)
            require(window.url.startswith(server.origin + '/pdf-external/') or any(s == (200, 'application/pdf') for s in served), 'Chromium window: %r %r' % (window.url, served))
            require((200, 'application/pdf') in served, 'the PDF was served to the window: %r' % served)
            if headed:
                # A real Chrome: its own PDF viewer (an extension frame) shows the PDF.
                for _ in range(100):
                    if any(f.url.startswith('chrome-extension://mhjfbmdgcfjbbpaeojofohoefgiehjai/') for f in window.frames):
                        break
                    window.wait_for_timeout(100)
                else:
                    raise AssertionError('Chrome PDF viewer frame not found: %r' % [f.url[:60] for f in window.frames])
                window.screenshot(path=str(Path(tempfile.gettempdir()) / 'desmou-pdftools-chromium-viewer.png'))
                out['chromium_viewer'] = 'Chrome PDF viewer frame'
            out['chromium_window'] = 'served once as application/pdf'
            window.close()
            installer.click()
            expect(later).to_have_attribute('data-pdf-ready', '1:100')
        require(state['installed'], 'the install job ran')
        require(not errors, 'page errors %r' % errors[:3])
        require(not foreign, 'non-local requests %r' % foreign[:3])
        return out
    finally:
        context.close()


def main(argv=None):
    import argparse
    from playwright.sync_api import sync_playwright
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--chrome', help='a real Chrome, headed (e.g. under xvfb-run), to see its PDF viewer')
    args = parser.parse_args(argv)
    from tools.synthetic_cache import offline_public_sources, seed
    os.environ['DESMOU_OCR_FAKE_MODEL'] = '1'  # USER D240: the MOCK image → LaTeX model (no weights)
    with tempfile.TemporaryDirectory(prefix='desmou-pdftools-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        seed_text(root)
        browser = playwright.chromium.launch(executable_path=args.chrome, headless=False) if args.chrome else launch_engine(playwright)
        try:
            with running_server(root) as server:
                server.inbox.revealer = lambda folder: None
                result = run(browser, server, root, headed=bool(args.chrome))
        finally:
            browser.close()
    print(json.dumps({'pdftools_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'controlled offline', **result}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
