"""Developer-only Chromium acceptance of the DesMou chat (USER D186), fully offline, on the synthetic
seeded snapshot (headless; no OS window identity claimed). The local-network connection stays off
here (tools/chat_lan_e2e.py tests it, D202), and this checks that the page makes no request
outside DesMou's own origin.

Checks: the chat opens with its general category and rooms and nothing to set up; the local note;
categories and channels created from the server menu and a category's "+" (the typed name becomes
a Discord-style name), renamed, described, moved with Alt+↑/↓ and by drag and drop, deleted; the
general rooms and the general category have no tools (D211), and somebody else's channel (written
into the log as a transport would) has none either, names its creator, and goes away with Block;
messages with Markdown, grouping, a reply, a reaction, an edit with
↑ and a deletion; the pseudonym and its colour; courses followed from "Browse channels" and from a
course page, under their semester; collapsed categories, channels and messages after a reload and
after a restart of the server on the same folder; the Navigator; the ΣΗΜΜΥ Discord beside the chat
(its invite opened through the backend opener, recorded here); the narrow layout; Greek.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import tempfile
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, list_view, require, running_server, course_tab
from tools.e2e_wait import wait_js  # D130: no eval in the page (strict CSP)

INVITE = 'https://discord.com/invite/semmu-947623366276284497'


def run(browser, root, out):
    from playwright.sync_api import expect
    with running_server(root) as server:
        context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
        page = context.new_page()
        page.set_default_timeout(15000)
        errors, foreign = [], []
        origin = urlsplit(server.origin)
        page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
        page.on('pageerror', lambda e: errors.append(str(e)))
        opened = []
        server.opener = opened.append
        try:
            page.goto(server.origin + '/#' + server.secret + ':en')
            expect(page.locator('#state')).to_have_text('Local cache loaded')
            list_view(page)
            wait_js(page, '() => settingsLoaded === true')
            page.locator('#chat').click()
            chat = page.locator('.chat-root')
            expect(chat.locator('.chat-ch-name')).to_have_text(['Saved', 'general', 'questions', 'off-topic'])  # D347: «Saved» (the person's own saved messages) heads the list
            expect(chat.locator('.chat-ch[aria-current=page] .chat-ch-name')).to_have_text('general')
            expect(chat.locator('.chat-title-name')).to_have_text('general')
            expect(chat.locator('.chat-welcome h3')).to_have_text('Welcome to #general!')
            # D426 (USER 10/12/2026 14:28): with no reply or edit going, nothing is drawn above the composer's box: the empty
            # reply bar is not displayed (its display rule once beat the hidden attribute and drew a dark strip there).
            expect(chat.locator('.chat-replybar')).to_be_hidden()
            gap = page.evaluate("""() => {const c = document.querySelector('.chat-compose'), b = c.querySelector('.chat-box');
                return [...c.children].filter(e => e !== b && e.getBoundingClientRect().height > 0 && e.getBoundingClientRect().bottom <= b.getBoundingClientRect().top + 1).length;}""")
            require(gap == 0, 'nothing drawn above the empty composer, found %d' % gap)
            expect(chat.locator('.chat-me-name')).not_to_be_empty()
            expect(chat.locator('.chat-banner')).to_contain_text('stay on this computer')
            chat.locator('.chat-banner-btn.quiet').click()
            expect(chat.locator('.chat-banner')).to_have_count(0)
            # A category from the server menu, a channel from its "+".
            chat.locator('[data-chat-menu]').click()
            chat.locator('[data-chat-action="create-category"]').click()
            dialog = page.locator('dialog.chat-dialog[open]')
            dialog.locator('[data-chat-field="category-name"]').fill('Labs')
            dialog.locator('.chat-primary').click()
            expect(dialog).to_have_count(0)
            labs = chat.locator('.chat-cat').nth(1)
            expect(labs.locator('.chat-cat-name')).to_have_text('Labs')
            labs.locator('[data-chat-add]').click()
            dialog = page.locator('dialog.chat-dialog[open]')
            dialog.locator('[data-chat-field="name"]').fill('Digital Circuits 2025!')
            expect(dialog.locator('.chat-field-note').first).to_have_text('Channel names are lower case, with dashes: #digital-circuits-2025')
            dialog.locator('[data-chat-field="topic"]').fill('Lab questions, teams and deadlines')
            dialog.locator('.chat-primary').click()
            expect(chat.locator('.chat-title-name')).to_have_text('digital-circuits-2025')
            expect(chat.locator('.chat-topic')).to_have_text('Lab questions, teams and deadlines')
            expect(labs.locator('.chat-ch-name')).to_have_text(['digital-circuits-2025'])
            # Messages: Enter sends, Shift+Enter is a new line, Markdown, one group for one author.
            box = chat.locator('.chat-input')
            expect(box).to_be_focused()
            expect(box).to_have_attribute('placeholder', 'Message #digital-circuits-2025')
            box.fill('Does anyone have the notes on **flip-flops**?')
            box.press('Enter')
            expect(chat.locator('.chat-msg')).to_have_count(1)
            expect(chat.locator('.chat-msg .chat-body strong')).to_have_text('flip-flops')
            expect(box).to_have_value('')
            # C5/C6 — the question is visible only in this dialog. No post, edit or relay event.
            writes = []
            def record_write(request):
                if request.url.endswith('/api/chat/op'):
                    writes.append(request.url)
            page.on('request', record_write)
            box.fill('@Navigator search chat for flip-flops')
            expect(chat.locator('.chat-hint')).to_contain_text('privately')
            box.press('Enter')
            local = page.locator('dialog.chat-navigator[open]')
            expect(local).to_contain_text('Only you')
            match = local.locator('[data-intent="chat_messages"] .navigator-item')
            expect(match.locator('mark')).to_have_text('flip-flops')
            match.locator('button').click()
            expect(local).to_have_count(0)
            expect(chat.locator('.chat-msg.flash')).to_have_count(1)
            box.fill('@navigator ψάξε στο chat flip-flops')
            chat.locator('.chat-send').click()
            expect(match).to_have_count(1)
            followup = local.locator('#chat-nav-input')
            followup.fill('open the chat')
            followup.press('Enter')
            expect(local.locator('[data-intent="open_view"]')).to_have_count(1)
            page.keyboard.press('Escape')
            expect(local).to_have_count(0)
            expect(chat.locator('.chat-msg')).to_have_count(1)
            require(not writes, 'a private question must never post or edit a message')
            page.remove_listener('request', record_write)
            box.type('line one')
            box.press('Shift+Enter')
            box.type('line two')
            box.press('Enter')
            expect(chat.locator('.chat-msg')).to_have_count(2)
            expect(chat.locator('.chat-msg.head')).to_have_count(1)
            require('line one\nline two' in chat.locator('.chat-msg').nth(1).locator('.chat-body').inner_text(), 'Shift+Enter keeps a new line')
            # Reply, reaction, edit with ↑, delete with a confirmation.
            first = chat.locator('.chat-msg').first
            first.hover()
            first.locator('.chat-tools button[aria-label="Reply"]').click()
            expect(chat.locator('.chat-replybar')).to_contain_text('Replying to')
            box.fill('I have them, uploading to the Forum.')
            box.press('Enter')
            expect(chat.locator('.chat-msg')).to_have_count(3)
            expect(chat.locator('.chat-msg').nth(2).locator('.chat-reply-text')).to_have_text('Does anyone have the notes on flip-flops?')
            first.hover()
            first.locator('.chat-tools button[aria-label="Add a reaction"]').click()
            chat.locator('.chat-pick').first.click()
            expect(first.locator('.chat-react[aria-pressed=true] .chat-react-n')).to_have_text('1')
            box.focus()
            box.press('ArrowUp')
            expect(chat.locator('.chat-replybar')).to_have_text('Editing your message✕')
            expect(box).to_have_value('I have them, uploading to the Forum.')
            box.fill('I have them, uploading to the Forum tonight.')
            box.press('Enter')
            last = chat.locator('.chat-msg').nth(2)
            expect(last.locator('.chat-edited')).to_have_text('(edited)')
            expect(last.locator('.chat-body')).to_contain_text('tonight')
            second = chat.locator('.chat-msg').nth(1)
            second.hover()
            second.locator('.chat-tools button[aria-label="Delete"]').click()
            expect(second.locator('.chat-confirm')).to_contain_text('Delete this message?')
            second.locator('.chat-confirm .chat-danger').click()
            expect(chat.locator('.chat-msg')).to_have_count(2)
            # Move with the keyboard (one's own channel): Alt+↑ takes it to the end of the category above.
            chat.locator('[data-ch] .chat-ch', has_text='digital-circuits-2025').focus()
            page.keyboard.press('Alt+ArrowUp')
            expect(chat.locator('.chat-cat').first.locator('.chat-ch-name')).to_have_text(['general', 'questions', 'off-topic', 'digital-circuits-2025'])
            expect(chat.locator('.chat-ch', has_text='digital-circuits-2025')).to_be_focused()
            page.keyboard.press('Alt+ArrowUp')
            expect(chat.locator('.chat-cat').first.locator('.chat-ch-name')).to_have_text(['general', 'questions', 'digital-circuits-2025', 'off-topic'])
            # Drag and drop (the browser's own drag events): one's own channel back onto Labs.
            chat.locator('.chat-ch-row', has_text='digital-circuits-2025').drag_to(labs.locator('.chat-cat-head'))
            expect(labs.locator('.chat-ch-name')).to_have_text(['digital-circuits-2025'])
            chat.locator('.chat-ch', has_text='digital-circuits-2025').focus()
            page.keyboard.press('Alt+ArrowUp')
            expect(chat.locator('.chat-cat').first.locator('.chat-ch-name')).to_have_text(['general', 'questions', 'off-topic', 'digital-circuits-2025'])
            # D211: the general rooms and the general category belong to nobody: no gear, no drag, a plain topic.
            for ch in ('ch:general', 'ch:questions', 'ch:offtopic'):
                expect(chat.locator('[data-ch="%s"] .chat-gear' % ch)).to_have_count(0)
                expect(chat.locator('[data-ch="%s"]' % ch)).not_to_have_attribute('draggable', 'true')
            expect(chat.locator('.chat-cat').first.locator('[data-chat-cat-edit]')).to_have_count(0)
            expect(labs.locator('[data-chat-cat-edit]')).to_have_count(1)
            chat.locator('[data-ch="ch:general"] .chat-ch').click()
            expect(chat.locator('p.chat-topic.static')).to_have_text('Everything: introductions, ideas, whatever is on your mind.')
            # Rename and delete one's own channel from its settings.
            labs.locator('[data-chat-add]').click()
            dialog = page.locator('dialog.chat-dialog[open]')
            dialog.locator('[data-chat-field="name"]').fill('Scratch')
            dialog.locator('.chat-primary').click()
            expect(labs.locator('.chat-ch-name')).to_have_text(['scratch'])
            expect(chat.locator('button.chat-topic')).to_have_count(1)  # one's own channel: its topic opens the settings
            row = labs.locator('.chat-ch-row', has_text='scratch')
            row.hover()
            row.locator('.chat-gear').click()
            dialog = page.locator('dialog.chat-dialog[open]')
            dialog.locator('[data-chat-field="name"]').fill('Random Stuff')
            dialog.locator('.chat-primary').click()
            expect(labs.locator('.chat-ch-name')).to_have_text(['random-stuff'])
            row = labs.locator('.chat-ch-row', has_text='random-stuff')
            row.hover()
            row.locator('.chat-gear').click()
            dialog = page.locator('dialog.chat-dialog[open]')
            dialog.locator('[data-chat-delete]').click()
            dialog.locator('.chat-danger').click()
            expect(labs.locator('.chat-ch-name')).to_have_count(0)
            # The pseudonym and its colour.
            chat.locator('[data-chat-profile]').click()
            dialog = page.locator('dialog.chat-dialog[open]')
            dialog.locator('[data-chat-field="pseudonym"]').fill('Lab Rat')
            dialog.locator('.chat-swatch').nth(3).click()
            dialog.locator('.chat-primary').click()
            expect(chat.locator('.chat-me-name')).to_have_text('Lab Rat')
            chat.locator('[data-ch] .chat-ch', has_text='digital-circuits-2025').click()
            expect(chat.locator('.chat-msg.head .chat-author').first).to_have_text('Lab Rat')
            # D211: somebody else's channel (written into the log as a transport would bring it): no
            # tools here, its creator named on its topic; Block hides it.
            other = 'b' * 32
            with server.chat.lock:
                server.chat._append('profile.set', {'name': 'Nyquist', 'color': '#1f9d74'}, other)
                theirs, _ = server.chat._append('channel.create', {'cat': 'cat:general', 'name': 'their-room', 'topic': 'Theirs'}, other)
                server.chat._append('msg.post', {'ch': theirs, 'text': 'Hello from Nyquist', 'reply': None}, other)
            page.evaluate('() => chatLoad()')
            row = chat.locator('[data-ch="%s"]' % theirs)
            expect(row.locator('.chat-ch-name')).to_have_text('their-room')
            expect(row.locator('.chat-gear')).to_have_count(0)
            expect(row).not_to_have_attribute('draggable', 'true')
            row.locator('.chat-ch').click()
            expect(chat.locator('p.chat-topic.static')).to_have_attribute('title', 'Made by Nyquist; only they change this channel.')
            msg = chat.locator('.chat-msg').first
            expect(msg.locator('.chat-body')).to_have_text('Hello from Nyquist')
            msg.hover()
            msg.locator('.chat-tool-block').click()
            page.locator('[data-chat-block-yes]').click()
            expect(chat.locator('[data-ch="%s"]' % theirs)).to_have_count(0)
            expect(chat.locator('.chat-title-name')).to_have_text('general')
            # Courses: followed from "Browse channels", shown under their semester; a course page's button.
            ids = page.evaluate('''() => Object.fromEntries(['Γραμμική Άλγεβρα', 'Σήματα και Συστήματα'].map(t => [t, data.courses.find(c => c.title === t).id]))''')
            chat.locator('[data-chat-browse]').click()
            dialog = page.locator('dialog.chat-dialog[open]')
            dialog.locator('[data-chat-field="browse-search"]').fill('γραμμικη')
            follow = dialog.locator('[data-chat-follow="%s"]' % ids['Γραμμική Άλγεβρα'])
            follow.click()
            expect(follow).to_have_attribute('aria-pressed', 'true')
            page.keyboard.press('Escape')
            expect(chat.locator('.chat-ch-name', has_text='γραμμική-άλγεβρα')).to_have_count(1)
            expect(chat.locator('.chat-cat-name', has_text='Semester')).to_have_count(1)
            page.locator('#courses button[data-cm-course]', has_text='Σήματα και Συστήματα').first.click()
            course_tab(page, 'channel')  # D346: the course page's chat button is on its Channel tab
            page.locator('.k-course .course-chat >> visible=true').first.click()
            expect(chat.locator('.chat-title-name')).to_have_text('σήματα-και-συστήματα')
            expect(chat.locator('.chat-welcome')).to_contain_text('Σήματα και Συστήματα')
            box.fill('Question on the Fourier transform of $e^{-t}u(t)$')
            box.press('Enter')
            expect(chat.locator('.chat-msg')).to_have_count(1)
            # Collapse a category; it stays collapsed after a reload.
            chat.locator('.chat-cat').nth(1).locator('.chat-cat-toggle').click()
            expect(chat.locator('.chat-cat').nth(1)).to_have_attribute('data-collapsed', '1')
            wait_js(page, '() => chat.state.prefs.collapsed.length === 1')
            # The ΣΗΜΜΥ Discord beside the chat: its invite through the backend (no Chromium known here).
            chat.locator('[data-chat-discord]').click()
            expect(chat.locator('.chat-notice')).to_have_text('Discord opened in your browser.')
            require(opened == [INVITE], 'Discord invite opened through the backend: %r' % opened)
            # The narrow layout: the channel list slides over the messages. D353: the courses are a drawer below 900 px, so the page
            # keeps the width beside the rail and the chat is narrow (under 700 px of its own) from about 760 px of window.
            page.set_viewport_size({'width': 700, 'height': 760})
            expect(chat.locator('.chat-side-toggle')).to_be_visible()
            expect(chat.locator('.chat-side')).to_be_hidden()
            chat.locator('.chat-side-toggle').click()
            expect(chat.locator('.chat-side')).to_be_visible()
            chat.locator('[data-ch="ch:general"] .chat-ch').click()
            expect(chat.locator('.chat-side')).to_be_hidden()
            page.set_viewport_size({'width': 1440, 'height': 900})
            # The Navigator opens the chat.
            page.locator('#home').click()
            page.locator('#navigator').click()
            nav = page.locator('#navigator-input')
            nav.fill('open the chat')
            nav.press('Enter')
            answer = page.locator('.navigator-a[data-intent]').last
            expect(answer).to_have_attribute('data-intent', 'open_view')
            answer.locator('button.navigator-primary').click()
            expect(page.locator('.chat-root')).to_be_visible()
            out['session_1'] = {'messages': 4, 'categories_created': 1, 'channels_created': 2, 'moves': 4, 'courses_followed': 2, 'others_channel': 'no tools, blocked',
                                'discord': 'invite via backend opener'}
            require(not errors, 'browser errors %r' % errors[:3])
            require(not foreign, 'non-local requests %r' % foreign[:3])
        finally:
            context.close()
    # A restart of the server on the same folder: everything is still there, in Greek.
    with running_server(root) as server:
        context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
        page = context.new_page()
        page.set_default_timeout(15000)
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        try:
            page.goto(server.origin + '/#' + server.secret + ':el')
            expect(page.locator('#state')).to_have_text('Φορτώθηκε η τοπική cache')
            wait_js(page, '() => settingsLoaded === true')
            page.locator('#chat').click()
            chat = page.locator('.chat-root')
            expect(chat.locator('.chat-cat').first.locator('.chat-cat-name')).to_have_text('Γενικά')
            expect(chat.locator('.chat-cat').nth(1)).to_have_attribute('data-collapsed', '1')
            sems = page.evaluate('''() => [...new Set(['Γραμμική Άλγεβρα', 'Σήματα και Συστήματα'].map(t => Math.min(...data.courses.find(c => c.title === t).semesters)))].sort((a, b) => a - b)''')
            expect(chat.locator('.chat-cat-name')).to_have_text(['Γενικά', 'Labs'] + ['Εξάμηνο %d' % n for n in sems])
            chat.locator('[data-ch] .chat-ch', has_text='digital-circuits-2025').click()
            expect(chat.locator('.chat-msg')).to_have_count(2)
            expect(chat.locator('.chat-msg .chat-edited')).to_have_text('(επεξεργάστηκε)')
            expect(chat.locator('.chat-input')).to_have_attribute('placeholder', 'Μήνυμα στο #digital-circuits-2025')
            expect(chat.locator('.chat-me-name')).to_have_text('Lab Rat')
            expect(chat.locator('[data-ch="ch:general"] .chat-ch-name')).to_have_text('γενικά')
            expect(chat.locator('.chat-ch-name', has_text='γραμμική-άλγεβρα')).to_have_count(1)
            require(not errors, 'browser errors after restart %r' % errors[:3])
            stats = page.evaluate('() => ({events: chat.state.events, skipped: chat.state.skipped, transport: chat.state.transport})')
            require(stats['skipped'] == 0 and stats['transport'] == {'mode': 'lan', 'on': False}, 'restart state %r' % stats)  # D202: off until turned on
            out['session_2'] = {'language': 'el', **stats}
        finally:
            context.close()


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    out = {}
    with tempfile.TemporaryDirectory(prefix='desmou-chat-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        browser = launch_engine(playwright)
        try:
            run(browser, root, out)
        finally:
            browser.close()
    print(json.dumps({'chat_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'none (local chat)', **out}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
