"""Quick layouts and the private collection in Full. No anonymous network or public fallback."""
import hashlib
import json
from pathlib import Path
import re
import secrets
import sqlite3
import threading
import time
from contextlib import closing

from desmou.workflow import github, model, key

PRESETS = ('student', 'solver', 'review', 'community', 'full', 'custom')
TOOLS = ('papers', 'mine', 'reviews', 'updates', 'courses', 'docs', 'planner', 'forum', 'campus',
         'chat', 'feed', 'inbox', 'navigator', 'organize', 'help', 'github')
DEFAULTS = {
    'solver': ['papers', 'mine', 'reviews', 'updates'],
    'student': ['courses', 'papers', 'planner', 'docs'],
    'review': ['reviews', 'papers', 'updates', 'mine'],
    'community': ['campus', 'forum', 'chat', 'feed'],
    'custom': ['papers', 'courses', 'docs'],
    'full': []
}
PREFIX = 'solutions/'
RECORD = re.compile(r'[A-Za-z0-9-]{1,60}')
MAX_SOURCE = 48000


def check(ok, message='invalid', status=400):
    if not ok:
        from desmou.api.workflow import Problem
        raise Problem(status, message)


def checked_text(raw):
    check(len(raw) <= MAX_SOURCE and b'\0' not in raw and raw.strip(), 'text_size')
    return raw.decode('utf-8-sig')


def file_path(item):
    return 'records/' + item + '/lysi/main.md'


def fingerprint(data):
    return hashlib.sha256(data).hexdigest()


