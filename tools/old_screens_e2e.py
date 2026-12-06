"""D368 browser acceptance of the older screens in the feel of the new shell (USER 20:26, «το ui και η αίσθηση ακόμη περιμένω να αλλάξουν»), fully offline,
on the synthetic seeded snapshot.
Checked on the real page, in Chromium, Firefox or WebKit, at 1440 and 800 px, in the light and the dark theme, and once at the largest text size: the feed
(«Τι νέο»), the Forum, the Inbox, the personal planner, the map of connections, Organize and the GitHub workflow each open; none of them scrolls the page
sideways; the head of each is quiet (no border, no background) and every card is a card of the page (the page's radius, a hairline, nothing clipped); the
text of a card is smaller than the page's body text; **no `<section>` inside a view looks like a dock panel** (the fault that gave every section a 20 px
box, `overflow: hidden`, a flex layout and a 65vh height: `#docks section` reached the views' own sections), while the dock panels themselves keep their
box; the empty status line takes no room; the Discord card's main button is Discord's colour; Organize is a head and four cards and keeps every id of
before. The page makes no request outside its own origin and raises no error.
"""
from tools.e2e_engine import launch as launch_engine  # USER D257: chromium, firefox or webkit
import json
import tempfile
from urllib.parse import urlsplit

from tools.browser_e2e import foreign_request, list_view, require, running_server
from tools.e2e_wait import wait_js  # D130: no eval in the page (strict CSP)

VIEWS = (  # the docked kind, the root the view draws, and what shows that its content (not a «Working…» line) is drawn
    ('feed', '.feed-view', '.feed-sec'),
    ('forum', '.forum-root', '.forum-root .planner-card'),
    ('inbox', '.inbox-root', '.inbox-root .inbox-drop'),
    ('planner', '.planner-root', '.planner-root .planner-card'),
    ('connections', '.conn-view', '.conn-scroll'),
    ('organize', '.org-root', '.org-root .planner-card'),
    ('github', '.wf-root', '.wf-root .planner-card'),  # CI 47705960821: measured while the view still said «Working…» (a paragraph 28 px under the head)
)

LOOK = """(root) => {
  const el = document.querySelector(root);
  if (!el) return null;
  const css = (e) => getComputedStyle(e);
  const rem = parseFloat(css(document.documentElement).fontSize);
  const radius = parseFloat(css(document.documentElement).getPropertyValue('--s-r'));
  const box = el.getBoundingClientRect();
  const out = {rem, radius, right: Math.round(box.right), width: window.innerWidth,
               pageScroll: document.documentElement.scrollWidth - window.innerWidth, problems: []};
  const cards = el.querySelectorAll('.planner-card,.discord-card,.inbox-forum,.inbox-entry');
  out.cards = cards.length;
  for (const c of cards) {
    const s = css(c), r = c.getBoundingClientRect();
    if (parseFloat(s.borderTopLeftRadius) < 16) out.problems.push('card radius ' + s.borderTopLeftRadius + ' on ' + c.className);
    if (parseFloat(s.borderTopWidth) !== 1) out.problems.push('card border ' + s.borderTopWidth + ' on ' + c.className);
    if (s.overflow === 'hidden') out.problems.push('card clips its content: ' + c.className);
    if (r.right > box.right + 1) out.problems.push('card wider than its view: ' + c.className);
    for (const p of c.querySelectorAll(':scope>p')) if (parseFloat(css(p).fontSize) > rem * 0.95) out.problems.push('card text larger than the body text: ' + css(p).fontSize);
  }
  const head = el.querySelector('.planner-head');
  out.head = !!head;
  if (head) {
    const s = css(head);
    if (parseFloat(s.borderTopWidth) !== 0) out.problems.push('the head has a border');
    if (s.backgroundColor !== 'rgba(0, 0, 0, 0)') out.problems.push('the head has a background ' + s.backgroundColor);
  }
  for (const s of el.querySelectorAll('section')) {
    const c = css(s);
    if (c.maxHeight !== 'none') out.problems.push('a section of the view is a dock panel (max-height ' + c.maxHeight + '): ' + s.className);
    if (c.overflow === 'hidden' && !s.classList.contains('dock-group')) out.problems.push('a section of the view clips its content: ' + s.className);
  }
  if (head) {  // the empty status line is a live region that takes no room: the first thing after the head is one gap (14 px) away
    let next = head.nextElementSibling;
    while (next && next.matches('.planner-status:empty')) next = next.nextElementSibling;
    const gap = next ? next.getBoundingClientRect().top - head.getBoundingClientRect().bottom : 0;
    out.gap = Math.round(gap);
    if (gap > 18) out.problems.push('the head is ' + Math.round(gap) + ' px above what follows it (an empty status line takes room)');
  }
  const discord = el.querySelector('.discord-card [data-discord-open]');
  out.discord = discord ? css(discord).backgroundColor : null;
  const org = el.matches('.org-root') ? [...el.children].map((c) => c.className) : null;
  out.org = org;
  return out;
}"""

