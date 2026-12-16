"""T014-A: a DesMou packaged by tools/build_app.py (PyInstaller, `sys.frozen`), without building one."""
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from desmou import packaged
from desmou import tls


class Frozen:
    """`sys.frozen` as PyInstaller sets it, for the duration of a test."""
    def __enter__(self):
        sys.frozen = True
        return self

    def __exit__(self, *exc):
        del sys.frozen


class EntryPoint(unittest.TestCase):
    def test_packaged_flag(self):
        self.assertFalse(packaged())
        with Frozen():
            self.assertTrue(packaged())
        self.assertFalse(packaged())

    def test_windowed_build_has_no_console(self):
        from desmou.__main__ import quiet_streams
        with patch.object(sys, 'stdout', None), patch.object(sys, 'stderr', None):
            quiet_streams()
            try:
                print('nowhere')
                print('nowhere', file=sys.stderr)
                self.assertEqual(Path(sys.stdout.name), Path(os.devnull))
            finally:
                sys.stdout.close()
                sys.stderr.close()

    def test_report_file_only_in_a_package(self):
        from desmou.__main__ import report_stream, REPORT
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'report.txt'
            self.assertIsNone(report_stream({REPORT: str(target)}))  # source checkout: ignored
            self.assertFalse(target.exists())
            with Frozen():
                self.assertIsNone(report_stream({}))
                for bad in ('report.txt', str(Path(directory) / 'missing' / 'report.txt')):
                    with self.assertRaises(ValueError):
                        report_stream({REPORT: bad})
                saved = sys.stdout, sys.stderr
                try:
                    stream = report_stream({REPORT: str(target)})
                    print('DesMou browser readiness confirmed')
                    print('{"launch_phases_ms": {}}', file=sys.stderr)
                    stream.close()
                finally:
                    sys.stdout, sys.stderr = saved
            self.assertEqual(target.read_text(encoding='utf-8').splitlines(),
                             ['DesMou browser readiness confirmed', '{"launch_phases_ms": {}}'])

    def test_programs_started_by_a_package_get_the_persons_library_path(self):
        from desmou.__main__ import child_environment
        sys._MEIPASS = os.path.join(tempfile.gettempdir(), 'bundle')
        try:
            env = {'LD_LIBRARY_PATH': sys._MEIPASS, 'LD_LIBRARY_PATH_ORIG': '/opt/mine', 'PATH': 'x'}
            self.assertEqual(child_environment(env), {'LD_LIBRARY_PATH': '/opt/mine', 'PATH': 'x'})
            env = {'LD_LIBRARY_PATH': sys._MEIPASS + os.pathsep + '/opt/other'}
            self.assertEqual(child_environment(env), {})
            env = {'LD_LIBRARY_PATH': '/opt/mine'}  # not the bundle's: left as it is
            self.assertEqual(child_environment(env), {'LD_LIBRARY_PATH': '/opt/mine'})
        finally:
            del sys._MEIPASS

    def test_package_check_in_the_source_checkout(self):
        from desmou.__main__ import main
        out = io.StringIO()
        with patch.object(sys, 'stdout', out):
            code = main(['--package-check'])
        result = json.loads(out.getvalue())
        self.assertEqual(set(result), {'desmou', 'packaged', 'platform', 'machine', 'python', 'web', 'sqlite', 'tls',
                                       'pdf_renderer_missing', 'modules', 'runtime', 'child_library_path_is_bundle', 'ok'})
        self.assertTrue(result['runtime']['ssl'] and result['runtime']['sqlite3'])
        self.assertTrue(result['sqlite']['study_roundtrip'])
        self.assertFalse(result['packaged'])
        self.assertEqual(result['web']['missing'], [])
        self.assertTrue(result['web']['root_present'])
        self.assertGreater(result['modules']['count'], 50)
        self.assertEqual(set(result['tls']['fallback']), {'source', 'ca_certs', 'ms'})
        self.assertEqual(code, 0 if result['ok'] else 1)
        self.assertNotIn(str(Path.home()), out.getvalue())

    def test_reopening_the_package_must_not_revive_a_cleared_draft(self):
        from desmou import package_check
        from desmou.library import Library
        recent = Library.recent_studies

        def faulty(library, before=None):
            data = recent(library, before)
            data['items'][1]['draft'] = True
            return data

        with patch.object(Library, 'recent_studies', faulty):
            self.assertFalse(package_check.study_roundtrip())

    def test_recovery_failure_blocks_package_without_disclosing_paths(self):
        from desmou import package_check
        with patch.object(package_check, 'study_roundtrip', side_effect=OSError('private-marker')):
            result = package_check.report()
        self.assertFalse(result['ok'])
        self.assertFalse(result['sqlite']['study_roundtrip'])
        self.assertNotIn('private-marker', str(result))

    def test_package_check_fails_on_a_missing_interface_file(self):
        from desmou import package_check
        from desmou.api import server
        with patch.dict(server.ASSETS, {'/missing.js': ('missing.js', 'text/javascript')}):
            self.assertEqual(package_check.web_files()['missing'], ['missing.js'])


