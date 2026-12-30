"""One explicitly local rehearsal. No remote client, disk writes or shared credentials."""
import base64
import hashlib
import json
import re
import secrets
import threading
from types import SimpleNamespace
from urllib.parse import urlsplit, unquote

from desmou.api.focus import Focus, file_path, check
from desmou.workflow import model, key, github

KINDS = ('solvers', 'reviewers', 'reviewers', 'coordinators')
DEMO = 'DEMO-01'
EXAMPLE = b'# x + 1 = 2\n\nx = 0\n'


def proposal(people):
    """Make a local draft, never mutate the roles read from the remote repository."""
    check(type(people) is list and 4 <= len(people) <= 500, 'team_incomplete')
    roles = dict(schema=model.SCHEMA, required_reviews=2, maintainers=[],
                 solvers=[], reviewers=[], coordinators=[])
    names = set()
    for person in people:
        check(type(person) is dict and set(person) == {'login', 'role'} and
              person['role'] in KINDS and model.valid_login(person['login']), 'team_login')
        name = person['login'].lower()
        check(name not in names and not re.fullmatch(r'demo-[0-9a-f]{8}', name), 'team_duplicate')
        names.add(name)
        roles[person['role']].append(person['login'])
    check(roles['solvers'] and len(roles['reviewers']) >= 2 and roles['coordinators'], 'team_incomplete')
    return model.validate_roles(roles)


class LocalTransport:
    repo_id = 'offline/rehearsal'

    def __init__(self):
        self.private = True
        self.refs = {'main': 'a' * 40}
        self.blobs = {}
        self.trees = {self.refs['main']: {}}
        self.commits = dict(self.refs)
        self.commits[self.refs['main']] = self.refs['main']
        self.reviews = []
        self.pr = None
        self.entry = None
        self.people = []
        self.kinds = []
        self.rules = dict(schema=model.SCHEMA, coordinators=[], reviewers=[], maintainers=[],
                          solvers=[], required_reviews=2)
        for role in KINDS:
            self.add(role)
        model.validate_roles(self.rules)

    def add(self, role):
        check(role in KINDS and len(self.people) < 32)
        name = 'demo-' + secrets.token_hex(4)
        while name in self.people:
            name = 'demo-' + secrets.token_hex(4)
        self.people.append(name)
        self.kinds.append(role)
        self.rules[role].append(name)

    def seed(self, item, data):
        h = key.git_blob_sha(data)
        self.blobs[h] = data
        self.trees['a'*40][file_path(item)] = h
        return h

    def request(self, method, url, body=None, token=None, **kw):
        who = token
        url = urlsplit(url)
        path = unquote(url.path)
        check(who in self.people)
        if path == '/user':
            return 200, {'login':who}
        prefix = '/repos/' + self.repo_id
        check(path.startswith(prefix))
        path = path[len(prefix):]
        if not path:
            return 200, dict(full_name=self.repo_id,private=self.private,default_branch='main')
        if path.startswith('/git/ref/heads/'):
            h = self.refs.get(path[15:])
            return (200, {'object':{'sha':h}}) if h else (404,{})
        if path.startswith('/git/trees/'):
            tree = self.commits[path.split('/')[-1]]
            return 200, {'sha':tree,'tree':[dict(path=p,type='blob',sha=h,size=len(self.blobs[h]))
                                             for p,h in self.trees[tree].items()]}
        if path.startswith('/contents/'):
            if path != '/contents/.desmou/roles.json' or not self.rules:
                return 404,{}
            return 200, dict(encoding='base64',content=base64.b64encode(json.dumps(self.rules).encode()).decode())
        if path.startswith('/git/blobs/'):
            raw = self.blobs[path.split('/')[-1]]
            return 200,dict(encoding='base64',content=base64.b64encode(raw).decode(),size=len(raw))
        if path == '/git/blobs':
            data = base64.b64decode(body['content'])
            blob = key.git_blob_sha(data)
            self.blobs[blob] = data
            return 201,dict(sha=blob)
        if path.startswith('/git/commits/'):
            h = path.split('/')[-1]
            return 200,dict(sha=h,tree=dict(sha=self.commits[h]))
        if path == '/git/trees':
            entries = body['tree']
            check(len(entries) == 1)
            self.entry = entries[0]
            tree = dict(self.trees[body['base_tree']])
            tree[self.entry['path']] = self.entry['sha']
            h = hashlib.sha1(json.dumps(tree).encode()).hexdigest()
            self.trees[h] = tree
            return 201,dict(sha=h)
        if path == '/git/commits':
            h = hashlib.sha1(json.dumps(body).encode()).hexdigest()
            self.commits[h] = body['tree']
            return 201,dict(sha=h)
        if path == '/git/refs':
            branch=body['ref'].removeprefix('refs/heads/')
            check(branch not in self.refs and branch.startswith('solutions/'))
            self.refs[branch] = body['sha']
            return 201,{}
        if path.startswith('/git/refs/heads/'):
            branch = path.removeprefix('/git/refs/heads/')
            check(branch == self.pr['head']['ref'] and body['force'] is False)
            self.refs[branch] = self.pr['head']['sha'] = body['sha']
            return 200,{}
        if path == '/pulls':
            if method == 'GET':
                return 200,[self.pr] if self.pr and self.pr['state']=='open' and (not url.query or 'head=' not in url.query or self.pr['head']['ref'] in unquote(url.query)) else []
            branch=body['head']
            check(body['base']=='main' and self.pr is None, 'practice_one',409)
            self.pr=dict(number=1, title=body['title'],draft=False,state='open',merged=False,user=dict(login=who),
                         head=dict(sha=self.refs[branch],ref=branch,repo={'full_name':self.repo_id}),
                         base=dict(sha=self.refs['main'],ref='main'))
            return 201,self.pr
        if path == '/pulls/1':
            return 200,self.pr
        if path == '/pulls/1/files':
            return 200,[dict(filename=self.entry['path'],sha=self.entry['sha'],status='modified')]
        if path == '/pulls/1/reviews':
            if method == 'GET':
                return 200,self.reviews
            check(body['commit_id'] == self.pr['head']['sha'])
            state={'APPROVE':'APPROVED','REQUEST_CHANGES':'CHANGES_REQUESTED','COMMENT':'COMMENTED'}[body['event']]
            self.reviews.append(dict(id=len(self.reviews)+1,user=dict(login=who),state=state,body=body['body'],
                                     commit_id=body['commit_id']))
            return 200,{}
        if path == '/pulls/1/merge':
            check(body['sha'] == self.pr['head']['sha'])
            self.refs['main']=body['sha']
            self.pr.update(merged=True,state='closed')
            return 200,{'merged':True}
        return 404,{}


