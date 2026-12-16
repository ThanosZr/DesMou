"""The sandbox read-back (tools.sandbox_readback, T009/T010 gate) against a FAKE GitHub
(tools.fake_github, MOCK on a loopback address): the owner's set-up as DESMOU_SANDBOX_SETUP.md
describes it, the first pull request (step 8), the full test (step 10) and set-ups that are wrong.
These are mock results; they say nothing about github.com."""
import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import sandbox_readback as rb  # noqa: E402
from tools.fake_github import FakeGitHub  # noqa: E402
from desmou.workflow import github, key as keys, sandbox  # noqa: E402

REPO = 'desmou-sandbox/desmou-solutions-sandbox'
PDF = b'%PDF-1.7\n% synthetic solution\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n'
FOLDER = '3o_Examino/Simata/2025/KAN/'


def results(report):
    return {r['check']: r['result'] for r in report.rows}


class ReadBack(unittest.TestCase):
    def setUp(self):
        self.fake = FakeGitHub().start()
        os.environ['DESMOU_GITHUB_TEST_BASE'] = self.fake.base
        self.repo = self.fake.add_repo(REPO, 'Owner')
        for login in ('Solver', 'RevA', 'RevB'):
            self.repo.permissions[login.lower()] = 'write'
        self.repo.code_owners, self.repo.required = {'owner'}, 3

    def tearDown(self):
        os.environ.pop('DESMOU_GITHUB_TEST_BASE', None)
        self.fake.stop()

    def set_up(self, files=None, rulesets=True, skip=()):
        """Steps 4 and 5 as the guide says (maintainer and coordinator: the owner)."""
        kit = sandbox.kit(REPO, 'Owner', ['Owner'], ['RevA', 'RevB'])
        for path in ('README.md', '.desmou/roles.json', '.github/CODEOWNERS', '.github/pull_request_template.md'):
            if path not in skip:
                self.fake.put_file(REPO, path, (files or {}).get(path, kit[path]).encode(), 'Owner')
        if rulesets:
            for name in ('rulesets/desmou-default-branch.json', 'rulesets/desmou-submission-branches.json'):
                self.fake.import_ruleset(REPO, json.loads(kit[name]))
        return kit

    def submit(self, login, branch='submissions/0123456789ab', path=FOLDER + 'lysi.pdf', data=PDF):
        client = github.Client(self.fake.token_for(login))
        if github.BRANCH.fullmatch(branch):
            package = {'files': [{'path': path, 'data': data, 'blob': keys.git_blob_sha(data)}], 'title': 'Λύση', 'body': 'synthetic'}
            return github.submit(client, REPO, package, branch, 'Submission')['pull']
        parent = client.ref(REPO, 'main')
        tree = client.tree(REPO, client.commit(REPO, parent)['tree'], [{'path': path, 'mode': '100644', 'type': 'blob', 'sha': client.blob(REPO, data)}])
        client.create_ref(REPO, branch, client.create_commit(REPO, 'x', tree, [parent]))
        return client.create_pull(REPO, 'x', branch, 'main', '')

    def approve(self, login, pull):
        client = github.Client(self.fake.token_for(login))
        head = client.pull(REPO, pull['number'])['head']
        client.review(REPO, pull['number'], 'APPROVE', 'ok', head)

    def test_role_capacity_excludes_author_and_one_coordinator(self):
        for chairs, reviewers, authors, required, expected, possible in (
            (['REVA'], ['RevA', 'RevB'], [], 2, 'FAIL', 0),
            (['Owner'], ['RevA', 'RevB'], ['owner'], 2, 'FAIL', 0),
            (['Owner'], ['RevA', 'RevB'], ['Solver', 'REVB'], 2, 'WARN', 1),
            (['RevA'], ['RevA', 'RevB', 'RevC'], ['Solver'], 2, 'PASS', 1),
            (['RevA', 'Owner'], ['RevA', 'RevB', 'RevC'], ['Solver'], 3, 'PASS', 1),
            (['RevA', 'Owner'], ['RevA', 'RevB', 'RevC'], ['owner'], 3, 'FAIL', 0),
            (['Owner'], ['RevA', 'RevB'], [], 2, 'PASS', 1),
        ):
            with self.subTest(chairs=chairs, authors=authors):
                roles = sandbox.roles_file(chairs, reviewers, solvers=authors, required_reviews=required)
                report = rb.Report(mock=True)
                rb.check_independence(roles, report)
                self.assertEqual(results(report)['F5'], expected)
                self.assertEqual(report.rows[0]['observed']['possible'], possible)
        report = rb.Report(mock=True)
        rb.check_independence(None, report)
        self.assertEqual(results(report)['F5'], 'UNKNOWN')

    def test_impossible_review_team_fails_readback_before_any_submission(self):
        roles = sandbox.roles_file(['Owner'], ['OWNER', 'RevB'], maintainers=['Owner'])
        self.set_up({'.desmou/roles.json': json.dumps(roles)})
        report, calls, code = rb.run(repo=REPO)
        self.assertEqual((code, results(report)['F1'], results(report)['F5']), (1, 'PASS', 'FAIL'))
        self.assertTrue(calls and all(call['method'] == 'GET' for call in calls))

    def test_step_8_first_pull_request(self):
        self.set_up()
        pull = self.submit('Owner')
        report, calls, code = rb.run(pull=(REPO, pull['number']))
        got = results(report)
        self.assertEqual(code, 0, rb.as_text(report))
        self.assertTrue(report.mock)
        for check in ('R1', 'R2', 'F1', 'F2', 'F3', 'F4', 'S1', 'S2', 'B1', 'B2', 'P1', 'P2', 'P3', 'P4', 'P8'):
            self.assertEqual(got[check], 'PASS', check)
        self.assertEqual(got['S1b'], 'UNKNOWN')  # the bypass list is not shown to an anonymous reader
        p7 = next(r for r in report.rows if r['check'] == 'P7')['observed']
        self.assertEqual(p7['state'], 'SUBMITTED')
        self.assertTrue(p7['missing']['coordinator'])
        p8 = next(r for r in report.rows if r['check'] == 'P8')
        self.assertEqual(p8['observed'], 'blocked')
        self.assertIn('none:', next(r for r in report.rows if r['check'] == 'P9')['observed'])
        self.assertTrue(calls and all(c['method'] == 'GET' for c in calls))
        self.assertFalse(any(c['url'].startswith(github.API) for c in calls))

    def test_hypothetical_panel_does_not_cover_a_coordinator_as_author(self):
        self.set_up()
        pull = self.submit('Owner')
        report, _, code = rb.run(pull=(REPO, pull['number']))
        self.assertEqual((code, results(report)['F5'], results(report)['P7a']), (0, 'PASS', 'WARN'))
        panel = next(row['observed'] for row in report.rows if row['check'] == 'P7a')
        self.assertFalse(panel['possible'])
        self.assertNotIn('Owner', str(panel))

    def test_submission_moved_between_reads(self):
        self.set_up()
        pull = self.submit('Solver')
        ident = (REPO, pull['number'])
        actual = github.Client().pull(*ident)
        for key in ('head', 'base_sha', 'merged'):
            other = dict(actual, **{key: True if key == 'merged' else 'b'*40})
            with patch.object(github.Client, 'pull', return_value=other):
                report, calls, code = rb.run(pull=ident)
            self.assertEqual((code, results(report)['P5a']), (1, 'FAIL'))
            self.assertFalse({'P7a', 'P8', 'P9', 'P10'} & set(results(report)))
            self.assertTrue(all(c['method'] == 'GET' for c in calls))

    def test_stale_review_on_merged_head_fails_panel(self):
        self.set_up()
        ident = REPO, self.submit('Solver')['number']
        for who in ('Owner', 'RevA', 'RevB'):
            self.approve(who, {'number': ident[1]})
        client = github.Client(self.fake.token_for('Owner'))
        pr = client.pull(*ident)
        reviews = client.reviews(*ident)
        reviews[-1]['commit_id'] = 'f'*40
        with patch.object(github.Client, 'reviews', return_value=reviews):
            report, _, code = rb.run(pull=ident)
            self.assertEqual((code, results(report)['P8']), (1, 'FAIL'))
            client.merge(*ident, pr['head'])
            report, _, code = rb.run(pull=ident)
        self.assertEqual((code, results(report)['P7a']), (1, 'FAIL'))
        panel = next(row['observed'] for row in report.rows if row['check'] == 'P7a')
        self.assertEqual((panel['counted'], panel['coordinator'], panel['stale']), (1, True, 1))

    def test_command_line_and_files(self):
        self.set_up()
        pull = self.submit('Owner')
        with tempfile.TemporaryDirectory() as tmp:
            out, raw = Path(tmp) / 'r.json', Path(tmp) / 'calls.jsonl'
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = rb.main(['--pull', 'https://github.com/%s/pull/%d' % (REPO, pull['number']), '--out', str(out), '--raw', str(raw)])
            self.assertEqual(code, 0, buf.getvalue())
            self.assertIn('MOCK (fake GitHub)', buf.getvalue())
            value = json.loads(out.read_text(encoding='utf-8'))
            self.assertEqual(value['evidence'], 'MOCK')
            self.assertEqual(value['pull'], pull['number'])
            lines = raw.read_text(encoding='utf-8').splitlines()
            self.assertTrue(lines and all(json.loads(x)['method'] == 'GET' for x in lines))
        err = io.StringIO()
        with redirect_stdout(io.StringIO()), redirect_stderr(err):
            self.assertEqual(rb.main(['--repo', 'not a repo']), 2)
        self.assertIn('give --repo', err.getvalue())

    def test_step_10_approved_key_and_merge(self):
        self.set_up()
        pull = self.submit('Solver')
        for login in ('RevA', 'RevB', 'Owner'):
            self.approve(login, pull)
        report, _, code = rb.run(pull=(REPO, pull['number']))
        got = results(report)
        self.assertEqual(code, 0, rb.as_text(report))
        self.assertEqual(got['P8'], 'PASS')
        self.assertEqual((got['P5a'], got['P7a']), ('PASS', 'PASS'))
        p7 = next(r for r in report.rows if r['check'] == 'P7')['observed']
        self.assertEqual((p7['state'], p7['coordinator'], sorted(p7['reviewers'])), ('READY_FOR_PUBLICATION', 'Owner', ['RevA', 'RevB']))
        line = next(r for r in report.rows if r['check'] == 'P9')['observed']
        self.assertRegex(line, r'^DesMou MVK1(-[0-9A-Z]{4}){4} · %s#%d @ [0-9a-f]{7}$' % (REPO, pull['number']))
        report, _, code = rb.run(pull=(REPO, pull['number']), key_text=line)
        self.assertEqual((code, results(report)['K1']), (0, 'PASS'))
        github.Client(self.fake.token_for('Owner')).merge(REPO, pull['number'], github.Client().pull(REPO, pull['number'])['head'])
        report, _, code = rb.run(pull=(REPO, pull['number']), key_text=line)
        got = results(report)
        self.assertEqual((code, got['P8'], got['K1']), (0, 'INFO', 'PASS'))
        value = line.split()[1]
        forged = line.replace(value, value[:-1] + ('0' if value[-1] != '0' else '1'))
        report, _, code = rb.run(pull=(REPO, pull['number']), key_text=forged)
        self.assertEqual((code, results(report)['K1']), (1, 'FAIL'))

    def test_signed_out_markdown_readback_needs_exact_published_bytes(self):
        self.set_up()
        path = FOLDER + 'lysi_2/main.md'
        pull = self.submit('Solver', path=path, data=b'# Synthetic answer')
        ident = (REPO, pull['number'])
        self.assertNotIn('P10', results(rb.run(pull=ident)[0]))
        for login in ('RevA', 'RevB', 'Owner'):
            self.approve(login, pull)
        github.Client(self.fake.token_for('Owner')).merge(*ident, github.Client().pull(*ident)['head'])
        report, calls, code = rb.run(pull=ident)
        self.assertEqual((code, results(report).get('P10')), (0, 'PASS'), rb.as_text(report))
        self.assertTrue(all(c['method'] == 'GET' for c in calls))
        with patch.object(github.Client, 'listing', return_value={'truncated': True}):
            self.assertEqual(results(rb.run(pull=ident)[0])['P10'], 'FAIL')
        with patch.object(github.Client, 'blob_bytes', return_value=b'\xff'):
            self.assertEqual(results(rb.run(pull=ident)[0])['P10'], 'FAIL')
        with patch.object(rb.board, 'pull_markdowns', return_value=[]):
            self.assertEqual(results(rb.run(pull=ident)[0])['P10'], 'FAIL')
        self.fake.put_file(REPO, path, b'# Different answer', 'Owner')
        report, _, code = rb.run(pull=ident)
        self.assertEqual((code, results(report)['P10']), (1, 'FAIL'))

    def test_rulesets_imported_under_an_earlier_name_still_count(self):
        from desmou import legacy
        kit = self.set_up(rulesets=False)
        for file, tail in (('rulesets/desmou-default-branch.json', ': default branch'), ('rulesets/desmou-submission-branches.json', ': submission branches')):
            ruleset = json.loads(kit[file])
            ruleset['name'] = legacy.PREV_TITLE + tail  # imported by the owner before the rename
            self.fake.import_ruleset(REPO, ruleset)
        report, _, code = rb.run(repo=REPO)
        got = results(report)
        self.assertEqual((got['S1'], got['S2']), ('PASS', 'PASS'))

    def test_rules_not_enforced(self):
        kit = self.set_up(rulesets=False)
        disabled = json.loads(kit['rulesets/desmou-default-branch.json'])
        disabled['enforcement'] = 'disabled'
        self.fake.import_ruleset(REPO, disabled)
        self.repo.required, self.repo.code_owners = 0, set()  # GitHub would merge anything
        pull = self.submit('Owner')
        report, _, code = rb.run(pull=(REPO, pull['number']))
        got = results(report)
        self.assertEqual(code, 1)
        self.assertEqual((got['S1'], got['S2'], got['B1'], got['B2'], got['P8']), ('FAIL', 'FAIL', 'FAIL', 'FAIL', 'FAIL'))
        s1 = next(r for r in report.rows if r['check'] == 'S1')['observed']
        self.assertIn("enforcement 'disabled' (must be active)", s1)

    def test_rule_parameters_changed(self):
        kit = self.set_up(rulesets=False)
        main = json.loads(kit['rulesets/desmou-default-branch.json'])
        main['rules'][2]['parameters']['required_approving_review_count'] = 1
        main['rules'][2]['parameters']['automatic_copilot_code_review_enabled'] = False  # added by GitHub: ignored
        self.fake.import_ruleset(REPO, main)
        self.fake.import_ruleset(REPO, json.loads(kit['rulesets/desmou-submission-branches.json']))
        report, _, code = rb.run(repo=REPO)
        got = results(report)
        self.assertEqual((code, got['S1'], got['S2'], got['B1']), (1, 'FAIL', 'PASS', 'FAIL'))
        s1 = next(r for r in report.rows if r['check'] == 'S1')['observed']
        self.assertEqual(s1, ['pull_request.required_approving_review_count = 1, kit 3'])
        self.assertNotIn('P0', got)

    def test_files_wrong_or_missing(self):
        self.set_up(files={'.github/CODEOWNERS': '* @RevA\n'})
        self.fake.put_file(REPO, 'rulesets/desmou-default-branch.json', b'{}', 'Owner')
        got = results(rb.run(repo=REPO)[0])
        self.assertEqual((got['F1'], got['F2'], got['F4']), ('PASS', 'FAIL', 'WARN'))
        self.tearDown()
        self.setUp()
        self.set_up(skip=('.desmou/roles.json',))
        pull = self.submit('Owner')
        report, _, code = rb.run(pull=(REPO, pull['number']))
        got = results(report)
        self.assertEqual((code, got['F1'], got['F2'], got['P4']), (1, 'FAIL', 'UNKNOWN', 'FAIL'))

    def test_pull_request_not_from_desmou(self):
        self.set_up()
        pull = self.submit('Owner', branch='feature', path='.github/CODEOWNERS', data=b'* @Owner\n')
        report, _, code = rb.run(pull=(REPO, pull['number']))
        got = results(report)
        self.assertEqual((code, got['P1'], got['P2'], got['P3'], got['P4']), (1, 'FAIL', 'PASS', 'PASS', 'FAIL'))
        report, _, code = rb.run(pull=(REPO, 99))
        self.assertEqual((code, results(report)['P0']), (2, 'FAIL'))

    def test_pull_request_from_a_fork_of_the_sandbox(self):
        # D387: a person without a role submits through their own fork; the read-back accepts a head in a fork of the sandbox only.
        self.set_up()
        fork = self.fake.fork(REPO, 'Newbie')
        self.fake.install_app(fork.full_name)
        package = {'files': [{'path': FOLDER + 'lysi.pdf', 'data': PDF, 'blob': keys.git_blob_sha(PDF)}], 'title': 'Λύση', 'body': 'synthetic'}
        result = github.submit(github.Client(self.fake.token_for('Newbie')), REPO, package, 'submissions/0123456789ab', 'Submission')
        self.assertEqual(result['fork'], 'Newbie/desmou-solutions-sandbox')
        report, calls, code = rb.run(pull=(REPO, result['pull']['number']))
        got = results(report)
        self.assertEqual((code, got['P1'], got['P2'], got['P3'], got['P4']), (0, 'PASS', 'PASS', 'PASS', 'PASS'), rb.as_text(report))
        self.assertEqual(next(r for r in report.rows if r['check'] == 'P2')['observed'], 'Newbie/desmou-solutions-sandbox')
        self.assertTrue(calls and all(c['method'] == 'GET' for c in calls))
        fork.parent = 'Someone/Else'  # a head in a repository that is not a fork of the sandbox is not a submission of DesMou
        report, _, code = rb.run(pull=(REPO, result['pull']['number']))
        self.assertEqual((code, results(report)['P2']), (1, 'FAIL'))

    def test_read_only_and_addresses(self):
        http = rb.LoggingHttp()
        for method in ('POST', 'PUT', 'PATCH', 'DELETE'):
            with self.assertRaises(github.GitHubError):
                http.request(method, self.fake.base + '/repos/' + REPO)
        with self.assertRaises(github.GitHubError):
            http.request('GET', self.fake.base + '/user', token='ghu_x')
        self.assertEqual(http.calls, [])
        self.assertEqual(rb.parse_pull('https://github.com/%s/pull/12' % REPO), (REPO, 12))
        self.assertEqual(rb.parse_pull('https://github.com/%s/pull/12/files#diff' % REPO), (REPO, 12))
        for bad in ('http://github.com/%s/pull/1' % REPO, 'https://github.example/%s/pull/1' % REPO, 'https://github.com/%s/pull/' % REPO,
                    'https://github.com/%s/issues/1' % REPO, 'https://github.com/a/b/pull/1x', None):
            with self.assertRaises(ValueError):
                rb.parse_pull(bad)
        with self.assertRaises(ValueError):
            rb.run(repo='../etc')


if __name__ == '__main__':
    unittest.main()
