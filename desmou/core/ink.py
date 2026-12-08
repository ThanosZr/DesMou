"""Private drawings on the pages of a PDF (USER D230 (5), D231 (4)): highlighter strokes, pen
strokes, text boxes and (D397, S2 of D264) pictures, over the page in the PDF preview; the file
itself is never changed.

One record per PDF, with the comments' keys (desmou.core.annotations: `pdf:<git blob sha1>`,
`pdf:<sha256>`, `pdfdoc:<document id>`), kept apart from the comments so that drawing never
conflicts with a comment being written. The value keeps the reference to open the PDF again,
its name and the items. Coordinates are integers in 1/10000 of the shown page (private JSON has
no floats): a stroke is its points (x, y, x, y, …), a text box its top-left corner and its text;
`width` is the stroke's width or the text's size, in 1/10000 of the page's width. A picture
(`image`) is a PNG or JPEG kept in the private store under its SHA-256 (`file`, the one extra key,
only on this kind); its `points` are the two corners of its box, top-left then bottom-right, so
moving and resizing are a change of the points; `color` and `width` are fixed placeholders. The
record only names the file: that the file is stored is checked where it is written
(desmou.api.ink), and what the file is, by `image_info`. Pure validation, no I/O."""
import re

from desmou.core.annotations import key_of, media_of, valid_key

MAX_ITEMS = 2000
MAX_POINTS = 4000           # per stroke
MAX_TOTAL_POINTS = 200_000  # per PDF
MAX_TEXT = 2000
MAX_IMAGES = 100            # pictures per PDF
MIN_BOX = 100               # a picture is at least 1% of the page wide and high
MAX_IMAGE_BYTES = 8 * 1024 * 1024
MAX_IMAGE_SIDE = 16384
MAX_IMAGE_PIXELS = 50_000_000
KINDS = ('highlight', 'pen', 'text', 'image')
BASE_KEYS = {'id', 'page', 'kind', 'color', 'width', 'points', 'text', 'created'}
SHA256 = re.compile(r'[0-9a-f]{64}')
COLORS = ('yellow', 'green', 'pink', 'blue', 'red', 'black')
ITEM_ID = re.compile(r'[0-9a-f]{16}')


def require(condition):
    if not condition:
        raise ValueError('invalid drawing')


def _text(value, empty):
    return (type(value) is str and len(value) <= MAX_TEXT and (empty or value.strip() != '')
            and all(c in '\n\t' or (ord(c) >= 32 and ord(c) != 127 and not 0xD800 <= ord(c) <= 0xDFFF) for c in value))


def image_info(data):
    """(mime, width, height) of a PNG or JPEG from its header, else ValueError. Nothing is decoded: the
    browser decodes the picture, so its size is bounded here (side, pixels, bytes) before it is kept."""
    if type(data) is not bytes or not 24 <= len(data) <= MAX_IMAGE_BYTES:
        raise ValueError('invalid picture')
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        if data[12:16] != b'IHDR':
            raise ValueError('invalid picture')
        mime, width, height = 'image/png', int.from_bytes(data[16:20], 'big'), int.from_bytes(data[20:24], 'big')
    elif data.startswith(b'\xff\xd8\xff'):
        at, size = 2, len(data)
        mime = None
        while at + 4 <= size:
            if data[at] != 0xFF:
                break
            marker = data[at + 1]
            if marker == 0xFF:  # fill byte
                at += 1
                continue
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                at += 2
                continue
            length = int.from_bytes(data[at + 2:at + 4], 'big')
            if length < 2:
                break
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                if at + 9 > size:
                    break
                mime, height, width = 'image/jpeg', int.from_bytes(data[at + 5:at + 7], 'big'), int.from_bytes(data[at + 7:at + 9], 'big')
                break
            if marker == 0xDA:  # the scan: no frame header before it
                break
            at += 2 + length
        if mime is None:
            raise ValueError('invalid picture')
    else:
        raise ValueError('invalid picture')
    if not (1 <= width <= MAX_IMAGE_SIDE and 1 <= height <= MAX_IMAGE_SIDE and width * height <= MAX_IMAGE_PIXELS):
        raise ValueError('invalid picture')
    return mime, width, height


def files_of(value):
    """The SHA-256 of every picture a record of drawings names."""
    if type(value) is not dict or type(value.get('items')) is not list:
        return set()
    return {i['file'] for i in value['items'] if type(i) is dict and i.get('kind') == 'image' and type(i.get('file')) is str}


def validate(key, value):
    """Return `value` if it is a complete, valid record for `key`, else raise ValueError."""
    require(valid_key(key) and media_of(key) == 'pdf')
    require(type(value) is dict and set(value) == {'ref', 'name', 'items'})
    try:
        require(key_of(value['ref'], 'pdf') == key)
    except ValueError:
        raise ValueError('invalid drawing') from None
    name = value['name']
    require(type(name) is str and 0 < len(name) <= 255 and '/' not in name and '\\' not in name
            and all(ord(c) >= 32 and ord(c) != 127 for c in name))
    items = value['items']
    require(type(items) is list and len(items) <= MAX_ITEMS)
    seen, total = set(), 0
    pictures = 0
    for item in items:
        require(type(item) is dict and set(item) in (BASE_KEYS, BASE_KEYS | {'file'}))
        require(('file' in item) == (item['kind'] == 'image'))
        require(type(item['id']) is str and ITEM_ID.fullmatch(item['id']) is not None and item['id'] not in seen)
        seen.add(item['id'])
        require(type(item['page']) is int and 1 <= item['page'] <= 100000)
        require(item['kind'] in KINDS and item['color'] in COLORS)
        require(type(item['width']) is int and 5 <= item['width'] <= 1000)
        points = item['points']
        require(type(points) is list and all(type(n) is int and 0 <= n <= 10000 for n in points))
        if item['kind'] == 'text':
            require(len(points) == 2 and _text(item['text'], False))
        elif item['kind'] == 'image':
            pictures += 1
            require(type(item['file']) is str and SHA256.fullmatch(item['file']) is not None and item['text'] == '')
            require(item['color'] == 'black' and item['width'] == 5 and len(points) == 4)
            require(points[2] - points[0] >= MIN_BOX and points[3] - points[1] >= MIN_BOX)
        else:
            require(2 <= len(points) <= 2 * MAX_POINTS and len(points) % 2 == 0 and item['text'] == '')
        total += len(points) // 2
        require(type(item['created']) is int and 0 <= item['created'] <= 2 ** 40)
    require(total <= MAX_TOTAL_POINTS and pictures <= MAX_IMAGES)
    return value