class ServerBind(unittest.TestCase):
    def test_no_reverse_dns_lookup_at_start(self):
        # D197: http.server's server_bind asked for socket.getfqdn('127.0.0.1'), 35 s on a macOS runner.
        from desmou.api.server import Server
        with tempfile.TemporaryDirectory() as root, patch('socket.getfqdn', side_effect=AssertionError('reverse lookup')), \
                patch('socket.gethostbyaddr', side_effect=AssertionError('reverse lookup')):
            server = Server(Path(root))
            try:
                self.assertEqual(server.server_name, '127.0.0.1')
                self.assertEqual(server.server_port, server.socket.getsockname()[1])
                self.assertEqual(server.origin, 'http://127.0.0.1:%d' % server.server_port)
            finally:
                server.server_close()
                server.scheduler.close()


class PdfInAPackage(unittest.TestCase):
    def test_renderer_missing_says_package(self):
        from desmou.api.pdf_preview import renderer_missing
        for platform in ('win32', 'darwin', 'linux', 'freebsd'):
            self.assertEqual(renderer_missing(platform, frozen=True), 'package')
        with Frozen():
            self.assertEqual(renderer_missing(), 'package')

    def test_render_never_spawns_desmou_itself(self):
        from desmou.api import pdf_preview
        with Frozen(), patch('desmou.api.pdf_preview.supervise') as spawn:
            with self.assertRaisesRegex(OSError, 'packaged build'):
                pdf_preview.render(b'%PDF-1.4\n', 1, 100)
            spawn.assert_not_called()


