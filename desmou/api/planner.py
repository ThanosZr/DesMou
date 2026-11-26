"""Local private planner API service. The HTTP handler owns session/Origin checks."""
from dataclasses import asdict
from pathlib import Path
import sqlite3

from desmou.library import Library, RevisionConflict, default_root
from desmou.library.planner import KINDS, Planner, recommendations, schedule
from desmou.portable import UUID, match


def load_source(root):
    # Only the last validated cache, never a network request from the planner.
    from desmou.api.workspace import project
    from desmou.sync import SyncService
    service = SyncService(root)
    sid, manifest = service.cache.head()
    if sid is None:
        return None, None, (), {'exams': [], 'artifacts': []}
    catalogue, exams, folders, artifacts, _ = service.catalogue(manifest)
    return sid, catalogue, exams, project(catalogue, exams, folders, artifacts)


class PlannerAPI:
    def __init__(self, root=None, source_loader=load_source):
        self.root = Path(root) if root is not None else default_root()
        self.source_loader = source_loader
        self._library = None

    @property
    def library(self):
        if self._library is None:
            self._library = Library(self.root)
        return self._library

    def read(self):
        records = {kind: self.library.list(kind) for kind in KINDS}
        source_error = False
        try:
            sid, _, _, projection = self.source_loader(self.root)
        except (OSError, ValueError, KeyError, StopIteration, sqlite3.Error):
            sid, projection, source_error = None, {'exams': [], 'artifacts': []}, True
        return {'records': {kind: [asdict(r) for r in values] for kind, values in records.items()},
                'source_snapshot': sid, 'source_error': source_error,
                'schedule': schedule(records['exam'], projection['exams']),
                'recommendations': recommendations(records['course'], projection['artifacts'])}

    def write(self, data):
        if not isinstance(data, dict) or not isinstance(data.get('kind'), str):
            raise ValueError('invalid planner request')
        kind = data['kind']
        action = data.get('action')
        expected = data.get('expected')
        if expected is not None and not match(UUID, expected):
            raise ValueError('invalid expected revision')
        ident = data.get('id')
        if not isinstance(ident, str):
            raise ValueError('invalid entity identity')
        planner = Planner(self.library)
        common = {'kind', 'action', 'expected', 'id'}
        if action == 'select' and kind in ('course', 'exam') and set(data) == common | {'snapshot'}:
            sid, catalogue, exams, _ = self.source_loader(self.root)
            if sid is None or sid != data['snapshot']:
                raise RevisionConflict('public snapshot changed; refresh selection')
            if kind == 'course':
                result = planner.select_course(catalogue, ident, True, expected)
            else:
                result = planner.select_exam(catalogue, exams, ident, True, expected)
        elif action == 'unselect' and set(data) == common:
            result = planner.unselect(kind, ident, expected)
        elif action == 'save' and set(data) == common | {'value'}:
            result = planner.save(kind, ident, data['value'], expected)
        else:
            raise ValueError('invalid planner action')
        return asdict(result)
