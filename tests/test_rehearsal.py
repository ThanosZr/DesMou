"""The offline exercise uses the solver's normal protocol, with no external transport."""
import base64
import hashlib
import json
import secrets
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from desmou import ocr_line
from desmou.api.rehearsal import DEMO, EXAMPLE, proposal
from desmou.api.workflow import WorkflowAPI, Problem
from desmou.workflow.auth import Credentials, MemoryStore
from tests.test_ocr_model import Server
from tests.test_focus import MockGit
from desmou.api.focus import file_path


class ExerciseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.api = WorkflowAPI(Path(tmp.name), credentials=Credentials(MemoryStore()))
        self.api.focus.folder = Path(tmp.name) / 'empty'
        self.route = self.api.focus_routes.handle
        self.state = self.route({'op': 'beginPractice'})

    def call(self, op, **args):
        return self.route(dict(op=op, practice=self.state['practice'], asActor=self.state['actor'], **args))

    def switch(self, actor):
        self.state = self.call('switchActor', actor=actor)

    def send(self, text, head=None):
        ticket = self.call('preview', item=DEMO, sha=self.call('read', item=DEMO)['sha'],
                           text=text, number=1 if head else None, head=head)
        return self.call('send', ticket=ticket['ticket'], text=text)['head']

    def test_isolation(self):
        self.assertEqual(len(set(self.state['people'])), 4)
        self.assertTrue(self.state['synthetic'])
        self.assertEqual(self.state['kinds'], ['solvers', 'reviewers', 'reviewers', 'coordinators'])
        old = self.state.copy()
        self.call('draft', item=DEMO, text='mine')
        t = self.call('preview', item=DEMO, sha=self.call('read', item=DEMO)['sha'], text='edited')
        self.switch(1)
        self.assertIsNone(self.call('read', item=DEMO)['draft'])
        self.assertRaises(Problem, self.call, 'forget')
        self.assertRaises(Problem, self.route, dict(op='draft', item=DEMO, text='unmarked'))
        self.assertRaises(Problem, self.route, dict(op='endPractice', practice=old['practice'], asActor=0))
        self.switch(0)
        self.assertRaises(Problem, self.call, 'send', ticket=t['ticket'], text='edited')
        self.assertEqual(self.call('read', item=DEMO)['draft']['text'], 'mine')
        self.assertRaises(Problem, self.call, 'switchActor', actor=True)
        self.assertRaises(Problem, self.call, 'addActor', role='maintainers')
        self.assertFalse(self.call('endPractice')['repo'])
        self.assertRaises(Problem, self.call, 'read', item=DEMO)
        self.assertFalse(self.api.focus.db.exists())
        self.state = self.route(dict(op='beginPractice'))
        self.assertNotEqual(self.state['people'], old['people'])
        self.assertIsNone(self.call('read', item=DEMO)['draft'])

    def test_reopening_keeps_work_and_each_profile_keeps_its_own_pins(self):
        self.call('pin', item=DEMO, on=True)
        self.call('draft', item=DEMO, text='Local change')
        again = self.route(dict(op='beginPractice'))
        self.assertEqual(again['practice'], self.state['practice'])
        self.assertEqual(again['people'], self.state['people'])
        self.assertEqual(again['pins'], [DEMO])
        self.switch(2)
        self.assertEqual(self.state['pins'], [])
        self.assertIsNone(self.call('read', item=DEMO)['draft'])
        self.switch(0)
        self.assertEqual(self.state['pins'], [DEMO])
        self.assertEqual(self.call('read', item=DEMO)['draft']['text'], 'Local change')
        self.assertFalse(self.api.focus.db.exists())

    def test_correction_independence_and_refresh(self):
        self.state = self.call('addActor', role='reviewers')
        self.assertEqual(len(set(self.state['people'])), 5)
        first = self.send('x = 1')
        review = lambda head, event='APPROVE': self.call('review', number=1, head=head, event=event, body='check')
        self.assertRaises(Problem, review, first)
        self.switch(1)
        review(first)
        self.switch(4)
        review(first, 'REQUEST_CHANGES')
        self.switch(0)
        second = self.send('x = 1, since 1 + 1 = 2', first)
        self.assertNotEqual(first, second)
        self.switch(1)
        self.assertRaises(Problem, review, first)
        self.assertEqual(self.call('detail', number=1)['evaluation']['reviewers'], [])
        review(second)
        review(second)
        self.switch(3)
        self.assertRaises(Problem, self.call, 'merge', number=1, head=second)
        self.switch(4)
        review(second)
        self.assertRaises(Problem, self.call, 'merge', number=1, head=second)
        self.switch(3)
        review(second)
        self.assertTrue(self.call('merge', number=1, head=second)['merged'])
        self.assertEqual(self.call('read', item=DEMO)['text'], EXAMPLE.decode())
        self.assertEqual(self.call('update')['updates'], [DEMO])
        self.assertIn('since', self.call('read', item=DEMO)['text'])
        for actor in (0, 1, 2, 4):
            self.switch(actor)
            self.assertIsNone(self.state['checked'])
            self.assertEqual(self.call('read', item=DEMO)['text'], EXAMPLE.decode())
            self.assertEqual(self.call('update')['updates'], [DEMO])
            self.assertIn('since', self.call('read', item=DEMO)['text'])
            self.assertEqual(self.call('update')['updates'], [])
        self.switch(3)
        self.assertIsNotNone(self.state['checked'])
        self.assertEqual(self.call('update')['updates'], [])
        self.assertFalse(self.api.focus.db.exists())

    def test_local_team_proposal(self):
        people = [dict(login='example-' + str(i), role=r) for i, r in enumerate(self.state['kinds'])]
        self.assertRaises(Problem, self.call, 'teamProposal', people=people)
        self.call('endPractice')
        rules = self.route(dict(op='teamProposal', people=people))
        self.assertEqual(rules['required_reviews'], 2)
        self.assertFalse(rules['maintainers'])
        for bad in ['EXAMPLE-2', self.state['people'][0], '', 'user name', 'wrong-']:
            self.assertRaises(Problem, proposal, people[:-1] + [dict(role='coordinators', login=bad)])
        self.assertRaises(Problem, proposal, people[1:])
        self.assertFalse(self.api.focus.db.exists())


