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
"""
import base64
import json
import os
import re
import ssl
import urllib.error
import urllib.parse
import urllib.request

from desmou import legacy
from desmou.workflow import model
from desmou.workflow.key import git_blob_sha

API = 'https://api.github.com'
WEB = 'https://github.com'
API_VERSION = '2022-11-28'
MAX_RESPONSE = 16 * 1024 * 1024  # a 10 MiB PDF blob as base64 JSON
TIMEOUT = 25
PAGE = 100
MAX_PAGES = 30
TEST_BASE = re.compile(r'http://127\.0\.0\.1:[0-9]{2,5}')
REPO = re.compile(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,38})/[A-Za-z0-9._-]{1,100}')
BRANCH = re.compile(r'submissions/[0-9a-f]{12}')


class GitHubError(Exception):
    """A refused or failed call: `status` (HTTP or 0), `reason` a short, safe text."""

    def __init__(self, status, reason):
        super().__init__('%s %s' % (status, reason))
        self.status, self.reason = status, reason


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
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with self.opener.open(req, timeout=TIMEOUT) as r:
                raw = r.read(MAX_RESPONSE + 1)
                status = r.status
        except urllib.error.HTTPError as e:
            raw, status = e.read(65536), e.code
        except (urllib.error.URLError, OSError, ValueError) as e:
            raise GitHubError(0, 'network: %s' % type(e).__name__)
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

    def _pages(self, path):
        out = []
        sep = '&' if '?' in path else '?'
        for page in range(1, MAX_PAGES + 1):
            items = self._call('GET', '%s%sper_page=%d&page=%d' % (path, sep, PAGE, page))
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

    def ref(self, repo, branch):
        status, value = self.http.request('GET', bases()[0] + self._repo(repo) + '/git/ref/heads/' + urllib.parse.quote(branch, safe='/'),
                                          token=self.token)
        if status == 404:
            return None
        if status != 200:
            raise GitHubError(status, _message(value))
        return value['object']['sha']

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

    def create_pull(self, repo, title, head, base, body):
        return normalize_pull(self._call('POST', self._repo(repo) + '/pulls', {'title': title, 'head': head, 'base': base, 'body': body,
                                                                               'maintainer_can_modify': True}, ok=(201,)))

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


def submit(client, repo, package, branch, message, previous=()):
    """Send `package` (desmou.workflow.package.build) as one commit on `branch` and one pull
    request; `previous`: paths of the earlier version of this submission that are no longer in
    the package (removed in the new commit). Returns {pull, commit, created, unchanged}."""
    if not BRANCH.fullmatch(branch):
        raise GitHubError(0, 'invalid branch')
    info = client.repo(repo)
    if not (info.get('permissions') or {}).get('push'):
        raise GitHubError(403, 'no write access to the repository (accept the invitation first)')
    base = info['default_branch']
    login = client.user()['login']
    existing = client.ref(repo, branch)
    if existing:
        parent = existing
    else:
        parent = client.ref(repo, base)
        if parent is None:
            raise GitHubError(404, 'the default branch has no commit')
    parent_tree = client.commit(repo, parent)['tree']
    entries = []
    for f in package['files']:
        sha = client.blob(repo, f['data'])
        if sha != f['blob']:
            raise GitHubError(0, 'GitHub stored different bytes for %s' % f['path'])
        entries.append({'path': f['path'], 'mode': '100644', 'type': 'blob', 'sha': sha})
    paths = {f['path'] for f in package['files']}
    entries.extend({'path': p, 'mode': '100644', 'type': 'blob', 'sha': None} for p in sorted(set(previous) - paths))
    tree = client.tree(repo, parent_tree, entries)
    unchanged = tree == parent_tree and existing is not None
    commit = parent if unchanged else client.create_commit(repo, message, tree, [parent])
    if not unchanged:
        if existing:
            client.update_ref(repo, branch, commit)
        else:
            client.create_ref(repo, branch, commit)
    owner = repo.split('/')[0]
    pulls = [p for p in client.find_pull(repo, owner, branch) if p['head_ref'] == branch]
    open_ = [p for p in pulls if p['state'] == 'open']
    if open_:
        return {'pull': open_[0], 'commit': commit, 'created': False, 'unchanged': unchanged, 'login': login}
    if any(p['merged'] for p in pulls):
        raise GitHubError(409, 'this submission was already published; prepare a new one')
    pull = client.create_pull(repo, package['title'], branch, base, package['body'])
    return {'pull': pull, 'commit': commit, 'created': True, 'unchanged': unchanged, 'login': login}
