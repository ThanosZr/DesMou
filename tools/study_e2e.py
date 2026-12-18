"""Study problem through the real local UI/backend and a clearly labelled FAKE GitHub."""
import argparse
import json
import os
import runpy
import struct
import zlib
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import running_server, foreign_request
from tools.e2e_engine import launch
from tools.e2e_wait import wait_js
from tools.fake_github import FakeGitHub
from tools.synthetic_cache import seed, offline_public_sources
from desmou.workflow.auth import Credentials, MemoryStore

REPO = 'Org/Sandbox'
PATH = '3ο_Εξάμηνο/Σήματα_και_Συστήματα/2025/ΕΠΑΝ/lysi_2/main.md'
BODY = r'''# Ενέργεια διακριτού σήματος · Θέμα 2

## Εκφώνηση
Δίνεται $x[n]=(1/2)^n$ για $n\geq0$ και $x[n]=0$ για $n<0$.
Υπολόγισε τη συνολική ενέργεια του σήματος σε αντίσταση $1\,\Omega$.

## Λύση
### Βήμα 1 · Ορισμός της ενέργειας
Υψώνουμε το μέτρο του σήματος στο τετράγωνο:

$$E=\sum_{n=0}^{\infty}|x[n]|^2=\sum_{n=0}^{\infty}(1/4)^n$$

### Βήμα 2 · Γεωμετρική σειρά
Ο λόγος είναι $r=1/4<1$, άρα η σειρά συγκλίνει:

$$E=\frac{1}{1-1/4}=\frac{4}{3}$$

### Βήμα 3 · Έλεγχος του αποτελέσματος
Οι πρώτοι όροι $1+1/4+1/16$ δίνουν $1.3125$, κοντά στο $4/3$.
'''


FIGURE = 'figures/signal.png'
ILLUSTRATED = BODY.replace('## Εκφώνηση\n', '## Εκφώνηση\n![Πρώτα πέντε δείγματα του σήματος](figures/signal.png)\n\n')


def signal_png(*, current=False):
    """Deterministic stem plot of the first five samples. No external font or asset."""
    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data))
    width, height = 300, 112
    ink = b'\x0e\x74\x69' if current else b'\x26\x5f\xb7'
    rows = bytearray()
    for y in range(height):
        rows.append(0)
        for x in range(width):
            k = min(4, x // 60)
            dx, top = x - (30 + k * 60), 96 - (80 >> k)
            stem = (abs(dx) <= 1 and top <= y <= 96) or dx*dx + (y-top)**2 <= 16
            rows.extend(ink if stem else b'\x91\xa4\xb7' if y == 96 else b'\xf5\xf9\xfc')
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(bytes(rows))) + chunk(b'IEND', b''))


