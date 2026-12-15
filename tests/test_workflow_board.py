"""D407 (USER 09/12/2026, D406 (a)): the solutions repository on the course pages. The pure board (desmou.workflow.board)
on hostile input, then the backend against the FAKE GitHub (tools.fake_github, a MOCK on a loopback address): published
files with the stamp of the pull request that brought them or without one, submissions at each stage with the reviews'
comments, a withdrawn one left out, what is kept on this device and read back with no call, a refresh that reads only what
changed, GitHub's count respected, a submission's PDF opened into the public cache, and the course of an exam named from
the catalogue DesMou already has. What github.com itself answers is settled only by the real run."""
import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.fake_github import FakeGitHub, blob_id  # noqa: E402
from desmou.api.community import CommunityFiles  # noqa: E402
from desmou.documents import Documents  # noqa: E402
from desmou.workflow import board, github, key as keys, model, published, sandbox  # noqa: E402
from desmou.workflow.auth import Credentials, MemoryStore  # noqa: E402
from desmou.api.workflow import BOARD_RESERVE, Problem, WorkflowAPI  # noqa: E402

REPO = 'Org/Sandbox'
A = '3ο_Εξάμηνο/Σήματα/2025/ΚΑΝ'
B = '3ο_Εξάμηνο/Σήματα/2024/ΕΠΑΝ'
C = '5ο_Εξάμηνο/Ηλεκτρομαγνητισμός/2025/ΚΑΝ'
PDF = b'%PDF-1.7\n% synthetic solution for the board\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n'
H1, H2 = 'a' * 40, 'b' * 40


def pdf(tag):
    return PDF + b'% ' + tag.encode() + b'\n'


def roles():
    return sandbox.roles_file(['Coord'], ['RevA', 'RevB'], maintainers=['Owner'])


def pr(number=1, head=H1, merged=False, state='open', author='Solver'):
    return {'number': number, 'state': state, 'merged': merged, 'draft': False, 'author': author, 'head': head, 'head_ref': 'submissions/0123456789ab',
            'head_repo': REPO, 'base': 'main', 'base_sha': H2, 'merge_commit': None, 'url': 'https://x/pull/1', 'title': 'Λύση', 'updated_at': 't1'}


def rv(user, state, commit=H1, body='', rid=1):
    return {'id': rid, 'user': user, 'state': state, 'commit_id': commit, 'submitted_at': '2026-12-09T10:00:00Z', 'body': body}


def files(*paths):
    return [{'path': p, 'blob': blob_id(p.encode()), 'status': 'added'} for p in paths]


