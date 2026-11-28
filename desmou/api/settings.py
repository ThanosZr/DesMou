"""Private settings and planner-draft services. The HTTP handler owns session/Origin checks.

Settings (desmou.core.settings) are one revisioned record of the private Library, written with
the expected revision like the layout (a stale writer gets a conflict, never a silent
overwrite). Planner drafts (R-18) change every few seconds while someone types, so they are
not Library revisions (the history is append-only): they are one bounded JSON file in the
private directory, replaced atomically, and removed when nothing is unsaved.
"""
from dataclasses import asdict
import json
import os
import re
from pathlib import Path
from threading import RLock

from desmou.core.settings import CURRENT_ID, default_settings, upgrade, validate
from desmou.library import Library, RevisionConflict, WorkspacePaths, default_root, directory
from desmou.portable import UUID, match, walk

DRAFT_FILE = 'planner-drafts.json'
DRAFT_KINDS = ('plan', 'task', 'note', 'progress', 'collection', 'tag', 'favorite')
DRAFT_KEY = re.compile(r'(?:%s):(?:new|[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12})' % '|'.join(DRAFT_KINDS))
FIELD = re.compile(r'[a-z][a-z_]{0,31}')
MAX_DRAFTS = 64
MAX_DRAFT_BYTES = 1048576


class SettingsAPI:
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
            current = self.library.get('settings', CURRENT_ID)
            status, value = 'default', default_settings()
            if current is not None and current.value is not None:
                try:
                    value, status = validate(upgrade(current.value)), 'saved'
                except ValueError:
                    status = 'unsupported'  # a newer schema: keep it, show the defaults
            return {'value': value, 'revision': current.revision if current else None, 'status': status}

    def write(self, request):
        if type(request) is not dict or set(request) != {'expected', 'value'}:
            raise ValueError('invalid settings request')
        expected, value = request['expected'], request['value']
        if expected is not None and not match(UUID, expected):
            raise ValueError('invalid expected revision')
        validate(value)
        with self.lock:
            existing = self.library.get('settings', CURRENT_ID)
            if (existing.revision if existing else None) != expected:
                raise RevisionConflict('settings revision conflict')
            return asdict(self.library.save('settings', CURRENT_ID, value, expected))


def launch_options(root):
    """Settings that act at launch (D081 static cache, D076 native omnibox), read without
    creating anything: a missing, unreadable or unsupported store gives the defaults."""
    defaults = default_settings()['experimental']
    try:
        if not WorkspacePaths(Path(root if root is not None else default_root())).database.is_file():
            return defaults
        current = Library(root).get('settings', CURRENT_ID)
        return validate(upgrade(current.value))['experimental'] if current is not None and current.value is not None else defaults
    except Exception:  # never block a launch on a settings problem (sqlite3, OSError, ValueError)
        return defaults


def validate_drafts(forms):
    if type(forms) is not dict or len(forms) > MAX_DRAFTS:
        raise ValueError('invalid planner drafts')
    walk(forms)
    for key, draft in forms.items():
        if not DRAFT_KEY.fullmatch(key) or type(draft) is not dict or len(draft) > 16:
            raise ValueError('invalid planner draft')
        for name, value in draft.items():
            if not FIELD.fullmatch(name):
                raise ValueError('invalid planner draft field')
            if type(value) is str:
                if len(value) > 200000:
                    raise ValueError('planner draft field too long')
            elif type(value) is list:
                if len(value) > 1000 or not all(type(x) is str and len(x) <= 200 for x in value):
                    raise ValueError('invalid planner draft list')
            elif not (type(value) is bool or type(value) is int or value is None):
                raise ValueError('invalid planner draft value')
    raw = json.dumps({'schema_version': 1, 'forms': forms}, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    if len(raw.encode('utf-8')) > MAX_DRAFT_BYTES:
        raise ValueError('planner drafts too large')
    return raw


class DraftStore:
    """Unsaved planner forms of this account, kept only on this device (private scope)."""

    def __init__(self, root=None):
        self.paths = WorkspacePaths(Path(root if root is not None else default_root()).absolute())
        self.lock = RLock()

    @property
    def path(self):
        return self.paths.private / DRAFT_FILE

    def read(self):
        with self.lock:
            path = self.path
            if path.is_symlink():
                raise ValueError('unsafe drafts file')
            try:
                data = json.loads(path.read_text(encoding='utf-8'))
            except FileNotFoundError:
                return {'forms': {}}
            except ValueError:
                return {'forms': {}, 'status': 'unreadable'}  # a torn or foreign file is ignored
            if type(data) is not dict or set(data) != {'schema_version', 'forms'} or data['schema_version'] != 1:
                return {'forms': {}, 'status': 'unreadable'}
            try:
                validate_drafts(data['forms'])
            except ValueError:
                return {'forms': {}, 'status': 'unreadable'}
            return {'forms': data['forms']}

    def write(self, request):
        if type(request) is not dict or set(request) != {'forms'}:
            raise ValueError('invalid planner drafts request')
        forms = request['forms']
        raw = None if forms is None or forms == {} else validate_drafts(forms)
        with self.lock:
            directory(self.paths.root); directory(self.paths.private)
            path = self.path
            if path.is_symlink():
                raise ValueError('unsafe drafts file')
            if raw is None:
                try:
                    path.unlink()
                except FileNotFoundError:
                    pass
                return {'stored': 0}
            part = path.with_name(DRAFT_FILE + '.part')
            try:
                part.unlink()
            except FileNotFoundError:
                pass
            fd = os.open(part, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            try:
                with os.fdopen(fd, 'wb') as out:
                    out.write(raw.encode('utf-8'))
                    out.flush()
                    os.fsync(out.fileno())
                os.replace(part, path)  # a crash leaves either the old or the new file
            except BaseException:
                try:
                    part.unlink()
                except FileNotFoundError:
                    pass
                raise
            if hasattr(os, 'O_DIRECTORY'):
                dfd = os.open(self.paths.private, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    os.fsync(dfd)
                finally:
                    os.close(dfd)
            return {'stored': len(forms)}
