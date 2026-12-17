"""USER D256/D257: where DesMou shows itself. A Chromium-family app window when one exists, else
DesMou's own window with the system's web view (pywebview, optional), else the default browser;
`--browser` and `--window` choose. No window is opened here (the real ones: the launcher's
`--smoke-browser`, in the CI on Windows, macOS and Linux, and tools/window_smoke notes)."""
import io
import json
import os
import re
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from desmou.__main__ import main
from desmou.api import embedded, launcher
from desmou.api.server import Server

ROOT = Path(__file__).resolve().parents[1]


class ChooseHost(unittest.TestCase):
    def choose(self, tab=False, window=False, exe=None, gui=None, env=None):
        with mock.patch.object(launcher, 'find_browser', return_value=exe), \
             mock.patch.object(embedded, 'backend', return_value=gui):
            return launcher.choose_host(tab, window, env={} if env is None else env, platform='linux')

    def test_order(self):
        self.assertEqual(self.choose(exe='/usr/bin/chromium', gui='gtk'), ('app', '/usr/bin/chromium'))  # the tested path first
        self.assertEqual(self.choose(exe=None, gui='gtk'), ('window', 'gtk'))
        self.assertEqual(self.choose(exe=None, gui=None), ('tab', None))  # never a dead end

    def test_explicit_choices(self):
        self.assertEqual(self.choose(tab=True, exe='/usr/bin/chromium', gui='gtk'), ('tab', None))
        self.assertEqual(self.choose(window=True, exe='/usr/bin/chromium', gui='gtk'), ('window', 'gtk'))
        host, message = self.choose(window=True, exe='/usr/bin/chromium', gui=None)
        self.assertIsNone(host)
        self.assertIn('requirements-window.txt', message)

    def test_a_named_browser_that_does_not_exist_is_an_error(self):
        host, message = self.choose(exe=None, gui='gtk', env={'DESMOU_BROWSER': 'no-such-browser'})
        self.assertIsNone(host)
        self.assertIn('DESMOU_BROWSER', message)

    def test_launch_says_why_and_stops_only_when_a_choice_cannot_be_met(self):
        err = io.StringIO()
        with mock.patch.object(launcher, 'choose_host', return_value=(None, launcher.NO_WINDOW)), redirect_stderr(err):
            self.assertEqual(launcher.launch(window=True), 2)
        self.assertIn('pywebview', err.getvalue())
        for host, words in (('window', 'its own window'), ('tab', 'default browser')):
            self.assertIn(words, launcher.FALLBACK[host])


class Backend(unittest.TestCase):
    def modules(self, **present):
        """sys.modules with the named modules present (fakes) or absent (None blocks the import)."""
        values = {name: (types.ModuleType(name) if on else None) for name, on in present.items()}
        return mock.patch.dict(sys.modules, values)

    def test_no_pywebview(self):
        with self.modules(webview=False):
            for platform in ('win32', 'darwin', 'linux'):
                self.assertIsNone(embedded.backend(platform, {'DISPLAY': ':0'}))

    def test_windows_needs_pythonnet_and_never_mshtml(self):
        with self.modules(webview=True, clr_loader=False):
            self.assertIsNone(embedded.backend('win32', {}))
        with self.modules(webview=True, clr_loader=True):
            self.assertEqual(embedded.backend('win32', {}), 'edgechromium')

    def test_macos_needs_pyobjc_webkit(self):
        with self.modules(webview=True, WebKit=False):
            self.assertIsNone(embedded.backend('darwin', {}))
        with self.modules(webview=True, WebKit=True):
            self.assertEqual(embedded.backend('darwin', {}), 'cocoa')

    def test_linux_needs_a_display(self):
        with self.modules(webview=True):
            self.assertIsNone(embedded.backend('linux', {}))

    def test_proxy_tools_stand_in(self):
        with mock.patch.dict(sys.modules, {'proxy_tools': None}):
            sys.modules.pop('proxy_tools')
            real = sys.meta_path[:]
            try:
                class Block:  # proxy_tools is not installed
                    def find_spec(self, name, *_):
                        if name == 'proxy_tools':
                            raise ImportError(name)
                sys.meta_path.insert(0, Block())
                embedded._proxy_tools()
                prop = sys.modules['proxy_tools'].module_property(lambda: [1, 2])
                self.assertEqual(list(prop), [1, 2])
                self.assertEqual(prop, [1, 2])
            finally:
                sys.meta_path[:] = real


