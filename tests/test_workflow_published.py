"""USER 08/12/2026 (D401): what other people have published in the sandbox repository, and opening it. The tree
parser (pure) on a hostile list, then the backend against the FAKE GitHub (tools.fake_github, a MOCK on a loopback
address): the list without any sign-in, the cache by tree id, a truncated tree, opening a solution into the bounded
public cache, the refusals (a path that is not listed, a blob that is not what its id says, a file that is not a PDF,
a PDF over the limit), the cache's bounds and that nothing reaches the private store. What GitHub itself answers for a
real repository is settled only by the real run."""
import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools.fake_github import FakeGitHub, blob_id  # noqa: E402
from desmou.api.community import CommunityFiles, MAX_FILES  # noqa: E402
from desmou.api.inbox import Inbox  # noqa: E402
from desmou.documents import Documents  # noqa: E402
from desmou.workflow import published, sandbox  # noqa: E402
from desmou.workflow.auth import Credentials, MemoryStore  # noqa: E402
from desmou.api.workflow import Problem, WorkflowAPI  # noqa: E402

REPO = 'Org/Sandbox'
A = '3ο_Εξάμηνο/Σήματα/2025/ΚΑΝ'
B = '3ο_Εξάμηνο/Σήματα/2024/ΕΠΑΝ'
C = '5ο_Εξάμηνο/Ηλεκτρομαγνητισμός/2025/ΚΑΝ'
PDF = b'%PDF-1.7\n% synthetic published solution\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n'


def entry(path, data=b'x'):
    return {'path': path, 'sha': blob_id(data), 'size': len(data)}


class Parse(unittest.TestCase):
    def test_the_layout_is_listed_and_the_rest_is_not(self):
        exams = published.parse([
            entry(A + '/thema.pdf'), entry(A + '/lysi.pdf'), entry(A + '/lysi/main.tex'), entry(A + '/lysi/fig/a.png'), entry(A + '/lysi/desmou.json'),
            entry(A + '/lysi_2.pdf'), entry(A + '/lysi_2/main.md'), entry(A + '/lysi_1.pdf'),
            entry(B + '/lysi.pdf'), entry(C + '/thema.pdf'),
            entry('README.md'), entry('.desmou/roles.json'), entry(A + '/notes.txt'), entry(A + '/lysi.docx'), entry('a/b/c/lysi.pdf'),
            entry('x/y/z/ΚΑΝ/lysi.pdf/more'), entry('../x/y/ΚΑΝ/lysi.pdf')])
        by = {e['folder']: e for e in exams}
        self.assertEqual(set(by), {A, B, C})
        self.assertEqual([e["folder"] for e in exams], [A, B, C])  # by semester, then course, newest year first
        a = by[A]
        self.assertEqual(a['statement']['path'], A + '/thema.pdf')
        self.assertEqual([(s['name'], s['problem'], s['sources']) for s in a['solutions']],
                         [('lysi.pdf', None, 3), ('lysi_1.pdf', '1', 0), ('lysi_2.pdf', '2', 1)])
        self.assertIsNone(by[B]['statement'])
        self.assertEqual(by[C]['solutions'], [])  # a statement only: still an exam, with nothing published

    def test_markdown_with_optional_pdf_is_one_solution_per_problem(self):
        standalone, source, pdf = A + '/lysi_1/main.md', A + '/lysi_2/main.md', A + '/lysi_2.pdf'
        fig = A + '/lysi_1/figures/plot 1.png'
        tree = [entry(p) for p in (standalone, source, pdf, fig, A + '/lysi_1/figures/active.svg', A + '/lysi_9/other.md')]
        for entries in (tree, tree[::-1]):
            exam, = published.parse(entries)
            first, second = exam['solutions']
            self.assertEqual((first['problem'], first['format'], first['path']), ('1', 'markdown', standalone))
            self.assertEqual([f['path'] for f in first['figures']], [fig])
            self.assertEqual((second['problem'], second['path'], second['markdown']['path']), ('2', pdf, source))
            self.assertEqual({f['path'] for f in published.exam_files(exam)}, {pdf, source, standalone})

    def test_newest_year_first_within_a_course(self):
        exams = published.parse([entry('1/Σ/2023/ΚΑΝ/lysi.pdf'), entry('1/Σ/2025/ΚΑΝ/lysi.pdf'), entry('1/Σ/2024/ΕΠΑΝ/lysi.pdf'), entry('1/Σ/2024/ΚΑΝ/lysi.pdf')])
        self.assertEqual([(e['year'], e['period']) for e in exams], [('2025', 'ΚΑΝ'), ('2024', 'ΕΠΑΝ'), ('2024', 'ΚΑΝ'), ('2023', 'ΚΑΝ')])

    def test_hostile_entries_are_ignored(self):
        bad = [None, 5, {}, {'path': 5, 'sha': 'x'}, {'path': A + '/lysi.pdf', 'sha': 'nothex'}, {'path': A + '/lysi.pdf', 'sha': 'a' * 40, 'size': -1},
               {'path': A + '/lysi.pdf', 'sha': 'a' * 40, 'size': '3'}, {'path': A + '/lysi.pdf', 'sha': 'A' * 40},
               entry('a/b/c/./lysi.pdf'), entry('a/b/c/ /lysi.pdf'), entry('a//c/d/lysi.pdf'), entry('.hidden/b/c/d/lysi.pdf'),
               entry('a/b/c/d./lysi.pdf'), entry('a/b/c/' + 'x' * 121 + '/lysi.pdf'), entry('a/b/c/d/lysi_' + 'x' * 41 + '.pdf'),
               entry('a/b/c/d/lysi_.pdf'), entry('a/b/c/d/LYSI.pdf')]
        self.assertEqual(published.parse(bad), [])
        with self.assertRaises(ValueError):
            published.parse({'tree': []})

    def test_limits(self):
        many = [entry('s/c/%d/ΚΑΝ/lysi.pdf' % i) for i in range(published.MAX_EXAMS + 50)]
        self.assertEqual(len(published.parse(many)), published.MAX_EXAMS)
        one = [entry(A + '/lysi_%d.pdf' % i) for i in range(published.MAX_SOLUTIONS + 10)]
        self.assertEqual(len(published.parse(one)[0]['solutions']), published.MAX_SOLUTIONS)
        late = [entry('x/y/z/ΚΑΝ/n%d.txt' % i) for i in range(published.MAX_ENTRIES)] + [entry(A + '/lysi.pdf')]
        self.assertEqual(published.parse(late), [])  # entries past the limit are not read


