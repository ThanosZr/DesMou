"""A small random PDF per course, titled «test dump to be deleted» (D394, USER 08/12/2026 18:07).

The owner wants to see files on every course while he tries DesMou. These are test data and say so in
three places: the file name shown on the course, the title inside the PDF and its one page. They are
made on request (Settings → «Test data») as private attachments of the courses, and one button removes
all of them. Nothing here reaches the network or a public repository.

The PDF is written by hand (one page, the standard Helvetica font, a few random rectangles and lines,
the course's id and a random token): small, valid, and different for every course, so each one has its
own SHA-256 in the private store.
"""
import secrets

NAME = 'test dump to be deleted.pdf'
PROBLEM = 'test dump'  # the marker of the attachment records this module made; with NAME, the only thing that removes one
TITLE = 'test dump to be deleted'


def _ascii(text):
    """The course id as PDF text: printable ASCII only, and no character that ends a string."""
    return ''.join(c if 32 <= ord(c) < 127 and c not in '()\\' else '_' for c in str(text))[:120]


def pdf(course_id, rng=None):
    """The bytes of one page for `course_id`; `rng` (random.Random-like) is for tests, else the system's secrets."""
    pick = (lambda n: rng.randrange(n)) if rng is not None else secrets.randbelow
    token = ''.join('%02x' % pick(256) for _ in range(8))
    shapes = []
    for _ in range(6 + pick(10)):
        x, y, w, h = 40 + pick(380), 80 + pick(560), 20 + pick(150), 10 + pick(90)
        grey = (30 + pick(190)) / 255
        shapes.append('%.2f g %d %d %d %d re f' % (grey, x, y, w, h))
    for _ in range(3 + pick(5)):
        shapes.append('0.4 G %d %d m %d %d l S' % (40 + pick(500), 80 + pick(660), 40 + pick(500), 80 + pick(660)))
    content = ('BT /F1 26 Tf 40 780 Td (%s) Tj ET\n' % TITLE
               + 'BT /F1 12 Tf 40 755 Td (course: %s) Tj ET\n' % _ascii(course_id)
               + 'BT /F1 12 Tf 40 738 Td (random: %s) Tj ET\n' % token
               + '\n'.join(shapes) + '\n').encode('ascii')
    objects = [
        b'<< /Type /Catalog /Pages 2 0 R >>',
        b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
        b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>',
        b'<< /Length %d >>\nstream\n' % len(content) + content + b'endstream',
        b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
        b'<< /Title (%s) /Producer (DesMou test dump) >>' % TITLE.encode('ascii'),
    ]
    out = bytearray(b'%PDF-1.4\n')
    offsets = []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b'%d 0 obj\n' % number + body + b'\nendobj\n'
    xref = len(out)
    out += b'xref\n0 %d\n0000000000 65535 f \n' % (len(objects) + 1)
    for offset in offsets:
        out += b'%010d 00000 n \n' % offset
    out += b'trailer\n<< /Size %d /Root 1 0 R /Info 6 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objects) + 1, xref)
    return bytes(out)