class CertificateAuthorities(unittest.TestCase):
    class Context:
        def __init__(self, count): self.count = count
        def cert_store_stats(self): return {'x509_ca': self.count}

    class Paths:
        def __init__(self, capath, cafile=None): self.capath, self.cafile = capath, cafile

    def test_default_usable(self):
        none = self.Paths(None)
        self.assertTrue(tls.default_usable(self.Context(3), none))
        self.assertFalse(tls.default_usable(self.Context(0), none))
        self.assertTrue(tls.default_usable(None, self.Paths(None, '/etc/ssl/cert.pem')))  # nothing loaded
        directory = self.Paths('/etc/ssl/certs')
        self.assertTrue(tls.default_usable(None, directory, isdir=lambda p: True, listdir=lambda p: ['a.0']))
        self.assertFalse(tls.default_usable(self.Context(0), directory, isdir=lambda p: True, listdir=lambda p: []))
        self.assertFalse(tls.default_usable(self.Context(0), directory, isdir=lambda p: False, listdir=lambda p: ['a.0']))

    def test_candidate_per_platform(self):
        fedora = lambda path: path == '/etc/pki/tls/certs/ca-bundle.crt'
        self.assertEqual(tls.candidate('linux', exists=fedora), ('file', '/etc/pki/tls/certs/ca-bundle.crt'))
        both = lambda path: path in ('/etc/ssl/certs/ca-certificates.crt', '/etc/ssl/cert.pem')
        self.assertEqual(tls.candidate('linux', exists=both), ('file', '/etc/ssl/certs/ca-certificates.crt'))
        self.assertIsNone(tls.candidate('linux', exists=lambda path: False))
        pem = tls.BEGIN + b'\nAAAA\n-----END CERTIFICATE-----\n'
        self.assertEqual(tls.candidate('darwin', export=lambda: pem), ('keychain', pem))
        def refused():
            raise OSError('no keychain')
        self.assertIsNone(tls.candidate('darwin', export=refused))
        self.assertIsNone(tls.candidate('win32'))

    def test_macos_export_is_checked(self):
        class Result:
            def __init__(self, code, out): self.returncode, self.stdout = code, out
        calls = []
        def run(args, **kw):
            calls.append((args, kw))
            return Result(0, tls.BEGIN + b'\n')
        self.assertTrue(tls.macos_roots(run).startswith(tls.BEGIN))
        self.assertEqual(calls[0][0], ['/usr/bin/security', 'find-certificate', '-a', '-p', tls.MAC_ROOTS])
        self.assertTrue(calls[0][1]['capture_output'])
        for code, out in ((1, tls.BEGIN), (0, b''), (0, b'garbage'), (0, tls.BEGIN + b'x' * tls.MAX_PEM)):
            with self.assertRaises(OSError):
                tls.macos_roots(lambda args, **kw: Result(code, out))

    def test_ensure_sets_only_what_is_missing(self):
        with tempfile.TemporaryDirectory() as directory:
            env = {}
            self.assertIsNone(tls.ensure(directory, 'linux', env, usable=lambda: True, find=lambda p: 1 / 0))
            self.assertEqual(env, {})
            for preset in ({'SSL_CERT_FILE': 'x'}, {'SSL_CERT_DIR': 'y'}):
                env = dict(preset)
                self.assertIsNone(tls.ensure(directory, 'linux', env, usable=lambda: 1 / 0))
                self.assertEqual(env, preset)
            env = {}
            note = tls.ensure(directory, 'linux', env, usable=lambda: False, find=lambda p: None)
            self.assertEqual((note['source'], note['ca_certs'], env), (None, 0, {}))
            with patch('desmou.tls.loaded', return_value=140):
                env = {}
                note = tls.ensure(directory, 'darwin', env, usable=lambda: False,
                                  find=lambda p: ('keychain', tls.BEGIN + b'\nAAAA\n'))
                written = Path(directory) / 'tls' / 'system-roots.pem'
                self.assertEqual((note['source'], note['ca_certs'], env), ('keychain', 140, {'SSL_CERT_FILE': str(written)}))
                self.assertTrue(written.read_bytes().startswith(tls.BEGIN))
                self.assertEqual(sorted(p.name for p in written.parent.iterdir()), ['system-roots.pem'])
                env = {}
                note = tls.ensure(directory, 'linux', env, usable=lambda: False, find=lambda p: ('file', '/etc/ssl/cert.pem'))
                self.assertEqual(env, {'SSL_CERT_FILE': '/etc/ssl/cert.pem'})
            with patch('desmou.tls.loaded', return_value=0):  # an unreadable bundle is not used
                env = {}
                note = tls.ensure(directory, 'linux', env, usable=lambda: False, find=lambda p: ('file', '/etc/ssl/cert.pem'))
                self.assertEqual((note['ca_certs'], env), (0, {}))

    def test_a_real_system_bundle_loads(self):
        found = tls.candidate(sys.platform) if sys.platform.startswith('linux') else None
        if found is None:
            self.skipTest('no Linux CA bundle on this computer')
        self.assertGreater(tls.loaded(found[1]), 10)

    def test_launcher_calls_it_only_in_a_package(self):
        from desmou.api.launcher import packaged_tls
        with tempfile.TemporaryDirectory() as directory, patch('desmou.tls.ensure', return_value={'source': None}) as ensure:
            self.assertIsNone(packaged_tls(Path(directory)))
            ensure.assert_not_called()
            with Frozen():
                self.assertEqual(packaged_tls(Path(directory), 'darwin'), {'source': None})
            ensure.assert_called_once_with(Path(directory) / 'cache', 'darwin')
            with Frozen():
                self.assertIsNone(packaged_tls(Path(directory), 'win32'))  # the system store, by Python
            ensure.assert_called_once()
            ensure.side_effect = OSError('read-only')
            with Frozen():
                self.assertIsNone(packaged_tls(Path(directory)))

if __name__ == '__main__':
    unittest.main()