DOCK = """() => {
  const g = document.querySelector('#docks>section.dock-group:not([hidden]):not(.strip-page)');
  if (!g) return null;
  const s = getComputedStyle(g), radius = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--s-r'));
  return {radius: parseFloat(s.borderTopLeftRadius), expected: radius, border: s.borderTopWidth, overflow: s.overflow, display: s.display};
}"""


def settle(page, theme, size):
    page.evaluate('([t, s]) => settingsWorkspaceSave({theme: t, text_size: s})', [theme, size])
    wait_js(page, "() => document.documentElement.dataset.theme === '%s' && document.documentElement.dataset.size === '%s'" % (theme, size))


def run(browser, root, out):
    from playwright.sync_api import expect
    seen = {}
    with running_server(root) as server:
        for width, themes, size in ((1440, ('light', 'dark'), 'normal'), (800, ('light', 'dark'), 'normal'), (800, ('light',), 'largest')):
            context = browser.new_context(viewport={'width': width, 'height': 900}, service_workers='block')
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
                for theme in themes:
                    settle(page, theme, size)
                    for kind, selector, drawn in VIEWS:
                        where = '%s at %d px, %s, text %s' % (kind, width, theme, size)
                        page.evaluate('(k) => dockOpen(k)', kind)
                        expect(page.locator(selector).first).to_be_visible()
                        expect(page.locator(drawn).first).to_be_visible()  # the content, after the view's own questions have been answered
                        look = page.evaluate(LOOK, selector)
                        require(look is not None, where + ': the view did not draw')
                        require(look['problems'] == [], where + ': %r' % look['problems'][:4])
                        require(look['pageScroll'] <= 1, where + ': the page scrolls sideways by %d px' % look['pageScroll'])
                        if kind in ('forum', 'inbox', 'planner', 'organize', 'github'):
                            require(look['head'], where + ': no head')
                            require(look['cards'] >= 1, where + ': no card')
                        if kind == 'forum':
                            require(look['discord'] == 'rgb(88, 101, 242)', where + ': the Discord button is %r' % look['discord'])
                        if kind == 'organize':
                            require(look['org'] == ['planner-head'] + ['planner-card'] * 4, where + ': organize is %r' % look['org'])
                            for ident in ('org-open-all', 'org-update', 'org-message', 'org-proposal', 'org-copy'):
                                require(page.locator('.org-root #' + ident).count() == 1, where + ': #%s is gone' % ident)
                            require(page.locator('#org-message').get_attribute('role') == 'status', where + ': the message is not a status')
                        if kind == 'feed':
                            require(page.evaluate("() => getComputedStyle(document.querySelector('.feed-sec')).display") == 'grid', where + ': the sections are not the feed\'s grid')
                        seen[where] = look['cards']
                    dock = page.evaluate(DOCK)
                    require(dock is not None, 'no dock panel at %d px' % width)
                    require(dock['radius'] == dock['expected'] and dock['border'] == '1px' and dock['overflow'] == 'hidden' and dock['display'] == 'flex',
                            'the dock panels lost their box at %d px, %s: %r' % (width, theme, dock))
                require(not errors, 'browser errors %r' % errors[:3])
                require(not foreign, 'requests outside the page\'s origin: %r' % foreign[:3])
            finally:
                context.close()
    out['views_checked'] = len(seen)


def main():
    from playwright.sync_api import sync_playwright
    from tools.synthetic_cache import offline_public_sources, seed
    out = {}
    with tempfile.TemporaryDirectory(prefix='desmou-oldscreens-e2e-') as root, sync_playwright() as playwright, offline_public_sources():
        seed(root)
        browser = launch_engine(playwright)
        try:
            run(browser, root, out)
        finally:
            browser.close()
    print(json.dumps({'old_screens_e2e': 'passed', 'source': 'synthetic seeded snapshot', 'network': 'none', **out}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
