"""Developer-only Chromium acceptance of the chat between two DesMou copies on one network
(USER D200, threat model D202), headless, on the synthetic seeded snapshot.

Two real DesMou servers, each with its own data root, run in this process; their local-network
nodes beacon to each other on 127.0.0.1 (each with its own discovery port) and serve on
127.0.0.1 only. Two pages, one per copy: each person turns the connection on from the chat (the
dialog says what it means); a message written in one copy appears in the other without a reload;
a pseudonym change and a deletion travel too; Block in the second copy hides the first person's
messages and Unblock brings them back. The pages make no request outside their own DesMou.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import socket
import tempfile
import time
from contextlib import ExitStack
from urllib.parse import urlsplit

from tools.browser_e2e import require, running_server


def free_udp_port():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def open_page(browser, server, foreign, errors):
    from playwright.sync_api import expect
    context = browser.new_context(viewport={'width': 1300, 'height': 860}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(15000)
    origin = urlsplit(server.origin)
    page.on('request', lambda r: foreign.append(r.url[:40]) if (urlsplit(r.url).scheme, urlsplit(r.url).netloc) != (origin.scheme, origin.netloc) else None)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(server.origin + '/#' + server.secret + ':en')
    expect(page.locator('#state')).to_have_text('Local cache loaded')
    page.locator('#chat').click()
    return context, page, page.locator('.chat-root')


def connect(page, chat):
    from playwright.sync_api import expect
    chip = chat.locator('[data-chat-lan]')
    expect(chip).to_have_attribute('data-chat-lan', 'off')
    chip.click()
    dialog = page.locator('dialog.chat-dialog[open]')
    expect(dialog).to_contain_text('no server, no account')
    expect(dialog).to_contain_text('sees that this computer runs DesMou')
    dialog.locator('[data-chat-lan-yes]').click()
    expect(chip).to_have_attribute('data-chat-lan', 'on')
    expect(chat.locator('.chat-me-sub')).to_contain_text('On this network')


def run(browser, roots, out):
    from playwright.sync_api import expect
    ports = free_udp_port(), free_udp_port()
    foreign, errors = [], []
    with ExitStack() as stack:
        servers = [stack.enter_context(running_server(root)) for root in roots]
        for i, server in enumerate(servers):
            server.chat.lan_options = {'port': ports[i], 'targets': [('127.0.0.1', ports[1 - i])], 'interval': 0.5,
                                       'round_every': 0.5, 'bind_host': '127.0.0.1'}
            stack.callback(server.chat.shutdown)
        ctx_a, page_a, chat_a = open_page(browser, servers[0], foreign, errors)
        ctx_b, page_b, chat_b = open_page(browser, servers[1], foreign, errors)
        stack.callback(ctx_a.close)
        stack.callback(ctx_b.close)
        # A writes before anyone is connected: it stays local until both connect.
        box_a = chat_a.locator('.chat-input')
        box_a.fill('Hello from copy **A**')
        box_a.press('Enter')
        expect(chat_a.locator('.chat-msg')).to_have_count(1)
        chat_a.locator('[data-chat-profile]').click()
        dialog = page_a.locator('dialog.chat-dialog[open]')
        require(dialog.locator('.chat-key-code').inner_text().count(' ') == 3, 'the key fingerprint is shown')
        dialog.locator('[data-chat-field="pseudonym"]').fill('Alpha')
        dialog.locator('.chat-primary').click()
        time.sleep(1)
        expect(chat_b.locator('.chat-msg')).to_have_count(0)
        connect(page_a, chat_a)
        connect(page_b, chat_b)
        start = time.perf_counter()
        expect(chat_b.locator('.chat-msg')).to_have_count(1, timeout=20000)
        out['first_message_ms'] = round((time.perf_counter() - start) * 1000)
        expect(chat_b.locator('.chat-msg .chat-body strong')).to_have_text('A')
        expect(chat_b.locator('.chat-msg .chat-author').first).to_have_text('Alpha')
        expect(chat_a.locator('[data-chat-lan]')).to_have_text('Network · 1', timeout=20000)
        # B answers; A sees it without a reload.
        box_b = chat_b.locator('.chat-input')
        box_b.fill('Hi Alpha, from B')
        box_b.press('Enter')
        expect(chat_a.locator('.chat-msg')).to_have_count(2, timeout=20000)
        # A pseudonym change travels.
        chat_a.locator('.chat-me-who').click()
        dialog = page_a.locator('dialog.chat-dialog[open]')
        dialog.locator('[data-chat-field="pseudonym"]').fill('Alpha Renamed')
        dialog.locator('.chat-primary').click()
        expect(chat_b.locator('.chat-msg .chat-author', has_text='Alpha Renamed')).to_have_count(1, timeout=20000)
        # Block in B hides A, Unblock brings A back.
        first = chat_b.locator('.chat-msg').first
        first.hover()
        first.locator('.chat-tools button[aria-label="Block"]').click()
        page_b.locator('dialog.chat-dialog[open] [data-chat-block-yes]').click()
        expect(chat_b.locator('.chat-msg')).to_have_count(1)
        expect(chat_b.locator('.chat-msg .chat-body')).to_have_text('Hi Alpha, from B')
        chat_b.locator('[data-chat-profile]').click()
        dialog = page_b.locator('dialog.chat-dialog[open]')
        expect(dialog.locator('[data-chat-blocked] .chat-blocked-row')).to_have_count(1)
        dialog.locator('[data-chat-blocked] .chat-blocked-row button').click()
        expect(dialog.locator('[data-chat-blocked]')).to_contain_text('None.')
        page_b.keyboard.press('Escape')
        expect(chat_b.locator('.chat-msg')).to_have_count(2, timeout=20000)
        # A deletion travels.
        mine = chat_a.locator('.chat-msg').first
        mine.hover()
        mine.locator('.chat-tools button[aria-label="Delete"]').click()
        mine.locator('.chat-confirm .chat-danger').click()
        expect(chat_b.locator('.chat-msg')).to_have_count(1, timeout=20000)
        # Disconnect: the chip says so and the node stops.
        chat_b.locator('[data-chat-lan]').click()
        page_b.locator('dialog.chat-dialog[open] [data-chat-lan-off]').click()
        expect(chat_b.locator('[data-chat-lan]')).to_have_attribute('data-chat-lan', 'off')
        require(servers[1].chat.lan is None, 'the node stopped')
        require(not foreign, 'no request outside DesMou: %r' % foreign[:3])
        require(not errors, 'no page error: %r' % errors[:3])
        out.update(events_a=servers[0].chat.state()['events'], events_b=servers[1].chat.state()['events'])


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    out = {}
    with tempfile.TemporaryDirectory(prefix='desmou-chat-lan-a-') as a, tempfile.TemporaryDirectory(prefix='desmou-chat-lan-b-') as b, \
            sync_playwright() as playwright, offline_public_sources():
        seed(a)
        seed(b)
        browser = launch_engine(playwright)
        try:
            run(browser, (a, b), out)
        finally:
            browser.close()
    print(json.dumps({'chat_lan_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': '127.0.0.1 only (two copies)', **out}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
