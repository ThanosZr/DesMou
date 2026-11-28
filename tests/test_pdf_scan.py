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


@unittest.skipUnless(sys.platform.startswith('linux') and importlib.util.find_spec('pypdfium2') and importlib.util.find_spec('PIL'),
                     'Linux native renderer test (pypdfium2, Pillow)')
class ScanNativeFidelity(unittest.TestCase):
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
