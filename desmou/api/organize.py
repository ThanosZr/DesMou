"""The person's organization of their course material (T007 slice 4, USER 28/11/2026, D122–D124).

* ``OrganizeAPI``: the private record of desmou.core.organize (rename a file of the exam
  repository, place it under another course, year or period), read and written with the
  expected revision like the settings: a stale writer gets a conflict, never an overwrite.
* ``CourseFolders``: one ordinary folder per course on the disk, ``<data root>/Μαθήματα``,
  that the file manager opens (Explorer, Finder, the Linux file manager): the course's exam
  files that are in the local cache (with the person's names and places), their solutions
  (the files of each document and its last PDF), their own attached files, their planner
  notes, and what the repository has for the course. It is a copy made on request: the
  originals stay in DesMou's private store and public cache. DesMou writes and removes only
  files it wrote itself and that are unchanged since (a manifest with their SHA-256); a file
  the person added or edited there is never deleted or replaced.
"""
from dataclasses import asdict
import hashlib
import json
import os
import re
import unicodedata
from pathlib import Path
from threading import RLock

from desmou import legacy
from desmou.core.organize import CURRENT_ID, PERIODS, default_value, validate
from desmou.library import Library, RevisionConflict, default_root, directory
from desmou.portable import UUID, match

BASE_NAME = 'Μαθήματα'
MANIFEST = '.desmou-folders.json'
MAX_FILES = 20000
MAX_BYTES = 2 * 1024 * 1024 * 1024
BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f\x7f]+')
RESERVED = re.compile(r'(?i)(?:con|prn|aux|nul|com[0-9]|lpt[0-9])')
PERIOD_NAMES = {'ΚΑΝ': 'ΚΑΝ', 'KΑΝ': 'ΚΑΝ', 'ΕΠΑΝ': 'ΕΠΑΝ'}
README = """Αυτός ο φάκελος φτιάχτηκε από το DesMou («Φάκελοι μαθημάτων»).

Ένας φάκελος ανά μάθημα, ανά εξάμηνο:
  Θέματα/<έτος>/<περίοδος>/   τα θέματα του αποθετηρίου που έχεις κατεβάσει, με τα δικά σου ονόματα και θέσεις
  Λύσεις/<λύση>/               οι λύσεις σου (αρχεία και το τελευταίο PDF)
  Τα αρχεία μου/               αρχεία που επισύναψες στο μάθημα
  Σχόλια/                      τα σχόλιά σου στα PDF (ανά σελίδα) και στις εικόνες
  Σημειώσεις.md                οι σημειώσεις του planner για το μάθημα
  Repo.md                      τι έχει το αποθετήριο για το μάθημα

Είναι αντίγραφα: τα πρωτότυπα μένουν στο DesMou. Μπορείς να σύρεις ένα αρχείο από εδώ σε άλλο
πρόγραμμα (π.χ. στο ChatGPT). Το DesMou ενημερώνει μόνο αρχεία που έγραψε το ίδιο και δεν άλλαξαν·
ό,τι προσθέσεις ή αλλάξεις εδώ δεν σβήνεται και δεν αντικαθίσταται.

This folder was made by DesMou ("Course folders"): one folder per course with your exam files,
solutions, attached files, comments on PDFs and images, planner notes and what the repository has. They are copies; DesMou only
updates or removes files it wrote and that are unchanged, never files you added or edited.
"""


class OrganizeAPI:
    def __init__(self, root=None):
        self.root = Path(root) if root is not None else default_root()
        self._library = None
        self.lock = RLock()

    @property
    def library(self):
        if self._library is None:
            self._library = Library(self.root)
        return self._library

    def read(self):
        with self.lock:
            current = self.library.get('organize', CURRENT_ID)
            if current is None or current.value is None:
                return {'value': default_value(), 'revision': None}
            return {'value': validate(current.value), 'revision': current.revision}

    def write(self, request):
        if type(request) is not dict or set(request) != {'expected', 'value'}:
            raise ValueError('invalid organization request')
        expected, value = request['expected'], request['value']
        if expected is not None and not match(UUID, expected):
            raise ValueError('invalid expected revision')
        validate(value)
        with self.lock:
            existing = self.library.get('organize', CURRENT_ID)
            if (existing.revision if existing else None) != expected:
                raise RevisionConflict('organization revision conflict')
            return asdict(self.library.save('organize', CURRENT_ID, value, expected))


