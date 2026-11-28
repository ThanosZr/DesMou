"""T007 slice 5 (D127): private comments on PDF pages and their copy in the course folders.

Synthetic seeded snapshot (tools.synthetic_cache: synthetic PDFs); no file manager is opened.
"""
import json
import tempfile
import unittest
from pathlib import Path

from desmou.api.annotations import AnnotationsAPI, markdown
from desmou.core.annotations import key_of, validate
from desmou.library import RevisionConflict

BLOB, SHA = 'b' * 40, 'c' * 64
PUBLIC = {'snapshot': 'a' * 64, 'path': '1o_Εξάμηνο/X/2024/ΚΑΝ/θέματα.pdf', 'blob': BLOB}


def note(i=0, **kw):
    value = {'id': '%016x' % i, 'page': 1, 'x': None, 'y': None, 'text': 'Λάθος πρόσημο', 'created': 100, 'updated': 100}
    value.update(kw)
    return value


def record(ref=PUBLIC, notes=None, **kw):
    value = {'ref': ref, 'name': 'θέματα.pdf', 'course_id': 'ntua-ece:course:3008', 'notes': [note()] if notes is None else notes}
    value.update(kw)
    return value


class Contract(unittest.TestCase):
    def test_keys(self):
        self.assertEqual(key_of(PUBLIC), 'pdf:' + BLOB)
        self.assertEqual(key_of({'file': SHA, 'name': 'a.pdf'}), 'pdf:' + SHA)
        self.assertEqual(key_of({'doc': 'doc-' + 'd' * 32, 'pdf': SHA, 'name': 'main.pdf'}), 'pdfdoc:doc-' + 'd' * 32)
        with self.assertRaises(ValueError):
            key_of({'path': '/etc/passwd'})

    def test_valid_records(self):
        validate('pdf:' + BLOB, record())
        validate('pdf:' + BLOB, record(notes=[note(1, x=0, y=10000, page=3, text='α\nβ\tγ'), note(2, updated=200)], course_id=None))
        validate('pdf:' + SHA, record(ref={'file': SHA, 'name': 'a.pdf'}))
        validate('pdfdoc:doc-' + 'd' * 32, record(ref={'doc': 'doc-' + 'd' * 32, 'pdf': SHA, 'name': 'main.pdf'}))
        validate('pdf:' + BLOB, record(notes=[]))

    def test_invalid_records(self):
        k = 'pdf:' + BLOB
        bad = [(k, record(ref={'file': SHA, 'name': 'a.pdf'})),  # the key must be the file's
               ('pdf:' + 'b' * 39, record()), ('pdfdoc:x', record()), (k, record(name='a/b.pdf')), (k, record(name='')),
               (k, record(course_id='bad id')), (k, record(notes=[note(), note()])),  # one id per comment
               (k, record(notes=[note(page=0)])), (k, record(notes=[note(x=1)])), (k, record(notes=[note(x=1, y=10001)])),
               (k, record(notes=[note(x=1.5, y=2)])), (k, record(notes=[note(text='   ')])), (k, record(notes=[note(text='x' * 4001)])),
               (k, record(notes=[note(text='a\x00b')])), (k, record(notes=[note(updated=99)])), (k, record(notes=[note(id='XYZ')])),
               (k, record(notes=[note(i) for i in range(1001)])), (k, {**record(), 'extra': 1})]
        for key, value in bad:
            with self.assertRaises(ValueError, msg=repr((key, value))[:200]):
                validate(key, value)

    def test_markdown_by_page(self):
        text = markdown(record(notes=[note(1, page=2, text='Δεύτερη'), note(2, page=1, x=2550, y=5000, text='Πρώτη\nσυνέχεια')]), 'Σήματα', PUBLIC['path'])
        self.assertEqual(text, '# Σχόλια · θέματα.pdf\n\nΜάθημα: Σήματα\nΑρχείο: %s\n\n## Σελίδα 1\n\n- Πρώτη\n  συνέχεια (σημείο 26%%, 50%%)\n\n## Σελίδα 2\n\n- Δεύτερη\n' % PUBLIC['path'])


