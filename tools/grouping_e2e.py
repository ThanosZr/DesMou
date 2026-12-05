"""Developer-only Chromium acceptance of the open views grouped by course, the font and the left
menu's order (USER D247/D249/D250), offline, on the synthetic seeded snapshot (headless).

Checks, in Greek: the defaults (grouping by course, the system's UI font, the Forum in DesMou's
own window); two courses each with its page, a PDF and a solution opened by clicks; a chip per
course in the tab bar, the other course folded, the «Ανοιχτά» list with every view under its
course; switching between the two courses from that list keeps each course's editor as it was
(text typed in A is still there after B's editor was used); a course clicked again shows the open
view, a second view only from the tab's menu; Documents · Editor of one course with its own list
and form; a chip's menu closes all of a course; grouping by kind from the View menu; gathering an
in-app window; the font chosen in Settings, also in a separate window; the left menu reordered by
dragging and by Alt+↑, kept after a reload, and its own order again from Settings; the layout and
the grouping after a reload; no page error, no request outside DesMou.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import re
import tempfile
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, list_view, require, running_server
from tools.e2e_wait import wait_js


def run(browser, server, out):
    from playwright.sync_api import expect
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(15000)
    errors, foreign = [], []
    origin = urlsplit(server.origin)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
    url = server.origin + '/#' + server.secret + ':el'
    course_tab = lambda title: page.locator('#left .dock-tab').filter(has_text=re.compile('^' + re.escape(title) + '$'))
    page.goto(url)
    expect(page.locator('#state')).to_have_text('Φορτώθηκε η τοπική cache')
    list_view(page)
    wait_js(page, "() => settingsLoaded === true")
    # Defaults (USER D249/D250).
    require(page.evaluate("settingsValue.workspace.grouping") == 'course', 'grouping by course by default')
    require(page.evaluate("settingsValue.forum.window") == 'app', 'the Forum in DesMou’s window by default')
    expect(page.locator('html')).to_have_attribute('data-font', 'system')
    require(page.evaluate("getComputedStyle(document.querySelector('#home')).fontFamily").startswith('"Segoe UI Variable Text"'), 'the system UI font')
    expect(page.locator('#open-views')).to_be_hidden()
    # Course A (with PDFs) and course B, each with its PDF or solution, by clicks.
    a_title, b_title = 'DesMou Synthetic PDF', 'Γραμμική Άλγεβρα'
    page.locator('#courses button[data-cm-course]', has_text=a_title).first.click()
    page.locator('#left .org-file', has_text='alpha.pdf').locator('[data-viewer-open]').first.click()
    expect(page.locator('#left .dock-tab', has_text='alpha.pdf')).to_have_count(1)
    course_tab(a_title).click()
    page.locator('[data-course-new="markdown"]').click()
    expect(page.locator('#left textarea.docs-source')).to_be_visible()
    # The caret to the end (Ctrl+End is not that key on macOS; USER D257, WebKit on macOS).
    page.locator('#left textarea.docs-source').evaluate('t => { t.focus(); t.setSelectionRange(t.value.length, t.value.length); }')
    page.locator('#left textarea.docs-source').type('\nΣημείωση του Α')
    page.locator('#courses button[data-cm-course]', has_text=b_title).first.click()
    page.locator('[data-course-new="markdown"]').click()
    expect(page.locator('#left textarea.docs-source')).to_be_visible()
    # The caret to the end (Ctrl+End is not that key on macOS; USER D257, WebKit on macOS).
    page.locator('#left textarea.docs-source').evaluate('t => { t.focus(); t.setSelectionRange(t.value.length, t.value.length); }')
    page.locator('#left textarea.docs-source').type('\nΣημείωση του Β')
    # One chip per course; course A folded while B is in use.
    chips = page.locator('#left .dock-chip')
    expect(chips).to_have_count(2)
    expect(page.locator('#left .dock-chip[aria-expanded="false"]')).to_have_count(1)
    expect(page.locator('#left .dock-chip[aria-expanded="false"]')).to_contain_text(a_title)
    expect(page.locator('#left .dock-chip[aria-expanded="false"]')).to_contain_text('· 3')
    expect(page.locator('#left .dock-tab', has_text='alpha.pdf')).to_have_count(0)  # folded away
    # The «Ανοιχτά» list: every view under its course.
    box = page.locator('#open-views')
    expect(box).to_be_visible()
    expect(box.locator('.ov-course')).to_have_count(2)
    expect(box.locator('.ov-course').nth(0).locator('[data-ov-view]')).to_have_count(3)
    expect(box.locator('.ov-course').nth(1).locator('[data-ov-view]')).to_have_count(2)
    expect(box.locator('.ov-course').nth(0).locator('[data-ov-view]', has_text='alpha.pdf')).to_have_count(1)
    # Back to course A from the list: its editor as it was, and B folds.
    box.locator('.ov-course').nth(0).locator('.ov-title').click()
    expect(page.locator('#left textarea.docs-source')).to_have_value(re.compile('Σημείωση του Α$'))
    expect(page.locator('#left .dock-chip[aria-expanded="false"]')).to_contain_text(b_title)
    box.locator('.ov-course').nth(1).locator('.ov-title').click()
    expect(page.locator('#left textarea.docs-source')).to_have_value(re.compile('Σημείωση του Β$'))
    # A folded chip shows its tabs again on a click (nothing else changes).
    shown = page.evaluate('dockFocus')
    page.locator('#left .dock-chip[aria-expanded="false"]').click()
    expect(page.locator('#left .dock-chip[aria-expanded="false"]')).to_have_count(0)
    expect(page.locator('#left .dock-tab', has_text='alpha.pdf')).to_have_count(1)
    require(page.evaluate('dockFocus') == shown, 'a chip does not change the shown view')
    # A course clicked again shows the open view; a second view only from the tab's menu.
    page.locator('#courses button[data-cm-course]', has_text=a_title).first.click()
    require(page.evaluate("dockTabs().filter(t=>t.kind==='course').length") == 2, 'no copy of a course')
    course_tab(a_title).click(button='right')
    page.locator('.dock-menu [data-place="duplicate"]').click()
    require(page.evaluate("dockTabs().filter(t=>t.kind==='course'&&dockCourseTitle(t.course)===%s).length" % json.dumps(a_title)) == 2, 'a second view on request')
    page.locator('#left [data-dock-action="close"]').click()
    # Documents · Editor of one course: its own list and form.
    course_tab(a_title).click()
    page.locator('[data-course-docs]').click()
    expect(page.locator('#left .docs-head h2')).to_have_text('Έγγραφα · ' + a_title)
    expect(page.locator('#left .docs-list li')).to_have_count(1)
    page.locator('#left .docs-new input').first.fill('Πρόχειρο του Α')
    box.locator('.ov-course').nth(1).locator('[data-ov-view]').first.click()
    page.locator('[data-course-docs]').click()
    expect(page.locator('#left .docs-head h2')).to_have_text('Έγγραφα · ' + b_title)
    expect(page.locator('#left .docs-new input').first).to_have_value('')
    box.locator('.ov-course').nth(0).locator('[data-ov-view]', has_text='Έγγραφα').click()
    expect(page.locator('#left .docs-new input').first).to_have_value('Πρόχειρο του Α')
    require(page.evaluate("dockTabs().filter(t=>t.kind==='docs').length") == 2, 'one Documents view per course')
    # The chip's menu closes all of a course.
    page.locator('#left .dock-chip', has_text=b_title).click(button='right')
    page.locator('.dock-menu [data-chip-action="close"]').click()
    expect(box.locator('.ov-course')).to_have_count(1)
    # By kind, from the View menu, and back.
    page.locator('#view-menu summary').click()
    page.locator('#dock-grouping').select_option('kind')
    wait_js(page, "() => settingsValue.workspace.grouping === 'kind'")
    expect(page.locator('#left .dock-chip', has_text='Αρχεία')).to_have_count(1)
    expect(page.locator('#left .dock-chip', has_text='Γραφή')).to_have_count(1)
    page.locator('#dock-grouping').select_option('course')
    wait_js(page, "() => settingsValue.workspace.grouping === 'course'")
    expect(page.locator('#left .dock-chip', has_text=a_title)).to_have_count(1)
    # Gathering an in-app window.
    page.locator('#view-menu summary').click()
    page.locator('#left [data-dock-action="float"]').click()
    expect(page.locator('.dock-float')).to_have_count(1)
    page.locator('#view-menu summary').click()
    page.locator('#gather-views').click()
    expect(page.locator('.dock-float')).to_have_count(0)
    expect(page.locator('#dock-status')).to_have_text('Όλα τα παράθυρα γύρισαν στο κύριο παράθυρο')
    page.locator('#view-menu summary').click()
    # The font, from Settings.
    page.locator('#settings-open').click()
    page.locator('#settings-font').select_option('legible')
    page.locator('#settings-save').click()
    wait_js(page, "() => settingsValue.workspace.font === 'legible'")
    page.locator('#settings-close').click()
    expect(page.locator('html')).to_have_attribute('data-font', 'legible')
    require(page.evaluate("getComputedStyle(document.querySelector('#home')).fontFamily").startswith('Verdana'), 'Verdana')
    # The left menu: Navigator dragged onto the Forum, then Alt+↑, kept after a reload.
    ids = lambda: page.evaluate("[...document.querySelectorAll('aside nav > button')].map(b=>b.id)")
    before = ids()
    page.locator('#navigator').drag_to(page.locator('#forum'))
    wait_js(page, "() => settingsValue.workspace.menu.length > 0")
    after = ids()
    require(after.index('navigator') == before.index('forum') and after.index('forum') == before.index('forum') - 1, 'Navigator below the Forum: %r' % after)
    page.locator('#navigator').focus()
    page.keyboard.press('Alt+ArrowUp')  # back above the Forum: DesMou's own order, stored as []
    wait_js(page, "() => settingsValue.workspace.menu.length === 0")
    require(ids() == before, 'Alt+↑ moved it up: %r' % ids())
    page.keyboard.press('Alt+ArrowUp')  # and above the planner
    wait_js(page, "() => settingsValue.workspace.menu.indexOf('navigator') >= 0 && settingsValue.workspace.menu.indexOf('navigator') < settingsValue.workspace.menu.indexOf('planner')")
    moved = ids()
    require(moved.index('navigator') == before.index('planner') and moved.index('planner') == before.index('planner') + 1, 'Alt+↑ again: %r' % moved)
    require(page.evaluate('document.activeElement.id') == 'navigator', 'the focus stays on the moved button')
    layout = page.evaluate('JSON.stringify(dockSnapshot())')
    page.goto('about:blank')
    page.goto(url)
    expect(page.locator('#state')).to_have_text('Φορτώθηκε η τοπική cache')
    wait_js(page, "() => settingsLoaded === true")
    require(ids() == moved, 'the menu order after a reload')
    expect(page.locator('html')).to_have_attribute('data-font', 'legible')
    expect(page.locator('#open-views .ov-course')).to_have_count(1)
    expect(page.locator('#left .dock-chip', has_text=a_title)).to_have_count(1)
    require(json.loads(page.evaluate('JSON.stringify(dockSnapshot())'))['views'] == json.loads(layout)['views'], 'the views after a reload')
    page.locator('#settings-open').click()
    page.locator('#settings-menu-reset').click()
    wait_js(page, "() => settingsValue.workspace.menu.length === 0")
    page.locator('#settings-font').select_option('system')
    page.locator('#settings-save').click()
    wait_js(page, "() => settingsValue.workspace.font === 'system'")
    page.locator('#settings-close').click()
    require(ids() == before, 'DesMou’s own order again')
    require(not errors and not foreign, 'errors %r / requests %r' % (errors[:2], foreign[:2]))
    out.update({'courses': 2, 'chips': 2, 'menu_moves': 2, 'reload': 'passed'})
    context.close()


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    with tempfile.TemporaryDirectory(prefix='desmou-grouping-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        browser = launch_engine(playwright)
        try:
            out = {}
            with running_server(root) as server:
                run(browser, server, out)
        finally:
            browser.close()
    print(json.dumps({'grouping_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'controlled offline', **out}))


if __name__ == '__main__':
    main()
