"""Private comments on PDF pages (T007 slice 5, USER 28/11/2026 "τα σχόλια που κάνει σε pdf", D127)
and on images (T007 slice 7, D133: scanned old exam statements, .gif/.jpg/.png).

One record per file, keyed by the file's content: ``pdf:<git blob sha1>`` for an exam file of the
public snapshot, ``pdf:<sha256>`` for a private stored file (Inbox / attachment), and
``pdfdoc:<document id>`` for the compiled PDF of a private document (its PDF changes with every
compile, the document stays); ``img:<git blob sha1>`` and ``img:<sha256>`` for an image (an image
has one page: every comment is on page 1, its point is in the image's own, unrotated frame).
The value keeps the reference to open the file again, its name, the course it belongs to (for
the course folders) and the comments: a page, an optional point on the page in hundredths of a
percent (0–10000, integers: private JSON has no floats), the text and two times (seconds since
1970). Pure validation, no I/O.
"""
import re

from desmou.core.docking import document_ref

MAX_NOTES = 1000
MAX_TEXT = 4000
ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,127}')
KEY = re.compile(r'(?:pdf|img):(?:[0-9a-f]{40}|[0-9a-f]{64})|pdfdoc:doc-[0-9a-f]{32}')
MEDIA = ('pdf', 'image')
NOTE_ID = re.compile(r'[0-9a-f]{16}')


def require(condition):
    if not condition:
        raise ValueError('invalid PDF comments')


def key_of(ref, media='pdf'):
    """The record key of a document reference (raises ValueError for an invalid one).

    `media` is what the viewer showed: 'pdf' or 'image' (D133). A compiled document is a PDF.
    """
    document_ref(ref)
    if media not in MEDIA or (media == 'image' and 'doc' in ref):
        raise ValueError('invalid PDF comments')
    prefix = 'img:' if media == 'image' else 'pdf:'
    if 'blob' in ref:
        return prefix + ref['blob']
    if 'file' in ref:
        return prefix + ref['file']
    return 'pdfdoc:' + ref['doc']


def media_of(key):
    """'image' for the comments of an image (D133), else 'pdf'."""
    return 'image' if type(key) is str and key.startswith('img:') else 'pdf'


def valid_key(key):
    return type(key) is str and KEY.fullmatch(key) is not None


def _text(value):
    return (type(value) is str and 0 < len(value) <= MAX_TEXT and value.strip() != ''
            and all(c in '\n\t' or (ord(c) >= 32 and ord(c) != 127 and not 0xD800 <= ord(c) <= 0xDFFF) for c in value))


def validate(key, value):
    """Return `value` if it is a complete, valid record for `key`, else raise ValueError."""
    require(valid_key(key))
    require(type(value) is dict and set(value) == {'ref', 'name', 'course_id', 'notes'})
    image = media_of(key) == 'image'
    try:
        require(key_of(value['ref'], 'image' if image else 'pdf') == key)
    except ValueError:
        raise ValueError('invalid PDF comments') from None
    name = value['name']
    require(type(name) is str and 0 < len(name) <= 255 and '/' not in name and '\\' not in name
            and all(ord(c) >= 32 and ord(c) != 127 for c in name))
    require(value['course_id'] is None or (type(value['course_id']) is str and ID.fullmatch(value['course_id']) is not None))
    notes = value['notes']
    require(type(notes) is list and len(notes) <= MAX_NOTES)
    seen = set()
    for n in notes:
        require(type(n) is dict and set(n) == {'id', 'page', 'x', 'y', 'text', 'created', 'updated'})
        require(type(n['id']) is str and NOTE_ID.fullmatch(n['id']) is not None and n['id'] not in seen)
        seen.add(n['id'])
        require(type(n['page']) is int and 1 <= n['page'] <= (1 if image else 100000))
        require((n['x'] is None and n['y'] is None) or all(type(n[k]) is int and 0 <= n[k] <= 10000 for k in ('x', 'y')))
        require(_text(n['text']))
        require(all(type(n[k]) is int and 0 <= n[k] <= 2 ** 40 for k in ('created', 'updated')) and n['updated'] >= n['created'])
    return value
