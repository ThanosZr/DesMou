"""Routes of the scene engine's libraries (D440, desmou.scene_engine).

GET  /scene-lib/<path>             an installed, digest-checked library file (public, no session, like /scene-assets/)
GET  /scene-lib/                   {core, physics}: which groups are installed (no session)
GET  /api/scene-engine             the install state: groups, packages, sizes, the host contacted, the job
POST /api/scene-engine/install     {"groups": ["core"] | ["physics"] | ["core", "physics"]}: fetch, check, derive (own thread)
Main session only for the API, strict JSON, bounded bodies.
"""
import json

from desmou.portable import pairs, reject
from desmou.scene_engine import engine_type

LIMIT = 1024


def serve(handler):
    """/scene-lib/<path>: one installed file, re-checked on its first read; 404 for anything else."""
    path = handler.path[len('/scene-lib/'):]
    if path == '':
        return handler.reply(200, handler.server.scene_engine.state(), cache='no-store')
    try:
        data = handler.server.scene_engine.file(path)
    except KeyError:
        return handler.deny(404)
    return handler.reply(200, data, engine_type(path), cache='private, max-age=86400, immutable')


def _body(handler):
    length = handler.one('Content-Length')
    if (handler.headers.get_all('Transfer-Encoding') or not length or not length.isascii() or not length.isdecimal()
            or len(length) > len(str(LIMIT)) or int(length) > LIMIT or handler.one('Content-Type') != 'application/json'):
        raise ValueError('invalid body')
    raw = handler.rfile.read(int(length))
    if len(raw) != int(length):
        raise ValueError('short body')
    data = json.loads(raw, object_pairs_hook=pairs, parse_float=reject, parse_constant=reject)
    if type(data) is not dict or set(data) != {'groups'}:
        raise ValueError('invalid body')
    return data['groups']


def handle(handler, method):
    """Serve one route; True if the path was one of them."""
    s, path = handler.server, handler.path
    if not (method == 'GET' and path == '/api/scene-engine' or method == 'POST' and path == '/api/scene-engine/install'):
        return False
    if getattr(handler, 'window_context', None) is not None:
        handler.deny(403)
        return True
    try:
        if method == 'GET':
            return handler.reply(200, s.scene_engine.status()) or True
        return handler.reply(200, s.scene_engine.start(_body(handler))) or True
    except (ValueError, TypeError, RecursionError):
        handler.deny(400)
    except OSError:
        handler.deny(500)
    return True
