"""D378: the privacy checker accepts the identity's pictures under web/brand/ and nothing else new."""
from pathlib import Path
import unittest

from tools.privacy_check import inspect

MAIL = ('someone' + '@' + 'example.com').encode()  # built from parts: this file is itself scanned
HOME = ('/ho' + 'me/someone/x').encode()


class PrivacyBrand(unittest.TestCase):
    def test_svg_under_brand_is_scanned_as_text(self):
        self.assertEqual(inspect('web/brand/desmou/icon.svg', b'<svg xmlns="http://www.w3.org/2000/svg"/>'), [])
        self.assertEqual(inspect('web/brand/desmou/icon.svg', b'<svg><!-- ' + MAIL + b' --></svg>'), ['email'])
        self.assertEqual(inspect('web/brand/desmou/icon.svg', b'<svg><!-- ' + HOME + b' --></svg>'), ['local home'])

    def test_svg_elsewhere_is_still_refused(self):
        for path in ('web/icon.svg', 'docs/icon.svg', 'desmou/x.svg', 'tools/brand/x.svg'):
            self.assertEqual(inspect(path, b'<svg/>'), ['path not allowed'], path)

    def test_gif_only_under_brand_and_by_signature(self):
        self.assertEqual(inspect('web/brand/desmou/intro-preview.gif', b'GIF89a\x01\x00\x01\x00\x00\x00\x00;'), [])
        self.assertEqual(inspect('web/brand/desmou/intro-preview.gif', b'\x89PNG\r\n\x1a\n'), ['not a GIF'])
        self.assertEqual(inspect('web/intro.gif', b'GIF89a'), ['path not allowed'])
        self.assertEqual(inspect('web/brand/desmou/x.gif', b'GIF89a' + b'x' * 1_000_001), ['binary or size limit'])
        self.assertEqual(inspect('web/brand/desmou/x.gif', b'GIF89a ... ' + MAIL), ['email'])

    def test_other_binaries_stay_refused(self):
        for name in ('x.png', 'x.jpg', 'x.woff2', 'x.exe', 'x.zip'):
            self.assertEqual(inspect('web/brand/desmou/' + name, b'\x00\x01'), ['path not allowed'], name)
        self.assertEqual(inspect('web/brand/desmou/icon.svg', b'<svg>\x00</svg>'), ['binary or size limit'])

    def test_ocean_film_only_accepts_reviewed_binary(self):
        path = 'web/ocean-drive/media/day.mp4'
        data = (Path(__file__).resolve().parents[1] / path).read_bytes()
        self.assertEqual(inspect(path, data), [])
        damaged = data[:-1] + bytes([data[-1] ^ 1])
        self.assertEqual(inspect(path, damaged), ['Ocean Drive asset does not match the reviewed bytes'])
        self.assertEqual(inspect('web/ocean-drive/media/other.mp4', data), ['path not allowed'])


if __name__ == '__main__':
    unittest.main()
