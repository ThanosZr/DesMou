"""Accountless, read-only public sync. No private library connection."""
from contextlib import closing, contextmanager
from hashlib import sha1, sha256
import http.client
import json
from pathlib import Path
import re
import sqlite3
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, HTTPRedirectHandler, ProxyHandler, build_opener

SOURCES = {'mplas': ('ece-ntua-exam-solutions/Problems-Solutions', None),
           'flow': ('ThanosZr/semmy-flow-map', 'src/data/catalog.ts'),
           'atlas': ('ThanosZr/ece-ntua-exam-atlas', 'data.csv')}
MAX_BYTES = 32 * 1024 * 1024
MAX_ENTRIES = 100000


class IntegrityError(ValueError):
    pass


class Unavailable(OSError):
    pass


def git_hash(data):
    return sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()


def valid_sha(value):
    if not isinstance(value, str) or not re.fullmatch('[0-9a-f]{40}', value):
        raise IntegrityError('invalid git object ID')
    return value


def valid_path(value):
    if not isinstance(value, str) or len(value) > 4096 or '\\' in value or any(ord(c) < 32 or ord(c) == 127 for c in value) or any(p in ('', '.', '..') for p in value.split('/')):
        raise IntegrityError('invalid source path')
    return value


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class PublicTransport:
    def __init__(self, timeout=5, attempts=3):
        self.timeout, self.attempts = timeout, attempts
        self.opener = build_opener(ProxyHandler({}), NoRedirect())
        # Redacted failure category of the last failed attempt (no URL, header or body),
        # reported by the explicit live read-only check; the UI shows a generic message.
        self.failure = None
        self.rate_limit_reset = None

    def _get(self, url, ctx, etag=None, limit=MAX_BYTES):
        # Callers construct URLs exclusively from the fixed source registry.
        headers = {'User-Agent': 'DesMou-public-reader', 'Accept-Encoding': 'identity'}
        if etag:
            headers['If-None-Match'] = etag
        for attempt in range(self.attempts):
            ctx.checkpoint()
            delay = 2 ** attempt
            try:
                with self.opener.open(Request(url, headers=headers, method='GET'), timeout=self.timeout) as response:
                    if response.status != 200 or response.headers.get('Content-Encoding', 'identity') != 'identity':
                        raise IntegrityError('unexpected response encoding/status')
                    result = bytearray()
                    while True:
                        ctx.checkpoint()
                        chunk = response.read(min(65536, limit + 1 - len(result)))
                        if not chunk:
                            break
                        result.extend(chunk)
                        if len(result) > limit:
                            raise IntegrityError('response too large')
                    length = response.headers.get('Content-Length')
                    if length is not None and len(result) != int(length):
                        raise Unavailable('incomplete response')
                    return bytes(result), response.headers.get('ETag')
            except HTTPError as exc:
                code = exc.code
                retry = exc.headers.get('Retry-After', '')
                reset = exc.headers.get('X-RateLimit-Reset', '')
                limited = code == 429 or (code == 403 and (retry or exc.headers.get('X-RateLimit-Remaining') == '0'))
                exc.close()
                if code == 304 and etag:
                    return None, etag
                self.failure = f'http_{code}' + ('_rate_limited' if limited else '')
                self.rate_limit_reset = int(reset) if limited and reset.isdigit() else None
                if not limited and code not in (500, 502, 503, 504):
                    raise Unavailable(f'public source unavailable ({self.failure})') from None
                if limited:
                    delay = max(delay, int(retry) if retry.isdigit() else 0, int(reset)-int(time.time()) if reset.isdigit() else 0)
                    if delay > 10:
                        raise Unavailable(f'public rate limit; retry later ({self.failure})') from None
            except TimeoutError:
                self.failure = 'timeout'
            except URLError as exc:
                self.failure = 'timeout' if isinstance(exc.reason, TimeoutError) else 'network_unreachable'
            except http.client.HTTPException:
                self.failure = 'http_protocol_error'
            except Unavailable:
                self.failure = 'incomplete_response'
            if attempt + 1 < self.attempts:
                ctx.wait(delay)
        raise Unavailable(f'public read exhausted ({self.failure})')

    def head(self, kind, ctx, etag=None):
        repo = SOURCES[kind][0]
        raw, tag = self._get(f'https://api.github.com/repos/{repo}/commits/main', ctx, etag)
        if raw is None:
            return None
        obj = json.loads(raw)
        return {'commit': valid_sha(obj['sha']), 'tree': valid_sha(obj['commit']['tree']['sha']), 'etag': tag}

    def tree(self, kind, tree, ctx):
        repo = SOURCES[kind][0]
        def request(sha, recursive=False):
            url = f'https://api.github.com/repos/{repo}/git/trees/{valid_sha(sha)}'
            raw, _ = self._get(url + ('?recursive=1' if recursive else ''), ctx)
            obj = json.loads(raw)
            if obj['sha'] != sha or type(obj['truncated']) is not bool:
                raise IntegrityError('wrong tree response')
            return obj
        obj = request(tree, True)
        entries = []
        if not obj['truncated']:
            entries = obj['tree']
        else:
            pending = [('', tree)]
            while pending:
                prefix, sha = pending.pop()
                node = request(sha)
                if node['truncated']:
                    raise IntegrityError('incomplete subtree')
                for entry in node['tree']:
                    path = prefix + valid_path(entry['path'])
                    if '/' in entry['path'] or len(path) > 4096:
                        raise IntegrityError('invalid subtree path')
                    entries.append(dict(entry, path=path))
                    if entry['type'] == 'tree':
                        pending.append((path+'/', valid_sha(entry['sha'])))
                    if len(entries) > MAX_ENTRIES:
                        raise IntegrityError('tree entry limit')
        if len(entries) > MAX_ENTRIES:
            raise IntegrityError('tree entry limit')
        seen = set()
        out = []
        for e in entries:
            path = valid_path(e['path'])
            if path in seen:
                raise IntegrityError('duplicate source path')
            seen.add(path)
            sha = valid_sha(e['sha'])
            mode = e['mode']
            if (e['type'], mode) not in {('blob','100644'), ('blob','100755'), ('tree','040000')}:
                continue  # Never fetch symlinks or submodules.
            size = e.get('size')
            if e['type'] == 'blob' and (type(size) is not int or size < 0):
                raise IntegrityError('invalid source size')
            out.append({'path':path, 'type':e['type'], 'sha':sha, 'size':size, 'mode':mode})
        return sorted(out, key=lambda e: e['path'])

    def blob(self, kind, commit, entry, ctx):
        repo = SOURCES[kind][0]
        path = valid_path(entry['path'])
        size = entry['size']
        if entry['type'] != 'blob' or type(size) is not int or not 0 <= size <= MAX_BYTES:
            raise IntegrityError('unsupported blob size/type')
        url = f'https://raw.githubusercontent.com/{repo}/{valid_sha(commit)}/{quote(path, safe="/")}'
        data, _ = self._get(url, ctx, limit=size)
        if len(data) != size or git_hash(data) != valid_sha(entry['sha']):
            raise IntegrityError('blob checksum mismatch')
        return data


