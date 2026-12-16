"""Developer-only Chromium check of T007 slice 3 (USER D111(a), D114, D115): editor tools.

Headless, synthetic seeded catalogue, the pinned KaTeX installed into the temporary data
root (copied from --assets, else installed once from the pinned registries), real TeX when
installed. The page itself makes no foreign request.

Path (Markdown solution): the equation builder finds a block in greeklish, previews it with
KaTeX, inserts it on its own line and replaces it again (one undo step each); the formula at
the cursor opens in the builder and is replaced with its own delimiters; the table at the
cursor opens in the table builder with its alignments, grows by a column and by a row pasted
from a spreadsheet and is replaced; the cover (plain by default, then the team style) is shown
live in the preview, saved in the private record, and printed as a separate first page.
LaTeX solution: a numbered equation and a tabular are inserted, the cover is written into
main.tex as a titlepage, the document compiles (2 pages) and the cover is removed again, byte
for byte. The table builder works in a separate window too; the Navigator explains the tools
and opens one on "Do it"; Greek labels; no page errors.
"""
from tools.e2e_engine import UNDO_SAID, chromium, launch as launch_engine, script_paste_carries, undo, undo_method  # USER D257: chromium, firefox or webkit
import argparse
import json
import re
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import require, running_server, tool

MD = ('# Κυκλώματα — Θέμα 1\n\nΑπό τον νόμο του Ohm $I = V/R$ έχουμε:\n\n$$\nP = V I\n$$\n\n'
      '| Μέγεθος | Τιμή |\n| --- | ---: |\n| Τάση | 100 V |\n\nΤέλος.\n\n'
      + '\n\n'.join('Παράγραφος %d: ' % k + 'κείμενο της λύσης με αρκετές λέξεις. ' * 12 for k in range(1, 41)) + '\n\nΤΕΛΟΣ ΛΥΣΗΣ\n')


def seed_documents(server):
    catalogue = server.search.catalogue_read()
    course = catalogue['courses'][0]
    base = {'template': 'solution', 'year': '', 'period': '', 'exam_label': '', 'problem': '', 'lang': 'el',
            'course_id': course['id'], 'course_title': course['title']}
    md = server.documents.create({**base, 'title': 'Λύση Markdown', 'format': 'markdown'})
    read = server.documents.read({'id': md['id'], 'path': 'main.md'})
    server.documents.write({'id': md['id'], 'path': 'main.md', 'content': MD, 'base': read['sha256']})
    tex = server.documents.create({**base, 'title': 'Λύση LaTeX', 'format': 'latex'})
    return course, md, tex


def source(page, ed):
    return ed.locator('.docs-source').input_value()


def caret(ed, pos, end=None):
    ed.locator('.docs-source').evaluate('(ta, [a, b]) => { ta.focus(); ta.setSelectionRange(a, b); ta.dispatchEvent(new Event("select")); }', [pos, pos if end is None else end])


def saved(server, doc, path):
    return server.documents.read({'id': doc['id'], 'path': path})['content']


def wait_saved(page, ed):
    from playwright.sync_api import expect
    expect(ed.locator('.docs-status')).to_have_attribute('data-state', 'saved')


def close(ed, kind):
    from playwright.sync_api import expect
    ed.locator('[data-dt-open="%s"]' % kind).click()
    expect(ed.locator('.dt-panel')).to_have_count(0)


def pdf_pages(data):
    """The text of each page of a PDF: pypdfium2 (installed by the browser workflow), else
    poppler's pdftotext; None when neither is available."""
    try:
        import pypdfium2
        pdf = pypdfium2.PdfDocument(data)
        try:
            return [pdf[k].get_textpage().get_text_range() for k in range(len(pdf))]
        finally:
            pdf.close()
    except ImportError:
        pass
    if not shutil.which('pdfinfo') or not shutil.which('pdftotext'):
        return None
    with tempfile.NamedTemporaryFile(suffix='.pdf') as f:
        f.write(data)
        f.flush()
        info = subprocess.run(['pdfinfo', f.name], capture_output=True, text=True, check=True).stdout
        count = int(re.search(r'Pages:\s+(\d+)', info).group(1))
        return [subprocess.run(['pdftotext', '-f', str(k), '-l', str(k), f.name, '-'], capture_output=True, text=True, check=True).stdout
                for k in range(1, count + 1)]