# ---------------------------------------------------------------------------- pure helpers
def safe_name(name, limit=80, fallback='_'):
    """A file or folder name valid on Windows, macOS and Linux (NFC, no separators, control
    or reserved characters, no leading/trailing dots or spaces, not a device name)."""
    name = unicodedata.normalize('NFC', str(name or ''))
    name = BAD.sub(' ', name)
    name = ' '.join(name.split()).strip(' .')
    stem, ext = os.path.splitext(name)
    if len(ext) > 12 or not ext[1:].isalnum():
        stem, ext = name, ''
    stem = stem[:max(1, limit - len(ext))].rstrip(' .')
    name = (stem + ext) if stem else ''
    if not name or name.startswith('.'):
        name = fallback + name
    if RESERVED.fullmatch(name.split('.')[0]):
        name = '_' + name
    return name


def unique(name, used):
    """`name`, or `name (2)`, `name (3)` … if a case-insensitive equal name is in `used`."""
    stem, ext = os.path.splitext(name)
    candidate, n = name, 2
    while candidate.casefold() in used:
        candidate = '%s (%d)%s' % (stem, n, ext)
        n += 1
    used.add(candidate.casefold())
    return candidate


def overlay(artifacts, items):
    """{path: artifact with the person's changes}: name, course_id, year, raw_period; plus
    `changed` (which fields) and `stale` (the file changed in the repository since)."""
    by_path = {i['path']: i for i in items}
    out = {}
    for a in artifacts:
        a = dict(a)
        a['name'] = a['path'].rsplit('/', 1)[-1]
        item = by_path.get(a['path'])
        a['changed'], a['stale'] = [], False
        if item is not None:
            a['stale'] = item['blob'] != a['blob']
            for key, field in (('name', 'name'), ('course_id', 'course_id'), ('year', 'year'), ('period', 'raw_period')):
                if item[key] is not None and item[key] != a.get(field):
                    a[field] = item[key]
                    a['changed'].append(key)
        out[a['path']] = a
    return out


def semester_folder(course):
    sems = [s for s in course.get('semesters') or [] if type(s) is int]
    return '%dο εξάμηνο' % min(sems) if sems else 'Χωρίς εξάμηνο'


def course_folders(courses):
    """{course id: relative folder} for every course, deterministic, unique per semester."""
    used, out = {}, {}
    for c in sorted(courses, key=lambda c: (semester_folder(c), c['title'], c['id'])):
        sem = semester_folder(c)
        name = unique(safe_name(c['title'], 90, 'μάθημα'), used.setdefault(sem, set()))
        out[c['id']] = sem + '/' + name
    return out


def repo_markdown(course, files, folders):
    """What the repository has for a course (and the person's changes), as Markdown."""
    lines = ['# %s' % course['title'], '', 'Αρχεία του αποθετηρίου θεμάτων για το μάθημα (μόνο ανάγνωση).', '',
             '| Αρχείο | Έτος | Περίοδος | Στον υπολογιστή | Οι αλλαγές σου |', '|---|---|---|---|---|']
    for a in sorted(files, key=lambda a: (-(a.get('year') or 0), a.get('raw_period') or '', a['name'])):
        changes = ', '.join(a['changed']) or '—'
        if a['stale']:
            changes += ' (το αρχείο άλλαξε στο αποθετήριο)'
        lines.append('| %s | %s | %s | %s | %s |' % (a['path'].replace('|', '\\|'), a.get('year') or '—', a.get('raw_period') or '—',
                                                    'ναι' if a['cached'] else 'όχι (κατέβασέ το από τη σελίδα του μαθήματος)', changes))
    if not files:
        lines.append('| — | | | | |')
    if folders:
        lines += ['', 'Φάκελοι περιόδων: %d' % len(folders)]
    return '\n'.join(lines) + '\n'


