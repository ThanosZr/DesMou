"""Developer-only acceptance of the new DesMou shell (D3, USER D274, D285 (2), D290, D308): offline, on the
synthetic seeded snapshot, in Chromium, Firefox or WebKit (DESMOU_E2E_ENGINE), headless.

Checks: DesMou's own layout by default; «Νέα» chosen in Settings puts the left menu's buttons in a rail of
tiles at the window's left edge (each the same button: its accessible name and action unchanged, its words
its tooltip), the main area beside the rail, never under it; the DesMou mark, the name and who it is for in
the top bar, in Greek and in English, and in the window's title; a course from the sidebar and a view from a
tile open as before; U2's ▾ at the foot of the rail, its menu inside the window; a separate window takes the
shell and the name; the dark theme colours the rail; kept after a reload; a narrow window keeps the menu in
the sidebar; «Κλασική» again gives DesMou's layout and title back; no page error, no request outside DesMou.

D3b–D3e and G3 (USER D318–D324), in both themes: every rail tile and symbol explained on hover and on keyboard focus
(one tooltip, role=tooltip, aria-describedby, no browser title meanwhile, Escape hides it); the sidebar as drawn (the
search field, the chips, «⋯ Φίλτρα», groups that fold with their counts, the letter badge first, the person's panel with
the infrastructure's state and ◐); the header's search field opens Ctrl K; the course page as drawn (title and line, ★,
folder, new solution, publish, the tabs by mouse and by arrows, the grid of exam sessions with each paper opening, files,
channel, Forum); «Στατιστικά»: «Δεν βρέθηκε υποδομή» with no address, then, with a local synthetic infrastructure set
in Settings → «Υποδομή», the histogram, the figures, the table, the trend, the period chips, small groups hidden, and the
.xlsx (a workbook Python's readers open). The infrastructure is a loopback process; the page itself contacts nothing.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import tempfile
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, list_view, require, running_server
from tools.e2e_wait import wait_js
from tools.theme_build import dark
import io
import threading
import zipfile
import xml.etree.ElementTree as ET

RAIL = 70  # web/shell.css: the rail's width


def rgb(hex6):
    return 'rgb(%d, %d, %d)' % tuple(int(hex6[k:k + 2], 16) for k in (0, 2, 4))


def reveal(page):
    """In «Νέα» the header's tools are in the «⋮» menu (USER 19:55): open it when it is there."""
    more = page.locator('#k-more')
    if more.count() and more.is_visible() and more.get_attribute('aria-expanded') != 'true':
        more.click()


def choose(page, shell):
    reveal(page)
    page.locator('#settings-open').click()
    page.locator('#settings-shell').select_option(shell)
    page.locator('#settings-save').click()
    wait_js(page, "() => settingsValue.workspace.shell === %s && document.documentElement.dataset.shell === %s" % (json.dumps(shell), json.dumps(shell)))
    page.locator('#settings-close').click()


def tiles(page):
    return page.evaluate("""() => [...document.querySelectorAll('aside nav > button')].filter(b => !b.hidden).map(b => {
        const r = b.getBoundingClientRect(); return {id: b.id, x: r.x, y: r.y, w: r.width, h: r.height, title: b.title, words: b.textContent.trim()}; })""")


