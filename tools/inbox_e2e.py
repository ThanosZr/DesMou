"""Developer-only Chromium check of the R56 Inbox and Forum window (iteration 11), offline.

Part 1 (headless, synthetic seeded snapshot, no network): a synthetic PDF and a program are
already in the Inbox; the Inbox view lists them (the program with its warning and no
preview), previews the PDF through the sandboxed renderer, attaches it to a course, shows it
under "Your files" on the course page and previews it from there, imports a file through the
file chooser and another dropped anywhere on the page, discards one (two steps), removes the
attachment (its private copy goes), and saves the Forum window settings.

Part 2 (`--forum-window`, needs a display, e.g. `xvfb-run -a`): the real Forum window path
with a Chromium browser: desmou.api.forum_window starts an isolated app window on a local test
page (instead of the Forum, which this check never contacts) that offers a PDF as a download;
the file must land in the Inbox without a prompt, be listed with the host it came from, and the
temporary profile must be gone after the window closes. Not a physical-desktop result.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import argparse
import hashlib
import http.server
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import course_tab, require, running_server, list_view, tool


def pdf_fixture():
    from tests.test_pdf_preview import fixture
    return fixture()


def backdate(path):
    stamp = time.time() - 120
    os.utime(path, (stamp, stamp))


def headless(browser, server, root):
    from playwright.sync_api import expect
    folder = Path(root) / 'private' / 'inbox'
    folder.mkdir(parents=True, exist_ok=True)
    data = pdf_fixture()
    (folder / 'Θέματα 2024.pdf').write_bytes(data)
    (folder / 'setup.exe').write_bytes(b'MZ\x90\x00synthetic')
    for p in folder.iterdir():
        backdate(p)
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(15000)
    errors, foreign = [], []
    origin = urlsplit(server.origin)
    def inspect(request):
        url = urlsplit(request.url[5:] if request.url.startswith('blob:') else request.url)  # raster object URLs are same-origin blobs
        if (url.scheme, url.netloc) != (origin.scheme, origin.netloc):
            foreign.append(request.url)
    page.on('request', inspect)
    page.on('pageerror', lambda e: errors.append(str(e)))
    out = {}
    try:
        page.goto(server.origin + '/#' + server.secret + ':en')
        expect(page.locator('#state')).to_have_text('Local cache loaded')
        list_view(page)
        expect(page.locator('#inbox')).to_have_text('Inbox (2)')  # one listing after startup
        page.locator('#inbox').click()
        root_view = page.locator('.inbox-root')
        expect(root_view.locator('.inbox-entry')).to_have_count(2)
        program = root_view.locator('.inbox-entry', has_text='setup.exe')
        expect(program.locator('.inbox-warning')).to_contain_text('DesMou never runs it')
        require(program.get_by_role('button', name='Preview').count() == 0, 'no preview of a program')
        entry = root_view.locator('.inbox-entry', has_text='Θέματα 2024.pdf')
        expect(entry.locator('.inbox-meta')).to_contain_text('PDF')
        t0 = time.perf_counter()
        entry.get_by_role('button', name='Preview').click()
        viewer = page.locator('.panel[data-pdf-ready]').first
        # A first render may compile the portable renderer (macOS in the CI): the viewer's own 35 s (USER D257).
        expect(viewer).to_have_attribute('data-pdf-ready', '1:100', timeout=35000)
        out['inbox_preview_ms'] = round((time.perf_counter() - t0) * 1000)
        expect(page.locator('.panel', has_text='File on this device (Inbox, attached, or opened from the GitHub list)').first).to_be_visible()
        # Attach to the first course of the list (favourites and open courses come first).
        page.locator('#inbox').click()
        entry = page.locator('.inbox-root .inbox-entry', has_text='Θέματα 2024.pdf')
        entry.get_by_role('button', name='Attach to a course…').click()
        form = entry.locator('.inbox-attach')
        course_title = form.locator('select').first.locator('option:checked').inner_text()
        form.locator('input').fill('Θέμα 3')
        form.get_by_role('button', name='Attach', exact=True).click()
        expect(page.locator('.inbox-root .planner-status')).to_have_text('Attached as a private copy.')
        expect(entry.locator('.inbox-attached')).to_have_text('Attached: ' + course_title)
        stored = Path(root) / 'private' / 'files' / hashlib.sha256(data).hexdigest()
        require(stored.read_bytes() == data, 'private copy stored')
        require(sys.platform == 'win32' or stored.stat().st_mode & 0o777 == 0o600, 'private copy is 0600')
        # The course page lists it and previews it.
        page.locator('#courses button[data-cm-course]', has_text=course_title).first.click()
        course_tab(page, 'files')  # D346
        files = page.locator('.k-course .course-files >> visible=true').first
        expect(files.locator('.course-file')).to_contain_text('Θέματα 2024.pdf')
        expect(files.locator('.course-file')).to_contain_text('Θέμα 3')
        files.get_by_role('button', name='Preview').click()
        expect(page.locator('.panel[data-pdf-ready]').first).to_have_attribute('data-pdf-ready', '1:100')
        # Import through the file chooser and by dropping a file anywhere on the page.
        page.locator('#inbox').click()
        page.locator('.inbox-drop input[type=file]').set_input_files(files=[{'name': 'σημειώσεις.txt', 'mimeType': 'text/plain', 'buffer': 'Λύση θέματος'.encode('utf-8')}])
        expect(page.locator('.inbox-root .planner-status')).to_have_text('Added to the Inbox: σημειώσεις.txt')
        page.evaluate('''() => { const dt = new DataTransfer(); dt.items.add(new File(['x'], 'dropped.txt', {type: 'text/plain'}));
            document.querySelector('#docks').dispatchEvent(new DragEvent('drop', {dataTransfer: dt, bubbles: true, cancelable: true})); }''')
        expect(page.locator('.inbox-root .inbox-entry', has_text='dropped.txt')).to_have_count(1)
        expect(page.locator('.inbox-root .inbox-entry')).to_have_count(4)
        require((folder / 'σημειώσεις.txt').read_bytes() == 'Λύση θέματος'.encode('utf-8'), 'imported bytes kept')
        # Discard needs a second click.
        dropped = page.locator('.inbox-root .inbox-entry', has_text='dropped.txt')
        dropped.get_by_role('button', name='Discard').click()
        expect(dropped).to_contain_text('Discard for good?')
        dropped.get_by_role('button', name='Discard').click()
        expect(page.locator('.inbox-root .inbox-entry', has_text='dropped.txt')).to_have_count(0)
        require(not (folder / 'dropped.txt').exists(), 'discarded file deleted')
        # Remove the attachment from the course page: the private copy goes.
        page.locator('#courses button[data-cm-course]', has_text=course_title).first.click()
        course_tab(page, 'files')  # D346
        files = page.locator('.k-course .course-files >> visible=true').first
        files.get_by_role('button', name='Remove').click()
        files.get_by_role('button', name='Remove').click()
        expect(files).to_contain_text('No files yet.')
        require(not stored.exists(), 'unreferenced private copy removed')
        # D394 (USER 08/12/2026): Settings > Test data adds one «test dump to be deleted» PDF to every course, and removes them all.
        total = page.evaluate('() => data.courses.length')
        tool(page, '#settings-open').click()
        page.locator('#settings-dump-make').click()
        expect(page.locator('#settings-dump-state')).to_have_text('%d test PDF(s) added; 0 course(s) already had one.' % total)
        page.locator('#settings-dump-make').click()
        expect(page.locator('#settings-dump-state')).to_have_text('0 test PDF(s) added; %d course(s) already had one.' % total)
        page.locator('#settings-close').click()
        page.locator('#courses button[data-cm-course]', has_text=course_title).first.click()
        course_tab(page, 'files')
        files = page.locator('.k-course .course-files >> visible=true').first
        expect(files.locator('.course-file')).to_have_count(1)
        expect(files.locator('.course-file')).to_contain_text('test dump to be deleted.pdf')
        files.get_by_role('button', name='Preview').click()
        expect(page.locator('.panel[data-pdf-ready]').first).to_have_attribute('data-pdf-ready', '1:100')
        store = Path(root) / 'private' / 'files'
        require(len([x for x in store.iterdir() if not x.name.startswith('.')]) == total, 'one private file per course')
        tool(page, '#settings-open').click()
        page.locator('#settings-dump-remove').click()
        expect(page.locator('#settings-dump-state')).to_have_text('%d test PDF(s) deleted.' % total)
        page.locator('#settings-close').click()
        page.locator('#courses button[data-cm-course]', has_text=course_title).first.click()
        course_tab(page, 'files')
        files = page.locator('.k-course .course-files >> visible=true').first
        expect(files).to_contain_text('No files yet.')
        require(not [x for x in store.iterdir() if not x.name.startswith('.')], 'the test files are gone from the private store')
        # Forum window settings.
        tool(page, '#settings-open').click()
        page.locator('#settings-forum-window').select_option('app')
        page.locator('#settings-forum-keep').check()
        page.locator('#settings-save').click()
        expect(page.locator('#settings-status')).to_have_text('Saved locally')
        page.locator('#settings-close').click()
        page.locator('#forum').click()
        expect(page.locator('.forum-root')).to_contain_text('Links open in the DesMou Forum window')
        expect(page.locator('.forum-root')).to_contain_text('Downloads of the Forum window go to the Inbox')
        tool(page, '#lang').select_option('el')
        expect(page.locator('#inbox')).to_have_text('Εισερχόμενα (3)')
        value = page.evaluate('() => settingsValue.forum')
        require(value['window'] == 'app' and value['keep_signin'] is True, 'Forum window settings stored')
        # Listing cost with 200 synthetic files (hashes known after the first listing).
        for i in range(197):
            p = folder / ('synthetic-%03d.txt' % i)
            p.write_bytes(b'x' * 2048)
            backdate(p)
        first = page.evaluate('async () => { const t = performance.now(); await api("/api/inbox"); return performance.now() - t; }')
        times = sorted(page.evaluate('async () => { const t = performance.now(); await api("/api/inbox"); return performance.now() - t; }') for _ in range(20))
        out['listing_200'] = {'first_ms': round(first, 1), 'p50_ms': round(times[9], 1), 'p95_ms': round(times[18], 1)}
        require(not errors and not foreign, 'errors %r / foreign requests %r' % (errors[:3], foreign[:3]))
        return out
    finally:
        context.close()


class Offer(http.server.BaseHTTPRequestHandler):
    """Local stand-in for a Forum page: a link to a PDF served as a download."""
    data = b''

    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path == '/':
            body = b'<!doctype html><title>Forum stand-in</title><a id="d" href="/file.php?id=7&sid=secret">exam</a><script>setTimeout(()=>document.getElementById("d").click(),300)</script>'
            self.send_response(200); self.send_header('Content-Type', 'text/html'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
        elif self.path.startswith('/file.php'):
            self.send_response(200); self.send_header('Content-Type', 'application/pdf')
            self.send_header('Content-Disposition', 'attachment; filename="exam-2024.pdf"')
            self.send_header('Content-Length', str(len(self.data))); self.end_headers(); self.wfile.write(self.data)
        else:
            self.send_response(404); self.end_headers()


def forum_window(exe):
    from desmou.api.forum_window import ForumWindow
    from desmou.api.inbox import Inbox
    Offer.data = pdf_fixture()
    site = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Offer)
    threading.Thread(target=site.serve_forever, daemon=True).start()
    with tempfile.TemporaryDirectory(prefix='desmou-forum-e2e-') as root:
        window, inbox = ForumWindow(root), Inbox(root)
        t0 = time.monotonic()
        require(window.open(exe, 'http://127.0.0.1:%d/' % site.server_port, keep=False) == 'started', 'Forum window started')
        profile = window.temporary_profile
        target = inbox.folder / 'exam-2024.pdf'
        while not target.exists():
            require(time.monotonic() - t0 < 30 and window.running(), 'download did not reach the Inbox')
            time.sleep(0.1)
        landed = round((time.monotonic() - t0) * 1000)
        require(target.read_bytes() == Offer.data, 'downloaded bytes')
        leftovers = [p.name for p in inbox.folder.iterdir() if p.name != 'exam-2024.pdf']
        attributes = sorted(os.listxattr(target)) if hasattr(os, 'listxattr') else None  # where Chromium records the origin
        backdate(target)
        entry = inbox.list()['entries'][0]
        require(entry['name'] == 'exam-2024.pdf' and entry['media'] == 'pdf', 'listed as PDF')
        t1 = time.monotonic()
        window.shutdown()
        closed = round((time.monotonic() - t1) * 1000)
        for _ in range(100):
            if not profile.exists():
                break
            time.sleep(0.05)
        if profile.exists():  # say why (CI 46251333426): what is left, who still holds it, the removal error
            raise AssertionError('temporary Forum profile removed: ' + json.dumps({
                'shutdown_ms': closed, 'running': window.running(), 'cleanup_error': window.cleanup_error,
                'cleanup_retries': window.cleanup_retries, 'recreated': window.recreated, 'left': profile_files(profile), 'holders': profile_holders(profile)}))
        site.shutdown()
        return {'download_in_inbox_ms': landed, 'source': entry['source'], 'xattrs': attributes, 'other_files': leftovers, 'profile_removed': True,
                'shutdown_ms': closed, 'cleanup_retries': window.cleanup_retries, 'cleanup_error': window.cleanup_error, 'recreated': window.recreated}


def profile_files(profile, limit=25):
    """Relative names of what is still in a profile (names only, no contents)."""
    try:
        return sorted(str(p.relative_to(profile)) for p in profile.rglob('*'))[:limit]
    except OSError as e:
        return ['<%s>' % type(e).__name__]


def profile_holders(profile, limit=10):
    """Processes whose command line names the profile (POSIX ps): kind and executable name."""
    try:
        out = subprocess.run(['ps', '-eo', 'pid=,args='], capture_output=True, text=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    found = []
    for line in out.splitlines():
        if str(profile) in line:
            parts = line.split()
            kind = next((a for a in parts if a.startswith('--type=')), '--type=browser')
            found.append('%s %s %s' % (parts[0], parts[1].rsplit('/', 1)[-1], kind))
    return found[:limit]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--part', choices=('headless', 'forum-window', 'all'), default='headless',
                        help='forum-window: the real Forum window download (needs a display and a Chromium that runs with its sandbox, i.e. not as root)')
    args = parser.parse_args()
    report = {'inbox_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'controlled offline (part 2: a local test page only)'}
    if args.part in ('headless', 'all'):
        from playwright.sync_api import sync_playwright
        from tools.synthetic_cache import offline_public_sources, seed
        with tempfile.TemporaryDirectory(prefix='desmou-inbox-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
            seed(root)
            browser = launch_engine(playwright)
            try:
                with running_server(root) as server:
                    report['headless'] = headless(browser, server, root)
            finally:
                browser.close()
    if args.part in ('forum-window', 'all'):
        from desmou.api.launcher import find_browser
        exe = find_browser()
        require(exe is not None, 'no Chromium browser found (DESMOU_BROWSER)')
        report['forum_window'] = forum_window(exe)
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
