"""D346/D347 browser acceptance of the social features, fully offline, on the synthetic seeded snapshot: the chat's pins, the
mentions and the person's saved messages against a second pseudonym, Elena, who is a second DesMou copy whose signed events
reach the first as a transport carries them (`raw_events`, `model.parse(verify=True)`, `merge`; the same as tests/test_chat_pins.py,
now seen through the page); and the Navigator as a pop-up (the round button at the corner, the compass in the header, Escape,
«open as a view»). No relay, no network and nothing is sent anywhere: the owner's Worker is not changed in this slice, and the
connectors are the next step. The page must make no request outside its own origin and raise no error.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, list_view, require, running_server
from tools.e2e_wait import wait_js  # D130: no eval in the page (strict CSP)


def sync(*copies):
    """What a transport does, both ways between every two copies (the same as tests/test_chat_pins.py)."""
    from desmou.community import chat as model
    for _ in range(2):
        for a in copies:
            for b in copies:
                if a is not b:
                    raw = b.raw_events(list(b.shared()[0]))
                    a.merge([(i, r) for i, r in raw.items() if model.parse(i, r, verify=True) is not None])


def run(browser, root, out):
    from playwright.sync_api import expect
    from desmou.api.chat import ChatAPI
    from desmou.community import chat as model
    with tempfile.TemporaryDirectory(prefix='desmou-elena-') as elena_root, running_server(root) as server:
        elena = ChatAPI(Path(elena_root) / 'elena')
        context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
        page = context.new_page()
        page.set_default_timeout(15000)
        errors, foreign = [], []
        origin = urlsplit(server.origin)
        page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
        page.on('pageerror', lambda e: errors.append(str(e)))
        try:
            page.goto(server.origin + '/#' + server.secret + ':en')
            expect(page.locator('#state')).to_have_text('Local cache loaded')
            list_view(page)
            wait_js(page, '() => settingsLoaded === true')
            require(page.evaluate('document.documentElement.dataset.shell') == 'new', 'the new layout is the only one')

            # --- Elena exists as a second copy: her name, a channel made here, her posts there. Everything below goes through the real routes.
            elena.op({'kind': 'profile.set', 'body': {'name': 'Elena', 'color': model.COLORS[0]}})
            me = server.chat.state()['me']
            handle = '@%s#%s' % (me['name'], me['tag'])
            channel = server.chat.op({'kind': 'channel.create', 'body': {'cat': model.GENERAL, 'name': 'projects', 'topic': None}})['id']
            sync(server.chat, elena)
            plain = elena.op({'kind': 'msg.post', 'body': {'ch': channel, 'text': 'the schedule is in the pad', 'reply': None}})['id']
            named = elena.op({'kind': 'msg.post', 'body': {'ch': channel, 'text': 'see the pad, ' + handle, 'reply': None}})['id']
            sync(server.chat, elena)
            events_before = server.chat.state()['events']

            page.locator('#chat').click()
            chat = page.locator('.chat-root')
            expect(chat.locator('.chat-ch.active, .chat-ch[aria-current=page]')).to_have_count(1)
            page.evaluate('() => chatLoadNow()')

            # --- A mention: the channel row says «@1» (not only the unread count) until it is read, and the message shows the chip.
            row = chat.locator('[data-ch="%s"] .chat-ch' % channel)
            expect(row).to_be_visible()
            badge = chat.locator('[data-ch="%s"] .chat-badge' % channel)
            expect(badge).to_have_text('@1')
            expect(badge).to_have_class('chat-badge mention')
            row.click()
            expect(chat.locator('.chat-msg')).to_have_count(2)
            chip = chat.locator('.chat-mention.me')
            expect(chip).to_have_count(1)
            expect(chip).to_have_text(handle)
            expect(chat.locator('[data-ch="%s"] .chat-badge' % channel)).to_have_count(0)  # read: the count goes

            # --- The list of people after an «@» in the composer: Elena is offered, and a pick writes her whole handle.
            box = chat.locator('.chat-input')
            box.fill('@Ele')
            options = chat.locator('.chat-mentions:visible .chat-mention-opt')
            expect(options.first).to_contain_text('Elena')
            box.press('Enter')
            require(box.input_value().startswith('@Elena#') and box.input_value().endswith(' '), 'the pick: %r' % box.input_value())
            box.fill('')

            # --- A pin: the creator of the channel pins her message. The pin bar shows it, her copy sees it, a second click takes it away.
            message = chat.locator('.chat-msg', has_text='the schedule is in the pad')
            message.hover()
            pin = message.locator('.chat-pin')
            expect(pin).to_have_attribute('aria-pressed', 'false')
            pin.click()
            expect(message.locator('.chat-pinned')).to_be_visible()
            expect(chat.locator('.chat-pinbar')).to_have_attribute('data-chat-pinbar', '1')
            sync(server.chat, elena)
            seen = elena.messages({'ch': channel, 'before': None, 'limit': 50})['pins']
            require([m['id'] for m in seen] == [plain] and seen[0]['pinned']['by'] == me['author'], 'her copy sees the pin: %r' % seen)
            chat.locator('.chat-pinbar').click()
            dialog = page.locator('dialog.chat-dialog[open]')
            expect(dialog.locator('.chat-pin-row')).to_have_count(1)
            expect(dialog.locator('.chat-pin-row')).to_contain_text('the schedule is in the pad')
            dialog.locator('[data-chat-unpin]').click()
            expect(chat.locator('.chat-pinbar')).to_have_count(0)
            sync(server.chat, elena)
            require(elena.messages({'ch': channel, 'before': None, 'limit': 50})['pins'] == [], 'her copy sees the pin gone')
            out['pins'] = 'pinned, seen by the other copy, unpinned'

            # --- Saved messages are the person's own: kept in the preferences, never an event, never seen by the other copy.
            events_now = server.chat.state()['events']
            message = chat.locator('.chat-msg', has_text='see the pad')
            message.hover()
            save = message.locator('.chat-save')
            expect(save).to_have_attribute('aria-pressed', 'false')
            save.click()
            expect(save).to_have_attribute('aria-pressed', 'true')
            expect(chat.locator('.chat-saved-row')).to_have_attribute('data-chat-saved', '1')
            require(server.chat.state()['saved'] == [named], 'saved in the preferences: %r' % server.chat.state()['saved'])
            require(server.chat.state()['events'] == events_now, 'saving made no event')
            sync(server.chat, elena)
            require(elena.state()['saved'] == [], 'the other copy knows nothing of it')
            chat.locator('[data-ch="ch:general"] .chat-ch').click()
            expect(chat.locator('.chat-title-name')).to_have_text('general')
            chat.locator('.chat-saved-row').click()
            dialog = page.locator('dialog.chat-dialog[open]')
            expect(dialog.locator('.chat-pin-row[data-saved="%s"]' % named)).to_contain_text('see the pad')
            dialog.get_by_role('button', name='Open', exact=True).click()
            expect(chat.locator('.chat-title-name')).to_have_text('projects')
            expect(chat.locator('.chat-msg.flash')).to_have_count(1)
            chat.locator('.chat-saved-row').click()
            dialog = page.locator('dialog.chat-dialog[open]')
            dialog.get_by_role('button', name='Remove from saved', exact=True).click()
            expect(page.locator('dialog.chat-dialog[open] .chat-muted').first).to_contain_text('Nothing saved yet')  # the list opens again, empty
            page.keyboard.press('Escape')
            expect(page.locator('dialog.chat-dialog[open]')).to_have_count(0)
            require(server.chat.state()['saved'] == [], 'unsaved')
            out['saved'] = 'kept in the preferences, no event, not seen by the other copy'
            require(events_before <= server.chat.state()['events'], 'the log only grew')

            # --- The Navigator as a pop-up: the round button at the corner, the cursor in the question, an answer, Escape; then «open as a view».
            fab = page.locator('#k-nav-fab')
            expect(fab).to_be_visible()
            expect(fab).to_have_attribute('aria-expanded', 'false')
            fab.click()
            pop = page.locator('#navigator-pop')
            expect(pop).to_be_visible()
            expect(fab).to_be_hidden()
            expect(pop.locator('#navigator-input')).to_be_focused()
            pop.locator('#navigator-input').fill('where are my favourite courses?')
            pop.locator('#navigator-input').press('Enter')
            expect(pop.locator('.navigator-a[data-intent]').last).to_be_visible()  # the answer
            page.keyboard.press('Escape')
            expect(pop).to_be_hidden()
            expect(fab).to_be_visible()
            expect(page.locator('#k-nav')).to_have_attribute('aria-expanded', 'false')
            page.locator('#k-nav').click()  # the compass in the header opens the same pop-up, with the questions asked before
            expect(pop).to_be_visible()
            expect(pop.locator('.navigator-a[data-intent]')).to_have_count(1)
            pop.locator('[data-nav-pop-expand]').click()
            expect(pop).to_be_hidden()
            expect(page.locator('#left .navigator-a[data-intent], #right .navigator-a[data-intent]')).to_have_count(1)  # the questions came along to the view
            out['navigator_popup'] = 'fab, compass, Escape and open-as-view'

            require(not errors, 'browser errors %r' % errors[:3])
            require(not foreign, 'requests outside the page\'s origin: %r' % foreign[:3])
        finally:
            context.close()
            elena.shutdown()


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    out = {}
    with tempfile.TemporaryDirectory(prefix='desmou-social-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        browser = launch_engine(playwright)
        try:
            run(browser, root, out)
        finally:
            browser.close()
    print(json.dumps({'social_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'none (a second copy in a temporary folder)', **out}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
