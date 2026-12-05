"""Controlled LaTeX compile adapter for private documents (T007 slice 1, USER D099).

Ported with changes from ``compile.py`` of ThanosZr/ntua-ece-thesis-template at commit
1d9012af5b38a74912de7bbb457df0c6ead85eb9 (TeX detection, passes with BibTeX and rerun
detection, log reading with file/line and plain-language hints, stopping a pass with its
children). Original notice of that repository:

    MIT License. Copyright (c) 2020 Evangelos Stamos. Permission is hereby granted, free of
    charge, to any person obtaining a copy of this software and associated documentation
    files (the "Software"), to deal in the Software without restriction, including without
    limitation the rights to use, copy, modify, merge, publish, distribute, sublicense,
    and/or sell copies of the Software, and to permit persons to whom the Software is
    furnished to do so, subject to the following conditions: The above copyright notice and
    this permission notice shall be included in all copies or substantial portions of the
    Software. THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
    IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A
    PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT
    HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF
    CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR
    THE USE OR OTHER DEALINGS IN THE SOFTWARE.

Not ported: its own HTTP server and page (S002: a controlled adapter, not a second server or
editor), Ghostscript greyscale, EPS heuristics. Added for DesMou: a compile runs only on an
explicit request, on a DesMou-created project folder, one at a time, with shell escape off
(``-no-shell-escape``; MiKTeX ``--disable-write18``) and, on TeX Live, kpathsea's paranoid
file access (``openin_any=p``, ``openout_any=p``: no absolute paths, no parent directories,
no dot files), bounded terminal output, a per-pass and a total deadline, and a cancel that
ends the pass with its children. The last successful PDF is kept apart from the working
files, so a failed compile never replaces it.
"""
import glob
import hashlib
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from uuid import uuid4

from desmou import legacy

ENGINES = (('xelatex', 'XeLaTeX'), ('pdflatex', 'pdfLaTeX'), ('lualatex', 'LuaLaTeX'))
ENGINE_NAMES = dict(ENGINES)
MAX_RUNS = 5
RUN_TIMEOUT = 300
TOTAL_TIMEOUT = 900
OUTPUT_LIMIT = 256 * 1024
LOG_LINES = 400
MAX_PDF = 32 * 1024 * 1024  # = the sandboxed preview limit
AUX_EXTS = ('aux', 'bbl', 'blg', 'toc', 'lof', 'lot', 'out', 'log', 'xdv', 'fls', 'fdb_latexmk',
            'synctex.gz', 'synctex(busy)', 'idx', 'ind', 'ilg', 'brf', 'nav', 'snm', 'pdf')
INDEX_NAMES = ('greek', 'english')
DETECT_TTL = 10.0
# Checks of T007 slice 1 (D093, D151): an endless \message or \write loop makes XeLaTeX write
# about 36 MiB/s to the log or an .aux, so one pass could fill the disk before RUN_TIMEOUT;
# a pass is stopped once the project folder has grown by more than FILES_LIMIT.
FILES_LIMIT = 512 * 1024 * 1024
WATCH_INTERVAL = 0.5
WATCH_ENTRIES = 20000
CHUNK = 1024 * 1024


class Busy(Exception):
    pass


def _extra_bin_dirs():
    """Usual install places, for when TeX is installed but not on PATH."""
    if sys.platform == 'win32':
        local = os.environ.get('LOCALAPPDATA', '')
        pf = os.environ.get('ProgramFiles', r'C:\Program Files')
        pats = [r'C:\texlive\*\bin\windows', r'C:\texlive\*\bin\win64', r'C:\texlive\*\bin\win32',
                os.path.join(local, 'Programs', 'MiKTeX', 'miktex', 'bin', 'x64'),
                os.path.join(pf, 'MiKTeX', 'miktex', 'bin', 'x64')]
    else:
        pats = ['/Library/TeX/texbin', '/usr/local/texlive/*/bin/*', os.path.expanduser('~/texlive/*/bin/*'),
                '/opt/texlive/*/bin/*', '/usr/bin', '/usr/local/bin', '/opt/homebrew/bin']
    dirs = []
    for p in pats:
        dirs += sorted(glob.glob(p), reverse=True)  # newest year first
    return dirs


