"""Track G (USER D320–D322): DesMou's infrastructure, found or not, and its grade-statistics service.

Real loopback: the infrastructure's own HTTP service (desmou.infra) on a free port, DesMou's client
(desmou.core.infra) and DesMou's routes (desmou.api.infra_http) against it; nothing leaves this computer.
"""
import http.client
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from desmou.api.server import Server
from desmou.core import gradestats, infra
from desmou.infra import server as infra_server, store

CSV = '''course,year,period,month,grade,count,source_kind,source_url,source_date,licence
3173,2025,regular,2,0,2,official,https://www.ece.ntua.gr/stats/2025-02.csv,2025-03-10,CC-BY-4.0
3173,2025,regular,2,4.5,3,official,https://www.ece.ntua.gr/stats/2025-02.csv,2025-03-10,CC-BY-4.0
3173,2025,regular,2,5,4,official,https://www.ece.ntua.gr/stats/2025-02.csv,2025-03-10,CC-BY-4.0
3173,2025,regular,2,7,3,official,https://www.ece.ntua.gr/stats/2025-02.csv,2025-03-10,CC-BY-4.0
3173,2025,resit,9,6,4,official,,,
3173,2025,resit,9,3,2,official,,,
'''
JSON_FILE = {'format': gradestats.FORMAT, 'course': '3069', 'title': 'Ηλεκτρονική Ι', 'exams': [
    {'year': 2024, 'period': 'regular', 'month': 6, 'scale': {'max': 10, 'pass': 5, 'step': 0.5},
     'bins': [[0, 5, 30], [5, 10, 45]], 'source': {'kind': 'teacher', 'url': 'https://courses.example.ntua.gr/stats.pdf'}}]}


def serve(handler_or_data):
    if isinstance(handler_or_data, (str, Path)):
        httpd = infra_server.make_server(handler_or_data, '127.0.0.1', 0)
    else:
        httpd = ThreadingHTTPServer(('127.0.0.1', 0), handler_or_data)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f'http://127.0.0.1:{httpd.server_address[1]}'


def stop(httpd):
    httpd.shutdown()
    httpd.server_close()


def data_folder(root):
    incoming = Path(root) / 'incoming'
    incoming.mkdir()
    (incoming / 'feed.csv').write_text(CSV, 'utf-8')
    (incoming / 'teacher.json').write_text(json.dumps(JSON_FILE, ensure_ascii=False), 'utf-8')
    data = Path(root) / 'data'
    result = store.collect(data, incoming)
    return data, result


class Addresses(unittest.TestCase):
    def test_valid_base(self):
        for ok in ('https://desmou.ece.ntua.gr', 'https://desmou.ece.ntua.gr/', 'https://infra.example.org/desmou/', 'http://127.0.0.1:8470', 'http://localhost:9000/x/'):
            self.assertTrue(infra.valid_base(ok), ok)
        for bad in ('', 'http://desmou.ece.ntua.gr', 'http://127.0.0.1', 'ftp://a.bc', 'https://u:p' + '@a.bc', 'https://a.bc/?q', 'https://a.bc/#f',
                    'https://a.bc/ x', 'https://a_b.cd', 'javascript:alert(1)', 'https://a.bc/../x', None, 5):
            self.assertFalse(infra.valid_base(bad), bad)

    def test_setting_then_environment(self):
        env = {infra.ENV: 'https://env.example.org'}
        self.assertEqual(infra.base_url('https://set.example.org/', env), 'https://set.example.org')
        self.assertEqual(infra.base_url('', env), 'https://env.example.org')
        self.assertEqual(infra.base_url('', {}), '')
        self.assertIsNone(infra.base_url('http://not.allowed.org', {}))


