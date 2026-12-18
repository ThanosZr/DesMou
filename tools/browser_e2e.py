"""Developer-only Chromium A2/A3 UI acceptance on a seeded synthetic snapshot, fully offline.

The live accountless public read is a separate check (tools/live_sync.py); a GitHub API
outage or rate limit must not mask UI regressions, and UI acceptance must not need it.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
from pathlib import Path
import re
import tempfile
import threading
import time
from contextlib import contextmanager
from urllib.parse import urlsplit
from tools.e2e_wait import wait_js  # D130: no eval in the page (strict CSP)


def require(condition, label):
    if not condition:
        raise AssertionError(label)


def unfold_courses(page):
    """D346: the left list folds every semester but the first (and the favourites stay open); a check that picks a course
    from any semester opens the folded groups as a user would, by their heads."""
    for _ in range(80):
        if not page.evaluate("""() => { const h = document.querySelector('#courses .k-cat[aria-expanded=false]'); if (h) h.click(); return !!h; }"""):
            return


def tool(page, selector):
    """D346: «Νέα» keeps the header's tools (the split, the views and windows menus, ⚙, the language, exit) in the «⋮» menu;
    this opens it when it is closed and gives the locator of the tool, as a user reaches it."""
    pop = page.locator('#k-more-pop')
    if pop.count() and pop.is_hidden():
        page.locator('#k-more').click()
    return page.locator(selector)


def course_tab(page, key):
    """D346: a course page has tabs (exams, files, channel, forum, stats); the files of a course and its exam sessions are on
    different ones. This opens one on the course page that is shown (the last) and gives its panel."""
    tab = page.locator('.k-course [role=tab][data-tab=%s] >> visible=true' % key).last
    if tab.get_attribute('aria-selected') != 'true':
        tab.click()
    return page.locator('.k-course .k-tabpanel >> visible=true').last


def tools_close(page):
    """D346: the «⋮» menu stays open until a click elsewhere (or Esc); a check that goes back to the docks closes it, as a user would."""
    if page.locator('#k-more-pop').count() and page.locator('#k-more-pop').is_visible():
        page.locator('#k-more').click()


def list_view(page):
    """D346: the left panel is one list (the compact map and the toggle to a list are gone); checks that pick a course from it
    wait for the settings, then unfold the semesters."""
    wait_js(page, "() => typeof settingsLoaded !== 'undefined' && settingsLoaded === true")
    unfold_courses(page)


def foreign_request(url, origin):
    """True for a request that leaves DesMou's own origin (`origin`: urlsplit of the server's).
    A data: URL and a blob: URL of DesMou's own origin are not requests to anyone; WebKit
    reports them as requests, Chromium does not (USER D257)."""
    if url.startswith('data:'):
        return False
    target = urlsplit(url[5:] if url.startswith('blob:') else url)
    return (target.scheme, target.netloc) != (origin.scheme, origin.netloc)

@contextmanager
def running_server(root, *, solutions=False):
    from desmou.api.server import Server
    server = Server(Path(root).resolve(strict=True), solutions=solutions)  # macOS: the real path of the temporary folder (USER D257)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
        server.scheduler.close()
        # D450: the server's request threads are daemons, so server_close() does not wait for them; one still answering (its
        # library connection open) kept library.sqlite3 when the caller removed the folder on Windows (WinError 32, windows_e2e
        # at 6300dee). They are waited for here, briefly: each one ends when its browser connection does.
        deadline = time.monotonic() + 10
        for t in threading.enumerate():
            if t is not threading.current_thread() and 'process_request_thread' in t.name:
                t.join(max(0.0, deadline - time.monotonic()))


def run_session(browser, server, first):
    from playwright.sync_api import expect
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(15000)
    errors, foreign = [], []
    origin = urlsplit(server.origin)

    def inspect(request):
        url = urlsplit(request.url)
        if (url.scheme, url.netloc) != (origin.scheme, origin.netloc):
            foreign.append(True)

    page.on('request', inspect)
    page.on('pageerror', lambda _: errors.append(True))
    try:
        start = time.perf_counter()
        page.goto(server.origin + '/#' + server.secret + ':en')
        expect(page.locator('#sync')).to_be_enabled()
        startup_ms = (time.perf_counter() - start) * 1000
        expect(page.locator('#state')).to_have_text('Local cache loaded')
        if first:
            # Explicit refresh with the public source unreachable: the validated snapshot
            # stays and the UI says so (controlled offline transport, no socket opened).
            tool(page, '#sync').click()
            expect(page.locator('#state')).to_have_text('Last validated snapshot (offline fallback)')
        expect(page.locator('#sync')).to_be_enabled()
        evidence = page.evaluate('''() => {
            const e = data.exams.find(x => x.exam_id && x.course_id && x.date &&
                data.courses.some(c => c.id === x.course_id));
            if (!e) return null;
            return {course: e.course_id, observation: e.observation_id,
                    date: e.date, courses: data.courses.length, exams: data.exams.length};
        }''')
        require(evidence and evidence['courses'] > 0 and evidence['exams'] > 0, 'real source evidence missing')
        page.keyboard.press('Control+k')
        expect(page.locator('#discovery-dialog')).to_be_visible()
        page.locator('#discovery-filter').select_option('exam')
        page.locator('#discovery-query').fill(page.evaluate('''id => data.courses.find(c=>c.id===id).title''', evidence['course']))
        result=page.locator('#discovery-results button[data-kind="exam"]').first
        expect(result).to_be_visible()
        result.click()
        expect(page.locator('#discovery-dialog')).to_be_hidden()
        assert page.evaluate("() => dockTabs().some(t=>t.kind==='course' && t.year && t.period)")
        page.locator('.k-course [role=tab][data-tab=forum]').last.click()  # D346: the guide button is on the course page's Forum tab
        page.locator('.k-course .course-guide').last.click()
        expect(page.locator('#guide-forum')).to_be_visible()
        expect(page.locator('#guide-forum + p')).to_contain_text('DesMou reads and posts nothing there')  # D216: the registry's sentence
        page.locator('#planner').click()
        panel = page.locator('.planner-root')
        course_card = panel.locator('.planner-card').filter(has=page.get_by_role('heading', name='Select course', exact=True))
        if first:
            course_card.locator('select').select_option(evidence['course'])
            course_card.get_by_role('button', name='Select course', exact=True).click()
            expect(course_card.get_by_role('button', name='Remove selection')).to_have_count(1)
            exam_card = panel.locator('.planner-card').filter(has=page.get_by_role('heading', name='Select exam', exact=True))
            exam_card.locator('select').nth(0).select_option(evidence['course'])
            exam_card.locator('select').nth(2).select_option(evidence['observation'])
            exam_card.get_by_role('button', name='Select exam', exact=True).click()
            expect(panel.locator('.planner-exam')).to_have_count(1)
            expect(panel.locator('.planner-exam')).to_contain_text(evidence['date'])
        else:
            expect(course_card.get_by_role('button', name='Remove selection')).to_have_count(1)
            expect(panel.locator('.planner-exam')).to_have_count(1)
            expect(panel.locator('.planner-exam')).to_contain_text(evidence['date'])
        panel.get_by_role('button', name='Notes', exact=True).click()
        note = panel.locator('textarea')
        if first:
            note.fill('Synthetic browser acceptance note')
            panel.get_by_role('button', name='Save', exact=True).click()
            expect(panel.locator('.planner-status')).to_have_text('Saved locally')
            expect(note).to_have_value('Synthetic browser acceptance note')
            # USER D213: the plan as one inert HTML file for a phone, opened offline on a phone-sized page.
            with page.expect_download() as info:
                panel.get_by_role('button', name='📱 HTML for your phone').click()
            download = info.value
            require(re.fullmatch(r'desmou-planner-\d{4}-\d{2}-\d{2}\.html', download.suggested_filename), 'phone file name')
            saved = Path(tempfile.mkdtemp(prefix='desmou-phone-')) / download.suggested_filename
            download.save_as(saved)
            html = saved.read_text(encoding='utf-8')
            require('Synthetic browser acceptance note' in html and evidence['date'][-2:].lstrip('0') in html, 'phone file content')
            require('<script' not in html.lower() and "default-src 'none'" in html and 'http' not in html.replace('http-equiv', ''), 'phone file is inert')
            expect(panel.locator('.planner-status')).to_contain_text('Downloads')
            phone = context.new_page()
            phone.set_viewport_size({'width': 390, 'height': 844})
            outside = []
            phone.on('request', lambda r: outside.append(r.url) if not r.url.startswith('file:') else None)
            phone.goto(saved.resolve().as_uri())
            expect(phone.get_by_role('heading', name='My plan')).to_be_visible()
            expect(phone.locator('.exam')).to_have_count(1)
            require(phone.evaluate('() => document.documentElement.scrollWidth <= innerWidth') and not outside, 'phone page fits and loads nothing')
            phone.close()
            # USER D293, D294 (P3 (a)): the same plan as a calendar file (.ics) for any calendar, and one exam on
            # Google Calendar's own page, its address built by the backend and opened in the system browser.
            with page.expect_download() as info:
                panel.get_by_role('button', name='📅 Calendar file (.ics)').click()
            calendar = info.value
            require(re.fullmatch(r'desmou-calendar-\d{4}-\d{2}-\d{2}\.ics', calendar.suggested_filename), 'calendar file name')
            saved_ics = Path(tempfile.mkdtemp(prefix='desmou-ics-')) / calendar.suggested_filename
            calendar.save_as(saved_ics)
            ics = saved_ics.read_bytes().decode('utf-8')
            require(ics.startswith('BEGIN:VCALENDAR\r\n') and ics.endswith('END:VCALENDAR\r\n') and ics.count('BEGIN:VEVENT') == 1
                    and evidence['date'].replace('-', '') in ics.replace('\r\n ', ''), 'calendar file content')
            expect(panel.locator('.planner-status')).to_contain_text('calendar file')
            opened = []
            server.opener = opened.append
            panel.get_by_role('button', name='Schedule', exact=True).click()
            google = panel.locator('.planner-exam .planner-google')
            expect(google).to_have_count(1)
            require('Nothing else is sent' in (google.get_attribute('title') or ''), 'the Google button says what is sent')
            google.click()
            expect(panel.locator('.planner-status')).to_contain_text('Google Calendar opened')
            require(len(opened) == 1 and opened[0].startswith('https://calendar.google.com/calendar/render?action=TEMPLATE&text=')
                    and 'dates=' + evidence['date'].replace('-', '') in opened[0], 'Google Calendar page: %r' % opened)
            panel.get_by_role('button', name='Notes', exact=True).click()
        else:
            panel.locator('.planner-card select').first.select_option(label='Synthetic browser acceptance note')
            expect(note).to_have_value('Synthetic browser acceptance note')
        tool(page, '#lang').select_option('el')
        expect(page.locator('html')).to_have_attribute('lang', 'el')
        expect(panel.get_by_role('heading', name='Προσωπικός προγραμματισμός')).to_be_visible()
        expect(note).to_have_value('Synthetic browser acceptance note')
        require(not errors, 'browser JavaScript error')
        require(not foreign, 'unexpected non-local browser request')
        return {'startup_ms': round(startup_ms, 2), 'courses': evidence['courses'], 'exams': evidence['exams']}
    finally:
        context.close()


def main():
    from playwright.sync_api import sync_playwright
    from tools.docking_e2e import run_docking
    from tools.pdf_e2e import run_pdf
    from tools.synthetic_cache import offline_public_sources, seed
    with tempfile.TemporaryDirectory(prefix='desmou-e2e-') as root, sync_playwright() as playwright, offline_public_sources() as offline:
        refs = seed(root)
        start = time.perf_counter()
        browser = launch_engine(playwright)
        launch_ms = (time.perf_counter() - start) * 1000
        try:
            with running_server(root) as server:
                first = run_session(browser, server, True)
            with running_server(root) as server:
                second = run_session(browser, server, False)
            require(offline.attempts_seen >= 1, 'explicit refresh did not reach the controlled transport')
            print(json.dumps({'a2_browser': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'controlled offline',
                              'refresh_attempts_refused': offline.attempts_seen, 'first': first, 'restart': second,
                              'headless_launch_ms': round(launch_ms, 2)}))
            with running_server(root) as server:
                docking = run_docking(browser, server)
            layout = docking.pop('layout')  # never print private layout metadata
            with running_server(root) as server:
                restart = run_docking(browser, server, layout)
            print(json.dumps({'a3_docking_browser': 'passed', 'restart': restart, **docking}))
            with running_server(root) as server:
                preview = run_pdf(browser, server, refs)
            layout = preview.pop('layout')
            with running_server(root) as server:
                restart = run_pdf(browser, server, refs, layout)
            print(json.dumps({'a3_pdf_browser': 'passed', 'restart': restart, **preview}))
        finally:
            browser.close()


if __name__ == '__main__':
    main()