class Practice(Focus):
    """An isolated transport and in-memory drafts. Never inherit a signed-in client."""

    def __init__(self, real):
        real.load()
        self.transport = LocalTransport()
        super().__init__(SimpleNamespace(root=real.api.root, demo=False, http=self.transport), real.folder)
        self.synthetic = not real.rows
        if self.synthetic:
            revision = self.transport.seed(DEMO, EXAMPLE)
            self.rows = {DEMO: dict(code='DEMO', title='x + 1 = 2', label='Demo', state='draft',
                                    revision=revision, group='', slot='K26', docs=[])}
        else:
            self.rows = real.rows
            for item, record in self.rows.items():
                if record.get('revision'):
                    data = (self.folder / file_path(item)).read_bytes()
                    check(self.transport.seed(item, data) == record['revision'], 'damaged', 409)
        self.repo = self.transport.repo_id
        self.config = dict(rows=self.rows, repo=self.repo, default='solver')
        self.storage = {}
        self.choose(0)

    def source(self, item):
        if self.synthetic:
            return self.read(self.scope + 'updates', {}).get(item) or {
                'text': EXAMPLE.decode(), 'sha': self.rows[item]['revision']}
        return super().source(item)

    def choose(self, i):
        check(type(i) is int and 0 <= i < len(self.transport.people))
        self.actor = i
        self.marker = secrets.token_urlsafe(24)
        self.pending.clear()
        name = self.transport.people[i]
        self.session = (name, github.Client(name, self.transport))

    def catalog(self):
        return dict(super().catalog(), practice=self.marker, actor=self.actor, people=self.transport.people[:],
                    kinds=self.transport.kinds[:], synthetic=self.synthetic,
                    practiceOpen=bool(self.transport.pr and self.transport.pr['state'] == 'open'))

    def read(self, name, default=None):
        return self.storage.get((self.actor, name), default)

    def save(self, name, value):
        self.storage[self.actor, name] = value

    def clear_submitted(self, name, expected):
        if self.read(name) == expected:
            del self.storage[self.actor, name]

    def handle(self, q):
        op = q['op']
        check(op in ('start', 'read', 'preview', 'document', 'draft', 'pin', 'send', 'review',
                     'merge', 'update', 'detail', 'queue', 'switchActor', 'addActor'))
        if op == 'addActor':
            self.transport.add(q['role'])
            return self.catalog()
        if op == 'switchActor':
            self.choose(q['actor'])
            return self.catalog()
        if op == 'send' and self.transport.pr and not self.pending.get(q.get('ticket'), {}).get('number'):
            check(False, 'practice_one', 409)
        if op in ('detail', 'review', 'merge'):
            check(q.get('number') == 1 and self.transport.pr)
        return super().handle(q)


class PracticeRoutes:
    def __init__(self, real):
        self.real = real
        self.exercise = None
        self.lock = threading.RLock()

    def handle(self, q):
        with self.lock:
            if q.get('op') == 'beginPractice':
                check(set(q) == {'op'})
                # An extra click or a second window must not discard the current work.
                if self.exercise is None:
                    self.exercise = Practice(self.real)
                return self.exercise.catalog()
            if 'practice' not in q:
                # A missing marker must never turn a rehearsal write into a real one.
                if self.exercise is not None:
                    check(q.get('op') == 'start', 'practice_expired', 409)
                    return self.exercise.catalog()
                check('asActor' not in q and q.get('op') not in ('endPractice', 'switchActor', 'addActor'),
                      'practice_expired', 409)
                if q.get('op') == 'teamProposal':
                    return proposal(q['people'])
                return self.real.handle(q)
            check(self.exercise and q.get('practice') == self.exercise.marker and
                  type(q.get('asActor')) is int and q['asActor'] == self.exercise.actor, 'practice_expired', 409)
            if q['op'] == 'endPractice':
                self.exercise = None
                return self.real.handle({'op': 'start'})
            return self.exercise.handle(q)
