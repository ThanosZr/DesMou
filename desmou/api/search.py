"""POST /api/search: the local search index (T007 slice 2, USER D105, design D106).

Session header and DesMou's exact Origin like every private API; strict JSON of at most
16 KiB: {"q": text, "scopes"?: ["public", "private"], "kinds"?: [...], "limit"?: 1..50}.
One search at a time (429 otherwise). The reply goes only to this session's window.
"""
import json
import sqlite3

from desmou.library import default_root
from desmou.portable import pairs, reject
from desmou.search.index import SCOPES, LocalIndex
from desmou.sync import SyncService
from desmou.api.workspace import read_catalogue

KEYS = {'q', 'scopes', 'kinds', 'limit'}


def catalogue_head(root):
    """Id of the current public snapshot, without reading the manifest."""
    cache = SyncService(default_root() if root is None else root).cache
    with cache.db() as db:
        row = db.execute('SELECT id FROM current').fetchone()
    return row[0] if row else None


def make_index(server):
    root = server.workspace_root
    # T007 slice 6 (D131): the exam files under the person's names and places (D122).
    return LocalIndex(server.documents, server.inbox, lambda: catalogue_head(root), lambda: read_catalogue(root),
                      organize=server.organize.read)


def handle(handler):
    s = handler.server
    length = handler.one('Content-Length')
    if (handler.headers.get_all('Transfer-Encoding') or not length or not length.isascii() or not length.isdecimal()
            or len(length) > 5 or int(length) > 16384 or handler.one('Content-Type') != 'application/json'):
        return handler.deny(400)
    try:
        raw = handler.rfile.read(int(length))
        if len(raw) != int(length):
            raise ValueError('short body')
        data = json.loads(raw, object_pairs_hook=pairs, parse_float=reject, parse_constant=reject)
        if type(data) is not dict or 'q' not in data or not set(data) <= KEYS:
            raise ValueError('invalid search request')
    except (ValueError, RecursionError):
        return handler.deny(400)
    if not s.search_slot.acquire(timeout=2):
        return handler.deny(429)
    try:
        return handler.reply(200, s.search.search(data['q'], data.get('scopes', list(SCOPES)), data.get('kinds'), data.get('limit', 20)))
    except (ValueError, TypeError):
        return handler.deny(400)
    except (OSError, sqlite3.Error):
        return handler.deny(503)
    finally:
        s.search_slot.release()