class Store(unittest.TestCase):
    def test_read_write_conflict_delete(self):
        with tempfile.TemporaryDirectory() as root:
            api, key = AnnotationsAPI(root), 'pdf:' + BLOB
            self.assertEqual(api.read(key), {'key': key, 'value': None, 'revision': None})
            first = api.write({'key': key, 'expected': None, 'value': record()})
            with self.assertRaises(RevisionConflict):
                api.write({'key': key, 'expected': None, 'value': record()})
            second = api.write({'key': key, 'expected': first['revision'], 'value': record(notes=[note(), note(1, page=2)])})
            summary = api.summaries()['annotations']
            self.assertEqual([(s['key'], s['count'], s['pages']) for s in summary], [(key, 2, [1, 2])])
            gone = api.write({'key': key, 'expected': second['revision'], 'value': None})
            self.assertIsNone(gone['value'])
            self.assertEqual(api.summaries(), {'annotations': []})
            with self.assertRaises(ValueError):
                api.read('pdf:../x')
            with self.assertRaises(ValueError):
                api.write({'key': key, 'expected': 'not-a-uuid', 'value': None})


class FoldersAndRoutes(unittest.TestCase):
    def setUp(self):
        from desmou.api.server import Server
        from tools.synthetic_cache import seed
        self.temp = tempfile.TemporaryDirectory()
        self.root = self.temp.name
        self.refs = seed(self.root)
        self.server = Server(self.root)
        self.server.inbox.revealer = lambda folder: None

    def tearDown(self):
        self.server.server_close()
        self.server.scheduler.close()
        self.temp.cleanup()

    def test_comments_in_the_course_folders_follow_a_moved_file(self):
        from desmou.api.workspace import read_catalogue
        cat = read_catalogue(self.root)
        ref = dict(self.refs[0])
        course = next(a['course_id'] for a in cat['artifacts'] if a['path'] == ref['path'])
        other = next(c['id'] for c in cat['courses'] if c['title'] == 'Γραμμική Άλγεβρα')
        key = 'pdf:' + ref['blob']
        self.server.annotations.write({'key': key, 'expected': None, 'value': record(ref=ref, name='alpha.pdf', course_id=course,
                                                                                    notes=[note(1, page=1, x=5000, y=2500, text='Δες το θέμα 2')])})
        report = self.server.folders.build()
        base = Path(self.root) / 'Μαθήματα'
        path = base / report['folders'][course] / 'Σχόλια' / 'alpha.md'
        self.assertIn('- Δες το θέμα 2 (σημείο 50%, 25%)', path.read_text(encoding='utf-8'))
        self.server.organize.write({'expected': None, 'value': {'schema_version': 1, 'items': [
            {'path': ref['path'], 'blob': ref['blob'], 'name': 'Θέμα.pdf', 'course_id': other, 'year': None, 'period': None}]}})
        report = self.server.folders.build()
        self.assertFalse(path.exists(), 'the old copy is removed')
        moved = base / report['folders'][other] / 'Σχόλια' / 'Θέμα.md'
        self.assertIn('Δες το θέμα 2', moved.read_text(encoding='utf-8'))

    def test_routes(self):
        import http.client
        import threading
        thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        thread.start()
        try:
            host, port = self.server.server_address[:2]
            def call(path, body, origin=True):
                c = http.client.HTTPConnection(host, port, timeout=10)
                headers = {'X-DesMou-Session': self.server.secret, 'Host': '%s:%d' % (host, port), 'Content-Type': 'application/json'}
                if origin:
                    headers['Origin'] = self.server.origin
                c.request('POST', path, json.dumps(body).encode(), headers)
                r = c.getresponse()
                data = r.read()
                c.close()
                return r.status, (json.loads(data) if r.status == 200 else None)
            ref = dict(self.refs[0])
            key = 'pdf:' + ref['blob']
            self.assertEqual(call('/api/annotations/read', {'key': key}), (200, {'key': key, 'value': None, 'revision': None}))
            status, saved = call('/api/annotations/write', {'key': key, 'expected': None, 'value': record(ref=ref, name='alpha.pdf')})
            self.assertEqual(status, 200)
            self.assertEqual(call('/api/annotations/write', {'key': key, 'expected': None, 'value': record(ref=ref, name='alpha.pdf')})[0], 409)
            self.assertEqual(call('/api/annotations/write', {'key': key, 'expected': saved['revision'], 'value': record(ref=ref, notes=[note(x=1)])})[0], 400)
            self.assertEqual(call('/api/annotations/list', {})[1]['annotations'][0]['count'], 1)
            self.assertEqual(call('/api/annotations/read', {'key': key}, origin=False)[0], 403)
            self.assertEqual(call('/api/annotations/read', {'key': key, 'x': 1})[0], 400)
        finally:
            self.server.shutdown()
            thread.join()


if __name__ == '__main__':
    unittest.main()
