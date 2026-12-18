"""USER D230, D231: the PDF renderer's packages installed from inside DesMou, and Chromium's
viewer as a fallback on a click. No network: pip is replaced by a fake process here; the REAL
install runs in tools/pdf_runtime_e2e.py (Portable WASM workflow, three runners)."""
import http.client
import importlib.metadata
import json
import os
from pathlib import Path
import re
import runpy
import sys
import tempfile
import threading
import time
import tomllib
import unittest
from unittest.mock import patch

from desmou.api import pdf_runtime
from desmou.api.pdf_external import ExternalPdfs, MAX_TICKETS, MAX_USES, TTL, file_name

ROOT = Path(__file__).resolve().parents[1]


def dist_info(folder, name, version):
    info = Path(folder) / f'{name}-{version}.dist-info'
    info.mkdir(parents=True)
    (info / 'METADATA').write_text(f'Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n', encoding='utf-8')


class FakePip:
    """Stands in for `python -m pip install ... --target T`: writes what it is told into T."""

    def __init__(self, write=None, returncode=0, output='', seconds=0.0):
        self.write, self.returncode, self.output, self.seconds = write, returncode, output, seconds
        self.commands, self.killed = [], False

    def __call__(self, command, stdin=None, stdout=None, stderr=None, env=None, cwd=None):
        self.commands.append(command)
        self.env = env
        target = Path(command[command.index('--target') + 1])
        if self.write:
            target.mkdir(parents=True)
            self.write(target)
        stdout.write(self.output.encode())
        stdout.flush()
        fake, started = self, time.monotonic()

        class Process:
            returncode = None

            def poll(self):
                if fake.killed or time.monotonic() - started >= fake.seconds:
                    self.returncode = -9 if fake.killed else fake.returncode
                    return self.returncode
                return None

            def kill(self):
                fake.killed = True

            def wait(self):
                return self.poll()
        return Process()


