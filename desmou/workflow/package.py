"""What a submission sends (T009, USER D135: "με τον κώδικα του εγγράφου"). Pure, no I/O.

A DesMou solution document becomes one commit in the sandbox repository, in the Mplas layout
(`εξάμηνο/μάθημα/έτος/περίοδος/` with `thema.pdf` and `lysi.pdf`, README of R001):

    <exam folder>/lysi/main.md          a Markdown solution readers can open directly
    <exam folder>/lysi.pdf              an optional companion PDF, required for LaTeX
    <exam folder>/lysi/<source files>   the document's own source: the Markdown or LaTeX files
                                        and their pictures, as in the document's folder
    <exam folder>/lysi/desmou.json       what was submitted: course, exam, licence, file hashes

For a document that solves one problem the base name is ``lysi_<problem>`` instead of ``lysi``.
Nothing else leaves: no private record, no planner note, no comment, no document id, no name
of the person (GitHub shows the author of the pull request; the cover page's names are the
person's own text and are flagged). The preview lists every file with its size and SHA-256
and the warnings to read before consenting; `build` refuses what must not be sent.
"""
import hashlib
import json
import re
import unicodedata
from pathlib import PurePosixPath

from desmou.workflow.key import git_blob_sha

SCHEMA = 'desmou-solution-v1'
MAX_FILES = 60
MAX_FILE = 10 * 1024 * 1024
MAX_MARKDOWN = 1024 * 1024  # same bound as one editable document file
MAX_TOTAL = 25 * 1024 * 1024
LICENSES = ('CC-BY-SA-4.0', 'CC-BY-4.0', 'CC0-1.0')
PERIODS = ('ΚΑΝ', 'ΕΠΑΝ')
PART_OK = re.compile(r"[\w()+,.'-]+")
FILE_OK = re.compile(r"[\w()+,.' -]+")  # a source file may have spaces (the document allows them)
PROBLEM = re.compile(r'[\w-]{1,40}')
SOURCE_SUFFIXES = ('.md', '.markdown', '.tex', '.bib', '.bst', '.sty', '.cls', '.txt', '.png', '.jpg', '.jpeg', '.gif', '.svg', '.eps',
                   '.pdf', '.webp')
AI_UNCHECKED = re.compile(r'^>\s*(?:From ChatGPT|Από ChatGPT)\b.*(?:not checked|μη ελεγμένο)', re.M)
EMAIL = re.compile(r'(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]{1,253}\.[A-Za-z]{2,63}\b')
LOCAL_PATH = re.compile(r'(?:/home/|/Users/|[A-Za-z]:\\\\?Users\\\\?)[^\s/\\{}]+', re.I)
PDF_AUTHOR = re.compile(rb'/Author\s*\(([^)]{1,200})\)')
DEVICE = re.compile(r'(?:con|prn|aux|nul|com[0-9]|lpt[0-9])(?:\..*)?', re.I)


class Refused(ValueError):
    """The package must not be sent; `problems` says why (also shown in the preview)."""

    def __init__(self, problems):
        super().__init__('; '.join(problems))
        self.problems = problems


def valid_part(part):
    return (type(part) is str and 0 < len(part) <= 120 and part == unicodedata.normalize('NFC', part)
            and not part.startswith('.') and not part.endswith('.') and PART_OK.fullmatch(part) is not None
            and DEVICE.fullmatch(part) is None)


def valid_file_part(part):
    return (type(part) is str and valid_part(part.replace(' ', '_')) and part == part.strip() and '  ' not in part
            and FILE_OK.fullmatch(part) is not None)


def valid_folder(folder):
    """An exam folder of the repository: 1–6 parts of letters, digits and _ - ( ) + , . '."""
    if type(folder) is not str or not 0 < len(folder) <= 600 or folder.startswith('/') or folder.endswith('/') or '\\' in folder:
        return False
    parts = folder.split('/')
    return 0 < len(parts) <= 6 and all(valid_part(p) for p in parts)


def default_folder(statement, course_key, year, period):
    """The exam folder a document most likely belongs to: the folder of its exam statement if
    that is a file of the repository, else `<course key>/<year>/<period>` when all are known
    (course key: the repository folder of the course, as in the Organize proposal, D122)."""
    if type(statement) is dict and type(statement.get('path')) is str:
        parent = str(PurePosixPath(statement['path']).parent)
        if valid_folder(parent):
            return parent
    if course_key and year and period:
        folder = '%s/%s/%s' % (course_key, year, period)
        if valid_folder(folder):
            return folder
    return None


