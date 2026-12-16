"""Developer-only acceptance of the new DesMou shell (D3, USER D274, D285 (2), D290, D308): offline, on the
synthetic seeded snapshot, in Chromium, Firefox or WebKit (DESMOU_E2E_ENGINE), headless.

Checks: «Νέα», the only layout, puts the left menu's buttons in a rail of
tiles at the window's left edge (each the same button: its accessible name and action unchanged, its words
its tooltip), the main area beside the rail, never under it; the DesMou mark, the name and who it is for in
the top bar, in Greek and in English, and in the window's title; a course from the sidebar and a view from a
tile open as before; U2's ▾ at the foot of the rail, its menu inside the window; a separate window takes the
shell and the name; the dark theme colours the rail; kept after a reload; a narrow window keeps the menu in
the sidebar; no page error, no request outside DesMou. (D346: «Νέα» is the only layout; the checks of «Κλασική» are gone with it.)

D3b–D3e and G3 (USER D318–D324), in both themes: every rail tile and symbol explained on hover and on keyboard focus
(one tooltip, role=tooltip, aria-describedby, no browser title meanwhile, Escape hides it); the sidebar as drawn (the
search field, the chips, «⋯ Φίλτρα», groups that fold with their counts, the letter badge first, the person's panel with
the infrastructure's state and ◐); the header's search field opens Ctrl K; the course page as drawn (title and line, ★,
folder, new solution, publish, the tabs by mouse and by arrows, the grid of exam sessions with each paper opening, «Λύσεις»
with GitHub unreachable (D407), files, channel, Forum); «Στατιστικά»: «Δεν βρέθηκε υποδομή» with no address, then, with a local synthetic infrastructure set
in Settings → «Υποδομή», the histogram, the figures, the table, the trend, the period chips, small groups hidden, and the
.xlsx (a workbook Python's readers open). The infrastructure is a loopback process; the page itself contacts nothing.

D5 (USER D325), `run_cards`: the connection cards beyond the sidebar. A cell of the course page's grid shows its exam session (papers, the
person's solutions, the date; a paper opens from the card); a ✎ shows the person's own solution; in the chat a channel and a message's
author show theirs; each by hover, by → on the keyboard (the focus moves into the card) and ← or Escape back to where it was; a card sits
inside the window; nothing leaves DesMou.

D7 (USER D325), `run_map`: the map of connections. A course page's «🕸️ Χάρτης» opens it on that course; the tree is walked with ↑ ↓ → ← Home End,
a branch opens and closes, Enter opens the paper in the viewer and the person's own solution in the editor, Space (or a hover) shows a node's card of D5;
«all courses» is a column of closed courses, «open every branch» is a map of thousands of rows of which only a window is in the page; a bench of a
catalogue of 200 courses, 29 601 nodes, is reported (the nodes are asserted, the times are not).
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import os
import tempfile
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, list_view, require, running_server, tool
from tools.e2e_wait import wait_js
from tools.theme_build import dark
import io
import re
import threading
import time
import zipfile
import xml.etree.ElementTree as ET

RAIL = 72  # web/social.css: --s-rail, the rail's width


def rgb(hex6):
    return 'rgb(%d, %d, %d)' % tuple(int(hex6[k:k + 2], 16) for k in (0, 2, 4))


def reveal(page):
    """The header's tools are in the «⋮» menu (USER 19:55): open it when it is there."""
    more = page.locator('#k-more')
    if more.count() and more.is_visible() and more.get_attribute('aria-expanded') != 'true':
        more.click()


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
    # D346: «Νέα» is the only layout (the classic one was removed on the owner's order): the rail, the mark, the name, from the first paint.
    expect(page.locator('html')).to_have_attribute('data-shell', 'new')
    require(page.evaluate('settingsValue.workspace.shell') is None, 'the layout is not a setting any more')
    # D378: the name is DesMou's mark and wordmark (pictures of web/brand/desmou/), its line in the title, and «ECE NTUA» is the platform's current orientation, a chip of its own, not part of the logo.
    expect(page.locator('header .brand-k')).to_be_visible()
    # D421: the mark is web/brand/desmou/icon.svg put inline (web/brand.js), the same file as the window's icon, in the header and on the rail's home tile
    expect(page.locator('header .brand-k svg.mk.dm-mark.dm-live')).to_have_attribute('data-src', '/brand/desmou/icon.svg')
    expect(page.locator('#home svg.k-home-mark.dm-mark.dm-live')).to_have_attribute('data-src', '/brand/desmou/icon.svg')
    require(page.evaluate("[...document.querySelectorAll('svg.dm-mark [id]')].map(e => e.id).length === new Set([...document.querySelectorAll('svg.dm-mark [id]')].map(e => e.id)).size"), 'two copies of the mark share no id')
    expect(page.locator('header .brand-k img.dm-word-light')).to_have_attribute('alt', 'DesMou')
    expect(page.locator('header .dm-orient')).to_have_text('ECE NTUA')
    require('ΣΗΜΜΥ' not in (page.locator('header .brand').get_attribute('title') or '') and 'ΣΗΜΜΥ' not in (page.get_attribute('header .brand .mk', 'data-src') or ''), 'the logo does not carry the orientation')
    require('Σχολή Ηλεκτρολόγων' in (page.locator('header .dm-orient').get_attribute('title') or ''), 'the orientation explains itself')
    require(page.title() == 'DesMou — Connect. Study. Create.', 'the window title: %r' % page.title())
    require(page.evaluate("!!document.getElementById('dm-intro')") is False, 'no startup mark under automation, nothing covers the page')
    require(page.evaluate("getComputedStyle(document.querySelector('aside nav')).position") == 'fixed', 'the rail is fixed')
    rail = tiles(page)
    shown = [t for t in rail if t['y'] + t['h'] <= 900 - 38]  # the rail scrolls; the tiles in view are checked
    require(len(shown) >= 8, 'tiles in view: %d' % len(shown))
    for t in shown:
        require(0 <= t['x'] and t['x'] + t['w'] <= RAIL and 40 <= t['w'] <= 52 and abs(t['w'] - t['h']) <= 1, 'a square tile in the rail: %r' % t)
        require(t['words'], 'a tile keeps its words: %r' % t)
    require(all(b['y'] > a['y'] for a, b in zip(shown, shown[1:])), 'tiles in a column')
    # The accessible name is the button's words (hidden by size, still read; Chromium's tree).
    if browser.browser_type.name == 'chromium':
        snap = page.locator('aside nav > #inbox').aria_snapshot()  # (page.accessibility is gone from newer Playwright releases)
        require(snap.strip() == '- button "Εισερχόμενα"', 'the accessible name: %r' % snap)
        out['accessible_name'] = 'Εισερχόμενα'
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
    tool(page, '#lang').select_option('en')
    expect(page.locator('header .dm-orient')).to_have_text('ECE NTUA')
    require('School of Electrical and Computer Engineering' in (page.locator('header .dm-orient').get_attribute('title') or ''), 'the orientation in English')
    require(page.title() == 'DesMou — Connect. Study. Create.', 'the title in English: %r' % page.title())
    tool(page, '#lang').select_option('el')
    page.keyboard.press('Escape')
    # A separate window takes the shell and the name.
    page.locator('#courses button[data-cm-course]').first.click()
    with page.expect_popup() as popup:
        page.locator('#left [data-dock-action="detach"]').first.click()
    aux = popup.value
    aux.wait_for_load_state()
    wait_js(aux, "() => document.documentElement.dataset.shell === 'new' && document.title.startsWith('DesMou — ')", debug='() => [document.documentElement.dataset.shell, document.title]')
    # The dark theme colours the rail from the same palette as the page (the graphite, the slate and the black are tested in tools.theme_e2e).
    page.evaluate("settingsWorkspaceSave({theme: 'dark'})")
    wait_js(page, "() => document.documentElement.dataset.theme === 'dark'")
    require(page.evaluate("getComputedStyle(document.querySelector('aside nav')).backgroundColor") == rgb(dark('ffffff')), 'the dark rail')
    page.evaluate("settingsWorkspaceSave({theme: 'system'})")
    wait_js(page, "() => document.documentElement.dataset.theme === 'system'")
    # Kept after a reload.
    page.goto('about:blank')
    page.goto(url)
    wait_js(page, "() => settingsLoaded === true && document.documentElement.dataset.shell === 'new'")
    require(page.title().startswith('DesMou'), 'the title after a reload')
    # A narrow window (D353, replacing the classic fallback of D3): the rail stays, the header keeps one row, the name stays, and the courses
    # are a drawer that the ☰ of the header opens; a choice, Escape or a click on the page closes it.
    page.set_viewport_size({'width': 860, 'height': 900})
    require(page.evaluate("getComputedStyle(document.querySelector('aside nav')).position") == 'fixed', 'the rail stays under 900 px')
    head = page.evaluate("document.querySelector('body>header').getBoundingClientRect().height")
    require(head <= 62, 'the header keeps one row: %r' % head)
    expect(page.locator('header .brand-k')).to_be_visible()
    expect(page.locator('aside nav > #home')).to_be_visible()
    expect(page.locator('#k-side')).to_be_visible()
    expect(page.locator('#k-side')).to_have_attribute('aria-expanded', 'false')
    expect(page.locator('#courses')).to_be_hidden()
    require(not page.evaluate("document.querySelector('.layout').classList.contains('k-side-open')"), 'the drawer starts closed')
    page.locator('#k-side').click()
    expect(page.locator('#k-side')).to_have_attribute('aria-expanded', 'true')
    expect(page.locator('#courses')).to_be_visible()
    wait_js(page, "() => Math.abs(document.querySelector('.layout>aside').getBoundingClientRect().left - 72) < 1")  # the slide takes 0.18 s
    drawer = page.evaluate("(() => { const r = document.querySelector('.layout>aside').getBoundingClientRect(); return [r.left, r.right, r.top, r.bottom]; })()")
    require(drawer[0] >= RAIL - 1 and drawer[1] <= 860 and drawer[2] >= 58 and drawer[3] <= 900, 'the drawer sits beside the rail, inside the window: %r' % drawer)
    require(page.evaluate("getComputedStyle(document.querySelector('aside nav')).position") == 'fixed' and page.locator('aside nav > #home').is_visible(), 'the rail stays while the drawer is open')
    me = page.evaluate("(() => { const m = document.querySelector('.k-me').getBoundingClientRect(), a = document.querySelector('.layout>aside').getBoundingClientRect(); return [m.left - a.left, a.right - m.right]; })()")
    require(abs(me[0]) <= 1 and abs(me[1]) <= 1, 'the person\'s panel covers the sidebar\'s whole width (nothing shows beside it): %r' % me)
    page.keyboard.press('Escape')
    expect(page.locator('#courses')).to_be_hidden()
    wait_js(page, "() => document.activeElement.id === 'k-side'")
    page.locator('#k-side').click()
    expect(page.locator('#courses')).to_be_visible()
    page.locator('#courses button[data-cm-course]').first.click()
    expect(page.locator('#courses')).to_be_hidden()
    expect(page.locator('.k-course').first).to_be_visible()
    page.locator('#k-side').click()
    expect(page.locator('#courses')).to_be_visible()
    wait_js(page, "() => Math.abs(document.querySelector('.layout>aside').getBoundingClientRect().left - 72) < 1")  # let the slide end first
    # A click outside the drawer, on an empty place of the header's strip (nothing there to press; a floating frame's own buttons are not).
    strip = page.locator('#strip').bounding_box()  # S2b: the space switch now sits after ◀ ▶, so the strip's own empty end is aimed at
    page.mouse.click(strip['x'] + strip['width'] - 12, strip['y'] + strip['height'] / 2)
    expect(page.locator('#courses')).to_be_hidden()
    page.locator('#k-side').click()
    page.locator('aside nav > #inbox').click()
    expect(page.locator('#courses')).to_be_hidden()
    expect(page.locator('.inbox-root').first).to_be_visible()
    # The same page above 900 px: no ☰, the sidebar beside the rail again.
    page.set_viewport_size({'width': 1440, 'height': 900})
    expect(page.locator('#k-side')).to_be_hidden()
    expect(page.locator('#courses')).to_be_visible()
    context.close()
    require(not errors, 'page errors: %r' % errors)
    require(not foreign, 'requests outside DesMou: %r' % foreign)
    out.update({'tiles': len(rail), 'tiles_in_view': len(shown), 'title': 'DesMou — Connect. Study. Create.', 'separate_window': 'follows', 'reload': 'kept'})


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
    # D346: the course page is the profile-like page of «Νέα» from the first draw (the classic panel is gone).
    first_id = page.evaluate("data.courses[0].id")
    page.evaluate("(id) => workspaceOpen('course', id)", first_id)
    shown = "(id) => [...document.querySelectorAll('.k-course')].some(e => e.dataset.course === id && e.getClientRects().length)"
    wait_js(page, "() => !!document.getElementById('k-me')")
    wait_js(page, shown, first_id)
    # D378: the header's name is the identity's wordmark, the one for the theme shown (the other is hidden), and the mark lifts a little on hover, still with «reduce motion».
    kw = "header .dm-word-%s" % ('dark' if theme == 'dark' else 'light')
    other = "header .dm-word-%s" % ('light' if theme == 'dark' else 'dark')
    require(page.locator(kw).is_visible() and not page.locator(other).is_visible(), 'the wordmark of the theme in the header')
    require(page.evaluate("document.querySelector('header .brand-k .mk').dataset.src") == '/brand/desmou/icon.svg', 'the mark is the identity\'s icon')
    page.locator('header .brand').hover()
    # D421: under the pointer a pulse runs along the circuit and the light follows the pointer; with «reduce motion» nothing runs
    page.locator('header .brand-k .mk').hover()
    wait_js(page, "() => getComputedStyle(document.querySelector('header .brand-k .mk .dm-pulse')).animationName === 'dm-run'")
    wait_js(page, "() => document.querySelector('header .brand-k .mk').style.getPropertyValue('--dm-o') === '1'")
    wait_js(page, "() => getComputedStyle(document.querySelector('header .brand-k .mk')).transform !== 'none'")
    page.emulate_media(reduced_motion='reduce')
    wait_js(page, "() => getComputedStyle(document.querySelector('header .brand-k .mk')).transform === 'none'")
    wait_js(page, "() => getComputedStyle(document.querySelector('header .brand-k .mk .dm-pulse')).animationName === 'none'")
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
    require(page.locator('#query').get_attribute('placeholder') == 'Βρες μάθημα', 'the search field')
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
    require(row['text'] >= row['badge'] - 1 and abs(row['textTop'] - row['badgeTop']) < 16 and row['tallest'] <= 52, 'the letter badge first, every row on one line: %r' % row)
    me = page.evaluate("(() => { const m = document.getElementById('k-me'), r = m.getBoundingClientRect(), a = document.querySelector('.layout>aside').getBoundingClientRect(); return {text: m.querySelector('.k-who span').textContent, bottom: r.bottom, asideBottom: a.bottom, left: r.left >= a.left - 1, x: [r.left, r.right, a.left, a.right]}; })()")
    require('Υποδομή: δεν βρέθηκε' in me['text'] and abs(me['bottom'] - me['asideBottom']) < 4 and me['left'], 'the person’s panel at the sidebar’s foot, no infrastructure yet: %r' % me)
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
    for step in ('dim', 'dark', 'black', 'system'):  # D346: the quick switch goes through every theme: system → light → dim → dark → black → system
        page.locator('#k-me-theme').click()
        wait_js(page, "(t) => settingsValue.workspace.theme === t && document.documentElement.dataset.theme === t", step)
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
    require(tabs.count() == 6 and root.locator('[role=tab][aria-selected=true]').get_attribute('data-tab') == 'exams', 'six tabs, exams first')
    grid = root.locator('table.k-grid')
    expect(grid).to_be_visible()
    require(grid.locator('.k-pdf').count() >= 1, 'a paper in its exam session')
    root.locator('[role=tab][data-tab=exams]').focus()
    page.keyboard.press('ArrowRight')
    # D407: «Λύσεις», the solutions repository. GitHub is unreachable here (DESMOU_GITHUB_TEST_BASE is a closed loopback port):
    # the tab says it was not read, and the page itself contacts nothing.
    wait_js(page, "() => document.activeElement.dataset.tab === 'solutions' && document.activeElement.getAttribute('aria-selected') === 'true'")
    expect(root.locator('.k-tabpanel [data-wf-board]')).to_have_count(1)
    expect(root.locator('.k-tabpanel [data-wf-board-error]')).to_have_count(1, timeout=30000)
    expect(root.locator('.k-tabpanel [data-wf-board-empty]')).to_have_count(1)
    root.locator('[role=tab][data-tab=solutions]').focus()
    page.keyboard.press('ArrowRight')
    wait_js(page, "() => document.activeElement.dataset.tab === 'files' && document.activeElement.getAttribute('aria-selected') === 'true'")
    expect(root.locator('.k-tabpanel .org-files')).to_have_count(1)
    page.keyboard.press('ArrowRight')
    expect(root.locator('.k-tabpanel .course-chat')).to_be_visible()
    page.keyboard.press('ArrowRight')
    # D426: the Forum tab: the course's board by default (none known for a course with no semester or flow: «όρισε μία»), its change
    # hidden until asked, and the person's own Forum threads with their form.
    expect(root.locator('.k-tabpanel [data-forum-tab]')).to_be_visible()
    expect(root.locator('.k-tabpanel .forum-tab-edit summary')).to_be_visible()
    expect(root.locator('.k-tabpanel [data-forum-add]')).to_be_visible()
    page.keyboard.press('End')
    wait_js(page, "() => document.activeElement.dataset.tab === 'stats'")
    # G3 without an infrastructure: «Δεν βρέθηκε υποδομή».
    expect(root.locator('.k-noinfra b')).to_have_text('Δεν βρέθηκε υποδομή')
    page.keyboard.press('Home')
    wait_js(page, "() => document.activeElement.dataset.tab === 'exams'")
    # A settings refresh used to redraw the previous Forum tab over the exam grid.
    page.evaluate('() => forumTabsDraw()')
    expect(root.locator('.k-tabpanel [data-forum-tab]')).to_have_count(0)
    expect(grid).to_be_visible()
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
    # D353: a choice that opens a dialog closes the menu behind it (the menu stayed open beside the Settings dialog).
    page.locator('#k-more').click()
    expect(page.locator('#k-more-pop')).to_be_visible()
    page.locator('#k-more-pop #settings-open').click()
    expect(page.locator('#settings-dialog')).to_be_visible()
    expect(page.locator('#k-more-pop')).to_be_hidden()
    require('(R' not in page.locator('#settings-form').inner_text() and '(D0' not in page.locator('#settings-form').inner_text(), 'no internal requirement or decision numbers in the Settings dialog')
    page.keyboard.press('Escape')
    expect(page.locator('#settings-dialog')).to_be_hidden()
    # The infrastructure set in Settings → «Υποδομή», checked, found.
    reveal(page)
    tool(page, '#settings-open').click()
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
    tool(page, '#lang').select_option('en')
    expect(page.locator('.k-course[data-course="ntua-ece:course:3132"] [role=tab][data-tab=stats]').first).to_contain_text('Statistics')
    expect(page.locator('.k-course[data-course="ntua-ece:course:3132"] .k-hist h4').first).to_contain_text('Distribution of grades')
    reveal(page)
    tool(page, '#lang').select_option('el')
    page.keyboard.press('Escape')
    # Back to no infrastructure, so the next pass starts as a person's computer does.
    page.evaluate("(async () => { const v = settingsCopy(); v.infra.url = ''; await settingsSave(v); })()")
    wait_js(page, "() => settingsValue.infra.url === '' && settingsInfraState && settingsInfraState.state === 'not-configured'")
    context.close()
    require(not errors, 'page errors: %r' % errors)
    require(not foreign, 'requests outside DesMou: %r' % foreign)
    out['d3_' + theme] = {'tips': 'hover, focus, Escape', 'groups': len(heads), 'stats_rows': rows, 'xlsx_rows': n_rows}


