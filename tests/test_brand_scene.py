"""D385, D390: the startup picture's scene and the home hero's scene (three layers and a still twin) are what tools/brand_scene.py writes, self-contained, and the still twins have no motion."""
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
        for name in brand_scene.HERO_FILES:
            self.assertEqual(brand_scene.build_hero(name), brand_scene.build_hero(name), name)

    def test_the_hero_files_are_up_to_date_and_self_contained(self):
        for name in brand_scene.HERO_FILES:
            text = (BRAND / name).read_text(encoding='utf-8')
            self.assertEqual(text, brand_scene.build_hero(name), name + ': python -m tools.brand_scene --write')
            self.assertEqual(re.findall(r'https?://[^"\s]+', text), ['http://www.w3.org/2000/svg'], name)
            for word in ('<script', 'href="http', '<image', '<text', 'foreignObject', 'onload', '@import', 'filter', 'url(http'):
                self.assertNotIn(word, text, name)
            self.assertLess(len(text.encode('utf-8')), 64_000, name)

    def test_the_hero_layers_move_and_the_still_twin_does_not(self):
        still = (BRAND / 'hero-miami-still.svg').read_text(encoding='utf-8')
        for word in ('animation', '@keyframes', 'pathLength'):
            self.assertNotIn(word, still)
        moving = [(BRAND / n).read_text(encoding='utf-8') for n in brand_scene.HERO_FILES if not n.endswith('still.svg')]
        self.assertEqual(len(moving), 3)
        for text in moving:
            self.assertIn('prefers-reduced-motion:reduce', text)  # the files also hold still where an <img> can be told so
            self.assertIn('infinite', text)  # a loop, never an end
        # the car crosses in the street layer only, and the still picture has none
        self.assertIn('class="car', moving[2])
        self.assertNotIn('class="car', still)

    def test_the_hero_loops_step_on_one_grid(self):
        # D390 / OPT-061: a layer is an <img>, painted again at every instant when anything in it changed; so every loop of a layer steps on the same grid
        # (durations and delays whole ticks of 1/10 s, 1/20 s for the haze), never continuously. The car alone is smooth, for the 4 s it is on the picture.
        pattern = re.compile(r'animation-duration:([0-9.]+)s;animation-delay:-([0-9.]+)s;animation-timing-function:(steps\((\d+)\)|step-end)')
        total = 0
        for name in ('hero-miami-sky.svg', 'hero-miami-city.svg', 'hero-miami-street.svg'):
            text = (BRAND / name).read_text(encoding='utf-8')
            found = pattern.findall(text)
            self.assertEqual(len(found), text.count('animation-duration:'), name + ': every inline loop has a timing function')
            total += len(found)
            for duration, delay, timing, count in found:
                hz = brand_scene.HERO_MOVE_HZ if float(duration) > 60 else brand_scene.HERO_FADE_HZ
                self.assertAlmostEqual(float(delay) * hz, round(float(delay) * hz), places=6, msg=name + ' delay ' + delay)
                self.assertAlmostEqual(float(duration) * hz, round(float(duration) * hz), places=6, msg=name + ' duration ' + duration)
                if count:
                    self.assertGreaterEqual(int(count), 1)
            # every element of a looping class carries its own steps (the class's own easing is only a default that the inline style overrides)
            for tag in re.findall(r'<[a-z]+ [^>]*class="[^"]*\b(?:tw|br|beam|sh|lamp|palm|wisp)\b[^"]*"[^>]*>', text):
                self.assertIn('animation-timing-function', tag, name + ': ' + tag[:120])
        self.assertGreater(total, 100)  # the layers are full of loops, and none was left out of the grid
        for name in ('hero-miami-sky.svg', 'hero-miami-city.svg', 'hero-miami-street.svg'):
            style = (BRAND / name).read_text(encoding='utf-8').split('</style>')[0]
            self.assertIn('.car{animation:drive 25s linear infinite}', style)  # the one smooth motion
            self.assertIn('.sun{animation:breathe 9s steps(90) infinite alternate', style)

    def test_the_intro_files_are_not_touched_by_the_hero(self):
        # the hero's own random numbers are separate: the intro's picture stays the one D385 certified
        self.assertNotIn('infinite', (BRAND / 'scene-miami.svg').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
