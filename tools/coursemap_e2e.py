"""Developer-only Chromium acceptance of T007 slice 4 (D120–D124), headless, fully offline, on a
synthetic seeded snapshot (synthetic Flow Map and Exam Atlas texts in the real formats and the
synthetic PDFs of tools.pdf_e2e; no upstream bytes, no network).

Checks: the left panel opens on the course map (rows × semesters with counts), a cell lists its
courses, Ctrl+click adds, the arrow keys move in the grid, filters like the Exam Atlas, the list
as the secondary view (a private setting, kept after a reload), the large map view; an exam file
renamed with the form and moved by drag and drop onto a course (Undo), onto a year/period of the
course page, the Organize view with the git mv proposal; the course folder opened through the
backend (recorded, no file manager); ChatGPT: the folder of the file, the instructions copied and
the pasted answer as a Markdown solution with the exam file as its statement; course -> Forum links
pasted as lines and saved only after the preview (D126). No page errors, no foreign requests.
"""
from tools.e2e_engine import chromium, clipboard_permissions, launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, require, running_server
from tools.e2e_wait import wait_js  # D130: no eval in the page (strict CSP)

FLOW = ('const RAW = `\n#Λ|Λογισμικό Η/Υ\n3.4.3901.8|Συνθετικοί Μεταγλωττιστές\n3.4.3904.8|Συνθετική Ανάλυση Κώδικα\n3.4.3905.6|Συνθετικές Βάσεις\n'
        '#Υ|Υπολογιστικά Συστήματα\n3.4.3906.8|Συνθετικοί Επεξεργαστές\n#Κ|Κορμός 6ου–7ου εξαμήνου\n3.7.3902.7|Συνθετικός Κορμός\n`;')
HEAD = ('period_id,source_year,date,time,course,source_title,semester,category,flow,note,source_id,'
        'source_page,source_cell_id,source_date,source_time,date_status\n')
ATLAS = HEAD + 'winter,2027,18/01/2027,08:30,Συνθετικοί Μεταγλωττιστές,Συνθετικοί Μεταγλωττιστές,8,Ροή,Λ,,s1,1,c1,,,official\n'
ANSWER = '```markdown\n## Θέμα 1\nΝα βρεθεί το $\\int_0^1 x\\,dx$.\n```'


def seed(root):
    from desmou.sync import SOURCES, PublicCache, git_hash
    from tools.pdf_e2e import seed_pdf

    class Ctx:
        def checkpoint(self, progress=None):
            pass

        def commit(self, action):
            action()
    cache = PublicCache(root)
    manifest = {k: {'commit': 'a' * 40, 'tree': 'b' * 40, 'etag': None, 'entries': []} for k in SOURCES}
    for kind, value in (('flow', FLOW), ('atlas', ATLAS)):
        data = value.encode()
        sha = git_hash(data)
        cache.put(sha, data, Ctx())
        manifest[kind]['entries'] = [{'path': SOURCES[kind][1], 'type': 'blob', 'mode': '100644', 'sha': sha, 'size': len(data)}]
    cache.publish(cache.head()[0], manifest, Ctx())
    return seed_pdf(root)  # alpha, beta cached; missing not cached


STAR = '#courses .row-star[data-favorite-course="%s"]'
OPACITY = '([sel, value]) => { const e = document.querySelector(sel); return !!e && getComputedStyle(e).opacity === value; }'


