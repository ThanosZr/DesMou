"""R56 downloads Inbox and private files (T006-A iteration 11, USER D094, design D095).

The Inbox is one DesMou-managed folder, ``<root>/private/inbox``. The Forum window saves its
downloads there; a person can also drop or import a file into it. DesMou only lists that one
folder: not recursively, regular files only, never through a link, at most MAX_ENTRIES of
them, newest first, and never a partial download (Chromium writes ``.crdownload`` and renames
when done) or a file that changed in the last SETTLE_S seconds. For each file it records the
SHA-256 (at most HASH_BUDGET bytes hashed per listing, so a burst of large files is spread
over several listings), the size, a type sniffed from the first bytes and, where the platform
keeps one, the host the browser downloaded it from (host only: a download address can carry
a session id). DesMou never opens, runs or interprets a file by itself. On an explicit action a
file is previewed through the sandboxed PDF renderer (PDF only), attached to a course (copied
into the content-addressed private store ``<root>/private/files/<sha256>`` with a private
Library record of kind ``attachment``), or discarded (deleted from the Inbox).

A client names a file by its exact listed name and its SHA-256, never by a path.
"""
from datetime import datetime, timezone
import hashlib
import os
from pathlib import Path
import re
import sys
from threading import RLock
import time
import unicodedata
from urllib.parse import urlsplit
from uuid import uuid4

from desmou.core.ink import files_of
from desmou.library import Library, WorkspacePaths, default_root, directory
from desmou.library.records import ATTACHMENT_MEDIA, MAX_ATTACHMENT_SIZE

MAX_FILE = MAX_ATTACHMENT_SIZE          # 64 MiB: listed above it, but not hashed, previewed or attached
MAX_PDF = 32 * 1024 * 1024              # = desmou.api.pdf_preview.MAX_PDF
MAX_ENTRIES = 200
MAX_ATTACHMENTS = 5000
HASH_BUDGET = 256 * 1024 * 1024         # bytes hashed per listing
SETTLE_S = 2.0
CHUNK = 1024 * 1024
SHA = re.compile(r'[0-9a-f]{64}')
HOST = re.compile(r'(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)*[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?(?::[0-9]{1,5})?')
PARTIAL = ('.crdownload', '.part', '.partial', '.download', '.opdownload', '.tmp')
RUNNABLE = frozenset('exe msi msix com scr bat cmd ps1 psm1 vbs vbe js jse wsf wsh hta cpl lnk reg sh bash zsh csh '
                     'command run bin app dmg pkg jar desktop appimage deb rpm apk py pyw pl rb'.split())
OFFICE = frozenset('docx xlsx pptx odt ods odp epub'.split())
RESERVED = re.compile(r'(?:con|prn|aux|nul|com[0-9]|lpt[0-9])(?:\..*)?', re.I)
UNSAFE_CHARS = re.compile(r'[<>:"/\\|?*]')


def clean_name(value):
    """A safe file name for an import: last path part, NFC, no control or reserved characters,
    no leading dot, at most 120 characters with the extension kept."""
    if type(value) is not str:
        raise ValueError('invalid file name')
    name = unicodedata.normalize('NFC', value).replace('\\', '/').rsplit('/', 1)[-1]
    name = ''.join(c for c in name if ord(c) >= 32 and not 127 <= ord(c) < 160 and not 0xD800 <= ord(c) <= 0xDFFF
                   and unicodedata.category(c) not in ('Cf', 'Zl', 'Zp'))
    name = UNSAFE_CHARS.sub('_', name).strip(' .')
    if not name:
        name = 'file'
    if RESERVED.fullmatch(name):
        name = '_' + name
    if len(name) > 120:
        stem, dot, ext = name.rpartition('.')
        name = (stem[:120 - len(ext) - 1] + '.' + ext) if dot and 0 < len(ext) <= 16 else name[:120]
    if name.lower().endswith(PARTIAL):
        name += '.file'
    return name


def listable(name):
    """A name the Inbox lists: valid text (no undecodable bytes), no control characters,
    not hidden, not a partial download."""
    return (0 < len(name) <= 255 and not name.startswith('.') and not name.lower().endswith(PARTIAL)
            and '/' not in name and '\\' not in name
            and all(ord(c) >= 32 and ord(c) != 127 and not 0xD800 <= ord(c) <= 0xDFFF for c in name))


def extension(name):
    stem, dot, ext = name.rpartition('.')
    return ext.lower() if dot and stem else ''


