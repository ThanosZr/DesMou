import importlib.util
import struct
import sys
import unittest
import zlib

from tools import pdf_complex_fixture as fx


class ComplexFixtureStructure(unittest.TestCase):
    """Dependency-free checks of the generated parts (runs in foundation CI)."""

    def test_deterministic_pdf15_with_xref_and_object_streams(self):
        data = fx.fixture()
        self.assertEqual(data, fx.fixture())
        self.assertTrue(data.startswith(b'%PDF-1.5\n'))
        self.assertTrue(data.rstrip().endswith(b'%%EOF'))
        # Dictionaries packed in the object stream are visible only after inflating it.
        visible = data
        for stream in data.split(b'stream\n')[1:]:
            try:
                visible += zlib.decompress(stream.split(b'\nendstream')[0])
            except zlib.error:
                pass
        for marker in (b'/Type /XRef', b'/Type /ObjStm', b'/FontFile2', b'/FontFile3', b'/Subtype /Type1C',
                       b'/DCTDecode', b'/CCITTFaxDecode', b'/SMask', b'/Identity-H', b'/ToUnicode', b'/Rotate 90'):
            self.assertTrue(marker in visible, marker)
        self.assertFalse(b'trailer' in data, 'cross-reference stream only')
        self.assertFalse(b'/FontFile2' in data, 'font dictionaries live in the object stream')
        start = int(data.rsplit(b'startxref\n', 1)[1].split()[0])
        self.assertTrue(data[start:].split(b'\n', 1)[0].endswith(b' 0 obj'))

    def test_truetype_tables_and_checksum(self):
        font = fx.truetype()
        version, count = struct.unpack('>IH', font[:6])
        self.assertEqual((version, count), (0x10000, 10))
        tags = {font[12 + 16 * i:16 + 16 * i] for i in range(count)}
        self.assertEqual(tags, {b'head', b'hhea', b'maxp', b'hmtx', b'loca', b'glyf', b'cmap', b'post', b'name', b'OS/2'})
        padded = font + b'\0' * (-len(font) % 4)
        self.assertEqual(sum(struct.unpack('>%dI' % (len(padded) // 4), padded)) & 0xFFFFFFFF, 0xB1B0AFBA)

    def test_cff_index_structure(self):
        cff = fx.cff()
        self.assertEqual(cff[:4], b'\x01\x00\x04\x01')
        count, size, first, end = struct.unpack('>HBBB', cff[4:9])
        self.assertEqual((count, size, first), (1, 1, 1))
        self.assertEqual(cff[9:9 + end - 1], b'DesMouCFF')

    def test_jpeg_markers_and_g4_length(self):
        jpg = fx.jpeg()
        self.assertEqual((jpg[:2], jpg[-2:]), (b'\xff\xd8', b'\xff\xd9'))
        for marker in (b'\xff\xdb', b'\xff\xc0', b'\xff\xc4', b'\xff\xda'):
            self.assertIn(marker, jpg)
        self.assertGreater(len(fx.ccitt_g4()), 10)

    def test_png_reader_rejects_other_formats(self):
        raw = b''.join(b'\0' + bytes([255, 0, 0, 255]) * 2 for _ in range(2))

        def chunk(kind, payload):
            return struct.pack('>I', len(payload)) + kind + payload + struct.pack('>I', zlib.crc32(kind + payload))
        png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 2, 2, 8, 6, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b'')
        width, height, pixel = fx.png_pixels(png)
        self.assertEqual((width, height, pixel(1, 1)), (2, 2, (255, 0, 0, 255)))
        with self.assertRaises(AssertionError):
            fx.png_pixels(png.replace(b'\x08\x06\x00', b'\x08\x02\x00', 1))


@unittest.skipUnless(sys.platform.startswith('linux') and importlib.util.find_spec('pypdfium2') and importlib.util.find_spec('PIL'),
                     'Linux native renderer test (pypdfium2, Pillow)')
class ComplexNativeFidelity(unittest.TestCase):
    def test_all_pages_through_sandboxed_native_renderer(self):
        import io
        from PIL import Image
        from desmou.api.pdf_preview import render
        data = fx.fixture()
        for page in range(1, fx.PAGES + 1):
            result = render(data, page, 100)
            self.assertEqual((result['pages'], result['page']), (fx.PAGES, page))
            image = Image.open(io.BytesIO(result['png'])).convert('RGBA')
            self.assertEqual(image.size, fx.size(page))
            self.assertEqual(fx.check(page, lambda x, y: image.getpixel((x, y))), [], page)

    def test_text_layer_keeps_greek_tounicode(self):
        # Test-only, in-process: the production worker returns rasters only. Searchable
        # Greek text (T007 indexing) needs the ToUnicode mapping of Identity-H fonts.
        import pypdfium2
        document = pypdfium2.PdfDocument(fx.fixture())
        try:
            text = document[0].get_textpage().get_text_bounded()
        finally:
            document.close()
        self.assertIn(fx.GREEK, text)
        for word in ('DesMou 2027', 'Exam', 'A3/A4'):
            self.assertIn(word, text)


if __name__ == '__main__':
    unittest.main()