class Pure(unittest.TestCase):
    def test_the_folder_of_a_pull_request(self):
        self.assertEqual(board.pull_folder(files(A + '/lysi.pdf', A + '/lysi/main.md', A + '/lysi/desmou.json')), A)
        self.assertEqual(board.pull_folder(files(A + '/lysi_2.pdf', A + '/thema.pdf')), A)
        self.assertIsNone(board.pull_folder(files(A + '/lysi.pdf', B + '/lysi.pdf')))  # two exams: no single place
        self.assertIsNone(board.pull_folder(files('README.md', '.desmou/roles.json')))
        self.assertIsNone(board.pull_folder(files('../x/y/ΚΑΝ/lysi.pdf', 'a/b/c/./lysi.pdf', A + '/notes.txt')))
        self.assertIsNone(board.pull_folder([{'path': 5}, {}]))

    def test_the_pdfs_of_a_pull_request(self):
        fs = files(A + '/lysi_2.pdf', A + '/thema.pdf', A + '/lysi.pdf', A + '/lysi/main.md', A + '/lysi/fig.pdf')
        fs.append({'path': A + '/lysi_3.pdf', 'blob': None, 'status': 'removed'})
        fs.append({'path': A + '/lysi_4.pdf', 'blob': 'not-a-sha', 'status': 'added'})
        self.assertEqual([(p['name'], p['problem']) for p in board.pull_pdfs(fs, A)], [('thema.pdf', None), ('lysi.pdf', None), ('lysi_2.pdf', '2')])

    def test_stages_and_the_stamp(self):
        r, fs = roles(), files(A + '/lysi.pdf', A + '/lysi/main.md')
        self.assertEqual(board.entry(REPO, pr(), [], fs, r)['stage'], 'submitted')
        self.assertEqual(board.entry(REPO, pr(), [rv('RevA', 'COMMENTED', body='Καλό')], fs, r)['stage'], 'review')
        self.assertEqual(board.entry(REPO, pr(), [rv('RevA', 'CHANGES_REQUESTED', body='Πρόσημο')], fs, r)['stage'], 'changes')
        ok = [rv('RevA', 'APPROVED'), rv('RevB', 'APPROVED'), rv('Coord', 'APPROVED')]
        ready = board.entry(REPO, pr(), ok, fs, r)
        self.assertEqual((ready['stage'], ready['stamp']), ('ready', None))  # approved but not merged: no stamp yet
        done = board.entry(REPO, pr(merged=True, state='closed'), ok, fs, r)
        self.assertEqual(done['stage'], 'stamped')
        expected = keys.compute(REPO, 1, H1, keys.content_hash(fs), 'Coord')
        self.assertEqual(done['stamp'], {'solver': 'Solver', 'reviewers': ['RevA', 'RevB'], 'coordinator': 'Coord', 'key': expected,
                                         'line': keys.line(expected, REPO, 1, H1)})
        # merged without the approvals of the merged head (an approval of an older commit does not count): no stamp
        stale = [rv('RevA', 'APPROVED', H2), rv('RevB', 'APPROVED'), rv('Coord', 'APPROVED')]
        late = board.entry(REPO, pr(merged=True, state='closed'), stale, fs, r)
        self.assertEqual((late['stage'], late['stamp'], late['stale']), ('published', None, ['RevA']))
        only = board.entry(REPO, pr(merged=True, state='closed'), [rv('RevA', 'APPROVED'), rv('RevB', 'APPROVED')], fs, r)
        self.assertEqual((only['stage'], only['stamp']), ('published', None))  # no coordinator: no stamp

    def test_local_stamp_requires_distinct_people_and_merge(self):
        ok = [rv(user, 'APPROVED') for user in ('RevA', 'RevB', 'Coord')]
        row = board.entry(REPO, pr(merged=True, state='closed'), ok, files(A + '/lysi_1/main.md'), roles())
        self.assertIsNotNone(board.kept_entry(row))
        self.assertIsNone(board.kept_entry(dict(row, author='helper[bot]'))['stamp'])
        for reviewers in (['RevA'], ['RevA', 'reva'], ['RevA', 'coord'], ['solver', 'RevB'], [None, 'RevB']):
            forged = dict(row, reviewers=reviewers, stamp=dict(row['stamp'], reviewers=reviewers))
            self.assertIsNone(board.kept_entry(forged))
        for patch in (dict(merged=False), dict(required=1), dict(open=True), dict(blocking=['RevA'])):
            self.assertIsNone(board.kept_entry({**row, **patch}))

    def test_comments_are_bounded_text(self):
        long = 'x' * (board.MAX_BODY + 50)
        many = [rv('RevA', 'COMMENTED', body='%d' % i, rid=i) for i in range(board.MAX_COMMENTS + 5)]
        out = board.comments(many + [rv('RevB', 'COMMENTED', body=long), rv('RevB', 'COMMENTED', body='   '), rv('Coord', 'APPROVED', H2),
                                     rv('Coord', 'WEIRD', body='<b>hi</b>')], H1)
        self.assertEqual(len(out), board.MAX_COMMENTS)
        self.assertEqual(out[-3]['body'], 'x' * board.MAX_BODY + '…')
        self.assertEqual((out[-2]['state'], out[-2]['body'], out[-2]['current']), ('APPROVED', '', False))  # a decision without words, on an older commit
        self.assertEqual((out[-1]['state'], out[-1]['body']), ('COMMENTED', '<b>hi</b>'))  # text, drawn as text by the page

    def test_build_marks_each_published_file_by_the_pull_request_that_brought_it(self):
        r = roles()
        ok = [rv('RevA', 'APPROVED'), rv('RevB', 'APPROVED'), rv('Coord', 'APPROVED')]
        brought = files(A + '/lysi_1.pdf', A + '/lysi_1/main.md')
        merged = board.entry(REPO, pr(3, merged=True, state='closed'), ok, brought, r)
        waiting = board.entry(REPO, pr(4), [], files(B + '/lysi.pdf'), r)
        exams = published.parse([{'path': A + '/lysi.pdf', 'sha': blob_id(b'by hand'), 'size': 7},
                                 {'path': A + '/lysi_1.pdf', 'sha': blob_id((A + '/lysi_1.pdf').encode()), 'size': 9},
                                 {'path': A + '/thema.pdf', 'sha': blob_id(b't'), 'size': 1}])
        items = board.build(exams, [waiting, merged], lambda key: 'course:' + key)
        self.assertEqual([i['folder'] for i in items], [A, B])
        a = items[0]
        self.assertEqual((a['course_id'], a['period_id'], a['year']), ('course:3ο_Εξάμηνο/Σήματα', 'regular-unspecified', '2025'))
        self.assertEqual([(s['name'], s['stage'], s['pull']) for s in a['solutions']], [('lysi_1.pdf', 'stamped', 3), ('lysi.pdf', 'published', None)])
        self.assertEqual(a['statement']['path'], A + '/thema.pdf')
        self.assertEqual(items[1]['period_id'], 'resit')
        self.assertEqual([s['number'] for s in items[1]['submissions']], [4])
        # the file changed after its merge (another blob at the same path): never shown with that stamp
        changed = published.parse([{'path': A + '/lysi_1.pdf', 'sha': blob_id(b'edited later'), 'size': 12}])
        self.assertEqual(board.build(changed, [merged])[0]['solutions'][0]['stamp'], None)

    def test_markdown_stamp_covers_the_displayed_figures_and_companion(self):
        md, figure, pdf_path = (A + '/lysi_1' + suffix for suffix in ('/main.md', '/figures/R.png', '.pdf'))
        fs = files(md, figure, pdf_path)
        ok = [rv('RevA', 'APPROVED'), rv('RevB', 'APPROVED'), rv('Coord', 'APPROVED')]
        merged = board.entry(REPO, pr(merged=True, state='closed'), ok, fs, roles())
        exact = [{'path': f['path'], 'sha': f['blob'], 'size': 1} for f in fs]
        for changed in (None, md, figure, pdf_path):
            tree = [{**f, 'sha': blob_id(b'later')} if f['path'] == changed else f for f in exact]
            solution, = board.build(published.parse(tree), [merged])[0]['solutions']
            self.assertEqual(solution['markdown']['path'], md)
            self.assertEqual(solution['stage'], 'published' if changed else 'stamped')
            self.assertEqual(bool(solution['stamp']), changed is None)

    def test_a_kept_entry_is_checked(self):
        r = roles()
        good = board.entry(REPO, pr(merged=True, state='closed'), [rv('RevA', 'APPROVED'), rv('RevB', 'APPROVED'), rv('Coord', 'APPROVED')],
                           files(A + '/lysi.pdf'), r)
        self.assertEqual(board.kept_entry(json.loads(json.dumps(good))), good)
        self.assertIsNotNone(board.kept_entry({**good, 'author': 'helper[bot]'}))  # an app's login is shown as GitHub wrote it
        for change in ({'stage': 'approved'}, {'number': -1}, {'head': 'x'}, {'author': ''}, {'author': 'a\nb'}, {'folder': '../a/b/c'},
                       {'head_repo': 'evil/../x'}, {'head_repo': 5},
                       {'stamp': None}, {'stamp': {**good['stamp'], 'key': 'forged'}}, {'pdfs': 'x'}):
            self.assertIsNone(board.kept_entry({**good, **change}), change)
        outside = board.kept_entry({**good, 'pdfs': good['pdfs'] + [{'path': B + '/lysi.pdf', 'name': 'lysi.pdf', 'blob': H1}, {'path': 'x', 'blob': H1}]})
        self.assertEqual(outside['pdfs'], good['pdfs'])  # a file outside the pull request's folder is dropped