class SeparateProfiles(unittest.TestCase):
    """Four loopback servers and four independent users, one shared in-memory Git fixture."""

    def test_revision_and_offline_copies(self):
        git = MockGit()
        names = ['local' + secrets.token_hex(4) + 'x' for _ in range(4)]
        git.rules.update(solvers=names[:1], reviewers=names[1:3], coordinators=names[3:])
        sha = git.seed(DEMO, EXAMPLE)
        row = dict(code='D', title='Example', label='Draft', state='draft', revision=sha,
                   group='', slot='K26', docs=[])
        servers = []
        route = '/api/workflow/focus'

        def call(who, op, expected=200, **args):
            status, value = servers[who].req(route, dict(op=op, **args))
            self.assertEqual(status, expected, op)
            return value

        for i, name in enumerate(names):
            srv = Server(self)
            servers.append(srv)
            flow = srv.s.workflow
            flow.credentials = Credentials(MemoryStore())
            flow.http = git
            folder = flow.root / 'example'
            flow.focus.folder = folder
            src = folder / file_path(DEMO)
            src.parent.mkdir(parents=True)
            src.write_bytes(EXAMPLE)
            (folder/'index.json').write_text(json.dumps(dict(repo=git.repo_id, default='solver', rows={DEMO: row})))
            call(i, 'token', token='ghp_' + '0' * 24 + name)
            self.assertEqual(call(i, 'connect')['login'], name)

        def submit(text, **kw):
            ticket = call(0, 'preview', item=DEMO, text=text, sha=sha, **kw)['ticket']
            call(1, 'send', expected=409, ticket=ticket, text=text)
            return call(0, 'send', ticket=ticket, text=text)['head']

        def review(i, head, event='APPROVE', expected=200):
            call(i, 'review', expected=expected, head=head, number=1, event=event, body='Check')

        call(1, 'draft', item=DEMO, text='Local note', sha=sha)
        self.assertIsNone(call(0, 'read', item=DEMO)['draft'])
        first = submit('x = 1')
        review(0, first, expected=403)
        review(1, first)
        review(2, first, 'REQUEST_CHANGES')
        second = submit('x = 1, 1 + 1 = 2', number=1, head=first)
        review(1, first, expected=409)
        self.assertEqual(call(3, 'detail', number=1)['evaluation']['reviewers'], [])
        review(2, second)
        call(3, 'merge', expected=403, head=second, number=1)
        review(1, second)
        review(3, second)
        call(3, 'merge', head=second, number=1)
        for i in range(4):
            self.assertEqual(call(i, 'update')['updates'], [DEMO])
            call(i, 'forget')
            self.assertEqual(call(i, 'read', item=DEMO)['text'], 'x = 1, 1 + 1 = 2')
            self.assertEqual((servers[i].s.workflow.focus.folder / file_path(DEMO)).read_bytes(), EXAMPLE)
        self.assertEqual(call(1, 'read', item=DEMO)['draft']['text'], 'Local note')


class LineTests(unittest.TestCase):
    def test_install_is_explicit_and_checked(self):
        import io
        result = b'model-bytes'
        calls = []

        def fetch(url, timeout):
            calls.append(url)
            stream = io.BytesIO(result)
            stream.geturl = lambda: url
            return stream

        with tempfile.TemporaryDirectory() as root, patch.object(ocr_line, 'SIZE', len(result)):
            f = Path(root) / 'test.onnx'
            self.assertIsNone(ocr_line.load_bytes(f, None, False, fetch))
            self.assertEqual(calls, [])
            self.assertRaises(ValueError, ocr_line.load_bytes, f, None, True, fetch)
            self.assertFalse(f.exists())
            with patch.object(ocr_line, 'SHA', hashlib.sha256(result).hexdigest()):
                self.assertEqual(ocr_line.load_bytes(f, None, True, fetch), result)
                self.assertEqual(ocr_line.load_bytes(f, None, False, fetch), result)
                self.assertEqual(ocr_line.load_bytes(Path(root)/'other', f, False, fetch), result)
                self.assertEqual(calls, [ocr_line.URL, ocr_line.URL])

    def test_line_endpoint(self):
        server = Server(self)
        url = '/api/ocr-line'
        data = dict(width=32, rgb=base64.b64encode(bytes(32 * 48 * 3)).decode(), install=False)
        self.assertEqual(server.req(url, data), (200, {'missing': True}))
        for invalid in [dict(width=True), dict(width=1281), dict(install=1), dict(rgb='?'), dict(rgb=''), dict(extra=3)]:
            self.assertEqual(server.req(url, {**data, **invalid})[0], 400)
        with patch.object(ocr_line, 'load_bytes', return_value=b'local'), patch.object(ocr_line, 'decode', return_value='x+1=2'):
            self.assertEqual(server.req(url, data), (200, {'text': 'x+1=2'}))
        server.s.ocr_models.busy.acquire()
        try:
            self.assertEqual(server.req(url, data)[0], 429)
        finally:
            server.s.ocr_models.busy.release()
        server.s.solutions = True
        self.assertEqual(server.req(url, data)[0], 403)
