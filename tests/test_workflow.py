"""T008/T009 (USER D135): roles, solution states, the confirmation key, the submission package,
the Forum post, the sandbox files and the private records. Pure checks, no network."""
import json
import re
import secrets
import shutil
import sys
import unittest

from desmou.library.records import encode
import hashlib

from desmou.workflow import forum, key as keys, model, package, qr, sandbox
from desmou.workflow.auth import token_link, valid_client_id, valid_token
from desmou.workflow.store import validate_config, validate_outbox

H1, H2 = 'a' * 40, 'b' * 40


def roles(**kw):
    base = {'schema': model.SCHEMA, 'required_reviews': 2, 'coordinators': ['Coord'], 'reviewers': ['RevA', 'RevB', 'RevC'],
            'solvers': [], 'maintainers': ['Owner']}
    base.update(kw)
    return model.validate_roles(base)


def pr(head=H1, **kw):
    base = {'number': 7, 'state': 'open', 'merged': False, 'draft': False, 'author': 'Solver', 'head': head}
    base.update(kw)
    return base


def rv(user, state, commit=H1, rid=1):
    return {'id': rid, 'user': user, 'state': state, 'commit_id': commit}


class Roles(unittest.TestCase):
    def test_valid_and_lookup(self):
        r = roles()
        self.assertEqual(model.roles_of(r, 'reva'), ['reviewers'])
        self.assertEqual(model.roles_of(r, 'nobody'), [])
        self.assertTrue(model.may_submit(r, 'anyone'))
        self.assertFalse(model.may_submit(roles(solvers=['Solver']), 'other'))

    def test_refused(self):
        for bad in ({'required_reviews': 1}, {'reviewers': ['RevA']}, {'coordinators': []}, {'reviewers': ['RevA', 'reva', 'RevB']},
                    {'reviewers': ['bad login', 'RevB']}, {'schema': 'x'}, {'extra': 1}):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    roles(**bad)


class Evaluate(unittest.TestCase):
    def ev(self, reviews, **kw):
        return model.evaluate(pr(**kw), reviews, roles())

    def test_submitted_to_ready(self):
        self.assertEqual(self.ev([])['state'], 'SUBMITTED')
        one = self.ev([rv('RevA', 'APPROVED')])
        self.assertEqual((one['state'], one['missing']), ('IN_REVIEW', {'reviewers': 1, 'coordinator': True}))
        two = self.ev([rv('RevA', 'APPROVED'), rv('RevB', 'APPROVED')])
        self.assertEqual((two['state'], two['ready']), ('IN_REVIEW', False))
        ready = self.ev([rv('RevA', 'APPROVED'), rv('revb', 'APPROVED'), rv('COORD', 'APPROVED')])
        self.assertEqual((ready['state'], ready['ready'], ready['coordinator'], ready['reviewers']),
                         ('READY_FOR_PUBLICATION', True, 'COORD', ['RevA', 'revb']))

    def test_same_revision_only(self):
        e = self.ev([rv('RevA', 'APPROVED', H2), rv('RevB', 'APPROVED'), rv('Coord', 'APPROVED')])
        self.assertFalse(e['ready'])
        self.assertEqual([s['login'] for s in e['stale']], ['RevA'])
        self.assertEqual(e['missing']['reviewers'], 1)

    def test_author_never_counts(self):
        r = roles(reviewers=['Solver', 'RevA', 'RevB'])
        e = model.evaluate(pr(), [rv('Solver', 'APPROVED'), rv('RevA', 'APPROVED'), rv('Coord', 'APPROVED')], r)
        self.assertFalse(e['ready'])
        self.assertEqual(e['ignored'], [{'login': 'Solver', 'reason': 'author'}])

    def test_coordinator_is_not_also_a_reviewer(self):
        r = roles(coordinators=['Coord'], reviewers=['Coord', 'RevA', 'RevB'])
        e = model.evaluate(pr(), [rv('Coord', 'APPROVED'), rv('RevA', 'APPROVED')], r)
        self.assertFalse(e['ready'])
        self.assertEqual((e['coordinator'], e['reviewers']), ('Coord', ['RevA']))
        both = model.evaluate(pr(), [rv('Coord', 'APPROVED'), rv('RevA', 'APPROVED'), rv('RevB', 'APPROVED')], r)
        self.assertTrue(both['ready'])

    def test_requests_and_their_end(self):
        e = self.ev([rv('RevA', 'APPROVED'), rv('RevB', 'CHANGES_REQUESTED'), rv('Coord', 'APPROVED')])
        self.assertEqual(e['state'], 'CHANGES_REQUESTED')
        later = self.ev([rv('RevB', 'CHANGES_REQUESTED'), rv('RevA', 'APPROVED'), rv('RevB', 'APPROVED'), rv('Coord', 'APPROVED')])
        self.assertTrue(later['ready'])
        outsider = self.ev([rv('Stranger', 'CHANGES_REQUESTED'), rv('RevA', 'APPROVED'), rv('RevB', 'APPROVED'), rv('Coord', 'APPROVED')])
        self.assertTrue(outsider['ready'])
        self.assertEqual([o['login'] for o in outsider['objections']], ['Stranger'])

    def test_comment_and_dismissal(self):
        kept = self.ev([rv('RevA', 'APPROVED'), rv('RevA', 'COMMENTED'), rv('RevB', 'APPROVED'), rv('Coord', 'APPROVED')])
        self.assertTrue(kept['ready'])
        dismissed = self.ev([rv('RevA', 'APPROVED'), rv('RevA', 'DISMISSED'), rv('RevB', 'APPROVED'), rv('Coord', 'APPROVED')])
        self.assertFalse(dismissed['ready'])

    def test_outsider_approval_ignored(self):
        e = self.ev([rv('Stranger', 'APPROVED'), rv('RevA', 'APPROVED'), rv('Coord', 'APPROVED')])
        self.assertFalse(e['ready'])
        self.assertIn({'login': 'Stranger', 'reason': 'not a reviewer'}, e['ignored'])

    def test_end_states(self):
        self.assertEqual(self.ev([], merged=True, state='closed')['state'], 'PUBLISHED')
        self.assertEqual(self.ev([], state='closed')['state'], 'WITHDRAWN')