def check_statement_images(page, api, fake):
    """Only referenced statement images affect the choice, even on a partial PR."""
    from playwright.sync_api import expect

    folder = PATH.rsplit('/', 1)[0] + '/'
    answer, spare = 'figures/answer.png', 'figures/spare.png'
    text = ILLUSTRATED.replace('## Λύση', '`![code](figures/spare.png)`\n\n## Λύση')
    text = text.replace('### Βήμα 2', '![answer](figures/answer.png)\n\n### Βήμα 2')
    fake.put_file(REPO, PATH, text.encode(), 'Owner')
    for name in (answer, spare):
        fake.put_file(REPO, folder + name, signal_png(), 'Owner')
    exam = api.published()['exams'][0]
    request = dict(path=PATH, sha=exam['solutions'][0]['sha'])
    original = api.published_open(request, study_source=True)['study']
    original = api.study_attempt(dict(id=original['id'], expected=original['revision'], text='Original draft'))
    count = len(api.library.list('study'))
    dialog = page.locator('dialog[data-study]')
    choice = page.locator('.study-image-choice')
    steps = dialog.locator('[data-study-steps]')
    images = dialog.locator('.study-statement img.md-figure')

    def visit(number=None):
        page.evaluate('([e,n]) => studyOpen(document,e.solutions[0],e,{},n)', [exam, number])
        expect(dialog).to_be_visible()
        expect(choice).to_have_count(0)
        expect(steps).to_be_hidden()
        expect(steps.locator('img')).to_have_count(0)
        expect(dialog.locator('[data-study-attempt]')).to_have_value('Original draft')

    def close():
        dialog.locator('header button').first.click()
        expect(dialog).to_have_count(0)

    visit()
    expect(images).to_be_visible()
    dialog.locator('[data-study-reveal]').click()
    expect(steps.locator('img.md-figure')).to_have_count(1)
    close()
    for name in (spare, answer):
        fake.put_file(REPO, folder + name, signal_png(current=True), 'Owner')
        exam = api.published()['exams'][0]
        visit()
        expect(images).to_be_visible()
        if name == answer:
            dialog.locator('[data-study-reveal]').click()
            expect(steps.locator('[data-figure]')).to_have_count(1)
            expect(steps.locator('img')).to_have_count(0)
        close()

    # Omitting the statement in a PR is not evidence that the author removed it.
    solution = exam['solutions'][0]
    partial = dict(solution, figures=[f for f in solution['figures'] if f['path'] == folder + answer])
    with api.lock:
        saved = api._board
        api._board = dict(repo=REPO, pulls=[dict(number=7, markdowns=[partial], pdfs=[])])
    try:
        visit(7)
        expect(images).to_have_count(0)
        expect(dialog.locator('.study-statement')).to_contain_text('Ο κατάλογος είναι μερικός')
        close()
    finally:
        with api.lock:
            api._board = saved
    row = api.study_read({'id': original['id']})
    assert all(row[field] == original[field] for field in ('id', 'revision', 'value'))
    assert len(api.library.list('study')) == count

    # Two independent sets with identical statement images, then a change
    # confined to the solution. Neither draft belongs in the choice dialog.
    fake.put_file(REPO, folder + FIGURE, signal_png(), 'Owner')
    saved_sets = []
    for index in range(2):
        fake.put_file(REPO, folder + spare, signal_png(current=bool(index)), 'Owner')
        exam = api.published()['exams'][0]
        ref = api.published_open(request, study_source=True)
        variant = api.study_variant(dict(id=original['id'], expected=original['revision'],
                                         fingerprint=ref['variant']['fingerprint']))
        if index == 0:
            line = text.splitlines().index('### Βήμα 1 · Ορισμός της ενέργειας') + 1
            variant = api.study_note(dict(id=variant['id'], expected=variant['revision'], line=line, done=True))
        saved_sets.append(api.study_attempt(dict(id=variant['id'], expected=variant['revision'],
                                                 text='Hidden attempt %d' % index)))
    fake.put_file(REPO, folder + answer, signal_png(), 'Owner')
    exam = api.published()['exams'][0]
    page.evaluate('e => studyOpen(document,e.solutions[0],e)', exam)
    matches = choice.locator('.study-match')
    expect(matches).to_have_count(2)
    expect(choice).not_to_contain_text('Hidden attempt')
    expect(choice).not_to_contain_text('Original draft')
    assert choice.evaluate('d => d.scrollWidth <= d.clientWidth + 1')
    expect(matches.last).to_contain_text(saved_sets[0]['value']['figure_set'][:10])
    progress = choice.locator('.study-progress')
    counts = choice.locator('.study-progress-count')
    expect(choice.locator('.study-progress[aria-expanded=true]')).to_have_count(0)
    progress.last.press('Enter')
    expect(counts.last).to_have_text('Ολοκληρωμένα βήματα · 1')
    expect(counts.first).to_be_hidden()
    expect(progress.last).to_be_focused()
    expect(choice).not_to_contain_text('Hidden attempt')
    expect(choice.locator('img')).to_have_count(0)
    assert choice.evaluate('d => d.scrollWidth <= d.clientWidth + 1')
    progress.last.press('Space')
    expect(counts.last).to_be_empty()
    progress.first.press('Enter')
    expect(counts.first).to_have_text('Ολοκληρωμένα βήματα · 0')
    # A separate writer bypasses browser notifications. The server rejects
    # the stale button. A refresh must not resume even the only edited row.
    changed = saved_sets[0]
    saved_sets[0] = api.study_attempt(dict(id=changed['id'], expected=changed['revision'],
                                            text='Hidden attempt updated'))
    matches.last.press('Enter')
    refresh = choice.get_by_role('button', name='Ανανέωση λίστας', exact=True)
    expect(refresh).to_be_focused()
    expect(matches).to_have_count(0)
    expect(counts).to_have_count(0)
    expect(dialog).to_have_count(0)
    refresh.press('Space')
    expect(matches).to_have_count(2)
    expect(matches.first).to_be_focused()
    expect(matches.first).to_contain_text(changed['value']['figure_set'][:10])
    expect(choice.locator('[aria-expanded=true]')).to_have_count(0)
    expect(choice).not_to_contain_text('Hidden attempt')
    expect(choice).not_to_contain_text('Original draft')
    expect(choice.locator('img')).to_have_count(0)
    assert choice.evaluate('d => d.scrollWidth <= d.clientWidth + 1')
    progress.first.press('Enter')
    expect(counts.first).to_have_text('Ολοκληρωμένα βήματα · 1')
    refresh.press('Enter')
    expect(matches.first).to_be_focused()
    expect(counts.first).to_be_empty()
    matches.first.press('Enter')
    expect(images).to_be_visible()
    expect(steps).to_be_hidden()
    expect(steps.locator('img')).to_have_count(0)
    expect(dialog.locator('[data-study-attempt]')).to_have_value('Hidden attempt updated')
    dialog.locator('[data-study-reveal]').click()
    expect(steps.locator('[data-figure]')).to_have_count(1)
    expect(steps.locator('img')).to_have_count(0)
    close()
    assert len(api.library.list('study')) == count + 2
    for row in [original, *saved_sets]:
        assert api.study_read({'id': row['id']})['value'] == row['value']