def sniff(head, name):
    """(media, warning) from the first bytes and the name. media is one of ATTACHMENT_MEDIA;
    warning is None, 'runnable' (a program or script: DesMou never runs it) or 'mismatch' (the
    name says PDF but the content is not, or the reverse)."""
    ext = extension(name)
    if head.startswith(b'%PDF-'):
        media = 'pdf'
    elif head.startswith((b'\x89PNG\r\n\x1a\n', b'\xff\xd8\xff', b'GIF87a', b'GIF89a')) or (head[:4] == b'RIFF' and head[8:12] == b'WEBP'):
        media = 'image'
    elif head.startswith((b'PK\x03\x04', b'PK\x05\x06')):
        media = 'document' if ext in OFFICE else 'archive'
    elif head.startswith((b'\x1f\x8b', b"7z\xbc\xaf'\x1c", b'Rar!\x1a\x07', b'BZh', b'\xfd7zXZ\x00')):
        media = 'archive'
    elif head.startswith((b'MZ', b'\x7fELF', b'#!', b'\xfe\xed\xfa\xce', b'\xfe\xed\xfa\xcf', b'\xce\xfa\xed\xfe', b'\xcf\xfa\xed\xfe', b'\xca\xfe\xba\xbe')):
        media = 'program'
    elif b'\x00' not in head and _utf8(head):
        media = 'text'
    else:
        media = 'other'
    warning = None
    if media == 'program' or ext in RUNNABLE:
        warning = 'runnable'
    elif (ext == 'pdf') != (media == 'pdf'):
        warning = 'mismatch'
    return media, warning


def _utf8(head):
    try:
        head.decode('utf-8')
        return True
    except UnicodeDecodeError as error:  # a multi-byte character cut at the end of the head
        return error.start >= len(head) - 3 and error.reason == 'unexpected end of data'


def source_host(path):
    """Host the browser downloaded `path` from, if the platform recorded it, else None:
    Linux `user.xdg.origin.url` (Chromium, where the file system keeps user xattrs), Windows
    the Zone.Identifier stream (HostUrl). Only the host is returned."""
    raw = None
    if hasattr(os, 'getxattr'):
        try:
            raw = os.getxattr(path, 'user.xdg.origin.url', follow_symlinks=False)[:2048]
        except OSError:
            raw = None
    elif sys.platform == 'win32':
        try:
            with open(str(path) + ':Zone.Identifier', 'rb') as stream:
                for line in stream.read(4096).splitlines():
                    if line.startswith(b'HostUrl='):
                        raw = line[8:]
                        break
        except OSError:
            raw = None
    if not raw:
        return None
    try:
        parts = urlsplit(raw.decode('ascii').strip())
        host = parts.netloc.rsplit('@', 1)[-1].lower()
    except (UnicodeDecodeError, ValueError):
        return None
    return host if parts.scheme in ('https', 'http') and HOST.fullmatch(host) else None


def file_sha256(path, limit=MAX_FILE):
    digest, size = hashlib.sha256(), 0
    with open(path, 'rb') as stream:
        while True:
            chunk = stream.read(CHUNK)
            if not chunk:
                break
            size += len(chunk)
            if size > limit:
                raise ValueError('file too large')
            digest.update(chunk)
    return digest.hexdigest(), size


def _stamp(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat(timespec='seconds')


def _private_write(target, chunks):
    """Write `chunks` to a new private file next to `target`, fsync, then rename it into
    place; returns (sha256, size). The temporary name is hidden and partial, so a listing
    never shows it."""
    part = target.with_name('.' + target.name + '.' + uuid4().hex + '.part')
    fd = os.open(part, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, 'O_BINARY', 0), 0o600)
    digest, size = hashlib.sha256(), 0
    try:
        with os.fdopen(fd, 'wb') as out:
            for chunk in chunks:
                size += len(chunk)
                digest.update(chunk)
                out.write(chunk)
            out.flush()
            os.fsync(out.fileno())
        return part, digest.hexdigest(), size
    except BaseException:
        part.unlink(missing_ok=True)
        raise


