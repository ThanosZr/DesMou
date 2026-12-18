"""Opt-in public reading copies. No credentials, study records or PR material."""
from contextlib import closing, contextmanager
import hashlib
import json
import re
import sqlite3

from desmou.documents import IMAGE_MAGIC
from desmou.library import directory, RevisionConflict
from desmou.workflow import package, published
from desmou.workflow.key import git_blob_sha


MAX_SELECTIONS = 24
MAX_BYTES = 128 * 1024 * 1024


class Full(Exception):
    pass


def plan(exam, solution):
    """Bind both representations, every listed figure and the shared statement to one version."""
    parts = []
    for item in published.representations(solution):
        parts.append(item)
        parts.extend(published.figure_files(item))
    if exam.get('statement'):
        parts.append(exam['statement'])
    parts.sort(key=lambda f: f['path'])
    rows = [(p['path'], p['size'], p['sha']) for p in parts]
    version = hashlib.sha256(json.dumps(rows, separators=(',', ':')).encode()).hexdigest()
    # The key remains stable if a PDF is added to a Markdown-only solution.
    key = solution['path'].removesuffix('/main.md').removesuffix('.pdf')
    size = sum(p['size'] for p in parts)
    valid = (len(parts) <= package.MAX_FILES and size <= package.MAX_TOTAL
             and len({p['path'] for p in parts}) == len(parts)
             and all(0 < p['size'] <= limit(p) for p in parts))
    return key, parts, dict(version=version, count=len(parts), size=size, allowed=valid)


def limit(item):
    return package.MAX_MARKDOWN if item['path'].endswith('/main.md') else package.MAX_FILE


def verify(item, data):
    if (type(data) is not bytes or not 0 < len(data) == item['size'] <= limit(item)
            or git_blob_sha(data) != item['sha']):
        raise ValueError('bad reading copy')
    if item['path'].endswith('/main.md'):
        package.markdown_text(data)
    elif item['path'].endswith('.pdf'):
        if not re.match(br'%PDF-[12]\.[0-9]', data):
            raise ValueError('invalid PDF')
    elif not any(data.startswith(magic) for magic, ext in IMAGE_MAGIC if ext != '.pdf'):
        raise ValueError('invalid image')
    return data