def run(browser, server, fake, screenshots=None):
    from playwright.sync_api import expect
    context = browser.new_context(viewport={'width': 1280, 'height': 940}, reduced_motion='reduce')
    errors, foreign = [], []
    context.on('page', lambda p: p.on('pageerror', lambda e: errors.append(str(e))))
    context.on('request', lambda r: foreign.append(r.url) if foreign_request(r.url, urlsplit(server.origin)) else None)
    page = context.new_page()
    page.goto(server.origin + '/#' + server.secret + ':el')
    wait_js(page, '() => settingsLoaded === true && !!data?.snapshot')
    page.locator('#github').click()
    button = page.locator('[data-study-open]').first
    expect(button).to_be_visible(timeout=20000)
    button.click()
    dialog = page.locator('dialog[data-study]')
    expect(dialog.locator('.study-statement')).to_contain_text('Υπολόγισε τη συνολική ενέργεια')
    expect(dialog.locator('[data-study-steps]')).to_be_hidden()
    published_image = dialog.locator('.study-statement img.md-figure')
    expect(published_image).to_be_visible()
    published_image.evaluate('img => img.decode()')
    assert published_image.evaluate('img => img.naturalWidth === 300')
    # Missing optional math assets must offer a deliberate install and preserve a retry.
    # This failure injection tests the request method/UI; it never downloads an asset.
    if not server.doc_assets.katex_installed():
        attempts = []
        def decline_install(route):
            attempts.append(route.request.method)
            route.fulfill(status=503, content_type='application/json', body='{}')
        page.route('**/api/assets/install', decline_install)
        install = dialog.get_by_role('button', name='Ενεργοποίηση μαθηματικών τύπων', exact=True)
        expect(install).to_be_visible()
        install.click()
        expect(dialog.locator('.study-math-notice')).to_contain_text('Η εγκατάσταση δεν ολοκληρώθηκε')
        expect(install).to_be_enabled()
        assert attempts == ['POST'], attempts
        page.unroute('**/api/assets/install', decline_install)
    if screenshots:
        dialog.screenshot(path=screenshots / 'study-question.png')
    attempt = dialog.locator('[data-study-attempt]')
    dialog.locator('.study-try').click()
    expect(attempt).to_be_focused()
    expect(dialog.locator('[data-study-steps]')).to_be_hidden()
    dialog.locator('.study-attempt > summary').click()
    dialog.locator('.study-attempt > summary').click()
    attempt.fill('**Δοκιμή** <script>alert(1)</script>')
    dialog.locator('.study-attempt details > summary').first.click()
    expect(dialog.locator('.study-draft-preview strong')).to_have_text('Δοκιμή')
    expect(dialog.locator('script')).to_have_count(0)
    expect(dialog.locator('[data-study-steps]')).to_be_hidden()
    attempt.press('Control+s')
    expect(dialog.locator('.study-attempt [role=status]')).to_have_text('Αποθηκεύτηκε σε αυτή την έκδοση.')
    dialog.locator('.study-attempt > summary').click()
    dialog.locator('[data-study-reveal]').click()
    steps = dialog.locator('[data-study-step]')
    expect(steps).to_have_count(3)
    expect(steps.first).to_have_attribute('open', '')
    expect(steps.nth(1)).not_to_have_attribute('open', '')
    line = int(steps.first.get_attribute('data-study-step'))
    note = steps.first.locator('textarea')
    steps.first.locator('summary').press('ArrowDown')
    expect(steps.nth(1).locator('summary')).to_be_focused()
    steps.nth(1).locator('summary').press('Home')
    expect(steps.first.locator('summary')).to_be_focused()
    note.fill('Πρώτα τετράγωνο του μέτρου, μετά άθροισμα.')
    expect(dialog.locator('header small[role=status]')).to_be_visible()
    note.press('Control+s')
    expect(dialog.locator('header small[role=status]')).to_be_hidden()
    expect(steps.first.locator('[role=status]')).to_have_text('Αποθηκεύτηκε σε αυτή την έκδοση.')
    dialog.get_by_role('button', name='Επόμενο βήμα', exact=True).click()
    expect(steps.nth(1)).to_have_attribute('open', '')
    steps.nth(1).locator('textarea').fill('Το δικό μου πρόχειρο δεύτερου βήματος.')
    if screenshots:
        dialog.screenshot(path=screenshots / 'study-steps.png')
    steps.first.locator('[data-study-complete]').check()
    expect(dialog.get_by_text('1 από 3 ολοκληρωμένα')).to_be_visible()
    dialog.get_by_role('button', name='Πρώτο εκκρεμές βήμα').click()
    expect(steps.nth(1)).to_have_attribute('open', '')
    include = dialog.get_by_role('checkbox', name='Αναζήτηση και στα βήματα')
    include.check()
    dialog.get_by_role('searchbox').fill('γεωμετρικη')
    expect(dialog.locator('.study-actions button').filter(has_text='Γεωμετρική')).to_have_count(1)
    include.uncheck()
    expect(dialog.locator('.study-actions button').filter(has_text='Γεωμετρική')).to_have_count(0)
    dialog.get_by_role('searchbox').fill('τετραγωνο')
    dialog.locator('.study-actions button').filter(has_text='Ορισμός').click()
    expect(note).to_be_focused()
    # The statement uses the real pinned PDF cache and sandboxed raster process in place.
    dialog.locator('.study-pdf-open').click()
    pdf = dialog.locator('.study-pdf')
    expect(pdf).to_have_attribute('data-pdf-ready', '1:90', timeout=35000)
    expect(pdf.locator('.pdf-viewport img')).to_be_visible()
    pdf.locator('[data-pdf=next]').click()
    expect(pdf).to_have_attribute('data-pdf-ready', '2:90', timeout=35000)
    # Store only a successfully decoded page. The bookmark does not advance note revisions.
    bookmark = dialog.get_by_role('button', name='Αποθήκευση σελίδας', exact=True)
    expect(bookmark).to_be_enabled()
    bookmark.click()
    expect(dialog.get_by_text('Σελιδοδείκτης στη σελίδα 2 · 90%', exact=True)).to_be_visible()
    pdf.locator('[data-pdf=prev]').click()
    expect(pdf).to_have_attribute('data-pdf-ready', '1:90', timeout=35000)
    jump = dialog.get_by_role('button', name='Μετάβαση στον σελιδοδείκτη', exact=True)
    jump.click()
    expect(pdf).to_have_attribute('data-pdf-ready', '2:90', timeout=35000)
    expect(jump).to_be_disabled()
    back = dialog.get_by_role('button', name='Επιστροφή στην προηγούμενη θέση', exact=True)
    back.press('Enter')
    expect(pdf).to_have_attribute('data-pdf-ready', '1:90', timeout=35000)
    expect(pdf.locator('[data-pdf=page]')).to_be_focused()
    forward = dialog.get_by_role('button', name='Μετάβαση στην επόμενη θέση', exact=True)
    forward.press('Enter')
    expect(pdf).to_have_attribute('data-pdf-ready', '2:90', timeout=35000)
    expect(forward).to_be_disabled()
    back.press('Enter')
    expect(pdf).to_have_attribute('data-pdf-ready', '1:90', timeout=35000)
    jump.press('Enter')
    expect(pdf).to_have_attribute('data-pdf-ready', '2:90', timeout=35000)
    note.focus()
    dialog.get_by_role('button', name='Στην εκφώνηση PDF', exact=True).press('Enter')
    expect(pdf.locator('.pdf-viewport')).to_be_focused()
    dialog.get_by_role('button', name='Στο κείμενό μου', exact=True).press('Enter')
    expect(note).to_be_focused()
    expect(steps.nth(1).locator('textarea')).to_have_value('Το δικό μου πρόχειρο δεύτερου βήματος.')
    # A second dialog is another editor of the same stored revision. Preserve a stale draft.
    listing = server.workflow.published()
    item = listing['exams'][0]['solutions'][0]
    page.evaluate('([item,exam]) => studyOpen(document,item,exam)', [item, listing['exams'][0]])
    other = page.locator('dialog[data-study]').last
    other.locator('.study-pdf-open').click()
    expect(other.locator('.study-pdf')).to_have_attribute('data-pdf-ready', '2:90', timeout=35000)
    expect(other.locator('[data-study-steps]')).to_be_hidden()
    other.locator('.study-attempt > summary').click()
    alternate = other.locator('[data-study-attempt]')
    expect(alternate).to_have_value('**Δοκιμή** <script>alert(1)</script>')
    alternate.fill('Δεύτερη προσπάθεια')
    alternate.press('Control+s')
    expect(other.locator('.study-attempt [role=status]')).to_have_text('Αποθηκεύτηκε σε αυτή την έκδοση.')
    other.locator('.study-attempt > summary').click()
    other.locator('[data-study-reveal]').click()
    other.locator('[data-study-note]').first.fill('Νεότερη σημείωση από δεύτερο παράθυρο.')
    other.locator('[data-study-step]').first.get_by_role('button', name='Αποθήκευση σημείωσης', exact=True).click()
    expect(other.locator('[data-study-step]').first.locator('[role=status]')).to_have_text('Αποθηκεύτηκε σε αυτή την έκδοση.')
    other.get_by_role('button', name='Επόμενο βήμα', exact=True).click()
    other.locator('[data-study-note]').nth(1).fill('Νεότερη σημείωση δεύτερου βήματος.')
    other.locator('[data-study-step]').nth(1).get_by_role('button', name='Αποθήκευση σημείωσης', exact=True).click()
    expect(other.locator('[data-study-step]').nth(1).locator('[role=status]')).to_have_text('Αποθηκεύτηκε σε αυτή την έκδοση.')
    other.get_by_role('button', name='Κλείσιμο', exact=True).click()
    expect(dialog).to_have_count(1)
    note.fill('Το δικό μου μη αποθηκευμένο κείμενο <script>alert(1)</script>')
    steps.first.get_by_role('button', name='Αποθήκευση σημείωσης', exact=True).click()
    expect(steps.first.locator('[role=status]')).to_contain_text('άλλαξε σε άλλο παράθυρο')
    expect(note).to_have_value('Το δικό μου μη αποθηκευμένο κείμενο <script>alert(1)</script>')
    expect(steps.first.get_by_role('button', name='Αποθήκευση σημείωσης', exact=True)).to_be_disabled()
    steps.first.get_by_role('button', name='Ανάγνωση αποθηκευμένης σημείωσης', exact=True).click()
    expect(steps.first.locator('[role=status]')).to_contain_text('Νεότερη σημείωση από δεύτερο παράθυρο.')
    steps.first.get_by_role('button', name='Διάβασα τη σημείωση — αποθήκευση του δικού μου κειμένου', exact=True).click()
    expect(steps.first.locator('[role=status]')).to_have_text('Αποθηκεύτηκε σε αυτή την έκδοση.')
    steps.nth(1).get_by_role('button', name='Αποθήκευση σημείωσης', exact=True).click()
    expect(steps.nth(1).locator('[role=status]')).to_contain_text('άλλαξε σε άλλο παράθυρο')
    expect(steps.nth(1).locator('textarea')).to_have_value('Το δικό μου πρόχειρο δεύτερου βήματος.')
    expect(dialog.locator('script')).to_have_count(0)
    dialog.get_by_role('button', name='Κλείσιμο', exact=True).click()
    expect(dialog).to_be_visible()
    # Refreshing a different note never authorizes overwriting the attempt.
    dialog.locator('.study-attempt > summary').click()
    attempt.fill('Το δικό μου πρόχειρο')
    attempt.press('Control+s')
    dialog.get_by_role('button', name='Ανάγνωση αποθηκευμένου προχείρου', exact=True).click()
    expect(dialog.locator('.study-attempt pre')).to_have_text('Δεύτερη προσπάθεια')
    expect(attempt).to_have_value('Το δικό μου πρόχειρο')
    use = dialog.locator('.study-attempt').get_by_role('button', name='Χρήση αποθηκευμένου κειμένου')
    page.once('dialog', lambda ask: ask.dismiss())
    use.click()
    expect(attempt).to_have_value('Το δικό μου πρόχειρο')
    page.once('dialog', lambda ask: ask.accept())
    use.click()
    expect(attempt).to_have_value('Δεύτερη προσπάθεια')
    expect(attempt).to_be_focused()
    expect(steps.nth(1).locator('textarea')).to_have_value('Το δικό μου πρόχειρο δεύτερου βήματος.')
    prompts = []

    def discard(ask):
        prompts.append(ask.type)
        ask.accept()

    page.on('dialog', discard)
    try:
        page.keyboard.press('Escape')
        expect(dialog).to_have_count(0)
    finally:
        page.remove_listener('dialog', discard)
    assert prompts == ['confirm'], ('expected one discard confirmation from the focused draft', prompts)
    # Updating the source changes the identity. Previous notes remain readable in local history.
    fake.put_file(REPO, PATH.rsplit('/', 1)[0] + '/' + FIGURE, signal_png(current=True), 'Owner')
    fake.put_file(REPO, PATH, ILLUSTRATED.replace('κοντά στο', 'και πλησιάζουν το').encode(), 'Owner')
    listing = server.workflow.published()
    page.evaluate('([item,exam]) => studyOpen(document,item,exam)', [listing['exams'][0]['solutions'][0], listing['exams'][0]])
    dialog = page.locator('dialog[data-study]')
    dialog.locator('[data-study-reveal]').click()
    expect(dialog.locator('[data-study-note]').first).to_have_value('')
    expect(dialog.locator('[data-study-attempt]')).to_have_value('')
    expect(dialog.locator('[data-study-complete]').first).not_to_be_checked()
    dialog.locator('.study-history > summary').click()
    expect(dialog.locator('.study-version')).to_have_count(2)
    history = dialog.locator('.study-history')
    history.get_by_role('button', name='Ανάγνωση σημειώσεων', exact=True).click()
    expect(history).to_contain_text('Το δικό μου μη αποθηκευμένο κείμενο <script>alert(1)</script>')
    expect(history).not_to_contain_text('Δεύτερη προσπάθεια')
    history.get_by_role('button', name='Ανάγνωση αποθηκευμένου προχείρου', exact=True).click()
    expect(history).to_contain_text('Δεύτερη προσπάθεια')
    expect(history).not_to_contain_text('<script>alert(1)</script>')
    history.get_by_role('button', name='Απόκρυψη προχείρου', exact=True).click()
    expect(history).not_to_contain_text('Δεύτερη προσπάθεια')
    expect(dialog.locator('script')).to_have_count(0)
    history.get_by_role('button', name='Ανάγνωση αποθηκευμένου προχείρου', exact=True).click()
    page.once('dialog', lambda ask: ask.accept())
    history.get_by_role('button', name='Χρήση στην ανοιχτή μελέτη', exact=True).click()
    expect(dialog.locator('[data-study-attempt]')).to_have_value('Δεύτερη προσπάθεια')
    expect(dialog.locator('[data-study-attempt]')).to_be_focused()
    expect(dialog.locator('[data-study-note]').first).to_have_value('')
    expect(dialog.locator('[data-study-complete]').first).not_to_be_checked()
    page.once('dialog', lambda ask: ask.accept())
    dialog.get_by_role('button', name='Κλείσιμο', exact=True).click()
    page.set_viewport_size({'width': 390, 'height': 844})
    page.evaluate('([item,exam]) => studyOpen(document,item,exam)', [listing['exams'][0]['solutions'][0], listing['exams'][0]])
    dialog = page.locator('dialog[data-study]')
    assert dialog.evaluate('(d) => d.scrollWidth <= d.clientWidth + 1')
    if screenshots:
        dialog.screenshot(path=screenshots / 'study-mobile.png')
    dialog.get_by_role('button', name='Κλείσιμο', exact=True).click()
    # S007/R52: all saved revisions remain searchable offline and copy only private notes.
    page.evaluate("workspaceOpen('docs')")
    # The same query must work in Documents without copying the attempt to its index.
    query = page.locator('[data-docs-find]').last
    query.fill('δευτερου')
    query.press('Enter')
    hit = page.locator('[data-docs-study]')
    expect(hit).to_have_count(1)
    expect(hit).to_contain_text('Νεότερη σημείωση δεύτερου βήματος.')
    hit.locator('button').click()
    top = page.locator('[data-study-library-dialog]')
    expect(top.get_by_role('searchbox')).to_have_value('δευτερου')
    expect(top.locator('.study-library-notes')).to_contain_text('Νεότερη σημείωση δεύτερου βήματος.')
    top.get_by_role('button', name='Κλείσιμο', exact=True).click()
    expect(top).to_have_count(0)
    query.press('Escape')
    expect(hit).to_have_count(0)
    page.locator('[data-study-library]').last.click()
    shelf = page.locator('[data-study-library-dialog]')
    expect(shelf).to_be_visible()
    shelf.get_by_role('searchbox').fill('δευτερου')
    shelf.get_by_role('searchbox').press('Enter')
    expect(shelf.locator('[data-study-record]')).to_have_count(1)
    shelf.get_by_role('button', name='Ανάγνωση σημειώσεων', exact=True).click()
    expect(shelf.locator('.study-library-notes')).to_contain_text('Νεότερη σημείωση δεύτερου βήματος.')
    expect(shelf.locator('.study-library-notes')).to_contain_text('<script>alert(1)</script>')
    expect(shelf.locator('script')).to_have_count(0)
    assert shelf.evaluate('(d) => d.scrollWidth <= d.clientWidth + 1')
    if screenshots:
        shelf.screenshot(path=screenshots / 'study-library-mobile.png')
    before_copy = len(fake.calls)
    # List the earlier draft without rendering it until the reader asks.
    shelf.locator('[data-study-drafts]').click()
    drafts = page.locator('dialog.study-drafts')
    expect(drafts.locator('article')).to_have_count(1)
    expect(drafts.locator('code')).to_have_text(item['sha'])
    expect(drafts).not_to_contain_text('Δεύτερη προσπάθεια')
    read_answer = drafts.get_by_role('button', name='Ανάγνωση αποθηκευμένου προχείρου', exact=True)
    assert read_answer.evaluate('b => b.getAttribute("aria-describedby").split(" ").every(id => !!document.getElementById(id))')
    read_answer.press('Enter')
    expect(drafts.locator('pre')).to_have_text('Δεύτερη προσπάθεια')
    expect(drafts.locator('pre')).to_be_focused()
    assert not drafts.locator('pre').evaluate('n => !!n.closest("[role=status],[aria-live],[role=alert]")')
    expect(drafts).not_to_contain_text('Νεότερη σημείωση δεύτερου βήματος.')
    assert drafts.evaluate('(d) => d.scrollWidth <= d.clientWidth + 1')
    drafts.get_by_role('button', name='Απόκρυψη προχείρου', exact=True).click()
    expect(drafts.locator('pre')).to_have_count(0)
    drafts.get_by_role('button', name='Κλείσιμο', exact=True).click()
    expect(drafts).to_have_count(0)
    shelf.locator('[data-study-recent]').press('Enter')
    recent = page.locator('dialog.study-shelf')
    expect(recent.locator('.study-version')).to_have_count(2)
    expect(recent).not_to_contain_text('Δεύτερη προσπάθεια')
    expect(recent.get_by_role('button', name='Ανάγνωση αποθηκευμένου προχείρου', exact=True)).to_have_count(1)
    recent.get_by_role('button', name='Ολοκληρωμένα βήματα', exact=True).click()
    expect(recent.locator('.study-library-notes p')).to_contain_text('Γραμμή πηγής')
    expect(recent).not_to_contain_text('Δεύτερη προσπάθεια')
    # Use the old revision even though the board now lists different bytes.
    version = recent.locator('.study-version').filter(has=page.locator('code', has_text=item['sha']))
    version.get_by_role('button', name='Άνοιγμα με πηγή', exact=True).click()
    local = version.locator('input[type=file]')
    local.set_input_files({'name': 'main.md', 'mimeType': 'text/markdown', 'buffer': ILLUSTRATED.encode()+b' '})
    expect(version.locator('[role=status]')).to_contain_text('Το αρχείο διαφέρει')
    opened = page.locator('dialog[data-study]')
    expect(opened).to_have_count(0)
    local.set_input_files({'name': 'main.md', 'mimeType': 'text/markdown', 'buffer': ILLUSTRATED.encode()})
    expect(opened.locator('.study-statement')).to_contain_text('Υπολόγισε τη συνολική ενέργεια')
    expect(opened.locator('[data-study-steps]')).to_be_hidden()
    expect(opened.locator('.study-pdf-open')).to_have_count(0)
    images = opened.locator('.study-image-picker')
    # A local recovery must never route through the live figure reader.
    expect(opened.locator('.study-statement img.md-figure')).to_have_count(0)
    images.locator('summary').press('Enter')
    image_file = images.locator('input')
    image_file.set_input_files({'name': 'signal.png', 'mimeType': 'image/png', 'buffer': signal_png(current=True)})
    expect(images.locator('[role=status]')).to_contain_text('0 από 1')
    expect(images.locator('[role=status]')).to_contain_text('δεν ταίριαξαν')
    image = opened.locator('.study-statement img.md-figure')
    expect(image).to_have_count(0)
    image_file.set_input_files({'name': 'renamed.png', 'mimeType': 'image/png', 'buffer': signal_png()})
    expect(images.locator('[role=status]')).to_contain_text('1 από 1')
    expect(image).to_be_visible()
    assert image.evaluate('img => img.naturalWidth === 300 && img.src.startsWith("blob:")')
    expect(opened.locator('[data-study-steps]')).to_be_hidden()
    assert images.evaluate('(d) => d.scrollWidth <= d.clientWidth + 1')
    picker = opened.locator('.study-statement-picker')
    picker.locator('summary').click()
    original = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'tests/test_pdf_preview.py'))['fixture']()
    local_pdf = picker.locator('input[type=file]')
    local_pdf.set_input_files({'name': 'thema.pdf', 'mimeType': 'application/pdf', 'buffer': original+b' '})
    expect(picker.locator('[role=status]')).to_contain_text('Αυτό το PDF δεν έχει')
    expect(opened.locator('.study-pdf')).to_have_count(0)
    local_pdf.set_input_files({'name': 'copy.pdf', 'mimeType': 'application/pdf', 'buffer': original})
    expect(opened.locator('.study-pdf')).to_have_attribute('data-pdf-ready', '2:90', timeout=35000)
    expect(opened.locator('[data-study-steps]')).to_be_hidden()
    opened.locator('.study-try').click()
    expect(opened.locator('[data-study-attempt]')).to_have_value('Δεύτερη προσπάθεια')
    opened.locator('header button').first.click()
    expect(opened).to_have_count(0)
    expect(version.get_by_role('button', name='Επιλογή αρχείου .md')).to_be_focused()
    recent.get_by_role('button', name='Κλείσιμο', exact=True).click()
    expect(recent).to_have_count(0)
    expect(shelf).not_to_contain_text('Δεύτερη προσπάθεια')
    shelf.get_by_role('button', name='Αντίγραφο στα Έγγραφα', exact=True).click()
    expect(shelf).to_have_count(0)
    notes_doc = next(d for d in server.documents.list()['documents'] if d['title'] == 'Προσωπικές σημειώσεις μελέτης')
    copied = server.documents.read({'id': notes_doc['id'], 'path': 'main.md'})['content']
    assert 'Νεότερη σημείωση δεύτερου βήματος.' in copied
    assert 'Το δικό μου μη αποθηκευμένο κείμενο <script>alert(1)</script>' in copied
    assert 'Το δικό μου πρόχειρο δεύτερου βήματος.' not in copied
    assert 'Στόχος είναι να υπολογίσουμε' not in copied
    assert 'Το δικό μου πρόχειρο' not in copied and 'Δεύτερη προσπάθεια' not in copied
    # Return from the new document editor to the private shelf.
    page.evaluate("workspaceOpen('docs')")
    page.locator('[data-study-library]:visible').last.click()
    shelf.locator('[data-study-drafts]').click()
    read_answer.press('Enter')
    drafts.get_by_role('button', name='Επεξεργασία προχείρου', exact=True).press('Enter')
    edit = page.locator('dialog.study-edit')
    field = edit.locator('textarea')
    expect(field).to_be_focused()
    expect(field).to_have_value('Δεύτερη προσπάθεια')
    field.fill('Συνέχεια σε αυτή την έκδοση')
    field.press('Control+s')
    expect(edit.locator('[role=status]')).to_have_text('Αποθηκεύτηκε σε αυτή την έκδοση.')
    field.press('Escape')
    expect(edit).to_have_count(0)
    read_answer.press('Enter')
    expect(drafts.locator('pre')).to_have_text('Συνέχεια σε αυτή την έκδοση')
    expect(shelf).not_to_contain_text('Συνέχεια σε αυτή την έκδοση')
    assert fake.calls[before_copy:] == [], fake.calls[before_copy:]
    # A new page now sees the first text again with the second image.
    # The earlier two-version and offline assertions above stay independent.
    fake.put_file(REPO, PATH, ILLUSTRATED.encode(), 'Owner')
    exam = server.workflow.published()['exams'][0]
    variant_page = context.new_page()
    variant_page.set_viewport_size({'width': 390, 'height': 844})
    variant_page.goto(server.origin + '/#' + server.secret + ':el')
    wait_js(variant_page, '() => settingsLoaded === true && connected && !!data?.snapshot')
    choice = variant_page.locator('.study-image-choice')
    study_dialog = variant_page.locator('dialog[data-study]')

    def choose_images():
        variant_page.evaluate('exam => studyOpen(document,exam.solutions[0],exam)', exam)
        expect(choice).to_be_visible()
        expect(choice).not_to_contain_text('Συνέχεια σε αυτή την έκδοση')
        assert choice.evaluate('d => d.scrollWidth <= d.clientWidth + 1')

    choose_images()
    choice.locator('summary').press('Enter')
    expect(choice.locator('img.md-figure')).to_be_visible()
    expect(choice).not_to_contain_text('Γεωμετρική σειρά')
    choice.get_by_role('button', name='Συνέχεια στην αρχική μελέτη', exact=True).press('Enter')
    expect(study_dialog.locator('[data-study-attempt]')).to_have_value('Συνέχεια σε αυτή την έκδοση')
    expect(study_dialog.locator('img.md-figure')).to_have_count(0)
    study_dialog.locator('header button').first.click()
    expect(study_dialog).to_have_count(0)
    choose_images()
    choice.get_by_role('button', name='Νέα μελέτη με τις τωρινές εικόνες', exact=True).press('Enter')
    expect(study_dialog.locator('.study-statement img.md-figure')).to_be_visible()
    expect(study_dialog.locator('[data-study-steps]')).to_be_hidden()
    expect(study_dialog.locator('[data-study-attempt]')).to_have_value('')
    expect(study_dialog.locator('[data-study-note]').first).to_have_value('')
    study_dialog.locator('header button').first.click()
    expect(study_dialog).to_have_count(0)
    choose_images()
    expect(choice.get_by_role('button', name='Συνέχεια με τις τωρινές εικόνες', exact=True)).to_be_visible()
    choice.locator('header button').click()
    expect(choice).to_have_count(0)
    check_statement_images(variant_page, server.workflow, fake)
    variant_page.close()
    assert not errors, errors
    assert not foreign, foreign
    writes = [c for c in fake.calls if c[0] != 'GET' and c[1].startswith('/repos/')]
    assert not writes, writes
    context.close()
    return {'steps': 3, 'source_line': line, 'revision_history': 2, 'conflict_draft_preserved': True,
            'foreign_requests': 0, 'repository_writes': 0, 'mobile_width': 390, 'inline_pdf_pages': 2,
            'local_source': True, 'local_statement': True, 'local_image': True, 'separate_images': True, 'statement_only': True, 'statement_matches': 2, 'progress_preview': True,
            'private_shelf_edit': True, 'independent_step_conflicts': True, 'local_revision_search': True, 'private_notes_to_editor': True}


