"""Synthetic exam-scan fidelity classes for A3/A4 (JBIG2, large CCITT G4, Type 1 PFB, CJK).

Real exam papers and solutions arrive as scans: bilevel pages compressed with CCITT
Group 4 (fax, most scanners and TIFF workflows) or JBIG2 (scanner "compact PDF" and
archival tools), mixed with typeset pages whose fonts are LaTeX Type 1 programs (PFB) or
CJK CID-keyed fonts. tools.pdf_complex_fixture covers the typeset structures with a 32x32
CCITT image; this fixture covers the scan classes at scan sizes. Everything is generated
deterministically in pure Python at test time with encoders written here from the
specifications (no committed binary, no third-party font, image, encoder or document):

page 1  CCITT Group 4 (ITU-T T.6), 2480x3508 pixels (A4 at 300 dpi) on an A4 page: frame,
        title bar, 40 lines of word blocks, checkerboard, disk, diagonal stroke and a
        full-width black band (black runs above 1728 need the extended make-up codes).
page 2  JBIG2 (ITU-T T.88) embedded stream: page information segment and an immediate
        lossless generic region coded with MMR (the T.6 coder), 1240x1754 (A4 at 150 dpi),
        drawn at one image pixel per raster pixel at zoom 100.
page 3  JBIG2 generic region with the MQ arithmetic coder, template 0 with the nominal
        adaptive pixels, 480x640, one image pixel per raster pixel: every pixel is checked.
page 4  An embedded Type 1 font program (FontFile with Length1/2/3) made from a PFB
        (eexec-encrypted private dictionary, encrypted charstrings, standard Subrs), used
        with its built-in encoding and with a /Differences encoding.
page 5  CJK: a CID-keyed CFF program (FontFile3/CIDFontType0C, Registry-Ordering-Supplement
        Adobe-Identity-0, FDArray, FDSelect) as Type0 Identity-H and Identity-V (vertical
        writing), with a ToUnicode CMap to CJK ideographs; and a NON-embedded CJK font with
        the predefined UniJIS-UCS2-H CMap (Adobe-Japan1), which depends on the renderer's
        CJK font fallback (none inside the portable sandbox): it must render without
        failure; its ink is reported, not required.

Glyphs are the geometric square, ring (with a counter) and triangle of
tools.pdf_complex_fixture, so point expectations are exact. Bilevel pages are checked
pixel for pixel (pages 2 and 3) or by the ink fraction of 16x16-pixel blocks against
the exact coverage of the source bitmap (page 1, which is downsampled at zoom 100).
"""
import functools
import math
import struct
import zlib

from tools.pdf_complex_fixture import _cs_num, _dict_int32, _index, _raw_stream, _stream

PAGES = 5
CJK = '一二三'  # the ideographs one, two, three (ToUnicode of CIDs 1..3)

# ---------------------------------------------------------------- synthetic bilevel pages


def _merge(intervals):
    out = []
    for a, b in sorted(i for i in intervals if i[1] > i[0]):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [tuple(i) for i in out]


