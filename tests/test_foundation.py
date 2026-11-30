import http.client
import json
import tempfile
import threading
import time
import unittest
from pathlib import Path

from desmou import __version__
from desmou.api.launcher import command, find_browser, smoke_data_root
from desmou.api.server import Server
from desmou.workers.scheduler import Busy, Scheduler, TERMINAL, demo
from tools.privacy_check import inspect


def done(s, key, timeout=2):
    end = time.monotonic()+timeout
    while time.monotonic() < end:
        j = s.status(key)
        if j['state'] in TERMINAL:
            return j
        time.sleep(.005)
    raise AssertionError('job did not finish')


class Jobs(unittest.TestCase):
    def setUp(self):
        self.s = Scheduler({'demo': demo}, workers=1, queue_limit=1, history=8)
        self.addCleanup(self.s.close)

    def submit(self, rev=1, steps=5, **kw):
        return self.s.submit('demo', 'test', rev, {'steps': steps}, **kw)

    def running(self, key):
        end = time.monotonic()+1
        while time.monotonic() < end:
            if self.s.status(key)['state'] == 'running':
                return
            time.sleep(.005)
        self.fail('not running')

    def test_success_and_result(self):
        j = done(self.s, self.submit())
        self.assertEqual((j['state'], j['progress'], j['result']), ('succeeded', 100, {'steps': 5}))

    def test_queue_bound_cancel_and_shutdown(self):
        a = self.submit(steps=200)
        self.running(a)
        b = self.submit()
        with self.assertRaises(Busy):
            self.submit()
        self.assertEqual(self.s.cancel(b)['state'], 'cancelled')
        self.s.cancel(a)
        self.assertEqual(done(self.s, a)['state'], 'cancelled')
        self.assertTrue(self.s.close())
        with self.assertRaises(Busy):
            self.submit()

    def test_timeout_queued_running(self):
        a = self.submit(steps=200, timeout=.15)
        self.running(a)
        b = self.submit(timeout=.025)
        self.assertEqual(done(self.s, b)['state'], 'timed_out')
        self.assertEqual(done(self.s, a)['state'], 'timed_out')

    def test_revision_guard(self):
        a = self.submit(steps=200)
        self.running(a)
        b = self.submit(rev=2)
        self.assertEqual(done(self.s, a)['state'], 'stale')
        self.assertEqual(done(self.s, b)['state'], 'succeeded')
        c = self.submit(rev=3)
        self.assertFalse(self.s.status(b)['current'])
        self.assertIsNone(self.s.status(b)['result'])
        self.assertEqual(done(self.s, c)['state'], 'succeeded')
        with self.assertRaises(ValueError):
            self.submit(rev=2)

    def test_failure_and_recovery(self):
        self.assertEqual(done(self.s, self.submit(steps=0))['state'], 'failed')
        self.assertEqual(done(self.s, self.submit())['state'], 'succeeded')

    def test_payload_is_snapshot(self):
        a = self.submit(steps=200)
        self.running(a)
        data = {'steps': 1}
        b = self.s.submit('demo', 'other', 1, data)
        data['steps'] = 0
        self.s.cancel(a)
        self.assertEqual(done(self.s, b)['result'], {'steps': 1})


    def test_bounded_concurrency_and_retention(self):
        entered = threading.Event()
        release = threading.Event()
        lock = threading.Lock()
        counts = [0, 0]
        def handler(payload, ctx):
            with lock:
                counts[0] += 1
                counts[1] = max(counts)
                if counts[0] == 2:
                    entered.set()
            try:
                while not release.is_set():
                    ctx.wait(.01)
                return payload
            finally:
                with lock:
                    counts[0] -= 1
        s = Scheduler({'hold': handler}, workers=2, queue_limit=4, history=2)
        self.addCleanup(s.close)
        keys = [s.submit('hold', 'test', 1, {}) for _ in range(4)]
        self.assertTrue(entered.wait(1))
        self.assertEqual(counts[1], 2)
        release.set()
        for key in keys[-2:]:
            self.assertEqual(done(s, key)['state'], 'succeeded')
        self.assertTrue(s.close())
        self.assertLessEqual(len(s.jobs), 2)
        self.assertEqual(counts[1], 2)

    def test_terminal_sequence_stable(self):
        key = self.submit()
        j = done(self.s, key)
        self.assertEqual(self.s.cancel(key), j)
        self.assertEqual(self.s.status(key), j)