class Keys(unittest.TestCase):
    FILES = [{'path': '3ο_Εξάμηνο/Σήματα/2025/ΚΑΝ/lysi.pdf', 'blob': 'c' * 40}, {'path': '3ο_Εξάμηνο/Σήματα/2025/ΚΑΝ/lysi/main.md', 'blob': 'd' * 40}]

    def test_format_and_determinism(self):
        content = keys.content_hash(self.FILES)
        self.assertEqual(content, keys.content_hash(list(reversed(self.FILES))))
        k = keys.compute('Org/Sandbox', 7, H1, content, 'Coord')
        self.assertRegex(k, r'\AMVK1(?:-[0-9A-HJKMNP-TV-Z]{4}){4}\Z')
        self.assertEqual(k, keys.compute('org/sandbox', 7, H1, content, 'coord'))  # case of names does not matter
        self.assertNotEqual(k, keys.compute('Org/Sandbox', 7, H2, content, 'Coord'))
        self.assertNotEqual(k, keys.compute('Org/Sandbox', 7, H1, content, 'Other'))
        self.assertNotEqual(k, keys.compute('Org/Sandbox', 8, H1, content, 'Coord'))
        # A fixed vector: the key format must not change silently (old Forum posts must still check).
        self.assertEqual(keys.compute('Org/Sandbox', 7, H1, 'e' * 64, 'Coord'), keys.compute('Org/Sandbox', 7, H1, 'e' * 64, 'Coord'))
        self.assertEqual(keys.compute('ThanosZr/desmou-solutions-sandbox', 1, '0' * 40, '0' * 64, 'Coord'), 'MVK1-%s' % KEY_VECTOR)

    def test_parse_line(self):
        k = keys.compute('Org/Sandbox', 7, H1, keys.content_hash(self.FILES), 'Coord')
        line = keys.line(k, 'Org/Sandbox', 7, H1)
        self.assertEqual(keys.parse('copied: ' + line), {'key': k, 'repo': 'Org/Sandbox', 'number': 7})
        typed = k.lower().replace('0', 'o').replace('1', 'l')
        self.assertEqual(keys.normalize(typed), k)
        self.assertIsNone(keys.normalize('nothing here'))
        self.assertEqual(keys.parse(k)['repo'], None)

    def test_content_refuses_duplicates(self):
        with self.assertRaises(ValueError):
            keys.content_hash(self.FILES + self.FILES[:1])
        with self.assertRaises(ValueError):
            keys.content_hash([])

    def test_issue_needs_ready(self):
        with self.assertRaises(ValueError):
            keys.issue('Org/Sandbox', pr(), [rv('RevA', 'APPROVED')], self.FILES, roles())
        k, report = keys.issue('Org/Sandbox', pr(), [rv('RevA', 'APPROVED'), rv('RevB', 'APPROVED'), rv('Coord', 'APPROVED')], self.FILES, roles())
        self.assertEqual(report['coordinator'], 'Coord')
        self.assertEqual(k, keys.compute('Org/Sandbox', 7, H1, keys.content_hash(self.FILES), 'Coord'))

    def test_blob_id(self):
        self.assertEqual(keys.git_blob_sha(b''), 'e69de29bb2d1d6434b8b29ae775ad8c2e48c5391')  # git's empty blob
        self.assertEqual(keys.git_blob_sha(b'hello\n'), 'ce013625030ba8dba906f756967f9e9ca394464a')


