"""Browser acceptance of «image → equation» from anywhere (D386: USER D262, D264 S1, D370 slices I1–I3), with the MOCK recognizer.

    python -m tools.imgtex_e2e [--engine chromium|firefox|webkit]

Headless, offline, the synthetic catalogue; ``DESMOU_OCR_FAKE_MODEL=1`` gives the MOCK model (no weights: its answer is ``\\frac{a}{b} + N``,
N from the dark pixels it was sent, so a different crop gives a different answer). **This checks the paths, not a reading**: accuracy is the
real model's, measured elsewhere (D144, OPT-042), and nothing here claims it.

Paths: the box «Εικόνα → εξίσωση» opens from the Help's feature (Ctrl+K «image to latex»); a PNG dropped on it is read at once (the MOCK note
shown, the LaTeX editable, the preview drawn); a box dragged on the picture reads only that part (a different answer); a pasted screenshot
waits in the queue and «Next» reads it; «Insert» puts $$…$$ at the caret of the open Markdown solution; a picture pasted on the equation
builder of that solution is read into its code box; a picture dropped on the Markdown source opens the box with it and «Insert» goes back to
that solution; a picture dropped on a LaTeX source is added as a figure and offers «read it as an equation», which opens the box with it; a
PDF dropped on the box is refused with a message. No page error, no request outside DesMou, and the window's Inbox takes none of the drops.
"""
import argparse
import json
import os
import re
import tempfile
from urllib.parse import urlsplit

from tools.browser_e2e import require, running_server
from tools.doctools_e2e import seed_documents
from tools.e2e_engine import launch as launch_engine
from tools.e2e_wait import wait_js
from tools.synthetic_cache import offline_public_sources, seed

# A picture made in the page (a canvas to a PNG File): black strokes on white, so the MOCK model's count of dark pixels depends on the crop.
MAKE = """async ([name, w, h]) => {
  const c = document.createElement('canvas'); c.width = w; c.height = h; const g = c.getContext('2d');
  g.fillStyle = '#fff'; g.fillRect(0, 0, w, h); g.fillStyle = '#000';
  for (let i = 0; i < 9; i++) g.fillRect(20 + i * (w - 60) / 9, 20 + (i % 3) * 30, 14, h / 2);
  g.fillRect(w - 90, h - 50, 70, 30);
  const blob = await new Promise((r) => c.toBlob(r, 'image/png'));
  return new File([blob], name, { type: 'image/png' });
}"""
DROP = """async ([selector, name, w, h, type]) => {
  const make = %s;
  const file = type === 'image/png' ? await make([name, w, h]) : new File(['%%PDF-1.4'], name, { type });
  const dt = new DataTransfer(); dt.items.add(file);
  const target = document.querySelector(selector);
  for (const kind of ['dragenter', 'dragover', 'drop']) target.dispatchEvent(new DragEvent(kind, { bubbles: true, cancelable: true, dataTransfer: dt }));
  return true;
}""" % MAKE
PASTE = """async ([selector, name, w, h]) => {
  const make = %s;
  const file = await make([name, w, h]);
  const dt = new DataTransfer(); dt.items.add(file);
  const target = document.querySelector(selector); target.focus?.();
  target.dispatchEvent(new ClipboardEvent('paste', { bubbles: true, cancelable: true, clipboardData: dt }));
  return true;
}""" % MAKE


# Whether a paste made by a script carries a file to the page's listener. It does in Chromium; Firefox gives such an event no data
# (as tools/e2e_engine.script_paste_carries says for text, USER D257), so there the same pictures are dropped instead and the report says so.
PASTE_CARRIES = """() => { const i = document.createElement('div'); let n = -1;
  i.addEventListener('paste', (e) => { n = e.clipboardData ? e.clipboardData.files.length : -1; });
  const dt = new DataTransfer(); dt.items.add(new File(['x'], 'x.png', { type: 'image/png' }));
  i.dispatchEvent(new ClipboardEvent('paste', { clipboardData: dt, bubbles: true, cancelable: true }));
  return n === 1; }"""