def which(prog):
    found = shutil.which(prog)
    if found:
        return found
    for d in _extra_bin_dirs():
        for name in (prog, prog + '.exe'):
            cand = os.path.join(d, name)
            if os.path.isfile(cand) and os.access(cand, os.X_OK):
                return cand
    return None


def _popen_kwargs():
    if sys.platform == 'win32':
        return {'creationflags': 0x08000000}  # CREATE_NO_WINDOW
    return {'start_new_session': True}  # so a stop also ends xdvipdfmx etc.


def _kill_tree(p):
    try:
        if sys.platform == 'win32':
            subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True, timeout=10, **_popen_kwargs())
        else:
            os.killpg(p.pid, signal.SIGKILL)
    except Exception:
        try:
            p.kill()
        except Exception:
            pass


def platform_name():
    return 'windows' if sys.platform == 'win32' else 'macos' if sys.platform == 'darwin' else 'linux'


def folder_bytes(root):
    """Bytes of the regular files under root, links not followed, dot entries (.desmou, which
    TeX may not write under openout_any=p) skipped; at most WATCH_ENTRIES entries looked at."""
    total, seen, stack = 0, 0, [str(root)]
    while stack:
        try:
            with os.scandir(stack.pop()) as entries:
                for entry in entries:
                    seen += 1
                    if seen > WATCH_ENTRIES:
                        return total
                    if entry.name.startswith('.'):
                        continue
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            stack.append(entry.path)
                        elif entry.is_file(follow_symlinks=False):
                            total += entry.stat(follow_symlinks=False).st_size
                    except OSError:
                        pass
        except OSError:
            pass
    return total


def tail_bytes(path, limit):
    """The last `limit` bytes of a file, never more in memory."""
    with open(path, 'rb') as f:
        f.seek(0, os.SEEK_END)
        f.seek(max(0, f.tell() - limit))
        return f.read(limit)


def contains(path, needle):
    """Whether a file contains `needle`, read in chunks."""
    keep = b''
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(CHUNK), b''):
            if needle in keep + chunk:
                return True
            keep = chunk[-len(needle):]
    return False


def find_tex():
    engines = {e: which(e) for e, _ in ENGINES}
    engines = {e: p for e, p in engines.items() if p}
    info = {'engines': engines, 'bibtex': which('bibtex'), 'distribution': ''}
    first = next(iter(engines.values()), None)
    if first:
        try:
            out = subprocess.run([first, '--version'], capture_output=True, text=True, timeout=30, errors='replace',
                                 stdin=subprocess.DEVNULL, **_popen_kwargs()).stdout
            m = re.search(r'\((TeX Live [^)]*|MiKTeX [^)]*)\)', out)
            info['distribution'] = m.group(1) if m else (out.splitlines() or [''])[0][:80]
        except Exception:
            pass
    return info


# ----------------------------------------------------------------- reading the log
FILE_LINE = re.compile(r'^(?:\./)?(.+?\.(?:tex|cls|sty|bib|bst|clo|def|cfg|aux|toc|lof|lot|loi|bbl|ind|out|nav)):(\d+): (.*)$')
AUX_FILE = re.compile(r'\.(aux|toc|lof|lot|loi|bbl|ind|out|nav)$')


def H(el, en):
    return {'el': el, 'en': en}


