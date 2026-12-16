"""Read back the owner's sandbox from GitHub's public records (T009/T010 gate, USER D135, D141).

Developer-only, read-only, never in CI. It answers, from what GitHub itself reports, whether the
sandbox is set up as ``DESMOU_SANDBOX_SETUP.md`` says (steps 4–5: the files and the two rulesets)
and what GitHub and DesMou make of one pull request (step 8 onwards):

    python -m tools.sandbox_readback --repo desmou-sandbox/desmou-solutions-sandbox
    python -m tools.sandbox_readback --pull https://github.com/desmou-sandbox/desmou-solutions-sandbox/pull/1
        [--key "DesMou MVK1-… · owner/repo#1 @ 1a2b3c4"] [--out report.json] [--raw calls.jsonl] [--json]

Only GET requests, without a token (public reads; 60 an hour per address, one run makes about
fifteen), through ``desmou.workflow.github.Http``: GitHub's hosts only, bounded answers, no
redirect. Nothing is written anywhere on GitHub, so it cannot show that GitHub *refuses* a merge,
only that GitHub reports it blocked (``mergeable_state``); a refused merge is the owner's
"Δημοσίευση" with approvals missing, or a write by the development session with the owner's
approval. ``--raw`` keeps every request and answer (public data, including the logins of the
people in the test: keep it out of the repository unless they agree). Exit 0 when no check
failed, 1 when one did, 2 when the repository or pull request could not be read.

Results: PASS / FAIL against the expected set-up, WARN for something to look at, INFO for what
was read, UNKNOWN when GitHub does not show it to an anonymous reader (e.g. a ruleset's bypass
list). Against ``tools.fake_github`` (``DESMOU_GITHUB_TEST_BASE``) the results are MOCK.
"""
import argparse
import base64
import json
import re
import sys
import time
import urllib.parse

from desmou import legacy
from desmou.workflow import board, github, key as keys, model, package, published, sandbox

PULL_URL = re.compile(r'https://github\.com/([A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]{1,100})/pull/([0-9]{1,9})(?:/(?:files|commits|checks))?/?(?:[#?].*)?')
MERGEABLE_OK = ('clean', 'unstable', 'has_hooks')
PROBE_OTHER = 'desmou-readback-probe'
PROBE_SUBMISSION = sandbox.BRANCH_PREFIX + '000000000000'


class LoggingHttp:
    """``github.Http`` that keeps every call (method, path, status, answer) and allows GET only."""

    def __init__(self, http=None):
        self.http, self.calls = http or github.Http(), []

    def request(self, method, url, body=None, token=None, **kw):
        if method != 'GET' or body is not None or token:
            raise github.GitHubError(0, 'read-only: %s refused' % method)
        status, value = self.http.request('GET', url)
        self.calls.append({'method': 'GET', 'url': url, 'status': status, 'body': value})
        return status, value


class Report:
    def __init__(self, mock):
        self.rows, self.mock = [], mock

    def add(self, check, result, title, observed=None, expected=None):
        self.rows.append({'check': check, 'result': result, 'title': title, 'observed': observed, 'expected': expected})

    def failed(self):
        return any(r['result'] == 'FAIL' for r in self.rows)

    def counts(self):
        out = {}
        for r in self.rows:
            out[r['result']] = out.get(r['result'], 0) + 1
        return out


def parse_pull(text):
    """(repo, number) from a pull request's address on github.com, or ValueError."""
    found = PULL_URL.fullmatch(text.strip()) if type(text) is str else None
    if not found:
        raise ValueError('not a pull request address on github.com')
    return found.group(1), int(found.group(2))


def _path(repo, tail=''):
    if not github.REPO.fullmatch(repo or ''):
        raise ValueError('invalid repository')
    return '/repos/' + repo + tail


