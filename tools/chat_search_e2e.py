"""D356 browser acceptance of the search in the chat (plan C, step 1), fully offline, on the synthetic seeded snapshot: the search of the
chat's head, with its highlight, the limit to the channel and the jump to a message that is older than the page the chat holds; the
«Messages» group of Ctrl+K; a second pseudonym, Elena, who is a second DesMou copy whose signed events reach the first as a transport
carries them (`raw_events`, `model.parse(verify=True)`, `merge`: the same as tools/social_e2e.py). The search is a read of the fold in
memory: it must make no event, and the page must make no request outside its own origin and raise no error. The owner's relay Worker and
the chat protocol are not touched.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, list_view, require, running_server
from tools.e2e_wait import wait_js  # D130: no eval in the page (strict CSP)
from tools.social_e2e import sync

FILLER = 90  # Elena's messages in the channel: more than one page of 60, so that the first one is not in the page the chat holds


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

            # --- The data, through the real routes: Elena's long thread of messages in a channel made here (the first one is the old one we look for),
            # and one message of the person's own in General, with capitals and accents.
            elena.op({'kind': 'profile.set', 'body': {'name': 'Elena', 'color': model.COLORS[0]}})
            me = server.chat.state()['me']
            channel = server.chat.op({'kind': 'channel.create', 'body': {'cat': model.GENERAL, 'name': 'projects', 'topic': None}})['id']
            sync(server.chat, elena)
            old = elena.op({'kind': 'msg.post', 'body': {'ch': channel, 'text': 'η ολοκλήρωση κατά παράγοντες είναι στο φυλλάδιο 3', 'reply': None}})['id']
            for i in range(FILLER - 1):
                elena.op({'kind': 'msg.post', 'body': {'ch': channel, 'text': 'filler message %d about nothing' % i, 'reply': None}})
            mine = server.chat.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'Η ΟΛΟΚΛΉΡΩΣΗ είναι εύκολη', 'reply': None}})['id']
            sync(server.chat, elena)
            events = server.chat.state()['events']

            page.locator('#chat').click()
            chat = page.locator('.chat-root')
            page.evaluate('() => chatLoadNow()')
            chat.locator('[data-ch="ch:general"] .chat-ch').click()
            expect(chat.locator('.chat-title-name')).to_have_text('general')
            require(page.evaluate('ch => !chat.messages.has(ch)', channel), 'the channel is not loaded yet')

            # --- The search of the head: capitals and accents do not matter, the words are marked, every channel is searched.
            chat.locator('[data-chat-find]').click()
            dialog = page.locator('dialog.chat-dialog[open]')
            expect(dialog.locator('.chat-muted').first).to_contain_text('Accents and capitals do not matter')
            box = dialog.locator('[data-chat-search=query]')
            expect(box).to_be_focused()
            box.fill('ΟΛΟΚΛΗΡΩΣΗ')
            hits = dialog.locator('.chat-hit')
            expect(hits).to_have_count(2)
            expect(hits.first).to_contain_text('Η ΟΛΟΚΛΉΡΩΣΗ είναι εύκολη')  # the newest first
            expect(hits.nth(1)).to_contain_text('φυλλάδιο 3')
            expect(hits.first.locator('mark')).to_have_text('ΟΛΟΚΛΉΡΩΣΗ')
            expect(hits.nth(1).locator('mark')).to_have_text('ολοκλήρωση')
            expect(hits.nth(1)).to_contain_text('Elena')
            expect(hits.nth(1)).to_contain_text('projects')
            out['marks'] = 'accents and capitals folded, the original letters marked'

            # --- The limit to this channel (General) leaves one hit; with no word there is the hint; a word nobody wrote says so.
            dialog.locator('[data-chat-search=here]').check()
            expect(hits).to_have_count(1)
            expect(hits.first).to_contain_text('ΟΛΟΚΛΉΡΩΣΗ')
            dialog.locator('[data-chat-search=here]').uncheck()
            expect(hits).to_have_count(2)
            box.fill('zzzqqq')
            expect(dialog.locator('.chat-muted').first).to_have_text('No message found.')
            box.fill('')
            expect(dialog.locator('.chat-muted').first).to_contain_text('Type words')

            # --- Her name is a word too (Discord's «from:»): fifty hits and a note that there are more.
            box.fill('elena')
            expect(hits).to_have_count(50)
            expect(dialog.locator('.chat-muted').last).to_contain_text('The 50 newest are shown')
            box.fill('elena filler')
            expect(hits).to_have_count(50)
            box.fill('ΟΛΟΚΛΗΡΩΣΗ elena')
            expect(hits).to_have_count(1)  # both words: only her message
            expect(hits.first).to_contain_text('φυλλάδιο 3')

            # --- To a message older than the page: the chat opens its channel, reads older pages until it is there, and the message flashes.
            hits.first.locator('[data-chat-hit-open]').click()
            expect(page.locator('dialog.chat-dialog[open]')).to_have_count(0)
            expect(chat.locator('.chat-title-name')).to_have_text('projects')
            flash = chat.locator('.chat-msg.flash')
            expect(flash).to_have_count(1)
            expect(flash).to_contain_text('φυλλάδιο 3')
            require(page.evaluate('([ch, id]) => chat.messages.get(ch).items.some(m => m.id === id) && chat.messages.get(ch).items.length >= %d' % FILLER, [channel, old]),
                    'older pages were read until the message was in the page')
            out['jump_to_an_old_message'] = 'older pages read, the message flashes in its channel'

            # --- Ctrl+K: the «Messages» group, after a short pause; a click opens the chat at the message.
            chat.locator('[data-ch="ch:general"] .chat-ch').click()
            expect(chat.locator('.chat-title-name')).to_have_text('general')
            page.keyboard.press('Control+k')
            palette = page.locator('#discovery-dialog[open]')
            expect(palette).to_be_visible()
            palette.locator('#discovery-query').fill('ολοκληρωση')
            group = palette.locator('#discovery-results [data-kind=message]')
            expect(group).to_have_count(2)
            expect(group.first).to_contain_text('ΟΛΟΚΛΉΡΩΣΗ')
            expect(group.first.locator('mark')).to_have_count(1)
            expect(palette.locator('#discovery-none')).to_have_count(0)
            palette.locator('#discovery-filter').select_option('message')
            expect(group).to_have_count(2)
            expect(palette.locator('#discovery-results [data-kind=course], #discovery-results [data-kind=guide]')).to_have_count(0)
            group.nth(1).click()
            expect(palette).to_be_hidden()
            expect(chat.locator('.chat-title-name')).to_have_text('projects')
            expect(chat.locator('.chat-msg.flash')).to_contain_text('φυλλάδιο 3')
            # Words that are nowhere in the chat but in a course: the other groups stay, no «Messages» group, and the filter says so.
            page.keyboard.press('Control+k')
            palette.locator('#discovery-filter').select_option('all')
            palette.locator('#discovery-query').fill('zzzqqq')
            expect(palette.locator('#discovery-none')).to_be_visible()
            expect(palette.locator('#discovery-results [data-kind=message]')).to_have_count(0)
            palette.locator('#discovery-filter').select_option('message')
            expect(palette.locator('#discovery-results')).to_contain_text('No message found.')
            page.keyboard.press('Escape')
            expect(palette).to_be_hidden()
            out['ctrl_k'] = 'Messages group, filter, jump, nothing found'

            # --- A blocked pseudonym is not found; unblocked, it is again.
            server.chat.set_prefs({'blocked': [elena.prefs()['author']]})
            chat.locator('[data-chat-find]').click()
            dialog = page.locator('dialog.chat-dialog[open]')
            dialog.locator('[data-chat-search=query]').fill('ολοκληρωση')
            expect(dialog.locator('.chat-hit')).to_have_count(1)
            expect(dialog.locator('.chat-hit')).to_contain_text('ΟΛΟΚΛΉΡΩΣΗ είναι εύκολη')
            server.chat.set_prefs({'blocked': []})
            dialog.locator('[data-chat-search=query]').fill('ολοκληρωση ')  # asked again
            dialog.locator('[data-chat-search=query]').press('Enter')
            expect(dialog.locator('.chat-hit')).to_have_count(2)
            page.keyboard.press('Escape')
            expect(page.locator('dialog.chat-dialog[open]')).to_have_count(0)
            out['blocked'] = 'left out, found again when unblocked'

            # C5 — the regular Navigator also opens a matching message by id.
            page.locator('#navigator').click()
            query = page.locator('#navigator-input')
            query.fill('βρες στο chat ολοκληρωση φυλλαδιο')
            query.press('Enter')
            hit = page.locator('.navigator-a[data-intent="chat_messages"] .navigator-item')
            expect(hit).to_have_count(1)
            expect(hit).to_contain_text('Elena')
            expect(hit.locator('mark')).to_have_count(2)
            hit.locator('button').click()
            expect(chat.locator('.chat-title-name')).to_have_text('projects')
            expect(chat.locator('.chat-msg.flash')).to_contain_text('φυλλάδιο 3')
            out['navigator'] = 'two accented matches and an exact jump'

            # --- Looking made nothing: no event, the other copy has nothing new, and the page asked nothing of anyone else.
            require(server.chat.state()['events'] == events, 'the searches made no event: %r vs %r' % (server.chat.state()['events'], events))
            require(mine and me['author'], 'ids')
            require(not errors, 'browser errors %r' % errors[:3])
            require(not foreign, 'requests outside the page\'s origin: %r' % foreign[:3])
        finally:
            context.close()
            elena.shutdown()


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    out = {}
    with tempfile.TemporaryDirectory(prefix='desmou-chat-search-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        browser = launch_engine(playwright)
        try:
            run(browser, root, out)
        finally:
            browser.close()
    print(json.dumps({'chat_search_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'none (a second copy in a temporary folder)', **out}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
