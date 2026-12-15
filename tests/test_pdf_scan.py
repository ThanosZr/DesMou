"""A3/A4 exam-scan fidelity classes: encoders checked against the standards' own test data,
document structure, and (Linux, pypdfium2) the sandboxed production renderer."""
import importlib.util
import struct
import sys
import unittest

from tools import pdf_complex_fixture as complex_fx
from tools import pdf_scan_fixture as fx


class Encoders(unittest.TestCase):
    def test_mq_coder_reproduces_the_t88_test_sequence(self):
        # ITU-T T.88 Annex H.2 (also T.800 Annex J): 256 bits in one context.
        data = bytes.fromhex('00020051000000C00352872AAAAAAAAA82C02000FCD79EF6BF7FED904F46A3BF')
        coder = fx.MQEncoder(1)
        for byte in data:
            for shift in range(7, -1, -1):
                coder.encode(0, (byte >> shift) & 1)
        self.assertEqual(coder.flush().hex().upper(),
                         '84C73BFCE1A1430402200000410DBB86F4317FFF88FF37471ADB6ADFFFAC')

    def test_g4_matches_the_hand_derived_stream(self):
        # tools.pdf_complex_fixture.ccitt_g4 was written by hand from T.6 (horizontal, vertical
        # and pass modes); the encoder must produce the same bytes for the same image.
        square = fx.Bilevel(32, 32, (('rect', 8, 8, 24, 24),))
        self.assertEqual(fx._pack(fx.g4_encode(square)), complex_fx.ccitt_g4())

    def test_run_lengths_use_extended_makeup_codes(self):
        self.assertEqual(fx._run(2480, black=True), fx._EXT_MAKEUP[(2432 - 1792) // 64] + fx._BLACK_TERM[48])
        self.assertEqual(fx._run(1728, black=False), fx._WHITE_MAKEUP[-1] + fx._WHITE_TERM[0])
        self.assertEqual(fx._run(63, black=True), fx._BLACK_TERM[63])
        for table in (fx._WHITE_TERM + fx._WHITE_MAKEUP + fx._EXT_MAKEUP, fx._BLACK_TERM + fx._BLACK_MAKEUP + fx._EXT_MAKEUP):
            self.assertEqual(len(table), len(set(table)))
            for a in table:  # prefix-free per colour
                self.assertFalse(any(b != a and b.startswith(a) for b in table), a)

    def test_type1_charstrings_follow_the_type1_operand_counts(self):
        """Iteration 08 review R-03: decrypt every Type 1 charstring (r 4330, lenIV 4) and
        parse it with the Type 1 rules; rlineto/rmoveto take exactly one pair, hsbw two."""
        def decrypt(data, r=4330):
            out = bytearray()
            for c in data:
                out.append(c ^ (r >> 8))
                r = ((c + r) * 52845 + 22719) & 0xFFFF
            return bytes(out[4:])

        def parse(code):
            stack, ops, i = [], [], 0
            while i < len(code):
                v = code[i]
                if v >= 32:
                    if v <= 246: stack.append(v - 139); i += 1
                    elif v <= 250: stack.append((v - 247) * 256 + code[i + 1] + 108); i += 2
                    elif v <= 254: stack.append(-(v - 251) * 256 - code[i + 1] - 108); i += 2
                    else: stack.append(struct.unpack('>i', code[i + 1:i + 5])[0]); i += 5
                    continue
                self.assertNotEqual(v, 28, 'Type 2 shortint in a Type 1 charstring')
                name = (12, code[i + 1]) if v == 12 else v
                i += 2 if v == 12 else 1
                ops.append((name, list(stack))); stack = []
            return ops

        arity = {13: 2, 21: 2, 5: 2, 9: 0, 14: 0}  # hsbw, rmoveto, rlineto, closepath, endchar
        for name, (text, width) in fx.T1_GLYPHS.items():
            ops = parse(decrypt(fx._t1_charstring(*fx._t1_ops(text, width))))
            self.assertEqual(ops[0], (13, [0, width]), name)
            self.assertEqual(ops[-1][0], 14, name)
            for op, args in ops:
                self.assertEqual(len(args), arity[op], (name, op, args))
        self.assertEqual(fx._t1_num(5000), b'\xff' + struct.pack('>i', 5000))

    def test_full_width_band_reaches_the_right_edge(self):
        image = fx.a4_300()
        self.assertEqual(image.row(3390), [(0, 2480)])


class Structure(unittest.TestCase):
    def test_deterministic_document(self):
        data = fx.fixture()
        fx.fixture.cache_clear()
        for build in (fx.ccitt_page, fx.jbig2_mmr_page, fx.jbig2_arith_page):
            build.cache_clear()
        self.assertEqual(data, fx.fixture())
        self.assertTrue(data.startswith(b'%PDF-1.7'))
        self.assertEqual(data.count(b'/Type /Page '), fx.PAGES)
        for marker in (b'/CCITTFaxDecode', b'/JBIG2Decode', b'/Length1 ', b'/CIDFontType0C', b'/Identity-V', b'/UniJIS-UCS2-H'):
            self.assertIn(marker, data)

    def test_jbig2_segments(self):
        for data, generic_flags in ((fx.jbig2_mmr_page(), 1), (fx.jbig2_arith_page(), 0)):
            number, kind, refs, page, length = struct.unpack('>IBBBI', data[:11])
            self.assertEqual((number, kind, refs, page, length), (0, 48, 0, 1, 19))
            second = data[11 + 19:]
            number, kind, refs, page, length = struct.unpack('>IBBBI', second[:11])
            self.assertEqual((number, kind, refs, page, len(second) - 11), (1, 39, 0, 1, length))
            self.assertEqual(second[11 + 17], generic_flags)
        arith = fx.jbig2_arith_page()
        self.assertEqual(struct.unpack('>8b', arith[11 + 19 + 11 + 18:11 + 19 + 11 + 26]), fx.AT)
        self.assertTrue(arith.endswith(b'\xff\xac'))

    def test_pfb_segments_and_eexec(self):
        pfb = fx.pfb()
        text, length1, length2, length3 = fx.pfb_to_fontfile(pfb)
        self.assertEqual(len(text), length1 + length2 + length3)
        self.assertTrue(text[:length1].endswith(b'currentfile eexec\n'))
        self.assertTrue(text.endswith(b'cleartomark\n'))
        # decrypting the eexec section gives the private dictionary and the charstrings
        plain, r = bytearray(), 55665
        for c in text[length1:length1 + length2]:
            plain.append(c ^ (r >> 8))
            r = ((c + r) * 52845 + 22719) & 0xFFFF
        self.assertIn(b'/CharStrings', plain)
        self.assertIn(b'/ring', plain)
        with self.assertRaises(ValueError):
            fx.pfb_to_fontfile(b'\x80\x02\x01\x00\x00\x00x\x80\x03')

    def test_cid_keyed_cff_starts_with_ros(self):
        cff = fx.cid_cff()
        self.assertEqual(cff[:4], b'\x01\x00\x04\x04')
        name_end = 4 + 2 + 1 + 2 + len(b'DesMouCID')
        count, size = struct.unpack('>HB', cff[name_end:name_end + 3])
        self.assertEqual(count, 1)
        top = cff[name_end + 3 + 2 * size:]
        # first operator of the Top DICT: SIDs 391, 392, supplement 0, then ROS (12 30)
        ros = fx._cs_num(391) + fx._cs_num(392) + fx._cs_num(0) + b'\x0c\x1e'
        self.assertEqual(top[:len(ros)], ros)


# ---------------------------------------------------------------- decoder side (review R-04)
# The encoder self-checks above compare the encoders with their own expectations; the pixel
# checks below go through pdfium, which also places the image. These decoders are written
# here, apart from the encoders and their tables, so a coding error is caught even where a
# renderer would tolerate it: ITU-T T.88 Annex E (MQ decoder, software conventions) with its
# own Table E.1, and the generic region of 6.2.5 with the template 0 pixels of Figure 3.

QE_E1 = [0x5601, 0x3401, 0x1801, 0x0AC1, 0x0521, 0x0221, 0x5601, 0x5401, 0x4801, 0x3801, 0x3001, 0x2401, 0x1C01,
         0x1601, 0x5601, 0x5401, 0x5101, 0x4801, 0x3801, 0x3401, 0x3001, 0x2801, 0x2401, 0x2201, 0x1C01, 0x1801,
         0x1601, 0x1401, 0x1201, 0x1101, 0x0AC1, 0x09C1, 0x08A1, 0x0521, 0x0441, 0x02A1, 0x0221, 0x0141, 0x0111,
         0x0085, 0x0049, 0x0025, 0x0015, 0x0009, 0x0005, 0x0001, 0x5601]
NMPS_E1 = [1, 2, 3, 4, 5, 38, 7, 8, 9, 10, 11, 12, 13, 29, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28,
           29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 44, 45, 45, 46]
NLPS_E1 = [1, 6, 9, 12, 29, 33, 6, 14, 14, 14, 17, 18, 20, 21, 14, 14, 15, 16, 17, 18, 19, 19, 20, 21, 22, 23, 24,
           25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 46]
SWITCH_E1 = {0, 6, 14}


class MQDecoder:
    """T.88 E.3: INITDEC, DECODE (MPS/LPS exchange), RENORMD and BYTEIN with 0xFF handling."""

    def __init__(self, data, contexts):
        self.data, self.bp = data, 0
        self.index, self.mps = bytearray(contexts), bytearray(contexts)
        self.c, self.ct = self._byte(0) << 16, 0
        self._bytein()
        self.c <<= 7
        self.ct -= 7
        self.a = 0x8000

    def _byte(self, i):
        return self.data[i] if i < len(self.data) else 0xFF

    def _bytein(self):
        if self._byte(self.bp) == 0xFF:
            if self._byte(self.bp + 1) > 0x8F:
                self.c += 0xFF00
                self.ct = 8
            else:
                self.bp += 1
                self.c += self._byte(self.bp) << 9
                self.ct = 7
        else:
            self.bp += 1
            self.c += self._byte(self.bp) << 8
            self.ct = 8

    def decode(self, cx):
        i = self.index[cx]
        qe = QE_E1[i]
        self.a -= qe
        if (self.c >> 16) < qe:  # LPS_EXCHANGE
            if self.a < qe:
                d, self.index[cx] = self.mps[cx], NMPS_E1[i]
            else:
                d = 1 - self.mps[cx]
                if i in SWITCH_E1:
                    self.mps[cx] = d
                self.index[cx] = NLPS_E1[i]
            self.a = qe
        else:
            self.c -= qe << 16
            if self.a & 0x8000:
                return self.mps[cx]
            if self.a < qe:  # MPS_EXCHANGE
                d = 1 - self.mps[cx]
                if i in SWITCH_E1:
                    self.mps[cx] = d
                self.index[cx] = NLPS_E1[i]
            else:
                d, self.index[cx] = self.mps[cx], NMPS_E1[i]
        while True:  # RENORMD
            if self.ct == 0:
                self._bytein()
            self.a <<= 1
            self.c = (self.c << 1) & 0xFFFFFFFF
            self.ct -= 1
            if self.a & 0x8000:
                return d


def jbig2_segments(data):
    """(number, type, data) of every segment of an embedded JBIG2 stream (T.88 7.2), parsed
    here from the headers, not from the fixture's builder."""
    out, off = [], 0
    while off < len(data):
        number, flags, refs = struct.unpack('>IBB', data[off:off + 6])
        if refs >> 5:
            raise ValueError('referred-to segments not expected')
        off += 6 + (4 if flags & 0x40 else 1)
        length = struct.unpack('>I', data[off:off + 4])[0]
        out.append((number, flags & 0x3F, data[off + 4:off + 4 + length]))
        off += 4 + length
    return out


def generic_region_template0(data):
    """Decode an immediate generic region segment (MMR 0, template 0, TPGDON 0) to rows."""
    width, height = struct.unpack('>II', data[:8])
    flags = data[17]
    if flags != 0:
        raise ValueError('only MMR 0, template 0, TPGDON 0 here')
    at = struct.unpack('>8b', data[18:26])
    coder = MQDecoder(data[26:], 1 << 16)
    rows = [bytearray(width) for _ in range(height)]

    def px(x, y):
        return rows[y][x] if 0 <= x < width and 0 <= y else 0
    # Figure 3, template 0: row y-2 (x-1..x+1, A3, A4), row y-1 (x-2..x+2, A1, A2), row y (x-4..x-1).
    template = [(-1, 0), (-2, 0), (-3, 0), (-4, 0), (at[0], at[1]), (2, -1), (1, -1), (0, -1), (-1, -1), (-2, -1),
                (at[2], at[3]), (at[4], at[5]), (1, -2), (0, -2), (-1, -2), (at[6], at[7])]
    for y in range(height):
        for x in range(width):
            cx = 0
            for dx, dy in template:
                cx = (cx << 1) | px(x + dx, y + dy)
            rows[y][x] = coder.decode(cx)
    return width, height, rows, coder.bp


def source_rows(image, black=1, white=0):
    out = []
    for y in range(image.height):
        row = bytearray([white]) * image.width
        for a, b in image.row(y):
            row[a:b] = bytes([black]) * (b - a)
        out.append(row)
    return out


class DecoderSide(unittest.TestCase):
    def test_mq_decoder_reads_the_t88_test_sequence(self):
        # T.88 Annex H.2: the 30 coded bytes decode to the 32 input bytes in one context.
        coded = bytes.fromhex('84C73BFCE1A1430402200000410DBB86F4317FFF88FF37471ADB6ADFFFAC')
        decoder = MQDecoder(coded, 1)
        bits = [decoder.decode(0) for _ in range(256)]
        self.assertEqual(bytes(int(''.join(map(str, bits[i:i + 8])), 2) for i in range(0, 256, 8)),
                         bytes.fromhex('00020051000000C00352872AAAAAAAAA82C02000FCD79EF6BF7FED904F46A3BF'))

    def test_jbig2_arithmetic_page_decodes_to_the_source_bitmap(self):
        segments = jbig2_segments(fx.jbig2_arith_page())
        self.assertEqual([(n, t) for n, t, _ in segments], [(0, 48), (1, 39)])
        page = struct.unpack('>IIIIBH', segments[0][2])
        width, height, rows, used = generic_region_template0(segments[1][2])
        image = fx.small_480()
        self.assertEqual((page[0], page[1], width, height), (image.width, image.height, image.width, image.height))
        expected = source_rows(image)
        wrong = sum(1 for got, want in zip(rows, expected) for g, w in zip(got, want) if g != w)
        self.assertEqual(wrong, 0)
        self.assertEqual(segments[1][2][-2:], b'\xff\xac')  # the coded data ends at the marker
        self.assertLessEqual(used, len(segments[1][2]) - 26)


def libtiff_g4(width, height, data):
    """Decode a T.6 stream with libtiff (through Pillow): a one-strip TIFF, WhiteIsZero."""
    import io
    from PIL import Image
    tags = [(256, 4, width), (257, 4, height), (258, 3, 1), (259, 3, 4), (262, 3, 0), (266, 3, 1),
            (273, 4, None), (277, 3, 1), (278, 4, height), (279, 4, len(data))]
    offset = 8 + 2 + 12 * len(tags) + 4
    ifd = struct.pack('<H', len(tags))
    for tag, kind, value in tags:
        value = offset if value is None else value
        ifd += struct.pack('<HHIHH', tag, kind, 1, value, 0) if kind == 3 else struct.pack('<HHII', tag, kind, 1, value)
    image = Image.open(io.BytesIO(b'II*\x00' + struct.pack('<I', 8) + ifd + struct.pack('<I', 0) + data))
    image.load()
    return image.convert('L').tobytes()


def _libtiff():
    try:
        from PIL import features
        return bool(features.check('libtiff'))
    except ImportError:
        return False


@unittest.skipUnless(_libtiff(), 'libtiff through Pillow (browser CI jobs)')
class DecoderSideLibtiff(unittest.TestCase):
    """The two T.6 bitmaps through an independent decoder (libtiff), every pixel."""

    def assert_same(self, image, gray):
        expected = b''.join(source_rows(image, black=0, white=255))
        if gray != expected:
            wrong = sum(1 for g, e in zip(gray, expected) if (g < 128) != (e < 128))
            self.fail('%d of %d pixels differ' % (wrong, image.width * image.height))

    def test_ccitt_page_through_libtiff(self):
        image = fx.a4_300()
        self.assert_same(image, libtiff_g4(image.width, image.height, fx.ccitt_page()))

    def test_every_run_length_code_through_libtiff(self):
        # The fixture pages use only some make-up codes (e.g. black 64, 128, 896, 1088). A
        # ladder image codes every terminating, make-up and extended make-up length of both
        # colours in horizontal mode (each coded row follows a blank row, so b1 is past the
        # line end), and libtiff must read it back pixel for pixel.
        width = 2624  # room for the 2560 extended code plus a terminating code
        lengths = list(range(1, 64)) + [64 * k + r for k in range(1, 28) for r in (0, 5)]
        lengths += [1792 + 64 * j + r for j in range(13) for r in (0, 3)]
        shapes, y = [], 1
        for n in lengths:
            shapes.append(('rect', 5, y, 5 + n, y + 1))          # black run n after a white run 5
            shapes.append(('rect', n, y + 2, min(width, n + 3), y + 3))  # white run n, then black
            y += 4
        shapes.append(('rect', 0, y, 7, y + 1))                   # white run 0 (black from x 0)
        image = fx.Bilevel(width, y + 2, tuple(shapes))
        self.assert_same(image, libtiff_g4(image.width, image.height, fx._pack(fx.g4_encode(image))))

    def test_jbig2_mmr_payload_through_libtiff(self):
        number, kind, region = jbig2_segments(fx.jbig2_mmr_page())[1]
        width, height = struct.unpack('>II', region[:8])
        self.assertEqual((kind, region[17]), (39, 1))  # immediate lossless generic region, MMR
        image = fx.a4_150()
        self.assertEqual((width, height), (image.width, image.height))
        self.assert_same(image, libtiff_g4(width, height, region[18:]))


@unittest.skipUnless(sys.platform.startswith('linux') and importlib.util.find_spec('pypdfium2') and importlib.util.find_spec('PIL'),
                     'Linux native renderer test (pypdfium2, Pillow)')
class ScanNativeFidelity(unittest.TestCase):
    def test_seek_across_long_scan(self):
        from desmou.api.pdf_preview import render
        data = fx.long_scan()
        first, last = (render(data, page, 100) for page in (1, 768))
        self.assertEqual((first['page'], last['page'], last['pages']), (1, 768, 768))
        self.assertNotEqual(first['png'], last['png'])
        for result in (first, last):
            raster = fx.Raster.from_png(result['png'])
            self.assertEqual((raster.width, raster.height), fx.size(1))

    def test_all_pages_through_sandboxed_native_renderer(self):
        from desmou.api.pdf_preview import render
        data = fx.fixture()
        for page in range(1, fx.PAGES + 1):
            result = render(data, page, 100)
            self.assertEqual((result['pages'], result['page']), (fx.PAGES, page))
            raster = fx.Raster.from_png(result['png'])
            self.assertEqual((raster.width, raster.height), fx.size(page))
            self.assertEqual(fx.check(page, raster), [], page)

    def test_text_layer_maps_cid_glyphs_to_cjk(self):
        # Test-only, in-process: CJK search (T007 indexing) needs the ToUnicode mapping.
        import pypdfium2
        document = pypdfium2.PdfDocument(fx.fixture())
        try:
            text = document[4].get_textpage().get_text_bounded()
        finally:
            document.close()
        self.assertGreaterEqual(text.count(fx.CJK), 2)


if __name__ == '__main__':
    unittest.main()
