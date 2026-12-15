"""HTTP routes of the private study documents (T007 slice 1, USER D099).

All of them need the session header and DesMou's exact Origin like every private API. Bodies
are strict JSON (no duplicate keys, no floats); a file save may be up to WRITE_LIMIT bytes,
every other request at most 16 KiB. An image for a LaTeX project is sent as raw bytes.
"""
import json
import sqlite3
from urllib.parse import unquote

from desmou.documents import MAX_ASSET, MAX_TEXT
from desmou.documents.latex import Busy as CompileBusy
from desmou.library import RevisionConflict
from desmou.portable import pairs, reject
from desmou.sync import valid_path

WRITE_LIMIT = 4 * 1024 * 1024  # a 1 MiB UTF-8 file as JSON (escapes, surrogate pairs)
GETS = ('/api/documents', '/api/tex')
POSTS = ('/api/documents/create', '/api/documents/files', '/api/documents/read', '/api/documents/write',
         '/api/documents/update', '/api/documents/delete', '/api/documents/compile', '/api/documents/compile-status',
         '/api/documents/compile-cancel', '/api/tex/detect', '/api/assets/install', '/api/open-guide',
         # T007 slice 2 (D107): the statement of a document, Inbox files into documents.
         '/api/documents/statement', '/api/documents/import-inbox', '/api/documents/from-inbox',
         # T007 slice 3 (D115): the cover page of a document.
         '/api/documents/cover',
         # T007 slice 4 (D124): a Markdown solution from pasted text (e.g. the answer of ChatGPT).
         '/api/documents/from-text',
         # T007 slice 8 (D144): a Markdown solution exported to LaTeX; SyncTeX (PDF <-> source).
         '/api/documents/to-latex', '/api/documents/synctex', '/api/documents/figure')
FROM_INBOX = {'name', 'sha256', 'title', 'course_id', 'course_title', 'year', 'period', 'exam_label', 'problem', 'lang'}
# Install guides opened in the system browser by key; the client never sends an address.
GUIDES = {'miktex': 'https://miktex.org/download', 'texlive': 'https://tug.org/texlive/',
          'texlive-windows': 'https://tug.org/texlive/windows.html', 'mactex': 'https://tug.org/mactex/',
          # T007 slice 4 (D124): ChatGPT in the system browser; DesMou sends it nothing.
          'chatgpt': 'https://chatgpt.com/'}


def read_body(handler, path):
    length = handler.one('Content-Length')
    limit = WRITE_LIMIT if path in ('/api/documents/write', '/api/documents/from-text', '/api/documents/to-latex') else 16384
    if (handler.headers.get_all('Transfer-Encoding') or not length or not length.isascii() or not length.isdecimal()
            or len(length) > len(str(limit)) or int(length) > limit or handler.one('Content-Type') != 'application/json'):
        raise ValueError('invalid body')
    raw = handler.rfile.read(int(length))
    if len(raw) != int(length):
        raise ValueError('short body')
    data = json.loads(raw, object_pairs_hook=pairs, parse_float=reject, parse_constant=reject)
    if type(data) is not dict:
        raise ValueError('invalid body')
    return data


def handle(handler, method):
    """Serve one documents route; returns True when the path is one of them."""
    s, path = handler.server, handler.path
    if method == 'GET' and path not in GETS or method == 'POST' and path not in POSTS:
        return False
    # A cold TeX installation check can take seconds. It reads no document
    # state, so do not let it block private reads and writes in another window.
    slot = s.tex_probe_slot if path in ('/api/tex', '/api/tex/detect') else s.documents_slot
    if not slot.acquire(timeout=2):
        handler.deny(429)
        return True
    try:
        if method == 'GET':
            if path == '/api/documents':
                return handler.reply(200, s.documents.list()) or True
            return handler.reply(200, {'tex': s.latex.tex_state(), 'assets': s.doc_assets.status(),
                                       'compile': s.latex.status()}) or True
        data = read_body(handler, path)
        docs = s.documents
        if path == '/api/documents/create':
            result = docs.create(data)
        elif path == '/api/documents/files' and set(data) == {'id'}:
            result = docs.files(data['id'])
        elif path == '/api/documents/read':
            result = docs.read(data)
        elif path == '/api/documents/write':
            result = docs.write(data)
        elif path == '/api/documents/update':
            result = docs.update(data)
        elif path == '/api/documents/delete':
            result = docs.delete(data)
            released = result.pop('released', None)
            if released:
                s.inbox.release(released)
        elif path == '/api/documents/statement' and set(data) == {'id', 'expected', 'source'}:
            result = statement(s, data)
        elif path == '/api/documents/cover':
            result = docs.set_cover(data)
        elif path == '/api/documents/import-inbox' and set(data) == {'id', 'name', 'sha256'}:
            name, raw = s.inbox.read(data['name'], data['sha256'], MAX_ASSET)
            result = docs.import_bytes(data['id'], name, raw)
        elif path == '/api/documents/from-inbox' and set(data) == FROM_INBOX:
            name, raw = s.inbox.read(data['name'], data['sha256'], MAX_TEXT)
            result = docs.create_from_text({k: data[k] for k in FROM_INBOX - {'name', 'sha256'}}, name, raw)
        elif path == '/api/documents/from-text' and set(data) == FROM_INBOX - {'name', 'sha256'} | {'text'} and type(data['text']) is str:
            result = docs.create_from_text({k: data[k] for k in FROM_INBOX - {'name', 'sha256'}}, 'solution.md', data['text'].encode('utf-8'))
        elif path == '/api/documents/to-latex':
            result = docs.latex_from_markdown(data)
        elif path == '/api/documents/synctex':
            result = docs.synctex(data)
        elif path == '/api/documents/figure':
            mime, raw = docs.figure(data)  # D395: a PNG or JPEG of the document, for the Markdown preview
            return handler.reply(200, raw, mime=mime) or True
        elif path == '/api/documents/compile' and set(data) == {'id', 'engine', 'clean'} and type(data['clean']) is bool:
            folder, main = docs.compile_target(data['id'])
            result = s.latex.start(data['id'], folder, main, data['engine'], data['clean'])
        elif path == '/api/documents/compile-status' and set(data) == {'id'}:
            docs.compile_target(data['id'])
            result = s.latex.status(data['id'])
        elif path == '/api/documents/compile-cancel' and set(data) == {'job'} and type(data['job']) is str:
            result = s.latex.cancel(data['job'])
        elif path == '/api/tex/detect' and not data:
            result = {'tex': s.latex.tex_state(force=True)}
        elif path == '/api/assets/install' and not data:
            result = s.doc_assets.start()
        elif path == '/api/open-guide' and set(data) == {'key'} and data['key'] in GUIDES:
            s.open_link(GUIDES[data['key']])
            result = {'opened': True}
        else:
            return handler.deny(400) or True
        return handler.reply(200, result) or True
    except RevisionConflict:
        handler.deny(409)
    except CompileBusy:
        handler.deny(429)
    except KeyError:
        handler.deny(404)
    except OverflowError:
        handler.deny(413)
    except (ValueError, TypeError, RecursionError):
        handler.deny(400)
    except (OSError, sqlite3.Error):
        handler.deny(503)
    finally:
        slot.release()
    return True