def run(browser, server):
    from playwright.sync_api import expect
    course, md, tex = seed_documents(server)
    context = browser.new_context(viewport={'width': 1500, 'height': 1000}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(15000)
    errors, foreign, out = [], [], {}
    origin = urlsplit(server.origin)

    def inspect(request):
        url = urlsplit(request.url[5:] if request.url.startswith('blob:') else request.url)
        if url.scheme != 'data' and (url.scheme, url.netloc) != (origin.scheme, origin.netloc):
            foreign.append(request.url)
    page.on('request', inspect)
    page.on('pageerror', lambda e: errors.append(str(e)))
    inbox_before = len(server.inbox.list()['entries'])
    page.goto(server.origin + '/#' + server.secret + ':el')
    expect(page.locator('#state')).to_have_text('Φορτώθηκε η τοπική cache')

    # 1. The box opens from the feature («What DesMou does» / Ctrl+K), with the MOCK model said as such.
    page.evaluate("() => workspaceOpen('imgtex')")
    box = page.locator('[data-imgtex]')
    expect(box.locator('[data-imgtex-drop]')).to_be_visible()
    expect(box).to_contain_text('MOCK')
    out['open'] = 'the box, the MOCK model said'

    # 2. A dropped PNG is read at once; the LaTeX is editable and previewed.
    page.evaluate(DROP, ['[data-imgtex-drop]', 'eq1.png', 640, 220, 'image/png'])
    latex = box.locator('[data-imgtex-latex]')
    expect(latex).to_have_value(re.compile(r'^\\frac\{a\}\{b\} \+ \d$'))
    whole = latex.input_value()
    expect(box.locator('[data-imgtex-size]')).to_contain_text('640 × 220')
    expect(box.locator('[data-imgtex-preview]')).not_to_be_empty()
    out['drop'] = 'read at once: %s' % whole

    # 3. A box dragged on the picture reads only that part.
    stage = box.locator('[data-imgtex-stage] canvas')
    r = stage.bounding_box()
    page.mouse.move(r['x'] + r['width'] * 0.80, r['y'] + r['height'] * 0.70)
    page.mouse.down()
    page.mouse.move(r['x'] + r['width'] * 0.98, r['y'] + r['height'] * 0.95, steps=6)
    page.mouse.up()
    expect(box.locator('[data-imgtex-size]')).to_contain_text('Επιλογή')
    box.locator('[data-imgtex-read]').click()
    wait_js(page, "(w) => document.querySelector('[data-imgtex-latex]')?.value !== w", whole)
    part = latex.input_value()
    require(part != whole and part.startswith('\\frac{a}{b} + '), 'the part reads differently: %r %r' % (whole, part))
    out['crop'] = 'a part: %s' % part

    # 4. A pasted screenshot waits in the queue; «Next» reads it.
    pastes = page.evaluate(PASTE_CARRIES)
    if pastes:
        page.evaluate(PASTE, ['[data-imgtex]', 'clipboard.png', 300, 120])
    else:
        page.evaluate(DROP, ['[data-imgtex-drop]', 'clipboard.png', 300, 120, 'image/png'])
    expect(box.locator('[data-imgtex-next]')).to_contain_text('(1)')
    box.locator('[data-imgtex-next]').click()
    expect(box.locator('[data-imgtex-size]')).to_contain_text('300 × 120')
    expect(latex).to_have_value(re.compile(r'^\\frac\{a\}\{b\} \+ \d$'))
    out['paste'] = 'queued, then read' if pastes else 'a script cannot paste a file in this engine: dropped instead, queued, then read'

    # 5. «Insert» into the open Markdown solution, at its caret.
    page.locator('#docs').click()
    page.locator('[data-docs-open="%s"]' % md['id']).click()
    ed = page.locator('.docs-editor-panel', has=page.locator('h2', has_text='Λύση Markdown')).first
    src = ed.locator('.docs-source')
    expect(src).not_to_have_value('')
    src.evaluate('(ta) => { ta.focus(); ta.setSelectionRange(ta.value.length, ta.value.length); ta.dispatchEvent(new Event("select")); }')
    page.evaluate("() => workspaceOpen('imgtex')")
    reading = latex.input_value()
    box.locator('[data-imgtex-insert]').click()
    expect(box.locator('[data-imgtex-status]')).to_contain_text('κέρσορα')
    page.evaluate("(id) => dockOpen('editor', id)", md['id'])  # the solution's tab again (a hidden tab's view is not in the page)
    require(src.input_value().endswith('$$\n' + reading + '\n$$\n'), 'inserted at the end: %r' % src.input_value()[-80:])
    out['insert'] = 'into the Markdown solution at its caret'

    # 6. A picture pasted on the equation builder is read into its code box.
    page.evaluate("(id) => dockOpen('editor', id)", md['id'])
    expect(src).to_be_visible()
    ed.locator('[data-dt-open="eq"]').click()
    panel = ed.locator('.dt-panel[data-dt-panel="eq"]')
    expect(panel).to_be_visible()
    expect(panel.locator('[data-dt-img-drop]')).to_be_visible()
    if pastes:
        page.evaluate(PASTE, ['.dt-panel[data-dt-panel="eq"]', 'builder.png', 400, 160])
    else:
        page.evaluate(DROP, ['.dt-panel[data-dt-panel="eq"]', 'builder.png', 400, 160, 'image/png'])
    expect(panel.locator('[data-dt-eq-code]')).to_have_value(re.compile(r'^\\frac\{a\}\{b\} \+ \d$'))
    expect(panel).to_contain_text('Διαβάστηκε από εικόνα')
    out['builder'] = ('pasted' if pastes else 'dropped (no scripted paste here)') + ' on the builder, read into its code box'

    # 7. A picture dropped on the Markdown source opens the box with it; «Insert» goes back to that solution.
    before = src.input_value()
    page.evaluate(DROP, ['.docs-editor-panel .docs-source', 'dropped.png', 500, 200, 'image/png'])
    expect(box.locator('[data-imgtex-size]')).to_contain_text('500 × 200')
    expect(latex).to_have_value(re.compile(r'^\\frac\{a\}\{b\} \+ \d$'))
    box.locator('[data-imgtex-insert]').click()
    expect(box.locator('[data-imgtex-status]')).to_contain_text('κέρσορα')
    page.evaluate("(id) => dockOpen('editor', id)", md['id'])
    require(len(src.input_value()) > len(before), 'inserted back into the solution it came from')
    out['md_source'] = 'dropped on the Markdown source, read in the box, inserted back'

    # 8. A picture dropped on a LaTeX source: a figure, and the offer to read it.
    page.locator('#docs').click()
    page.locator('[data-docs-open="%s"]' % tex['id']).click()
    led = page.locator('.docs-editor-panel', has=page.locator('h2', has_text='Λύση LaTeX')).first
    expect(led.locator('.docs-source')).to_be_visible()
    led.locator('.docs-source').evaluate("(t) => { t.dataset.e2eLatex = '1'; }")
    page.evaluate(DROP, ['[data-e2e-latex]', 'figure.png', 320, 140, 'image/png'])
    expect(led.locator('[data-docs-read-equation]')).to_be_visible()
    require('figures/figure.png' in json.dumps(server.documents.files(tex['id'])), 'the figure is in the project')
    led.locator('[data-docs-read-equation]').click()
    expect(box.locator('[data-imgtex-size]')).to_contain_text('320 × 140')
    out['latex_source'] = 'a figure, and «read it as an equation» opens the box with it'

    # 9. A PDF dropped on the box is refused, said.
    page.evaluate(DROP, ['[data-imgtex-drop]', 'notes.pdf', 0, 0, 'application/pdf'])
    expect(box.locator('[data-imgtex-status]')).to_contain_text('Δεν είναι εικόνα')
    out['refused'] = 'a PDF dropped on the box: refused with a message'

    require(len(server.inbox.list()['entries']) == inbox_before, 'the Inbox took none of the drops')
    require(not errors, 'no page error: %r' % errors)
    require(not foreign, 'no foreign request: %r' % foreign[:3])
    context.close()
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--engine', default=None)
    args = parser.parse_args()
    os.environ['DESMOU_OCR_FAKE_MODEL'] = '1'  # the MOCK recognizer (no weights): paths, not readings
    from playwright.sync_api import sync_playwright
    with tempfile.TemporaryDirectory(prefix='desmou-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        if args.engine:
            os.environ['DESMOU_E2E_ENGINE'] = args.engine
        browser = launch_engine(playwright)
        try:
            with running_server(root) as server:
                out = run(browser, server)
        finally:
            browser.close()
    print(json.dumps({'imgtex_e2e': 'passed', 'model': 'MOCK (DESMOU_OCR_FAKE_MODEL=1)', **out}, ensure_ascii=False))


if __name__ == '__main__':
    main()
