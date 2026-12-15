"""T007 slice 1 (USER D099): private study documents, LaTeX adapter, pinned assets, routes.

The compile runner is checked with a fake engine (a small script that behaves like a TeX
engine: writes the log, aux and PDF, can fail, hang or print endlessly), so these checks run
without TeX; the real-TeX checks run only where XeLaTeX is installed.
"""
import base64
import hashlib
import http.client
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import textwrap
import threading
import time
import unittest
from unittest import mock
from urllib.parse import quote

from desmou.api.server import Server
from desmou.core.docking import validate as validate_layout
from desmou.documents import Documents, MAX_TEXT
from desmou.documents import assets as assets_module
from desmou.documents.assets import Assets, git_blob_sha1
from desmou.documents.latex import LatexRunner, contains, parse_log, find_tex, tail_bytes
from desmou.documents.templates import latex_text
from desmou.library import RevisionConflict
from desmou.library.records import encode

COURSE = 'ntua-ece:course:1'
POSIX = sys.platform != 'win32'
HAS_XELATEX = shutil.which('xelatex') is not None


def sha(data):
    return hashlib.sha256(data).hexdigest()


def create(docs, **changes):
    request = {'title': 'Λύση Θέματος 2', 'format': 'markdown', 'template': 'solution', 'course_id': COURSE,
               'course_title': 'Κυκλώματα', 'year': '2024', 'period': 'feb', 'exam_label': 'Φεβρουάριος 2024', 'problem': 'Θέμα 2', 'lang': 'el'}
    request.update(changes)
    return docs.create(request)


COVER = {'style': 'plain', 'brand': 'ΟΜΑΔΑ ΕΠΙΛΥΣΗΣ ΘΕΜΑΤΩΝ ΣΗΜΜΥ', 'title': 'Κυκλώματα & Συστήματα', 'subtitle': 'Φεβρουάριος 2024',
         'author': 'Α. Φοιτητής', 'reviewer_a': '', 'reviewer_b': 'Β. Ελεγκτής', 'date': 'Νοέμβριος 2026',
         'tagline': 'Λύσεις γραμμένες από φοιτητές για φοιτητές', 'accent': '#7446a7'}
NODE = shutil.which('node')
WEB = Path(__file__).resolve().parents[1] / 'web'


def cover_tex(text, cover, lang='el'):
    """The .tex text with the cover block of web/doctools.js put in (run by Node)."""
    script = textwrap.dedent('''
        const fs = require('fs'), vm = require('vm'), path = require('path');
        const [web, input] = process.argv.slice(1);
        const ctx = vm.createContext({console, lang: JSON.parse(input).lang, JSON, Math, Number, Set, Map, Object, Array, String, RegExp, Promise, Date, setInterval: () => 1, clearInterval() {}});
        for (const f of ['markdown.js', 'doctools.js']) vm.runInContext(fs.readFileSync(path.join(web, f), 'utf8'), ctx);
        ctx.__i = JSON.parse(input);
        process.stdout.write(vm.runInContext('JSON.stringify(dtCoverApply(__i.text, __i.cover, {solver: dtw("solver"), reviewerA: dtw("reviewerA"), reviewerB: dtw("reviewerB"), nobody: dtw("nobody")}))', ctx));
    ''')
    import subprocess
    out = subprocess.run([NODE, '-e', script, str(WEB), json.dumps({'text': text, 'cover': cover, 'lang': lang})], capture_output=True, text=True, timeout=30, check=True)
    return json.loads(out.stdout)['text']


def wait(runner):
    for _ in range(600):
        if runner.status()['running'] is None:
            return
        time.sleep(0.05)
    raise AssertionError('compile did not finish')


class Records(unittest.TestCase):
    def value(self, **changes):
        return {'title': 'Λύση', 'format': 'latex', 'template': 'solution', 'main': 'main.tex', 'course_id': COURSE,
                'year': '2024', 'period': 'feb', 'problem': 'Θέμα 2', 'statement': None, 'cover': None, **changes}

    def test_document_record(self):
        encode('document', 'doc-' + 'a' * 32, self.value())
        for bad in [{'format': 'word'}, {'template': 'other'}, {'main': 'main.md'}, {'main': '../main.tex'}, {'year': '24'},
                    {'title': ''}, {'title': 'a\nb'}, {'course_id': 'bad id'}, {'problem': 'x' * 121}]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                encode('document', 'doc-' + 'a' * 32, self.value(**bad))
        with self.assertRaises(ValueError):
            encode('document', 'note:1', self.value())

    def test_cover_field(self):
        """T007 slice 3 (D115): the cover page is None or exactly the cover fields."""
        good = dict(COVER, style='team')
        encode('document', 'doc-' + 'a' * 32, self.value(cover=good))
        for bad in [{'style': 'fancy'}, {'accent': 'red'}, {'accent': '#7446A7'}, {'title': 'x' * 201}, {'author': 'a\nb'},
                    {'tagline': 1}, {'extra': ''}]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                encode('document', 'doc-' + 'a' * 32, self.value(cover={**good, **bad}))
        broken = dict(good)
        del broken['date']
        with self.assertRaises(ValueError):
            encode('document', 'doc-' + 'a' * 32, self.value(cover=broken))

    def test_layout_accepts_editor_views_and_document_pdf_refs(self):
        view = lambda vid, kind, ref, page=1, zoom=100: {'id': vid, 'kind': kind, 'ref': ref, 'visible': True, 'year': '', 'period': '', 'page': page, 'zoom': zoom, 'anchor': 'left'}
        layout = {'schema_version': 4, 'name': 'x', 'split': 50, 'bottom': 35, 'maximized': None, 'active_view': 'v1', 'sidebar_visible': True,
                  'views': [view('v1', 'editor', 'doc-' + 'a' * 32), view('v2', 'docs', None), view('v3', 'document', {'doc': 'doc-' + 'a' * 32, 'pdf': 'b' * 64, 'name': 'Λύση.pdf'})],
                  'groups': [{'id': 'left', 'place': 'left', 'tabs': ['v1', 'v2'], 'active': 'v1', 'geometry': None},
                             {'id': 'right', 'place': 'right', 'tabs': ['v3'], 'active': 'v3', 'geometry': None},
                             {'id': 'bottom', 'place': 'bottom', 'tabs': [], 'active': None, 'geometry': None}]}
        validate_layout(layout)
        for bad in ['doc-x', '../doc', None]:
            layout['views'][0]['ref'] = bad
            with self.subTest(ref=bad), self.assertRaises(ValueError):
                validate_layout(layout)
        layout['views'][0]['ref'] = 'doc-' + 'a' * 32
        layout['views'][2]['ref'] = {'doc': 'doc-' + 'a' * 32, 'pdf': 'b' * 64, 'name': 'a/b.pdf'}
        with self.assertRaises(ValueError):
            validate_layout(layout)