def comments_markdown(value, course_title, path, media='pdf'):
    from desmou.api.annotations import markdown
    return markdown(value, course_title, path, media)


def _sha(data):
    return hashlib.sha256(data).hexdigest()


# ---------------------------------------------------------------------------- disk folders
class CourseFolders:
    def __init__(self, root, organize, documents, inbox, catalogue_reader, public_cache):
        self.root = Path(root if root is not None else default_root()).absolute()
        self.organize, self.documents, self.inbox = organize, documents, inbox
        self.read_catalogue, self.public_cache = catalogue_reader, public_cache
        self.revealer = None  # set by the server (the Inbox's opener); tests record calls
        self.annotations = None  # set by the server (desmou.api.annotations): comments on PDFs (D127)
        self.lock = RLock()

    @property
    def base(self):
        return self.root / BASE_NAME

    # -------------------------------------------------------------- what to write
    def plan(self, course_ids=None):
        """(folders by course id, {relative path: bytes provider}, report counts)."""
        catalogue = self.read_catalogue()
        courses = {c['id']: c for c in catalogue['courses']}
        folders = course_folders(catalogue['courses'])
        items = self.organize.read()['value']['items']
        files = overlay(catalogue['artifacts'], items)
        wanted = set(course_ids) if course_ids is not None else None
        out, counts, placed = {}, {'uncached': 0}, {}
        by_course = {}
        cache = self.public_cache()
        cached = cache.shas()
        for a in files.values():
            a['cached'] = a['blob'] in cached
            by_course.setdefault(a.get('course_id'), []).append(a)
        docs = [d for d in self.documents.list()['documents'] if not d['missing']]
        attachments = self.inbox.attachments()['attachments']
        notes = [r.value for r in self.organize.library.list('note') if r.value['course_id'] and r.value['text'].strip()]
        # D127: comments on PDFs (and on images, D133), under the course of the file now (an
        # exam file moved by the person goes with it), else the course recorded with them.
        comments = []
        for key, value in (self.annotations.records() if self.annotations is not None else []):
            ref = value['ref']
            course = files[ref['path']].get('course_id') if 'path' in ref and ref['path'] in files else value['course_id']
            if course and value['notes']:
                comments.append((course, value, files[ref['path']]['name'] if 'path' in ref and ref['path'] in files else value['name'], ref.get('path'),
                                 'image' if key.startswith('img:') else 'pdf'))
        # Every course with something of its own on this computer: a cached exam file, a
        # document, an attached file or a note (not every course of the catalogue).
        with_content = ({cid for cid, rows in by_course.items() if any(a['cached'] for a in rows)}
                        | {d['course_id'] for d in docs} | {a['course_id'] for a in attachments} | {n['course_id'] for n in notes}
                        | {c[0] for c in comments})
        targets = [cid for cid in courses if (cid in wanted if wanted is not None else cid in with_content)]
        for cid in targets:
            course, top = courses[cid], folders[cid]
            mine = by_course.get(cid, [])
            used = {}
            for a in sorted(mine, key=lambda a: a['path']):
                if not a['cached']:
                    counts['uncached'] += 1
                    continue
                year = str(a['year']) if type(a.get('year')) is int else 'Χωρίς έτος'
                period = safe_name(PERIOD_NAMES.get(a.get('raw_period'), a.get('raw_period') or 'Χωρίς περίοδο'), 40)
                folder = '%s/Θέματα/%s/%s' % (top, year, period)
                name = unique(safe_name(a['name'], 120, 'αρχείο'), used.setdefault(folder, set()))
                out[folder + '/' + name] = (lambda blob=a['blob']: cache.get(blob))
                placed[a['path']] = folder + '/' + name
            out[top + '/Repo.md'] = (lambda c=course, m=mine: repo_markdown(c, m, [f for f in catalogue['folders'] if f.get('course_id') == c['id']]).encode('utf-8'))
            used_docs = set()
            for d in (d for d in docs if d['course_id'] == cid):
                folder = '%s/Λύσεις/%s' % (top, unique(safe_name(d['title'], 80, 'λύση'), used_docs))
                for f in self.documents.files(d['id'])['files'][:400]:
                    rel = '/'.join(safe_name(p, 120) for p in f['path'].split('/'))
                    out[folder + '/' + rel] = (lambda doc=d['id'], p=f['path']: (self.documents.folder / doc / p).read_bytes())
                if d['pdf']:
                    out[folder + '/' + safe_name(d['title'], 80, 'λύση') + '.pdf'] = (lambda doc=d['id']: (legacy.hidden(self.documents.folder / doc) / 'last.pdf').read_bytes())
            used_files = set()
            for a in (a for a in attachments if a['course_id'] == cid):
                stored = self.inbox.store / a['sha256']
                out['%s/Τα αρχεία μου/%s' % (top, unique(safe_name(a['name'], 120, 'αρχείο'), used_files))] = (lambda p=stored: p.read_bytes())
            used_comments = set()
            for _, value, name, repo_path, media in (c for c in comments if c[0] == cid):
                file = unique(safe_name(os.path.splitext(name)[0], 100, 'σχόλια') + '.md', used_comments)
                out['%s/Σχόλια/%s' % (top, file)] = (lambda v=value, c=course, p=repo_path, m=media: comments_markdown(v, c['title'], p, m).encode('utf-8'))
            texts = [n['text'] for n in notes if n['course_id'] == cid]
            if texts:
                out[top + '/Σημειώσεις.md'] = (lambda c=course, t=texts: ('# Σημειώσεις · %s\n\n' % c['title'] + '\n\n---\n\n'.join(t) + '\n').encode('utf-8'))
        if len(out) > MAX_FILES:
            raise OverflowError('too many files for the course folders')
        counts['placed'] = placed
        return folders, targets, out, counts

    # -------------------------------------------------------------- writing
    def _manifest(self):
        try:
            value = json.loads(legacy.moved(self.base / MANIFEST, self.base / legacy.FOLDERS_MANIFEST).read_text(encoding='utf-8'))
            files = value.get('files') if type(value) is dict else None
            return {k: v for k, v in files.items() if type(k) is str and type(v) is str} if type(files) is dict else {}
        except (OSError, ValueError):
            return {}

    def _target(self, rel):
        """The absolute path of `rel` below the base, refusing links and escapes."""
        parts = rel.split('/')
        if not parts or any(p in ('', '.', '..') or p != safe_name(p, 200, p) for p in parts):
            raise ValueError('unsafe course folder path')
        path = self.base
        for p in parts:
            path = path / p
            if path.is_symlink():
                raise ValueError('a link in the course folders')
        return path

    def _write(self, path, data):
        for parent in reversed(path.parents):
            if parent == self.base or self.base in parent.parents:
                if parent.is_symlink():
                    raise ValueError('a link in the course folders')
                parent.mkdir(exist_ok=True)
        part = path.with_name('.' + path.name + '.desmou-part')
        with open(part, 'wb') as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(part, path)

    def build(self, course_ids=None):
        """Write the folders of `course_ids` (None: every course with material). Returns a report."""
        with self.lock:
            if self.base.is_symlink():
                raise ValueError('the course folders are a link')
            directory(self.root)
            self.base.mkdir(exist_ok=True)
            folders, targets, wanted, counts = self.plan(course_ids)
            manifest, report = self._manifest(), {'written': 0, 'unchanged': 0, 'removed': 0, 'kept': [], 'bytes': 0}
            readme = README.encode('utf-8')
            wanted['README.txt'] = lambda: readme
            for rel, provider in sorted(wanted.items()):
                data = provider()
                if data is None:
                    continue
                report['bytes'] += len(data)
                if report['bytes'] > MAX_BYTES:
                    raise OverflowError('the course folders are too large')
                path, sha = self._target(rel), _sha(data)
                if path.exists():
                    current = _sha(path.read_bytes()) if path.is_file() else None
                    if current == sha:
                        manifest[rel] = sha
                        report['unchanged'] += 1
                        continue
                    if manifest.get(rel) != current:
                        report['kept'].append(rel)  # added or edited by the person: never replaced
                        manifest.pop(rel, None)
                        continue
                self._write(path, data)
                manifest[rel] = sha
                report['written'] += 1
            scope = None if course_ids is None else tuple(folders[c] + '/' for c in targets)
            for rel in sorted(set(manifest) - set(wanted)):
                if scope is not None and not rel.startswith(scope):
                    continue
                path = self._target(rel)
                try:
                    if path.is_file() and _sha(path.read_bytes()) == manifest[rel]:
                        path.unlink()
                        report['removed'] += 1
                        self._prune(path.parent)
                    elif path.exists():
                        report['kept'].append(rel)
                except OSError:
                    report['kept'].append(rel)
                manifest.pop(rel, None)
            self._write(self.base / MANIFEST, json.dumps({'version': 1, 'files': manifest}, ensure_ascii=False, indent=0).encode('utf-8'))
            return {'base': str(self.base), 'courses': len(targets), 'uncached': counts['uncached'], **report,
                    'folders': {c: folders[c] for c in targets}, 'placed': counts['placed']}

    def _prune(self, folder):
        while folder != self.base and self.base in folder.parents:
            try:
                folder.rmdir()  # only when empty
            except OSError:
                return
            folder = folder.parent

    def open(self, course_id=None, file=None):
        """Build the folder of `course_id` (or every course) and open it in the file manager;
        with `file` (a repository path), the folder that holds that file's copy."""
        report = self.build(None if course_id is None else [course_id])
        target = self.base if course_id is None else self._target(report['folders'][course_id]) if course_id in report['folders'] else None
        if target is None:
            raise KeyError('no such course')
        if file is not None:
            if file not in report['placed']:
                raise KeyError('the file is not in the local cache')
            target = self._target(report['placed'][file]).parent
        if self.revealer is None:
            raise OSError('no file manager')
        self.revealer(target)
        return {**report, 'opened': str(target)}


