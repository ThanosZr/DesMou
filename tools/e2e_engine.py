"""The browser engine the e2e tools drive (USER D256, D257).

Every browser is one of three engines, so DesMou is checked on those three rather than on
browsers one by one: Chromium (Chrome, Edge, Brave, Opera, Vivaldi), Firefox (Gecko) and
WebKit (Safari, and the system web view of macOS and Linux that DesMou's own window uses).

    DESMOU_E2E_ENGINE=chromium|firefox|webkit python -m tools.<name>_e2e      (default chromium)

Chromium's own instruments stay Chromium-only and are skipped elsewhere, never faked: the
DevTools protocol (heap and DOM counters, its accessibility tree), long-task timing, the
renderer processes' memory, and the clipboard permissions of the test library. A paste made
by a script is used only where the engine gives it its data (`script_paste_carries`).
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


def script_paste_carries(page):
    """Whether a paste event made by a script reaches the page's listener with its data. It does
    in Chromium; an engine that gives such an event no data (Firefox in the CI, USER D257) cannot
    measure a paste handler this way, and the test says so instead of passing it."""
    return page.evaluate('''() => { const i = document.createElement('input'); let got = null;
        i.addEventListener('paste', e => { got = e.clipboardData ? e.clipboardData.getData('text/plain') : null; });
        const dt = new DataTransfer(); dt.setData('text/plain', 'x\\ty');
        i.dispatchEvent(new ClipboardEvent('paste', {clipboardData: dt, bubbles: true, cancelable: true}));
        return got === 'x\\ty'; }''')


def keyboard_undo(browser):
    """Whether Ctrl+Z and Ctrl+Shift+Z undo and redo a script-made insert in this engine's test
    browser (on a blank page of its own, so no test's history is touched). Where they do not
    (a test build without those key bindings), a test undoes with the engine's own undo
    command, the same history, and says so."""
    page = browser.new_page()
    try:
        page.set_content('<textarea></textarea>')
        page.focus('textarea')
        page.evaluate("() => document.execCommand('insertText', false, 'ab')")
        page.keyboard.press('Control+z')
        undone = page.eval_on_selector('textarea', 't => t.value') == ''
        page.keyboard.press('Control+Shift+z')
        return undone and page.eval_on_selector('textarea', 't => t.value') == 'ab'
    finally:
        page.close()


def undo(locator, keys, redo=False):
    """Undo (or redo) in the editable `locator`: by the keys where they work (`keyboard_undo`),
    else by the engine's undo command."""
    if keys:
        locator.press('Control+Shift+z' if redo else 'Control+z')
    else:
        locator.evaluate("(e, redo) => { e.focus(); document.execCommand(redo ? 'redo' : 'undo'); }", redo)
