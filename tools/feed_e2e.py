"""D360–D362 browser acceptance of «What's new» (plan D), fully offline, on the synthetic seeded snapshot. A second pseudonym, Elena, is a second DesMou
copy whose signed events reach the first as a transport carries them (as in tools/social_e2e.py and tools/chat_notice_e2e.py). Checked: the view from
the rail with nothing to show (four honest empty lines, no count); a reply, a mention, the unread messages of a followed course (the follow made in the
chat, which was never opened in this window) and an exam thread: what is shown, in which order, with the words, the quoted message and the course's «N new»
and «another N»; the rail's count and its going once the person has looked (the mark is posted after a few seconds in view) while the view keeps the
highlights of the visit; the ring on an avatar (in the feed and in the chat) and its switch in Settings; a click goes to the message in the chat, a double
click is a ♥ (one reaction event, not two, and the chat is not opened); the home's three rows and «See all»; the files a later sync added, placed by the
catalogue under their course, counted, kept while the view is open and gone at the next visit; a burst of chat redraws is one question; reduced motion.
The feed makes no event of its own (the log only grows by what the test and the ♥ write), the page makes no request outside its own origin and raises no error.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import re
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, list_view, require, running_server
from tools.e2e_wait import wait_js  # D130: no eval in the page (strict CSP)
from tools.social_e2e import sync

COURSE = 'ntua-ece:course:3008'
COURSE_TITLE = 'Αριθμητική Ανάλυση'
SYNTHETIC_TITLE = 'DesMou Synthetic PDF'


def publish_more(root, names):
    """The next public sync: the synthetic PDFs' folder gains the files `names` (entries of the tree only: nothing is opened)."""
    from desmou.sync import PublicCache

    class Context:
        def checkpoint(self, progress=None):
            pass

        def commit(self, action):
            action()
    cache = PublicCache(Path(root).resolve(strict=True))  # macOS: the temporary folder is reached through a link, which the cache refuses (D362)
    old, manifest = cache.head()
    folder = next(e['path'] for e in manifest['mplas']['entries'] if e['path'].endswith('/alpha.pdf')).rsplit('/', 1)[0]
    for k, name in enumerate(names):
        manifest['mplas']['entries'].append({'path': folder + '/' + name, 'type': 'blob', 'mode': '100644', 'sha': '%040x' % (0xfeed00 + k), 'size': 10})
    return cache.publish(old, manifest, Context())


