"""D375 (P3) browser acceptance of the private conversations of the chat (web/pm.js, desmou/api/pm.py), fully offline, on the synthetic seeded
snapshot. What is real here: the page, the routes, the encryption (X25519, ChaCha20-Poly1305, Ed25519 inside), the files of the private scope. What is
not: there is no relay. The transport is a mailbox file on this computer and the partners are second copies of DesMou in temporary folders (Despina, the
rehearsal partner of the page itself, and Zoe, who opens an invitation as a friend would). This is NOT the proof of D270 (that a relay cannot read), which
needs the Worker and the owner's yes (slice P6); the page says so and the test checks that it does.

Checked: nothing of the private area is requested before it is opened, and the rail shows it; the honest note and the empty state with its five doors;
the rehearsal (Despina's hello, her answer to a message, the focus of the composer kept while she answers); the lock, the words and the same 60-digit safety
number on both copies, the ✔ of the verification in the list and the head; a double click is a ♥ and a reply is a quote; «What the relay keeps» shows
ciphertext and none of the words written; an invitation link opened by a second copy makes a friend, whose message is counted on the rail and in the list
and read when opened; block, unblock, deletion and Despina's goodbye; the choice after a reload (the conversations stay, the private mode does not); the narrow
layout (the list slides over the conversation); Greek; the dark scheme. The page makes no request outside its own origin, only POSTs to /api/pm/, and raises
no error.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import os
import re
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, list_view, require, running_server
from tools.e2e_wait import wait_js  # D130: no eval in the page (strict CSP)

SHOTS = os.environ.get('DESMOU_PM_SHOTS')  # a folder for pictures to look at; the CI does not set it


def shot(page, name):
    if SHOTS:
        Path(SHOTS).mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(Path(SHOTS) / (name + '.png')))


def run(browser, root, out):
    from playwright.sync_api import expect
    from desmou.api.chat import ChatAPI
    from desmou.api.pm import PmAPI
    with tempfile.TemporaryDirectory(prefix='desmou-zoe-') as zoe_root, running_server(root) as server:
        context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
        page = context.new_page()
        page.set_default_timeout(15000)
        errors, foreign, asked = [], [], []
        origin = urlsplit(server.origin)
        page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
        page.on('request', lambda r: asked.append((r.method, r.url)) if '/api/pm/' in r.url else None)
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('dialog', lambda d: d.accept())  # the deletion asks once
        zoe_chat = ChatAPI(Path(zoe_root) / 'zoe')
        zoe = PmAPI(Path(zoe_root) / 'zoe', zoe_chat, server.pm.hub, name='Zoe Test', color='#2888c7')
        try:
            page.goto(server.origin + '/#' + server.secret + ':en')
            expect(page.locator('#state')).to_have_text('Local cache loaded')
            list_view(page)

            # --- The chat opens in its public mode; the private area is on the rail and has asked for nothing.
            page.locator('#chat').click()
            chat = page.locator('.chat-root')
            expect(chat).to_be_visible()
            rail = chat.locator('.chat-server.pm')
            expect(rail).to_have_count(1)
            expect(rail).to_have_attribute('aria-label', 'Private messages')
            require(not asked, 'nothing of the private area is requested before it is opened: %r' % asked)
            expect(chat.locator('.chat-side')).to_be_visible()
            expect(chat.locator('.pm-side')).to_be_hidden()
            out['rail'] = 'the private area is one button on the rail; nothing requested before it is opened'

            # --- Opened: the inbox, the honest note, the empty state with its five doors.
            rail.click()
            expect(chat).to_have_class(re.compile(r'\bpm-mode\b'))
            expect(chat.locator('.chat-side')).to_be_hidden()
            expect(chat.locator('.pm-side')).to_be_visible()
            note = chat.locator('.pm-note')
            expect(note).to_contain_text('relay is not connected')
            expect(note).to_contain_text('nothing leaves this computer')
            empty = chat.locator('.pm-empty')
            expect(empty).to_be_visible()
            expect(empty.locator('h2')).to_have_text('Private messages, end to end')
            expect(empty.locator('button')).to_have_count(5)  # D377 added two: a new group, and a rehearsal group
            shot(page, 'pm-1-empty')
            out['empty'] = 'the note says the relay is not connected; five doors: invite, open an invitation, new group, rehearse, rehearse a group'

            # --- The rehearsal: Despina says hello; a message and her answer; the composer keeps its focus.
            empty.locator('[data-pm-rehearse="start"]').click()
            row = chat.locator('[data-pm-friend]')
            expect(row).to_have_count(1)
            expect(row.locator('.pm-row-name')).to_have_text('Despina')
            expect(row.locator('.pm-tag')).to_have_text('rehearsal')
            expect(chat.locator('.pm-who-name')).to_contain_text('Despina')
            expect(chat.locator('.pm-who-sub')).to_contain_text('End-to-end encrypted')
            expect(chat.locator('.pm-lock-note')).to_contain_text('only you and Despina can read them')
            log = chat.locator('.pm-log')
            expect(log.locator('.pm-bubble')).to_have_count(1)
            expect(log.locator('.pm-bubble').first).to_contain_text('I am not a person')
            composer = chat.locator('.pm-input')
            composer.click()
            composer.fill('Hello Despina, can you read this?')
            composer.press('Enter')
            expect(log.locator('.pm-msg.mine .pm-bubble')).to_have_text('Hello Despina, can you read this?')
            expect(log.locator('.pm-bubble')).to_have_count(3)  # hello, mine, her answer
            expect(log.locator('.pm-msg.theirs .pm-bubble').last).to_contain_text('I received it encrypted')
            expect(composer).to_have_value('')
            require(page.evaluate('() => document.activeElement && document.activeElement.classList.contains("pm-input")'), 'the composer keeps its focus while she answers')
            composer.press_sequentially('a half written line')
            wait_js(page, '() => (pmSync(), true)')
            time.sleep(0.4)
            expect(composer).to_have_value('a half written line')  # a sync in the middle of typing changes nothing the person wrote
            require(page.evaluate('() => document.activeElement && document.activeElement.classList.contains("pm-input")'), 'a sync does not take the focus')
            composer.fill('')
            shot(page, 'pm-2-rehearsal')
            out['rehearsal'] = 'Despina says hello and answers a message; the half written line and the focus survive a sync'

            # --- A double click is a ♥ (a sealed message of its own); a reply is a quote.
            elena_bubble = log.locator('.pm-msg.theirs .pm-bubble').last
            elena_bubble.dblclick()
            expect(elena_bubble.locator('.pm-heart')).to_have_count(1)
            mine = log.locator('.pm-msg.mine').first
            mine.hover()
            mine.locator('[data-pm-reply]').click()
            expect(chat.locator('.pm-replybar')).to_contain_text('Replying to You')
            expect(composer).to_be_focused()
            composer.fill('and this is a reply')
            composer.press('Enter')
            quoted = log.locator('.pm-quote')
            expect(quoted).to_have_count(1)
            expect(quoted).to_contain_text('Hello Despina, can you read this?')
            expect(chat.locator('.pm-replybar')).to_have_count(0)
            out['likes'] = 'a double click is a heart; a reply is a quote of the message'

            # --- The lock: the same safety number on both copies, verified from the page.
            seen = server.pm.view()['friends'][0]
            elena_view = server.pm.elena().view()['friends'][0]
            require(seen['safety'] == elena_view['safety'] and len(seen['safety'].split()) == 12, 'both copies compute the same 12 groups of 5 digits')
            page.locator('[data-pm-lock]').click()
            dialog = page.locator('.chat-dialog')
            expect(dialog).to_be_visible()
            expect(dialog.locator('.pm-safety-g')).to_have_count(12)
            require(page.locator('[data-pm-safety]').get_attribute('data-pm-safety') == seen['safety'], 'the page shows the number the backend computes')
            require(' '.join(dialog.locator('.pm-safety-g').all_inner_texts()) == seen['safety'], 'the 12 groups read as the number')
            shot(page, 'pm-3-verify')
            dialog.locator('[data-pm-verify-do="do"]').click()
            expect(page.locator('.chat-dialog')).to_have_count(0)
            expect(row.locator('.pm-check')).to_have_count(1)
            expect(chat.locator('.pm-who-sub')).to_contain_text('Verified')
            require(server.pm.view()['friends'][0]['verified'] is True, 'the mark is kept by the backend')
            out['verify'] = 'both copies show the same 60 digits; the ✔ is in the list and the head'

            # --- What the relay keeps: envelopes, ciphertext, none of the words written.
            chat.locator('[data-pm-menu]').click()
            chat.locator('[data-pm-action="relay"]').click()
            kept = page.locator('.chat-dialog [data-pm-kept]')
            expect(kept.first).to_be_visible()  # the dialog is filled by a request: wait for it before counting what it holds
            expect(kept.nth(1)).to_be_visible()
            require(kept.count() >= 2, 'envelopes in both mailboxes')
            text = page.locator('.chat-dialog').inner_text()
            for word in ('Hello Despina', 'and this is a reply', 'not a person'):
                require(word not in text, 'the relay inspector shows no plaintext: %r' % word)
            require('"v":1' in text and '"ct"' in text, 'it shows the envelopes')
            page.locator('.chat-dialog .chat-icon-btn').first.click()
            expect(page.locator('.chat-dialog')).to_have_count(0)
            out['relay'] = 'the envelopes the transport keeps carry no word of the conversation'

            # --- An invitation: the link, a second copy (Zoe) opens it, a friend is made, her message is counted.
            chat.locator('[data-pm-invite]').click()
            dialog = page.locator('.chat-dialog')
            link = dialog.locator('[data-pm-link]').first.input_value()
            require(re.fullmatch(r'desmou://invite/[A-Za-z0-9_-]{40,}', link) is not None, 'an invitation link')
            expect(dialog).to_contain_text('relay is not connected')
            expect(dialog.locator('[data-pm-copy]')).to_have_count(1)
            dialog.locator('.chat-icon-btn').first.click()
            expect(chat.locator('.pm-invite-row')).to_have_count(1)
            zoe.accept({'link': link})
            wait_js(page, '() => (pmSync(), pmState.data && pmState.data.friends.length === 2)')
            expect(chat.locator('[data-pm-friend]')).to_have_count(2)
            expect(chat.locator('.pm-invite-row')).to_have_count(0)
            zoe_id = next(f['id'] for f in server.pm.view()['friends'] if f['name'] == 'Zoe Test')
            me_id = server.pm.view()['me']['author']
            zoe.send({'to': me_id, 'text': 'hi, it is Zoe, I opened your link'})
            wait_js(page, '() => (pmSync(), pmUnreadTotal(pmState.data) === 1)')
            zoe_row = chat.locator('[data-pm-friend="%s"]' % zoe_id)
            expect(zoe_row.locator('.pm-badge')).to_have_text('1')
            expect(zoe_row.locator('.pm-row-last')).to_contain_text('hi, it is Zoe')
            expect(zoe_row.locator('.chat-avatar')).to_have_attribute('data-ring', '1')
            expect(rail.locator('.pm-rail-badge')).to_have_text('1')
            shot(page, 'pm-4-unread')
            zoe_row.click()
            expect(chat.locator('.pm-log .pm-bubble').last).to_have_text('hi, it is Zoe, I opened your link')
            wait_js(page, '() => pmUnreadTotal(pmState.data) === 0')
            expect(rail.locator('.pm-rail-badge')).to_have_count(0)
            out['invite'] = 'a second copy opened the link; her message was counted on the rail and in the list, and read when opened'

            # --- Block, unblock, and the goodbye of a conversation.
            chat.locator('[data-pm-menu]').click()
            chat.locator('[data-pm-action="block"]').click()
            expect(chat.locator('.pm-blocked')).to_contain_text('Blocked')
            expect(chat.locator('.pm-input')).to_be_disabled()
            chat.locator('[data-pm-menu]').click()
            chat.locator('[data-pm-action="block"]').click()
            expect(chat.locator('.pm-blocked')).to_have_count(0)
            expect(chat.locator('.pm-input')).to_be_enabled()
            chat.locator('[data-pm-menu]').click()
            chat.locator('[data-pm-action="remove"]').click()
            expect(chat.locator('[data-pm-friend]')).to_have_count(1)
            expect(chat.locator('.pm-empty')).to_be_visible()
            out['moderation'] = 'block and unblock keep the conversation; deletion removes it from this computer'

            # --- A reload: the conversations stay, the private mode does not; Greek.
            page.goto(server.origin + '/#' + server.secret + ':el')
            page.reload()
            list_view(page)
            page.locator('#chat').click()
            chat = page.locator('.chat-root')
            expect(chat.locator('.pm-side')).to_be_hidden()
            expect(chat.locator('.chat-server.pm')).to_have_attribute('aria-label', 'Ιδιωτικά μηνύματα')
            chat.locator('.chat-server.pm').click()
            expect(chat.locator('[data-pm-friend]')).to_have_count(1)
            chat.locator('[data-pm-friend]').click()
            expect(chat.locator('.pm-who-sub')).to_contain_text('Κρυπτογραφημένο από άκρο σε άκρο')
            expect(chat.locator('.pm-log .pm-bubble').first).to_contain_text('I am not a person')  # what was said stays as it was said
            expect(chat.locator('.pm-note')).to_contain_text('δεν είναι ακόμη συνδεδεμένο')
            shot(page, 'pm-5-greek')
            chat.locator('.pm-note [data-pm-note-dismiss]').click()
            expect(chat.locator('.pm-note')).to_have_count(0)
            out['greek'] = 'the words of the area are Greek; the note can be dismissed and stays so'

            # --- Dark, and the narrow layout (the list slides over the conversation).
            page.emulate_media(color_scheme='dark')
            page.wait_for_timeout(500)  # the colours change over a moment
            shot(page, 'pm-6-dark')
            page.emulate_media(color_scheme='light')
            page.wait_for_timeout(300)
            page.set_viewport_size({'width': 560, 'height': 860})
            chat = page.locator('.chat-root')
            expect(chat.locator('.pm-side')).to_be_hidden()
            expect(chat.locator('.pm-head .chat-side-toggle')).to_be_visible()
            chat.locator('.pm-head .chat-side-toggle').click()
            expect(chat.locator('.pm-side')).to_be_visible()
            page.wait_for_timeout(400)  # the list slides in
            shot(page, 'pm-7-narrow-list')
            chat.locator('[data-pm-friend]').click()
            expect(chat.locator('.pm-side')).to_be_hidden()
            expect(chat.locator('.pm-input')).to_be_visible()
            page.wait_for_timeout(400)
            shot(page, 'pm-8-narrow-chat')
            out['narrow'] = 'the list slides over the conversation and closes when one is chosen'

            # --- Despina's goodbye (and what it leaves).
            page.set_viewport_size({'width': 1440, 'height': 900})
            # D430: the pointer rests where the narrow list's row was, which is now over a course of the pinned course list (D426):
            # its card opens after SHELL_CARD_DELAY over the side list and stays while the pointer is on it, so a slow runner's
            # click met the card. The pointer is taken away first, as a person's would be, and the card is let close.
            page.mouse.move(1400, 890)
            expect(page.locator('#k-card')).to_be_hidden()
            chat.locator('.pm-side [data-pm-rehearse="on"]').click()
            expect(chat.locator('[data-pm-friend]')).to_have_count(0)
            expect(chat.locator('.pm-empty')).to_be_visible()

            require(not errors, 'no page error: %r' % errors)
            require(not foreign, 'no request outside DesMou: %r' % foreign)
            require(asked and all(method == 'POST' for method, _ in asked), 'the page only POSTs to /api/pm/: %r' % sorted({m for m, _ in asked}))
            out['requests'] = '%d POSTs to /api/pm/, none anywhere else' % len(asked)
        finally:
            zoe_chat.close()
            context.close()


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    out = {}
    with tempfile.TemporaryDirectory(prefix='desmou-pm-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        browser = launch_engine(playwright)
        try:
            run(browser, root, out)
        finally:
            browser.close()
    print(json.dumps({'pm_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'none (second copies in temporary folders; the transport is a file)', **out}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