def run(browser, server, out):
    from playwright.sync_api import expect
    errors, foreign = [], []
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block', color_scheme='light')
    page = context.new_page()
    page.set_default_timeout(15000)
    origin = urlsplit(server.origin)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
    url = server.origin + '/#' + server.secret + ':el'
    page.goto(url)
    expect(page.locator('#state')).to_have_text('Φορτώθηκε η τοπική cache')
    wait_js(page, '() => settingsLoaded === true')
    classic_title = page.title()
    # DesMou's own layout by default.
    require(page.evaluate('settingsValue.workspace.shell') == 'classic', 'Κλασική by default')
    expect(page.locator('html')).to_have_attribute('data-shell', 'classic')
    expect(page.locator('header .brand-word')).to_be_visible()
    expect(page.locator('header .brand-k')).to_be_hidden()
    require(page.evaluate("getComputedStyle(document.querySelector('aside nav')).position") != 'fixed', 'the menu in the sidebar')
    before = tiles(page)
    # «Νέα»: the rail, the mark, the name.
    choose(page, 'new')
    expect(page.locator('header .brand-word')).to_be_hidden()
    expect(page.locator('header .brand-k')).to_be_visible()
    expect(page.locator('header .brand-k .kgrad')).to_have_text('DesMou')
    expect(page.locator('header .brand-k .k3')).to_have_text('για φοιτητές ΣΗΜΜΥ ΕΜΠ')
    require(page.title() == 'DesMou — για φοιτητές ΣΗΜΜΥ ΕΜΠ', 'the window title: %r' % page.title())
    require(page.evaluate("getComputedStyle(document.querySelector('aside nav')).position") == 'fixed', 'the rail is fixed')
    rail = tiles(page)
    require([t['id'] for t in rail] == [t['id'] for t in before], 'the same buttons in the same order')
    shown = [t for t in rail if t['y'] + t['h'] <= 900 - 38]  # the rail scrolls; the tiles in view are checked
    require(len(shown) >= 8, 'tiles in view: %d' % len(shown))
    for t in shown:
        require(0 <= t['x'] and t['x'] + t['w'] <= RAIL and 40 <= t['w'] <= 52 and abs(t['w'] - t['h']) <= 1, 'a square tile in the rail: %r' % t)
        require(t['title'] == t['words'] and t['words'], 'its words are its tooltip: %r' % t)
    require(all(b['y'] > a['y'] for a, b in zip(shown, shown[1:])), 'tiles in a column')
    # The same accessible name as in «Κλασική» (the words, hidden by size, are still read; Chromium's tree).
    if browser.browser_type.name == 'chromium':
        ax = page.accessibility.snapshot(root=page.locator('aside nav > #inbox').element_handle())
        require(ax and ax.get('role') == 'button' and ax.get('name') == 'Εισερχόμενα', 'the accessible name: %r' % ax)
        out['accessible_name'] = ax['name']
    main_left = page.evaluate("document.querySelector('.layout > main').getBoundingClientRect().left")
    aside = page.evaluate("(() => { const r = document.querySelector('aside').getBoundingClientRect(); return [r.left, r.width]; })()")
    require(aside[0] >= RAIL - 1 and main_left >= aside[0] + aside[1] - 1, 'the sidebar and the main area beside the rail: %r %r' % (aside, main_left))
    # The same actions: a course from the sidebar, the Inbox from its tile.
    list_view(page)
    page.locator('#courses button[data-cm-course]').first.click()
    expect(page.locator('#left .panel').first).to_be_visible()
    page.locator('aside nav > #inbox').click()
    expect(page.locator('.inbox-root').first).to_be_visible()
    # U2's ▾ at the foot of the rail; its menu opens inside the window.
    more = page.locator('#menu-more').bounding_box()
    require(more['x'] + more['width'] <= RAIL and more['y'] + more['height'] <= 900, 'the ▾ at the foot of the rail: %r' % more)
    page.locator('#menu-more').click()
    pop = page.locator('#menu-more-pop').bounding_box()
    require(pop['x'] >= RAIL - 1 and pop['y'] >= 0 and pop['y'] + pop['height'] <= 900, 'its menu inside the window: %r' % pop)
    page.keyboard.press('Escape')
    expect(page.locator('#menu-more-pop')).to_have_count(0)
    # English.
    reveal(page)
    page.locator('#lang').select_option('en')
    expect(page.locator('header .brand-k .k3')).to_have_text('for ECE NTUA students')
    require(page.title() == 'DesMou — for ECE NTUA students', 'the title in English: %r' % page.title())
    reveal(page)
    page.locator('#lang').select_option('el')
    page.keyboard.press('Escape')
    # A separate window takes the shell and the name.
    page.locator('#courses button[data-cm-course]').first.click()
    with page.expect_popup() as popup:
        page.locator('#left [data-dock-action="detach"]').first.click()
    aux = popup.value
    aux.wait_for_load_state()
    wait_js(aux, "() => document.documentElement.dataset.shell === 'new' && document.title.startsWith('DesMou — ')", debug='() => [document.documentElement.dataset.shell, document.title]')
    # The dark theme colours the rail as the mockup does.
    page.evaluate("settingsWorkspaceSave({theme: 'dark'})")
    wait_js(page, "() => document.documentElement.dataset.theme === 'dark'")
    require(page.evaluate("getComputedStyle(document.querySelector('aside nav')).backgroundColor") == rgb(dark('d3e6f5')) == rgb('0a1824'), 'the dark rail')
    page.evaluate("settingsWorkspaceSave({theme: 'system'})")
    wait_js(page, "() => document.documentElement.dataset.theme === 'system'")
    # Kept after a reload.
    page.goto('about:blank')
    page.goto(url)
    wait_js(page, "() => settingsLoaded === true && document.documentElement.dataset.shell === 'new'")
    require(page.title().startswith('DesMou'), 'the title after a reload')
    # A narrow window: the menu stays in the sidebar, the name stays.
    page.set_viewport_size({'width': 860, 'height': 900})
    require(page.evaluate("getComputedStyle(document.querySelector('aside nav')).position") != 'fixed', 'no rail under 900 px')
    expect(page.locator('header .brand-k')).to_be_visible()
    page.set_viewport_size({'width': 1440, 'height': 900})
    # «Κλασική» again.
    choose(page, 'classic')
    expect(page.locator('header .brand-word')).to_be_visible()
    expect(page.locator('header .brand-k')).to_be_hidden()
    require(page.title() == classic_title, 'DesMou’s title again: %r' % page.title())
    require(page.evaluate("getComputedStyle(document.querySelector('aside nav')).position") != 'fixed', 'the menu back in the sidebar')
    context.close()
    require(not errors, 'page errors: %r' % errors)
    require(not foreign, 'requests outside DesMou: %r' % foreign)
    out.update({'tiles': len(rail), 'tiles_in_view': len(shown), 'title': 'DesMou — για φοιτητές ΣΗΜΜΥ ΕΜΠ', 'separate_window': 'follows', 'reload': 'kept'})