def signed_out_reader(browser):
    from playwright.sync_api import expect
    from tools.solutions_demo import exercise, FOLDER, SECOND
    from unittest.mock import patch

    # A separate temporary profile. Use the same board and real endpoints.
    with exercise(pdf=False, focused=True, expanded=True) as app:
        context = browser.new_context(viewport={'width': 390, 'height': 844}, reduced_motion='reduce')
        errors, foreign, paths = [], [], []

        def observe(request):
            if foreign_request(request.url, urlsplit(app.origin)):
                foreign.append(request.method)
            paths.append(urlsplit(request.url).path)

        context.on('request', observe)
        page = context.new_page()
        page.on('pageerror', lambda e: errors.append(type(e).__name__))

        def visit(lang):
            # A different fragment on the same document would keep the old
            # language and session. Leave that document before issuing a ticket.
            page.goto('about:blank')
            start = len(paths)
            page.goto(app.origin + '/solutions.html#boot:' + app.issue_launch_ticket() + ':' + lang)
            first = page.locator('[data-stage=stamped] [data-study-open]')
            expect(first).to_be_visible()
            assert [p for p in paths[start:] if p.startswith('/api/')] == [
                '/api/session-claim', '/api/workflow/board']
            expect(page.locator('html')).to_have_attribute('lang', lang)
            assert page.evaluate("() => !location.hash")
            assert page.evaluate("() => document.documentElement.scrollWidth <= innerWidth")
            assert not page.locator('#statement button').count()
            return first

        try:
            first = visit('el')
            course = page.locator('#course')
            expect(course.locator('option')).to_have_count(2)
            expect(page.locator('#exam option')).to_have_count(2)
            course.select_option(value=SECOND.rsplit('/', 2)[0])
            expect(page.locator('#list article')).to_have_count(12)
            page.locator('#pages button').last.press('Enter')
            expect(page.locator('#list article')).to_have_count(3)
            page.locator('#query').fill('15')
            expect(page.locator('#list article')).to_have_count(1)
            page.locator('[data-copy-action=save]').press('Enter')
            expect(page.locator('[data-copy] [role=status]')).to_contain_text('Λείπουν εικόνες')
            page.locator('#query').fill('')
            course.select_option(value=FOLDER.rsplit('/', 2)[0])
            page.locator('#exam').select_option(value=FOLDER)
            expect(first).to_be_visible()
            assert '/app.js' not in paths and '/ocean.js' not in paths
            page.locator('#privacy').press('Enter')
            expect(page.locator('#data')).to_be_visible()
            page.keyboard.press('Escape')
            expect(page.locator('#data')).to_be_hidden()
            page.locator('#query').fill('συνελιξη')
            expect(page.locator('#list article')).to_have_count(1)
            page.locator('[data-stage=changes] .wf-bcomments summary').press('Enter')
            expect(page.locator('[data-stage=changes] .wf-bc-body')).to_contain_text('όρια')
            page.locator('#query').fill('')
            expect(page.locator('[data-stage=changes] [data-copy]')).to_have_count(0)
            page.locator('[data-filter=published]').press('Space')
            copy = page.locator('[data-stage=stamped] [data-copy]')
            copy.locator('[data-copy-action=save]').press('Enter')
            expect(copy).to_have_attribute('data-copy-state', 'saved')
            expect(copy.locator('[role=status]')).to_contain_text('2/2')
            expect(page.locator('[data-filter=saved]')).to_contain_text('1')
            expect(page.locator('dialog[data-study]')).to_have_count(0)
            first.press('Enter')
            dialog = page.locator('dialog[data-study]')
            image = dialog.locator('.study-statement img.md-figure')
            expect(image).to_be_visible()
            expect(dialog.locator('[data-study-steps]')).to_be_hidden()
            dialog.locator('.study-try').click()
            draft = dialog.locator('[data-study-attempt]')
            draft.fill('Local sample')
            with page.expect_response(lambda response: response.url.endswith('/study/attempt')) as saving:
                draft.press('Control+s')
            assert saving.value.ok
            expect(dialog.locator('.study-attempt [role=status]')).to_have_text('Αποθηκεύτηκε σε αυτή την έκδοση.')
            dialog.locator('header button').first.click()
            expect(dialog).to_have_count(0)
            with patch.object(app.workflow, 'client', side_effect=AssertionError('unexpected network')) as network:
                visit('en')
                across = page.locator('#all-saved')
                expect(across).to_contain_text('2')
                page.locator('#query').fill('2')
                across.press('Enter')
                expect(page.locator('#course')).to_be_hidden()
                expect(page.locator('#list article')).to_have_count(2)
                expect(page.locator('#list .source-course').last).to_contain_text('2026')
                expect(page.locator('#list [data-kind=submission]')).to_have_count(0)
                page.locator('#query').fill('κυκλωματα')
                expect(page.locator('#list article')).to_have_count(1)
                expect(page.locator('#list .source-course')).to_contain_text('Ηλεκτρικά Κυκλώματα')
                assert page.evaluate("() => document.documentElement.scrollWidth <= innerWidth")
                page.once('dialog', lambda d: d.accept())
                page.locator('[data-copy-action=remove]').press('Enter')
                expect(across).to_contain_text('1')
                expect(across).to_be_focused()
                expect(page.locator('#list article')).to_have_count(0)
                page.locator('#by-exam').press('Space')
                expect(page.locator('#query')).to_have_value('2')
                expect(page.locator('#exam')).to_have_value(FOLDER)
                page.locator('#query').fill('')
                page.locator('[data-filter=saved]').press('Space')
                expect(page.locator('#list article')).to_have_count(1)
                copy.locator('[data-copy-action=check]').press('Enter')
                expect(copy.locator('[role=status]')).to_contain_text('Verified files')
                first.press('Enter')
                expect(image).to_be_visible()
                expect(draft).to_have_value('Local sample')
                expect(dialog.locator('[data-study-steps]')).to_be_hidden()
                dialog.locator('[data-study-reveal]').click()
                expect(dialog.locator('[data-study-steps]')).to_contain_text('4/3')
                network.assert_not_called()
            assert not errors and not foreign
            assert not app.workflow.credentials.public()['signed_in']
        finally:
            context.close()
    return {'languages': ['el', 'en'], 'width': 390, 'pdf': False, 'offline_reopen': True, 'selected_copy': True, 'all_saved': True, 'courses': 2, 'missing_image': True,
            'foreign_requests': 0}


