"""Private notes are pinned to verified source bytes, survive restart and never publish."""
import copy
import os
import tempfile
import unittest
from pathlib import Path

from desmou.api.community import CommunityFiles
from desmou.api.workflow import WorkflowAPI, Problem
from desmou.documents import Documents
from desmou.library import Library, RevisionConflict
from desmou.workflow.auth import Credentials, MemoryStore
from desmou.workflow import study
from tools.fake_github import FakeGitHub, blob_id

REPO = 'Org/Sandbox'
PATH = '3ο_Εξάμηνο/Σήματα/2025/ΕΠΑΝ/lysi_2/main.md'
BODY = '# Θέμα 2\n\n## Εκφώνηση\nΥπολόγισε την ενέργεια.\n\n## Λύση\n### Βήμα 1\nΤετράγωνο.\n### Βήμα 2\nΆθροισμα.\n'


class Study(unittest.TestCase):
    def setUp(self):
        self.fake = FakeGitHub().start()
        os.environ['DESMOU_GITHUB_TEST_BASE'] = self.fake.base
        self.fake.add_repo(REPO, 'Owner')
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.api = WorkflowAPI(self.root, Documents(self.root), credentials=Credentials(MemoryStore()))
        self.api.community = CommunityFiles(self.root)
        self.api.set_config({'value': {'repo': REPO, 'client_id': 'Iv23liFAKEFAKEFAKE00', 'app': '',
                                     'window': 'browser', 'keep_signin': False}, 'expected': None})

    def tearDown(self):
        os.environ.pop('DESMOU_GITHUB_TEST_BASE', None)
        self.fake.stop()
        self.tmp.cleanup()

    def open(self, body=BODY):
        data = body.encode()
        self.fake.put_file(REPO, PATH, data, 'Owner')
        self.api.published()
        return self.api.published_open({'path': PATH, 'sha': blob_id(data)})

    def note(self, row, text='Έλεγξε το άθροισμα', line=7):
        return self.api.study_note({'id': row['id'], 'expected': row['revision'], 'line': line, 'text': text})

    def test_resume_from_board_after_restart_repairs_only_matching_published_source(self):
        self.open()
        self.api.board_state({'refresh': True})
        request = dict(path=PATH, sha=blob_id(BODY.encode()))
        pinned = self.api.published_open(request, study_source=True)
        record = pinned['study']
        self.api.study_attempt(dict(id=record['id'], expected=record['revision'], text='only-in-private-store'))
        cache = self.root / 'community' / 'sources' / request['sha']
        self.assertEqual(cache.read_bytes()[32:], BODY.encode())
        restarted = WorkflowAPI(self.root, Documents(self.root), credentials=Credentials(MemoryStore()))
        restarted.community = CommunityFiles(self.root)
        before = len(self.fake.calls)
        reopened = restarted.published_open(request, study_source=True)
        self.assertEqual(reopened['study']['value']['attempt'], 'only-in-private-store')
        self.assertEqual(reopened['text'], BODY)
        self.assertEqual(len(self.fake.calls), before)
        with self.assertRaises(ValueError):
            restarted.published_open(dict(path=PATH), study_source=True)
        with self.assertRaises(Problem):
            restarted.published_open(dict(request, sha='f'*40), study_source=True)
        cache.write_bytes(cache.read_bytes()[:-1] + b'!')
        self.assertEqual(restarted.published_open(request, study_source=True)['text'], BODY)
        self.assertEqual(cache.read_bytes()[32:], BODY.encode())
        self.assertGreater(len(self.fake.calls), before)
        before = len(self.fake.calls)
        restarted.published_open(request)  # direct reader and P10 still fetch
        self.assertGreater(len(self.fake.calls), before)

    def test_bookmark_scoped_to_pdf_and_source_with_independent_conflicts(self):
        row = self.open()['study']
        key = dict(id=row['id'], file='b'*64)
        read = self.api.study_page
        empty = dict(revision=None, value=None)
        self.assertEqual(read(key), empty)
        change = dict(key, expected=None, value=dict(page=768, zoom=135))
        first = read(change)
        self.assertEqual(first['value'], change['value'])
        self.assertEqual(read(dict(key, file='a'*64)), empty)
        self.assertEqual(self.api.study_read({'id': row['id']})['revision'], row['revision'])
        self.note(row)
        self.assertEqual(read(key), first)
        other = self.open(BODY + 'changed')['study']
        self.assertEqual(read(dict(key, id=other['id'])), empty)
        with self.assertRaises(RevisionConflict):
            read(dict(change, value=None))
        for value in (True, {}, dict(page=1, zoom=True), dict(page=-2, zoom=90), dict(page=1, zoom=1001),
                      dict(page=100001, zoom=100), dict(page=2, zoom=80, text='excluded')):
            with self.assertRaises(ValueError):
                read(dict(change, expected=first['revision'], value=value))
        for bad in (dict(key, file='../file'), dict(key, id=False), dict(key, value=None)):
            with self.assertRaises(ValueError):
                read(bad)
        cleared = read(dict(key, expected=first['revision'], value=None))
        self.assertIsNone(cleared['value'])
        self.assertEqual(read(key), cleared)
        with self.assertRaises(RevisionConflict):
            read(change)

    def test_large_scan_cache_and_limit(self):
        from tools.pdf_scan_fixture import long_scan
        from desmou.workflow.published import MAX_PDF
        from desmou.workflow.key import git_blob_sha
        data = long_scan()
        self.assertTrue(9 * 1024**2 < len(data) < MAX_PDF)
        cache = self.api.community
        digest = cache.keep(data)
        blob = git_blob_sha(data)
        self.assertEqual(cache.listed_pdf(blob, len(data), MAX_PDF), digest)
        self.assertIsNone(cache.listed_pdf(blob, len(data), len(data)-1))
        self.assertIsNone(cache.listed_pdf('a'*40, len(data), MAX_PDF))
        with (cache.folder / digest).open('r+b') as out:
            out.seek(-1, 2)
            out.write(b'X')
        self.assertIsNone(cache.listed_pdf(blob, len(data), MAX_PDF))
        self.assertEqual(cache.keep(data), digest)
        self.assertEqual(cache.pdf(digest), data)

    def test_source_cache_is_bounded_and_checks_both_digests(self):
        from desmou.api.community import MAX_SOURCES
        from hashlib import sha256
        cache = self.api.community
        for i in range(MAX_SOURCES + 2):
            data = str(i).encode()
            blob = blob_id(data)
            cache.keep_source(blob, data)
        folder = self.root / 'community' / 'sources'
        self.assertEqual(len(list(folder.iterdir())), MAX_SOURCES)
        self.assertEqual(cache.listed_source(blob, len(data)), data)
        self.assertIsNone(cache.listed_source(blob, 0))
        other = b'x'*len(data)
        (folder / blob).write_bytes(sha256(other).digest() + other)
        self.assertIsNone(cache.listed_source(blob, len(data)))
        (folder / blob).write_bytes(sha256(other).digest() + data)
        self.assertIsNone(cache.listed_source(blob, len(data)))
        with self.assertRaises(ValueError):
            cache.keep_source(blob, other)

    def test_progress_preserves_notes_and_revision_guards(self):
        old = self.note(self.open()['study'])

        def mark(row, line, done):
            return self.api.study_note(dict(id=row['id'], expected=row['revision'], line=line, done=done))

        first = mark(old, 9, True)
        with self.assertRaises(RevisionConflict):
            mark(old, 7, True)
        with self.assertRaises(RevisionConflict):
            self.note(old)
        second = mark(first, 7, True)
        self.assertEqual(second['value']['done'], [7, 9])
        self.assertEqual(self.open()['study']['value']['done'], [7, 9])
        last = mark(second, 9, False)
        self.assertEqual(last['value']['notes'], old['value']['notes'])
        self.assertEqual(last['value']['done'], [7])
        for line, done in [(True, True), (999, True), (0, False), (7, 1)]:
            with self.assertRaises(ValueError):
                mark(last, line, done)
        for invalid in [[True], [9, 7], [7, 7], [0], [999], None]:
            with self.assertRaises(ValueError):
                study.validate(last['id'], dict(last['value'], done=invalid))
        self.assertFalse(self.open(BODY + 'changed')['study']['value'].get('done'))

    def test_private_attempt_is_revision_guarded_and_isolated_from_step_writes(self):
        def save(row, text):
            return self.api.study_attempt(dict(id=row['id'], expected=row['revision'], text=text))

        first = self.open()['study']
        before = len(self.fake.calls)
        draft = '    1 + x  \n\n**Έλεγχος**'
        written = save(first, draft)
        noted = self.note(written)
        with self.assertRaises(RevisionConflict):
            save(written, 'stale')
        for bad in ['x' * 12001, 'x\x00', 42, False]:
            with self.assertRaises(ValueError):
                save(noted, bad)
        self.assertEqual(Library(self.root).get('study', first['id']).value['attempt'], draft)
        self.assertEqual(self.fake.calls[before:], [])
        newer = self.open(BODY + 'changed')['study']
        self.assertNotIn('attempt', newer['value'])
        self.assertEqual(self.api.study_read({'id': first['id']})['value']['attempt'], draft)
        cleared = save(noted, '  ')
        self.assertNotIn('attempt', cleared['value'])
        self.assertEqual(noted['value']['notes'], cleared['value']['notes'])
        self.assertFalse((self.root / 'community' / 'outbox').exists())

    def test_exact_blob_notes_history_restart_and_no_network_writes(self):
        old = self.open()['study']
        before = len(self.fake.calls)
        old = self.note(old)
        read = self.api.study_read({'id': old['id']})
        self.assertEqual(read['value']['notes'][0]['line'], 7)
        self.assertEqual(self.fake.calls[before:], [])  # local work has no GitHub request, even a GET
        self.assertEqual(Library(self.root).get('study', old['id']).value, read['value'])
        new = self.open(BODY.replace('Άθροισμα.', 'Άθροισμα γεωμετρικής σειράς.'))['study']
        self.assertNotEqual(new['id'], old['id'])
        self.assertEqual(new['value']['notes'], [])
        history = self.api.study_read({'id': new['id']})['versions']
        self.assertEqual({v['sha'] for v in history}, {old['value']['sha'], new['value']['sha']})
        self.assertEqual(self.api.study_read({'id': old['id']})['value']['notes'][0]['text'], 'Έλεγξε το άθροισμα')
        self.assertFalse((self.root / 'community' / 'outbox').exists())

    def test_two_windows_cannot_overwrite_and_empty_text_removes_only_its_step(self):
        row = self.open()['study']
        first = self.note(row)
        with self.assertRaises(RevisionConflict):
            self.note(row, 'stale overwrite')
        second = self.note(first, 'Δεύτερη σημείωση', 9)
        removed = self.note(second, '', 7)
        self.assertEqual([(n['line'], n['text']) for n in removed['value']['notes']], [(9, 'Δεύτερη σημείωση')])
        self.assertEqual(len(Library(self.root).history('study', row['id'])), 4)
        self.api.library.save('study', row['id'], None, removed['revision'])
        with self.assertRaises(KeyError):
            self.api.study_read({'id': row['id']})
        with self.assertRaises(KeyError):
            self.note(removed, 'stale after deletion')
        self.assertEqual(self.open()['study']['value']['notes'], [])

    def test_stale_blob_does_not_create_notes_and_line_endings_match_the_renderer(self):
        row = self.open(BODY.replace('\n', '\r'))['study']
        self.assertEqual(row['value']['lines'], BODY.count('\n') + 1)
        before = len(self.api.library.list('study'))
        with self.assertRaises(Problem):
            self.api.published_open({'path': PATH, 'sha': '0' * 40})
        self.assertEqual(len(self.api.library.list('study')), before)
        for line in (0, row['value']['lines'] + 1, True, '7'):
            with self.assertRaises(ValueError):
                self.note(row, 'invalid anchor', line)

    def test_import_cannot_change_identity_or_forge_a_review(self):
        row = self.open()['study']
        for key, value in [('sha', 'f' * 40), ('path', '../private.md'), ('repo', 'Other/Repo'),
                           ('notes', [{'line': 1, 'text': 'x', 'updated': 1, 'approved': True}])]:
            bad = copy.deepcopy(row['value']);bad[key] = value
            with self.assertRaises(ValueError):
                study.validate(row['id'], bad)
        for text in ('x' * 4001, 'x\x00y', '\ud800'):
            with self.assertRaises(ValueError):
                self.note(row, text)

    def test_local_search_crosses_revisions_and_does_not_fetch_source(self):
        old = self.note(self.open()['study'], 'Έλεγξε το μέτρο. <script>private</script>')
        newer = self.note(self.open(BODY + 'New revision')['study'], 'Δεύτερη μέθοδος')
        before = len(self.fake.calls)
        result = self.api.study_search({'query': 'μετρο', 'before': None})
        self.assertEqual([x['id'] for x in result['items']], [old['id']])
        self.assertEqual(result['items'][0]['snippets'][0]['text'], old['value']['notes'][0]['text'])
        self.assertIsNone(result['next'])
        rows = self.api.study_search({'query': 'σηματα', 'before': None})['items']
        self.assertEqual([x['id'] for x in rows], [newer['id'], old['id']])
        self.assertEqual(self.fake.calls[before:], [])
        for request in [{'query': 'x'*161, 'before': None}, {'query': '', 'before': True},
                        {'query': '', 'before': -1}, {'query': '', 'before': 2**63},
                        {'query': '', 'before': None, 'repo': 'evil'}]:
            with self.assertRaises(ValueError):
                self.api.study_search(request)

    def test_search_pages_empty_matches_tombstones_and_bounded_snippets(self):
        library = self.api.library
        for i in range(90):
            row = study.snapshot(library, REPO, f'course/{i}.md', f'{i:040x}', 'Page', 'x', i)
            self.note(row, ('unique needle' if i == 0 else 'private '+str(i))+'x'*700, 1)
        # A page may contain no match; the continuation must still advance.
        a = self.api.study_search({'query': 'needle', 'before': None})
        self.assertEqual(a['items'], [])
        self.assertIsInstance(a['next'], int)
        b = self.api.study_search({'query': 'needle', 'before': a['next']})
        self.assertEqual(len(b['items']), 1)
        self.assertIsNone(b['next'])
        self.assertEqual(len(b['items'][0]['snippets'][0]['text']), 240)
        self.assertTrue(b['items'][0]['snippets'][0]['truncated'])
        seen, cursor = [], None
        while True:
            page = self.api.study_search({'query': '', 'before': cursor})
            self.assertLessEqual(len(page['items']), 25)
            seen += [x['id'] for x in page['items']]
            cursor = page['next']
            if cursor is None:
                break
        self.assertEqual(len(seen), 90)
        self.assertEqual(len(set(seen)), 90)
        deleted = library.get('study', seen[0])
        library.save('study', deleted.entity_id, None, deleted.revision)
        self.assertNotIn(deleted.entity_id, [x['id'] for x in self.api.study_search({'query': '', 'before': None})['items']])

    def test_notes_index_and_document_do_not_publish_or_copy_the_saved_attempt(self):
        row = self.note(self.open()['study'], 'saved note')
        before = len(self.fake.calls)
        version = {'id': row['id'], 'expected': row['revision']}
        written = self.api.study_attempt(dict(version, text='attempt-only-needle'))
        with self.assertRaises(RevisionConflict):
            self.api.study_document(dict(version, lang='en'))
        version['expected'] = written['revision']
        with self.assertRaises(RevisionConflict):
            self.api.study_document(dict(version, expected=True, lang='en'))
        self.assertEqual(self.api.study_search({'query': 'attempt-only-needle', 'before': None})['items'], [])
        matches = self.api.study_search({'query': 'saved note', 'before': None})['items']
        self.assertEqual([item['id'] for item in matches], [row['id']])
        self.assertNotIn('attempt-only-needle', repr(matches))
        saved = self.api.study_document(dict(version, lang='en'))
        content = (self.root / 'private' / 'documents' / saved['id'] / 'main.md').read_text('utf-8')
        self.assertIn('saved note', content)
        self.assertNotIn('attempt-only-needle', content)
        self.assertEqual(self.fake.calls[before:], [])
        self.assertFalse((self.root / 'community' / 'outbox').exists())

    def test_notes_reader_and_concurrent_windows(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier
        saved = self.note(self.open()['study'])
        req = {'id': saved['id'], 'expected': saved['revision']}
        barrier = Barrier(2)

        def write(text):
            barrier.wait(timeout=5)
            try:
                return self.api.study_attempt(dict(req, text=text))
            except RevisionConflict:
                return None

        with ThreadPoolExecutor(max_workers=2) as pool:
            winners = [r for r in pool.map(write, ('private A', 'private B')) if r]
        self.assertEqual(len(winners), 1)
        notes = self.api.study_notes({'id': saved['id']})
        self.assertEqual(notes, dict(id=saved['id'], revision=winners[0]['revision'], notes=saved['value']['notes']))
        with self.assertRaises(RevisionConflict):
            self.api.study_document(dict(req, lang='el'))
        with self.assertRaises(RevisionConflict):
            self.api.study_note(dict(req, expected=True, text='bad', line=1))
        with self.assertRaises(ValueError):
            self.api.study_notes({'id': saved['id'], 'attempt': True})

    def test_copy_to_documents_is_private_literal_and_revision_guarded(self):
        old = self.note(self.open()['study'], '```\n<script>private</script>\n```\nΣημείωση')
        before = len(self.fake.calls)
        request = {'id': old['id'], 'expected': old['revision'], 'lang': 'el'}
        saved = self.api.study_document(request)
        path = self.root / 'private' / 'documents' / saved['id'] / 'main.md'
        text = path.read_text('utf-8')
        self.assertIn(old['value']['sha'], text)
        self.assertIn('````text\n```\n<script>private</script>', text)
        self.assertNotIn('Υπολόγισε την ενέργεια', text)
        self.assertNotIn('Άθροισμα.', text)
        self.assertEqual(self.fake.calls[before:], [])
        self.assertFalse((self.root / 'community' / 'outbox').exists())
        self.note(old, 'changed')
        with self.assertRaises(RevisionConflict):
            self.api.study_document(request)
        self.assertEqual(len(self.api.documents.list()['documents']), 1)


if __name__ == '__main__':
    unittest.main()
