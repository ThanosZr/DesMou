"""Viewers for every file type (T007 slice 2, USER D109).

POST /api/file-info {ref}: what a file is and what can be shown of it: an image (its bytes
come from /api/file-bytes), text (decoded: UTF-8, UTF-16 with a BOM, else Windows-1253 Greek,
at most MAX_TEXT bytes shown), a ZIP-based archive or Office/OpenDocument file (the list of
its entries, read from the central directory only: nothing is decompressed or extracted), a
PDF (the existing sandboxed renderer) or anything else (size, type and SHA-256 only).
POST /api/file-bytes {ref}: the bytes of an image, with its image MIME type and nosniff.

A ref is a document view reference (desmou.core.docking.document_ref): a private file of the
Inbox or the private store by SHA-256 {file, name}, or a file of the pinned public snapshot
{snapshot, path, blob}, verified against the manifest and the cached blob like the PDF
viewer's. Nothing here runs or opens a file with another program.
"""
import codecs
import hashlib
import io
import json
import sqlite3
import struct
import zipfile

from desmou.api.inbox import MAX_FILE, sniff
from desmou.core.docking import document_ref
from desmou.library import default_root
from desmou.portable import pairs, reject
from desmou.sync import PublicCache

MAX_TEXT = 1024 * 1024          # bytes of text shown
MAX_IMAGE = 32 * 1024 * 1024    # bytes of an image sent to the window
MAX_ENTRIES = 2000              # archive entries listed
MAX_CENTRAL = 20000             # archives with more entries are not listed
IMAGE_TYPES = ((b'\x89PNG\r\n\x1a\n', 'image/png'), (b'\xff\xd8\xff', 'image/jpeg'), (b'GIF87a', 'image/gif'), (b'GIF89a', 'image/gif'))
PATHS = ('/api/file-info', '/api/file-bytes')


def image_mime(head):
    for magic, mime in IMAGE_TYPES:
        if head.startswith(magic):
            return mime
    if head[:4] == b'RIFF' and head[8:12] == b'WEBP':
        return 'image/webp'
    return None


def decode_text(data):
    """(text, encoding, truncated) of the first MAX_TEXT bytes."""
    truncated = len(data) > MAX_TEXT
    data = data[:MAX_TEXT]
    if data.startswith(codecs.BOM_UTF8):
        return data[3:].decode('utf-8', 'replace'), 'UTF-8', truncated
    if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return data.decode('utf-16', 'replace'), 'UTF-16', truncated
    try:
        return data.decode('utf-8'), 'UTF-8', truncated
    except UnicodeDecodeError as error:
        if truncated and error.start >= len(data) - 3:  # a character cut at the limit
            return data[:error.start].decode('utf-8', 'replace'), 'UTF-8', truncated
    # Old Greek text files: Windows-1253 (a superset of ISO 8859-7 for letters).
    return data.decode('cp1253', 'replace'), 'Windows-1253', truncated


TEXT_EXT = frozenset('txt md markdown tex bib cls sty csv tsv log json xml m py c h cpp java js css html ini cfg yaml yml'.split())


def legacy_text(head, ext):
    """Text that is not UTF-8 (old Greek files in Windows-1253): no NUL byte and, unless the
    extension says text, almost only printable characters once decoded."""
    if not head or b'\x00' in head:
        return False
    if ext in TEXT_EXT:
        return True
    decoded = head.decode('cp1253', 'replace')
    printable = sum(1 for c in decoded if c.isprintable() or c in '\n\r\t')
    return printable >= 0.97 * len(decoded)


def zip_entries(data):
    """Entries of a ZIP central directory without decompressing anything, or None."""
    tail = data[-65557:]
    at = tail.rfind(b'PK\x05\x06')
    if at < 0 or len(tail) - at < 22:
        return None
    total, size_cd = struct.unpack('<HL', tail[at + 10:at + 16])
    eocd = len(data) - len(tail) + at
    if total == 0xFFFF or total > MAX_CENTRAL or data[max(0, eocd - 20):eocd].startswith(b'PK\x06\x07'):  # ZIP64
        return {'entries': [], 'total': total, 'listed': False}
    # D154: zipfile reads every record within the central directory's stated size, whatever
    # the end record's count says (1 record claimed, 1.3 M present: 32 s and 485 MiB), so the
    # records are counted first, at most MAX_CENTRAL + 1, where zipfile will look for them.
    pos, count = eocd - size_cd, 0
    if pos < 0:
        return None
    while pos < eocd:
        if pos + 46 > eocd or data[pos:pos + 4] != b'PK\x01\x02':
            return None
        n, m, k = struct.unpack_from('<3H', data, pos + 28)
        pos += 46 + n + m + k
        count += 1
        if count > MAX_CENTRAL:
            return {'entries': [], 'total': count, 'listed': False}
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            infos = archive.infolist()
    except (zipfile.BadZipFile, ValueError, NotImplementedError, OSError, EOFError):
        return None
    entries = [{'name': i.filename[:300], 'size': i.file_size, 'compressed': i.compress_size, 'folder': i.is_dir()} for i in infos[:MAX_ENTRIES]]
    return {'entries': entries, 'total': len(infos), 'listed': True}


