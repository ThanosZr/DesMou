"""Grade statistics per course and exam (track G, USER D320–D322, D323); pure, no I/O.

The data format ``desmou-gradestats-v1`` is the one DesMou's infrastructure publishes (G2) and the
person's DesMou reads (G0, G3). It holds aggregates only, never a person's grade:

    {"format": "desmou-gradestats-v1",
     "course": "3173",                      # the study guide's course number (catalogue id ntua-ece:course:3173)
     "title": "Σήματα και Συστήματα",        # informative
     "exams": [{"year": 2025, "period": "regular", "month": 2,
                "scale": {"max": 10, "pass": 5, "step": 0.5},
                "histogram": [[grade, count], ...],      # exact: each grade a value of the scale
                # or "bins": [[from, to, count], ...]   # ranges [from, to) (the last one closed): estimated
                "participants": 123,                     # optional; when given it must equal the counts' sum
                "summary": {"mean": 5.8, "median": 6, "sd": 2.1},   # optional, the source's own exact figures
                "source": {"kind": "official", "url": "https://…", "date": "2025-03-10", "licence": "CC-BY-4.0"}}]}

An exam with fewer than ``MIN_GROUP`` participants is published without its distribution
(``{"suppressed": true, "participants": n}``) and is never drawn: a small group reveals people.
"""
import math
import re

from desmou import legacy

FORMAT = 'desmou-gradestats-v1'
INDEX_FORMAT = 'desmou-gradestats-index-v1'
FORMATS = (FORMAT, legacy.PREV_GRADESTATS_FORMAT)  # a file written before D380 reads the same
PERIODS = ('regular', 'resit', 'degree')  # κανονική, επαναληπτική, επί πτυχίω
SOURCES = ('official', 'teacher', 'contribution')
MIN_GROUP = 10
MAX_EXAMS = 200
MAX_POINTS = 201
MAX_COUNT = 100000
COURSE = re.compile(r'[0-9]{3,5}')
DATE = re.compile(r'(19|20)[0-9]{2}-(0[1-9]|1[0-2])-(0[1-9]|[12][0-9]|3[01])')
URL = re.compile(r'https://(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}(?::[0-9]{1,5})?(?:/[^\s"<>\\]{0,400})?')
LICENCE = re.compile(r'[A-Za-z0-9.+-]{1,64}')


def require(condition, why='invalid grade statistics'):
    if not condition:
        raise ValueError(why)


def number(v, low, high):
    """A finite JSON number (int or float, never a bool) within [low, high]."""
    return type(v) in (int, float) and math.isfinite(v) and low <= v <= high


def course_number(course_id):
    """The guide's number of a catalogue id ``ntua-ece:course:<n>``, or None."""
    if type(course_id) is str and course_id.startswith('ntua-ece:course:') and COURSE.fullmatch(course_id[16:]):
        return course_id[16:]
    return None


def on_step(v, step):
    q = v / step
    return abs(q - round(q)) < 1e-9


def validate_exam(e):
    require(type(e) is dict)
    allowed = {'year', 'period', 'month', 'scale', 'histogram', 'bins', 'participants', 'summary', 'source', 'suppressed'}
    require(set(e) <= allowed and {'year', 'period', 'source'} <= set(e))
    require(type(e['year']) is int and 1990 <= e['year'] <= 2100 and e['period'] in PERIODS)
    require('month' not in e or (type(e['month']) is int and 1 <= e['month'] <= 12))
    src = e['source']
    require(type(src) is dict and set(src) <= {'kind', 'url', 'date', 'licence'} and src.get('kind') in SOURCES)
    require('url' not in src or (type(src['url']) is str and URL.fullmatch(src['url']) is not None))
    require('date' not in src or (type(src['date']) is str and DATE.fullmatch(src['date']) is not None))
    require('licence' not in src or (type(src['licence']) is str and LICENCE.fullmatch(src['licence']) is not None))
    if e.get('suppressed') is True:
        # Published without its distribution: only how many took part (fewer than MIN_GROUP).
        require(set(e) <= {'year', 'period', 'month', 'source', 'suppressed', 'participants'})
        require('participants' not in e or (type(e['participants']) is int and 0 <= e['participants'] < MIN_GROUP))
        return e
    require('suppressed' not in e)
    scale = e.get('scale')
    require(type(scale) is dict and set(scale) == {'max', 'pass', 'step'})
    require(number(scale['max'], 1, 100) and number(scale['pass'], 0, scale['max']) and number(scale['step'], 0.01, scale['max']))
    require(('histogram' in e) != ('bins' in e), 'exactly one of histogram or bins')
    total = 0
    if 'histogram' in e:
        h = e['histogram']
        require(type(h) is list and 1 <= len(h) <= MAX_POINTS)
        seen = set()
        for point in h:
            require(type(point) is list and len(point) == 2)
            g, n = point
            require(number(g, 0, scale['max']) and on_step(g, scale['step']) and g not in seen)
            require(type(n) is int and 0 <= n <= MAX_COUNT)
            seen.add(g)
            total += n
    else:
        b = e['bins']
        require(type(b) is list and 1 <= len(b) <= MAX_POINTS)
        last = -1
        for item in b:
            require(type(item) is list and len(item) == 3)
            lo, hi, n = item
            require(number(lo, 0, scale['max']) and number(hi, 0, scale['max']) and lo < hi and lo >= last)
            require(type(n) is int and 0 <= n <= MAX_COUNT)
            last = hi
            total += n
    require(total <= MAX_COUNT * 10)
    if 'participants' in e:
        require(type(e['participants']) is int and e['participants'] == total, 'participants differ from the counts')
    if 'summary' in e:
        s = e['summary']
        require(type(s) is dict and set(s) <= {'mean', 'median', 'sd'} and s)
        require(all(number(v, 0, scale['max']) for v in s.values()))
    return e


