"""The browser engine the e2e tools drive (USER D256, D257).

Every browser is one of three engines, so DesMou is checked on those three rather than on
browsers one by one: Chromium (Chrome, Edge, Brave, Opera, Vivaldi), Firefox (Gecko) and
WebKit (Safari, and the system web view of macOS and Linux that DesMou's own window uses).

    DESMOU_E2E_ENGINE=chromium|firefox|webkit python -m tools.<name>_e2e      (default chromium)

Chromium's own instruments stay Chromium-only and are skipped elsewhere, never faked: the
DevTools protocol (heap and DOM counters, its accessibility tree), long-task timing, the
renderer processes' memory, and the clipboard permissions of the test library.
"""
import os

ENGINES = ('chromium', 'firefox', 'webkit')


def engine(env=None):
    name = (os.environ if env is None else env).get('DESMOU_E2E_ENGINE', 'chromium')
    if name not in ENGINES:
        raise ValueError('DESMOU_E2E_ENGINE must be one of ' + ', '.join(ENGINES))
    return name


def chromium(env=None):
    return engine(env) == 'chromium'


def launch(playwright, **options):
    """The engine's browser, headless unless asked; Chromium-only options dropped elsewhere."""
    options.setdefault('headless', True)
    if not chromium():
        options.pop('chromium_sandbox', None)
        options.pop('args', None)
    return getattr(playwright, engine()).launch(**options)


def clipboard_permissions():
    """The test library grants clipboard access only in Chromium; elsewhere a test checks what
    the page shows after a copy instead of reading the clipboard back."""
    return ['clipboard-read', 'clipboard-write'] if chromium() else []
