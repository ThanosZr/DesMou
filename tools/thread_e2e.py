"""Developer-only Chromium acceptance of the threads per exam session (D6, USER D325, design D340), headless, without
Cloudflare: the relay Worker's own code runs in Node with an in-memory store (relay/desmou-chat/dev/local.js), on 127.0.0.1.

Two DesMou copies with their own data roots in «Νέα» (the shell with the grid of exam sessions): in each cell that has a paper a
chip «💬 Thread» offers the thread of the session; a click opens the chat beside the course page (the page does not move, it stays
in view), on the thread (a header that names the course and the session, a way back to the page), where a message is written; the
chip counts it; a copy that has not opened the chat asks the read-only route and shows the count without making a chat identity or
loading the chat; through the internet the thread's message reaches the other copy as a message of an ordinary signed event (the
Worker is the unchanged one), unread until its thread is opened; the card of D5 on the chip names the thread and leads to it; the
map of connections (D7) has the thread as a node under its session and opens it; by keyboard: Enter on the chip opens the thread,
the header's «back» puts the focus on the chip again. No request outside DesMou, no page error.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import os
import shutil
import subprocess
import tempfile
from contextlib import ExitStack
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, require, running_server
from tools.chat_relay_e2e import RELAY, connect
from tools.e2e_wait import wait_js


def prepare(browser, server, foreign, errors, requests=None):
    """A window of one copy, in «Νέα», in English (the dialogs of the chat say what they do in the person's language)."""
    from playwright.sync_api import expect
    context = browser.new_context(viewport={'width': 1500, 'height': 900}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(15000)
    origin = urlsplit(server.origin)
    page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
    if requests is not None:
        page.on('request', lambda r: requests.append(urlsplit(r.url).path))
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(server.origin + '/#' + server.secret + ':en')
    expect(page.locator('#state')).to_have_text('Local cache loaded')
    wait_js(page, '() => settingsLoaded === true')
    page.evaluate("settingsWorkspaceSave({shell: 'new'})")
    wait_js(page, "() => document.documentElement.dataset.shell === 'new' && !!document.getElementById('k-me')")
    return context, page


def open_course(page, cid):
    page.evaluate("(id) => workspaceOpen('course', id)", cid)
    root = page.locator('.k-course[data-course="%s"]:visible' % cid).first
    root.wait_for()
    return root


def beside(page, cid):
    """The course page and the chat are both in view and do not overlap (the chat did not replace the page)."""
    return page.evaluate("""(id) => {
        const page = [...document.querySelectorAll('.k-course[data-course="' + id + '"]')].find(e => e.getClientRects().length);
        const chat = [...document.querySelectorAll('.chat-root')].find(e => e.getClientRects().length);
        if (!page || !chat) return {both: false};
        const a = page.getBoundingClientRect(), b = chat.getBoundingClientRect();
        return {both: true, apart: a.right <= b.left + 1 || b.right <= a.left + 1, page: [a.left, a.right], chat: [b.left, b.right]};
    }""", cid)


def run(browser, roots, out):
    from playwright.sync_api import expect
    foreign, errors, requests_a = [], [], []
    with ExitStack() as stack:
        servers = [stack.enter_context(running_server(root)) for root in roots]
        for server in servers:
            server.chat.relay_options = {'interval': 0.5}
            stack.callback(server.chat.shutdown)
        ctx_a, page_a = prepare(browser, servers[0], foreign, errors, requests_a)
        ctx_b, page_b = prepare(browser, servers[1], foreign, errors)
        stack.callback(ctx_a.close)
        stack.callback(ctx_b.close)
        # A numbered course of the catalogue with an exam session of a year: the seeded papers belong to courses the catalogue has not
        # resolved (no number, so no channel and no thread), so the cell gets a solution of the person's own, and the chip comes with it.
        cid = page_a.evaluate("""data.courses.find(c => chatCourseChannel(c.id) && data.exams.some(e => e.course_id === c.id
            && chatThreadChannel(c.id, e.year, e.period))).id""")
        exam = page_a.evaluate("(id) => { const e = docsExamOptions(id)[0]; return e.year + '\\n' + e.period; }", cid)
        page_a.evaluate("async ([id, exam]) => (await docsCreate('markdown', 'solution', {title: '', course: id, exam, problem: ''})).id", [cid, exam])
        # --- A: the chip in a cell that has a solution; no thread yet; the read-only route made no chat identity.
        root_a = open_course(page_a, cid)
        unresolved = page_a.evaluate("data.courses.find(c => c.id.startsWith('unresolved:') && data.artifacts.some(a => a.course_id === c.id)).id")
        other = open_course(page_a, unresolved)
        expect(other.locator('.k-cell').first).to_be_visible()
        require(other.locator('.k-thread').count() == 0, 'a course the catalogue has not resolved has no number, so no thread')
        root_a = open_course(page_a, cid)
        chip = root_a.locator('.k-cell .k-thread').first
        expect(chip).to_be_visible()
        expect(chip).to_have_text('💬 Thread')
        thread = chip.get_attribute('data-thread')
        require(thread.startswith('exam:%s:' % cid.rsplit(':', 1)[-1]), 'the chip names the thread of its session: %r' % thread)
        require(page_a.evaluate('chat.state') is None, 'a course page does not load the chat')
        require(not any(p == '/api/chat/state' for p in requests_a), 'no request for the chat state: %r' % requests_a)
        require('/api/chat/threads' in requests_a, 'the threads were asked from the read-only route')
        require(not (roots_private(roots[0]) / 'chat.json').exists(), 'looking at a course page made no chat identity')
        # --- A message in that thread written by this copy (as if from an earlier session): the chip counts it from the read-only route
        # the next time it is asked, with the chat still not loaded and no request for its state.
        thread_text = 'Θέμα 2: πώς λύνεται;'
        servers[0].chat.op({'kind': 'msg.post', 'body': {'ch': thread, 'text': thread_text, 'reply': None}})
        page_a.evaluate('() => chatThreadsLoad(true)')
        chip = root_a.locator('.k-thread[data-thread="%s"]' % thread).first
        expect(chip).to_have_text('💬 Thread · 1')
        require(page_a.evaluate('chat.state') is None and not any(p == '/api/chat/state' for p in requests_a), 'counted without loading the chat: %r' % requests_a)
        # --- The card of the chip: the thread's (hover), and a click to it: the chat opens beside the page, on the thread.
        chip.hover()
        wait_js(page_a, "() => { const c = document.getElementById('k-card'); return !!c && !c.hidden && c.dataset.kind === 'thread'; }")
        card = page_a.evaluate("""() => { const c = document.getElementById('k-card');
            return {title: c.querySelector('b').textContent, line: c.querySelector('.k-card-line').textContent, facts: [...c.querySelectorAll('.k-card-facts span')].map(s => s.textContent),
                    links: [...c.querySelectorAll('.k-card-go')].map(b => b.textContent)}; }""")
        require(card['title'].startswith('💬 ') and card['line'].endswith('Thread of an exam session') and card['facts'][0] == '✉ messages: 1'
                and card['links'][0] == '💬 Open the thread', 'the thread card: %r' % card)
        page_a.locator('#k-card .k-card-go').first.click()
        wait_js(page_a, '(t) => chat.current === t', thread)
        chat_a = page_a.locator('.chat-root:visible').first
        expect(chat_a).to_be_visible()
        place = beside(page_a, cid)
        require(place['both'] and place['apart'], 'the chat opened beside the course page, not over it: %r' % place)
        expect(chat_a.locator('.chat-title-name')).to_contain_text(' · ')
        expect(chat_a.locator('.chat-hash.big')).to_have_text('💬')
        expect(chat_a.locator('.chat-ch[aria-current=true]')).to_have_count(1)  # the course's own row shows where the person is
        expect(chat_a.locator('.chat-msg .chat-body')).to_have_text(thread_text)
        out['opened_beside'] = {'chat': place['chat'], 'page': place['page']}
        out['card'] = card['links']
        # --- A writes in the thread; the chip counts it at once.
        box = chat_a.locator('.chat-input')
        box.fill('Και μια ιδέα: μετασχηματισμός Laplace.')
        box.press('Enter')
        expect(chat_a.locator('.chat-msg')).to_have_count(2)
        expect(root_a.locator('.k-thread[data-thread="%s"]' % thread).first).to_have_text('💬 Thread · 2')
        # --- «Back»: the course page at its exams, the focus on the chip it came from. And by keyboard: Enter on the chip opens the thread.
        chat_a.locator('[data-chat-thread-back]').click()
        wait_js(page_a, '(t) => document.activeElement && document.activeElement.dataset.thread === t', thread)
        page_a.evaluate("() => chatSelect('ch:general')")
        # chatSelect puts the focus into the composer in an animation frame of its own: wait for it, or it takes the chip's focus on a slow runner
        wait_js(page_a, "() => chat.current === 'ch:general' && !!document.activeElement && document.activeElement.classList.contains('chat-input')")
        root_a.locator('.k-thread[data-thread="%s"]' % thread).first.focus()
        page_a.keyboard.press('Enter')
        wait_js(page_a, '(t) => chat.current === t', thread)
        # --- Through the internet: B has the course page open (its cell has nothing in it); the chat opens in the area beside it and
        # connects; the cell gets its chip, unread; B opens the thread and writes.
        chat_a = page_a.locator('.chat-root:visible').first
        connect(page_a, chat_a)
        root_b = open_course(page_b, cid)
        cell_b = root_b.locator('td.k-none', has_text='—').first
        expect(cell_b).to_be_visible()
        require(root_b.locator('.k-thread').count() == 0, 'B: nothing in the cell, no chip yet')
        page_b.evaluate("() => { workspaceOpen('chat'); const t = dockTabs().find((v) => v.kind === 'chat'); if (dockGroupOf(t.id).id === 'left') dockMove(t.id, 'right'); }")
        chat_b = page_b.locator('.chat-root:visible').first
        connect(page_b, chat_b)
        chip_b = root_b.locator('.k-thread[data-thread="%s"]' % thread).first
        expect(chip_b).to_have_text('💬 Thread · 2 ●', timeout=20000)
        require(root_b.locator('td.k-none .k-thread').count() == 0 and chip_b.locator('xpath=ancestor::div[@data-card="exam"]').count() == 1,
                'B: the empty cell became a cell with its exam card and its chip')
        chip_b.click()
        wait_js(page_b, '(t) => chat.current === t', thread)
        chat_b = page_b.locator('.chat-root:visible').first
        expect(chat_b.locator('.chat-msg')).to_have_count(2, timeout=20000)
        expect(root_b.locator('.k-thread[data-thread="%s"]' % thread).first).to_have_text('💬 Thread · 2')  # read now
        box = chat_b.locator('.chat-input')
        box.fill('Με μετασχηματισμό Laplace.')
        box.press('Enter')
        expect(chat_a.locator('.chat-msg')).to_have_count(3, timeout=20000)
        expect(page_a.locator('.k-course[data-course="%s"] .k-thread[data-thread="%s"]' % (cid, thread)).first).to_have_text('💬 Thread · 3')
        require(page_a.evaluate("(t) => chat.state.channels.every(c => c.id !== t)", thread), 'a thread is not in the list of channels')
        out['relay'] = 'a thread message crossed the unchanged Worker, both ways'
        # --- The map of connections: the thread is a node under its session and opens it.
        page_a.evaluate("(id) => connectionsOpen(id)", cid)
        view = page_a.locator('.conn-view:visible').first
        expect(view).to_be_visible()
        view.locator('.conn-bar button', has_text='Open every branch').click()
        node = view.locator('.conn-node.conn-thread').first
        expect(node).to_be_visible()
        expect(node).to_contain_text('3 messages')
        page_a.evaluate("() => chatSelect('ch:general')")
        wait_js(page_a, "() => chat.current === 'ch:general' && !!document.activeElement && document.activeElement.classList.contains('chat-input')")
        node.dblclick()
        wait_js(page_a, '(t) => chat.current === t', thread)
        out['map'] = 'the thread is a node and opens'
        # --- The language: the chips and their labels follow.
        page_a.evaluate("() => { lang = 'el'; translate(); }")
        open_course(page_a, cid)  # the map was in its place; the course page again
        wait_js(page_a, '(t) => { const e = [...document.querySelectorAll(".k-thread[data-thread]")].find(x => x.dataset.thread === t && x.getClientRects().length); return !!e && e.textContent === "💬 Νήμα · 3"; }', thread)
        require(not foreign, 'no request outside DesMou: %r' % foreign[:3])
        require(not errors, 'no page error: %r' % errors[:3])
        out.update(events_a=servers[0].chat.state()['events'], events_b=servers[1].chat.state()['events'])


def roots_private(root):
    from pathlib import Path
    return Path(root) / 'private'


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    node = shutil.which('node')
    require(node, 'Node.js runs the Worker code')
    relay = subprocess.Popen([node, str(RELAY / 'dev' / 'local.js')], stdout=subprocess.PIPE, text=True, cwd=str(RELAY))
    out = {}
    try:
        url = 'http://127.0.0.1:%d' % int(relay.stdout.readline().strip())
        os.environ['DESMOU_CHAT_RELAY'] = url
        with tempfile.TemporaryDirectory(prefix='desmou-thread-a-') as a, tempfile.TemporaryDirectory(prefix='desmou-thread-b-') as b, \
                sync_playwright() as playwright, offline_public_sources():
            seed(a)
            seed(b)
            browser = launch_engine(playwright)
            try:
                run(browser, (a, b), out)
            finally:
                browser.close()
    finally:
        relay.kill()
        relay.wait()
        relay.stdout.close()
    print(json.dumps({'thread_e2e': 'passed', 'relay': 'Worker code in Node, in-memory store, 127.0.0.1', **out}, ensure_ascii=False))


if __name__ == '__main__':
    main()
