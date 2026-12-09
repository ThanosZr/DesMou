"""A fake GitHub for DesMou's workflow tests (MOCK, T008/T009). Not GitHub, not evidence of a real
integration: it implements only the REST calls and device-code sign-in DesMou uses, in memory, on a
loopback address, so the workflow can be exercised end to end without a network or an account.

What it does like GitHub (from GitHub's documentation, not measured against github.com): git blob
ids are real (SHA-1 of ``blob <n>\\0`` + bytes); a pull request's files are the difference between
its head and the base it started from; the author cannot approve their own pull request; a merge
needs the head SHA it was asked for and the ruleset of ``desmou.workflow.sandbox`` (approvals from
people with write access at the head, a code owner among them, no open request for changes); the
device flow answers ``authorization_pending`` until the test approves the code. Imported rulesets
are kept and read back (list, detail, rules in force on a branch name); the merge rule they
describe is ``Repo.required`` / ``Repo.code_owners``, which a test sets. A pull request reports
``mergeable_state`` ``blocked`` or ``clean`` from that rule.
Tree and commit ids are opaque SHA-1s of a canonical form (not git's object format).

Forks (D387, slice G1; MOCK like the rest, written from GitHub's documentation, none of it measured
against github.com): ``FakeGitHub.fork`` is the person pressing GitHub's Fork button (a repository of
their own with the parent's objects and default branch); an App user token (device code sign-in) writes
only to repositories where ``Repo.app_installed`` is true (a new fork has none: ``install_app`` is the
person's click on the App's installation page), reads of public repositories need no installation,
and ``GET /user/installations`` with its repositories lists what both the person and the App reach;
``POST .../merge-upstream`` brings a fork's branch up to date (a fork that is only ahead answers
``none``; a branch that diverged always answers 409, which GitHub does only on a real conflict);
``GET .../forks`` lists forks; a pull request may name its head ``<login>:<branch>`` in a fork and then
needs no write access to the base repository (assumed from how pull requests from forks work: the real run
on the sandbox decides it); its files are the difference from the merge base, its head is read from the
fork, and a merge adopts the objects of the head into the base. Blobs the base has not got are not served
by it (no cross-fork object reads are modelled: the code must read a fork's head from the fork).
"""
import base64
import hashlib
import json
import fnmatch
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit


def blob_id(data):
    return hashlib.sha1(b'blob %d\x00' % len(data) + data).hexdigest()


class Repo:
    def __init__(self, full_name, owner_login):
        self.full_name, self.default_branch = full_name, 'main'
        self.permissions = {owner_login.lower(): 'admin'}
        self.blobs, self.trees, self.commits, self.refs = {}, {}, {}, {}
        self.pulls, self.reviews, self.code_owners, self.required = [], {}, set(), 3
        self.owner_login, self.owner_type, self.rulesets = full_name.split('/')[0], 'Organization', []
        self.parent, self.forks, self.app_installed = None, [], True  # parent: full name of the repository this is a fork of
        tree = self.put_tree({})
        self.refs['main'] = self.put_commit(tree, [], 'init', owner_login)

    def put_tree(self, mapping):
        sha = hashlib.sha1(json.dumps(sorted(mapping.items())).encode()).hexdigest()
        self.trees[sha] = dict(mapping)
        return sha

    def put_commit(self, tree, parents, message, author):
        sha = hashlib.sha1(json.dumps([tree, parents, message, author, secrets.token_hex(4)]).encode()).hexdigest()
        self.commits[sha] = {'tree': tree, 'parents': parents, 'message': message, 'author': author}
        return sha

    def ancestors(self, sha):
        out, stack = set(), [sha]
        while stack:
            c = stack.pop()
            if c not in out:
                out.add(c)
                stack.extend(self.commits[c]['parents'])
        return out

    def write(self, login):
        return self.permissions.get(login.lower()) in ('write', 'admin', 'maintain')

    def adopt(self, other, sha):
        """Take the commit `sha` of `other` with its history, trees and blobs (a fork network shares its objects)."""
        stack = [sha]
        while stack:
            c = stack.pop()
            if c in self.commits:
                continue
            commit = other.commits[c]
            self.commits[c] = dict(commit)
            tree = other.trees[commit['tree']]
            self.trees[commit['tree']] = dict(tree)
            for blob in tree.values():
                self.blobs[blob] = other.blobs[blob]
            stack.extend(commit['parents'])

    def merge_base(self, other, head, base):
        """The first commit of `head`'s history (in `other`) that is also in `base`'s history (here)."""
        known, queue, seen = self.ancestors(base), [head], set()
        while queue:
            c = queue.pop(0)
            if c in seen:
                continue
            seen.add(c)
            if c in known:
                return c
            queue.extend(other.commits[c]['parents'])
        return None


