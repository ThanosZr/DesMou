"""T008/T009 (USER D135) end to end against a FAKE GitHub (tools.fake_github, MOCK on a loopback
address): sign-in with a device code, a document submitted as a pull request, two reviewers and
the coordinator, the confirmation key, the merge, the Forum post and the key check. These results
are mock results; they are not evidence of a working integration with github.com."""
import hashlib
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.fake_github import FakeGitHub  # noqa: E402
from desmou.documents import Documents  # noqa: E402
from desmou.workflow import auth, key as keys, sandbox  # noqa: E402
from desmou.workflow.auth import Credentials, MemoryStore  # noqa: E402
from desmou.api.workflow import Problem, WorkflowAPI  # noqa: E402

REPO = 'Org/Sandbox'
PDF = b'%PDF-1.7\n% synthetic solution\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n'


class Workflow(unittest.TestCase):
    def setUp(self):
        self.fake = FakeGitHub().start()
        os.environ['DESMOU_GITHUB_TEST_BASE'] = self.fake.base
        repo = self.fake.add_repo(REPO, 'Owner')
        for login in ('Solver', 'RevA', 'RevB', 'Coord'):
            repo.permissions[login.lower()] = 'write'
        repo.code_owners = {'coord'}
        roles = sandbox.roles_file(['Coord'], ['RevA', 'RevB'], maintainers=['Owner'])
        self.fake.put_file(REPO, '.desmou/roles.json', json.dumps(roles).encode(), 'Owner')
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.docs = Documents(self.root)
        self.apis = {}

    def tearDown(self):
        os.environ.pop('DESMOU_GITHUB_TEST_BASE', None)
        self.fake.stop()
        self.tmp.cleanup()

    def api(self, login):
        """DesMou of one person (same documents folder for the solver; the others only review)."""
        if login not in self.apis:
            a = WorkflowAPI(self.root / login if login != 'Solver' else self.root, self.docs if login == 'Solver' else Documents(self.root / login),
                            credentials=Credentials(MemoryStore()))
            a.poll_interval = 0.02
            a.set_config({'value': {'repo': REPO, 'client_id': 'Iv23liFAKEFAKEFAKE00', 'window': 'browser', 'keep_signin': False},
                          'expected': None})
            self.apis[login] = a
        return self.apis[login]

    def sign_in(self, login):
        a = self.api(login)
        state = a.login_start()
        self.assertRegex(state['user_code'], r'[0-9A-F]{4}-[0-9A-F]{4}')
        self.assertEqual(state['verification_uri'], self.fake.base + '/login/device')
        self.fake.approve_device(state['user_code'], login)
        for _ in range(200):
            if a.login_state()['status'] != 'waiting':
                break
            time.sleep(0.02)
        self.assertEqual(a.login_state()['status'], 'done')
        self.assertEqual(a.status()['account']['login'], login)
        return a

    def document(self):
        d = self.docs.create({'title': 'Σήματα 2025 ΚΑΝ', 'format': 'markdown', 'template': 'solution', 'course_id': None, 'course_title': 'Σήματα',
                              'year': '2025', 'period': 'ΚΑΝ', 'exam_label': '', 'problem': '', 'lang': 'el'})
        return d['id']

    def test_a_figure_of_a_markdown_solution_travels_in_lysi(self):
        """D395: `![](figures/x.png)` of a Markdown solution is saved in the document's folder and goes with the submission as
        lysi/figures/x.png (the package build is local: no GitHub behaviour is claimed here, fake or real)."""
        solver = self.sign_in('Solver')
        doc = self.document()
        folder = '3ο_Εξάμηνο/Σήματα/2025/ΚΑΝ'
        png = b'\x89PNG\r\n\x1a\n' + bytes(range(64))
        figure = self.docs.import_bytes(doc, 'διάγραμμα.png', png)
        self.assertEqual(figure['path'], 'figures/διάγραμμα.png')
        solver.upload_pdf(doc, PDF)
        pv = solver.preview({'doc': doc, 'folder': folder, 'license': 'CC-BY-SA-4.0'})
        self.assertTrue(pv['ok'], pv)
        paths = [f['path'] for f in pv['files']]
        self.assertIn(folder + '/lysi/figures/διάγραμμα.png', paths)
        self.assertEqual(next(f['sha256'] for f in pv['files'] if f['path'].endswith('/figures/διάγραμμα.png')), hashlib.sha256(png).hexdigest())

    def test_send_markdown_without_pdf(self):
        solver = self.sign_in('Solver')
        text = '# Λύση του θέματος 2\n\n$R=1$\n'
        doc = self.docs.create_from_text({'title': 'Λύση 2', 'course_id': None, 'course_title': 'Σήματα',
                                          'year': '2025', 'period': 'ΚΑΝ', 'exam_label': '', 'problem': '2', 'lang': 'el'},
                                         'solution.md', text.encode())
        folder = '3ο_Εξάμηνο/Σήματα/2025/ΚΑΝ'
        req = {'doc': doc['id'], 'folder': folder, 'license': 'CC-BY-SA-4.0'}
        solver.upload_pdf(doc['id'], PDF)
        attached = solver.preview(req)
        solver.remove_pdf({'doc': doc['id']})
        native = solver.preview(req)
        self.assertTrue(native['ok'])
        self.assertIsNone(native['pdf'])
        with self.assertRaises(Problem) as c:
            solver.prepare({**req, 'fingerprint': attached['fingerprint']})
        self.assertEqual(c.exception.status, 409)
        prep = solver.prepare({**req, 'fingerprint': native['fingerprint']})
        sent = solver.send({'id': prep['id'], 'fingerprint': native['fingerprint']})
        detail = solver.pull({'number': sent['pull']['number']})
        files = {f['path']: f['blob'] for f in detail['files']}
        self.assertEqual(set(files), {folder + '/lysi_2/' + f for f in ('main.md', 'desmou.json')})
        self.assertEqual(files[folder + '/lysi_2/main.md'], keys.git_blob_sha(text.encode()))

        reviewer = self.api('RevA')
        (markdown,) = detail['markdowns']
        read = {'number': sent['pull']['number'], 'head': detail['pull']['head'],
                'path': markdown['path'], 'sha': markdown['sha']}
        self.assertEqual(reviewer.pull_open(read)['text'], text)
        with self.assertRaises(Problem) as c:
            reviewer.pull_open({**read, 'head': '0' * 40})
        self.assertEqual(c.exception.status, 409)

    def test_full_workflow(self):
        solver = self.sign_in('Solver')
        doc = self.document()
        folder = '3ο_Εξάμηνο/Σήματα/2025/ΚΑΝ'
        native = solver.preview({'doc': doc, 'folder': folder, 'license': 'CC-BY-SA-4.0'})
        self.assertTrue(native['ok'])
        self.assertIsNone(native['pdf'])
        self.assertEqual([f['kind'] for f in native['files']], ['source', 'manifest'])
        solver.upload_pdf(doc, PDF)
        pv = solver.preview({'doc': doc, 'folder': folder, 'license': 'CC-BY-SA-4.0'})
        self.assertTrue(pv['ok'], pv)
        self.assertEqual(pv['pdf'], 'chosen')
        paths = [f['path'] for f in pv['files']]
        self.assertEqual(paths[0], folder + '/lysi.pdf')
        self.assertIn(folder + '/lysi/main.md', paths)
        with self.assertRaises(Problem) as c:
            solver.prepare({'doc': doc, 'folder': folder, 'license': 'CC-BY-SA-4.0', 'fingerprint': '0' * 64})
        self.assertEqual(c.exception.status, 409)
        prep = solver.prepare({'doc': doc, 'folder': folder, 'license': 'CC-BY-SA-4.0', 'fingerprint': pv['fingerprint']})
        sent = solver.send({'id': prep['id'], 'fingerprint': pv['fingerprint']})
        self.assertTrue(sent['created'])
        number = sent['pull']['number']
        again = solver.send({'id': prep['id'], 'fingerprint': pv['fingerprint']})  # idempotent: same commit, same pull request
        self.assertEqual((again['pull']['number'], again['created'], again['unchanged']), (number, False, True))
        self.assertEqual(len(self.fake.repos['org/sandbox'].pulls), 1)
        files = {f['path']: f['blob'] for f in solver.pull({'number': number})['files']}
        self.assertEqual(files[folder + '/lysi.pdf'], keys.git_blob_sha(PDF))

        with self.assertRaises(Problem) as c:  # the solver cannot approve their own submission
            solver.review({'number': number, 'event': 'APPROVE', 'body': '', 'head': solver.pull({'number': number})['pull']['head']})
        self.assertEqual(c.exception.status, 403)

        reva, revb, coord = self.sign_in('RevA'), self.sign_in('RevB'), self.sign_in('Coord')
        head = reva.pull({'number': number})['pull']['head']
        d = reva.review({'number': number, 'event': 'REQUEST_CHANGES', 'body': 'Λάθος πρόσημο στο (2).', 'head': head})
        self.assertEqual(d['evaluation']['state'], 'CHANGES_REQUESTED')

        # The solver fixes the file and sends an update to the same pull request.
        main = self.docs.read({'id': doc, 'path': 'main.md'})
        self.docs.write({'id': doc, 'path': 'main.md', 'content': main['content'] + '\nΔιόρθωση πρόσημου.\n', 'base': main['sha256']})
        time.sleep(0.01)
        solver.upload_pdf(doc, PDF.replace(b'synthetic', b'corrected'))
        pv2 = solver.preview({'doc': doc, 'folder': folder, 'license': 'CC-BY-SA-4.0'})
        prep2 = solver.prepare({'doc': doc, 'folder': folder, 'license': 'CC-BY-SA-4.0', 'fingerprint': pv2['fingerprint'], 'id': prep['id']})
        self.assertEqual(prep2['value']['state'], 'prepared')
        sent2 = solver.send({'id': prep['id'], 'fingerprint': pv2['fingerprint']})
        self.assertEqual((sent2['pull']['number'], sent2['created'], sent2['unchanged']), (number, False, False))
        with self.assertRaises(Problem) as c:  # a review of the version the reviewer saw before the update
            revb.review({'number': number, 'event': 'APPROVE', 'body': '', 'head': head})
        self.assertEqual(c.exception.status, 409)

        head2 = reva.pull({'number': number})['pull']['head']
        self.assertNotEqual(head, head2)
        reva.review({'number': number, 'event': 'APPROVE', 'body': '', 'head': head2})
        d = revb.review({'number': number, 'event': 'APPROVE', 'body': 'Σωστό.', 'head': head2})
        self.assertEqual((d['evaluation']['state'], d['evaluation']['missing']), ('IN_REVIEW', {'reviewers': 0, 'coordinator': True}))
        self.assertIsNone(d['key'])
        with self.assertRaises(Problem):
            coord.merge({'number': number, 'head': head2})  # not ready: the coordinator has not approved
        d = coord.review({'number': number, 'event': 'APPROVE', 'body': '', 'head': head2})
        self.assertEqual(d['evaluation']['state'], 'READY_FOR_PUBLICATION')
        k = d['key']['key']
        coord_review = [r for r in d['reviews'] if r['user'] == 'Coord'][-1]
        self.assertIn(d['key']['line'], coord_review['body'])  # the key is on GitHub, in the coordinator's own approval
        with self.assertRaises(Problem) as c:
            reva.merge({'number': number, 'head': head2})  # only a coordinator publishes (DesMou's rule)
        self.assertEqual(c.exception.status, 403)
        merged = coord.merge({'number': number, 'head': head2})
        self.assertEqual(merged['evaluation']['state'], 'PUBLISHED')
        self.assertEqual(merged['key']['key'], k)

        post = coord.forum_post({'number': number})
        self.assertIn(d['key']['line'], post['text'])
        folder_out = Path(post['folder'])
        self.assertEqual((folder_out / 'lysi.pdf').read_bytes(), PDF.replace(b'synthetic', b'corrected'))
        self.assertTrue((folder_out / 'post-bbcode.txt').is_file())

        # Anyone can check the key, without signing in.
        reader = WorkflowAPI(self.root / 'reader', Documents(self.root / 'reader'), credentials=Credentials(MemoryStore()))
        reader.set_config({'value': {'repo': REPO, 'client_id': '', 'window': 'browser', 'keep_signin': False}, 'expected': None})
        report = reader.verify({'text': post['text']})
        self.assertTrue(report['valid'], report)
        self.assertEqual((report['reviewers'], report['coordinator'], report['merged']), (['RevA', 'RevB'], 'Coord', True))
        good = keys.verify(post['text'], reader.client(required=False), pdf=(folder_out / 'lysi.pdf').read_bytes())
        self.assertTrue(good['valid'], good)
        bad_pdf = keys.verify(post['text'], reader.client(required=False), pdf=PDF)
        self.assertFalse(bad_pdf['valid'])
        self.assertIn('not one of the approved files', bad_pdf['reason'])
        forged = post['text'].replace(k, keys.compute(REPO, number, head, '0' * 64, 'Coord'))
        self.assertFalse(reader.verify({'text': forged})['valid'])
        self.assertFalse(reader.verify({'text': k})['valid'])  # no place named

    def test_refusals(self):
        solver = self.sign_in('Solver')
        doc = self.document()
        solver.upload_pdf(doc, PDF)
        folder = '3ο_Εξάμηνο/Σήματα/2025/ΚΑΝ'
        pv = solver.preview({'doc': doc, 'folder': folder, 'license': 'CC0-1.0'})
        prep = solver.prepare({'doc': doc, 'folder': folder, 'license': 'CC0-1.0', 'fingerprint': pv['fingerprint']})
        # A change after "Prepare" is refused at "Send".
        main = self.docs.read({'id': doc, 'path': 'main.md'})
        self.docs.write({'id': doc, 'path': 'main.md', 'content': main['content'] + 'x', 'base': main['sha256']})
        with self.assertRaises(Problem) as c:
            solver.send({'id': prep['id'], 'fingerprint': pv['fingerprint']})
        self.assertEqual(c.exception.status, 409)
        # Without write access (an invitation not accepted yet): with the GitHub App's sign-in the fork route
        # asks for the person's fork (D387, tests/test_workflow_fork.py); with a token, which has no fork route,
        # GitHub refuses and DesMou says so.
        self.fake.repos['org/sandbox'].permissions.pop('solver')
        pv = solver.preview({'doc': doc, 'folder': folder, 'license': 'CC0-1.0'})
        prep = solver.prepare({'doc': doc, 'folder': folder, 'license': 'CC0-1.0', 'fingerprint': pv['fingerprint']})
        with self.assertRaises(Problem) as c:
            solver.send({'id': prep['id'], 'fingerprint': pv['fingerprint']})
        self.assertEqual((c.exception.status, c.exception.details), (409, {'step': 'fork', 'fork': None}))
        solver.set_token(self.fake.token_for('Solver', prefix='github_pat_'))
        with self.assertRaises(Problem) as c:
            solver.send({'id': prep['id'], 'fingerprint': pv['fingerprint']})
        self.assertEqual(c.exception.status, 403)
        self.assertIn('write access', c.exception.reason)
        signed_out = WorkflowAPI(self.root / 'x', Documents(self.root / 'x'), credentials=Credentials(MemoryStore()))
        with self.assertRaises(Problem) as c:
            signed_out.client()
        self.assertEqual(c.exception.status, 401)

    def test_token_and_refresh(self):
        a = self.api('Solver')
        with self.assertRaises(Problem):
            a.set_token('gh' + 'p_' + '0' * 36)  # a classic token's shape (built at run time: the privacy gate rejects token shapes)
        token = self.fake.token_for('Solver', prefix='github_pat_')
        self.assertEqual(a.set_token(token)['login'], 'Solver')
        self.assertEqual(a.status()['account']['method'], 'token')
        a.logout()
        self.assertFalse(a.status()['account']['signed_in'])
        # An expired device-code token is refreshed with the refresh token, without a client secret.
        b = self.sign_in('RevA')
        stored = dict(b.credentials._read())
        stored['expires_at'] = int(time.time()) - 10
        b.credentials.set(stored)
        fresh = b.credentials.token()
        self.assertNotEqual(fresh, stored['access'])
        self.assertEqual(self.fake.tokens[fresh], 'RevA')

    @mock.patch.dict('desmou.api.workflow.DEFAULT_CONFIG', {'repo': '', 'client_id': '', 'app': ''})  # D393: the shipped defaults off, to test the empty case
    def test_device_errors(self):
        a = self.api('Solver')
        a.set_config({'value': {'repo': REPO, 'client_id': '', 'window': 'browser', 'keep_signin': False}, 'expected': a.config()[1]})
        with self.assertRaises(Problem) as c:
            a.login_start()
        self.assertEqual(c.exception.status, 409)
        self.assertEqual(auth.device_poll('Iv23liFAKEFAKEFAKE00', 'nope')[0], 'error')

    def test_the_shipped_defaults(self):
        # D393: the sandbox, its GitHub App and the App's public name come with DesMou; what the person saves replaces them, an empty field means «not set».
        from desmou.api import workflow as wf
        from desmou.workflow.store import APP_SLUG, REPO, validate_config
        self.assertEqual((wf.SANDBOX_REPO, wf.SANDBOX_CLIENT_ID, wf.SANDBOX_APP),
                         ('desmou-sandbox/desmou-solutions-sandbox', 'Iv23liETx4vwbWzeFHz3', 'desmou-sandbox-desmou-sandbox'))
        self.assertTrue(auth.valid_client_id(wf.SANDBOX_CLIENT_ID) and REPO.fullmatch(wf.SANDBOX_REPO) and APP_SLUG.fullmatch(wf.SANDBOX_APP))
        validate_config('current', wf.DEFAULT_CONFIG)
        with tempfile.TemporaryDirectory() as tmp:
            a = WorkflowAPI(Path(tmp), Documents(Path(tmp)), credentials=Credentials(MemoryStore()))
            value, revision = a.config()
            self.assertEqual({k: value[k] for k in ('repo', 'client_id', 'app')},
                             {'repo': wf.SANDBOX_REPO, 'client_id': wf.SANDBOX_CLIENT_ID, 'app': wf.SANDBOX_APP})
            self.assertIsNone(revision)
            self.assertEqual(a.status()['config']['client_id'], wf.SANDBOX_CLIENT_ID)  # the page sees it: the sign-in button is not disabled
            self.assertEqual(a._repo(), wf.SANDBOX_REPO)
            a.set_config({'value': {'repo': 'Org/Other', 'client_id': 'Iv23liOTHEROTHEROTH0', 'app': '', 'window': 'browser', 'keep_signin': False}, 'expected': revision})
            value, revision = a.config()
            self.assertEqual((value['repo'], value['client_id'], value['app']), ('Org/Other', 'Iv23liOTHEROTHEROTH0', wf.SANDBOX_APP))  # saved values win, the empty one takes the default
            a.set_config({'value': {'repo': '', 'client_id': '', 'app': '', 'window': 'app', 'keep_signin': True}, 'expected': revision})
            value, _ = a.config()
            self.assertEqual((value['repo'], value['client_id'], value['window'], value['keep_signin']), (wf.SANDBOX_REPO, wf.SANDBOX_CLIENT_ID, 'app', True))

    def test_device_code_refusals_are_reasons(self):
        # Checks of T008 (D152): the owner forgets "Enable Device Flow" (sandbox step 6) or
        # pastes the App ID; GitHub's answer becomes a reason, never an escaped exception.
        a = self.api('Solver')
        cases = [((400, {'error': 'device_flow_disabled'}), 409, 'the App has no device flow (owner: enable it)'),
                 ((200, {'error': 'device_flow_disabled'}), 409, 'the App has no device flow (owner: enable it)'),
                 ((401, {'error': 'incorrect_client_credentials'}), 409, 'wrong client ID'),
                 ((404, {'message': 'Not Found'}), 409, 'wrong client ID'),
                 ((422, {'error': 'unsupported'}), 502, 'GitHub refused the sign-in (unsupported)')]
        for answer, status, reason in cases:
            self.fake.device_refusal = answer
            with self.assertRaises(Problem) as c:
                a.login_start()
            self.assertEqual((c.exception.status, c.exception.reason), (status, reason), answer)
            self.assertIsNone(a.login_state())
        self.fake.device_refusal = None
        self.assertEqual(a.login_start()['status'], 'waiting')

    def test_an_unwrapped_github_error_is_answered(self):
        from desmou.api import workflow as route
        from desmou.workflow.github import GitHubError

        class Handler:
            path = '/api/github/status'
            server = type('S', (), {'workflow_slot': threading.BoundedSemaphore(1), 'workflow': self.api('Solver')})()
            def reply(self, status, data):
                self.answer = (status, data)
        h = Handler()
        with mock.patch.object(route, '_body', lambda handler: {}), \
                mock.patch.object(h.server.workflow, 'status', side_effect=GitHubError(0, 'network: URLError')):
            self.assertTrue(route.handle(h, 'POST'))
        self.assertEqual(h.answer, (502, {'error': 'network: URLError', 'details': None}))

    def test_kit_and_open(self):
        a = self.api('Solver')
        opened = []
        a.open_link = opened.append
        form = dict(maintainer='Owner', coordinators=['Coord'], reviewers=['RevA', 'RevB'])
        calls = len(self.fake.calls)
        for authors, count in (([], 1), (['REVb', 'Solver'], 1), (['coord', 'Reva'], 0)):
            observed = a.kit(dict(form, solvers=authors, check=True, reveal=True))
            self.assertEqual(observed, {'panel': dict(checked=len(authors) or 1, possible=count,
                                                      hypothetical=not authors)})
        with self.assertRaises(Problem) as c:
            a.kit(dict(form, solvers=['COORD', 'RevA']))
        self.assertIn('independent review panel', c.exception.reason)
        for invalid in (dict(check=1), dict(solvers='A'), dict(reviewers=None)):
            with self.assertRaises(ValueError):
                a.kit(dict(form, **invalid))
        self.assertEqual(len(self.fake.calls), calls)
        self.assertFalse((a.root / 'sandbox-kit').exists())
        kit = a.kit(form)
        self.assertIn('.github/CODEOWNERS', kit['files'])
        self.assertTrue((Path(kit['folder']) / '.desmou' / 'roles.json').is_file())
        with self.assertRaises(Problem) as c:  # the maintainer is a person, never the repository's owner by default (D143)
            a.kit({'coordinators': ['Coord'], 'reviewers': ['RevA', 'RevB']})
        self.assertEqual((c.exception.status, c.exception.reason), (400, 'invalid maintainer'))
        with self.assertRaises(Problem) as c:  # the owner as coordinator is not one of the two reviewers
            a.kit({'maintainer': 'Owner', 'coordinators': ['Owner'], 'reviewers': ['Owner', 'RevB']})
        self.assertEqual((c.exception.status, c.exception.reason), (400, 'the reviewers must be at least 2 people other than the coordinator'))
        a.open({'what': 'pull', 'number': 3})
        a.open({'what': 'token'})
        self.assertEqual(opened[0], self.fake.base + '/Org/Sandbox/pull/3')
        self.assertIn('target_name=Org', opened[1])
        with self.assertRaises(ValueError):
            a.open({'what': 'https://evil.example/'})
        # The owner's setup pages (D143): fixed kinds, pre-filled from the configured repository.
        a.open({'what': 'new-app'})
        self.assertTrue(opened[2].startswith(self.fake.base + '/organizations/Org/settings/apps/new?'))
        a.open({'what': 'upload'})
        self.assertEqual(opened[3], self.fake.base + '/Org/Sandbox/upload/main')

    @mock.patch.dict('desmou.api.workflow.DEFAULT_CONFIG', {'repo': '', 'client_id': '', 'app': ''})  # D393: the shipped defaults off, to test the empty case
    def test_setup_pages(self):
        from urllib.parse import parse_qs, urlsplit
        from desmou.api.workflow import SETUP_PAGES, setup_page
        web, repo = 'https://github.com', 'desmou-sandbox/desmou-solutions-sandbox'
        app = urlsplit(setup_page(web, 'new-app', repo))
        self.assertEqual(app.path, '/organizations/desmou-sandbox/settings/apps/new')
        q = parse_qs(app.query)
        self.assertEqual({k: v[0] for k, v in q.items()}, {
            'name': 'DesMou Sandbox (desmou-sandbox)', 'url': 'https://github.com/ThanosZr/DesMou', 'public': 'false',
            'webhook_active': 'false', 'contents': 'write', 'pull_requests': 'write'})
        self.assertNotIn('secret', app.query)
        personal = urlsplit(setup_page(web, 'new-app-personal', repo))
        self.assertEqual(personal.path, '/settings/apps/new')
        self.assertEqual(setup_page(web, 'new-app-personal', '').split('?')[0], web + '/settings/apps/new')
        long = urlsplit(setup_page(web, 'new-app', 'a-very-long-organization-name/x'))
        self.assertEqual(parse_qs(long.query)['name'], ['DesMou Sandbox'])  # GitHub App names: at most 34 characters
        repo_new = urlsplit(setup_page(web, 'new-repo', repo))
        self.assertEqual((repo_new.path, {k: v[0] for k, v in parse_qs(repo_new.query).items()}),
                         ('/new', {'name': 'desmou-solutions-sandbox', 'owner': 'desmou-sandbox', 'visibility': 'public'}))
        self.assertEqual(setup_page(web, 'new-repo', ''), web + '/new?name=desmou-solutions-sandbox&visibility=public')
        self.assertEqual(setup_page(web, 'new-org', ''), web + '/account/organizations/new?plan=free')
        self.assertEqual(setup_page(web, 'upload', repo), web + '/' + repo + '/upload/main')
        self.assertEqual(setup_page(web, 'rulesets', repo), web + '/' + repo + '/settings/rules')
        self.assertEqual(setup_page(web, 'collaborators', repo), web + '/' + repo + '/settings/access')
        self.assertEqual(setup_page(web, 'people', repo), web + '/orgs/desmou-sandbox/people')
        self.assertEqual(setup_page(web, 'apps', repo), web + '/organizations/desmou-sandbox/settings/apps')
        for what in ('upload', 'rulesets', 'collaborators', 'people', 'apps', 'repo', 'new-app'):
            self.assertIsNone(setup_page(web, what, ''), what)
        self.assertEqual(set(SETUP_PAGES), {'new-org', 'new-repo', 'upload', 'rulesets', 'new-app', 'new-app-personal', 'apps',
                                            'people', 'collaborators', 'repo', 'fork'})
        self.assertEqual(setup_page(web, 'fork', repo), web + '/' + repo + '/fork')  # D387: the person's Fork button (a fork route, G1)
        self.assertIsNone(setup_page(web, 'fork', ''))
        a = self.api('Solver')
        a.open_link = lambda url: None
        a.set_config({'value': {**a.config()[0], 'repo': ''}, 'expected': a.config()[1]})
        with self.assertRaises(Problem) as c:
            a.open({'what': 'upload'})
        self.assertEqual(c.exception.status, 409)
        # The DesMou GitHub window when chosen and a Chromium is known; else the system browser.
        a.set_config({'value': {**a.config()[0], 'window': 'app', 'keep_signin': False}, 'expected': a.config()[1]})
        windows = []
        a.open_window = lambda url, keep: windows.append((url, keep)) or 'started'
        self.assertEqual(a.open({'what': 'device'})['where'], 'window')
        self.assertEqual(windows, [(self.fake.base + '/login/device', False)])
        a.open_window = lambda url, keep: None
        self.assertEqual(a.open({'what': 'device'})['where'], 'browser')
        from desmou.api.forum_window import ForumWindow, GitHubWindow
        w = GitHubWindow(self.root)
        self.assertEqual((w.kept_profile.name, w.PREFIX), ('github-profile', 'desmou-github-'))
        self.assertEqual(ForumWindow(self.root).kept_profile.name, 'forum-profile')


if __name__ == '__main__':
    unittest.main()