class WindowsBoot(unittest.TestCase):
    def test_static_styles_in_original_order_keep_intro_and_deferred_scripts(self):
        from desmou.api.server import ASSETS, ROOT as web_root
        assets = {k: ((web_root / name).read_bytes(), mime) for k, (name, mime) in ASSETS.items()}
        original = dict(assets)
        embedded.prepare_window_styles(assets)
        before, after = original['/'][0], assets['/'][0]
        self.assertIn('/window-shell.css', assets)
        self.assertEqual(assets['/'][1], original['/'][1])
        self.assertEqual(before.split(b'href="/app.css"')[0],
                         after.split(b'href="/window-shell.css"')[0])
        link = rb'<link rel="stylesheet" href="([^"]+)">'
        self.assertEqual(re.sub(link, b'', before), re.sub(link, b'', after))
        def all_css(data):
            return b'\n'.join(assets[path.decode()][0] for path in re.findall(link, data))
        self.assertEqual(all_css(before), all_css(after))
        self.assertEqual(len(re.findall(link, after)), 3)
        self.assertTrue(all(assets[k] == v for k, v in original.items() if k != '/'))
        once = dict(assets)
        embedded.prepare_window_styles(assets)
        self.assertEqual(assets, once)

    def test_unrecognized_shell_falls_back_without_partial_changes(self):
        mime = 'text/css; charset=utf-8'
        first = b'<head><link rel="stylesheet" href="/app.css">'
        last = b'<link rel="stylesheet" href="/other.css"></head>'
        for extra, css in ((b'', None), (b'', (b'@import "other";', mime)),
                           (b'', (b'<html>', 'text/html')),
                           (b'<script src="/other.js"></script>', (b'p{}', mime)),
                           (b'<link rel="stylesheet" media="print" href="/p.css">', (b'p{}', mime))):
            assets = {'/': (first + extra + last, 'text/html'), '/app.css': (b'body{}', mime)}
            if css:
                assets['/other.css'] = css
            original = dict(assets)
            embedded.prepare_window_styles(assets)
            self.assertEqual(assets, original)

    def test_webview2_alone_uses_fresh_profile_in_private_mode(self):
        for gui in ('edgechromium', 'cocoa', 'gtk', 'qt'):
            with self.subTest(gui=gui), tempfile.TemporaryDirectory() as root:
                fake = mock.Mock()
                w = embedded.Window.__new__(embedded.Window)
                w.gui, w.closed = gui, mock.Mock()
                watch = mock.Mock()
                with mock.patch.dict(sys.modules, {'webview': fake}):
                    w.run(watch, profile=root)
                extra = {'storage_path': root} if gui == 'edgechromium' else {}
                fake.start.assert_called_once_with(watch, gui=gui, private_mode=True, debug=False, **extra)

    def test_app_launcher_output_round_trips_through_startup_benchmark(self):
        from tools import startup_benchmark
        with tempfile.TemporaryDirectory() as root, \
                mock.patch.dict(os.environ, DESMOU_STARTUP_PROFILE='1',
                                DESMOU_SMOKE_DATA_ROOT=str(Path(root).resolve())), \
                mock.patch.object(launcher, 'choose_host', return_value=('app', 'test-browser')), \
                mock.patch.object(launcher, 'Server') as server, \
                mock.patch.object(launcher, 'launch_options', return_value={}), \
                mock.patch.object(launcher.subprocess, 'Popen') as browser, \
                redirect_stdout(io.StringIO()) as out:
            s = server.return_value
            s.origin, s.launch_replayed = 'http://127.0.0.1:8080', False
            s.issue_launch_ticket.return_value = 'PRIVATE_LAUNCH_VALUE'

            def ready(_timeout):
                profile = s.startup_profile
                profile.mark('document')
                profile.mark('asset')
                profile.claim(25)
                profile.mark('ready')
                profile.mark('usable')
                profile.usable.set()
                return True

            s.ready.wait.side_effect = ready
            browser.return_value.poll.return_value = 0
            self.assertEqual(launcher.launch(smoke=True), 0)
            self.assertNotIn('PRIVATE_LAUNCH_VALUE', out.getvalue())
            # Feed the launcher's two actual lines to the same reader as the
            # cold probe and the 20-sample batches. Never launch a real browser.
            child = browser.return_value
            child.stdout = io.StringIO(out.getvalue())
            child.wait.return_value = 0
            sample = startup_benchmark.measure_start(root, 1, 1)
            phases = sample['launch_phases_ms']
            self.assertEqual(set(phases), startup_benchmark.APP_PHASES)
            self.assertEqual(phases['claim_margin_ms'], 25000)
            self.assertIn('spawn_to_claim_check_ms', phases)

    def test_timeout_freezes_the_last_observed_stage_before_window_close(self):
        for seen in ((), ('document',), ('document', 'asset'), ('document', 'asset', 'ready')):
            with self.subTest(seen=seen), tempfile.TemporaryDirectory() as root, \
                    mock.patch.dict(os.environ, DESMOU_STARTUP_PROFILE='1',
                                    DESMOU_SMOKE_DATA_ROOT=str(Path(root).resolve())), \
                    mock.patch.object(launcher, 'choose_host', return_value=('window', 'edgechromium')), \
                    mock.patch.object(launcher, 'Server') as server, \
                    mock.patch.object(launcher, 'launch_options', return_value={}), \
                    mock.patch.object(embedded, 'Window') as window, \
                    mock.patch.object(launcher, 'time', wraps=launcher.time) as clock, \
                    redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()) as out:
                s, w = server.return_value, window.return_value
                s.origin, s.assets, s.launch_replayed = 'http://127.0.0.1:8080', {'/': (b'', '')}, False
                s.issue_launch_ticket.return_value = 'PRIVATE_LAUNCH_VALUE'
                s.stop.is_set.return_value = False
                s.ready.wait.return_value = 'ready' in seen
                w.alive.return_value = True
                clock.monotonic.side_effect = [100, 120]

                def run(watch, *, profile):
                    w.on_shown.call_args.args[0]()
                    for key in seen:
                        s.startup_profile.mark(key)
                    w.close.side_effect = lambda: s.startup_profile.mark('usable')
                    watch()

                w.run.side_effect = run
                self.assertEqual(launcher.launch(window=True, smoke=True), 2)
                self.assertNotIn('PRIVATE_LAUNCH_VALUE', out.getvalue())
                data = json.loads(out.getvalue().splitlines()[-1])
                self.assertEqual(data['failure'], 'bootstrap_timeout' if 'ready' in seen
                                 else 'authenticated_ready_timeout')
                expected = {'form_shown', *('last_asset' if key == 'asset' else key for key in seen)}
                self.assertEqual(set(data['bootstrap']['since_spawn_ms']), expected)
                self.assertEqual(set(data['bootstrap']['markers']), expected | {'spawn'})
                self.assertIn('usable', s.startup_profile.diagnostic()['markers'])
                self.assertNotIn('ready_to_shutdown_ms', data['launch_phases_ms'])
                self.assertEqual(clock.monotonic.call_count, 2)

    def test_early_native_exit_does_not_confirm_a_smoke_launch(self):
        with tempfile.TemporaryDirectory() as root, mock.patch.dict(os.environ,
                DESMOU_STARTUP_PROFILE='1', DESMOU_SMOKE_DATA_ROOT=str(Path(root).resolve())), \
                mock.patch.object(launcher, 'choose_host', return_value=('window', 'edgechromium')), \
                mock.patch.object(embedded, 'Window') as window, \
                redirect_stderr(io.StringIO()), redirect_stdout(io.StringIO()) as out:
            self.assertEqual(launcher.launch(window=True, smoke=True), 2)
            profile = window.return_value.run.call_args.kwargs['profile']
            self.assertFalse(Path(profile).exists())
        self.assertNotIn('readiness confirmed', out.getvalue())
        report = json.loads(out.getvalue().splitlines()[-1])
        self.assertEqual(report['failure'], 'browser_exit')
        self.assertNotIn('ready_to_shutdown_ms', report['launch_phases_ms'])
        self.assertNotIn('#boot', out.getvalue())