def run_cards(browser, server, out):
    """D5 (USER D325): connection cards on the exam sessions, the person's own solutions, the chat's channels and authors."""
    from playwright.sync_api import expect
    errors, foreign = [], []
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(15000)
    origin = urlsplit(server.origin)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
    page.goto(server.origin + '/#' + server.secret + ':el')
    expect(page.locator('#state')).to_have_text('Φορτώθηκε η τοπική cache')
    wait_js(page, '() => settingsLoaded === true')
    wait_js(page, "() => !!document.getElementById('k-me')")

    def card(kind):
        wait_js(page, "(k) => { const c = document.getElementById('k-card'); return !!c && !c.hidden && c.dataset.kind === k; }", kind)
        return page.evaluate("""() => { const c = document.getElementById('k-card'), r = c.getBoundingClientRect(), dot = getComputedStyle(c.querySelector('b')).getPropertyValue('--c');
            return {label: c.getAttribute('aria-label'), title: c.querySelector('b').textContent, line: (c.querySelector('.k-card-line') || {}).textContent || '', dot: dot.trim(),
                    links: [...c.querySelectorAll('.k-card-go')].map(b => b.textContent), facts: [...c.querySelectorAll('.k-card-facts span')].map(s => s.textContent),
                    left: r.left, top: r.top, right: r.right, bottom: r.bottom, inView: r.left >= 0 && r.top >= 0 && r.right <= innerWidth && r.bottom <= innerHeight}; }""")

    def gone():
        wait_js(page, "() => { const c = document.getElementById('k-card'); return !c || c.hidden; }")

    def away():
        page.mouse.move(5, 890)

    def rect(locator):
        return locator.evaluate("e => { const r = e.getBoundingClientRect(); return {left: r.left, top: r.top, right: r.right, bottom: r.bottom}; }")

    cid = page.evaluate("data.courses.find(c => data.artifacts.some(a => a.course_id === c.id)).id")
    talk = page.evaluate("(id) => !!chatCourseChannel(id)", cid)  # a course the catalogue has not resolved has no channel, hence no link to one
    page.evaluate("(id) => workspaceOpen('course', id)", cid)
    root = page.locator('.k-course[data-course="%s"]:visible' % cid).first
    cell = root.locator('.k-cell[data-card=exam]').first
    expect(cell).to_be_visible()
    # An exam session: its papers, the person's solutions, the date, and a click to each.
    cell.hover()
    c = card('exam')
    where = rect(cell)
    require(c['label'].startswith('Συνδέσεις: ') and re.search(r'\d{4}', c['title']), 'the exam card is named: %r' % c)
    require(c['links'][0].startswith('📄 ') and '✍️ Νέα λύση εδώ' in c['links'] and any(l.startswith('💬 #') for l in c['links']) == talk and '📊 Στατιστικά' in c['links'], 'papers, a new solution, the chat where it has one, the statistics: %r' % c['links'])
    require(c['facts'][0].startswith('📄 ') and c['facts'][1].startswith('✎ '), 'its facts: %r' % c['facts'])
    require(c['inView'] and (c['top'] >= where['bottom'] - 1 or c['bottom'] <= where['top'] + 1), 'the card beside its cell, inside the window: %r %r' % (c, where))
    away()
    gone()
    # By keyboard: → on a paper's chip moves the focus into the card; ← and Escape go back to the chip.
    chip = cell.locator('.k-pdf').first
    chip.focus()
    page.keyboard.press('ArrowRight')
    wait_js(page, "() => !document.getElementById('k-card').hidden && document.activeElement.classList.contains('k-card-go')")
    page.keyboard.press('ArrowLeft')
    wait_js(page, "() => document.getElementById('k-card').hidden && document.activeElement.classList.contains('k-pdf')")
    page.keyboard.press('ArrowRight')
    wait_js(page, "() => !document.getElementById('k-card').hidden && document.activeElement.classList.contains('k-card-go')")
    page.keyboard.press('Escape')
    wait_js(page, "() => document.getElementById('k-card').hidden && document.activeElement.classList.contains('k-pdf')")
    # A click in the card does what it says: the paper opens in the viewer, the card is gone.
    cell.hover()
    card('exam')
    page.locator('#k-card .k-card-go').first.click()
    gone()
    wait_js(page, "() => [...document.querySelectorAll('.panel h2')].some(h => /\\.pdf/i.test(h.textContent) || h.closest('.fv-root'))", debug="() => [...document.querySelectorAll('.panel h2')].map(h => h.textContent).slice(0, 8)")
    away()
    # The person's own solution: made for this exam session, then a ✎ in its cell with its own card.
    exam = page.evaluate("(id) => { const e = docsExamOptions(id)[0]; return e.year + '\\n' + e.period; }", cid)
    doc_id = page.evaluate("async ([id, exam]) => (await docsCreate('markdown', 'solution', {title: '', course: id, exam, problem: ''})).id", [cid, exam])
    page.evaluate("(id) => workspaceOpen('course', id)", cid)
    page.evaluate("() => { if (typeof render === 'function') render(); }")
    root = page.locator('.k-course[data-course="%s"]:visible' % cid).first
    wait_js(page, "(id) => [...document.querySelectorAll('.k-course[data-course=\"' + id + '\"] .k-sol')].some(e => e.getClientRects().length)", cid)
    sol = root.locator('.k-sol[data-card=solution]').first
    sol.hover()
    s = card('solution')
    require(s['links'][0] == '✎ Άνοιγμα στον editor' and '📚 Το μάθημα' in s['links'] and s['facts'][0] == 'Δικό σου · σε αυτόν τον υπολογιστή', 'the solution of one’s own: %r' % s)
    # Over the ✎ the card is the solution’s; over its cell’s other places the exam session’s.
    away()
    gone()
    sol.focus()
    page.keyboard.press('ArrowRight')
    wait_js(page, "() => document.getElementById('k-card').dataset.kind === 'solution' && document.activeElement.classList.contains('k-card-go')")
    page.keyboard.press('Enter')
    wait_js(page, "(id) => dockTabs().some(t => t.kind === 'editor' && t.ref === id && t.visible)", doc_id)
    away()
    # The chat: a course's channel, and the authors of its messages.
    chat_cid = page.evaluate("data.courses.find(c => chatCourseChannel(c.id)).id")
    page.evaluate("(id) => chatOpen(id)", chat_cid)
    chat = page.locator('.chat-root:visible').first
    expect(chat).to_be_visible()
    ch = chat.locator('.chat-ch[aria-current=page]').first
    expect(ch).to_be_visible()
    ch.hover()
    k = card('channel')
    there = rect(ch)
    require(k['title'].startswith('§') and k['links'][0] == '💬 Άνοιγμα του καναλιού' and '📚 Το μάθημα' in k['links'], 'a course’s channel card: %r' % k)
    require(k['inView'] and (k['left'] >= there['right'] - 1 or k['right'] <= there['left'] + 1), 'beside the channel list, inside the window: %r %r' % (k, there))
    away()
    gone()
    ch.focus()
    page.keyboard.press('ArrowRight')
    wait_js(page, "() => !document.getElementById('k-card').hidden && document.activeElement.classList.contains('k-card-go')")
    page.keyboard.press('Escape')
    wait_js(page, "() => document.getElementById('k-card').hidden && document.activeElement.classList.contains('chat-ch')")
    box = chat.locator('.chat-input')
    box.fill('Δοκιμή των καρτών')
    box.press('Enter')
    expect(chat.locator('.chat-msg')).to_have_count(1)
    other = 'c' * 32
    current = page.evaluate('chat.current')
    with server.chat.lock:
        server.chat._append('profile.set', {'name': 'Test Author', 'color': '#1f9d74'}, other)  # D366: not a name of chat.NAMES, from which the person's own pseudonym is drawn: with «Shannon» for both, the first «Shannon» was the person's own message and its card said «you» (CI 47697844840, WebKit)
        server.chat._append('msg.post', {'ch': current, 'text': 'Και από εμένα', 'reply': None}, other)
    # Resolve the real receipt during the hover, even on a very fast server.
    # Keep a single hover and the original card deadline for this assertion.
    page.evaluate("""() => {
        const original = chatPrefs;
        let release;
        const gate = new Promise(resolve => { release = resolve; });
        window.releaseReceipt = release;
        chatPrefs = async changes => {
            if (!changes.read) return original(changes);
            chatPrefs = original;
            const saved = await original(changes);
            await gate;
            return saved;
        };
    }""")
    page.evaluate('() => chatLoad()')
    expect(chat.locator('.chat-msg')).to_have_count(2)
    mine = chat.locator('.chat-msg .chat-author').first
    anchor = mine.element_handle()
    mine.hover()
    page.evaluate('() => { window.releaseReceipt(); delete window.releaseReceipt; }')
    p = card('person')
    wait_js(page, '() => chat.state.stats[chat.current].unread === 0 && chat.state.prefs.read[chat.current] >= chat.state.stats[chat.current].last_seq')
    require(anchor.evaluate('el => el.isConnected'), 'read receipt replaced the hovered author')
    expect(ch.locator('.chat-badge')).to_have_count(0)
    require(p['line'].endswith('· Εσύ') and p['links'] == ['↪ Τελευταίο μήνυμα εδώ'] and p['facts'] == ['✉ φορτωμένα μηνύματα: 1'], 'the card of oneself: %r' % p)
    away()
    gone()
    theirs = chat.locator('.chat-msg .chat-author', has_text='Test Author').first
    theirs.hover()
    p = card('person')
    require(p['title'] == 'Test Author' and p['dot'] == '#1f9d74' and not p['line'].endswith('Εσύ'), 'the card of another, in their colour: %r' % p)
    page.locator('#k-card .k-card-go').click()
    gone()
    away()
    # Separate diagnostic after all assertions. Replay the former full
    # redraw on a real hover and observe engine-specific pointer retargeting.
    mine.hover()
    out['full_redraw_probe'] = mine.evaluate('''async el => {
        let retargeted = false;
        const over = e => { if (e.target.closest?.('.chat-author')) retargeted = true; };
        document.addEventListener('pointerover',over);
        chatDrawAll();
        await new Promise(resolve => setTimeout(resolve, 2 * SHELL_CARD_DELAY));
        document.removeEventListener('pointerover',over);
        const box = document.getElementById('k-card');
        return {detached:!el.isConnected, retargeted, card:!!box && !box.hidden && box.dataset.kind==='person'};
    }''')
    context.close()
    require(not errors, 'page errors: %r' % errors)
    require(not foreign, 'requests outside DesMou: %r' % foreign)
    out['cards'] = 'exam, solution, channel, person: hover, receipt kept author, →, ←, Escape'