class Store(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.docs = Documents(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_create_markdown_and_latex_from_templates(self):
        md = create(self.docs)
        self.assertEqual((md['format'], md['main'], md['course_id'], md['missing']), ('markdown', 'main.md', COURSE, False))
        text = self.docs.read({'id': md['id'], 'path': 'main.md'})['content']
        self.assertTrue(text.startswith('# Λύση Θέματος 2\n'))
        self.assertIn('**Μάθημα:** Κυκλώματα', text)
        self.assertIn('## Θέμα 2', text)
        tex = create(self.docs, format='latex', title='Τίτλος με $ & % _ { } \\ ~ ^ #', lang='en')
        source = self.docs.read({'id': tex['id'], 'path': 'main.tex'})['content']
        self.assertIn(latex_text('Τίτλος με $ & % _ { } \\ ~ ^ #'), source)
        self.assertIn(r'\$ \& \% \_ \{ \} \textbackslash{} \textasciitilde{} \textasciicircum{} \#', source)
        self.assertIn(r'\setmainlanguage{english}', source)
        folder = Path(self.temp.name) / 'private' / 'documents' / tex['id']
        if POSIX:
            self.assertEqual(stat.S_IMODE((folder / 'main.tex').stat().st_mode), 0o600)
        self.assertEqual([d['id'] for d in self.docs.list()['documents']], sorted([md['id'], tex['id']]))
        with self.assertRaises(ValueError):
            create(self.docs, template='thesis')  # the thesis template is LaTeX
        with self.assertRaises(KeyError):
            create(self.docs, format='latex', template='thesis')  # not installed
        for bad in [{'format': 'docx'}, {'lang': 'de'}, {'title': '   '}, {'course_id': 'bad id'}, {'title': 'x\x00'}]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                create(self.docs, **bad)
        self.assertEqual(len(self.docs.list()['documents']), 2)  # nothing half-created
        self.assertFalse(any(p.name.startswith('.new-') for p in (Path(self.temp.name) / 'private' / 'documents').iterdir()))

    def test_listing_is_bounded_and_never_follows_links_or_hidden_files(self):
        doc = create(self.docs, format='latex')
        folder = Path(self.temp.name) / 'private' / 'documents' / doc['id']
        (folder / 'chapters' / 'deep' / 'deeper' / 'deepest').mkdir(parents=True)
        (folder / 'chapters' / 'one.tex').write_text('x')
        (folder / 'chapters' / 'deep' / 'deeper' / 'deepest' / 'too-deep.tex').write_text('x')
        (folder / '.hidden.tex').write_text('x')
        (folder / 'main.aux').write_text('x')
        (folder / 'main.pdf').write_bytes(b'%PDF-1.4')
        (folder / 'figure.png').write_bytes(b'\x89PNG\r\n\x1a\n')
        if POSIX:
            outside = Path(self.temp.name) / 'secret.tex'
            outside.write_text('secret')
            (folder / 'link.tex').symlink_to(outside)
            (folder / 'linkdir').symlink_to(Path(self.temp.name))
        files = self.docs.files(doc['id'])['files']
        self.assertEqual([f['path'] for f in files], ['main.tex', 'chapters/one.tex', 'figure.png'])
        self.assertEqual([f['kind'] for f in files], ['text', 'text', 'asset'])
        for path in ['link.tex', '.hidden.tex', 'main.aux', '../secret.tex', '/etc/passwd', 'chapters/../main.tex', 'chapters\\one.tex',
                     'figure.png', 'chapters/deep/deeper/deepest/too-deep.tex', 'linkdir/secret.tex', '']:
            with self.subTest(path=path), self.assertRaises((ValueError, KeyError)):
                self.docs.read({'id': doc['id'], 'path': path})
        for doc_id in ['doc-x', '../x', 'doc-' + '0' * 32]:
            with self.subTest(doc=doc_id), self.assertRaises((ValueError, KeyError)):
                self.docs.files(doc_id)

    def test_write_is_atomic_and_guarded_by_the_last_read(self):
        doc = create(self.docs)
        first = self.docs.read({'id': doc['id'], 'path': 'main.md'})
        saved = self.docs.write({'id': doc['id'], 'path': 'main.md', 'content': first['content'] + 'νέο', 'base': first['sha256']})
        self.assertEqual(saved['sha256'], sha((first['content'] + 'νέο').encode('utf-8')))
        with self.assertRaises(RevisionConflict):  # a stale editor
            self.docs.write({'id': doc['id'], 'path': 'main.md', 'content': 'παλιό', 'base': first['sha256']})
        self.assertTrue(self.docs.read({'id': doc['id'], 'path': 'main.md'})['content'].endswith('νέο'))
        with self.assertRaises(OverflowError):
            self.docs.write({'id': doc['id'], 'path': 'main.md', 'content': 'x' * (MAX_TEXT + 1), 'base': saved['sha256']})
        for bad in [{'base': 'x'}, {'content': 1}, {'extra': 1}]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.docs.write({'id': doc['id'], 'path': 'main.md', 'content': 'x', 'base': saved['sha256'], **bad})
        folder = Path(self.temp.name) / 'private' / 'documents' / doc['id']
        self.assertEqual(sorted(p.name for p in folder.iterdir()), ['main.md'])  # no leftover .part
        (folder / 'main.md').write_bytes(b'\xff\xfe')
        with self.assertRaises(ValueError):
            self.docs.read({'id': doc['id'], 'path': 'main.md'})

    def test_import_asset_checks_type_and_document(self):
        tex = create(self.docs, format='latex')
        png = b'\x89PNG\r\n\x1a\n' + b'0' * 32
        out = self.docs.import_asset(tex['id'], 'σχήμα 1.png', io.BytesIO(png), len(png))
        self.assertEqual(out['path'], 'figures/σχήμα_1.png')
        again = self.docs.import_asset(tex['id'], 'σχήμα 1.png', io.BytesIO(png), len(png))
        self.assertEqual(again['path'], 'figures/σχήμα_1-2.png')
        for name, data in [('x.png', b'%PDF-1.4'), ('x.exe', png), ('x.jpg', png), ('.png', png), ('x.svg', b'<svg/>')]:
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.docs.import_asset(tex['id'], name, io.BytesIO(data), len(data))
        # D395: a Markdown solution takes a PNG or JPEG as a figure (its preview draws it); a PDF page it cannot draw.
        md = create(self.docs)
        saved = self.docs.import_asset(md['id'], 'x.png', io.BytesIO(png), len(png))
        self.assertEqual(saved['path'], 'figures/x.png')
        jpg = b'\xff\xd8\xff\xe0' + b'0' * 16
        self.assertEqual(self.docs.import_asset(md['id'], 'photo.JPG', io.BytesIO(jpg), len(jpg))['path'], 'figures/photo.JPG')
        pdf = b'%PDF-1.4\n%%EOF\n'
        for name, data in [('x.pdf', pdf), ('x.png', pdf), ('x.svg', b'<svg/>'), ('x.jpg', png)]:
            with self.subTest(markdown=name), self.assertRaises(ValueError):
                self.docs.import_asset(md['id'], name, io.BytesIO(data), len(data))
        self.assertEqual(self.docs.import_asset(tex['id'], 'x.pdf', io.BytesIO(pdf), len(pdf))['path'], 'figures/x.pdf')  # LaTeX keeps PDF figures

    def test_figure_bytes_for_the_markdown_preview(self):
        """D395: POST /api/documents/figure answers the sniffed type and the bytes of a PNG or JPEG of the document, nothing else."""
        md, other = create(self.docs), create(self.docs)
        png = b'\x89PNG\r\n\x1a\n' + bytes(range(40))
        jpg = b'\xff\xd8\xff\xe0' + bytes(range(40))
        a = self.docs.import_bytes(md['id'], 'a.png', png)['path']
        b = self.docs.import_bytes(md['id'], 'b.jpeg', jpg)['path']
        self.assertEqual(self.docs.figure({'id': md['id'], 'path': a}), ('image/png', png))
        self.assertEqual(self.docs.figure({'id': md['id'], 'path': b}), ('image/jpeg', jpg))
        folder = Path(self.temp.name) / 'private' / 'documents' / md['id']
        (folder / 'figures' / 'fake.png').write_bytes(b'<script>alert(1)</script>')  # a name is not a type
        (folder / 'figures' / 'note.txt').write_bytes(b'x')
        (folder / 'figures' / 'doc.pdf').write_bytes(b'%PDF-1.4\n')
        for path in ('figures/fake.png', 'figures/note.txt', 'figures/doc.pdf', 'figures/none.png', '../a.png', 'figures/../../a.png',
                     '/etc/passwd.png', 'figures\\a.png', '', None, 5):
            with self.subTest(path=path), self.assertRaises((ValueError, KeyError)):
                self.docs.figure({'id': md['id'], 'path': path})
        with self.assertRaises(KeyError):
            self.docs.figure({'id': other['id'], 'path': a})  # another document's folder has no such file
        for bad in ({'id': md['id']}, {'id': md['id'], 'path': a, 'x': 1}, [], None):
            with self.assertRaises(ValueError):
                self.docs.figure(bad)
        link = folder / 'figures' / 'link.png'
        try:
            link.symlink_to(folder / 'figures' / 'a.png')
        except OSError:
            link = None
        if link is not None:
            with self.assertRaises(KeyError):
                self.docs.figure({'id': md['id'], 'path': 'figures/link.png'})  # never through a link

    def test_cover_is_set_replaced_and_removed_with_the_revision(self):
        doc = create(self.docs)
        self.assertIsNone(doc['cover'])
        with self.assertRaises(RevisionConflict):
            self.docs.set_cover({'id': doc['id'], 'expected': None, 'cover': COVER})
        spaced = dict(COVER, title='  Κυκλώματα \t &   Συστήματα ')
        saved = self.docs.set_cover({'id': doc['id'], 'expected': doc['revision'], 'cover': spaced})
        self.assertEqual(saved['cover'], dict(COVER, title='Κυκλώματα & Συστήματα'), 'texts are single lines')
        self.assertEqual(self.docs.list()['documents'][0]['cover'], saved['cover'])
        self.assertEqual(self.docs.files(doc['id'])['cover'], saved['cover'], 'the editor reads it with the files')
        team = self.docs.set_cover({'id': doc['id'], 'expected': saved['revision'], 'cover': dict(COVER, style='team')})
        self.assertEqual(team['cover']['style'], 'team')
        renamed = self.docs.update({'id': doc['id'], 'expected': team['revision'], 'title': 'Νέος', 'problem': ''})
        self.assertEqual(renamed['cover']['style'], 'team', 'other changes keep the cover')
        for bad in [{'cover': dict(COVER, style='x')}, {'cover': dict(COVER, accent='#fff')}, {'cover': {'title': 'x'}}, {'cover': dict(COVER, title='x' * 201)}]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.docs.set_cover({'id': doc['id'], 'expected': renamed['revision'], **bad})
        removed = self.docs.set_cover({'id': doc['id'], 'expected': renamed['revision'], 'cover': None})
        self.assertIsNone(removed['cover'])
        with self.assertRaises(KeyError):
            self.docs.set_cover({'id': 'doc-' + 'f' * 32, 'expected': None, 'cover': None})

    def test_record_saved_before_slice_3_reads_without_a_cover(self):
        import desmou.library as library_module
        from desmou.library import Library
        doc_id = 'doc-' + 'c' * 32
        (self.docs.folder / doc_id).mkdir(parents=True)
        (self.docs.folder / doc_id / 'main.md').write_text('# x\n', encoding='utf-8')
        slice2 = {'title': 'Παλιό', 'format': 'markdown', 'template': 'solution', 'main': 'main.md', 'course_id': None, 'year': '', 'period': '', 'problem': '', 'statement': None}
        with mock.patch.object(library_module, 'encode', lambda kind, eid, value: json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))):
            row = Library(self.temp.name).save('document', doc_id, slice2)
        self.assertIsNone(self.docs.list()['documents'][0]['cover'])
        saved = self.docs.set_cover({'id': doc_id, 'expected': row.revision, 'cover': COVER})
        self.assertEqual(Library(self.temp.name).get('document', doc_id).value['cover']['title'], COVER['title'])
        self.assertEqual(saved['statement'], None)

    def test_update_and_delete_need_the_current_revision(self):
        doc = create(self.docs)
        with self.assertRaises(RevisionConflict):
            self.docs.update({'id': doc['id'], 'expected': None, 'title': 'Νέος', 'problem': ''})
        renamed = self.docs.update({'id': doc['id'], 'expected': doc['revision'], 'title': 'Νέος τίτλος', 'problem': 'Θέμα 4'})
        self.assertEqual((renamed['title'], renamed['problem']), ('Νέος τίτλος', 'Θέμα 4'))
        with self.assertRaises(RevisionConflict):
            self.docs.delete({'id': doc['id'], 'expected': doc['revision']})
        self.docs.delete({'id': doc['id'], 'expected': renamed['revision']})
        self.assertEqual(self.docs.list()['documents'], [])
        self.assertEqual([p.name for p in (Path(self.temp.name) / 'private' / 'documents').iterdir()], [])


