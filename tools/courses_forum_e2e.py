"""Developer-only browser acceptance of D426 (USER 10/12/2026 14:35), offline on the synthetic seeded snapshot, with the course list
hidden as DesMou's default (the seed stores no setting here).

Checks: the course list is hidden and the page uses the width beside the rail; its «Εμφάνιση μαθημάτων» tab unfolds when the pointer comes
near the edge and opens the list over the page; Escape and a click elsewhere close it; the pin keeps it beside the rail, is saved, and the
next load is served with it pinned from its first byte; «‹» hides it again. Settings ▸ Navigator holds the model's choice, the CPU line
and the planned GPU, reached from the Navigator's one chip. The counts under the courses name what they count. A course's Forum tab shows
its board on the ΣΗΜΜΥ Forum by default (the semester's board, its «Παλιά θέματα», «Σημειώσεις», a title search there), every link
opening through the backend's opener only; a Forum thread of the person's is kept, listed and shown among the course's related
discussions, and removed. In the chat, an answered message carries «1 απάντηση», which opens its thread (its message and the answers),
and «Όλο το κανάλι» goes back; nothing is drawn above the composer. Greek, light and dark, 390 px; no page error, nothing leaves DesMou.
"""
from tools.e2e_engine import launch as launch_engine  # chromium, firefox or webkit (USER D257)
import json
import re
import tempfile
from urllib.parse import urlsplit, parse_qs

from tools.browser_e2e import course_tab, foreign_request, require, running_server
from tools.e2e_wait import wait_js

OPEN = re.compile(r'(^|\s)k-side-open(\s|$)')  # the layout's other classes differ between engines



def wait_opened(page, opened, count, timeout=10):
    """Wait until the backend has been asked to open one more address: the page posts it, so one round trip of the page
    does not prove it arrived (WebKit on Ubuntu read the list before it did, D441)."""
    for _ in range(int(timeout / 0.05)):
        if len(opened) > count:
            return
        page.wait_for_timeout(50)
    raise AssertionError('the backend was not asked to open an address within %ss' % timeout)

def press_tab(page):
    """The tab pressed from the keyboard (focus, Enter): a person's path too, and the same in every engine (the pointer's path, near the
    edge and then a click on a tab that unfolds under it, is checked once above in Chromium only, where its geometry is measured)."""
    page.locator('#k-courses-tab').focus()
    page.keyboard.press('Enter')