class Inbox:
    """The Inbox folder, the private file store and the attachment records of one data root."""

    def __init__(self, root=None):
        self.paths = WorkspacePaths(Path(root if root is not None else default_root()).absolute())
        self.lock = RLock()
        self._hashes = {}  # (name, size, mtime_ns, inode) -> (sha256, media, warning)
        self._library = None
        # Opens the Inbox folder in the system file manager; tests replace it.
        self.revealer = _reveal

    @property
    def folder(self):
        return self.paths.private / 'inbox'

    @property
    def store(self):
        return self.paths.private / 'files'

    @property
    def library(self):
        if self._library is None:
            self._library = Library(self.paths.root)
        return self._library

    def _folder(self):
        directory(self.paths.root)
        directory(self.paths.private)
        directory(self.folder)
        return self.folder

    # ------------------------------------------------------------ listing
    def _candidates(self):
        """Regular, listable files directly in the Inbox, newest first, at most MAX_ENTRIES."""
        rows, skipped = [], 0
        with os.scandir(self._folder()) as entries:
            for entry in entries:
                try:
                    if entry.is_symlink() or not entry.is_file(follow_symlinks=False):
                        continue
                    # On Windows a directory entry's stat has st_ino 0 (Python docs), while
                    # find()/by_sha() compare with Path.lstat(): read the full stat there (D130).
                    info = os.lstat(entry.path) if os.name == 'nt' else entry.stat(follow_symlinks=False)
                except OSError:
                    continue
                if not listable(entry.name):
                    # Hidden files and partial downloads are not counted; a name that is
                    # not valid text (or has control characters) is counted as skipped.
                    hidden = entry.name.startswith('.') or entry.name.lower().endswith(PARTIAL)
                    skipped += 0 if hidden else 1
                    continue
                rows.append((entry.name, info))
        rows.sort(key=lambda r: (-r[1].st_mtime_ns, r[0]))
        return rows[:MAX_ENTRIES], skipped + max(0, len(rows) - MAX_ENTRIES)

    def _describe(self, name, info, budget):
        """Entry of one listed file; hashes it if it is settled, small enough and within the
        remaining budget (a list with one element, decremented)."""
        path = self.folder / name
        entry = {'name': name, 'size': info.st_size, 'modified': _stamp(info.st_mtime), 'sha256': None,
                 'media': None, 'warning': None, 'state': 'ready', 'source': None}
        if info.st_size == 0:
            entry['state'] = 'empty'
            return entry
        key = (name, info.st_size, info.st_mtime_ns, info.st_ino)
        if key not in self._hashes and time.time() - info.st_mtime < SETTLE_S:
            entry['state'] = 'settling'
            return entry
        if info.st_size > MAX_FILE:
            entry['state'] = 'too_large'
            try:
                with open(path, 'rb') as stream:
                    entry['media'], entry['warning'] = sniff(stream.read(4096), name)
            except OSError:
                entry['state'] = 'unreadable'
            return entry
        known = self._hashes.get(key)
        if known is None:
            if budget[0] < info.st_size:
                entry['state'] = 'pending'
                return entry
            try:
                with open(path, 'rb') as stream:
                    head = stream.read(4096)
                sha, size = file_sha256(path)
            except (OSError, ValueError):
                entry['state'] = 'unreadable'
                return entry
            budget[0] -= size
            if size != info.st_size:  # changed while hashed: try again at the next listing
                entry['state'] = 'settling'
                return entry
            known = (sha, *sniff(head, name))
            self._hashes[key] = known
        entry['sha256'], entry['media'], entry['warning'] = known
        entry['source'] = source_host(path)
        return entry

    def list(self):
        """{'folder', 'entries', 'skipped'}: the current Inbox, bounded."""
        with self.lock:
            rows, skipped = self._candidates()
            budget = [HASH_BUDGET]
            entries = [self._describe(name, info, budget) for name, info in rows]
            current = {(name, info.st_size, info.st_mtime_ns, info.st_ino) for name, info in rows}
            for key in [k for k in self._hashes if k not in current]:
                del self._hashes[key]
            return {'folder': str(self.folder), 'entries': entries, 'skipped': skipped}

    def peek(self):
        """Name, size and the already known SHA-256 and type of each listed Inbox file,
        without hashing anything new (for the search index)."""
        with self.lock:
            if self.folder.is_symlink() or not self.folder.is_dir():
                return []  # nothing created by a search
            rows, _ = self._candidates()
            out = []
            for name, info in rows:
                known = self._hashes.get((name, info.st_size, info.st_mtime_ns, info.st_ino))
                out.append({'name': name, 'size': info.st_size, 'sha256': known[0] if known else None,
                            'media': known[1] if known else None})
            return out

    def read(self, name, sha, limit):
        """Bytes of the listed Inbox file `name` with content `sha`, at most `limit` bytes
        (OverflowError above it)."""
        with self.lock:
            path = self.find(name, sha)
            with open(path, 'rb') as stream:
                data = stream.read(limit + 1)
        if len(data) > limit:
            raise OverflowError('file too large')
        if hashlib.sha256(data).hexdigest() != sha:
            raise KeyError('the Inbox file changed')
        return path.name, data

    def find(self, name, sha):
        """Path of the listed Inbox file `name` whose content has SHA-256 `sha`, or KeyError."""
        if type(name) is not str or not listable(name) or type(sha) is not str or not SHA.fullmatch(sha):
            raise ValueError('invalid Inbox file')
        with self.lock:
            folder = self._folder()
            # Only a name that is an actual entry of the folder (never a stream, device or
            # other form that the platform would resolve to something else).
            with os.scandir(folder) as entries:
                if not any(entry.name == name for entry in entries):
                    raise KeyError('no such Inbox file')
            path = folder / name
            try:
                info = path.lstat()
            except FileNotFoundError:
                raise KeyError('no such Inbox file') from None
            if path.is_symlink() or not path.is_file():
                raise KeyError('no such Inbox file')
            key = (name, info.st_size, info.st_mtime_ns, info.st_ino)
            known = self._hashes.get(key)
            actual = known[0] if known else file_sha256(path)[0]
            if actual != sha:
                raise KeyError('the Inbox file changed')
            return path

    def by_sha(self, sha):
        """Path of a listed, hashed Inbox file with content `sha`, or None (no new hashing)."""
        with self.lock:
            for (name, size, mtime_ns, inode), known in list(self._hashes.items()):
                if known[0] == sha:
                    path = self.folder / name
                    try:
                        info = path.lstat()
                    except OSError:
                        continue
                    if not path.is_symlink() and (info.st_size, info.st_mtime_ns, info.st_ino) == (size, mtime_ns, inode):
                        return path
            return None

    # ------------------------------------------------------------ actions
    def import_stream(self, name, stream, length):
        """Store `length` bytes read from `stream` as a new Inbox file (drag-and-drop or
        file import). The name is cleaned and made unique; the entry is returned."""
        if type(length) is not int or not 1 <= length <= MAX_FILE:
            raise ValueError('invalid import size')
        clean = clean_name(name)

        def chunks():
            left = length
            while left:
                chunk = stream.read(min(CHUNK, left))
                if not chunk:
                    raise ValueError('import ended early')
                left -= len(chunk)
                yield chunk
        with self.lock:
            folder = self._folder()
            part, sha, size = _private_write(folder / clean, chunks())
            try:
                stem, dot, ext = clean.rpartition('.')
                if not (dot and stem):
                    stem, dot, ext = clean, '', ''
                final, n = folder / clean, 1
                while os.path.lexists(final):
                    n += 1
                    final = folder / ('%s (%d)%s%s' % (stem, n, dot, ext))
                    if n > 999:
                        raise ValueError('too many files with this name')
                os.replace(part, final)
            except BaseException:
                part.unlink(missing_ok=True)
                raise
            info = final.lstat()
            # Hashed while written, so it is listed at once instead of waiting to settle.
            with open(final, 'rb') as head:
                media, warning = sniff(head.read(4096), final.name)
            self._hashes[(final.name, info.st_size, info.st_mtime_ns, info.st_ino)] = (sha, media, warning)
            return {'name': final.name, 'size': size, 'modified': _stamp(info.st_mtime), 'sha256': sha, 'media': media,
                    'warning': warning, 'state': 'ready', 'source': None}

    def discard(self, name, sha):
        with self.lock:
            path = self.find(name, sha)
            path.unlink()
            return {'discarded': name}

    def reveal(self):
        self.revealer(self._folder())
        return {'revealed': True}

    # ------------------------------------------------------------ private store
    def _stored(self, sha):
        path = self.store / sha
        return path if path.is_file() and not path.is_symlink() else None

    def keep(self, source, sha):
        """Copy `source` into the private store under its SHA-256 (verified while copied)."""
        directory(self.paths.private)
        directory(self.store)
        if self._stored(sha):
            return self.store / sha

        def chunks():
            with open(source, 'rb') as stream:
                while True:
                    chunk = stream.read(CHUNK)
                    if not chunk:
                        return
                    yield chunk
        part, actual, size = _private_write(self.store / sha, chunks())
        try:
            if actual != sha or size > MAX_FILE:
                raise KeyError('the Inbox file changed')
            os.replace(part, self.store / sha)
        except BaseException:
            part.unlink(missing_ok=True)
            raise
        return self.store / sha

    def private_bytes(self, sha, limit=MAX_FILE):
        """Bytes of the private or Inbox file with SHA-256 `sha` (any type, for the file
        viewers, T007 slice 2); OverflowError above `limit`."""
        if type(sha) is not str or not SHA.fullmatch(sha):
            raise ValueError('invalid private file reference')
        with self.lock:
            path = self._stored(sha) or self.by_sha(sha)
            if path is None and self.folder.is_dir():
                self.list()
                path = self.by_sha(sha)
            if path is None:
                raise KeyError('private file not found')
            with open(path, 'rb') as stream:
                data = stream.read(limit + 1)
        if len(data) > limit:
            raise OverflowError('file too large to show')
        if hashlib.sha256(data).hexdigest() != sha:
            raise ValueError('private file changed')
        return data

    def pdf(self, sha):
        """Bytes of the private or Inbox PDF with SHA-256 `sha` for the sandboxed renderer."""
        if type(sha) is not str or not SHA.fullmatch(sha):
            raise ValueError('invalid private file reference')
        with self.lock:
            path = self._stored(sha) or self.by_sha(sha)
            if path is None:  # e.g. a document view restored before the first listing
                self.list()
                path = self.by_sha(sha)
            if path is None:
                raise KeyError('private file not found')
            with open(path, 'rb') as stream:
                data = stream.read(MAX_PDF + 1)
        if len(data) > MAX_PDF or hashlib.sha256(data).hexdigest() != sha:
            raise ValueError('private file changed or too large for a preview')
        if not re.match(br'%PDF-[12]\.[0-9]', data):
            raise ValueError('not a PDF')
        return data

    # ------------------------------------------------------------ attachments
    def attachments(self):
        rows = self.library.list('attachment')
        return {'attachments': [{'id': r.entity_id, 'revision': r.revision, 'created_at': r.created_at, **r.value} for r in rows],
                'stored': sorted({r.value['sha256'] for r in rows if self._stored(r.value['sha256'])})}

    def attach(self, request, forum_host=None):
        """Copy a listed Inbox file into the private store and record it for a course
        (optionally a year/period and a problem label). The same file attached to the same
        target again returns the existing record."""
        if type(request) is not dict or set(request) != {'name', 'sha256', 'course_id', 'year', 'period', 'problem'}:
            raise ValueError('invalid attach request')
        with self.lock:
            path = self.find(request['name'], request['sha256'])
            info = path.lstat()
            if info.st_size > MAX_FILE:
                raise ValueError('file too large')
            with open(path, 'rb') as stream:
                media, _ = sniff(stream.read(4096), path.name)
            source = source_host(path)
            value = {'course_id': request['course_id'], 'sha256': request['sha256'], 'name': path.name, 'size': info.st_size,
                     'media': media, 'year': request['year'], 'period': request['period'], 'problem': request['problem'],
                     'source': source or '', 'forum': bool(source and forum_host and source == forum_host)}
            from desmou.library.records import encode
            encode('attachment', 'attachment:' + '0' * 32, value)  # validate before any copy
            existing = self.library.list('attachment')
            target = ('course_id', 'sha256', 'year', 'period', 'problem')
            for row in existing:
                if all(row.value[k] == value[k] for k in target):
                    return {'id': row.entity_id, 'revision': row.revision, 'created_at': row.created_at, **row.value, 'duplicate': True}
            if len(existing) >= MAX_ATTACHMENTS:
                raise OverflowError('too many attachments')
            self.keep(path, request['sha256'])
            saved = self.library.save('attachment', 'attachment:' + uuid4().hex, value)
            return {'id': saved.entity_id, 'revision': saved.revision, 'created_at': saved.created_at, **saved.value}

    def detach(self, request):
        """Remove an attachment record; its stored file goes when no other record uses it."""
        if type(request) is not dict or set(request) != {'id', 'expected'}:
            raise ValueError('invalid detach request')
        with self.lock:
            current = self.library.get('attachment', request['id'])
            if current is None or current.value is None:
                raise KeyError('no such attachment')
            sha = current.value['sha256']
            self.library.save('attachment', request['id'], None, request['expected'])
            self.release(sha)
            return {'removed': request['id']}

    # ------------------------------------------------------------ test data (D394)
    def keep_bytes(self, data):
        """Store `data` in the private store under its SHA-256; returns the SHA-256 (D394; D397: a picture on a PDF page)."""
        with self.lock:
            sha = hashlib.sha256(data).hexdigest()
            directory(self.paths.private)
            directory(self.store)
            if self._stored(sha):
                return sha
            part, _, _ = _private_write(self.store / sha, iter([data]))
            try:
                os.replace(part, self.store / sha)
            except BaseException:
                part.unlink(missing_ok=True)
                raise
            return sha

    _keep_bytes = keep_bytes

    def test_dump(self, request):
        """D394 (USER 08/12/2026): one small random PDF titled «test dump to be deleted» as a private attachment of every
        listed course that has none yet. Request {courses: [ids]}; returns {created, existing}."""
        from desmou.library.records import ident
        from desmou import testdump
        if type(request) is not dict or set(request) != {'courses'}:
            raise ValueError('invalid test dump request')
        if type(request['courses']) is not list or len(request['courses']) > 500:  # the body limit is 16 KiB
            raise ValueError('invalid test dump request')
        for course in request['courses']:
            ident(course)
        ids = list(dict.fromkeys(request['courses']))
        with self.lock:
            rows = self.library.list('attachment')
            have = {r.value['course_id'] for r in rows if r.value['name'] == testdump.NAME and r.value['problem'] == testdump.PROBLEM}
            todo = [c for c in ids if c not in have]
            if len(rows) + len(todo) > MAX_ATTACHMENTS:
                raise OverflowError('too many attachments')
            for course in todo:
                data = testdump.pdf(course)
                sha = self._keep_bytes(data)
                value = {'course_id': course, 'sha256': sha, 'name': testdump.NAME, 'size': len(data), 'media': 'pdf', 'year': '',
                         'period': '', 'problem': testdump.PROBLEM, 'source': '', 'forum': False}
                try:
                    self.library.save('attachment', 'attachment:' + uuid4().hex, value)
                except BaseException:
                    self.release(sha)
                    raise
            return {'created': len(todo), 'existing': len(ids) - len(todo)}

    def test_dump_remove(self):
        """Remove every attachment made by test_dump (the exact name and marker, no host) and the stored files nothing else uses."""
        from desmou import testdump
        with self.lock:
            removed = 0
            for row in self.library.list('attachment'):
                v = row.value
                if v['name'] == testdump.NAME and v['problem'] == testdump.PROBLEM and v['source'] == '':
                    self.library.save('attachment', row.entity_id, None, row.revision)
                    self.release(v['sha256'])
                    removed += 1
            return {'removed': removed}

    def in_use(self, sha):
        """Whether an attachment, the statement of a document (T007 slice 2) or a picture on a PDF page (D397) refers to the
        stored file `sha`."""
        if any(r.value['sha256'] == sha for r in self.library.list('attachment')):
            return True
        if any((r.value.get('statement') or {}).get('sha256') == sha for r in self.library.list('document')):
            return True
        return any(sha in files_of(r.value) for r in self.library.list('ink'))

    def keep_statement(self, name, sha):
        """Copy a listed Inbox PDF into the private store (for a document's statement);
        returns its SHA-256 and listed name."""
        with self.lock:
            path = self.find(name, sha)
            info = path.lstat()
            if info.st_size > MAX_FILE:
                raise ValueError('file too large')
            with open(path, 'rb') as stream:
                media, _ = sniff(stream.read(4096), path.name)
            if media != 'pdf':
                raise ValueError('a statement is a PDF')
            self.keep(path, sha)
            return {'sha256': sha, 'name': path.name}

    def stored(self, sha):
        """Whether the private store holds `sha` (a valid SHA-256)."""
        return type(sha) is str and SHA.fullmatch(sha) is not None and self._stored(sha) is not None

    def release(self, sha):
        """Delete the stored file `sha` when nothing refers to it any more."""
        with self.lock:
            if sha and SHA.fullmatch(sha) and not self.in_use(sha):
                stored = self._stored(sha)
                if stored:
                    stored.unlink()


def _reveal(folder):
    # The folder itself, never a file in it; on Windows maximized and in front (D266).
    from desmou.api.reveal import reveal
    reveal(folder)
