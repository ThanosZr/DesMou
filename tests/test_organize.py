"""T007 slice 4 (D122–D124): private organization of the exam files and the course folders.

Synthetic seeded snapshot (tools.synthetic_cache: synthetic PDFs, no upstream bytes); the file
manager is replaced by a recorder, nothing is opened.
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

from desmou.core.organize import validate
from desmou.api.organize import CourseFolders, OrganizeAPI, course_folders, overlay, safe_name, unique
from desmou.library import Library, RevisionConflict

BLOB = 'a' * 40


def item(**kw):
    value = {'path': '1o_Εξάμηνο/Course/2024/ΚΑΝ/x.pdf', 'blob': BLOB, 'name': None, 'course_id': None, 'year': None, 'period': None}
    value.update(kw)
    return value


class Record(unittest.TestCase):
    def test_valid_items(self):
        for i in (item(name='Θέμα 1 Φεβρουάριος 2024.pdf'), item(course_id='ntua-ece:course:3008'), item(year=2023),
                  item(period='ΕΠΑΝ'), item(name='a.pdf', course_id='unresolved:x', year=2026, period='ΚΑΝ')):
            validate({'schema_version': 1, 'items': [i]})
        validate({'schema_version': 1, 'items': []})

    def test_invalid_items(self):
        bad = [item(), item(name='a/b.pdf'), item(name='..'), item(name='.hidden'), item(name='CON'), item(name='nul.txt'),
               item(name='a:b'), item(name='x' * 201), item(name=' a.pdf'), item(name='a.'), item(course_id='bad id'),
               item(year=1800), item(year=True), item(year='2024'), item(period='winter'), item(blob='b' * 39, name='a.pdf'),
               item(path='../x', name='a.pdf'), item(path='x', name='a.pdf'), item(path='a//b', name='a.pdf'), item(name='a\x01.pdf')]
        for i in bad:
            with self.assertRaises(ValueError, msg=repr(i)):
                validate({'schema_version': 1, 'items': [i]})
        with self.assertRaises(ValueError):
            validate({'schema_version': 1, 'items': [item(year=2020), item(year=2021)]})  # one item per path
        with self.assertRaises(ValueError):
            validate({'schema_version': 2, 'items': []})
        with self.assertRaises(ValueError):
            validate({'schema_version': 1, 'items': [item(year=2020)] * 5001})

    def test_revisions(self):
        with tempfile.TemporaryDirectory() as root:
            api = OrganizeAPI(root)
            self.assertEqual(api.read(), {'value': {'schema_version': 1, 'items': []}, 'revision': None})
            first = api.write({'expected': None, 'value': {'schema_version': 1, 'items': [item(year=2020)]}})
            with self.assertRaises(RevisionConflict):
                api.write({'expected': None, 'value': {'schema_version': 1, 'items': []}})
            api.write({'expected': first['revision'], 'value': {'schema_version': 1, 'items': []}})
            self.assertEqual(api.read()['value']['items'], [])
            with self.assertRaises(ValueError):
                api.write({'expected': None, 'value': {'schema_version': 1, 'items': [item()]}})
            with self.assertRaises(ValueError):
                Library(root).save('organize', 'other', {'schema_version': 1, 'items': []})


class Helpers(unittest.TestCase):
    def test_safe_names(self):
        self.assertEqual(safe_name('Σήματα / Συστήματα: Θέμα?'), 'Σήματα Συστήματα Θέμα')
        self.assertEqual(safe_name('CON'), '_CON')
        self.assertEqual(safe_name('aux.pdf'), '_aux.pdf')
        self.assertEqual(safe_name('.git'), 'git')  # no hidden names
        self.assertEqual(safe_name('...'), '_')
        self.assertEqual(safe_name('a' * 200 + '.pdf', 80), 'a' * 76 + '.pdf')
        self.assertEqual(safe_name('Έξοδος'), 'Έξοδος')  # NFC
        for name in ('Σήματα / Συστήματα: Θέμα?', 'a' * 200 + '.pdf', 'x. y .', 'COM1.tex'):
            once = safe_name(name, 80)
            self.assertEqual(safe_name(once, 200, once), once, 'a safe name stays as it is')
        used = set()
        self.assertEqual([unique(n, used) for n in ('a.pdf', 'A.pdf', 'a.pdf', 'b')], ['a.pdf', 'A (2).pdf', 'a (3).pdf', 'b'])

    def test_overlay(self):
        arts = [{'path': 'p/1/2024/ΚΑΝ/a.pdf', 'blob': BLOB, 'course_id': 'c1', 'year': 2024, 'raw_period': 'ΚΑΝ'},
                {'path': 'p/1/2024/ΚΑΝ/b.pdf', 'blob': BLOB, 'course_id': 'c1', 'year': 2024, 'raw_period': 'ΚΑΝ'}]
        out = overlay(arts, [item(path='p/1/2024/ΚΑΝ/a.pdf', name='Θέμα.pdf', course_id='c2', year=2023, period='ΕΠΑΝ'),
                             item(path='p/1/2024/ΚΑΝ/b.pdf', blob='b' * 40, year=2024)])
        a, b = out['p/1/2024/ΚΑΝ/a.pdf'], out['p/1/2024/ΚΑΝ/b.pdf']
        self.assertEqual((a['name'], a['course_id'], a['year'], a['raw_period'], a['changed'], a['stale']),
                         ('Θέμα.pdf', 'c2', 2023, 'ΕΠΑΝ', ['name', 'course_id', 'year', 'period'], False))
        self.assertEqual((b['name'], b['changed'], b['stale']), ('b.pdf', [], True), 'same value is no change; another blob is stale')
        self.assertEqual(arts[0]['course_id'], 'c1', 'the snapshot rows are not changed')

    def test_course_folders_are_unique(self):
        courses = [{'id': 'a', 'title': 'Σήματα', 'semesters': [3]}, {'id': 'b', 'title': 'σήματα', 'semesters': [3, 5]},
                   {'id': 'c', 'title': 'Σήματα', 'semesters': [4]}, {'id': 'd', 'title': 'X/Y', 'semesters': []}]
        self.assertEqual(course_folders(courses), {'a': '3ο εξάμηνο/Σήματα', 'b': '3ο εξάμηνο/σήματα (2)',
                                                   'c': '4ο εξάμηνο/Σήματα', 'd': 'Χωρίς εξάμηνο/X Y'})


class Folders(unittest.TestCase):
    def setUp(self):
        from desmou.api.server import Server
        from tools.synthetic_cache import seed
        self.temp = tempfile.TemporaryDirectory()
        self.root = self.temp.name
        self.refs = seed(self.root)  # alpha, beta cached; missing not cached
        self.server = Server(self.root)
        self.opened = []
        self.server.inbox.revealer = self.opened.append
        self.links = []
        self.server.opener = self.links.append  # never a real browser
        self.folders = self.server.folders
        from desmou.api.workspace import read_catalogue
        cat = read_catalogue(self.root)
        self.cat = cat
        self.course = next(a['course_id'] for a in cat['artifacts'] if a['path'] == self.refs[0]['path'])
        self.other = next(c['id'] for c in cat['courses'] if c['title'] == 'Γραμμική Άλγεβρα')

    def tearDown(self):
        self.server.server_close()
        self.server.scheduler.close()
        self.temp.cleanup()

    def files(self):
        base = Path(self.root) / 'Μαθήματα'
        return sorted(p.relative_to(base).as_posix() for p in base.rglob('*') if p.is_file())  # '/' on Windows too (D130)

    def test_build_copy_rename_move_and_ownership(self):
        report = self.folders.build()
        top = report['folders'][self.course]
        self.assertEqual(report['uncached'], 1)
        self.assertEqual(self.files(), ['.desmou-folders.json', top + '/Repo.md', top + '/Θέματα/2026/ΚΑΝ/alpha.pdf',
                                        top + '/Θέματα/2026/ΚΑΝ/beta.pdf', 'README.txt'])
        base = Path(self.root) / 'Μαθήματα'
        from desmou.sync import PublicCache
        self.assertEqual((base / top / 'Θέματα/2026/ΚΑΝ/alpha.pdf').read_bytes(), PublicCache(self.root).get(self.refs[0]['blob']))
        repo = (base / top / 'Repo.md').read_text(encoding='utf-8')
        self.assertIn('missing.pdf', repo)
        self.assertIn('όχι (κατέβασέ το', repo)
        # The person's own file and an edited generated file are never touched.
        (base / top / 'δικό μου.txt').write_text('mine', encoding='utf-8')
        (base / top / 'Θέματα/2026/ΚΑΝ/beta.pdf').write_bytes(b'edited by hand')
        # Rename alpha, move it to another course and year.
        self.server.organize.write({'expected': None, 'value': {'schema_version': 1, 'items': [
            {'path': self.refs[0]['path'], 'blob': self.refs[0]['blob'], 'name': 'Θέμα Φεβ.pdf', 'course_id': self.other, 'year': 2025, 'period': 'ΕΠΑΝ'}]}})
        report = self.folders.build()
        other = report['folders'][self.other]
        files = self.files()
        self.assertIn(other + '/Θέματα/2025/ΕΠΑΝ/Θέμα Φεβ.pdf', files)
        self.assertNotIn(top + '/Θέματα/2026/ΚΑΝ/alpha.pdf', files, 'the old copy is removed')
        self.assertIn(top + '/δικό μου.txt', files)
        self.assertEqual((base / top / 'Θέματα/2026/ΚΑΝ/beta.pdf').read_bytes(), b'edited by hand')
        self.assertIn(top + '/Θέματα/2026/ΚΑΝ/beta.pdf', report['kept'])
        self.assertIn('name, course_id, year, period', (base / other / 'Repo.md').read_text(encoding='utf-8'))
        manifest = json.loads((base / '.desmou-folders.json').read_text(encoding='utf-8'))['files']
        self.assertNotIn(top + '/δικό μου.txt', manifest)
        # A one-course build leaves the other courses alone.
        report = self.folders.build([self.course])
        self.assertEqual(list(report['folders']), [self.course])
        self.assertIn(other + '/Θέματα/2025/ΕΠΑΝ/Θέμα Φεβ.pdf', self.files())

    def test_documents_attachments_and_notes(self):
        doc = self.server.documents.create({'title': 'Λύση 2024', 'format': 'markdown', 'template': 'solution', 'course_id': self.other,
                                            'course_title': 'Γραμμική Άλγεβρα', 'year': '2024', 'period': 'winter', 'exam_label': '', 'problem': '', 'lang': 'el'})
        Library(self.root).save('note', 'note:' + 'b' * 32, {'course_id': self.other, 'text': 'Επανάληψη ιδιοτιμών'})
        report = self.folders.build([self.other])
        top = report['folders'][self.other]
        files = self.files()
        self.assertIn(top + '/Λύσεις/Λύση 2024/main.md', files)
        self.assertIn(top + '/Σημειώσεις.md', files)
        base = Path(self.root) / 'Μαθήματα'
        self.assertIn('Επανάληψη ιδιοτιμών', (base / top / 'Σημειώσεις.md').read_text(encoding='utf-8'))
        self.assertEqual((base / top / 'Λύσεις/Λύση 2024/main.md').read_bytes(),
                         (Path(self.root) / 'private/documents' / doc['id'] / 'main.md').read_bytes())

    def test_open_and_links(self):
        report = self.folders.open(self.course)
        self.assertEqual(self.opened, [Path(report['opened'])])
        self.assertEqual(Path(report['opened']), Path(self.root) / 'Μαθήματα' / report['folders'][self.course])  # native separators (D130)
        self.folders.open(None)
        self.assertEqual(self.opened[-1], Path(self.root) / 'Μαθήματα')
        report = self.folders.open(self.course, self.refs[1]['path'])
        self.assertEqual(self.opened[-1], Path(self.root) / 'Μαθήματα' / report['folders'][self.course] / 'Θέματα/2026/ΚΑΝ')
        with self.assertRaises(KeyError):
            self.folders.open(self.course, self.refs[2]['path'])  # not in the local cache
        with self.assertRaises(KeyError):
            self.folders.open('ntua-ece:course:does-not-exist')
        if sys.platform != 'win32':
            base = Path(self.root) / 'Μαθήματα'
            outside = Path(self.root) / 'outside'
            outside.mkdir()
            top = report['folders'][self.course].split('/')[0]
            target = base / top
            import shutil
            shutil.rmtree(target)
            os.symlink(outside, target)
            with self.assertRaises(ValueError):
                self.folders.build()
            self.assertEqual(list(outside.iterdir()), [], 'nothing written through a link')

    def test_routes(self):
        import http.client
        import threading
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        try:
            host, port = self.server.server_address[:2]
            def call(method, path, body=None, origin=True):
                c = http.client.HTTPConnection(host, port, timeout=10)
                headers = {'X-DesMou-Session': self.server.secret, 'Host': '%s:%d' % (host, port)}
                if origin:
                    headers['Origin'] = self.server.origin
                if body is not None:
                    headers['Content-Type'] = 'application/json'
                c.request(method, path, None if body is None else json.dumps(body).encode(), headers)
                r = c.getresponse()
                data = r.read()
                c.close()
                return r.status, (json.loads(data) if data and r.status == 200 else None)
            status, value = call('GET', '/api/organize')
            self.assertEqual((status, value['revision']), (200, None))
            value = {'schema_version': 1, 'items': [item(year=2020)]}
            status, saved = call('POST', '/api/organize', {'expected': None, 'value': value})
            self.assertEqual(status, 200)
            self.assertEqual(call('POST', '/api/organize', {'expected': None, 'value': value})[0], 409)
            self.assertEqual(call('POST', '/api/organize', {'expected': saved['revision'], 'value': {'schema_version': 1, 'items': [item()]}})[0], 400)
            self.assertEqual(call('POST', '/api/course-folders/open', {'course': self.course})[0], 200)
            self.assertEqual(len(self.opened), 1)
            self.assertEqual(call('POST', '/api/course-folders/build', {'course': None})[0], 200)
            self.assertEqual(call('POST', '/api/course-folders/open', {'course': 'x y'})[0], 404)
            self.assertEqual(call('POST', '/api/course-folders/open', {'course': 3})[0], 400)
            self.assertEqual(call('POST', '/api/course-folders/open', {'course': self.course, 'file': self.refs[0]['path']})[0], 200)
            self.assertEqual(call('POST', '/api/course-folders/open', {'course': self.course, 'file': self.refs[2]['path']})[0], 404)
            self.assertEqual(call('POST', '/api/course-folders/build', {'course': None}, origin=False)[0], 403)
            # D124: the pasted answer of ChatGPT becomes a Markdown solution (UTF-8, ≤ 1 MiB).
            request = {'title': 'alpha', 'course_id': self.course, 'course_title': 'X', 'year': '2026', 'period': '',
                       'exam_label': '', 'problem': '', 'lang': 'el', 'text': '> Από ChatGPT\n\n## Θέμα 1\n$x^2$\n'}
            status, doc = call('POST', '/api/documents/from-text', request)
            self.assertEqual((status, doc['format'], doc['main']), (200, 'markdown', 'main.md'))
            self.assertEqual((Path(self.root) / 'private/documents' / doc['id'] / 'main.md').read_text(encoding='utf-8'), request['text'])
            self.assertEqual(call('POST', '/api/documents/statement', {'id': doc['id'], 'expected': doc['revision'],
                                                                         'source': {'public': {'path': self.refs[0]['path'], 'blob': self.refs[0]['blob']}}})[0], 200)
            self.assertEqual(call('POST', '/api/documents/from-text', {**request, 'text': 'x' * (1024 * 1024 + 1)})[0], 413)
            self.assertEqual(call('POST', '/api/documents/from-text', {**request, 'extra': 1})[0], 400)
            self.assertEqual(call('POST', '/api/open-guide', {'key': 'chatgpt'})[0], 200)
            import time
            for _ in range(50):
                if self.links:
                    break
                time.sleep(0.02)
            self.assertEqual(self.links, ['https://chatgpt.com/'])
        finally:
            self.server.shutdown()
            thread.join()


if __name__ == '__main__':
    unittest.main()