class Reader:
    def __init__(self, http):
        self.http = http

    def get(self, path):
        return self.http.request('GET', github.bases()[0] + path)

    def text(self, repo, name, ref=None):
        """(status, text or None, kind) of a file on the default branch (or `ref`)."""
        tail = '/contents/' + urllib.parse.quote(name, safe='/')
        if ref:
            tail += '?ref=' + urllib.parse.quote(ref, safe='')
        status, value = self.get(_path(repo, tail))
        if status != 200:
            return status, None, None
        if type(value) is list:
            return status, None, 'dir'
        if type(value) is not dict or value.get('encoding') != 'base64' or type(value.get('content')) is not str:
            return status, None, 'other'
        try:
            return status, base64.b64decode(value['content']).decode('utf-8'), 'file'
        except (ValueError, UnicodeDecodeError):
            return status, None, 'binary'


def check_repo(reader, repo, report):
    status, info = reader.get(_path(repo))
    if status != 200 or type(info) is not dict:
        report.add('R1', 'FAIL', 'repository readable', 'HTTP %s' % status, 'HTTP 200')
        return None
    visibility = info.get('visibility') or ('private' if info.get('private') else 'public')
    report.add('R1', 'PASS' if visibility == 'public' else 'FAIL', 'repository public (anyone can read the pull requests)', visibility, 'public')
    owner = (info.get('owner') or {}).get('type')
    report.add('R2', 'PASS' if owner == 'Organization' else 'WARN', 'owner is an organization (D137: tokens of members, teams)', owner, 'Organization')
    report.add('R3', 'INFO', 'default branch', info.get('default_branch'))
    return info.get('default_branch') or 'main'


def check_independence(roles, report):
    """Check role capacity before a submission. This cannot establish permissions or approvals."""
    title = 'independent review panel possible from roles alone (step 4)'
    if roles is None:
        report.add('F5', 'UNKNOWN', title, 'no valid roles file')
        return
    capacity = sandbox.panel_capacity(roles)
    required = roles['required_reviews']
    possible, checked = capacity['possible'], capacity['checked']
    result = 'FAIL' if not possible else 'PASS' if possible == checked else 'WARN'
    scope = 'listed solvers' if roles['solvers'] else 'hypothetical author outside the panel'
    report.add('F5', result, title, {'scope': scope, 'checked': checked, 'possible': possible},
               'author, %d reviewers and one coordinator all distinct' % required)


def check_files(reader, repo, report):
    """Step 4: the files of `sandbox.kit` on the default branch. Returns the roles file or None."""
    roles = None
    status, text, found = None, None, 0
    for path in ('.desmou/roles.json', legacy.PREV_ROLES_PATH, legacy.ROLES_PATH):  # a sandbox made before keeps an earlier name
        code, body, _ = reader.text(repo, path)
        status = code if status is None else status
        if body is not None:
            found += 1
            text = body if text is None else text
    if found > 1:
        report.add('F1', 'FAIL', 'one roles file (D330)', 'two roles files', 'one')
        return None
    if text is None:
        report.add('F1', 'FAIL', '.desmou/roles.json on the default branch (step 4)', 'HTTP %s' % status, 'a valid roles file')
    else:
        try:
            roles = model.validate_roles(json.loads(text))
            report.add('F1', 'PASS', '.desmou/roles.json valid', {r: roles[r] for r in model.ROLES} | {'required_reviews': roles['required_reviews']})
        except (ValueError, json.JSONDecodeError) as e:
            report.add('F1', 'FAIL', '.desmou/roles.json valid', str(e)[:200], 'desmou-roles-v1')
    status, text, _ = reader.text(repo, '.github/CODEOWNERS')
    if text is None:
        report.add('F2', 'FAIL', '.github/CODEOWNERS (step 4)', 'HTTP %s' % status, 'present')
    elif roles is None:
        report.add('F2', 'UNKNOWN', '.github/CODEOWNERS matches the roles file', 'no valid roles file to compare with')
    elif len(roles['maintainers']) != 1:
        report.add('F2', 'WARN', '.github/CODEOWNERS matches the roles file', '%d maintainers in roles.json' % len(roles['maintainers']), '1 (the kit names one)')
    else:
        expected = sandbox.codeowners(roles, roles['maintainers'][0])
        same = text.replace('\r\n', '\n') == expected
        report.add('F2', 'PASS' if same else 'FAIL', '.github/CODEOWNERS as the kit made it from roles.json',
                   'same' if same else text[:600], None if same else expected)
    status, text, _ = reader.text(repo, '.github/pull_request_template.md')
    if text is None:
        report.add('F3', 'WARN', '.github/pull_request_template.md (step 4)', 'HTTP %s' % status, 'present')
    else:
        same = text.replace('\r\n', '\n') == sandbox.PR_TEMPLATE
        report.add('F3', 'PASS' if same else 'WARN', '.github/pull_request_template.md as in the kit', 'same' if same else 'different')
    status, _, kind = reader.text(repo, 'rulesets')
    report.add('F4', 'PASS' if status == 404 else 'WARN', 'the rulesets folder is not uploaded (it is imported, step 5)',
               'not in the repository' if status == 404 else '%s (HTTP %s)' % (kind, status), 'absent')
    return roles