class RequirementsTests(unittest.TestCase):
    def test_requirements_pin_the_pdf_extra_with_hashes(self):
        extra = tomllib.loads((ROOT / 'pyproject.toml').read_text(encoding='utf-8'))['project']['optional-dependencies']['pdf']
        text = (ROOT / 'requirements-pdf.txt').read_text(encoding='utf-8')
        self.assertIn('--only-binary :all:', text)
        self.assertIn('--require-hashes', text)
        logical = re.sub(r'\\\n\s*', ' ', text)
        pinned = {}
        for line in logical.splitlines():
            if line and not line.startswith(('#', '--')):
                requirement, _, rest = line.partition(' --hash=')
                name, version = requirement.split(';')[0].strip().split('==')
                hashes = re.findall(r'sha256:([0-9a-f]+)', line)
                self.assertTrue(hashes and all(len(h) == 64 for h in hashes), name)
                self.assertEqual(len(hashes), len(set(hashes)))
                pinned[name] = (version, requirement.split(';', 1)[1].strip())
        self.assertEqual({n: v for n, (v, _) in pinned.items()}, {e.split('==')[0]: e.split('==')[1].split(';')[0].strip() for e in extra})
        # The three places agree: pyproject's extra, requirements-pdf.txt, pdf_runtime.PINS.
        for platform, want in pdf_runtime.PINS.items():
            for name, version in want.items():
                match = [n for n in pinned if pdf_runtime.normal(n) == name]
                self.assertEqual(len(match), 1, name)
                self.assertEqual(pinned[match[0]][0], version)
                self.assertIn(platform, pinned[match[0]][1])

    def test_requirements_txt_includes_the_renderer(self):
        text = (ROOT / 'requirements.txt').read_text(encoding='utf-8')
        self.assertIn('-r requirements-pdf.txt', text.splitlines())

    def test_the_folder_is_never_committed_or_packaged(self):
        self.assertIn('desmou/api/pdf-runtime/', (ROOT / '.gitignore').read_text(encoding='utf-8').splitlines())
        build = runpy.run_path(str(ROOT / 'tools/build_app.py'))
        self.assertTrue(any(p.search('desmou/api/pdf-runtime/cpython-313-win-amd64/wasmtime/x.dll') for p in build['FORBIDDEN']))


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.base = Path(tempfile.mkdtemp())
        self.addCleanup(lambda: __import__('shutil').rmtree(self.base, ignore_errors=True))

    def good(self, target):
        for name, version in pdf_runtime.pins('win32').items():
            dist_info(target, name, version)
        (target / 'wasmtime').mkdir()

    def test_command_is_the_pinned_wheel_only_install_of_this_python(self):
        command = pdf_runtime.command(Path('T'))
        self.assertEqual(command[:4], [sys.executable, '-m', 'pip', 'install'])
        for flag in ('--require-hashes', '--only-binary=:all:', '--no-deps', '--no-input'):
            self.assertIn(flag, command)
        self.assertEqual(command[command.index('--target') + 1], 'T')
        self.assertEqual(Path(command[command.index('-r') + 1]), ROOT / 'requirements-pdf.txt')
        env = pdf_runtime.pip_env({'PIP_USER': '1', 'PIP_TARGET': '/x', 'PYTHONPATH': '/evil', 'HTTPS_PROXY': 'http://proxy:3128', 'PIP_INDEX_URL': 'https://mirror/simple'})
        self.assertNotIn('PIP_USER', env)
        self.assertNotIn('PIP_TARGET', env)
        self.assertNotIn('PYTHONPATH', env)
        self.assertEqual(env['HTTPS_PROXY'], 'http://proxy:3128')  # the person's proxy and mirror stay: the hashes decide
        self.assertEqual(env['PIP_INDEX_URL'], 'https://mirror/simple')

    def test_install_moves_a_checked_folder_into_place(self):
        pip = FakePip(write=self.good)
        progress = []
        name = pdf_runtime.install(checkpoint=lambda p=None: progress.append(p), base=self.base, run=pip, platform='win32', poll=0.001)
        self.assertEqual(name, pdf_runtime.tag())
        self.assertTrue(pdf_runtime.ready('win32', self.base))
        self.assertEqual(sorted(p.name for p in self.base.iterdir()), [name])  # no temporary folder left
        self.assertEqual(progress[-1], 95)
        self.assertEqual(pdf_runtime.worker_path('win32', self.base), [str(self.base / name)])
        # Again: the old folder is replaced, not merged.
        (self.base / name / 'stale.txt').write_text('x')
        pdf_runtime.install(base=self.base, run=FakePip(write=self.good), platform='win32', poll=0.001)
        self.assertFalse((self.base / name / 'stale.txt').exists())
        self.assertEqual(sorted(p.name for p in self.base.iterdir()), [name])

    def test_failures_are_categories_and_leave_nothing(self):
        cases = [('/usr/bin/python: No module named pip', 'pip'),
                 ("WARNING: Retrying ... NewConnectionError('Failed to establish a new connection')", 'network'),
                 ('ERROR: THESE PACKAGES DO NOT MATCH THE HASHES FROM THE REQUIREMENTS FILE.', 'hash'),
                 ('ERROR: Could not find a version that satisfies the requirement wasmtime==51.0.0', 'wheel'),
                 ('OSError: [Errno 28] No space left on device', 'space'),
                 ("ERROR: Could not install packages due to an OSError: [Errno 13] Permission denied: 'x'", 'permission'),
                 ('something else entirely', 'pip_failed')]
        for output, category in cases:
            with self.subTest(category):
                with self.assertRaises(RuntimeError) as caught:
                    pdf_runtime.install(base=self.base, run=FakePip(returncode=1, output=output), platform='win32', poll=0.001)
                self.assertEqual(str(caught.exception), category)
                self.assertEqual(list(self.base.iterdir()), [])
        # pip "succeeded" with other versions: removed, not used.
        wrong = FakePip(write=lambda t: dist_info(t, 'wasmtime', '50.0.0'))
        with self.assertRaises(RuntimeError) as caught:
            pdf_runtime.install(base=self.base, run=wrong, platform='win32', poll=0.001)
        self.assertEqual(str(caught.exception), 'versions')
        self.assertEqual(list(self.base.iterdir()), [])
        self.assertFalse(pdf_runtime.ready('win32', self.base))

    def test_cancel_kills_pip_and_cleans_up(self):
        pip = FakePip(write=self.good, seconds=30)
        calls = []

        def checkpoint(progress=None):
            calls.append(progress)
            if len(calls) > 3:
                raise InterruptedError()
        with self.assertRaises(InterruptedError):
            pdf_runtime.install(checkpoint=checkpoint, base=self.base, run=pip, platform='win32', poll=0.001)
        self.assertTrue(pip.killed)
        self.assertEqual(list(self.base.iterdir()), [])

    def test_job_reports_pip_failure_as_a_result(self):
        class Ctx:
            def checkpoint(self, progress=None):
                pass
        with self.assertRaises(ValueError):
            pdf_runtime.install_job({}, Ctx())
        with self.assertRaises(ValueError):
            pdf_runtime.install_job({'missing': 'seccomp'}, Ctx())
        with patch('desmou.api.pdf_runtime.install', side_effect=RuntimeError('network')), \
                patch('desmou.api.pdf_wasm_install.install') as asset:
            self.assertEqual(pdf_runtime.install_job({'missing': 'runtime_asset'}, Ctx()), {'error': 'network'})
            asset.assert_not_called()  # the asset only after the packages
        with patch('desmou.api.pdf_runtime.install', return_value='tag'), \
                patch('desmou.api.pdf_wasm_install.install', return_value='b' * 64):
            self.assertEqual(pdf_runtime.install_job({'missing': 'runtime_asset'}, Ctx()), {'runtime': 'tag', 'sha256': 'b' * 64})
            self.assertEqual(pdf_runtime.install_job({'missing': 'runtime'}, Ctx()), {'runtime': 'tag'})
            self.assertEqual(pdf_runtime.install_job({'missing': 'asset'}, Ctx()), {'sha256': 'b' * 64})