def validate(value):
    """Return ``value`` if it is a valid course file of the format, else raise ValueError."""
    require(type(value) is dict and set(value) <= {'format', 'course', 'title', 'exams'} and {'format', 'course', 'exams'} <= set(value))
    require(value['format'] in FORMATS, 'unknown format')
    require(type(value['course']) is str and COURSE.fullmatch(value['course']) is not None)
    require('title' not in value or (type(value['title']) is str and 0 < len(value['title']) <= 200))
    exams = value['exams']
    require(type(exams) is list and len(exams) <= MAX_EXAMS)
    keys = set()
    for e in exams:
        validate_exam(e)
        key = (e['year'], e['period'], e.get('month'), e['source']['kind'])
        require(key not in keys, 'an exam twice')
        keys.add(key)
    return value


def _points(e):
    """The distribution as (value, count) pairs: grades, or the bins' midpoints."""
    if 'histogram' in e:
        return sorted((g, n) for g, n in e['histogram'])
    return [((lo + hi) / 2, n) for lo, hi, n in e['bins']]


def _median_exact(points, n):
    """The median of a discrete distribution: the middle value, or the mean of the two middle values."""
    def at(k):  # the k-th value (0-based) in sorted order
        seen = 0
        for g, c in points:
            seen += c
            if k < seen:
                return g
        return points[-1][0]
    return at(n // 2) if n % 2 else (at(n // 2 - 1) + at(n // 2)) / 2


def _median_grouped(bins, n):
    """The median of grouped data by linear interpolation inside the bin that holds it."""
    half, seen = n / 2, 0
    for lo, hi, c in bins:
        if c and seen + c >= half:
            return lo + (half - seen) / c * (hi - lo)
        seen += c
    return bins[-1][1]


def exam_stats(e):
    """The figures of one validated exam: participants, passes, pass rate, mean, median, σ (the
    population's: the exam's whole cohort), whether they are exact, and the distribution to draw."""
    base = {'year': e['year'], 'period': e['period'], 'month': e.get('month'), 'source': dict(e['source'])}
    if e.get('suppressed'):
        return {**base, 'suppressed': True, 'participants': None}
    scale, points = e['scale'], _points(e)
    n = sum(c for _, c in points)
    if n < MIN_GROUP:
        return {**base, 'suppressed': True, 'participants': None}
    if 'histogram' in e:
        passed = sum(c for g, c in points if g >= scale['pass'])
    else:  # a bin counts as passed when it starts at or above the pass line
        require(all(not (lo < scale['pass'] < hi) for lo, hi, _ in e['bins']), 'a bin straddles the pass line')
        passed = sum(c for lo, _, c in e['bins'] if lo >= scale['pass'])
    mean = sum(g * c for g, c in points) / n
    sd = math.sqrt(max(0.0, sum(c * (g - mean) ** 2 for g, c in points) / n))
    median = _median_exact(points, n) if 'histogram' in e else _median_grouped(e['bins'], n)
    exact = 'histogram' in e
    summary = e.get('summary') or {}
    figures = {'mean': summary.get('mean', mean), 'median': summary.get('median', median), 'sd': summary.get('sd', sd)}
    return {**base, 'suppressed': False, 'participants': n, 'passed': passed, 'pass_rate': passed / n,
            'mean': round(figures['mean'], 3), 'median': round(figures['median'], 3), 'sd': round(figures['sd'], 3),
            'exact': exact or set(summary) == {'mean', 'median', 'sd'},
            'scale': dict(scale),
            'histogram': [[g, c] for g, c in sorted(e['histogram'])] if exact else None,
            'bins': [list(b) for b in e['bins']] if not exact else None}


def course_stats(value):
    """A validated course file's exams as figures, newest first, then by period."""
    order = {p: i for i, p in enumerate(PERIODS)}
    exams = [exam_stats(e) for e in validate(value)['exams']]
    exams.sort(key=lambda x: (-x['year'], -(x['month'] or 0), order[x['period']]))
    return {'course': value['course'], 'title': value.get('title', ''), 'exams': exams}


def publishable(e):
    """What the infrastructure may publish of an exam: the same, or, below MIN_GROUP participants,
    only that it took place and how many took part (G2's collector applies this before writing)."""
    validate_exam(e)
    if e.get('suppressed'):
        return e
    n = sum(c for _, c in _points(e))
    if n >= MIN_GROUP:
        return e
    out = {k: e[k] for k in ('year', 'period', 'month', 'source') if k in e}
    out.update(suppressed=True, participants=n)
    return out