def describe(name, data):
    head = data[:4096]
    media, warning = sniff(head, name)
    out = {'name': name, 'size': len(data), 'sha256': hashlib.sha256(data).hexdigest(), 'media': media, 'warning': warning, 'kind': 'other'}
    ext = name.rsplit('.', 1)[-1].lower() if '.' in name else ''
    if media == 'pdf':
        out['kind'] = 'pdf'
    elif media == 'image' and image_mime(head):
        out.update(kind='image', mime=image_mime(head))
    elif media == 'text' or (media == 'other' and legacy_text(head, ext)):
        text, encoding, truncated = decode_text(data)
        out.update(kind='text', text=text, encoding=encoding, truncated=truncated, format='markdown' if ext in ('md', 'markdown') else 'latex' if ext in ('tex', 'bib', 'cls', 'sty') else 'text')
    elif head.startswith((b'PK\x03\x04', b'PK\x05\x06')):
        listing = zip_entries(data)
        if listing is not None:
            out.update(kind='archive', office=ext if media == 'document' else None, **listing)
    return out


def private_bytes(server, sha, limit):
    return server.inbox.private_bytes(sha, limit)


def public_bytes(server, ref, limit):
    cache = PublicCache(server.workspace_root if server.workspace_root is not None else default_root())
    manifest = cache.snapshot(ref['snapshot'])
    entries = [e for e in manifest['mplas']['entries'] if e['path'] == ref['path']]
    if len(entries) != 1:
        raise KeyError('unknown file locator')
    entry = entries[0]
    if (entry['type'] != 'blob' or entry['mode'] not in ('100644', '100755') or entry['sha'] != ref['blob']
            or type(entry['size']) is not int or not 1 <= entry['size'] <= limit):
        raise ValueError('invalid file reference')
    data = cache.get(ref['blob'])
    if data is None:
        raise KeyError('file not cached')
    if len(data) != entry['size']:
        raise ValueError('invalid cached file')
    return data


def resolve(server, ref, limit):
    """(name, bytes) of a document view reference."""
    document_ref(ref)
    if 'doc' in ref:
        return ref['name'], server.documents.pdf(ref)
    if 'file' in ref:
        return ref['name'], private_bytes(server, ref['file'], limit)
    return ref['path'].rsplit('/', 1)[-1], public_bytes(server, ref, limit)


def handle(handler):
    s = handler.server
    length = handler.one('Content-Length')
    if (handler.headers.get_all('Transfer-Encoding') or not length or not length.isascii() or not length.isdecimal()
            or len(length) > 5 or int(length) > 16384 or handler.one('Content-Type') != 'application/json'):
        return handler.deny(400)
    try:
        raw = handler.rfile.read(int(length))
        data = json.loads(raw, object_pairs_hook=pairs, parse_float=reject, parse_constant=reject)
        if type(data) is not dict or set(data) != {'ref'}:
            raise ValueError('invalid file request')
    except (ValueError, RecursionError):
        return handler.deny(400)
    record = getattr(handler, 'window_context', None)
    if record is not None and (record['view']['kind'] != 'document' or data['ref'] != record['view']['ref']):
        return handler.deny(403)
    if not s.file_slot.acquire(timeout=2):
        return handler.deny(429)
    try:
        if handler.path == '/api/file-info':
            name, raw = resolve(s, data['ref'], MAX_FILE)
            return handler.reply(200, describe(name, raw))
        name, raw = resolve(s, data['ref'], MAX_IMAGE)
        mime = image_mime(raw[:16])
        if mime is None:
            return handler.deny(415)
        return handler.reply(200, raw, mime)
    except KeyError:
        return handler.deny(404)
    except OverflowError:
        return handler.deny(413)
    except (ValueError, TypeError):
        return handler.deny(400)
    except (OSError, sqlite3.Error):
        return handler.deny(503)
    finally:
        s.file_slot.release()