class PathTests(unittest.TestCase):
    def test_isolated_worker_uses_only_known_windows_build_architectures(self):
        with patch.object(pdf_runtime, 'worker_path', return_value=[]), \
                patch.dict(os.environ, {'PROCESSOR_ARCHITECTURE': 'untrusted', 'PYTHONPATH': 'private'}):
            for tag, arch in (('win-amd64', 'AMD64'), ('win-arm64', 'ARM64'), ('win32', None)):
                with self.subTest(tag=tag), patch('sysconfig.get_platform', return_value=tag):
                    expected = {'PROCESSOR_ARCHITECTURE': arch} if arch else {}
                    self.assertEqual(pdf_runtime.worker_env({}, 'win32'), expected)
                    for other in ('linux', 'darwin'):
                        self.assertEqual(pdf_runtime.worker_env({}, other), {})

    def test_worker_path_names_only_folders_outside_the_isolated_path(self):
        class Dist:
            def __init__(self, where):
                self.where = where

            def locate_file(self, path):
                return Path(self.where) / path
        with tempfile.TemporaryDirectory() as directory:
            system, user = Path(directory, 'site'), Path(directory, 'user-site')
            system.mkdir()
            user.mkdir()
            where = {'pypdfium2': user, 'pillow': system}

            def distribution(name):
                if name not in where:
                    raise importlib.metadata.PackageNotFoundError(name)
                return Dist(where[name])
            empty = Path(directory, 'none')
            self.assertEqual(pdf_runtime.worker_path('linux', empty, distribution, {system.resolve()}), [str(user.resolve())])
            del where['pypdfium2']
            self.assertEqual(pdf_runtime.worker_path('linux', empty, distribution, {system.resolve()}), [])

    def test_workers_put_the_named_folders_after_their_own(self):
        base = Path(tempfile.gettempdir()).resolve()
        own, stdlib, a, b = (str(base / name) for name in ('own', 'stdlib', 'a', 'b'))
        # The Linux worker imports `resource` (Linux only) and never runs elsewhere.
        for worker in ('pdf_worker.py', 'pdf_wasm_worker.py') if sys.platform == 'linux' else ('pdf_wasm_worker.py',):
            with self.subTest(worker):
                code = runpy.run_path(str(ROOT / 'desmou/api' / worker), run_name='not_main')
                path = [own, stdlib]
                with patch.dict(os.environ, {'DESMOU_PDF_PATH': os.pathsep.join([a, 'relative', b])}), \
                        patch.object(sys, 'path', path):
                    code['use_path']()
                self.assertEqual(path, [own, a, b, stdlib])  # absolute folders only

    def test_renderer_missing_counts_the_folder(self):
        from desmou.api.pdf_preview import renderer_missing
        none = lambda name: None  # noqa: E731
        self.assertEqual(renderer_missing('linux', find=none, library=lambda n: 'x', runtime=lambda: False), 'runtime')
        self.assertIsNone(renderer_missing('linux', find=none, library=lambda n: 'x', runtime=lambda: True))
        self.assertEqual(renderer_missing('linux', find=none, library=lambda n: None, runtime=lambda: True), 'seccomp')

        class File:
            def __init__(self, present):
                self.present = present

            def is_file(self):
                return self.present
        missing = lambda name: (_ for _ in ()).throw(importlib.metadata.PackageNotFoundError(name))  # noqa: E731
        self.assertIsNone(renderer_missing('win32', version=missing, asset=File(True), runtime=lambda: True))
        self.assertEqual(renderer_missing('win32', version=missing, asset=File(False), runtime=lambda: True), 'asset')
        self.assertEqual(renderer_missing('darwin', version=lambda n: '50.0.0', asset=File(True), runtime=lambda: False), 'runtime')
        self.assertEqual(renderer_missing('win32', frozen=True, runtime=lambda: True), 'package')