def _hint(msg):
    m = re.search(r"File `([^']+)' not found", msg)
    if m and re.search(r'\.(sty|cls)$', m.group(1)):
        pkg = re.sub(r'\.(sty|cls)$', '', m.group(1))
        return H('Λείπει το πακέτο «%s». Στο MiKTeX εγκαθίσταται μόνο του (ή από το MiKTeX Console)· στο TeX Live: '
                 'tlmgr install %s· σε Debian/Ubuntu συνήθως sudo apt install texlive-latex-extra texlive-fonts-extra.' % (pkg, pkg),
                 'The package "%s" is missing. MiKTeX installs it on the fly (or from the MiKTeX Console); TeX Live: '
                 'tlmgr install %s; on Debian/Ubuntu usually sudo apt install texlive-latex-extra texlive-fonts-extra.' % (pkg, pkg))
    if "Unable to load picture" in msg or re.search(r"File `[^']+\.(png|jpe?g|pdf|eps)' not found", msg):
        return H('Δεν βρέθηκε η εικόνα. Έλεγξε το όνομα (και κεφαλαία/πεζά) και ότι είναι στον φάκελο figures/, π.χ. \\includegraphics{figures/σχήμα.png}.',
                 'The image was not found. Check the name (and case) and that it is in figures/, e.g. \\includegraphics{figures/plot.png}.')
    if m:
        return H('Δεν βρέθηκε το αρχείο «%s». Έλεγξε το όνομα και τον φάκελο.' % m.group(1),
                 'The file "%s" was not found. Check its name and folder.' % m.group(1))
    if 'monospace font does not contain' in msg:  # D158: \texttt / verbatim in a Greek document
        return H('Η γραμματοσειρά σταθερού πλάτους (\\texttt, verbatim) δεν έχει ελληνικά. Τα νέα έγγραφα του DesMou την ορίζουν· σε παλιότερο '
                 'βάλε μετά το \\setotherlanguage: \\setmonofont{DejaVu Sans Mono}[Scale=MatchLowercase] και '
                 '\\newfontfamily\\greekfonttt{DejaVu Sans Mono}[Scale=MatchLowercase] (στα Windows: Consolas).',
                 'The monospaced font (\\texttt, verbatim) has no Greek. New DesMou documents set one; in an older one add after '
                 '\\setotherlanguage: \\setmonofont{DejaVu Sans Mono}[Scale=MatchLowercase] and '
                 '\\newfontfamily\\greekfonttt{DejaVu Sans Mono}[Scale=MatchLowercase] (on Windows: Consolas).')
    if 'Undefined control sequence' in msg:
        return H('Άγνωστη εντολή: λάθος στο γράψιμο ή λείπει κάποιο \\usepackage{…}. Η εντολή είναι στο τέλος της γραμμής που φαίνεται.',
                 'Unknown command: a typo, or a missing \\usepackage{…}. The command is at the end of the line shown.')
    if 'font-not-found' in msg or ('cannot be found' in msg and 'font' in msg.lower()):
        return H('Λείπει γραμματοσειρά. Με πλήρες TeX Live / MiKTeX υπάρχουν όλες του προτύπου· αλλιώς βάλε άλλη με \\setmainfont{…}.',
                 'A font is missing. A full TeX Live / MiKTeX has every font of the template; otherwise choose another with \\setmainfont{…}.')
    if "I can't write on file" in msg or 'Not writing to' in msg:
        return H('Η μηχανή δεν μπορεί να γράψει αυτό το αρχείο: κλείσε το PDF αν είναι ανοιχτό αλλού. Το DesMou δεν επιτρέπει εγγραφές έξω από τον φάκελο του εγγράφου.',
                 'The engine cannot write this file: close the PDF if it is open elsewhere. DesMou allows no writes outside the document folder.')
    if 'Missing $ inserted' in msg:
        return H('Μαθηματικό σύμβολο (π.χ. _ ή ^) έξω από $…$, ή ένα $ που δεν έκλεισε.',
                 'A math symbol (e.g. _ or ^) outside $…$, or a $ that was not closed.')
    if 'File ended while scanning' in msg or 'Paragraph ended before' in msg:
        return H('Ένα άγκιστρο { δεν κλείνει. Αν η γραμμή είναι ένα \\include{…}, το λάθος είναι μέσα σε εκείνο το αρχείο.',
                 'A brace { is not closed. If the line is an \\include{…}, the mistake is inside that file.')
    if 'Missing } inserted' in msg or 'Extra }' in msg or 'Runaway argument' in msg:
        return H('Κάποιο άγκιστρο { } δεν κλείνει σωστά λίγο πριν από αυτή τη γραμμή.', 'A brace { } is not balanced just before this line.')
    if re.search(r'\\begin\{[^}]*\} on input line \d+ ended by', msg) or 'ended by \\end' in msg:
        return H('Ένα \\begin{…} κλείνει με λάθος \\end{…}.', 'A \\begin{…} is closed by the wrong \\end{…}.')
    if 'Emergency stop' in msg or '*** (job aborted' in msg:
        return H('Το compile σταμάτησε· η αιτία είναι συνήθως το πρώτο σφάλμα πιο πάνω.', 'The compile stopped; the cause is usually the first error above.')
    return H('', '')


