"""Unit contract for exact seekable byte ranges across approved movie chunks."""
import tempfile
import unittest
from pathlib import Path
from desmou.core.media_parts import MediaParts, PART_SIZES


class MediaPartsTests(unittest.TestCase):
    def test_composite_is_byte_exact_and_range_crosses_boundary(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'sirtaki-final.mp4'
            raw = b'ABCD' + b'1234' + b'xyz'
            for i, part in enumerate((raw[:4], raw[4:8], raw[8:]), 1):
                p.with_name(p.name + '.part%02d' % i).write_bytes(part)
            media = MediaParts(p, part_sizes=(4, 4, 3))
            self.assertEqual(media.size, 11)
            self.assertEqual(media.read(), raw)
            self.assertEqual(media.read(3, 5), b'D12')
            self.assertEqual(media.read(6, 9), b'34xy')
            self.assertEqual(media.read(0, 0), b'A')
            self.assertEqual(media.read(10, 10), b'z')
            with self.assertRaises(ValueError):
                media.read(10, 11)
            with self.assertRaises(ValueError):
                media.read(-1, 0)
            # A normal complete file overrides parts, e.g. when installing from local ZIP.
            p.write_bytes(b'complete')
            self.assertEqual(MediaParts(p).read(), b'complete')

    def test_missing_extra_or_corrupt_shard_is_not_partial_success(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'sirtaki-final.webm'
            sizes = (3, 2)
            with self.assertRaises(FileNotFoundError):
                MediaParts(p, part_sizes=sizes)
            p.with_name(p.name+'.part01').write_bytes(b'abc')
            p.with_name(p.name+'.part02').write_bytes(b'd')
            with self.assertRaises(FileNotFoundError):
                MediaParts(p, part_sizes=sizes)
            p.with_name(p.name+'.part02').write_bytes(b'de')
            p.with_name(p.name+'.part03').write_bytes(b'junk')
            with self.assertRaises(FileNotFoundError):
                MediaParts(p, part_sizes=sizes)
            p.with_name(p.name+'.part03').unlink()
            self.assertEqual(MediaParts(p, part_sizes=sizes).read(), b'abcde')
            with self.assertRaises(FileNotFoundError):
                MediaParts(Path(d) / 'not-a-video-file')

    def test_manifest_totals_match_verified_exports(self):
        self.assertEqual(sum(PART_SIZES['sirtaki-final.mp4']), 12_711_982)
        self.assertEqual(sum(PART_SIZES['sirtaki-final.webm']), 7_700_226)


if __name__ == '__main__':
    unittest.main()