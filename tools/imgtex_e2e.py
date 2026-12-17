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
from contextlib import contextmanager
import json
import os
import re
import struct
import tempfile
import time
import zlib
from urllib.parse import urlsplit

from tools.browser_e2e import require, running_server, tool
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


def png_bytes(width, height):
    """A real PNG (white, black bars) written here, so the Inbox has a file the page can decode."""
    rows = b''
    for y in range(height):
        rows += b'\x00' + bytes(0 if (x // 12) % 2 == 0 and 10 < y < height - 10 else 255 for x in range(width))
    def chunk(kind, data):
        body = kind + data
        return struct.pack('>I', len(data)) + body + struct.pack('>I', zlib.crc32(body) & 0xffffffff)
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 0, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b'')


@contextmanager
def _phase(stage):
    start = time.perf_counter()
    passed = False
    try:
        yield
        passed = True
    finally:
        print(json.dumps({'imgtex_phase': stage, 'passed': passed,
                          'elapsed_ms': round((time.perf_counter()-start)*1000, 2)}), flush=True)


@contextmanager
def _editor_probe(page):
    """Observe the 500 x 200 case without inserting a wait before the size assertion."""
    page.evaluate("""() => {
        const times = {};
        let start;
        function click(e) {
            if (e.target.closest?.('[data-docs-as-equation]')) start = performance.now();
        }
        const observer = new MutationObserver(() => {
            if (start === undefined) return;
            const box = document.querySelector('[data-imgtex]');
            if (!box || !box.getClientRects().length) return;
            const ms = Math.round((performance.now() - start) * 100) / 100;
            times.tab_ms ??= ms;
            if (!box.querySelector('[data-imgtex-size]')?.textContent.includes('500 × 200')) return;
            times.image_ms ??= ms;
            if (box.querySelector('[data-imgtex-latex]')?.value) times.result_ms ??= ms;
        });
        document.addEventListener('click', click, true);
        observer.observe(document.body, {subtree:true, childList:true});
        window.finishEditorProbe = () => {
            observer.disconnect();
            document.removeEventListener('click', click, true);
            delete window.finishEditorProbe;
            return times;
        };
    }""")
    try:
        yield
    finally:
        try:
            timings = page.evaluate('() => window.finishEditorProbe()')
        except Exception:
            timings = None  # Keep the original assertion if the page closed.
        print(json.dumps({'imgtex_editor_ms': timings}), flush=True)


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

    # The steps below were written for the box as a tab (the place before D396); the default is now a floating window beside the page, which covers
    # part of the editor, so they run with «as a tab» (in the page's memory, nothing saved) and the placements have their own step 11.
    wait_js(page, '() => settingsLoaded === true')
    require(page.evaluate('() => settingsValue.imgtex') == {'place': 'float', 'after': 'show'}, 'the defaults of the box: floating, show only')
    page.evaluate("() => { settingsValue.imgtex.place = 'tab'; }")

    # 1. The box opens from the feature («What DesMou does» / Ctrl+K), with the MOCK model said as such.
    with _phase('open_tab'):
        page.evaluate("() => workspaceOpen('imgtex')")
        box = page.locator('[data-imgtex]')
        expect(box.locator('[data-imgtex-drop]')).to_be_visible()
        expect(box).to_contain_text('MOCK')
    out['open'] = 'the box, the MOCK model said'

    # 2. A dropped PNG is read at once; the LaTeX is editable and previewed.
    with _phase('read_drop'):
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

    # 7. A picture dropped on the Markdown source asks one question (D395): «as an equation» opens the box with it, «Insert» goes back.
    before = src.input_value()
    page.evaluate(DROP, ['.docs-editor-panel .docs-source', 'dropped.png', 500, 200, 'image/png'])
    ask = ed.locator('[data-docs-picture]')
    expect(ask).to_be_visible()
    expect(ask).to_contain_text('dropped.png')
    expect(ask.locator('[data-docs-as-figure]')).to_be_visible()
    with _editor_probe(page):
        ask.locator('[data-docs-as-equation]').click()
        expect(box.locator('[data-imgtex-size]')).to_contain_text('500 × 200')
        expect(latex).to_have_value(re.compile(r'^\\frac\{a\}\{b\} \+ \d$'))
    box.locator('[data-imgtex-insert]').click()
    expect(box.locator('[data-imgtex-status]')).to_contain_text('κέρσορα')
    page.evaluate("(id) => dockOpen('editor', id)", md['id'])
    require(len(src.input_value()) > len(before), 'inserted back into the solution it came from')
    require('figures/dropped.png' not in json.dumps(server.documents.files(md['id'])), 'read as an equation: no figure was saved')
    out['md_source'] = 'dropped on the Markdown source: asked, read as an equation in the box, inserted back'

    # 7b. The same drop answered «as a figure»: saved beside the solution, `![](figures/…)` at the caret, drawn in the preview (D395, I3).
    src.evaluate('(ta) => { ta.focus(); ta.setSelectionRange(ta.value.length, ta.value.length); ta.dispatchEvent(new Event("select")); }')
    page.evaluate(DROP, ['.docs-editor-panel .docs-source', 'diagram.png', 360, 140, 'image/png'])
    ask = ed.locator('[data-docs-picture]')
    expect(ask).to_be_visible()
    ask.locator('[data-docs-as-figure]').click()
    expect(src).to_have_value(re.compile(r'!\[\]\(figures/diagram\.png\)\n\n$'))
    require('figures/diagram.png' in json.dumps(server.documents.files(md['id'])), 'the figure is in the solution\'s folder')
    require((server.documents._dir(md['id']) / 'figures' / 'diagram.png').read_bytes().startswith(b'\x89PNG'), 'a PNG on disk')
    picture = ed.locator('.md-preview img.md-figure')
    expect(picture).to_have_count(1)
    expect(picture).to_have_js_property('naturalWidth', 360)  # really loaded from the engine, not a label
    expect(picture).to_have_attribute('data-figure', 'figures/diagram.png')
    expect(ed.locator('.md-preview .md-img')).to_have_count(0)
    out['md_figure'] = 'a picture dropped on the Markdown source, answered «as a figure»: saved, inserted, drawn in the preview (360 px wide)'
    # A picture of another type than the engine keeps (a WebP) can only be read as an equation: no «as a figure» button.
    page.evaluate("""async () => {
      const c = document.createElement('canvas'); c.width = 40; c.height = 20; c.getContext('2d').fillRect(0, 0, 20, 10);
      const blob = await new Promise((r) => c.toBlob(r, 'image/webp'));
      const type = blob && blob.type === 'image/webp' ? 'image/webp' : 'image/gif';
      const dt = new DataTransfer(); dt.items.add(new File([blob || new Blob(['GIF89a'])], 'odd.' + type.split('/')[1], { type }));
      const target = document.querySelector('.docs-editor-panel .docs-source');
      for (const kind of ['dragenter', 'dragover', 'drop']) target.dispatchEvent(new DragEvent(kind, { bubbles: true, cancelable: true, dataTransfer: dt }));
    }""")
    expect(ed.locator('[data-docs-picture] [data-docs-as-equation]')).to_be_visible()
    expect(ed.locator('[data-docs-picture] [data-docs-as-figure]')).to_have_count(0)
    ed.locator('[data-docs-picture]').get_by_role('button', name='Άκυρο').click()
    expect(ed.locator('[data-docs-picture]')).to_have_count(0)
    # A pasted screenshot asks the same question (a drop stands in where a script cannot paste a file).
    if pastes:
        page.evaluate(PASTE, ['.docs-editor-panel .docs-source', 'screenshot.png', 280, 120])
    else:
        page.evaluate(DROP, ['.docs-editor-panel .docs-source', 'screenshot.png', 280, 120, 'image/png'])
    expect(ed.locator('[data-docs-picture]')).to_contain_text('screenshot.png')
    ed.locator('[data-docs-picture] [data-docs-as-figure]').click()
    expect(src).to_have_value(re.compile(r'!\[\]\(figures/screenshot\.png\)\n\n$'))
    expect(ed.locator('.md-preview img.md-figure')).to_have_count(2)
    out['md_paste'] = ('pasted' if pastes else 'dropped (no scripted paste here)') + ' screenshot: asked, kept as a figure; a WebP offers only the equation'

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
    # 10. The Inbox: an image entry has «Διάβασέ το ως εξίσωση» and it opens the box with the file; nothing is attached or saved (D395, I3).
    pic = server.inbox._folder() / 'equation.png'
    pic.write_bytes(png_bytes(240, 90))
    stamp = time.time() - 60
    os.utime(pic, (stamp, stamp))
    page.locator('#inbox').click()
    page.evaluate('() => inboxRefresh()')
    entry = page.locator('.inbox-root .inbox-entry', has_text='equation.png')
    expect(entry).to_have_count(1)
    entry.locator('[data-inbox-action="equation"]').click()
    expect(box.locator('[data-imgtex-size]')).to_contain_text('240 × 90')
    expect(latex).to_have_value(re.compile(r'^\\frac\{a\}\{b\} \+ \d$'))
    require(server.inbox.attachments()['attachments'] == [], 'reading an Inbox image attaches nothing')
    require(pic.is_file(), 'the Inbox file is still there')
    out['inbox'] = 'an Inbox image: «Διάβασέ το ως εξίσωση» opens the box with it (240 × 90)'

    # 11. Where the box opens and what follows a reading are settings (D396, I4 of D370, D307): floating beside the page (the default), a tab, a
    # window of its own; «after a reading» shows only, or also puts the equation at the caret of the open solution. Chosen in the Settings dialog.
    def settings_choose(place=None, after=None):
        tool(page, '#settings-open').click()
        if place:
            page.locator('#settings-imgtex-place').select_option(place)
        if after:
            page.locator('#settings-imgtex-after').select_option(after)
        page.locator('#settings-save').click()
        expect(page.locator('#settings-status')).to_have_text('Αποθηκεύτηκε τοπικά')
        page.locator('#settings-close').click()

    def box_place():
        return page.evaluate("() => { const t = dockTabs().find((v) => v.kind === 'imgtex'); const g = t && dockGroupOf(t.id); return t ? {place: g.place, geometry: g.geometry || null, id: g.id} : null; }")

    def close_box():
        page.evaluate("() => { const t = dockTabs().find((v) => v.kind === 'imgtex'); if (t) dockPlace(t.id, 'close'); }")
        wait_js(page, "() => !dockTabs().some((v) => v.kind === 'imgtex')")

    page.evaluate("() => { settingsValue.imgtex.place = 'float'; }")  # the saved default again, before the dialog chooses
    close_box()
    page.evaluate("() => workspaceOpen('imgtex')")
    placed = box_place()
    require(placed and placed['place'] == 'float', 'default: a floating window: %r' % placed)
    width, height = page.evaluate('() => [innerWidth, innerHeight]')
    g = placed['geometry']
    require(g['x'] + g['width'] <= width and g['y'] + g['height'] <= height and g['x'] > width * 0.4, 'beside the page, at its right, inside the screen: %r' % g)
    expect(page.locator('#floats [data-imgtex]')).to_be_visible()
    out['place_float'] = 'default: a floating window at the right of the page'
    close_box()
    with _phase('place_tab'):
        settings_choose(place='tab')
        page.evaluate("() => workspaceOpen('imgtex')")
        placed = box_place()
        require(placed and placed['place'] not in ('float', 'window'), 'as a tab: %r' % placed)
        expect(page.locator('#floats [data-imgtex]')).to_have_count(0)
    out['place_tab'] = 'as a tab, in the workspace'
    close_box()
    settings_choose(place='window')
    with context.expect_page() as info:
        page.evaluate("() => workspaceOpen('imgtex')")
    placed = box_place()
    require(placed and placed['place'] == 'window', 'in a window of its own: %r' % placed)
    popup = info.value
    popup.wait_for_load_state()
    expect(popup.locator('[data-imgtex]')).to_be_visible()
    out['place_window'] = 'a window of its own, the box drawn in it'
    popup.close()
    page.wait_for_timeout(300)
    close_box()
    # After a reading: «show only» leaves the solution alone; «also insert» writes the equation at its caret.
    settings_choose(place='tab', after='insert')
    require(page.evaluate('() => settingsValue.imgtex') == {'place': 'tab', 'after': 'insert'}, 'saved')
    page.evaluate("(id) => dockOpen('editor', id)", md['id'])
    expect(src).to_be_visible()
    src.evaluate('(ta) => { ta.focus(); ta.setSelectionRange(ta.value.length, ta.value.length); ta.dispatchEvent(new Event("select")); }')
    before = src.input_value()
    page.evaluate(DROP, ['.docs-editor-panel .docs-source', 'auto.png', 420, 160, 'image/png'])
    ask = ed.locator('[data-docs-picture]')
    expect(ask).to_be_visible()
    with _phase('read_insert'):
        ask.locator('[data-docs-as-equation]').click()
        expect(box.locator('[data-imgtex-size]')).to_contain_text('420 × 160')
        expect(box.locator('[data-imgtex-status]')).to_contain_text('κέρσορα')  # inserted by itself, said
    page.evaluate("(id) => dockOpen('editor', id)", md['id'])
    require(len(src.input_value()) > len(before) and src.input_value().rstrip().endswith('$$'), 'inserted at the caret after the reading: %r -> %r' % (before[-60:], src.input_value()[-120:]))
    settings_choose(after='show')
    out['after_reading'] = 'show only by default; «also insert» put the equation at the solution\'s caret by itself'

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
