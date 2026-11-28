"""Parse source data without executing upstream JavaScript or downloading artifacts."""
import csv
from dataclasses import dataclass, replace
from datetime import datetime
import io
import re
from .model import Course, Source, exam_id, mixed_script, stable_id

PERIODS = {'winter', 'winter-degree', 'spring', 'spring-degree', 'resit'}
MPLAS_PERIODS = {'KΑΝ': 'regular-unspecified', 'ΚΑΝ': 'regular-unspecified', 'ΕΠΑΝ': 'resit'}


def _csv(text, required):
    reader = csv.DictReader(io.StringIO(text.removeprefix('\ufeff'), newline=''), strict=True)
    fields = reader.fieldnames or []
    if len(fields) != len(set(fields)) or not set(required) <= set(fields):
        raise ValueError('invalid CSV columns')
    for line, row in enumerate(reader, 2):
        if None in row or None in row.values():
            raise ValueError('invalid CSV row')
        yield line, row


def flow_map(text, source):
    raw = re.findall(r'\bconst RAW = `([^`]+)`;', text)
    if len(raw) != 1:
        raise ValueError('unsupported Flow Map format')
    category = None
    result = []
    for line, row in enumerate(raw[0].splitlines(), 1):
        if not row.strip():
            continue
        fields = row.split('|')
        if row.startswith('#') and len(fields) == 2:
            category = fields[0][1:]
        else:
            if not category or len(fields) not in (2, 3) or (len(fields) == 3 and fields[2] != '‡'):
                raise ValueError('invalid Flow Map row')
            code, title = fields[:2]
            result.append(Course(replace(source, locator=f'{source.locator}:RAW:{line}'), code, title, int(code.split('.')[-1]), code, category, len(fields) == 2))
    return result


def flow_categories(text):
    """{letter: name} of the Flow Map categories (`#Λ|Λογισμικό Η/Υ`): the ten flows (ροές)
    and the other groups of the study guide (T007 slice 2, D108). Names are shown as text."""
    raw = re.findall(r'\bconst RAW = `([^`]+)`;', text)
    if len(raw) != 1:
        raise ValueError('unsupported Flow Map format')
    out = {}
    for row in raw[0].splitlines():
        fields = row.strip().split('|')
        if row.startswith('#') and len(fields) == 2 and 1 <= len(fields[0]) <= 5 and 0 < len(fields[1]) <= 120:
            out[fields[0][1:]] = ' '.join(fields[1].split())
    return out


def official_guide(text, source):
    """Reviewed transcription of guide table rows, not a speculative PDF extractor."""
    result = []
    for _, row in _csv(text, ('code', 'title', 'semester', 'category', 'taught', 'page')):
        if row['taught'] not in ('yes', 'no', 'unknown') or not row['page'].isdigit() or int(row['page']) < 1:
            raise ValueError('invalid guide row')
        result.append(Course(replace(source, locator=f'{source.locator}:page:{row["page"]}'), row['code'], row['title'], int(row['semester']), row['code'], row['category'], {'yes': True, 'no': False, 'unknown': None}[row['taught']]))
    return result


@dataclass(frozen=True)
class MaterialFolder:
    path: str
    course_key: str
    year: int | None
    period: str
    raw_period: str
    source: Source


@dataclass(frozen=True)
class Artifact:
    path: str
    course_key: str
    year: int | None
    period: str
    raw_period: str
    blob: str
    source: Source


def mplas(tree, source):
    if tree.get('truncated') is not False:
        raise ValueError('incomplete tree; expand subtrees before parsing')
    courses, folders, artifacts, warnings = [], [], [], []
    seen = set()
    for entry in sorted(tree['tree'], key=lambda e: e['path']):
        path = entry['path']
        parts = path.split('/')
        if path in seen or any(p in ('', '.', '..') or '\\' in p or '\0' in p for p in parts):
            raise ValueError('invalid/duplicate tree path')
        seen.add(path)
        match = re.fullmatch(r'([1-9]|10)[oο]_Εξάμηνο', parts[0], re.IGNORECASE)
        if not match or len(parts) < 2:
            if path != 'README.md' and not path.endswith('/.gitkeep') and not match:
                warnings.append(('unknown-semester-path', path))
            continue
        key = '/'.join(parts[:2])
        ref = replace(source, locator=path)
        if entry['type'] == 'tree' and len(parts) == 2:
            courses.append(Course(ref, key, parts[1].replace('_', ' '), int(match[1])))
            if mixed_script(parts[1]) or mixed_script(parts[0]):
                warnings.append(('mixed-script', path))
        if len(parts) >= 4:
            period = MPLAS_PERIODS.get(parts[3], 'unknown')
            year = int(parts[2]) if re.fullmatch(r'[0-9]{4}', parts[2]) else None
            if period == 'unknown' or year is None:
                warnings.append(('unknown-year-or-period', path))
            if entry['type'] == 'tree' and len(parts) == 4:
                folders.append(MaterialFolder(path, key, year, period, parts[3], ref))
            if entry['type'] == 'blob' and parts[-1] != '.gitkeep':
                if not re.fullmatch(r'[0-9a-f]{40}', entry['sha']):
                    raise ValueError('invalid blob SHA')
                artifacts.append(Artifact(path, key, year, period, parts[3], entry['sha'], ref))
    return courses, folders, artifacts, warnings


@dataclass(frozen=True)
class Exam:
    course_key: str
    title: str
    year: int
    period: str
    raw_period: str
    date: str | None
    time: str | None
    note: str
    source: Source
    published_source: str
    source_page: str
    source_cell: str
    raw_date: str
    raw_time: str
    date_status: str
    timezone: str = "Europe/Athens"

    def identity(self, catalogue):
        cid = catalogue.resolve('atlas', self.course_key)
        return exam_id(cid, self.year, self.period if self.period != 'unknown' else self.raw_period) if cid else None

    @property
    def observation_id(self):
        return stable_id('exam-observation', self.source.url, self.source.revision, self.source.locator)


def exam_atlas(text, source):
    courses, exams = set(), []
    required = ('period_id', 'source_year', 'date', 'time', 'course', 'source_title', 'semester', 'category', 'flow', 'note', 'source_id', 'source_page', 'source_cell_id', 'source_date', 'source_time', 'date_status')
    for line, row in _csv(text, required):
        year = int(row['source_year'])
        if not 1900 <= year <= 2200 or not row['period_id']:
            raise ValueError('invalid exam year/period')
        raw_date, raw_time = row['date'], row['time']
        date = datetime.strptime(raw_date, '%d/%m/%Y').date().isoformat() if raw_date else None
        time = datetime.strptime(raw_time, '%H:%M').strftime('%H:%M') if raw_time else None
        key = row['course']
        semester = int(row['semester']) if row['semester'].isdigit() else None
        ref = replace(source, locator=f'{source.locator}:row:{line}')
        courses.add(Course(ref, key, key, semester, category=row['category'] or None, flow=row['flow'] or None))
        exams.append(Exam(key, row['source_title'], year, row['period_id'] if row['period_id'] in PERIODS else 'unknown', row['period_id'], date, time, row['note'], ref, row['source_id'], row['source_page'], row['source_cell_id'], row['source_date'], row['source_time'], row['date_status']))
    return sorted(courses, key=lambda c: c.source), exams
