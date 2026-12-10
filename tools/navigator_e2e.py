"""Developer-only Chromium acceptance of the local Navigator (R53) and the Forum links (R54),
fully offline, on the synthetic seeded snapshot (headless; no OS window identity claimed).

Checks that a request typed in Ctrl+K reaches the Navigator view, that every change is only
proposed until "Do it" (click or Enter on the focused proposal), favourites by name and for
"this course", favourites-only list, exams with a year, a guide with the "Show me" spotlight,
the private-notes search, ambiguity, the fallback, the language switch, and the Forum: links
open only through the backend opener (recorded here, never a real browser), only on the
configured host, from the Navigator, the Forum view and the course page.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import tempfile
import time
from urllib.parse import urlsplit

from tools.browser_e2e import course_tab, foreign_request, require, running_server, list_view, tool
from tools.e2e_wait import wait_js  # D130: no eval in the page (strict CSP)

FORUM = 'https://shmmy.ntua.gr/forum'  # the default Forum address (links only; nothing is fetched here)


def ask(page, text):
    box = page.locator('#navigator-input')
    box.fill(text)
    box.press('Enter')
    answer = page.locator('.navigator-a[data-intent]').last
    answer.wait_for()
    return answer


def run(browser, server, root):
    from playwright.sync_api import expect
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(15000)
    errors, foreign = [], []
    origin = urlsplit(server.origin)
    page.on('request', lambda r: foreign.append(r.url[:40]) if foreign_request(r.url, origin) else None)
    page.on('pageerror', lambda e: errors.append(str(e)))
    opened = []
    server.opener = opened.append
    out = {}
    try:
        page.goto(server.origin + '/#' + server.secret + ':en')
        expect(page.locator('#state')).to_have_text('Local cache loaded')
        list_view(page)
        wait_js(page, '() => settingsLoaded === true')
        ids = page.evaluate('''() => Object.fromEntries(['Γραμμική Άλγεβρα', 'Σήματα και Συστήματα', 'Demo'].map(t => [t, data.courses.find(c => c.title === t).id]))''')
        favorites = lambda: page.evaluate('() => settingsValue.course_list.favorites')
        # Ctrl+K: the same words go to the Navigator; nothing changes before "Do it".
        page.keyboard.press('Control+k')
        page.locator('#discovery-query').fill('βάλε τη γραμμική άλγεβρα στα αγαπημένα')
        page.locator('#discovery-ask').click()
        expect(page.locator('#discovery-dialog')).to_be_hidden()
        answer = page.locator('.navigator-a[data-intent]').last
        expect(answer).to_have_attribute('data-intent', 'favorite_add')
        require(favorites() == [], 'a proposal must not change anything')
        primary = answer.locator('button.navigator-primary')
        expect(primary).to_be_focused()
        expect(primary).to_have_text('Do it: Add “Γραμμική Άλγεβρα” to favourites')
        page.keyboard.press('Enter')  # Enter on the focused proposal is the user's own action
        expect(answer.locator('.navigator-status')).to_have_text('Done.')
        require(favorites() == [ids['Γραμμική Άλγεβρα']], 'favourite saved')
        # "This course": the course the user is looking at.
        page.locator('#courses button[data-cm-course]', has_text='Σήματα και Συστήματα').first.click()
        page.locator('#navigator').click()
        answer = ask(page, 'θέλω αυτό το μάθημα στα αγαπημένα μου')
        expect(answer).to_have_attribute('data-intent', 'favorite_add')
        answer.locator('button.navigator-primary').click()
        expect(answer.locator('.navigator-status')).to_have_text('Done.')
        require(favorites() == [ids['Γραμμική Άλγεβρα'], ids['Σήματα και Συστήματα']], 'this-course favourite: %r' % favorites())
        # Favourites only in the course list.
        answer = ask(page, 'show my favourites')
        expect(answer.locator('.navigator-item')).to_have_count(2)
        answer.locator('button.navigator-primary').click()
        expect(answer.locator('.navigator-status')).to_have_text('Done.')
        expect(page.locator('#courses button[data-cm-course]')).to_have_count(2)
        # Ambiguity: several courses with the same name -> ask which.
        answer = ask(page, 'add english language to favourites')
        expect(answer.locator('p').first).to_have_text('Which one do you mean?')
        require(answer.locator('.navigator-item').count() >= 2, 'candidates listed')
        # Exams with a year, opened with the year filter.
        answer = ask(page, 'past exams of demo 2027')
        expect(answer).to_have_attribute('data-intent', 'exams')
        answer.get_by_role('button', name='Open with year 2027').click()
        wait_js(page, 'id => dockTabs().some(t => t.kind === "course" && t.course === id && t.year === "2027")', arg=ids['Demo'])
        # A guide and the "Show me" spotlight (keyboard: Esc closes it).
        page.locator('#navigator').click()
        answer = ask(page, 'how do I upload a solution?')
        expect(answer).to_have_attribute('data-intent', 'howto')
        expect(answer.locator('ol li')).to_have_count(4)
        answer.get_by_role('button', name='Show me').click()
        spot = page.locator('#navigator-spot')
        expect(spot).to_be_visible()
        spot.get_by_role('button', name='Next').click()
        require(page.evaluate('() => !document.querySelector("#navigator-spot .navigator-ring").hidden'), 'step 2 rings the Planner button')
        page.keyboard.press('Escape')
        expect(spot).to_have_count(0)
        # Private notes: searched through the local API only.
        page.evaluate('''() => api('/api/planner', {kind: 'note', action: 'save', id: crypto.randomUUID(), expected: null,
                                                     value: {course_id: null, text: 'Fourier σειρές: άσκηση 3, μισή λύση'}})''')
        answer = ask(page, 'search my notes for fourier')
        expect(answer).to_have_attribute('data-intent', 'mine')
        expect(answer.locator('.navigator-item')).to_have_count(1)
        answer.get_by_role('button', name='Open in planner').click()
        expect(page.locator('.planner-root textarea')).to_have_value('Fourier σειρές: άσκηση 3, μισή λύση')
        # Fallback: no invented answer.
        page.locator('#navigator').click()
        answer = ask(page, 'zzzz qqqq')
        expect(answer).to_have_attribute('data-intent', 'fallback')
        # USER D173 (D174): a course title made of command words is the course ("Θέματα" is not
        # past exams, "Υλικών" not files); a view named by its words is only a second choice.
        answer = ask(page, 'Θεμελιώδη Θέματα Επιστήμης Υπολογιστών')
        expect(answer).to_have_attribute('data-intent', 'course')
        expect(answer.locator('.navigator-item > span').first).to_have_text('Θεμελιώδη Θέματα Επιστήμης Υπολογιστών')
        answer = ask(page, 'domi kai ilektrikes idiotites ylikon')
        expect(answer).to_have_attribute('data-intent', 'course')
        expect(answer.locator('.navigator-item > span').first).to_have_text('Δομή και Ηλεκτρικές Ιδιότητες Υλικών')
        answer = ask(page, 'Οργάνωση και Διοίκηση')
        expect(answer).to_have_attribute('data-intent', 'course')
        expect(answer.locator('.navigator-item > span').first).to_have_text('Οργάνωση και Διοίκηση')
        answer.locator('.navigator-chips button', has_text='Open Organize').click()
        answer = page.locator('.navigator-a[data-intent]').last
        expect(answer).to_have_attribute('data-intent', 'open_view')
        out['titles'] = 'passed'
        # USER D180: the ΣΗΜΜΥ Discord, from the Navigator and from the sidebar (no Chromium known
        # here, so the system-browser opener records it; the window itself is tests/test_inbox.py).
        from desmou.api.forum_window import DiscordWindow
        answer = ask(page, 'open the ΣΗΜΜΥ discord')
        expect(answer).to_have_attribute('data-intent', 'discord')
        before = len(opened)
        answer.locator('button.navigator-primary').click()
        deadline = time.monotonic() + 5
        while len(opened) == before:
            require(time.monotonic() < deadline, 'discord not opened')
            time.sleep(0.05)
        require(opened[-1] == DiscordWindow.URL, 'discord address: %r' % opened[-1])
        page.locator('#discord').click()
        deadline = time.monotonic() + 5
        while len(opened) == before + 1:
            require(time.monotonic() < deadline, 'sidebar discord button')
            time.sleep(0.05)
        require(opened[-1] == DiscordWindow.URL, 'sidebar discord address')
        out['discord'] = 'passed'
        opened.clear()  # the Forum checks below count the Forum's own links
        # Forum: the default ΣΗΜΜΥ address; D426: a course without a link of its own gets its board on the Forum (its semester's).
        answer = ask(page, 'forum discussions for signals')
        expect(answer).to_contain_text('Forum discussions of')
        answer.locator('.navigator-item button').first.click()
        deadline = time.monotonic() + 5
        while not opened:
            require(time.monotonic() < deadline, 'forum board not opened')
            page.wait_for_timeout(50)
        require(len(opened) == 1 and opened[0].startswith(FORUM + '/viewforum.php?f='), 'the course\'s board: %r' % opened)
        # A search address (test value on the same host) and course links, only on that host.
        tool(page, '#settings-open').click()
        expect(page.locator('#settings-forum-url')).to_have_value(FORUM + '/')
        page.locator('#settings-forum-search').fill(FORUM + '/search-test?q={q}')
        page.locator('#settings-save').click()
        expect(page.locator('#settings-status')).to_have_text('Saved locally')
        page.locator('#settings-close').click()
        answer = ask(page, 'forum discussions for signals')
        answer.locator('.navigator-item button').first.click()
        deadline = time.monotonic() + 5
        while len(opened) < 2:
            require(time.monotonic() < deadline, 'forum link not opened')
            page.wait_for_timeout(50)
        require(opened[-1] == opened[0], 'the board, known, is still preferred to a search: %r' % opened[-1])
        page.locator('#forum').click()
        row = page.locator('.forum-course', has_text='Γραμμική Άλγεβρα')
        row.locator('input').fill('https://other.example.org/t/1')
        row.get_by_role('button', name='Save link').click()
        expect(page.locator('.forum-root .planner-status')).to_contain_text('must be an https address on shmmy.ntua.gr')
        row.locator('input').fill(FORUM + '/viewtopic.php?t=42')
        row.get_by_role('button', name='Save link').click()
        wait_js(page, 'id => settingsValue.forum.courses[id] === "https://shmmy.ntua.gr/forum/viewtopic.php?t=42"', arg=ids['Γραμμική Άλγεβρα'])
        page.locator('.forum-course', has_text='Γραμμική Άλγεβρα').get_by_role('button', name='Discussions').click()
        wait_js(page, '() => document.querySelector(".forum-root .planner-status")?.textContent === "Opened in your browser."')
        require(opened[-1] == FORUM + '/viewtopic.php?t=42', 'course link opened: %r' % opened[-1])
        status = page.evaluate('''u => fetch('/api/open-external', {method: 'POST', headers: {'X-DesMou-Session': session, 'Content-Type': 'application/json'},
                                                                    body: JSON.stringify({url: u})}).then(r => r.status)''', 'https://other.example.org/x')
        require(status == 400, 'a link on another host is refused (%s)' % status)
        page.locator('#courses button[data-cm-course]', has_text='Γραμμική Άλγεβρα').first.click()
        course_tab(page, 'forum')  # D346: the course page's forum button is on its Forum tab; D426: «Συζητήσεις», the person's link
        page.locator('.k-course [data-forum-link=own] >> visible=true').first.click()
        deadline = time.monotonic() + 5
        while len(opened) < 4:
            require(time.monotonic() < deadline, 'course page forum button')
            page.wait_for_timeout(50)
        require(opened[-1] == FORUM + '/viewtopic.php?t=42', 'course page opens its discussion link')
        # Language switch through the Navigator.
        page.locator('#navigator').click()
        answer = ask(page, 'switch the language to Greek')
        answer.locator('button.navigator-primary').click()
        expect(page.locator('html')).to_have_attribute('lang', 'el')
        expect(page.locator('#navigator-send')).to_have_text('Ρώτα')
        require(not errors, 'browser errors %r' % errors[:3])
        require(not foreign, 'non-local requests %r' % foreign[:3])
        out.update(forum_links_opened=len(opened), favourites=len(favorites()))
        return out
    finally:
        context.close()


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    with tempfile.TemporaryDirectory(prefix='desmou-navigator-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        browser = launch_engine(playwright)
        try:
            with running_server(root) as server:
                result = run(browser, server, root)
        finally:
            browser.close()
    print(json.dumps({'navigator_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'controlled offline', **result}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
