"""Private layout service over the existing revisioned SQLite Library."""
from dataclasses import asdict
from threading import RLock

from desmou.core.docking import CURRENT_ID, MAX_PRESETS, default_layout, validate
from desmou.library import Library, RevisionConflict
from desmou.portable import UUID, match


class LayoutAPI:
    def __init__(self, root=None):
        self.root = root
        self._library = None
        self.lock = RLock()

    @property
    def library(self):
        if self._library is None:
            self._library = Library(self.root)
        return self._library

    def read(self):
        with self.lock:
            current = self.library.get('layout', CURRENT_ID)
            status = 'default' if current is None or current.value is None else 'saved'
            value = default_layout()
            if status == 'saved':
                try:
                    value = validate(current.value)
                except ValueError:
                    status = 'unsupported'
            presets, unavailable = [], 0
            for row in self.library.list('layout'):
                if row.entity_id == CURRENT_ID:
                    continue
                try:
                    if not match(UUID, row.entity_id):
                        raise ValueError('legacy id')
                    validate(row.value)
                except ValueError:
                    unavailable += 1
                    continue
                if len(presets) < MAX_PRESETS:
                    presets.append(asdict(row))
                else:
                    unavailable += 1
            return {'current': value, 'revision': current.revision if current else None,
                    'status': status, 'presets': presets, 'unavailable': unavailable}

    def write(self, request):
        if type(request) is not dict or set(request) != {'id', 'expected', 'value'}:
            raise ValueError('invalid layout request')
        ident, expected, value = request['id'], request['expected'], request['value']
        if ident != CURRENT_ID and not match(UUID, ident):
            raise ValueError('invalid layout identity')
        if expected is not None and not match(UUID, expected):
            raise ValueError('invalid expected revision')
        if value is None and ident == CURRENT_ID:
            raise ValueError('reset current using the default layout')
        if value is not None:
            validate(value)
        with self.lock:
            existing = self.library.get('layout', ident)
            if (existing.revision if existing else None) != expected:
                raise RevisionConflict('layout revision conflict')
            if ident != CURRENT_ID and value is not None and (existing is None or existing.value is None):
                count = sum(row.entity_id != CURRENT_ID for row in self.library.list('layout'))
                if count >= MAX_PRESETS:
                    raise ValueError('layout preset limit')
            return asdict(self.library.save('layout', ident, value, expected))
