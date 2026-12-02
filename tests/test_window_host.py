"""USER D256/D257: where DesMou shows itself. A Chromium-family app window when one exists, else
DesMou's own window with the system's web view (pywebview, optional), else the default browser;
`--browser` and `--window` choose. No window is opened here (the real ones: the launcher's
`--smoke-browser`, in the CI on Windows, macOS and Linux, and tools/window_smoke notes)."""
import io
import re
import sys
import tempfile
import types
import unittest
from contextlib import redirect_stderr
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