class Api(unittest.TestCase):
    def setUp(self):
        self.fake = FakeGitHub().start()
        os.environ['DESMOU_GITHUB_TEST_BASE'] = self.fake.base
        github.rate_forget()
        self.repo = self.fake.add_repo(REPO, 'Owner')
        for login in ('RevA', 'RevB', 'Coord'):
            self.repo.permissions[login.lower()] = 'write'
        self.repo.required, self.repo.code_owners = 2, {'coord'}
        self.fake.put_file(REPO, '.desmou/roles.json', json.dumps(roles()).encode(), 'Owner')
        self.fake.put_file(REPO, A + '/lysi.pdf', pdf('by hand'), 'Owner')  # published without the workflow: no stamp
        self.fake.put_file(REPO, A + '/thema.pdf', pdf('statement'), 'Owner')
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.api = self.make()

    def tearDown(self):
        os.environ.pop('DESMOU_GITHUB_TEST_BASE', None)
        github.rate_forget()
        self.fake.stop()
        self.tmp.cleanup()

    def make(self):
        api = WorkflowAPI(self.root, Documents(self.root), credentials=Credentials(MemoryStore()))
        api.community = CommunityFiles(self.root)
        api.set_config({'value': {'repo': REPO, 'client_id': 'Iv23liFAKEFAKEFAKE00', 'app': '', 'window': 'browser', 'keep_signin': False},
                        'expected': api.config()[1]})
        return api

    def approve(self, number, *logins):
        for login in logins:
            self.fake.add_review(REPO, number, login, 'APPROVED')

    def scene(self):
        """Every stage once: stamped, published without a stamp, ready, changes requested, in review, submitted, withdrawn."""
        f = self.fake
        stamped = f.open_pull(REPO, 'Solver', {A + '/lysi_1.pdf': pdf('one'), A + '/lysi_1/main.md': b'# 1'})['number']
        self.approve(stamped, 'RevA', 'RevB', 'Coord')
        f.add_review(REPO, stamped, 'RevB', 'COMMENTED', 'Σωστό, ωραία γραμμένο.')
        f.merge_pull(REPO, stamped, 'Coord')
        unstamped = f.open_pull(REPO, 'Solver2', {C + '/lysi.pdf': pdf('admin')})['number']
        f.merge_pull(REPO, unstamped, 'Owner', check=False)  # merged by an administrator past the rules: published, no stamp
        ready = f.open_pull(REPO, 'Solver2', {C + '/lysi_2.pdf': pdf('ready')})['number']
        self.approve(ready, 'RevA', 'RevB', 'Coord')
        changes = f.open_pull(REPO, 'Solver2', {B + '/lysi.pdf': pdf('b'), B + '/thema.pdf': pdf('b statement')})['number']
        f.add_review(REPO, changes, 'RevA', 'APPROVED')
        f.add_review(REPO, changes, 'RevB', 'CHANGES_REQUESTED', 'Λάθος πρόσημο στο (2).')
        review = f.open_pull(REPO, 'Solver', {A + '/lysi_3.pdf': pdf('three')})['number']
        f.add_review(REPO, review, 'Elena', 'COMMENTED', 'Γιατί ισχύει η (4);')
        submitted = f.open_pull(REPO, 'Solver', {A + '/lysi_2.pdf': pdf('two')})['number']
        gone = f.open_pull(REPO, 'Solver', {A + '/lysi_9.pdf': pdf('gone')})['number']
        f.close_pull(REPO, gone)
        return {'stamped': stamped, 'unstamped': unstamped, 'ready': ready, 'changes': changes, 'review': review, 'submitted': submitted, 'gone': gone}

    def calls(self):
        return [c for c in self.fake.calls if c[1].startswith('/repos/')]

    def test_nothing_read_yet_costs_nothing(self):
        before = len(self.fake.calls)
        state = self.api.board_state({'refresh': False})
        self.assertEqual((state['read_at'], state['items'], state['repo']), (None, [], REPO))
        self.assertEqual(len(self.fake.calls), before)
        for bad in ({}, {'refresh': 1}, {'refresh': True, 'x': 1}, None):
            with self.assertRaises(ValueError):
                self.api.board_state(bad)

    def test_every_stage_with_and_without_a_stamp(self):
        n = self.scene()
        state = self.api.board_state({'refresh': True})
        self.assertTrue(state['fresh'])
        self.assertIsNone(state['me'])  # no sign-in needed
        by = {i['folder']: i for i in state['items']}
        self.assertEqual(set(by), {A, B, C})
        a = by[A]
        self.assertEqual([(s['name'], s['stage'], s['pull']) for s in a['solutions']], [('lysi_1.pdf', 'stamped', n['stamped']), ('lysi.pdf', 'published', None)])
        stamp = a['solutions'][0]['stamp']
        self.assertEqual((stamp['solver'], stamp['reviewers'], stamp['coordinator']), ('Solver', ['RevA', 'RevB'], 'Coord'))
        self.assertEqual(stamp['key'], self.api.pull({'number': n['stamped']})['key']['key'])  # the GitHub view's key, the same
        self.assertIn('Σωστό, ωραία γραμμένο.', [c['body'] for c in a['solutions'][0]['comments']])
        self.assertEqual([(s['number'], s['stage']) for s in a['submissions']], [(n['review'], 'review'), (n['submitted'], 'submitted')])
        self.assertEqual(a['submissions'][0]['comments'][0]['body'], 'Γιατί ισχύει η (4);')
        self.assertEqual(a['submissions'][0]['objections'], [])
        b = by[B]
        self.assertEqual(b['solutions'], [])  # nothing of it is published yet
        (changes,) = b['submissions']
        self.assertEqual((changes['stage'], changes['blocking'], changes['reviewers']), ('changes', ['RevB'], ['RevA']))
        self.assertEqual([c['body'] for c in changes['comments'] if c['body']], ['Λάθος πρόσημο στο (2).'])
        self.assertEqual([p['name'] for p in changes['pdfs']], ['thema.pdf', 'lysi.pdf'])
        c = by[C]
        self.assertEqual([(s['name'], s['stage'], s['stamp']) for s in c['solutions']], [('lysi.pdf', 'published', None)])
        self.assertEqual([(s['number'], s['stage']) for s in c['submissions']], [(n['ready'], 'ready')])
        everything = json.dumps(state, ensure_ascii=False)
        self.assertNotIn('lysi_9', everything)  # withdrawn: left out
        self.assertEqual(state['pending'], 0)

    def test_kept_on_this_device_and_read_back_with_no_call(self):
        n = self.scene()
        first = self.api.board_state({'refresh': True})
        path = self.root / 'community' / 'board.json'
        self.assertTrue(path.is_file())
        if os.name == 'posix':
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertFalse((self.root / 'private' / 'board.json').exists())
        before = len(self.fake.calls)
        again = self.make().board_state({'refresh': False})  # DesMou started again: nothing asked of GitHub
        self.assertEqual(len(self.fake.calls), before)
        self.assertFalse(again['fresh'])
        self.assertEqual(again['items'], first['items'])
        self.assertEqual(again['read_at'], first['read_at'])
        # a changed file is never trusted: a forged stamp drops that entry, a broken file drops the board
        value = json.loads(path.read_text(encoding='utf-8'))
        for p in value['pulls']:
            if p['number'] == n['stamped']:
                p['stamp']['key'] = 'MVK1-AAAA'
        path.write_text(json.dumps(value), encoding='utf-8')
        forged = self.make().board_state({'refresh': False})
        a = next(i for i in forged['items'] if i['folder'] == A)
        self.assertEqual([(s['name'], s['stamp']) for s in a['solutions']], [('lysi.pdf', None), ('lysi_1.pdf', None)])
        path.write_text('{not json', encoding='utf-8')
        self.assertIsNone(self.make().board_state({'refresh': False})['read_at'])

    def test_a_refresh_reads_only_what_changed(self):
        n = self.scene()
        self.api.board_state({'refresh': True})
        before = len(self.calls())
        self.api.board_state({'refresh': True})
        quiet = self.calls()[before:]
        self.assertEqual([c[1].split('?')[0] for c in quiet], ['/repos/Org/Sandbox/git/trees/main', '/repos/Org/Sandbox/pulls'])  # two calls
        self.fake.add_review(REPO, n['submitted'], 'RevA', 'COMMENTED', 'Λείπει η μονάδα.')
        before = len(self.calls())
        state = self.api.board_state({'refresh': True})
        moved = [c[1].split('?')[0] for c in self.calls()[before:]]
        self.assertEqual(moved, ['/repos/Org/Sandbox/git/trees/main', '/repos/Org/Sandbox/pulls',
                                 '/repos/Org/Sandbox/pulls/%d/reviews' % n['submitted'], '/repos/Org/Sandbox/pulls/%d/files' % n['submitted']])
        a = next(i for i in state['items'] if i['folder'] == A)
        sub = next(s for s in a['submissions'] if s['number'] == n['submitted'])
        self.assertEqual((sub['stage'], sub['comments'][-1]['body']), ('review', 'Λείπει η μονάδα.'))
        # a press made while another refresh was reading gets that refresh's answer: no second reading
        before = len(self.fake.calls)
        import time
        self.api._board_done = time.monotonic() + 60
        self.assertEqual(self.api.board_state({'refresh': True})['items'], state['items'])
        self.assertEqual(len(self.fake.calls), before)
        self.api._board_done = 0.0
        self.api.board_state({'refresh': True})  # a later press reads again (two calls)
        self.assertEqual(len(self.fake.calls), before + 2)

    def test_githubs_count_is_respected(self):
        self.scene()
        self.fake.anon_limit, self.fake.anon_reset = 16, 4102444800
        state = self.api.board_state({'refresh': True})
        self.assertGreater(state['pending'], 0)  # said, not hidden
        left = github.rate(None)['remaining']
        self.assertGreaterEqual(left, BOARD_RESERVE - 3)  # a detail costs at most three calls past the check: the rest is left for opening files
        read = sum(len(i['submissions']) + sum(1 for s in i['solutions'] if s['pull']) for i in state['items'])
        self.assertLess(read, 6)
        self.fake.anon_limit = None
        github.rate_forget()
        whole = self.api.board_state({'refresh': True})
        self.assertEqual(whole['pending'], 0)

    def test_a_submissions_pdf_opens_into_the_public_cache(self):
        n = self.scene()
        self.api.board_state({'refresh': True})
        ref = self.api.board_open({'number': n['changes'], 'path': B + '/lysi.pdf'})
        self.assertEqual(ref['file'], hashlib.sha256(pdf('b')).hexdigest())
        self.assertEqual(ref['name'], '3ο Εξάμηνο · Σήματα · 2024 · ΕΠΑΝ · lysi.pdf · #%d' % n['changes'])
        self.assertEqual(self.api.community.pdf(ref['file']), pdf('b'))
        self.assertFalse((self.root / 'private' / 'files').exists())
        for bad in ({'number': n['changes'], 'path': A + '/lysi.pdf'}, {'number': 999, 'path': B + '/lysi.pdf'},
                    {'number': n['gone'], 'path': A + '/lysi_9.pdf'}):
            with self.assertRaises(Problem) as caught:
                self.api.board_open(bad)
            self.assertEqual(caught.exception.status, 404)
        for bad in ({}, {'number': '1', 'path': 'x'}, {'number': 1, 'path': 5}, {'number': 1, 'path': 'x', 'y': 1}):
            with self.assertRaises(ValueError):
                self.api.board_open(bad)

    def test_markdown_only_submission_opens_and_publishes_with_the_review_key(self):
        path = A + '/lysi_3/main.md'
        figure = A + '/lysi_3/figures/R.png'
        body, image = b'# Solution\n\n![R](figures/R.png)\n', b'\x89PNG\r\n\x1a\n'
        num = self.fake.open_pull(REPO, 'Solver', {path: body, figure: image})['number']
        self.api.board_state({'refresh': True})
        reader = self.make()  # open from a stored board after restart
        request = {'number': num, 'path': path, 'sha': blob_id(body)}
        self.assertEqual(reader.board_open(request)['text'], body.decode())
        self.assertEqual(reader.board_open({**request, 'figure': 'figures/R.png', 'sha': blob_id(image)}), ('image/png', image))
        self.approve(num, 'RevA', 'RevB', 'Coord')
        self.fake.merge_pull(REPO, num, 'Coord')
        published_board = self.api.board_state({'refresh': True})
        solution = next(s for i in published_board['items'] for s in i['solutions'] if s['path'] == path)
        self.assertEqual((solution['problem'], solution['stage']), ('3', 'stamped'))
        post = self.api.forum_post({'number': num})
        self.assertIn('Markdown: ', post['text'])
        self.assertIn(solution['stamp']['key'], post['text'])
        self.assertEqual((Path(post['folder']) / post['attachment_name']).read_bytes(), body)

    def test_the_course_is_named_from_the_catalogue_already_here(self):
        from tools.synthetic_cache import _Context
        from desmou.sync import SOURCES, PublicCache, git_hash
        from tools.synthetic_cache import ATLAS, FLOW
        self.scene()
        self.assertFalse(self.api.board_state({'refresh': True})['catalogue'])  # no public snapshot here: no course named, none made
        self.assertFalse((self.root / 'cache').exists())
        ctx, cache = _Context(), PublicCache(self.root)
        manifest = {kind: {'commit': 'a' * 40, 'tree': 'b' * 40, 'etag': None, 'entries': []} for kind in SOURCES}
        for kind, value in [('flow', FLOW), ('atlas', ATLAS)]:
            data = value.encode()
            cache.put(git_hash(data), data, ctx)
            manifest[kind]['entries'] = [{'path': SOURCES[kind][1], 'type': 'blob', 'mode': '100644', 'sha': git_hash(data), 'size': len(data)}]
        manifest['mplas']['entries'] = [{'path': p, 'type': 'tree', 'mode': '040000', 'sha': 'c' * 40, 'size': None}
                                        for p in ('3ο_Εξάμηνο', '3ο_Εξάμηνο/Σήματα', '3ο_Εξάμηνο/Σήματα/2025', '3ο_Εξάμηνο/Σήματα/2025/ΚΑΝ')]
        cache.publish(None, manifest, ctx)
        from desmou.api.workspace import read_catalogue
        projected = read_catalogue(self.root)
        sid = next(f['course_id'] for f in projected['folders'] if f['course_key'] == '3ο_Εξάμηνο/Σήματα')
        state = self.api.board_state({'refresh': False})
        self.assertTrue(state['catalogue'])
        by = {i['folder']: i for i in state['items']}
        self.assertEqual((by[A]['course_id'], by[B]['course_id']), (sid, sid))  # the course page's own id
        self.assertIsNone(by[C]['course_id'])  # a course the catalogue does not know: not on any course page (still in the GitHub view)


if __name__ == '__main__':
    unittest.main()