class ExternalTests(unittest.TestCase):
    def test_tickets_are_bounded(self):
        now = [0.0]
        store = ExternalPdfs(clock=lambda: now[0])
        first = store.put(b'%PDF-1.4 a', 'a.pdf')
        self.assertRegex(first, r'^[A-Za-z0-9_-]{43}$')
        for _ in range(MAX_USES):
            self.assertEqual(store.get(first), (b'%PDF-1.4 a', 'a.pdf'))
        self.assertIsNone(store.get(first))  # used up
        second = store.put(b'%PDF-1.4 b', 'b.pdf')
        now[0] += TTL
        self.assertIsNone(store.get(second))  # expired
        tickets = [store.put(b'%%PDF-1.4 %d' % i, 'x.pdf') for i in range(MAX_TICKETS + 2)]
        self.assertIsNone(store.get(tickets[0]))  # the oldest made room
        self.assertIsNotNone(store.get(tickets[-1]))
        self.assertEqual(len(store.items), MAX_TICKETS)
        for bad in ('', 'x' * 43 + '/', '../' * 15, None, 'A' * 42):
            self.assertIsNone(store.get(bad))

    def test_file_name(self):
        self.assertEqual(file_name({'path': '1o/Κυκλώματα/2024 Φεβ.pdf'}), '2024 Φεβ.pdf')
        self.assertEqual(file_name({'path': 'a/b/"evil\\name<>.pdf'}), '_evil_name_.pdf')
        self.assertEqual(file_name({'file': 'a' * 64}), 'document.pdf')
        self.assertEqual(file_name({'path': 'x/notes.txt'}), 'document.pdf')