class ReadingCopies:
    """One local transaction per selection. Never evict another selection to fit a download."""

    def __init__(self, root):
        self.path = root / 'community' / 'reading.sqlite3'

    @contextmanager
    def connect(self, write=False):
        path = self.path
        if path.parent.is_symlink() or path.is_symlink():
            raise ValueError('invalid reading store')
        if write:
            directory(path.parent)
            if not path.exists():
                try:
                    path.touch(mode=0o600, exist_ok=False)
                except FileExistsError:
                    pass
            if path.is_symlink() or not path.is_file():
                raise ValueError('invalid reading store')
        mode = 'rwc' if write else 'ro'
        with closing(sqlite3.connect(path.absolute().as_uri() + '?mode=' + mode,
                                    uri=True, timeout=2)) as db:
            db.execute('PRAGMA trusted_schema=OFF')
            if write:
                db.execute('BEGIN IMMEDIATE')
                db.execute('CREATE TABLE IF NOT EXISTS selections (repo TEXT, source TEXT, version TEXT, '
                           'PRIMARY KEY(repo,source))')
                db.execute('CREATE TABLE IF NOT EXISTS parts (repo TEXT, source TEXT, path TEXT, '
                           'blob TEXT, digest BLOB, data BLOB, PRIMARY KEY(repo,source,path))')
                db.execute('CREATE TABLE IF NOT EXISTS boards (repo TEXT PRIMARY KEY, listing BLOB NOT NULL)')
            yield db
            if write:
                db.commit()

    def index(self, repo):
        if not self.path.is_file():
            return {}
        with self.connect() as db:
            return dict(db.execute('SELECT source,version FROM selections WHERE repo=? LIMIT ?',
                                   (repo, MAX_SELECTIONS)))

    def retain_board(self, repo, listing):
        # Only repositories with a current selection can occupy a slot.
        with self.connect(write=True) as db:
            if db.execute('SELECT 1 FROM selections WHERE repo=? LIMIT 1', (repo,)).fetchone():
                db.execute('INSERT OR REPLACE INTO boards VALUES(?,?)', (repo, listing))

    def saved_board(self, repo, limit):
        if not self.path.is_file():
            return None
        with self.connect() as db:
            # 0.73 profiles may not have this table yet. Reads never migrate.
            if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='boards'").fetchone():
                return None
            row = db.execute('SELECT listing FROM boards WHERE repo=? AND length(listing)<=? '
                             'AND EXISTS (SELECT 1 FROM selections WHERE repo=?)',
                             (repo, limit, repo)).fetchone()
            return row[0] if row and type(row[0]) is bytes else None

    def describe(self, repo, exams, truncated):
        try:
            saved = self.index(repo)
        except (ValueError, sqlite3.Error, OSError):
            return  # ordinary online reading still works
        for exam in exams:
            for row in exam['solutions']:
                key, _, info = plan(exam, row)
                row['offline'] = dict(info, saved=saved.pop(key, None), partial=truncated)
        return saved  # retained copies whose source is no longer listed

    @staticmethod
    def _read(db, repo, item, source=None):
        sql = ('SELECT digest,data FROM parts WHERE repo=? AND path=? AND blob=? '
               'AND length(data)=? AND length(digest)=32')
        args = [repo, item['path'], item['sha'], item['size']]
        if source is not None:
            sql += ' AND source=?'
            args.append(source)
        if not 0 < item['size'] <= limit(item):
            return None
        for digest, data in db.execute(sql + ' LIMIT ?', (*args, MAX_SELECTIONS)):
            if type(data) is bytes and hashlib.sha256(data).digest() == digest:
                return verify(item, data)
        return None

    def read(self, repo, item):
        try:
            if self.path.is_file():
                with self.connect() as db:
                    return self._read(db, repo, item)
        except (OSError, sqlite3.Error, ValueError):
            pass
        return None

    @staticmethod
    def _guard(db, repo, source, expected):
        row = db.execute('SELECT version FROM selections WHERE repo=? AND source=?',
                         (repo, source)).fetchone()
        if (row[0] if row else None) != expected:
            raise RevisionConflict('offline selection changed')

    def check(self, repo, source, version, parts):
        with self.connect() as db:
            db.execute('BEGIN')
            self._guard(db, repo, source, version)
            data = [self._read(db, repo, p, source) for p in parts]
            if None in data:
                raise ValueError('missing reading copy')
            return data

    def replace(self, repo, source, expected, version=None, parts=(), data=()):
        with self.connect(write=True) as db:
            self._guard(db, repo, source, expected)
            db.execute('DELETE FROM parts WHERE repo=? AND source=?', (repo, source))
            db.execute('DELETE FROM selections WHERE repo=? AND source=?', (repo, source))
            if version is None:
                db.execute('DELETE FROM boards WHERE repo=? AND NOT EXISTS '
                           '(SELECT 1 FROM selections WHERE repo=?)', (repo, repo))
            else:
                count = db.execute('SELECT count(*) FROM selections').fetchone()[0]
                used = db.execute('SELECT coalesce(sum(length(data)),0) FROM parts').fetchone()[0]
                if count >= MAX_SELECTIONS or used + sum(map(len, data)) > MAX_BYTES:
                    raise Full()
                db.execute('INSERT INTO selections VALUES(?,?,?)', (repo, source, version))
                for item, body in zip(parts, data, strict=True):
                    db.execute('INSERT INTO parts VALUES(?,?,?,?,?,?)',
                               (repo, source, item['path'], item['sha'], hashlib.sha256(body).digest(), body))
