"""T007 slice 8 (USER D135 (4), D144): SyncTeX (PDF <-> source) and Markdown -> LaTeX.

The parser is checked on a synthetic SyncTeX file written like the engines write them (TeX
Live 2023, XeTeX): inputs inside and outside the project, boxes and points, the bounds; then the
document routes; then, where XeLaTeX is installed, a real compile of a two-file project and a
real compile of a Markdown solution exported by web/mdtex.js (run by Node).
"""
import gzip
import http.client
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import unittest

from desmou.api.server import Server
from desmou.documents import Documents, MAX_TEXT
from desmou.documents import synctex
from desmou.documents.latex import LatexRunner, find_tex
from desmou.documents.templates import MARKDOWN_PREAMBLE, latex_from_markdown

HAS_XELATEX = shutil.which('xelatex') is not None
NODE = shutil.which('node')
WEB = Path(__file__).resolve().parents[1] / 'web'
POSIX = sys.platform != 'win32'
COURSE = 'ntua-ece:course:1'


def create(docs, **changes):
    request = {'title': 'Λύση Θέματος 2', 'format': 'markdown', 'template': 'solution', 'course_id': COURSE,
               'course_title': 'Κυκλώματα', 'year': '2024', 'period': 'feb', 'exam_label': 'Φεβρουάριος 2024', 'problem': 'Θέμα 2', 'lang': 'el'}
    request.update(changes)
    return docs.create(request)


def wait(runner):
    for _ in range(1200):
        if runner.status()['running'] is None:
            return
        time.sleep(0.05)
    raise AssertionError('the compile did not finish')


def fixture(root):
    """A SyncTeX file of two pages: main.tex (tag 1) and part.tex (tag 3) of the project, a class
    file outside it (tag 2); coordinates in scaled points with 1in = 4736286 sp."""
    r = str(root)
    return textwrap.dedent('''\
        SyncTeX Version:1
        Input:1:{r}/./main.tex
        Input:2:/usr/share/texlive/texmf-dist/tex/latex/base/article.cls
        Input:3:{r}/./part.tex
        Output:pdf
        Magnification:1000
        Unit:1
        X Offset:0
        Y Offset:0
        Content:
        !120
        {{1
        [3,3:4736287,49353213:26607616,44616926,0
        [3,3:7750943,47387133:23592960,39046366,0
        (1,6:7750943,9095557:23592960,754790,196300
        g1,6:10892215,9095557
        k1,6:31343903,9095557:19795048
        )
        (1,8:7750943,10843540:23592960,573955,151021
        g1,7:10438860,10843540
        g1,7:15201495,10843540
        )
        (2,40:7750943,11734830:23592960,573955,151021
        g2,40:12040028,11734830
        )
        (1,13:18515446,13648129:2063954,975846,492251
        (1,13:19000000,13648129:500000,400000,100000
        x1,13:19100000,13648129
        )
        $1,13:18830900,13648129
        )
        ]
        ]
        !40
        }}1
        {{2
        [1,15:4736287,49353213:26607616,44616926,0
        (3,4:7750943,8500000:23592960,573955,151021
        g3,4:9000000,8500000
        )
        ]
        }}2
        Input:4:{r}/./main.aux
        Postamble:
        Count:20
        Post scriptum:
        ''').format(r=r)


