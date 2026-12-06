"""Developer-only Chromium check of the T007 slice 1 study documents (USER D099).

Headless, synthetic seeded catalogue, the real TeX installation of this machine (skipped
steps are reported when there is none) and, unless --assets-from names an installed
``cache/assets`` folder, the real explicit install of the pinned offline files through the
Documents view (network: registry.npmjs.org and raw.githubusercontent.com only).

Path: Documents view and TeX state; a Markdown solution from a course page; autosave to the
private file; a change made by another program becomes a conflict, resolved by "Keep my
version"; math shown as TeX before the install and by KaTeX after it; the exam statement
opened beside the editor; a LaTeX solution compiled to a PDF view beside it; an error with
its line, and the jump to that line; the thesis template project, a stopped compile, a full
compile, switching files; restart restores the editor views; Greek labels; the Navigator
proposes a new draft and creates it only on "Do it". No page errors, no foreign requests.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import argparse
import json
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import require, running_server, list_view, tool


def session(browser, server, errors, foreign):
    context = browser.new_context(viewport={'width': 1600, 'height': 1000}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(20000)
    origin = urlsplit(server.origin)

    def inspect(request):
        url = urlsplit(request.url[5:] if request.url.startswith('blob:') else request.url)
        if (url.scheme, url.netloc) != (origin.scheme, origin.netloc):
            foreign.append(request.url)
    page.on('request', inspect)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(server.origin + '/#' + server.secret + ':en')
    return context, page


def thesis_fonts():
    """Whether this TeX has the fonts of the thesis template (texlive-fonts-extra on Debian)."""
    import subprocess
    kpsewhich = shutil.which('kpsewhich')
    if not kpsewhich:
        return False
    return all(subprocess.run([kpsewhich, name], capture_output=True).returncode == 0 for name in ('beramono.sty', 'libertinus.sty'))


def editor_text(page):
    return page.locator('.docs-source').first.input_value()


def wait_saved(page):
    from playwright.sync_api import expect
    expect(page.locator('.docs-status').first).to_have_attribute('data-state', 'saved')


def run(browser, server, root, assets_from):
    from playwright.sync_api import expect
    errors, foreign, out = [], [], {}
    tex = server.latex.tex_state()
    has_tex = 'xelatex' in tex['engines']
    out['tex'] = tex
    context, page = session(browser, server, errors, foreign)
    try:
        expect(page.locator('#state')).to_have_text('Local cache loaded')
        list_view(page)
        page.locator('#docs').click()
        view = page.locator('.panel', has=page.locator('.docs-new')).first
        expect(view.locator('[data-tex-state]')).to_have_attribute('data-tex-state', 'found' if tex['engines'] else 'none')
        expect(view.locator('[data-asset=katex]')).to_have_attribute('data-installed', 'false')
        require(view.locator('[data-docs-new=thesis]').is_disabled(), 'thesis needs the installed template')

        # A Markdown solution from a course page.
        # A course with a pinned PDF in the seeded catalogue, for the statement beside the editor.
        with_pdf = page.evaluate("() => { const a = data.artifacts.find(x => x.path.toLowerCase().endsWith('.pdf')); return a ? data.courses.find(c => c.id === a.course_id)?.title : null; }")
        course = page.locator('#courses button[data-cm-course]', has_text=with_pdf).first if with_pdf else page.locator('#courses button[data-cm-course]').first
        course_title = with_pdf or course.inner_text().strip()
        out['course_with_pdf'] = bool(with_pdf)
        course.click()
        page.locator('[data-course-new=markdown]').first.click()
        ed = page.locator('.docs-editor-panel').first
        expect(ed.locator('.docs-ed-head h2')).to_contain_text(course_title)
        expect(ed.locator('.md-preview h1')).to_contain_text(course_title)
        expect(ed.locator('.md-preview')).to_have_attribute('data-katex', 'false')
        expect(ed.locator('.docs-message')).to_contain_text('Math is shown as TeX')
        expect(ed.locator('[data-docs-math-install]')).to_be_visible()  # the install offered in the editor itself
        docs = server.documents.list()['documents']
        require(len(docs) == 1 and docs[0]['format'] == 'markdown' and docs[0]['course_id'], 'one Markdown document for the course')
        doc_id = docs[0]['id']
        main = Path(root) / 'private' / 'documents' / doc_id / 'main.md'
        require(sys.platform == 'win32' or main.stat().st_mode & 0o777 == 0o600, 'private file is 0600')
        source = ed.locator('.docs-source')
        source.click()
        source.evaluate('t => { t.focus(); t.setSelectionRange(t.value.length, t.value.length); }')  # the end, in every engine (USER D257)
        source.type('\n\nΆρα $$\\int_0^1 x^2\\,dx=\\tfrac13$$ και $E=mc^2$.\n')
        wait_saved(page)
        require('\\int_0^1 x^2' in main.read_text(encoding='utf-8'), 'autosave wrote the private file')
        # Another program changes the file: the next save is a conflict, never an overwrite.
        main.write_text(main.read_text(encoding='utf-8') + '\nαλλαγή από άλλο πρόγραμμα\n', encoding='utf-8')
        source.evaluate('t => { t.focus(); t.setSelectionRange(t.value.length, t.value.length); }')  # the end, in every engine (USER D257)
        source.type('δική μου γραμμή')
        expect(ed.locator('.docs-status')).to_have_attribute('data-state', 'conflict')
        require('δική μου γραμμή' not in main.read_text(encoding='utf-8'), 'a stale editor did not overwrite')
        ed.get_by_role('button', name='Keep my version').click()
        wait_saved(page)
        require(main.read_text(encoding='utf-8') == editor_text(page), 'kept my version')

        # Install the offline files from the Documents view, then math renders with KaTeX.
        if assets_from:
            shutil.copytree(assets_from, Path(root) / 'cache' / 'assets', dirs_exist_ok=True)
        page.locator('#docs').click()
        view = page.locator('.panel', has=page.locator('.docs-new')).first
        t0 = time.perf_counter()
        if not assets_from:
            view.locator('[data-docs-install]').click()
        else:
            page.evaluate('() => docsInstall()')
        expect(view.locator('[data-asset=katex]')).to_have_attribute('data-installed', 'true', timeout=90000)
        expect(view.locator('[data-asset=thesis]')).to_have_attribute('data-installed', 'true', timeout=90000)
        out['install_s'] = round(time.perf_counter() - t0, 1)
        page.locator('.dock-tab', has_text='✎').first.click()
        ed = page.locator('.docs-editor-panel').first
        expect(ed.locator('.md-preview')).to_have_attribute('data-katex', 'true')
        require(ed.locator('.md-preview .katex').count() >= 3, 'KaTeX rendered the formulas')
        # Preview cost: 200 formulas.
        big = '\n\n'.join('Τύπος %d: $\\frac{a_{%d}}{b^2}+\\sqrt{x}$ και $$\\sum_{k=0}^{%d} k^2$$' % (i, i, i) for i in range(100))
        ms = page.evaluate('''async (text) => { const st = docsEditors.get(docsList.documents[0].id); const box = st.ui.preview;
            const t = performance.now(); box.replaceChildren(mdRender(text)); await mdMath(box); const cold = performance.now() - t;
            const t2 = performance.now(); box.replaceChildren(mdRender(text)); await mdMath(box); return [cold, performance.now() - t2]; }''', big)
        out['preview_200_formulas_ms'] = {'cold': round(ms[0], 1), 'cached': round(ms[1], 1)}
        page.evaluate('() => { const st = docsEditors.get(docsList.documents[0].id); docsPreview(st, true); }')

        # The exam statement beside the editor (synthetic pinned PDF of the seeded catalogue).
        statement = ed.locator('[data-docs-statement]')
        if not statement.is_disabled():
            statement.select_option(index=1)
            expect(page.locator('.panel[data-pdf-ready]').first).to_have_attribute('data-pdf-ready', '1:100')
            out['statement'] = 'opened beside'
        else:
            out['statement'] = 'no PDF for the first course in the synthetic catalogue'

        # A LaTeX solution: compile, PDF beside, an error with its line.
        page.locator('#docs').click()
        view = page.locator('.panel', has=page.locator('.docs-new')).first
        view.locator('.docs-new input').first.fill('Λύση σε LaTeX')
        view.locator('[data-docs-new=latex]').click()
        ed = page.locator('.docs-editor-panel', has=page.locator('[data-docs-compile]')).first
        expect(ed.locator('.docs-ed-head h2')).to_have_text('Λύση σε LaTeX')
        if has_tex:
            t0 = time.perf_counter()
            ed.locator('[data-docs-compile]').click()
            expect(ed.locator('.docs-results [data-compile-state]')).to_have_attribute('data-compile-state', 'ok', timeout=120000)
            out['latex_solution_compile_s'] = round(time.perf_counter() - t0, 1)
            pdf_view = page.locator('.panel', has_text='Compiled PDF of your private document').first
            expect(pdf_view).to_have_attribute('data-pdf-ready', '1:100')
            source = ed.locator('.docs-source')
            text = source.input_value()
            lines = text.split('\n')
            target = next(i for i, l in enumerate(lines) if l.startswith('\\section*')) + 1
            source.evaluate('(ta, n) => { const lines = ta.value.split("\\n"); lines.splice(n, 0, "\\\\undefinedcommandxyz"); ta.value = lines.join("\\n"); ta.dispatchEvent(new Event("input")); }', target)
            wait_saved(page)
            ed.locator('[data-docs-compile]').click()
            expect(ed.locator('.docs-results [data-compile-state]')).to_have_attribute('data-compile-state', 'failed', timeout=120000)
            err = ed.locator('.docs-errors li').first
            expect(err).to_contain_text('Undefined control sequence')
            expect(err.locator('.docs-hint')).to_contain_text('Unknown command')
            line = int(err.get_attribute('data-line'))
            require(line == target + 1, 'error at the inserted line (%d, expected %d)' % (line, target + 1))
            err.locator('.docs-where').click()
            selected = source.evaluate('ta => ta.value.slice(ta.selectionStart, ta.selectionEnd)')
            require(selected == '\\undefinedcommandxyz', 'jump selected the line: %r' % selected)
            expect(pdf_view).to_have_attribute('data-pdf-ready', '1:100')  # the last good PDF stays
        else:
            expect(ed.locator('.docs-results')).to_contain_text('Install LaTeX to compile')

        # The NTUA ECE thesis template: a stopped compile, a full compile, file switch.
        page.locator('#docs').click()
        view = page.locator('.panel', has=page.locator('.docs-new')).first
        view.locator('[data-docs-new=thesis]').click()
        ed = page.locator('.docs-editor-panel', has=page.locator('[data-docs-file]')).first
        expect(ed.locator('[data-docs-file]')).to_be_visible()
        files = ed.locator('[data-docs-file] option').all_inner_texts()
        require('main.tex' == files[0] and 'body_matter/intro.tex' in files and 'ntua-thesis.cls' in files, 'thesis files listed')
        if has_tex:
            ed.get_by_role('button', name='Clean compile').click()
            expect(ed.locator('.docs-results [data-compile-state]')).to_have_attribute('data-compile-state', 'running')
            ed.locator('[data-docs-stop]').click()
            expect(ed.locator('.docs-results [data-compile-state]')).to_have_attribute('data-compile-state', 'failed', timeout=60000)
            expect(ed.locator('.docs-errors')).to_contain_text('The compile was stopped')
            t0 = time.perf_counter()
            ed.get_by_role('button', name='Clean compile').click()
            if thesis_fonts():
                expect(ed.locator('.docs-results [data-compile-state]')).to_have_attribute('data-compile-state', 'ok', timeout=300000)
                out['thesis_compile_s'] = round(time.perf_counter() - t0, 1)
                out['thesis_steps'] = ed.locator('.docs-results .docs-ok').inner_text()
                expect(page.locator('.panel[data-pdf-ready]', has_text='Compiled PDF').first).to_be_visible()
            else:  # documented limit: without the extra fonts the compile stops with the hint
                expect(ed.locator('.docs-results [data-compile-state]')).to_have_attribute('data-compile-state', 'failed', timeout=300000)
                expect(ed.locator('.docs-errors .docs-hint').first).to_contain_text('missing')
                out['thesis_compile'] = 'not run: the thesis fonts (texlive-fonts-extra) are not installed; the missing-font hint was shown'
        ed.locator('[data-docs-file]').select_option('body_matter/intro.tex')
        expect(ed.locator('.docs-source')).to_have_attribute('data-docs-source', 'body_matter/intro.tex')
        require('\\chapter' in ed.locator('.docs-source').input_value(), 'chapter file loaded')

        # Restart: the editor views come back with their titles and content.
        page.evaluate('() => dockFlush()')
        context.close()
        context, page = session(browser, server, errors, foreign)
        expect(page.locator('#state')).to_have_text('Local cache loaded')
        list_view(page)
        tabs = page.locator('.dock-tab', has_text='✎')
        expect(tabs).to_have_count(3)
        expect(page.locator('.dock-tab', has_text='✎ Λύση σε LaTeX')).to_have_count(1)
        page.locator('.dock-tab', has_text='✎ Λύση σε LaTeX').click()
        expect(page.locator('.docs-source').first).to_have_value(re.compile('undefinedcommandxyz' if has_tex else 'documentclass'))

        # Greek labels; the Navigator proposes a draft and creates it only on "Do it".
        tool(page, '#lang').select_option('el')
        expect(page.locator('#docs')).to_have_text('Έγγραφα · Editor')  # USER D230 (4): where the editor is
        before = len(server.documents.list()['documents'])
        page.locator('#navigator').click()
        nav = page.locator('.panel', has=page.locator('.nav-input, input[type=search], textarea')).last
        box = page.locator('#navigator-input')  # the Navigator's text box (D223 put a greyed-out GPU checkbox in its head)
        box.fill('νέο πρόχειρο λύσης για ' + course_title)
        box.press('Enter')
        action = page.get_by_role('button', name='Κάνε το').last
        expect(action).to_be_visible()
        require(len(server.documents.list()['documents']) == before, 'nothing created before "Do it"')
        action.click()
        expect(page.locator('.docs-ed-head h2').first).to_be_visible()
        deadline = time.monotonic() + 10
        while len(server.documents.list()['documents']) == before and time.monotonic() < deadline:
            time.sleep(0.1)
        require(len(server.documents.list()['documents']) == before + 1, 'created on "Do it"')
        require(not errors, 'page errors %r' % errors[:3])
        foreign_app = [u for u in foreign]
        require(not foreign_app, 'foreign requests from the page %r' % foreign_app[:3])
        return out
    finally:
        context.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--assets-from', help='an installed cache/assets folder to copy instead of the network install')
    args = parser.parse_args()
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    report = {'docs_e2e': 'passed', 'source': 'synthetic seeded snapshot'}
    with tempfile.TemporaryDirectory(prefix='desmou-docs-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        browser = launch_engine(playwright)
        try:
            with running_server(root) as server:
                report.update(run(browser, server, root, args.assets_from))
        finally:
            browser.close()
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
