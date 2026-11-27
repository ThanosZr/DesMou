"""Representative complex synthetic PDF for A3/A4 fidelity (Linux native and portable WASM).

Generated deterministically in pure Python at test time (no committed binary, no third
party font, image or document). It exercises the structures that real exam papers and
solutions use, beyond the minimal Type3/RGB probe of tools/pdf_fidelity.py:

page 1  fonts: an embedded TrueType program (FontFile2) used both as a simple symbolic
        font and as a Type0/CIDFontType2 Identity-H font with a ToUnicode CMap (Greek);
        an embedded CFF program (FontFile3/Type1C, LaTeX/dvipdfmx style); and three
        NON-embedded standard fonts (Helvetica, Times-Roman, Courier), which depend on
        the renderer's built-in font substitutes.
page 2  images: baseline JPEG (DCTDecode, YCbCr 4:4:4), Flate RGB with a soft mask,
        CCITT Group 4 bilevel (scanned-paper style), Indexed palette, 16-bit gray and
        DeviceCMYK fills.
page 3  vector/transparency: axial shading, constant alpha with overlap, even-odd fill,
        clipped Bezier circle and a dashed stroke.
page 4  /Rotate 90 on a landscape MediaBox.
page 5  one Form XObject drawn three times (translated, scaled, rotated).
The file uses a compressed cross-reference stream and an object stream (PDF 1.5).

The synthetic font glyphs are geometric (square, square ring with a counter, triangle)
so pixel expectations are exact. Expectations are in PDF points; at zoom 100 the
renderers use 4/3 pixel per point (zoom / 75).
"""
import struct
import zlib

PAGE = (300, 225)
GREEK = 'ΑΩΔ'

# ---------------------------------------------------------------- TrueType program


def _tt_glyph(contours):
    xs = [x for c in contours for x, _ in c]
    ys = [y for c in contours for _, y in c]
    out = struct.pack('>hhhhh', len(contours), min(xs), min(ys), max(xs), max(ys))
    end = -1
    for c in contours:
        end += len(c)
        out += struct.pack('>H', end)
    out += struct.pack('>H', 0)  # no instructions
    points = [p for c in contours for p in c]
    out += bytes([0x01] * len(points))  # on-curve, 16-bit deltas
    px = py = 0
    xd, yd = b'', b''
    for x, y in points:
        xd += struct.pack('>h', x - px)
        yd += struct.pack('>h', y - py)
        px, py = x, y
    out += xd + yd
    return out + b'\0' * (len(out) % 2)


# TrueType outer contours are clockwise, counters anticlockwise.
GLYPHS = {
    'square': [[(100, 0), (100, 700), (800, 700), (800, 0)]],
    'ring': [[(50, 0), (50, 750), (850, 750), (850, 0)], [(250, 200), (650, 200), (650, 550), (250, 550)]],
    'triangle': [[(100, 0), (450, 700), (800, 0)]],
}