def base_name(problem):
    """`lysi` or `lysi_<problem>` (one problem of the exam)."""
    if problem is None or problem == '':
        return 'lysi'
    slug = re.sub(r'\s+', '_', unicodedata.normalize('NFC', str(problem)).strip())
    if not PROBLEM.fullmatch(slug):
        raise Refused(['the problem label can only have letters, digits, - and _ (up to 40)'])
    return 'lysi_' + slug


def _text_of(data):
    try:
        return data.decode('utf-8')
    except UnicodeDecodeError:
        return None


def markdown_text(data):
    """Read the UTF-8 main file of a solution, including files with a UTF-8 BOM."""
    if len(data) > MAX_MARKDOWN:
        raise ValueError('the Markdown solution is larger than 1 MiB')
    try:
        text = data.decode('utf-8-sig')
    except UnicodeDecodeError as e:
        raise ValueError('the Markdown solution must be nonempty UTF-8 text') from e
    if not text.strip() or '\x00' in text:
        raise ValueError('the Markdown solution must be nonempty UTF-8 text')
    return text


def build(document, files, pdf, folder, license_id, client='DesMou', pdf_stale=False, statement_public=None):
    """The package: {files: [{path, data, size, sha256, blob, kind}], manifest, title, body,
    warnings, total}. Raises Refused with every problem when it must not be sent.

    `document`: the private record value (title, format, main, course_id, year, period,
    problem, cover); `files`: [{path, data}] of the document's folder (no hidden or output
    files); `pdf`: bytes of the solution PDF or None; `pdf_stale`: the PDF is older than a
    source file; `statement_public`: whether the exam statement is a file of the repository
    (None: no statement set)."""
    problems, warnings = [], []
    if license_id not in LICENSES:
        problems.append('choose a licence')
    if not valid_folder(folder):
        problems.append('choose the exam folder of the repository (e.g. 3ο_Εξάμηνο/Σήματα_και_Συστήματα/2025/ΚΑΝ)')
    try:
        base = base_name(document.get('problem'))
    except Refused as e:
        problems.extend(e.problems)
        base = 'lysi'
    markdown = document.get('format') == 'markdown' and document.get('main') == 'main.md'
    if pdf is None:
        if not markdown:
            problems.append('no PDF: compile the LaTeX document or choose the PDF you printed (Print / PDF)')
        elif valid_folder(folder) and len(folder.split('/')) != 4:
            problems.append('a Markdown solution needs a folder with semester, course, year and period')
    elif not pdf.startswith(b'%PDF-'):
        problems.append('the chosen PDF is not a PDF file')
    elif len(pdf) > MAX_FILE:
        # D404 (USER 08/12/2026 23:36, 23:52: «βάλε όριο ή δυνατότητα συμπίεσης», «ή τη σπάς σε δύο pull ή σε περισσότερα»): the limit
        # stays, and the way under it is said: one solution per problem is its own pull request (lysi_<problem>.pdf), each within it.
        problems.append('the PDF is larger than 10 MiB: send one solution per problem (each is its own pull request) or lower the resolution of scanned pages')
    if pdf_stale:
        warnings.append('pdf_stale')
    out, seen = [], set()
    root = '%s/%s' % (folder, base) if valid_folder(folder) else base

    def add(path, data, kind):
        out.append({'path': path, 'data': data, 'size': len(data), 'sha256': hashlib.sha256(data).hexdigest(),
                    'blob': git_blob_sha(data), 'kind': kind})

    sources = []
    for f in sorted(files, key=lambda x: x['path']):
        rel = f['path']
        parts = rel.split('/')
        if not all(valid_file_part(p) for p in parts) or len(parts) > 4:
            problems.append('file name not allowed in the repository: %s (letters, digits, spaces, _ - . ( ) only)' % rel)
            continue
        if not rel.lower().endswith(SOURCE_SUFFIXES):
            warnings.append('skipped:' + rel)
            continue
        if rel.lower() in seen:
            problems.append('two files differ only in case: %s' % rel)
            continue
        seen.add(rel.lower())
        data = f['data']
        if len(data) > MAX_FILE:
            problems.append('%s is larger than 10 MiB' % rel)
            continue
        sources.append({'path': rel, 'data': data})
    main = next((s for s in sources if s['path'] == document.get('main')), None)
    if main is None:
        problems.append('the main file of the document is missing')
    elif markdown:
        try:
            markdown_text(main['data'])
        except ValueError as e:
            problems.append(str(e))
    for s in sources:
        binary = s['path'].lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.pdf', '.webp', '.eps'))
        text = None if binary else _text_of(s['data'])
        if text is not None:
            if AI_UNCHECKED.search(text):
                warnings.append('ai_unchecked:' + s['path'])
            if EMAIL.search(text):
                warnings.append('email:' + s['path'])
            if LOCAL_PATH.search(text):
                warnings.append('local_path:' + s['path'])
        add('%s/%s' % (root, s['path']), s['data'], 'source')
    cover = document.get('cover') or {}
    if any(cover.get(k) for k in ('author', 'reviewer_a', 'reviewer_b')):
        warnings.append('cover_names')
    if pdf is not None and pdf.startswith(b'%PDF-') and PDF_AUTHOR.search(pdf[:65536] + pdf[-65536:]):
        warnings.append('pdf_author')
    if statement_public is False:
        warnings.append('statement_private')
    if statement_public is None:
        warnings.append('no_statement')
    if pdf is not None and pdf.startswith(b'%PDF-') and len(pdf) <= MAX_FILE:
        out.insert(0, {'path': '%s/%s.pdf' % (folder, base) if valid_folder(folder) else base + '.pdf', 'data': pdf,
                       'size': len(pdf), 'sha256': hashlib.sha256(pdf).hexdigest(), 'blob': git_blob_sha(pdf), 'kind': 'pdf'})
    manifest = {
        'schema': SCHEMA, 'client': client, 'license': license_id, 'format': document.get('format'),
        'title': document.get('title') or '', 'course_id': document.get('course_id'), 'year': document.get('year'),
        'period': document.get('period'), 'problem': document.get('problem') or None, 'main': document.get('main'),
        'ai_unchecked': any(w.startswith('ai_unchecked:') for w in warnings),
        'files': [{'path': f['path'], 'size': f['size'], 'sha256': f['sha256']} for f in out],
    }
    data = (json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode('utf-8')
    add('%s/desmou.json' % root, data, 'manifest')
    if len(out) > MAX_FILES:
        problems.append('more than %d files' % MAX_FILES)
    total = sum(f['size'] for f in out)
    if total > MAX_TOTAL:
        problems.append('more than 25 MiB in all')
    if problems:
        raise Refused(problems)
    title = 'Λύση: %s' % (document.get('title') or folder)
    body = '\n'.join([
        'Υποβολή λύσης από το DesMou (%s) · Solution submitted from DesMou.' % client, '',
        '- Φάκελος / folder: `%s`' % folder,
        '- Άδεια / licence: %s' % license_id,
        '- Αρχεία / files: %d (%d bytes)' % (len(out), total),
        '- Μη ελεγμένο κείμενο AI / unchecked AI text: %s' % ('ναι / yes' if manifest['ai_unchecked'] else 'όχι / no'), '',
        'Έλεγχος (R07): δύο ανεξάρτητοι ελεγκτές εγκρίνουν την ίδια έκδοση, μετά ο συντονιστής.',
        'Review (R07): two independent reviewers approve the same revision, then the coordinator.',
    ])
    return {'files': out, 'manifest': manifest, 'title': title, 'body': body, 'warnings': warnings, 'total': total,
            'folder': folder, 'base': base}


def fingerprint(package):
    """SHA-256 of the package's (path, sha256) list: the revision guard between the preview the
    person consented to and what is sent."""
    text = ''.join('%s\x00%s\n' % (f['path'], f['sha256']) for f in sorted(package['files'], key=lambda f: f['path']))
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def preview(package):
    """The package without the bytes (what the page shows)."""
    return {**{k: v for k, v in package.items() if k != 'files'},
            'files': [{k: v for k, v in f.items() if k != 'data'} for f in package['files']],
            'fingerprint': fingerprint(package)}