class Bilevel:
    """A bilevel page described by shapes; rows(y) gives its sorted black intervals."""

    def __init__(self, width, height, shapes):
        self.width, self.height, self.shapes = width, height, shapes

    def row(self, y):
        spans = []
        for shape in self.shapes:
            kind = shape[0]
            if kind == 'rect':
                _, x0, y0, x1, y1 = shape
                if y0 <= y < y1:
                    spans.append((x0, x1))
            elif kind == 'disk':
                _, cx, cy, r = shape
                dy = y + .5 - cy
                if abs(dy) < r:
                    half = math.sqrt(r * r - dy * dy)
                    spans.append((max(0, math.ceil(cx - half - .5)), min(self.width, math.floor(cx + half - .5) + 1)))
            elif kind == 'band':  # parallelogram: x from x0 + slope*(y-y0), width w, rows y0..y1
                _, x0, y0, y1, slope, w = shape
                if y0 <= y < y1:
                    left = x0 + int(slope * (y - y0))
                    spans.append((left, left + w))
            elif kind == 'checker':
                _, x0, y0, x1, y1, cell = shape
                if y0 <= y < y1:
                    odd = ((y - y0) // cell) % 2
                    spans += [(x, min(x + cell, x1)) for x in range(x0 + odd * cell, x1, 2 * cell)]
        return _merge((max(0, a), min(self.width, b)) for a, b in spans)

    def bit(self, x, y):
        return any(a <= x < b for a, b in self.row(y))


def _words(seed, x0, x1, y, height, count_lines, pitch):
    """Deterministic 'text': lines of word blocks of pseudo-random widths."""
    shapes, state = [], seed
    for line in range(count_lines):
        x = x0 + (40 if line % 7 == 0 else 0)
        top = y + line * pitch
        while True:
            state = (state * 1103515245 + 12345) & 0x7FFFFFFF
            w = 18 + state % 140
            if x + w > x1:
                break
            shapes.append(('rect', x, top, x + w, top + height))
            x += w + 14 + (state >> 8) % 10
    return shapes


@functools.lru_cache(maxsize=None)
def a4_300():
    """Page 1: 2480x3508 pixels, A4 at 300 dpi."""
    w, h = 2480, 3508
    shapes = [('rect', 118, 118, w - 118, 138), ('rect', 118, h - 138, w - 118, h - 118),  # frame
              ('rect', 118, 118, 138, h - 118), ('rect', w - 138, 118, w - 118, h - 118),
              ('rect', 300, 250, 2180, 450)]  # title bar
    shapes += _words(7, 260, 2220, 560, 36, 40, 58)
    shapes += [('checker', 1700, 2950, 2100, 3270, 32), ('disk', 600, 3110, 150),
               ('band', 900, 2960, 3270, 1.5, 14), ('rect', 0, 3380, w, 3400)]  # full-width band
    return Bilevel(w, h, tuple(shapes))


@functools.lru_cache(maxsize=None)
def a4_150():
    """Page 2: 1240x1754 pixels, A4 at 150 dpi."""
    w, h = 1240, 1754
    shapes = [('rect', 60, 60, w - 60, 70), ('rect', 60, h - 70, w - 60, h - 60), ('rect', 60, 60, 70, h - 60),
              ('rect', w - 70, 60, w - 60, h - 60), ('rect', 150, 120, 1090, 220)]
    shapes += _words(11, 130, 1110, 280, 18, 44, 29)
    shapes += [('checker', 850, 1580, 1050, 1690, 9), ('disk', 300, 1630, 70), ('band', 500, 1580, 1690, 1.2, 7)]
    return Bilevel(w, h, tuple(shapes))


@functools.lru_cache(maxsize=None)
def small_480():
    """Page 3: 480x640 pixels for the arithmetic coder (every pixel checked)."""
    w, h = 480, 640
    shapes = [('rect', 10, 10, 470, 14), ('rect', 10, 626, 470, 630), ('rect', 10, 10, 14, 630), ('rect', 466, 10, 470, 630),
              ('rect', 40, 30, 440, 70)]
    shapes += _words(3, 30, 450, 90, 9, 30, 15)
    shapes += [('checker', 300, 550, 440, 610, 5), ('disk', 120, 580, 40), ('band', 200, 545, 615, .9, 4),
               ('rect', 460, 300, 480, 320)]  # touches the right edge (out-of-image context pixels)
    return Bilevel(w, h, tuple(shapes))

# ---------------------------------------------------------------- CCITT T.4/T.6 run-length codes


_WHITE_TERM = ('00110101 000111 0111 1000 1011 1100 1110 1111 10011 10100 00111 01000 001000 000011 110100 110101 '
               '101010 101011 0100111 0001100 0001000 0010111 0000011 0000100 0101000 0101011 0010011 0100100 0011000 '
               '00000010 00000011 00011010 00011011 00010010 00010011 00010100 00010101 00010110 00010111 00101000 '
               '00101001 00101010 00101011 00101100 00101101 00000100 00000101 00001010 00001011 01010010 01010011 '
               '01010100 01010101 00100100 00100101 01011000 01011001 01011010 01011011 01001010 01001011 00110010 '
               '00110011 00110100').split()
_WHITE_MAKEUP = ('11011 10010 010111 0110111 00110110 00110111 01100100 01100101 01101000 01100111 011001100 011001101 '
                 '011010010 011010011 011010100 011010101 011010110 011010111 011011000 011011001 011011010 011011011 '
                 '010011000 010011001 010011010 011000 010011011').split()
_BLACK_TERM = ('0000110111 010 11 10 011 0011 0010 00011 000101 000100 0000100 0000101 0000111 00000100 00000111 '
               '000011000 0000010111 0000011000 0000001000 00001100111 00001101000 00001101100 00000110111 00000101000 '
               '00000010111 00000011000 000011001010 000011001011 000011001100 000011001101 000001101000 000001101001 '
               '000001101010 000001101011 000011010010 000011010011 000011010100 000011010101 000011010110 000011010111 '
               '000001101100 000001101101 000011011010 000011011011 000001010100 000001010101 000001010110 000001010111 '
               '000001100100 000001100101 000001010010 000001010011 000000100100 000000110111 000000111000 000000100111 '
               '000000101000 000001011000 000001011001 000000101011 000000101100 000001011010 000001100110 '
               '000001100111').split()
_BLACK_MAKEUP = ('0000001111 000011001000 000011001001 000001011011 000000110011 000000110100 000000110101 '
                 '0000001101100 0000001101101 0000001001010 0000001001011 0000001001100 0000001001101 0000001110010 '
                 '0000001110011 0000001110100 0000001110101 0000001110110 0000001110111 0000001010010 0000001010011 '
                 '0000001010100 0000001010101 0000001011010 0000001011011 0000001100100 0000001100101').split()
_EXT_MAKEUP = ('00000001000 00000001100 00000001101 000000010010 000000010011 000000010100 000000010101 '
               '000000010110 000000010111 000000011100 000000011101 000000011110 000000011111').split()
_VERTICAL = {0: '1', 1: '011', 2: '000011', 3: '0000011', -1: '010', -2: '000010', -3: '0000010'}
EOL = '000000000001'


def _run(length, black):
    term, makeup = (_BLACK_TERM, _BLACK_MAKEUP) if black else (_WHITE_TERM, _WHITE_MAKEUP)
    out = []
    while length >= 2560:
        out.append(_EXT_MAKEUP[-1])
        length -= 2560
    if length >= 1792:
        out.append(_EXT_MAKEUP[(length - 1792) // 64])
        length %= 64
    elif length >= 64:
        out.append(makeup[length // 64 - 1])
        length %= 64
    out.append(term[length])
    return ''.join(out)


def _changes(intervals):
    return [p for a, b in intervals for p in (a, b)]


def g4_encode(image):
    """ITU-T T.6 two-dimensional coding of every row, then EOFB; returns the bit string."""
    width = image.width
    bits, ref = [], []
    for y in range(image.height):
        cur = _changes(image.row(y))
        a0, color = -1, 0
        while a0 < width:
            a1 = next((c for c in cur if c > a0), width)
            i1 = cur.index(a1) if a1 in cur else len(cur)
            a2 = cur[i1 + 1] if i1 + 1 < len(cur) else width
            # b1: first changing element of the reference line right of a0 whose new colour
            # is the opposite of a0's colour (even index = change to black).
            ib = next((i for i, c in enumerate(ref) if c > a0 and i % 2 == color), len(ref))
            b1 = ref[ib] if ib < len(ref) else width
            b2 = ref[ib + 1] if ib + 1 < len(ref) else width
            if b2 < a1:
                bits.append('0001')  # pass
                a0 = b2
            elif abs(a1 - b1) <= 3:
                bits.append(_VERTICAL[a1 - b1])
                a0, color = a1, 1 - color
            else:
                bits.append('001' + _run(a1 - max(a0, 0), color) + _run(a2 - a1, 1 - color))
                a0 = a2
        ref = cur
    bits.append(EOL + EOL)
    return ''.join(bits)


def _pack(bits):
    bits += '0' * (-len(bits) % 8)
    return bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits), 8))


@functools.lru_cache(maxsize=None)
def ccitt_page():
    return _pack(g4_encode(a4_300()))

# ---------------------------------------------------------------- JBIG2 (T.88)


_QE = [(0x5601, 1, 1, 1), (0x3401, 2, 6, 0), (0x1801, 3, 9, 0), (0x0AC1, 4, 12, 0), (0x0521, 5, 29, 0), (0x0221, 38, 33, 0),
       (0x5601, 7, 6, 1), (0x5401, 8, 14, 0), (0x4801, 9, 14, 0), (0x3801, 10, 14, 0), (0x3001, 11, 17, 0), (0x2401, 12, 18, 0),
       (0x1C01, 13, 20, 0), (0x1601, 29, 21, 0), (0x5601, 15, 14, 1), (0x5401, 16, 14, 0), (0x5101, 17, 15, 0),
       (0x4801, 18, 16, 0), (0x3801, 19, 17, 0), (0x3401, 20, 18, 0), (0x3001, 21, 19, 0), (0x2801, 22, 19, 0),
       (0x2401, 23, 20, 0), (0x2201, 24, 21, 0), (0x1C01, 25, 22, 0), (0x1801, 26, 23, 0), (0x1601, 27, 24, 0),
       (0x1401, 28, 25, 0), (0x1201, 29, 26, 0), (0x1101, 30, 27, 0), (0x0AC1, 31, 28, 0), (0x09C1, 32, 29, 0),
       (0x08A1, 33, 30, 0), (0x0521, 34, 31, 0), (0x0441, 35, 32, 0), (0x02A1, 36, 33, 0), (0x0221, 37, 34, 0),
       (0x0141, 38, 35, 0), (0x0111, 39, 36, 0), (0x0085, 40, 37, 0), (0x0049, 41, 38, 0), (0x0025, 42, 39, 0),
       (0x0015, 43, 40, 0), (0x0009, 44, 41, 0), (0x0005, 45, 42, 0), (0x0001, 45, 43, 0), (0x5601, 46, 46, 0)]


class MQEncoder:
    """The MQ arithmetic encoder of T.88 Annex E (INITENC, ENCODE with CODEMPS/CODELPS and
    RENORME, BYTEOUT with carry and 0xFF bit stuffing, FLUSH ending with 0xFF 0xAC)."""

    def __init__(self, contexts):
        self.a, self.c, self.ct = 0x8000, 0, 12
        self.b, self.bp = 0, -1  # bp -1: b is the byte before the output, never written
        self.out = bytearray()
        self.index = bytearray(contexts)
        self.mps = bytearray(contexts)

    def _put(self, value, ct):
        if self.bp >= 0:
            self.out.append(self.b)
        # B is a byte: a carry bit of C (bit 27) was already added to the previous byte.
        self.b, self.bp, self.ct = value & 0xFF, self.bp + 1, ct

    def _byteout(self):
        if self.b != 0xFF:
            if self.c < 0x8000000:
                self._put(self.c >> 19, 8)
                self.c &= 0x7FFFF
                return
            self.b += 1  # carry
            if self.b != 0xFF:
                self._put(self.c >> 19, 8)
                self.c &= 0x7FFFF
                return
            self.c &= 0x7FFFFFF
        self._put(self.c >> 20, 7)  # after 0xFF only 7 bits (bit stuffing)
        self.c &= 0xFFFFF

    def encode(self, cx, d):
        i = self.index[cx]
        qe, nmps, nlps, switch = _QE[i]
        self.a -= qe
        if d == self.mps[cx]:
            if self.a & 0x8000:
                self.c += qe
                return
            if self.a < qe:
                self.a = qe
            else:
                self.c += qe
            self.index[cx] = nmps
        else:
            if self.a < qe:
                self.c += qe
            else:
                self.a = qe
            if switch:
                self.mps[cx] ^= 1
            self.index[cx] = nlps
        while True:  # RENORME
            self.a <<= 1
            self.c <<= 1
            self.ct -= 1
            if self.ct == 0:
                self._byteout()
            if self.a & 0x8000:
                return

    def flush(self):
        temp = self.c + self.a  # SETBITS
        self.c |= 0xFFFF
        if self.c >= temp:
            self.c -= 0x8000
        self.c <<= self.ct
        self._byteout()
        self.c <<= self.ct
        self._byteout()
        self.out.append(self.b)
        if self.b != 0xFF:
            self.out.append(0xFF)
        self.out.append(0xAC)
        return bytes(self.out)


AT = (3, -1, -3, -1, 2, -2, -2, -2)  # nominal adaptive pixels of template 0 (A1..A4)


def _bitmap(image):
    """Rows of 0/1 bytes padded by 4 white pixels left and right."""
    rows = []
    for y in range(image.height):
        row = bytearray(image.width + 8)
        for a, b in image.row(y):
            row[a + 4:b + 4] = b'\x01' * (b - a)
        rows.append(row)
    return rows


def generic_arith(image):
    """Generic region, MMR 0, template 0, TPGDON 0, nominal AT pixels.

    The 16 context pixels of template 0: row y-2 at x-2..x+2 (x-2 and x+2 are A4 and A3),
    row y-1 at x-3..x+3 (A2 and A1 at the ends), row y at x-4..x-1. Context numbering only
    has to be a bijection of the decoder's (each context has its own adaptive state).
    """
    rows = _bitmap(image)
    blank = bytearray(image.width + 8)
    coder = MQEncoder(1 << 16)
    for y in range(image.height):
        r2 = rows[y - 2] if y >= 2 else blank
        r1 = rows[y - 1] if y >= 1 else blank
        r0 = rows[y]
        # windows at x = 0 (padded index p = x + 4): r2[p-2..p+1], r1[p-3..p+2], r0[p-4..p-1]
        w2 = (r2[2] << 3) | (r2[3] << 2) | (r2[4] << 1) | r2[5]
        w1 = (r1[1] << 5) | (r1[2] << 4) | (r1[3] << 3) | (r1[4] << 2) | (r1[5] << 1) | r1[6]
        w0 = 0
        for x in range(image.width):
            p = x + 4
            w2 = ((w2 << 1) | r2[p + 2]) & 0x1F
            w1 = ((w1 << 1) | r1[p + 3]) & 0x7F
            pixel = r0[p]
            coder.encode((w2 << 11) | (w1 << 4) | w0, pixel)
            w0 = ((w0 << 1) | pixel) & 0xF
    return coder.flush()


def _segment(number, kind, data, page=1):
    return struct.pack('>IBBBI', number, kind & 0x3F, 0, page, len(data)) + data


def _region(image):
    return struct.pack('>IIIIB', image.width, image.height, 0, 0, 0)


def jbig2(image, mmr):
    """Embedded-profile JBIG2 stream (no file header, no end-of-page or end-of-file)."""
    page = struct.pack('>IIIIBH', image.width, image.height, 0, 0, 0x01, 0)  # eventually lossless
    if mmr:
        region = _region(image) + b'\x01' + _pack(g4_encode(image))
    else:
        region = _region(image) + b'\x00' + struct.pack('>8b', *AT) + generic_arith(image)
    return _segment(0, 48, page) + _segment(1, 39, region)  # 39: immediate lossless generic region


@functools.lru_cache(maxsize=None)
def jbig2_mmr_page():
    return jbig2(a4_150(), mmr=True)


@functools.lru_cache(maxsize=None)
def jbig2_arith_page():
    return jbig2(small_480(), mmr=False)

# ---------------------------------------------------------------- Type 1 (PFB) program


def _t1_crypt(data, r):
    out = bytearray()
    for byte in data:
        cipher = byte ^ (r >> 8)
        r = ((cipher + r) * 52845 + 22719) & 0xFFFF
        out.append(cipher)
    return bytes(out)


def _t1_charstring(*ops):
    codes = {'hsbw': b'\x0d', 'rmoveto': b'\x15', 'rlineto': b'\x05', 'closepath': b'\x09', 'endchar': b'\x0e',
             'callothersubr': b'\x0c\x10', 'pop': b'\x0c\x11', 'setcurrentpoint': b'\x0c\x21', 'return': b'\x0b'}
    plain = b''.join(_t1_num(op) if isinstance(op, int) else codes[op] for op in ops)
    return _t1_crypt(b'\0\0\0\0' + plain, 4330)  # lenIV 4


def _t1_num(v):
    """Type 1 charstring number: as in Type 2 up to ±1131, else 255 and a 32-bit integer
    (Type 2's 28 shortint does not exist in Type 1; review N-02)."""
    return _cs_num(v) if -1131 <= v <= 1131 else b'\xff' + struct.pack('>i', v)


# Type 1 charstrings take exactly one `dx dy` pair per rlineto (several pairs is Type 2 only;
# iteration 08 review R-03). Type 1 closepath does not move the current point, so the ring's
# inner contour starts from the outer contour's last point.
T1_GLYPHS = {
    '.notdef': ('', 900),
    'square': ('100 0 rmoveto 700 0 rlineto 0 700 rlineto -700 0 rlineto closepath', 900),
    'ring': ('50 0 rmoveto 800 0 rlineto 0 750 rlineto -800 0 rlineto closepath '
             '200 -550 rmoveto 0 350 rlineto 400 0 rlineto 0 -350 rlineto closepath', 900),
    'triangle': ('100 0 rmoveto 700 0 rlineto -350 700 rlineto closepath', 900),
}


def _t1_ops(text, width):
    ops = [0, width, 'hsbw']
    for token in text.split():
        ops.append(int(token) if token.lstrip('-').isdigit() else token)
    return ops + ['endchar']


def pfb():
    """A synthetic Type 1 font as a PFB file (ASCII, binary eexec and trailer segments)."""
    clear = ('%!PS-AdobeFont-1.0: DesMouType1 001.000\n'
             '12 dict begin\n'
             '/FontInfo 2 dict dup begin /FullName (DesMou Synthetic Type 1) readonly def '
             '/FamilyName (DesMou Synthetic) readonly def end readonly def\n'
             '/FontName /DesMouType1 def\n'
             '/Encoding 256 array 0 1 255 {1 index exch /.notdef put} for\n'
             'dup 65 /square put dup 66 /ring put dup 67 /triangle put readonly def\n'
             '/PaintType 0 def /FontType 1 def\n'
             '/FontMatrix [0.001 0 0 0.001 0 0] readonly def\n'
             '/FontBBox {0 -200 900 800} readonly def\n'
             'currentdict end\ncurrentfile eexec\n').encode('ascii')
    subrs = [_t1_charstring(3, 0, 'callothersubr', 'pop', 'pop', 'setcurrentpoint', 'return'),
             _t1_charstring(0, 1, 'callothersubr', 'return'), _t1_charstring(0, 2, 'callothersubr', 'return'),
             _t1_charstring('return')]
    private = (b'dup /Private 10 dict dup begin\n'
               b'/RD{string currentfile exch readstring pop}executeonly def\n'
               b'/ND{noaccess def}executeonly def\n/NP{noaccess put}executeonly def\n'
               b'/BlueValues [-20 0 700 720] ND\n/StdHW [80] ND\n/StdVW [80] ND\n/MinFeature{16 16}ND\n'
               b'/password 5839 def\n/lenIV 4 def\n'
               b'/Subrs %d array\n' % len(subrs))
    for i, s in enumerate(subrs):
        private += b'dup %d %d RD ' % (i, len(s)) + s + b' NP\n'
    private += b'ND\n2 index /CharStrings %d dict dup begin\n' % len(T1_GLYPHS)
    for name, (outline, width) in T1_GLYPHS.items():
        s = _t1_charstring(*_t1_ops(outline, width))
        private += b'/%s %d RD ' % (name.encode(), len(s)) + s + b' ND\n'
    private += b'end\nend\nreadonly put\nnoaccess put\ndup/FontName get exch definefont pop\nmark currentfile closefile\n'
    binary = _t1_crypt(b'MRVL' + private, 55665)
    assert not all(chr(c) in '0123456789abcdefABCDEF \t\r\n' for c in binary[:4]), 'eexec section must read as binary'
    trailer = (('0' * 64 + '\n') * 8 + 'cleartomark\n').encode('ascii')

    def part(kind, data):
        return bytes([0x80, kind]) + struct.pack('<I', len(data)) + data
    return part(1, clear) + part(2, binary) + part(1, trailer) + b'\x80\x03'


def pfb_to_fontfile(data):
    """PFB segments -> (cleartext + binary + trailer, Length1, Length2, Length3), as for FontFile."""
    parts, offset = [], 0
    while True:
        if data[offset] != 0x80:
            raise ValueError('not a PFB segment')
        kind = data[offset + 1]
        if kind == 3:
            break
        length = struct.unpack('<I', data[offset + 2:offset + 6])[0]
        parts.append((kind, data[offset + 6:offset + 6 + length]))
        offset += 6 + length
    if [k for k, _ in parts] != [1, 2, 1]:
        raise ValueError('expected ASCII, binary and trailer segments')
    return b''.join(p for _, p in parts), len(parts[0][1]), len(parts[1][1]), len(parts[2][1])

# ---------------------------------------------------------------- CID-keyed CFF (CJK)


def cid_cff():
    """CIDFontType0C: ROS Adobe-Identity-0, 4 glyphs (CIDs 0..3), one FD, FDSelect format 0."""
    def charstring(*ops):
        return b''.join(_cs_num(op) if isinstance(op, int) else {'rmoveto': b'\x15', 'rlineto': b'\x05', 'endchar': b'\x0e'}[op]
                        for op in ops)
    charstrings = [
        charstring(900, 'endchar'),
        charstring(900, 100, 0, 'rmoveto', 700, 0, 0, 700, -700, 0, 'rlineto', 'endchar'),
        charstring(900, 50, 0, 'rmoveto', 800, 0, 0, 750, -800, 0, 'rlineto',
                   200, -550, 'rmoveto', 0, 350, 400, 0, 0, -350, 'rlineto', 'endchar'),
        charstring(900, 100, 0, 'rmoveto', 700, 0, -350, 700, 'rlineto', 'endchar'),
    ]
    header, name = b'\x01\x00\x04\x04', _index([b'DesMouCID'])
    strings = _index([b'Adobe', b'Identity', b'DesMouCID-FD0'])  # SIDs 391, 392, 393
    gsubrs = _index([])
    charset = b'\x00' + struct.pack('>HHH', 1, 2, 3)  # format 0: CIDs of glyphs 1..3
    fdselect = b'\x00' + bytes(len(charstrings))      # format 0: every glyph uses FD 0
    cs_index = _index(charstrings)
    private = b'\x8b\x15'  # nominalWidthX 0

    def top(charset_off, fdselect_off, cs_off, fdarray_off):
        return (_cs_num(391) + _cs_num(392) + _cs_num(0) + b'\x0c\x1e'  # ROS (first operator)
                + _cs_num(4) + b'\x0c\x22'                                # CIDCount
                + _cs_num(0) + _cs_num(-200) + _cs_num(900) + _cs_num(800) + b'\x05'
                + _dict_int32(charset_off) + b'\x0f' + _dict_int32(cs_off) + b'\x11'
                + _dict_int32(fdarray_off) + b'\x0c\x24' + _dict_int32(fdselect_off) + b'\x0c\x25')

    def font_dict(priv_off):
        return _cs_num(393) + b'\x0c\x26' + _dict_int32(len(private)) + _dict_int32(priv_off) + b'\x12'
    size_top = len(_index([top(0, 0, 0, 0)]))
    size_fd = len(_index([font_dict(0)]))
    charset_off = len(header) + len(name) + size_top + len(strings) + len(gsubrs)
    fdselect_off = charset_off + len(charset)
    cs_off = fdselect_off + len(fdselect)
    fdarray_off = cs_off + len(cs_index)
    priv_off = fdarray_off + size_fd
    top_index = _index([top(charset_off, fdselect_off, cs_off, fdarray_off)])
    fd_index = _index([font_dict(priv_off)])
    assert len(top_index) == size_top and len(fd_index) == size_fd
    return header + name + top_index + strings + gsubrs + charset + fdselect + cs_index + fd_index + private


TO_UNICODE_CJK = ('/CIDInit /ProcSet findresource begin 12 dict begin begincmap\n'
                  '/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def\n'
                  '/CMapName /DesMou-Synthetic-CJK-UCS def /CMapType 2 def\n'
                  '1 begincodespacerange <0000> <FFFF> endcodespacerange\n'
                  '3 beginbfchar <0001> <4E00> <0002> <4E8C> <0003> <4E09> endbfchar\n'
                  'endcmap CMapName currentdict /CMap defineresource pop end end\n').encode()

# ---------------------------------------------------------------- document assembly


def page_size(page):
    """MediaBox (points). Pages 2 and 3 map one image pixel to one raster pixel at zoom 100."""
    if page == 1:
        return 595, 842
    if page == 2:
        image = a4_150()
        return image.width * .75 + 60, image.height * .75 + 60
    if page == 3:
        image = small_480()
        return image.width * .75 + 60, image.height * .75 + 60
    return 300, 225


def _num(v):
    return ('%d' % v if float(v).is_integer() else ('%.2f' % v).rstrip('0')).encode()


TYPE1_PAGE = b'''0 g BT /T1 40 Tf 20 160 Td (ABC) Tj ET
0.8 0 0 rg BT /T1D 40 Tf 20 100 Td (abc) Tj ET'''
CJK_PAGE = b'''0 g BT /CH 40 Tf 20 160 Td <000100020003> Tj ET
0 g BT /CV 40 Tf 240 200 Td <000100020003> Tj ET
0 0 0.8 rg BT /NE 30 Tf 20 40 Td <4E004E8C4E09> Tj ET'''


@functools.lru_cache(maxsize=None)
def fixture():
    g4, mmr, arith = ccitt_page(), jbig2_mmr_page(), jbig2_arith_page()
    t1, length1, length2, length3 = pfb_to_fontfile(pfb())
    cid = cid_cff()
    objects = {1: b'<< /Type /Catalog /Pages 2 0 R >>',
               2: b'<< /Type /Pages /Kids [3 0 R 4 0 R 5 0 R 6 0 R 7 0 R] /Count 5 >>'}
    image = b'/Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /DeviceGray /BitsPerComponent 1 '
    contents, resources = {}, {}
    w, h = page_size(1)
    contents[3] = b'q %s 0 0 %s 0 0 cm /Im Do Q' % (_num(w), _num(h))
    objects[20] = _raw_stream(g4, image % (a4_300().width, a4_300().height) +
                              b'/Filter /CCITTFaxDecode /DecodeParms << /K -1 /Columns %d /Rows %d >>' % (a4_300().width, a4_300().height))
    resources[3] = b'<< /XObject << /Im 20 0 R >> >>'
    for page, number, data, img in ((2, 4, mmr, a4_150()), (3, 5, arith, small_480())):
        contents[number] = b'q %s 0 0 %s 30 30 cm /Im Do Q' % (_num(img.width * .75), _num(img.height * .75))
        objects[20 + page - 1] = _raw_stream(data, image % (img.width, img.height) + b'/Filter /JBIG2Decode')
        resources[number] = b'<< /XObject << /Im %d 0 R >> >>' % (20 + page - 1)
    contents[6], contents[7] = TYPE1_PAGE, CJK_PAGE
    resources[6] = b'<< /Font << /T1 30 0 R /T1D 31 0 R >> >>'
    resources[7] = b'<< /Font << /CH 40 0 R /CV 41 0 R /NE 45 0 R >> >>'
    descriptor = (b'<< /Type /FontDescriptor /FontName /%s /Flags %d /FontBBox [0 -200 900 800] /ItalicAngle 0 '
                  b'/Ascent 800 /Descent -200 /CapHeight 700 /StemV 80%s >>')
    # Type 1 from the PFB: built-in encoding, and a /Differences encoding of a, b, c
    objects[30] = b'<< /Type /Font /Subtype /Type1 /BaseFont /DesMouType1 /FirstChar 65 /LastChar 67 /Widths [900 900 900] /FontDescriptor 32 0 R >>'
    objects[31] = (b'<< /Type /Font /Subtype /Type1 /BaseFont /DesMouType1 /FirstChar 97 /LastChar 99 /Widths [900 900 900] '
                   b'/Encoding << /Type /Encoding /Differences [97 /square /ring /triangle] >> /FontDescriptor 32 0 R >>')
    objects[32] = descriptor % (b'DesMouType1', 4, b' /FontFile 33 0 R')
    objects[33] = _stream(t1, b'/Length1 %d /Length2 %d /Length3 %d' % (length1, length2, length3))
    # CJK: CID-keyed CFF, horizontal and vertical; non-embedded Adobe-Japan1 font
    cid_font = (b'<< /Type /Font /Subtype /CIDFontType0 /BaseFont /DesMouCID /CIDSystemInfo << /Registry (Adobe) '
                b'/Ordering (Identity) /Supplement 0 >> /FontDescriptor 43 0 R /DW 900 /W [1 [900 900 900]] /DW2 [880 -1000] >>')
    objects[40] = b'<< /Type /Font /Subtype /Type0 /BaseFont /DesMouCID-Identity-H /Encoding /Identity-H /DescendantFonts [42 0 R] /ToUnicode 46 0 R >>'
    objects[41] = b'<< /Type /Font /Subtype /Type0 /BaseFont /DesMouCID-Identity-V /Encoding /Identity-V /DescendantFonts [42 0 R] /ToUnicode 46 0 R >>'
    objects[42] = cid_font
    objects[43] = descriptor % (b'DesMouCID', 4, b' /FontFile3 44 0 R')
    objects[44] = _stream(cid, b'/Subtype /CIDFontType0C')
    objects[45] = (b'<< /Type /Font /Subtype /Type0 /BaseFont /DesMouNonEmbeddedMincho /Encoding /UniJIS-UCS2-H '
                   b'/DescendantFonts [47 0 R] >>')
    objects[46] = _stream(TO_UNICODE_CJK)
    objects[47] = (b'<< /Type /Font /Subtype /CIDFontType0 /BaseFont /DesMouNonEmbeddedMincho /CIDSystemInfo << /Registry (Adobe) '
                   b'/Ordering (Japan1) /Supplement 6 >> /FontDescriptor 48 0 R /DW 1000 >>')
    objects[48] = descriptor % (b'DesMouNonEmbeddedMincho', 6, b'')
    for page_number, obj in zip(range(1, PAGES + 1), range(3, 8)):
        w, h = page_size(page_number)
        objects[obj] = (b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %s %s] /Contents %d 0 R /Resources %s >>'
                        % (_num(w), _num(h), obj + 7, resources[obj]))
        objects[obj + 7] = _stream(contents[obj])
    out = bytearray(b'%PDF-1.7\n%\xe2\xe3\xcf\xd3\n')
    offsets = {}
    for n in sorted(objects):
        offsets[n] = len(out)
        out += b'%d 0 obj\n' % n + objects[n] + b'\nendobj\n'
    size = max(objects) + 1
    xref = len(out)
    out += b'xref\n0 %d\n' % size
    for n in range(size):
        out += (b'%010d 00000 n \n' % offsets[n]) if n in offsets else b'0000000000 65535 f \n'
    out += b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (size, xref)
    return bytes(out)

# ---------------------------------------------------------------- expectations


def size(page, zoom=100):
    w, h = page_size(page)
    return math.ceil(w * zoom / 75), math.ceil(h * zoom / 75)


# (page, x_pt, y_pt, rgb, tolerance) for the typeset pages: glyph interiors and counters.
POINTS = [
    (4, 38, 174, (0, 0, 0), 8), (4, 61, 175, (0, 0, 0), 8), (4, 74, 175, (255, 255, 255), 8), (4, 110, 167, (0, 0, 0), 8),
    (4, 99, 185, (255, 255, 255), 8), (4, 38, 114, (204, 0, 0), 10), (4, 74, 115, (255, 255, 255), 8),
    (4, 110, 107, (204, 0, 0), 10), (4, 5, 5, (255, 255, 255), 2),
    (5, 38, 174, (0, 0, 0), 8), (5, 61, 175, (0, 0, 0), 8), (5, 74, 175, (255, 255, 255), 8), (5, 110, 167, (0, 0, 0), 8),
    (5, 99, 185, (255, 255, 255), 8),
    # Identity-V at (240, 200), 40 pt, DW2 [880 -1000]: square, ring (counter), triangle downwards
    (5, 240, 178, (0, 0, 0), 8), (5, 228, 140, (0, 0, 0), 8), (5, 240, 140, (255, 255, 255), 8), (5, 240, 92, (0, 0, 0), 8),
    (5, 270, 178, (255, 255, 255), 2), (5, 240, 205, (255, 255, 255), 2),
]
FALLBACK = (5, 20, 30, 140, 75)  # non-embedded CJK row (x0, y0, x1, y1 in points): ink reported


class Raster:
    """RGBA raster with pixel(x, y) and row(y) access, from either PNG the renderers write
    (our unfiltered RGBA encoder in the WASM path, a filtered PNG from the native worker)."""

    def __init__(self, width, height, rgba):
        if len(rgba) != width * height * 4:
            raise ValueError('raster size')
        self.width, self.height, self.data = width, height, rgba

    @classmethod
    def from_png(cls, png):
        width, height = struct.unpack('>II', png[16:24])
        if png[24:29] == b'\x08\x06\x00\x00\x00':
            chunks, offset = [], 8
            while offset < len(png):
                length = struct.unpack('>I', png[offset:offset + 4])[0]
                if png[offset + 4:offset + 8] == b'IDAT':
                    chunks.append(png[offset + 8:offset + 8 + length])
                offset += 12 + length
            raw = zlib.decompress(b''.join(chunks))
            stride = width * 4 + 1
            if len(raw) == stride * height and all(raw[y * stride] == 0 for y in range(height)):
                return cls(width, height, b''.join(raw[y * stride + 1:(y + 1) * stride] for y in range(height)))
        import io
        from PIL import Image
        image = Image.open(io.BytesIO(png)).convert('RGBA')
        return cls(image.width, image.height, image.tobytes())

    def __call__(self, x, y):
        i = (y * self.width + x) * 4
        return tuple(self.data[i:i + 4])

    def row(self, y):
        return self.data[y * self.width * 4:(y + 1) * self.width * 4]


def _gray_row(raster, y, left, count):
    row = raster.row(y)[left * 4:(left + count) * 4]
    return [(r * 299 + g * 587 + b * 114) // 1000 for r, g, b in zip(row[0::4], row[1::4], row[2::4])]


def exact_mismatches(image, raster, left=40, top=40, threshold=128):
    """Pixels of a 1:1 bilevel image whose rendered gray disagrees with the source bit."""
    wrong = 0
    for y in range(image.height):
        expected = bytearray(image.width)
        for a, b in image.row(y):
            expected[a:b] = b'\x01' * (b - a)
        got = _gray_row(raster, top + y, left, image.width)
        wrong += sum(1 for e, g in zip(expected, got) if (g < threshold) != e)
    return wrong


def block_errors(image, raster, block=16):
    """Ink fraction per block of a page-filling image downsampled onto `raster`: returns
    (max abs error, mean abs error, blocks) against the exact source coverage."""
    rw, rh = raster.width, raster.height
    sx, sy = image.width / rw, image.height / rh
    cols, rows = rw // block, rh // block
    cover = [[0.0] * cols for _ in range(rows)]
    for y in range(image.height):
        by = int(y / sy) // block
        if by >= rows:
            continue
        line = cover[by]
        for a, b in image.row(y):
            x = a
            while x < b:
                bx = int(x / sx) // block
                if bx >= cols:
                    break
                edge = min(b, max(x + 1, math.ceil((bx + 1) * block * sx)))
                line[bx] += edge - x
                x = edge
    area = (block * sx) * (block * sy)
    inks = [[0] * cols for _ in range(rows)]
    for y in range(rows * block):
        gray = _gray_row(raster, y, 0, cols * block)
        line = inks[y // block]
        for bx in range(cols):
            line[bx] += sum(255 - g for g in gray[bx * block:(bx + 1) * block])
    worst = total = 0.0
    for by in range(rows):
        for bx in range(cols):
            error = abs(inks[by][bx] / (255 * block * block) - cover[by][bx] / area)
            worst, total = max(worst, error), total + error
    return round(worst, 4), round(total / (rows * cols), 4), rows * cols


def ink(pixel, page, box, zoom=100):
    scale = zoom / 75
    height = size(page, zoom)[1]
    x0, y0, x1, y1 = box[1:]
    return sum(1 for px in range(int(x0 * scale), int(x1 * scale)) for py in range(int(height - y1 * scale), int(height - y0 * scale))
               if sum(pixel(px, py)[:3]) < 3 * 200)


def metrics(page, raster):
    """Measured values reported beside the pass/fail checks."""
    if page == 1:
        worst, mean, blocks = block_errors(a4_300(), raster)
        return {'block_ink_error_max': worst, 'block_ink_error_mean': mean, 'blocks': blocks}
    if page in (2, 3):
        image = a4_150() if page == 2 else small_480()
        return {'pixels_differing': exact_mismatches(image, raster), 'pixels': image.width * image.height}
    if page == 5:
        return {'non_embedded_cjk_ink_pixels': ink(raster, 5, FALLBACK)}
    return {}


def check(page, pixel, zoom=100):
    """Failures of one page (empty list when it renders as specified) at zoom 100;
    `pixel` is a Raster (pixel(x, y) and row(y))."""
    if zoom != 100:
        raise ValueError('expectations are defined at zoom 100')
    failures = []
    if page == 1:
        worst, mean, blocks = block_errors(a4_300(), pixel)
        if worst > .2 or mean > .02:
            failures.append(('ccitt block ink error', worst, mean, blocks))
    elif page in (2, 3):
        image = a4_150() if page == 2 else small_480()
        wrong = exact_mismatches(image, pixel)
        if wrong:
            failures.append(('jbig2 pixels differing', wrong, image.width * image.height))
    height = size(page, zoom)[1]
    for p, x, y, rgb, tol in POINTS:
        if p != page:
            continue
        value = pixel(int(x * 4 / 3), int(height - y * 4 / 3))[:3]
        if any(abs(a - b) > tol for a, b in zip(value, rgb)):
            failures.append(((x, y), value, rgb))
    return failures


if __name__ == '__main__':
    import sys
    sys.stdout.buffer.write(fixture())


def long_scan(pages=768):
    """A near-limit exam packet. Independent A4 G4 streams and a distinct footer on every page."""
    if type(pages) is not int or not 1 <= pages <= 800:
        raise ValueError('invalid page count')
    scan = _raw_stream(ccitt_page(), b'/Type /XObject /Subtype /Image /Width 2480 /Height 3508 '
                       b'/ColorSpace /DeviceGray /BitsPerComponent 1 /Filter /CCITTFaxDecode '
                       b'/DecodeParms << /K -1 /Columns 2480 /Rows 3508 >>')
    data = bytearray(b'%PDF-1.7\n')
    offsets = []

    def put(body):
        offsets.append(len(data))
        data.extend(b'%d 0 obj\n' % len(offsets) + body + b'\nendobj\n')

    put(b'<< /Type /Catalog /Pages 2 0 R >>')
    kids = b' '.join(b'%d 0 R' % (3 + 3*i) for i in range(pages))
    put(b'<< /Type /Pages /Count %d /Kids [%s] >>' % (pages, kids))
    for i in range(pages):
        put(b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents %d 0 R '
            b'/Resources << /XObject << /Im %d 0 R >> >> >>' % (4 + 3*i, 5 + 3*i))
        put(_stream(b'q 595 0 0 842 0 0 cm /Im Do Q 0 g 10 2 %.2f 6 re f' % (10 + i / 2)))
        put(scan)
    xref = len(data)
    data.extend(b'xref\n0 %d\n0000000000 65535 f \n' % (len(offsets) + 1))
    for offset in offsets:
        data.extend(b'%010d 00000 n \n' % offset)
    data.extend(b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(offsets) + 1, xref))
    return bytes(data)
