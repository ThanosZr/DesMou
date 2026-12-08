"""Private study documents: Markdown or LaTeX solution drafts and LaTeX projects
(T007 slice 1, USER D099).

Each document is a DesMou-created folder ``<root>/private/documents/<id>/`` plus a private
Library record of kind ``document`` (title, format, template, main file, course/exam/problem
it is for). The folder holds the person's working files; DesMou writes a file only on the
person's edit (autosave), each write atomic (``.part`` + fsync + rename, mode 0600) and
guarded by the SHA-256 the editor last read, so a second window or a stale editor gets a
conflict, never a silent overwrite. A client names a file only by its exact relative path
from a fresh, bounded listing of the folder: no links, no hidden files, no parent paths.

Private scope only: nothing of a document goes to the portable or community scopes, and
nothing is sent anywhere. Compiling (LaTeX) is ``desmou/documents/latex.py``.
"""
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import threading
import unicodedata
from uuid import uuid4

from desmou import legacy
from desmou.documents import templates
from desmou.documents.assets import Assets
from desmou.library import Library, RevisionConflict, WorkspacePaths, default_root, directory
from desmou.library.records import COVER_FIELDS, DOCUMENT_FORMATS, DOCUMENT_TEMPLATES, encode

MAX_DOCUMENTS = 500
MAX_TEXT = 1024 * 1024          # bytes of one editable file
MAX_ASSET = 16 * 1024 * 1024    # an image or PDF added to a LaTeX project, a PNG or JPEG to a Markdown one (D395)
MAX_ENTRIES = 400
MAX_DEPTH = 4
MAX_PDF = 32 * 1024 * 1024
TEXT = frozenset(('.md', '.tex', '.bib', '.txt', '.cls', '.sty', '.bst'))
ASSET = frozenset(('.png', '.jpg', '.jpeg', '.pdf', '.eps', '.svg'))
IMPORT = frozenset(('.png', '.jpg', '.jpeg', '.pdf'))
OUTPUT = frozenset(('.aux', '.log', '.toc', '.lof', '.lot', '.out', '.bbl', '.blg', '.xdv', '.fls', '.fdb_latexmk',
                    '.synctex', '.synctex(busy)', '.idx', '.ind', '.ilg', '.brf', '.nav', '.snm', '.gz'))  # (busy): an engine stopped while writing SyncTeX (D151)
DOC_ID = re.compile(r'doc-[0-9a-f]{32}')
SHA = re.compile(r'[0-9a-f]{64}')
PART = re.compile(r'[^\x00-\x1f\x7f<>:"/\\|?*]{1,120}')
IMAGE_MAGIC = ((b'\x89PNG\r\n\x1a\n', '.png'), (b'\xff\xd8\xff', '.jpg'), (b'%PDF-', '.pdf'))


def _valid_part(part):
    return (PART.fullmatch(part) is not None and not part.startswith('.') and part == part.strip()
            and unicodedata.normalize('NFC', part) == part and all(unicodedata.category(c) not in ('Cf', 'Zl', 'Zp') for c in part))


def _atomic_write(target, data):
    part = target.with_name('.' + target.name + '.' + uuid4().hex + '.part')
    fd = os.open(part, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, 'O_BINARY', 0), 0o600)
    try:
        with os.fdopen(fd, 'wb') as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())
        os.replace(part, target)
    finally:
        part.unlink(missing_ok=True)


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _one_line(value, limit):
    if type(value) is not str:
        raise ValueError('invalid text')
    value = ' '.join(value.split())
    if len(value) > limit or any(ord(c) < 32 or ord(c) == 127 or 0xD800 <= ord(c) <= 0xDFFF for c in value):
        raise ValueError('invalid text')
    return value