def _sameset(a, b):
    if type(a) is list and type(b) is list:
        return sorted(map(json.dumps, a)) == sorted(map(json.dumps, b))
    return a == b


def _compare_rules(expected, observed):
    """Differences between the kit's rules and GitHub's: [text]. Parameters GitHub adds are ignored."""
    diff = []
    have = {r.get('type'): r for r in observed if type(r) is dict}
    for rule in expected:
        got = have.get(rule['type'])
        if got is None:
            diff.append('rule %s missing' % rule['type'])
            continue
        for k, v in (rule.get('parameters') or {}).items():
            gv = (got.get('parameters') or {}).get(k)
            if not _sameset(gv, v):
                diff.append('%s.%s = %r, kit %r' % (rule['type'], k, gv, v))
    extra = sorted(set(have) - {r['type'] for r in expected})
    if extra:
        diff.append('extra rules: ' + ', '.join(map(str, extra)))
    return diff


def check_rulesets(reader, repo, required, report):
    """Step 5: the two imported rulesets, compared with `sandbox.ruleset_main` / `ruleset_branches`."""
    status, items = reader.get(_path(repo, '/rulesets?includes_parents=true&per_page=100'))
    if status != 200 or type(items) is not list:
        report.add('S0', 'UNKNOWN', 'rulesets readable', 'HTTP %s' % status)
        return
    report.add('S0', 'INFO', 'rulesets', [{'name': r.get('name'), 'enforcement': r.get('enforcement'), 'source': r.get('source')} for r in items])
    for check, expected in (('S1', sandbox.ruleset_main(required)), ('S2', sandbox.ruleset_branches())):
        # a sandbox set up before the rename has its rulesets under the earlier names: the same rules, read the same
        names = {expected['name']} | {earlier + expected['name'][len('DesMou'):] for earlier in (legacy.PREV_TITLE, legacy.TITLE)}
        found = [r for r in items if r.get('name') in names]
        if not found:
            report.add(check, 'FAIL', 'ruleset "%s" imported (step 5)' % expected['name'], 'missing', 'present')
            continue
        if len(found) > 1:
            report.add(check, 'WARN', 'ruleset "%s" once' % expected['name'], '%d copies' % len(found), '1')
        status, detail = reader.get(_path(repo, '/rulesets/%d' % int(found[0]['id'])))
        if status != 200 or type(detail) is not dict:
            report.add(check, 'UNKNOWN', 'ruleset "%s" readable' % expected['name'], 'HTTP %s' % status)
            continue
        diff = []
        if detail.get('target') != expected['target']:
            diff.append('target %r' % detail.get('target'))
        if detail.get('enforcement') != 'active':
            diff.append('enforcement %r (must be active)' % detail.get('enforcement'))
        cond = (detail.get('conditions') or {}).get('ref_name') or {}
        want = expected['conditions']['ref_name']
        for part in ('include', 'exclude'):
            if sorted(cond.get(part) or []) != sorted(want[part]):
                diff.append('%s %r, kit %r' % (part, cond.get(part), want[part]))
        diff += _compare_rules(expected['rules'], detail.get('rules') or [])
        report.add(check, 'FAIL' if diff else 'PASS', 'ruleset "%s" as in the kit and active' % expected['name'], diff or 'same')
        if 'bypass_actors' not in detail:
            report.add(check + 'b', 'UNKNOWN', 'bypass list of "%s"' % expected['name'], 'not shown to an anonymous reader (owner: check it in Settings → Rules)',
                       expected['bypass_actors'])
        else:
            got = sorted((a.get('actor_id'), a.get('actor_type'), a.get('bypass_mode')) for a in detail['bypass_actors'])
            want = sorted((a['actor_id'], a['actor_type'], a['bypass_mode']) for a in expected['bypass_actors'])
            report.add(check + 'b', 'PASS' if got == want else 'FAIL', 'bypass list of "%s"' % expected['name'], got, want)


