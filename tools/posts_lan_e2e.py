"""D413, D414 (S1) browser acceptance of the private exchange on the local network: two DesMou copies, each with its own data root and its
own local transport, in this process; their LAN nodes beacon to each other on 127.0.0.1 (each with its own discovery port) and serve on
127.0.0.1 only, so the only way an envelope reaches the other copy is the LAN routes (desmou.community.pm_lan).

Two pages, one per copy. Each person turns on the chat's local network (its own dialog) and then, from the profile, «Private messages and
posts on the local network» (off by default). The invitation link is opened by the second copy (made by the backend: the private messages'
own e2e drives that dialog), and its answer crosses the LAN. The first person writes a post for the second; it appears in the second page's
«What's new · From friends» without a reload; the second puts a ♥; the first page sees the ♥ and «delivered to 1 of 1». Turning the switch
off stops the answers. The pages make no request outside their own DesMou and raise no error. Not checked: two computers on a real Wi-Fi
(the owner's step).
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import tempfile
import time
from contextlib import ExitStack
from unittest import mock
from urllib.parse import urlsplit

from desmou.community import pm_lan
from tools.browser_e2e import foreign_request, require, running_server
from tools.chat_lan_e2e import connect, free_udp_port
from tools.e2e_wait import wait_js


def open_page(browser, server, foreign, errors):
    from playwright.sync_api import expect
    context = browser.new_context(viewport={'width': 1300, 'height': 860}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(20000)
    origin = urlsplit(server.origin)
    page.on('request', lambda r: foreign.append(r.url[:40]) if foreign_request(r.url, origin) else None)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(server.origin + '/#' + server.secret + ':en')
    expect(page.locator('#state')).to_have_text('Local cache loaded')
    return context, page


def private_lan_on(page):
    from playwright.sync_api import expect
    page.locator('#profile').click()
    root = page.locator('.pp-root[data-pp-me]')
    chip = root.locator('[data-pp-lan]')
    expect(chip).to_have_attribute('data-pp-lan', 'off')
    chip.click()
    dialog = page.locator('dialog[data-pp-dialog=lan]')
    expect(dialog).to_contain_text('Only sealed envelopes go')
    expect(dialog.locator('.pp-warn')).to_have_count(0)  # the chat's local network is on already
    dialog.locator('[data-pp-lan-on]').click()
    expect(chip).to_have_attribute('data-pp-lan', 'on')
    return root


def run(browser, roots, out):
    from playwright.sync_api import expect
    ports = free_udp_port(), free_udp_port()
    foreign, errors = [], []
    with ExitStack() as stack:
        # D430: the rounds here run every 0.4 s, 25 times as often as in use (ROUND_EVERY, 10 s), both from 127.0.0.1; with the budget
        # of use (RATE questions per address in RATE_WINDOW) they alone can fill it on a slow machine, after which a round's poll is
        # refused after its tags. The budget is scaled with the rounds (the limit itself: tests/test_pm_lan.py, the flood check).
        stack.enter_context(mock.patch.object(pm_lan, 'RATE', pm_lan.RATE * 25))
        servers = [stack.enter_context(running_server(root)) for root in roots]
        for i, server in enumerate(servers):
            server.chat.lan_options = {'port': ports[i], 'targets': [('127.0.0.1', ports[1 - i])], 'interval': 0.4, 'round_every': 0.4, 'bind_host': '127.0.0.1'}
            stack.callback(server.chat.shutdown)
        ctx_a, page_a = open_page(browser, servers[0], foreign, errors)
        ctx_b, page_b = open_page(browser, servers[1], foreign, errors)
        stack.callback(ctx_a.close)
        stack.callback(ctx_b.close)
        for page in (page_a, page_b):
            page.locator('#chat').click()
            connect(page, page.locator('.chat-root'))
        root_a, root_b = private_lan_on(page_a), private_lan_on(page_b)
        out['switches'] = 'each copy: the chat’s local network, then the private exchange (off by default)'

        # The second copy opens the first one's invitation link; the answer is in its own transport only, and crosses the LAN.
        a, b = servers[0].pm, servers[1].pm
        a_id, b_id = a.keys()[1].hex(), b.keys()[1].hex()
        b.accept({'link': a.invite({})['invites'][0]['link']})
        require(b.hub.path != a.hub.path, 'two transports: nothing is shared but the LAN')
        start = time.perf_counter()
        wait_js(page_a, '() => (peopleSync(), (people.state?.friends || []).length === 1)', timeout=30000)
        out['friend_ms'] = round((time.perf_counter() - start) * 1000)
        root_a.locator('[data-pp-tab=friends]').click()
        expect(root_a.locator('[data-pp-open-friend]')).to_have_count(1)

        # A post for the second person, written in the first page.
        root_a.locator('[data-pp-new]').click()
        c = page_a.locator('dialog[data-pp-dialog=compose]')
        c.locator('[data-pp-text]').fill('Across the local network, sealed')
        c.locator('[data-pp-pick="%s"]' % b_id).check()
        expect(c.locator('.pp-quiet-text').last).to_contain_text('both open on the same network')
        c.locator('[data-pp-publish]').click()
        expect(c).to_have_count(0)
        start = time.perf_counter()
        page_b.locator('#feed').click()
        sec_b = page_b.locator('[data-pp-feed]')
        wait_js(page_b, "() => (peopleSync(), (people.posts?.posts || []).some(p => !p.mine && p.text === 'Across the local network, sealed'))", timeout=30000)
        out['post_ms'] = round((time.perf_counter() - start) * 1000)
        post = sec_b.locator('.pp-post', has_text='Across the local network, sealed')
        expect(post).to_have_count(1)
        expect(post.locator('.pp-post-aud')).to_contain_text('Shared with you')
        post.locator('[data-pp-like]').click()
        expect(post.locator('[data-pp-like]')).to_have_attribute('data-pp-like', 'on')

        # The ♥ comes back; the first page says delivered.
        page_a.locator('#feed').click()
        wait_js(page_a, "() => (peopleSync(), (people.posts?.posts || []).some(p => p.mine && p.likes?.length === 1 && p.audience?.delivered === 1))", timeout=30000)
        mine = page_a.locator('[data-pp-feed] .pp-post', has_text='Across the local network, sealed')
        expect(mine.locator('[data-pp-delivery]')).to_have_attribute('data-pp-delivery', '1/1')
        expect(mine.locator('[data-pp-likes]')).to_have_attribute('data-pp-likes', '1')
        require(a.posts_view()['lan']['fetched'] > 0 and b.posts_view()['lan']['served'] > 0, 'it went through the LAN routes')
        out['post'] = 'written in one page, read in the other without a reload, a ♥ back, «delivered to 1 of 1»'

        # Off: the routes answer 404 and nothing more arrives.
        page_b.locator('#profile').click()
        root_b.locator('[data-pp-lan]').click()
        page_b.locator('dialog[data-pp-dialog=lan] [data-pp-lan-off]').click()
        expect(root_b.locator('[data-pp-lan]')).to_have_attribute('data-pp-lan', 'off')
        require(not b.lan_on(), 'the switch is off in the backend')
        a.posts_create({'text': 'after the switch went off', 'share': None, 'media': [], 'audience': [b_id]})
        time.sleep(2.5)
        b.sync({})
        require('after the switch went off' not in [p['text'] for p in b.posts_list({'who': None})['posts']], 'nothing arrives while it is off')
        out['off'] = 'switched off: nothing more arrives'
        require(not foreign, 'no request outside DesMou: %r' % foreign[:3])
        require(not errors, 'no page error: %r' % errors[:3])
        require(a_id != b_id, 'two identities')


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    out = {}
    with tempfile.TemporaryDirectory(prefix='desmou-posts-lan-a-') as a, tempfile.TemporaryDirectory(prefix='desmou-posts-lan-b-') as b, \
            sync_playwright() as playwright, offline_public_sources():
        seed(a)
        seed(b)
        browser = launch_engine(playwright)
        try:
            run(browser, (a, b), out)
        finally:
            browser.close()
    print(json.dumps({'posts_lan_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': '127.0.0.1 only (two copies, two transports)', **out}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
