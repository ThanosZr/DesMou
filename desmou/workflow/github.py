"""GitHub REST adapter of the workflow (T009, USER D135). Runs only in the Python backend.

Only GitHub's own hosts are called (https://api.github.com for the API, https://github.com for
the device code sign-in), with a timeout, a bounded response and no redirect to anywhere else;
the page never sees a token and keeps ``connect-src 'self'``. The tests (and nothing else) may
point both at a fake GitHub on a loopback address with ``DESMOU_GITHUB_TEST_BASE`` — results
against it are mock results, never evidence of a real integration.

A submission is one commit made through the Git Database API (blobs, a tree, a commit, a branch
``submissions/<id>``), then one pull request into the default branch, so no git executable is
needed. It is idempotent: the same package on the same branch makes no second commit and no
second pull request, and every blob id GitHub returns is checked against the one computed locally.

Two routes (D387, slice G1). With push access (a role) the branch is made in the sandbox itself. Without
it, the person's own fork of the sandbox is used: the person presses GitHub's Fork button and installs the
App on the fork (steps only they can do: ``Waiting`` says which), the fork's default branch is brought up
to date (``merge-upstream``), the same commit is written on ``submissions/<id>`` in the fork, and the pull
request is opened on the sandbox from ``<login>:submissions/<id>``. Which repositories the App reaches is
read from ``/user/installations`` (an App user token only). Against ``tools/fake_github.py`` this is MOCK:
what GitHub does with an App's user token for a pull request from a fork is settled only by the real run.
"""
import base64
import hashlib
import json
import os
import re
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from desmou import legacy
from desmou.workflow import model
from desmou.workflow.key import git_blob_sha

API = 'https://api.github.com'
WEB = 'https://github.com'
API_VERSION = '2022-11-28'
MAX_RESPONSE = 16 * 1024 * 1024  # a 10 MiB PDF blob as base64 JSON (desmou.workflow.package.MAX_FILE, D404)
TIMEOUT = 25
PAGE = 100
MAX_PAGES = 30
TEST_BASE = re.compile(r'http://127\.0\.0\.1:[0-9]{2,5}')
REPO = re.compile(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]{1,100}')
BRANCH = re.compile(r'submissions/[0-9a-f]{12}')


class Waiting(Exception):
    """Not a failure: a step only the person can do (`step` 'fork' or 'install', `fork` the repository named
    when there is one) before the submission can go on; the page shows it, and sending again continues."""

    def __init__(self, step, reason, fork=None):
        super().__init__('%s %s' % (step, reason))
        self.step, self.reason, self.fork = step, reason, fork


class GitHubError(Exception):
    """A refused or failed call: `status` (HTTP or 0), `reason` a short, safe text."""

    def __init__(self, status, reason):
        super().__init__('%s %s' % (status, reason))
        self.status, self.reason = status, reason


# D404 (the review D403 (b)): GitHub's own count of what is left. Every answer of the API carries
# X-RateLimit-Limit / -Remaining / -Reset; without a sign-in the limit is per network address (60 an
# hour, documented), with one it is the account's. The last values seen are kept per kind ('anon', or
# the account's token by its hash), so the page can say how many readings are left and, once GitHub says
# none, DesMou stops asking until the reset instead of being refused again (GitHub's advice).
RATE_LIMITED = 'GitHub rate limit reached (resets at %d)'
_rate = {}
_rate_lock = threading.Lock()


def _rate_kind(token):
    """One count per API address and per kind: without a sign-in, or one account's token (by its hash)."""
    who = 'user:' + hashlib.sha256(token.encode('utf-8')).hexdigest()[:16] if token else 'anon'
    return bases()[0] + '|' + who


def rate(token=None):
    """The last {limit, remaining, reset} GitHub sent for this kind of call (None before any answer)."""
    with _rate_lock:
        value = _rate.get(_rate_kind(token))
        return dict(value) if value else None


def rate_forget():
    """Tests, and a sign-out: forget what was seen."""
    with _rate_lock:
        _rate.clear()