class Cache(unittest.TestCase):
    def test_bounded_public_and_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            cache = CommunityFiles(tmp)
            sha = cache.keep(PDF)
            self.assertEqual(sha, hashlib.sha256(PDF).hexdigest())
            self.assertEqual(cache.pdf(sha), PDF)
            self.assertEqual(cache.keep(PDF), sha)
            with self.assertRaises(KeyError):
                cache.pdf('0' * 64)
            for bad in ('x', '../' + sha, sha.upper(), None, 5):
                with self.assertRaises(ValueError):
                    cache.pdf(bad)
            for data in (b'', b'not a pdf', b'%PDF-3.0', PDF + b'x' * (33 * 1024 * 1024)):
                with self.assertRaises(ValueError):
                    cache.keep(data)
            (cache.folder / sha).write_bytes(PDF + b'changed')
            with self.assertRaises(ValueError):
                cache.pdf(sha)  # what is on disk is not what its name says
            kept = [cache.keep(PDF + b'\n%%%d\n' % i) for i in range(MAX_FILES + 8)]
            names = sorted(p.name for p in cache.folder.iterdir())
            self.assertLessEqual(len(names), MAX_FILES)
            self.assertIn(kept[-1], names)  # the newest stays
            self.assertNotIn(kept[0], names)
            self.assertFalse([n for n in names if n.startswith('.')])  # no partial file is left
            self.assertFalse((Path(tmp) / 'private').exists())  # never the private store