class Store(unittest.TestCase):
    def test_collect_merges_validates_and_reduces_small_groups(self):
        with tempfile.TemporaryDirectory() as root:
            data, result = data_folder(root)
            self.assertEqual(result, {'courses': ['3069', '3173'], 'total': 2})
            course = json.loads((data / 'grades' / 'courses' / '3173.json').read_text('utf-8'))
            regular, resit = sorted(course['exams'], key=lambda e: e['month'])
            self.assertEqual(sum(n for _, n in regular['histogram']), 12)
            self.assertEqual(resit, {'year': 2025, 'period': 'resit', 'month': 9, 'source': {'kind': 'official'}, 'suppressed': True, 'participants': 6})
            index = json.loads((data / 'grades' / 'index.json').read_text('utf-8'))
            self.assertEqual(index['format'], gradestats.INDEX_FORMAT)
            raw = (data / 'grades' / 'courses' / '3069.json').read_bytes()
            import hashlib
            self.assertEqual(index['courses']['3069'], {'exams': 1, 'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()})
            # A newer feed replaces the same exam; nothing is written when any incoming file is invalid.
            incoming = Path(root) / 'incoming'
            (incoming / 'feed.csv').write_text(CSV.replace(',0,2,official', ',0,5,official'), 'utf-8')
            (incoming / 'bad.json').write_text('{"format": "other"}', 'utf-8')
            before = (data / 'grades' / 'courses' / '3173.json').read_bytes()
            with self.assertRaises(ValueError):
                store.collect(data, incoming)
            self.assertEqual((data / 'grades' / 'courses' / '3173.json').read_bytes(), before)
            (incoming / 'bad.json').unlink()
            store.collect(data, incoming)
            course = json.loads((data / 'grades' / 'courses' / '3173.json').read_text('utf-8'))
            regular = next(e for e in course['exams'] if e['period'] == 'regular')
            self.assertEqual(dict(map(tuple, regular['histogram']))[0], 5)
            self.assertEqual(len(course['exams']), 2)

    def test_csv_header_and_rows(self):
        with self.assertRaises(ValueError):
            store.parse_csv('course,year\n3173,2025\n')
        with self.assertRaises(ValueError):
            store.parse_csv(CSV.splitlines()[0] + '\n3173,2025,regular,2,11,3,official,,,\n')  # a grade above 10

    def test_command_line(self):
        with tempfile.TemporaryDirectory() as root:
            data, _ = data_folder(root)
            out = subprocess.run([sys.executable, '-m', 'desmou.infra', 'check', '--data', str(data)], capture_output=True, text=True, timeout=60)
            self.assertEqual((out.returncode, json.loads(out.stdout)), (0, {'courses': ['3069', '3173']}))
            bad = subprocess.run([sys.executable, '-m', 'desmou.infra', 'collect', '--data', str(data), '--incoming', str(Path(root) / 'missing')], capture_output=True, text=True, timeout=60)
            self.assertEqual(bad.returncode, 1)
            self.assertIn('error', json.loads(bad.stderr))


class Client(unittest.TestCase):
    def test_not_configured_or_invalid_address(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(infra.Infra(lambda: '', root, env={}).status(), {'state': 'not-configured', 'url': ''})
            self.assertEqual(infra.Infra(lambda: 'http://example.org', root, env={}).status()['state'], 'invalid-address')
            r = infra.Infra(lambda: '', root, env={}).grades('ntua-ece:course:3173')
            self.assertEqual((r['state'], r['exams']), ('not-configured', []))
            with self.assertRaises(ValueError):
                infra.Infra(lambda: '', root, env={}).grades('../3173')

    def test_found_figures_conditional_get_and_offline(self):
        with tempfile.TemporaryDirectory() as root:
            data, _ = data_folder(root)
            httpd, base = serve(data)
            cache = Path(root) / 'cache'
            client = infra.Infra(lambda: base, cache, env={})
            try:
                st = client.status()
                self.assertEqual((st['state'], st['name'], st['services']), ('found', 'DesMou', {'grades': {'path': '/grades/v1/', 'format': gradestats.FORMAT}}))
                r = client.grades('ntua-ece:course:3173')
                self.assertEqual((r['state'], r['offline'], r['course']), ('found', False, '3173'))
                regular = next(e for e in r['exams'] if e['period'] == 'regular')
                self.assertEqual((regular['participants'], regular['passed'], regular['exact']), (12, 7, True))
                self.assertTrue(next(e for e in r['exams'] if e['period'] == 'resit')['suppressed'])
                kept = json.loads((cache / 'infra' / 'grades' / '3173.json').read_text('utf-8'))
                self.assertTrue(kept['etag'].startswith('"'))
                self.assertEqual(client.grades('ntua-ece:course:3173')['exams'], r['exams'])  # 304: the kept copy
                none = client.grades('ntua-ece:course:9999')
                self.assertEqual((none['state'], none['exams'], none['none']), ('found', [], True))
                ranges = client.grades('ntua-ece:course:3069')['exams'][0]
                self.assertEqual((ranges['exact'], ranges['passed'], ranges['participants']), (False, 45, 75))
            finally:
                stop(httpd)
            client2 = infra.Infra(lambda: base, cache, env={})
            off = client2.grades('ntua-ece:course:3173')
            self.assertEqual((off['state'], off['offline']), ('unreachable', True))
            self.assertEqual(off['exams'], r['exams'])

    def test_what_is_not_desmou_infrastructure(self):
        class Wrong(BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def do_GET(self):
                if self.path.startswith('/redirect'):
                    self.send_response(302); self.send_header('Location', 'https://example.org/'); self.end_headers(); return
                body = b'x' * (infra.MAX_WELL_KNOWN + 10) if self.path.startswith('/big') else json.dumps({'format': 'other'}).encode()
                self.send_response(200); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
        httpd, base = serve(Wrong)
        try:
            with tempfile.TemporaryDirectory() as root:
                self.assertEqual(infra.Infra(lambda: base, root, env={}).status()['state'], 'invalid')
                self.assertEqual(infra.Infra(lambda: base + '/big/', root, env={}).status()['state'], 'invalid')
                self.assertEqual(infra.Infra(lambda: base + '/redirect/', root, env={}).status()['state'], 'unreachable')  # never followed
        finally:
            stop(httpd)
        with tempfile.TemporaryDirectory() as root:
            port = httpd.server_address[1]
            self.assertEqual(infra.Infra(lambda: f'http://127.0.0.1:{port}', root, env={}).status()['state'], 'unreachable')

    def test_service_only_serves_its_files(self):
        with tempfile.TemporaryDirectory() as root:
            data, _ = data_folder(root)
            httpd, base = serve(data)
            try:
                port = httpd.server_address[1]
                for path, code in (('/grades/v1/index.json', 200), ('/grades/v1/courses/3173.json', 200), ('/grades/v1/courses/../index.json', 404),
                                   ('/grades/v1/courses/3173.json?x=1', 404), ('/infra.json', 404), ('/', 404)):
                    conn = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
                    conn.request('GET', path)
                    r = conn.getresponse(); r.read(); conn.close()
                    self.assertEqual(r.status, code, path)
                conn = http.client.HTTPConnection('127.0.0.1', port, timeout=5)
                conn.request('POST', '/grades/v1/index.json', body=b'{}')
                self.assertEqual(conn.getresponse().status, 501)
                conn.close()
            finally:
                stop(httpd)


class Routes(unittest.TestCase):
    def test_routes_with_and_without_infrastructure(self):
        with tempfile.TemporaryDirectory() as root:
            data, _ = data_folder(root)
            httpd, base = serve(data)
            server = Server(Path(root) / 'app')
            threading.Thread(target=server.serve_forever, daemon=True).start()
            old = os.environ.pop(infra.ENV, None)
            try:
                headers = {'X-DesMou-Session': server.secret, 'Origin': server.origin, 'Content-Type': 'application/json'}
                def call(method, path, body=None, h=headers):
                    conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=10)
                    try:
                        conn.request(method, path, body=None if body is None else json.dumps(body), headers=h)
                        r = conn.getresponse()
                        raw = r.read()
                        return r.status, json.loads(raw) if raw and r.status == 200 else None
                    finally:
                        conn.close()
                self.assertEqual(call('GET', '/api/infra'), (200, {'state': 'not-configured', 'url': ''}))
                status, body = call('POST', '/api/infra/grades', {'course': 'ntua-ece:course:3173'})
                self.assertEqual((status, body['state'], body['exams']), (200, 'not-configured', []))
                # The address set in the settings, then the infrastructure is found and asked.
                value = server.settings.read()['value']
                value['infra']['url'] = base
                server.settings.write({'expected': server.settings.read()['revision'], 'value': value})
                status, body = call('POST', '/api/infra/check', {})
                self.assertEqual((status, body['state'], body['url']), (200, 'found', base))
                status, body = call('POST', '/api/infra/grades', {'course': 'ntua-ece:course:3173'})
                self.assertEqual((status, body['state'], len(body['exams'])), (200, 'found', 2))
                for bad in ({'course': 'ntua-ece:course:31'}, {'course': 3173}, {}, {'course': 'ntua-ece:course:3173', 'x': 1}):
                    self.assertEqual(call('POST', '/api/infra/grades', bad)[0], 400, bad)
                self.assertEqual(call('POST', '/api/infra/check', {'x': 1})[0], 400)
                self.assertEqual(call('GET', '/api/infra', h={'Content-Type': 'application/json'})[0], 403)  # no session
                self.assertEqual(call('POST', '/api/infra/check', {}, {**headers, 'Origin': 'https://example.org'})[0], 403)
                # The setting refuses an address that is not https (or http to this computer).
                value['infra']['url'] = 'http://example.org'
                with self.assertRaises(ValueError):
                    server.settings.write({'expected': server.settings.read()['revision'], 'value': value})
            finally:
                if old is not None:
                    os.environ[infra.ENV] = old
                server.shutdown()
                server.server_close()
                stop(httpd)


if __name__ == '__main__':
    unittest.main()


class Workbook(unittest.TestCase):
    """D324 (USER): the course page's «⬇ Excel (.xlsx)» opens as a workbook (zip and XML read by Python's own readers)."""

    def test_the_page_xlsx_is_a_valid_workbook(self):
        import shutil
        import zipfile
        import io
        import xml.etree.ElementTree as ET
        if not shutil.which('node'):
            self.skipTest('node not installed')
        script = r'''
const fs=require('fs'),vm=require('vm'),c=vm.createContext({lang:'el',TextEncoder,Uint8Array,Uint32Array,console});
vm.runInContext(fs.readFileSync('web/shell.js','utf8'),c);
const r={course:'3173',exams:[{year:2025,period:'regular',month:2,suppressed:false,participants:17,passed:10,pass_rate:0.588,mean:4.9,median:5,sd:2.8,exact:true,histogram:[[0,2],[5,15]],source:{kind:'official'}}]};
process.stdout.write(Buffer.from(vm.runInContext('Array.from(shellXlsxBytes({title:"Σήματα"},'+JSON.stringify(r)+'))',c)).toString('base64'));'''
        out = subprocess.run(['node', '-e', script], capture_output=True, text=True, timeout=60, cwd=Path(__file__).resolve().parents[1])
        self.assertEqual(out.returncode, 0, out.stderr)
        import base64
        z = zipfile.ZipFile(io.BytesIO(base64.b64decode(out.stdout)))
        self.assertIsNone(z.testzip())
        for name in z.namelist():
            ET.fromstring(z.read(name))
        ns = {'s': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
        rows = ET.fromstring(z.read('xl/worksheets/sheet1.xml')).findall('.//s:row', ns)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1].find("s:c[@r='F2']/s:v", ns).text, '17')
