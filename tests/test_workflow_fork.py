"""D387, slice G1: submitting a solution without a role, through the person's own fork, against a FAKE GitHub
(tools.fake_github, MOCK on a loopback address). The route: the person's fork of the sandbox, the GitHub App
reaching it, the fork brought up to date (merge-upstream), the commit on submissions/<12 hex> in the fork, the
pull request on the sandbox from <login>:submissions/<12 hex>; reviews, key, merge and the Forum post of a pull
request whose head lives in a fork; every refusal. These are mock results: what GitHub itself does with an App's
user token for a pull request from a fork is settled only by the real run on the sandbox."""
import json
import os
import sys
import tempfile
import time
import unittest
from unittest import mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.fake_github import FakeGitHub  # noqa: E402
from desmou.documents import Documents  # noqa: E402
from desmou.workflow import github, key as keys, sandbox  # noqa: E402
from desmou.workflow.auth import Credentials, MemoryStore  # noqa: E402
from desmou.workflow.store import validate_config, validate_outbox  # noqa: E402
from desmou.api.workflow import Problem, WorkflowAPI  # noqa: E402

REPO = 'Org/Sandbox'
FOLDER = '3ο_Εξάμηνο/Σήματα/2025/ΚΑΝ'
PDF = b'%PDF-1.7\n% synthetic solution\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n'