def u1_stars(page, out):
    """U1 (USER D271, D272): the star in every row of the list and the map (☆ on hover and
    keyboard focus, ★ always), one click, the same setting; the «★ Αγαπημένα» chip."""
    from playwright.sync_api import expect
    favourites = lambda: page.evaluate('() => settingsValue.course_list.favorites')
    ids = page.evaluate('() => Object.fromEntries(data.courses.map(c => [c.title, c.id]))')
    comp, code = ids['Συνθετικοί Μεταγλωττιστές'], ids['Συνθετική Ανάλυση Κώδικα']
    chip = page.locator('#cm-fav')
    expect(chip).to_have_text('★ Αγαπημένα')
    expect(chip).to_have_attribute('title', 'Κανένα αγαπημένο ακόμα: σημείωσε ένα με το ☆ δίπλα σε ένα μάθημα')
    page.locator('.cm-cell[data-cm-key="Λ|8"]').click()
    expect(page.locator('#courses .course-row')).to_have_count(2)
    require(page.locator('#courses .course-row').evaluate_all(
        'rs => rs.every(r => r.children.length === 2 && r.children[0].dataset.cmCourse && r.children[1].classList.contains("row-star"))'), 'each row: its course, then its star')
    star = page.locator(STAR % comp)
    expect(star).to_have_attribute('aria-pressed', 'false')
    expect(star).to_have_attribute('aria-label', 'Αγαπημένο: Συνθετικοί Μεταγλωττιστές')
    expect(star).to_have_text('☆')
    # An engine that reports no hover (as a touch screen does; headless Firefox in the CI) shows every star
    # all the time, by design (@media (hover:none)); one with hover shows an empty star on hover only.
    out['u1_hover'] = page.evaluate("matchMedia('(hover: hover)').matches")
    page.mouse.move(1400, 890)  # the pointer away
    if out['u1_hover']:
        wait_js(page, OPACITY, [STAR % comp, '0'], timeout=3000)  # an empty star is not shown
        page.locator('#courses button[data-cm-course="%s"]' % comp).hover()
    wait_js(page, OPACITY, [STAR % comp, '1'], timeout=3000)  # shown on hover, or always without hover
    start = time.perf_counter()
    star.click()
    wait_js(page, '(id) => settingsValue.course_list.favorites.includes(id)', comp)
    out['star_click_to_saved_ms'] = round((time.perf_counter() - start) * 1000, 1)
    expect(page.locator(STAR % comp)).to_have_attribute('aria-pressed', 'true')
    expect(page.locator(STAR % comp)).to_have_text('★')
    page.mouse.move(1400, 890)
    wait_js(page, OPACITY, [STAR % comp, '1'], timeout=3000)  # a favourite's star is always shown
    expect(chip).to_have_text('★ Αγαπημένα · 1')
    # Keyboard: Tab from a course reaches its star, which is then shown; Enter marks it and the
    # focus stays on that course's star after the list is redrawn.
    page.locator('#courses button[data-cm-course="%s"]' % code).focus()
    page.keyboard.press('Tab')
    require(page.evaluate('() => document.activeElement.dataset.favoriteCourse') == code, 'Tab reaches the row star')
    wait_js(page, OPACITY, [STAR % code, '1'], timeout=3000)
    page.keyboard.press('Enter')
    wait_js(page, '(id) => settingsValue.course_list.favorites.includes(id)', code)
    wait_js(page, '(id) => document.activeElement?.dataset?.favoriteCourse === id && document.activeElement.isConnected', code, timeout=3000)
    expect(chip).to_have_text('★ Αγαπημένα · 2')
    require(sorted(favourites()) == sorted([comp, code]), 'favourites %r' % favourites())
    # The chip: only favourites, in one click; a star taken off there leaves the list.
    page.locator('#cm-clear').click()
    chip.click()
    expect(chip).to_have_attribute('aria-pressed', 'true')
    expect(page.locator('#courses button[data-cm-course]')).to_have_count(2)
    page.locator(STAR % code).focus()
    page.keyboard.press('Space')
    expect(page.locator('#courses button[data-cm-course]')).to_have_count(1)
    expect(chip).to_have_text('★ Αγαπημένα · 1')
    wait_js(page, '(id) => document.activeElement?.dataset?.favoriteCourse === id', comp, timeout=3000)  # the focus moved to the list's star left
    chip.click()
    # Nothing chosen: the map lists «Τα αγαπημένα σου», each with its star.
    expect(page.locator('#courses .course-group', has_text='Τα αγαπημένα σου')).to_be_visible()
    expect(page.locator(STAR % comp)).to_have_attribute('aria-pressed', 'true')
    out['u1_favourites'] = len(favourites())
    return comp


