"""HTTP routes and store of the private drawings on PDF pages (USER D231 (4); desmou.core.ink).

The same rules as the comments (desmou.api.annotations): the session header and DesMou's exact
Origin, one Library record per PDF written with the expected revision (a stale writer gets 409,
never a silent overwrite), nothing leaves this computer and the PDF is never changed.
"""
import json
import sqlite3
from pathlib import Path
from threading import RLock

from desmou.core.annotations import media_of, valid_key
from desmou.core.ink import MAX_IMAGE_BYTES, files_of, image_info, validate
from desmou.library import Library, RevisionConflict, default_root
from desmou.portable import UUID, match, pairs, reject

POSTS = ('/api/ink/read', '/api/ink/write', '/api/ink/image')  # D397: the last takes the raw bytes of one picture
LIMIT = 4 * 1024 * 1024  # 200 000 points as JSON integers, with room


class InkAPI:
    def __init__(self, root=None, files=None):
        self.root = Path(root) if root is not None else default_root()
        self._library = None
        self.lock = RLock()
        self.files = files  # D397: the private store (desmou.api.inbox.Inbox) that keeps the pictures by SHA-256

    @property
    def library(self):
        if self._library is None:
            self._library = Library(self.root)
        return self._library

    def read(self, key):
        if not valid_key(key) or media_of(key) != 'pdf':
            raise ValueError('invalid key')
        with self.lock:
            row = self.library.get('ink', key)
            if row is None or row.value is None:
                return {'key': key, 'value': None, 'revision': row.revision if row else None}
            return {'key': key, 'value': row.value, 'revision': row.revision}

    def keep_image(self, data):
        """D397: one PNG or JPEG into the private store; {sha256, mime, width, height}. Nothing is decoded here."""
        mime, width, height = image_info(data)
        if self.files is None:
            raise OSError('no private store')
        return {'sha256': self.files.keep_bytes(data), 'mime': mime, 'width': width, 'height': height}

    def write(self, request):
        """{key, expected, value}; value None deletes every drawing of that PDF. A picture's file must already be
        in the private store; the files a write no longer names are released (kept if anything else uses them)."""
        if type(request) is not dict or set(request) != {'key', 'expected', 'value'}:
            raise ValueError('invalid request')
        key, expected, value = request['key'], request['expected'], request['value']
        if not valid_key(key) or media_of(key) != 'pdf' or (expected is not None and not match(UUID, expected)):
            raise ValueError('invalid request')
        if value is not None:
            validate(key, value)
        with self.lock:
            row = self.library.get('ink', key)
            if (row.revision if row else None) != expected:
                raise RevisionConflict('drawing revision conflict')
            if value is None and (row is None or row.value is None):
                return {'key': key, 'value': None, 'revision': row.revision if row else None}
            before, after = files_of(row.value if row else None), files_of(value)
            if after - before and (self.files is None or not all(self.files.stored(sha) for sha in after - before)):
                raise ValueError('a picture is not in the private store')
            saved = self.library.save('ink', key, value, expected)
            for sha in before - after:
                self.files.release(sha)
            return {'key': key, 'value': saved.value, 'revision': saved.revision}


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


def _picture(handler):
    """The raw bytes of one picture (D397): an exact Content-Length, application/octet-stream, at most MAX_IMAGE_BYTES."""
    length = handler.one('Content-Length')
    if (handler.headers.get_all('Transfer-Encoding') or not length or not length.isascii() or not length.isdecimal()
            or len(length) > len(str(MAX_IMAGE_BYTES)) or not 24 <= int(length) <= MAX_IMAGE_BYTES
            or handler.one('Content-Type') != 'application/octet-stream'):
        raise ValueError('invalid body')
    raw = handler.rfile.read(int(length))
    if len(raw) != int(length):
        raise ValueError('short body')
    return raw


def handle(handler, method):
    """Serve one drawings route; True if the path was one of them."""
    s, path = handler.server, handler.path
    if method != 'POST' or path not in POSTS:
        return False
    if getattr(handler, 'window_context', None) is not None:
        handler.deny(403)
        return True
    if not s.annotations_slot.acquire(timeout=2):
        handler.deny(429)
        return True
    try:
        if path == '/api/ink/image':
            return handler.reply(200, s.ink.keep_image(_picture(handler))) or True
        data = _body(handler)
        if path == '/api/ink/read' and set(data) == {'key'}:
            result = s.ink.read(data['key'])
        elif path == '/api/ink/write':
            result = s.ink.write(data)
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
