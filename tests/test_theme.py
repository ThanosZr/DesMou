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

    def test_every_variable_is_defined_in_every_theme(self):
        """D346: the light theme (neutral, as Instagram's) and the dark one in three depths, dim, dark and black."""
        theme = tb.THEME.read_text(encoding='utf-8')
        light = dict(re.findall(r'--k-([0-9a-f]{6,8}):#([0-9a-f]{6,8});', next(x for x in theme.split('\n') if x.startswith(':root{'))))
        blocks = {name: next(x for x in theme.split('\n') if x.startswith(start)) for name, start in (
            ('dim', 'html[data-theme=dim]'), ('black', 'html[data-theme=black]'), ('dark', 'html[data-theme=dark]'),
            ('system', '@media (prefers-color-scheme:dark)'))}
        parsed = {n: dict(re.findall(r'--k-([0-9a-f]{6,8}):#([0-9a-f]{6,8});', b)) for n, b in blocks.items()}
        self.assertEqual(parsed['dark'], parsed['system'])  # chosen dark and the system's dark are the same colours
        # The system's dark must not override a dim or black chosen on a dark computer: its selector leaves them out.
        self.assertIn(':not([data-theme=light]):not([data-theme=dim]):not([data-theme=black])', blocks['system'])
        used = set()
        for path in tb.sheets():
            used.update(tb.TOKEN.findall(path.read_text(encoding='utf-8')))
        self.assertEqual(set(light), used)
        for n in parsed:
            self.assertEqual(set(parsed[n]), used, n)
        for token, value in light.items():
            self.assertEqual(value, tb.light(token), token)
        for token in used:
            self.assertEqual(parsed['dark'][token], tb.dark(token))
            self.assertEqual(parsed['dim'][token], tb.dark(token, 'dim'))
            self.assertEqual(parsed['black'][token], tb.dark(token, 'black'))
        self.assertTrue(all('color-scheme:dark;' in b for b in blocks.values()))  # dim, black, dark, the system's

    def test_tokenize_leaves_selectors_comments_and_strings(self):
        css = ('#discovery-dialog{color:#20364a;background:white;white-space:nowrap}/* #fff */'
               'a::before{content:"#abc"}@media (x){#q{border:1px solid #CAD7E4aa;box-shadow:0 0 0 1px #17344d55}}'
               '.b{background:color-mix(in srgb,var(--accent) 15%,#fff)}')
        self.assertEqual(tb.tokenize(css),
                         '#discovery-dialog{color:var(--k-20364a);background:var(--k-ffffff);white-space:nowrap}/* #fff */'
                         'a::before{content:"#abc"}@media (x){#q{border:1px solid var(--k-cad7e4aa);box-shadow:0 0 0 1px var(--k-17344d55)}}'
                         '.b{background:color-mix(in srgb,var(--accent) 15%,var(--k-ffffff))}')
        self.assertEqual(tb.tokenize(tb.tokenize(css)), tb.tokenize(css))  # running it again changes nothing

    SURFACES = ('ffffff', 'f7fafc', 'eaf0f6')  # panels, dialogs, the page

    def readable(self, convert, theme):
        for text in ('20364a', '17344d', '536d81', '000000'):  # WCAG AA 4.5:1 on every surface
            for s in self.SURFACES:
                self.assertGreaterEqual(contrast(convert(text), convert(s)), 4.5, (theme, text, s))
        for accent in ('2888c7', 'dc2626', 'b45309', '7c3aed'):  # and 3:1 for accents
            for s in self.SURFACES:
                self.assertGreaterEqual(contrast(convert(accent), convert(s)), 3.0, (theme, accent, s))

    def test_light_is_neutral_and_readable(self):
        """D346: the blue-grey of the old look is neutral grey; the accents are Instagram's."""
        for s in self.SURFACES + ('17344d', '536d81', 'cad7e4'):
            self.assertLess(tb.oklch(tb.light(s))[1], 0.02, s)
        self.assertEqual((tb.light('2888c7'), tb.light('0095f6')), ('0088ee', '0088ee'))  # the blue of a link and a button
        self.assertEqual(tb.light('ffffff'), 'ffffff')
        self.assertGreater(tb.oklch(tb.light('f5f8fb'))[0], tb.oklch(tb.light('eef3f8'))[0])  # the page lighter than a pill, as before
        self.assertLess(tb.oklch(tb.light('17344d'))[0], 0.3)  # ink
        self.readable(tb.light, 'light')
        self.assertEqual(tb.light('17344d55'), tb.light('17344d') + '55')  # the alpha is kept

    def test_the_dark_theme_has_three_depths_all_neutral_and_readable(self):
        convert = {'dim': lambda c: tb.dark(c, 'dim'), 'dark': tb.dark, 'black': lambda c: tb.dark(c, 'black')}
        for name, conv in convert.items():
            for s in self.SURFACES:
                L, C, H = tb.oklch(conv(s))
                self.assertLess(C, 0.02, (name, s))  # graphite, not navy (D346)
                self.assertLess(L, 0.36, (name, s))
            # Surfaces keep their order: the page darker than its panels.
            self.assertLessEqual(tb.oklch(conv('eaf0f6'))[0], tb.oklch(conv('ffffff'))[0], name)
            # Borders stay visible: lighter than the surfaces they divide.
            self.assertGreater(tb.oklch(conv('cad7e4'))[0], tb.oklch(conv('ffffff'))[0] + 0.05, name)
            self.readable(conv, name)
            self.assertEqual(conv('17344d55')[6:], '55')  # the alpha is kept
        # The depths are ordered: black under dark under dim, at the panels and the page (the lines of the black one are the more visible, by design).
        for c in ('ffffff', 'f7fafc', 'eaf0f6'):
            self.assertLess(tb.oklch(convert['black'](c))[0], tb.oklch(convert['dark'](c))[0], c)
            self.assertLess(tb.oklch(convert['dark'](c))[0], tb.oklch(convert['dim'](c))[0], c)
        self.assertEqual(tb.dark('f5f8fb', 'black')[:2], '05')  # the page of the black theme is black for an OLED screen
        self.assertEqual(tb.dark('17344d55'), '17344d55')  # a shadow stays a shadow
        # Text and the accents are the same in the three: only the surfaces move.
        for c in ('17344d', '536d81', '2888c7'):
            self.assertEqual(convert['dark'](c), convert['black'](c))
        # The accents of the social look: the story ring is the same everywhere.
        for c in tb.RING:
            self.assertEqual((tb.light(c), tb.dark(c), tb.dark(c, 'dim'), tb.dark(c, 'black')), (c, c, c, c))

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