class Api(unittest.TestCase):
    def setUp(self):
        self.fake = FakeGitHub().start()
        os.environ['DESMOU_GITHUB_TEST_BASE'] = self.fake.base
        self.repo = self.fake.add_repo(REPO, 'Owner')
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.api = WorkflowAPI(self.root, Documents(self.root), credentials=Credentials(MemoryStore()))
        self.api.community = CommunityFiles(self.root)
        self.api.set_config({'value': {'repo': REPO, 'client_id': 'Iv23liFAKEFAKEFAKE00', 'app': '', 'window': 'browser', 'keep_signin': False}, 'expected': None})
        self.put(A + '/lysi.pdf', PDF)
        self.put(A + '/thema.pdf', PDF + b'%statement\n')
        self.put(A + '/lysi/main.tex', b'\\documentclass{article}')
        self.put(B + '/lysi_1.pdf', PDF + b'%two\n')
        self.put('README.md', b'# sandbox')

    def tearDown(self):
        os.environ.pop('DESMOU_GITHUB_TEST_BASE', None)
        self.fake.stop()
        self.tmp.cleanup()

    def put(self, path, data):
        self.fake.put_file(REPO, path, data, 'Owner')

    def test_the_list_needs_no_sign_in_and_is_cached_by_tree_id(self):
        first = self.api.published()
        self.assertIsNone(first['me'])
        self.assertEqual((first['repo'], first['branch'], first['truncated'], first['count']), (REPO, 'main', False, 2))
        self.assertEqual([e['folder'] for e in first['exams']], [A, B])
        self.assertEqual(first['exams'][0]['solutions'][0]['sources'], 1)
        again = self.api.published()
        self.assertIs(again['exams'], first['exams'])  # the same tree: the parsed list is reused
        self.put(C + '/lysi.pdf', PDF + b'%three\n')
        third = self.api.published()
        self.assertEqual(third['count'], 3)
        self.assertNotEqual(third['tree'], first['tree'])

    def test_a_truncated_tree_says_so(self):
        self.repo.truncate_at = 2
        self.assertTrue(self.api.published()['truncated'])
        self.repo.truncate_at = None
        self.assertFalse(self.api.published()['truncated'])  # the same tree id, answered whole this time: not the old, cut list

    def test_open_keeps_a_checked_pdf_in_the_public_cache_only(self):
        listing = self.api.published()
        path = listing['exams'][0]['solutions'][0]['path']
        ref = self.api.published_open({'path': path})
        self.assertEqual(ref['file'], hashlib.sha256(PDF).hexdigest())
        self.assertEqual(ref['name'], '3ο Εξάμηνο · Σήματα · 2025 · ΚΑΝ · lysi.pdf')  # folders read as words, the file name as it is
        self.assertNotIn('/', ref['name'])
        self.assertEqual(self.api.community.pdf(ref['file']), PDF)
        self.assertFalse((self.root / 'private' / 'files').exists())  # not a private file
        inbox = Inbox(self.root)
        with self.assertRaises(KeyError):
            inbox.pdf(ref['file'])

    def test_reopen_pinned_pdf_without_network_and_recover_corrupt_bytes(self):
        item = self.api.published()['exams'][0]['solutions'][0]
        request = {'path': item['path'], 'sha': item['sha']}
        ref = self.api.published_open(request)
        calls = len(self.calls())
        self.api.community = CommunityFiles(self.root)
        self.assertEqual(self.api.published_open(request), ref)
        self.assertEqual(len(self.calls()), calls)
        with self.assertRaises(Problem):
            self.api.published_open(dict(request, sha='0' * 40))
        cache = self.api.community
        (cache.folder / ref['file']).write_bytes(PDF[:-2] + b'XX')
        self.assertEqual(self.api.published_open(request), ref)
        self.assertEqual(len(self.calls()), calls + 1)
        self.assertEqual(cache.pdf(ref['file']), PDF)
        changed = PDF[:-2] + b'YY'
        self.put(item['path'], changed)
        self.api.published()
        with self.assertRaises(Problem):
            self.api.published_open(request)
        new = self.api.published_open(dict(request, sha=blob_id(changed)))
        self.assertNotEqual(ref['file'], new['file'])
        self.assertEqual(cache.pdf(new['file']), changed)
        self.assertFalse((self.root / 'private' / 'files').exists())

    def test_markdown_and_its_figures_use_the_listed_blobs(self):
        body = '# Λύση\n\n![R](figures/R.png)\n'.encode()
        image = b'\x89PNG\r\n\x1a\n'
        path = B + '/lysi_2/main.md'
        figure = 'figures/R.png'
        self.put(path, body)
        self.put(B + '/lysi_2/' + figure, image)
        self.put(A + '/lysi/figures/R.png', b'\xff\xd8\xff')
        self.api.published()
        ref = self.api.published_open({'path': path, 'sha': blob_id(body)})
        self.assertEqual((ref['format'], ref['text'], ref['figures']), ('markdown', body.decode(), {figure: blob_id(image)}))
        self.assertEqual(self.api.published_open({'path': path, 'figure': figure, 'sha': blob_id(image)}), ('image/png', image))
        for bad in ({'path': path, 'figure': '../figures/R.png', 'sha': blob_id(image)},
                    {'path': path, 'figure': figure, 'sha': blob_id(b'elsewhere')},
                    {'path': path, 'sha': blob_id(b'stale main')}):
            with self.assertRaises(Problem):
                self.api.published_open(bad)
        self.repo.blobs[blob_id(body)] = b'changed'
        with self.assertRaisesRegex(Problem, 'blob does not match'):
            self.api.published_open({'path': path})
        self.assertFalse(self.api.community.folder.exists())

    def test_the_folder_page_is_a_fixed_page_of_the_last_list(self):
        opened = []
        self.api.open_link = opened.append
        with self.assertRaises(Problem):
            self.api.open({'what': 'folder', 'path': A})  # nothing listed yet
        self.api.published()
        result = self.api.open({'what': 'folder', 'path': A})
        self.assertEqual(result['where'], 'browser')
        self.assertEqual(opened, [self.fake.base + '/' + REPO + '/tree/main/' + '3%CE%BF_%CE%95%CE%BE%CE%AC%CE%BC%CE%B7%CE%BD%CE%BF/%CE%A3%CE%AE%CE%BC%CE%B1%CF%84%CE%B1/2025/%CE%9A%CE%91%CE%9D'])
        for bad in ('README.md', A + '/lysi.pdf', 'a/b/c/d', '../x', A + '/../..', ''):
            with self.assertRaises(Problem):
                self.api.open({'what': 'folder', 'path': bad})
        with self.assertRaises(ValueError):
            self.api.open({'what': 'folder', 'path': 5})
        self.assertEqual(len(opened), 1)

    def test_the_viewer_finds_a_community_pdf_by_its_reference(self):
        from desmou.api import pdf_http

        class Server:
            pass

        server = Server()
        server.inbox, server.community, server.workspace_root = Inbox(self.root), self.api.community, self.root
        sha = server.community.keep(PDF)
        self.assertEqual(pdf_http.pdf_bytes(server, {'file': sha, 'name': 'x.pdf'}), PDF)
        with self.assertRaises(KeyError):
            pdf_http.pdf_bytes(server, {'file': '0' * 64, 'name': 'x.pdf'})

    def test_open_refuses_what_is_not_listed_or_not_right(self):
        self.api.published()
        for bad in ({}, {'path': 5}, {'path': 'README.md'}, {'path': A + '/lysi/main.tex'}, {'path': '../x'}, {'path': A + '/lysi.pdf', 'x': 1}):
            with self.assertRaises((ValueError, Problem)):
                self.api.published_open(bad)
        # a listed file that turns out not to be a PDF
        self.put(C + '/lysi.pdf', b'<html>not a pdf</html>')
        with self.assertRaises(Problem) as caught:
            self.api.published_open({'path': C + '/lysi.pdf'})
        self.assertEqual(caught.exception.status, 409)
        # a blob that is not what its id says
        listing = self.api.published()
        path = listing['exams'][0]['solutions'][0]['path']
        item = self.api._published['files'][path]
        self.repo.blobs[item['sha']] = PDF + b'tampered'
        with self.assertRaises(Problem):
            self.api.published_open({'path': path})
        self.assertEqual(list(self.api.community.folder.iterdir()) if self.api.community.folder.exists() else [], [])

    def test_a_file_that_left_the_repository_is_not_found(self):
        self.api.published()
        self.api._published['repo'] = REPO
        self.api._published['files']['x/y/z/ΚΑΝ/lysi.pdf'] = {'path': 'x/y/z/ΚΑΝ/lysi.pdf', 'sha': 'a' * 40, 'size': 10}
        with self.assertRaises(Problem):
            self.api.published_open({'path': 'x/y/z/ΚΑΝ/lysi.pdf'})  # listed once, but GitHub has no such blob

    def test_no_repository_configured_is_a_clear_refusal(self):
        api = WorkflowAPI(self.root / 'other', Documents(self.root / 'other'), credentials=Credentials(MemoryStore()))
        with self.assertRaises(Problem):
            api.published()

    # ---------------------------------------------------------------- D404 (the review D403)
    def calls(self):
        return [c for c in self.fake.calls if c[1].startswith('/repos/')]

    def test_a_statement_opens_like_a_solution(self):
        # D403 found that D401 kept only the solutions as openable files: «Θέμα» always answered 404.
        listing = self.api.published()
        statement = listing['exams'][0]['statement']['path']
        ref = self.api.published_open({'path': statement})
        self.assertEqual(self.api.community.pdf(ref['file']), PDF + b'%statement\n')
        self.assertTrue(ref['name'].endswith(' · thema.pdf'))

    def test_the_size_limit_is_a_submissions_and_fits_the_client(self):
        from desmou.workflow import github, package
        self.assertEqual(published.MAX_PDF, package.MAX_FILE)  # what DesMou publishes, DesMou opens
        self.assertLess(4 * -(-published.MAX_PDF // 3) + 4096, github.MAX_RESPONSE)  # its base64 JSON is within the bounded answer
        big = b'%PDF-1.7\n' + b'0' * (published.MAX_PDF - 8)  # one byte over the limit
        self.put(C + '/lysi.pdf', big)
        self.api.published()
        before = len(self.calls())
        with self.assertRaises(Problem) as caught:
            self.api.published_open({'path': C + '/lysi.pdf'})
        self.assertEqual((caught.exception.status, caught.exception.reason), (413, 'the file is larger than 10 MiB: open it on GitHub'))
        self.assertEqual(len(self.calls()), before)  # refused from the list's size: the blob is never asked for
        just = b'%PDF-1.7\n' + b'1' * (published.MAX_PDF - 9)  # exactly the limit
        self.put(C + '/lysi.pdf', just)
        self.api.published()
        ref = self.api.published_open({'path': C + '/lysi.pdf'})
        self.assertEqual(len(self.api.community.pdf(ref['file'])), published.MAX_PDF)
        self.assertEqual(self.api.published()['max_pdf'], published.MAX_PDF)

    def test_one_call_per_press_after_the_first(self):
        self.api.published()
        self.assertEqual([p for _, p in self.calls()], ['/repos/' + REPO, '/repos/' + REPO + '/git/trees/main'])  # the repository, then the tree
        self.api.published()
        self.assertEqual(len(self.calls()), 3)  # the tree only: the default branch is known
        self.assertIn('/git/trees/', self.calls()[-1][1])
        # the default branch renamed: the tree of the old name is not found, the repository is read again, once
        self.api._branches[REPO] = 'gone'
        listing = self.api.published()
        self.assertEqual(listing['branch'], 'main')
        self.assertEqual(len(self.calls()), 6)  # the missing tree, the repository, the tree
        self.assertEqual(self.api._branches[REPO], 'main')

    def test_the_file_page_is_a_fixed_page_of_the_last_list(self):
        opened = []
        self.api.open_link = opened.append
        with self.assertRaises(Problem):
            self.api.open({'what': 'file', 'path': A + '/lysi.pdf'})  # nothing listed yet
        self.api.published()
        self.api.open({'what': 'file', 'path': A + '/thema.pdf'})
        self.assertEqual(opened, [self.fake.base + '/' + REPO + '/blob/main/' + '3%CE%BF_%CE%95%CE%BE%CE%AC%CE%BC%CE%B7%CE%BD%CE%BF/%CE%A3%CE%AE%CE%BC%CE%B1%CF%84%CE%B1/2025/%CE%9A%CE%91%CE%9D/thema.pdf'])
        for bad in ('README.md', A, A + '/lysi/main.tex', '../x', ''):
            with self.assertRaises(Problem):
                self.api.open({'what': 'file', 'path': bad})
        self.assertEqual(len(opened), 1)

    def test_the_viewer_reads_the_public_cache_without_listing_the_inbox(self):
        from desmou.api import pdf_http

        class Server:
            pass

        server = Server()
        server.inbox, server.community = Inbox(self.root), self.api.community

        def no_listing():
            raise AssertionError('the Inbox was listed')
        server.inbox.list = no_listing
        sha = server.community.keep(PDF)
        self.assertEqual(pdf_http.pdf_bytes(server, {'file': sha, 'name': 'x.pdf'}), PDF)

    def test_githubs_rate_limit_is_counted_said_and_respected(self):
        import time
        from desmou.workflow import github
        self.addCleanup(github.rate_forget)
        self.fake.anon_limit, self.fake.anon_used, self.fake.anon_reset = 3, 0, int(time.time()) + 900
        self.assertIsNone(self.api.status()['rate'])  # nothing seen yet
        first = self.api.published()  # 2 calls
        self.assertEqual(first['rate'], {'limit': 3, 'remaining': 1, 'reset': self.fake.anon_reset, 'signed_in': False})
        self.api.published()  # 1 call: none left now
        self.assertEqual(self.api.status()['rate']['remaining'], 0)
        before = len(self.fake.calls)
        with self.assertRaises(Problem) as caught:
            self.api.published()
        self.assertEqual(caught.exception.status, 429)
        self.assertEqual(caught.exception.reason, github.RATE_LIMITED % self.fake.anon_reset)
        self.assertEqual(len(self.fake.calls), before)  # GitHub said none is left: DesMou did not ask again
        with self.assertRaises(Problem) as caught:
            self.api.pulls()
        self.assertEqual(caught.exception.status, 429)
        self.assertEqual(len(self.fake.calls), before)
        # GitHub's own refusal (the count was not known, or was used elsewhere on the same address) is the same answer
        github.rate_forget()
        with self.assertRaises(Problem) as caught:
            self.api.published()
        self.assertEqual((caught.exception.status, caught.exception.reason), (429, github.RATE_LIMITED % self.fake.anon_reset))
        self.assertEqual(len(self.fake.calls), before + 1)
        # after the reset, it asks again
        github.rate_forget()
        self.fake.anon_limit = None
        self.assertEqual(self.api.published()['count'], 2)

    def test_the_status_names_the_count_without_refreshing_a_token(self):
        import time
        from desmou.workflow import github
        self.addCleanup(github.rate_forget)

        class NoNetwork:
            def request(self, *args, **kwargs):
                raise AssertionError('the status asked the network')
        self.api.http = NoNetwork()
        # an expired App user token that could be refreshed: the status must not do it
        self.api.credentials.set({'access': 'ghu_expired', 'method': 'device', 'login': 'Someone', 'expires_at': int(time.time()) - 3600,
                                  'refresh': 'ghr_x', 'client_id': 'Iv23liFAKEFAKEFAKE00', 'refresh_expires_at': int(time.time()) + 3600})
        self.assertIsNone(self.api.status()['rate'])
        github._note_rate(github._rate_kind('ghu_expired'), {'X-RateLimit-Limit': '5000', 'X-RateLimit-Remaining': '4999', 'X-RateLimit-Reset': '2000000000'}, 200)
        self.assertEqual(self.api.status()['rate'], {'limit': 5000, 'remaining': 4999, 'reset': 2000000000, 'signed_in': True})

    def test_a_secondary_limit_says_how_long_to_wait(self):
        import time
        from desmou.workflow import github
        self.addCleanup(github.rate_forget)
        headers = {'Retry-After': '60', 'X-RateLimit-Limit': '60', 'X-RateLimit-Remaining': '12', 'X-RateLimit-Reset': '2000000000'}
        until = github._note_rate('k', headers, 403)
        self.assertTrue(int(time.time()) + 59 <= until <= int(time.time()) + 61)
        self.assertIsNone(github._note_rate('k', {'X-RateLimit-Remaining': '5', 'X-RateLimit-Limit': '60', 'X-RateLimit-Reset': '2000000000'}, 403))  # a plain 403
        for bad in ({'X-RateLimit-Remaining': '-1'}, {'X-RateLimit-Remaining': '٣'}, {'X-RateLimit-Remaining': '9' * 20}, {}, None):
            self.assertIsNone(github._note_rate('k', bad, 200))


if __name__ == '__main__':
    unittest.main()