def u1_large_map(page, comp):
    """U1 in the large map: a chip's star is the same setting as the left list's."""
    from playwright.sync_api import expect
    big = page.locator('.cm-panel')
    cell = big.locator('.cm-big-cell[data-cm-row="Λ"][data-cm-sem="8"]')
    expect(cell.locator('.cm-chip-row')).to_have_count(2)
    star = cell.locator('.row-star[data-favorite-course="%s"]' % comp)
    expect(star).to_have_attribute('aria-pressed', 'true')
    star.click()  # off, from the large map
    wait_js(page, '(id) => !settingsValue.course_list.favorites.includes(id)', comp)
    expect(cell.locator('.row-star[data-favorite-course="%s"]' % comp)).to_have_attribute('aria-pressed', 'false')
    expect(page.locator('#courses .course-row')).to_have_count(0)  # the left list follows: no favourite left
    expect(page.locator('#cm-fav')).to_have_text('★ Αγαπημένα')


def run(browser, server, root, refs):
    from playwright.sync_api import expect
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block', permissions=clipboard_permissions())
    page = context.new_page()
    page.set_default_timeout(15000)
    errors, foreign = [], []
    origin = urlsplit(server.origin)
    page.on('request', lambda r: foreign.append(r.url[:40]) if foreign_request(r.url, origin) else None)
    page.on('pageerror', lambda e: errors.append(str(e)))
    opened, links = [], []
    server.inbox.revealer = opened.append
    server.opener = links.append
    out = {}
    try:
        page.goto(server.origin + '/#' + server.secret + ':el')
        expect(page.locator('#state')).to_have_text('Φορτώθηκε η τοπική cache')
        wait_js(page, '() => settingsLoaded === true && orgLoaded === true')
        # The map is the default view; nothing chosen: a hint and the total, no long list.
        expect(page.locator('#cm-view-map')).to_have_attribute('aria-pressed', 'true')
        expect(page.locator('.cm-grid')).to_be_visible()
        require(page.locator('#courses button[data-cm-course]').count() == 0, 'no list while nothing is chosen')
        cell = page.locator('.cm-cell[data-cm-key="Λ|8"]')
        expect(cell).to_have_text('2')
        start = time.perf_counter()
        cell.click()
        expect(page.locator('#courses button[data-cm-course]')).to_have_count(2)
        out['cell_to_list_ms'] = round((time.perf_counter() - start) * 1000, 1)
        expect(page.locator('#courses .course-group')).to_have_text(['8ο εξάμηνο'])
        expect(cell).to_have_attribute('aria-pressed', 'true')
        page.locator('.cm-cell[data-cm-key="Υ|8"]').click(modifiers=['Control'])
        expect(page.locator('#courses button[data-cm-course]')).to_have_count(3)
        page.locator('.cm-cell[data-cm-key="Λ|6"]').click()
        expect(page.locator('#courses button[data-cm-course]')).to_have_count(1)
        page.locator('.cm-cell[data-cm-key="Λ|6"]').click()  # the same cell again clears
        require(page.locator('#courses button[data-cm-course]').count() == 0, 'cleared')
        # Keyboard: one tab stop; the arrow keys move between cells.
        page.locator('.cm-cell[data-cm-key="Λ|8"]').focus()
        page.keyboard.press('ArrowUp')
        require(page.evaluate('document.activeElement.dataset.cmKey') == 'Υ|8', 'ArrowUp moves to the row above')
        page.keyboard.press('Enter')
        expect(page.locator('#courses button[data-cm-course]')).to_have_count(1)
        require(page.evaluate('document.activeElement.dataset.cmKey') == 'Υ|8', 'focus stays on the cell after a redraw')
        page.locator('#cm-clear').click()
        favourite = u1_stars(page, out)  # U1 (D272)
        # Exam Atlas filters and search (greeklish).
        page.locator('#cm-filters .cm-pill', has_text='4ο').click()
        expect(page.locator('#courses button[data-cm-course]')).to_have_count(page.evaluate(
            '() => data.courses.reduce((n, c) => n + c.semesters.filter(s => s === 7 || s === 8).length, 0)'))  # 4th year: under each semester
        page.locator('#cm-clear').click()
        page.locator('#query').fill('metaglot')
        expect(page.locator('#courses button[data-cm-course]')).to_have_count(1)
        page.locator('#query').fill('')
        # The list is the secondary view, a private setting kept after a reload.
        page.locator('#cm-view-list').click()
        wait_js(page, "() => settingsValue.course_list.view === 'list'")
        expect(page.locator('#cm-map')).to_be_hidden()
        require(page.locator('#courses button[data-cm-course]').count() == page.evaluate('data.courses.length'), 'the list shows every course')
        page.goto(server.origin + '/#' + server.secret + ':el')  # a new page load (the fragment is removed after the first)
        wait_js(page, '() => settingsLoaded === true && orgLoaded === true && !!data?.snapshot')
        expect(page.locator('#cm-view-list')).to_have_attribute('aria-pressed', 'true')
        page.locator('#cm-view-map').click()
        wait_js(page, "() => settingsValue.course_list.view === 'map'")
        # The large map: course names in the cells; a chip opens the course.
        page.locator('#cm-large').click()
        big = page.locator('.cm-panel')
        expect(big.locator('.cm-big-cell[data-cm-row="Λ"][data-cm-sem="8"] .cm-chip')).to_have_count(2)
        u1_large_map(page, favourite)  # U1 (D272)
        big.locator('.cm-chip', has_text='Συνθετικός Κορμός').click()
        expect(page.locator('.panel h2', has_text='Συνθετικός Κορμός').first).to_be_visible()
        # The synthetic PDF course: rename with the form.
        page.locator('#query').fill('synthetic pdf')
        page.locator('#courses button[data-cm-course]').first.click()
        files = page.locator('.org-files').last
        expect(files.locator('.org-file')).to_have_count(3)
        files.locator('.org-file', has_text='alpha.pdf').locator('[data-org-edit]').click()
        form = files.locator('.org-form')
        form.locator('[data-org-field="name"]').fill('Θέμα Φεβρουάριος.pdf')
        form.get_by_role('button', name='Αποθήκευση').click()
        expect(page.locator('.org-files').last.locator('.org-name', has_text='Θέμα Φεβρουάριος.pdf')).to_be_visible()
        item = page.evaluate('() => orgValue.items[0]')
        require(item['name'] == 'Θέμα Φεβρουάριος.pdf' and item['path'] == refs[0]['path'], 'rename saved: %r' % item)
        # Drag and drop: beta onto another course in the left panel, then Undo.
        page.locator('#query').fill('συνθετικός κορμός')
        target = page.locator('#courses button[data-cm-course]').first
        page.locator('.org-files').last.locator('.org-file', has_text='beta.pdf').drag_to(target)
        expect(page.locator('#org-toast')).to_contain_text('Μετακινήθηκε: Συνθετικός Κορμός')
        require(page.evaluate('() => orgValue.items.length') == 2, 'move saved')
        expect(page.locator('.org-away')).to_contain_text('beta.pdf → Συνθετικός Κορμός')
        page.locator('#org-toast').get_by_role('button', name='Αναίρεση').click()
        wait_js(page, '() => orgValue.items.length === 1')
        # Drag onto a year/period of the course page: a new year needs the form; an existing
        # group is a drop target (here the matrix row of 2026 → the year stays, the period too).
        page.locator('.org-files').last.locator('.org-file', has_text='beta.pdf').drag_to(page.locator('th[data-org-year="2026"]').last)
        page.wait_for_timeout(300)
        require(page.evaluate('() => orgValue.items.length') == 1, 'dropping on its own year changes nothing')
        # The Organize view: the change and the git mv proposal.
        page.locator('#organize').click()
        expect(page.locator('#org-proposal')).to_contain_text("git mv '%s' '1o_Εξάμηνο/DesMou_Synthetic_PDF/2026/KΑΝ/Θέμα Φεβρουάριος.pdf'" % refs[0]['path'])
        page.locator('#org-copy').click()
        if chromium():  # USER D257: the clipboard is read back only where the test library may
            require('git mv' in page.evaluate('navigator.clipboard.readText()'), 'proposal copied')
        page.locator('#org-open-all').click()
        expect(page.locator('#org-message')).to_contain_text('Άνοιξε:')
        base = Path(root) / 'Μαθήματα'
        require(opened == [base], 'the base folder opened: %r' % opened)
        copies = sorted(str(p.relative_to(base)) for p in base.rglob('*.pdf'))
        require(copies == ['1ο εξάμηνο/DesMou Synthetic PDF/Θέματα/2026/ΚΑΝ/beta.pdf', '1ο εξάμηνο/DesMou Synthetic PDF/Θέματα/2026/ΚΑΝ/Θέμα Φεβρουάριος.pdf'],
                'course folder copies: %r' % copies)
        # ChatGPT: the folder of the file, the instructions, the pasted answer as a solution.
        page.locator('.dock-tab', has_text='DesMou Synthetic PDF').first.click()
        row = page.locator('.org-files').last.locator('.org-file', has_text='beta.pdf')
        row.locator('[data-org-gpt]').click()
        gpt = page.locator('.org-gpt')
        gpt.get_by_role('button', name='📁 Άνοιγμα φακέλου με το αρχείο').click()
        expect(gpt.locator('.org-msg')).to_contain_text('Άνοιξε:')
        require(opened[-1] == base / '1ο εξάμηνο/DesMou Synthetic PDF/Θέματα/2026/ΚΑΝ', 'the folder of the file opened: %r' % opened[-1])
        gpt.get_by_role('button', name='↗ Άνοιγμα ChatGPT').click()
        gpt.get_by_role('button', name='📋 Αντιγραφή οδηγιών').click()
        expect(gpt.locator('.org-msg')).to_have_text('Αντιγράφηκε')
        if chromium():  # USER D257: the clipboard is read back only where the test library may
            require('Μετάτρεψε το συνημμένο αρχείο' in page.evaluate('navigator.clipboard.readText()'), 'instructions copied')
        gpt.locator('textarea').fill(ANSWER)
        gpt.get_by_role('button', name='Δημιουργία λύσης Markdown').click()
        expect(page.locator('.dock-tab', has_text='✎ beta')).to_have_count(1)
        doc = page.evaluate("() => docsList.documents.find(d => d.title === 'beta')")
        require(doc and doc['statement'] == {'path': refs[1]['path'], 'blob': refs[1]['blob']}, 'the exam file is the statement: %r' % doc)
        text = (Path(root) / 'private/documents' / doc['id'] / 'main.md').read_text(encoding='utf-8')
        require(text.startswith('> Από ChatGPT (μετατροπή), μη ελεγμένο') and '## Θέμα 1' in text and '```' not in text, 'pasted text: %r' % text[:120])
        # D126: course -> Forum links pasted as lines, shown before saving (nothing fetched).
        page.locator('#forum').click()
        card = page.locator('.forum-root')
        card.locator('.forum-map-input').fill('Συνθετικοί Μεταγλωττιστές | https://shmmy.ntua.gr/forum/viewforum.php?f=901\n'
                                              'Άγνωστο | https://shmmy.ntua.gr/forum/viewforum.php?f=902\nΣυνθετικός Κορμός | https://example.org/x')
        card.get_by_role('button', name='Εμφάνιση αντιστοιχίσεων').click()
        expect(card).to_contain_text('1 αντιστοιχίστηκαν · 1 χωρίς μάθημα · 1 δεν είναι σύνδεσμος του Forum')
        require(page.evaluate('() => Object.keys(settingsValue.forum.courses).length') == 0, 'nothing saved before the click')
        card.get_by_role('button', name='Αποθήκευση 1 συνδέσμων').click()
        wait_js(page, '() => Object.values(settingsValue.forum.courses).includes("https://shmmy.ntua.gr/forum/viewforum.php?f=901")')
        expect(card.locator('.forum-course', has_text='Συνθετικοί Μεταγλωττιστές')).to_be_visible()
        card.get_by_role('button', name='📋 Αντιγραφή αντιστοίχισης').click()
        if chromium():  # USER D257: the clipboard is read back only where the test library may
            require('Συνθετικοί Μεταγλωττιστές | https://shmmy.ntua.gr/forum/viewforum.php?f=901' in page.evaluate('navigator.clipboard.readText()'), 'mapping copied')
        deadline = time.monotonic() + 5
        while not links and time.monotonic() < deadline:
            time.sleep(0.05)
        require(links == ['https://chatgpt.com/'], 'ChatGPT opened only through the fixed guide: %r' % links)
        require(not errors, 'page errors %r' % errors[:3])
        require(not foreign, 'non-local requests %r' % foreign[:3])
        # D208: every sidebar, toolbar and course-page button has its own colour and a symbol that
        # does not change its accessible name; no label overflows, in English or Greek.
        look = page.evaluate('''() => {
            const nav = [...document.querySelectorAll('aside nav button')];
            const info = b => ({id: b.id, accent: getComputedStyle(b).getPropertyValue('--accent').trim(),
                                icon: getComputedStyle(b, '::before').content, over: b.scrollWidth > b.clientWidth + 1});
            return {nav: nav.map(info), course: [...document.querySelectorAll('.course-context > button')].map(info)};
        }''')
        require(len(look['nav']) == 15 and all(x['icon'] not in ('none', 'normal', '') for x in look['nav']), 'sidebar symbols %r' % look['nav'])  # 15: D216 ✨
        require(len({x['accent'] for x in look['nav']}) == 15, 'one colour per sidebar button %r' % [x['accent'] for x in look['nav']])
        require(not any(x['over'] for x in look['nav'] + look['course']), 'no label overflows %r' % look)
        # The accessible name as Chromium computes it (its accessibility tree, not the test library's own
        # name algorithm, which differs between Playwright versions): the symbol is not part of it.
        text = page.evaluate('() => Object.fromEntries([...document.querySelectorAll("aside nav button")].map(b => [b.id, b.textContent.trim()]))')
        names = dict(text)
        cdp = None
        if chromium():  # USER D257: Chromium's own accessibility tree (DevTools protocol), Chromium only
            cdp = page.context.new_cdp_session(page)
            root = cdp.send('DOM.getDocument', {'depth': 0})['root']['nodeId']
            for b in look['nav']:
                node = cdp.send('DOM.querySelector', {'nodeId': root, 'selector': '#' + b['id']})['nodeId']
                ax = cdp.send('Accessibility.getPartialAXTree', {'nodeId': node, 'fetchRelatives': False})['nodes']
                names[b['id']] = next((n.get('name', {}).get('value') for n in ax if n.get('role', {}).get('value') == 'button'), None)
        require(names == text and names.get('chat') == 'Chat' and names.get('features') in ('What DesMou does', 'Τι κάνει το DesMou'), 'the symbol is not part of the name %r %r' % (names, text))
        require(page.evaluate('() => document.getElementById("features").title') == text['features'], 'the features button has its words as tooltip')
        if cdp:
            cdp.detach()
        # D212: the logo, the tabs and the toolbar share the dark bar; the toolbar's buttons show a symbol,
        # keep their words as accessible name and tooltip, and nothing in the bar overflows or wraps.
        bar = page.evaluate('''() => {
            const h = document.querySelector('header'), r = h.getBoundingClientRect();
            const kids = [...h.querySelectorAll('.toolbar>button, .toolbar summary, #exit')];
            return {strip: !!h.querySelector('#strip'), toolbar: !!h.querySelector('.toolbar'), height: r.height,
                    text: h.querySelector('.brand .brand-word').textContent, words: h.textContent.includes('Open Engineering Workspace'),
                    desmou: getComputedStyle(h.querySelector('.brand .brand-k')).display,  // D3: shown only in «Νέα»
                    tips: kids.map(b => [b.id, b.title, b.textContent.trim()]),
                    outside: kids.filter(b => { const k = b.getBoundingClientRect(); return k.right > r.right + 1 || k.bottom > r.bottom + 1; }).map(b => b.id)};
        }''')
        require(bar['strip'] and bar['toolbar'] and bar['height'] == 60 and bar['text'] == 'DesMou' and bar['desmou'] == 'none' and not bar['words'], 'header %r' % bar)
        require(all(t and t == w for _, t, w in bar['tips']) and len(bar['tips']) >= 6 and not bar['outside'], 'header buttons %r' % bar)
        require(page.locator('header #discovery-launch').is_visible() and page.locator('#strip [data-strip="workspace"]').is_visible(), 'header controls visible')
        out.update(folder_opens=len(opened), organize_items=page.evaluate('() => orgValue.items.length'))
        return out
    finally:
        context.close()


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources
    with tempfile.TemporaryDirectory(prefix='desmou-coursemap-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        refs = seed(root)
        browser = launch_engine(playwright)
        try:
            with running_server(root) as server:
                result = run(browser, server, root, refs)
        finally:
            browser.close()
    print(json.dumps({'coursemap_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'controlled offline', **result}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
