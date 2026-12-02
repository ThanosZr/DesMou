"""Developer-only Chromium check of T007 slice 8 (USER D135 (4), D144): find and replace,
source ↔ preview/PDF and Markdown → LaTeX in the document editor.

Headless, synthetic seeded catalogue, Greek labels; the page itself makes no foreign request.
Markdown solution: Ctrl+F with the selection as the query, every match marked on the backdrop
(aligned with the textarea: same font, padding, scroll height and scroll), next/previous,
accents on/off, Esc leaves the match selected; Ctrl+H, "Replace all" as one undo step, Replace
one by one, a regular expression with groups; the preview block of the cursor's line is marked
and a double click in the preview puts the cursor at its line; "⇢ LaTeX" makes a new LaTeX
document. With real TeX installed: that document compiles, "⇢ PDF" (Ctrl+J) marks the line's
place in the PDF, and a double click on the mark puts the cursor back on that line.
"""
from tools.e2e_engine import UNDO_SAID, launch as launch_engine, script_paste_carries, undo, undo_method  # USER D257: chromium, firefox or webkit
import argparse
import json
import tempfile
import time
from urllib.parse import urlsplit

from tools.browser_e2e import require, running_server

MD = ('# Κυκλώματα — Θέμα 1\n\nΑπό τον νόμο του Ohm η τάση είναι $V = I R$.\n\nΗ ΤΑΣΗ μετριέται σε V· η Τάση δεν είναι ρεύμα.\n\n'
      '| Μέγεθος | Τιμή |\n| --- | ---: |\n| Τάση | 100 V |\n| Ρεύμα | 5 A |\n\n- I1 = 2 A\n- I2 = 3 A\n\n'
      + '\n\n'.join('Παράγραφος %d: κείμενο της λύσης με αρκετές λέξεις για να γεμίσει η σελίδα. ' % k * 3 for k in range(1, 31))
      + '\n\nΤΕΛΟΣ ΛΥΣΗΣ με τάση.\n')


def seed(server):
    catalogue = server.search.catalogue_read()
    course = catalogue['courses'][0]
    base = {'template': 'solution', 'year': '2024', 'period': 'feb', 'exam_label': '', 'problem': 'Θέμα 1', 'lang': 'el',
            'course_id': course['id'], 'course_title': course['title']}
    md = server.documents.create({**base, 'title': 'Λύση Markdown', 'format': 'markdown'})
    read = server.documents.read({'id': md['id'], 'path': 'main.md'})
    server.documents.write({'id': md['id'], 'path': 'main.md', 'content': MD, 'base': read['sha256']})
    return md