def fake_katex():
    files = {'package/LICENSE': b'MIT', 'package/dist/katex.min.js': b'var katex={};', 'package/dist/katex.min.css': b'.katex{}',
             'package/dist/katex.js': b'not kept'}
    files.update({'package/dist/fonts/KaTeX_Main-Regular.woff2': b'wOF2main', 'package/dist/fonts/KaTeX_Main-Regular.woff': b'woff'})
    raw = io.BytesIO()
    with tarfile.open(fileobj=raw, mode='w:gz') as archive:
        for name, data in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            archive.addfile(info, io.BytesIO(data))
    return raw.getvalue()


class Response(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


class PinnedAssets(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.katex = fake_katex()
        self.thesis = {'main.tex': b'\\documentclass{article}\n', 'figures/a.png': b'\x89PNG'}
        self.patches = [mock.patch.object(assets_module, 'KATEX_SIZE', len(self.katex)),
                        mock.patch.object(assets_module, 'KATEX_INTEGRITY', 'sha512-' + base64.b64encode(hashlib.sha512(self.katex).digest()).decode()),
                        mock.patch.object(assets_module, 'KATEX_FILES', 4),
                        mock.patch.object(assets_module, 'THESIS_FILES', {k: (git_blob_sha1(v), len(v)) for k, v in self.thesis.items()})]
        for p in self.patches:
            p.start()
        self.urls = []

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.temp.cleanup()

    def opener(self, url, timeout):
        self.urls.append(url)
        if url == assets_module.KATEX_URL:
            return Response(self.katex)
        return Response(self.thesis[url[len(assets_module.THESIS_BASE):]])

    def test_install_verifies_digests_and_reads_recheck_them(self):
        assets = Assets(self.temp.name, opener=self.opener)
        self.assertEqual((assets.status()['katex']['installed'], assets.status()['thesis']['installed']), (False, False))
        with self.assertRaises(KeyError):
            assets.katex_file('katex.min.js')
        assets.install()
        self.assertEqual((assets.status()['katex']['installed'], assets.status()['thesis']['installed']), (True, True))
        self.assertEqual(assets.katex_file('katex.min.js'), b'var katex={};')
        self.assertEqual(assets.katex_file('fonts/KaTeX_Main-Regular.woff2'), b'wOF2main')
        for name in ['katex.js', 'fonts/KaTeX_Main-Regular.woff', '../MANIFEST.json', 'LICENSE']:
            with self.subTest(name=name), self.assertRaises(KeyError):
                assets.katex_file(name)
        self.assertEqual(assets.thesis_files(), self.thesis)
        self.assertTrue(all(u.startswith('https://registry.npmjs.org/') or u.startswith('https://raw.githubusercontent.com/') for u in self.urls))
        # A changed installed file is refused on read.
        (assets.katex_dir / 'katex.min.css').write_bytes(b'changed')
        with self.assertRaises(KeyError):
            Assets(self.temp.name).katex_file('katex.min.css')
        (assets.thesis_dir / 'main.tex').write_bytes(b'changed')
        with self.assertRaises(KeyError):
            assets.thesis_files()

    def test_install_refuses_altered_downloads(self):
        self.katex = self.katex[:-1] + bytes([self.katex[-1] ^ 1])
        with self.assertRaises(ValueError):
            Assets(self.temp.name, opener=self.opener).install()
        self.katex = fake_katex()
        self.thesis['main.tex'] = b'\\documentclass{book}\n'  # same size, other bytes
        assets = Assets(self.temp.name, opener=self.opener)
        with self.assertRaises(ValueError):
            assets.install()
        self.assertFalse(assets.thesis_installed())

    def test_thesis_project_copies_the_installed_template(self):
        assets = Assets(self.temp.name, opener=self.opener)
        assets.install()
        docs = Documents(self.temp.name, assets)
        doc = create(docs, format='latex', template='thesis')
        self.assertEqual([f['path'] for f in docs.files(doc['id'])['files']], ['main.tex', 'figures/a.png'])


FAKE_ENGINE = textwrap.dedent('''\
    #!{python}
    import os, sys, time
    main = sys.argv[-1]; base = main[:-4]
    text = open(main, encoding='utf-8').read()
    assert '-no-shell-escape' in sys.argv and os.environ.get('openin_any') == 'p' and os.environ.get('openout_any') == 'p'
    if 'HANG' in text:
        open(base + '.synctex(busy)', 'w').write('partial')  # as a real engine stopped mid-write
        time.sleep(60)
    if 'FLOOD' in text:
        for _ in range(200000): print('x' * 100)
    if 'BOMB' in text:  # an endless \\message loop: the log grows until DesMou stops the pass
        with open(base + '.log', 'w') as log:
            log.write('This is XeTeX\\n')
            while True: log.write('a' * 65536); log.flush()
    if 'FAIL' in text:
        open(base + '.log', 'w').write('This is XeTeX\\n./main.tex:3: Undefined control sequence.\\nl.3 \\\\FAIL\\n\\n')
        sys.exit(1)
    count = int(open(base + '.aux').read() or 0) if os.path.exists(base + '.aux') else 0
    open(base + '.aux', 'w').write(str(min(count + 1, 1)))
    open(base + '.log', 'w').write('This is XeTeX\\n' + ('LaTeX Warning: Label(s) may have changed. Rerun\\n' if count < 1 else ''))
    open(base + '.pdf', 'wb').write(open(os.environ['FAKE_PDF'], 'rb').read())
''')


@unittest.skipUnless(POSIX, 'fake engine script needs a POSIX shebang')
class Runner(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        engine = root / 'fake-xelatex'
        engine.write_text(FAKE_ENGINE.replace('{python}', sys.executable))
        engine.chmod(0o700)
        from tests.test_pdf_preview import fixture
        self.pdf = fixture()
        (root / 'fixture.pdf').write_bytes(self.pdf)
        os.environ['FAKE_PDF'] = str(root / 'fixture.pdf')
        tex = {'engines': {'xelatex': str(engine)}, 'bibtex': None, 'distribution': 'TeX Live 2099'}
        self.runner = LatexRunner(detect=lambda: tex)
        self.docs = Documents(root / 'data')
        self.doc = create(self.docs, format='latex')
        self.folder, self.main = self.docs.compile_target(self.doc['id'])

    def tearDown(self):
        os.environ.pop('FAKE_PDF', None)
        self.temp.cleanup()

    def set_source(self, text):
        current = self.docs.read({'id': self.doc['id'], 'path': 'main.tex'})
        self.docs.write({'id': self.doc['id'], 'path': 'main.tex', 'content': text, 'base': current['sha256']})

    def compile(self, **kw):
        self.runner.start(self.doc['id'], self.folder, self.main, 'xelatex', **kw)
        wait(self.runner)
        return self.runner.status(self.doc['id'])['result']

    def test_passes_rerun_and_keep_the_last_good_pdf(self):
        result = self.compile()
        self.assertTrue(result['ok'], result)
        self.assertEqual(result['steps'], ['XeLaTeX', 'XeLaTeX'])  # rerun once for the label warning
        self.assertEqual(result['pdf'], sha(self.pdf))
        self.assertEqual(self.docs.pdf({'doc': self.doc['id'], 'pdf': result['pdf'], 'name': 'x.pdf'}), self.pdf)
        if POSIX:
            self.assertEqual(stat.S_IMODE((self.folder / '.desmou' / 'last.pdf').stat().st_mode), 0o600)
        self.set_source('\\documentclass{article}\nFAIL\n')
        failed = self.compile()
        self.assertFalse(failed['ok'])
        self.assertEqual((failed['errors'][0]['file'], failed['errors'][0]['line']), ('main.tex', 3))
        self.assertIn('Unknown command', failed['errors'][0]['hint']['en'])
        self.assertIsNone(failed['pdf'])
        self.assertEqual(self.docs.pdf({'doc': self.doc['id'], 'pdf': result['pdf'], 'name': 'x.pdf'}), self.pdf)  # still the last good one
        with self.assertRaises(KeyError):
            self.docs.pdf({'doc': self.doc['id'], 'pdf': '0' * 64, 'name': 'x.pdf'})
        self.assertEqual(sorted(p.name for p in (self.folder / '.desmou').iterdir()), ['last.pdf'])

    def test_one_compile_at_a_time_cancel_and_bounded_output(self):
        self.set_source('HANG')
        job = self.runner.start(self.doc['id'], self.folder, self.main, 'xelatex')
        from desmou.documents.latex import Busy
        with self.assertRaises(Busy):
            self.runner.start(self.doc['id'], self.folder, self.main, 'xelatex')
        time.sleep(0.3)
        t0 = time.monotonic()
        self.assertEqual(self.runner.cancel('other'), {'cancelled': False})
        self.assertEqual(self.runner.cancel(job['id']), {'cancelled': True})
        wait(self.runner)
        self.assertLess(time.monotonic() - t0, 5)
        result = self.runner.status(self.doc['id'])['result']
        self.assertEqual(result['errors'][0]['message'], 'cancelled')
        self.assertFalse((self.folder / 'main.synctex(busy)').exists())  # D151
        self.set_source('FLOOD')
        result = self.compile()
        self.assertTrue(result['ok'])
        self.assertLessEqual(len(result['log'].encode('utf-8')), 256 * 1024)

    def test_a_pass_that_writes_too_much_is_stopped_and_the_runner_stays_free(self):
        # D151: an endless \message/\write loop writes about 36 MiB/s with XeLaTeX.
        self.set_source('BOMB')
        t0 = time.monotonic()
        with mock.patch('desmou.documents.latex.FILES_LIMIT', 4 * 1024 * 1024), \
                mock.patch('desmou.documents.latex.WATCH_INTERVAL', 0.05):
            result = self.compile()
        self.assertLess(time.monotonic() - t0, 20)
        self.assertFalse(result['ok'])
        self.assertEqual(result['errors'][0]['message'], 'too much output')
        self.assertIn('4 MiB', result['errors'][0]['hint']['en'])
        self.assertLessEqual(len(result['log'].encode('utf-8')), 256 * 1024)
        self.assertFalse((self.folder / 'main.log').exists())  # the compile files were removed
        self.assertIsNone(self.runner.status()['running'])
        self.set_source('\\documentclass{article}\n')
        self.assertTrue(self.compile()['ok'])  # not stuck on "a compile is running"

    def test_a_cancel_while_the_pass_starts_stops_it(self):
        self.set_source('HANG')
        real = subprocess.Popen

        def popen(*a, **k):  # the cancel arrives after the cancelled check, before _proc is set
            self.runner.current['cancelled'] = True
            return real(*a, **k)
        t0 = time.monotonic()
        with mock.patch('desmou.documents.latex.subprocess.Popen', popen):
            result = self.compile()
        self.assertLess(time.monotonic() - t0, 10)  # the engine sleeps 60 s
        self.assertEqual(result['errors'][0]['message'], 'cancelled')

    def test_total_deadline_stops_a_hanging_engine(self):
        self.set_source('HANG')
        with mock.patch('desmou.documents.latex.RUN_TIMEOUT', 1), mock.patch('desmou.documents.latex.TOTAL_TIMEOUT', 1):
            result = self.compile()
        self.assertEqual(result['errors'][0]['message'], 'timed out')

    def test_unknown_or_missing_engine(self):
        with self.assertRaises(ValueError):
            self.runner.start(self.doc['id'], self.folder, self.main, 'tex --shell-escape')
        result = self.compile_engine('lualatex')
        self.assertFalse(result['ok'])
        self.assertIn('LuaLaTeX', result['errors'][0]['hint']['en'])

    def compile_engine(self, engine):
        self.runner.start(self.doc['id'], self.folder, self.main, engine)
        wait(self.runner)
        return self.runner.status(self.doc['id'])['result']


class BoundedReads(unittest.TestCase):
    """D151: the log tail and the .aux checks never read a whole file into memory."""
    def test_tail_and_contains(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'main.log'
            p.write_bytes(b'This is XeTeX\n' + b'a' * (3 * 1024 * 1024) + b'\\bibdata{refs}END')
            self.assertEqual(tail_bytes(p, 8), b'refs}END')
            self.assertEqual(len(tail_bytes(p, 512 * 1024)), 512 * 1024)
            self.assertTrue(contains(p, b'\\bibdata'))
            self.assertFalse(contains(p, b'\\citation'))
            q = Path(d) / 'split.aux'  # the needle across a chunk boundary
            q.write_bytes(b'x' * (1024 * 1024 - 3) + b'\\bibdata')
            self.assertTrue(contains(q, b'\\bibdata'))


class LogReading(unittest.TestCase):
    def test_errors_with_file_line_context_and_hints(self):
        log = ('This is XeTeX\n./chapters/one.tex:12: Undefined control sequence.\nl.12 \\foo\n             bar\n\n'
               "! LaTeX Error: File `beramono.sty' not found.\n\nType X to quit\n\nl.7 \\usepackage{beramono}\n\n! Emergency stop.\n")
        errors = parse_log(log)
        self.assertEqual(len(errors), 2)
        self.assertEqual((errors[0]['file'], errors[0]['line'], errors[0]['context']), ('chapters/one.tex', 12, '\\foo bar'))
        self.assertIn('beramono', errors[1]['hint']['el'])
        self.assertIn('tlmgr install beramono', errors[1]['hint']['en'])
        self.assertTrue(all('Emergency' not in e['message'] for e in errors))
        self.assertIn('Clean compile', parse_log('main.aux:3: Undefined control sequence.\n')[0]['hint']['en'])
        mono = parse_log('! Package polyglossia Error: The current latin monospace font does not contain\nthe "Greek" script!\n')[0]['hint']
        self.assertIn('greekfonttt', mono['en'])
        self.assertIn('ελληνικά', mono['el'])


@unittest.skipUnless(HAS_XELATEX and POSIX, 'needs XeLaTeX (TeX Live)')
class RealTeX(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.docs = Documents(self.temp.name)
        self.runner = LatexRunner()

    def tearDown(self):
        self.temp.cleanup()

    def test_solution_template_compiles_and_absolute_reads_are_refused(self):
        tex = find_tex()
        self.assertIn('xelatex', tex['engines'])
        for lang in ('el', 'en'):
            doc = create(self.docs, format='latex', lang=lang)
            folder, main = self.docs.compile_target(doc['id'])
            self.runner.start(doc['id'], folder, main, 'xelatex')
            wait(self.runner)
            result = self.runner.status(doc['id'])['result']
            self.assertTrue(result['ok'], result['errors'])
            self.assertTrue(self.docs.pdf({'doc': doc['id'], 'pdf': result['pdf'], 'name': 'x.pdf'}).startswith(b'%PDF-'))
        if tex['distribution'].startswith('TeX Live') and Path('/etc/hostname').exists():
            current = self.docs.read({'id': doc['id'], 'path': 'main.tex'})
            self.docs.write({'id': doc['id'], 'path': 'main.tex', 'content': current['content'].replace('\\end{document}', '\\input{/etc/hostname}\n\\end{document}'),
                             'base': current['sha256']})
            self.runner.start(doc['id'], folder, main, 'xelatex')
            wait(self.runner)
            result = self.runner.status(doc['id'])['result']
            self.assertFalse(result['ok'])  # kpathsea paranoid mode: no absolute paths
            self.assertIn('not found', result['errors'][0]['message'])


    def test_monospaced_text_compiles_in_both_languages(self):
        # D158 (property check of the export): \texttt and verbatim did not compile in a Greek
        # solution (the default monospaced font has no Greek), nor \emph{\texttt{…}} in the export.
        code = ('Κώδικας \\texttt{x = α + 1} και \\emph{\\texttt{πλάγιο}} \\textbf{\\texttt{έντονο}}.\n'
                '\\begin{verbatim}\nfor (i = 0; i < n; i++)  // σχόλιο\n\\end{verbatim}\n\\end{document}')
        engines = [e for e in ('xelatex', 'lualatex', 'pdflatex') if e in find_tex()['engines']]
        if shutil.which('kpsewhich') and not subprocess.run(['kpsewhich', 'luaotfload-main.lua'], capture_output=True, text=True).stdout.strip():
            engines = [e for e in engines if e != 'lualatex']  # an incomplete LuaTeX: no fontspec at all
        for lang in ('el', 'en'):
            for engine in engines:
                with self.subTest(lang=lang, engine=engine):
                    doc = create(self.docs, format='latex', lang=lang)
                    current = self.docs.read({'id': doc['id'], 'path': 'main.tex'})
                    text = current['content'].replace('\\end{document}', code if engine != 'pdflatex' else code.replace('α', 'a').replace('πλάγιο', 'it').replace('έντονο', 'bf').replace('σχόλιο', 'c'))
                    self.docs.write({'id': doc['id'], 'path': 'main.tex', 'content': text, 'base': current['sha256']})
                    folder, main = self.docs.compile_target(doc['id'])
                    self.runner.start(doc['id'], folder, main, engine)
                    wait(self.runner)
                    result = self.runner.status(doc['id'])['result']
                    self.assertTrue(result['ok'], result['errors'])
                    self.assertFalse([w for w in result['warnings'] if 'Missing character' in w], result['warnings'])

    @unittest.skipUnless(NODE, 'Node.js is needed for the cover block of web/doctools.js')
    def test_cover_block_compiles(self):
        """The titlepage of the cover tool (both styles, text with TeX specials) in the
        solution template, with XeLaTeX and, where installed, pdfLaTeX (babel/LGR)."""
        tex = find_tex()
        engines = [e for e in ('xelatex', 'pdflatex') if e in tex['engines']]
        nasty = dict(COVER, title='Σήματα & Συστήματα_1: 50% {x} #2 $5 ~ ^', author='Ά. Ελληνικά-Λατινικά (A. Latin)')
        for lang, style in (('el', 'plain'), ('el', 'team'), ('en', 'team')):
            doc = create(self.docs, format='latex', lang=lang)
            current = self.docs.read({'id': doc['id'], 'path': 'main.tex'})
            text = cover_tex(current['content'], dict(nasty, style=style), lang)
            self.assertIn('% desmou:cover begin', text)
            self.docs.write({'id': doc['id'], 'path': 'main.tex', 'content': text, 'base': current['sha256']})
            folder, main = self.docs.compile_target(doc['id'])
            for engine in engines:
                with self.subTest(lang=lang, style=style, engine=engine):
                    self.runner.start(doc['id'], folder, main, engine, True)
                    wait(self.runner)
                    result = self.runner.status(doc['id'])['result']
                    self.assertTrue(result['ok'], result['errors'])
                    self.assertTrue(self.docs.pdf({'doc': doc['id'], 'pdf': result['pdf'], 'name': 'x.pdf'}).startswith(b'%PDF-'))
                    pages = re.findall(r'Output written on \S+ \((\d+) pages?', result['log'])
                    self.assertTrue(pages and int(pages[-1]) == 2, ('cover page + solution page', pages))


class HTTP(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.server = Server(self.temp.name)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.auth = {'X-DesMou-Session': self.server.secret}
        self.write = {**self.auth, 'Origin': self.server.origin, 'Content-Type': 'application/json'}

    def tearDown(self):
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()
        self.server.scheduler.close()
        self.temp.cleanup()

    def req(self, path, method='GET', body=None, headers=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=10)
        try:
            conn.request(method, path, body=body, headers=headers or {})
            response = conn.getresponse()
            raw = response.read()
            self.last_headers = dict(response.getheaders())
            return response.status, (json.loads(raw) if response.getheader('Content-Type', '').startswith('application/json') else raw)
        finally:
            conn.close()

    def post(self, path, body):
        return self.req(path, 'POST', json.dumps(body, ensure_ascii=False).encode('utf-8'), self.write)

    def test_listing_while_probing_tex(self):
        with self.server.tex_probe_slot:
            self.assertEqual(self.req('/api/documents', headers=self.auth)[0], 200)

    def test_document_routes(self):
        self.assertEqual(self.req('/api/documents')[0], 403)  # no session
        create_body = {'title': 'Λύση', 'format': 'markdown', 'template': 'solution', 'course_id': COURSE, 'course_title': 'Κυκλώματα',
                       'year': '', 'period': '', 'exam_label': '', 'problem': '', 'lang': 'el'}
        self.assertEqual(self.req('/api/documents/create', 'POST', json.dumps(create_body), {**self.auth, 'Content-Type': 'application/json'})[0], 403)  # no Origin
        self.assertEqual(self.req('/api/documents/create', 'POST', '{"title":1,"title":2}', self.write)[0], 400)
        status, doc = self.post('/api/documents/create', create_body)
        self.assertEqual(status, 200)
        self.assertIn("font-src 'self'", self.last_headers['Content-Security-Policy'])
        status, listing = self.req('/api/documents', headers=self.auth)
        self.assertEqual((status, [d['id'] for d in listing['documents']]), (200, [doc['id']]))
        status, info = self.post('/api/documents/files', {'id': doc['id']})
        self.assertEqual([f['path'] for f in info['files']], ['main.md'])
        status, current = self.post('/api/documents/read', {'id': doc['id'], 'path': 'main.md'})
        self.assertEqual(status, 200)
        big = 'α' * (MAX_TEXT // 2)  # 1 MiB of UTF-8, larger than 16 KiB of JSON
        status, saved = self.post('/api/documents/write', {'id': doc['id'], 'path': 'main.md', 'content': big, 'base': current['sha256']})
        self.assertEqual(status, 200)
        self.assertEqual(self.post('/api/documents/write', {'id': doc['id'], 'path': 'main.md', 'content': 'x', 'base': current['sha256']})[0], 409)
        self.assertEqual(self.post('/api/documents/write', {'id': doc['id'], 'path': 'main.md', 'content': big + 'α', 'base': saved['sha256']})[0], 413)
        self.assertEqual(self.post('/api/documents/read', {'id': doc['id'], 'path': '../x'})[0], 400)
        self.assertEqual(self.post('/api/documents/read', {'id': 'doc-' + '0' * 32, 'path': 'main.md'})[0], 404)
        self.assertEqual(self.post('/api/documents/compile', {'id': doc['id'], 'engine': 'xelatex', 'clean': False})[0], 400)  # Markdown
        status, tex = self.req('/api/tex', headers=self.auth)
        self.assertEqual((status, sorted(tex)), (200, ['assets', 'compile', 'tex']))
        self.assertEqual(tex['assets']['katex']['installed'], False)
        self.assertEqual(self.req('/vendor/katex/katex.min.js')[0], 404)  # not installed
        self.assertEqual(self.req('/vendor/katex/../library.sqlite3')[0], 404)
        opened = []
        self.server.opener = opened.append
        self.assertEqual(self.post('/api/open-guide', {'key': 'miktex'}), (200, {'opened': True}))
        self.assertEqual(self.post('/api/open-guide', {'key': 'https://evil.example.org/'})[0], 400)
        for _ in range(50):
            if not opened:
                time.sleep(0.02)
        self.assertEqual(opened, ['https://miktex.org/download'])
        status, doc2 = self.post('/api/documents/create', dict(create_body, format='latex'))
        png = b'\x89PNG\r\n\x1a\n' + b'0' * 16
        headers = {**self.auth, 'Origin': self.server.origin, 'Content-Type': 'application/octet-stream', 'X-DesMou-Name': quote('σχήμα.png', safe=''), 'X-DesMou-Document': doc2['id']}
        status, added = self.req('/api/documents/import', 'POST', png, headers)
        self.assertEqual((status, added['path']), (200, 'figures/σχήμα.png'))
        self.assertEqual(self.req('/api/documents/import', 'POST', png, {**headers, 'Origin': 'https://evil.example.org'})[0], 403)
        self.assertEqual(self.req('/api/documents/import', 'POST', b'MZ', {**headers, 'X-DesMou-Name': 'x.png'})[0], 400)
        # D395: a figure of a Markdown solution is drawn by its preview from this route (PNG/JPEG, the sniffed type, no cache).
        mheaders = {**headers, 'X-DesMou-Document': doc['id']}
        self.assertEqual(self.req('/api/documents/import', 'POST', png, mheaders)[1]['path'], 'figures/σχήμα.png')
        status, raw = self.post('/api/documents/figure', {'id': doc['id'], 'path': 'figures/σχήμα.png'})
        self.assertEqual((status, raw), (200, png))
        self.assertEqual((self.last_headers['Content-Type'], self.last_headers['Cache-Control'], self.last_headers['X-Content-Type-Options']),
                         ('image/png', 'no-store', 'nosniff'))
        self.assertEqual(self.req('/api/documents/figure', 'POST', json.dumps({'id': doc['id'], 'path': 'figures/σχήμα.png'}), {**self.auth, 'Content-Type': 'application/json'})[0], 403)  # no Origin
        self.assertEqual(self.post('/api/documents/figure', {'id': doc['id'], 'path': 'figures/none.png'})[0], 404)
        self.assertEqual(self.post('/api/documents/figure', {'id': doc['id'], 'path': '../x.png'})[0], 400)
        self.assertEqual(self.post('/api/documents/figure', {'id': doc['id'], 'path': 'main.md'})[0], 400)
        self.assertEqual(self.post('/api/documents/figure', {'id': doc['id']})[0], 400)
        self.assertEqual(self.post('/api/documents/delete', {'id': doc['id'], 'expected': None})[0], 409)
        self.assertEqual(self.post('/api/documents/delete', {'id': doc['id'], 'expected': doc['revision']})[0], 200)

    def test_cover_route(self):
        status, doc = self.post('/api/documents/create', {'title': 'Λύση', 'format': 'markdown', 'template': 'solution', 'course_id': COURSE, 'course_title': 'Κυκλώματα',
                                                          'year': '2024', 'period': 'feb', 'exam_label': 'Φεβρουάριος 2024', 'problem': '', 'lang': 'el'})
        self.assertEqual(status, 200)
        status, saved = self.post('/api/documents/cover', {'id': doc['id'], 'expected': doc['revision'], 'cover': COVER})
        self.assertEqual((status, saved['cover']), (200, COVER))
        self.assertEqual(self.post('/api/documents/cover', {'id': doc['id'], 'expected': doc['revision'], 'cover': None})[0], 409, 'stale revision')
        self.assertEqual(self.post('/api/documents/cover', {'id': doc['id'], 'expected': saved['revision'], 'cover': dict(COVER, accent='url(x)')})[0], 400)
        self.assertEqual(self.post('/api/documents/cover', {'id': doc['id'], 'expected': saved['revision']})[0], 400)
        self.assertEqual(self.post('/api/documents/cover', {'id': 'doc-' + 'f' * 32, 'expected': None, 'cover': None})[0], 404)
        no_origin = {k: v for k, v in self.write.items() if k != 'Origin'}
        body = json.dumps({'id': doc['id'], 'expected': saved['revision'], 'cover': None}).encode()
        self.assertEqual(self.req('/api/documents/cover', 'POST', body, no_origin)[0], 403)
        self.assertEqual(self.post('/api/documents/cover', {'id': doc['id'], 'expected': saved['revision'], 'cover': None})[1]['cover'], None)

    def test_katex_assets_and_document_pdf_preview(self):
        assets = self.server.doc_assets
        assets.katex_dir.mkdir(parents=True)
        (assets.katex_dir / 'fonts').mkdir()
        files = {'katex.min.js': b'var katex={};', 'katex.min.css': b'.katex{}', 'fonts/KaTeX_Main-Regular.woff2': b'wOF2', 'LICENSE': b'MIT'}
        for name, data in files.items():
            (assets.katex_dir / name).write_bytes(data)
        (assets.katex_dir / 'MANIFEST.json').write_text(json.dumps({k: sha(v) for k, v in files.items()}))
        status, body = self.req('/vendor/katex/katex.min.js')
        self.assertEqual((status, body, self.last_headers['Content-Type']), (200, b'var katex={};', 'text/javascript; charset=utf-8'))
        self.assertEqual(self.req('/vendor/katex/fonts/KaTeX_Main-Regular.woff2')[1], b'wOF2')
        self.assertEqual(self.last_headers['Content-Type'], 'font/woff2')
        self.assertEqual(self.req('/vendor/katex/LICENSE')[0], 404)
        self.assertEqual(self.req('/vendor/katex/katex.min.js', headers={'Origin': 'https://evil.example.org'})[0], 403)
        from tests.test_pdf_preview import fixture
        data = fixture()
        doc = self.server.documents.create({'title': 'Λύση', 'format': 'latex', 'template': 'solution', 'course_id': None, 'course_title': '',
                                            'year': '', 'period': '', 'exam_label': '', 'problem': '', 'lang': 'el'})
        keep = Path(self.temp.name) / 'private' / 'documents' / doc['id'] / '.desmou'
        keep.mkdir()
        (keep / 'last.pdf').write_bytes(data)
        ref = {'doc': doc['id'], 'pdf': sha(data), 'name': 'Λύση.pdf'}
        if sys.platform == 'linux' and importlib.util.find_spec('pypdfium2') and importlib.util.find_spec('PIL'):
            status, png = self.req('/api/pdf-preview', 'POST', json.dumps({'ref': ref, 'page': 1, 'zoom': 100}), self.write)
            self.assertEqual(status, 200)
            self.assertTrue(png.startswith(b'\x89PNG'))
        self.assertEqual(self.req('/api/pdf-preview', 'POST', json.dumps({'ref': dict(ref, pdf='0' * 64), 'page': 1, 'zoom': 100}), self.write)[0], 404)
        self.assertEqual(self.req('/api/pdf-preview', 'POST', json.dumps({'ref': dict(ref, doc='doc-x'), 'page': 1, 'zoom': 100}), self.write)[0], 400)
        # USER D173 (D176): a renderer that is not installed is named in the 503; other failures stay generic.
        from unittest.mock import patch
        body = json.dumps({'ref': ref, 'page': 1, 'zoom': 110})  # not in the raster cache
        with patch('desmou.api.pdf_http.render', side_effect=OSError('pinned WASM renderer asset unavailable')):
            for missing in ('runtime_asset', 'asset', 'seccomp'):
                with patch('desmou.api.pdf_http.renderer_missing', return_value=missing):
                    status, answer = self.req('/api/pdf-preview', 'POST', body, self.write)
                    self.assertEqual((status, answer), (503, {'error': 'request rejected', 'renderer': missing}))
            with patch('desmou.api.pdf_http.renderer_missing', return_value=None):
                status, answer = self.req('/api/pdf-preview', 'POST', body, self.write)
                self.assertEqual((status, answer), (503, {'error': 'request rejected'}))


if __name__ == '__main__':
    unittest.main()