def _branch_rules(reader, repo, branch):
    status, items = reader.get(_path(repo, '/rules/branches/' + urllib.parse.quote(branch, safe='/')))
    return (items if status == 200 and type(items) is list else None), status


def check_branch_rules(reader, repo, default, required, report):
    """What GitHub says applies to the default branch, a submission branch and any other name."""
    items, status = _branch_rules(reader, repo, default)
    if items is None:
        report.add('B1', 'UNKNOWN', 'rules in force on %s' % default, 'HTTP %s' % status)
    else:
        types = sorted({r.get('type') for r in items})
        pr = next((r for r in items if r.get('type') == 'pull_request'), None)
        p = (pr or {}).get('parameters') or {}
        want = {'required_approving_review_count': required + 1, 'require_code_owner_review': True, 'dismiss_stale_reviews_on_push': True,
                'require_last_push_approval': True, 'required_review_thread_resolution': True}
        diff = ['rule %s not in force' % t for t in ('deletion', 'non_fast_forward', 'pull_request') if t not in types]
        diff += ['%s = %r, expected %r' % (k, p.get(k), v) for k, v in want.items() if pr is not None and p.get(k) != v]
        report.add('B1', 'FAIL' if diff else 'PASS', 'GitHub enforces on %s: pull request only, %d approvals, code owner, stale dismissed, last push, threads' % (
            default, required + 1), diff or types)
    other, s1 = _branch_rules(reader, repo, PROBE_OTHER)
    sub, s2 = _branch_rules(reader, repo, PROBE_SUBMISSION)
    if other is None or sub is None:
        report.add('B2', 'UNKNOWN', 'branch creation limited to %s…' % sandbox.BRANCH_PREFIX, 'HTTP %s / %s' % (s1, s2))
    else:
        ok = any(r.get('type') == 'creation' for r in other) and not any(r.get('type') == 'creation' for r in sub)
        report.add('B2', 'PASS' if ok else 'FAIL', 'creating a branch is restricted except %s… (admins bypass)' % sandbox.BRANCH_PREFIX,
                   {PROBE_OTHER: sorted({r.get('type') for r in other}), PROBE_SUBMISSION: sorted({r.get('type') for r in sub})})


