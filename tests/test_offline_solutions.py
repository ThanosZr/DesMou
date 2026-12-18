"""Synthetic published selections across the focused and complete applications."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from desmou.api import offline
from desmou.api.community import CommunityFiles
from desmou.api.workflow import Problem, WorkflowAPI
from desmou.library import RevisionConflict
from desmou.workflow.auth import Credentials, MemoryStore
from tools.browser_e2e import running_server
from tools.solutions_demo import BODY, FOLDER, REPO, SECOND, exercise
from tools.study_e2e import signal_png


def command(row, action='save'):
    info = row['offline']
    return dict(action=action, repo=REPO, path=row['path'], version=info['version'], expected=info['saved'])


def listing(api, folder=FOLDER):
    return next(e for e in api.board_state({'refresh': False})['items'] if e['folder'] == folder)


def restart(root):
    api = WorkflowAPI(root, credentials=Credentials(MemoryStore()))
    api.community = CommunityFiles(root)
    return api


class SelectedSolutions(unittest.TestCase):
    def test_select_before_opening_then_restart_in_both_modes(self):
        with exercise(focused=True, expanded=True) as server:
            api, root = server.workflow, server.workspace_root
            board = api.board_state({'refresh': False})
            self.assertEqual(len(board['items']), 3)
            self.assertEqual(len({e['course_key'] for e in board['items']}), 2)
            self.assertEqual(len(listing(api, SECOND)['solutions']), 15)
            exam = listing(api)
            row, = exam['solutions']
            self.assertNotIn('offline', exam['submissions'][0])
            self.assertEqual(api.reading_copy(command(row))['count'], 4)
            self.assertEqual(api.study_recent({'before': None})['items'], [])
            self.assertFalse(any(s['offline']['saved'] for s in listing(api, SECOND)['solutions']))
            self.assertFalse((root / 'community' / 'sources').exists())
            md = row['markdown']
            query = dict(path=md['path'], sha=md['sha'])
            figure, = md['figures']
            for focused in (False, True):
                with running_server(root, solutions=focused) as other, patch.object(
                        other.workflow, 'client', side_effect=AssertionError('offline network')) as network:
                    fresh = other.workflow
                    fresh.credentials = Credentials(MemoryStore())
                    saved, = listing(fresh)['solutions']
                    self.assertEqual(saved['offline']['version'], saved['offline']['saved'])
                    self.assertEqual(fresh.reading_copy(command(saved, 'check'))['text'], BODY)
                    ref = fresh.published_open(query, study_source=True)
                    self.assertEqual(ref['text'], BODY)
                    self.assertEqual(fresh.published_open(dict(query, figure='figures/signal.png',
                                                              sha=figure['sha']))[1], signal_png())
                    for pdf in (row, exam['statement']):
                        result = fresh.published_open(dict(path=pdf['path'], sha=pdf['sha']))
                        self.assertTrue(fresh.community.pdf(result['file']).startswith(b'%PDF-'))
                    if not focused:
                        fresh.study_attempt(dict(id=ref['study']['id'], expected=ref['study']['revision'],
                                                 text='Synthetic private answer'))
                    else:
                        self.assertEqual(ref['study']['value']['attempt'], 'Synthetic private answer')
                    network.assert_not_called()
            self.assertNotIn(b'Synthetic private answer', api.copies.path.read_bytes())

    def test_damaged_bytes_stale_guard_failed_repair_and_local_removal(self):
        with exercise(pdf=False) as server:
            api = server.workflow
            row, = listing(api)['solutions']
            api.reading_copy(command(row))
            with self.assertRaises(RevisionConflict):
                api.reading_copy(command(row))
            row, = listing(api)['solutions']
            with api.copies.connect(write=True) as db:
                db.execute('UPDATE parts SET data=zeroblob(length(data)) WHERE path LIKE ?', ('%.png',))
            with patch.object(api, 'client', side_effect=AssertionError('unexpected network')):
                with self.assertRaises(Problem) as failure:
                    api.reading_copy(command(row, 'check'))
                self.assertEqual(failure.exception.status, 422)
            with patch.object(api, '_read_blob', side_effect=Problem(404, 'missing')):
                with self.assertRaises(Problem):
                    api.reading_copy(command(row))
            self.assertEqual(api.reading_copy(command(row))['count'], 2)
            self.assertEqual(api.reading_copy(command(row, 'check'))['text'], BODY)
            with patch.object(api, 'client', side_effect=AssertionError('unexpected network')):
                request = command(row, 'remove')
                request['path'] = FOLDER + '/lysi_2'
                self.assertIsNone(api.reading_copy(request)['saved'])
                self.assertFalse(restart(server.workspace_root).copies.index(REPO))
                with self.assertRaises(RevisionConflict):
                    api.reading_copy(request)

    def test_stale_board_during_download_cannot_publish_or_overwrite(self):
        with exercise(pdf=False) as server:
            api = server.workflow
            row, = listing(api)['solutions']
            with self.assertRaises(ValueError):
                api.reading_copy(dict(command(row), number=1))
            for change in (dict(path=FOLDER + '/lysi_3/main.md'), dict(version='0'*64), dict(repo='Other/Repo')):
                with self.assertRaises(RevisionConflict):
                    api.reading_copy(dict(command(row), **change))
            original = api._copy_part

            def change_while_reading(repo, item):
                body = original(repo, item)
                api._published['truncated'] = True
                return body

            with patch.object(api, '_copy_part', side_effect=change_while_reading):
                with self.assertRaises(RevisionConflict):
                    api.reading_copy(command(row))
            self.assertFalse(api.copies.index(REPO))

    def test_changed_figure_only_failed_update_preserves_previous_selection(self):
        from tools.fake_github import FakeGitHub
        from tools.synthetic_cache import offline_public_sources
        import os
        fake = FakeGitHub().start()
        self.addCleanup(fake.stop)
        with tempfile.TemporaryDirectory() as temp, offline_public_sources(), patch.dict(
                os.environ, DESMOU_GITHUB_TEST_BASE=fake.base):
            api = restart(Path(temp).resolve())
            fake.add_repo(REPO, 'Owner')
            api.set_config({'value': {'repo': REPO, 'client_id': '', 'app': '',
                                      'window': 'browser', 'keep_signin': False}, 'expected': None})
            source = FOLDER + '/lysi_2'
            image = source + '/figures/signal.png'
            fake.put_file(REPO, source + '/main.md', BODY.encode(), 'Owner')
            fake.put_file(REPO, image, signal_png(), 'Owner')
            old = api.board_state({'refresh': True})['items'][0]['solutions'][0]
            api.reading_copy(command(old))
            fake.put_file(REPO, image, signal_png(current=True), 'Owner')
            new = api.board_state({'refresh': True})['items'][0]['solutions'][0]
            self.assertEqual(old['sha'], new['sha'])
            self.assertNotEqual(new['offline']['version'], new['offline']['saved'])
            with self.assertRaises(RevisionConflict):
                api.reading_copy(command(old))
            with patch.object(offline, 'MAX_BYTES', 1), self.assertRaises(Problem) as failure:
                api.reading_copy(command(new))
            self.assertEqual(failure.exception.status, 507)
            self.assertEqual(api.copies.index(REPO)[source], old['offline']['version'])
            self.assertEqual(api.copies.read(REPO, old['figures'][0]), signal_png())
            self.assertIsNone(api.copies.read(REPO, new['figures'][0]))
            api.reading_copy(command(new))
            self.assertIsNone(api.copies.read(REPO, old['figures'][0]))
            self.assertEqual(api.copies.read(REPO, new['figures'][0]), signal_png(current=True))

    def test_two_repos_same_paths_across_restarts_and_local_removal(self):
        import os
        from tools.fake_github import FakeGitHub
        from tools.synthetic_cache import offline_public_sources
        from tools.solutions_demo import prepare, EARLIER
        fake = FakeGitHub().start()
        self.addCleanup(fake.stop)
        with tempfile.TemporaryDirectory() as temp, offline_public_sources(), patch.dict(
                os.environ, DESMOU_GITHUB_TEST_BASE=fake.base):
            root = Path(temp).resolve()
            prepare(root, fake, expanded=True)
            api = restart(root)
            other = 'Another/Exercises'
            path = FOLDER + '/lysi_2/main.md'
            fake.add_repo(other, 'Owner')
            fake.put_file(other, path, b'# Second repository', 'Owner')

            def select(repo):
                value, revision = api.config()
                api.set_config(dict(value=dict(value, repo=repo), expected=revision))

            select(REPO)
            api.board_state({'refresh': True})
            first = listing(api)['solutions'][0]
            for folder in (FOLDER, SECOND, EARLIER):
                api.reading_copy(command(listing(api, folder)['solutions'][0]))
            select(other)
            self.assertFalse(api.board_state({'refresh': False})['items'])
            api.board_state({'refresh': True})
            second = listing(api)['solutions'][0]
            self.assertIsNone(second['offline']['saved'])
            with self.assertRaises(RevisionConflict):
                api.reading_copy(command(first))
            api.reading_copy(dict(command(second), repo=other))
            before = len(fake.calls)
            for repo, count, text in ((REPO, 3, BODY), (other, 1, '# Second repository'), (REPO, 3, BODY)):
                select(repo)
                api = restart(root)
                board = api.board_state({'refresh': False})
                self.assertEqual(board['repo'], repo)
                self.assertEqual(sum(bool(s['offline']['saved']) for e in board['items']
                                     for s in e['solutions']), count)
                exam = listing(api)
                row = exam['solutions'][0]
                self.assertEqual(api.reading_copy(dict(command(row, 'check'), repo=repo))['text'], text)
                md = row.get('markdown', row)
                self.assertEqual(api.published_open(dict(path=path, sha=md['sha']))['text'], text)
                if repo == REPO:
                    self.assertTrue(row['stamp'])
                    self.assertFalse(exam['submissions'])
                    self.assertEqual(api.published_open(dict(path=path, figure='figures/signal.png',
                                                             sha=md['figures'][0]['sha']))[1], signal_png())
                    for pdf in (row, exam['statement']):
                        self.assertIn('file', api.published_open(dict(path=pdf['path'], sha=pdf['sha'])))
            for folder in (FOLDER, SECOND, EARLIER):
                row = listing(api, folder)['solutions'][0]
                source = offline.plan(listing(api, folder), row)[0]
                api.reading_copy(dict(command(row, 'remove'), path=source))
            self.assertFalse(restart(root).board_state({'refresh': False})['items'])
            self.assertEqual(len(api.copies.index(other)), 1)
            self.assertEqual(len(fake.calls), before)

    def test_legacy_or_corrupt_index_can_only_be_removed_or_refreshed(self):
        import json
        with exercise(pdf=False) as server:
            api, root = server.workflow, server.workspace_root
            row, = listing(api)['solutions']
            api.reading_copy(command(row))
            key = row['path'].removesuffix('/main.md')
            version = row['offline']['version']
            path = api._board_path()
            original = json.loads(path.read_text(encoding='utf-8'))
            with api.copies.connect(write=True) as db:
                db.execute('DROP TABLE boards')  # existing 0.73 profile
            path.write_text(json.dumps(dict(original, repo='Other/Repo')), encoding='utf-8')
            with patch.object(WorkflowAPI, 'client', side_effect=AssertionError('unexpected network')):
                def unavailable():
                    current = restart(root)
                    result = current.board_state({'refresh': False})
                    self.assertFalse(result['items'])
                    self.assertEqual(result['orphaned'], {key: version})
                    with self.assertRaises(RevisionConflict):
                        current.reading_copy(dict(command(row, 'check'), expected=version))

                unavailable()
                for bad in (b'{', path.read_bytes(), json.dumps(dict(original, exams=[{}])).encode()):
                    api.copies.retain_board(REPO, bad)
                    unavailable()
                api.copies.retain_board(REPO, json.dumps(original).encode())
                recovered = listing(restart(root))
                self.assertFalse(recovered['submissions'])
                self.assertEqual(recovered['solutions'][0]['offline']['saved'], version)
                self.assertIsNone(api.copies.saved_board(REPO, 1))
                api.reading_copy(dict(command(row, 'remove'), path=key, expected=version))
                with api.copies.connect() as db:
                    self.assertEqual(db.execute('SELECT count(*) FROM boards').fetchone()[0], 0)

    def test_switch_during_refresh_or_copy_does_not_cross_repositories(self):
        with exercise(pdf=False) as server:
            api = server.workflow
            row, = listing(api)['solutions']
            original_board = api._board_path().read_bytes()

            def select(repo):
                value, revision = api.config()
                api.set_config(dict(value=dict(value, repo=repo), expected=revision))

            get_part = api._copy_part

            def switch(repo, part):
                data = get_part(repo, part)
                if api._repo() == REPO:
                    select('Other/Solutions')
                return data

            with patch.object(api, '_read_blob', wraps=api._read_blob) as fetch:
                with patch.object(api, '_copy_part', side_effect=switch), self.assertRaises(RevisionConflict):
                    api.reading_copy(command(row))
                fetch.assert_called_once()
            self.assertFalse(api.copies.index(REPO))
            self.assertFalse(api.copies.index('Other/Solutions'))
            select(REPO)
            read = api.published

            def change_source():
                value = read()
                select('Other/Solutions')
                return value

            with patch.object(api, 'published', side_effect=change_source), self.assertRaises(RevisionConflict):
                api.board_state({'refresh': True})
            self.assertEqual(api._board_path().read_bytes(), original_board)
            self.assertFalse(api.board_state({'refresh': False})['items'])

    def test_bounds_and_duplicate_paths(self):
        row = dict(path=FOLDER + '/lysi_2/main.md', size=1, sha='f'*40, format='markdown')
        self.assertTrue(offline.plan({}, row)[2]['allowed'])
        for bad in (dict(row, size=0), dict(row, size=2**20 + 1), dict(row, figures=[row])):
            self.assertFalse(offline.plan({}, bad)[2]['allowed'])
