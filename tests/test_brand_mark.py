"""D421: one mark, written by tools/brand_mark.py into every file that shows it, the same everywhere, in the colours the owner asked for
(red to pink, light blue to deep blue), self-contained, still as a picture, and with its interaction scoped to .dm-mark."""
import re
import unittest
from pathlib import Path

from tools import brand_mark

BRAND = Path(__file__).resolve().parents[1] / 'web' / 'brand' / 'desmou'
MARKED = ('icon.svg', 'logo-dark.svg', 'logo-light.svg', 'intro.svg')


class BrandMark(unittest.TestCase):
    def test_the_files_are_up_to_date_with_the_script(self):
        for name, text in brand_mark.files().items():
            self.assertEqual((BRAND / name).read_text(encoding='utf-8'), text, name + ': python -m tools.brand_mark --write')
        self.assertEqual(brand_mark.main(['--check']), 0)

    def test_the_same_mark_everywhere(self):
        body, defs = brand_mark.mark_body(), brand_mark.mark_defs()
        for name in MARKED:
            text = (BRAND / name).read_text(encoding='utf-8')
            self.assertEqual(text.count(body), 1, name)
            self.assertEqual(text.count(defs), 1, name)
        # the page's copy of the mark is the window's icon: index.html's favicon and header picture are that file
        page = (BRAND.parents[1] / 'index.html').read_text(encoding='utf-8')
        self.assertIn('<link rel="icon" type="image/svg+xml" href="/brand/desmou/icon.svg">', page)
        self.assertIn('<img class="mk" src="/brand/desmou/icon.svg"', page)

    def test_the_owners_colours(self):
        icon = (BRAND / 'icon.svg').read_text(encoding='utf-8')
        blue = re.search(r'<linearGradient id="dm-blue"[^>]*><stop stop-color="(#[0-9A-F]{6})"/><stop offset="1" stop-color="(#[0-9A-F]{6})"/>', icon)
        red = re.search(r'<linearGradient id="dm-red"[^>]*><stop stop-color="(#[0-9A-F]{6})"/><stop offset="1" stop-color="(#[0-9A-F]{6})"/>', icon)
        self.assertEqual(blue.groups(), (brand_mark.SKY, brand_mark.DEEP))
        self.assertEqual(red.groups(), (brand_mark.RED, brand_mark.PINK))
        rgb = lambda h: tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
        sky, deep, r, pink = rgb(brand_mark.SKY), rgb(brand_mark.DEEP), rgb(brand_mark.RED), rgb(brand_mark.PINK)
        self.assertTrue(sky[2] > sky[0] and sum(sky) > sum(deep) + 150 and deep[2] > 2 * deep[0], 'light blue to deep blue')
        self.assertTrue(r[0] > r[2] and pink[2] > r[2] + 60 and pink[0] > 200, 'red to pink')
        self.assertIn('stroke="url(#dm-blue)"', icon)
        self.assertIn('stroke="url(#dm-red)"', icon)
        for name in ('wordmark-dark.svg', 'wordmark-light.svg', 'logo-dark.svg', 'logo-light.svg', 'intro.svg'):
            self.assertIn('fill="url(#dm-mou-fill)"', (BRAND / name).read_text(encoding='utf-8'), name)

    def test_self_contained_and_still_as_a_picture(self):
        for name in brand_mark.files():
            text = (BRAND / name).read_text(encoding='utf-8')
            self.assertEqual(re.findall(r'https?://[^"\s]+', text), ['http://www.w3.org/2000/svg'], name)
            for word in ('<script', 'href="http', '<image', '<text', 'foreignObject', 'onload', '@import'):
                self.assertNotIn(word, text, name)
            self.assertLess(len(text.encode('utf-8')), 64_000, name)
            ids = re.findall(r'\sid="([^"]+)"', text)
            self.assertEqual(len(ids), len(set(ids)), name)
        icon = (BRAND / 'icon.svg').read_text(encoding='utf-8')
        self.assertNotIn('<style', icon)  # the page allows only its own stylesheets (style-src 'self'): the rules are in web/brand.css
        css = brand_mark.CSS.read_text(encoding='utf-8')
        self.assertEqual(css.count(brand_mark.CSS_BEGIN), 1)
        self.assertIn(brand_mark.CSS_BEGIN + brand_mark.MARK_STYLE + brand_mark.CSS_END, css)
        # nothing moves by itself: every animation rule waits for the page's hover or busy class, and every rule is scoped to .dm-mark
        style = brand_mark.MARK_STYLE
        for rule in re.findall(r'([^{}]+)\{[^{}]*animation:(?!none)', style):
            self.assertTrue(all(':hover' in s or '.dm-busy' in s for s in rule.split(',')), rule)
        for selector in re.findall(r'(?:^|\})\s*([^@{}][^{}]*)\{', style):
            if not selector.strip().startswith(('0%', '12%', '78%', '100%', '@')):
                self.assertTrue(all(s.strip().startswith('.dm-mark') for s in selector.split(',')), selector)
        self.assertIn('prefers-reduced-motion:reduce', style)
        # the pulse and the light are hidden by their own attributes, so a picture without the style (the lockups) never shows them
        for name in ('logo-dark.svg', 'logo-light.svg'):
            text = (BRAND / name).read_text(encoding='utf-8')
            self.assertNotIn('<style', text, name)
            self.assertEqual(len(re.findall(r'class="dm-pulse[^"]*"[^>]*opacity="0"', text)), 2, name)
            self.assertIn('class="dm-sheen" cx="64" cy="64" r="60" fill="url(#dm-light)" opacity="0"', text)

    def test_the_startup_animation_ends_in_time(self):
        intro = (BRAND / 'intro.svg').read_text(encoding='utf-8')
        self.assertIn('prefers-reduced-motion:reduce', intro)
        for duration, delay in re.findall(r'animation:[\w-]+ ([0-9.]+)s ([0-9.]+)s', intro):
            self.assertLessEqual(float(duration) + float(delay), 2.0, (duration, delay))  # D378: gone after 2.2 s in any case

    def test_deterministic(self):
        self.assertEqual(brand_mark.files(), brand_mark.files())


if __name__ == '__main__':
    unittest.main()
