"""Private planner projections. Consume validated catalogue data; never fetch or publish."""
from collections import defaultdict
from dataclasses import asdict
from datetime import date

KINDS = ('course', 'exam', 'plan', 'task', 'note', 'progress', 'collection', 'tag', 'favorite')


def course_value(catalogue, course_id, selected=True):
    rows = catalogue.courses.get(course_id)
    if not rows or type(selected) is not bool:
        raise ValueError('invalid course selection')
    ordered = sorted(rows, key=lambda r: ({'guide': 0, 'flow': 1, 'atlas': 2, 'mplas': 3}.get(r.source.kind, 4), r.title, r.source))
    sources = [asdict(source) for source in sorted({r.source for r in rows})]
    # The private record contract has a bounded source list. Refuse rather than silently truncate.
    if len(sources) > 100:
        raise ValueError('course evidence exceeds private record limit')
    return {'title': ordered[0].title, 'selected': selected,
            'identity_status': 'unresolved' if course_id.startswith('unresolved:') else 'canonical_reference',
            'sources': sources}


def exam_value(catalogue, exams, observation_id, previous=None, selected=True):
    rows = [row for row in exams if row.observation_id == observation_id]
    if len(rows) != 1 or type(selected) is not bool:
        raise ValueError('unknown or ambiguous examination observation')
    row = rows[0]
    cid = catalogue.resolve('atlas', row.course_key)
    eid = row.identity(catalogue)
    if cid is None or eid is None:
        raise ValueError('unresolved examination identity')
    if previous is not None and (previous['observation_id'], previous['exam_id'], previous['course_id']) != (observation_id, eid, cid):
        raise ValueError('examination identity changed; explicit reselection required')
    return {'course_id': cid, 'exam_id': eid, 'observation_id': observation_id,
            'date': row.date, 'time': row.time, 'timezone': row.timezone,
            'sources': [asdict(row.source)], 'selected': selected,
            'override_date': previous['override_date'] if previous else None,
            'override_time': previous['override_time'] if previous else None}


def schedule(records, observations=()):
    """Do not overwrite private records when public evidence changes or disappears."""
    current = defaultdict(set)
    for row in observations:
        if row.get('exam_id') is not None:
            current[row['exam_id']].add(row['observation_id'])
    result = []
    by_day = defaultdict(list)
    for record in records:
        value = record.value
        if not value or not value['selected']:
            continue
        day = value['override_date'] or value['date']
        time = value['override_time'] or value['time']
        observed = current.get(value['exam_id'], set())
        item = {'id': record.entity_id, 'course_id': value['course_id'],
                'exam_id': value['exam_id'], 'date': day, 'time': time,
                'timezone': value['timezone'], 'sources': value['sources'],
                'overridden': value['override_date'] is not None or value['override_time'] is not None,
                'source_status': ('current' if value['observation_id'] in observed else
                                  'changed' if observed else 'not_in_current_snapshot'),
                'same_day': False, 'consecutive_day': False}
        result.append(item)
        if day is not None:
            by_day[date.fromisoformat(day).toordinal()].append(item)
    for ordinal, items in by_day.items():
        distinct = {item['exam_id'] for item in items}
        for item in items:
            item['same_day'] = len(distinct) > 1
            item['consecutive_day'] = any(other['exam_id'] != item['exam_id']
                                          for neighbor in (ordinal - 1, ordinal + 1)
                                          for other in by_day.get(neighbor, ()))
    return sorted(result, key=lambda row: (row['date'] is None, row['date'] or '', row['time'] is None, row['time'] or '', row['id']))


def recommendations(courses, artifacts, limit=20):
    """Cold-start suggestions only: actual artifacts of selected courses, no inferred ratings."""
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError('invalid recommendation limit')
    selected = {r.entity_id for r in courses if r.value and r.value['selected']}
    result = []
    for item in artifacts:
        if item['course_id'] in selected:
            result.append({'course_id': item['course_id'], 'path': item['path'],
                           'blob': item['blob'], 'year': item['year'], 'period': item['period'],
                           'source': item['source'], 'reason': 'selected_course', 'rating': None})
    return sorted(result, key=lambda row: (-(row['year'] or 0), row['course_id'], row['path'], row['blob']))[:limit]


class Planner:
    """Use the existing revisioned SQLite Library, not a parallel database."""
    def __init__(self, library):
        self.library = library

    def select_course(self, catalogue, course_id, selected, expected):
        value = course_value(catalogue, course_id, selected)
        return self.library.save('course', course_id, value, expected)

    def select_exam(self, catalogue, exams, observation_id, selected, expected):
        old = self.library.get('exam', observation_id)
        value = exam_value(catalogue, exams, observation_id, old.value if old else None, selected)
        return self.library.save('exam', observation_id, value, expected)

    def unselect(self, kind, entity_id, expected):
        """Allow removing stale selections without a current public snapshot."""
        if kind not in ('course', 'exam'):
            raise ValueError('invalid selection kind')
        old = self.library.get(kind, entity_id)
        if old is None or old.value is None:
            raise ValueError('selection missing')
        return self.library.save(kind, entity_id, {**old.value, 'selected': False}, expected)

    def save(self, kind, entity_id, value, expected):
        # Public identity selections must go through the evidence-aware methods above.
        if kind == 'exam':
            old = self.library.get(kind, entity_id)
            if old is None or old.value is None or not isinstance(value, dict):
                raise ValueError('select examination first')
            if set(value) != {'override_date', 'override_time'}:
                raise ValueError('only personal examination overrides are editable')
            value = {**old.value, **value}
        elif kind not in KINDS or kind == 'course':
            raise ValueError('unsupported planner edit')
        return self.library.save(kind, entity_id, value, expected)