class FakeGitHub:
    """Start with `start()`; `base` is the address for DESMOU_GITHUB_TEST_BASE."""

    def __init__(self):
        self.tokens, self.devices, self.refresh_tokens = {}, {}, {}
        self.app_tokens = set()  # the tokens of the device code sign-in: a GitHub App's user tokens
        self.app_slug = 'desmou-test-app'
        self.app_call = False    # whether the request being served carries an App user token
        self.repos, self.pull_seq, self.review_seq = {}, 0, 1000
        self.lock = threading.RLock()
        self.calls = []
        self.server = None
        self.device_refusal = None  # (status, body) for /login/device/code, e.g. Device Flow off
        # D404, MOCK of GitHub's primary rate limit for calls without a sign-in (the documented headers and the 403 when
        # none is left; GitHub's own numbers and wording are settled only on github.com). None: no limit, no headers.
        self.anon_limit, self.anon_used, self.anon_reset = None, 0, 0

    # ---------------------------------------------------------------- set-up
    def token_for(self, login, prefix='ghu_'):
        token = prefix + secrets.token_hex(18)
        self.tokens[token] = login
        if prefix == 'ghu_':  # an App user token; github_pat_ is a fine-grained token
            self.app_tokens.add(token)
        return token

    def add_repo(self, full_name, owner_login):
        self.repos[full_name.lower()] = Repo(full_name, owner_login)
        return self.repos[full_name.lower()]

    def fork(self, parent_full_name, login, name=None):
        """The person presses GitHub's Fork button: a repository of their own with the parent's objects and
        default branch, owned by `login`, the App not installed on it."""
        parent = self.repos[parent_full_name.lower()]
        full = '%s/%s' % (login, name or parent.full_name.split('/')[1])
        if full.lower() in self.repos:
            raise ValueError('the repository exists')
        fork = Repo(full, login)
        fork.owner_type, fork.parent, fork.app_installed = 'User', parent.full_name, False
        fork.default_branch = parent.default_branch
        fork.blobs, fork.trees, fork.commits = dict(parent.blobs), dict(parent.trees), dict(parent.commits)
        fork.refs = {parent.default_branch: parent.refs[parent.default_branch]}
        parent.forks.append(fork.full_name)
        self.repos[full.lower()] = fork
        return fork

    def install_app(self, full_name, installed=True):
        """The person's click on the App's installation page, for one repository."""
        self.repos[full_name.lower()].app_installed = installed

    def import_ruleset(self, full_name, ruleset):
        """The owner's "Import a ruleset" (step 5): stored as GitHub lists it, with an id."""
        r = self.repos[full_name.lower()]
        value = json.loads(json.dumps(ruleset))
        value.update({'id': 100 + len(r.rulesets), 'source_type': 'Repository', 'source': r.full_name})
        r.rulesets.append(value)
        return value

    def put_file(self, full_name, path, data, login):
        """Commit one file straight to the default branch (the owner's set-up, e.g. roles.json)."""
        r = self.repos[full_name.lower()]
        sha = blob_id(data)
        r.blobs[sha] = data
        head = r.refs['main']
        mapping = dict(r.trees[r.commits[head]['tree']])
        mapping[path] = sha
        r.refs['main'] = r.put_commit(r.put_tree(mapping), [head], 'set-up ' + path, login)

    # ---------------------------------------------------------------- D407: submissions made straight on the fake (tests)
    def open_pull(self, full_name, login, files, title='Λύση'):
        """A submission as DesMou makes it, without going through DesMou: a branch submissions/<12 hex> with one commit on the
        default branch that adds `files` ({path: bytes}), and its pull request into the default branch."""
        r = self.repos[full_name.lower()]
        base = r.refs[r.default_branch]
        mapping = dict(r.trees[r.commits[base]['tree']])
        for path, data in files.items():
            sha = blob_id(data)
            r.blobs[sha] = data
            mapping[path] = sha
        branch = 'submissions/' + secrets.token_hex(6)
        r.refs[branch] = r.put_commit(r.put_tree(mapping), [base], title, login)
        with self.lock:
            self.pull_seq += 1
            p = {'number': self.pull_seq, 'state': 'open', 'merged': False, 'author': login, 'head_ref': branch, 'head_repo': r.full_name,
                 'base_ref': r.default_branch, 'start': base, 'title': title, 'body': '', 'merge_commit': None, 'maintainer_can_modify': False}
            r.pulls.append(p)
            r.reviews[p['number']] = []
        return p

    def add_review(self, full_name, number, login, state, body=''):
        """A review given on github.com (or GitHub Mobile) on the pull request's current head."""
        r = self.repos[full_name.lower()]
        p = next(x for x in r.pulls if x['number'] == number)
        event = {'APPROVED': 'APPROVE', 'CHANGES_REQUESTED': 'REQUEST_CHANGES', 'COMMENTED': 'COMMENT'}[state]
        status, value = self._review(r, p, {'event': event, 'body': body, 'commit_id': self._hr(r, p).refs[p['head_ref']]}, login)
        if status != 200:
            raise ValueError(value)
        return value

    def merge_pull(self, full_name, number, login, check=True):
        """The coordinator's merge on github.com; `check=False` merges past the rules (a merge by an administrator)."""
        r = self.repos[full_name.lower()]
        p = next(x for x in r.pulls if x['number'] == number)
        status, value = self._merge(r, p, {'sha': self._hr(r, p).refs[p['head_ref']]}, login, check)
        if status != 200:
            raise ValueError(value)
        return value

    def close_pull(self, full_name, number):
        """Closed without merging (withdrawn)."""
        r = self.repos[full_name.lower()]
        p = next(x for x in r.pulls if x['number'] == number)
        p['state'] = 'closed'
        p['updated'] = p.get('updated', 0) + 1

    def approve_device(self, user_code, login):
        for d in self.devices.values():
            if d['user_code'] == user_code:
                d['login'] = login

    def start(self):
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _send(self, status, value, extra=None):
                data = json.dumps(value).encode()
                self.send_response(status)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(data)))
                for k, v in (extra or {}).items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(data)

            def _go(self, method):
                length = int(self.headers.get('Content-Length') or 0)
                raw = self.rfile.read(length) if length else b''
                parts = urlsplit(self.path)
                if self.headers.get('Content-Type') == 'application/x-www-form-urlencoded':
                    body = {k: v[0] for k, v in parse_qs(raw.decode()).items()}
                else:
                    body = json.loads(raw) if raw else None
                auth = self.headers.get('Authorization', '')
                login = fake.tokens.get(auth[7:]) if auth.startswith('Bearer ') else None
                with fake.lock:
                    fake.app_call = auth[7:] in fake.app_tokens if auth.startswith('Bearer ') else False
                    fake.calls.append((method, parts.path))
                    extra = None
                    if fake.anon_limit is not None and not auth and not parts.path.startswith('/login/'):
                        if fake.anon_used >= fake.anon_limit:
                            status, value = 403, {'message': 'API rate limit exceeded for 127.0.0.1. (MOCK)'}
                        else:
                            fake.anon_used += 1
                            status, value = fake.route(method, parts.path, parse_qs(parts.query), body, login)
                        extra = {'X-RateLimit-Limit': str(fake.anon_limit), 'X-RateLimit-Remaining': str(max(0, fake.anon_limit - fake.anon_used)),
                                 'X-RateLimit-Reset': str(fake.anon_reset), 'X-RateLimit-Used': str(fake.anon_used)}
                    else:
                        status, value = fake.route(method, parts.path, parse_qs(parts.query), body, login)
                self._send(status, value, extra)

            def do_GET(self):
                self._go('GET')

            def do_POST(self):
                self._go('POST')

            def do_PATCH(self):
                self._go('PATCH')

            def do_PUT(self):
                self._go('PUT')

        self.server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        self.base = 'http://127.0.0.1:%d' % self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self

    def stop(self):
        if self.server:
            self.server.shutdown()
            self.server.server_close()

    # ---------------------------------------------------------------- routes
    def route(self, method, path, query, body, login):
        if path == '/login/device/code' and method == 'POST':
            if self.device_refusal:
                return self.device_refusal
            if not body or not body.get('client_id', '').startswith('Iv'):
                return 401, {'error': 'incorrect_client_credentials'}
            code = secrets.token_hex(20)
            user = '%s-%s' % (secrets.token_hex(2).upper(), secrets.token_hex(2).upper())
            self.devices[code] = {'user_code': user, 'login': None, 'client_id': body['client_id']}
            return 200, {'device_code': code, 'user_code': user, 'verification_uri': self.base + '/login/device', 'expires_in': 900, 'interval': 5}
        if path == '/login/oauth/access_token' and method == 'POST':
            if body.get('grant_type') == 'refresh_token':
                who = self.refresh_tokens.pop(body.get('refresh_token'), None)
                if not who:
                    return 200, {'error': 'bad_refresh_token'}
                return 200, self._issue(who)
            d = self.devices.get(body.get('device_code'))
            if not d:
                return 200, {'error': 'incorrect_device_code'}
            if not d['login']:
                return 200, {'error': 'authorization_pending'}
            del self.devices[body['device_code']]
            return 200, self._issue(d['login'])
        if path == '/user':
            return (200, {'login': login}) if login else (401, {'message': 'Requires authentication'})
        parts = [unquote(p) for p in path.split('/')[1:]]
        if parts[:2] == ['user', 'installations'] and method == 'GET':
            return self._installations(parts, query, login)
        if len(parts) < 3 or parts[0] != 'repos':
            return 404, {'message': 'Not Found'}
        repo = self.repos.get(('%s/%s' % (parts[1], parts[2])).lower())
        if repo is None:
            return 404, {'message': 'Not Found'}
        rest = parts[3:]
        writer = login is not None and repo.write(login)
        admin = repo.permissions.get((login or '').lower()) == 'admin'
        if not rest and method == 'GET':
            return 200, {'full_name': repo.full_name, 'default_branch': repo.default_branch, 'private': False, 'visibility': 'public',
                         'owner': {'login': repo.owner_login, 'type': repo.owner_type},
                         'fork': repo.parent is not None, 'parent': {'full_name': repo.parent} if repo.parent else None,
                         'permissions': {'push': writer, 'admin': admin}}
        if rest == ['forks'] and method == 'GET':
            page, per = int(query.get('page', ['1'])[0]), int(query.get('per_page', ['30'])[0])
            return 200, [self._brief(self.repos[f.lower()]) for f in repo.forks[(page - 1) * per:page * per]]
        if rest == ['rulesets'] and method == 'GET':
            return 200, [{k: r[k] for k in ('id', 'name', 'target', 'source_type', 'source', 'enforcement')} for r in repo.rulesets]
        if rest[:1] == ['rulesets'] and len(rest) == 2 and method == 'GET':
            r = next((x for x in repo.rulesets if str(x['id']) == rest[1]), None)
            if r is None:
                return 404, {'message': 'Not Found'}
            value = dict(r, current_user_can_bypass='always' if admin else 'never')
            if not admin:
                value.pop('bypass_actors', None)  # GitHub shows the bypass list to those who may edit the ruleset
            return 200, value
        if rest[:2] == ['rules', 'branches'] and len(rest) > 2 and method == 'GET':
            return 200, self.branch_rules(repo, '/'.join(rest[2:]))
        if rest[:2] == ['git', 'trees'] and len(rest) == 3 and method == 'GET':
            # MOCK of GET /git/trees/{branch}?recursive=1 (GitHub also takes a tree sha); `truncate_at` simulates a too large tree.
            commit = repo.commits.get(repo.refs.get(rest[2], rest[2]))
            tree_sha = commit['tree'] if commit else rest[2]
            if tree_sha not in repo.trees:
                return 404, {'message': 'Not Found'}
            paths = sorted(repo.trees[tree_sha])
            limit = getattr(repo, 'truncate_at', None)
            entries = [{'path': k, 'mode': '100644', 'type': 'blob', 'sha': repo.trees[tree_sha][k], 'size': len(repo.blobs[repo.trees[tree_sha][k]])}
                       for k in paths[:limit]]
            return 200, {'sha': tree_sha, 'tree': entries, 'truncated': limit is not None and len(paths) > limit}
        if rest[:2] == ['git', 'ref'] and method == 'GET':
            branch = '/'.join(rest[3:])
            return (200, {'object': {'sha': repo.refs[branch]}}) if branch in repo.refs else (404, {'message': 'Not Found'})
        if rest[:2] == ['git', 'commits'] and method == 'GET':
            c = repo.commits.get(rest[2])
            return (200, {'sha': rest[2], 'tree': {'sha': c['tree']}}) if c else (404, {'message': 'Not Found'})
        if rest[:2] == ['git', 'blobs'] and method == 'GET':
            data = repo.blobs.get(rest[2])
            return (200, {'sha': rest[2], 'size': len(data), 'encoding': 'base64', 'content': base64.b64encode(data).decode()}) if data is not None else (404, {'message': 'Not Found'})
        review_post = rest[:1] == ['pulls'] and rest[2:] == ['reviews']  # anyone may review a public repository
        if method in ('POST', 'PATCH', 'PUT'):
            if login is None:
                return 401, {'message': 'Requires authentication'}
            if self.app_call and not repo.app_installed:  # an App user token reaches only what the App is installed on
                return 403, {'message': 'Resource not accessible by integration'}
            if not writer and not review_post and not self._fork_pull(repo, rest, body, login):
                return 403, {'message': 'Resource not accessible by integration'}
        if rest == ['merge-upstream'] and method == 'POST':
            return self._merge_upstream(repo, body)
        if rest == ['git', 'blobs'] and method == 'POST':
            data = base64.b64decode(body['content'])
            sha = blob_id(data)
            repo.blobs[sha] = data
            return 201, {'sha': sha}
        if rest == ['git', 'trees'] and method == 'POST':
            mapping = dict(repo.trees.get(body.get('base_tree'), {}))
            for e in body['tree']:
                if e['sha'] is None:
                    if e['path'] not in mapping:
                        return 422, {'message': 'GitHub: path not in tree'}
                    del mapping[e['path']]
                elif e['sha'] not in repo.blobs:
                    return 422, {'message': 'tree.sha is not a valid blob'}
                else:
                    mapping[e['path']] = e['sha']
            return 201, {'sha': repo.put_tree(mapping)}
        if rest == ['git', 'commits'] and method == 'POST':
            if body['tree'] not in repo.trees or any(p not in repo.commits for p in body['parents']):
                return 422, {'message': 'invalid commit'}
            return 201, {'sha': repo.put_commit(body['tree'], body['parents'], body['message'], login)}
        if rest == ['git', 'refs'] and method == 'POST':
            branch = body['ref'][len('refs/heads/'):]
            if branch in repo.refs:
                return 422, {'message': 'Reference already exists'}
            if branch != 'main' and not branch.startswith('submissions/') and repo.permissions.get(login.lower()) != 'admin':
                return 422, {'message': 'Cannot create ref due to creations being restricted.'}
            repo.refs[branch] = body['sha']
            return 201, {'ref': body['ref']}
        if rest[:3] == ['git', 'refs', 'heads'] and method == 'PATCH':
            branch = '/'.join(rest[3:])
            if branch == repo.default_branch:
                return 422, {'message': 'Changes must be made through a pull request.'}
            if branch not in repo.refs or repo.refs[branch] not in repo.ancestors(body['sha']):
                return 422, {'message': 'Update is not a fast forward'}
            repo.refs[branch] = body['sha']
            return 200, {'ref': 'refs/heads/' + branch}
        if rest == ['pulls'] and method == 'GET':
            items = [p for p in repo.pulls if query.get('state', ['open'])[0] in ('all', p['state'])]
            if 'head' in query:
                owner, branch = query['head'][0].split(':', 1)
                items = [p for p in items if p['head_ref'] == branch and self._hr(repo, p).owner_login.lower() == owner.lower()]
            page, per = int(query.get('page', ['1'])[0]), int(query.get('per_page', ['30'])[0])
            return 200, [self._pull(repo, p) for p in items[(page - 1) * per:page * per]]
        if rest == ['pulls'] and method == 'POST':
            head_repo, head_ref = self._head_of(repo, body['head'])
            if head_repo is None or head_ref not in head_repo.refs:
                return 422, {'message': 'head not found'}
            if any(p['head_ref'] == head_ref and p['head_repo'] == head_repo.full_name and p['state'] == 'open' for p in repo.pulls):
                return 422, {'message': 'A pull request already exists'}
            self.pull_seq += 1
            p = {'number': self.pull_seq, 'state': 'open', 'merged': False, 'author': login, 'head_ref': head_ref, 'head_repo': head_repo.full_name,
                 'base_ref': body['base'], 'start': repo.refs[body['base']], 'title': body['title'], 'body': body.get('body', ''), 'merge_commit': None,
                 'maintainer_can_modify': bool(body.get('maintainer_can_modify')) and head_repo is not repo}
            repo.pulls.append(p)
            repo.reviews[p['number']] = []
            return 201, self._pull(repo, p)
        if rest[:1] == ['pulls'] and len(rest) >= 2:
            p = next((x for x in repo.pulls if x['number'] == int(rest[1])), None)
            if p is None:
                return 404, {'message': 'Not Found'}
            if len(rest) == 2 and method == 'GET':
                return 200, self._pull(repo, p)
            if rest[2:] == ['reviews'] and method == 'GET':
                page, per = int(query.get('page', ['1'])[0]), int(query.get('per_page', ['30'])[0])
                return 200, repo.reviews[p['number']][(page - 1) * per:page * per]
            if rest[2:] == ['reviews'] and method == 'POST':
                return self._review(repo, p, body, login)
            if rest[2:] == ['files'] and method == 'GET':
                page, per = int(query.get('page', ['1'])[0]), int(query.get('per_page', ['30'])[0])
                return 200, self._files(repo, p)[(page - 1) * per:page * per]
            if rest[2:] == ['merge'] and method == 'PUT':
                return self._merge(repo, p, body, login)
        if rest[:1] == ['contents'] and method == 'GET':
            ref = query.get('ref', [repo.default_branch])[0]
            commit = repo.refs.get(ref, ref)
            c = repo.commits.get(commit)
            name = '/'.join(rest[1:])
            sha = repo.trees[c['tree']].get(name) if c else None
            if not sha:
                inside = sorted(k for k in (repo.trees[c['tree']] if c else {}) if k.startswith(name + '/'))
                if inside:  # a folder: GitHub lists it
                    return 200, [{'name': k[len(name) + 1:].split('/')[0], 'path': k, 'type': 'file'} for k in inside]
                return 404, {'message': 'Not Found'}
            return 200, {'encoding': 'base64', 'content': base64.b64encode(repo.blobs[sha]).decode(), 'sha': sha}
        return 404, {'message': 'Not Found'}

    @staticmethod
    def _matches(repo, pattern, branch):
        if pattern == '~ALL':
            return True
        if pattern == '~DEFAULT_BRANCH':
            return branch == repo.default_branch
        return fnmatch.fnmatchcase('refs/heads/' + branch, pattern.replace('**', '*'))

    def branch_rules(self, repo, branch):
        """The rules of the active rulesets whose conditions name `branch` (it need not exist)."""
        out = []
        for r in repo.rulesets:
            cond = r.get('conditions', {}).get('ref_name', {})
            if r.get('enforcement') != 'active' or r.get('target') != 'branch':
                continue
            if any(self._matches(repo, p, branch) for p in cond.get('include', [])) and not any(
                    self._matches(repo, p, branch) for p in cond.get('exclude', [])):
                for rule in r.get('rules', []):
                    item = {'type': rule['type'], 'ruleset_source_type': 'Repository', 'ruleset_source': repo.full_name, 'ruleset_id': r['id']}
                    if 'parameters' in rule:
                        item['parameters'] = rule['parameters']
                    out.append(item)
        return out

    # ---------------------------------------------------------------- forks and the App's reach
    @staticmethod
    def _brief(repo):
        return {'full_name': repo.full_name, 'owner': {'login': repo.owner_login, 'type': repo.owner_type}, 'default_branch': repo.default_branch,
                'fork': repo.parent is not None, 'private': False, 'visibility': 'public'}

    def _reach(self, login):
        """The repositories the person and the App both reach: the App installed there and the person with a permission of their own."""
        return sorted((r for r in self.repos.values() if r.app_installed and login.lower() in r.permissions), key=lambda r: r.full_name.lower())

    def _installations(self, parts, query, login):
        if login is None:
            return 401, {'message': 'Requires authentication'}
        if not self.app_call:
            return 403, {'message': 'You must authenticate with a GitHub App user access token to list installations'}
        owners = sorted({r.owner_login for r in self._reach(login)}, key=str.lower)
        page, per = int(query.get('page', ['1'])[0]), int(query.get('per_page', ['30'])[0])
        if len(parts) == 2:
            items = [{'id': 5000 + i, 'app_slug': self.app_slug, 'account': {'login': o}, 'target_type': 'Organization' if o.lower() in {r.owner_login.lower() for r in self.repos.values() if r.owner_type == 'Organization'} else 'User',
                      'repository_selection': 'selected'} for i, o in enumerate(owners)]
            return 200, {'total_count': len(items), 'installations': items[(page - 1) * per:page * per]}
        if len(parts) == 4 and parts[3] == 'repositories' and parts[2].isdigit():
            index = int(parts[2]) - 5000
            if not 0 <= index < len(owners):
                return 404, {'message': 'Not Found'}
            items = [dict(self._brief(r), permissions={'push': r.write(login), 'admin': r.permissions.get(login.lower()) == 'admin', 'pull': True})
                     for r in self._reach(login) if r.owner_login == owners[index]]
            return 200, {'total_count': len(items), 'repositories': items[(page - 1) * per:page * per]}
        return 404, {'message': 'Not Found'}

    def _merge_upstream(self, repo, body):
        parent = self.repos.get((repo.parent or '').lower())
        branch = (body or {}).get('branch')
        if parent is None:
            return 422, {'message': 'Sync failed: this repository is not a fork'}
        if branch not in repo.refs or branch not in parent.refs:
            return 422, {'message': 'Sync failed: no such branch on the fork or its upstream'}
        mine, theirs = repo.refs[branch], parent.refs[branch]
        upstream = '%s:%s' % (parent.owner_login, branch)
        if mine == theirs:
            return 200, {'message': 'This branch is not behind the upstream %s.' % upstream, 'merge_type': 'none', 'base_branch': upstream}
        repo.adopt(parent, theirs)
        if mine in repo.ancestors(theirs):
            repo.refs[branch] = theirs
            return 200, {'message': 'Successfully fetched and fast-forwarded from upstream %s.' % upstream, 'merge_type': 'fast-forward', 'base_branch': upstream}
        if theirs in repo.ancestors(mine):  # only ahead
            return 200, {'message': 'This branch is not behind the upstream %s.' % upstream, 'merge_type': 'none', 'base_branch': upstream}
        return 409, {'message': 'There are merge conflicts'}  # GitHub merges when it can; the fake never does

    def _head_of(self, repo, head):
        """(the repository holding a pull request's head, the branch) for `branch` or `owner:branch`."""
        if ':' not in head:
            return repo, head
        owner, ref = head.split(':', 1)
        if owner.lower() == repo.owner_login.lower():
            return repo, ref
        for name in repo.forks:
            fork = self.repos[name.lower()]
            if fork.owner_login.lower() == owner.lower():
                return fork, ref
        return None, ref

    def _fork_pull(self, repo, rest, body, login):
        """A pull request on `repo` from the person's own fork needs no write access to `repo`."""
        if rest != ['pulls'] or type(body) is not dict or ':' not in str(body.get('head', '')):
            return False
        head_repo, _ = self._head_of(repo, body['head'])
        return head_repo is not None and head_repo is not repo and head_repo.write(login)

    def _hr(self, repo, p):
        """The repository that holds the head of pull request `p` of `repo`."""
        return self.repos[p['head_repo'].lower()] if p.get('head_repo') else repo

    def _issue(self, login):
        token, refresh = self.token_for(login), 'ghr_' + secrets.token_hex(30)
        self.refresh_tokens[refresh] = login
        return {'access_token': token, 'expires_in': 28800, 'refresh_token': refresh, 'refresh_token_expires_in': 15897600,
                'scope': '', 'token_type': 'bearer'}

    def _pull(self, repo, p):
        hr = self._hr(repo, p)
        head = hr.refs.get(p['head_ref']) if not p['merged'] else p['head_at_merge']
        blocked = self.mergeable(repo, p) if p['state'] == 'open' else None
        return {'number': p['number'], 'state': p['state'], 'merged': p['merged'], 'merged_at': '2026-11-28T00:00:00Z' if p['merged'] else None,
                'mergeable': None if p['state'] != 'open' else True,
                'mergeable_state': 'unknown' if p['state'] != 'open' else ('blocked' if blocked else 'clean'),
                'draft': False, 'user': {'login': p['author']}, 'title': p['title'],
                'head': {'sha': head, 'ref': p['head_ref'], 'repo': {'full_name': hr.full_name}},
                'base': {'sha': repo.refs[p['base_ref']], 'ref': p['base_ref']},
                'merge_commit_sha': p['merge_commit'], 'html_url': '%s/%s/pull/%d' % (self.base, repo.full_name, p['number']),
                'updated_at': self._updated(p, head)}

    @staticmethod
    def _updated(p, head):
        """MOCK of GitHub's `updated_at`: it moves with every review, push (a new head), merge or close of the pull request."""
        if p.get('seen_head') != head:
            p['seen_head'] = head
            p['updated'] = p.get('updated', 0) + 1
        n = p.get('updated', 0)
        return '2026-11-28T%02d:%02d:%02dZ' % (n // 3600 % 24, n // 60 % 60, n % 60)

    def _files(self, repo, p):
        hr = self._hr(repo, p)
        head = hr.refs.get(p['head_ref']) if not p['merged'] else p['head_at_merge']
        new = hr.trees[hr.commits[head]['tree']]
        start = p['start'] if hr is repo else repo.merge_base(hr, head, p['start'])  # from a fork: the difference from the merge base
        old = repo.trees[repo.commits[start]['tree']]
        out = []
        for path in sorted(set(new) | set(old)):
            if path not in old:
                out.append({'filename': path, 'status': 'added', 'sha': new[path]})
            elif path not in new:
                out.append({'filename': path, 'status': 'removed', 'sha': old[path]})
            elif new[path] != old[path]:
                out.append({'filename': path, 'status': 'modified', 'sha': new[path]})
        return out

    def _review(self, repo, p, body, login):
        if login is None:
            return 401, {'message': 'Requires authentication'}
        if body['event'] == 'APPROVE' and login.lower() == p['author'].lower():
            return 422, {'message': 'Can not approve your own pull request'}
        if body['event'] == 'REQUEST_CHANGES' and login.lower() == p['author'].lower():
            return 422, {'message': 'Can not request changes on your own pull request'}
        self.review_seq += 1
        state = {'APPROVE': 'APPROVED', 'REQUEST_CHANGES': 'CHANGES_REQUESTED', 'COMMENT': 'COMMENTED'}[body['event']]
        review = {'id': self.review_seq, 'user': {'login': login}, 'state': state, 'commit_id': body['commit_id'], 'body': body.get('body', ''),
                  'submitted_at': '2026-11-28T00:00:00Z'}
        repo.reviews[p['number']].append(review)
        p['updated'] = p.get('updated', 0) + 1
        return 200, review

    def mergeable(self, repo, p):
        """The ruleset of desmou.workflow.sandbox, as GitHub would apply it (mock)."""
        head = self._hr(repo, p).refs[p['head_ref']]
        latest = {}
        for r in repo.reviews[p['number']]:
            if r['state'] in ('APPROVED', 'CHANGES_REQUESTED', 'DISMISSED'):
                latest[r['user']['login'].lower()] = r
        approvals = {u for u, r in latest.items() if r['state'] == 'APPROVED' and r['commit_id'] == head and repo.write(u) and u != p['author'].lower()}
        blocked = any(r['state'] == 'CHANGES_REQUESTED' and repo.write(u) for u, r in latest.items())
        if blocked:
            return 'Changes requested'
        if len(approvals) < repo.required:
            return 'At least %d approving reviews are required by reviewers with write access.' % repo.required
        if repo.code_owners and not approvals & repo.code_owners:
            return 'Waiting on code owner review'
        return None

    def _merge(self, repo, p, body, login, check=True):
        if p['state'] != 'open':
            return 405, {'message': 'Pull Request is not mergeable'}
        hr = self._hr(repo, p)
        head = hr.refs[p['head_ref']]
        if body.get('sha') != head:
            return 409, {'message': 'Head branch was modified. Review and try the merge again.'}
        why = self.mergeable(repo, p) if check else None
        if why:
            return 405, {'message': why}
        base = repo.refs[p['base_ref']]
        files = self._files(repo, p)
        if hr is not repo:
            repo.adopt(hr, head)  # the objects of the fork's head join the base
        mapping = dict(repo.trees[repo.commits[base]['tree']])
        for f in files:
            if f['status'] == 'removed':
                mapping.pop(f['filename'], None)
            else:
                mapping[f['filename']] = f['sha']
        merge = repo.put_commit(repo.put_tree(mapping), [base, head], 'Merge pull request #%d' % p['number'], login)
        repo.refs[p['base_ref']] = merge
        p.update({'state': 'closed', 'merged': True, 'merge_commit': merge, 'head_at_merge': head, 'updated': p.get('updated', 0) + 1})
        return 200, {'sha': merge, 'merged': True, 'message': 'Pull Request successfully merged'}
