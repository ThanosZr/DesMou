"""Synthetic PDF with an embedded Type3 glyph and RGB image; no external assets."""
import struct
import zlib


def fixture():
    def stream(data, attributes=b''):
        return b'<< /Length '+str(len(data)).encode()+b' '+attributes+b' >>\nstream\n'+data+b'\nendstream'
    objects = [
        b'<< /Type /Catalog /Pages 2 0 R >>',
        b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
        b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 150 150] /Resources << /Font << /F1 5 0 R >> /XObject << /Im1 7 0 R >> >> /Contents 4 0 R >>',
        stream(b'0 0 1 rg 10 10 30 30 re f\n0 0 0 rg BT /F1 30 Tf 15 105 Td (A) Tj ET\nq 40 0 0 40 90 50 cm /Im1 Do Q'),
        b'<< /Type /Font /Subtype /Type3 /FontBBox [0 0 600 800] /FontMatrix [0.001 0 0 0.001 0 0] /CharProcs << /A 6 0 R >> /Encoding << /Type /Encoding /Differences [65 /A] >> /FirstChar 65 /LastChar 65 /Widths [600] /Resources << >> >>',
        stream(b'600 0 0 0 600 800 d1 0 0 600 800 re f'),
        stream(bytes([255,0,0,0,255,0,0,0,255,255,255,0]),
               b'/Type /XObject /Subtype /Image /Width 2 /Height 2 /ColorSpace /DeviceRGB /BitsPerComponent 8'),
    ]
    out = bytearray(b'%PDF-1.4\n'); offsets = []
    for index, obj in enumerate(objects, 1):
        offsets.append(len(out)); out.extend(f'{index} 0 obj\n'.encode()+obj+b'\nendobj\n')
    xref = len(out)
    out.extend(f'xref\n0 {len(objects)+1}\n0000000000 65535 f \n'.encode())
    for offset in offsets: out.extend(f'{offset:010d} 00000 n \n'.encode())
    out.extend(f'trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode())
    return bytes(out)


def check_pixels(pixel):
    # At 100% the 150-point page is 200 by 200 pixels. Sample well inside
    # the vector, glyph and four color patches, not antialiased edges.
    expected = {(30,165):(0,0,255), (30,45):(0,0,0), (133,93):(255,0,0),
                (160,93):(0,255,0), (133,120):(0,0,255), (160,120):(255,255,0),
                (5,5):(255,255,255)}
    for pos, rgb in expected.items():
        value = pixel(*pos)[:3]
        assert all(abs(a-b)<=4 for a,b in zip(value,rgb)), (pos, value, rgb)


def check_wasm_png(png):
    # Our own trusted encoder always emits RGBA/8 and unfiltered rows.
    assert struct.unpack('>IIBBBBB', png[16:29]) == (200,200,8,6,0,0,0)
    chunks = []; offset = 8
    while offset < len(png):
        length = struct.unpack('>I', png[offset:offset+4])[0]
        if png[offset+4:offset+8] == b'IDAT': chunks.append(png[offset+8:offset+8+length])
        offset += 12+length
    raw = zlib.decompress(b''.join(chunks))
    assert len(raw) == 200*801 and all(raw[y*801]==0 for y in range(200))
    check_pixels(lambda x,y: tuple(raw[y*801+1+x*4:y*801+5+x*4]))