def check_pull(reader, client, repo, number, default, report):
    status, raw = reader.get(_path(repo, '/pulls/%d' % number))
    if status != 200 or type(raw) is not dict:
        report.add('P0', 'FAIL', 'pull request #%d readable' % number, 'HTTP %s' % status)
        return None
    if raw.get('state') == 'open' and raw.get('mergeable') is None:
        time.sleep(3)  # GitHub computes the merge state on the first read
        status, again = reader.get(_path(repo, '/pulls/%d' % number))
        raw = again if status == 200 and type(again) is dict else raw
    pr = github.normalize_pull(raw)
    report.add('P0', 'INFO', 'pull request #%d' % number, {k: pr[k] for k in ('state', 'merged', 'draft', 'author', 'head', 'head_ref', 'base', 'url')})
    report.add('P1', 'PASS' if github.BRANCH.fullmatch(pr['head_ref']) else 'FAIL', 'branch made by DesMou (%s + 12 hex)' % sandbox.BRANCH_PREFIX, pr['head_ref'])
    same = (pr['head_repo'] or '').lower() == repo.lower()
    if same:
        report.add('P2', 'PASS', 'branch in the sandbox itself (a person with a role)', pr['head_repo'])
    else:
        # The fork route (D387): the branch may live in the submitter's own fork of the sandbox, and in no other repository.
        fork, parent = None, None
        if github.REPO.fullmatch(pr['head_repo'] or ''):
            fork_status, fork = reader.get(_path(pr['head_repo']))
            parent = ((fork or {}).get('parent') or {}).get('full_name') if type(fork) is dict and fork_status == 200 else None
        through = type(fork) is dict and fork.get('fork') is True and (parent or '').lower() == repo.lower()
        report.add('P2', 'PASS' if through else 'FAIL', 'branch in the sandbox itself, or in a fork of it (the fork route)', pr['head_repo'])
    report.add('P3', 'PASS' if pr['base'] == default else 'FAIL', 'into the default branch', pr['base'], default)
    try:
        roles = client.roles(repo, pr['base_sha'])
    except (ValueError, github.GitHubError) as e:
        report.add('P4', 'FAIL', 'roles file at the base of the pull request', str(e)[:200])
        return pr
    required = roles['required_reviews']
    reviews = client.reviews(repo, number)
    files = client.files(repo, number)
    # A force-updated head or moving base can otherwise combine reviews,
    # roles and submitted files that never belonged to the same revision.
    again = client.pull(repo, number)
    bound = ('head', 'base_sha', 'author', 'head_repo', 'head_ref', 'base', 'state', 'merged', 'draft', 'merge_commit')
    changed = [key for key in bound if pr[key] != again[key]]
    report.add('P5a', 'FAIL' if changed else 'PASS', 'same submission before and after the reviews and files',
               changed or pr['head'])
    if changed:
        return pr
    paths = [f['path'] for f in files]
    touched = [p for p in paths if p.startswith(('.github/', '.desmou/', legacy.PREV_HIDDEN + '/', legacy.HIDDEN + '/'))]
    report.add('P4', 'PASS' if not touched else 'FAIL', 'the submission changes no rule or role file', touched or '%d files' % len(paths))
    report.add('P5', 'INFO', 'files of the pull request', [{'path': f['path'], 'status': f['status'], 'blob': (f['blob'] or '-')[:12]} for f in files])
    state = model.evaluate(pr, reviews, roles)
    report.add('P6', 'INFO', 'reviews (GitHub\'s records, in order)', [{'user': r['user'], 'state': r['state'], 'commit': (r['commit_id'] or '')[:7]} for r in reviews])
    report.add('P7', 'INFO', 'DesMou\'s state from these records', {k: state[k] for k in ('state', 'reviewers', 'coordinator', 'missing', 'stale', 'blocking', 'objections', 'ignored')})
    # F5 covers capacity, possibly for a hypothetical author. Re-evaluate the
    # actual author here, independently of the raw GitHub approval count.
    capacity = sandbox.panel_capacity(dict(roles, solvers=[pr['author']]))
    panel = dict(head=pr['head'], possible=bool(capacity['possible']), required=required,
                 counted=len(state['reviewers']), coordinator=bool(state['coordinator']),
                 stale=len(state['stale']), blocking=len(state['blocking']))
    result = ('PASS' if state['ready'] else 'FAIL' if pr['merged'] else
              'WARN' if not panel['possible'] else 'INFO')
    report.add('P7a', result, 'independent approvals on this head, excluding the actual author', panel)
    at_head = {r['user'].lower() for r in model.latest_decisive(reviews).values()
               if r['state'] == 'APPROVED' and r['commit_id'] == pr['head'] and r['user'].lower() != pr['author'].lower()}
    merge_state = raw.get('mergeable_state')
    title = 'GitHub\'s merge state with %d approval(s) of the head by others (rules need %d)' % (len(at_head), required + 1)
    if pr['merged'] or pr['state'] != 'open':
        report.add('P8', 'INFO', title, 'merged' if pr['merged'] else 'closed')
    elif merge_state in (None, 'unknown'):
        report.add('P8', 'UNKNOWN', title, merge_state)
    elif len(at_head) < required + 1:
        report.add('P8', 'PASS' if merge_state == 'blocked' else ('FAIL' if merge_state in MERGEABLE_OK else 'WARN'), title, merge_state, 'blocked')
    else:
        # A mergeable but scientifically unapproved head is a failed gate.
        result = ('FAIL' if merge_state in MERGEABLE_OK and not state['ready'] else
                  'PASS' if (merge_state in MERGEABLE_OK) == state['ready'] else 'WARN')
        report.add('P8', result, title + '; DesMou ready: %s' % state['ready'], merge_state)
    try:
        value, _ = keys.issue(repo, pr, reviews, files, roles)
        report.add('P9', 'INFO', 'confirmation key DesMou would issue now', keys.line(value, repo, number, pr['head']))
    except ValueError as e:
        report.add('P9', 'INFO', 'confirmation key DesMou would issue now', 'none: %s' % e)
    if pr['merged']:
        submitted = {(f['path'], f['blob']) for f in files if f['path'].endswith('/main.md') and f.get('blob')}
        if submitted:
            check_course_row(client, repo, default, board.entry(repo, pr, reviews, files, roles), submitted, report)
    return pr


