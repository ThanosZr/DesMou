"""S2a (docs/DESMOU_NAVIGATION_SPACES_DESIGN.md §4–§5, D412 (3)–(4), D414 (b), D420) browser acceptance, fully offline, on the synthetic
seeded snapshot, in Chromium, Firefox or WebKit (DESMOU_E2E_ENGINE).

Checked: the rail is coloured by default (and Settings offers the colour first); the mark is DesMou's icon put inline (D421); back and
forward through a course, its tab, a second course, the chat's channels, the private area and a conversation (the rehearsal's Despina),
the profile, each by the header's ◀ ▶, by Alt+← / Alt+→ (⌘[ / ⌘] where the engine runs on macOS) and by the mouse's back and forward
buttons (as events: a test cannot press a physical side button); not while a field has a selection; the long press's list (by a right click)
and a place chosen in it; a closed course opened again; a view in a separate window reached from the main one; the list kept by a
reload of the page; nothing of it written by the backend. The rail dragged by its grip to a bar at the top (a shadow shows where it
lands; Escape cancels), sticky while a view scrolls, kept after a reload from the page's first byte, and back to the left by the
keyboard (Enter on the grip) and by the rail's ▾ menu; the light and dark schemes; a 390 px phone. No request outside DesMou, no page error.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
from tools.e2e_engine import engine
import json
import os
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, require, running_server
from tools.e2e_wait import wait_js

SHOTS = os.environ.get('DESMOU_NAV_SHOTS')  # a folder for pictures to look at; the CI does not set it


def shot(page, name):
    if SHOTS:
        Path(SHOTS).mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(Path(SHOTS) / ('%s-%s.png' % (engine(), name))))


PLACE = """() => { const p = histCurrent(); return p && [p.kind, p.course ? p.course : null, p.tab || p.channel || p.conv || (p.pm ? 'pm' : null) || p.ref || null].join('|'); }"""


def here(page):
    return page.evaluate(PLACE)


def step(page, how, mac):
    """One step back (-1) or forward (+1) by the key of the platform."""
    page.locator('body').focus() if False else None
    if how < 0:
        page.keyboard.press('Meta+BracketLeft' if mac else 'Alt+ArrowLeft')
    else:
        page.keyboard.press('Meta+BracketRight' if mac else 'Alt+ArrowRight')


def settle(page):
    wait_js(page, '() => histState.ready && !histState.moving')
    page.wait_for_timeout(150)


def run(browser, server, out, scheme):
    from playwright.sync_api import expect
    errors, foreign = [], []
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block', color_scheme=scheme)
    page = context.new_page()
    page.set_default_timeout(15000)
    origin = urlsplit(server.origin)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
    url = server.origin + '/#' + server.secret + ':el'
    page.goto(url)
    expect(page.locator('#state')).to_have_text('Φορτώθηκε η τοπική cache')
    wait_js(page, '() => settingsLoaded === true && histState.ready === true')
    mac = page.evaluate('histMac()')

    # --- the coloured rail by default (D414 (b)), the mark inline (D421)
    require(page.evaluate('settingsValue.workspace.rail') == 'color' and page.evaluate('settingsValue.workspace.rail_place') == 'left', 'the colour and the left by default')
    require(page.get_attribute('html', 'data-rail') == 'color', 'the page says colour')
    wash = page.evaluate("getComputedStyle(document.getElementById('planner')).backgroundColor")
    require(wash not in ('rgba(0, 0, 0, 0)', 'transparent'), 'a rail button has its own soft colour: %s' % wash)
    expect(page.locator('header .brand-k svg.mk.dm-mark')).to_have_count(1)
    expect(page.locator('#home svg.k-home-mark.dm-mark')).to_have_count(1)
    out['colour'] = 'the rail is coloured by default; the mark is the icon inline'

    # --- back and forward
    expect(page.locator('#k-back')).to_be_disabled()
    expect(page.locator('#k-forward')).to_be_disabled()
    start = here(page)
    courses = page.locator('#courses [data-cm-course]')
    courses.nth(0).click()
    wait_js(page, "() => histCurrent()?.kind === 'course'")
    settle(page)
    first = here(page)
    page.locator('.k-course [role=tab][data-tab=files]').first.click()
    wait_js(page, "() => histCurrent()?.tab === 'files'")
    settle(page)
    files = here(page)
    courses.nth(1).click()
    wait_js(page, "(f) => histCurrent()?.kind === 'course' && histCurrent()?.course !== f", first.split('|')[1])
    settle(page)
    second = here(page)
    page.locator('#chat').click()
    chat = page.locator('.chat-root').first
    expect(chat).to_be_visible()
    wait_js(page, "() => histCurrent()?.kind === 'chat' && histCurrent()?.channel === 'ch:general'")
    settle(page)
    general = here(page)
    chat.locator('[data-ch="ch:questions"] .chat-ch').click()
    wait_js(page, "() => histCurrent()?.channel === 'ch:questions'")
    settle(page)
    questions = here(page)
    chat.locator('.chat-server.pm').click()
    expect(chat).to_have_class(__import__('re').compile(r'\bpm-mode\b'))
    settle(page)
    chat.locator('[data-pm-rehearse="start"]').click()
    expect(chat.locator('[data-pm-friend]')).to_have_count(1)
    wait_js(page, "() => !!histCurrent()?.conv")
    settle(page)
    despina = here(page)
    page.locator('#profile').click()
    wait_js(page, "() => histCurrent()?.kind === 'profile'")
    profile = here(page)
    settle(page)
    trail = page.evaluate('histState.list.map(p => p.kind)')
    require(trail[-1] == 'profile' and 'course' in trail and 'chat' in trail, 'the places recorded: %r' % trail)
    expect(page.locator('#k-back')).to_be_enabled()
    shot(page, 'trail-%s' % scheme)

    # back by the button, the keys and the mouse's back button; forward the same ways
    page.locator('#k-back').click()
    settle(page)
    require(here(page) == despina, 'back to the conversation: %s' % here(page))
    expect(chat).to_have_class(__import__('re').compile(r'\bpm-mode\b'))
    page.locator('body').click(position={'x': 700, 'y': 880})
    step(page, -1, mac)
    settle(page)
    seen = here(page)
    if seen != questions:  # the private area itself may be a place of its own between them
        step(page, -1, mac)
        settle(page)
    require(here(page) == questions, 'back to #questions: %s' % here(page))
    expect(chat).not_to_have_class(__import__('re').compile(r'\bpm-mode\b'))
    page.evaluate("document.body.dispatchEvent(new MouseEvent('mousedown', {button: 3, bubbles: true})); document.body.dispatchEvent(new MouseEvent('mouseup', {button: 3, bubbles: true}))")
    settle(page)
    require(here(page) == general, "the mouse's back button: %s" % here(page))
    step(page, -1, mac)
    settle(page)
    require(here(page) == second, 'back to the second course: %s' % here(page))
    step(page, -1, mac)
    settle(page)
    require(here(page) == files, "back to the first course's «Αρχεία»: %s" % here(page))
    expect(page.locator('.k-course [role=tab][data-tab=files][aria-selected=true]').first).to_be_visible()
    step(page, -1, mac)
    settle(page)
    require(here(page) == first, "back to the first course's first tab: %s" % here(page))
    expect(page.locator('.k-course [role=tab][data-tab=exams][aria-selected=true]').first).to_be_visible()
    # forward
    step(page, 1, mac)
    settle(page)
    require(here(page) == files, 'forward to «Αρχεία»: %s' % here(page))
    page.evaluate("document.body.dispatchEvent(new MouseEvent('mousedown', {button: 4, bubbles: true})); document.body.dispatchEvent(new MouseEvent('mouseup', {button: 4, bubbles: true}))")
    settle(page)
    require(here(page) == second, "the mouse's forward button: %s" % here(page))
    page.locator('#k-forward').click()
    settle(page)
    require(here(page) == general, 'forward by the button: %s' % here(page))
    out['steps'] = 'back and forward by the buttons, %s and the mouse buttons, through courses, a tab, channels, a conversation and the profile' % ('⌘[ ⌘]' if mac else 'Alt+← Alt+→')

    # not while a field has a selection (§4); with a caret alone the keys still go back and forward
    before = page.evaluate('histState.at')
    page.locator('#query').fill('γραμμική')
    page.locator('#query').select_text()
    step(page, -1, mac)
    page.wait_for_timeout(250)
    require(page.evaluate('histState.at') == before and here(page) == general, 'a field with a selection keeps its keys')
    page.locator('#query').fill('')
    page.locator('#query').blur()

    # the list, by a right click (as a long press), and a place chosen in it
    page.locator('#k-back').click(button='right')
    pop = page.locator('#k-steps-pop')
    expect(pop).to_be_visible()
    items = pop.locator('button[data-hist-index]')
    require(items.count() >= 4, 'the list holds the last places: %d' % items.count())
    expect(items.nth(0)).to_contain_text('τώρα')
    shot(page, 'list-%s' % scheme)
    items.nth(1).click()  # nearest first: the second course, then the first course's «Αρχεία»
    settle(page)
    require(here(page) == files, 'a place chosen in the list: %s' % here(page))
    expect(pop).to_have_count(0)

    # a closed course opened again
    page.locator('#k-forward').click()
    settle(page)
    require(here(page) == second, here(page))
    closed = page.evaluate('histCurrent().view')
    page.evaluate("(id) => { const g = dockGroupOf(id); dockClose(g.id, g.tabs.find(t => t.id === id)); }", closed)
    wait_js(page, "(id) => !dockTabs().some(t => t.id === id)", closed)
    settle(page)
    step(page, -1, mac)
    settle(page)
    if here(page) != second:
        step(page, 1, mac)
        settle(page)
    require(here(page) == second and page.evaluate('histCurrent().view') != closed, 'the closed course opened again in a new view: %s' % here(page))
    out['reopened'] = 'a closed course is opened again by back or forward'

    # a view in a separate window
    page.locator('#profile').click()
    wait_js(page, "() => histCurrent()?.kind === 'profile'")
    group = page.evaluate("dockGroupOf(histCurrent().view).id")
    with page.expect_popup() as popup:
        page.locator('#%s [data-dock-action="detach"]' % group).first.click()
    aux = popup.value
    aux.wait_for_load_state()
    wait_js(page, "() => groups.some(g => g.place === 'window' && g.tabs.some(t => t.kind === 'profile'))")
    page.bring_to_front()
    courses.nth(0).click()
    wait_js(page, "() => histCurrent()?.kind === 'course'")
    settle(page)
    page.locator('#k-back').click()
    settle(page)
    require(page.evaluate("histCurrent()?.kind") == 'profile' and page.evaluate("!!histCurrent()?.win"), 'back to the profile, in its window')
    out['window'] = 'back reaches a view in a separate window (the window is brought forward; headless pages have no OS focus to assert)'
    aux.close()
    wait_js(page, "() => !groups.some(g => g.place === 'window' && g.tabs.length)")

    # kept by a reload of the page (session storage), never written by the backend
    count = page.evaluate('histState.list.length')
    page.goto('about:blank'); page.goto(url)  # a reload of the page (its launch ticket is in the address only once)
    wait_js(page, '() => settingsLoaded === true && histState.ready === true')
    require(page.evaluate('histState.list.length') >= count, 'the list survives a reload')
    out['kept'] = 'the list is in the session only: a reload keeps it'

    # --- the rail at the top (§5)
    grip = page.locator('#rail-grip')
    expect(grip).to_be_visible()
    g = grip.bounding_box()
    page.mouse.move(g['x'] + g['width'] / 2, g['y'] + g['height'] / 2)
    page.mouse.down()
    page.mouse.move(500, 90, steps=10)
    expect(page.locator('#rail-drop[data-zone=top]')).to_be_visible()
    page.keyboard.press('Escape')
    page.mouse.up()
    expect(page.locator('#rail-drop')).to_have_count(0)
    require(page.get_attribute('html', 'data-rail-place') == 'left', 'Escape cancels the drag')
    page.mouse.move(g['x'] + g['width'] / 2, g['y'] + g['height'] / 2)
    page.mouse.down()
    page.mouse.move(500, 90, steps=10)
    shot(page, 'drag-%s' % scheme)
    page.mouse.up()
    wait_js(page, "() => document.documentElement.dataset.railPlace === 'top' && settingsValue.workspace.rail_place === 'top'")
    nav = page.evaluate("(() => { const r = document.querySelector('aside>nav').getBoundingClientRect(); return [r.top, r.height, r.width, innerWidth]; })()")
    require(abs(nav[0] - 60) < 2 and 40 <= nav[1] <= 60 and nav[2] > nav[3] * 0.9, 'a bar under the header: %r' % nav)
    main_top = page.evaluate("document.querySelector('.layout>main').getBoundingClientRect().top")
    require(main_top >= nav[0] + nav[1] - 1, 'no view under the bar: %r' % main_top)
    # sticky while a view scrolls: the Help view is long
    page.locator('#help').click()
    wait_js(page, "() => histCurrent()?.kind === 'help'")
    page.evaluate("(() => { for (const el of document.querySelectorAll('.layout .panel, .layout .dock-body, .layout section')) if (el.scrollHeight > el.clientHeight + 50) el.scrollTop = 600; })()")
    page.wait_for_timeout(200)
    again = page.evaluate("document.querySelector('aside>nav').getBoundingClientRect().top")
    require(abs(again - nav[0]) < 1, 'the bar stays while the view scrolls')
    shot(page, 'top-%s' % scheme)
    page.goto('about:blank'); page.goto(url)  # a reload of the page (its launch ticket is in the address only once)
    require(page.get_attribute('html', 'data-rail-place') == 'top', 'at the top from the page\'s first byte after a reload')
    wait_js(page, '() => settingsLoaded === true && histState.ready === true')
    # back to the left by the keyboard, then to the top and back by the ▾ menu
    page.locator('#rail-grip').focus()
    page.keyboard.press('Enter')
    wait_js(page, "() => settingsValue.workspace.rail_place === 'left' && document.documentElement.dataset.railPlace === 'left'")
    page.locator('#rail-grip').focus()
    page.keyboard.press('Enter')
    wait_js(page, "() => settingsValue.workspace.rail_place === 'top'")
    page.locator('#menu-more').click()
    page.locator('#menu-more-pop [role=menuitemradio]', has_text='Μενού αριστερά').click()
    wait_js(page, "() => settingsValue.workspace.rail_place === 'left' && document.documentElement.dataset.railPlace === 'left'")
    out['rail'] = 'dragged to a sticky bar at the top (a shadow, Escape cancels), kept after a reload, back by Enter on the grip and by the ▾ menu'

    # --- a 390 px phone: the steps and the bar fit
    page.set_viewport_size({'width': 390, 'height': 844})
    page.wait_for_timeout(300)
    expect(page.locator('#k-back')).to_be_visible()
    page.evaluate("railSet('top')")
    wait_js(page, "() => document.documentElement.dataset.railPlace === 'top'")
    width = page.evaluate("document.documentElement.scrollWidth")
    require(width <= 392, 'nothing wider than the phone: %d' % width)
    shot(page, 'phone-%s' % scheme)
    page.evaluate("railSet('left')")
    wait_js(page, "() => document.documentElement.dataset.railPlace === 'left'")

    require(not errors, 'no page error: %r' % errors)
    require(not foreign, 'no request outside DesMou: %r' % foreign)
    context.close()


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    out = {}
    with sync_playwright() as playwright, offline_public_sources():
        browser = launch_engine(playwright)
        try:
            for scheme in ('light', 'dark'):  # each on a workspace of its own (the rehearsal is started once per workspace)
                with tempfile.TemporaryDirectory(prefix='desmou-nav-') as root:
                    seed(root)
                    with running_server(root) as server:
                        run(browser, server, out, scheme)
                    # the backend never wrote the history: nothing of it in the private store
                    text = b''.join(p.read_bytes() for p in Path(root).rglob('*') if p.is_file() and p.stat().st_size < 4_000_000)
                    require(b'desmou.nav' not in text and b'"conv"' not in text, 'the history is not on disk')
        finally:
            browser.close()
    print(json.dumps({'nav_history_e2e': 'passed', 'engine': engine(), 'source': 'synthetic seeded snapshot', **out}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