def _checksum(data):
    data += b'\0' * (-len(data) % 4)
    return sum(struct.unpack('>%dI' % (len(data) // 4), data)) & 0xFFFFFFFF


def truetype():
    glyphs = [b''] + [_tt_glyph(GLYPHS[n]) for n in ('square', 'ring', 'triangle')]
    loca, offset = [], 0
    for g in glyphs:
        loca.append(offset // 2)
        offset += len(g)
    loca.append(offset // 2)
    n = len(glyphs)
    tables = {
        b'head': struct.pack('>IIIIHHqqhhhhHHhhh', 0x10000, 0x10000, 0, 0x5F0F3CF5, 0x000B, 1000, 0, 0,
                             0, 0, 900, 800, 0, 8, 2, 0, 0),
        b'hhea': struct.pack('>IhhhHhhhhhhhhhhhH', 0x10000, 800, -200, 0, 900, 0, 0, 850, 1, 0, 0, 0, 0, 0, 0, 0, n),
        b'maxp': struct.pack('>IHHHHHHHHHHHHHH', 0x10000, n, 8, 2, 0, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0),
        # left side bearing = xMin of each glyph (FreeType positions outlines by it)
        b'hmtx': b''.join(struct.pack('>Hh', 900, lsb) for lsb in (0, 100, 50, 100)),
        b'loca': struct.pack('>%dH' % len(loca), *loca),
        b'glyf': b''.join(glyphs),
        b'post': struct.pack('>IIhhIIIII', 0x30000, 0, -100, 50, 0, 0, 0, 0, 0),
    }
    # cmap: (1,0) byte table and (3,0) symbol table, codes A..C -> glyphs 1..3.
    mac = bytearray(256)
    for i in range(3):
        mac[65 + i] = 1 + i
    fmt0 = struct.pack('>HHH', 0, 262, 0) + bytes(mac)
    segs = [(0xF041, 0xF043, (1 - 0xF041) & 0xFFFF), (0xFFFF, 0xFFFF, 1)]
    # segCountX2 4, searchRange 4, entrySelector 1, rangeShift 0 (two segments).
    fmt4 = struct.pack('>HHHHHHH', 4, 16 + 8 * len(segs), 0, 2 * len(segs), 4, 1, 0)
    fmt4 += b''.join(struct.pack('>H', e) for _, e, _ in segs) + b'\0\0'
    fmt4 += b''.join(struct.pack('>H', s) for s, _, _ in segs)
    fmt4 += b''.join(struct.pack('>H', d) for _, _, d in segs)
    fmt4 += b'\0\0' * len(segs)
    tables[b'cmap'] = struct.pack('>HHHHIHHI', 0, 2, 1, 0, 20, 3, 0, 20 + len(fmt0)) + fmt0 + fmt4
    names = [(1, 'DesMou Synthetic'), (2, 'Regular'), (4, 'DesMou Synthetic'), (6, 'DesMouSynthetic')]
    strings = b''.join(s.encode('utf-16-be') for _, s in names)
    records, pos = b'', 0
    for nid, s in names:
        size = len(s.encode('utf-16-be'))
        records += struct.pack('>HHHHHH', 3, 1, 0x409, nid, size, pos)
        pos += size
    tables[b'name'] = struct.pack('>HHH', 0, len(names), 6 + 12 * len(names)) + records + strings
    tables[b'OS/2'] = struct.pack('>HhHHHhhhhhhhhhhh10sIIII4sHHHhhhHH', 1, 900, 400, 5, 0, 600, 600, 0, 0, 600, 600,
                                  0, 0, 50, 300, 0, b'\0' * 10, 0, 0, 0, 0, b'MRVL', 0x40, 0x20, 0xF043, 800, -200,
                                  0, 800, 200) + struct.pack('>II', 1, 0)
    tags = sorted(tables)
    head = struct.pack('>IHHHH', 0x10000, len(tags), 128, 3, len(tags) * 16 - 128)
    offset = 12 + 16 * len(tags)
    directory, body, where = b'', b'', {}
    for tag in tags:
        data = tables[tag]
        where[tag] = offset + len(body)
        directory += struct.pack('>4sIII', tag, _checksum(data), where[tag], len(data))
        body += data + b'\0' * (-len(data) % 4)
    font = bytearray(head + directory + body)
    adjust = (0xB1B0AFBA - _checksum(bytes(font))) & 0xFFFFFFFF
    at = where[b'head'] + 8  # checkSumAdjustment field
    font[at:at + 4] = struct.pack('>I', adjust)
    return bytes(font)

# ---------------------------------------------------------------- CFF (Type1C) program


def _cs_num(v):
    if -107 <= v <= 107:
        return bytes([v + 139])
    if 108 <= v <= 1131:
        v -= 108
        return bytes([(v >> 8) + 247, v & 0xFF])
    if -1131 <= v <= -108:
        v = -v - 108
        return bytes([(v >> 8) + 251, v & 0xFF])
    return b'\x1c' + struct.pack('>h', v)


def _dict_int32(v):
    return b'\x1d' + struct.pack('>i', v)


def _index(items):
    if not items:
        return b'\0\0'
    offsets, pos = [1], 1
    for item in items:
        pos += len(item)
        offsets.append(pos)
    size = 1 if pos < 0x100 else 2 if pos < 0x10000 else 4
    fmt = {1: 'B', 2: 'H', 4: 'I'}[size]
    return struct.pack('>HB', len(items), size) + b''.join(struct.pack('>' + fmt, o) for o in offsets) + b''.join(items)


def cff():
    def charstring(*ops):
        out = b''
        for op in ops:
            if isinstance(op, int):
                out += _cs_num(op)
            else:
                out += {'rmoveto': b'\x15', 'rlineto': b'\x05', 'endchar': b'\x0e'}[op]
        return out
    # PostScript/CFF outer contours are anticlockwise; the first number is the width.
    strings = [b'sq', b'ring', b'tri']
    charstrings = [
        charstring(900, 'endchar'),
        charstring(900, 100, 0, 'rmoveto', 700, 0, 0, 700, -700, 0, 'rlineto', 'endchar'),
        charstring(900, 50, 0, 'rmoveto', 800, 0, 0, 750, -800, 0, 'rlineto',
                   200, -550, 'rmoveto', 0, 350, 400, 0, 0, -350, 'rlineto', 'endchar'),
        charstring(900, 100, 0, 'rmoveto', 700, 0, -350, 700, 'rlineto', 'endchar'),
    ]
    header, name = b'\x01\x00\x04\x01', _index([b'DesMouCFF'])
    string_index, gsubrs = _index(strings), _index([])
    charset = b'\x00' + struct.pack('>HHH', 391, 392, 393)  # format 0: SIDs of glyphs 1..3
    cs_index = _index(charstrings)
    private = b'\x8b\x15'  # nominalWidthX 0

    def top(cs_off, charset_off, priv_off):
        return (_cs_num(0) + _cs_num(-200) + _cs_num(900) + _cs_num(800) + b'\x05'  # FontBBox
                + _dict_int32(charset_off) + b'\x0f' + _dict_int32(cs_off) + b'\x11'
                + _dict_int32(len(private)) + _dict_int32(priv_off) + b'\x12')
    size_top = len(_index([top(0, 0, 0)]))
    base = len(header) + len(name) + size_top + len(string_index) + len(gsubrs)
    charset_off = base
    cs_off = charset_off + len(charset)
    priv_off = cs_off + len(cs_index)
    top_index = _index([top(cs_off, charset_off, priv_off)])
    assert len(top_index) == size_top
    return header + name + top_index + string_index + gsubrs + charset + cs_index + private

# ---------------------------------------------------------------- JPEG and CCITT


def _rgb_to_ycc(r, g, b):
    y = .299 * r + .587 * g + .114 * b
    return [round(y), round(128 - .168736 * r - .331264 * g + .5 * b), round(128 + .5 * r - .418688 * g - .081312 * b)]


JPEG_QUADRANTS = [[(200, 40, 40), (40, 160, 60)], [(30, 60, 200), (230, 200, 40)]]


def jpeg():
    """Baseline 16x16 YCbCr 4:4:4 JPEG with four uniform 8x8 blocks (DC-only coding)."""
    dc_bits = [0, 1, 5, 1, 1, 1, 1, 1, 1, 0, 0, 0, 0, 0, 0, 0]
    dc_vals = list(range(12))
    ac_bits, ac_vals = [0, 2] + [0] * 14, [0x00, 0xF0]  # only EOB (and ZRL) are ever used

    def codes(bits, vals):
        table, code, k = {}, 0, 0
        for length in range(1, 17):
            for _ in range(bits[length - 1]):
                table[vals[k]] = (code, length)
                code += 1
                k += 1
            code <<= 1
        return table
    dc, ac = codes(dc_bits, dc_vals), codes(ac_bits, ac_vals)
    out_bits = []

    def put(value, length):
        out_bits.extend((value >> (length - 1 - i)) & 1 for i in range(length))
    previous = [0, 0, 0]
    for row in range(2):
        for col in range(2):
            ycc = _rgb_to_ycc(*JPEG_QUADRANTS[row][col])
            for comp in range(3):
                coefficient = 8 * (ycc[comp] - 128)  # DC of a uniform block, all-ones quantization
                diff = coefficient - previous[comp]
                previous[comp] = coefficient
                size = abs(diff).bit_length()
                put(*dc[size])
                if size:
                    put(diff if diff > 0 else diff + (1 << size) - 1, size)
                put(*ac[0x00])  # EOB
    out_bits.extend([1] * (-len(out_bits) % 8))
    data = bytearray()
    for i in range(0, len(out_bits), 8):
        byte = int(''.join(map(str, out_bits[i:i + 8])), 2)
        data.append(byte)
        if byte == 0xFF:
            data.append(0)

    def segment(marker, payload):
        return struct.pack('>BBH', 0xFF, marker, len(payload) + 2) + payload
    return (b'\xff\xd8' + segment(0xE0, b'JFIF\0\x01\x01\0\0\x01\0\x01\0\0')
            + segment(0xDB, b'\x00' + bytes([1] * 64))
            + segment(0xC0, struct.pack('>BHHB', 8, 16, 16, 3) + b'\x01\x11\x00\x02\x11\x00\x03\x11\x00')
            + segment(0xC4, b'\x00' + bytes(dc_bits) + bytes(dc_vals) + b'\x10' + bytes(ac_bits) + bytes(ac_vals))
            + segment(0xDA, b'\x03\x01\x00\x02\x00\x03\x00\x00\x3f\x00') + bytes(data) + b'\xff\xd9')


def ccitt_g4():
    """32x32 Group 4 image: white with a black square at columns/rows 8..23."""
    bits = ''
    white = {8: '10011'}
    black = {16: '0000010111'}
    for row in range(32):
        if row < 8 or row > 24:
            bits += '1'  # V0 to the end of an all-white line on an all-white reference
        elif row == 8:
            bits += '001' + white[8] + black[16] + '1'  # horizontal mode, then V0 to the end
        elif row <= 23:
            bits += '111'  # identical to the reference line: three V0
        else:  # row 24: white again; pass over the reference square, then V0
            bits += '0001' + '1'
    bits += '000000000001' * 2  # EOFB
    bits += '0' * (-len(bits) % 8)
    return bytes(int(bits[i:i + 8], 2) for i in range(0, len(bits), 8))

# ---------------------------------------------------------------- document assembly


def _stream(data, attrs=b'', compress=True):
    if compress:
        data = zlib.compress(data, 9)
        attrs = b'/Filter /FlateDecode ' + attrs
    return b'<< /Length ' + str(len(data)).encode() + b' ' + attrs + b' >>\nstream\n' + data + b'\nendstream'


def _raw_stream(data, attrs):
    return b'<< /Length ' + str(len(data)).encode() + b' ' + attrs + b' >>\nstream\n' + data + b'\nendstream'


TO_UNICODE = ('/CIDInit /ProcSet findresource begin 12 dict begin begincmap\n'
              '/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def\n'
              '/CMapName /DesMou-Synthetic-UCS def /CMapType 2 def\n'
              '1 begincodespacerange <0000> <FFFF> endcodespacerange\n'
              '3 beginbfchar <0001> <0391> <0002> <03A9> <0003> <0394> endbfchar\n'
              'endcmap CMapName currentdict /CMap defineresource pop end end\n').encode()

PAGE1 = b'''0 g BT /TT 40 Tf 20 160 Td (ABC) Tj ET
0.8 0 0 rg BT /CF 40 Tf 20 100 Td (ABC) Tj ET
0 0 0.8 rg BT /T0 40 Tf 20 40 Td <000100020003> Tj ET
0 g BT /He 22 Tf 160 165 Td (DesMou 2027) Tj ET
BT /Ti 26 Tf 160 105 Td (Exam) Tj ET
BT /Co 20 Tf 160 45 Td (A3/A4) Tj ET'''

PAGE2 = b'''q 80 0 0 80 20 120 cm /Jp Do Q
0 0 1 rg 120 120 80 80 re f
q 80 0 0 80 120 120 cm /Sm Do Q
q 80 0 0 80 210 120 cm /G4 Do Q
q 80 0 0 80 20 20 cm /Ix Do Q
q 80 0 0 80 120 20 cm /G16 Do Q
0 0 0 1 k 210 20 35 80 re f
1 0 0 0 k 250 20 35 80 re f'''

PAGE3 = b'''q 20 120 120 80 re W n /Sh sh Q
q /A50 gs 0 1 0 rg 160 120 60 80 re f Q
q /A50 gs 1 0 0 rg 190 120 60 80 re f Q
0 g 20 20 80 80 re 40 40 40 40 re f*
q 110 20 80 80 re W n 0 0.6 0 rg
150 95 m 169.33 95 185 79.33 185 60 c 185 40.67 169.33 25 150 25 c
130.67 25 115 40.67 115 60 c 115 79.33 130.67 95 150 95 c f Q
0 g 3 w [6 4] 0 d 200 30 m 290 30 l S'''

PAGE4 = b'0 g 0 0 40 20 re f 1 0 0 rg 160 80 40 20 re f'
PAGE5 = b'''q 1 0 0 1 20 20 cm /Fm Do Q
q 2 0 0 2 100 20 cm /Fm Do Q
q 0.7071 0.7071 -0.7071 0.7071 250 40 cm /Fm Do Q'''
FORM = b'1 0.5 0 rg 0 0 40 40 re f 1 g 10 10 20 20 re f'


def fixture():
    tt, cf = truetype(), cff()
    jpg, g4 = jpeg(), ccitt_g4()
    rgb = bytes([255, 0, 0] * 4)
    alpha = bytes([255, 128, 0, 64])
    palette = b'<FF8000 008080 8000FF 404040>'
    descriptor = (b'<< /Type /FontDescriptor /FontName /%s /Flags 4 /FontBBox [0 -200 900 800] /ItalicAngle 0 '
                  b'/Ascent 800 /Descent -200 /CapHeight 700 /StemV 80 /%s %d 0 R >>')
    # Object numbers: 1 catalog, 2 pages, 3-7 pages, 8-12 contents, 13.. resources.
    objects = {}
    objects[1] = b'<< /Type /Catalog /Pages 2 0 R >>'
    objects[2] = b'<< /Type /Pages /Kids [3 0 R 4 0 R 5 0 R 6 0 R 7 0 R] /Count 5 >>'
    box = b'/MediaBox [0 0 300 225]'
    objects[3] = b'<< /Type /Page /Parent 2 0 R ' + box + b' /Contents 8 0 R /Resources << /Font << /TT 13 0 R /CF 15 0 R /T0 17 0 R /He 21 0 R /Ti 22 0 R /Co 23 0 R >> >> >>'
    objects[4] = b'<< /Type /Page /Parent 2 0 R ' + box + b' /Contents 9 0 R /Resources << /XObject << /Jp 24 0 R /Sm 25 0 R /G4 27 0 R /Ix 28 0 R /G16 29 0 R >> >> >>'
    objects[5] = b'<< /Type /Page /Parent 2 0 R ' + box + b' /Contents 10 0 R /Resources << /Shading << /Sh 30 0 R >> /ExtGState << /A50 31 0 R >> >> >>'
    objects[6] = b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 100] /Rotate 90 /Contents 11 0 R >>'
    objects[7] = b'<< /Type /Page /Parent 2 0 R ' + box + b' /Contents 12 0 R /Resources << /XObject << /Fm 32 0 R >> >> >>'
    for number, content in zip(range(8, 13), (PAGE1, PAGE2, PAGE3, PAGE4, PAGE5)):
        objects[number] = _stream(content)
    objects[13] = b'<< /Type /Font /Subtype /TrueType /BaseFont /DesMouSynthetic /FirstChar 65 /LastChar 67 /Widths [900 900 900] /FontDescriptor 14 0 R >>'
    objects[14] = descriptor % (b'DesMouSynthetic', b'FontFile2', 19)
    objects[15] = (b'<< /Type /Font /Subtype /Type1 /BaseFont /DesMouCFF /FirstChar 65 /LastChar 67 /Widths [900 900 900] '
                   b'/Encoding << /Type /Encoding /Differences [65 /sq /ring /tri] >> /FontDescriptor 16 0 R >>')
    objects[16] = descriptor % (b'DesMouCFF', b'FontFile3', 20)
    objects[17] = b'<< /Type /Font /Subtype /Type0 /BaseFont /DesMouSynthetic /Encoding /Identity-H /DescendantFonts [18 0 R] /ToUnicode 33 0 R >>'
    objects[18] = (b'<< /Type /Font /Subtype /CIDFontType2 /BaseFont /DesMouSynthetic /CIDSystemInfo << /Registry (Adobe) '
                   b'/Ordering (Identity) /Supplement 0 >> /FontDescriptor 14 0 R /DW 900 /W [1 [900 900 900]] /CIDToGIDMap /Identity >>')
    objects[19] = _stream(tt, b'/Length1 ' + str(len(tt)).encode())
    objects[20] = _stream(cf, b'/Subtype /Type1C')
    objects[21] = b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>'
    objects[22] = b'<< /Type /Font /Subtype /Type1 /BaseFont /Times-Roman /Encoding /WinAnsiEncoding >>'
    objects[23] = b'<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>'
    image = b'/Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace %s /BitsPerComponent %d '
    objects[24] = _raw_stream(jpg, image % (16, 16, b'/DeviceRGB', 8) + b'/Filter /DCTDecode')
    objects[25] = _stream(rgb, image % (2, 2, b'/DeviceRGB', 8) + b'/SMask 26 0 R')
    objects[26] = _stream(alpha, image % (2, 2, b'/DeviceGray', 8))
    objects[27] = _raw_stream(g4, image % (32, 32, b'/DeviceGray', 1) + b'/Filter /CCITTFaxDecode /DecodeParms << /K -1 /Columns 32 /Rows 32 >>')
    objects[28] = _stream(bytes([0, 1, 2, 3]), image % (2, 2, b'[/Indexed /DeviceRGB 3 ' + palette + b']', 8))
    objects[29] = _stream(struct.pack('>HH', 0, 0xFFFF), image % (2, 1, b'/DeviceGray', 16))
    objects[30] = (b'<< /ShadingType 2 /ColorSpace /DeviceRGB /Coords [20 0 140 0] /Extend [true true] '
                   b'/Function << /FunctionType 2 /Domain [0 1] /C0 [1 0 0] /C1 [0 0 1] /N 1 >> >>')
    objects[31] = b'<< /Type /ExtGState /ca 0.5 >>'
    objects[32] = _stream(FORM, b'/Type /XObject /Subtype /Form /BBox [0 0 40 40]')
    objects[33] = _stream(TO_UNICODE)
    # Non-stream objects go into one object stream; streams stay top level.
    packed = [n for n, body in objects.items() if b'stream\n' not in body]
    header, bodies = [], b''
    for n in packed:
        header.append(b'%d %d' % (n, len(bodies)))
        bodies += objects[n] + b'\n'
    head = b' '.join(header) + b'\n'
    objstm = max(objects) + 1
    objects[objstm] = _stream(head + bodies, b'/Type /ObjStm /N %d /First %d' % (len(packed), len(head)))
    out = bytearray(b'%PDF-1.5\n%\xe2\xe3\xcf\xd3\n')
    offsets = {}
    for n in sorted(objects):
        if n in packed:
            continue
        offsets[n] = len(out)
        out += b'%d 0 obj\n' % n + objects[n] + b'\nendobj\n'
    xref = objstm + 1
    size = xref + 1
    rows = bytearray()
    for n in range(size):
        if n == 0:
            rows += struct.pack('>BIH', 0, 0, 0xFFFF)
        elif n in packed:
            rows += struct.pack('>BIH', 2, objstm, packed.index(n))
        elif n == xref:
            rows += struct.pack('>BIH', 1, len(out), 0)
        else:
            rows += struct.pack('>BIH', 1, offsets[n], 0)
    position = len(out)
    out += b'%d 0 obj\n' % xref + _stream(bytes(rows), b'/Type /XRef /Size %d /W [1 4 2] /Root 1 0 R' % size) + b'\nendobj\n'
    out += b'startxref\n%d\n%%%%EOF\n' % position
    return bytes(out)

# ---------------------------------------------------------------- expectations

# (page, x_pt, y_pt, rgb, tolerance): interior points, away from antialiased edges.
POINTS = [
    # page 1: TrueType simple (black), CFF (red), Type0 Identity-H (blue)
    (1, 38, 174, (0, 0, 0), 8), (1, 61, 175, (0, 0, 0), 8), (1, 74, 175, (255, 255, 255), 8), (1, 110, 167, (0, 0, 0), 8),
    (1, 99, 185, (255, 255, 255), 8), (1, 38, 114, (204, 0, 0), 10), (1, 74, 115, (255, 255, 255), 8), (1, 110, 107, (204, 0, 0), 10),
    (1, 38, 54, (0, 0, 204), 10), (1, 61, 55, (0, 0, 204), 10), (1, 74, 55, (255, 255, 255), 8), (1, 110, 47, (0, 0, 204), 10),
    (1, 5, 5, (255, 255, 255), 2),
    # page 2: JPEG quadrants, soft-masked image, CCITT G4, Indexed, 16-bit gray
    (2, 40, 180, JPEG_QUADRANTS[0][0], 14), (2, 80, 180, JPEG_QUADRANTS[0][1], 14),
    (2, 40, 140, JPEG_QUADRANTS[1][0], 14), (2, 80, 140, JPEG_QUADRANTS[1][1], 14),
    (2, 140, 180, (255, 0, 0), 10), (2, 180, 180, (128, 0, 127), 14), (2, 140, 140, (0, 0, 255), 10), (2, 180, 140, (64, 0, 191), 14),
    (2, 250, 160, (0, 0, 0), 8), (2, 216, 194, (255, 255, 255), 8), (2, 284, 126, (255, 255, 255), 8),
    (2, 40, 80, (255, 128, 0), 8), (2, 80, 80, (0, 128, 128), 8), (2, 40, 40, (128, 0, 255), 8), (2, 80, 40, (64, 64, 64), 8),
    (2, 140, 60, (0, 0, 0), 8), (2, 180, 60, (255, 255, 255), 8),
    # page 3: shading ends and middle, alpha and overlap, even-odd hole, clipped circle
    (3, 25, 160, (244, 0, 11), 14), (3, 80, 160, (128, 0, 128), 14), (3, 135, 160, (11, 0, 244), 14),
    (3, 175, 160, (128, 255, 128), 10), (3, 205, 160, (191, 128, 64), 12), (3, 235, 160, (255, 128, 128), 10),
    (3, 30, 60, (0, 0, 0), 8), (3, 60, 60, (255, 255, 255), 8),
    (3, 150, 60, (0, 153, 0), 10), (3, 118, 28, (255, 255, 255), 8),
    # page 5: one form, three placements (white counter, orange body)
    (5, 25, 25, (255, 128, 0), 10), (5, 40, 40, (255, 255, 255), 8), (5, 105, 25, (255, 128, 0), 10),
    (5, 140, 60, (255, 255, 255), 8), (5, 250, 68, (255, 255, 255), 8), (5, 239, 58, (255, 128, 0), 10),
]
# Rotated page 4, given in displayed (rotated) top-left points: black top-left, red bottom-right.
ROTATED = [((10, 20), (0, 0, 0)), ((90, 180), (255, 0, 0)), ((50, 100), (255, 255, 255))]
# Ink regions (page, x0, y0, x1, y1 in points, minimum dark/coloured pixels) for text and
# strokes whose exact pixels depend on the renderer's fonts and antialiasing.
INK = [
    (1, 160, 160, 295, 192, 250, 'Helvetica (not embedded)'),
    (1, 160, 98, 295, 128, 250, 'Times-Roman (not embedded)'),
    (1, 160, 40, 295, 64, 200, 'Courier (not embedded)'),
    (3, 198, 26, 292, 34, 150, 'dashed stroke'),
]
CMYK = [((2, 227, 60), 'black'), ((2, 267, 60), 'cyan')]
PAGES = 5


def size(page, zoom=100):
    import math
    w, h = (100, 200) if page == 4 else PAGE  # page 4: 200x100 MediaBox rotated by 90 degrees
    return math.ceil(w * zoom / 75), math.ceil(h * zoom / 75)


def check(page, pixel, zoom=100):
    """Assert the expectations of one page; pixel(x, y) -> (r, g, b[, a]) in raster pixels."""
    scale = zoom / 75
    height = size(page, zoom)[1]
    failures = []
    if page == 4:
        for (x, y), rgb in ROTATED:
            value = pixel(int(x * scale), int(y * scale))[:3]
            if any(abs(a - b) > 8 for a, b in zip(value, rgb)):
                failures.append(('rotated', (x, y), value, rgb))
    for p, x, y, rgb, tol in POINTS:
        if p != page:
            continue
        value = pixel(int(x * scale), int(height - y * scale))[:3]
        if any(abs(a - b) > tol for a, b in zip(value, rgb)):
            failures.append(((x, y), value, rgb))
    for p, x0, y0, x1, y1, minimum, label in INK:
        if p != page:
            continue
        dark = sum(1 for px in range(int(x0 * scale), int(x1 * scale)) for py in range(int(height - y1 * scale), int(height - y0 * scale))
                   if sum(pixel(px, py)[:3]) < 3 * 160)
        if dark < minimum:
            failures.append((label, 'dark pixels', dark, '<', minimum))
    for (p, x, y), label in CMYK:
        if p != page:
            continue
        r, g, b = pixel(int(x * scale), int(height - y * scale))[:3]
        ok = (r + g + b < 3 * 40) if label == 'black' else (r < 90 and g > 120 and b > 180)
        if not ok:
            failures.append(('cmyk ' + label, (r, g, b)))
    return failures


def png_pixels(png):
    """Decode our own trusted RGBA/8 unfiltered PNG (tools.pdf_fidelity format) to a getter."""
    width, height = struct.unpack('>II', png[16:24])
    assert png[24:29] == b'\x08\x06\x00\x00\x00', 'unexpected PNG format'
    chunks, offset = [], 8
    while offset < len(png):
        length = struct.unpack('>I', png[offset:offset + 4])[0]
        if png[offset + 4:offset + 8] == b'IDAT':
            chunks.append(png[offset + 8:offset + 8 + length])
        offset += 12 + length
    raw = zlib.decompress(b''.join(chunks))
    stride = width * 4 + 1
    assert len(raw) == stride * height and all(raw[y * stride] == 0 for y in range(height))
    return width, height, lambda x, y: tuple(raw[y * stride + 1 + x * 4:y * stride + 5 + x * 4])


if __name__ == '__main__':
    import sys
    sys.stdout.buffer.write(fixture())
