"""Developer-only Chromium acceptance of the GitHub workflow view (T008/T009, USER D135), headless,
against a FAKE GitHub (tools.fake_github, MOCK on a loopback address) — not github.com, not
evidence of a real integration. Checks, all through the page: the sandbox settings; sign-in with a
device code (the code shown, approved on the fake); a Markdown solution document's "Submit" button
opening the view; choosing its PDF; the preview of every file that becomes public; consent;
"Prepare" and "Send" (a pull request on the fake with the PDF and the source); signing in as the
two reviewers and the coordinator in turn and approving the same revision; the state and the
confirmation key; the publication (merge); the Forum post text with the key; the key check
(valid, and invalid after a change of one character). No page errors, and the page makes no
request to anywhere but DesMou (GitHub is called only by the backend).
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import hashlib
import json
import os
import re
import tempfile
from urllib.parse import quote, urlsplit

from tools.browser_e2e import foreign_request, require, running_server
from tools.e2e_wait import wait_js
from tools.fake_github import FakeGitHub

REPO = 'Org/Sandbox'
PDF = b'%PDF-1.7\n% synthetic solution for the workflow check\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n'
FOLDER = '3ο_Εξάμηνο/Σήματα_και_Συστήματα/2025/ΚΑΝ'


def sign_in(page, fake, login):
    from playwright.sync_api import expect
    view = page.locator('[data-wf-root]')
    out = view.locator('[data-wf-account]')
    if out.get_by_role('button', name='Αποσύνδεση').count():
        out.get_by_role('button', name='Αποσύνδεση').click()
    out.locator('[data-wf-signin]').click()
    code = out.locator('[data-wf-code]')
    expect(code).to_have_text(re.compile(r'^[0-9A-F]{4}-[0-9A-F]{4}$'))
    fake.approve_device(code.text_content(), login)
    expect(out).to_contain_text('Συνδεδεμένος ως @' + login, timeout=20000)


FOLDER_FORK = '3ο_Εξάμηνο/Σήματα_και_Συστήματα/2025/ΕΠΑΝ'


def fork_route(page, server, fake, view):
    """D387 (slice G1): a person without a role (Newbie) sends a solution through their own fork. The steps are shown in
    Greek and tick themselves (the person's clicks on GitHub are the fake's `fork` and `install_app`); nothing is written
    to any repository while a step is missing; then the pull request comes from the fork, and is read from there."""
    from playwright.sync_api import expect
    opened = server.opener.__self__
    repo, base = fake.repos['org/sandbox'], len(fake.calls)
    writes = lambda: [c for c in fake.calls[base:] if c[0] != 'GET' and c[1].startswith('/repos/')]  # only what this route did
    settings = view.locator('.wf-settings')
    settings.locator('summary').click()
    settings.get_by_label('Όνομα του GitHub App (αυτό που φαίνεται στο github.com/apps/<όνομα>· το δίνει ο ιδιοκτήτης)').fill('desmou-test-app')
    settings.get_by_role('button', name='Αποθήκευση').click()
    expect(view.locator('[data-wf-message]')).to_have_text('Αποθηκεύτηκε.')
    sign_in(page, fake, 'Newbie')
    course = page.evaluate("folder => data.folders.find(f => f.path === folder).course_id", FOLDER_FORK)
    page.evaluate("() => workspaceOpen('docs')")
    form = page.locator('.docs-new:visible')
    form.locator('select').first.select_option(course)
    form.locator('select').nth(1).select_option('2025\nresit')
    form.locator('[data-docs-import]').click()
    dialog = page.locator('dialog.docs-import[open]')
    title = 'Σήματα 2025 ΕΠΑΝ θέμα 2'
    body = '# Λύση του δεύτερου θέματος\n\n$R=1$\n\n![Σχήμα](figures/R.png)\n\n<script>untrusted text</script>\n'
    dialog.locator('input[type=file]').set_input_files({'name': title + '.md', 'mimeType': 'text/markdown', 'buffer': body.encode()})
    dialog.get_by_label('Θέμα (προαιρετικά)').fill('2')
    dialog.get_by_role('button', name='Άνοιγμα ως πρόχειρο').click()
    expect(dialog).to_have_count(0)
    wait_js(page, "(title) => docsList?.documents.some(d => d.title === title && docsEditors.get(d.id)?.ui?.ta)", title)
    doc = page.evaluate("title => docsList.documents.find(d => d.title === title)", title)
    require((doc['course_id'], doc['year'], doc['period'], doc['problem']) == (course, '2025', 'resit', '2'), 'imported exam identity')
    from tools.annotations_e2e import png
    page.evaluate("([id, image]) => docsAddImage(docsEditors.get(id),new File([new Uint8Array(image)], 'R.png',{type:'image/png'}))",
                  [doc['id'], list(png(16, 16))])
    editor = page.locator('.docs-editor-panel:visible', has_text=title)
    expect(editor.locator('[data-docs-source="main.md"]')).to_have_value(body)
    editor.locator('[data-wf-submit]').click()
    view = page.locator('[data-wf-root]')
    card = view.locator('[data-wf-submit-card]')
    expect(card.locator('select').first).to_have_value(doc['id'])
    expect(card.locator('[data-wf-folder]')).to_have_value(FOLDER_FORK)
    card.locator('[data-wf-preview]').click()
    names = card.locator('[data-wf-files] tr td:first-child')
    expect(names).to_have_text([FOLDER_FORK + '/lysi_2/' + f for f in ('figures/R.png', 'main.md', 'desmou.json')])
    card.locator('[data-wf-consent]').check()
    card.locator('[data-wf-prepare]').click()
    item = view.locator('[data-wf-outbox] .wf-row', has_text=title)
    expect(item).to_contain_text('έτοιμο, δεν στάλθηκε')
    # Step 1 is the person's: the box says so, in plain Greek, and sending changes nothing on GitHub.
    route = view.locator('[data-wf-route]')
    expect(route).to_have_attribute('data-wf-route', 'fork')
    expect(route).to_contain_text('Αποστολή μέσω του δικού σου fork')
    expect(route).to_contain_text('Δεν έχεις ρόλο στο sandbox')
    expect(route.locator('[data-wf-route-step="1"]')).to_have_attribute('data-done', '')
    expect(route.locator('[data-wf-open-install]')).to_be_disabled()
    page.screenshot(path=os.path.join(tempfile.gettempdir(), 'desmou-workflow-fork-1.png'), full_page=True)
    item.locator('[data-wf-send]').click()
    expect(view.locator('[data-wf-message]')).to_have_text('Φτιάξε πρώτα το δικό σου fork του Org/Sandbox στο GitHub και μετά ξαναπάτα την αποστολή')
    require(not writes(), 'nothing was written while the fork was missing: %r' % writes())
    before = len(opened)
    route.locator('[data-wf-open-fork]').click()
    for _ in range(50):
        if len(opened) > before:
            break
        page.wait_for_timeout(100)
    require(opened[before:] == [fake.base + '/' + REPO + '/fork'], 'the Fork page %r' % opened[before:])
    # The person presses «Create fork» on GitHub: the step ticks by itself (the page asks again every few seconds).
    fork = fake.fork(REPO, 'Newbie')
    expect(route).to_have_attribute('data-wf-route', 'install', timeout=15000)
    expect(route.locator('[data-wf-route-step="1"]')).to_have_attribute('data-done', '1')
    expect(route.locator('[data-wf-open-install]')).to_be_enabled()
    item.locator('[data-wf-send]').click()
    expect(view.locator('[data-wf-message]')).to_have_text('Εγκατάστησε το GitHub App στο fork σου Newbie/Sandbox και μετά ξαναπάτα την αποστολή')
    require(not writes(), 'nothing was written while the App was not on the fork: %r' % writes())
    before = len(opened)
    route.locator('[data-wf-open-install]').click()
    for _ in range(50):
        if len(opened) > before:
            break
        page.wait_for_timeout(100)
    require(opened[before:] == [fake.base + '/apps/desmou-test-app/installations/new'], 'the installation page %r' % opened[before:])
    page.screenshot(path=os.path.join(tempfile.gettempdir(), 'desmou-workflow-fork-2.png'), full_page=True)
    fake.install_app(fork.full_name)  # «Install» on GitHub
    route.get_by_role('button', name='Έλεγχος ξανά').click()
    expect(route).to_have_attribute('data-wf-route', 'ready')
    expect(route).to_contain_text('Όλα έτοιμα: η λύση σου θα σταλεί από το fork σου, Newbie/Sandbox.')
    page.screenshot(path=os.path.join(tempfile.gettempdir(), 'desmou-workflow-fork-3.png'), full_page=True)
    item.locator('[data-wf-send]').click()
    expect(item).to_contain_text('pull request #2')
    expect(item).to_contain_text('από το fork Newbie/Sandbox')
    pull = repo.pulls[1]
    branch = pull['head_ref']
    require((pull['author'], pull['head_repo']) == ('Newbie', 'Newbie/Sandbox') and branch in fork.refs and branch not in repo.refs,
            'the pull request comes from the fork: %r' % ((pull['author'], pull['head_repo'], sorted(fork.refs), sorted(repo.refs)),))
    require(any(c == ('POST', '/repos/Newbie/Sandbox/merge-upstream') for c in fake.calls), 'the fork was brought up to date')
    require(not [c for c in writes() if c[1].startswith('/repos/Org/Sandbox/git/')], 'nothing written to the sandbox itself: %r' % writes())
    files = sorted(fork.trees[fork.commits[fork.refs[branch]]['tree']])
    require(FOLDER_FORK + '/lysi_2.pdf' not in files and FOLDER_FORK + '/lysi_2/main.md' in files, 'Markdown-only solution in the fork: %r' % files)
    # A reviewer sees where the submission comes from, and approves a head that lives in the fork.
    sign_in(page, fake, 'RevA')
    view.locator('[data-wf-review]').get_by_role('button', name='Ανανέωση').first.click()
    row = view.locator('[data-wf-pull="2"]')
    expect(row).to_contain_text('από το fork Newbie/Sandbox')
    row.get_by_role('button', name='Άνοιγμα').click()
    detail = view.locator('[data-wf-detail="2"]')
    detail.locator('[data-wf-review-markdown]').click()
    reader = page.locator('dialog[data-wf-markdown][open]')
    expect(reader.locator('article h1')).to_have_text('Λύση του δεύτερου θέματος')
    wait_js(page, "() => document.querySelector('[data-wf-markdown] img.md-figure')?.naturalWidth === 16")
    reader.get_by_role('button', name='Κλείσιμο λύσης').click()
    detail.locator('[data-wf-approve]').click()
    expect(detail).to_contain_text('@RevA · APPROVED')
    expect(detail).to_contain_text('από το fork Newbie/Sandbox')
    page.screenshot(path=os.path.join(tempfile.gettempdir(), 'desmou-workflow-fork-4.png'), full_page=True)
    return 'steps shown in Greek and ticking by themselves, nothing written until they are done; pull request #2 from Newbie/Sandbox, read and approved there'


def published_view(page, server, fake, view, root):
    """USER 08/12/2026 (D401): what other people have published, read without any sign-in, filtered, opened in the PDF
    viewer through the bounded public cache (never the private store), and the exam's folder on GitHub. MOCK GitHub."""
    from playwright.sync_api import expect
    from tools.pdftools_e2e import text_pdf
    opened = server.opener.__self__
    other = '5ο_Εξάμηνο/Ηλεκτρομαγνητισμός/2024/ΕΠΑΝ'
    solution = text_pdf([[(72, 700, 14, 'Published solution of somebody else')]])
    statement = text_pdf([[(72, 700, 14, 'Statement')]])
    fake.put_file(REPO, other + '/thema.pdf', statement, 'Other')
    fake.put_file(REPO, other + '/lysi_2.pdf', solution, 'Other')
    fake.put_file(REPO, other + '/lysi_2/main.md', b'# solution', 'Other')
    fake.put_file(REPO, 'README.md', b'# sandbox', 'Owner')
    page.locator('#github').click()
    require(page.evaluate('() => wf.status.account.signed_in') is False, 'the list is read signed out')
    card = view.locator('[data-wf-published]')
    card.get_by_role('button', name='Ανανέωση').click()
    exams = card.locator('[data-wf-exam]')
    expect(exams).to_have_count(2)  # the one the merge published + the one of somebody else
    # D404: a group per course (its round letter, the semester above the course's name), a tile per exam (the year, the period).
    expect(card.locator('.wf-pub-group h4')).to_have_text(['Σήματα και Συστήματα', 'Ηλεκτρομαγνητισμός'])
    expect(card.locator('.wf-pub-names > small')).to_have_text(['3ο Εξάμηνο', '5ο Εξάμηνο'])
    expect(card.locator('.wf-pub-ghead > .wf-av')).to_have_text(['Σ', 'Η'])
    expect(card).to_contain_text('Λύσεις: 2 · εξετάσεις: 2')
    expect(card.locator('[data-wf-exam="%s"] .wf-pub-when' % other)).to_have_text('2024ΕΠΑΝ')
    size = re.compile(r'^[0-9]+ KB$')
    expect(card.locator('[data-wf-exam="%s"] .wf-file-solution > small' % other)).to_have_text([size, size])
    card.screenshot(path=os.path.join(tempfile.gettempdir(), 'desmou-workflow-published-list.png'))
    # The filter ignores accents and case, says when nothing matches, and the count follows it.
    flt = card.locator('[data-wf-pub-filter]')
    flt.fill('ΗΛΕΚΤΡΟΜΑΓΝΗΤΙΣΜΟΣ')
    expect(exams).to_have_count(1)
    expect(card).to_contain_text('Λύσεις: 1 · εξετάσεις: 1')
    flt.fill('zzz')
    expect(card).to_contain_text('Τίποτα δεν ταιριάζει με το φίλτρο.')
    flt.fill('2025')
    expect(exams).to_have_count(1)
    expect(card.locator('[data-wf-exam="%s"]' % FOLDER)).to_be_visible()
    flt.fill('')
    expect(exams).to_have_count(2)
    # A too large tree is said to be incomplete.
    repo = fake.repos['org/sandbox']
    repo.truncate_at = 1
    card.get_by_role('button', name='Ανανέωση').click()
    expect(card).to_contain_text('η λίστα είναι ελλιπής')
    repo.truncate_at = None
    card.get_by_role('button', name='Ανανέωση').click()
    expect(card).not_to_contain_text('η λίστα είναι ελλιπής')
    # The folder on GitHub: a fixed page of the last list, never an address the page sends.
    row = card.locator('[data-wf-exam="%s"]' % other)
    before = len(opened)
    row.get_by_role('button', name='Στο GitHub').click()
    wait_js(page, '() => !wf.busy')
    for _ in range(50):
        if len(opened) > before:
            break
        page.wait_for_timeout(100)
    require(opened[before:] == [fake.base + '/' + REPO + '/tree/main/' + quote(other, safe='/')], 'folder page %r' % opened[before:])
    row.get_by_role('button', name='Markdown · Πρόβλημα 2').click()
    reader = page.locator('dialog[data-wf-markdown][open]')
    expect(reader.locator('article h1')).to_have_text('solution')
    reader.get_by_role('button', name='Κλείσιμο λύσης').click()
    expect(reader).to_have_count(0)
    # The PDF of the same solution uses the public cache.
    row.get_by_role('button', name='Λύση · Πρόβλημα 2').click()
    wait_js(page, "() => dockTabs().some(t => t.kind === 'document' && t.ref && /^[0-9a-f]{64}$/.test(t.ref.file || ''))")
    ref = page.evaluate("() => dockTabs().find(t => t.kind === 'document' && t.ref && t.ref.file).ref")
    require(ref['file'] == hashlib.sha256(solution).hexdigest(), 'the ref names the bytes %r' % ref)
    require(ref['name'] == other.replace('_', ' ').replace('/', ' · ') + ' · lysi_2.pdf', 'the viewer title %r' % ref['name'])
    require(server.community.pdf(ref['file']) == solution, 'the public cache holds the checked bytes')
    require(not os.path.exists(os.path.join(root, 'private', 'files', ref['file'])), 'not in the private store')
    from desmou.api.pdf_preview import renderer_missing
    if renderer_missing() is None:
        viewer = page.locator('.panel', has=page.locator('h2', has_text='lysi_2.pdf')).last
        expect(viewer).to_have_attribute('data-pdf-ready', '1:100')
        viewer.screenshot(path=os.path.join(tempfile.gettempdir(), 'desmou-workflow-published-viewer.png'))
        shown = 'rendered in the PDF viewer'
    else:
        shown = 'ref opened (no PDF renderer installed here)'
    page.locator('#github').click()
    expect(view.locator('[data-wf-published]')).to_be_visible()
    # The study action and the statement PDF share the word 'θέμα'. Exercise both on this exam.
    study = row.get_by_role('button', name='Μελέτη θέματος · Πρόβλημα 2', exact=True)
    expect(study).to_have_attribute('data-study-open', other + '/lysi_2/main.md')
    study.click()
    dialog = page.locator('dialog[data-study][open]')
    expect(dialog.locator('header h2')).to_have_text('solution')
    dialog.get_by_role('button', name='Κλείσιμο', exact=True).click()
    expect(page.locator('dialog[data-study]')).to_have_count(0)
    # D404: select the statement by its exact path, independently of its displayed size.
    pdf = row.locator('button[data-wf-open-published="%s/thema.pdf"]' % other)
    expect(pdf).to_have_accessible_name(re.compile(r'^Θέμα\s+[0-9]+ KB$'))
    pdf.click()
    title = other.replace('_', ' ').replace('/', ' · ') + ' · thema.pdf'
    statement_ref = wait_js(page, "title => dockTabs().find(t => t.kind === 'document' && t.ref?.name === title)?.ref", title)
    require(statement_ref['file'] == hashlib.sha256(statement).hexdigest(), 'the published statement bytes')
    page.locator('#github').click()
    # D404: over the 10 MiB of a submission a file is not fetched: its button says so and opens GitHub's own page of it.
    large = '7ο_Εξάμηνο/Μεγάλα_αρχεία/2023/ΣΕΠ'
    fake.put_file(REPO, large + '/lysi.pdf', b'%PDF-1.7\n' + b'0' * (10 * 1024 * 1024), 'Other')
    card.locator('[data-wf-pub-refresh]').click()
    big = card.locator('[data-wf-exam="%s"] [data-wf-big]' % large)
    expect(big).to_contain_text('πάνω από 10 MB: ανοίγει στο GitHub')
    blobs = len([c for c in fake.calls if '/git/blobs/' in c[1]])
    before = len(opened)
    big.click()
    wait_js(page, '() => !wf.busy')
    for _ in range(50):
        if len(opened) > before:
            break
        page.wait_for_timeout(100)
    require(opened[before:] == [fake.base + '/' + REPO + '/blob/main/' + quote(large, safe='/') + '/lysi.pdf'], 'file page %r' % opened[before:])
    require(len([c for c in fake.calls if '/git/blobs/' in c[1]]) == blobs, 'a file over the limit is never fetched')
    # D404: GitHub's rate limit (MOCK of its headers and refusal): the bar says what is left, then the card says until when.
    import time
    from desmou.workflow import github
    fake.anon_limit, fake.anon_used, fake.anon_reset = 2, 0, int(time.time()) + 1800
    card.locator('[data-wf-pub-refresh]').click()
    expect(view.locator('[data-wf-rate]')).to_have_text('GitHub: απομένουν 1 από 2 αναγνώσεις αυτή την ώρα')
    card.locator('[data-wf-pub-refresh]').click()
    expect(view.locator('[data-wf-rate]')).to_have_attribute('data-wf-rate', '0')
    expect(view.locator('[data-wf-rate]')).to_have_class(re.compile(r'wf-empty-rate'))
    calls = len(fake.calls)
    card.locator('[data-wf-pub-refresh]').click()
    expect(card.locator('[data-wf-pub-error]')).to_contain_text('Χωρίς σύνδεση το GitHub δεν δέχεται άλλες αναγνώσεις από αυτό το δίκτυο έως τις')
    expect(card.locator('[data-wf-pub-error]')).to_contain_text('Συνδέσου για να συνεχίσεις τώρα')
    require(len(fake.calls) == calls, 'GitHub said none is left: DesMou did not ask again')
    expect(exams).to_have_count(3)  # the last list stays on the page
    view.locator('[data-wf-bar]').screenshot(path=os.path.join(tempfile.gettempdir(), 'desmou-workflow-bar-limited.png'))
    card.screenshot(path=os.path.join(tempfile.gettempdir(), 'desmou-workflow-published-limited.png'))
    fake.anon_limit = None
    github.rate_forget()
    card.locator('[data-wf-pub-refresh]').click()
    expect(card.locator('[data-wf-pub-error]')).to_have_count(0)
    # The same card in the dark theme (looked at, D404).
    page.evaluate("() => { document.documentElement.dataset.theme = 'dark'; }")
    page.wait_for_timeout(600)  # the buttons' and fields' colour transitions end first
    card.screenshot(path=os.path.join(tempfile.gettempdir(), 'desmou-workflow-published-dark.png'))
    view.locator('[data-wf-bar]').screenshot(path=os.path.join(tempfile.gettempdir(), 'desmou-workflow-bar-dark.png'))
    page.evaluate("() => { document.documentElement.dataset.theme = 'light'; }")
    # The bar's pills take the view to each card.
    view.locator('[data-wf-nav="navReview"]').click()
    wait_js(page, "() => { const r = document.querySelector('[data-wf-review]').getBoundingClientRect(); return r.top >= 0 && r.top < innerHeight; }")
    view.locator('[data-wf-nav="navSettings"]').click()
    wait_js(page, "() => document.querySelector('[data-wf-settings]').open === true")
    view.locator('[data-wf-settings] > summary').click()  # closed again, as the next steps find it
    wait_js(page, "() => document.querySelector('[data-wf-settings]').open === false && wf.settingsOpen === false")
    return ('listed signed out (2 exams, 2 solutions), accent-insensitive filter, truncation notice, folder page, solution %s from the public cache; '
            'statement opened; a file over 10 MiB opens on GitHub and is never fetched; rate limit (MOCK) counted, said and respected' % shown)


