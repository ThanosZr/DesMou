"""Developer-only Chromium acceptance of the private settings (iteration 10), fully offline.

Two sessions on one synthetic data root, like tools.browser_e2e: the first chooses the R57
course-list alternatives in the settings dialog, marks a course favourite from its page,
types an unsaved planner note and then loses the page without saving (a crash: the
context is closed, no save, no unload handler run); the second checks that the settings,
the favourite and the draft (R-18) came back, discards the draft, checks the R58 relay
address rule and measures the real list refresh (browse(), DOM included) at 200 and 2000
synthetic courses. Synthetic data only, no network; not a physical-desktop result.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import sys
import tempfile
import time
from pathlib import Path
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, require, running_server, list_view, tool
from tools.e2e_wait import wait_js  # D130: no eval in the page (strict CSP)

NOTE = 'Μισή λύση · unsaved draft'
REFRESH_JS = '''([n, mode, basis]) => {
    const real = data;
    const courses = Array.from({length: n}, (_, i) => {const title = (i % 2 ? 'Μάθημα ' : 'Course ') + i;
        return {id: 'k' + i, title, titles: [title], semesters: i % 11 ? [1 + (i % 10)] : [], unresolved: false};});
    const exams = courses.flatMap((c, i) => Array.from({length: 25}, (_, j) => ({course_id: c.id, year: 2000 + ((i + j) % 25)})));
    data = {...real, courses, exams, folders: [], artifacts: []};
    const saved = settingsValue.course_list;
    settingsValue.course_list = {...saved, group: mode, year_basis: basis, filter: 'all'};
    const times = [];
    let first;
    try {
        // The first refresh after a catalogue change builds the derived index (exam basis).
        let t0 = performance.now(); browse(); first = performance.now() - t0;
        for (let k = 0; k < 40; k++) { t0 = performance.now(); browse(); times.push(performance.now() - t0); }
    } finally { settingsValue.course_list = saved; data = real; browse(); }
    times.sort((a, b) => a - b);
    return {courses: n, exams: exams.length, group: mode, year_basis: basis, first_ms: +first.toFixed(2), samples: times.length,
            p50_ms: +times[19].toFixed(2), p95_ms: +times[37].toFixed(2), max_ms: +times[39].toFixed(2)};
}'''
# U1 (D272): every row of the list has its star, and each is pressed (★).
ALL_STARRED = 'xs => xs.length > 0 && xs.every(x => x.getAttribute("aria-pressed") === "true")'


def session(browser, server, root, first):
    from playwright.sync_api import expect
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, service_workers='block')
    page = context.new_page()
    page.set_default_timeout(15000)
    errors, foreign = [], []
    origin = urlsplit(server.origin)
    page.on('request', lambda r: foreign.append(True) if foreign_request(r.url, origin) else None)
    page.on('pageerror', lambda e: errors.append(str(e)))
    drafts = Path(root) / 'private' / 'planner-drafts.json'
    out = {}
    closed = False
    try:
        page.goto(server.origin + '/#' + server.secret + ':en')
        expect(page.locator('#state')).to_have_text('Local cache loaded')
        list_view(page)
        wait_js(page, '() => settingsLoaded === true')
        course = page.evaluate('() => data.courses.find(c => c.semesters.length) || data.courses[0]')
        dialog = page.locator('#settings-dialog')
        if first:
            require(page.locator('#courses .course-group').count() == 0 and page.locator('#courses .k-cat').count() > 0, 'default list: the shell\'s own semester heads')
            require(page.locator('#courses button[data-cm-course]').count() == page.evaluate('() => data.courses.length'), 'default list must show every course (its folded groups opened)')
            # Keyboard path: the dialog opens with focus on its first control, Esc closes it.
            tool(page, '#settings-open').click()
            expect(dialog).to_be_visible()
            require(page.evaluate('() => document.activeElement.id') == 'settings-group', 'focus on the first setting')
            page.keyboard.press('Escape')
            expect(dialog).to_be_hidden()
            tool(page, '#settings-open').click()
            page.locator('#settings-group').select_option('year')
            page.locator('#settings-basis').select_option('study')
            page.locator('#settings-save').click()
            expect(page.locator('#settings-status')).to_have_text('Saved locally')
            year = -(-course['semesters'][0] // 2) if course['semesters'] else None
            heading = ('Year %d' % year) if year else 'Unknown'
            expect(page.locator('#courses .k-cat', has_text=heading).first).to_be_visible()  # «Ανά έτος»: the heads are the shell's own
            page.locator('#settings-close').click()
            # Favourite from the course page; the list marks it.
            page.locator('#courses button[data-cm-course]', has_text=course['title']).first.click()
            star = page.locator('.panel .course-favorite').first
            expect(star).to_have_attribute('aria-pressed', 'false')
            star.click()
            expect(star).to_have_attribute('aria-pressed', 'true')
            expect(page.locator('#courses .row-star[data-favorite-course="%s"]' % course['id']).first).to_have_attribute('aria-pressed', 'true')  # U1: the row's star
            tool(page, '#settings-open').click()
            page.locator('#settings-filter').select_option('favorites')
            page.locator('#settings-basis').select_option('exam')
            page.locator('#settings-save').click()
            expect(page.locator('#settings-status')).to_have_text('Saved locally')
            page.locator('#settings-close').click()
            expect(page.locator('#courses button[data-cm-course]')).to_have_count(page.evaluate(
                'id => settingsCourseGroups(data.courses, data, settingsValue.course_list).reduce((n, g) => n + g.courses.length, 0)', course['id']))
            require(page.locator('#courses .row-star').evaluate_all(ALL_STARRED), 'favourites only')
            # R-18: an unsaved note, then the page is lost without a save.
            page.locator('#planner').click()
            panel = page.locator('.planner-root')
            panel.get_by_role('button', name='Notes', exact=True).click()
            panel.locator('textarea').fill(NOTE)
            deadline = time.monotonic() + 10
            while not (drafts.is_file() and NOTE in drafts.read_text(encoding='utf-8')):
                require(time.monotonic() < deadline, 'draft not kept within 10 s')
                page.wait_for_timeout(100)
            out['draft_kept_after_ms'] = round((10 - (deadline - time.monotonic())) * 1000)
            require(sys.platform == 'win32' or drafts.stat().st_mode & 0o777 == 0o600, 'drafts file must be private (0600)')
            require(not errors and not foreign, 'errors %r / foreign requests %d' % (errors[:3], len(foreign)))
            context.close()  # the crash: no save, no unload handler
            closed = True
            return out
        # Second session: everything came back.
        value = page.evaluate('() => settingsValue')
        require(value['course_list'] == {'group': 'year', 'year_basis': 'exam', 'filter': 'favorites', 'favorites': [course['id']], 'view': 'map'},
                'settings restored: %r' % value['course_list'])
        require(page.locator('#courses .row-star').evaluate_all(ALL_STARRED), 'favourites only after restart')
        if not page.locator('.planner-root').count():
            page.locator('#planner').click()
        panel = page.locator('.planner-root')
        panel.get_by_role('button', name='Notes', exact=True).click()
        notice = panel.locator('.planner-recovered')
        expect(notice).to_contain_text('1 unsaved planner change(s) recovered')
        expect(panel.locator('textarea')).to_have_value(NOTE)
        notice.get_by_role('button', name='Discard recovered').click()
        expect(notice).to_have_count(0)
        expect(panel.locator('textarea')).to_have_value('')
        deadline = time.monotonic() + 10
        while drafts.exists():
            require(time.monotonic() < deadline, 'discarded draft still stored after 10 s')
            page.wait_for_timeout(100)
        # Turning the setting off keeps nothing on disk.
        tool(page, '#settings-open').click()
        page.locator('#settings-drafts').uncheck()
        page.locator('#settings-save').click()
        expect(page.locator('#settings-status')).to_have_text('Saved locally')
        panel.locator('textarea').fill('not kept')
        page.wait_for_timeout(2600)
        require(not drafts.exists(), 'drafts kept although the setting is off')
        # R58: the relay route needs an https address; nothing is sent from the dialog.
        page.locator('#settings-route').select_option('relay')
        page.locator('#settings-save').click()
        expect(page.locator('#settings-status')).to_have_text('The relay route needs an https address.')
        page.locator('#settings-relay').fill('http://relay.example.org')
        page.locator('#settings-save').click()
        expect(page.locator('#settings-status')).to_have_text('The relay route needs an https address.')
        page.locator('#settings-relay').fill('https://desmou-submit.example.workers.dev')
        page.locator('#settings-license').select_option('CC0-1.0')
        page.locator('#settings-save').click()
        expect(page.locator('#settings-status')).to_have_text('Saved locally')
        # Defaults keep the favourites; Greek labels follow the language switch.
        page.locator('#settings-defaults').click()
        page.locator('#settings-save').click()
        expect(page.locator('#settings-status')).to_have_text('Saved locally')
        value = page.evaluate('() => settingsValue')
        require(value['course_list']['favorites'] == [course['id']] and value['course_list']['group'] == 'none'
                and value['contribution']['route'] == 'maintainer', 'defaults keep favourites')
        page.locator('#settings-close').click()
        tool(page, '#lang').select_option('el')
        expect(page.locator('#settings-open')).to_have_text('⚙ Ρυθμίσεις')
        out['list_refresh'] = [page.evaluate(REFRESH_JS, [n, mode, basis]) for n in (200, 2000)
                               for mode, basis in (('none', 'study'), ('semester', 'study'), ('year', 'study'), ('year', 'exam'))]
        require(not errors and not foreign, 'errors %r / foreign requests %d' % (errors[:3], len(foreign)))
        return out
    finally:
        if not closed:
            context.close()


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    with tempfile.TemporaryDirectory(prefix='desmou-settings-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        browser = launch_engine(playwright)
        try:
            with running_server(root) as server:
                first = session(browser, server, root, True)
            with running_server(root) as server:
                second = session(browser, server, root, False)
        finally:
            browser.close()
    print(json.dumps({'settings_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'controlled offline',
                      'first': first, 'restart': second}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