def _header_int(headers, name, high):
    value = headers.get(name) if headers is not None else None
    if type(value) is not str or not value.isascii() or not value.isdecimal() or len(value) > 12:
        return None
    value = int(value)
    return value if value <= high else None


def _note_rate(kind, headers, status):
    """Keep GitHub's count; return the reset time (epoch seconds) when this answer is a rate-limit refusal."""
    limit = _header_int(headers, 'X-RateLimit-Limit', 10 ** 6)
    remaining = _header_int(headers, 'X-RateLimit-Remaining', 10 ** 6)
    reset = _header_int(headers, 'X-RateLimit-Reset', 2 ** 40)
    retry = _header_int(headers, 'Retry-After', 86400)
    if limit is not None and remaining is not None and reset is not None and remaining <= limit:
        with _rate_lock:
            _rate[kind] = {'limit': limit, 'remaining': remaining, 'reset': reset}
    if status not in (403, 429):
        return None
    if retry is not None:  # a secondary limit says how long to wait
        return int(time.time()) + retry
    if remaining == 0 and reset is not None:
        return reset
    return None


def bases():
    """(api, web) base addresses; a loopback fake only through DESMOU_GITHUB_TEST_BASE."""
    test = os.environ.get('DESMOU_GITHUB_TEST_BASE', '')
    if test:
        if not TEST_BASE.fullmatch(test):
            raise GitHubError(0, 'invalid test base')
        return test, test
    return API, WEB


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # a redirect is an error here (GitHub's API answers 301 only for renamed repositories)


class Http:
    """Minimal HTTPS client: JSON in and out, bounded, no redirects, no cookies."""

    def __init__(self):
        handlers = [_NoRedirect()]
        if not os.environ.get('DESMOU_GITHUB_TEST_BASE'):
            handlers.append(urllib.request.HTTPSHandler(context=ssl.create_default_context()))
        self.opener = urllib.request.build_opener(*handlers)

    def request(self, method, url, body=None, token=None, accept='application/vnd.github+json', form=False):
        api, web = bases()
        if not (url.startswith(api + '/') or url.startswith(web + '/')):
            raise GitHubError(0, 'host not allowed')
        headers = {'Accept': accept, 'User-Agent': 'DesMou', 'X-GitHub-Api-Version': API_VERSION}
        data = None
        if body is not None:
            if form:
                data = urllib.parse.urlencode(body).encode('ascii')
                headers['Content-Type'] = 'application/x-www-form-urlencoded'
            else:
                data = json.dumps(body).encode('utf-8')
                headers['Content-Type'] = 'application/json'
        if token:
            headers['Authorization'] = 'Bearer ' + token
        counted = url.startswith(api + '/')  # the API's own count (the device sign-in on github.com has none)
        kind = _rate_kind(token)
        if counted:
            seen = rate(token)
            if seen and seen['remaining'] == 0 and seen['reset'] > time.time():
                raise GitHubError(429, RATE_LIMITED % seen['reset'])  # GitHub said none is left: not asked again before the reset
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with self.opener.open(req, timeout=TIMEOUT) as r:
                raw = r.read(MAX_RESPONSE + 1)
                status, answer = r.status, r.headers
        except urllib.error.HTTPError as e:
            raw, status, answer = e.read(65536), e.code, e.headers
        except (urllib.error.URLError, OSError, ValueError) as e:
            raise GitHubError(0, 'network: %s' % type(e).__name__)
        if counted:
            until = _note_rate(kind, answer, status)
            if until is not None:
                raise GitHubError(429, RATE_LIMITED % until)
        if len(raw) > MAX_RESPONSE:
            raise GitHubError(status, 'response too large')
        try:
            value = json.loads(raw.decode('utf-8')) if raw else None
        except (UnicodeDecodeError, json.JSONDecodeError):
            value = None
        return status, value


def _message(value):
    if type(value) is dict and type(value.get('message')) is str:
        return value['message'][:200]
    return 'error'


