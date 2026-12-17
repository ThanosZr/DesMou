"""Private, offline SQLite library; no UI, network or publication side effects."""
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory
from uuid import uuid4

from desmou import legacy, portable
from .records import FIELDS, encode, ident

SCHEMA_VERSION = 2
APPLICATION_ID = 0x4D415256
MIGRATIONS = {
    1: (
        'CREATE TABLE revisions (seq INTEGER PRIMARY KEY, kind TEXT NOT NULL, entity_id TEXT NOT NULL, revision TEXT NOT NULL UNIQUE, parent TEXT REFERENCES revisions(revision), data TEXT, created_at TEXT NOT NULL)',
        'CREATE TABLE heads (kind TEXT NOT NULL, entity_id TEXT NOT NULL, revision TEXT NOT NULL REFERENCES revisions(revision), PRIMARY KEY(kind, entity_id))',
        'CREATE INDEX revision_history ON revisions(kind, entity_id, seq)',
    ),
    2: (
        'CREATE TABLE favorite_links (favorite_id TEXT NOT NULL, target_kind TEXT NOT NULL, target_id TEXT NOT NULL, PRIMARY KEY(favorite_id, target_kind, target_id), FOREIGN KEY(target_kind,target_id) REFERENCES heads(kind,entity_id))',
        'CREATE INDEX favorite_target ON favorite_links(target_kind,target_id,favorite_id)',
        'CREATE TABLE portable_imports (bundle_id TEXT NOT NULL, revision TEXT NOT NULL, parent TEXT, data BLOB NOT NULL, PRIMARY KEY(bundle_id,revision))',
        'CREATE TABLE portable_heads (bundle_id TEXT PRIMARY KEY, revision TEXT NOT NULL, FOREIGN KEY(bundle_id,revision) REFERENCES portable_imports(bundle_id,revision))',
    ),
}


class RevisionConflict(ValueError):
    """Expected head does not match; caller must explicitly resolve."""


def now():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def default_root():
    if sys.platform == 'win32':
        base = Path(os.environ.get('LOCALAPPDATA') or Path.home() / 'AppData' / 'Local')
    elif sys.platform == 'darwin':
        base = Path.home() / 'Library' / 'Application Support'
    else:
        candidate = Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local' / 'share')
        base = candidate if candidate.is_absolute() else Path.home() / '.local' / 'share'
    return legacy.data_folder(base)  # D330, D378: moved once, on first use, from the earlier folders


@dataclass(frozen=True)
class WorkspacePaths:
    root: Path

    @property
    def private(self): return self.root / 'private'

    @property
    def public_cache(self): return self.root / 'cache'

    @property
    def portable(self): return self.root / 'portable'

    @property
    def community(self): return self.root / 'community'

    @property
    def database(self): return self.private / 'library.sqlite3'


def directory(path):
    path.mkdir(mode=0o700, parents=True, exist_ok=True)
    if path.is_symlink() or not path.is_dir():
        raise ValueError('unsafe workspace directory')


