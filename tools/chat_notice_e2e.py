"""D357 browser acceptance of the local desktop notices of the chat (plan C, step 1), fully offline, on the synthetic seeded snapshot. The
window's Notification is replaced by a stub that records what would be shown (a real notice cannot be seen from a test), so this shows
what the chat ASKS the window to show, never that an operating system shows it. A second pseudonym, Elena, is a second DesMou copy whose
signed events reach the first as a transport carries them (as in tools/social_e2e.py). Checked: off until the switch in Settings is
pressed (no question to the backend at all, and the window's permission asked once, on the switch); the first question only learns where the
log is; a reply and a mention are notices and a plain message is not; each once; nothing for the channel the person is looking at; at most
three and then one «N more»; a click on a notice opens the chat at the message; the switch off stops the questions; a refused permission
leaves it off and says why. No event is made, the page makes no request outside its own origin and raises no error.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, list_view, require, running_server
from tools.e2e_wait import wait_js  # D130: no eval in the page (strict CSP)
from tools.social_e2e import sync

STUB = """
(() => {
  window.__notes = []; window.__asked = 0; window.__focus = true;
  class Notice {
    constructor(title, options) { this.title = title; this.options = options || {}; this.closed = false; window.__notes.push(this); }
    close() { this.closed = true; }
    static requestPermission() { window.__asked += 1; Notice.permission = %s; return Promise.resolve(Notice.permission); }
  }
  Notice.permission = 'default';
  window.Notification = Notice;
  document.hasFocus = () => window.__focus;
})();
"""


def notes(page):
    return page.evaluate('() => window.__notes.map(n => ({title: n.title, body: n.options.body, tag: n.options.tag, closed: n.closed}))')


def run(browser, root, out):
    from playwright.sync_api import expect
    from desmou.api.chat import ChatAPI
    from desmou.community import chat as model
    with tempfile.TemporaryDirectory(prefix='desmou-elena-') as elena_root, running_server(root) as server:
        elena = ChatAPI(Path(elena_root) / 'elena')
        context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
        context.add_init_script(STUB % "'granted'")
        page = context.new_page()
        page.set_default_timeout(15000)
        errors, foreign, asked = [], [], []
        origin = urlsplit(server.origin)
        page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
        page.on('request', lambda r: asked.append(r.url) if r.url.endswith('/api/chat/notices') else None)
        page.on('pageerror', lambda e: errors.append(str(e)))
        try:
            page.goto(server.origin + '/#' + server.secret + ':en')
            expect(page.locator('#state')).to_have_text('Local cache loaded')
            list_view(page)
            wait_js(page, '() => settingsLoaded === true')

            # --- The data, through the real routes: a question of the person's and Elena, who knows it.
            elena.op({'kind': 'profile.set', 'body': {'name': 'Elena', 'color': model.COLORS[0]}})
            me = server.chat.state()['me']
            handle = '@%s#%s' % (me['name'], me['tag'])
            mine = server.chat.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'how do I start the first exercise?', 'reply': None}})['id']
            sync(server.chat, elena)

            # --- Off by default: no timer, no question to the backend, nothing asked of the window.
            require(page.evaluate('() => [chatNotifyTimer, chatNotifyOn(), window.__asked, localStorage.getItem("desmou.chat.notify")]') == [None, False, 0, None],
                    'off by default')
            page.wait_for_timeout(300)
            require(asked == [], 'no question while it is off: %r' % asked)

            # --- The switch in Settings: the window is asked for permission once, and the timer starts.
            page.evaluate('() => settingsOpen()')
            fieldset = page.locator('#settings-chat')
            expect(fieldset.locator('legend')).to_have_text('Chat notices')
            box = page.locator('#settings-chat-notify')
            expect(box).not_to_be_checked()
            expect(page.locator('#settings-chat-notify-hint')).to_contain_text('nothing is sent anywhere')
            box.check()
            expect(box).to_be_checked()
            require(page.evaluate('() => [window.__asked, localStorage.getItem("desmou.chat.notify"), chatNotifyTimer !== null, chatNotifyOn()]') == [1, '1', True, True],
                    'the switch: permission asked once, kept, the timer on')
            page.keyboard.press('Escape')
            expect(page.locator('#settings-dialog')).not_to_be_visible()
            asked.clear()

            # --- The first question only learns where the log is: the past is not news, even a mention in it.
            sync(server.chat, elena)
            elena.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'old ' + handle, 'reply': None}})
            sync(server.chat, elena)
            page.evaluate('() => { chat.notifyAfter = null; return chatNotifyTick(); }')
            require(notes(page) == [], 'the past is not news: %r' % notes(page))
            events = server.chat.state()['events']

            # --- A reply, a mention and a plain message: two notices, in the order they were written, each with its channel and words.
            reply = elena.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'start with the node equations', 'reply': mine}})['id']
            elena.op({'kind': 'msg.post', 'body': {'ch': 'ch:questions', 'text': 'see the notes ' + handle, 'reply': None}})
            elena.op({'kind': 'msg.post', 'body': {'ch': 'ch:questions', 'text': 'unrelated words', 'reply': None}})
            sync(server.chat, elena)
            page.evaluate('() => chatNotifyTick()')
            got = notes(page)
            require([n['title'] for n in got] == ['Elena replied to you', 'Elena mentioned you'], 'the two notices: %r' % got)
            require('start with the node equations' in got[0]['body'] and 'see the notes' in got[1]['body'], 'their words: %r' % got)
            require(got[0]['tag'] == 'desmou-' + reply, 'a tag per message (a repeat replaces, never doubles): %r' % got[0])
            page.evaluate('() => chatNotifyTick()')
            require(len(notes(page)) == 2, 'each once')
            out['notices'] = 'reply and mention, once each, not the plain message or the past'

            # --- The channel the person is looking at is not a notice while the window has the focus; without the focus it is.
            page.locator('#chat').click()
            chat = page.locator('.chat-root')
            page.evaluate('() => chatLoadNow()')
            chat.locator('[data-ch="ch:general"] .chat-ch').click()
            expect(chat.locator('.chat-title-name')).to_have_text('general')
            elena.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'also ' + handle, 'reply': None}})
            sync(server.chat, elena)
            page.evaluate('() => chatNotifyTick()')
            require(len(notes(page)) == 2, 'looking at the channel: nothing to add to the screen')
            page.evaluate('() => { window.__focus = false; }')
            elena.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'and again ' + handle, 'reply': None}})
            sync(server.chat, elena)
            page.evaluate('() => chatNotifyTick()')
            require(len(notes(page)) == 3 and 'and again' in notes(page)[2]['body'], 'without the focus it is a notice: %r' % notes(page))
            page.evaluate('() => { window.__focus = true; }')
            out['seen'] = 'nothing for the channel on the screen while the window has the focus'

            # --- At most three, then one «N more»; a click on a notice opens the chat at the message, which flashes.
            chat.locator('[data-ch="ch:questions"] .chat-ch').click()
            expect(chat.locator('.chat-title-name')).to_have_text('questions')
            before = len(notes(page))
            ids = [elena.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'batch %d %s' % (i, handle), 'reply': None}})['id'] for i in range(5)]
            sync(server.chat, elena)
            page.evaluate('() => chatNotifyTick()')
            added = notes(page)[before:]
            require(len(added) == 4 and added[3]['title'] == 'DesMou' and added[3]['body'] == '2 more for you in the chat', 'three and a summary: %r' % added)
            require([n['tag'] for n in added[:3]] == ['desmou-' + i for i in ids[2:]], 'the newest three: %r' % added)
            page.evaluate('(k) => window.__notes[k].onclick()', before + 2)
            expect(chat.locator('.chat-title-name')).to_have_text('general')
            flash = chat.locator('.chat-msg.flash')
            expect(flash).to_have_count(1)
            expect(flash).to_contain_text('batch 4')
            require(page.evaluate('(k) => window.__notes[k].closed', before + 2), 'the notice is closed by its click')
            out['batch_and_click'] = 'three and «2 more»; the click opens the chat at the message'

            # --- A blocked pseudonym is no notice; switched off, the window asks the backend nothing more.
            server.chat.set_prefs({'blocked': [elena.prefs()['author']]})
            elena.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'blocked ' + handle, 'reply': None}})
            sync(server.chat, elena)
            seen = len(notes(page))
            page.evaluate('() => chatNotifyTick()')
            require(len(notes(page)) == seen, 'blocked: nothing')
            server.chat.set_prefs({'blocked': []})
            page.evaluate('() => settingsOpen()')
            page.locator('#settings-chat-notify').uncheck()
            require(page.evaluate('() => [localStorage.getItem("desmou.chat.notify"), chatNotifyTimer, chatNotifyOn()]') == ['0', None, False], 'off again')
            asked.clear()
            page.evaluate('() => chatNotifyTick()')
            page.wait_for_timeout(200)
            require(asked == [], 'switched off: no question: %r' % asked)
            page.keyboard.press('Escape')
            require(server.chat.state()['events'] >= events, 'the log only grew (by Elena)')

            # --- A refused permission leaves it off and says why (a second window with a stub that refuses).
            denied = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
            denied.add_init_script(STUB % "'denied'")
            other = denied.new_page()
            other.set_default_timeout(15000)
            other.on('pageerror', lambda e: errors.append(str(e)))
            try:
                other.goto(server.origin + '/#' + server.secret + ':en')
                expect(other.locator('#state')).to_have_text('Local cache loaded')
                wait_js(other, '() => settingsLoaded === true')
                other.evaluate('() => settingsOpen()')
                other.locator('#settings-chat-notify').click()  # not check(): it goes back to unchecked, which check() reports as a click that did nothing
                expect(other.locator('#settings-chat-notify')).not_to_be_checked()
                expect(other.locator('#settings-chat-notify-hint')).to_contain_text('did not allow notices')
                require(other.evaluate('() => [localStorage.getItem("desmou.chat.notify"), chatNotifyTimer, window.__asked]') == ['0', None, 1], 'refused: off')
            finally:
                denied.close()
            out['permission_refused'] = 'stays off, says why'

            require(not errors, 'browser errors %r' % errors[:3])
            require(not foreign, 'requests outside the page\'s origin: %r' % foreign[:3])
        finally:
            context.close()
            elena.shutdown()


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    out = {}
    with tempfile.TemporaryDirectory(prefix='desmou-chat-notice-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        browser = launch_engine(playwright)
        try:
            run(browser, root, out)
        finally:
            browser.close()
    print(json.dumps({'chat_notice_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'none (a second copy in a temporary folder)',
                      'notification': 'a stub of the window\'s Notification: what is asked to be shown, not what an OS shows', **out}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