def check_course_row(client, repo, default, entry, submitted, report):
    """Would this merged PR alone substantiate the signed-out Markdown row today?"""
    title = 'signed-out default-branch Markdown matches the reviewed course submission'
    if {(m['path'], m['sha']) for m in entry['markdowns']} != submitted:
        report.add('P10', 'FAIL', title, 'not every submitted solution resolves to this exam')
        return
    if not entry['stamp'] or board.kept_entry(entry) is None:
        report.add('P10', 'FAIL', title, 'requires two independent reviewers and a coordinator stamp')
        return
    try:
        tree = client.listing(repo, default)
        if tree['truncated']:
            report.add('P10', 'FAIL', title, 'incomplete tree')
            return
        rows = board.build(published.parse(tree['entries']), [entry])
    except (ValueError, github.GitHubError) as error:
        report.add('P10', 'FAIL', title, str(error)[:200])
        return
    seen = set()
    for row in rows:
        for solution in row['solutions']:
            if solution['pull'] == entry['number'] and solution['stage'] == 'stamped' and solution['stamp']:
                seen.update((m['path'], m['sha']) for m in published.representations(solution)
                            if m.get('format') == 'markdown')
    # A matching tree alone does not establish that the signed-out reader
    # can fetch and open the Markdown on this revision.
    if submitted and seen == submitted:
        try:
            for _, blob in sorted(seen):
                package.markdown_text(client.blob_bytes(repo, blob, package.MAX_MARKDOWN))
        except (ValueError, github.GitHubError) as error:
            report.add('P10', 'FAIL', title, str(error)[:200])
            return
    report.add('P10', 'PASS' if submitted and seen == submitted else 'FAIL', title,
               {'tree': tree['sha'], 'matched': len(seen), 'reviewed': len(submitted), 'folder': entry['folder']})