def regular(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError('unsafe database file')


def new_file(path):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    os.close(fd)


def connect(path, readonly=False):
    regular(path)
    target = path.absolute().as_uri() + '?mode=ro' if readonly else str(path)
    db = sqlite3.connect(target, uri=readonly, timeout=5, isolation_level=None)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    db.execute('PRAGMA trusted_schema=OFF')
    db.execute('PRAGMA busy_timeout=5000')
    return db


@contextmanager
def transaction(db):
    db.execute('BEGIN IMMEDIATE')
    try:
        yield
        db.commit()
    except BaseException:
        db.rollback()
        raise


def migrate(db, target=SCHEMA_VERSION):
    with transaction(db):
        version = db.execute('PRAGMA user_version').fetchone()[0]
        app = db.execute('PRAGMA application_id').fetchone()[0]
        if not 0 <= version <= target <= SCHEMA_VERSION or app != (APPLICATION_ID if version else 0):
            raise ValueError('unsupported library schema')
        if not version and db.execute("SELECT 1 FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'").fetchone():
            raise ValueError('not an empty DesMou database')
        for number in range(version + 1, target + 1):
            for sql in MIGRATIONS[number]:
                db.execute(sql)
            if number == 2:
                for row in db.execute("SELECT h.entity_id,r.data FROM heads h JOIN revisions r USING(revision) WHERE h.kind='favorite' AND r.data IS NOT NULL"):
                    link_favorite(db, row['entity_id'], json.loads(row['data']))
            db.execute(f'PRAGMA user_version={number}')
        db.execute(f'PRAGMA application_id={APPLICATION_ID}')


def check(db):
    if db.execute('PRAGMA application_id').fetchone()[0] != APPLICATION_ID or not 1 <= db.execute('PRAGMA user_version').fetchone()[0] <= SCHEMA_VERSION:
        raise ValueError('unsupported backup schema')
    if db.execute('PRAGMA integrity_check').fetchone()[0] != 'ok' or db.execute('PRAGMA foreign_key_check').fetchone():
        raise ValueError('invalid backup integrity')
    # Backups are local DesMou files, not arbitrary SQLite imports. Reject added
    # executable schema objects and unexpected table/index definitions.
    version = db.execute('PRAGMA user_version').fetchone()[0]
    expected = {('table', 'revisions'), ('table', 'heads'), ('index', 'revision_history')}
    if version >= 2:
        expected |= {('table', 'favorite_links'), ('index', 'favorite_target'), ('table', 'portable_imports'), ('table', 'portable_heads')}
    actual = {(r['type'], r['name']) for r in db.execute("SELECT type,name FROM sqlite_master WHERE name NOT LIKE 'sqlite_%'")}
    if actual != expected:
        raise ValueError('unexpected backup schema objects')
    # Foreign keys alone cannot tell whether a head points to a different
    # problem, or whether a cleared answer has become current again.
    if db.execute('SELECT 1 FROM heads h JOIN revisions r USING(revision) '
                  'WHERE h.kind != r.kind OR h.entity_id != r.entity_id LIMIT 1').fetchone():
        raise ValueError('inconsistent backup head')
    if db.execute('SELECT 1 FROM (SELECT kind,entity_id,MAX(seq) AS latest FROM revisions '
                  'GROUP BY kind,entity_id) AS v LEFT JOIN heads h USING(kind,entity_id) '
                  'LEFT JOIN revisions r ON r.revision=h.revision '
                  'WHERE r.seq IS NULL OR r.seq != v.latest LIMIT 1').fetchone():
        raise ValueError('missing or superseded backup head')
    for row in db.execute("SELECT h.kind,h.entity_id,r.data FROM heads h JOIN revisions r USING(revision) "
                          "WHERE h.kind IN ('study','study_page','study_figures') AND r.data IS NOT NULL"):
        encode(row['kind'], row['entity_id'], json.loads(row['data']))


@dataclass(frozen=True)
class Revision:
    kind: str
    entity_id: str
    revision: str
    parent: str | None
    value: dict | None
    created_at: str


@dataclass(frozen=True)
class Change:
    kind: str
    entity_id: str
    value: dict | None
    expected: str | None = None


def record(row):
    if row is None:
        return None
    return Revision(row['kind'], row['entity_id'], row['revision'], row['parent'], None if row['data'] is None else json.loads(row['data']), row['created_at'])


def _has_json(db):
    try:
        db.execute("SELECT json_extract('{}', '$.seen'), json_array_length('[]'), json_type('{}')").fetchone()
        return True
    except sqlite3.OperationalError as error:
        if 'no such function' not in str(error):
            raise
        return False


def head(db, kind, entity_id):
    return db.execute('SELECT r.* FROM heads h JOIN revisions r USING(revision) WHERE h.kind=? AND h.entity_id=?', (kind, entity_id)).fetchone()


def link_favorite(db, entity_id, value):
    db.execute('DELETE FROM favorite_links WHERE favorite_id=?', (entity_id,))
    if value:
        for kind in ('collection', 'tag'):
            for target in value[kind + '_ids']:
                r = head(db, kind, target)
                if r is None or r['data'] is None:
                    raise ValueError('unknown favorite category or tag')
                db.execute('INSERT INTO favorite_links VALUES (?,?,?)', (entity_id, kind, target))


_STUDY_COLUMNS = """
    r.entity_id, r.revision, json_extract(r.data,'$.repo') AS repo,
    json_extract(r.data,'$.path') AS path, json_extract(r.data,'$.sha') AS sha,
    json_extract(r.data,'$.figure_set') AS figure_set,
    json_extract(r.data,'$.seen') AS seen, json_array_length(r.data,'$.notes') AS notes,
    json_type(r.data,'$.attempt') IS NOT NULL AS draft,
    coalesce(json_array_length(r.data,'$.done'),0) AS done
"""


def _study_metadata(row):
    """Equivalent projection for SQLite builds without JSON support."""
    data = json.loads(row['data'])
    return dict(entity_id=row['entity_id'], revision=row['revision'], repo=data['repo'], path=data['path'],
                sha=data['sha'], title=data['title'], figure_set=data.get('figure_set'), seen=data['seen'], notes=len(data['notes']),
                draft='attempt' in data, done=len(data.get('done', [])))


class Library:
    def __init__(self, root=None):
        self.paths = WorkspacePaths(Path(root if root is not None else default_root()).absolute())
        directory(self.paths.root); directory(self.paths.private)
        try:
            new_file(self.paths.database)
        except FileExistsError:
            pass
        with closing(connect(self.paths.database)) as db:
            migrate(db)
            db.execute('PRAGMA journal_mode=WAL')

    def get(self, kind, entity_id):
        with closing(connect(self.paths.database)) as db:
            return record(head(db, kind, entity_id))

    @contextmanager
    def current(self, kind):
        '''Stream current values in stable ID order under one SQLite read snapshot.'''
        # mode=ro on a WAL database can leave -wal and -shm files after the
        # last reader closes. Keep the normal connection lifecycle of list().
        with closing(connect(self.paths.database)) as db:
            db.execute('PRAGMA query_only=ON')
            rows = db.execute('SELECT r.* FROM heads h JOIN revisions r USING(revision) '
                              'WHERE h.kind=? AND r.data IS NOT NULL ORDER BY h.entity_id', (kind,))
            yield (record(row) for row in rows)

    @contextmanager
    def study_manifests(self, before):
        """One snapshot of live pairs. Never select, sort or decode private study bodies."""
        with closing(connect(self.paths.database)) as db:
            db.execute('PRAGMA query_only=ON')
            rows = db.execute("""
                SELECT h.entity_id, s.seq, s.revision, s.created_at, f.data
                FROM heads h JOIN revisions f ON f.revision=h.revision
                JOIN heads a ON a.kind='study' AND a.entity_id=h.entity_id
                JOIN revisions s ON s.revision=a.revision
                WHERE h.kind='study_figures' AND s.seq<? AND s.data IS NOT NULL AND f.data IS NOT NULL
            """, (before or 2**63-1,))
            yield ((row, json.loads(row['data'])['items']) for row in rows)

    @contextmanager
    def study_summaries(self, source):
        """Read the anchor and summaries from one snapshot. Never sort private bodies."""
        with closing(connect(self.paths.database)) as db:
            db.execute('PRAGMA query_only=ON')
            db.execute('BEGIN')
            projected = _has_json(db)
            heads = (" FROM heads h JOIN revisions r USING(revision) "
                     "WHERE h.kind='study' AND r.data IS NOT NULL")
            if isinstance(source, str):
                columns = "json_extract(r.data,'$.repo') AS repo, json_extract(r.data,'$.path') AS path"
                row = db.execute('SELECT ' + (columns if projected else 'r.data') + heads +
                                 ' AND h.entity_id=?', (source,)).fetchone()
                if row is None:
                    raise KeyError('study')
                source = row if projected else json.loads(row['data'])
            if not projected:
                # System SQLite without the optional JSON functions.
                rows = db.execute('SELECT r.*' + heads + ' ORDER BY h.entity_id')
                yield source, map(_study_metadata, rows)
                return
            yield source, db.execute("SELECT " + _STUDY_COLUMNS + heads + ' ORDER BY h.entity_id')

    def recent_studies(self, before=None):
        """One metadata-only page ordered by local revision sequence, including untouched studies."""
        if before is not None and (type(before) is not int or not 0 < before < 2**63):
            raise ValueError('invalid library cursor')
        with closing(connect(self.paths.database, readonly=True)) as db:
            projected = _has_json(db)
            columns = (_STUDY_COLUMNS + ", json_extract(r.data,'$.title') AS title"
                       if projected else 'r.entity_id, r.revision, r.data')
            # Keep bodies out of the sort. The extra row is only a continuation signal.
            rows = db.execute("SELECT r.seq, r.created_at, " + columns + """
                FROM revisions r WHERE r.seq IN (
                    SELECT r.seq FROM revisions r JOIN heads h USING(revision)
                    WHERE h.kind='study' AND r.data IS NOT NULL AND r.seq<?
                    ORDER BY r.seq DESC LIMIT 17)
                ORDER BY r.seq DESC""", (before or 2**63-1,))
            items = []
            cursor = None
            for row in rows:
                if len(items) == 16:
                    return {'items': items, 'next': cursor}
                meta = row if projected else _study_metadata(row)
                fields = ('repo', 'path', 'sha', 'title', 'notes', 'done')
                items.append(dict(id=row['entity_id'], revision=row['revision'], updated=row['created_at'],
                                  draft=bool(meta['draft']), **{k: meta[k] for k in fields}))
                if meta['figure_set']:
                    items[-1]['figure_set'] = meta['figure_set']
                cursor = row['seq']
            return {'items': items, 'next': None}

    def list(self, kind):
        with self.current(kind) as rows:
            return list(rows)

    def page(self, kind, before=None, limit=64, *, project=None):
        """Recent current records, with a bounded keyset page; no schema or startup index."""
        if kind not in FIELDS or type(limit) is not int or not 1 <= limit <= 64:
            raise ValueError('invalid library page')
        if before is not None and (type(before) is not int or not 0 < before < 2**63):
            raise ValueError('invalid library cursor')
        with closing(connect(self.paths.database, readonly=True)) as db:
            # Sort just sequence numbers. Carrying large note bodies through
            # the temporary sort can spill to disk before we know the page.
            rows = db.execute('SELECT * FROM revisions WHERE seq IN ('
                              'SELECT r.seq FROM revisions r JOIN heads h USING(revision) '
                              'WHERE h.kind=? AND r.data IS NOT NULL AND r.seq<? '
                              'ORDER BY r.seq DESC LIMIT ?) ORDER BY seq DESC',
                              (kind, before or 2**63-1, limit+1))
            out = []
            for row in rows:
                if len(out) == limit:
                    return out, True
                item = record(row)
                out.append((row['seq'], item if project is None else project(item)))
            return out, False

    def history(self, kind, entity_id):
        with closing(connect(self.paths.database)) as db:
            return [record(r) for r in db.execute('SELECT * FROM revisions WHERE kind=? AND entity_id=? ORDER BY seq', (kind, entity_id))]

    def save(self, kind, entity_id, value, expected=None):
        return self.apply([Change(kind, entity_id, value, expected)])[0]

    def apply(self, changes):
        changes = tuple(changes)
        if not 1 <= len(changes) <= 1000 or len({(c.kind, c.entity_id) for c in changes}) != len(changes):
            raise ValueError('invalid change batch')
        prepared = []
        for c in changes:
            ident(c.entity_id)
            if c.kind not in FIELDS:
                raise ValueError('unknown private record kind')
            data = None if c.value is None else encode(c.kind, c.entity_id, c.value)
            prepared.append((c, data))
        if sum(len(data.encode('utf-8')) for _, data in prepared if data is not None) > 8 * 1024 * 1024:
            raise ValueError('private change batch too large')
        with closing(connect(self.paths.database)) as db, transaction(db):
            result = []
            for c, data in prepared:
                old = head(db, c.kind, c.entity_id)
                if (old['revision'] if old else None) != c.expected:
                    raise RevisionConflict('private revision conflict')
                if old is None and data is None:
                    raise ValueError('cannot delete missing record')
                if old is not None and old['data'] == data:
                    result.append(record(old)); continue
                revision = str(uuid4())
                db.execute('INSERT INTO revisions(kind,entity_id,revision,parent,data,created_at) VALUES (?,?,?,?,?,?)', (c.kind,c.entity_id,revision,c.expected,data,now()))
                db.execute('INSERT INTO heads VALUES (?,?,?) ON CONFLICT(kind,entity_id) DO UPDATE SET revision=excluded.revision', (c.kind,c.entity_id,revision))
                result.append(record(head(db,c.kind,c.entity_id)))
            for c, data in prepared:
                if c.kind == 'favorite':
                    link_favorite(db, c.entity_id, None if data is None else json.loads(data))
            if db.execute('SELECT 1 FROM favorite_links l JOIN heads h ON h.kind=l.target_kind AND h.entity_id=l.target_id JOIN revisions r USING(revision) WHERE r.data IS NULL LIMIT 1').fetchone():
                raise ValueError('favorite category or tag is still in use')
            return result

    def favorites(self, collection=None, tag=None):
        sql = "SELECT r.* FROM heads h JOIN revisions r USING(revision) WHERE h.kind='favorite' AND r.data IS NOT NULL"
        args = []
        for kind, value in (('collection',collection), ('tag',tag)):
            if value is not None:
                sql += ' AND EXISTS (SELECT 1 FROM favorite_links l WHERE l.favorite_id=h.entity_id AND l.target_kind=? AND l.target_id=?)'
                args.extend((kind, value))
        with closing(connect(self.paths.database)) as db:
            return [record(r) for r in db.execute(sql + ' ORDER BY h.entity_id', args)]

    def stage_portable(self, data):
        """Store validated canonical bytes locally; never apply to live private records."""
        b = portable.loads(data); data = portable.dumps(b)
        key = (b['bundle_id'], b['revision'])
        with closing(connect(self.paths.database)) as db, transaction(db):
            old = db.execute('SELECT data FROM portable_imports WHERE bundle_id=? AND revision=?', key).fetchone()
            if old:
                if old['data'] != data:
                    raise RevisionConflict('portable revision has different content')
                return 'duplicate'
            db.execute('INSERT INTO portable_imports VALUES (?,?,?,?)', (*key,b['parent_revision'],data))
            active = db.execute('SELECT revision FROM portable_heads WHERE bundle_id=?', key[:1]).fetchone()
            current = active[0] if active else None
            if current != b['parent_revision']:
                return 'conflict'
            return 'ready'

    def accept_portable(self, bundle_id, revision, expected=None):
        """Advance staged snapshot lineage only. No planner merge or implicit deletion."""
        with closing(connect(self.paths.database)) as db, transaction(db):
            row = db.execute('SELECT parent FROM portable_imports WHERE bundle_id=? AND revision=?', (bundle_id,revision)).fetchone()
            active = db.execute('SELECT revision FROM portable_heads WHERE bundle_id=?', (bundle_id,)).fetchone()
            current = active[0] if active else None
            if row is None or current != expected or row['parent'] != current:
                raise RevisionConflict('portable ancestry conflict')
            db.execute('INSERT INTO portable_heads VALUES (?,?) ON CONFLICT(bundle_id) DO UPDATE SET revision=excluded.revision', (bundle_id,revision))

    def portable_snapshot(self, bundle_id, revision=None):
        with closing(connect(self.paths.database)) as db:
            if revision is None:
                row = db.execute('SELECT i.data FROM portable_heads h JOIN portable_imports i USING(bundle_id,revision) WHERE h.bundle_id=?', (bundle_id,)).fetchone()
            else:
                row = db.execute('SELECT data FROM portable_imports WHERE bundle_id=? AND revision=?', (bundle_id,revision)).fetchone()
            return row[0] if row else None

    def backup(self):
        return self.backup_existing(self.paths.root)

    @staticmethod
    def backup_existing(root):
        """Open an existing workspace read-only, without initialization or migration."""
        paths = WorkspacePaths(Path(root).absolute())
        if paths.root.is_symlink() or paths.private.is_symlink():
            raise ValueError('unsafe workspace')
        regular(paths.database)
        folder = paths.private / 'backups'; directory(folder)
        final = folder / (str(uuid4()) + '.sqlite3'); temp = final.with_suffix('.tmp')
        new_file(temp)
        try:
            with closing(connect(paths.database, True)) as source, closing(connect(temp)) as dest:
                source.backup(dest, pages=256, sleep=0.01)
                # A standalone snapshot must not depend on writable WAL sidecars.
                dest.execute('PRAGMA journal_mode=DELETE')
                check(dest)
            os.replace(temp, final)
            return final
        finally:
            temp.unlink(missing_ok=True)

    @classmethod
    def restore(cls, backup, root):
        """Recover into a new, nonexisting workspace; never overwrite active data."""
        source_path = Path(backup).absolute(); root = Path(root).absolute()
        with closing(connect(source_path, True)) as source:
            check(source)
            if root.exists() or root.is_symlink():
                raise FileExistsError(root)
            root.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            with TemporaryDirectory(prefix='.desmou-restore-', dir=root.parent) as stage:
                staged = WorkspacePaths(Path(stage))
                directory(staged.private)
                new_file(staged.database)
                with closing(connect(staged.database)) as dest:
                    source.backup(dest, pages=256, sleep=0.01)
                    check(dest)
                    migrate(dest)
                    dest.execute('PRAGMA journal_mode=DELETE')
                # Reserve the destination only after a successful copy and migration.
                # Never replace an existing workspace, even if it appeared mid-copy.
                root.mkdir(mode=0o700, exist_ok=False)
                try:
                    staged.private.rename(WorkspacePaths(root).private)
                except OSError:
                    if not any(root.iterdir()):
                        root.rmdir()
                    raise
        return cls(root)