class API(unittest.TestCase):
    def setUp(self):
        self.s = Server()
        self.t = threading.Thread(target=self.s.serve_forever)
        self.t.start()
        self.addCleanup(self.close)

    def close(self):
        self.s.shutdown()
        self.t.join()
        self.s.server_close()
        self.s.scheduler.close()

    def req(self, path, method='GET', body=None, headers=None):
        c = http.client.HTTPConnection('127.0.0.1', self.s.server_port, timeout=2)
        try:
            c.request(method, path, body, headers or {})
            r = c.getresponse()
            return r.status, dict(r.getheaders()), r.read()
        finally:
            c.close()

    def auth(self):
        return {'X-DesMou-Session': self.s.secret, 'Origin': self.s.origin, 'Content-Type': 'application/json'}

    def test_static_and_headers(self):
        self.assertEqual(self.s.server_address[0], '127.0.0.1')
        for path in ('/', '/app.js', '/app.css', '/discovery.js'):
            status, headers, data = self.req(path)
            self.assertEqual(status, 200)
            self.assertIn("connect-src 'self'", headers['Content-Security-Policy'])
            self.assertNotIn('Access-Control-Allow-Origin', headers)
            self.assertTrue(data)
        self.assertEqual(self.req('/../../run.py', headers=self.auth())[0], 404)

    def test_reject_host_origin_token_and_preflight(self):
        self.assertEqual(self.req('/', headers={'Host': 'evil.invalid'})[0], 403)
        self.assertEqual(self.req('/api/status')[0], 403)
        self.assertEqual(self.req('/api/status', headers={**self.auth(), 'Origin': 'http://evil.invalid'})[0], 403)
        self.assertEqual(self.req('/api/status', headers={**self.auth(), 'Sec-Fetch-Site': 'cross-site'})[0], 403)
        self.assertEqual(self.req('/api/status', headers={**self.auth(), 'X-DesMou-Session': 'incorrect'})[0], 403)
        self.assertEqual(self.req('/api/ready', 'POST', '{}', {'X-DesMou-Session': self.s.secret, 'Content-Type': 'application/json'})[0], 403)
        self.assertEqual(self.req('/api/ready', 'OPTIONS', headers=self.auth())[0], 403)

    def test_status_version_matches_package(self):
        status, _, body = self.req('/api/status', headers=self.auth())
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {'version': __version__, 'offline': True})

    def test_live_job_and_shutdown(self):
        self.assertEqual(self.req('/api/ready', 'POST', '{}', self.auth())[0], 200)
        self.assertTrue(self.s.ready.is_set())
        status, _, body = self.req('/api/jobs', 'POST', '{"revision":1,"steps":2}', self.auth())
        self.assertEqual(status, 202)
        key = json.loads(body)['id']
        self.assertEqual(done(self.s.scheduler, key)['state'], 'succeeded')
        self.assertEqual(json.loads(self.req('/api/jobs/'+key, headers=self.auth())[2])['result'], {'steps': 2})
        self.assertEqual(self.req('/api/shutdown', 'POST', '{}', self.auth())[0], 200)
        self.assertTrue(self.s.stop.wait(1))

    def test_pdf_renderer_install_button(self):
        # USER D179: the PDF viewer's button runs the pinned installer as a job, only where the
        # pinned asset is what is missing; the installer itself checks the bytes (below).
        from unittest.mock import patch
        self.assertEqual(self.req('/api/ready', 'POST', '{}', self.auth())[0], 200)
        with patch('desmou.api.server.renderer_missing', return_value=None):
            self.assertEqual(self.req('/api/pdf-renderer/install', 'POST', '{}', self.auth())[0], 409)
        for missing in ('seccomp', 'package'):  # T014-A: nothing is installed into a packaged build
            with patch('desmou.api.server.renderer_missing', return_value=missing):
                self.assertEqual(self.req('/api/pdf-renderer/install', 'POST', '{}', self.auth())[0], 409)
        with patch('desmou.api.server.renderer_missing', return_value='asset'):
            self.assertEqual(self.req('/api/pdf-renderer/install', 'POST', '{"url":"https://evil.example.org/"}', self.auth())[0], 400)
            with patch('desmou.api.pdf_wasm_install.install', return_value='a' * 64) as install:
                status, _, body = self.req('/api/pdf-renderer/install', 'POST', '{}', self.auth())
                self.assertEqual(status, 202)
                key = json.loads(body)['id']
                self.assertEqual(done(self.s.scheduler, key)['state'], 'succeeded')
            install.assert_called_once()
        self.assertEqual(json.loads(self.req('/api/jobs/' + key, headers=self.auth())[2])['result'], {'sha256': 'a' * 64})

    def test_pdf_renderer_installer_writes_nothing_unchecked(self):
        from desmou.api import pdf_wasm_install as installer
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory)
            served = []
            def wrong(path, size):
                served.append(path)
                return b'\0' * size  # right size, wrong bytes
            with self.assertRaises(ValueError):
                installer.install(get=wrong, target=target)
            self.assertEqual(served, ['src/vendor/pdfium.wasm'])  # notices are not even fetched
            self.assertEqual(list(target.iterdir()), [])
        with self.assertRaises(ValueError):
            installer.install_job({'url': 'x'}, None)

    def test_invalid_body(self):
        for body in ('[]', '{', ' '*16385, '{"revision":-1,"steps":1}'):
            self.assertEqual(self.req('/api/jobs', 'POST', body, self.auth())[0], 400)


