"""Developer-only Chromium check of T007 slice 2 (USER D105): Navigator, Inbox and search.

Headless, synthetic seeded snapshot, no network, no TeX needed. Seeded through the server's
own objects: a Markdown solution with a known line, a LaTeX solution, and three Inbox files
(a PDF, a PNG, a Markdown note).

Path: the Navigator finds a word of a document in greeklish ("synelixi") and opens the
editor at its line; it lists the Inbox; it proposes the newest PDF as the statement of the
LaTeX solution on screen and sets it only on "Do it" (the PDF opens beside the editor and
stays after the Inbox file is discarded); the Inbox puts the PNG into the solution's
figures/ and turns the note into a new Markdown solution; the Documents view searches the
documents and offers a spelling suggestion; Greek labels; no page errors, no foreign
requests. Reports the search latency in this workspace.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import argparse
import hashlib
import io
import json
import os
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import require, running_server, list_view
from tools.e2e_wait import wait_js  # D130: no eval in the page (strict CSP)

PNG = b'\x89PNG\r\n\x1a\n' + b'\x00' * 64
# A real 1×1 GIF (decodable), like the scanned exam images of the course folders.
GIF = (b'GIF89a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x01\x00\x00\x00\x00'
       b',\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;')
TEXT = '# Σήματα — Θέμα 2\n\nΔεδομένα: x(t) και h(t).\n\nΗ συνέλιξη y = x * h υπολογίζεται με τον μετασχηματισμό Fourier.\n\nΆρα Y(f) = X(f) H(f).\n'


def backdate(path):
    stamp = time.time() - 120
    os.utime(path, (stamp, stamp))


def seed_workspace(server, root):
    from tests.test_pdf_preview import fixture
    data = server.documents
    catalogue = server.search.catalogue_read()
    course = next(c for c in catalogue['courses'] if c['title'] == 'Σήματα και Συστήματα')
    algebra = next(c for c in catalogue['courses'] if c['title'] == 'Γραμμική Άλγεβρα')
    base = {'template': 'solution', 'year': '', 'period': '', 'exam_label': '', 'problem': '', 'lang': 'el'}
    md = data.create({**base, 'title': 'Σήματα — Θέμα 2', 'format': 'markdown', 'course_id': course['id'], 'course_title': course['title']})
    read = data.read({'id': md['id'], 'path': 'main.md'})
    data.write({'id': md['id'], 'path': 'main.md', 'content': TEXT, 'base': read['sha256']})
    tex = data.create({**base, 'title': 'Γραμμική — Θέμα 1', 'format': 'latex', 'course_id': algebra['id'], 'course_title': algebra['title']})
    pdf = fixture()
    inbox = Path(root) / 'private' / 'inbox'
    inbox.mkdir(parents=True, exist_ok=True)
    (inbox / 'Θέματα Φεβ 2024.pdf').write_bytes(pdf)
    (inbox / 'σχήμα.png').write_bytes(PNG)
    (inbox / 'σημειώσεις.md').write_text('# Σημειώσεις\n\nΙδιοτιμές του πίνακα A.\n', encoding='utf-8')
    (inbox / 'Stoxastika_Systhmata_2004_Feb.gif').write_bytes(GIF)
    (inbox / 'παλιά εκφώνηση.txt').write_bytes('Θέμα 1: να βρεθεί η τάση στον κόμβο Α.'.encode('cp1253'))
    for p in inbox.iterdir():
        backdate(p)
    return md, tex, hashlib.sha256(pdf).hexdigest()


def ask(page, text):
    box = page.locator('#navigator-input')
    box.fill(text)
    box.press('Enter')
    answer = page.locator('.navigator-a[data-intent]').last
    answer.wait_for()
    return answer


def run(browser, server, root):
    from playwright.sync_api import expect
    md, tex, pdf_sha = seed_workspace(server, root)
    context = browser.new_context(viewport={'width': 1600, 'height': 1000}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(15000)
    errors, foreign, out = [], [], {}
    origin = urlsplit(server.origin)

    def inspect(request):
        url = urlsplit(request.url[5:] if request.url.startswith('blob:') else request.url)
        if (url.scheme, url.netloc) != (origin.scheme, origin.netloc):
            foreign.append(request.url)
    page.on('request', inspect)
    page.on('pageerror', lambda e: errors.append(str(e)))
    try:
        page.goto(server.origin + '/#' + server.secret + ':en')
        expect(page.locator('#state')).to_have_text('Local cache loaded')
        list_view(page)
        wait_js(page, '() => settingsLoaded === true')
        # 1. Search in greeklish from the Navigator; open the document at the matched line.
        page.locator('#navigator').click()
        t0 = time.perf_counter()
        answer = ask(page, 'find synelixi in my solutions')
        expect(answer).to_have_attribute('data-intent', 'search')
        hit = answer.locator('.navigator-item', has_text='Σήματα — Θέμα 2').first
        expect(hit.locator('.navigator-snippet mark')).to_have_text('συνέλιξη')
        out['navigator_search_ms'] = round((time.perf_counter() - t0) * 1000)
        expect(hit).to_contain_text('line 5')
        hit.get_by_role('button', name='Open').click()
        ed = page.locator('.docs-editor-panel', has=page.locator('h2', has_text='Σήματα — Θέμα 2')).first
        wait_js(page, '() => { const ta = document.querySelector(".docs-editor-panel .docs-source"); return ta && ta.selectionEnd > ta.selectionStart; }')
        selected = page.evaluate('() => { const ta = document.querySelector(".docs-editor-panel .docs-source"); return ta.value.slice(ta.selectionStart, ta.selectionEnd); }')
        require(selected.startswith('Η συνέλιξη'), 'the editor selected the matched line: %r' % selected)
        # 2. The Inbox, listed by the Navigator.
        page.locator('#navigator').click()
        answer = ask(page, 'what did I download?')
        expect(answer).to_have_attribute('data-intent', 'inbox_list')
        expect(answer.locator('.navigator-item')).to_have_count(5)
        # 3. The newest PDF as the statement of the LaTeX solution on screen, only on "Do it".
        page.locator('#docs').click()
        page.locator('[data-docs-open="%s"]' % tex['id']).click()
        expect(page.locator('.docs-editor-panel h2', has_text='Γραμμική — Θέμα 1')).to_be_visible()
        page.locator('#navigator').click()
        answer = ask(page, 'use the latest pdf as the statement')
        expect(answer).to_have_attribute('data-intent', 'statement')
        primary = answer.locator('button.navigator-primary')
        expect(primary).to_have_text('Do it: Use “Θέματα Φεβ 2024.pdf” as the statement of “Γραμμική — Θέμα 1”')
        require(server.documents.files(tex['id'])['statement'] is None, 'a proposal changes nothing')
        primary.click()
        # The statement beside; a first render may compile the portable renderer (macOS in the CI),
        # so the same 35 s as the PDF viewer's own check (tools/pdf_e2e.py), USER D257.
        expect(page.locator('.panel[data-pdf-ready]').first).to_have_attribute('data-pdf-ready', '1:100', timeout=35000)
        page.locator('#navigator').click()
        expect(page.locator('.navigator-a[data-intent=statement]').last.locator('.navigator-status')).to_have_text('Done.')
        statement = server.documents.files(tex['id'])['statement']
        require(statement == {'sha256': pdf_sha, 'name': 'Θέματα Φεβ 2024.pdf'}, 'statement recorded: %r' % statement)
        stored = Path(root) / 'private' / 'files' / pdf_sha
        require(stored.is_file() and (os.name == 'nt' or stored.stat().st_mode & 0o777 == 0o600), 'private 0600 copy of the statement')
        # 4. The Inbox view: the PNG into figures/, the note as a new solution; discard the PDF.
        page.locator('#inbox').click()
        row = page.locator('.inbox-root .inbox-entry', has_text='σχήμα.png')
        row.locator('[data-inbox-action=figure]').click()
        form = row.locator('[data-inbox-form=figure]')
        form.locator('select').select_option(tex['id'])
        form.get_by_role('button', name='Add to figures/').click()
        expect(page.locator('.inbox-root .planner-status')).to_have_text('Added figures/σχήμα.png.')
        require((Path(root) / 'private' / 'documents' / tex['id'] / 'figures' / 'σχήμα.png').read_bytes() == PNG, 'image copied into figures/')
        expect(page.locator('.inbox-root .inbox-entry', has_text='Θέματα Φεβ 2024.pdf').locator('.inbox-attached')).to_contain_text('Statement of: Γραμμική — Θέμα 1')
        row = page.locator('.inbox-root .inbox-entry', has_text='σημειώσεις.md')
        row.locator('[data-inbox-action=markdown]').click()
        row.locator('[data-inbox-form=markdown]').get_by_role('button', name='Create').click()
        expect(page.locator('.docs-editor-panel h2', has_text='σημειώσεις')).to_be_visible()
        expect(page.locator('.docs-editor-panel', has=page.locator('h2', has_text='σημειώσεις')).locator('.md-preview h1')).to_have_text('Σημειώσεις')
        page.locator('#inbox').click()
        pdf_row = page.locator('.inbox-root .inbox-entry', has_text='Θέματα Φεβ 2024.pdf')
        pdf_row.get_by_role('button', name='Discard').click()
        pdf_row.get_by_role('button', name='Discard').click()
        expect(page.locator('.inbox-root .inbox-entry', has_text='Θέματα Φεβ 2024.pdf')).to_have_count(0)
        require(stored.is_file(), 'the statement outlives the Inbox file')
        # The statement button of the editor still opens it.
        page.locator('#docs').click()
        page.locator('[data-docs-open="%s"]' % tex['id']).click()
        button = page.locator('.docs-editor-panel [data-docs-statement-open="%s"]' % tex['id'])
        expect(button).to_have_text('📌 Statement: Θέματα Φεβ 2024.pdf')
        expect(page.locator('.docs-editor-panel', has=page.locator('h2', has_text='Γραμμική')).get_by_role('button', name='Insert at cursor')).to_be_visible()
        # 5. Viewers for every file type (D109): an exam image, an old Greek text file, a new window.
        page.locator('#inbox').click()
        row = page.locator('.inbox-root .inbox-entry', has_text='Stoxastika_Systhmata_2004_Feb.gif')
        row.locator('[data-viewer-open]').click()
        image_view = page.locator('.panel[data-file-kind=image]').last
        expect(image_view).to_have_attribute('data-file-ready', 'image')
        image_view.locator('[data-fv=actual]').click()
        expect(image_view).to_have_attribute('data-file-zoom', '100')
        page.locator('#inbox').click()
        page.locator('.inbox-root .inbox-entry', has_text='παλιά εκφώνηση.txt').locator('[data-viewer-open]').click()
        text_view = page.locator('.panel[data-file-kind=text]').last
        expect(text_view).to_have_attribute('data-file-ready', 'text')
        expect(text_view.locator('.fv-pre')).to_have_text('Θέμα 1: να βρεθεί η τάση στον κόμβο Α.')
        expect(text_view.locator('.fv-facts')).to_contain_text('Windows-1253')
        page.locator('#inbox').click()
        with page.expect_popup() as popup:
            page.locator('.inbox-root .inbox-entry', has_text='Stoxastika_Systhmata_2004_Feb.gif').locator('[data-viewer-window]').click()
        aux = popup.value
        expect(aux.locator('.panel[data-file-kind=image]')).to_have_attribute('data-file-ready', 'image')
        out['viewer_window'] = aux.evaluate('location.pathname')
        aux.close()
        # 6. Search in the Documents view, with a spelling suggestion.
        page.locator('#docs').click()
        view = page.locator('.panel', has=page.locator('.docs-new')).first
        view.locator('[data-docs-find]').fill('ιδιοτιμές')
        expect(view.locator('.docs-hits li')).to_have_count(1)
        expect(view.locator('.docs-hits li .docs-hit')).to_have_text('σημειώσεις')
        view.locator('[data-docs-find]').fill('συμέλιξη')
        suggest = view.locator('.docs-suggest')
        expect(suggest).to_have_text('Did you mean “συνελιξη”?')
        suggest.click()
        expect(view.locator('.docs-hits li .docs-hit')).to_have_text('Σήματα — Θέμα 2')
        # USER D112: Navigator questions can be hidden, removed one by one or all at once;
        # sections of a view fold with ▾/▸.
        page.locator('#navigator').click()
        nav = page.locator('.navigator-root')
        before = nav.locator('.navigator-q').count()
        require(before >= 3, 'questions in the history')
        nav.locator('.navigator-q').first.locator('[data-nav-fold]').click()
        expect(nav.locator('.navigator-q').first.locator('[data-nav-fold]')).to_have_attribute('aria-expanded', 'false')
        expect(nav.locator('.navigator-a')).to_have_count(before - 1)
        nav.locator('.navigator-q').first.locator('[data-nav-remove]').click()
        expect(nav.locator('.navigator-q')).to_have_count(before - 1)
        nav.locator('[data-nav-clear]').click()
        expect(nav.locator('.navigator-q')).to_have_count(0)
        page.locator('#courses button[data-cm-course]', has_text='Γραμμική Άλγεβρα').first.click()
        course = page.locator('.panel', has=page.locator('h2', has_text='Γραμμική Άλγεβρα')).last
        exams_head = course.locator('h2', has_text='Exams')
        expect(exams_head.locator('.fold-toggle')).to_have_attribute('aria-expanded', 'true')
        expect(exams_head).to_have_text('Exams')  # the heading's text and name are unchanged
        exams_head.locator('.fold-toggle').click()
        expect(exams_head.locator('.fold-toggle')).to_have_attribute('aria-expanded', 'false')
        expect(course.locator('.filters')).to_be_hidden()
        expect(course.locator('h2', has_text='Your solutions')).to_be_visible()  # the next section stays
        exams_head.locator('.fold-toggle').click()
        expect(course.locator('.filters')).to_be_visible()
        # USER D113: right click on a tab opens its menu, with the close options.
        page.locator('#docs').click()
        tab = page.locator('.dock-tab', has_text='Documents').first
        tab.click(button='right')
        tab_menu = page.locator('.dock-menu[data-menu-tab]')
        expect(tab_menu).to_be_visible()
        expect(tab_menu.locator('[data-place=closeOthers]')).to_be_visible()
        page.keyboard.press('Escape')
        expect(tab_menu).to_have_count(0)
        tab.click(button='right')
        tab_menu.locator('[data-place=close]').click()
        expect(page.locator('.dock-tab', has_text='Documents')).to_have_count(0)
        # USER D111: the toolbar menus close on Escape, on a click elsewhere, and when the other opens.
        menu = page.locator('#view-menu')
        page.locator('#view-menu summary').click()
        expect(menu).to_have_attribute('open', '')
        page.keyboard.press('Escape')
        expect(menu).not_to_have_attribute('open', '')
        expect(page.locator('#view-menu summary')).to_be_focused()
        page.locator('#view-menu summary').click()
        page.locator('footer').click()
        expect(menu).not_to_have_attribute('open', '')
        page.locator('#view-menu summary').click()
        page.locator('#view-menu #layout-name').fill('x')  # typing inside keeps it open
        expect(menu).to_have_attribute('open', '')
        page.locator('#window-menu summary').click()
        expect(menu).not_to_have_attribute('open', '')
        expect(page.locator('#window-menu')).to_have_attribute('open', '')
        page.keyboard.press('Escape')
        expect(page.locator('#window-menu')).not_to_have_attribute('open', '')
        # 7. Greek labels, a Greek request and a course-list request (flows need the real Flow Map).
        page.locator('#lang').select_option('el')
        page.locator('#navigator').click()
        answer = ask(page, 'βρες τον μετασχηματισμό fourier')
        expect(answer).to_have_attribute('data-intent', 'search')
        expect(answer.locator('.navigator-item').first).to_contain_text('γραμμή 5')
        expect(answer.locator('.navigator-item').first).to_contain_text('δικό σου, σε αυτή τη συσκευή')
        answer = ask(page, 'μαθήματα 1ου εξαμήνου')
        expect(answer).to_have_attribute('data-intent', 'courses_list')
        expect(answer.locator('.navigator-item', has_text='Γραμμική Άλγεβρα')).to_have_count(1)
        answer = ask(page, 'ροή Λ 8ο')
        expect(answer).to_have_attribute('data-intent', 'courses_list')  # the synthetic Flow Map has no flow Λ: says so
        expect(answer).to_contain_text('ροή Λ')
        times = sorted(page.evaluate('async () => { const t = performance.now(); await api("/api/search", {q: "συνέλιξη fourier"}); return performance.now() - t; }') for _ in range(20))
        out['api_search'] = {'p50_ms': round(times[9], 1), 'p95_ms': round(times[18], 1)}
        require(not errors and not foreign, 'errors %r / foreign requests %r' % (errors[:3], foreign[:3]))
        return out
    finally:
        context.close()


def main():
    argparse.ArgumentParser(description=__doc__.splitlines()[0]).parse_args()
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    report = {'search_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'controlled offline'}
    with tempfile.TemporaryDirectory(prefix='desmou-search-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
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