def normalize_pull(p):
    """The fields DesMou uses of a GitHub pull request object."""
    return {'number': p['number'], 'state': p['state'], 'merged': bool(p.get('merged') or p.get('merged_at')),
            'draft': bool(p.get('draft')), 'author': p['user']['login'], 'head': p['head']['sha'], 'head_ref': p['head']['ref'],
            'head_repo': (p['head'].get('repo') or {}).get('full_name'), 'base': p['base']['ref'], 'base_sha': p['base']['sha'],
            'merge_commit': p.get('merge_commit_sha') if (p.get('merged') or p.get('merged_at')) else None,
            'url': p.get('html_url'), 'title': p.get('title') or '', 'updated_at': p.get('updated_at')}


class Client:
    """The GitHub calls of the workflow, with one person's token (or none for public reads)."""

    def __init__(self, token=None, http=None):
        self.token, self.http = token, http or Http()

    def _call(self, method, path, body=None, ok=(200,)):
        api, _ = bases()
        status, value = self.http.request(method, api + path, body=body, token=self.token)
        if status not in ok:
            raise GitHubError(status, _message(value))
        return value

    def _pages(self, path, key=None):
        out = []
        sep = '&' if '?' in path else '?'
        for page in range(1, MAX_PAGES + 1):
            items = self._call('GET', '%s%sper_page=%d&page=%d' % (path, sep, PAGE, page))
            if key is not None:
                items = items.get(key) if type(items) is dict else None
            if type(items) is not list:
                raise GitHubError(0, 'unexpected answer')
            out.extend(items)
            if len(items) < PAGE:
                return out
        raise GitHubError(0, 'too many pages')

    @staticmethod
    def _repo(repo):
        if type(repo) is not str or not REPO.fullmatch(repo):
            raise GitHubError(0, 'invalid repository')
        return '/repos/' + repo

    def user(self):
        return self._call('GET', '/user')

    def repo(self, repo):
        return self._call('GET', self._repo(repo))

    def repo_or_none(self, repo):
        """The repository, or None when GitHub says it does not exist (or cannot be seen)."""
        status, value = self.http.request('GET', bases()[0] + self._repo(repo), token=self.token)
        if status == 404:
            return None
        if status != 200 or type(value) is not dict:
            raise GitHubError(status, _message(value))
        return value

    def forks(self, repo):
        """[{full_name, owner}] of the forks of `repo` (newest first, as GitHub lists them)."""
        return [{'full_name': f['full_name'], 'owner': f['owner']['login']} for f in self._pages(self._repo(repo) + '/forks')]

    def app_repos(self):
        """The repositories (lower-case full names) that the person and the GitHub App both reach: the App is
        installed there and the person has access of their own. Only an App's user token may ask
        (GitHubError 403 for anything else)."""
        out = set()
        for installation in self._pages('/user/installations', 'installations'):
            if type(installation.get('id')) is not int:
                raise GitHubError(0, 'unexpected answer')
            for r in self._pages('/user/installations/%d/repositories' % installation['id'], 'repositories'):
                out.add(r['full_name'].lower())
        return out

    def merge_upstream(self, repo, branch):
        """Bring `branch` of a fork up to date with its upstream (the App needs Contents: write on the fork)."""
        return self._call('POST', self._repo(repo) + '/merge-upstream', {'branch': branch})

    def ref(self, repo, branch):
        status, value = self.http.request('GET', bases()[0] + self._repo(repo) + '/git/ref/heads/' + urllib.parse.quote(branch, safe='/'),
                                          token=self.token)
        if status == 404:
            return None
        if status != 200:
            raise GitHubError(status, _message(value))
        return value['object']['sha']

    def listing(self, repo, ref):
        """Every file of the tree of branch `ref`: {sha, truncated, entries: [{path, sha, size}]} (files only)."""
        value = self._call('GET', self._repo(repo) + '/git/trees/' + urllib.parse.quote(ref, safe='') + '?recursive=1')
        if type(value) is not dict or type(value.get('tree')) is not list or not model.SHA1.fullmatch(str(value.get('sha'))):
            raise GitHubError(0, 'unexpected answer')
        entries = [{'path': e['path'], 'sha': e['sha'], 'size': e.get('size', 0)} for e in value['tree']
                   if type(e) is dict and e.get('type') == 'blob' and type(e.get('path')) is str and type(e.get('sha')) is str]
        return {'sha': value['sha'], 'truncated': value.get('truncated') is True, 'entries': entries}

    def commit(self, repo, sha):
        value = self._call('GET', self._repo(repo) + '/git/commits/' + sha)
        return {'sha': value['sha'], 'tree': value['tree']['sha']}

    def blob(self, repo, data):
        return self._call('POST', self._repo(repo) + '/git/blobs', {'content': base64.b64encode(data).decode('ascii'), 'encoding': 'base64'},
                          ok=(201,))['sha']

    def blob_bytes(self, repo, sha, limit=32 * 1024 * 1024):
        """The bytes of a blob, checked against its id."""
        if not model.SHA1.fullmatch(sha):
            raise GitHubError(0, 'invalid blob')
        value = self._call('GET', self._repo(repo) + '/git/blobs/' + sha)
        if type(value) is not dict or value.get('encoding') != 'base64' or int(value.get('size', 0)) > limit:
            raise GitHubError(0, 'unexpected blob')
        data = base64.b64decode(value['content'])
        if len(data) > limit:
            raise GitHubError(0, 'unexpected blob')
        if git_blob_sha(data) != sha:
            raise GitHubError(0, 'blob does not match its id')
        return data

    def tree(self, repo, base_tree, entries):
        return self._call('POST', self._repo(repo) + '/git/trees', {'base_tree': base_tree, 'tree': entries}, ok=(201,))['sha']

    def create_commit(self, repo, message, tree, parents):
        return self._call('POST', self._repo(repo) + '/git/commits', {'message': message, 'tree': tree, 'parents': parents}, ok=(201,))['sha']

    def create_ref(self, repo, branch, sha):
        return self._call('POST', self._repo(repo) + '/git/refs', {'ref': 'refs/heads/' + branch, 'sha': sha}, ok=(201,))

    def update_ref(self, repo, branch, sha):
        return self._call('PATCH', self._repo(repo) + '/git/refs/heads/' + branch, {'sha': sha, 'force': False})

    def find_pull(self, repo, owner, branch):
        items = self._call('GET', self._repo(repo) + '/pulls?state=all&head=' + urllib.parse.quote('%s:%s' % (owner, branch), safe=''))
        return [normalize_pull(p) for p in items or []]

    def create_pull(self, repo, title, head, base, body, maintainer_can_modify=True):
        return normalize_pull(self._call('POST', self._repo(repo) + '/pulls', {'title': title, 'head': head, 'base': base, 'body': body,
                                                                               'maintainer_can_modify': maintainer_can_modify}, ok=(201,)))

    def pull(self, repo, number):
        return normalize_pull(self._call('GET', '%s/pulls/%d' % (self._repo(repo), number)))

    def pulls(self, repo, state='open'):
        return [normalize_pull(p) for p in self._pages('%s/pulls?state=%s' % (self._repo(repo), state))]

    def reviews(self, repo, number):
        return [{'id': r['id'], 'user': (r.get('user') or {}).get('login') or 'ghost', 'state': r['state'], 'commit_id': r.get('commit_id'),
                 'submitted_at': r.get('submitted_at'), 'body': (r.get('body') or '')[:2000]}
                for r in self._pages('%s/pulls/%d/reviews' % (self._repo(repo), number))]

    def files(self, repo, number):
        return [{'path': f['filename'], 'blob': None if f['status'] == 'removed' else f['sha'], 'status': f['status']}
                for f in self._pages('%s/pulls/%d/files' % (self._repo(repo), number))]

    def roles(self, repo, ref):
        """The roles file at `ref` (a commit or branch); ValueError if missing or invalid."""
        found = []
        for path in ('.desmou/roles.json', legacy.PREV_ROLES_PATH, legacy.ROLES_PATH):
            status, value = self.http.request('GET', '%s%s/contents/%s?ref=%s' % (bases()[0], self._repo(repo), path, urllib.parse.quote(ref, safe='')),
                                              token=self.token)
            if status == 404:
                continue
            if status != 200 or type(value) is not dict or value.get('encoding') != 'base64' or not isinstance(value.get('content'), str):
                raise GitHubError(status, _message(value))
            found.append(value)
        # A sandbox made before D378 or D330 has its roles under an earlier name, protected by its own
        # code-owner line: one file is read, and two are refused (D330), so a pull request that adds
        # another name can never stand in for the maintainer's file.
        if not found:
            raise ValueError('the repository has no .desmou/roles.json')
        if len(found) > 1:
            raise ValueError('the repository has two roles files')
        raw = base64.b64decode(found[0]['content'])
        if len(raw) > 65536:
            raise ValueError('roles file too large')
        return model.validate_roles(json.loads(raw.decode('utf-8')))

    def review(self, repo, number, event, body, commit_id):
        if event not in ('APPROVE', 'REQUEST_CHANGES', 'COMMENT') or not model.SHA1.fullmatch(commit_id):
            raise GitHubError(0, 'invalid review')
        return self._call('POST', '%s/pulls/%d/reviews' % (self._repo(repo), number), {'event': event, 'body': body, 'commit_id': commit_id})

    def merge(self, repo, number, sha, method='merge'):
        """Merge only if the head is still `sha` (GitHub refuses otherwise: 409)."""
        return self._call('PUT', '%s/pulls/%d/merge' % (self._repo(repo), number), {'sha': sha, 'merge_method': method})


