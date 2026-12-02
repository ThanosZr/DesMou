"""Developer-only Chromium acceptance of the chat through the internet relay (USER D204, threat
model D205), headless, without Cloudflare: the Worker's own code runs in Node with an in-memory
store (relay/desmou-chat/dev/local.js), on 127.0.0.1.

Two DesMou copies with their own data roots and no local-network connection: each person turns
"Through the internet" on from the chat (the dialog says what it means); a message written in one
copy appears in the other without a reload, and so does a pseudonym change; a channel made in one
copy reaches the other without its tools there, and the other copy cannot rename it (D211);
Disconnect stops the client. The pages make no request outside their own DesMou (the relay is called by DesMou's
backend, never by the page).
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time
from contextlib import ExitStack

from tools.browser_e2e import require, running_server
from tools.chat_lan_e2e import open_page

RELAY = Path(__file__).resolve().parents[1] / 'relay' / 'desmou-chat'


def connect(page, chat):
    from playwright.sync_api import expect
    chip = chat.locator('[data-chat-relay]')
    expect(chip).to_have_attribute('data-chat-relay', 'off')
    chip.click()
    dialog = page.locator('dialog.chat-dialog[open]')
    expect(dialog).to_contain_text('It is a public chat')
    expect(dialog).to_contain_text('127.0.0.1')
    dialog.locator('[data-chat-relay-yes]').click()
    expect(chip).to_have_attribute('data-chat-relay', 'on')
    expect(chat.locator('.chat-me-sub')).to_contain_text('Through the internet')


def run(browser, roots, url, out):
    from playwright.sync_api import expect
    foreign, errors = [], []
    with ExitStack() as stack:
        servers = [stack.enter_context(running_server(root)) for root in roots]
        for server in servers:
            server.chat.relay_options = {'interval': 0.5}
            stack.callback(server.chat.shutdown)
        ctx_a, page_a, chat_a = open_page(browser, servers[0], foreign, errors)
        ctx_b, page_b, chat_b = open_page(browser, servers[1], foreign, errors)
        stack.callback(ctx_a.close)
        stack.callback(ctx_b.close)
        expect(chat_a.locator('[data-chat-lan]')).to_have_attribute('data-chat-lan', 'off')
        box_a = chat_a.locator('.chat-input')
        box_a.fill('Hello from another town')
        box_a.press('Enter')
        connect(page_a, chat_a)
        connect(page_b, chat_b)
        start = time.perf_counter()
        expect(chat_b.locator('.chat-msg')).to_have_count(1, timeout=20000)
        out['first_message_ms'] = round((time.perf_counter() - start) * 1000)
        expect(chat_b.locator('.chat-msg .chat-body')).to_have_text('Hello from another town')
        box_b = chat_b.locator('.chat-input')
        box_b.fill('Hi, from far away')
        box_b.press('Enter')
        expect(chat_a.locator('.chat-msg')).to_have_count(2, timeout=20000)
        chat_a.locator('.chat-me-who').click()
        dialog = page_a.locator('dialog.chat-dialog[open]')
        dialog.locator('[data-chat-field="pseudonym"]').fill('Remote Alpha')
        dialog.locator('.chat-primary').click()
        expect(chat_b.locator('.chat-msg .chat-author', has_text='Remote Alpha')).to_have_count(1, timeout=20000)
        # D211: A's channel reaches B with no tools there; B's own signed rename of it is refused.
        chat_a.locator('[data-chat-menu]').click()
        chat_a.locator('[data-chat-action="create-channel"]').click()
        dialog = page_a.locator('dialog.chat-dialog[open]')
        dialog.locator('[data-chat-field="name"]').fill('From Alpha')
        dialog.locator('.chat-primary').click()
        mine = chat_a.locator('.chat-ch-row', has_text='from-alpha')
        expect(mine.locator('.chat-gear')).to_have_count(1)
        theirs = chat_b.locator('.chat-ch-row', has_text='from-alpha')
        expect(theirs).to_have_count(1, timeout=20000)
        expect(theirs.locator('.chat-gear')).to_have_count(0)
        expect(theirs).not_to_have_attribute('draggable', 'true')
        ch = theirs.get_attribute('data-ch')
        try:
            servers[1].chat.op({'kind': 'channel.rename', 'body': {'ch': ch, 'name': 'taken'}})
            require(False, "B renamed A's channel")
        except ValueError as e:
            require(type(e).__name__ == 'Inapplicable', 'refused as inapplicable: %r' % e)
        out['channel_from_a'] = 'reached B without tools; B rename refused'
        chat_b.locator('[data-chat-relay]').click()
        page_b.locator('dialog.chat-dialog[open] [data-chat-relay-off]').click()
        # Turning it off waits for a round in progress (RelayClient.stop: at most TIMEOUT + 2 = 12 s);
        # once in the CI (run 46920237784) that took longer than the default 5 s.
        expect(chat_b.locator('[data-chat-relay]')).to_have_attribute('data-chat-relay', 'off', timeout=15000)
        require(servers[1].chat.relay is None, 'the client stopped')
        require(servers[0].chat.lan is None and servers[1].chat.lan is None, 'no local-network connection was used')
        require(not foreign, 'no request outside DesMou: %r' % foreign[:3])
        require(not errors, 'no page error: %r' % errors[:3])
        out.update(events_a=servers[0].chat.state()['events'], events_b=servers[1].chat.state()['events'])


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
        with tempfile.TemporaryDirectory(prefix='desmou-chat-relay-a-') as a, tempfile.TemporaryDirectory(prefix='desmou-chat-relay-b-') as b, \
                sync_playwright() as playwright, offline_public_sources():
            seed(a)
            seed(b)
            browser = launch_engine(playwright)
            try:
                run(browser, (a, b), url, out)
            finally:
                browser.close()
    finally:
        relay.kill()
        relay.wait()
        relay.stdout.close()
    print(json.dumps({'chat_relay_e2e': 'passed', 'relay': 'Worker code in Node, in-memory store, 127.0.0.1', **out}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