def run_map(browser, server, out):
    """D7 (USER D325): the map of connections, walked by keyboard and by pointer; the bench of a large catalogue."""
    from playwright.sync_api import expect
    errors, foreign = [], []
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(15000)
    origin = urlsplit(server.origin)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
    page.goto(server.origin + '/#' + server.secret + ':el')
    expect(page.locator('#state')).to_have_text('Φορτώθηκε η τοπική cache')
    wait_js(page, '() => settingsLoaded === true')
    wait_js(page, "() => !!document.getElementById('k-me')")

    cid = page.evaluate("data.courses.find(c => data.artifacts.some(a => a.course_id === c.id)).id")
    exam = page.evaluate("(id) => { const e = docsExamOptions(id)[0]; return e.year + '\\n' + e.period; }", cid)
    doc_id = page.evaluate("async ([id, exam]) => (await docsCreate('markdown', 'solution', {title: '', course: id, exam, problem: ''})).id", [cid, exam])
    page.evaluate("(id) => workspaceOpen('course', id)", cid)
    root = page.locator('.k-course[data-course="%s"]:visible' % cid).first
    # The course page's button opens the map on this course.
    root.locator('.k-map').click()
    view = page.locator('.conn-view:visible').first
    expect(view).to_be_visible()
    expect(view.locator('.conn-scope')).to_have_value(cid)
    rows = lambda: page.locator('.conn-view:visible .conn-node')
    first = rows().first
    require(first.get_attribute('aria-level') == '1' and first.get_attribute('aria-expanded') == 'true' and 'conn-course' in first.get_attribute('class'), 'the course is the root, open')
    kinds = page.evaluate("() => [...document.querySelectorAll('.conn-view .conn-node')].map(e => e.dataset.connKind)")
    require(kinds[0] == 'course' and 'forum' in kinds and 'stats' in kinds and 'session' in kinds and 'paper' not in kinds, 'a course: its hubs and its sessions, branches closed: %r' % kinds)
    require(page.evaluate("() => document.querySelectorAll('.conn-view [tabindex=\"0\"]').length") == 1, 'one stop of the tab key in the tree')
    # By keyboard: ↓ to the first session with papers, → opens it, → goes in, ← goes out, ← closes.
    first.focus()
    page.keyboard.press('ArrowDown')
    wait_js(page, "() => document.activeElement.classList.contains('conn-node') && !document.activeElement.classList.contains('conn-course')")
    session = page.locator('.conn-view:visible .conn-session[aria-expanded=false]').first
    session.focus()
    page.keyboard.press('ArrowRight')
    wait_js(page, "() => document.activeElement.dataset.connKind === 'session' && document.activeElement.getAttribute('aria-expanded') === 'true'")
    require(page.locator('.conn-view:visible .conn-paper').count() >= 1, 'its papers are in the tree')
    page.keyboard.press('ArrowRight')
    wait_js(page, "() => ['paper', 'solution'].includes(document.activeElement.dataset.connKind) && document.activeElement.getAttribute('aria-level') === '3'")
    page.keyboard.press('ArrowLeft')
    wait_js(page, "() => document.activeElement.dataset.connKind === 'session'")
    page.keyboard.press('ArrowLeft')
    wait_js(page, "() => document.activeElement.dataset.connKind === 'session' && document.activeElement.getAttribute('aria-expanded') === 'false'")
    require(page.locator('.conn-view:visible .conn-paper').count() == 0, 'a closed branch has none of its rows in the page')
    page.keyboard.press('Home')
    wait_js(page, "() => document.activeElement.dataset.connKind === 'course'")
    page.keyboard.press('End')
    wait_js(page, "() => { const e = document.activeElement, s = e.closest('.conn-scroll'), r = e.getBoundingClientRect(), b = s.getBoundingClientRect(); return e.classList.contains('conn-session') && r.top >= b.top - 1 && r.bottom <= b.bottom + 1; }")
    # The card of D5 on a node: Space, then Escape returns; a hover shows the same.
    page.keyboard.press('Home')
    page.keyboard.press('ArrowDown')
    session = page.locator('.conn-view:visible .conn-session').first
    session.focus()
    page.keyboard.press('Space')
    wait_js(page, "() => { const c = document.getElementById('k-card'); return !!c && !c.hidden && c.dataset.kind === 'exam' && document.activeElement.classList.contains('k-card-go'); }")
    page.keyboard.press('Escape')
    wait_js(page, "() => document.getElementById('k-card').hidden && document.activeElement.classList.contains('conn-session')")
    page.locator('.conn-view:visible .conn-course').hover()
    wait_js(page, "() => { const c = document.getElementById('k-card'); return !!c && !c.hidden && c.dataset.kind === 'course'; }")
    page.mouse.move(5, 890)
    wait_js(page, "() => document.getElementById('k-card').hidden")
    # The person's own solution is in its exam session; Enter opens the editor.
    sess_id = page.evaluate("(exam) => 's:' + %s + '\\n' + exam" % json.dumps(cid), exam)
    page.evaluate("([id]) => { const e = [...document.querySelectorAll('.conn-view .conn-session')].find(x => x.dataset.connId === id); e && e.focus(); }", [sess_id])
    page.keyboard.press('ArrowRight')
    wait_js(page, "() => document.querySelector('.conn-view .conn-solution') !== null")
    page.locator('.conn-view:visible .conn-solution').first.focus()
    page.keyboard.press('Enter')
    wait_js(page, "(id) => dockTabs().some(t => t.kind === 'editor' && t.ref === id && t.visible)", doc_id)
    # Back to the map: a paper opens in the viewer on Enter.
    page.evaluate("(id) => connectionsOpen(id)", cid)
    expect(page.locator('.conn-view:visible')).to_be_visible()
    page.evaluate("([id]) => { const e = [...document.querySelectorAll('.conn-view .conn-session')].find(x => x.dataset.connId === id); e && e.focus(); }", [sess_id])
    page.keyboard.press('ArrowRight')
    wait_js(page, "() => document.querySelector('.conn-view .conn-paper') !== null")
    page.locator('.conn-view:visible .conn-paper').first.focus()
    page.keyboard.press('Enter')
    wait_js(page, "() => [...document.querySelectorAll('.panel h2')].some(h => /\\.pdf/i.test(h.textContent) || h.closest('.fv-root'))", debug="() => [...document.querySelectorAll('.panel h2')].map(h => h.textContent).slice(0, 8)")
    # All courses: a column of closed courses; «open every branch» is a map of many rows with a window of them in the page.
    page.evaluate("() => workspaceOpen('connections')")
    expect(page.locator('.conn-view:visible')).to_be_visible()
    page.locator('.conn-view:visible .conn-scope').select_option('all')
    total = page.evaluate("() => data.courses.length")
    wait_js(page, "(n) => document.querySelector('.conn-view .conn-count').textContent === (n + 1) + ' κόμβοι'", total)
    require(page.locator('.conn-view:visible .conn-session').count() == 0, 'all courses: the courses only, every branch closed')
    count_text = lambda: page.locator('.conn-view:visible .conn-count').inner_text()
    require(count_text() == '%d κόμβοι' % (total + 1), 'the count of nodes: %r' % count_text())
    t0 = time.perf_counter()
    page.locator('.conn-view:visible [data-conn-expand]').click()
    wait_js(page, "() => { const n = parseInt(document.querySelector('.conn-view .conn-count').textContent, 10); return n > 100; }")
    expanded = int(count_text().split()[0])
    in_page = page.locator('.conn-view:visible .conn-node').count()
    require(expanded > 3 * in_page and in_page < 160, 'a window of the %d nodes is in the page: %d' % (expanded, in_page))
    page.locator('.conn-view:visible .conn-scroll').evaluate("e => { e.scrollTop = e.scrollHeight; }")
    wait_js(page, "() => [...document.querySelectorAll('.conn-view .conn-node')].some(e => e.getAttribute('aria-posinset') === e.getAttribute('aria-setsize') && e.dataset.connKind !== 'root')")
    wait_js(page, "() => document.querySelectorAll('.conn-view .conn-node').length < 160")
    page.locator('.conn-view:visible [data-conn-collapse]').click()
    wait_js(page, "(n) => document.querySelector('.conn-view .conn-count').textContent === (n + 1) + ' κόμβοι'", total)
    out['map'] = {'nodes_all_open': expanded, 'in_page': in_page, 'seconds': round(time.perf_counter() - t0, 2)}
    context.close()
    require(not errors, 'page errors: %r' % errors)
    require(not foreign, 'requests outside DesMou: %r' % foreign)

    # The bench: a catalogue of 200 courses with 36 exam sessions and 108 papers each (29 601 nodes with every branch open: the courses' channels are nodes too), in a page of its own.
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(60000)
    page.goto(server.origin + '/#' + server.secret + ':el')
    expect(page.locator('#state')).to_have_text('Φορτώθηκε η τοπική cache')
    wait_js(page, '() => settingsLoaded === true')
    page.evaluate("() => workspaceOpen('connections')")
    expect(page.locator('.conn-view:visible')).to_be_visible()
    bench = page.evaluate("""() => {
      const big = { snapshot: data.snapshot, flows: data.flows, folders: [], exams: [], courses: [], artifacts: [] };
      for (let c = 0; c < 200; c++) {
        big.courses.push({ id: 'ntua-ece:course:' + (9000 + c), title: 'Μάθημα ' + c, map_row: 'Κ', semesters: [4] });
        for (let y = 2010; y < 2022; y++) for (const p of ['feb', 'jun', 'sep']) for (let f = 0; f < 3; f++) big.artifacts.push({ course_id: 'ntua-ece:course:' + (9000 + c), year: y, period: p, raw_period: p, path: 'c' + c + '/' + y + '/' + p + '/' + f + '.pdf', blob: 'b' });
      }
      const panel = [...connPanels].find((p) => p.isConnected), st = connStates.get(panel), time = (fn) => { const t0 = performance.now(); fn(); return +(performance.now() - t0).toFixed(1); };
      const real = data;
      data = big;
      const drawMs = time(() => connDraw(panel));                        // index of 21 600 papers, the layout of the closed catalogue
      const expandMs = time(() => connExpandAll(panel));                 // every branch built, the layout of every row, one window painted
      const nodes = st.layout.order.length, inPage = st.dom.size;
      const sc = st.scroll, paints = [];
      for (let i = 0; i < 20; i++) { sc.scrollTop = Math.floor(sc.scrollHeight * i / 20); paints.push(time(() => connPaint(panel))); }
      const toggleMs = time(() => connToggle(panel, st.layout.order[1].node.id, false));
      data = real;
      return { courses: 200, papers: big.artifacts.length, nodes, inPage, drawMs, expandMs, paintMsMax: Math.max(...paints), paintMsMean: +(paints.reduce((a, b) => a + b, 0) / paints.length).toFixed(2), toggleMs };
    }""")
    require(bench['nodes'] == 29601 and bench['inPage'] < 160, 'the catalogue of the bench: %r' % bench)
    require(bench['expandMs'] < 20000, 'a map of every branch of 200 courses within seconds, not minutes: %r' % bench)
    out['map_bench'] = bench
    context.close()


def closed_github():
    """D407: the course page's «Λύσεις» reads GitHub when it is opened; in this check GitHub is a loopback port nobody listens
    on, so the backend's reading fails at once and nothing leaves the machine."""
    import socket
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
    os.environ['DESMOU_GITHUB_TEST_BASE'] = 'http://127.0.0.1:%d' % port


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    closed_github()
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
            # D5: the connection cards beyond the sidebar, on a workspace of their own (a made document and chat messages stay there).
            with tempfile.TemporaryDirectory(prefix='desmou-shell-cards-') as root3:
                seed(root3)
                with running_server(root3) as server:
                    run_cards(browser, server, out)
                    run_map(browser, server, out)  # D7: on the same workspace (it has a document of its own and chat messages)
        finally:
            browser.close()
            httpd.shutdown()
            httpd.server_close()
    print(json.dumps({'shell_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'controlled offline', **out}, ensure_ascii=False))


if __name__ == '__main__':
    main()