class Focus:
    def __init__(self, api, folder=None):
        self.api = api
        self.folder = folder or Path(__file__).resolve().parents[2] / 'collection'
        self.db = api.root / 'private' / 'focus-v1.sqlite3'
        self.lock = threading.RLock()
        self.pending = {}
        self.session = None
        self.config = None

    def load(self):
        if self.config is None:
            path = self.folder / 'index.json'
            cfg = json.loads(path.read_bytes()) if path.is_file() else {'repo': '', 'rows': {}, 'default': 'full'}
            self.repo = cfg['repo']
            self.rows = cfg['rows']
            check(not self.repo or (github.REPO.fullmatch(self.repo) and self.repo.split('/')[1] not in ('.','..')))
            check(cfg['default'] in PRESETS and all(RECORD.fullmatch(k) for k in self.rows))
            self.config = cfg

    def read(self, name, default=None):
        if not self.db.exists():
            return default
        with closing(sqlite3.connect(self.db)) as db:
            row = db.execute('SELECT value FROM local WHERE name=?', (name,)).fetchone()
            return json.loads(row[0]) if row else default

    def save(self, name, value):
        self.db.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute('CREATE TABLE IF NOT EXISTS local(name TEXT PRIMARY KEY,value TEXT NOT NULL)')
            db.execute('INSERT OR REPLACE INTO local VALUES(?,?)', (name, json.dumps(value)))

    def clear_submitted(self, name, expected):
        # A second editor may have saved a newer revision while the preview was open.
        # Compare and delete in a single statement, using the same encoding as save().
        if self.db.exists():
            with closing(sqlite3.connect(self.db)) as db, db:
                db.execute('DELETE FROM local WHERE name=? AND value=?', (name, json.dumps(expected)))

    def preferences(self):
        default = self.config['default']
        return self.read('settings', {'preset': default, 'tools': DEFAULTS[default], 'compact': default != 'full', 'list': default != 'full'})

    def settings(self, q):
        p, tools = q['preset'], q['tools']
        check(p in PRESETS and type(tools) is list and all(t in TOOLS for t in tools))
        check(len(set(tools)) == len(tools) and (bool(tools) or p == 'full') and type(q['compact']) is bool)
        check(type(q.get('list',True)) is bool)
        self.save('settings', dict(preset=p, tools=tools, compact=q['compact'], list=q.get('list',True)))
        if p == 'custom':
            self.save('custom', tools)
        return self.preferences()

    def account(self):
        if self.session:
            return dict(signed_in=True, login=self.session[0], store='session')
        return self.api.credentials.public()

    @property
    def scope(self):
        return 'pack:' + self.repo.lower() + ':'

    def source(self, item):
        local = self.read(self.scope + 'updates', {}).get(item)
        if local:
            return local
        sha = self.rows[item].get('revision')
        if not sha:
            return {'text': '', 'sha': None}
        raw = (self.folder / file_path(item)).read_bytes()
        check(key.git_blob_sha(raw) == sha, 'damaged', 409)
        return {'text': checked_text(raw), 'sha': sha}

    def catalog(self):
        updates = self.read(self.scope + 'updates', {})
        rows = [dict(id=k, title=r['title'], code=r['code'], slot=r['slot'], group=r['group'], label=r['label'],
                     state=r['state'], answer=bool(r.get('revision') or k in updates), changed=k in updates,
                     docs=[dict(label=d['label'], answer=d['answer'], pages=len(d['pages']),
                                pagesOnly=bool(d.get('pagesOnly'))) for d in r['docs']])
                for k, r in self.rows.items()]
        return dict(rows=rows, repo=self.repo, account=self.account() if self.repo else {}, settings=self.preferences(),
                    checked=self.read(self.scope+'checked'), presets=DEFAULTS, custom=self.read('custom'),
                    pins=[k for k in self.read(self.scope+'pins', []) if k in self.rows])

    def document(self, item, q):
        docs = self.rows[item]['docs']
        part, page = q['part'], q['page']
        check(type(part) is int and 0 <= part < len(docs) and type(page) is int)
        doc = docs[part]
        check(re.fullmatch('[a-f0-9]{64}', doc['sha']))
        if page == 0:
            check(not doc.get('pagesOnly'), 'pages_only', 404)
            check(Path(doc['name']).name == doc['name'] and doc['name'].endswith('.pdf'))
            raw = (self.folder / 'records' / item / doc['name']).read_bytes()
            check(fingerprint(raw) == doc['sha'], 'damaged', 409)
            return 'application/pdf', raw
        check(1 <= page <= len(doc['pages']))
        raw = (self.folder / 'previews' / doc['sha'] / (str(page)+'.webp')).read_bytes()
        check(fingerprint(raw) == doc['pages'][page-1], 'damaged', 409)
        return 'image/webp', raw

    def remote(self, client):
        check(self.repo and not self.api.demo, 'no_collection', 403)
        meta = client.repo(self.repo)
        check(meta.get('private') is True and meta['full_name'].lower() == self.repo.lower()
              and meta['default_branch'] == 'main', 'private_only', 403)
        return meta

    def listing(self, client, sha):
        check(sha and model.SHA1.fullmatch(sha), 'moved', 409)
        tree = client.listing(self.repo, sha)
        check(not tree['truncated'], 'partial_tree', 409)
        return {entry['path']: entry['sha'] for entry in tree['entries']}

    def update(self, client):
        sha = client.ref(self.repo, 'main')
        files = self.listing(client, sha)
        updates = self.read(self.scope + 'updates', {})
        changed = []
        fresh = {}
        for item, row in self.rows.items():
            remote = files.get(file_path(item))
            old = updates.get(item, {}).get('sha', row.get('revision'))
            check(remote or not old, 'removed', 409)
            if remote != old:
                changed.append(item)
            if remote and remote != row.get('revision'):
                if remote == old:
                    fresh[item] = updates[item]
                else:
                    raw = client.blob_bytes(self.repo, remote, MAX_SOURCE)
                    fresh[item] = {'sha': remote, 'text': checked_text(raw)}
        check(sha == client.ref(self.repo, 'main'), 'moved', 409)
        self.save(self.scope + 'updates', fresh)
        self.save(self.scope + 'checked', {'sha': sha, 'time': int(time.time())})
        return dict(self.catalog(), updates=changed)

    def roles(self, client, base):
        try:
            return client.roles(self.repo, base)
        except ValueError as exc:
            if str(exc) != 'the repository has no .desmou/roles.json':
                check(False, 'invalid_roles', 409)
            return None

    def ticket(self, q, item):
        check(type(q['text']) is str)
        text = checked_text(q['text'].encode('utf-8'))
        prev = self.source(item)
        number = q.get('number')
        check(number is None or (type(number) is int and 0 < number < 10**9))
        if not number:
            check(q.get('sha') == prev['sha'], 'moved', 409)
            check(text != prev['text'].replace('\r\n', '\n'), 'unchanged', 409)
        else:
            check(type(q['head']) is str and model.SHA1.fullmatch(q['head']))
        check(self.repo, 'no_collection', 409)
        encoded = text.replace('\n','\r\n').encode() if '\r\n' in prev['text'] and '\r' not in text else text.encode()
        checked_text(encoded)
        now = time.monotonic()
        self.pending = {k:v for k,v in self.pending.items() if v['until'] > now}
        check(len(self.pending) < 32, 'preview_limit', 429)
        token = secrets.token_hex(16)
        branch = PREFIX + item + '-' + secrets.token_hex(6)
        self.pending[token] = dict(text=text, encoded=encoded, item=item, sha=q.get('sha'), number=number, head=q.get('head'),
                                   branch=branch, until=now+900, login=self.account().get('login'))
        return dict(ticket=token, path=file_path(item), repo=self.repo, text=text,
                    sha=key.git_blob_sha(encoded), previous=prev['text'])

    def identify(self, pr):
        if (pr['base'] != 'main' or (pr.get('head_repo') or '').lower() != self.repo.lower()
                or not pr['head_ref'].startswith(PREFIX)):
            return None
        match = re.fullmatch(r'solutions/([A-Za-z0-9-]+)-[a-f0-9]{12}', pr['head_ref'])
        if match and match[1] in self.rows:
            return match[1]

    def detail(self, client, number, login, head=None):
        check(type(number) is int and 0 < number < 10**9)
        pr = client.pull(self.repo, number)
        item = self.identify(pr)
        check(item and pr['state']=='open' and not pr['draft'], 'unrelated', 409)
        check(not head or pr['head'] == head, 'moved', 409)
        files = client.files(self.repo, number)
        check(len(files)==1 and files[0]['path']==file_path(item)
              and files[0]['status'] in ('added','modified'), 'unrelated', 409)
        blob = files[0]['blob']
        text = checked_text(client.blob_bytes(self.repo, blob, MAX_SOURCE))
        base = self.listing(client, pr['base_sha']).get(file_path(item))
        old = checked_text(client.blob_bytes(self.repo, base, MAX_SOURCE)) if base else ''
        reviews = client.reviews(self.repo, number)
        roles = self.roles(client, pr['base_sha'])
        evaluation = model.evaluate(pr, reviews, roles) if roles else None
        mine = model.roles_of(roles, login) if roles else []
        check(client.ref(self.repo, pr['head_ref']) == pr['head'], 'moved', 409)
        return dict(item=item, pr=pr, sha=base, text=text, previous=old, reviews=reviews, evaluation=evaluation,
                    roles=mine, owner=login.lower()==pr['author'].lower(), me=login, files=files, rules=roles)

    def send(self, client, login, q):
        token = q['ticket']
        draft = self.pending.get(token)
        check(draft and draft['until'] > time.monotonic(), 'expired', 409)
        check(login == draft['login'] and draft['text'] == q['text'], 'preview_again', 409)
        item, branch, number = draft['item'], draft['branch'], draft['number']
        base = client.ref(self.repo, 'main')
        check(self.listing(client, base).get(file_path(item)) == draft['sha'], 'moved', 409)
        roles = self.roles(client, base)
        check(not roles or model.may_submit(roles, login), 'role', 403)
        parent = base
        if number:
            d = self.detail(client, number, login, draft['head'])
            check(d['owner'] and d['item'] == item and d['text'].encode() != draft['encoded'], 'author', 403)
            branch, parent = d['pr']['head_ref'], d['pr']['head']
        raw = draft['encoded']
        blob = key.git_blob_sha(raw)
        existing = None if number else client.ref(self.repo, branch)
        if existing:
            check(draft.get('created') == existing, 'moved', 409)
        else:
            check(client.blob(self.repo, raw) == blob, 'damaged', 409)
            tree = client.tree(self.repo, client.commit(self.repo, parent)['tree'],
                               [{'path':file_path(item), 'mode':'100644', 'type':'blob', 'sha':blob}])
            commit = client.create_commit(self.repo, 'Solution '+item, tree, [parent])
            draft['created'] = commit
            if number:
                check(client.ref(self.repo, branch) == parent, 'moved', 409)
                client.update_ref(self.repo, branch, commit)
            else:
                client.create_ref(self.repo, branch, commit)
        if not number:
            pulls = client.find_pull(self.repo, self.repo.split('/')[0], branch)
            pr = pulls[0] if pulls else client.create_pull(self.repo, 'Solution '+item, branch, 'main',
                                                            'DesMou · '+file_path(item), False)
            check(pr['head']==draft['created'] and pr['state']=='open', 'moved', 409)
            number = pr['number']
        del self.pending[token]
        self.clear_submitted(self.scope+'draft:'+item+':'+str(draft['number'] or 0),
                             dict(text=draft['text'], sha=draft['sha'], head=draft['head']))
        return {'number':number, 'head':draft['created']}

    def decision(self, client, login, q):
        number, head = q['number'], q['head']
        check(type(head) is str and model.SHA1.fullmatch(head))
        d = self.detail(client, number, login, head)
        check(client.ref(self.repo, 'main') == d['pr']['base_sha'], 'moved', 409)
        if q['op'] == 'merge':
            check(not d['owner'] and 'coordinators' in d['roles'] and d['evaluation']['ready']
                  and d['evaluation']['coordinator'].lower()==login.lower(), 'not_ready', 403)
            result = client.merge(self.repo, number, head)
            check(result.get('merged') is True, 'not_ready', 409)
            return {'merged': True}
        event, body = q['event'], q['body']
        check(event in ('COMMENT','APPROVE','REQUEST_CHANGES') and type(body) is str and len(body)<=4000)
        check(event=='APPROVE' or body.strip(), 'comment_required')
        if event != 'COMMENT':
            check(not d['owner'], 'author', 403)
            check({'coordinators','reviewers'}.intersection(d['roles']), 'role', 403)
        if event == 'APPROVE' and 'coordinators' in d['roles']:
            future = d['reviews'] + [dict(id=0,user=login,state='APPROVED',commit_id=head)]
            result = model.evaluate(d['pr'], future, d['rules'])
            if result['ready'] and result['coordinator'].lower() == login.lower():
                stamp = key.compute(self.repo,number,head,key.content_hash(d['files']),login)
                body += '\n\n' + key.line(stamp,self.repo,number,head)
        client.review(self.repo,number,event,body,head)
        return {'reviewed': True}

    def handle(self, q):
        with self.lock:
            self.load()
            op = q['op']
            if op == 'start':
                return self.catalog()
            if op == 'settings':
                return self.settings(q)
            if op == 'pin':
                item = q['item']
                check(item in self.rows and type(q['on']) is bool)
                pins = [k for k in self.read(self.scope+'pins', []) if k != item and k in self.rows]
                if q['on']:
                    pins.insert(0, item)
                self.save(self.scope+'pins', pins)
                return {'pins': pins}
            if op in ('read','document','preview','draft'):
                item = q['item']
                check(item in self.rows)
                if op == 'document':
                    return self.document(item,q)
                if op == 'preview':
                    return self.ticket(q,item)
                number = q.get('number',0)
                check(type(number) is int and 0 <= number < 10**9)
                name = self.scope+'draft:'+item+':'+str(number)
                if op == 'read':
                    return dict(self.source(item), draft=self.read(name))
                check(q['text'] is None or (type(q['text']) is str and len(q['text'].encode())<=MAX_SOURCE),'text_size')
                self.save(name, dict(text=q['text'],sha=q.get('sha'),head=q.get('head')) if q['text'] is not None else None)
                return {'saved':True}
            check(self.repo and not self.api.demo, 'no_collection', 403)
            if op == 'token':
                token = q['token']
                check(type(token) is str and re.fullmatch(r'(?:gh[pou]|github_pat)_[A-Za-z0-9_]{20,250}',token),'token')
                client = github.Client(token, self.api.http)
                login = client.user()['login']
                check(model.valid_login(login),'token')
                self.remote(client)
                self.session = login,client
                return self.account()
            if op == 'forget':
                self.session = None
                return self.account()
            if self.session:
                login,client = self.session
            else:
                client = self.api.client()
                login = self.account()['login']
            metadata = self.remote(client)
            if op == 'connect':
                base = client.ref(self.repo, 'main')
                rules = self.roles(client, base)
                permissions = metadata.get('permissions') or {}
                return dict(login=login, roles=rules is not None, base=base,
                            assigned=model.roles_of(rules, login) if rules else [],
                            canPush=permissions.get('push'), required=rules['required_reviews'] if rules else None)
            if op == 'update':
                return self.update(client)
            if op == 'queue':
                return {'login':login,'list':[dict(item=self.identify(pr),number=pr['number'],author=pr['author'],
                                                   head=pr['head'],updated=pr.get('updated_at'))
                                              for pr in client.pulls(self.repo) if self.identify(pr) and not pr['draft']]}
            if op == 'detail':
                return self.detail(client,q['number'],login)
            if op == 'send':
                return self.send(client,login,q)
            if op in ('review','merge'):
                return self.decision(client,login,q)
            check(False)