class PageKnowsItsHost(unittest.TestCase):
    def test_ready_reply_names_the_host(self):
        with tempfile.TemporaryDirectory() as root:
            server = Server(root)
            try:
                self.assertEqual(server.app_host, 'app')
                self.assertTrue(server.host.startswith('127.0.0.1:'))  # the Host check is a different field
                server.app_host = 'window'
                handler = types.SimpleNamespace(server=server)
                from desmou.api.server import Handler
                self.assertEqual(Handler.mark_ready(handler)['host'], 'window')
            finally:
                server.server_close()
                server.scheduler.close()

    def test_window_flag(self):
        err = io.StringIO()
        with redirect_stderr(err), self.assertRaises(SystemExit) as stop:
            main(['--window', '--browser'])
        self.assertEqual(stop.exception.code, 2)
        with mock.patch('desmou.api.launcher.launch', return_value=0) as launch:
            self.assertEqual(main(['--window', '--smoke-browser', '--lang', 'el']), 0)
        launch.assert_called_once_with(False, 'el', True, window=True)


class Pins(unittest.TestCase):
    def test_requirements_window(self):
        text = (ROOT / 'requirements-window.txt').read_text(encoding='utf-8')
        self.assertIn('--only-binary :all:', text)
        self.assertIn('--require-hashes', text)
        self.assertIn('--no-deps', text)  # how it is installed (proxy_tools is DesMou's own)
        pins = dict(re.findall(r'^([A-Za-z0-9_.-]+)==([0-9][0-9A-Za-z.]*)', text, re.M))
        self.assertEqual(pins['pywebview'], '6.2.1')
        self.assertNotIn('proxy_tools', pins)
        for name in ('pythonnet', 'clr_loader', 'cffi', 'pycparser'):
            self.assertRegex(text, re.escape(name) + r'==[^\n]*sys_platform == "win32"')
        for name in ('pyobjc-core', 'pyobjc-framework-WebKit'):
            self.assertRegex(text, re.escape(name) + r'==[^\n]*sys_platform == "darwin"')
        for block in re.split(r'\n(?=[A-Za-z])', text.split('--require-hashes\n', 1)[1].strip()):
            self.assertRegex(block, r'--hash=sha256:[0-9a-f]{64}')


if __name__ == '__main__':
    unittest.main()