def seed_course(root):
    """D407: the synthetic public snapshot gains the Mplas folders of «Σήματα και Συστήματα» (2025, ΚΑΝ), so the course has a page
    whose grid has the cell of FOLDER, as for a course of the real repository (synthetic tree entries only, no upstream bytes)."""
    from desmou.sync import PublicCache
    from tools.synthetic_cache import _Context
    cache = PublicCache(root)
    sid, manifest = cache.head()
    course = FOLDER.rsplit('/', 2)[0]
    manifest['mplas']['entries'] = [{'path': p, 'type': 'tree', 'mode': '040000', 'sha': 'c' * 40, 'size': None}
                                    for p in (course.split('/')[0], course, course + '/2025', FOLDER, FOLDER_FORK)]
    return cache.publish(sid, manifest, _Context())


def course_board(page, server, fake, view, root, key):
    """D407 (USER 09/12/2026, D406 (a)): the solutions repository on the course page, signed out. Drawing the page calls
    nobody; its «Λύσεις» tab reads GitHub once per page load; then the grid's cell of the exam carries «Λύσεις · n»; the tab shows the published solution with its stamp (the same key as the GitHub
    view's), a submission waiting with the reviewer's comment, and one from a fork; the files open in the PDF viewer by a
    press (a submission's from where its head lives); the filters; «Ενημέρωση» reads what changed. MOCK GitHub."""
    from playwright.sync_api import expect
    from tools.pdftools_e2e import text_pdf
    second = text_pdf([[(72, 700, 14, 'Second solution, problem 2')]])
    pull = fake.open_pull(REPO, 'Elena', {FOLDER + '/lysi_2.pdf': second, FOLDER + '/lysi_2/main.md': b'# 2'}, 'Σήματα 2025 θέμα 2')['number']
    fake.add_review(REPO, pull, 'RevB', 'CHANGES_REQUESTED', 'Λείπει η μονάδα μέτρησης στο (β).')
    require(page.evaluate('() => wf.board === null'), 'no board read before a course page is opened')
    course = page.evaluate("() => data.folders.find(f => f.path === %s).course_id" % json.dumps(FOLDER))
    before = len(fake.calls)
    page.evaluate("id => shellOpenCourse(id, 'exams')", course)
    root_ = page.locator('.k-course[data-course="%s"]' % course).last
    wait_js(page, '() => !!wf.board && wf.board.read_at === null')  # what is kept on this device: nothing yet
    require(len(fake.calls) == before, 'drawing a course page called nobody')
    expect(root_.locator('.k-repo')).to_have_count(0)
    # Opening «Λύσεις» is the person's own look at the repository: read from GitHub once per page load, signed out.
    root_.locator('[role=tab][data-tab=solutions]').click()
    expect(root_.locator('[data-wf-board] [data-wf-read="1"]')).to_have_count(1, timeout=20000)
    root_.locator('[role=tab][data-tab=exams]').click()
    chip = root_.locator('td[data-period="ΚΑΝ"] .k-repo')
    expect(chip).to_have_text('Λύσεις · 2')  # one published (stamped), one waiting
    expect(chip).to_have_attribute('data-repo', '1/1')
    expect(chip).to_have_class(re.compile(r'k-repo-waiting'))
    root_.locator('.k-grid').screenshot(path=os.path.join(tempfile.gettempdir(), 'desmou-board-grid.png'))
    chip.click()
    tab = root_.locator('[role=tab][data-tab=solutions]')
    expect(tab).to_have_attribute('aria-selected', 'true')
    board = root_.locator('[data-wf-board]')
    exam = board.locator('[data-wf-bexam="%s"]' % FOLDER)
    expect(exam).to_have_class(re.compile(r'wf-focus'))
    stamped = exam.locator('.wf-brow[data-wf-stage="stamped"]')
    expect(stamped).to_have_count(1)
    expect(stamped.locator('.wf-bstage')).to_have_text('✓ Με σφραγίδα')
    expect(stamped.locator('.wf-bstamp')).to_have_text('Λύτης @Solver · Έλεγχος @RevA, @RevB · Συντονιστής @Coord')
    expect(stamped.locator('.wf-bkey code')).to_have_text(key)  # the key of the GitHub view and of the Forum post
    waiting = exam.locator('.wf-brow[data-wf-pull="%d"]' % pull)
    expect(waiting.locator('.wf-bstage')).to_have_text('Ζητήθηκαν αλλαγές')
    waiting.locator('.wf-bcomments > summary').click()
    expect(waiting.locator('.wf-bc-body')).to_have_text('Λείπει η μονάδα μέτρησης στο (β).')
    expect(waiting.locator('.wf-bc-head')).to_contain_text('@RevB')
    fork = board.locator('[data-wf-bexam="%s"] .wf-brow[data-wf-pull="2"]' % FOLDER_FORK)
    expect(fork.locator('.wf-bstage')).to_have_text('Υπό έλεγχο · 1/2')
    expect(board).to_contain_text('Διαβάστηκε από το GitHub')
    board.screenshot(path=os.path.join(tempfile.gettempdir(), 'desmou-board-light.png'))
    # The files open by a press: the published solution through the public cache, the submissions' from where their heads live.
    stamped.get_by_role('button', name='Λύση').click()
    wait_js(page, "() => dockTabs().some(t => t.kind === 'document' && t.ref && / · lysi\\.pdf$/.test(t.ref.name || ''))")
    page.evaluate("id => shellOpenCourse(id, 'solutions')", course)
    waiting = root_.locator('[data-wf-board] .wf-brow[data-wf-pull="%d"]' % pull)
    waiting.get_by_role('button', name='Λύση · Πρόβλημα 2').click()
    wait_js(page, "() => dockTabs().some(t => t.kind === 'document' && t.ref && / · lysi_2\\.pdf · #%d$/.test(t.ref.name || ''))" % pull)
    ref = page.evaluate("() => dockTabs().find(t => t.kind === 'document' && t.ref && / · #%d$/.test(t.ref.name || '')).ref" % pull)
    require(server.community.pdf(ref['file']) == second, 'the submission\'s PDF, checked, in the public cache')
    require(not os.path.exists(os.path.join(root, 'private', 'files', ref['file'])), 'not in the private store')
    page.evaluate("id => shellOpenCourse(id, 'solutions')", course)
    fork = root_.locator('[data-wf-board] [data-wf-bexam="%s"] .wf-brow[data-wf-pull="2"]' % FOLDER_FORK)
    fork.get_by_role('button', name='Markdown · Πρόβλημα 2').click()
    reader = page.locator('dialog[data-wf-markdown][open]')
    expect(reader.locator('article h1')).to_have_text('Λύση του δεύτερου θέματος')
    expect(reader.locator('[data-tex]')).to_have_attribute('data-tex', 'R=1')
    expect(reader.locator('article script')).to_have_count(0)
    wait_js(page, "() => document.querySelector('[data-wf-markdown] img.md-figure')?.naturalWidth === 16")
    require(any(c[1].startswith('/repos/Newbie/Sandbox/git/blobs/') for c in fake.calls), 'the Markdown and figure are read from the fork')
    reader.get_by_role('button', name='Κλείσιμο λύσης').click()
    expect(reader).to_have_count(0)
    board = root_.locator('[data-wf-board]')
    # The filters.
    board.locator('[data-wf-filter="stamped"]').click()
    expect(board.locator('.wf-brow')).to_have_count(1)
    board.locator('[data-wf-filter="waiting"]').click()
    expect(board.locator('.wf-brow')).to_have_count(2)
    expect(board.locator('.wf-brow[data-wf-stage="stamped"]')).to_have_count(0)
    board.locator('[data-wf-filter="all"]').click()
    # «Ενημέρωση» reads what changed: a new comment, written on github.com.
    fake.add_review(REPO, pull, 'Coord', 'COMMENTED', 'Συμφωνώ με τον RevB.')
    before = len(fake.calls)
    board.locator('[data-wf-board-refresh]').click()
    expect(board.locator('.wf-brow[data-wf-pull="%d"] .wf-bcomments > summary' % pull)).to_have_text('Σχόλια (2)')
    paths = [c[1].split('?')[0] for c in fake.calls[before:]]
    require(paths == ['/repos/Org/Sandbox/git/trees/main', '/repos/Org/Sandbox/pulls', '/repos/Org/Sandbox/pulls/%d/reviews' % pull,
                      '/repos/Org/Sandbox/pulls/%d/files' % pull], 'only what changed was read again: %r' % paths)
    # When the fork solution passes review, the same Markdown appears as a published solution with a stamp.
    fake.add_review(REPO, 2, 'RevB', 'APPROVED')
    fake.add_review(REPO, 2, 'Coord', 'APPROVED')
    fake.merge_pull(REPO, 2, 'Coord')
    board.locator('[data-wf-board-refresh]').click()
    published_md = board.locator('[data-wf-bexam="%s"] .wf-brow[data-wf-stage="stamped"]' % FOLDER_FORK)
    expect(published_md).to_have_count(1)
    expect(published_md.locator('[data-wf-open-file]')).to_have_attribute('data-wf-open-file', FOLDER_FORK + '/lysi_2/main.md')
    published_md.get_by_role('button', name='Markdown').click()
    expect(reader.locator('article h1')).to_have_text('Λύση του δεύτερου θέματος')
    wait_js(page, "() => document.querySelector('[data-wf-markdown] img.md-figure')?.naturalWidth === 16")
    reader.get_by_role('button', name='Κλείσιμο λύσης').click()
    expect(reader).to_have_count(0)
    # The published row gains reading controls only after the actual mock merge.
    copy = published_md.locator('[data-copy]')
    copy.locator('[data-copy-action=save]').click()
    expect(copy).to_have_attribute('data-copy-state', 'saved')
    before = len(fake.calls)
    with page.expect_response(lambda r: r.url.endswith('/api/workflow/offline')) as checked:
        copy.locator('[data-copy-action=check]').click()
    require(checked.value.ok and len(fake.calls) == before, 'checking the selection is local')
    saved = board.locator('[data-wf-saved]')
    expect(saved).to_contain_text('1')
    saved.press('Enter')
    expect(saved).to_have_attribute('aria-pressed', 'true')
    expect(board.locator('.wf-brow')).to_have_count(1)
    expect(published_md).to_have_count(1)
    expect(board.locator('[data-wf-bexam] .wf-pub-when')).to_contain_text('Σήματα')
    saved.press('Space')
    expect(saved).to_have_attribute('aria-pressed', 'false')
    expect(board.locator('[data-wf-filter=all]')).to_be_visible()
    require(len(fake.calls) == before, 'browsing saved solutions is local')
    # Light and dark (looked at, D407).
    page.evaluate("() => { document.documentElement.dataset.theme = 'dark'; }")
    page.wait_for_timeout(600)
    board.screenshot(path=os.path.join(tempfile.gettempdir(), 'desmou-board-dark.png'))
    root_.locator('[role=tab][data-tab=exams]').click()
    root_.locator('.k-grid').screenshot(path=os.path.join(tempfile.gettempdir(), 'desmou-board-grid-dark.png'))
    page.evaluate("() => { document.documentElement.dataset.theme = 'light'; }")
    return ('grid chip «Λύσεις · 2» (1 published, 1 waiting), stamp line and key equal to the GitHub view\'s, comment shown, '
            'published and submission PDFs, imported Markdown with figure in a fork and after merge, filters, changed-pull refresh')


