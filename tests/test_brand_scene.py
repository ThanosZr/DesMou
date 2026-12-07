"""D385: the startup picture's scene is what tools/brand_scene.py writes, self-contained, and its still twin has no motion."""
import re
import unittest
from pathlib import Path

from tools import brand_scene

BRAND = Path(__file__).resolve().parents[1] / 'web' / 'brand' / 'desmou'


class BrandScene(unittest.TestCase):
    def test_the_files_are_up_to_date_with_the_script(self):
        for name, still in brand_scene.FILES.items():
            self.assertEqual((BRAND / name).read_text(encoding='utf-8'), brand_scene.build(still), name + ': python -m tools.brand_scene --write')

    def test_self_contained_and_quiet(self):
        for name in brand_scene.FILES:
            text = (BRAND / name).read_text(encoding='utf-8')
            self.assertEqual(re.findall(r'https?://[^"\s]+', text), ['http://www.w3.org/2000/svg'], name)  # nothing fetched
            for word in ('<script', 'href="http', '<image', '<text', 'foreignObject', 'onload', '@import'):
                self.assertNotIn(word, text, name)  # no script, no picture or font from elsewhere, no sign that says anything
            self.assertLess(len(text.encode('utf-8')), 64_000, name)

    def test_the_still_picture_has_no_motion(self):
        still = (BRAND / 'scene-miami-still.svg').read_text(encoding='utf-8')
        for word in ('animation', '@keyframes', 'pathLength', '--d:'):
            self.assertNotIn(word, still)
        moving = (BRAND / 'scene-miami.svg').read_text(encoding='utf-8')
        self.assertIn('prefers-reduced-motion:reduce', moving)
        # the animation ends within D378's limit: no delay plus duration beyond 2.2 s
        for delay in re.findall(r'--d:([0-9.]+)s', moving):
            self.assertLess(float(delay) + 0.8, 2.2, delay)

    def test_deterministic(self):
        self.assertEqual(brand_scene.build(False), brand_scene.build(False))


if __name__ == '__main__':
    unittest.main()