class Documents:
    """The private documents of one data root."""

    def __init__(self, root=None, assets=None):
        self.paths = WorkspacePaths(Path(root if root is not None else default_root()).absolute())
        self.assets = assets if assets is not None else Assets(root)
        self.lock = threading.RLock()
        self._library = None
        self._sync_cache = {}   # (document id, PDF SHA-256) -> parsed SyncTeX, at most 4

    @property
    def library(self):
        if self._library is None:
            self._library = Library(self.paths.root)
        return self._library

    @property
    def folder(self):
        return self.paths.private / 'documents'

    def _dir(self, doc_id):
        if type(doc_id) is not str or not DOC_ID.fullmatch(doc_id):
            raise ValueError('invalid document id')
        path = self.folder / doc_id
        if path.is_symlink() or not path.is_dir():
            raise KeyError('no such document')
        return path

    def _record(self, doc_id):
        row = self.library.get('document', doc_id)
        if row is None or row.value is None:
            raise KeyError('no such document')
        return row

    @staticmethod
    def _value(row):
        """The record value with the fields added after it was saved (slice 2: statement;
        slice 3: cover)."""
        value = dict(row.value)
        value.setdefault('statement', None)
        value.setdefault('cover', None)
        return value

    def _summary(self, row):
        folder = self.folder / row.entity_id
        main = folder / row.value['main']
        try:
            updated = main.stat().st_mtime
        except OSError:
            updated = None
        try:
            pdf = _sha((legacy.hidden(folder) / 'last.pdf').read_bytes()[:MAX_PDF + 1])
        except OSError:
            pdf = None
        return {'id': row.entity_id, 'revision': row.revision, 'created_at': row.created_at, **self._value(row),
                'updated': updated, 'pdf': pdf, 'missing': not folder.is_dir()}

    # ------------------------------------------------------------------ listing
    def list(self):
        with self.lock:
            return {'documents': [self._summary(r) for r in self.library.list('document')]}

    def entries(self, folder):
        """Bounded listing: regular files below `folder`, never through a link or into a
        hidden directory, at most MAX_DEPTH levels and MAX_ENTRIES files."""
        out, skipped = [], 0
        stack = [(folder, ())]
        while stack:
            current, parts = stack.pop()
            try:
                with os.scandir(current) as it:
                    items = sorted(it, key=lambda e: e.name)
            except OSError:
                continue
            for item in items:
                if item.name.startswith('.') or not _valid_part(item.name) or item.is_symlink():
                    continue
                rel = parts + (item.name,)
                if item.is_dir(follow_symlinks=False):
                    if len(rel) < MAX_DEPTH:
                        stack.append((Path(item.path), rel))
                    continue
                if not item.is_file(follow_symlinks=False):
                    continue
                suffix = os.path.splitext(item.name)[1].lower()
                if suffix in OUTPUT:
                    continue
                if len(out) >= MAX_ENTRIES:
                    skipped += 1
                    continue
                size = item.stat(follow_symlinks=False).st_size
                kind = 'text' if suffix in TEXT else 'asset' if suffix in ASSET else 'other'
                out.append({'path': '/'.join(rel), 'kind': kind, 'size': size})
        return out, skipped

    def files(self, doc_id):
        with self.lock:
            row = self._record(doc_id)
            folder = self._dir(doc_id)
            entries, skipped = self.entries(folder)
            main = row.value['main']
            # The compiled PDF of the main file is an output, not a file of the project.
            stem = main.rsplit('.', 1)[0]
            entries = [e for e in entries if e['path'] != stem + '.pdf']
            entries.sort(key=lambda e: (e['path'] != main, e['kind'] != 'text', e['path']))
            return {**self._summary(row), 'files': entries, 'skipped': skipped}

    def _find(self, doc_id, path, kind='text'):
        if type(path) is not str or not 0 < len(path) <= 512:
            raise ValueError('invalid path')
        pure = PurePosixPath(path)
        if pure.is_absolute() or '\\' in path or not all(_valid_part(p) for p in pure.parts) or len(pure.parts) > MAX_DEPTH:
            raise ValueError('invalid path')
        folder = self._dir(doc_id)
        entries, _ = self.entries(folder)
        for e in entries:
            if e['path'] == path and (kind is None or e['kind'] == kind):
                return folder.joinpath(*pure.parts)
        raise KeyError('no such file')

    # ------------------------------------------------------------- read / write
    def read(self, request):
        if type(request) is not dict or set(request) != {'id', 'path'}:
            raise ValueError('invalid read request')
        with self.lock:
            target = self._find(request['id'], request['path'])
            data = target.read_bytes()[:MAX_TEXT + 1]
        if len(data) > MAX_TEXT:
            raise OverflowError('file too large to edit')
        try:
            content = data.decode('utf-8')
        except UnicodeDecodeError:
            raise ValueError('not UTF-8 text')
        return {'id': request['id'], 'path': request['path'], 'content': content, 'sha256': _sha(data)}

    def write(self, request):
        """Save one editable file if it still has the SHA-256 the editor read (`base`)."""
        if type(request) is not dict or set(request) != {'id', 'path', 'content', 'base'}:
            raise ValueError('invalid write request')
        content, base = request['content'], request['base']
        if type(content) is not str or type(base) is not str or not SHA.fullmatch(base):
            raise ValueError('invalid write request')
        data = content.encode('utf-8')
        if len(data) > MAX_TEXT:
            raise OverflowError('file too large')
        with self.lock:
            target = self._find(request['id'], request['path'])
            current = _sha(target.read_bytes())
            if current != base:
                raise RevisionConflict('the file changed since it was read')
            new = _sha(data)
            if new != current:
                _atomic_write(target, data)
            return {'id': request['id'], 'path': request['path'], 'sha256': new}

    def import_asset(self, doc_id, name, stream, length):
        """Add an image or PDF to the project's figures/ folder (LaTeX documents)."""
        if type(length) is not int or not 0 < length <= MAX_ASSET:
            raise ValueError('invalid size')
        data = stream.read(length)
        if len(data) != length:
            raise ValueError('short body')
        return self.import_bytes(doc_id, name, data)

    def import_bytes(self, doc_id, name, data):
        """import_asset for bytes already read (an image of the Inbox, T007 slice 2)."""
        length = len(data)
        if not 0 < length <= MAX_ASSET:
            raise ValueError('invalid size')
        clean = unicodedata.normalize('NFC', name if type(name) is str else '').replace('\\', '/').rsplit('/', 1)[-1].strip(' .')
        clean = ''.join(c if c.isalnum() or c in '-_.' else '_' for c in clean)[:100]
        suffix = os.path.splitext(clean)[1].lower()
        if not clean or not _valid_part(clean) or suffix not in IMPORT:
            raise ValueError('only .png, .jpg or .pdf')
        sniffed = next((ext for magic, ext in IMAGE_MAGIC if data.startswith(magic)), None)
        if sniffed is None or (sniffed == '.jpg') != (suffix in ('.jpg', '.jpeg')) or (sniffed != '.jpg' and sniffed != suffix):
            raise ValueError('the content is not the named type')
        with self.lock:
            row = self._record(doc_id)
            if row.value['format'] == 'markdown' and sniffed == '.pdf':
                raise ValueError('a figure of a Markdown solution is a PNG or JPEG')  # D395: the preview draws pictures, not PDF pages
            if row.value['format'] not in DOCUMENT_FORMATS:
                raise ValueError('figures are for LaTeX and Markdown documents')
            figures = self._dir(doc_id) / 'figures'
            if figures.is_symlink():
                raise ValueError('invalid folder')
            figures.mkdir(mode=0o700, exist_ok=True)
            stem, ext = os.path.splitext(clean)
            target, n = figures / clean, 1
            while target.exists():
                n += 1
                target = figures / ('%s-%d%s' % (stem, n, ext))
            _atomic_write(target, data)
            return {'path': 'figures/' + target.name, 'size': length, 'sha256': _sha(data)}

    def figure(self, request):
        """D395: the bytes of one PNG or JPEG of a document's folder, for the Markdown preview of `![](figures/x.png)`.
        Request {id, path}; returns (media type, bytes). The type is the sniffed one, never the file name's."""
        if type(request) is not dict or set(request) != {'id', 'path'}:
            raise ValueError('invalid figure request')
        if type(request['path']) is not str or os.path.splitext(request['path'])[1].lower() not in ('.png', '.jpg', '.jpeg'):
            raise ValueError('a figure is a PNG or JPEG')
        with self.lock:
            target = self._find(request['id'], request['path'], 'asset')
            with open(target, 'rb') as stream:
                data = stream.read(MAX_ASSET + 1)
        if len(data) > MAX_ASSET:
            raise OverflowError('figure too large')
        for magic, ext in IMAGE_MAGIC:
            if data.startswith(magic) and ext != '.pdf':
                return ('image/png' if ext == '.png' else 'image/jpeg'), data
        raise ValueError('the content is not a PNG or JPEG')

    # ------------------------------------------------------------ create/update
    def create(self, request):
        keys = {'title', 'format', 'template', 'course_id', 'course_title', 'year', 'period', 'exam_label', 'problem', 'lang'}
        if type(request) is not dict or set(request) != keys:
            raise ValueError('invalid create request')
        fmt, kind, lang = request['format'], request['template'], request['lang']
        if fmt not in DOCUMENT_FORMATS or kind not in DOCUMENT_TEMPLATES or lang not in ('el', 'en'):
            raise ValueError('invalid create request')
        if kind == 'thesis' and fmt != 'latex':
            raise ValueError('the thesis template is LaTeX')
        title = _one_line(request['title'], 200)
        course, exam, problem = (_one_line(request[k], 200) for k in ('course_title', 'exam_label', 'problem'))
        if not title:
            raise ValueError('a title is needed')
        main = 'main.md' if fmt == 'markdown' else 'main.tex'
        value = {'title': title, 'format': fmt, 'template': kind, 'main': main, 'course_id': request['course_id'],
                 'year': request['year'], 'period': _one_line(request['period'], 80), 'problem': problem[:120], 'statement': None,
                 'cover': None}
        doc_id = 'doc-' + uuid4().hex
        encode('document', doc_id, value)  # validate before anything is written
        if kind == 'thesis':
            files = self.assets.thesis_files()  # KeyError when not installed
        elif fmt == 'markdown':
            files = {main: templates.markdown(kind, lang, title, course, exam, problem).encode('utf-8')}
        else:
            files = {main: templates.latex(kind, lang, title, course, exam, problem).encode('utf-8')}
        return self._create(doc_id, value, files)

    def create_from_text(self, request, name, data):
        """A new Markdown document whose main file is `data`, the bytes of a text file of the
        Inbox named `name` (T007 slice 2): UTF-8, at most MAX_TEXT bytes. The request is that
        of create() without format/template (always a Markdown solution)."""
        keys = {'title', 'course_id', 'course_title', 'year', 'period', 'exam_label', 'problem', 'lang'}
        if type(request) is not dict or set(request) != keys:
            raise ValueError('invalid request')
        if os.path.splitext(name)[1].lower() not in ('.md', '.markdown', '.txt'):
            raise ValueError('only .md, .markdown or .txt')
        if len(data) > MAX_TEXT:
            raise OverflowError('file too large to edit')
        try:
            data.decode('utf-8')
        except UnicodeDecodeError:
            raise ValueError('not UTF-8 text')
        title = _one_line(request['title'], 200) or _one_line(os.path.splitext(name)[0][:200], 200)
        if not title:
            raise ValueError('a title is needed')
        value = {'title': title, 'format': 'markdown', 'template': 'blank', 'main': 'main.md', 'course_id': request['course_id'],
                 'year': request['year'], 'period': _one_line(request['period'], 80), 'problem': _one_line(request['problem'], 120),
                 'statement': None, 'cover': None}
        doc_id = 'doc-' + uuid4().hex
        encode('document', doc_id, value)
        return self._create(doc_id, value, {'main.md': data})

    def latex_from_markdown(self, request):
        """T007 slice 8 (D144): the .tex text of a Markdown document whose body the editor
        converted (web/mdtex.js), and with `create` a new LaTeX solution of the same course,
        exam and problem whose main.tex is that text. The Markdown document is not changed.
        Request {id, body, lang, create}; returns {tex, document (summary or None)}."""
        if type(request) is not dict or set(request) != {'id', 'body', 'lang', 'create'}:
            raise ValueError('invalid request')
        body, lang, create = request['body'], request['lang'], request['create']
        if type(body) is not str or lang not in ('el', 'en') or type(create) is not bool or '\x00' in body:
            raise ValueError('invalid request')
        if any(0xD800 <= ord(c) <= 0xDFFF for c in body):
            raise ValueError('invalid text')
        with self.lock:
            row = self._record(request['id'])
            self._dir(request['id'])
            source = self._value(row)
        if source['format'] != 'markdown':
            raise ValueError('only a Markdown document converts to LaTeX')
        tex = templates.latex_from_markdown(lang, body)
        if len(tex.encode('utf-8')) > MAX_TEXT:
            raise OverflowError('the .tex file would be too large')
        if not create:
            return {'tex': tex, 'document': None}
        suffix = ' (LaTeX)'
        value = {'title': source['title'][:200 - len(suffix)] + suffix, 'format': 'latex', 'template': 'solution', 'main': 'main.tex',
                 'course_id': source['course_id'], 'year': source['year'], 'period': source['period'], 'problem': source['problem'],
                 'statement': None, 'cover': None}
        doc_id = 'doc-' + uuid4().hex
        encode('document', doc_id, value)
        return {'tex': tex, 'document': self._create(doc_id, value, {'main.tex': tex.encode('utf-8')})}

    def _create(self, doc_id, value, files):
        with self.lock:
            if len(self.library.list('document')) >= MAX_DOCUMENTS:
                raise OverflowError('too many documents')
            directory(self.paths.root); directory(self.paths.private)
            self.folder.mkdir(mode=0o700, exist_ok=True)
            temp = self.folder / ('.new-' + uuid4().hex)
            temp.mkdir(mode=0o700)
            try:
                for name, data in files.items():
                    target = temp.joinpath(*PurePosixPath(name).parts)
                    target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                    _atomic_write(target, data)
                os.replace(temp, self.folder / doc_id)
            except BaseException:
                shutil.rmtree(temp, ignore_errors=True)
                raise
            try:
                saved = self.library.save('document', doc_id, value)
            except BaseException:
                shutil.rmtree(self.folder / doc_id, ignore_errors=True)
                raise
            return self._summary(saved)

    def update(self, request):
        """Rename a document or change what it is for (expected revision required)."""
        if type(request) is not dict or set(request) != {'id', 'expected', 'title', 'problem'}:
            raise ValueError('invalid update request')
        with self.lock:
            row = self._record(request['id'])
            value = dict(self._value(row), title=_one_line(request['title'], 200), problem=_one_line(request['problem'], 120))
            if not value['title']:
                raise ValueError('a title is needed')
            saved = self.library.save('document', request['id'], value, request['expected'])
            return self._summary(saved)

    def set_statement(self, request):
        """Set (or clear, None) the PDF a document solves; `expected` revision required.
        statement: {sha256, name} of a private stored file or {path, blob} of a file of the
        public snapshot (checked by the caller to exist). Returns the summary and the
        previous private file, so that the caller can release it."""
        if type(request) is not dict or set(request) != {'id', 'expected', 'statement'}:
            raise ValueError('invalid statement request')
        with self.lock:
            row = self._record(request['id'])
            old = self._value(row)['statement']
            value = dict(self._value(row), statement=request['statement'])
            saved = self.library.save('document', request['id'], value, request['expected'])
            previous = old.get('sha256') if old and old.get('sha256') != (request['statement'] or {}).get('sha256') else None
            return self._summary(saved), previous

    def set_cover(self, request):
        """Set (or remove, None) the cover page of a document; `expected` revision required.
        The texts are single lines (spaces collapsed), at most 200 characters each."""
        if type(request) is not dict or set(request) != {'id', 'expected', 'cover'}:
            raise ValueError('invalid cover request')
        cover = request['cover']
        if cover is not None:
            if type(cover) is not dict or set(cover) != set(COVER_FIELDS):
                raise ValueError('invalid cover')
            cover = {k: (cover[k] if k in ('style', 'accent') else _one_line(cover[k], 200)) for k in COVER_FIELDS}
        with self.lock:
            row = self._record(request['id'])
            value = dict(self._value(row), cover=cover)
            saved = self.library.save('document', request['id'], value, request['expected'])
            return self._summary(saved)

    def delete(self, request):
        if type(request) is not dict or set(request) != {'id', 'expected'}:
            raise ValueError('invalid delete request')
        with self.lock:
            statement = self._value(self._record(request['id']))['statement']
            folder = self.folder / request['id']
            self.library.save('document', request['id'], None, request['expected'])
            if folder.is_dir() and not folder.is_symlink():
                trash = self.folder / ('.deleted-' + uuid4().hex)
                os.replace(folder, trash)
                shutil.rmtree(trash, ignore_errors=True)
            return {'removed': request['id'], 'released': (statement or {}).get('sha256')}

    # ---------------------------------------------------------------- outputs
    def compile_target(self, doc_id):
        with self.lock:
            row = self._record(doc_id)
            if row.value['format'] != 'latex':
                raise ValueError('only LaTeX documents compile')
            return self._dir(doc_id), row.value['main']

    def synctex(self, request):
        """T007 slice 8 (D144): SyncTeX of the last successful PDF of a LaTeX document.
        {id, pdf, op: 'edit', page, x, y} → {path, line}: the source of a point of the page
        (x, y in hundredths of a PDF point from the page's top-left corner);
        {id, pdf, op: 'view', path, line} → {page, line, boxes: [[x, y, w, h] in PDF points]}.
        `pdf` is the SHA-256 of the PDF the person sees; a PDF without its SyncTeX file (an
        older compile, or replaced since) is KeyError. Nothing found is {found: false}."""
        if type(request) is not dict or 'op' not in request:
            raise ValueError('invalid request')
        op = request['op']
        keys = {'id', 'pdf', 'op', 'page', 'x', 'y'} if op == 'edit' else {'id', 'pdf', 'op', 'path', 'line'} if op == 'view' else None
        if keys is None or set(request) != keys or type(request['pdf']) is not str or not SHA.fullmatch(request['pdf']):
            raise ValueError('invalid request')
        if op == 'edit' and not (all(type(request[k]) is int for k in ('page', 'x', 'y')) and 1 <= request['page'] <= 100000
                                 and 0 <= request['x'] <= 10 ** 7 and 0 <= request['y'] <= 10 ** 7):
            raise ValueError('invalid point')
        if op == 'view' and not (type(request['path']) is str and 0 < len(request['path']) <= 512 and type(request['line']) is int
                                 and 1 <= request['line'] <= 10 ** 7):
            raise ValueError('invalid line')
        from desmou.documents import synctex as sync
        with self.lock:
            row = self._record(request['id'])
            if row.value['format'] != 'latex':
                raise ValueError('only LaTeX documents have SyncTeX')
            folder = self._dir(request['id'])
            path = legacy.hidden(folder) / ('sync-%s.gz' % request['pdf'])
            key = (request['id'], request['pdf'])
            if path.is_symlink() or not path.is_file():  # an older PDF: its map went with it
                self._sync_cache.pop(key, None)
                raise KeyError('no SyncTeX for this PDF')
            index = self._sync_cache.get(key)
        if index is None:
            index = sync.load(path, folder)
            with self.lock:
                self._sync_cache[key] = index
                while len(self._sync_cache) > 4:
                    self._sync_cache.pop(next(iter(self._sync_cache)))
        if op == 'edit':
            hit = index.edit(request['page'], request['x'] / 100, request['y'] / 100)
            return {'found': hit is not None, **(hit or {})}
        hit = index.view(request['path'], request['line'])
        return {'found': hit is not None, **(hit or {})}

    def pdf(self, ref):
        """Bytes of the last successful PDF of a document, if it still has SHA-256 ref['pdf']."""
        doc_id, sha = ref['doc'], ref['pdf']
        if not SHA.fullmatch(sha):
            raise ValueError('invalid reference')
        with self.lock:
            path = legacy.hidden(self._dir(doc_id)) / 'last.pdf'
            if path.is_symlink():
                raise KeyError('no PDF')
            try:
                data = path.read_bytes()[:MAX_PDF + 1]
            except OSError:
                raise KeyError('no PDF yet')
        if len(data) > MAX_PDF:
            raise ValueError('too large for a preview')
        if _sha(data) != sha:
            raise KeyError('the PDF was replaced by a newer compile')
        return data