def run(repo=None, pull=None, key_text=None, http=None):
    """The report of one read-back; `pull` an address or (repo, number)."""
    number = None
    if pull is not None:
        repo, number = parse_pull(pull) if type(pull) is str else pull
    if not repo or not github.REPO.fullmatch(repo):
        raise ValueError('give --repo owner/name or --pull <address>')
    http = LoggingHttp(http)
    reader, client = Reader(http), github.Client(token=None, http=http)
    report = Report(mock=bool(github.bases()[0] != github.API))
    report.repo, report.pull = repo, number
    default = check_repo(reader, repo, report)
    if default is None:
        return report, http.calls, 2
    roles = check_files(reader, repo, report)
    check_independence(roles, report)
    required = roles['required_reviews'] if roles else 2
    check_rulesets(reader, repo, required, report)
    check_branch_rules(reader, repo, default, required, report)
    code = 0
    if number is not None:
        try:
            if check_pull(reader, client, repo, number, default, report) is None:
                code = 2
        except github.GitHubError as e:
            report.add('P0', 'FAIL', 'pull request #%d read' % number, str(e)[:200])
            code = 2
    if key_text:
        try:
            v = keys.verify(key_text, client)
            report.add('K1', 'PASS' if v['valid'] else 'FAIL', 'confirmation key against GitHub', v.get('reason'), 'valid')
        except (ValueError, github.GitHubError) as e:
            report.add('K1', 'FAIL', 'confirmation key against GitHub', str(e)[:200], 'valid')
    report.add('Z1', 'INFO', 'not checked (read-only)', 'that GitHub refuses a merge or a direct push: needs a write (the owner, or the session with approval)')
    return report, http.calls, code or (1 if report.failed() else 0)


def as_json(report):
    return {'schema': 'desmou-sandbox-readback-v1', 'evidence': 'MOCK' if report.mock else 'REAL (read-only)', 'repo': report.repo,
            'pull': report.pull, 'counts': report.counts(), 'checks': report.rows}


def as_text(report):
    lines = ['DesMou sandbox read-back · %s%s · %s' % (report.repo, ' #%d' % report.pull if report.pull else '',
                                                    'MOCK (fake GitHub)' if report.mock else 'github.com, read-only')]
    for r in report.rows:
        obs = r['observed'] if isinstance(r['observed'], str) or r['observed'] is None else json.dumps(r['observed'], ensure_ascii=False)
        lines.append('[%-7s] %-4s %s%s' % (r['result'], r['check'], r['title'], (': ' + obs) if obs else ''))
        if r['expected'] is not None and r['result'] in ('FAIL', 'WARN', 'UNKNOWN'):
            exp = r['expected'] if isinstance(r['expected'], str) else json.dumps(r['expected'], ensure_ascii=False)
            lines.append('               expected: ' + exp)
    lines.append('counts: ' + ', '.join('%s %d' % kv for kv in sorted(report.counts().items())))
    return '\n'.join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--repo')
    ap.add_argument('--pull', help='address of a pull request on github.com')
    ap.add_argument('--key', help='a confirmation key line to check against GitHub')
    ap.add_argument('--out', help='write the report as JSON here')
    ap.add_argument('--raw', help='write every request and answer here (JSON lines; public data with logins)')
    ap.add_argument('--json', action='store_true', help='print the report as JSON')
    a = ap.parse_args(argv)
    try:
        report, calls, code = run(a.repo, a.pull, a.key)
    except (ValueError, github.GitHubError) as e:
        print('sandbox_readback: %s' % e, file=sys.stderr)
        return 2
    if a.out:
        with open(a.out, 'w', encoding='utf-8') as f:
            json.dump(as_json(report), f, ensure_ascii=False, indent=2)
    if a.raw:
        with open(a.raw, 'w', encoding='utf-8') as f:
            for c in calls:
                f.write(json.dumps(c, ensure_ascii=False) + '\n')
    print(json.dumps(as_json(report), ensure_ascii=False, indent=2) if a.json else as_text(report))
    return code


if __name__ == '__main__':
    sys.exit(main())
