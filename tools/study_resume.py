"""Local Chrome restart test with an offline board, synthetic scans and no real accounts.

The only PDF decoder here is a test adapter for the exact generated files. It never
loads arbitrary input. Production worker fidelity is checked separately by the PDF suites.
"""
from contextlib import nullcontext
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
from unittest.mock import patch

from desmou.workflow.auth import Credentials, MemoryStore
from tools.browser_e2e import running_server
from tools.fake_github import FakeGitHub
from tools.library_recovery import backup, compare, restore, verify
from desmou.workflow import study
from tools.pdf_scan_fixture import long_scan
from tools.pdf_complex_fixture import fixture as complex_pdf
from tools.scene_p1_e2e import choose
from tools.study_e2e import REPO, PATH, BODY
from tools.synthetic_cache import seed, offline_public_sources


def scan_pages(source, count, target):
    """Precompute only the test pages with PDFium and Pillow outside the server."""
    import pypdfium2
    pages = {}
    document = pypdfium2.PdfDocument(source)
    try:
        assert len(document) == count
        for number, zoom in ((1, 90), (target, 90), (target, 115), (1, 115)):
            page = document[number-1]
            bitmap = page.render(scale=zoom / 75)
            try:
                out = io.BytesIO()
                bitmap.to_pil().save(out, 'PNG')
                pages[number, zoom] = dict(page=number, pages=len(document), png=out.getvalue())
            finally:
                bitmap.close()
                page.close()
        assert pages[1, 90]['png'] != pages[target, 90]['png']
    finally:
        document.close()
    return pages


def run():
    run_case(long_scan(), 768, 768, ('first', 'restart', 'recovered', 'sparse'))
    run_case(complex_pdf(), 5, 4, ('first', 'restart'))


def run_case(data, count, target, phases):
    pages = scan_pages(data, count, target)

    def test_render(source, page, zoom, **options):
        if source != data or (page, zoom) not in pages:
            raise OSError('only the selected synthetic fixture is allowed')
        return pages[page, zoom]

    fake = FakeGitHub().start()
    try:
        fake.add_repo(REPO, 'Owner')
        fake.put_file(REPO, PATH, BODY.encode(), 'Owner')
        fake.put_file(REPO, PATH.rsplit('/', 2)[0] + '/thema.pdf', data, 'Owner')
        with tempfile.TemporaryDirectory() as root, offline_public_sources(), patch.dict(
                os.environ, DESMOU_GITHUB_TEST_BASE=fake.base), patch('desmou.api.pdf_http.render', test_render):
            restored = Path(root) / 'recovered profile'
            for phase in phases:
                if phase == 'first':
                    seed(root, courses_panel='popup')
                if phase == 'recovered':
                    totals = verify(snapshot, fingerprint)
                    assert totals['drafts'] == totals['bookmarks'] == totals['notes'] == 1
                    restore(snapshot, fingerprint, restored)
                    assert compare(snapshot, fingerprint, restored)
                    assert not (restored / 'community').exists() and not (restored / 'cache').exists()
                with running_server(restored if phase in ('recovered', 'sparse') else root) as server:
                    if phase == 'sparse':
                        rows = server.workflow.library.list('study')
                        assert len(rows) == 1 and rows[0].value['attempt'] == 'Ενέργεια = 4/3 + 0 + 0'
                        assert rows[0].value['notes'][0]['text'] == 'Μετά την επαναφορά'
                        for i in range(1, 161):
                            row = study.snapshot(server.workflow.library, REPO, f'course/{i}.md',
                                                 f'{i:040x}', 'Δοκιμή', 'x', i)
                            if i in (12, 160):
                                server.workflow.study_attempt(dict(id=row['id'], expected=row['revision'],
                                                                   text='private-' + str(i) + 'x'*11000))
                    server.workflow.credentials = Credentials(MemoryStore())
                    if phase == 'first':
                        choose(server, intro=False)
                        server.workflow.set_config({'value': {'repo': REPO, 'client_id': 'Iv23liFAKEFAKEFAKE00',
                                                    'app': '', 'window': 'browser', 'keep_signin': False}, 'expected': None})
                        server.workflow.board_state({'refresh': True})
                        exam = server.workflow.published()['exams'][0]
                    elif phase == 'restart':
                        exam = server.workflow._last_listing(REPO)['exams'][0]
                    else:
                        assert server.workflow._last_listing(REPO) is None
                    before = len(fake.calls)
                    offline = patch.object(server.workflow, 'client', side_effect=AssertionError('unexpected network'))
                    with offline if phase != 'first' else nullcontext():
                        expected = hashlib.sha256(pages[target, 115]['png']).hexdigest()
                        payload = dict(origin=server.origin, secret=server.secret, exam=exam,
                                       phase=phase, target=target, expected=expected, source=BODY,
                                       statement=base64.b64encode(data).decode('ascii') if phase == 'recovered' else None)
                        subprocess.run(['node', str(Path(__file__).with_suffix('.js'))],
                                       input=json.dumps(payload),
                                       text=True, timeout=110, check=True)
                    if phase == 'recovered':
                        assert not server.workflow._statements
                        assert not any((restored / 'community' / 'files').glob('*'))
                    if phase != 'first':
                        assert len(fake.calls) == before
                if phase == 'first':
                    snapshot, fingerprint = backup(Path(root))
                if phase == 'recovered':
                    assert not compare(snapshot, fingerprint, restored)
                    assert verify(snapshot, fingerprint) == totals
                assert all(method == 'GET' for method, *_ in fake.calls)
            print('Offline resume verified. Pages:', count, 'target:', target, 'PDF bytes:', len(data))
    finally:
        fake.stop()


if __name__ == '__main__':
    run()