def _pair(value, keys):
    if type(value) is not dict or set(value) != set(keys) or any(type(value[k]) is not str for k in keys):
        raise ValueError('invalid source')
    return value


def statement(s, data):
    """Set the statement of a document from one source: None (clear), {'inbox': {name,
    sha256}} (a PDF of the Inbox, copied into the private store), {'file': {sha256, name}} (a
    private stored file, e.g. an attachment) or {'public': {path, blob}} (a file of the public
    snapshot). The previous private file is released when nothing else refers to it."""
    src = data['source']
    if src is None:
        value = None
    elif type(src) is dict and set(src) == {'inbox'}:
        f = _pair(src['inbox'], ('name', 'sha256'))
        value = s.inbox.keep_statement(f['name'], f['sha256'])
    elif type(src) is dict and set(src) == {'file'}:
        f = _pair(src['file'], ('sha256', 'name'))
        if not s.inbox.stored(f['sha256']):
            raise KeyError('no such private file')
        value = {'sha256': f['sha256'], 'name': f['name']}
    elif type(src) is dict and set(src) == {'public'}:
        f = _pair(src['public'], ('path', 'blob'))
        valid_path(f['path'])
        value = {'path': f['path'], 'blob': f['blob']}
    else:
        raise ValueError('invalid source')
    try:
        summary, previous = s.documents.set_statement({'id': data['id'], 'expected': data['expected'], 'statement': value})
    except BaseException:
        if value and value.get('sha256'):
            s.inbox.release(value['sha256'])  # a copy made for this request only
        raise
    if previous:
        s.inbox.release(previous)
    return summary


def import_asset(handler):
    """Raw bytes of one image/PDF for a LaTeX project's figures/ folder; the file name in
    X-DesMou-Name (percent-encoded UTF-8) and the document id in X-DesMou-Document."""
    s = handler.server
    length, name, doc = handler.one('Content-Length'), handler.one('X-DesMou-Name'), handler.one('X-DesMou-Document')
    if (handler.headers.get_all('Transfer-Encoding') or not length or not length.isascii() or not length.isdecimal()
            or len(length) > len(str(MAX_ASSET)) or not 1 <= int(length) <= MAX_ASSET
            or handler.one('Content-Type') != 'application/octet-stream' or not name or len(name) > 1024 or not name.isascii()
            or not doc or len(doc) > 64):
        return handler.deny(400)
    try:
        name = unquote(name, errors='strict')
    except UnicodeDecodeError:
        return handler.deny(400)
    if not s.documents_slot.acquire(timeout=2):
        return handler.deny(429)
    try:
        return handler.reply(200, s.documents.import_asset(doc, name, handler.rfile, int(length)))
    except KeyError:
        return handler.deny(404)
    except (ValueError, TypeError):
        return handler.deny(400)
    except (OSError, sqlite3.Error):
        return handler.deny(503)
    finally:
        s.documents_slot.release()


KATEX_TYPES = {'.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.woff2': 'font/woff2'}


def katex_asset(handler):
    """/vendor/katex/<file>: the installed, digest-checked KaTeX files (public, no session)."""
    name = handler.path[len('/vendor/katex/'):]
    try:
        data = handler.server.doc_assets.katex_file(name)
    except KeyError:
        return handler.deny(404)
    mime = KATEX_TYPES['.' + name.rsplit('.', 1)[-1]]
    return handler.reply(200, data, mime, cache='private, max-age=86400, immutable')
