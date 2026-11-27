"""Read-only workspace projection of the validated T005 public snapshot."""
from dataclasses import asdict
from desmou.library import default_root
from desmou.catalogue.model import stable_id
from desmou.sync import SyncService


def project(catalogue, exams, folders, artifacts):
    courses = []
    for cid, rows in sorted(catalogue.courses.items()):
        preferred = sorted(rows, key=lambda r: ({'guide': 0, 'flow': 1, 'atlas': 2, 'mplas': 3}.get(r.source.kind, 4), r.title, r.source))
        semesters = sorted({r.semester for r in rows if r.semester is not None})
        courses.append({'id': cid, 'title': preferred[0].title,
                        'titles': sorted({r.title for r in rows}), 'semesters': semesters,
                        'unresolved': cid.startswith('unresolved:')})
    def material(row):
        return {**asdict(row), 'course_id': catalogue.resolve('mplas', row.course_key)}
    def artifact(row):
        # A blob may occur at several distinct paths. Include source and locator,
        # not just content hash, and require the current snapshot at navigation.
        return {**material(row), 'artifact_id': stable_id('artifact', row.source.url,
                                                        row.path, row.blob)}
    return {'courses': courses,
            'exams': [{**asdict(e), 'course_id': catalogue.resolve('atlas', e.course_key),
                       'exam_id': e.identity(catalogue), 'observation_id': e.observation_id} for e in exams],
            'folders': [material(f) for f in folders],
            'artifacts': [artifact(a) for a in artifacts]}


def read_catalogue(root=None):
    service = SyncService(default_root() if root is None else root)
    sid, manifest = service.cache.head()
    if sid is None:
        return {'snapshot': None, 'courses': [], 'exams': [], 'folders': [], 'artifacts': []}
    catalogue, exams, folders, artifacts, _ = service.catalogue(manifest)
    result = project(catalogue, exams, folders, artifacts)
    return {'snapshot': sid, **result}