def tip_of(page, selector):
    """Hover a symbol: the one tooltip appears after its delay, beside it, described by it, with no browser title."""
    page.mouse.move(5, 890)
    page.locator(selector).hover()
    wait_js(page, "() => { const t = document.getElementById('k-tip'); return !!t && !t.hidden; }")
    return page.evaluate("""(sel) => { const el = document.querySelector(sel), tip = document.getElementById('k-tip'), r = tip.getBoundingClientRect();
        return {name: tip.querySelector('b').textContent, line: tip.querySelector('span').textContent, role: tip.getAttribute('role'),
                described: (el.getAttribute('aria-describedby') || '').split(' ').includes('k-tip'), title: el.getAttribute('title'),
                inView: r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight, side: tip.dataset.side}; }""", selector)


def run_d3(browser, server, out, infra_url, theme):
    from playwright.sync_api import expect
    errors, foreign = [], []
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block', color_scheme=theme, accept_downloads=True)
    page = context.new_page()
    page.set_default_timeout(15000)
    origin = urlsplit(server.origin)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
    page.goto(server.origin + '/#' + server.secret + ':el')
    expect(page.locator('#state')).to_have_text('Φορτώθηκε η τοπική cache')
    wait_js(page, '() => settingsLoaded === true')
    # A course page drawn in «Κλασική» is drawn again as the mockup's when the layout becomes «Νέα» (and back).
    first_id = page.evaluate("data.courses[0].id")
    page.evaluate("(id) => workspaceOpen('course', id)", first_id)
    shown = "(id) => [...document.querySelectorAll('.k-course')].some(e => e.dataset.course === id && e.getClientRects().length)"
    wait_js(page, "() => [...document.querySelectorAll('.panel h2')].some(h => h.getClientRects().length)")
    require(not page.evaluate(shown, first_id), 'DesMou’s own course page in «Κλασική»')
    page.evaluate("settingsWorkspaceSave({shell: 'new'})")
    wait_js(page, "() => document.documentElement.dataset.shell === 'new' && !!document.getElementById('k-me')")
    wait_js(page, shown, first_id)
    # USER 20:21: the header's name is the mockup's wordmark; a faint current on its own, a strong one on hover, none with «reduce motion».
    kw = "header .kw-%s" % ('dark' if theme == 'dark' else 'light')
    require(page.locator(kw).is_visible() and page.locator('header .kgrad').text_content() == 'DesMou', 'the wordmark in the header, the name still read')
    spark = "getComputedStyle(document.querySelector('%s .kw-spark')).animationName" % kw
    require(page.evaluate(spark) == 'kw-idle', 'a faint current on its own: %r' % page.evaluate(spark))
    page.locator('header .brand').hover()
    wait_js(page, "() => %s === 'kw-run'" % spark)
    require(page.evaluate("getComputedStyle(document.querySelector('%s')).animationName" % kw) == 'kw-glow', 'the glow flickers on hover')
    # D330: the logo reads DesMou; K, L, M (DesMou) are the circuit's nodes and light in turn on hover.
    pins = page.evaluate("() => [...document.querySelectorAll('%s .kw-pin')].map(p => getComputedStyle(p).animationName)" % kw)
    require(pins == ['kw-pin'] * 3, "K, L, M light on hover: %r" % pins)
    require('DesMou' in (page.locator('header .brand').get_attribute('title') or ''), 'the logo explains its K, L, M')
    page.emulate_media(reduced_motion='reduce')
    wait_js(page, "() => %s === 'none'" % spark)
    page.emulate_media(reduced_motion='no-preference')
    page.mouse.move(700, 600)
    # D3b: every rail tile and the symbols «Νέα» adds are explained on hover.
    for sel in ['aside nav > #inbox', 'aside nav > #planner', '#k-search', '#k-me-theme', '#cm-large']:
        t = tip_of(page, sel)
        require(t['role'] == 'tooltip' and t['described'] and t['name'] and len(t['line']) > 12 and t['inView'] and not t['title'], 'the explanation of %s: %r' % (sel, t))
    t = tip_of(page, 'aside nav > #inbox')
    require(t['name'] == 'Εισερχόμενα' and t['side'] == 'right', 'a tile is explained beside the rail: %r' % t)
    page.keyboard.press('Escape')
    wait_js(page, "() => document.getElementById('k-tip').hidden && !document.querySelector('aside nav > #inbox').hasAttribute('aria-describedby')")
    require(page.evaluate("document.querySelector('aside nav > #inbox').title") == 'Εισερχόμενα', 'the browser title back after Escape')
    page.mouse.move(700, 600)
    # On keyboard focus too.
    # (Tab on macOS WebKit moves only between fields, so a key is pressed and the tile focused, as a keyboard user's arrows would.)
    page.keyboard.press('Shift')
    page.locator('aside nav > #planner').focus()
    wait_js(page, "() => !document.getElementById('k-tip').hidden && document.activeElement.getAttribute('aria-describedby') === 'k-tip'")
    page.keyboard.press('Escape')
    page.mouse.click(700, 880)
    # D3c: the sidebar as drawn.
    require(page.locator('#query').get_attribute('placeholder') == '🔍 Βρες μάθημα', 'the search field')
    expect(page.locator('#cm-fav')).to_be_visible()
    expect(page.locator('#cm-material')).to_have_text('Με θέματα')
    expect(page.locator('#cm-taught')).to_have_text('Διδάσκεται φέτος')
    expect(page.locator('#cm-more')).to_be_hidden()
    page.locator('#cm-more-toggle').click()
    expect(page.locator('#cm-more')).to_be_visible()
    require(page.locator('#cm-more .cm-group').count() >= 3, 'year, type, semester and row under «⋯ Φίλτρα»')
    page.locator('#cm-more-toggle').click()
    expect(page.locator('#cm-more')).to_be_hidden()
    heads = page.evaluate("[...document.querySelectorAll('#courses .k-cat')].map(h => ({id: h.id, open: h.getAttribute('aria-expanded'), n: +h.querySelector('.k-count').textContent, rows: document.getElementById(h.getAttribute('aria-controls')).querySelectorAll('[data-cm-course]').length}))")
    require(len(heads) >= 3 and heads[0]['open'] == 'true' and heads[0]['rows'] == heads[0]['n'] and all(h['open'] == 'false' and h['rows'] == 0 for h in heads[1:]), 'the first semester open, the others folded, with their counts: %r' % heads)
    second = heads[1]['id']
    page.locator('#' + second).click()
    wait_js(page, "(id) => document.getElementById(id).getAttribute('aria-expanded') === 'true' && document.activeElement.id === id", second)
    require(page.evaluate("(id) => document.getElementById(document.getElementById(id).getAttribute('aria-controls')).querySelectorAll('[data-cm-course]').length", second) == heads[1]['n'], 'a folded group unfolds with its courses')
    page.keyboard.press('Enter')
    wait_js(page, "(id) => document.getElementById(id).getAttribute('aria-expanded') === 'false'", second)
    row = page.evaluate("""(() => { const b = document.querySelector('#courses [data-cm-course]'), badge = b.querySelector('.cm-badge').getBoundingClientRect(), r = document.createRange();
        r.selectNodeContents(b.querySelector('.k-name')); const t = r.getBoundingClientRect(); const rows = [...document.querySelectorAll('#courses [data-cm-course]')].map(x => x.getBoundingClientRect().height);
        return {badge: badge.right, badgeTop: badge.top, text: t.left, textTop: t.top, tallest: Math.max(...rows)}; })()""")
    require(row['text'] >= row['badge'] - 1 and abs(row['textTop'] - row['badgeTop']) < 8 and row['tallest'] <= 34, 'the letter badge first, every row on one line: %r' % row)
    me = page.evaluate("(() => { const m = document.getElementById('k-me'), r = m.getBoundingClientRect(), a = document.querySelector('.layout>aside').getBoundingClientRect(); return {text: m.querySelector('.k-who span').textContent, bottom: r.bottom, asideBottom: a.bottom, left: r.left >= a.left - 1, x: [r.left, r.right, a.left, a.right]}; })()")
    require('Υποδομή: δεν βρέθηκε' in me['text'] and abs(me['bottom'] - me['asideBottom']) < 2 and me['left'], 'the person’s panel at the sidebar’s foot, no infrastructure yet: %r' % me)
    # D325: a course's connections in a pop-up card, on hover and by → on its row; Escape back to the row.
    first = page.locator('#courses .course-row').first
    first.hover()
    wait_js(page, "() => { const c = document.getElementById('k-card'); return !!c && !c.hidden; }")
    card = page.evaluate("(() => { const c = document.getElementById('k-card'), r = c.getBoundingClientRect(), a = document.querySelector('.layout>aside').getBoundingClientRect(); return {links: c.querySelectorAll('.k-card-go').length, beside: r.left >= a.right, label: c.getAttribute('aria-label')}; })()")
    require(card['links'] == 4 and card['beside'] and card['label'].startswith('Συνδέσεις: '), 'the connection card beside the sidebar: %r' % card)
    page.mouse.move(700, 600)
    wait_js(page, "() => document.getElementById('k-card').hidden")
    first.locator('[data-cm-course]').focus()
    page.keyboard.press('ArrowRight')
    wait_js(page, "() => !document.getElementById('k-card').hidden && document.activeElement.classList.contains('k-card-go')")
    page.keyboard.press('Escape')
    wait_js(page, "() => document.getElementById('k-card').hidden && document.activeElement.matches('#courses [data-cm-course]')")
    page.locator('#k-me-theme').click()
    wait_js(page, "() => settingsValue.workspace.theme === 'light' && document.documentElement.dataset.theme === 'light'")
    page.locator('#k-me-theme').click()
    wait_js(page, "() => settingsValue.workspace.theme === 'dark'")
    page.evaluate("settingsWorkspaceSave({theme: 'system'})")
    wait_js(page, "() => document.documentElement.dataset.theme === 'system'")
    # D3e: the header's search field is Ctrl K.
    page.locator('#k-search').click()
    expect(page.locator('#discovery-dialog')).to_be_visible()
    page.keyboard.press('Escape')
    expect(page.locator('#discovery-dialog')).to_be_hidden()
    # D3d: the course page as drawn, on a course with papers.
    cid = page.evaluate("data.courses.find(c => data.artifacts.some(a => a.course_id === c.id)).id")
    page.evaluate("(id) => workspaceOpen('course', id)", cid)
    try:
        wait_js(page, "(id) => [...document.querySelectorAll('.k-course')].some(e => e.dataset.course === id && e.getClientRects().length)", cid,
                debug="() => ({shell: document.documentElement.dataset.shell, pages: [...document.querySelectorAll('.k-course')].map(e => [e.dataset.course, e.getClientRects().length]), tabs: dockTabs().map(t => [t.kind, t.course || '', t.id]), heads: [...document.querySelectorAll('.panel h2')].map(h => h.textContent.slice(0, 40)).slice(0, 6)})")
    except Exception as e:
        raise AssertionError('the course page did not show: %s; page errors: %r' % (e, errors))
    root = page.locator('.k-course[data-course="%s"]:visible' % cid).first  # a page of an earlier run may be mounted in a hidden tab
    expect(root.locator('.k-course-h h2')).to_be_visible()
    line = root.locator('.k-sub').text_content()
    require('εξεταστικ' in line, 'the course’s line: %r' % line)
    for tip in ('k-fav', 'k-folder', 'k-chat', 'k-new', 'k-publish'):
        expect(root.locator('[data-tip="%s"]' % tip)).to_be_visible()
    tabs = root.locator('[role=tab]')
    require(tabs.count() == 5 and root.locator('[role=tab][aria-selected=true]').get_attribute('data-tab') == 'exams', 'five tabs, exams first')
    grid = root.locator('table.k-grid')
    expect(grid).to_be_visible()
    require(grid.locator('.k-pdf').count() >= 1, 'a paper in its exam session')
    root.locator('[role=tab][data-tab=exams]').focus()
    page.keyboard.press('ArrowRight')
    wait_js(page, "() => document.activeElement.dataset.tab === 'files' && document.activeElement.getAttribute('aria-selected') === 'true'")
    expect(root.locator('.k-tabpanel .org-files')).to_have_count(1)
    page.keyboard.press('ArrowRight')
    expect(root.locator('.k-tabpanel .course-chat')).to_be_visible()
    page.keyboard.press('ArrowRight')
    expect(root.locator('.k-tabpanel .course-forum')).to_be_visible()
    page.keyboard.press('End')
    wait_js(page, "() => document.activeElement.dataset.tab === 'stats'")
    # G3 without an infrastructure: «Δεν βρέθηκε υποδομή».
    expect(root.locator('.k-noinfra b')).to_have_text('Δεν βρέθηκε υποδομή')
    page.keyboard.press('Home')
    wait_js(page, "() => document.activeElement.dataset.tab === 'exams'")
    grid.locator('.k-pdf').first.click()
    wait_js(page, "() => [...document.querySelectorAll('.panel h2')].some(h => /\\.pdf/i.test(h.textContent) || h.closest('.fv-root'))", debug="() => [...document.querySelectorAll('.panel h2')].map(h => h.textContent).slice(0, 8)")
    # The header's tools are in «⋮»: it opens, Escape closes it back to its button.
    require(page.locator('#settings-open').is_hidden() and page.locator('#lang').is_hidden(), 'the tools are in the «⋮» menu')
    page.locator('#k-more').click()
    expect(page.locator('#k-more-pop')).to_be_visible()
    require(page.locator('#k-more-pop #settings-open').is_visible() and page.locator('#k-more-pop #lang').is_visible() and page.locator('#k-more-pop #exit').is_visible(), 'settings, language and exit inside')
    page.keyboard.press('Escape')
    expect(page.locator('#k-more-pop')).to_be_hidden()
    wait_js(page, "() => document.activeElement.id === 'k-more'")
    # The infrastructure set in Settings → «Υποδομή», checked, found.
    reveal(page)
    page.locator('#settings-open').click()
    page.locator('#settings-infra-url').fill(infra_url)
    page.locator('#settings-save').click()
    wait_js(page, "(u) => settingsValue.infra.url === u", infra_url)
    wait_js(page, "() => settingsInfraState && settingsInfraState.state === 'found'")
    expect(page.locator('#settings-infra-state')).to_contain_text('Βρέθηκε υποδομή')
    page.locator('#settings-close').click()
    require('Υποδομή: DesMou' in page.locator('#k-me .k-who span').text_content(), 'the person’s panel says the infrastructure is found')
    # G3 with it: a course of the synthetic infrastructure.
    page.evaluate("workspaceOpen('course', 'ntua-ece:course:3132')")
    root = page.locator('.k-course[data-course="ntua-ece:course:3132"]:visible').first
    root.locator('[role=tab][data-tab=stats]').click()
    stats = root.locator('.k-stats')
    expect(stats.locator('svg.k-hist-svg')).to_be_visible()
    figs = stats.locator('.k-figs').text_content()
    require(all(w in figs for w in ('Συμμετείχαν', 'Πέρασαν', 'Μέσος όρος', 'Διάμεσος', 'σ')), 'the figures: %r' % figs)
    require(stats.locator('.k-hist-svg rect.k-bar').count() >= 8 and stats.locator('.k-passline').count() == 1, 'bars and the pass line')
    require(stats.locator('.k-few').count() >= 1, 'small groups are not shown')
    expect(stats.locator('svg.k-trend-svg')).to_be_visible()
    rows = stats.locator('table.k-stats-table tbody tr').count()
    stats.locator('.k-chip', has_text='Επαναληπτική').click()
    resit_rows = stats.locator('table.k-stats-table tbody tr').count()
    require(0 < resit_rows < rows and 'Επαναληπτική' in stats.locator('.k-hist h4').text_content(), 'the period chip filters: %d of %d' % (resit_rows, rows))
    stats.locator('.k-exam').nth(1).click()
    require(stats.locator('.k-exam[aria-pressed=true]').count() == 1, 'one exam chosen')
    with page.expect_download() as dl:
        stats.locator('[data-tip=k-xlsx]').click()
    raw = open(dl.value.path(), 'rb').read()
    z = zipfile.ZipFile(io.BytesIO(raw))
    require(z.testzip() is None, 'the .xlsx is a valid archive')
    sheet = ET.fromstring(z.read('xl/worksheets/sheet1.xml'))
    n_rows = len(sheet.findall('.//{http://schemas.openxmlformats.org/spreadsheetml/2006/main}row'))
    require(n_rows == 1 + 21 and dl.value.suggested_filename == 'desmou-grades-3132.xlsx', 'every exam in the sheet: %d rows, %s' % (n_rows, dl.value.suggested_filename))
    if theme == 'dark':
        require(page.evaluate("document.documentElement.dataset.theme") == 'system' and page.evaluate("matchMedia('(prefers-color-scheme: dark)').matches"), 'the dark system theme')
        bar = page.evaluate("getComputedStyle(document.querySelector('.k-bar-pass')).fill")
        require(bar == rgb(dark('1f75b0')), 'a bar in the dark theme: %r' % bar)
    # D324: the Navigator takes you to a course's statistics here, and to its chat.
    page.evaluate("workspaceOpen('home')")
    page.evaluate("(async () => { await navAsk('στατιστικά γραμμική άλγεβρα'); })()")
    go = page.locator('button', has_text='Στατιστικά βαθμολογιών · Γραμμική Άλγεβρα').first
    go.click()
    wait_js(page, "() => [...document.querySelectorAll('.k-course[data-course=\"ntua-ece:course:3132\"] [role=tab][data-tab=stats]')].some(b => b.getAttribute('aria-selected') === 'true')")
    page.evaluate("(async () => { await navAsk('chat γραμμική άλγεβρα'); })()")
    page.locator('button', has_text='Το chat του μαθήματος · Γραμμική Άλγεβρα').first.click()
    expect(page.locator('.chat-root').first).to_be_visible()
    # English words.
    page.evaluate("shellOpenCourse('ntua-ece:course:3132', 'stats')")
    reveal(page)
    page.locator('#lang').select_option('en')
    expect(page.locator('.k-course[data-course="ntua-ece:course:3132"] [role=tab][data-tab=stats]').first).to_contain_text('Statistics')
    expect(page.locator('.k-course[data-course="ntua-ece:course:3132"] .k-hist h4').first).to_contain_text('Distribution of grades')
    reveal(page)
    page.locator('#lang').select_option('el')
    page.keyboard.press('Escape')
    # Back to no infrastructure, so the next pass starts as a person's computer does.
    page.evaluate("(async () => { const v = settingsCopy(); v.infra.url = ''; await settingsSave(v); })()")
    wait_js(page, "() => settingsValue.infra.url === '' && settingsInfraState && settingsInfraState.state === 'not-configured'")
    page.evaluate("settingsWorkspaceSave({shell: 'classic'})")
    wait_js(page, "() => document.documentElement.dataset.shell === 'classic'")
    require(page.locator('header > .toolbar #settings-open').is_visible() and page.locator('header > #lang').is_visible(), 'the tools back in the header in «Κλασική»')
    context.close()
    require(not errors, 'page errors: %r' % errors)
    require(not foreign, 'requests outside DesMou: %r' % foreign)
    out['d3_' + theme] = {'tips': 'hover, focus, Escape', 'groups': len(heads), 'stats_rows': rows, 'xlsx_rows': n_rows}


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    with tempfile.TemporaryDirectory(prefix='desmou-shell-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        from desmou.infra import server as infra_server
        from tools import infra_fixture
        infra_fixture.write(root + '/infra')  # a synthetic infrastructure on loopback (track G)
        httpd = infra_server.make_server(root + '/infra', '127.0.0.1', 0)
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        browser = launch_engine(playwright)
        try:
            out = {}
            with running_server(root) as server:
                run(browser, server, out)
            # D3b–D3e and G3 on a workspace of their own: the first part leaves a view detached into a window that is
            # gone with its context, which engines restore differently.
            with tempfile.TemporaryDirectory(prefix='desmou-shell-d3-') as root2:
                seed(root2)
                with running_server(root2) as server:
                    for theme in ('light', 'dark'):
                        run_d3(browser, server, out, 'http://127.0.0.1:%d' % httpd.server_address[1], theme)
        finally:
            browser.close()
            httpd.shutdown()
            httpd.server_close()
    print(json.dumps({'shell_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'controlled offline', **out}, ensure_ascii=False))


if __name__ == '__main__':
    main()
