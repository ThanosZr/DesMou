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


if __name__ == '__main__':
    unittest.main()
