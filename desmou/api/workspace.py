"""Read-only workspace projection of the validated T005 public snapshot."""
from dataclasses import asdict
from desmou.library import default_root
from desmou.catalogue.model import stable_id
from desmou.sync import SyncService


# T007 slice 4 (D120, D121): the course map of the left panel (rows × semesters, like the Exam
# Atlas and the Flow Map). Rows: Κ core, the ten flows, the groups Φ Μ Ρ, Α humanities,
# Γ foreign languages, ? anything else.
FLOW_LETTERS = ('Υ', 'Λ', 'Η', 'Δ', 'Τ', 'Σ', 'Ζ', 'Ε', 'Ο', 'Ι')
MAP_ROWS = ('Κ',) + FLOW_LETTERS + ('Φ', 'Μ', 'Ρ', 'Α', 'Γ', '?')
ATLAS_CATEGORIES = {'Κορμός': 'Κ', 'Ανθρωπιστικό': 'Α', 'Λοιπό': '?'}


def course_map_facts(rows):
    """The Exam Atlas facts of a course and its map row, with where the row came from.

    The Flow Map category is authoritative where it exists (semesters 6–9); then a single
    Exam Atlas flow letter (titles the reconciliation could not tie to a guide code), then a
    single Exam Atlas category, then the guide category of the core courses (semesters 1–5).
    Nothing is guessed from a title: a course with no such fact goes to the row ?.
    """
    flows = {r.category for r in rows if r.source.kind == 'flow' and getattr(r, 'category', None)}
    atlas_cats = sorted({r.category for r in rows if r.source.kind == 'atlas' and getattr(r, 'category', None)})
    atlas_flows = sorted({r.flow for r in rows if r.source.kind == 'atlas' and getattr(r, 'flow', None) in MAP_ROWS})
    guide = {r.category for r in rows if r.source.kind == 'guide' and getattr(r, 'category', None)}
    known = [f for f in MAP_ROWS if f in flows and f not in ('Γ', '?')]
    if known:
        row, source = known[0], 'flow'
    elif len(atlas_flows) == 1:
        row, source = atlas_flows[0], 'atlas'
    elif len(atlas_cats) == 1 and atlas_cats[0] in ATLAS_CATEGORIES:
        row, source = ATLAS_CATEGORIES[atlas_cats[0]], 'atlas'
    elif guide & {'required', 'choice'}:
        row, source = 'Κ', 'guide'
    elif 'language' in guide:
        row, source = 'Γ', 'guide'
    else:
        row, source = '?', None
    return {'atlas_category': atlas_cats, 'atlas_flows': atlas_flows, 'map_row': row, 'map_source': source}


def project(catalogue, exams, folders, artifacts):
    courses = []
    for cid, rows in sorted(catalogue.courses.items()):
        preferred = sorted(rows, key=lambda r: ({'guide': 0, 'flow': 1, 'atlas': 2, 'mplas': 3}.get(r.source.kind, 4), r.title, r.source))
        semesters = sorted({r.semester for r in rows if r.semester is not None})
        # T007 slice 2 (D108): the facts the Navigator lists courses by: Flow Map categories
        # (the flows Υ Λ Η Δ Τ Σ Ζ Ε Ο Ι and the groups Φ Μ Ρ Α Κ), the guide category
        # (required / choice / language) and whether an authoritative source says it is taught.
        fact = lambda r, name: getattr(r, name, None)
        taught = [fact(r, 'taught') for r in rows if r.source.kind in ('guide', 'flow') and fact(r, 'taught') is not None]
        guide = {fact(r, 'category') for r in rows if r.source.kind == 'guide' and fact(r, 'category')}
        courses.append({'id': cid, 'title': preferred[0].title,
                        'titles': sorted({r.title for r in rows}), 'semesters': semesters,
                        'unresolved': cid.startswith('unresolved:'),
                        'flows': sorted({fact(r, 'category') for r in rows if r.source.kind == 'flow' and fact(r, 'category')}),
                        'category': next((c for c in ('required', 'choice', 'language') if c in guide), None),
                        'taught': False if False in taught else True if taught else None,
                        'codes': sorted({fact(r, 'code') for r in rows if fact(r, 'code')}),
                        **course_map_facts(rows)})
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
        return {'snapshot': None, 'courses': [], 'exams': [], 'folders': [], 'artifacts': [], 'flows': {}}
    catalogue, exams, folders, artifacts, _ = service.catalogue(manifest)
    result = project(catalogue, exams, folders, artifacts)
    return {'snapshot': sid, **result, 'flows': flow_names(service, manifest)}


def flow_names(service, manifest):
    """{letter: name} of the Flow Map categories of this snapshot ({} if unreadable)."""
    from desmou.catalogue.adapters import flow_categories
    from desmou.sync import SOURCES
    try:
        entry = next(e for e in manifest['flow']['entries'] if e['path'] == SOURCES['flow'][1] and e['type'] == 'blob')
        data = service.cache.get(entry['sha'])
        return flow_categories(data.decode('utf-8')) if data is not None and len(data) == entry['size'] else {}
    except (KeyError, StopIteration, ValueError, UnicodeDecodeError):
        return {}