def _rel(f, root):
    if os.path.isabs(f) and root:
        try:
            f = os.path.relpath(f, root)
        except ValueError:
            pass
    f = f.replace('\\', '/')
    return f[2:] if f.startswith('./') else f


def parse_log(log, root=''):
    lines = log.splitlines()
    errors = []
    i = 0
    while i < len(lines):
        line = lines[i]
        m = FILE_LINE.match(line)
        if m or line.startswith('! '):
            msg = m.group(3) if m else line[2:]
            j, extra, context, skip_next = i + 1, [], '', False
            while j < len(lines) and j < i + 12 and lines[j].strip():
                lj = lines[j]
                if re.match(r'^l\.\d+ ', lj):
                    context = lj.split(' ', 1)[1].strip()
                    nxt = lines[j + 1].strip() if j + 1 < len(lines) else ''
                    if nxt:
                        context += ' ' + nxt
                    break
                if lj.startswith('<'):
                    skip_next = True
                elif skip_next:
                    skip_next = False
                elif not context and len(extra) < 3 and not lj.startswith(('See the', 'Type ', '! ')):
                    extra.append(lj.strip())
                j += 1
            full = msg + (' ' + ' '.join(extra) if extra and len(msg) < 60 else '')
            err = {'message': full.strip()[:400], 'hint': _hint(full)}
            if m:
                err['file'] = _rel(m.group(1), root)
                if AUX_FILE.search(err['file']):
                    err['hint'] = H('Το σφάλμα είναι στο %s, ένα βοηθητικό αρχείο προηγούμενου compile (π.χ. με άλλη μηχανή). Πάτα «Καθαρό compile».' % err['file'],
                                    'The error is in %s, an auxiliary file of an earlier compile (e.g. another engine). Press "Clean compile".' % err['file'])
                err['line'] = int(m.group(2))
            if context:
                err['context'] = re.sub(r'\^\^[IM]', ' ', context).strip()[:200]
            if not any(e['message'] == err['message'] and e.get('line') == err.get('line') for e in errors):
                errors.append(err)
            i = j
        elif 'xdvipdfmx:fatal' in line:
            errors.append({'message': line.strip()[:400], 'hint': H('', '')})
        i += 1
    real = [e for e in errors if 'Emergency stop' not in e['message'] and 'job aborted' not in e['message']]
    return (real or errors)[:8]


def parse_blg(path):
    try:
        lines = Path(path).read_bytes()[:OUTPUT_LIMIT].decode('utf-8', 'replace').splitlines()
    except OSError:
        return ['BibTeX: main.blg']
    out = []
    for k, line in enumerate(lines):
        m = re.search(r'^(.*?)---line (\d+) of file (\S+)', line)
        if m:
            what = m.group(1).strip() or (lines[k - 1].strip() if k else '')
            out.append('BibTeX, %s:%s: %s' % (m.group(3), m.group(2), what))
        elif re.match(r"I couldn't open|I found no", line):
            out.append('BibTeX: ' + line.strip())
    return out[:10] or ['BibTeX: main.blg']


def parse_warnings(log):
    found = []
    for m in re.finditer(r"(Citation|Reference) `([^']+)' on page (\d+) undefined", log):
        text = '%s `%s` (p. %s)' % (m.group(1), m.group(2), m.group(3))
        if text not in found:
            found.append(text)
    return found[:30]


