"""HTTP routes and store of the private comments on PDF pages (T007 slice 5, D127) and images (D133).

Every route needs the session header and DesMou's exact Origin (checked by the server like every
private API). One Library record per PDF (desmou.core.annotations), written with the expected
revision: a stale writer gets 409, never a silent overwrite. Nothing leaves this computer; the
course folders (desmou.api.organize) carry a Markdown copy of a course's comments.
"""
import json
import sqlite3
from pathlib import Path
from threading import RLock

from desmou.core.annotations import media_of, valid_key, validate
from desmou.library import Library, RevisionConflict, default_root
from desmou.portable import UUID, match, pairs, reject

POSTS = ('/api/annotations/read', '/api/annotations/write', '/api/annotations/list')
LIMIT = 2 * 1024 * 1024  # 1000 comments of up to 4000 characters, as JSON


class AnnotationsAPI:
    def __init__(self, root=None):
        self.root = Path(root) if root is not None else default_root()
        self._library = None
        self.lock = RLock()

    @property
    def library(self):
        if self._library is None:
            self._library = Library(self.root)
        return self._library

    def read(self, key):
        if not valid_key(key):
            raise ValueError('invalid key')
        with self.lock:
            row = self.library.get('annotation', key)
            if row is None or row.value is None:
                return {'key': key, 'value': None, 'revision': row.revision if row else None}
            return {'key': key, 'value': row.value, 'revision': row.revision}

    def write(self, request):
        """{key, expected, value}; value None deletes the record (all comments of that PDF)."""
        if type(request) is not dict or set(request) != {'key', 'expected', 'value'}:
            raise ValueError('invalid request')
        key, expected, value = request['key'], request['expected'], request['value']
        if not valid_key(key) or (expected is not None and not match(UUID, expected)):
            raise ValueError('invalid request')
        if value is not None:
            validate(key, value)
        with self.lock:
            row = self.library.get('annotation', key)
            if (row.revision if row else None) != expected:
                raise RevisionConflict('comments revision conflict')
            if value is None and (row is None or row.value is None):
                return {'key': key, 'value': None, 'revision': row.revision if row else None}
            saved = self.library.save('annotation', key, value, expected)
            return {'key': key, 'value': saved.value, 'revision': saved.revision}

    def records(self):
        with self.lock:
            return [(r.entity_id, r.value) for r in self.library.list('annotation')]

    def summaries(self):
        """[{key, media, name, course_id, ref, count, pages, updated}] of every PDF or image with comments."""
        out = []
        for key, v in self.records():
            notes = v['notes']
            out.append({'key': key, 'media': media_of(key), 'name': v['name'], 'course_id': v['course_id'], 'ref': v['ref'], 'count': len(notes),
                        'pages': sorted({n['page'] for n in notes}), 'updated': max((n['updated'] for n in notes), default=0)})
        return {'annotations': sorted(out, key=lambda s: -s['updated'])}


def markdown(value, course_title=None, path=None, media='pdf'):
    """The comments of one PDF (by page) or one image (D133, a single list) as Markdown, for the
    course folders. A point is given in percent of the page or of the unrotated image."""
    lines = ['# Σχόλια · %s' % value['name'], '']
    if course_title:
        lines.append('Μάθημα: %s' % course_title)
    if path:
        lines.append('Αρχείο: %s' % path)
    if course_title or path:
        lines.append('')
    def item(n):
        where = ' (σημείο %d%%, %d%%)' % (round(n['x'] / 100), round(n['y'] / 100)) if n['x'] is not None else ''
        return '- %s%s' % (n['text'].strip().replace('\n', '\n  '), where)
    order = lambda n: (n['y'] if n['y'] is not None else -1, n['created'])
    if media == 'image':
        lines += [item(n) for n in sorted(value['notes'], key=order)]
        return '\n'.join(lines).rstrip() + '\n'
    for page in sorted({n['page'] for n in value['notes']}):
        lines += ['## Σελίδα %d' % page, '']
        lines += [item(n) for n in sorted((n for n in value['notes'] if n['page'] == page), key=order)]
        lines.append('')
    return '\n'.join(lines).rstrip() + '\n'


def _body(handler):
    length = handler.one('Content-Length')
    if (handler.headers.get_all('Transfer-Encoding') or not length or not length.isascii() or not length.isdecimal()
            or len(length) > len(str(LIMIT)) or int(length) > LIMIT or handler.one('Content-Type') != 'application/json'):
        raise ValueError('invalid body')
    raw = handler.rfile.read(int(length))
    if len(raw) != int(length):
        raise ValueError('short body')
    data = json.loads(raw, object_pairs_hook=pairs, parse_float=reject, parse_constant=reject)
    if type(data) is not dict:
        raise ValueError('invalid body')
    return data


def handle(handler, method):
    """Serve one comments route; True if the path was one of them."""
    s, path = handler.server, handler.path
    if method != 'POST' or path not in POSTS:
        return False
    if not s.annotations_slot.acquire(timeout=2):
        handler.deny(429)
        return True
    try:
        data = _body(handler)
        if path == '/api/annotations/read' and set(data) == {'key'}:
            result = s.annotations.read(data['key'])
        elif path == '/api/annotations/write':
            result = s.annotations.write(data)
        elif path == '/api/annotations/list' and not data:
            result = s.annotations.summaries()
        else:
            return handler.deny(400) or True
        return handler.reply(200, result) or True
    except RevisionConflict:
        handler.deny(409)
    except (ValueError, TypeError, RecursionError):
        handler.deny(400)
    except (OSError, sqlite3.Error):
        handler.deny(503)
    finally:
        s.annotations_slot.release()
    return True