def run(browser, server, root):
    from playwright.sync_api import expect
    keys = undo_method(browser)  # USER D257: how this engine's test build undoes (probed on a page of its own)
    course, md, tex = seed_documents(server)
    context = browser.new_context(viewport={'width': 1600, 'height': 1000}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(15000)
    errors, foreign, out = [], [], {}
    origin = urlsplit(server.origin)

    def watch(p):
        def inspect(request):
            url = urlsplit(request.url[5:] if request.url.startswith('blob:') else request.url)
            if url.scheme not in ('data',) and (url.scheme, url.netloc) != (origin.scheme, origin.netloc):
                foreign.append(request.url)
        p.on('request', inspect)
        p.on('pageerror', lambda e: errors.append(str(e)))
    watch(page)
    context.on('page', watch)
    try:
        page.goto(server.origin + '/#' + server.secret + ':en')
        expect(page.locator('#state')).to_have_text('Local cache loaded')
        page.locator('#docs').click()
        page.locator('[data-docs-open="%s"]' % md['id']).click()
        ed = page.locator('.docs-editor-panel', has=page.locator('h2', has_text='Λύση Markdown')).first
        expect(ed.locator('.docs-source')).to_have_value(MD)

        # 1. Equation builder: a block found in greeklish, previewed, inserted, replaced.
        text = source(page, ed)
        caret(ed, len(text))
        ed.locator('[data-dt-open="eq"]').click()
        panel = ed.locator('.dt-panel[data-dt-panel="eq"]')
        expect(panel).to_be_visible()
        expect(ed.locator('[data-dt-open="eq"]')).to_have_attribute('aria-pressed', 'true')
        expect(panel.locator('[data-dt-eq-search]')).to_be_focused()
        t0 = time.perf_counter()
        panel.locator('[data-dt-eq-search]').fill('olokliroma')
        expect(panel.locator('[data-dt-block]').first).to_have_text('Definite integral')
        out['block_search_ms'] = round((time.perf_counter() - t0) * 1000)
        panel.locator('[data-dt-block]').first.click()
        expect(panel.locator('[data-dt-eq-code]')).to_have_value(r'\int_{a}^{b} f(x)\,\mathrm{d}x')
        expect(panel.locator('[data-dt-eq-preview] .katex')).to_have_count(1)
        expect(panel.locator('[data-dt-eq-preview]')).to_have_attribute('data-failed', 'false')
        panel.locator('[data-dt-eq-insert]').click()
        after = source(page, ed)
        require(text.endswith('\n') and after == text + '$$\n' + r'\int_{a}^{b} f(x)\,\mathrm{d}x' + '\n$$', 'the block went on its own lines at the cursor: %r' % after[-80:])
        expect(panel.locator('[data-dt-eq-insert]')).to_have_text('Replace in the document')
        panel.locator('[data-dt-eq-code]').fill(r'\int_{0}^{1} x\,\mathrm{d}x = \frac{1}{2}')
        panel.locator('[data-dt-eq-code]').press('Control+Enter')
        replaced = source(page, ed)
        require(replaced.count(r'\int') == 1 and replaced.endswith('$$\n' + r'\int_{0}^{1} x\,\mathrm{d}x = \frac{1}{2}' + '\n$$'), 'replaced in place: %r' % replaced[-80:])
        out['undo'] = UNDO_SAID[keys]
        if keys:
            undo(ed.locator('.docs-source'), keys)
            seen = source(page, ed)
            require(seen == after, 'one undo step gives back the inserted block (%s): %r' % (keys, seen[-90:]))
            undo(ed.locator('.docs-source'), keys, redo=True)
            seen = source(page, ed)
            require(seen == replaced, 'and redo the replacement: %r' % seen[-90:])
        # A symbol and a structure around the selection of the code.
        code = panel.locator('[data-dt-eq-code]')
        code.fill('x')
        code.evaluate('c => c.setSelectionRange(0, 1)')
        panel.locator('summary', has_text='Symbols').click()
        panel.locator('.dt-sym[title="\\\\frac{}{}"]').click()
        panel.locator('.dt-sym[title="\\\\pi"]').click()
        expect(code).to_have_value(r'\frac{x\pi }{}')
        # Invalid LaTeX: the preview says so.
        code.fill(r'\frac{a}{')
        expect(panel.locator('[data-dt-eq-preview]')).to_have_attribute('data-failed', 'true')
        expect(panel.locator('.dt-status').first).to_contain_text('Check the LaTeX')
        panel.press('Escape')
        expect(panel).to_have_count(0)
        wait_saved(page, ed)
        require(saved(server, md, 'main.md') == replaced, 'autosaved to the private file')

        # 2. The formula at the cursor, replaced with its own delimiters.
        text = source(page, ed)
        caret(ed, text.index('V/R'))
        ed.locator('[data-dt-open="eq"]').click()
        expect(panel.locator('[data-dt-eq-code]')).to_have_value('I = V/R')
        expect(panel.locator('[data-dt-eq-mode]')).to_have_value('keep')
        expect(panel.locator('[data-dt-eq-mode] option[value=keep]')).to_have_text('as it was ($…$)')
        panel.locator('[data-dt-eq-code]').fill(r'I = \frac{V}{R}')
        panel.locator('[data-dt-eq-insert]').click()
        now = source(page, ed)
        require(r'Ohm $I = \frac{V}{R}$ έχουμε' in now and 'V/R' not in now, 'inline formula replaced in place')
        ed.locator('[data-dt-open="eq"]').click()  # close
        preview = ed.locator('.docs-body .md-preview')
        expect(preview.locator('.katex')).to_have_count(3)

        # 3. The table at the cursor: alignments read, a column and a pasted row added.
        caret(ed, now.index('Τάση'))
        ed.locator('[data-dt-open="table"]').click()
        tpanel = ed.locator('.dt-panel[data-dt-panel="table"]')
        expect(tpanel).to_contain_text('Editing the table at the cursor.')
        expect(tpanel.locator('[data-dt-format]')).to_have_value('markdown')
        expect(tpanel.locator('.dt-align').nth(1)).to_have_value('r')
        expect(tpanel.locator('[data-dt-rows]')).to_have_value('2')
        tpanel.locator('[data-dt-cols]').fill('3')
        tpanel.locator('[data-dt-cols]').dispatch_event('change')
        tpanel = ed.locator('.dt-panel[data-dt-panel="table"]')
        tpanel.locator('input[data-r="0"][data-c="2"]').fill('Μονάδα')
        tpanel.locator('input[data-r="1"][data-c="0"]').press('Enter')  # Enter goes down, adding a row
        expect(tpanel.locator('input[data-r="2"][data-c="0"]')).to_be_focused()
        # USER D257: a paste made by a script carries its data in Chromium. Where the engine gives
        # such an event no data (Firefox in the CI, run 46913839829: the rows stayed 3), the same
        # rows are typed instead, and the report says which was measured.
        if script_paste_carries(page):
            tpanel.locator('input[data-r="2"][data-c="0"]').evaluate('''i => { const dt = new DataTransfer(); dt.setData('text/plain', 'Ρεύμα\\t5\\tA\\r\\nΙσχύς\\t500\\tW\\r\\n');
                i.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true})); }''')
            out['cell_paste'] = 'a pasted range (script-made paste event)'
        else:
            for r, values in ((2, ('Ρεύμα', '5', 'A')), (3, ('Ισχύς', '500', 'W'))):
                for c, v in enumerate(values):
                    tpanel.locator('input[data-r="%d"][data-c="%d"]' % (r, c)).fill(v)
                if r == 2:
                    tpanel.locator('input[data-r="2"][data-c="0"]').press('Enter')
                    expect(tpanel.locator('input[data-r="3"][data-c="0"]')).to_be_focused()
            out['cell_paste'] = 'not measurable in this engine (a script-made paste carries no data); the rows typed'
        expect(tpanel.locator('[data-dt-rows]')).to_have_value('4')
        expect(tpanel.locator('input[data-r="3"][data-c="2"]')).to_have_value('W')
        expect(tpanel.locator('[data-dt-table-preview] tbody tr')).to_have_count(3)
        tpanel.locator('[data-dt-table-insert]').click()
        now = source(page, ed)
        require(len([l for l in now.split('\n') if re.fullmatch(r'\|[ :\-|]+\|', l)]) == 1 and '| Ισχύς   |   500 | W      |' in now and 'Μονάδα' in now, 'the table was replaced: %r' % now)
        rows = preview.locator('table tbody tr')
        expect(rows).to_have_count(3)
        expect(preview.locator('table td.md-right').first).to_have_text('100 V')
        close(ed, 'table')
        # A new matrix as display math, in the preview by KaTeX.
        caret(ed, len(now))
        ed.locator('[data-dt-open="table"]').click()
        tpanel = ed.locator('.dt-panel[data-dt-panel="table"]')
        expect(tpanel).not_to_contain_text('Editing the table')
        tpanel.locator('[data-dt-format]').select_option('bmatrix')
        tpanel = ed.locator('.dt-panel[data-dt-panel="table"]')
        expect(tpanel.locator('[data-dt-table-code]')).to_have_value(re.compile(r'^\$\$\n\\begin\{bmatrix\}'))
        tpanel.locator('[data-dt-table-insert]').click()
        expect(preview.locator('.katex')).to_have_count(4)
        close(ed, 'table')

        # 4. Cover page: plain by default, live in the preview, saved privately, printed first.
        ed.locator('[data-dt-open="cover"]').click()
        cpanel = ed.locator('.dt-panel[data-dt-panel="cover"]')
        expect(cpanel.locator('[data-dt-cover-style]')).to_have_value('plain')
        expect(cpanel.locator('[data-dt-cover="title"]')).to_have_value(course['title'])
        cpanel.locator('[data-dt-cover="author"]').fill('Α. Φοιτητής')
        sheet = preview.locator('.dt-cover')
        expect(sheet).to_have_attribute('data-dt-cover', 'plain')
        expect(sheet.locator('.dt-cover-author')).to_have_text('Α. Φοιτητής')
        expect(cpanel.locator('[data-dt-cover-status]')).to_have_text('Not saved yet')
        require(server.documents.files(md['id'])['cover'] is None, 'nothing saved before the click')
        cpanel.locator('[data-dt-cover-save]').click()
        expect(cpanel.locator('[data-dt-cover-status]')).to_have_text('Cover saved.')
        stored = server.documents.files(md['id'])['cover']
        require(stored['style'] == 'plain' and stored['author'] == 'Α. Φοιτητής' and stored['title'] == course['title'], stored)
        cpanel.locator('[data-dt-cover-style]').select_option('team')
        cpanel = ed.locator('.dt-panel[data-dt-panel="cover"]')
        cpanel.locator('[data-dt-cover="reviewer_a"]').fill('Β. Ελεγκτής')
        expect(sheet).to_have_attribute('data-dt-cover', 'team')
        expect(sheet.locator('.dt-cover-brand')).to_have_text('NTUA ECE EXAM SOLUTIONS TEAM')
        expect(sheet.locator('dd').nth(1)).to_have_text('Β. Ελεγκτής')
        cpanel.locator('[data-dt-cover-save]').click()
        expect(cpanel.locator('[data-dt-cover-status]')).to_have_text('Cover saved.')
        require(server.documents.files(md['id'])['cover']['style'] == 'team', 'team style saved')
        close(ed, 'cover')
        expect(sheet).to_have_attribute('data-dt-cover', 'team')  # the saved cover stays in the preview
        # Print / PDF: the real handler, with the system print dialog replaced by a stub; the
        # page as printed is captured as a PDF (Chromium print to PDF, print media).
        page.evaluate('() => { window.__printed = 0; window.print = () => { window.__printed++; }; }')
        ed.locator('.docs-toolbar button', has_text='Print / PDF').click()
        require(page.evaluate('window.__printed') == 1, 'the print dialog was asked for once')
        expect(page.locator('#docs-print-root .dt-cover')).to_have_count(1)
        # Printing the page to a PDF is the test library's Chromium-only instrument (USER D257).
        pages = pdf_pages(page.pdf(format='A4', print_background=True)) if chromium() else None
        page.evaluate('() => dispatchEvent(new Event("afterprint"))')
        expect(page.locator('#docs-print-root')).to_have_count(0)
        out['print_pages'] = len(pages) if pages is not None else 'not read (no pypdfium2 or pdftotext)' if chromium() else 'not measurable in this engine (print to PDF is Chromium-only in the test library)'
        flat = lambda t: ' '.join(t.split())
        require(pages is None or len(pages) >= 3 and 'Β. Ελεγκτής' in pages[0] and course['title'] in pages[0] and 'Τέλος' not in pages[0], 'cover alone on page 1: %r' % (pages or [])[:1])
        require(pages is None or 'Κυκλώματα — Θέμα 1' in flat(pages[1]) and 'Ισχύς' in pages[1], 'the solution from page 2: %r' % (pages or [])[1:2])
        require(pages is None or 'ΤΕΛΟΣ ΛΥΣΗΣ' in pages[-1] and all(('Παράγραφος %d:' % k) in flat(''.join(pages)) for k in range(1, 41)), 'the whole solution is printed, not one clipped page')

        # 5. LaTeX: a numbered equation, a tabular, the cover as a titlepage; compile; remove.
        page.locator('#docs').click()
        page.locator('[data-docs-open="%s"]' % tex['id']).click()
        led = page.locator('.docs-editor-panel', has=page.locator('h2', has_text='Λύση LaTeX')).first
        original = led.locator('.docs-source').input_value()
        end = original.index('\\end{document}')
        caret(led, end)
        led.locator('[data-dt-open="eq"]').click()
        lp = led.locator('.dt-panel[data-dt-panel="eq"]')
        lp.locator('[data-dt-eq-search]').fill('συνάρτηση μεταφοράς')
        expect(lp.locator('[data-dt-block]').first).to_have_text('Transfer function')
        lp.locator('[data-dt-block]').first.click()
        expect(lp.locator('[data-dt-eq-code]')).to_have_value(re.compile(r'^H\(s\) = '))
        # The asynchronous preview sits above Insert. Exercise the settled panel.
        expect(lp.locator('[data-dt-eq-preview] .katex annotation')).to_have_text(re.compile(r'^H\(s\) = '))
        lp.locator('[data-dt-eq-mode]').select_option('numbered')
        expect(lp.locator('[data-dt-eq-mode]')).to_have_value('numbered')
        lp.locator('[data-dt-eq-insert]').click()
        expect(led.locator('.docs-source')).to_have_value(re.compile(r'\\begin\{equation\}\nH\(s\) = '))  # inserted before it is read (WebKit read it first, as for the table below)
        require('\\begin{equation}\nH(s) = ' in led.locator('.docs-source').input_value(), 'numbered equation')
        led.locator('[data-dt-open="table"]').click()
        lt = led.locator('.dt-panel[data-dt-panel="table"]')
        expect(lt.locator('[data-dt-format]')).to_have_value('tabular')
        lt.locator('.dt-stack input[type=text]').fill('Μετρήσεις & τιμές 50%')
        # The asynchronous preview expands above Insert. Check the generated
        # float and wait for the table before aiming at its moving button.
        expect(lt.locator('[data-dt-table-code]')).to_have_value(re.compile(r'\\begin\{table\}\[htbp\]'))
        expect(lt.locator('[data-dt-table-preview] table')).to_be_visible()
        lt.locator('[data-dt-table-insert]').click()
        expect(led.locator('.docs-source')).to_have_value(re.compile(r'\\begin\{table\}\[htbp\]'))  # inserted before it is read
        with_table = led.locator('.docs-source').input_value()
        require('\\begin{table}[htbp]' in with_table and '\\caption{Μετρήσεις \\& τιμές 50\\%}' in with_table and '$V$ &' in with_table, 'tabular float with caption')
        led.locator('[data-dt-open="cover"]').click()
        lc = led.locator('.dt-panel[data-dt-panel="cover"]')
        lc.locator('[data-dt-cover="author"]').fill('Α. Φοιτητής & Σία')
        expect(lc.locator('[data-dt-cover="author"]')).to_have_value('Α. Φοιτητής & Σία')
        lc.locator('[data-dt-cover-save]').click()
        expect(lc.locator('[data-dt-cover-status]')).to_contain_text('between the “desmou:cover” comments')
        expect(led.locator('.docs-source')).to_have_value(re.compile(r'% desmou:cover begin'))  # written before it is read (WebKit read it first once, D345)
        with_cover = led.locator('.docs-source').input_value()
        block = with_cover[max(0, with_cover.find('% desmou:cover begin')):][:700]  # D366: the second «titlepage written» on WebKit (Linux) did not say which of the three was missing
        require('% desmou:cover begin' in with_cover, 'titlepage written: no begin marker; the source reads %r' % with_cover[:400])
        require('\\usepackage{xcolor} % desmou:cover' in with_cover, 'titlepage written: the xcolor line is missing; the cover block reads %r' % block)
        require('Α. Φοιτητής \\& Σία' in with_cover, 'titlepage written: the author is not in the source; the cover block reads %r' % block)
        require(server.documents.files(tex['id'])['cover']['author'] == 'Α. Φοιτητής & Σία', 'LaTeX cover kept in the record')
        if server.latex.tex_state(force=True)['engines']:
            led.locator('[data-docs-compile]').click()
            expect(led.locator('[data-compile-state]')).to_have_attribute('data-compile-state', 'ok', timeout=120000)
            log = server.latex.status(tex['id'])['result']['log']
            pages_tex = re.findall(r'Output written on \S+ \((\d+) pages?', log)
            out['latex_pages'] = int(pages_tex[-1]) if pages_tex else None
            require(out['latex_pages'] == 2, 'cover + solution: %r' % pages_tex)
        else:
            out['latex_pages'] = 'not run (no TeX on this machine)'
        expect(led.locator('[data-dt-open="cover"]')).to_have_attribute('aria-pressed', 'true')  # the form stays open after saving
        led.locator('[data-dt-cover-remove]').click()
        expect(led.locator('.dt-panel')).to_have_count(0)
        require(led.locator('.docs-source').input_value() == with_table, 'removing the cover restores the text byte for byte')
        wait_saved(page, led)
        require(server.documents.files(tex['id'])['cover'] is None and saved(server, tex, 'main.tex') == with_table, 'record and file')

        # 6. The table builder in a separate window (same realm; KaTeX styles there too).
        page.locator('[data-docs-open="%s"]' % md['id']).first.click() if page.locator('[data-docs-open="%s"]' % md['id']).count() else None
        page.locator('.dock-tab', has_text='Λύση Markdown').first.click()
        group = page.evaluate('() => dockGroupOf(dockTabs().find(t => t.kind === "editor" && docsEditors.get(t.ref)?.meta?.title === "Λύση Markdown").id).id')
        with page.expect_popup() as popup:
            page.locator('#%s [data-dock-action="detach"]' % group).click()
        aux = popup.value
        aed = aux.locator('.docs-editor-panel')
        expect(aed.locator('h2')).to_have_text('Λύση Markdown')
        aed.locator('[data-dt-open="table"]').click()
        expect(aed.locator('.dt-panel[data-dt-panel="table"]')).to_be_visible()
        aed.locator('.dt-panel [data-dt-format]').select_option('pmatrix')
        expect(aed.locator('.dt-panel [data-dt-table-preview] .katex')).to_have_count(1)
        out['aux_window'] = aux.evaluate('location.pathname')
        close(aed, 'table')

        # 7. Navigator: a guide, and "Do it" opens a tool in the editor on screen; Greek labels.
        tool(page, '#lang').select_option('el')
        page.locator('#docs').click()
        page.locator('[data-docs-open="%s"]' % tex['id']).click()
        page.locator('#navigator').click()
        box = page.locator('#navigator-input')
        box.fill('πώς βάζω εξίσωση;')
        box.press('Enter')
        answer = page.locator('.navigator-a[data-intent]').last
        expect(answer).to_have_attribute('data-intent', 'howto')
        expect(answer).to_contain_text('Πώς γράφω εξίσωση')
        box.fill('βάλε πίνακα')
        box.press('Enter')
        answer = page.locator('.navigator-a[data-intent]').last
        expect(answer).to_have_attribute('data-intent', 'doctools')
        act = answer.locator('.navigator-actions button').first
        expect(act).to_have_text(re.compile('^Πίνακας · Λύση (LaTeX|Markdown)$'))
        title = act.inner_text().split(' · ')[1]
        out['navigator_editor'] = title
        act.click()
        where = page if title == 'Λύση LaTeX' else aux
        target = where.locator('.docs-editor-panel', has=where.locator('h2', has_text=title)).first
        expect(target.locator('.dt-panel[data-dt-panel="table"] h3')).to_have_text('Βοηθός πινάκων')
        expect(target.locator('[data-dt-open="eq"]')).to_have_text('∑ Εξίσωση')
        require(not errors and not foreign, 'errors %r / foreign requests %r' % (errors[:3], foreign[:3]))
        return out
    finally:
        context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--assets', help='an installed <root>/cache/assets folder to copy instead of installing')
    args = parser.parse_args()
    from playwright.sync_api import sync_playwright
    from desmou.documents.assets import Assets
    from tools.synthetic_cache import offline_public_sources, seed
    report = {'doctools_e2e': 'passed', 'source': 'synthetic seeded catalogue', 'network': 'page: none; KaTeX: ' + ('copied' if args.assets else 'pinned install')}
    with tempfile.TemporaryDirectory(prefix='desmou-doctools-e2e-') as root:
        target = Path(root) / 'cache' / 'assets'
        if args.assets:
            shutil.copytree(args.assets, target)
        else:
            Assets(root).install()
        require(Assets(root).status()['katex']['installed'], 'KaTeX installed and verified')
        with sync_playwright() as playwright, offline_public_sources():
            seed(root)
            browser = launch_engine(playwright)
            try:
                with running_server(root) as server:
                    report.update(run(browser, server, root))
            finally:
                browser.close()
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