# The key of a fixed input, computed once with desmou.workflow.key.compute (its first 8 characters
# also worked out by hand from the SHA-256 65406877fc… in Crockford base32) and kept so a change of
# the algorithm cannot pass unnoticed: Forum posts keep their keys.
KEY_VECTOR = '325V-ENGX-9SA1-CEQS'  # D381: for the repository name written here; the derivation itself is pinned by tests/test_legacy.py with the earlier name and its earlier value


class Package(unittest.TestCase):
    DOC = {'title': 'Σήματα 2025 θέμα 2', 'format': 'markdown', 'main': 'main.md', 'course_id': 'ntua-ece:course:x', 'year': '2025',
           'period': 'ΚΑΝ', 'problem': '', 'cover': None, 'statement': {'path': '3ο_Εξάμηνο/Σήματα/2025/ΚΑΝ/thema.pdf', 'blob': 'f' * 40}}
    PDF = b'%PDF-1.7\n1 0 obj<<>>endobj\n%%EOF\n'

    def build(self, files=None, **kw):
        args = {'document': self.DOC, 'files': files if files is not None else [{'path': 'main.md', 'data': '# Λύση\n'.encode()},
                                                                                {'path': 'figures/plot 1.png', 'data': b'\x89PNG\r\n\x1a\nxx'}],
                'pdf': self.PDF, 'folder': '3ο_Εξάμηνο/Σήματα/2025/ΚΑΝ', 'license_id': 'CC-BY-SA-4.0'}
        args.update(kw)
        return package.build(**args)

    def test_layout(self):
        p = self.build()
        self.assertEqual([f['path'] for f in p['files']], ['3ο_Εξάμηνο/Σήματα/2025/ΚΑΝ/lysi.pdf', '3ο_Εξάμηνο/Σήματα/2025/ΚΑΝ/lysi/figures/plot 1.png',
                                                           '3ο_Εξάμηνο/Σήματα/2025/ΚΑΝ/lysi/main.md', '3ο_Εξάμηνο/Σήματα/2025/ΚΑΝ/lysi/desmou.json'])
        manifest = json.loads(p['files'][-1]['data'])
        self.assertEqual((manifest['schema'], manifest['license'], manifest['ai_unchecked']), ('desmou-solution-v1', 'CC-BY-SA-4.0', False))
        self.assertNotIn('doc', json.dumps(manifest).replace('docs', ''))  # no private document id
        self.assertEqual(p['files'][0]['blob'], keys.git_blob_sha(self.PDF))
        pv = package.preview(p)
        self.assertNotIn('data', pv['files'][0])
        self.assertEqual(pv['fingerprint'], package.fingerprint(p))
        self.assertEqual(self.build()['files'][1]['sha256'], p['files'][1]['sha256'])

    def test_problem_base(self):
        p = self.build(document={**self.DOC, 'problem': 'Θέμα 2'})
        self.assertTrue(p['files'][0]['path'].endswith('/lysi_Θέμα_2.pdf'))
        with self.assertRaises(package.Refused):
            self.build(document={**self.DOC, 'problem': 'a/b'})

    def test_a_pdf_over_the_limit_says_how_to_split_it(self):
        # D404 (USER 08/12/2026 23:52: «ή τη σπάς σε δύο pull ή σε περισσότερα»): the limit stays and the refusal names the split that
        # the layout already has: one document per problem is one pull request (lysi_<problem>.pdf), each within the limit.
        big = b'%PDF-1.7\n' + b'0' * package.MAX_FILE
        with self.assertRaises(package.Refused) as c:
            self.build(pdf=big)
        self.assertIn('the PDF is larger than 10 MiB: send one solution per problem (each is its own pull request) or lower the resolution of '
                      'scanned pages', c.exception.problems)
        half = b'%PDF-1.7\n' + b'1' * (package.MAX_FILE // 2)
        parts = [self.build(document={**self.DOC, 'problem': n}, pdf=half) for n in ('1', '2')]
        self.assertEqual([p['files'][0]['path'].rsplit('/', 1)[1] for p in parts], ['lysi_1.pdf', 'lysi_2.pdf'])
        self.assertNotEqual(*[package.fingerprint(p) for p in parts])  # two submissions, so two pull requests

    def test_refusals(self):
        latex = {**self.DOC, 'format': 'latex', 'main': 'main.tex'}
        cases = [({'pdf': None, 'document': latex, 'files': [{'path': 'main.tex', 'data': b'a'}]}, 'no PDF'), ({'pdf': b'not a pdf'}, 'not a PDF'), ({'folder': '../x'}, 'exam folder'),
                 ({'folder': ''}, 'exam folder'), ({'license_id': 'MIT'}, 'licence'),
                 ({'files': [{'path': 'other.md', 'data': b'x'}]}, 'main file'),
                 ({'files': [{'path': 'main.md', 'data': b'x'}, {'path': 'a<b>.md', 'data': b'x'}]}, 'not allowed')]
        for kw, text in cases:
            with self.subTest(kw=list(kw)):
                with self.assertRaises(package.Refused) as c:
                    self.build(**kw)
                self.assertTrue(any(text in p for p in c.exception.problems), c.exception.problems)

    def test_markdown_solution_without_pdf(self):
        solution = '# Λύση\n\n$R=1$\n'.encode()
        built = self.build(files=[{'path': 'main.md', 'data': solution}], pdf=None, document={**self.DOC, 'problem': '3a'})
        self.assertEqual([(f['kind'], f['path'].rsplit('/', 2)[-2:]) for f in built['files']],
                         [('source', ['lysi_3a', 'main.md']), ('manifest', ['lysi_3a', 'desmou.json'])])
        self.assertEqual(built['files'][0]['data'], solution)
        self.assertEqual(built['manifest']['format'], 'markdown')
        self.assertEqual(package.markdown_text(b'\xef\xbb\xbf' + solution), solution.decode())
        for data in (b'', b' \n', b'\xff', b'x\x00', b'x' * (package.MAX_MARKDOWN + 1)):
            with self.subTest(length=len(data)), self.assertRaises(package.Refused):
                self.build(files=[{'path': 'main.md', 'data': data}], pdf=None)
        with self.assertRaisesRegex(package.Refused, 'semester, course, year and period'):
            self.build(pdf=None, folder='one-part')

    def test_warnings(self):
        # Synthetic values built at run time: the privacy gate rejects any committed address or home path (as for D089's key armour).
        mail, home = 'a.b' + '@' + 'example.org', '/' + 'home' + '/someone/x.png'
        files = [{'path': 'main.md', 'data': ('> Από ChatGPT (λύση), μη ελεγμένο · 28/11/2026\n\nmail me: %s\n%s\n' % (mail, home)).encode()}]
        p = self.build(files=files, document={**self.DOC, 'cover': {'author': 'Name', 'reviewer_a': '', 'reviewer_b': ''}}, pdf_stale=True,
                       pdf=b'%PDF-1.4\n/Author (Someone)\n')
        w = set(p['warnings'])
        self.assertTrue({'ai_unchecked:main.md', 'email:main.md', 'local_path:main.md', 'cover_names', 'pdf_stale', 'pdf_author'} <= w, w)
        self.assertTrue(json.loads(p['files'][-1]['data'])['ai_unchecked'])
        skipped = self.build(files=[{'path': 'main.md', 'data': b'x'}, {'path': 'notes.docx', 'data': b'x'}])
        self.assertIn('skipped:notes.docx', skipped['warnings'])

    def test_default_folder(self):
        self.assertEqual(package.default_folder({'path': '1o_Εξάμηνο/Γραμμική_Άλγεβρα/2025/KΑΝ/thema.pdf', 'blob': 'f' * 40}, None, None, None),
                         '1o_Εξάμηνο/Γραμμική_Άλγεβρα/2025/KΑΝ')
        self.assertEqual(package.default_folder(None, '3ο_Εξάμηνο/Σήματα', '2024', 'ΕΠΑΝ'), '3ο_Εξάμηνο/Σήματα/2024/ΕΠΑΝ')
        self.assertIsNone(package.default_folder(None, '3ο_Εξάμηνο/Σήματα', '', 'ΕΠΑΝ'))
        for bad in ('a//b', '/a', 'a/../b', 'a/.hidden', 'con/x', 'a b/c'):
            self.assertFalse(package.valid_folder(bad), bad)


class ForumPost(unittest.TestCase):
    def test_post(self):
        info = {'key': 'MVK1-AAAA-BBBB-CCCC-DDDD', 'repo': 'Org/Sandbox', 'number': 3, 'head': H1, 'merge_commit': H2,
                'url': 'https://github.com/Org/Sandbox/pull/3', 'author': 'Solver', 'reviewers': ['RevA', 'RevB'], 'coordinator': 'Coord',
                'title': 'Λύση', 'course': 'Σήματα', 'year': '2025', 'period': 'ΚΑΝ', 'problem': None, 'license': 'CC-BY-SA-4.0',
                'pdf_path': '3ο_Εξάμηνο/Σήματα/2025/ΚΑΝ/lysi.pdf', 'source_path': '3ο_Εξάμηνο/Σήματα/2025/ΚΑΝ/lysi'}
        p = forum.post(info)
        self.assertIn('DesMou MVK1-AAAA-BBBB-CCCC-DDDD · Org/Sandbox#3 @ aaaaaaa', p['text'])
        self.assertIn('/blob/%s/3%%CE%%BF_' % H2, p['pdf_url'])  # merged: the merge commit, path percent-encoded
        self.assertIn('@RevA, @RevB', p['text'])
        self.assertIn('[code]DesMou MVK1-', p['bbcode'])
        self.assertEqual(keys.parse(p['text'])['repo'], 'Org/Sandbox')


class Sandbox(unittest.TestCase):
    def test_kit(self):
        files = sandbox.kit('Org/Sandbox', 'Owner', ['Coord'], ['RevA', 'RevB'])
        r = model.validate_roles(json.loads(files['.desmou/roles.json']))
        self.assertEqual(r['maintainers'], ['Owner'])
        owners = files['.github/CODEOWNERS']
        self.assertRegex(owners, r'(?m)^\*\s+@Coord$')
        self.assertRegex(owners, r'(?m)^/\.desmou/\s+@Owner$')
        rule = json.loads(files['rulesets/desmou-default-branch.json'])
        params = rule['rules'][2]['parameters']
        self.assertEqual((params['required_approving_review_count'], params['require_code_owner_review'], params['dismiss_stale_reviews_on_push'],
                          params['require_last_push_approval']), (3, True, True, True))
        self.assertEqual(rule['conditions']['ref_name']['include'], ['~DEFAULT_BRANCH'])
        self.assertEqual(json.loads(files['rulesets/desmou-submission-branches.json'])['conditions']['ref_name']['exclude'], ['refs/heads/submissions/**'])
        with self.assertRaises(ValueError):
            sandbox.kit('Org/Sandbox', 'Owner', [], ['RevA', 'RevB'])

    def test_kit_refuses_roles_that_can_never_be_ready(self):
        # A coordinator counts as the coordinator or as a reviewer, never both (model.evaluate): the owner as
        # coordinator and one of two reviewers could never publish. Refused before anything is uploaded.
        approvals = lambda *who: [{'id': i, 'user': u, 'state': 'APPROVED', 'commit_id': H1} for i, u in enumerate(who)]
        never = model.validate_roles({'schema': model.SCHEMA, 'required_reviews': 2, 'coordinators': ['Owner'], 'reviewers': ['Owner', 'RevB'],
                                      'solvers': [], 'maintainers': ['Owner']})
        self.assertFalse(model.evaluate(pr(), approvals('Owner', 'RevB'), never)['ready'])
        for coordinators, reviewers in ((['Owner'], ['owner', 'RevB']), (['Owner'], ['RevB', 'Owner']), (['A', 'B'], ['A', 'B'])):
            with self.assertRaisesRegex(ValueError, '^the reviewers must be at least 2 people other than the coordinator$'):
                sandbox.kit('Org/Sandbox', 'Owner', coordinators, reviewers)
        with self.assertRaisesRegex(ValueError, '^the roles file names fewer reviewers than it requires$'):
            sandbox.kit('Org/Sandbox', 'Owner', ['Owner'], ['RevB'])
        # Two coordinators, one of them also a reviewer: the other approves as the coordinator, so it can be ready.
        files = sandbox.kit('Org/Sandbox', 'Owner', ['Coord', 'Other'], ['Coord', 'RevB'])
        two = model.validate_roles(json.loads(files['.desmou/roles.json']))
        self.assertTrue(model.evaluate(pr(), approvals('Coord', 'Other', 'RevB'), two)['ready'])


class Records(unittest.TestCase):
    def test_config(self):
        ok = {'repo': 'Org/Sandbox', 'client_id': 'Iv23liABCDEFGHIJKLMN', 'window': 'app', 'keep_signin': False}
        encode('github', 'current', ok)
        for bad in ({'repo': 'no-slash'}, {'client_id': 'secret value'}, {'window': 'tab'}, {'keep_signin': 1}):
            with self.assertRaises(ValueError):
                validate_config('current', {**ok, **bad})
        with self.assertRaises(ValueError):
            validate_config('other', ok)

    def test_outbox(self):
        v = {'doc_id': 'doc-' + '1' * 32, 'repo': 'Org/Sandbox', 'folder': '3ο_Εξάμηνο/Σήματα/2025/ΚΑΝ', 'base': 'lysi', 'branch': 'submissions/0123456789ab',
             'license': 'CC0-1.0', 'title': 'Λύση', 'fingerprint': '0' * 64, 'files': [{'path': 'x/lysi.pdf', 'size': 3, 'sha256': '1' * 64}],
             'created': 1, 'state': 'prepared', 'pull': None, 'sent_at': None, 'previous': []}
        encode('outbox', 'sub-0123456789ab', v)
        sent = {**v, 'state': 'sent', 'pull': {'number': 4, 'url': 'https://github.com/Org/Sandbox/pull/4', 'commit': H1}, 'sent_at': 2}
        encode('outbox', 'sub-0123456789ab', sent)
        encode('outbox', 'sub-0123456789ab', {**sent, 'state': 'prepared'})  # an update waiting to be sent
        for bad in ({'branch': 'submissions/ffffffffffff'}, {'state': 'sent'}, {'pull': {'number': 1, 'url': 'https://evil.example/x', 'commit': H1}, 'sent_at': 1},
                    {'folder': '../x'}, {'base': 'other'}):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    encode('outbox', 'sub-0123456789ab', {**v, **bad})


class Auth(unittest.TestCase):
    def test_values(self):
        self.assertTrue(valid_client_id('Iv1.0123456789abcdef'))
        self.assertTrue(valid_client_id('Iv23liABCDEFGHIJKLMN'))
        self.assertFalse(valid_client_id('ghp_secret'))
        self.assertTrue(valid_token('github_pat_' + 'A1_' * 20))
        self.assertTrue(valid_token('ghu_' + 'a' * 36))
        self.assertFalse(valid_token('ghp_' + 'a' * 36))  # classic tokens are not offered
        link = token_link('Org')
        self.assertTrue(link.startswith('https://github.com/settings/personal-access-tokens/new?'))
        for part in ('target_name=Org', 'contents=write', 'pull_requests=write', 'expires_in=90'):
            self.assertIn(part, link)


class QR(unittest.TestCase):
    """The PR link's QR code (desmou.workflow.qr). The fixed matrices were decoded back to their text
    with OpenCV's QRCodeDetector (and QRCodeDetectorAruco) when they were fixed: 180 codes, versions
    1–10, every mask, all decoded exactly (local check, 28/11/2026; OpenCV is not needed here). The
    first link changed with D330 and with D381 (the repository's name) and was decoded the same way both times (OpenCV 5.0.0,
    QRCodeDetector and QRCodeDetectorAruco, 05/12/2026 and 07/12/2026)."""
    FIXED = {'https://github.com/ThanosZr/desmou-solutions-sandbox/pull/1': (33, 'a14144e7d09656c6cd98e81a9e62e3fbeb18109a9846dd51d71255dc033e3d8d'),
             'a': (21, 'e8ab680854e4019c4ac89bd0e19dfe1f7e967f3cafd048091b3e3ec474b6f431'),
             'https://github.com/Org/Sandbox/pull/123456789': (33, '310898d6e76ec2950ca29d498526fd03ee5c04b759c50928d40b2e3f94b64843')}

    def test_fixed(self):
        for text, (size, digest) in self.FIXED.items():
            rows = qr.rows(text)
            self.assertEqual((len(rows), hashlib.sha256('\n'.join(rows).encode()).hexdigest()), (size, digest), text)

    def format_of(self, m):
        """Level and mask from the first format copy (BCH-checked), as a reader does."""
        bits = 0
        cells = [(8, i) for i in range(6)] + [(8, 7), (8, 8), (7, 8)] + [(14 - i, 8) for i in range(9, 15)]
        for i, (x, y) in enumerate(cells):
            bits |= int(m[y][x]) << i
        bits ^= 0x5412
        data, rem = bits >> 10, bits >> 10
        for _ in range(10):
            rem = (rem << 1) ^ ((rem >> 9) * 0x537)
        self.assertEqual(bits, data << 10 | rem, 'format BCH')
        return data >> 3, data & 7

    def test_structure(self):
        for n in (1, 30, 60, 100, 150, 213):
            text = 'https://github.com/' + 'x' * max(0, n - 19)
            for mask in range(8):
                m = qr.matrix(text, mask=mask)
                s = len(m)
                self.assertEqual((s - 17) % 4, 0)
                self.assertEqual(self.format_of(m), (0, mask))  # level M, the mask asked for
                for cx, cy in ((0, 0), (s - 7, 0), (0, s - 7)):  # finder patterns
                    self.assertEqual([m[cy][cx + i] for i in range(7)], [True] * 7)
                    self.assertEqual([m[cy + 2][cx + i] for i in range(7)], [True, False, True, True, True, False, True])
                self.assertEqual([m[6][x] for x in range(8, s - 8)], [x % 2 == 0 for x in range(8, s - 8)])  # timing
                self.assertTrue(m[s - 8][8])  # the dark module
        self.assertEqual(len(qr.matrix('y' * 213)), 57)  # version 10
        with self.assertRaises(ValueError):
            qr.matrix('y' * 214)


class Stores(unittest.TestCase):
    """The credential stores: the memory fallback everywhere; the real Windows Credential Manager
    on Windows (CI) and the Secret Service where secret-tool and a keyring answer, each under a
    test name of its own so no real credential is touched."""

    def round_trip(self, store):
        from desmou.workflow.auth import Credentials
        c = Credentials(store)
        try:
            c.set({'method': 'token', 'access': 'github_pat_' + 'A1_' * 20, 'refresh': None, 'expires_at': None, 'refresh_expires_at': None,
                   'login': 'Someone', 'client_id': None})
            self.assertEqual(Credentials(store).public()['login'], 'Someone')  # read back by a fresh reader
            self.assertEqual(Credentials(store).token(), 'github_pat_' + 'A1_' * 20)
        finally:
            c.clear()
        self.assertFalse(Credentials(store).public()['signed_in'])

    def test_memory(self):
        from desmou.workflow.auth import MemoryStore
        store = MemoryStore()
        from desmou.workflow.auth import Credentials
        c = Credentials(store)
        c.set({'method': 'token', 'access': 'github_pat_' + 'A1_' * 20, 'refresh': None, 'expires_at': None, 'refresh_expires_at': None,
               'login': 'Someone', 'client_id': None})
        self.assertEqual(c.public()['login'], 'Someone')
        self.assertNotIn('access', c.public())  # the page never sees the token
        c.clear()
        self.assertFalse(c.public()['signed_in'])

    @unittest.skipUnless(sys.platform == 'win32', 'Windows Credential Manager')
    def test_windows_credential_manager(self):
        from desmou.workflow.auth import WindowsStore
        store = WindowsStore('DesMou/test-' + secrets.token_hex(6))
        try:
            store.save('probe')
        except OSError as e:
            if getattr(e, 'errno', None) == 1312 or '1312' in str(e):  # ERROR_NO_SUCH_LOGON_SESSION: a service account without a profile
                self.skipTest('no logon session for the Credential Manager')
            raise
        self.round_trip(store)
        self.assertIsNone(store.load())

    @unittest.skipUnless(sys.platform.startswith('linux') and shutil.which('secret-tool'), 'secret-tool')
    def test_secret_service(self):
        from desmou.workflow.auth import CommandStore, system_store
        if system_store().name != 'secret-tool':
            self.skipTest('no Secret Service answering')
        self.round_trip(CommandStore('secret-tool', shutil.which('secret-tool'), 'test-' + secrets.token_hex(6)))


if __name__ == '__main__':
    unittest.main()
