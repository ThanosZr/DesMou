"""D2 (USER D285 (2), D308): the light and dark themes of web/theme.css, made by tools/theme_build.py."""
from pathlib import Path
import re
import unittest

from tools import theme_build as tb

ROOT = Path(__file__).resolve().parents[1]


def luminance(hex6):
    r, g, b = (tb.srgb_to_linear(int(hex6[k:k + 2], 16) / 255) for k in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


class ThemeTests(unittest.TestCase):
    def test_stylesheets_and_theme_are_up_to_date(self):
        # A colour written as a literal, or theme.css edited by hand, fails here until
        # `python -m tools.theme_build --write` is run.
        stale = [p.name for p, text in tb.build().items() if p.read_text(encoding='utf-8') != text]
        self.assertEqual(stale, [])

    def test_no_literal_colour_left_in_a_declaration(self):
        for path in tb.sheets():
            with self.subTest(sheet=path.name):
                plain = tb.masked(path.read_text(encoding='utf-8'))
                left = [m.group(0) for b in tb.BLOCK.finditer(plain) for m in tb.LITERAL.finditer(plain, b.start(), b.end())]
                self.assertEqual(left, [])

    def test_every_variable_is_defined_light_as_itself_and_dark(self):
        theme = tb.THEME.read_text(encoding='utf-8')
        light = dict(re.findall(r'--k-([0-9a-f]{6,8}):#([0-9a-f]{6,8});', next(x for x in theme.split('\n') if x.startswith(':root{'))))
        blocks = [line for line in theme.split('\n') if line.startswith(('html[data-theme=dark]', '@media (prefers-color-scheme:dark)'))]
        self.assertEqual(len(blocks), 2)
        dark = [dict(re.findall(r'--k-([0-9a-f]{6,8}):#([0-9a-f]{6,8});', b)) for b in blocks]
        self.assertEqual(dark[0], dark[1])  # chosen dark and the system's dark are the same colours
        used = set()
        for path in tb.sheets():
            used.update(tb.TOKEN.findall(path.read_text(encoding='utf-8')))
        self.assertEqual(set(light), used)
        self.assertEqual(set(dark[0]), used)
        for token, value in light.items():
            self.assertEqual(token, value)  # the light theme is DesMou's own colours, unchanged
        for token, value in dark[0].items():
            self.assertEqual(value, tb.dark(token))

    def test_tokenize_leaves_selectors_comments_and_strings(self):
        css = ('#discovery-dialog{color:#20364a;background:white;white-space:nowrap}/* #fff */'
               'a::before{content:"#abc"}@media (x){#q{border:1px solid #CAD7E4aa;box-shadow:0 0 0 1px #17344d55}}'
               '.b{background:color-mix(in srgb,var(--accent) 15%,#fff)}')
        self.assertEqual(tb.tokenize(css),
                         '#discovery-dialog{color:var(--k-20364a);background:var(--k-ffffff);white-space:nowrap}/* #fff */'
                         'a::before{content:"#abc"}@media (x){#q{border:1px solid var(--k-cad7e4aa);box-shadow:0 0 0 1px var(--k-17344d55)}}'
                         '.b{background:color-mix(in srgb,var(--accent) 15%,var(--k-ffffff))}')
        self.assertEqual(tb.tokenize(tb.tokenize(css)), tb.tokenize(css))  # running it again changes nothing

    def test_dark_is_navy_and_readable(self):
        surfaces = ('ffffff', 'f7fafc', 'eaf0f6')  # panels, dialogs, the page
        for s in surfaces:
            L, C, H = tb.oklch(tb.dark(s))
            self.assertTrue(0.2 < L < 0.32 and C > 0.03 and 220 < H < 270, (s, L, C, H))  # the navy of the D1 mockup
        # Surfaces keep their order: the page darker than its panels, as the mockup's sidebar.
        self.assertLess(tb.oklch(tb.dark('eaf0f6'))[0], tb.oklch(tb.dark('ffffff'))[0])
        # Borders stay visible: lighter than the surfaces they divide.
        self.assertGreater(tb.oklch(tb.dark('cad7e4'))[0], tb.oklch(tb.dark('ffffff'))[0] + 0.05)
        # Text (WCAG AA 4.5:1) and accents (3:1) on every surface, in the dark theme as in the light one.
        for text in ('20364a', '17344d', '536d81', '000000'):
            for s in surfaces:
                self.assertGreaterEqual(contrast(tb.dark(text), tb.dark(s)), 4.5, (text, s))
        for accent in ('2888c7', 'dc2626', 'b45309', '7c3aed'):
            for s in surfaces:
                self.assertGreaterEqual(contrast(tb.dark(accent), tb.dark(s)), 3.0, (accent, s))
        self.assertEqual(tb.dark('17344d55'), '17344d55')  # a shadow stays a shadow

    def test_every_page_loads_the_theme_first_and_the_server_serves_it(self):
        from desmou.api.server import ASSETS
        self.assertEqual(ASSETS['/theme.css'], ('theme.css', 'text/css; charset=utf-8'))
        self.assertEqual(ASSETS['/shell.css'], ('shell.css', 'text/css; charset=utf-8'))  # D3
        for page in ('index.html', 'viewhost.html'):
            with self.subTest(page=page):
                html = (ROOT / 'web' / page).read_text(encoding='utf-8')
                links = re.findall(r'<link rel="stylesheet" href="(/[^"]+)"', html)
                self.assertEqual(links[0], '/theme.css')
                self.assertIn('/app.css', links)
                self.assertGreater(links.index('/shell.css'), links.index('/app.css'))  # D3: after DesMou's own, over it

    def test_the_check_mode_reports_a_stale_sheet(self):
        import contextlib
        import io
        from unittest import mock
        sheets = tb.sheets()
        real = Path.read_text

        def stale(self, *a, **k):
            text = real(self, *a, **k)
            return text + '.x{color:#123456}' if self == sheets[0] else text
        with mock.patch.object(Path, 'read_text', stale), contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(tb.main(['--check']), 1)
        self.assertIn(sheets[0].name, err.getvalue())


if __name__ == '__main__':
    unittest.main()