def find_fork(client, repo, login):
    """The person's own fork of `repo`, as GitHub describes it, or None: the repository of the same name
    under their account if it is a fork of `repo`, else any fork of `repo` of theirs (a renamed fork)."""
    same = '%s/%s' % (login, repo.split('/')[1])
    if REPO.fullmatch(same):
        value = client.repo_or_none(same)
        if value and value.get('fork') and ((value.get('parent') or {}).get('full_name') or '').lower() == repo.lower():
            return value
    for f in client.forks(repo):
        if f['owner'].lower() == login.lower() and REPO.fullmatch(f['full_name']):
            value = client.repo_or_none(f['full_name'])
            if value:
                return value
    return None


def route(client, repo, fork_ok=True, info=None, login=None, fork=None):
    """How this person submits to `repo`; reads only, nothing is written.

    {'route': 'direct'}: push access (a role), the branch is made in the sandbox itself.
    {'route': 'fork', 'step': None, 'fork': 'login/name'}: the person's fork is ready.
    {'route': 'fork', 'step': 'fork'}: the person has no fork of the sandbox yet.
    {'route': 'fork', 'step': 'install', 'fork': ...}: the GitHub App does not reach the fork yet.
    `fork_ok` is false for a sign-in that is not the App's (a fine-grained token cannot do the fork route: the
    old refusal); `fork`: the fork where this submission already lives (always that one, never the sandbox)."""
    info = info or client.repo(repo)
    login = login or client.user()['login']
    base = {'login': login, 'default_branch': info['default_branch']}
    if fork is None and (info.get('permissions') or {}).get('push'):
        return {**base, 'route': 'direct', 'step': None, 'fork': None}
    if not fork_ok:
        raise GitHubError(403, 'no write access to the repository (accept the invitation first)')
    if fork is not None:
        if fork.split('/')[0].lower() != login.lower():
            raise GitHubError(409, 'this submission lives in a fork of another account')
        mine = client.repo_or_none(fork)
    else:
        mine = find_fork(client, repo, login)
    if mine is None:
        return {**base, 'route': 'fork', 'step': 'fork', 'fork': None}
    full = mine['full_name']
    try:
        reach = client.app_repos()
    except GitHubError as e:
        if e.status == 403:
            raise GitHubError(403, 'the fork route needs the sign-in with the GitHub App (device code), not a token')
        raise
    if full.lower() not in reach:
        return {**base, 'route': 'fork', 'step': 'install', 'fork': full}
    if not (mine.get('permissions') or {}).get('push'):
        raise GitHubError(403, 'you cannot write to your fork')
    return {**base, 'route': 'fork', 'step': None, 'fork': full}


