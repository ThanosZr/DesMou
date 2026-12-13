"""D413, D414 (S1) browser acceptance of profiles and posts for chosen friends (web/people.js, desmou/api/posts.py), fully offline, on the
synthetic seeded snapshot. What is real here: the page, the routes, the encryption (a content key per post, pieces under it, the key sealed 1:1
to each chosen friend), the re-encoding of a photo on a canvas, the files of the private scope. What is not: there is no relay; the friends are
the rehearsal partners Despina and Ermioni, second copies of DesMou in folders of this one, and the page says so.

Checked: nothing of /api/posts is asked before the profile or the feed is opened; the honest line; the empty state; my card edited field by
field (School and role «declared», the year kept to me, a LinkedIn link stripped of its tracking); the rehearsal (two friends with profiles, a
post from each); a new post with a link (the tracking parameters removed and named) and a photo carrying camera and GPS data that leaves only as
pixels (checked in the stored bytes), for Despina only: Despina opens it and puts a ♥, Ermioni's copy holds no key and no post; the delivery line;
«What's new · From friends» with its filters, a ♥ on Despina's post, «Reply privately» opening her conversation; a shared link opened in the
person's own browser (a stub here), never fetched; the LAN switch, off by default, and what it says; deletion; a friend's profile on a 390 px
phone (one column); the dark scheme; Greek. The page makes no request outside its own origin and raises no error.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import io
import json
import os
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, require, running_server
from tools.e2e_wait import wait_js

SHOTS = os.environ.get('DESMOU_POSTS_SHOTS')  # a folder for pictures to look at; the CI does not set it


def shot(page, name):
    if SHOTS:
        Path(SHOTS).mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(Path(SHOTS) / (name + '.png')))


def photo_with_location():
    """A JPEG as a phone writes it: the camera's make and model and a GPS position in its EXIF."""
    from PIL import Image
    im = Image.new('RGB', (1200, 800), (30, 120, 200))
    for x in range(0, 1200, 40):
        for y in range(0, 800, 40):
            im.putpixel((x, y), (250, 200, 40))
    exif = Image.Exif()
    exif[0x010F] = 'DesMouTestCam'
    exif[0x0110] = 'Model X'
    gps = exif.get_ifd(0x8825)
    gps[1], gps[2], gps[3], gps[4] = 'N', (37.0, 58.0, 30.0), 'E', (23.0, 46.0, 50.0)
    buf = io.BytesIO()
    im.save(buf, 'JPEG', exif=exif.tobytes(), quality=90)
    data = buf.getvalue()
    require(b'Exif' in data and b'DesMouTestCam' in data, 'the test photo carries EXIF')
    return data