def main():
    from playwright.sync_api import sync_playwright
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--browser')
    p.add_argument('--assets', type=Path, help='Previously installed document asset cache')
    p.add_argument('--screenshots', type=Path)
    args = p.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(parents=True, exist_ok=True)
    fake = FakeGitHub().start()
    os.environ['DESMOU_GITHUB_TEST_BASE'] = fake.base
    fake.add_repo(REPO, 'Owner')
    fake.put_file(REPO, PATH, ILLUSTRATED.encode(), 'Owner')
    fake.put_file(REPO, PATH.rsplit('/', 1)[0] + '/' + FIGURE, signal_png(), 'Owner')
    fixture = runpy.run_path(str(Path(__file__).resolve().parents[1] / 'tests/test_pdf_preview.py'))['fixture']
    fake.put_file(REPO, PATH.rsplit('/', 2)[0] + '/thema.pdf', fixture(), 'Owner')
    try:
        with tempfile.TemporaryDirectory() as root, sync_playwright() as pw, offline_public_sources():
            seed(root)
            if args.assets:
                import shutil
                shutil.copytree(args.assets, Path(root) / 'cache' / 'assets', dirs_exist_ok=True)
            with running_server(root) as server:
                server.workflow.credentials = Credentials(MemoryStore())
                server.workflow.set_config({'value': {'repo': REPO, 'client_id': 'Iv23liFAKEFAKEFAKE00', 'app': '',
                                                      'window': 'browser', 'keep_signin': False}, 'expected': None})
                browser = launch(pw, **({'executable_path': args.browser} if args.browser else {}))
                try:
                    result = run(browser, server, fake, args.screenshots)
                    result['solutions_reader'] = signed_out_reader(browser)
                finally:
                    browser.close()
    finally:
        os.environ.pop('DESMOU_GITHUB_TEST_BASE', None)
        fake.stop()
    print(json.dumps({'study_e2e': 'passed', 'github': 'FAKE', **result}))


if __name__ == '__main__':
    main()
