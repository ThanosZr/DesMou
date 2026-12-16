"""OPT-083, OPT-084 and OPT-086. Synthetic private study pages and a verified local round trip."""
import json
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter
import tracemalloc
from unittest.mock import patch

from desmou.api.workflow import WorkflowAPI
from desmou.library import Library
from desmou.workflow import study
from tools.library_recovery import backup, restore


def materialized(library):
    rows, more = library.page('study', None, 16)
    items = [{'id': row.entity_id, 'revision': row.revision, 'updated': row.created_at,
              **{name: row.value[name] for name in ('repo', 'path', 'title', 'sha')}}
             for _, row in rows if 'attempt' in row.value]
    return {'items': items, 'next': rows[-1][0] if more else None}


def streamed_drafts(library):
    """0.62 used Library.page with one decoded body per projection."""
    def metadata(row):
        if 'attempt' in row.value:
            return dict(id=row.entity_id, revision=row.revision, updated=row.created_at,
                        **{k: row.value[k] for k in ('repo', 'path', 'title', 'sha')})
    rows, more = library.page('study', None, 16, project=metadata)
    return dict(items=[x for _, x in rows if x], next=rows[-1][0] if more else None)


def measure(fn, library):
    for _ in range(5):
        fn(library)
    samples = []
    for _ in range(30):
        start = perf_counter()
        fn(library)
        samples.append((perf_counter() - start) * 1000)
    tracemalloc.start()
    try:
        fn(library)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    print(fn.__name__, 'median/p95 ms', round(median(samples), 2), round(sorted(samples)[28], 2),
          'peak traced bytes', peak)


def full_history(library):
    rows = [row for row in library.list('study') if row.value['repo'].lower() == 'org/sandbox'
            and row.value['path'] == 'course/test.md']
    recent = sorted(rows, key=lambda row: row.value['seen'], reverse=True)
    return {'versions': [dict(id=r.entity_id, sha=r.value['sha'], seen=r.value['seen'],
                              notes=len(r.value['notes'])) for r in recent[:24]], 'more': len(rows) > 24}


def bounded_history(library):
    return study.history(library, dict(repo='Org/Sandbox', path='course/test.md'))


def run():
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / 'fixture'
        library = Library(root)
        for i in range(32):
            row = study.snapshot(library, 'Org/Sandbox', 'course/test.md', f'{i:040x}', 'Example', '\n'*32, i)
            value = row['value']
            value['attempt'] = 'a'*12000
            value['notes'] = [dict(line=j+1, updated=1, text='s'*4000) for j in range(32)]
            library.save('study', row['id'], value, row['revision'])
        assert study.drafts(library) == streamed_drafts(library) == materialized(library)
        assert full_history(library) == bounded_history(library)
        for fn in (materialized, streamed_drafts, study.drafts, full_history, bounded_history):
            measure(fn, library)
        # Compare what the old history UI transferred with the metadata-only route.
        def old_read(db):
            current = db.get('study', row['id'])
            return dict(id=current.entity_id, revision=current.revision, value=current.value,
                        **study.history(db, current.value))

        # OPT-089: same metadata page, including lookup of the anchor.
        def decoded_read(db):
            return study.history(db, db.get('study', row['id']).value, details=True)

        def metadata_read(db):
            return study.history(db, row['id'], details=True)

        page = metadata_read(library)
        with patch('desmou.library._has_json', return_value=False):
            assert decoded_read(library) == page == metadata_read(library)
            print('decoded_read JSON bytes', len(json.dumps(page, separators=(',', ':')).encode()))
            measure(lambda db: json.dumps(decoded_read(db), separators=(',', ':')), library)
        assert [v['id'] for v in page['versions']] == [v['id'] for v in old_read(library)['versions']]
        assert len(study.history(library, value, before=page['next'], details=True)['versions']) == 8
        # OPT-087. Compare one conflict read with the former full record and history.
        api = WorkflowAPI(root)

        def one_note(db):
            return api.study_read(dict(id=row['id'], field=1))

        def one_attempt(db):
            return api.study_read(dict(id=row['id'], field='attempt'))

        reference = old_read(library)
        assert one_note(library) == dict(revision=reference['revision'], text=value['notes'][0]['text'])
        assert one_attempt(library) == dict(revision=reference['revision'], text=value['attempt'])
        for fn in (old_read, metadata_read, one_note, one_attempt):
            print(fn.__name__, 'JSON bytes', len(json.dumps(fn(library), separators=(',', ':')).encode()))
            measure(lambda db: json.dumps(fn(db), separators=(',', ':')), library)
        start = perf_counter()
        snapshot, sha = backup(root)
        copied = perf_counter()
        recovered = restore(snapshot, sha, Path(tmp) / 'recovered')
        end = perf_counter()
        assert study.drafts(recovered) == materialized(library)
        assert recovered.list('study') == library.list('study')
        print('snapshot bytes', snapshot.stat().st_size, 'backup/restore ms',
              round(1000*(copied-start), 1), round(1000*(end-copied), 1))


if __name__ == '__main__':
    run()
