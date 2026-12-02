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



def undo_method(browser):
    """How this engine's test browser undoes a script-made insert, probed on a blank page of
    its own (no test's history touched): 'keys' (Ctrl+Z, Ctrl+Shift+Z), 'command' (the
    engine's undo command, where its test build binds no keys), or None where neither undoes
    even there; then a test cannot measure undo in that engine and says so (USER D257)."""
    page = browser.new_page()
    try:
        page.set_content('<textarea></textarea>')
        value = lambda: page.eval_on_selector('textarea', 't => t.value')
        insert = "() => { const t = document.querySelector('textarea'); t.focus(); t.value = ''; return document.execCommand('insertText', false, 'ab'); }"
        if not page.evaluate(insert) or value() != 'ab':
            return None
        page.keyboard.press('Control+z')
        if value() == '':
            page.keyboard.press('Control+Shift+z')
            if value() == 'ab':
                return 'keys'
        page.evaluate(insert)
        page.evaluate("() => { document.querySelector('textarea').focus(); document.execCommand('undo'); }")
        if value() == '':
            page.evaluate("() => { document.querySelector('textarea').focus(); document.execCommand('redo'); }")
            if value() == 'ab':
                return 'command'
        return None
    finally:
        page.close()


UNDO_SAID = {'keys': 'Ctrl+Z', 'command': "the engine's undo command (its test build binds no Ctrl+Z)",
             None: "not measurable in this engine's test build (it undoes nothing, even on a blank page)"}


def undo(locator, method, redo=False):
    """Undo (or redo) in the editable `locator` by the probed method (`undo_method`)."""
    if method == 'keys':
        locator.press('Control+Shift+z' if redo else 'Control+z')
    else:
        locator.evaluate("(e, redo) => { e.focus(); document.execCommand(redo ? 'redo' : 'undo'); }", redo)