def open_app(browser, server, errors, foreign, asked, scheme='light', size=(1440, 900), lang='en'):
    from playwright.sync_api import expect
    context = browser.new_context(viewport={'width': size[0], 'height': size[1]}, color_scheme=scheme, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(20000)
    origin = urlsplit(server.origin)
    page.on('request', lambda r: foreign.append(r.url[:60]) if foreign_request(r.url, origin) else None)
    page.on('request', lambda r: asked.append((r.method, urlsplit(r.url).path)) if '/api/posts/' in r.url else None)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(server.origin + '/#' + server.secret + ':' + lang)
    expect(page.locator('#state')).to_have_text('Local cache loaded' if lang == 'en' else 'Φορτώθηκε η τοπική cache')
    return context, page


def run(browser, root, out):
    from playwright.sync_api import expect
    with running_server(root) as server:
        opened = []
        server.opener = opened.append  # the person's own browser, stubbed: nothing is fetched by DesMou or by this test
        errors, foreign, asked = [], [], []
        context, page = open_app(browser, server, errors, foreign, asked)
        try:
            # --- Nothing is asked before the profile opens; the rail has «Profile».
            time.sleep(1.0)
            require(not asked, 'nothing of /api/posts before it is opened: %r' % asked[:3])
            rail = page.locator('#profile')
            expect(rail).to_have_text('Profile')
            rail.click()
            root_el = page.locator('.pp-root[data-pp-me]')
            expect(root_el).to_be_visible()
            note = root_el.locator('[data-pp-note]')
            expect(note).to_contain_text('No relay yet')
            expect(root_el.locator('.pp-empty-card')).to_contain_text('No friends yet')
            require(root_el.locator('[data-pp-new]').is_disabled(), 'no friend, no post')
            expect(root_el.locator('[data-pp-lan]')).to_have_attribute('data-pp-lan', 'off')
            out['empty'] = 'the honest line, the empty state, a new post disabled without friends, the LAN switch off by default'

            # --- My card, field by field.
            root_el.locator('[data-pp-edit]').click()
            d = page.locator('dialog[data-pp-dialog=edit]')
            expect(d).to_be_visible()
            d.locator('[data-pp-field=school]').select_option('ece')
            d.locator('[data-pp-field=role]').select_option('student')
            d.locator('[data-pp-field=year]').select_option('3')
            d.locator('[data-pp-vis=year]').select_option('me')
            d.locator('[data-pp-field=bio]').fill('Computer systems. Looking for a databases team.')
            d.locator('[data-pp-link-field="0"]').fill('https://www.linkedin.com/in/test-person?trk=public_profile&utm_source=share')
            d.locator('[data-pp-save]').click()
            expect(d).to_have_count(0)
            head = root_el.locator('.pp-head')
            expect(head.locator('.pp-chip-school')).to_have_text('Electrical and Computer Engineering')
            expect(head.locator('.pp-chip-declared')).to_have_text('declared')
            expect(head.locator('[data-pp-link="0"]')).to_have_text('LinkedIn')
            card = server.pm.posts_view()['me']['card']
            require(card['links'] == [{'site': 'LinkedIn', 'url': 'https://www.linkedin.com/in/test-person'}], 'the link is kept without tracking: %r' % card['links'])
            root_el.locator('[data-pp-tab=about]').click()
            expect(root_el.locator('.pp-about')).to_contain_text('only me')
            out['card'] = 'School and role declared, the year kept to me, the LinkedIn link stripped of trk and utm_source'

            # --- The rehearsal: Despina and Ermioni, with profiles and a post each.
            root_el.locator('[data-pp-rehearse]').first.click()
            expect(root_el.locator('[data-pp-rehearse-off]')).to_be_visible()
            root_el.locator('[data-pp-tab=friends]').click()
            expect(root_el.locator('[data-pp-open-friend]')).to_have_count(2)
            expect(root_el.locator('.pp-friends')).to_contain_text('Despina')
            expect(root_el.locator('.pp-friends')).to_contain_text('Ermioni')
            expect(root_el.locator('.pp-friends .pp-chip-rehearsal')).to_have_count(2)
            friends = {f['name']: f['id'] for f in server.pm.posts_view()['friends']}
            shot(page, 'posts-1-rehearsal')

            # --- A new post: text, a link with tracking, a photo with camera and GPS data; for Despina only.
            root_el.locator('[data-pp-new]').click()
            c = page.locator('dialog[data-pp-dialog=compose]')
            expect(c).to_be_visible()
            require(c.locator('[data-pp-pick]:checked').count() == 0, 'nothing preselected')
            require(c.locator('[data-pp-publish]').is_disabled(), 'no audience, no publish')
            c.locator('[data-pp-text]').fill('Started an internship at the lab!')
            c.locator('[data-pp-add-picture]').evaluate('b => b.previousElementSibling')  # the button exists
            c.locator('button', has_text='Link').click()
            c.locator('[data-pp-link]').fill('https://www.linkedin.com/posts/test-activity-7398?utm_source=share&utm_medium=member_desktop&trk=abc&rcm=x1')
            removed = c.locator('[data-pp-removed]')
            expect(removed).to_have_attribute('data-pp-removed', 'utm_source,utm_medium,trk,rcm')
            expect(removed).to_contain_text('removed from the address')
            c.locator('[data-pp-link-title]').fill('How I applied')
            c.locator('[data-pp-file]').set_input_files(files=[{'name': 'IMG_2026_lab.jpg', 'mimeType': 'image/jpeg', 'buffer': photo_with_location()}])
            wait_js(page, "() => document.querySelectorAll('dialog[data-pp-dialog=compose] .pp-thumb').length === 1 || /pp-error/.test(document.querySelector('dialog[data-pp-dialog=compose] .pp-compose-tools small')?.className || '')",
                    timeout=30000, debug="() => document.querySelector('dialog[data-pp-dialog=compose] .pp-compose-tools small')?.textContent")
            require(c.locator('.pp-thumb').count() == 1, 'the photo is in the composer: %r' % c.locator('.pp-compose-tools small').first.text_content())
            expect(c.locator('[data-pp-photo-note]')).to_contain_text('location and camera data of the photo were removed')
            c.locator('[data-pp-pick="%s"]' % friends['Despina']).check()
            expect(c.locator('.pp-lock')).to_have_attribute('data-pp-count', '1')
            expect(c.locator('.pp-lock')).to_contain_text('1 friend sees it, nobody else')
            shot(page, 'posts-2-compose')
            c.locator('[data-pp-publish]').click()
            expect(c).to_have_count(0)
            mine = server.pm.posts_list({'who': 'me'})['posts']
            require(len(mine) == 1 and mine[0]['share']['url'] == 'https://www.linkedin.com/posts/test-activity-7398', 'the post’s link: %r' % mine[0]['share'])
            stored = (server.pm.media_dir / mine[0]['media'][0]['h']).read_bytes()
            require(b'Exif' not in stored and b'DesMouTestCam' not in stored and b'Model X' not in stored, 'only pixels left the page: no EXIF, no camera, no GPS')
            require(mine[0]['media'][0]['t'] in ('image/webp', 'image/jpeg'), 'a re-encoded picture: %r' % mine[0]['media'][0]['t'])
            pid = mine[0]['id']
            tile = root_el.locator('[data-pp-tile="%s"]' % pid)
            root_el.locator('[data-pp-tab=posts]').click()
            expect(tile).to_be_visible()
            wait_js(page, '() => (peopleSync(), true)')
            wait_js(page, "() => (people.posts?.posts || []).some(p => p.mine && p.likes && p.likes.length === 1)")
            require(pid in [p['id'] for p in server.pm.elena().posts_list({'who': None})['posts']], 'Despina opened it')
            require(pid not in [p['id'] for p in server.pm.petros().posts_list({'who': None})['posts']], 'Ermioni holds no post she was not chosen for')
            db = server.pm.petros()._pdb()
            try:
                require(db.execute('SELECT COUNT(*) FROM posts WHERE id = ?', (pid,)).fetchone()[0] == 0, 'and no key to it')
            finally:
                db.close()
            out['post'] = 'a link stripped of four tracking parameters and a photo re-encoded (no EXIF in the stored bytes), for Despina only; she opened it and put a ♥; Ermioni has no key'

            # --- «What's new · From friends»: filters, a ♥, «Reply privately», a link opened in the person's own browser.
            page.locator('#feed').click()
            sec = page.locator('[data-pp-feed]')
            expect(sec).to_be_visible()
            expect(sec.locator('.pp-post')).to_have_count(3)
            my = sec.locator('.pp-post[data-pp-post="%s"]' % pid)
            expect(my.locator('[data-pp-delivery]')).to_have_attribute('data-pp-delivery', '1/1')
            expect(my.locator('.pp-delivery')).to_contain_text('delivered to 1 of 1')
            expect(my.locator('[data-pp-likes]')).to_have_attribute('data-pp-likes', '1')
            sec.locator('[data-pp-filter=mine]').click()
            expect(sec.locator('.pp-post')).to_have_count(1)
            sec.locator('[data-pp-filter=friends]').click()
            expect(sec.locator('.pp-post')).to_have_count(2)
            desp = sec.locator('.pp-post', has_text='Despina')
            expect(desp.locator('.pp-chip-rehearsal')).to_have_count(1)
            desp.locator('[data-pp-like]').click()
            expect(desp.locator('[data-pp-like]')).to_have_attribute('data-pp-like', 'on')
            erm = sec.locator('.pp-post', has_text='Ermioni')
            expect(erm.locator('.pp-share')).to_contain_text('LinkedIn')
            erm.locator('[data-pp-open-link]').click()
            wait_js(page, '() => true')
            deadline = time.monotonic() + 5
            while not opened and time.monotonic() < deadline:
                time.sleep(0.05)
            require(opened == ['https://www.linkedin.com/company/ntua/'], 'the link opened in the person’s own browser, without its tracking: %r' % opened)
            shot(page, 'posts-3-feed')
            desp.locator('[data-pp-reply]').click()
            chat = page.locator('.chat-root')
            expect(chat).to_be_visible()
            expect(chat.locator('.pm-who-name')).to_contain_text('Despina')
            out['feed'] = 'three posts, the filters, my delivery line and Despina’s ♥, a ♥ on hers, «Reply privately» opens her conversation, a link opened outside'

            # --- The LAN switch: what it says; it needs the chat's local network.
            page.locator('#profile').click()
            # Complete a profile redraw in the middle of a real pointer click.
            root_el.locator('[data-pp-lan]').evaluate("""button => {
                button.addEventListener('pointerdown', () => peopleDrawAll(), {once:true});
            }""")
            root_el.locator('[data-pp-lan]').click()
            lan = page.locator('dialog[data-pp-dialog=lan]')
            expect(lan).to_contain_text('Only sealed envelopes go')
            expect(lan).to_contain_text('sees which computer asks which and when')
            expect(lan.locator('.pp-warn')).to_contain_text('chat')
            lan.locator('[data-pp-lan-on]').click()
            expect(root_el.locator('[data-pp-lan]')).to_have_attribute('data-pp-lan', 'on')
            root_el.locator('[data-pp-lan]').click()
            page.locator('dialog[data-pp-dialog=lan] [data-pp-lan-off]').click()
            expect(root_el.locator('[data-pp-lan]')).to_have_attribute('data-pp-lan', 'off')

            # --- Deletion: asked, then gone here and from Despina's copy.
            root_el.locator('[data-pp-tab=posts]').click()
            tile.click()
            post_dialog = page.locator('dialog[data-pp-dialog=post]')
            post_dialog.locator('[data-pp-delete]').click()
            page.locator('dialog[data-pp-dialog=confirm] [data-pp-confirm]').click()
            expect(tile).to_have_count(0)
            wait_js(page, '() => (peopleSync(), true)')
            deadline = time.monotonic() + 10
            while pid in [p['id'] for p in server.pm.elena().posts_list({'who': None})['posts']] and time.monotonic() < deadline:
                time.sleep(0.2)
            require(pid not in [p['id'] for p in server.pm.elena().posts_list({'who': None})['posts']], 'the deletion reached Despina’s copy')
            out['delete'] = 'deleted here and, asked by `pd`, in Despina’s copy'

            require(not foreign, 'no request outside DesMou: %r' % foreign[:3])
            require(all(m == 'POST' for m, _ in asked), 'only POSTs to /api/posts/: %r' % [a for a in asked if a[0] != 'POST'][:3])
            require(not errors, 'no page error: %r' % errors[:3])
        finally:
            context.close()

        # --- A friend's profile on a 390 px phone, dark, in Greek.
        context, page = open_app(browser, server, errors, foreign, asked, scheme='dark', size=(390, 844), lang='el')
        try:
            page.evaluate("workspaceOpen('profile', %s)" % json.dumps(friends['Despina']))
            friend = page.locator('.pp-root[data-pp-friend]')
            expect(friend).to_be_visible()
            expect(friend.locator('.pp-name')).to_contain_text('Despina')  # D385: named in the language the rehearsal was started in
            expect(friend.locator('.pp-name .pp-chip-rehearsal')).to_have_text('πρόβα')
            expect(friend.locator('.pp-chip-declared')).to_have_text('δηλωμένο')
            expect(friend.locator('.pp-chip-school')).to_have_text('ΣΗΜΜΥ')
            expect(friend.locator('[data-pp-message]')).to_contain_text('Μήνυμα')
            direction = page.evaluate("getComputedStyle(document.querySelector('.pp-head-row')).flexDirection")
            require(direction == 'column', 'one column on a phone: %r' % direction)
            dark = page.evaluate('''() => { const c = getComputedStyle(document.querySelector('.pp-head')).backgroundColor.match(/[\\d.]+/g).map(Number);
                return (0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]) / 255; }''')
            require(dark < 0.3, 'the dark scheme: the card is dark (luminance %.2f)' % dark)
            expect(page.locator('#profile')).to_have_text('Προφίλ')
            shot(page, 'posts-4-phone-dark')
            out['phone'] = 'a friend’s profile in one column at 390 px, dark, in Greek, «δηλωμένο»'
            require(not errors, 'no page error: %r' % errors[:3])
            require(not foreign, 'no request outside DesMou: %r' % foreign[:3])
        finally:
            context.close()


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    out = {}
    with tempfile.TemporaryDirectory(prefix='desmou-posts-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        browser = launch_engine(playwright)
        try:
            run(browser, root, out)
        finally:
            browser.close()
    print(json.dumps({'posts_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'transport': 'local (no relay)', **out}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