class Parser(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / 'doc'
        self.root.mkdir()
        (self.root / '.desmou').mkdir()
        self.path = self.root / '.desmou' / 'sync.gz'
        self.path.write_bytes(gzip.compress(fixture(self.root).encode('utf-8')))

    def tearDown(self):
        self.temp.cleanup()

    def test_inputs_inside_the_project_only(self):
        index = synctex.load(self.path, self.root)
        self.assertEqual(index.inputs, {1: 'main.tex', 2: None, 3: 'part.tex', 4: 'main.aux'})
        self.assertEqual(sorted(index.pages), [1, 2])

    def test_view_gives_the_typeset_lines(self):
        index = synctex.load(self.path, self.root)
        bp = lambda sp: round(sp / synctex.SP_PER_BP, 2)
        hit = index.view('main.tex', 6)
        self.assertEqual((hit['page'], hit['line']), (1, 6))
        self.assertEqual(hit['boxes'], [[bp(7750943), bp(9095557 - 754790), bp(23592960), bp(754790 + 196300)]])
        self.assertAlmostEqual(hit['boxes'][0][0], 117.83, places=1)  # 1in + the article margin
        # A paragraph whose text came from line 7 and ended on line 8 (the blank line).
        self.assertEqual(index.view('main.tex', 7)['boxes'], index.view('main.tex', 8)['boxes'])
        # Display math: the outer box only (the inner one is inside it).
        self.assertEqual(len(index.view('main.tex', 13)['boxes']), 1)
        # Nothing made by line 12: the nearest line after it that made text.
        self.assertEqual(index.view('main.tex', 12)['line'], 13)
        # Line 15 made only the page box: the nearest line with text wins (13, page 1).
        self.assertEqual(index.view('main.tex', 15)['line'], 13)
        self.assertEqual(index.view('part.tex', 4)['page'], 2)
        self.assertIsNone(index.view('article.cls', 40))
        self.assertIsNone(index.view('other.tex', 1))
        self.assertIsNone(index.view('main.tex', 900))

    def test_edit_finds_the_source_of_a_point(self):
        index = synctex.load(self.path, self.root)
        pt = lambda sp: sp / synctex.SP_PER_BP
        self.assertEqual(index.edit(1, pt(11000000), pt(9000000)), {'path': 'main.tex', 'line': 6})
        self.assertEqual(index.edit(1, pt(15000000), pt(10800000)), {'path': 'main.tex', 'line': 7})
        self.assertEqual(index.edit(1, pt(19100000), pt(13600000)), {'path': 'main.tex', 'line': 13})
        # The line made by the class file is never named: the nearest project text instead.
        self.assertEqual(index.edit(1, pt(12040028), pt(11734830))['path'], 'main.tex')
        self.assertEqual(index.edit(2, pt(9000000), pt(8500000)), {'path': 'part.tex', 'line': 4})
        self.assertEqual(index.edit(2, 500, 800), {'path': 'part.tex', 'line': 4}, 'far from any line: the nearest')
        self.assertIsNone(index.edit(3, 100, 100))

    def test_a_file_input_twice_with_points_outside_line_boxes(self):
        # D153: a file \input twice gets two tags; the first one's text floated to page 2 and
        # the second's is on page 1, made of points directly in a v box (no line box).
        r = str(self.root)
        text = textwrap.dedent('''\
            SyncTeX Version:1
            Input:1:{r}/./a.tex
            Input:2:{r}/./a.tex
            Unit:1
            Content:
            {{1
            [2,1:4736287,49353213:26607616,44616926,0
            g2,1:9000000,8500000
            ]
            }}1
            {{2
            [1,1:4736287,49353213:26607616,44616926,0
            g1,5:8000000,8400000
            g1,1:9000000,8500000
            g1,1:9500000,8600000
            g1,1:9900000,8700000
            ]
            }}2
            Postamble:
            ''').format(r=r)
        index = synctex.parse(io.StringIO(text), self.root)
        hit = index.view('a.tex', 1)
        self.assertEqual(hit['page'], 1)
        self.assertEqual(len(hit['boxes']), 1)
        self.assertAlmostEqual(hit['boxes'][0][0], round(9000000 / synctex.SP_PER_BP, 2), places=2)

    def test_mutated_files_are_refused_or_answered_never_crash(self):
        # Checks per piece (D093/D157): records inserted, deleted, duplicated or with a character
        # changed; parse, view and edit may refuse (ValueError) but nothing else may escape.
        # 40 000 locally on a real XeLaTeX map found the D153 IndexError; 2 000 here, fixed seed.
        import random
        rng = random.Random(157)
        base = fixture(self.root).splitlines(keepends=True)
        tokens = ['{1\n', '{2\n', '}1\n', '[3,1:0,0:100,100,10\n', '(1,1:0,0:100,100,10\n', 'h3,1:0,0:0,0,0\n', 'x1,1:5,5\n',
                  'x3,6:5,5\n', 'g3,2:1,1\n', '$1,3:9,9\n', ')\n', ']\n', 'Input:5:%s/./part.tex\n' % self.root, 'Input:9:../x\n',
                  'Input:x:\n', 'Unit:0\n', 'Magnification:0\n', 'X Offset:-99999\n', 'Content:\n', 'Postamble:\n', '{-1\n', 'x1,99999999999:1,1\n']
        outcomes = {'answered': 0, 'refused': 0}
        for _ in range(2000):
            lines = list(base)
            for _ in range(rng.choice([1, 2, 3, 6])):
                k, op = rng.randrange(len(lines) + 1), rng.random()
                if op < 0.4:
                    lines.insert(k, rng.choice(tokens))
                elif op < 0.6 and lines:
                    del lines[min(k, len(lines) - 1)]
                elif op < 0.8 and lines:
                    j = min(k, len(lines) - 1)
                    if lines[j]:
                        c = rng.randrange(len(lines[j]))
                        lines[j] = lines[j][:c] + rng.choice(['', '-', '0', '9' * 30, ',', ':', 'é']) + lines[j][c + 1:]
                elif lines:
                    lines.insert(k, lines[min(k, len(lines) - 1)])
            try:
                index = synctex.parse(io.StringIO(''.join(lines)), self.root)
                for _ in range(3):
                    index.view(rng.choice(['main.tex', 'part.tex']), rng.choice([1, 4, 6, 7, 13, 40]))
                    index.edit(rng.choice([1, 2]), rng.uniform(-50, 700), rng.uniform(-50, 900))
                outcomes['answered'] += 1
            except ValueError:
                outcomes['refused'] += 1
        self.assertGreater(outcomes['answered'], 1500, outcomes)

    def test_bounds(self):
        big = self.root / '.desmou' / 'big.gz'
        big.write_bytes(gzip.compress(b'SyncTeX Version:1\nContent:\n' + b'x' * (synctex.MAX_LINE + 1) + b'\n'))
        with self.assertRaises(synctex.SyncError):
            synctex.load(big, self.root)
        version = self.root / '.desmou' / 'v.gz'
        version.write_bytes(gzip.compress(b'SyncTeX Version:2\n'))
        with self.assertRaises(synctex.SyncError):
            synctex.load(version, self.root)
        old = synctex.MAX_TEXT
        try:
            synctex.MAX_TEXT = 1000  # a "bomb": far more text than its compressed size
            bomb = self.root / '.desmou' / 'bomb.gz'
            bomb.write_bytes(gzip.compress(b'SyncTeX Version:1\nContent:\n' + b'!1\n' * 5000))
            self.assertLess(bomb.stat().st_size, 1000)
            with self.assertRaises(synctex.SyncError):
                synctex.load(bomb, self.root)
        finally:
            synctex.MAX_TEXT = old
        with self.assertRaises(FileNotFoundError):
            synctex.load(self.root / '.desmou' / 'missing.gz', self.root)
        if POSIX:
            link = self.root / '.desmou' / 'link.gz'
            link.symlink_to(self.path)
            with self.assertRaises(FileNotFoundError):
                synctex.load(link, self.root)
        # A path through a dot folder or outside the folder is not a project file.
        self.assertIsNone(synctex._inside(self.root, str(self.root / '.desmou' / 'x.tex')))
        self.assertIsNone(synctex._inside(self.root, str(self.root.parent / 'x.tex')))
        self.assertEqual(synctex._inside(self.root, 'sub/../main.tex'), 'main.tex')


class DocumentsSync(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.docs = Documents(Path(self.temp.name) / 'data')
        self.doc = create(self.docs, format='latex')
        self.folder, _ = self.docs.compile_target(self.doc['id'])
        (self.folder / '.desmou').mkdir(exist_ok=True)
        self.pdf = 'a' * 64
        (self.folder / '.desmou' / ('sync-%s.gz' % self.pdf)).write_bytes(gzip.compress(fixture(self.folder).encode('utf-8')))

    def tearDown(self):
        self.temp.cleanup()

    def test_routes_and_validation(self):
        req = {'id': self.doc['id'], 'pdf': self.pdf, 'op': 'view', 'path': 'main.tex', 'line': 6}
        hit = self.docs.synctex(req)
        self.assertTrue(hit['found'])
        self.assertEqual(hit['page'], 1)
        pt = lambda sp: int(round(sp / synctex.SP_PER_BP * 100))
        self.assertEqual(self.docs.synctex({'id': self.doc['id'], 'pdf': self.pdf, 'op': 'edit', 'page': 1, 'x': pt(11000000), 'y': pt(9000000)}),
                         {'found': True, 'path': 'main.tex', 'line': 6})
        self.assertEqual(self.docs.synctex({**req, 'line': 900}), {'found': False})
        for bad in ({**req, 'op': 'x'}, {**req, 'pdf': 'A' * 64}, {**req, 'line': 0}, {**req, 'line': '6'}, {**req, 'extra': 1},
                    {'id': self.doc['id'], 'pdf': self.pdf, 'op': 'edit', 'page': 0, 'x': 1, 'y': 1},
                    {'id': self.doc['id'], 'pdf': self.pdf, 'op': 'edit', 'page': 1, 'x': -1, 'y': 1},
                    {'id': self.doc['id'], 'pdf': self.pdf, 'op': 'edit', 'page': 1, 'x': 1.5, 'y': 1}, []):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.docs.synctex(bad)
        with self.assertRaises(KeyError):
            self.docs.synctex({**req, 'pdf': 'b' * 64})  # no map for that PDF
        md = create(self.docs)
        with self.assertRaises(ValueError):
            self.docs.synctex({**req, 'id': md['id']})
        self.assertIn((self.doc['id'], self.pdf), self.docs._sync_cache)

    def test_latex_from_markdown(self):
        md = create(self.docs)
        out = self.docs.latex_from_markdown({'id': md['id'], 'body': '\\section*{Θέμα}\n\nΚείμενο.', 'lang': 'el', 'create': False})
        self.assertIsNone(out['document'])
        self.assertIn(MARKDOWN_PREAMBLE, out['tex'])
        self.assertTrue(out['tex'].rstrip().endswith('\\section*{Θέμα}\n\nΚείμενο.\n\n\\end{document}'))
        self.assertIn('\\setmainlanguage{greek}', out['tex'])
        self.assertIn('\\setmainlanguage{english}', latex_from_markdown('en', 'x'))
        made = self.docs.latex_from_markdown({'id': md['id'], 'body': 'x', 'lang': 'el', 'create': True})['document']
        self.assertEqual((made['format'], made['template'], made['course_id'], made['year'], made['period'], made['problem']),
                         ('latex', 'solution', COURSE, '2024', 'feb', 'Θέμα 2'))
        self.assertEqual(made['title'], 'Λύση Θέματος 2 (LaTeX)')
        self.assertEqual(self.docs.read({'id': made['id'], 'path': 'main.tex'})['content'], out['tex'].replace('Κείμενο.', 'x').replace('\\section*{Θέμα}\n\n', ''))
        self.assertEqual(self.docs.read({'id': md['id'], 'path': 'main.md'})['content'].split('\n')[0], '# Λύση Θέματος 2', 'the Markdown document is unchanged')
        for bad in ({'id': md['id'], 'body': 'x', 'lang': 'fr', 'create': False}, {'id': md['id'], 'body': 'a\x00b', 'lang': 'el', 'create': False},
                    {'id': md['id'], 'body': 1, 'lang': 'el', 'create': False}, {'id': md['id'], 'body': 'x', 'lang': 'el', 'create': 1},
                    {'id': self.doc['id'], 'body': 'x', 'lang': 'el', 'create': False}, {'id': md['id'], 'body': 'x', 'lang': 'el'}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.docs.latex_from_markdown(bad)
        with self.assertRaises(OverflowError):
            self.docs.latex_from_markdown({'id': md['id'], 'body': 'x' * MAX_TEXT, 'lang': 'el', 'create': False})
        with self.assertRaises(KeyError):
            self.docs.latex_from_markdown({'id': 'doc-' + '0' * 32, 'body': 'x', 'lang': 'el', 'create': False})


class HTTP(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.server = Server(self.temp.name)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.write = {'X-DesMou-Session': self.server.secret, 'Origin': self.server.origin, 'Content-Type': 'application/json'}

    def tearDown(self):
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()
        self.server.scheduler.close()
        self.temp.cleanup()

    def post(self, path, payload, headers=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=10)
        try:
            body = json.dumps(payload) if not isinstance(payload, str) else payload
            conn.request('POST', path, body=body, headers=headers or self.write)
            r = conn.getresponse()
            raw = r.read()
            return r.status, (json.loads(raw) if r.getheader('Content-Type', '').startswith('application/json') else raw)
        finally:
            conn.close()

    def test_routes(self):
        md = create(self.server.documents)
        status, out = self.post('/api/documents/to-latex', {'id': md['id'], 'body': 'Καλησπέρα.', 'lang': 'el', 'create': True})
        self.assertEqual(status, 200)
        self.assertTrue(out['document']['id'].startswith('doc-'))
        self.assertEqual(self.post('/api/documents/to-latex', {'id': md['id'], 'body': 'x', 'lang': 'el'})[0], 400)
        self.assertEqual(self.post('/api/documents/to-latex', {'id': md['id'], 'body': 'x', 'lang': 'el', 'create': False},
                                   {k: v for k, v in self.write.items() if k != 'X-DesMou-Session'})[0], 403)
        doc = out['document']
        req = {'id': doc['id'], 'pdf': 'a' * 64, 'op': 'view', 'path': 'main.tex', 'line': 1}
        self.assertEqual(self.post('/api/documents/synctex', req)[0], 404)  # never compiled
        self.assertEqual(self.post('/api/documents/synctex', '{"id":"%s","pdf":"%s","op":"edit","page":1,"x":1.5,"y":1}' % (doc['id'], 'a' * 64))[0], 400)
        self.assertEqual(self.post('/api/documents/synctex', {**req, 'id': md['id']})[0], 400)
        # The asset routes serve the three new scripts.
        for name in ('findbar.js', 'mdtex.js', 'srcsync.js'):
            conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=10)
            conn.request('GET', '/' + name)
            r = conn.getresponse()
            self.assertEqual((name, r.status), (name, 200))
            self.assertEqual(r.read(), (WEB / name).read_bytes())
            conn.close()


def md_to_tex_body(markdown, lang='el', cover=None):
    """The body web/mdtex.js makes of `markdown` (run by Node with the preview's parser)."""
    script = textwrap.dedent('''
        const fs = require('fs'), vm = require('vm'), path = require('path');
        const [web, input] = process.argv.slice(1), i = JSON.parse(input);
        const ctx = vm.createContext({console, lang: i.lang, JSON, Math, Number, Set, Map, Object, Array, String, RegExp, Promise, Date, setInterval: () => 1, clearInterval() {}});
        for (const f of ['markdown.js', 'doctools.js', 'mdtex.js']) vm.runInContext(fs.readFileSync(path.join(web, f), 'utf8'), ctx);
        ctx.__i = i;
        process.stdout.write(vm.runInContext('JSON.stringify(mdToTex(__i.md, {lang: __i.lang, cover: __i.cover, labels: {solver: dtw("solver"), reviewerA: dtw("reviewerA"), reviewerB: dtw("reviewerB"), nobody: dtw("nobody")}}))', ctx));
    ''')
    out = subprocess.run([NODE, '-e', script, str(WEB), json.dumps({'md': markdown, 'lang': lang, 'cover': cover})], capture_output=True, text=True, timeout=30, check=True)
    return json.loads(out.stdout)


SOLUTION_MD = textwrap.dedent('''\
    # Κυκλώματα — Φεβρουάριος 2024

    **Μάθημα:** Κυκλώματα · **Εξέταση:** Φεβρουάριος 2024

    > Ιδιωτικό πρόχειρο λύσης στο DesMou.

    ## Θέμα 2

    ### Μεθοδολογία

    1. Γράψε τον νόμο του Ohm: $I = V/R$.
    2. Δείξε τα βήματα με μονάδες (5% ανοχή, κόστος 3$ & #1).
       - υπο-βήμα με `κώδικα_1`
       - ~~λάθος~~ **σωστό** και *έμφαση*

    $$
    I = \\frac{V}{R} = \\frac{100\\,\\mathrm{V}}{20\\,\\Omega} = 5\\,\\mathrm{A}
    $$

    $$
    \\begin{align}
    P &= V I \\\\
      &= 500\\,\\mathrm{W}
    \\end{align}
    $$

    \\[
    a = 1 \\\\ b = 2
    \\]

    | Μέγεθος | Σύμβολο | Τιμή |
    |:--|:-:|--:|
    | Τάση | $V$ | 100 V |
    | Ρεύμα | $I$ | 5 A |

    ```python
    print("Γειά", {"a": 1})
    ```

    ---

    Δες [το DesMou](https://github.com/ThanosZr/M-DesMou) και ![σχήμα](fig.png). Ειδικά: \\\\ _ ~ ^ { } \\R
    ''')


@unittest.skipUnless(HAS_XELATEX, 'XeLaTeX is not installed')
class RealCompile(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.docs = Documents(Path(self.temp.name) / 'data')
        self.runner = LatexRunner(detect=find_tex)

    def tearDown(self):
        self.temp.cleanup()

    def compile(self, doc, clean=False):
        folder, main = self.docs.compile_target(doc['id'])
        self.runner.start(doc['id'], folder, main, 'xelatex', clean)
        wait(self.runner)
        result = self.runner.status(doc['id'])['result']
        self.assertTrue(result['ok'], result['errors'])
        return result

    def put(self, doc, path, text):
        try:
            base = self.docs.read({'id': doc['id'], 'path': path})['sha256']
        except KeyError:
            folder, _ = self.docs.compile_target(doc['id'])
            (folder / path).write_text('', encoding='utf-8')
            base = self.docs.read({'id': doc['id'], 'path': path})['sha256']
        self.docs.write({'id': doc['id'], 'path': path, 'content': text, 'base': base})

    def test_two_files_both_ways_and_the_map_follows_the_pdf(self):
        doc = create(self.docs, format='latex')
        main = self.docs.read({'id': doc['id'], 'path': 'main.tex'})['content']
        main = main.replace('\\end{document}', '\\section*{Δεύτερο αρχείο}\n\\input{part}\n\\end{document}')
        self.put(doc, 'main.tex', main)
        self.put(doc, 'part.tex', 'Κείμενο από το δεύτερο αρχείο της λύσης.\n\n\\newpage\nΣελίδα δύο της λύσης.\n')
        result = self.compile(doc)
        folder, _ = self.docs.compile_target(doc['id'])
        self.assertTrue((folder / '.desmou' / ('sync-%s.gz' % result['pdf'])).is_file())
        lines = main.split('\n')
        for needle in ('\\section*{Θέμα 2}', 'I = \\frac{V}{R}', '\\section*{Δεύτερο αρχείο}'):
            n = next(k for k, l in enumerate(lines, 1) if needle in l)
            with self.subTest(line=needle):
                view = self.docs.synctex({'id': doc['id'], 'pdf': result['pdf'], 'op': 'view', 'path': 'main.tex', 'line': n})
                self.assertTrue(view['found'] and view['page'] == 1 and view['boxes'], view)
                x, y, w, h = view['boxes'][0]
                back = self.docs.synctex({'id': doc['id'], 'pdf': result['pdf'], 'op': 'edit', 'page': 1,
                                          'x': int((x + min(w, 40) / 2) * 100), 'y': int((y + h / 2) * 100)})
                self.assertEqual(back['path'], 'main.tex')
                self.assertLessEqual(abs(back['line'] - n), 1, (needle, back))
        two = self.docs.synctex({'id': doc['id'], 'pdf': result['pdf'], 'op': 'view', 'path': 'part.tex', 'line': 4})
        self.assertEqual(two['page'], 2)
        x, y, w, h = two['boxes'][0]
        self.assertEqual(self.docs.synctex({'id': doc['id'], 'pdf': result['pdf'], 'op': 'edit', 'page': 2, 'x': int((x + 5) * 100), 'y': int((y + h / 2) * 100)}),
                         {'found': True, 'path': 'part.tex', 'line': 4})
        # The PDF text really is at the boxes (pypdfium2 where installed).
        try:
            import pypdfium2 as pdfium
        except ImportError:
            pdfium = None
        if pdfium is not None:
            pdf = pdfium.PdfDocument(self.docs.pdf({'doc': doc['id'], 'pdf': result['pdf'], 'name': 'x.pdf'}))
            page = pdf[1]
            _w, height = page.get_size()
            text = page.get_textpage()
            k = text.get_text_range().find('Σελίδα')
            left, bottom, _right, top = text.get_charbox(k)
            self.assertLess(abs((height - top) - y), 6, 'the box is where the text is')
            self.assertLess(abs(left - x), 6)
        # A new compile: the map is the new PDF's, the old one is gone.
        self.put(doc, 'part.tex', 'Αλλαγμένο κείμενο.\n\n\\newpage\nΣελίδα δύο.\n')
        again = self.compile(doc)
        self.assertNotEqual(again['pdf'], result['pdf'])
        self.assertEqual(sorted(p.name for p in (folder / '.desmou').glob('sync-*.gz')), ['sync-%s.gz' % again['pdf']])
        with self.assertRaises(KeyError):
            self.docs.synctex({'id': doc['id'], 'pdf': result['pdf'], 'op': 'view', 'path': 'main.tex', 'line': 1})

    @unittest.skipUnless(NODE, 'Node.js runs web/mdtex.js')
    def test_markdown_solution_exported_compiles(self):
        from tests.test_documents import COVER
        for lang, cover in (('el', None), ('el', COVER), ('en', dict(COVER, style='team'))):
            with self.subTest(lang=lang, cover=bool(cover)):
                md = create(self.docs, lang=lang)
                out = md_to_tex_body(SOLUTION_MD, lang, cover)
                self.assertEqual((out['notes']['images'], out['notes']['links']), (1, 0))
                made = self.docs.latex_from_markdown({'id': md['id'], 'body': out['body'], 'lang': lang, 'create': True})['document']
                result = self.compile(made, clean=True)
                pages = re.findall(r'Output written on \S+ \((\d+) pages?', result['log'])
                self.assertTrue(pages and int(pages[-1]) == (2 if cover else 1), pages)
                self.assertFalse([w for w in result['warnings'] if 'Missing character' in w], result['warnings'])
                try:
                    import pypdfium2 as pdfium
                except ImportError:
                    continue
                pdf = pdfium.PdfDocument(self.docs.pdf({'doc': made['id'], 'pdf': result['pdf'], 'name': 'x.pdf'}))
                text = ' '.join(pdf[k].get_textpage().get_text_range() for k in range(len(pdf)))
                for word in ('Μεθοδολογία', 'Μέγεθος', 'Γειά', 'σωστό', '5%', '3$', '#1'):
                    self.assertIn(word, text)


    @unittest.skipUnless(NODE, 'Node.js runs web/mdtex.js')
    def test_random_markdown_with_tex_specials_compiles(self):
        # Checks per piece (D093/D157): TeX's special characters in every block type (never in
        # math) are escaped so that the export always compiles; 60 documents (941 blocks)
        # locally after the D156 fixes, none failed; 4 documents here, fixed seed.
        import random
        rng = random.Random(157)
        special = ['#', '%', '&', '_', '{', '}', '~', '^', '\\', '<', '>', '|', '"', "'", '--', '...', '`', '\\$', '\\*', '\\\\',
                   '[', ']', '[ ]', '[x]', '[1]', '€', '°', '±', '→', '≤', '«', '»', '\\alpha', '\\section{x}', '\\end{verbatim}', '%c', 'a_b', '<b>']
        words = ['Τάση', 'ρεύμα', 'σωστό', 'Θέμα', 'value', '5%', 'A&B', 'C#', 'R_1', 'x~y']
        text = lambda n=6: ' '.join(rng.choice(special) if rng.random() < 0.45 else rng.choice(words) for _ in range(rng.randint(1, n)))

        def inline(n=6):
            s, r = text(n), rng.random()
            if r < 0.15: return '**' + s + '**'
            if r < 0.25: return '*' + s + '*'
            if r < 0.35: return '`' + s.replace('`', '') + '`'
            if r < 0.45: return '[' + s.replace('[', '').replace(']', '') + '](https://example.org/a_b%20c#x?y=1&z=2)'
            return s

        def block():
            r = rng.random()
            if r < 0.12: return '#' * rng.randint(1, 4) + ' ' + inline(4)
            if r < 0.30: return '\n'.join(rng.choice(['- ', '1. ', '- [ ] ']) + inline() for _ in range(rng.randint(1, 4)))
            if r < 0.37: return '> ' + inline()
            if r < 0.52:
                cols = rng.randint(1, 3)
                row = lambda: '| ' + ' | '.join(inline(3).replace('|', '') for _ in range(cols)) + ' |'
                return '\n'.join([row(), '|' + '|'.join(rng.choice([' --- ', ':---', '---:']) for _ in range(cols)) + '|'] + [row() for _ in range(rng.randint(1, 3))])
            if r < 0.60: return '```\n' + text(5) + '\n```'
            return ' '.join(inline() for _ in range(rng.randint(1, 3)))
        for k in range(4):
            markdown = '\n\n'.join(block() for _ in range(20))
            with self.subTest(document=k):
                md = create(self.docs, lang='el')
                made = self.docs.latex_from_markdown({'id': md['id'], 'body': md_to_tex_body(markdown)['body'], 'lang': 'el', 'create': True})['document']
                self.compile(made, clean=True)

if __name__ == '__main__':
    unittest.main()
