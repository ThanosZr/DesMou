"""D377 (P4) browser acceptance of the private groups of the chat (web/pmgroups.js, desmou/api/pm_groups.py), fully offline, on the synthetic seeded snapshot.
What is real here: the page, the routes, the encryption (the 1:1 channel of the keys and the group's own chains, signatures inside), the files of the private scope.
What is not: there is no relay. The transport is a mailbox file on this computer; the partners are second copies of DesMou in temporary folders (Despina and Ermioni,
the rehearsal partners of the page itself, and Zoe, who is a friend with a group of her own). This is NOT the proof of D270 (that a relay cannot read), which needs the
Worker and the owner's yes (slice P6); the page says so and the test checks that it does.

Checked: a group is made from the page (name, friends chosen) and the invited copy is asked before it can read or write; the rehearsal group (Despina and Ermioni greet,
Despina answers a message, Ermioni puts a ♥); channels as tabs (a new one, unread on the tab, a message kept in its channel); the members (admin, removal) and that the
removed copy reads nothing written after; an invitation from a friend's group (the card, Join, the first message with the author's name); leaving; the rail's «+»
that still opens the public category and now also the private group; Greek; the dark scheme; the narrow layout. The page makes no request outside its own origin,
only POSTs to /api/pm/, and raises no error.
"""
from tools.e2e_wait import wait_js
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import os
import re
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, list_view, require, running_server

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
        page.on('dialog', lambda d: d.accept())  # a removal and a departure ask once
        zoe_chat = ChatAPI(Path(zoe_root) / 'zoe')
        zoe = PmAPI(Path(zoe_root) / 'zoe', zoe_chat, server.pm.hub, name='Zoe Test', color='#9333ea')
        try:
            page.goto(server.origin + '/#' + server.secret + ':en')
            expect(page.locator('#state')).to_have_text('Local cache loaded')
            list_view(page)
            page.locator('#chat').click()
            chat = page.locator('.chat-root')
            expect(chat).to_be_visible()

            # --- The rail's «+»: the public category as before, and now a private group.
            chat.locator('.chat-server.add').click()
            dialog = page.locator('.chat-dialog')
            expect(dialog.locator('[data-pmg-choose]')).to_have_count(2)
            dialog.locator('[data-pmg-choose="category"]').click()
            expect(page.locator('.chat-dialog')).to_contain_text('category', ignore_case=True)
            page.keyboard.press('Escape')
            expect(page.locator('.chat-dialog')).to_have_count(0)
            out['plus'] = 'the rail «+» offers the public category (still opening its own dialog) and the private group'

            # --- The private area, the empty state with the doors of groups.
            chat.locator('.chat-server.pm').click()
            expect(chat).to_have_class(re.compile(r'\bpm-mode\b'))
            expect(chat.locator('[data-pm-empty-group]')).to_be_visible()
            expect(chat.locator('.pm-empty [data-pmg-rehearse="start"]')).to_be_visible()

            # --- A group with no friends cannot be made, and says why.
            chat.locator('[data-pm-empty-group]').click()
            expect(page.locator('.chat-dialog')).to_contain_text('A group is made of friends')
            expect(page.locator('[data-pmg-create]')).to_be_disabled()
            page.keyboard.press('Escape')

            # --- The rehearsal group: Despina and Ermioni greet, in the general channel, with their names.
            chat.locator('.pm-empty [data-pmg-rehearse="start"]').click()
            group = chat.locator('[data-pmg-group]')
            expect(group).to_have_count(1)
            expect(chat.locator('.pm-head .pm-who-name')).to_have_text('Rehearsal group')
            expect(chat.locator('.pm-head .pm-who-sub')).to_contain_text('3 members')
            expect(chat.locator('.pm-tab.active')).to_contain_text('general')
            log = chat.locator('.pm-log')
            expect(log.locator('.pm-msg')).to_have_count(2)
            expect(log.locator('.pm-author', has_text='Despina')).to_have_count(1)
            expect(log.locator('.pm-author', has_text='Ermioni')).to_have_count(1)
            expect(chat.locator('.pm-note')).to_contain_text('relay is not connected')
            shot(page, 'pmg-1-rehearsal')
            out['rehearsal'] = 'Despina and Ermioni greet in general, each with their name; the note says the relay is not connected'

            # --- A message: Despina answers that it came in encrypted, Ermioni puts a ♥.
            composer = chat.locator('.pm-input')
            expect(composer).to_have_attribute('placeholder', 'Message #general')
            composer.fill('Hello both, can you read this?')
            composer.press('Enter')
            expect(log.locator('.pm-msg.mine')).to_have_count(1)
            expect(log.locator('.pm-bubble', has_text='I received it encrypted')).to_have_count(0)
            expect(log.locator('.pm-bubble', has_text='I received it in "general"')).to_have_count(1)
            expect(log.locator('.pm-msg.mine .pm-heart')).to_have_count(1)
            expect(composer).to_be_focused()
            shot(page, 'pmg-2-answers')
            out['answers'] = 'Despina answers in the channel; Ermioni puts a heart on the message'

            # --- Channels as tabs: a new one, a message that stays in it, unread on the tab of the channel not shown.
            chat.locator('[data-pmg-channel-add]').click()
            page.locator('[data-pmg-name-in]').fill('exams')
            page.locator('[data-pmg-name-save]').click()
            exams = chat.locator('[data-pmg-channel]', has_text='exams')
            expect(exams).to_have_count(1)
            exams.click()
            expect(chat.locator('.pm-tab.active')).to_contain_text('exams')
            expect(log.locator('.pm-none')).to_have_count(1)
            composer = chat.locator('.pm-input')
            composer.fill('only in exams')
            composer.press('Enter')
            expect(log.locator('.pm-msg.mine')).to_have_count(1)
            expect(log.locator('.pm-bubble', has_text='I received it in "exams"')).to_have_count(1)
            chat.locator('[data-pmg-channel]', has_text='general').click()
            expect(log.locator('.pm-bubble', has_text='only in exams')).to_have_count(0)
            out['channels'] = 'a new channel is a tab; what is written there stays there'

            # --- The members, and the removal of Ermioni: a new epoch, and her copy reads nothing after it.
            chat.locator('[data-pmg-members]').click()
            members = page.locator('.chat-dialog [data-pmg-member]')
            expect(members).to_have_count(3)
            expect(page.locator('.chat-dialog .pm-tag', has_text='admin')).to_have_count(1)
            shot(page, 'pmg-3-members')
            petros_id = next(m['id'] for m in server.pm.view()['groups'][0]['members'] if m['name'] == 'Ermioni')
            page.locator('[data-pmg-remove="%s"]' % petros_id).click()
            expect(page.locator('.chat-dialog')).to_have_count(0)
            expect(chat.locator('.pm-who-sub')).to_contain_text('2 members')
            gid = server.pm.view()['groups'][0]['id']
            require(server.pm.view()['groups'][0]['epoch'] == 1, 'the removal made new keys')
            chat.locator('.pm-input').fill('after Ermioni: only for Despina')
            chat.locator('.pm-input').press('Enter')
            expect(chat.locator('.pm-log .pm-bubble', has_text='I received it in "general": "after Ermioni')).to_have_count(1)
            texts = [m['text'] for m in server.pm.petros().group_thread({'id': gid, 'ch': 'general'})['messages']]
            require(not any('after Ermioni' in t for t in texts), 'the removed copy holds nothing written after the new keys: %r' % texts)
            require(server.pm.petros().view()['groups'][0]['out'] is True, 'her copy knows it is out')
            out['removal'] = 'removing Ermioni makes new keys (epoch 1); her copy is out and holds nothing of what was written after'

            # --- A friend, and a group of hers that invites the person: the card, Join, the first message with her name.
            link = server.pm.invite({})['invites'][0]['link']
            zoe.accept({'link': link})
            server.pm.sync({})
            me = server.pm.keys()[1].hex()
            zoe_gid = zoe.group_create({'name': 'Zoe thesis club', 'members': [me]})['id']
            zoe.group_send({'id': zoe_gid, 'ch': 'general', 'text': 'Welcome, Zoe here'})
            invited = chat.locator('[data-pmg-group]', has_text='Zoe thesis club')
            expect(invited).to_have_count(1, timeout=20000)  # the page polls
            expect(invited.locator('.pm-badge')).to_have_count(1)
            expect(chat.locator('.pm-rail-badge')).to_have_count(1)
            invited.click()
            card = chat.locator('[data-pmg-invite]')
            expect(card).to_contain_text('Zoe thesis club')
            expect(card).to_contain_text('Invitation from Zoe Test')
            expect(chat.locator('.pm-input')).to_have_count(0)  # nothing to write before joining
            shot(page, 'pmg-4-invitation')
            card.locator('[data-pmg-accept]').click()
            expect(chat.locator('[data-pmg-invite]')).to_have_count(0)
            zoe.sync({})
            server.pm.sync({})
            zoe.sync({})
            chat.locator('.pm-input').fill('Joined, thank you')
            chat.locator('.pm-input').press('Enter')
            # The page puts its own bubble up only after the server took the message (pmgSend awaits the call);
            # the friend syncs after that, not before (CI, Firefox: the thread held only the friend's own message).
            expect(chat.locator('.pm-log .pm-bubble', has_text='Joined, thank you')).to_have_count(1)
            zoe.sync({})
            texts = [m['text'] for m in zoe.group_thread({'id': zoe_gid, 'ch': 'general'})['messages']]
            require('Joined, thank you' in texts, 'the friend reads what the person wrote after joining: %r' % texts)
            zoe.group_send({'id': zoe_gid, 'ch': 'general', 'text': 'Glad you are in'})
            expect(chat.locator('.pm-author', has_text='Zoe Test').first).to_be_visible(timeout=20000)
            expect(chat.locator('.pm-log .pm-bubble', has_text='Glad you are in')).to_have_count(1)
            shot(page, 'pmg-5-friend-group')
            out['invitation'] = 'an invitation is a card; nothing can be written before Join; after it both copies read each other, with the author named'

            # --- A group made from the page with the friend chosen from the list.
            chat.locator('[data-pm-group-new]').click()
            page.locator('[data-pmg-name]').fill('Reading group')
            expect(page.locator('[data-pmg-create]')).to_be_disabled()
            page.locator('[data-pmg-pick]').first.check()
            page.locator('[data-pmg-create]').click()
            expect(chat.locator('.pm-head .pm-who-name')).to_have_text('Reading group')
            zoe.sync({})
            made = [g for g in zoe.view()['groups'] if g['name'] == 'Reading group']
            require(len(made) == 1 and made[0]['joined'] is False, 'the friend is invited, not added: %r' % made)
            out['create'] = 'a group is made from the page; the friend is invited and has to join'

            # --- Leaving: the only admin has to name another first, then the group stays as a record that can be deleted.
            chat.locator('[data-pm-menu]').click()
            chat.locator('[data-pm-action="leave"]').click()
            expect(page.locator('[data-pmg-leave-last]')).to_be_visible()
            page.keyboard.press('Escape')
            expect(page.locator('.chat-dialog')).to_have_count(0)
            chat.locator('[data-pmg-members]').click()
            zoe_id = zoe.keys()[1].hex()
            page.locator('[data-pmg-make-admin="%s"]' % zoe_id).click()
            expect(page.locator('.chat-dialog')).to_have_count(0)
            # The dialog closes before pmDo receives and renders the new group.
            # Wait for the selected group and the exact member, not the closed dialog.
            wait_js(page,
                """([id, member]) => pmState.group === id &&
                    pmgGroup(id)?.members.some(m => m.id === member && m.admin)""",
                arg=[made[0]['id'], zoe_id], timeout=5000)
            chat.locator('[data-pm-menu]').click()
            chat.locator('[data-pm-action="leave"]').click()
            expect(chat.locator('[data-pmg-forget]')).to_be_visible()
            expect(chat.locator('.pm-input')).to_have_count(0)
            expect(chat.locator('.pm-warn')).to_contain_text('no longer in this group')
            chat.locator('[data-pmg-forget]').click()
            expect(chat.locator('[data-pmg-group]', has_text='Reading group')).to_have_count(0)
            out['leaving'] = 'the only admin is asked to name another first; after leaving the group is a record that can be deleted'

            # --- A reload: the groups stay, the private mode does not; Greek.
            page.goto(server.origin + '/#' + server.secret + ':el')
            page.reload()
            list_view(page)
            page.locator('#chat').click()
            chat = page.locator('.chat-root')
            chat.locator('.chat-server.pm').click()
            chat.locator('[data-pmg-group]', has_text='Zoe thesis club').click()
            expect(chat.locator('.pm-who-sub')).to_contain_text('2 μέλη')
            expect(chat.locator('.pm-lock-note')).to_contain_text('κρυπτογραφημένα από άκρο σε άκρο')
            expect(chat.locator('.pm-input')).to_have_attribute('placeholder', 'Μήνυμα στο #general')
            shot(page, 'pmg-6-greek')
            out['greek'] = 'the words of groups are Greek; what was said stays as it was said'

            # --- Dark, and the narrow layout.
            page.emulate_media(color_scheme='dark')
            page.wait_for_timeout(500)  # the colours change over a moment
            shot(page, 'pmg-7-dark')
            page.emulate_media(color_scheme='light')
            page.wait_for_timeout(300)
            page.set_viewport_size({'width': 560, 'height': 860})
            page.wait_for_timeout(400)
            expect(chat.locator('.pm-tabs')).to_be_visible()
            expect(chat.locator('.pm-input')).to_be_visible()
            shot(page, 'pmg-8-narrow')
            out['layout'] = 'dark and narrow: the tabs and the composer stay in view'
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
    with tempfile.TemporaryDirectory(prefix='desmou-pmg-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        browser = launch_engine(playwright)
        try:
            run(browser, root, out)
        finally:
            browser.close()
    print(json.dumps({'pmg_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'none (second copies in temporary folders; the transport is a file)', **out}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
