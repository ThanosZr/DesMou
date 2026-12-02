"""DesMou in its own window with the system's web view (USER D256, D257).

Used when no Chromium-family browser is found (or with `--window`): pywebview (BSD-3-Clause,
optional, `requirements-window.txt`) shows the loopback page in a native window with the web
view the system already has: WebView2 on Windows (Chromium; part of Windows 10 and 11),
WKWebView on macOS (Safari's WebKit), WebKitGTK or Qt WebEngine on Linux. Never the old
Internet Explorer engine (MSHTML): DesMou needs a current engine, so without WebView2 the
launcher falls back to the default browser instead.

The window is private: nothing is stored after it closes, as with the Chromium app window's
temporary profile. pywebview's JavaScript bridge is not used: the page talks only to the
loopback engine, and DesMou's Content Security Policy refuses the bridge's `eval` anyway.
"""
import os
import sys
import threading
import types

TITLE = 'DesMou'


def _proxy_tools():
    """pywebview imports `module_property` from proxy_tools, which PyPI has only as a source
    archive (installing it would build and run code). pywebview uses it only for deprecated
    constants and `webview.screens`, which DesMou never reads; so when proxy_tools is not
    installed, an equivalent lazy property stands in for it (requirements-window.txt installs
    pywebview with --no-deps)."""
    try:
        import proxy_tools  # noqa: F401
        return
    except ImportError:
        pass

    class _Lazy:
        def __init__(self, function):
            self._function = function

        def __getattr__(self, name):
            return getattr(self._function(), name)

        def __iter__(self):
            return iter(self._function())

        def __eq__(self, other):
            return self._function() == other

        def __repr__(self):
            return repr(self._function())

    module = types.ModuleType('proxy_tools')
    module.module_property = _Lazy
    sys.modules.setdefault('proxy_tools', module)


def backend(platform=None, env=None):
    """The pywebview GUI usable on this computer, or None (pywebview, the platform's bindings
    or its web view missing, or no display on Linux). Nothing is started here."""
    platform = sys.platform if platform is None else platform
    env = os.environ if env is None else env
    try:
        _proxy_tools()
        import webview  # noqa: F401
    except Exception:
        return None
    if platform == 'win32':
        try:
            import clr_loader  # noqa: F401  (pythonnet, for WebView2; checked again when the window starts)
        except Exception:
            return None
        return 'edgechromium'
    if platform == 'darwin':
        try:
            import WebKit  # noqa: F401  (pyobjc-framework-WebKit)
        except Exception:
            return None
        return 'cocoa'
    if not (env.get('DISPLAY') or env.get('WAYLAND_DISPLAY')):
        return None
    try:
        import gi
        for version in ('4.1', '4.0'):
            try:
                gi.require_version('WebKit2', version)
                from gi.repository import WebKit2  # noqa: F401
                return 'gtk'
            except (ImportError, ValueError):
                continue
    except Exception:
        pass
    try:
        from qtpy import QtWebEngineWidgets  # noqa: F401
        return 'qt'
    except Exception:
        return None


class Window:
    """One native window on the loopback URL. `run` keeps the GUI on the calling thread (it must
    be the main thread) until the window closes; `watch` runs beside it and may `close` it."""

    def __init__(self, url, gui, title=TITLE, width=1280, height=820):
        _proxy_tools()
        import webview
        webview.settings['ALLOW_DOWNLOADS'] = True  # exports (Markdown, LaTeX, PDF, packs) save as files
        webview.settings['OPEN_EXTERNAL_LINKS_IN_BROWSER'] = True
        webview.settings['OPEN_DEVTOOLS_IN_DEBUG'] = False
        self.gui = gui
        self.closed = threading.Event()
        self.window = webview.create_window(title, url, width=width, height=height, min_size=(640, 480), text_select=True)
        self.window.events.closed += self._closed

    def _closed(self, *_):
        self.closed.set()

    def run(self, watch):
        import webview
        try:
            webview.start(watch, gui=self.gui, private_mode=True, debug=False)
        finally:
            self.closed.set()

    def alive(self):
        return not self.closed.is_set()

    def close(self):
        if self.alive():
            try:
                self.window.destroy()
            except Exception:
                self.closed.set()
