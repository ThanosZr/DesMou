"""Routes of DesMou's infrastructure (track G, G0/G3; USER D322, desmou.core.infra).

GET  /api/infra           the infrastructure's state: not-configured, invalid-address, unreachable, invalid or found
POST /api/infra/check     {}: the same, checked again now (Settings → «Υποδομή» → «Έλεγχος»)
POST /api/infra/grades    {course: "ntua-ece:course:<n>"}: a course's grade statistics (or the state that stops them)
Main session only, strict JSON bodies; the backend alone talks to the infrastructure.
"""
import json

from desmou.portable import pairs, reject

LIMIT = 4096


def _body(handler):
    length = handler.one('Content-Length')
    if (handler.headers.get_all('Transfer-Encoding') or not length or not length.isascii() or not length.isdecimal()
            or len(length) > 5 or int(length) > LIMIT or handler.one('Content-Type') != 'application/json'):
        raise ValueError('invalid body')
    raw = handler.rfile.read(int(length))
    if len(raw) != int(length):
        raise ValueError('short body')
    data = json.loads(raw, object_pairs_hook=pairs, parse_float=reject, parse_constant=reject)
    if type(data) is not dict:
        raise ValueError('invalid body')
    return data


def handle(handler, method):
    """Serve one route; True if the path was one of them."""
    path = handler.path
    if not (method == 'GET' and path == '/api/infra' or method == 'POST' and path in ('/api/infra/check', '/api/infra/grades')):
        return False
    if getattr(handler, 'window_context', None) is not None:
        handler.deny(403)
        return True
    infra = handler.server.infra
    try:
        if method == 'GET':
            return handler.reply(200, infra.status()) or True
        data = _body(handler)
        if path == '/api/infra/check' and not data:
            return handler.reply(200, infra.status(fresh=True)) or True
        if path == '/api/infra/grades' and set(data) == {'course'} and type(data['course']) is str:
            return handler.reply(200, infra.grades(data['course'])) or True
        raise ValueError('invalid request')
    except ValueError:
        handler.deny(400)
        return True
