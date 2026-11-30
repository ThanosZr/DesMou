"""Private drawings on the pages of a PDF (USER D230 (5), D231 (4)): highlighter strokes, pen
strokes and text boxes, over the page in the PDF preview; the file itself is never changed.

One record per PDF, with the comments' keys (desmou.core.annotations: `pdf:<git blob sha1>`,
`pdf:<sha256>`, `pdfdoc:<document id>`), kept apart from the comments so that drawing never
conflicts with a comment being written. The value keeps the reference to open the PDF again,
its name and the items. Coordinates are integers in 1/10000 of the shown page (private JSON has
no floats): a stroke is its points (x, y, x, y, …), a text box its top-left corner and its text;
`width` is the stroke's width or the text's size, in 1/10000 of the page's width. Pure
validation, no I/O."""
import re

from desmou.core.annotations import key_of, media_of, valid_key

MAX_ITEMS = 2000
MAX_POINTS = 4000           # per stroke
MAX_TOTAL_POINTS = 200_000  # per PDF
MAX_TEXT = 2000
KINDS = ('highlight', 'pen', 'text')
COLORS = ('yellow', 'green', 'pink', 'blue', 'red', 'black')
ITEM_ID = re.compile(r'[0-9a-f]{16}')


def require(condition):
    if not condition:
        raise ValueError('invalid drawing')


def _text(value, empty):
    return (type(value) is str and len(value) <= MAX_TEXT and (empty or value.strip() != '')
            and all(c in '\n\t' or (ord(c) >= 32 and ord(c) != 127 and not 0xD800 <= ord(c) <= 0xDFFF) for c in value))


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
    for item in items:
        require(type(item) is dict and set(item) == {'id', 'page', 'kind', 'color', 'width', 'points', 'text', 'created'})
        require(type(item['id']) is str and ITEM_ID.fullmatch(item['id']) is not None and item['id'] not in seen)
        seen.add(item['id'])
        require(type(item['page']) is int and 1 <= item['page'] <= 100000)
        require(item['kind'] in KINDS and item['color'] in COLORS)
        require(type(item['width']) is int and 5 <= item['width'] <= 1000)
        points = item['points']
        require(type(points) is list and all(type(n) is int and 0 <= n <= 10000 for n in points))
        if item['kind'] == 'text':
            require(len(points) == 2 and _text(item['text'], False))
        else:
            require(2 <= len(points) <= 2 * MAX_POINTS and len(points) % 2 == 0 and item['text'] == '')
        total += len(points) // 2
        require(type(item['created']) is int and 0 <= item['created'] <= 2 ** 40)
    require(total <= MAX_TOTAL_POINTS)
    return value