def run(browser, server):
    from playwright.sync_api import expect
    keys = undo_method(browser)  # USER D257: how this engine's test build undoes (probed on a page of its own)
    md = seed(server)
    context = browser.new_context(viewport={'width': 1600, 'height': 1000}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(20000)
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
    src = lambda ed: ed.locator('.docs-source').input_value()
    sel = lambda ed: ed.locator('.docs-source').evaluate('t => [t.selectionStart, t.selectionEnd]')

    def caret(ed, a, b=None):
        ed.locator('.docs-source').evaluate('(t, [a, b]) => { t.focus(); t.setSelectionRange(a, b); t.dispatchEvent(new Event("select")); t.dispatchEvent(new KeyboardEvent("keyup")); }', [a, a if b is None else b])

    try:
        page.goto(server.origin + '/#' + server.secret + ':el')
        expect(page.locator('#state')).to_have_text('Φορτώθηκε η τοπική cache')
        page.locator('#docs').click()
        page.locator('[data-docs-open="%s"]' % md['id']).click()
        ed = page.locator('.docs-editor-panel', has=page.locator('h2', has_text='Λύση Markdown')).first
        ta = ed.locator('.docs-source')
        expect(ta).to_have_value(MD)
        require('Ctrl+F' in ed.locator('.docs-foot').text_content(), 'the shortcuts line names Ctrl+F')

        # 1. Ctrl+F with the selection as the query; every match on the backdrop.
        k = MD.index('τάση')
        caret(ed, k, k + 4)
        ta.press('Control+f')
        bar = ed.locator('.fb-bar')
        expect(bar).to_be_visible()
        q = bar.locator('[data-fb="q"]')
        expect(q).to_be_focused()
        expect(q).to_have_value('τάση')
        count = bar.locator('[data-fb-count]')
        expect(count).to_have_attribute('data-n', '5')  # τάση, ΤΑΣΗ, Τάση, Τάση (table), τάση (end): accents and case ignored
        mirror = ed.locator('[data-fb-mirror]')
        expect(mirror.locator('mark')).to_have_count(5)
        expect(mirror.locator('mark.fb-cur')).to_have_count(1)
        require(sel(ed) == [k, k + 4], 'the first match at the cursor is selected: %r' % sel(ed))
        expect(count).to_have_text('1 από 5')
        # The backdrop lines up with the textarea.
        geo = ed.evaluate('''p => { const t = p.querySelector('.docs-source'), m = p.querySelector('[data-fb-mirror]'), a = getComputedStyle(t), b = getComputedStyle(m);
            t.scrollTop = 300; t.dispatchEvent(new Event('scroll'));
            return {font: a.font === b.font, pad: [a.paddingTop, a.paddingLeft].join() === [b.paddingTop, b.paddingLeft].join(), ws: a.whiteSpace === b.whiteSpace,
              h: Math.abs(t.scrollHeight - m.scrollHeight), w: Math.abs(t.clientWidth - m.clientWidth), top: [t.scrollTop, m.scrollTop],
              box: [Math.round(t.getBoundingClientRect().top), Math.round(m.getBoundingClientRect().top), Math.round(t.getBoundingClientRect().left), Math.round(m.getBoundingClientRect().left)]}; }''')
        require(geo['font'] and geo['pad'] and geo['ws'] and geo['h'] <= 2 and geo['w'] <= 2 and geo['top'][0] == geo['top'][1] and geo['box'][0] == geo['box'][1] and geo['box'][2] == geo['box'][3],
                'the backdrop has the textarea\'s font, padding, wrapping, size, place and scroll: %r' % geo)
        out['backdrop'] = geo
        q.press('Enter')
        expect(count).to_have_text('2 από 5')
        require(MD[sel(ed)[0]:sel(ed)[1]] == 'ΤΑΣΗ', 'Enter: the next match (capitals)')
        q.press('Shift+Enter')
        expect(count).to_have_text('1 από 5')
        bar.locator('[data-fb-opt="accents"]').click()
        expect(count).to_have_attribute('data-n', '4')  # accents kept: τάση, Τάση, Τάση, τάση; not ΤΑΣΗ (ταση ≠ τάση)
        bar.locator('[data-fb-opt="accents"]').click()
        expect(count).to_have_attribute('data-n', '5')
        bar.locator('[data-fb-opt="matchCase"]').click()
        expect(count).to_have_attribute('data-n', '2')
        bar.locator('[data-fb-opt="matchCase"]').click()
        q.fill('ξξξ')
        expect(count).to_have_text('Κανένα αποτέλεσμα')
        expect(mirror.locator('mark')).to_have_count(0)
        q.fill('νομο')
        expect(count).to_have_text('1 από 1')
        q.press('Escape')
        expect(bar).to_have_count(0)
        expect(ta).to_be_focused()
        n = MD.index('νόμο')
        require(sel(ed) == [n, n + 4], 'Esc leaves the match selected in the source')
        expect(ed.locator('[data-fb-mirror]')).to_have_count(0)
        require(ta.evaluate('t => getComputedStyle(t).backgroundColor') != 'rgba(0, 0, 0, 0)', 'the textarea is opaque again')

        # 2. Ctrl+H: replace all in one undo step, then one by one, then a regular expression.
        caret(ed, 0)
        ta.press('Control+h')
        expect(bar.locator('.fb-replace')).to_be_visible()
        q.fill('ταση')
        expect(count).to_have_attribute('data-n', '5')
        bar.locator('[data-fb="r"]').fill('V_x')
        t0 = time.perf_counter()
        bar.locator('[data-fb-action="replace-all"]').click()
        expect(bar.locator('[data-fb-note]')).to_contain_text('Αντικαταστάθηκαν 5')
        out['replace_all_ms'] = round((time.perf_counter() - t0) * 1000)
        now = src(ed)
        require(now.count('V_x') == 5 and 'τάση' not in now and 'ΤΑΣΗ' not in now and 'Τάση' not in now, 'every match replaced')
        expect(count).to_have_text('Κανένα αποτέλεσμα')
        out['undo'] = UNDO_SAID[keys]
        ta.focus()
        undo(ta, keys) if keys else ta.fill(MD)  # where undo cannot be measured, the text is put back
        require(src(ed) == MD, 'one undo step gives the text back')
        q.fill('ρεύμα')
        bar.locator('[data-fb="r"]').fill('Ι')
        expect(count).to_have_attribute('data-n', '2')
        bar.locator('[data-fb="r"]').press('Enter')  # replace the current one, go to the next
        expect(count).to_have_attribute('data-n', '1')
        expect(bar.locator('[data-fb="r"]')).to_be_focused()
        require(src(ed).lower().count('ρεύμα') == 1, 'one replaced')
        ta.focus()
        undo(ta, keys) if keys else ta.fill(MD)  # where undo cannot be measured, the text is put back
        require(src(ed) == MD, 'undo again')
        q.fill('I(\\d) = (\\d) A')
        bar.locator('[data-fb-opt="regex"]').click()
        expect(count).to_have_attribute('data-n', '2')
        bar.locator('[data-fb="r"]').fill('I_$1 = $2\\,\\mathrm{A}')
        bar.locator('[data-fb-action="replace-all"]').click()
        require('- I_1 = 2\\,\\mathrm{A}\n- I_2 = 3\\,\\mathrm{A}' in src(ed), 'groups in the replacement')
        q.fill('(')
        expect(count).to_contain_text('Μη έγκυρη έκφραση')
        bar.locator('[data-fb-action="close"]').click()
        expect(bar).to_have_count(0)
        undo(ta, keys) if keys else ta.fill(MD)  # where undo cannot be measured, the text is put back
        require(src(ed) == MD, 'and back')
        expect(ed.locator('.docs-status')).to_have_attribute('data-state', 'saved', timeout=10000)

        # 3. Markdown: the preview follows the cursor; a double click goes to the source line.
        preview = ed.locator('.docs-body .md-preview')
        row = MD.split('\n').index('| Ρεύμα | 5 A |') + 1
        caret(ed, MD.index('| Ρεύμα'))
        expect(preview.locator('.sync-here')).to_have_count(1)
        expect(preview.locator('.sync-here')).to_have_attribute('data-line', str(row))
        last = MD.split('\n').index('ΤΕΛΟΣ ΛΥΣΗΣ με τάση.') + 1
        caret(ed, MD.index('ΤΕΛΟΣ'))
        expect(preview.locator('.sync-here')).to_have_attribute('data-line', str(last))
        visible = preview.evaluate('b => { const e = b.querySelector(".sync-here"), r = e.getBoundingClientRect(), o = b.getBoundingClientRect(); return r.top >= o.top - 1 && r.bottom <= o.bottom + 1; }')
        require(visible, 'the marked block is scrolled into the preview')
        para = preview.locator('p[data-line]', has_text='Παράγραφος 3:').first
        para_line = int(para.get_attribute('data-line'))
        para.dblclick()
        expect(ta).to_be_focused()
        at = sel(ed)
        line_start = sum(len(l) + 1 for l in MD.split('\n')[:para_line - 1])
        require(at == [line_start, line_start], 'the cursor is at the start of the block\'s line, nothing selected: %r' % at)
        expect(ed.locator('.sync-flash')).to_have_count(1)
        band = ed.evaluate('p => { const t = p.querySelector(".docs-source"), b = p.querySelector(".sync-flash"); return [b.getBoundingClientRect().top - t.getBoundingClientRect().top, t.clientHeight]; }')
        require(0 < band[0] < band[1], 'the band is over the textarea: %r' % band)
        ta.press('Control+j')
        expect(preview.locator('.sync-here')).to_have_attribute('data-line', str(para_line))

        # 3b. Equation from an image: the instructions, and an answer pasted with its fence.
        ed.locator('[data-dt-open="eq"]').click()
        eqp = ed.locator('.dt-panel[data-dt-panel="eq"]')
        eqp.locator('[data-dt-image] summary').click()
        expect(eqp.locator('[data-dt-image-copy]')).to_be_visible()
        expect(eqp.locator('[data-dt-image-chat]')).to_be_visible()
        code = eqp.locator('[data-dt-eq-code]')
        code.fill('')
        if script_paste_carries(page):  # USER D257: where the engine gives a script-made paste its data
            code.evaluate('''c => { const dt = new DataTransfer(); dt.setData('text/plain', '```latex\\n\\\\oint_C \\\\vec{E}\\\\cdot d\\\\vec{l} = 0\\n```');
                c.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true})); }''')
            expect(code).to_have_value('\\oint_C \\vec{E}\\cdot d\\vec{l} = 0')
            expect(eqp.locator('.dt-status').last).to_contain_text('Αφαιρέθηκαν')
            out['fenced_paste'] = 'cleaned'
        else:
            out['fenced_paste'] = 'not measurable in this engine (a script-made paste carries no data)'
        eqp.press('Escape')
        expect(eqp).to_have_count(0)
        require(src(ed) == MD, 'nothing was inserted')

        # 4. ⇢ LaTeX: a new LaTeX document from this one.
        ed.locator('[data-mt-open]').click()
        mt = ed.locator('.mt-panel')
        expect(mt).to_be_visible()
        mt.locator('[data-mt-create]').click()
        expect(mt.locator('[data-mt-status]')).to_contain_text('Δημιουργήθηκε')
        led = page.locator('.docs-editor-panel', has=page.locator('h2', has_text='Λύση Markdown (LaTeX)')).first
        expect(led.locator('.docs-source')).to_be_visible()
        tex = led.locator('.docs-source').input_value()
        require('\\begin{document}' in tex and '\\section*{Κυκλώματα — Θέμα 1}' in tex
                and '\\begin{tabular}{lr}' in tex and '\\(V = I R\\)' in tex, 'the LaTeX text: %r' % tex[:400])
        require(src(ed) == MD, 'the Markdown document did not change')
        out['tex_lines'] = tex.count('\n')

        # 5. With TeX: compile, ⇢ PDF (Ctrl+J) and a double click on the PDF back to the line.
        texinfo = server.latex.tex_state()
        if 'xelatex' not in texinfo['engines']:
            out['tex'] = 'not installed: compile and SyncTeX not checked here'
        else:
            out['tex'] = texinfo['distribution']
            led.locator('[data-docs-compile]').click()
            expect(led.locator('[data-compile-state]')).to_have_attribute('data-compile-state', 'ok', timeout=120000)
            pdfview = page.locator('.panel[data-pdf-ready]').first
            expect(pdfview).to_be_visible(timeout=30000)
            expect(pdfview.locator('.sync-hint')).to_be_visible()
            lta = led.locator('.docs-source')
            lines = tex.split('\n')
            target = next(k for k, l in enumerate(lines, 1) if l.startswith('Παράγραφος 20:'))
            lta.evaluate('(t, p) => { t.focus(); t.setSelectionRange(p, p); }', sum(len(l) + 1 for l in lines[:target - 1]) + 3)
            t0 = time.perf_counter()
            lta.press('Control+j')
            marks = page.locator('.sync-layer .sync-mark')
            expect(marks.first).to_be_visible(timeout=15000)
            out['forward_ms'] = round((time.perf_counter() - t0) * 1000)
            pdfpanel = page.locator('.panel', has=page.locator('.sync-mark')).first
            page_no = pdfpanel.locator('input[data-pdf="page"]').input_value()
            out['forward_page'] = page_no
            require(int(page_no) >= 2, 'paragraph 20 is past the first page (page %s)' % page_no)
            box = marks.first.bounding_box()
            stage = pdfpanel.locator('.ann-stage').bounding_box()
            require(box and stage and stage['x'] <= box['x'] and box['x'] + box['width'] <= stage['x'] + stage['width'] + 1, 'the mark is on the page')
            require(0 <= box['y'] and box['y'] + box['height'] <= 1000, 'the mark was scrolled into view: %r' % box)
            # Inverse: a double click in the middle of the mark.
            lta.evaluate('t => { t.setSelectionRange(0, 0); t.scrollTop = 0; }')
            t0 = time.perf_counter()
            page.mouse.dblclick(box['x'] + min(box['width'], 60) / 2, box['y'] + box['height'] / 2)
            expect(led.locator('.sync-flash')).to_have_count(1, timeout=15000)
            out['inverse_ms'] = round((time.perf_counter() - t0) * 1000)
            got = lta.evaluate('t => t.value.slice(0, t.selectionStart).split("\\n").length')
            require(abs(got - target) <= 1, 'the double click came back to line %d (got %d)' % (target, got))
            expect(lta).to_be_focused()

        require(not errors, 'no page errors: %r' % errors)
        require(not foreign, 'no request leaves DesMou: %r' % foreign)
        return out
    finally:
        context.close()


def main():
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args()
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed as seed_cache
    report = {'edittools_e2e': 'passed', 'source': 'synthetic seeded catalogue', 'network': 'page: none'}
    with tempfile.TemporaryDirectory(prefix='desmou-edittools-e2e-') as root:
        with sync_playwright() as playwright, offline_public_sources():
            seed_cache(root)
            browser = launch_engine(playwright)
            try:
                with running_server(root) as server:
                    report.update(run(browser, server))
            finally:
                browser.close()
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
