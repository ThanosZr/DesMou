"""What other people have published in the sandbox repository (USER 08/12/2026: "να βλέπει τι έχουν ανεβάσει άλλοι").
Pure, no I/O: GitHub's tree of the default branch in, a list of exams with their published solutions out.

The layout is the one `package.py` writes and the Mplas repository uses:

    <semester>/<course>/<year>/<period>/thema.pdf            the exam statement
    <semester>/<course>/<year>/<period>/lysi/main.md         a Markdown solution
    <semester>/<course>/<year>/<period>/lysi.pdf             a solution PDF
    <semester>/<course>/<year>/<period>/lysi_<problem>       the base name for one problem

Everything in the tree is somebody else's text, so every part of a path is checked before it is
shown and nothing outside the layout is listed. The caller opens a file only by a path that this
list contains, and checks the bytes against the blob id from the same list.
"""
import re

from desmou.workflow.package import valid_file_part

PART = re.compile(r"[\w()+,.'-]{1,120}")
SOLUTION_DIR = re.compile(r'lysi(?:_[\w-]{1,40})?')
SOLUTION = re.compile(SOLUTION_DIR.pattern + r'\.pdf')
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


def figure_path(parts):
    """A local PNG or JPEG alongside a Markdown solution, relative to its exam folder."""
    return (len(parts) == 3 and SOLUTION_DIR.fullmatch(parts[0]) is not None and parts[1] == 'figures'
            and valid_file_part(parts[2]) and parts[2].lower().endswith(('.png', '.jpg', '.jpeg')))


def representations(solution):
    """The files that can open one solution, preserving the existing PDF reference."""
    markdown = solution.get('markdown')
    return (solution, markdown) if type(markdown) is dict else (solution,)


def figure_files(item):
    """The figure records of a Markdown file, including from the local board cache."""
    figures = item.get('figures')
    return [f for f in figures if type(f) is dict] if type(figures) is list else []


def exam_files(exam):
    """The statement and solution files, without visiting their figures."""
    if type(exam.get('statement')) is dict:
        yield exam['statement']
    if type(exam.get('solutions')) is list:
        for solution in exam['solutions']:
            if type(solution) is dict:
                yield from representations(solution)


def parse(entries):
    """Exams, newest first. Each lysi[_problem] has one row with a PDF, Markdown, or both."""
    if type(entries) is not list:
        raise ValueError('invalid tree')
    exams, counts, grouped, figures = {}, {}, {}, {}
    for entry in entries[:MAX_ENTRIES]:
        if type(entry) is not dict or type(entry.get('path')) is not str or type(entry.get('sha')) is not str:
            continue
        path, sha, size = entry['path'], entry['sha'], entry.get('size', 0)
        parts = path.split('/')
        if SHA1.fullmatch(sha) is None or type(size) is not int or size < 0 or len(parts) < 5 or not all(_part(p) for p in parts[:4]):
            continue
        folder = '/'.join(parts[:4])
        name = parts[4]
        item = {'path': path, 'sha': sha, 'size': size}
        statement = len(parts) == 5 and name == STATEMENT
        if len(parts) > 5 and SOLUTION_DIR.fullmatch(name):
            key = folder, name
            counts[key] = counts.get(key, 0) + 1
            if figure_path(parts[4:]):
                figures.setdefault(key, []).append(item)
            if parts[5:] != ['main.md']:
                continue
            base, fmt = name, 'markdown'
        elif len(parts) == 5 and SOLUTION.fullmatch(name):
            base, fmt = name[:-4], 'pdf'
        elif not statement:
            continue
        exam = exams.get(folder)
        if exam is None:
            if len(exams) >= MAX_EXAMS:
                continue
            exam = exams[folder] = {'folder': folder, 'semester': parts[0], 'course': parts[1], 'year': parts[2], 'period': parts[3],
                                    'statement': None, 'solutions': []}
        if statement:
            exam['statement'] = item
        else:
            choices = grouped.setdefault(folder, {})
            if base in choices or len(choices) < MAX_SOLUTIONS:
                choices.setdefault(base, {})[fmt] = item
    for exam in exams.values():
        folder = exam['folder']
        for base, files in grouped.get(folder, {}).items():
            description = {'problem': base[5:] or None, 'sources': counts.get((folder, base), 0)}
            md, pdf = files.get('markdown'), files.get('pdf')
            if md:
                md = {**description, **md, 'name': base + '.md', 'format': 'markdown',
                      'figures': figures.get((folder, base), [])}
            solution = {**description, **pdf, 'name': base + '.pdf'} if pdf else md
            if pdf and md:
                solution['markdown'] = md
            exam['solutions'].append(solution)
        exam['solutions'].sort(key=lambda s: (s['problem'] is not None, s['problem'] or ''))
    return sorted(exams.values(), key=lambda e: (e['semester'], e['course'], _descending(e['year']), e['period']))


def _descending(year):
    digits = ''.join(c for c in year if c.isdigit())
    return (0, -int(digits)) if digits else (1, 0)
