"""Portable JSON v1 validation; no persistence, network or rendering."""
import json
import re
from datetime import date, datetime

MAX_BYTES = 5 * 1024 * 1024
MAX_DEPTH = 32
MAX_ENTITIES = 10_000
COLLECTIONS = {'courses', 'exams', 'tasks', 'notes', 'progress'}
FIELDS = {
    'courses': {'id', 'title', 'semester', 'sources'},
    'exams': {'id', 'exam_id', 'course_id', 'year', 'period', 'date', 'time', 'timezone', 'sources'},
    'tasks': {'id', 'course_id', 'title', 'date', 'priority', 'done'},
    'notes': {'id', 'course_id', 'text'},
    'progress': {'id', 'course_id', 'percent'},
}
BAD_KEYS = {'__proto__', 'prototype', 'constructor'}
ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,127}\Z')
UUID = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}\Z')
DATE = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}\Z')
TIME = re.compile(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]\Z')
STAMP = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9](?:Z|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])\Z')


def require(condition):
    if not condition:
        raise ValueError('invalid portable v1 data')


def match(pattern, value):
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def object_fields(value, fields):
    require(type(value) is dict and set(value) == set(fields))


def integer(value, low, high):
    return type(value) is int and low <= value <= high


def string(value):
    return isinstance(value, str) and bool(value.strip(' \t\r\n'))


def day(value):
    if value is not None:
        require(match(DATE, value))
        date.fromisoformat(value)


def pairs(items):
    out = {}
    for k, v in items:
        require(k not in out and k not in BAD_KEYS)
        out[k] = v
    return out


def reject(_):
    raise ValueError('unsupported JSON number')


def walk(value, depth=0):
    require(depth <= MAX_DEPTH)
    if isinstance(value, dict):
        for k, v in value.items():
            require(k not in BAD_KEYS)
            walk(k, depth + 1)
            walk(v, depth + 1)
    elif isinstance(value, list):
        for v in value:
            walk(v, depth + 1)
    elif isinstance(value, str):
        value.encode('utf-8', 'strict')
    elif type(value) is int:
        require(abs(value) <= 2**53 - 1)
    else:
        require(value is None or type(value) is bool)


def sources(value):
    require(type(value) is list and bool(value))
    for ref in value:
        object_fields(ref, {'kind', 'url', 'revision', 'locator', 'year'})
        require(ref['kind'] in ('guide', 'flow', 'atlas', 'mplas', 'synthetic') and string(ref['url']) and ref['url'].startswith('https://') and all(string(ref[k]) for k in ('revision', 'locator')) and isinstance(ref['year'], str))


def validate(bundle):
    walk(bundle)
    object_fields(bundle, {'schema_version', 'bundle_type', 'bundle_id', 'revision', 'parent_revision', 'exported_at', 'scope', 'payload'})
    require(type(bundle['schema_version']) is int and bundle['schema_version'] == 1 and bundle['bundle_type'] in ('study_plan', 'exam_schedule'))
    require(all(match(UUID, bundle[k]) for k in ('bundle_id', 'revision')))
    parent = bundle['parent_revision']
    require(parent is None or (match(UUID, parent) and parent != bundle['revision']))
    stamp = bundle['exported_at']
    require(match(STAMP, stamp))
    datetime.fromisoformat(stamp.replace('Z', '+00:00'))
    scope = bundle['scope']
    object_fields(scope, {'included', 'omitted', 'course_ids', 'date_from', 'date_to'})
    for k in ('included', 'omitted'):
        require(type(scope[k]) is list and all(isinstance(v, str) and v in COLLECTIONS for v in scope[k]) and len(set(scope[k])) == len(scope[k]))
    included, omitted = set(scope['included']), set(scope['omitted'])
    require(bool(included) and not included & omitted and included | omitted == COLLECTIONS)
    require(bundle['bundle_type'] != 'exam_schedule' or included <= {'courses', 'exams'})
    filters = scope['course_ids']
    require(filters is None or (type(filters) is list and all(match(ID, x) for x in filters) and len(set(filters)) == len(filters)))
    filters = None if filters is None else set(filters)
    start, end = scope['date_from'], scope['date_to']
    day(start); day(end)
    require(start is None or end is None or start <= end)
    payload = bundle['payload']
    object_fields(payload, included)
    require(all(type(v) is list for v in payload.values()) and sum(map(len, payload.values())) <= MAX_ENTITIES)
    ids = set()
    course_ids = set()
    refs = set()
    for kind, records in payload.items():
        for row in records:
            object_fields(row, FIELDS[kind])
            ident = row['id']
            require(match(ID, ident) and ident not in ids)
            ids.add(ident)
            cid = ident if kind == 'courses' else row['course_id']
            require(match(ID, cid) and (filters is None or cid in filters))
            (course_ids if kind == 'courses' else refs).add(cid)
            if kind == 'courses':
                require(string(row['title']) and (row['semester'] is None or integer(row['semester'], 1, 10)))
                sources(row['sources'])
            elif kind == 'exams':
                require(match(ID, row['exam_id']) and integer(row['year'], 1900, 2200) and string(row['period']) and row['timezone'] == 'Europe/Athens' and (row['time'] is None or match(TIME, row['time'])))
                day(row['date']); sources(row['sources'])
            elif kind == 'tasks':
                require(string(row['title']) and integer(row['priority'], 0, 3) and type(row['done']) is bool)
                day(row['date'])
            elif kind == 'notes':
                require(isinstance(row['text'], str))
            else:
                require(integer(row['percent'], 0, 100))
            if 'date' in row and row['date'] is not None:
                require((start is None or start <= row['date']) and (end is None or row['date'] <= end))
    require('courses' not in included or refs <= course_ids)
    return bundle


def loads(data):
    require(type(data) is bytes and len(data) <= MAX_BYTES)
    try:
        return validate(json.loads(data.decode('utf-8'), object_pairs_hook=pairs, parse_float=reject, parse_constant=reject))
    except (UnicodeError, RecursionError, TypeError, OverflowError) as exc:
        raise ValueError('invalid portable v1 data') from exc


def dumps(bundle):
    validate(bundle)
    data = json.dumps(bundle, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False).encode('utf-8')
    require(len(data) <= MAX_BYTES)
    return data