class LaunchPrivacy(unittest.TestCase):
    def test_command_profile_and_no_shell(self):
        args = command('chrome', 'http://127.0.0.1:1234/', Path('a b'))
        self.assertIn('--user-data-dir=a b', args)
        self.assertIn('--app=http://127.0.0.1:1234/', args)
        self.assertNotIn('--no-sandbox', args)
        self.assertIsNone(find_browser({'DESMOU_BROWSER': 'nonexistent-desmou-executable'}))

    def test_smoke_data_root_only_for_the_smoke_check(self):
        """Iteration 08 review R-14: the startup benchmark gives each sample a fresh data root
        through DESMOU_SMOKE_DATA_ROOT on every platform; only --smoke-browser reads it."""
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            root = str(Path(temp).resolve())
            self.assertEqual(smoke_data_root({'DESMOU_SMOKE_DATA_ROOT': root}, True), Path(root))
            self.assertIsNone(smoke_data_root({'DESMOU_SMOKE_DATA_ROOT': root}, False))  # a normal launch ignores it
            self.assertIsNone(smoke_data_root({}, True))
            for bad in ('relative/dir', str(Path(root) / 'missing')):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    smoke_data_root({'DESMOU_SMOKE_DATA_ROOT': bad}, True)

    def test_privacy_positive_negative(self):
        self.assertFalse(inspect('desmou/example.py', b'print(42)'))
        for path, data in [('private/x.md', b'x'), ('web/a.png', b'x'), ('../x.py', b'x'), ('docs/a.md', b'\0'),
                           ('docs/a.md', ('gh'+'p_'+'x'*36).encode()), ('docs/a.md', ('sample'+'@'+'example.invalid').encode()),
                           ('docs/a.md', ('AM'+'KA: 12345678901').encode())]:
            with self.subTest(path=path):
                self.assertTrue(inspect(path, data))

    def test_privacy_relay_source_is_scanned_like_the_rest(self):
        """relay/ (the R58 Worker source, D089) is an allowed root with the same rules: its source
        passes; a key armour, a local secrets file, vendored dependencies or local Workers state are rejected."""
        self.assertFalse(inspect('relay/desmou-submit/src/relay.js', b'export const a = 1;\n'))
        armour = ('-' * 5 + 'BEGIN PRIVATE KEY' + '-' * 5 + '\nAAAA\n').encode()
        for path, data in [('relay/desmou-submit/test/k.js', armour), ('relay/desmou-submit/.dev.vars', b'x'),
                           ('relay/desmou-submit/.env', b'x'), ('relay/desmou-submit/app.pem', b'x'),
                           ('relay/desmou-submit/node_modules/x/index.js', b'x'),
                           ('relay/desmou-submit/.wrangler/state/a.json', b'{}')]:
            with self.subTest(path=path):
                self.assertTrue(inspect(path, data))


if __name__ == '__main__':
    unittest.main()