# ------------------------------------------------------------------- compiling
class LatexRunner:
    """One compile at a time for the whole DesMou session; results kept per document."""

    def __init__(self, detect=find_tex):
        self.detect_fn = detect
        self.lock = threading.Lock()
        self.current = None      # the running job (dict) or None
        self.results = {}        # document id -> last result (at most 32)
        self._proc = None
        self._tex = None
        self._tex_at = 0.0

    def detect(self, force=False):
        with self.lock:
            fresh = self._tex is not None and time.monotonic() - self._tex_at < DETECT_TTL
            if fresh and not force:
                return self._tex
        tex = self.detect_fn()
        with self.lock:
            self._tex, self._tex_at = tex, time.monotonic()
        return tex

    def tex_state(self, force=False):
        tex = self.detect(force)
        return {'engines': sorted(tex['engines']), 'bibtex': bool(tex['bibtex']), 'distribution': tex['distribution'],
                'platform': platform_name()}

    def status(self, doc_id=None):
        with self.lock:
            job = None if self.current is None else {k: self.current[k] for k in ('id', 'doc', 'engine', 'step', 'started')}
            if job is not None:
                job['elapsed'] = round(time.time() - job['started'], 1)
            result = self.results.get(doc_id) if doc_id else None
        return {'running': job, 'result': result}

    def start(self, doc_id, folder, main, engine, clean=False):
        if engine not in ENGINE_NAMES:
            raise ValueError('unknown engine')
        tex = self.detect()
        exe = tex['engines'].get(engine)
        with self.lock:
            if self.current is not None:
                raise Busy('a compile is running')
            job = {'id': uuid4().hex, 'doc': doc_id, 'engine': engine, 'step': 'start', 'started': time.time(), 'cancelled': False}
            self.current = job
        threading.Thread(target=self._compile, args=(job, Path(folder), main, exe, tex, clean), name='desmou-latex', daemon=True).start()
        return {'id': job['id']}

    def cancel(self, job_id):
        with self.lock:
            job = self.current
            if job is None or job['id'] != job_id:
                return {'cancelled': False}
            job['cancelled'] = True
            proc = self._proc
        if proc is not None and proc.poll() is None:
            _kill_tree(proc)
        return {'cancelled': True}

    # ---------------------------------------------------------------- internal
    def _run(self, job, cmd, cwd, label, env, deadline):
        with self.lock:
            job['step'] = label
            if job['cancelled']:
                return -2, ''
        try:
            p = subprocess.Popen(cmd, cwd=str(cwd), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                 env=env, **_popen_kwargs())
        except OSError as e:
            return -1, '%s: %s' % (label, e.strerror or type(e).__name__)
        with self.lock:
            self._proc = p
            stop_now = job['cancelled']  # a cancel between the check above and Popen saw no process
        if stop_now:
            _kill_tree(p)
        tail = bytearray()

        def reader():
            for chunk in iter(lambda: p.stdout.read(65536), b''):
                tail.extend(chunk)
                if len(tail) > OUTPUT_LIMIT:
                    del tail[:len(tail) - OUTPUT_LIMIT]
        t = threading.Thread(target=reader, daemon=True)
        t.start()
        end = time.monotonic() + max(1.0, min(RUN_TIMEOUT, deadline - time.monotonic()))
        timed_out = flooded = False
        start_bytes = folder_bytes(cwd)
        while True:
            try:
                p.wait(timeout=max(0.01, min(WATCH_INTERVAL, end - time.monotonic())))
                break
            except subprocess.TimeoutExpired:
                if time.monotonic() >= end:
                    timed_out = True
                elif folder_bytes(cwd) - start_bytes > FILES_LIMIT:
                    flooded = True
                else:
                    continue
                _kill_tree(p)
                p.wait()
                break
        t.join(5)
        try:
            p.stdout.close()
        except OSError:
            pass
        with self.lock:
            self._proc = None
            cancelled = job['cancelled']
        out = tail.decode('utf-8', 'replace')
        if cancelled:
            return -2, out
        if timed_out:
            return -3, out
        if flooded:
            return -4, out
        return p.returncode, out

    def _compile(self, job, root, main, exe, tex, clean):
        started = time.monotonic()
        deadline = started + TOTAL_TIMEOUT
        base = main[:-4]
        steps, errors, warnings, out_last, ok, pdf = [], [], [], '', False, None
        log = ''
        flooded = False

        def read_log():
            try:
                return tail_bytes(root / (base + '.log'), 2 * OUTPUT_LIMIT).decode('utf-8', 'replace')
            except OSError:
                return ''

        def aux_files():
            files = [root / (base + '.' + e) for e in ('aux', 'toc', 'lof', 'lot', 'out')]
            for sub in root.rglob('*.aux'):
                if sub not in files and not any(part.startswith('.') for part in sub.relative_to(root).parts):
                    files.append(sub)
            return files

        def digest(files):
            h = hashlib.sha1()
            for f in files:
                try:
                    with open(f, 'rb') as stream:
                        h.update(str(f).encode('utf-8', 'replace') + b'\0')
                        for chunk in iter(lambda: stream.read(CHUNK), b''):
                            h.update(chunk)
                except OSError:
                    pass
            return h.hexdigest()

        def citations():
            h = hashlib.sha1()
            for f in aux_files():
                if f.suffix != '.aux':
                    continue
                try:
                    with open(f, 'rb') as stream:
                        for line in iter(lambda: stream.readline(65536), b''):
                            if line.startswith((b'\\citation', b'\\bibdata', b'\\bibstyle')):
                                h.update(line)
                except OSError:
                    pass
            return h.hexdigest()

        def stopped(rc):
            """The errors of a pass stopped by DesMou (cancel, time, size), else None."""
            if rc == -2:
                return [{'message': 'cancelled', 'hint': H('Η μεταγλώττιση σταμάτησε.', 'The compile was stopped.')}]
            if rc == -3:
                return [{'message': 'timed out', 'hint': H('Η μεταγλώττιση ξεπέρασε το χρονικό όριο και σταμάτησε.', 'The compile exceeded its time limit and was stopped.')}]
            if rc == -4:
                mib = FILES_LIMIT // (1024 * 1024)
                return [{'message': 'too much output', 'hint': H(
                    'Η μεταγλώττιση έγραψε πάνω από %d MiB στον φάκελο του εγγράφου και σταμάτησε· συνήθως είναι ατέρμονος βρόχος '
                    '(π.χ. \\message ή \\write μέσα σε εντολή που καλεί τον εαυτό της). Τα αρχεία της μεταγλώττισης σβήστηκαν.' % mib,
                    'The compile wrote more than %d MiB into the document folder and was stopped; usually an endless loop '
                    '(e.g. \\message or \\write in a command that calls itself). The compile files were removed.' % mib)}]
            return None

        try:
            if not exe:
                errors.append({'message': '%s: not found' % ENGINE_NAMES[job['engine']],
                               'hint': H('Δεν βρέθηκε το %s. Εγκατάστησε TeX (δες «LaTeX στον υπολογιστή σου») ή διάλεξε άλλη μηχανή.' % ENGINE_NAMES[job['engine']],
                                         '%s was not found. Install TeX (see "LaTeX on this computer") or choose another engine.' % ENGINE_NAMES[job['engine']])})
                return
            last = self._last_engine(root, base)
            if not clean and last and last != job['engine']:
                clean = True  # .aux written by another engine can break this one
                steps.append('clean (engine changed)')
            if clean:
                self.clean(root, base)
            miktex = tex['distribution'].startswith('MiKTeX')
            env = dict(os.environ)
            if not miktex:
                env.update(openin_any='p', openout_any='p', shell_escape='f')
            # -synctex=1 (T007 slice 8, D144): the PDF <-> source map, kept with the PDF (_keep_pdf).
            cmd = [exe, '-interaction=nonstopmode', '-halt-on-error', '-file-line-error', '-synctex=1',
                   '--disable-write18' if miktex else '-no-shell-escape', main]
            name = ENGINE_NAMES[job['engine']]
            ran_bibtex, bib_failed = False, False
            for n in range(1, MAX_RUNS + 1):
                before, cites_before = digest(aux_files()), citations()
                rc, out_last = self._run(job, cmd, root, '%s %d' % (name, n), env, deadline)
                steps.append(name)
                if stopped(rc):
                    errors, flooded = stopped(rc), rc == -4
                    return
                if rc != 0:
                    errors = parse_log(read_log(), str(root)) or [{'message': (out_last.strip().splitlines() or ['the engine stopped'])[-1][:400],
                                                                     'hint': H('Η μηχανή σταμάτησε χωρίς μήνυμα στο log. Δοκίμασε «Καθαρό compile» ή άλλη μηχανή.',
                                                                               'The engine stopped without a message in the log. Try "Clean compile" or another engine.')}]
                    self._locate(root, errors)
                    return
                bbl = root / (base + '.bbl')
                needs = contains(root / (base + '.aux'), b'\\bibdata') if (root / (base + '.aux')).is_file() else False
                if needs and tex['bibtex'] and not ran_bibtex and (clean or bib_failed or not bbl.is_file() or citations() != cites_before
                                                                   or self._bib_newer(root, bbl)):
                    rc, out_last = self._run(job, [tex['bibtex'], base], root, 'BibTeX', env, deadline)
                    steps.append('BibTeX')
                    if stopped(rc):
                        errors, flooded = stopped(rc), rc == -4
                        return
                    ran_bibtex, bib_failed = True, rc >= 2
                    if bib_failed:
                        warnings += parse_blg(root / (base + '.blg'))
                    continue
                log = read_log()
                if digest(aux_files()) == before and not re.search(r'Rerun to get|Label\(s\) may have changed|Rerun LaTeX', log):
                    break
            warnings += parse_warnings(read_log())
            pdf = self._keep_pdf(root, base, warnings)
            ok = pdf is not None
            if not ok:
                errors = [{'message': 'no PDF', 'hint': H('Το compile τελείωσε αλλά δεν βγήκε PDF· δες το log.', 'The compile finished but produced no PDF; see the log.')}]
        except Exception as e:  # never leave the view on "running"
            errors = [{'message': 'unexpected: %s' % type(e).__name__, 'hint': H('', '')}]
        finally:
            try:
                tail = '\n'.join(read_log().splitlines()[-LOG_LINES:])
                if out_last:
                    tail += '\n\n----- ' + '\n'.join(out_last.splitlines()[-80:])
                if flooded:
                    self.clean(root, base)
                elif errors and errors[0]['message'] in ('cancelled', 'timed out'):
                    busy = root / (base + '.synctex(busy)')  # left by an engine stopped mid-write
                    if busy.is_file() and not busy.is_symlink():
                        busy.unlink()
            except Exception:  # D151: nothing here may keep the runner busy
                tail = ''
            result = {'job': job['id'], 'ok': ok and not errors, 'engine': job['engine'], 'steps': steps,
                      'seconds': round(time.monotonic() - started, 1), 'errors': errors, 'warnings': warnings[:40],
                      'log': tail[-OUTPUT_LIMIT:], 'pdf': pdf, 'finished': time.time()}
            with self.lock:
                self.results[job['doc']] = result
                while len(self.results) > 32:
                    self.results.pop(next(iter(self.results)))
                self.current = None

    def _keep_pdf(self, root, base, warnings):
        """Copy the fresh PDF to <root>/.desmou/last.pdf (the last successful one); its SHA-256.
        Its SyncTeX file goes first to <root>/.desmou/sync-<SHA-256 of the PDF>.gz (T007 slice
        8, D144), so a mapping is always read for the PDF it was made with; older ones go."""
        source = root / (base + '.pdf')
        if not source.is_file() or source.is_symlink():
            return None
        keep = legacy.hidden(root)
        keep.mkdir(mode=0o700, exist_ok=True)
        # Copied and hashed in chunks (D151): the PDF may be large (bounded by FILES_LIMIT).
        part = keep / ('last.pdf.%s.part' % uuid4().hex)
        h, size = hashlib.sha256(), 0
        try:
            with open(source, 'rb') as src:
                first = src.read(5)
                if first != b'%PDF-':
                    return None
                fd = os.open(part, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, 'O_BINARY', 0), 0o600)
                with os.fdopen(fd, 'wb') as out:
                    chunk = first
                    while chunk:
                        h.update(chunk)
                        out.write(chunk)
                        size += len(chunk)
                        chunk = src.read(CHUNK)
                    out.flush()
                    os.fsync(out.fileno())
            if size > MAX_PDF:
                warnings.insert(0, 'PDF > 32 MiB: no preview')
            sha = h.hexdigest()
            sync = root / (base + '.synctex.gz')
            if sync.is_file() and not sync.is_symlink() and sync.stat().st_size <= MAX_PDF:
                self._write(keep, 'sync-%s.gz' % sha, sync.read_bytes())
            os.replace(part, keep / 'last.pdf')
        finally:
            part.unlink(missing_ok=True)
        for old in keep.glob('sync-*.gz'):
            if old.name != 'sync-%s.gz' % sha and not old.is_symlink():
                old.unlink(missing_ok=True)
        return sha

    @staticmethod
    def _write(folder, name, data):
        part = folder / ('%s.%s.part' % (name, uuid4().hex))
        fd = os.open(part, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, 'O_BINARY', 0), 0o600)
        try:
            with os.fdopen(fd, 'wb') as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(part, folder / name)
        finally:
            part.unlink(missing_ok=True)

    @staticmethod
    def clean(root, base):
        """Remove the files a compile writes; never a source the person wrote."""
        removed = 0
        names = [base + '.' + e for e in AUX_EXTS] + [n + '.' + e for n in INDEX_NAMES for e in ('idx', 'ind', 'ilg')]
        for n in names:
            p = root / n
            if p.is_file() and not p.is_symlink():
                p.unlink()
                removed += 1
        for p in root.rglob('*.aux'):
            if p.is_file() and not p.is_symlink() and not any(part.startswith('.') for part in p.relative_to(root).parts):
                p.unlink()
                removed += 1
        return removed

    @staticmethod
    def _last_engine(root, base):
        log = root / (base + '.log')
        try:
            with open(log, 'rb') as f:
                first = f.readline(256).decode('utf-8', 'replace')
        except OSError:
            return None
        if first.startswith('This is pdfTeX'):
            return 'pdflatex'
        if first.startswith('This is XeTeX'):
            return 'xelatex'
        if first.startswith(('This is LuaHBTeX', 'This is LuaTeX')):
            return 'lualatex'
        return None

    @staticmethod
    def _bib_newer(root, bbl):
        try:
            t = bbl.stat().st_mtime
        except OSError:
            return True
        return any(b.stat().st_mtime > t for b in root.glob('*.bib'))

    @staticmethod
    def _locate(root, errors):
        """A missing file is reported without a line: find where it is asked for."""
        for e in errors:
            m = re.search(r"File `([^']+)' not found", e['message'])
            if not m or e.get('file'):
                continue
            name = re.escape(re.sub(r'\.(sty|cls)$', '', m.group(1)))
            pat = re.compile(r'\\(?:usepackage|RequirePackage|includegraphics|input|include)\s*(?:\[[^\]]*\])?\s*\{[^}]*\b' + name + r'(?:\.\w+)?\b')
            for f in sorted(root.rglob('*.tex')):
                rel = f.relative_to(root)
                if any(part.startswith('.') for part in rel.parts):
                    continue
                try:
                    for n, line in enumerate(f.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
                        if pat.search(line.split('%')[0]):
                            e.update(file=rel.as_posix(), line=n, context=line.strip()[:200])
                            break
                except OSError:
                    continue
                if e.get('file'):
                    break
