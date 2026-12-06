"""D358 browser acceptance of the members' panel of the chat (plan C, step 1), fully offline, on the synthetic seeded snapshot: who wrote in the
channel on the screen, by role and by the number of messages, from `/api/chat/members` (a read of the fold: no event). Two more pseudonyms are
second and third DesMou copies whose signed events reach the first as a transport carries them (as in tools/social_e2e.py): Elena, a root, so a
moderator (D347's `roots`), and Tesla. The list is who wrote, not who is online. A button next to a person writes their @name#tag in the
message box. No request outside the page's origin, no page error, no event made by looking.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, list_view, require, running_server
from tools.e2e_wait import wait_js  # D130: no eval in the page (strict CSP)
from tools.social_e2e import sync


def run(browser, root, out):
    from playwright.sync_api import expect
    from desmou.api.chat import ChatAPI
    from desmou.community import chat as model
    with tempfile.TemporaryDirectory(prefix='desmou-copies-') as other, running_server(root) as server:
        elena, tesla = ChatAPI(Path(other) / 'elena'), ChatAPI(Path(other) / 'tesla')
        context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
        page = context.new_page()
        page.set_default_timeout(15000)
        errors, foreign = [], []
        origin = urlsplit(server.origin)
        page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
        page.on('pageerror', lambda e: errors.append(str(e)))
        try:
            keys = {'elena': elena.prefs()['author'], 'tesla': tesla.prefs()['author']}
            for api in (server.chat, elena, tesla):  # Elena is a root: before the log is folded, the roots are part of the fold
                api._chat = None
                api.roots = [keys['elena']]
            elena.op({'kind': 'profile.set', 'body': {'name': 'Elena', 'color': model.COLORS[0]}})
            tesla.op({'kind': 'profile.set', 'body': {'name': 'Tesla', 'color': model.COLORS[2]}})
            page.goto(server.origin + '/#' + server.secret + ':en')
            expect(page.locator('#state')).to_have_text('Local cache loaded')
            list_view(page)
            wait_js(page, '() => settingsLoaded === true')
            me = server.chat.state()['me']

            for i in range(3):
                tesla.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'tesla says %d' % i, 'reply': None}})
            elena.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'the root writes once', 'reply': None}})
            for i in range(2):
                server.chat.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'mine %d' % i, 'reply': None}})
            tesla.op({'kind': 'msg.post', 'body': {'ch': 'ch:questions', 'text': 'a question', 'reply': None}})
            sync(server.chat, elena, tesla)
            events = server.chat.state()['events']

            page.locator('#chat').click()
            chat = page.locator('.chat-root')
            page.evaluate('() => chatLoadNow()')
            chat.locator('[data-ch="ch:general"] .chat-ch').click()
            expect(chat.locator('.chat-title-name')).to_have_text('general')

            # --- The panel of #general: the moderator first in her own group, then the others by their messages; «you» on the person.
            chat.locator('[data-chat-members]').click()
            dialog = page.locator('dialog.chat-dialog[open]')
            expect(dialog.locator('.chat-muted').first).to_have_text('People who wrote in general')
            mods, rest = dialog.locator('[data-members-group=mod] [data-member]'), dialog.locator('[data-members-group=member] [data-member]')
            expect(mods).to_have_count(1)
            expect(mods.first).to_contain_text('Elena')
            expect(mods.first.locator('.chat-mod')).to_have_text('mod')
            expect(mods.first).to_contain_text('1 message')
            expect(dialog.locator('[data-members-group=mod] .chat-members-head')).to_have_text('Moderators · 1')
            expect(dialog.locator('[data-members-group=member] .chat-members-head')).to_have_text('Members · 2')
            expect(rest).to_have_count(2)
            expect(rest.first).to_contain_text('Tesla')
            expect(rest.first).to_contain_text('3 messages')
            expect(rest.nth(1)).to_contain_text('you')
            expect(rest.nth(1)).to_contain_text('2 messages')
            expect(rest.nth(1).locator('[data-chat-mention]')).to_have_count(0)  # no «@» for oneself
            expect(dialog).to_contain_text('not who is online')
            out['roles_and_counts'] = 'moderator group first, then by messages; «you» marked'

            # --- The «@» next to a person writes their handle in the message box.
            tag = model.default_profile(keys['tesla'])['tag']
            rest.first.locator('[data-chat-mention]').click()
            expect(page.locator('dialog.chat-dialog[open]')).to_have_count(0)
            box = chat.locator('.chat-input')
            expect(box).to_have_value('@Tesla#%s ' % tag)
            expect(box).to_be_focused()
            box.fill('')

            # --- Another channel, another list; a channel nobody wrote in says so.
            chat.locator('[data-ch="ch:questions"] .chat-ch').click()
            expect(chat.locator('.chat-title-name')).to_have_text('questions')
            chat.locator('[data-chat-members]').click()
            dialog = page.locator('dialog.chat-dialog[open]')
            expect(dialog.locator('[data-member]')).to_have_count(1)
            expect(dialog.locator('[data-member]')).to_contain_text('1 message')
            page.keyboard.press('Escape')
            chat.locator('[data-ch="ch:offtopic"] .chat-ch').click()
            chat.locator('[data-chat-members]').click()
            expect(page.locator('dialog.chat-dialog[open] .chat-muted').nth(1)).to_have_text('Nobody has written here yet.')
            page.keyboard.press('Escape')
            expect(page.locator('dialog.chat-dialog[open]')).to_have_count(0)
            out['channels'] = 'a list per channel, an empty one says so'

            require(server.chat.state()['events'] == events, 'looking made no event')
            require(me['author'], 'ids')
            require(not errors, 'browser errors %r' % errors[:3])
            require(not foreign, 'requests outside the page\'s origin: %r' % foreign[:3])
        finally:
            context.close()
            elena.shutdown()
            tesla.shutdown()


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    out = {}
    with tempfile.TemporaryDirectory(prefix='desmou-chat-members-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        browser = launch_engine(playwright)
        try:
            run(browser, root, out)
        finally:
            browser.close()
    print(json.dumps({'chat_members_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'none (two more copies in a temporary folder)', **out}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