def run(browser, root, out):
    from playwright.sync_api import expect
    from desmou.api.chat import ChatAPI
    from desmou.community import chat as model
    with tempfile.TemporaryDirectory(prefix='desmou-elena-') as elena_root, running_server(root) as server:
        elena = ChatAPI(Path(elena_root) / 'elena')
        context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
        page = context.new_page()
        page.set_default_timeout(15000)
        errors, foreign, asked = [], [], []
        origin = urlsplit(server.origin)
        page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
        page.on('request', lambda r: asked.append(time.monotonic()) if r.url.endswith('/api/feed/state') else None)
        page.on('pageerror', lambda e: errors.append(str(e)))
        try:
            page.goto(server.origin + '/#' + server.secret + ':en')
            expect(page.locator('#state')).to_have_text('Local cache loaded')
            list_view(page)

            # --- Nothing yet: the view says so, four times, honestly; no count on the rail; the first look sets the mark of the files.
            page.locator('#feed').click()
            view = page.locator('.feed-view')
            expect(view).to_be_visible()
            expect(view.locator('h2')).to_contain_text('What’s new')
            expect(view.locator('.feed-empty')).to_have_count(4)
            expect(view.locator('.feed-sec').nth(3)).to_contain_text('Nothing yet')  # solutions: not before they exist
            require(page.evaluate('() => document.getElementById("feed").dataset.badge') is None, 'no count with nothing new')
            wait_js(page, '() => feed.state && feed.state.marks.snap !== null && feed.state.marks.snap === data.snapshot')
            snapshot = page.evaluate('() => data.snapshot')
            out['empty'] = 'four honest lines, no count; the first look records the snapshot'

            # --- The data, through the real routes: the person's question, a follow made in the chat (never opened here), Elena's words.
            elena.op({'kind': 'profile.set', 'body': {'name': 'Elena', 'color': model.COLORS[0]}})
            me = server.chat.state()['me']
            handle = '@%s#%s' % (me['name'], me['tag'])
            mine = server.chat.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'how do I start the first exercise?', 'reply': None}})['id']
            server.chat.set_prefs({'follow': [COURSE]})
            sync(server.chat, elena)
            thread = model.thread_channel(COURSE, 2025, 'winter-degree')
            reply = elena.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'start with the node equations', 'reply': mine}})['id']
            elena.op({'kind': 'msg.post', 'body': {'ch': 'ch:questions', 'text': 'see the notes ' + handle, 'reply': None}})
            elena.op({'kind': 'msg.post', 'body': {'ch': 'ch:questions', 'text': 'unrelated words', 'reply': None}})  # not for the person, not a course
            for text in ('course one', 'course two', 'course three'):
                elena.op({'kind': 'msg.post', 'body': {'ch': 'course:3008', 'text': text, 'reply': None}})
            elena.op({'kind': 'msg.post', 'body': {'ch': thread, 'text': 'the thread of the exam', 'reply': None}})
            sync(server.chat, elena)
            events = server.chat.state()['events']
            badge = page.evaluate('async () => { await feedLoad(); return feedModel().badge; }')
            require(badge == 3, 'the count: two replies/mentions and one course: %r' % badge)
            expect(page.locator('#feed')).to_have_attribute('data-badge', '3')

            fy = view.locator('.feed-sec').nth(0).locator('.feed-msg')
            expect(fy).to_have_count(2)
            expect(fy.nth(0)).to_contain_text('see the notes')  # newest first
            expect(fy.nth(0).locator('.feed-kind')).to_have_text('named you')
            expect(fy.nth(1).locator('.feed-kind')).to_have_text('replied to you')
            expect(fy.nth(1).locator('.feed-quote')).to_contain_text('how do I start the first exercise?')
            expect(fy.nth(1).locator('.feed-where')).to_have_text('#general')
            expect(fy.nth(0)).to_have_class(re.compile(r'\bfresh\b'))
            group = view.locator('.feed-course')
            expect(group).to_have_count(1)
            expect(group.locator('.feed-course-name')).to_have_text(COURSE_TITLE)
            expect(group.locator('.feed-count')).to_have_text('4 new')
            expect(group.locator('.feed-sublist .feed-msg')).to_have_count(3)
            expect(group.locator('.feed-rest')).to_have_text('another 1')
            expect(view.locator('.feed-sec').nth(2).locator('.feed-empty')).to_have_text('No new files since you last looked.')
            out['rows'] = 'reply and mention newest first with the quote; the course «4 new» with three messages and «another 1»; the count 3'

            # --- The rings: on the avatars of the unread replies and mentions; the switch in Settings (kept for this profile) turns them off.
            expect(view.locator('.feed-card .feed-av[data-ring]')).to_have_count(2 + 3)  # the two rows and the course's three previews (all Elena's)
            page.evaluate('() => settingsOpen()')
            box = page.locator('#settings-feed-rings')
            expect(page.locator('#settings-chat legend')).to_have_text('Chat notices')
            expect(box).to_be_checked()
            box.uncheck()
            require(page.evaluate('() => localStorage.getItem("desmou.feed.rings")') == '0', 'the switch is kept')
            expect(view.locator('[data-ring]')).to_have_count(0)
            box.check()
            expect(view.locator('.feed-av[data-ring]')).to_have_count(5)
            page.keyboard.press('Escape')
            expect(page.locator('#settings-dialog')).not_to_be_visible()
            out['rings'] = 'on the unread replies and mentions, off and on from Settings'

            # --- The count goes once the person has looked (the mark is posted after a few seconds in view); the view keeps the highlights of the visit.
            wait_js(page, '() => feed.state.marks.seen > 0')
            expect(page.locator('#feed')).not_to_have_attribute('data-badge', '3')
            require(page.evaluate('() => document.getElementById("feed").dataset.badge') is None, 'looked: the count is gone')
            expect(fy.nth(0)).to_have_class(re.compile(r'\bfresh\b'))
            require(server.feed.marks()['seen'] == page.evaluate('() => feed.state.chat.seq') > 0, 'the private mark is the log\'s position, kept on this computer')
            out['looked'] = 'the count goes after a few seconds in view, the highlights of the visit stay'

            # --- A double click is a ♥ (one event); the single clicks before it open nothing. A second double click adds nothing.
            before = server.chat.state()['events']
            fy.nth(1).locator('.feed-open').dblclick()
            expect(fy.nth(1)).to_have_class(re.compile(r'\bliked\b'))
            expect(fy.nth(1).locator('.feed-heart')).to_have_text('♥')
            page.wait_for_timeout(500)  # longer than the click's wait: the chat is not opened
            require(page.locator('.chat-root').count() == 0, 'the chat is not opened by a double click')
            require(server.chat.state()['events'] == before + 1, 'one reaction event: %r' % (server.chat.state()['events'] - before))
            hearted = [r for r in server.chat.feed(None, 100, 0)['for_you'] if r['id'] == reply]
            require(hearted and hearted[0]['liked'], 'the server holds the ♥ as the person\'s')
            fy.nth(1).locator('.feed-open').dblclick()
            page.wait_for_timeout(300)
            require(server.chat.state()['events'] == before + 1, 'a second double click adds nothing')
            heart_animation = fy.nth(1).locator('.feed-heart').evaluate('(e) => getComputedStyle(e).animationName')
            require(heart_animation == 'feed-heart-in', 'the heart comes in with its animation: %r' % heart_animation)
            out['heart'] = 'a double click is one ♥ event and opens nothing'

            # --- A click goes to the message in the chat, which flashes; Elena's avatar there carries the ring while her reply is unread.
            fy.nth(0).locator('.feed-open').click()
            chat = page.locator('.chat-root')
            expect(chat.locator('.chat-title-name')).to_have_text('questions')
            flash = chat.locator('.chat-msg.flash')
            expect(flash).to_have_count(1)
            expect(flash).to_contain_text('see the notes')
            expect(chat.locator('.chat-msg .chat-avatar[data-ring]').first).to_be_visible()
            out['click'] = 'a click opens the chat at the message; the ring on Elena in the chat'

            # --- The home: three rows (two for the person, one course) and «See all».
            page.locator('#home').click()
            home = page.locator('#home-feed')
            expect(home).to_be_visible()
            expect(home.locator('.home-feed-row')).to_have_count(3)
            expect(home.locator('.home-feed-row').nth(0)).to_contain_text('Elena named you')
            expect(home.locator('.home-feed-row').nth(2)).to_contain_text(COURSE_TITLE)
            home.locator('.home-feed-all').click()
            expect(page.locator('.feed-view')).to_be_visible()
            out['home'] = 'three rows and «See all»'

            # --- The files a later sync added: placed under their course by the catalogue, kept while the view is open, gone at the next visit.
            view = page.locator('.feed-view')
            publish_more(root, ['gamma.pdf', 'delta.pdf'])
            page.evaluate('() => readCache()')
            wait_js(page, '() => data.snapshot !== %s && data.artifacts.length === 5' % json.dumps(snapshot))
            badge = page.evaluate('async () => { await feedLoad(); return feedModel().badge; }')
            require(badge >= 1, 'the new files count: %r' % badge)
            card = view.locator('.feed-files')
            expect(card).to_have_count(1)
            expect(card.locator('.feed-course-name')).to_have_text(SYNTHETIC_TITLE)
            expect(card.locator('.feed-count')).to_have_text('2 new files')
            expect(card.locator('.feed-file-open')).to_have_text(['📄 delta.pdf', '📄 gamma.pdf'])
            wait_js(page, '() => feed.state.marks.snap === data.snapshot')
            expect(card).to_have_count(1)  # the mark moved; the visit still shows what was new when it opened
            require(page.evaluate('() => document.getElementById("feed").dataset.badge') is None, 'looked at the files: no count')
            page.evaluate('() => { const t = dockTabs().find((v) => v.kind === "feed"); dockClose(dockGroupOf(t.id), t); }')
            expect(page.locator('.feed-view')).to_have_count(0)
            page.locator('#feed').click()
            expect(page.locator('.feed-view')).to_be_visible()
            expect(page.locator('.feed-files')).to_have_count(0)
            expect(page.locator('.feed-view .feed-sec').nth(2).locator('.feed-empty')).to_have_text('No new files since you last looked.')
            expect(page.locator('.feed-view .feed-msg.fresh')).to_have_count(0)
            out['files'] = 'two new files under their course, kept for the visit, gone at the next'

            # --- A burst of redraws of the chat is one question (the page waits for the minimum gap).
            page.wait_for_timeout(3300)
            require(page.evaluate('() => !!feed.timer'), 'the 20 s poll is armed')
            page.evaluate('() => { clearInterval(feed.timer); feed.timer = null; }')  # D366: the poll is not what this step counts; with it armed, a 3.6 s window meets its tick one run in five (macOS WebKit, CI 47695870641)
            asked.clear()
            started = time.monotonic()
            page.evaluate('() => { for (let i = 0; i < 6; i++) chatDrawAll(); }')
            page.wait_for_timeout(3600)
            require(len(asked) == 1, 'a burst of redraws is one question: %d, at %r s after the burst' % (len(asked), [round(t - started, 2) for t in asked]))
            out['burst'] = 'six redraws, one question'

            # --- The feed made no event of its own: the log grew only by the ♥.
            require(server.chat.state()['events'] == before + 1, 'the log only grew by the ♥')

            # --- Reduced motion: the heart does not animate.
            calm = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block', reduced_motion='reduce')
            other = calm.new_page()
            other.set_default_timeout(15000)
            other.on('pageerror', lambda e: errors.append(str(e)))
            try:
                other.goto(server.origin + '/#' + server.secret + ':en')
                expect(other.locator('#state')).to_have_text('Local cache loaded')
                list_view(other)
                other.locator('#feed').click()
                heart = other.locator('.feed-msg.liked .feed-heart')
                expect(heart).to_have_count(1)
                animation = heart.evaluate('(e) => getComputedStyle(e).animationName')
                require(animation == 'none', 'reduced motion: no animation, got %r' % animation)
            finally:
                calm.close()
            out['reduced_motion'] = 'no heart animation'

            require(not errors, 'browser errors %r' % errors[:3])
            require(not foreign, 'requests outside the page\'s origin: %r' % foreign[:3])
        finally:
            context.close()
            elena.shutdown()


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    out = {}
    with tempfile.TemporaryDirectory(prefix='desmou-feed-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        browser = launch_engine(playwright)
        try:
            run(browser, root, out)
        finally:
            browser.close()
    print(json.dumps({'feed_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'none (a second copy in a temporary folder)', **out}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