class PublicCache:
    """Separate SQLite database; complete blobs and manifest heads are atomic."""
    def __init__(self, workspace_root):
        # None is the account's default data root, as for every other store (D201: a normal
        # launch passes None, and Path(None) failed the course folders with a 400).
        if workspace_root is None:
            from desmou.library import default_root
            workspace_root = default_root()
        root = Path(workspace_root).absolute()
        self.directory = root / 'cache'
        if any(p.is_symlink() for p in (self.directory, *self.directory.parents)):
            raise ValueError('unsafe cache directory')
        self.directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.path = self.directory / 'public-v1.sqlite3'
        if self.path.is_symlink() or (self.path.exists() and not self.path.is_file()):
            raise ValueError('unsafe cache file')
        with self.db() as db:
            db.executescript('CREATE TABLE IF NOT EXISTS blobs (sha TEXT PRIMARY KEY, digest TEXT NOT NULL, data BLOB NOT NULL); CREATE TABLE IF NOT EXISTS snapshots (id TEXT PRIMARY KEY, data TEXT NOT NULL); CREATE TABLE IF NOT EXISTS current (slot INTEGER PRIMARY KEY CHECK(slot=1), id TEXT NOT NULL REFERENCES snapshots(id));')

    @contextmanager
    def db(self):
        with closing(sqlite3.connect(self.path, timeout=2)) as db:
            db.execute('PRAGMA foreign_keys=ON')
            db.execute('PRAGMA trusted_schema=OFF')
            db.execute('PRAGMA max_page_count=131072')
            with db:
                yield db

    def head(self):
        with self.db() as db:
            row = db.execute('SELECT s.id,s.data FROM current c JOIN snapshots s USING(id)').fetchone()
        return self.decode(row) if row else (None, None)

    def snapshot(self, sid):
        with self.db() as db:
            row = db.execute('SELECT id,data FROM snapshots WHERE id=?', (sid,)).fetchone()
        if not row:
            raise KeyError('unknown source snapshot')
        return self.decode(row)[1]

    @staticmethod
    def decode(row):
        if sha256(row[1].encode()).hexdigest() != row[0]:
            raise IntegrityError('manifest checksum mismatch')
        return row[0], json.loads(row[1])

    def publish(self, expected, manifest, ctx):
        data = json.dumps(manifest, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
        sid = sha256(data.encode()).hexdigest()
        with self.db() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT id FROM current').fetchone()
            if (row[0] if row else None) != expected:
                raise IntegrityError('source head changed concurrently')
            db.execute('INSERT OR IGNORE INTO snapshots VALUES (?,?)', (sid,data))
            db.execute('INSERT INTO current VALUES (1,?) ON CONFLICT(slot) DO UPDATE SET id=excluded.id', (sid,))
            ctx.commit(db.commit)
        return sid

    def get(self, sha):
        with self.db() as db:
            row = db.execute('SELECT digest,data FROM blobs WHERE sha=?', (valid_sha(sha),)).fetchone()
        if not row:
            return None
        digest, data = row
        if sha256(data).hexdigest() != digest or git_hash(data) != sha:
            raise IntegrityError('cached blob corrupt')
        return data

    def shas(self):
        """The Git blob SHAs the cache holds (not verified: get() verifies when it reads)."""
        with self.db() as db:
            return {row[0] for row in db.execute('SELECT sha FROM blobs')}

    def put(self, sha, data, ctx):
        if len(data) > MAX_BYTES or git_hash(data) != valid_sha(sha):
            raise IntegrityError('blob checksum mismatch')
        with self.db() as db:
            db.execute('INSERT OR IGNORE INTO blobs VALUES (?,?,?)', (sha, sha256(data).hexdigest(), data))
            ctx.checkpoint()
        return self.get(sha)


class SyncService:
    def __init__(self, workspace_root, transport=None):
        self.cache = PublicCache(workspace_root)
        self._transport = transport

    @property
    def transport(self):
        # Cached reads must not initialize the HTTPS opener or TLS trust store.
        if self._transport is None:
            self._transport = PublicTransport()
        return self._transport

    def _bytes(self, kind, source, entry, ctx):
        data = self.cache.get(entry['sha'])
        if data is None:
            data = self.transport.blob(kind, source['commit'], entry, ctx)
            data = self.cache.put(entry['sha'], data, ctx)
        if len(data) != entry['size']:
            raise IntegrityError('cached size mismatch')
        return data

    def catalogue(self, manifest):
        from desmou.catalogue.model import Source
        from desmou.catalogue.ntua import reconcile
        def source(kind, locator):
            return Source(kind, 'https://github.com/'+SOURCES[kind][0], manifest[kind]['commit'], locator)
        def read(kind):
            path = SOURCES[kind][1]
            entry = next(e for e in manifest[kind]['entries'] if e['path'] == path and e['type'] == 'blob')
            data = self.cache.get(entry['sha'])
            if data is None or len(data) != entry['size']:
                raise IntegrityError('missing catalogue bytes')
            return data.decode('utf-8')
        return reconcile({'truncated':False,'tree':manifest['mplas']['entries']}, read('flow'), read('atlas'), source('mplas','tree'), source('flow',SOURCES['flow'][1]), source('atlas',SOURCES['atlas'][1]))

    def sync(self, payload, ctx, *, allow_offline=True):
        if payload != {}:
            raise ValueError('sync accepts no private payload')
        sid, old = self.cache.head()
        manifest = {}
        try:
            for index, (kind, (_, path)) in enumerate(SOURCES.items()):
                previous = (old or {}).get(kind)
                head = self.transport.head(kind, ctx, previous.get('etag') if previous else None)
                if head is None or (previous and head['commit'] == previous['commit'] and head['tree'] == previous['tree']):
                    if previous is None:
                        raise IntegrityError('no previous manifest')
                    head = dict(previous, etag=head['etag'] if head else previous['etag'])
                else:
                    head['entries'] = self.transport.tree(kind, head['tree'], ctx)
                    if path:
                        head['entries'] = [e for e in head['entries'] if e['path'] == path and e['type'] == 'blob']
                if path:
                    if len(head['entries']) != 1:
                        raise IntegrityError('missing approved source file')
                    self._bytes(kind, head, head['entries'][0], ctx)
                manifest[kind] = head
                ctx.checkpoint((index+1)*25)
        except Unavailable:
            if old is None or not allow_offline:
                raise
            self.catalogue(old)
            return {'snapshot':sid, 'offline':True}
        cat, exams, folders, artifacts, _ = self.catalogue(manifest)
        ctx.checkpoint(90)
        new = self.cache.publish(sid, manifest, ctx)
        return {'snapshot':new, 'offline':False, 'courses':len(cat.courses), 'exams':len(exams), 'folders':len(folders), 'artifacts':len(artifacts)}

    def download(self, payload, ctx):
        if set(payload) != {'snapshot','path'}:
            raise ValueError('download requires explicit public selection')
        manifest = self.cache.snapshot(payload['snapshot'])
        source = manifest['mplas']
        path = valid_path(payload['path'])
        _, _, _, artifacts, _ = self.catalogue(manifest)
        if not any(a.path == path for a in artifacts):
            raise ValueError('not a catalogue artifact')
        entry = next(e for e in source['entries'] if e['path'] == path and e['type'] == 'blob')
        data = self._bytes('mplas', source, entry, ctx)
        return {'blob':entry['sha'], 'size':len(data)}

    def handlers(self):
        return {'public-sync':self.sync, 'public-download':self.download}


def public_handlers(workspace_root=None):
    """Lazy registration: no disk access or network until an explicit job."""
    def service():
        if workspace_root is None:
            from desmou.library import default_root
            return SyncService(default_root())
        return SyncService(workspace_root)
    return {'public-sync': lambda payload, ctx: service().sync(payload, ctx),
            'public-download': lambda payload, ctx: service().download(payload, ctx)}