class RouteTests(unittest.TestCase):
    def setUp(self):
        from desmou.api.server import Server
        self.s = Server(tempfile.mkdtemp())
        self.t = threading.Thread(target=self.s.serve_forever)
        self.t.start()
        self.addCleanup(self.close)
        self.pdf = runpy.run_path(str(ROOT / 'tests/test_pdf_preview.py'))['fixture']()

    def close(self):
        self.s.shutdown()
        self.t.join()
        self.s.server_close()
        self.s.scheduler.close()

    def req(self, path, method='GET', body=None, headers=None):
        c = http.client.HTTPConnection('127.0.0.1', self.s.server_port, timeout=5)
        try:
            c.request(method, path, body, headers or {})
            r = c.getresponse()
            return r.status, dict(r.getheaders()), r.read()
        finally:
            c.close()

    def auth(self):
        return {'X-DesMou-Session': self.s.secret, 'Origin': self.s.origin, 'Content-Type': 'application/json'}

    def test_install_route_accepts_the_packages(self):
        self.assertEqual(self.req('/api/ready', 'POST', '{}', self.auth())[0], 200)
        with patch('desmou.api.server.renderer_missing', return_value='runtime'), \
                patch('desmou.api.pdf_runtime.install', return_value='tag') as install, \
                patch('desmou.api.pdf_wasm_install.install') as asset:
            status, _, body = self.req('/api/pdf-renderer/install', 'POST', '{}', self.auth())
            self.assertEqual(status, 202)
            key = json.loads(body)['id']
            for _ in range(200):
                job = json.loads(self.req('/api/jobs/' + key, headers=self.auth())[2])
                if job['state'] == 'succeeded':
                    break
                time.sleep(0.01)
            self.assertEqual(job['result'], {'runtime': 'tag'})
            install.assert_called_once()
            asset.assert_not_called()

    def test_chromium_viewer_ticket(self):
        ref = {'snapshot': 'a' * 64, 'path': '1o/Θέμα 1.pdf', 'blob': 'b' * 40}
        body = json.dumps({'ref': ref})
        with patch('desmou.api.pdf_http.renderer_missing', return_value=None):
            self.assertEqual(self.req('/api/pdf-external', 'POST', body, self.auth())[0], 409)  # DesMou's renderer works
        with patch('desmou.api.pdf_http.renderer_missing', return_value='runtime'), \
                patch('desmou.api.pdf_http.pdf_bytes', return_value=self.pdf):
            self.assertEqual(self.req('/api/pdf-external', 'POST', body, {'Origin': self.s.origin, 'Content-Type': 'application/json'})[0], 403)
            self.assertEqual(self.req('/api/pdf-external', 'POST', json.dumps({'ref': ref, 'x': 1}), self.auth())[0], 400)
            status, _, answer = self.req('/api/pdf-external', 'POST', body, self.auth())
            self.assertEqual(status, 200)
            url = json.loads(answer)['url']
            self.assertRegex(url, r'^/pdf-external/[A-Za-z0-9_-]{43}$')
        status, headers, data = self.req(url, headers={'Sec-Fetch-Site': 'same-origin'})
        self.assertEqual(status, 200)
        self.assertEqual(data, self.pdf)
        self.assertEqual(headers['Content-Type'], 'application/pdf')
        self.assertEqual(headers['Content-Disposition'], "inline; filename*=UTF-8''%CE%98%CE%AD%CE%BC%CE%B1%201.pdf")
        self.assertIn("default-src 'none'", headers['Content-Security-Policy'])  # DesMou's CSP: Chromium's viewer still shows it
        self.assertEqual(headers['Cache-Control'], 'no-store')
        self.assertNotIn('Accept-Ranges', headers)
        self.assertEqual(self.req(url, headers={'Sec-Fetch-Site': 'cross-site'})[0], 403)  # not from another site
        self.assertEqual(self.req(url, headers={'Origin': 'http://evil.example'})[0], 403)
        self.assertEqual(self.req('/pdf-external/' + 'A' * 43)[0], 404)
        self.assertEqual(self.req('/pdf-external/../api/status')[0], 404)
        with patch('desmou.api.pdf_http.renderer_missing', return_value='runtime'), \
                patch('desmou.api.pdf_http.pdf_bytes', return_value=b'<html>not a pdf'):
            self.assertEqual(self.req('/api/pdf-external', 'POST', body, self.auth())[0], 400)
        with patch('desmou.api.pdf_http.renderer_missing', return_value='runtime'), \
                patch('desmou.api.pdf_http.pdf_bytes', side_effect=KeyError('PDF not cached')):
            self.assertEqual(self.req('/api/pdf-external', 'POST', body, self.auth())[0], 404)


if __name__ == '__main__':
    unittest.main()