def periods():
    return PERIODS


# ---------------------------------------------------------------------------- HTTP routes
GETS = ('/api/organize',)
POSTS = ('/api/organize', '/api/course-folders/build', '/api/course-folders/open')
WRITE_LIMIT = 4 * 1024 * 1024  # MAX_ITEMS items with long paths and names


def _body(handler, limit):
    from desmou.portable import pairs, reject
    length = handler.one('Content-Length')
    if (handler.headers.get_all('Transfer-Encoding') or not length or not length.isascii() or not length.isdecimal()
            or len(length) > len(str(limit)) or int(length) > limit or handler.one('Content-Type') != 'application/json'):
        raise ValueError('invalid body')
    raw = handler.rfile.read(int(length))
    if len(raw) != int(length):
        raise ValueError('short body')
    data = json.loads(raw, object_pairs_hook=pairs, parse_float=reject, parse_constant=reject)
    if type(data) is not dict:
        raise ValueError('invalid body')
    return data


def handle(handler, method):
    """Serve one organization route (session + exact Origin already checked); True if it was one."""
    import sqlite3
    s, path = handler.server, handler.path
    if method == 'GET' and path not in GETS or method == 'POST' and path not in POSTS:
        return False
    if not s.organize_slot.acquire(timeout=2):
        handler.deny(429)
        return True
    try:
        if method == 'GET':
            return handler.reply(200, s.organize.read()) or True
        data = _body(handler, WRITE_LIMIT if path == '/api/organize' else 16384)
        if path == '/api/organize':
            result = s.organize.write(data)
        elif set(data) == {'course'} and (data['course'] is None or type(data['course']) is str):
            course = data['course']
            result = s.folders.build(None if course is None else [course]) if path.endswith('/build') else s.folders.open(course)
        elif path.endswith('/open') and set(data) == {'course', 'file'} and type(data['course']) is str and type(data['file']) is str:
            result = s.folders.open(data['course'], data['file'])
        else:
            return handler.deny(400) or True
        return handler.reply(200, result) or True
    except RevisionConflict:
        handler.deny(409)
    except KeyError:
        handler.deny(404)
    except OverflowError:
        handler.deny(413)
    except (ValueError, TypeError, RecursionError):
        handler.deny(400)
    except (OSError, sqlite3.Error):
        handler.deny(503)
    finally:
        s.organize_slot.release()
    return True
