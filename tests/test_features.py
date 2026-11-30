"""USER D216: "What DesMou does" says only what the code does.

Every file type that web/features.js lists as read is taken by the Inbox (`import_stream`), is
not a program, script or mismatched name there (`sniff`), and is shown by the file viewer as the
kind the list says (`file_view.describe`; Markdown and LaTeX with their format); the list is read
from the JavaScript itself through Node, so there is one registry. GET /api/features answers
only the main session, with the state the view reads (packaged build, the PDF renderer, TeX,
the offline assets, the relay), and the layout validator knows the view."""
import bz2
import gzip
import http.client
import io
import json
import lzma
import shutil
import subprocess
import tempfile
import threading
import unittest
import zipfile
from pathlib import Path

from desmou.api.file_view import describe
from desmou.api.inbox import Inbox, OFFICE, sniff

ROOT = Path(__file__).resolve().parents[1]
MAGIC = {'png': b'\x89PNG\r\n\x1a\n' + b'\0' * 24, 'jpg': b'\xff\xd8\xff\xe0' + b'\0' * 24, 'jpeg': b'\xff\xd8\xff\xdb' + b'\0' * 24,
         'gif': b'GIF89a' + b'\0' * 24, 'webp': b'RIFF\x10\0\0\0WEBPVP8 ' + b'\0' * 16,
         '7z': b"7z\xbc\xaf'\x1c" + b'\0' * 26, 'rar': b'Rar!\x1a\x07\x00' + b'\0' * 24}


def sample(kind, ext):
    """Synthetic bytes of one file type (nothing personal, nothing licensed)."""
    if kind == 'pdf':
        return b'%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n'
    if kind == 'image':
        return MAGIC[ext]
    if kind == 'text':
        return ('Δοκιμή κειμένου DesMou: $x^2$ και ένα κείμενο.\nline 2\n').encode('utf-8')
    if kind == 'archive':
        out = io.BytesIO()
        with zipfile.ZipFile(out, 'w') as z:
            z.writestr('[Content_Types].xml' if ext in OFFICE else 'a.txt', 'synthetic')
        return out.getvalue()
    return {'gz': gzip.compress(b'synthetic'), 'bz2': bz2.compress(b'synthetic'), 'xz': lzma.compress(b'synthetic')}.get(ext) or MAGIC[ext]


def registry():
    code = ("const vm=require('vm'),fs=require('fs');const c=vm.createContext({});"
            "vm.runInContext(fs.readFileSync(process.argv[1],'utf8'),c);"
            "process.stdout.write(JSON.stringify(vm.runInContext('FEATURE_FORMATS',c)))")
    run = subprocess.run(['node', '-e', code, str(ROOT / 'web' / 'features.js')], capture_output=True, text=True, encoding='utf-8', timeout=60)
    if run.returncode:
        raise AssertionError(run.stderr[-2000:])
    return json.loads(run.stdout)


@unittest.skipUnless(shutil.which('node'), 'node is needed to read the registry of web/features.js')
class FormatsTest(unittest.TestCase):
    def test_every_listed_file_type_is_taken_and_read_as_listed(self):
        formats = registry()
        self.assertGreaterEqual(sum(len(r['ext']) for r in formats), 30)
        with tempfile.TemporaryDirectory() as root:
            inbox = Inbox(root)
            for row in formats:
                for ext in row['ext']:
                    with self.subTest(ext=ext):
                        name, data = 'δοκιμή.' + ext, sample(row['kind'], ext)
                        entry = inbox.import_stream(name, io.BytesIO(data), len(data))
                        self.assertEqual(entry['state'], 'ready')
                        self.assertIsNone(entry['warning'], 'listed as read, but the Inbox warns: ' + str(entry['warning']))
                        self.assertEqual(sniff(data[:4096], name), (entry['media'], None))
                        shown = describe(name, data)
                        self.assertEqual(shown['kind'], row['kind'], 'the viewer shows .%s as %s' % (ext, shown['kind']))
                        if row['kind'] == 'text':
                            self.assertEqual(shown['format'], 'markdown' if ext in ('md', 'markdown') else 'latex' if ext in ('tex', 'bib', 'cls', 'sty') else 'text')
                        if row['kind'] == 'archive':
                            self.assertTrue(shown['listed'])
                            self.assertEqual(shown['office'], ext if ext in OFFICE else None)
            self.assertEqual(len(inbox.list()['entries']), sum(len(r['ext']) for r in formats))

    def test_programs_are_not_listed_as_read(self):
        listed = {e for r in registry() for e in r['ext']}
        for ext in ('exe', 'sh', 'py', 'js', 'bat', 'msi', 'jar', 'apk'):
            self.assertNotIn(ext, listed)
        self.assertEqual(sniff(b'MZ\x90\x00', 'x.exe')[1], 'runnable')


class StateRouteTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        from tools.synthetic_cache import seed
        seed(self.temp.name)
        from desmou.api.server import Server
        self.server = Server(self.temp.name)
        self.server.latex.detect_fn = lambda: {'engines': {'xelatex': '/usr/bin/xelatex'}, 'bibtex': None, 'distribution': 'TeX Live'}
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()
        self.server.scheduler.close()
        self.temp.cleanup()

    def get(self, path, session=True):
        host, port = self.server.server_address[:2]
        c = http.client.HTTPConnection(host, port, timeout=20)
        headers = {'Host': '%s:%d' % (host, port)}
        if session:
            headers['X-DesMou-Session'] = self.server.secret
        c.request('GET', path, None, headers)
        r = c.getresponse()
        data = r.read()
        c.close()
        return r.status, (json.loads(data) if r.status == 200 else None)

    def test_the_state_of_this_computer(self):
        status, state = self.get('/api/features')
        self.assertEqual(status, 200)
        self.assertEqual(set(state), {'packaged', 'pdf', 'tex', 'katex', 'thesis', 'relay', 'navigator_model', 'ocr'})
        self.assertIn(state['ocr'], ('ready', 'setup', 'unpinned'))  # USER D240
        self.assertEqual(state['navigator_model'], 'rules')  # D222: the default
        self.assertIs(state['packaged'], False)
        self.assertEqual(state['tex'], ['xelatex'])
        self.assertIs(state['katex'], False)   # a fresh data root: nothing installed
        self.assertIs(state['thesis'], False)
        self.assertIs(state['relay'], True)    # the owner's relay is built in (D210)
        self.assertIn(state['pdf'], (None, 'asset', 'runtime_asset', 'runtime', 'seccomp', 'platform'))
        self.assertNotIn('/usr/bin', json.dumps(state), 'no path in the answer')

    def test_refused_without_the_session(self):
        status, _ = self.get('/api/features', session=False)
        self.assertNotEqual(status, 200)

    def test_the_view_is_served_and_valid_in_a_layout(self):
        for path in ('/features.js', '/features.css'):
            host, port = self.server.server_address[:2]
            c = http.client.HTTPConnection(host, port, timeout=20)
            c.request('GET', path, None, {'Host': '%s:%d' % (host, port)})
            r = c.getresponse()
            body = r.read()
            c.close()
            self.assertEqual(r.status, 200, path)
            self.assertEqual(body, (ROOT / 'web' / path[1:]).read_bytes())
        from desmou.core.docking import KINDS
        self.assertIn('features', KINDS)


if __name__ == '__main__':
    unittest.main()