class ForkRoute(unittest.TestCase):
    def setUp(self):
        self.fake = FakeGitHub().start()
        os.environ['DESMOU_GITHUB_TEST_BASE'] = self.fake.base
        self.sandbox = self.fake.add_repo(REPO, 'Owner')
        for login in ('Solver', 'RevA', 'RevB', 'Coord'):
            self.sandbox.permissions[login.lower()] = 'write'
        self.sandbox.code_owners = {'coord'}
        roles = sandbox.roles_file(['Coord'], ['RevA', 'RevB'], maintainers=['Owner'])
        self.fake.put_file(REPO, '.desmou/roles.json', json.dumps(roles).encode(), 'Owner')
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.apis, self.docs = {}, {}

    def tearDown(self):
        os.environ.pop('DESMOU_GITHUB_TEST_BASE', None)
        self.fake.stop()
        self.tmp.cleanup()

    def api(self, login):
        if login not in self.apis:
            self.docs[login] = Documents(self.root / login)
            a = WorkflowAPI(self.root / login, self.docs[login], credentials=Credentials(MemoryStore()))
            a.poll_interval = 0.02
            a.set_config({'value': {'repo': REPO, 'client_id': 'Iv23liFAKEFAKEFAKE00', 'app': 'desmou-test-app', 'window': 'browser', 'keep_signin': False},
                          'expected': None})
            self.apis[login] = a
        return self.apis[login]

    def sign_in(self, login):
        a = self.api(login)
        state = a.login_start()
        self.fake.approve_device(state['user_code'], login)
        for _ in range(200):
            if a.login_state()['status'] != 'waiting':
                break
            time.sleep(0.02)
        self.assertEqual(a.login_state()['status'], 'done')
        return a

    def with_token(self, login):
        a = self.api(login)
        a.set_token(self.fake.token_for(login, prefix='github_pat_'))
        return a

    def prepare(self, a, login, title='Σήματα 2025 ΚΑΝ'):
        d = self.docs[login].create({'title': title, 'format': 'markdown', 'template': 'solution', 'course_id': None, 'course_title': 'Σήματα',
                                     'year': '2025', 'period': 'ΚΑΝ', 'exam_label': '', 'problem': '', 'lang': 'el'})
        a.upload_pdf(d['id'], PDF)
        pv = a.preview({'doc': d['id'], 'folder': FOLDER, 'license': 'CC-BY-SA-4.0'})
        self.assertTrue(pv['ok'], pv)
        prep = a.prepare({'doc': d['id'], 'folder': FOLDER, 'license': 'CC-BY-SA-4.0', 'fingerprint': pv['fingerprint']})
        return d['id'], prep['id'], pv['fingerprint']

    def ready_fork(self, name=None):
        fork = self.fake.fork(REPO, 'Newbie', name)
        self.fake.install_app(fork.full_name)
        return fork

    def writes(self):
        """What was written to a repository (the device code sign-in's own POSTs are not that)."""
        return [c for c in self.fake.calls if c[0] != 'GET' and c[1].startswith('/repos/')]

    # ------------------------------------------------------------ the steps
    def test_the_steps_tick_themselves(self):
        newbie = self.sign_in('Newbie')
        state = newbie.route()
        self.assertEqual((state['route'], state['step'], state['fork'], state['login'], state['app']), ('fork', 'fork', None, 'Newbie', True))
        # a repository of the same name that is not a fork of the sandbox is not the fork
        self.fake.add_repo('Newbie/Sandbox', 'Newbie')
        self.assertEqual(newbie.route()['step'], 'fork')
        del self.fake.repos['newbie/sandbox']
        fork = self.fake.fork(REPO, 'Newbie')  # the person presses GitHub's Fork button
        state = newbie.route()
        self.assertEqual((state['step'], state['fork']), ('install', 'Newbie/Sandbox'))
        self.fake.install_app(fork.full_name)  # the person installs the App on the fork
        state = newbie.route()
        self.assertEqual((state['route'], state['step'], state['fork']), ('fork', None, 'Newbie/Sandbox'))
        self.assertEqual(self.writes(), [], 'asking which step is next writes nothing')

    def test_a_renamed_fork_is_found(self):
        newbie = self.sign_in('Newbie')
        self.ready_fork('my-solutions')
        state = newbie.route()
        self.assertEqual((state['step'], state['fork']), (None, 'Newbie/my-solutions'))

    def test_a_person_with_a_role_goes_direct(self):
        solver = self.sign_in('Solver')
        state = solver.route()
        self.assertEqual((state['route'], state['step'], state['fork']), ('direct', None, None))
        self.assertEqual(self.writes(), [])

    # ------------------------------------------------------------ the submission
    def test_the_submission_goes_through_the_fork(self):
        newbie = self.sign_in('Newbie')
        fork = self.ready_fork()
        doc, sub, fp = self.prepare(newbie, 'Newbie')
        sent = newbie.send({'id': sub, 'fingerprint': fp})
        self.assertEqual((sent['created'], sent['unchanged'], sent['fork']), (True, False, 'Newbie/Sandbox'))
        number = sent['pull']['number']
        branch = next(b for b in fork.refs if b.startswith('submissions/'))
        # the commit is in the fork, nothing was written to the sandbox itself
        self.assertNotIn(branch, self.sandbox.refs)
        self.assertFalse([c for c in self.fake.calls if c[0] != 'GET' and c[1].startswith('/repos/Org/Sandbox/git/')])
        self.assertIn(('POST', '/repos/Newbie/Sandbox/merge-upstream'), self.fake.calls)
        self.assertEqual(len(self.sandbox.pulls), 1)
        pr = self.sandbox.pulls[0]
        self.assertEqual((pr['author'], pr['head_ref'], pr['head_repo'], pr['base_ref']), ('Newbie', branch, 'Newbie/Sandbox', 'main'))
        self.assertFalse(pr['maintainer_can_modify'], 'the maintainer does not get to edit the person\'s fork')
        detail = newbie.pull({'number': number})
        self.assertEqual(detail['pull']['head_repo'], 'Newbie/Sandbox')
        self.assertEqual(detail['pull']['head'], fork.refs[branch])
        self.assertEqual(sorted(f['path'] for f in detail['files']), [FOLDER + '/lysi.pdf', FOLDER + '/lysi/desmou.json', FOLDER + '/lysi/main.md'])
        self.assertEqual({f['path']: f['blob'] for f in detail['files']}[FOLDER + '/lysi.pdf'], keys.git_blob_sha(PDF))
        # the outbox remembers where it went
        item = newbie.outbox()['items'][0]
        self.assertEqual((item['state'], item['pull']['fork']), ('sent', 'Newbie/Sandbox'))
        validate_outbox(item['id'], {k: v for k, v in item.items() if k not in ('id', 'revision', 'doc_title')})
        # sending again changes nothing: same commit, same pull request
        again = newbie.send({'id': sub, 'fingerprint': fp})
        self.assertEqual((again['pull']['number'], again['created'], again['unchanged'], again['fork']), (number, False, True, 'Newbie/Sandbox'))
        self.assertEqual(len(self.sandbox.pulls), 1)
        # the list of submissions to review shows it, with its head's repository
        listed = self.sign_in('RevA').pulls()['items']
        self.assertEqual([(i['pull']['number'], i['pull']['head_repo']) for i in listed], [(number, 'Newbie/Sandbox')])

    def test_review_key_forum_and_merge_of_a_head_in_a_fork(self):
        newbie = self.sign_in('Newbie')
        fork = self.ready_fork()
        doc, sub, fp = self.prepare(newbie, 'Newbie')
        number = newbie.send({'id': sub, 'fingerprint': fp})['pull']['number']
        reva, revb, coord = self.sign_in('RevA'), self.sign_in('RevB'), self.sign_in('Coord')
        head = reva.pull({'number': number})['pull']['head']
        with self.assertRaises(Problem) as c:  # the author of a submission through a fork cannot approve it either
            newbie.review({'number': number, 'event': 'APPROVE', 'body': '', 'head': head})
        self.assertEqual(c.exception.status, 403)
        reva.review({'number': number, 'event': 'APPROVE', 'body': '', 'head': head})
        revb.review({'number': number, 'event': 'APPROVE', 'body': '', 'head': head})
        d = coord.review({'number': number, 'event': 'APPROVE', 'body': '', 'head': head})
        self.assertEqual(d['evaluation']['state'], 'READY_FOR_PUBLICATION')
        self.assertIsNotNone(d['key'])
        # before the merge the files live only in the fork: the Forum post reads them there
        post = coord.forum_post({'number': number})
        self.assertEqual((Path(post['folder']) / 'lysi.pdf').read_bytes(), PDF)
        self.assertIn(d['key']['line'], post['text'])
        merged = coord.merge({'number': number, 'head': head})
        self.assertEqual(merged['evaluation']['state'], 'PUBLISHED')
        main = self.sandbox.trees[self.sandbox.commits[self.sandbox.refs['main']]['tree']]
        self.assertEqual(self.sandbox.blobs[main[FOLDER + '/lysi.pdf']], PDF)
        reader = WorkflowAPI(self.root / 'reader', Documents(self.root / 'reader'), credentials=Credentials(MemoryStore()))
        reader.set_config({'value': {'repo': REPO, 'client_id': '', 'window': 'browser', 'keep_signin': False}, 'expected': None})
        report = reader.verify({'text': post['text']})
        self.assertTrue(report['valid'], report)
        after = coord.forum_post({'number': number})  # after the merge the files are in the sandbox itself
        self.assertEqual((Path(after['folder']) / 'lysi.pdf').read_bytes(), PDF)
        self.assertIn(d['key']['line'], after['text'])

    def test_a_fork_that_is_behind_is_brought_up_to_date(self):
        newbie = self.sign_in('Newbie')
        fork = self.ready_fork()
        old = fork.refs['main']
        self.fake.put_file(REPO, 'NEWS.md', b'later\n', 'Owner')  # the sandbox moved on after the fork was made
        self.assertNotEqual(self.sandbox.refs['main'], old)
        doc, sub, fp = self.prepare(newbie, 'Newbie')
        number = newbie.send({'id': sub, 'fingerprint': fp})['pull']['number']
        branch = next(b for b in fork.refs if b.startswith('submissions/'))
        self.assertEqual(fork.refs['main'], self.sandbox.refs['main'])
        self.assertEqual(fork.commits[fork.refs[branch]]['parents'], [self.sandbox.refs['main']])
        self.assertEqual(sorted(f['path'] for f in newbie.pull({'number': number})['files']),
                         [FOLDER + '/lysi.pdf', FOLDER + '/lysi/desmou.json', FOLDER + '/lysi/main.md'])  # not NEWS.md

    def test_an_update_goes_where_the_first_version_went(self):
        newbie = self.sign_in('Newbie')
        fork = self.ready_fork()
        doc, sub, fp = self.prepare(newbie, 'Newbie')
        number = newbie.send({'id': sub, 'fingerprint': fp})['pull']['number']
        self.sandbox.permissions['newbie'] = 'write'  # a role comes later
        self.assertEqual(newbie.route()['route'], 'direct')
        main = self.docs['Newbie'].read({'id': doc, 'path': 'main.md'})
        self.docs['Newbie'].write({'id': doc, 'path': 'main.md', 'content': main['content'] + '\nΔιόρθωση.\n', 'base': main['sha256']})
        time.sleep(0.01)
        newbie.upload_pdf(doc, PDF.replace(b'synthetic', b'corrected'))
        pv = newbie.preview({'doc': doc, 'folder': FOLDER, 'license': 'CC-BY-SA-4.0'})
        newbie.prepare({'doc': doc, 'folder': FOLDER, 'license': 'CC-BY-SA-4.0', 'fingerprint': pv['fingerprint'], 'id': sub})
        before = fork.refs[next(b for b in fork.refs if b.startswith('submissions/'))]
        sent = newbie.send({'id': sub, 'fingerprint': pv['fingerprint']})
        self.assertEqual((sent['pull']['number'], sent['created'], sent['unchanged'], sent['fork']), (number, False, False, 'Newbie/Sandbox'))
        self.assertEqual(len(self.sandbox.pulls), 1)
        self.assertNotEqual(fork.refs[next(b for b in fork.refs if b.startswith('submissions/'))], before)
        self.assertFalse([b for b in self.sandbox.refs if b.startswith('submissions/')], 'nothing was made in the sandbox itself')
        # a new submission, now that the person has a role, goes straight to the sandbox
        doc2, sub2, fp2 = self.prepare(newbie, 'Newbie', title='Σήματα 2025 ΣΕΠ')
        second = newbie.send({'id': sub2, 'fingerprint': fp2})
        self.assertEqual((second['created'], second['fork']), (True, None))
        self.assertTrue([b for b in self.sandbox.refs if b.startswith('submissions/')])

    # ------------------------------------------------------------ what waits for the person
    def test_nothing_is_written_while_a_step_is_missing(self):
        newbie = self.sign_in('Newbie')
        doc, sub, fp = self.prepare(newbie, 'Newbie')
        with self.assertRaises(Problem) as c:
            newbie.send({'id': sub, 'fingerprint': fp})
        self.assertEqual((c.exception.status, c.exception.details), (409, {'step': 'fork', 'fork': None}))
        self.assertIn('make your own fork', c.exception.reason)
        self.fake.fork(REPO, 'Newbie')
        with self.assertRaises(Problem) as c:
            newbie.send({'id': sub, 'fingerprint': fp})
        self.assertEqual((c.exception.status, c.exception.details), (409, {'step': 'install', 'fork': 'Newbie/Sandbox'}))
        self.assertIn('install the GitHub App', c.exception.reason)
        self.assertEqual(self.writes(), [], 'GitHub was only read')
        self.assertEqual(newbie.outbox()['items'][0]['state'], 'prepared')
        self.fake.install_app('Newbie/Sandbox')
        self.assertTrue(newbie.send({'id': sub, 'fingerprint': fp})['created'])  # the same send now goes on

    def test_the_fork_route_needs_the_apps_sign_in(self):
        newbie = self.with_token('Newbie')
        self.ready_fork()
        doc, sub, fp = self.prepare(newbie, 'Newbie')
        with self.assertRaises(Problem) as c:  # a token has no fork route: the old refusal
            newbie.send({'id': sub, 'fingerprint': fp})
        self.assertEqual(c.exception.status, 403)
        self.assertIn('write access', c.exception.reason)
        with self.assertRaises(Problem) as c:
            newbie.route()
        self.assertEqual(c.exception.status, 403)
        self.assertEqual(self.writes(), [])
        # an App's own sign-in whose token cannot list installations (GitHub refuses it) says what is needed
        client = github.Client(self.fake.token_for('Newbie', prefix='github_pat_'))
        with self.assertRaises(github.GitHubError) as e:
            github.route(client, REPO)
        self.assertEqual(e.exception.status, 403)
        self.assertIn('GitHub App', e.exception.reason)

    def test_a_fork_with_changes_of_its_own_is_refused(self):
        newbie = self.sign_in('Newbie')
        fork = self.ready_fork()
        self.fake.put_file(fork.full_name, 'MINE.md', b'mine\n', 'Newbie')  # the person committed to the fork's main: it is ahead
        doc, sub, fp = self.prepare(newbie, 'Newbie')
        with self.assertRaises(Problem) as c:
            newbie.send({'id': sub, 'fingerprint': fp})
        self.assertEqual(c.exception.status, 409)
        self.assertIn('differs from the sandbox', c.exception.reason)
        self.assertEqual([c for c in self.writes() if c[1] != '/repos/Newbie/Sandbox/merge-upstream'], [])
        self.assertEqual(self.sandbox.pulls, [])
        # and when the sandbox has moved too, the two have diverged: a conflict
        self.fake.put_file(REPO, 'NEWS.md', b'later\n', 'Owner')
        with self.assertRaises(Problem) as c:
            newbie.send({'id': sub, 'fingerprint': fp})
        self.assertEqual(c.exception.status, 409)
        self.assertIn('make a new fork', c.exception.reason)
        self.assertEqual(self.sandbox.pulls, [])

    def test_the_app_not_allowed_to_open_the_pull_request(self):
        newbie = self.sign_in('Newbie')
        fork = self.ready_fork()
        self.sandbox.app_installed = False  # the owner has not installed the App on the sandbox
        doc, sub, fp = self.prepare(newbie, 'Newbie')
        with self.assertRaises(Problem) as c:
            newbie.send({'id': sub, 'fingerprint': fp})
        self.assertEqual(c.exception.status, 403)
        self.assertIn('did not let the App open the pull request', c.exception.reason)
        self.assertEqual(self.sandbox.pulls, [])
        self.assertTrue([b for b in fork.refs if b.startswith('submissions/')], 'the commit in the fork is kept')
        self.sandbox.app_installed = True
        sent = newbie.send({'id': sub, 'fingerprint': fp})  # the retry makes only the pull request
        self.assertEqual((sent['created'], sent['unchanged']), (True, True))

    def test_a_submission_of_another_account_is_not_continued(self):
        self.sign_in('Newbie')
        self.fake.fork(REPO, 'Other')
        client = github.Client(self.fake.token_for('Newbie'))
        with self.assertRaises(github.GitHubError) as e:
            github.route(client, REPO, fork='Other/Sandbox')
        self.assertEqual(e.exception.status, 409)

    def test_a_published_submission_is_not_sent_again(self):
        newbie = self.sign_in('Newbie')
        self.ready_fork()
        doc, sub, fp = self.prepare(newbie, 'Newbie')
        number = newbie.send({'id': sub, 'fingerprint': fp})['pull']['number']
        for login in ('RevA', 'RevB', 'Coord'):
            a = self.sign_in(login)
            a.review({'number': number, 'event': 'APPROVE', 'body': '', 'head': a.pull({'number': number})['pull']['head']})
        coord = self.apis['Coord']
        coord.merge({'number': number, 'head': coord.pull({'number': number})['pull']['head']})
        with self.assertRaises(Problem) as c:
            newbie.send({'id': sub, 'fingerprint': fp})
        self.assertEqual((c.exception.status, c.exception.reason), (409, 'this submission was already published; prepare a new one'))

    # ------------------------------------------------------------ the pages that open, the records
    @mock.patch.dict('desmou.api.workflow.DEFAULT_CONFIG', {'repo': '', 'client_id': '', 'app': ''})  # D393: the shipped defaults off, to test the empty case
    def test_the_pages_that_open(self):
        a = self.api('Newbie')
        opened = []
        a.open_link = opened.append
        a.open({'what': 'fork'})
        a.open({'what': 'install'})
        self.assertEqual(opened, [self.fake.base + '/Org/Sandbox/fork', self.fake.base + '/apps/desmou-test-app/installations/new'])
        value, revision = a.config()
        a.set_config({'value': {**value, 'app': ''}, 'expected': revision})
        with self.assertRaises(Problem) as c:  # without the App's name there is no page to open
            a.open({'what': 'install'})
        self.assertEqual(c.exception.status, 409)

    @mock.patch.dict('desmou.api.workflow.DEFAULT_CONFIG', {'repo': '', 'client_id': '', 'app': ''})  # D393: the shipped defaults off, to test the empty case
    def test_the_configuration_and_the_outbox_record(self):
        base = {'repo': REPO, 'client_id': '', 'window': 'browser', 'keep_signin': False}
        validate_config('current', base)  # a record kept before the App's name existed
        validate_config('current', {**base, 'app': 'desmou-sandbox-app'})
        for bad in ('Not A Slug', '-x', 'x' * 70, 3, 'a/b'):
            with self.assertRaises(ValueError):
                validate_config('current', {**base, 'app': bad})
        with self.assertRaises(ValueError):
            validate_config('current', {**base, 'other': 1})
        with self.assertRaises(ValueError):
            validate_config('current', {'repo': REPO})
        self.assertEqual(WorkflowAPI(self.root / 'x', Documents(self.root / 'x'), credentials=Credentials(MemoryStore())).config()[0]['app'], '')
