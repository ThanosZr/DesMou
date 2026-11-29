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


class FakeGitHub:
    """Start with `start()`; `base` is the address for DESMOU_GITHUB_TEST_BASE."""

    def __init__(self):
        self.tokens, self.devices, self.refresh_tokens = {}, {}, {}
        self.repos, self.pull_seq, self.review_seq = {}, 0, 1000
        self.lock = threading.RLock()
        self.calls = []
        self.server = None
        self.device_refusal = None  # (status, body) for /login/device/code, e.g. Device Flow off

    # ---------------------------------------------------------------- set-up
    def token_for(self, login, prefix='ghu_'):
        token = prefix + secrets.token_hex(18)
        self.tokens[token] = login
        return token

    def add_repo(self, full_name, owner_login):
        self.repos[full_name.lower()] = Repo(full_name, owner_login)
        return self.repos[full_name.lower()]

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

    def approve_device(self, user_code, login):
        for d in self.devices.values():
            if d['user_code'] == user_code:
                d['login'] = login

    def start(self):
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _send(self, status, value):
                data = json.dumps(value).encode()
                self.send_response(status)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(data)))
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
                    fake.calls.append((method, parts.path))
                    status, value = fake.route(method, parts.path, parse_qs(parts.query), body, login)
                self._send(status, value)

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
                         'permissions': {'push': writer, 'admin': admin}}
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
        if method in ('POST', 'PATCH', 'PUT') and not writer and not review_post:
            if login is None:
                return 401, {'message': 'Requires authentication'}
            return 403, {'message': 'Resource not accessible by integration'}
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
                items = [p for p in items if p['head_ref'] == branch]
            page, per = int(query.get('page', ['1'])[0]), int(query.get('per_page', ['30'])[0])
            return 200, [self._pull(repo, p) for p in items[(page - 1) * per:page * per]]
        if rest == ['pulls'] and method == 'POST':
            if body['head'] not in repo.refs:
                return 422, {'message': 'head not found'}
            if any(p['head_ref'] == body['head'] and p['state'] == 'open' for p in repo.pulls):
                return 422, {'message': 'A pull request already exists'}
            self.pull_seq += 1
            p = {'number': self.pull_seq, 'state': 'open', 'merged': False, 'author': login, 'head_ref': body['head'], 'base_ref': body['base'],
                 'start': repo.refs[body['base']], 'title': body['title'], 'body': body.get('body', ''), 'merge_commit': None}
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

    def _issue(self, login):
        token, refresh = self.token_for(login), 'ghr_' + secrets.token_hex(30)
        self.refresh_tokens[refresh] = login
        return {'access_token': token, 'expires_in': 28800, 'refresh_token': refresh, 'refresh_token_expires_in': 15897600,
                'scope': '', 'token_type': 'bearer'}

    def _pull(self, repo, p):
        head = repo.refs.get(p['head_ref']) if not p['merged'] else p['head_at_merge']
        blocked = self.mergeable(repo, p) if p['state'] == 'open' else None
        return {'number': p['number'], 'state': p['state'], 'merged': p['merged'], 'merged_at': '2026-11-28T00:00:00Z' if p['merged'] else None,
                'mergeable': None if p['state'] != 'open' else True,
                'mergeable_state': 'unknown' if p['state'] != 'open' else ('blocked' if blocked else 'clean'),
                'draft': False, 'user': {'login': p['author']}, 'title': p['title'],
                'head': {'sha': head, 'ref': p['head_ref'], 'repo': {'full_name': repo.full_name}},
                'base': {'sha': repo.refs[p['base_ref']], 'ref': p['base_ref']},
                'merge_commit_sha': p['merge_commit'], 'html_url': '%s/%s/pull/%d' % (self.base, repo.full_name, p['number']),
                'updated_at': '2026-11-28T00:00:00Z'}

    def _files(self, repo, p):
        head = repo.refs.get(p['head_ref']) if not p['merged'] else p['head_at_merge']
        new = repo.trees[repo.commits[head]['tree']]
        old = repo.trees[repo.commits[p['start']]['tree']]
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
        return 200, review

    def mergeable(self, repo, p):
        """The ruleset of desmou.workflow.sandbox, as GitHub would apply it (mock)."""
        head = repo.refs[p['head_ref']]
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

    def _merge(self, repo, p, body, login):
        if p['state'] != 'open':
            return 405, {'message': 'Pull Request is not mergeable'}
        head = repo.refs[p['head_ref']]
        if body.get('sha') != head:
            return 409, {'message': 'Head branch was modified. Review and try the merge again.'}
        why = self.mergeable(repo, p)
        if why:
            return 405, {'message': why}
        base = repo.refs[p['base_ref']]
        mapping = dict(repo.trees[repo.commits[base]['tree']])
        for f in self._files(repo, p):
            if f['status'] == 'removed':
                mapping.pop(f['filename'], None)
            else:
                mapping[f['filename']] = f['sha']
        merge = repo.put_commit(repo.put_tree(mapping), [base, head], 'Merge pull request #%d' % p['number'], login)
        repo.refs[p['base_ref']] = merge
        p.update({'state': 'closed', 'merged': True, 'merge_commit': merge, 'head_at_merge': head})
        return 200, {'sha': merge, 'merged': True, 'message': 'Pull Request successfully merged'}