def run(browser, server, fake, root):
    from playwright.sync_api import expect
    context = browser.new_context(viewport={'width': 1400, 'height': 1000}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(15000)
    errors, foreign = [], []
    origin = urlsplit(server.origin)
    page.on('request', lambda r: foreign.append(r.url) if foreign_request(r.url, origin) else None)
    page.on('pageerror', lambda e: errors.append(str(e)))
    out = {}
    try:
        page.goto(server.origin + '/#' + server.secret + ':el')
        # Startup reads /api/tex using the same single slot as the document creation below.
        wait_js(page, '() => settingsLoaded === true && !!data?.snapshot && !docsLoading')
        doc = page.evaluate("""() => api('/api/documents/create', {title: 'Σήματα 2025 ΚΑΝ θέμα 1', format: 'markdown', template: 'solution',
            course_id: null, course_title: 'Σήματα και Συστήματα', year: '2025', period: 'ΚΑΝ', exam_label: '', problem: '', lang: 'el'})""")
        # Settings of the view (the owner's values).
        page.locator('#github').click()
        view = page.locator('[data-wf-root]')
        expect(view.locator('h2')).to_have_text('Ροή GitHub (Mplas)')
        settings = view.locator('.wf-settings')
        # D393: on a fresh start the sign-in is ready: its button is enabled and no «the owner has not set…» note is shown.
        expect(view.locator('[data-wf-signin]')).to_be_enabled()
        expect(view.get_by_text('δεν έχει ορίσει ακόμη το client ID')).to_have_count(0)
        # D393: the sandbox, its App and the Client ID ship as defaults, so the box starts closed; the owner's own values are typed over them.
        if not settings.evaluate('e => e.open'):
            settings.locator('summary').click()
        assert settings.get_by_label('Sandbox repository (owner/όνομα)').input_value() == 'desmou-sandbox/desmou-solutions-sandbox'
        assert settings.get_by_label('Client ID του GitHub App (δημόσιο· όχι μυστικό)').input_value() == 'Iv23liETx4vwbWzeFHz3'
        settings.get_by_label('Sandbox repository (owner/όνομα)').fill(REPO)
        settings.get_by_label('Client ID του GitHub App (δημόσιο· όχι μυστικό)').fill('Iv23liFAKEFAKEFAKE00')
        settings.get_by_role('button', name='Αποθήκευση').click()
        expect(view.locator('[data-wf-message]')).to_have_text('Αποθηκεύτηκε.')
        # The owner's setup guide (D143): ten steps; its buttons open fixed, pre-filled GitHub pages.
        owner = view.locator('.wf-owner')
        owner.locator('summary').click()
        expect(owner.locator('.wf-guide > li')).to_have_count(10)
        opened = server.opener.__self__
        before = len(opened)
        owner.locator('[data-wf-step="6"]').get_by_role('button', name='Νέο GitHub App (στο organization)').click()
        owner.locator('[data-wf-step="4"]').get_by_role('button', name='Ανέβασμα αρχείων').click()
        wait_js(page, '() => !wf.busy')
        for _ in range(50):
            if len(opened) >= before + 2:
                break
            page.wait_for_timeout(100)
        require(opened[before].startswith(fake.base + '/organizations/Org/settings/apps/new?') and 'device' not in opened[before],
                'App page %r' % opened[before:])
        require(opened[before + 1] == fake.base + '/' + REPO + '/upload/main', 'upload page %r' % opened[before + 1:])
        # After the steps: what the owner sends to the development session; the files form refuses, in Greek,
        # roles with which no pull request could ever be ready (the coordinator as one of two reviewers, D171).
        expect(owner.locator('[data-wf-after]')).to_contain_text('sandbox_readback --pull')
        step4 = owner.locator('[data-wf-step="4"]')
        step4.get_by_label('Maintainer (εσύ)').fill('Owner')
        step4.get_by_label('Συντονιστές').fill('Owner')
        step4.get_by_label('Ελεγκτές (τουλάχιστον 2)').fill('@Owner, RevB')
        check = step4.get_by_role('button', name='Έλεγχος ρόλων')
        check.click()
        expect(step4.locator('[data-wf-panel]')).to_contain_text('δεν σχηματίζεται')
        step4.get_by_label('Ελεγκτές (τουλάχιστον 2)').fill('RevA, RevB')
        expect(step4.locator('[data-wf-panel]')).to_be_empty()
        step4.get_by_label('Λύτες (κενό', exact=False).fill('Solver, REVA')
        check.click()
        expect(step4.locator('[data-wf-panel]')).to_contain_text('1 / 2')
        step4.get_by_label('Λύτες (κενό', exact=False).fill('')
        step4.get_by_label('Ελεγκτές (τουλάχιστον 2)').fill('@Owner, RevB')
        step4.get_by_role('button', name='Δημιουργία αρχείων').click()
        expect(view.locator('[data-wf-message]')).to_have_text(
            'Απέτυχε: Οι ελεγκτές πρέπει να είναι τουλάχιστον 2 άτομα εκτός από τον συντονιστή (ο συντονιστής δεν μετρά και ως ελεγκτής)')
        out['owner_guide'] = '10 steps; App page in the organization, upload page; what to send after step 8; kit refusal in Greek'
        owner.locator('summary').click()
        sign_in(page, fake, 'Solver')
        page.screenshot(path=os.path.join(tempfile.gettempdir(), 'desmou-workflow-signed-in.png'), full_page=True)
        # The editor's Submit button opens the view with this document.
        page.evaluate("id => dockOpen('editor', id)", doc['id'])
        page.locator('[data-wf-submit]').first.click()
        view = page.locator('[data-wf-root]')
        card = view.locator('[data-wf-submit-card]')
        expect(card.locator('select').first).to_have_value(doc['id'])
        card.locator('[data-wf-folder]').fill(FOLDER)
        card.locator('[data-wf-preview]').click()
        rows = card.locator('[data-wf-files] tr')
        expect(rows).to_have_count(2)
        attachment = [{'name': 'lysi.pdf', 'mimeType': 'application/pdf', 'buffer': PDF}]
        card.locator('[data-wf-pdf-input]').set_input_files(files=attachment)
        expect(rows).to_have_count(3)
        card.get_by_role('button', name='Αφαίρεση του PDF').click()
        expect(rows).to_have_count(2)
        card.locator('[data-wf-pdf-input]').set_input_files(files=attachment)
        expect(rows).to_have_count(3)
        expect(rows.first.locator('td').first).to_have_text(FOLDER + '/lysi.pdf')
        expect(card.locator('[data-wf-warnings]')).to_contain_text('Δεν έχει οριστεί εκφώνηση')
        prepare = card.locator('[data-wf-prepare]')
        expect(prepare).to_be_disabled()
        card.locator('[data-wf-consent]').check()
        expect(prepare).to_be_enabled()
        page.screenshot(path=os.path.join(tempfile.gettempdir(), 'desmou-workflow-preview.png'), full_page=True)
        prepare.click()
        item = view.locator('[data-wf-outbox] .wf-row').first
        expect(item).to_contain_text('έτοιμο, δεν στάλθηκε')
        item.locator('[data-wf-send]').click()
        expect(item).to_contain_text('pull request #1')
        repo = fake.repos['org/sandbox']
        head = repo.refs['submissions/' + json.loads(page.evaluate("() => JSON.stringify(wf.outbox[0].branch)")).split('/', 1)[1]]
        files = sorted(repo.trees[repo.commits[head]['tree']])
        require(FOLDER + '/lysi.pdf' in files and FOLDER + '/lysi/main.md' in files and FOLDER + '/lysi/desmou.json' in files, 'files on the fake: %r' % files)
        detail = view.locator('[data-wf-detail="1"]')
        expect(detail).to_contain_text('υποβλήθηκε')
        out['pull_request'] = 1
        # Everybody sees the open submissions; the person's own is marked (D401).
        review = view.locator('[data-wf-review]')
        review.get_by_role('button', name='Ανανέωση').first.click()
        expect(view.locator('[data-wf-pull="1"]')).to_have_attribute('data-wf-mine', '1')
        expect(view.locator('[data-wf-pull="1"] .wf-pill-mine')).to_have_text('δική σου')
        review.screenshot(path=os.path.join(tempfile.gettempdir(), 'desmou-workflow-mine.png'))
        # Two reviewers and the coordinator approve the same revision, each signed in on this DesMou.
        for login in ('RevA', 'RevB', 'Coord'):
            sign_in(page, fake, login)
            view.locator('[data-wf-review]').get_by_role('button', name='Ανανέωση').first.click()
            expect(view.locator('[data-wf-pull="1"]')).not_to_have_attribute('data-wf-mine', '1')  # somebody else's submission: visible, not marked
            view.locator('[data-wf-pull="1"]').get_by_role('button', name='Άνοιγμα').click()
            detail = view.locator('[data-wf-detail="1"]')
            expect(detail).to_contain_text('Οι ρόλοι σου: ' + ('συντονιστής' if login == 'Coord' else 'ελεγκτής'))
            detail.locator('[data-wf-approve]').click()
            expect(detail).to_contain_text('@' + login + ' · APPROVED')
        expect(detail).to_contain_text('έτοιμο για δημοσίευση')
        key = detail.locator('[data-wf-key]')
        expect(key.locator('code')).to_contain_text('DesMou MVK1-')
        line = key.locator('code').text_content()
        page.screenshot(path=os.path.join(tempfile.gettempdir(), 'desmou-workflow-ready.png'), full_page=True)
        # The PR's QR code for a phone: drawn on a canvas; decoded back where OpenCV is installed.
        detail.get_by_role('button', name='QR για κινητό').click()
        canvas = detail.locator('[data-wf-qr] canvas')
        expect(canvas).to_be_visible()
        png = canvas.screenshot()
        want = fake.base + '/' + REPO + '/pull/1'
        expect(detail.locator('[data-wf-qr] figcaption')).to_contain_text(want)
        try:
            import cv2, numpy
            decoded = cv2.QRCodeDetector().detectAndDecode(cv2.imdecode(numpy.frombuffer(png, numpy.uint8), cv2.IMREAD_GRAYSCALE))[0]
            require(decoded == want, 'QR decoded as %r' % decoded)
            out['qr'] = 'decoded with OpenCV'
        except ImportError:
            out['qr'] = 'drawn (OpenCV not installed: not decoded)'
        detail.locator('[data-wf-merge]').click()
        expect(detail).to_contain_text('δημοσιεύτηκε')
        require(repo.pulls[0]['merged'], 'merged on the fake')
        detail.locator('[data-wf-make-post]').click()
        post = detail.locator('[data-wf-post] pre')
        expect(post).to_contain_text(line)
        expect(post).to_contain_text('Ελεγκτές / Reviewers: @RevA, @RevB')
        text = post.text_content()
        # Anyone checks the key (signed out).
        view.locator('[data-wf-account]').get_by_role('button', name='Αποσύνδεση').click()
        expect(view.locator('[data-wf-signin]')).to_be_enabled()  # signed out, nothing running
        verify = view.locator('[data-wf-verify]')
        verify.locator('textarea').fill(text)
        require(page.evaluate('() => wf.verifyText.length') == len(text), 'the pasted post is kept')
        verify.locator('[data-wf-check]').click()
        expect(verify.locator('[data-wf-verdict]')).to_have_attribute('data-wf-verdict', 'valid')
        expect(verify.locator('[data-wf-verdict]')).to_contain_text('δημοσιεύτηκε (merge)')
        k = line.split()[1]
        changed = k[:-1] + ('0' if k[-1] != '0' else '1')
        verify.locator('textarea').fill(text.replace(k, changed))
        verify.locator('[data-wf-check]').click()
        expect(verify.locator('[data-wf-verdict]')).to_have_attribute('data-wf-verdict', 'invalid')
        page.screenshot(path=os.path.join(tempfile.gettempdir(), 'desmou-workflow-published.png'), full_page=True)
        out['key'] = k
        out['published'] = published_view(page, server, fake, view, root)
        out['fork_route'] = fork_route(page, server, fake, view)
        out['course_board'] = course_board(page, server, fake, view, root, k)
        require(not errors, 'page errors %r' % errors[:3])
        require(not foreign, 'non-local requests from the page %r' % foreign[:3])
        out['github_calls_by_backend'] = len(fake.calls)
        return out
    finally:
        context.close()


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    from desmou.workflow.auth import Credentials, MemoryStore
    fake = FakeGitHub().start()
    os.environ['DESMOU_GITHUB_TEST_BASE'] = fake.base
    repo = fake.add_repo(REPO, 'Owner')
    for login in ('Solver', 'RevA', 'RevB', 'Coord'):
        repo.permissions[login.lower()] = 'write'
    repo.code_owners = {'coord'}
    from desmou.workflow import sandbox
    fake.put_file(REPO, '.desmou/roles.json', json.dumps(sandbox.roles_file(['Coord'], ['RevA', 'RevB'], maintainers=['Owner'])).encode(), 'Owner')
    try:
        with tempfile.TemporaryDirectory(prefix='desmou-workflow-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
            seed(root)
            seed_course(root)
            browser = launch_engine(playwright)
            try:
                with running_server(root) as server:
                    opened = []
                    server.opener = opened.append  # no real browser is opened
                    server.workflow.credentials = Credentials(MemoryStore())  # never the system keyring in a check
                    server.workflow.poll_interval = 0.05
                    result = run(browser, server, fake, root)
            finally:
                browser.close()
    finally:
        os.environ.pop('DESMOU_GITHUB_TEST_BASE', None)
        fake.stop()
    print(json.dumps({'workflow_e2e': 'passed', 'github': 'FAKE (tools.fake_github, mock)', **result}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
