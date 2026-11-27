import struct
import unittest
import zlib
from desmou.api.pdf_wasm import check_artifact, dimensions, host_function, png_rgba


class Host(unittest.TestCase):
    def test_pinned_artifact(self):
        with self.assertRaises(ValueError): check_artifact(b'wrong')

    def test_no_capabilities(self):
        for name in ('path_open', 'sock_open', 'proc_spawn', 'random_get', 'unknown'):
            with self.subTest(name=name), self.assertRaises(ValueError): host_function(name)
        self.assertEqual(host_function('__syscall_openat')(None, 1, 2, 3), -63)
        self.assertEqual(host_function('fd_read')(None, 0, 1, 2), 8)
        self.assertEqual(host_function('environ_get')(None, 1, 2), 0)

    def test_dimensions(self):
        self.assertEqual(dimensions(240, 180, 100), (320, 240))
        for w, h in ((0, 1), (1, 0), (9000, 9000), (float('nan'), 1)):
            with self.assertRaises(ValueError): dimensions(w, h, 100)

    def test_png(self):
        raw = bytes((255, 0, 0, 255, 0, 0, 255, 255))
        png = png_rgba(raw, 2, 1)
        self.assertEqual(png[:8], b'\x89PNG\r\n\x1a\n')
        self.assertEqual(struct.unpack('>II', png[16:24]), (2, 1))
        length = struct.unpack('>I', png[33:37])[0]
        self.assertEqual(zlib.decompress(png[41:41+length]), b'\0'+raw)
        with self.assertRaises(ValueError): png_rgba(raw, 3, 1)


if __name__ == '__main__': unittest.main()
