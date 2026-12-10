"""Routes of the Ocean Drive scene's CC0 assets (D429, D432, desmou.scene_assets).

GET  /scene-assets/<name>          an installed, digest-checked asset (public CC0 data, no session, like /vendor/katex/)
GET  /scene-assets/                {installed}: whether they are there (no session)
GET  /api/scene-assets             the install state: installed, files, bytes, the hosts contacted, the job
POST /api/scene-assets/install     {}: fetch and check them (their own thread), on the person's press
Main session only for the API, strict JSON, bounded bodies.
"""
import json

from desmou.portable import pairs, reject
from desmou.scene_assets import scene_type

LIMIT = 1024


def serve(handler):
    """/scene-assets/<name>: one installed asset, re-checked on its first read; 404 for anything else. /scene-assets/ itself
    answers {installed} (the engine asks it first, so a page without the assets asks nothing else)."""
    name = handler.path[len('/scene-assets/'):]
    if name == '':
        return handler.reply(200, {'installed': handler.server.scene_assets.installed()}, cache='no-store')
    try:
        data = handler.server.scene_assets.file(name)
    except KeyError:
        return handler.deny(404)
    return handler.reply(200, data, scene_type(name), cache='private, max-age=86400, immutable')


def _empty_body(handler):
    length = handler.one('Content-Length')
    if (handler.headers.get_all('Transfer-Encoding') or not length or not length.isascii() or not length.isdecimal()
            or len(length) > len(str(LIMIT)) or int(length) > LIMIT or handler.one('Content-Type') != 'application/json'):
        raise ValueError('invalid body')
    raw = handler.rfile.read(int(length))
    if len(raw) != int(length):
        raise ValueError('short body')
    data = json.loads(raw, object_pairs_hook=pairs, parse_float=reject, parse_constant=reject)
    if data != {}:
        raise ValueError('invalid body')


def handle(handler, method):
    """Serve one route; True if the path was one of them."""
    s, path = handler.server, handler.path
    if not (method == 'GET' and path == '/api/scene-assets' or method == 'POST' and path == '/api/scene-assets/install'):
        return False
    if getattr(handler, 'window_context', None) is not None:
        handler.deny(403)
        return True
    try:
        if method == 'GET':
            return handler.reply(200, s.scene_assets.status()) or True
        _empty_body(handler)
        return handler.reply(200, s.scene_assets.start()) or True
    except (ValueError, TypeError, RecursionError):
        handler.deny(400)
    except OSError:
        handler.deny(500)
    return True