def submit(client, repo, package, branch, message, previous=(), fork_ok=True, fork=None):
    """Send `package` (desmou.workflow.package.build) as one commit on `branch` and one pull
    request; `previous`: paths of the earlier version of this submission that are no longer in
    the package (removed in the new commit). Returns {pull, commit, created, unchanged, login, fork}
    (`fork`: the person's fork when the submission went through it, else None); raises Waiting when
    the person has still to make their fork or install the App on it. `fork`: the fork where this
    submission already lives (an update goes where the first version went)."""
    if not BRANCH.fullmatch(branch):
        raise GitHubError(0, 'invalid branch')
    info = client.repo(repo)
    login = client.user()['login']
    base = info['default_branch']
    state = route(client, repo, fork_ok, info, login, fork)
    if state['step'] == 'fork':
        raise Waiting('fork', 'make your own fork of %s on GitHub, then send again' % repo)
    if state['step'] == 'install':
        raise Waiting('install', 'install the GitHub App on your fork %s, then send again' % state['fork'], state['fork'])
    target = repo if state['route'] == 'direct' else state['fork']
    if target != repo:
        try:
            client.merge_upstream(target, base)
        except GitHubError as e:
            if e.status == 409:
                raise GitHubError(409, "your fork's %s has changes of its own that conflict with the sandbox's: make a new fork" % base)
            if e.status in (401, 403):
                raise
            raise GitHubError(409 if e.status == 422 else e.status, 'GitHub could not bring your fork up to date (%s)' % e.reason)
    existing = client.ref(target, branch)
    if existing:
        parent = existing
    else:
        parent = client.ref(target, base)
        if parent is None:
            raise GitHubError(404, 'the default branch has no commit')
        if target != repo and parent != client.ref(repo, base):
            raise GitHubError(409, "your fork's %s differs from the sandbox's (it has changes of its own, or the sandbox has just changed): "
                                   'send again, and if it repeats make a new fork' % base)
    parent_tree = client.commit(target, parent)['tree']
    entries = []
    for f in package['files']:
        sha = client.blob(target, f['data'])
        if sha != f['blob']:
            raise GitHubError(0, 'GitHub stored different bytes for %s' % f['path'])
        entries.append({'path': f['path'], 'mode': '100644', 'type': 'blob', 'sha': sha})
    paths = {f['path'] for f in package['files']}
    entries.extend({'path': p, 'mode': '100644', 'type': 'blob', 'sha': None} for p in sorted(set(previous) - paths))
    tree = client.tree(target, parent_tree, entries)
    unchanged = tree == parent_tree and existing is not None
    commit = parent if unchanged else client.create_commit(target, message, tree, [parent])
    if not unchanged:
        if existing:
            client.update_ref(target, branch, commit)
        else:
            client.create_ref(target, branch, commit)
    owner = target.split('/')[0]
    mine = {'login': login, 'fork': None if target == repo else target}
    pulls = [p for p in client.find_pull(repo, owner, branch) if p['head_ref'] == branch and (p['head_repo'] or target).lower() == target.lower()]
    open_ = [p for p in pulls if p['state'] == 'open']
    if open_:
        return {'pull': open_[0], 'commit': commit, 'created': False, 'unchanged': unchanged, **mine}
    if any(p['merged'] for p in pulls):
        raise GitHubError(409, 'this submission was already published; prepare a new one')
    try:
        pull = client.create_pull(repo, package['title'], branch if target == repo else '%s:%s' % (owner, branch), base, package['body'],
                                  maintainer_can_modify=target == repo)
    except GitHubError as e:
        if target != repo and e.status in (403, 404):
            raise GitHubError(403, 'GitHub did not let the App open the pull request on %s from your fork (the owner has to install the App on the sandbox '
                                   'and allow it on any account)' % repo)
        raise
    return {'pull': pull, 'commit': commit, 'created': True, 'unchanged': unchanged, **mine}