def open_page(browser, server, scheme='light', width=1440):
    context = browser.new_context(viewport={'width': width, 'height': 900}, color_scheme=scheme, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(15000)
    errors, foreign = [], []
    origin = urlsplit(server.origin)
    page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(server.origin + '/#' + server.secret + ':el')
    wait_js(page, "() => typeof settingsLoaded !== 'undefined' && settingsLoaded === true")
    return context, page, errors, foreign


def run(browser, root, out):
    from playwright.sync_api import expect
    with running_server(root) as server:
        opened = []
        server.opener = opened.append
        context, page, errors, foreign = open_page(browser, server)
        try:
            # 1. The course list hidden by default, the page beside the rail.
            aside = page.locator('.layout>aside')
            tab = page.locator('#k-courses-tab')
            expect(tab).to_be_visible()
            require(page.evaluate("document.documentElement.dataset.courses") is None, 'no data-courses: the default hides the list')
            box = page.evaluate("(() => { const a = document.querySelector('.layout>aside').getBoundingClientRect(), m = document.querySelector('.layout>main').getBoundingClientRect(); return [Math.round(a.right), Math.round(m.left)]; })()")
            require(box[0] <= 0 and box[1] <= 90, 'the list off the page, the page beside the rail: %r' % box)
            require(page.evaluate("getComputedStyle(document.querySelector('.layout>aside>nav')).visibility") == 'visible', 'the rail stays')
            folded = tab.bounding_box()['width']
            # 2. Near the edge, the tab unfolds into «Εμφάνιση μαθημάτων».
            page.mouse.move(80, 450)
            expect(tab).to_have_class('k-courses-tab near')
            wait_js(page, "() => document.querySelector('#k-courses-tab').getBoundingClientRect().width > 120")
            expect(tab).to_have_text('Εμφάνιση μαθημάτων')
            expect(tab).to_have_attribute('aria-label', 'Εμφάνιση της λίστας μαθημάτων')
            out['tab_px'] = [round(folded), round(tab.bounding_box()['width'])]
            # 3. A press opens the list over the page; Escape closes it; a click elsewhere too.
            press_tab(page)
            expect(page.locator('.layout')).to_have_class(OPEN)
            expect(tab).to_have_attribute('aria-expanded', 'true')
            wait_js(page, "() => Math.round(document.querySelector('.layout>aside').getBoundingClientRect().left) === Math.round(document.querySelector('.layout>aside>nav').getBoundingClientRect().right)")
            expect(page.locator('#query')).to_be_focused()
            page.keyboard.press('Escape')
            expect(page.locator('.layout')).not_to_have_class(OPEN)
            press_tab(page)
            page.mouse.click(900, 500)
            expect(page.locator('.layout')).not_to_have_class(OPEN)
            # 4. The counts name what they count.
            press_tab(page)
            expect(page.locator('#counts')).to_contain_text('μαθήματα')
            require('Ημερομηνία' not in page.locator('#counts').inner_text(), 'not a column header')
            require(any(w in page.locator('#counts').inner_text() for w in ('εξετάσεις', 'εξέταση')), 'exam sessions named')
            # 5. Pinned: saved, served pinned on the next load; then hidden again.
            pin = page.locator('#k-courses-pin')
            expect(pin).to_have_attribute('aria-label', 'Καρφίτσωμα δίπλα στο μενού')
            # Match the slide-in check above before moving the pointer to Pin.
            expect(page.locator('.layout')).to_have_class(OPEN)
            wait_js(page, "() => Math.round(document.querySelector('.layout>aside').getBoundingClientRect().left) === Math.round(document.querySelector('.layout>aside>nav').getBoundingClientRect().right)")
            expect(page.locator('#query')).to_be_focused()
            pin.click()
            wait_js(page, "() => settingsValue.workspace.courses_panel === 'pinned'")
            expect(tab).to_be_hidden()
            require(server.settings.read()['value']['workspace']['courses_panel'] == 'pinned', 'stored pinned')
            require(not errors and not foreign, 'before the next load: %r %r' % (errors[:3], foreign[:3]))
            context.close()
            context, page, errors, foreign = open_page(browser, server)  # the next load (a new start of the page, with its key)
            require(page.evaluate("document.documentElement.dataset.courses") == 'pinned', 'served pinned')
            box = page.evaluate("(() => { const a = document.querySelector('.layout>aside').getBoundingClientRect(), m = document.querySelector('.layout>main').getBoundingClientRect(); return [Math.round(a.left), Math.round(a.right), Math.round(m.left)]; })()")
            require(box[0] >= 60 and box[2] >= box[1], 'the list beside the rail, the page after it: %r' % box)
            expect(page.locator('#k-courses-pin')).to_have_attribute('aria-label', 'Απόκρυψη της λίστας')
            page.locator('#k-courses-pin').click()
            wait_js(page, "() => settingsValue.workspace.courses_panel === 'popup'")
            expect(page.locator('#k-courses-tab')).to_be_visible()
            out['courses'] = 'hidden by default, tab unfolds near the edge, opens over the page, Esc and outside close, pinned saved and served'
            # 6. Settings ▸ Navigator, from the Navigator's chip.
            page.locator('#navigator').click()
            chip = page.locator('.navigator-root [data-nm-settings]').first
            expect(chip).to_have_text('Μοντέλο: Κανόνες')
            chip.click()
            dialog = page.locator('#settings-dialog')
            expect(dialog.locator('#settings-navigator legend')).to_have_text('Navigator')
            expect(dialog.locator('#settings-navigator [data-nm-select]')).to_be_focused()
            expect(dialog.locator('#settings-navigator [data-nm-gpu=planned] input')).to_be_disabled()
            expect(dialog.locator('#settings-navigator .nm-device')).to_have_text('Εκτέλεση στον επεξεργαστή (CPU)')
            dialog.locator('#settings-close').click()
            # 7. A course's Forum tab: the semester's board by default, its parts, the person's thread.
            press_tab(page)
            page.locator('#courses [data-cm-course]', has_text='Γραμμική Άλγεβρα').first.click()
            panel = course_tab(page, 'forum')
            ft = panel.locator('[data-forum-tab]')
            expect(ft.locator('.forum-tab-kind')).to_have_text('προεπιλογή · 1ο Εξάμηνο')
            for attr, f in (('board', '6'), ('old', '42'), ('notes', '41')):
                count = len(opened)
                ft.locator('[data-forum-link=%s]' % attr).click()
                wait_opened(page, opened, count)
                require(parse_qs(urlsplit(opened[-1]).query).get('f') == [f] and opened[-1].startswith('https://shmmy.ntua.gr/forum/viewforum.php'), '%s -> f=%s: %r' % (attr, f, opened[-1:]))
            count = len(opened)
            ft.locator('[data-forum-link=search]').click()
            wait_opened(page, opened, count)
            q = parse_qs(urlsplit(opened[-1]).query)
            require(q.get('keywords') == ['Γραμμική Άλγεβρα'] and q.get('fid[]') == ['6'], 'a title search in the board: %r' % opened[-1:])
            ft.locator('input[type=text]').fill('Γραμμική Άλγεβρα (2025-2026) ιδιοτιμές')
            ft.locator('input[type=url]').last.fill('https://shmmy.ntua.gr/forum/viewtopic.php?t=12345')
            ft.locator('[data-forum-add]').click()
            expect(panel.locator('[data-forum-tab] .forum-tab-topic')).to_have_text(['Γραμμική Άλγεβρα (2025-2026) ιδιοτιμές'])
            require(server.settings.read()['value']['forum']['topics'], 'kept privately')
            count = len(opened)
            panel.locator('[data-forum-tab] [data-forum-topic="0"] .forum-tab-topic').click()
            wait_opened(page, opened, count)
            require(opened[-1] == 'https://shmmy.ntua.gr/forum/viewtopic.php?t=12345', 'the thread opens on the Forum: %r' % opened[-1:])
            # ... and shows among the course's related discussions
            exams = course_tab(page, 'exams')
            rel = exams.locator('[data-threads] .thr-row')
            expect(exams.locator('[data-threads] h3')).to_have_text('Σχετικές συζητήσεις')
            expect(exams.locator('[data-threads] .thr-row[data-thr-kind=topic] .thr-title')).to_have_text('Γραμμική Άλγεβρα (2025-2026) ιδιοτιμές')
            expect(exams.locator('[data-threads] .thr-row[data-thr-kind=board]')).to_have_count(1)
            out['related'] = rel.count()
            panel = course_tab(page, 'forum')
            panel.locator('[data-forum-tab] .forum-tab-del').click()
            expect(panel.locator('[data-forum-tab] .forum-tab-none')).to_have_text('Κανένα ακόμη.')
            out['forum'] = 'board f=6, past exams f=42, notes f=41, title search fid 6; a thread kept, opened, related, removed; opened only through the backend'
            # 8. The chat: a thread of answers; nothing above the composer.
            page.locator('#chat').click()
            chat = page.locator('.chat-root')
            expect(chat.locator('.chat-title-name')).to_have_text('γενικά')
            expect(chat.locator('.chat-replybar')).to_be_hidden()
            boxc = chat.locator('.chat-input')
            boxc.fill('Πώς λύνεται ο μετασχηματισμός Laplace στο θέμα 2;')
            boxc.press('Enter')
            expect(chat.locator('.chat-msg')).to_have_count(1)
            boxc.fill('Άσχετο μήνυμα')
            boxc.press('Enter')
            expect(chat.locator('.chat-msg')).to_have_count(2)  # each send done before the next, as a person types
            first = chat.locator('.chat-msg').first
            first.hover()
            first.locator('.chat-tools button[aria-label="Απάντηση"]').click()
            boxc.fill('Με κλάσματα και πόλους.')
            boxc.press('Enter')
            expect(chat.locator('.chat-msg')).to_have_count(3)
            pill = chat.locator('.chat-thread-pill')
            expect(pill).to_have_text('1 απάντηση')
            pill.click()
            expect(chat.locator('.chat-thread-bar')).to_contain_text('Νήμα του')
            expect(chat.locator('.chat-msg')).to_have_count(2)
            boxc.fill('Και με τον πίνακα των μετασχηματισμών.')
            boxc.press('Enter')
            expect(chat.locator('.chat-msg')).to_have_count(3)
            chat.locator('.chat-thread-back').click()
            expect(chat.locator('.chat-msg')).to_have_count(4)
            expect(chat.locator('.chat-thread-pill')).to_have_text('2 απαντήσεις')
            require(page.evaluate("threadsRelated({ text: 'μετασχηματισμού laplace' }).some(t => t.kind === 'reply')"), 'the thread of answers is a related discussion')
            gap = page.evaluate("""() => {const c = document.querySelector('.chat-compose'), b = c.querySelector('.chat-box');
                return [...c.children].filter(e => e !== b && e.getBoundingClientRect().height > 0 && e.getBoundingClientRect().bottom <= b.getBoundingClientRect().top + 1).length;}""")
            require(gap == 0, 'nothing above the composer')
            out['chat_thread'] = '1 answer -> thread view -> an answer in it -> 2 answers; related by its words'
            require(not errors and not foreign, 'no page error, nothing outside DesMou: %r %r' % (errors[:3], foreign[:3]))
        finally:
            context.close()
        # 9. Dark and a 390-px phone: the tab and the drawer.
        for scheme, width in (('dark', 1440), ('light', 390)):
            context, page, errors, foreign = open_page(browser, server, scheme, width)
            try:
                if width < 900:
                    expect(page.locator('#k-courses-tab')).to_be_hidden()  # the header's ☰ opens the list there
                    page.locator('#k-side').click()
                else:
                    press_tab(page)
                expect(page.locator('.layout')).to_have_class(OPEN)
                page.keyboard.press('Escape')
                expect(page.locator('.layout')).not_to_have_class(OPEN)
                require(not errors and not foreign, '%s %d: %r %r' % (scheme, width, errors[:3], foreign[:3]))
            finally:
                context.close()
        out['looks'] = 'dark 1440, light 390'


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    out = {}
    with tempfile.TemporaryDirectory(prefix='desmou-d426-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root, courses_panel=None)  # DesMou's own defaults: the list hidden
        browser = launch_engine(playwright)
        try:
            run(browser, root, out)
        finally:
            browser.close()
    print(json.dumps({'courses_forum_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'none', **out}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
