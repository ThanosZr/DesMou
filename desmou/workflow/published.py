"""What other people have published in the sandbox repository (USER 08/12/2026: "να βλέπει τι έχουν ανεβάσει άλλοι").
Pure, no I/O: GitHub's tree of the default branch in, a list of exams with their published solutions out.

The layout is the one `package.py` writes and the Mplas repository uses:

    <semester>/<course>/<year>/<period>/thema.pdf            the exam statement (optional)
    <semester>/<course>/<year>/<period>/lysi.pdf             a solution (readers open this)
    <semester>/<course>/<year>/<period>/lysi_<problem>.pdf   the solution of one problem
    <semester>/<course>/<year>/<period>/lysi/…               the solution's sources (counted, not listed)

Everything in the tree is somebody else's text, so every part of a path is checked before it is
shown and nothing outside the layout is listed. The caller opens a file only by a path that this
list contains, and checks the bytes against the blob id from the same list.
"""
import re

PART = re.compile(r"[\w()+,.'-]{1,120}")
SOLUTION = re.compile(r'(lysi(?:_[\w-]{1,40})?)\.pdf')
STATEMENT = 'thema.pdf'
MAX_ENTRIES = 50000
MAX_EXAMS = 3000
MAX_SOLUTIONS = 60
# D404 (USER 08/12/2026 23:36: «για μεγάλα pdf βάλε όριο»): a published PDF is opened here up to the size a submission may
# have (desmou.workflow.package.MAX_FILE), which is also what the GitHub client's bounded answer carries as base64 JSON
# (desmou.workflow.github.MAX_RESPONSE). A larger one is opened on GitHub's own page; later through DesMou's Worker or
# infrastructure (D402 G3), never by raising this bound.
MAX_PDF = 10 * 1024 * 1024
SHA1 = re.compile(r'[0-9a-f]{40}')


def _part(value):
    return PART.fullmatch(value) is not None and not value.startswith('.') and not value.endswith('.')


def parse(entries):
    """Exams, newest year first: [{folder, semester, course, year, period, statement, solutions: [{name, problem, path,
    sha, size, sources}]}]. `entries` are {path, sha, size} of files; what is not in the layout is ignored."""
    if type(entries) is not list:
        raise ValueError('invalid tree')
    exams, counts = {}, {}
    for entry in entries[:MAX_ENTRIES]:
        if type(entry) is not dict or type(entry.get('path')) is not str or type(entry.get('sha')) is not str:
            continue
        path, sha, size = entry['path'], entry['sha'], entry.get('size', 0)
        parts = path.split('/')
        if SHA1.fullmatch(sha) is None or type(size) is not int or size < 0 or len(parts) < 5 or not all(_part(p) for p in parts[:4]):
            continue
        folder = '/'.join(parts[:4])
        if len(parts) > 5:  # a source file of a solution: lysi/… or lysi_<problem>/…
            if SOLUTION.fullmatch(parts[4] + '.pdf'):
                counts[(folder, parts[4])] = counts.get((folder, parts[4]), 0) + 1
            continue
        name = parts[4]
        is_solution = SOLUTION.fullmatch(name) is not None
        if name != STATEMENT and not is_solution:
            continue
        exam = exams.get(folder)
        if exam is None:
            if len(exams) >= MAX_EXAMS:
                continue
            exam = exams[folder] = {'folder': folder, 'semester': parts[0], 'course': parts[1], 'year': parts[2], 'period': parts[3],
                                    'statement': None, 'solutions': []}
        item = {'path': path, 'sha': sha, 'size': size}
        if name == STATEMENT:
            exam['statement'] = item
        elif len(exam['solutions']) < MAX_SOLUTIONS:
            base = name[:-4]
            exam['solutions'].append({'name': name, 'problem': base[5:] or None, 'sources': 0, **item})
    for exam in exams.values():
        for solution in exam['solutions']:
            solution['sources'] = counts.get((exam['folder'], solution['name'][:-4]), 0)
        exam['solutions'].sort(key=lambda s: (s['problem'] is not None, s['problem'] or ''))
    return sorted(exams.values(), key=lambda e: (e['semester'], e['course'], _descending(e['year']), e['period']))


def _descending(year):
    digits = ''.join(c for c in year if c.isdigit())
    return (0, -int(digits)) if digits else (1, 0)
