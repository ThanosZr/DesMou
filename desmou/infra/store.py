"""The infrastructure's data folder: grade statistics as validated course files and their index (G2).

    DIR/grades/courses/<n>.json   one ``desmou-gradestats-v1`` file per course (no small-group distribution)
    DIR/grades/index.json         ``desmou-gradestats-index-v1``: every course file's exams, size and SHA-256
    DIR/infra.json                optional: {"name": "...", "version": "..."} for the well-known file

``collect`` reads aggregate files from an incoming folder: a course file of the format (JSON) or a
CSV with the header ``course,year,period,month,grade,count,source_kind,source_url,source_date,licence``
(one row per grade value of an exam). Each exam replaces the one with the same year, period, month
and kind of source; nothing is written unless every incoming file is valid.
"""
import csv
import hashlib
import io
import json
import os
import time
from pathlib import Path

from desmou.core import gradestats, infra
from desmou.portable import pairs

CSV_HEADER = ['course', 'year', 'period', 'month', 'grade', 'count', 'source_kind', 'source_url', 'source_date', 'licence']
MAX_INCOMING = 4 * 1024 * 1024


def _atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.tmp')
    tmp.write_bytes(data)
    os.replace(tmp, path)


def dump(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')) + '\n').encode('utf-8')


def _grade(text):
    v = float(text)
    return int(v) if v.is_integer() else v


def parse_csv(text):
    """Course files from a CSV of grade counts (one row per grade value of an exam)."""
    rows = list(csv.reader(io.StringIO(text)))
    if not rows or [c.strip() for c in rows[0]] != CSV_HEADER:
        raise ValueError('the CSV header must be: ' + ','.join(CSV_HEADER))
    exams = {}
    for row in rows[1:]:
        if not any(c.strip() for c in row):
            continue
        if len(row) != len(CSV_HEADER):
            raise ValueError('a CSV row has the wrong number of fields')
        r = dict(zip(CSV_HEADER, (c.strip() for c in row)))
        key = (r['course'], int(r['year']), r['period'], int(r['month']) if r['month'] else None,
               r['source_kind'], r['source_url'], r['source_date'], r['licence'])
        exams.setdefault(key, []).append([_grade(r['grade']), int(r['count'])])
    courses = {}
    for (course, year, period, month, kind, url, date, licence), hist in exams.items():
        source = {'kind': kind}
        if url: source['url'] = url
        if date: source['date'] = date
        if licence: source['licence'] = licence
        e = {'year': year, 'period': period, 'scale': {'max': 10, 'pass': 5, 'step': 0.5}, 'histogram': sorted(hist), 'source': source}
        if month is not None:
            e['month'] = month
        courses.setdefault(course, {'format': gradestats.FORMAT, 'course': course, 'exams': []})['exams'].append(e)
    return [gradestats.validate(c) for c in courses.values()]


def read_incoming(folder):
    """Every course file in the incoming folder, validated; any invalid file stops the whole run."""
    out = []
    for path in sorted(Path(folder).iterdir()):
        if path.name.startswith('.') or not path.is_file():
            continue
        if path.stat().st_size > MAX_INCOMING:
            raise ValueError(path.name + ': too large')
        text = path.read_text('utf-8-sig')
        try:
            if path.suffix == '.json':
                out.append(gradestats.validate(json.loads(text, object_pairs_hook=pairs)))
            elif path.suffix == '.csv':
                out.extend(parse_csv(text))
            else:
                raise ValueError('only .json and .csv files are read')
        except (ValueError, KeyError) as e:
            raise ValueError(f'{path.name}: {e}') from None
    return out


def _key(e):
    return (e['year'], e['period'], e.get('month'), e['source']['kind'])


def merge(old, new):
    """The exams of ``old`` with ``new``'s replacing those with the same key; small groups reduced."""
    by = {_key(e): e for e in (old or {}).get('exams', [])}
    for e in new['exams']:
        by[_key(e)] = gradestats.publishable(e)
    out = {'format': gradestats.FORMAT, 'course': new['course'], 'exams': sorted(by.values(), key=lambda e: (-e['year'], -(e.get('month') or 0), e['period'], e['source']['kind']))}
    title = new.get('title') or (old or {}).get('title')
    if title:
        out['title'] = title
    return gradestats.validate(out)


def course_path(data, number):
    return Path(data) / 'grades' / 'courses' / (number + '.json')


def _course(path, raw):
    if len(raw) > infra.MAX_COURSE:
        raise ValueError('course too large')
    value = gradestats.validate(json.loads(raw, object_pairs_hook=pairs))
    if path.name != value['course'] + '.json':
        raise ValueError('course filename mismatch')
    if any(gradestats.publishable(e) != e for e in value['exams']):
        raise ValueError('small group distribution')
    return value


def _scan(data):
    folder = Path(data) / 'grades' / 'courses'
    courses, files = {}, {}
    for path in sorted(folder.glob('*.json')):
        raw = path.read_bytes()
        value = _course(path, raw)
        files[path.name] = raw
        courses[value['course']] = {'exams': len(value['exams']), 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
    return courses, files


def snapshot(data):
    """Serve exactly the checked bytes until the next controlled restart."""
    raw = (Path(data) / 'grades' / 'index.json').read_bytes()
    index = json.loads(raw, object_pairs_hook=pairs)
    courses, files = _scan(data)
    if type(index) is not dict or set(index) != {'format', 'courses', 'generated'} or index['format'] != gradestats.INDEX_FORMAT:
        raise ValueError('invalid grades index')
    if type(index['generated']) is not str or dump(index['courses']) != dump(courses):
        raise ValueError('stale grades index')
    time.strptime(index['generated'], '%Y-%m-%dT%H:%M:%SZ')
    files['index.json'] = raw
    return files


def write_index(data):
    courses, _ = _scan(data)
    index = {'format': gradestats.INDEX_FORMAT, 'generated': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'courses': courses}
    _atomic(Path(data) / 'grades' / 'index.json', dump(index))
    return index


def collect(data, incoming):
    """Validate everything incoming, then merge and write it; returns what changed."""
    _scan(data)
    files = read_incoming(incoming)
    merged = {}
    for value in files:
        number = value['course']
        old = merged.get(number)
        if old is None:
            p = course_path(data, number)
            old = _course(p, p.read_bytes()) if p.exists() else None
        merged[number] = merge(old, value)
    for number, value in merged.items():
        _course(course_path(data, number), dump(value))
    for number, value in merged.items():
        _atomic(course_path(data, number), dump(value))
    index = write_index(data)
    return {'courses': sorted(merged), 'total': len(index['courses'])}


def check(data):
    """Validate a data folder as served (each course file and the index)."""
    return write_index(data) if (Path(data) / 'grades').exists() else {'courses': {}}
