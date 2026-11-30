"""Routes of the Navigator's optional models (USER D222, desmou.navigator_model).

GET  /api/navigator-model            the models, the person's choice, the runtime, the install job
POST /api/navigator-model/select     {model}: 'rules' or an installed model
POST /api/navigator-model/install    {model}: download and check it (its own thread), on a click
POST /api/navigator-model/cancel     {}: stop that download
POST /api/navigator-model/targets    {hash, targets: [{id, text}]}: the registry's texts, embedded once
POST /api/navigator-model/rank       {hash, q, k}: the nearest targets of a request
Main session only, strict JSON (no floats, no duplicate keys), bounded bodies.
"""
import json

from desmou.portable import pairs, reject

POSTS = ('/api/navigator-model/select', '/api/navigator-model/install', '/api/navigator-model/cancel',
         '/api/navigator-model/targets', '/api/navigator-model/rank')
LIMIT = 512 * 1024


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
    """Serve one route; True if the path was one of them."""
    s, path = handler.server, handler.path
    if not (method == 'GET' and path == '/api/navigator-model' or method == 'POST' and path in POSTS):
        return False
    if getattr(handler, 'window_context', None) is not None:
        handler.deny(403)
        return True
    models = s.navigator_models
    try:
        if method == 'GET':
            return handler.reply(200, models.state()) or True
        data = _body(handler)
        if path == '/api/navigator-model/select' and set(data) == {'model'} and type(data['model']) is str:
            result = models.select(data['model'])
        elif path == '/api/navigator-model/install' and set(data) == {'model'} and type(data['model']) is str:
            result = models.start_install(data['model'])
        elif path == '/api/navigator-model/cancel' and not data:
            result = models.cancel_install()
        elif path == '/api/navigator-model/targets' and set(data) == {'hash', 'targets'}:
            result = models.put_targets(data['hash'], data['targets'])
        elif path == '/api/navigator-model/rank' and set(data) == {'hash', 'q', 'k'}:
            result = models.rank(data['hash'], data['q'], data['k'])
        else:
            raise ValueError('invalid request')
        return handler.reply(200, result) or True
    except PermissionError:
        handler.deny(409)
    except RuntimeError:
        handler.deny(429)
    except KeyError:
        handler.deny(404)
    except LookupError:
        handler.deny(409)
    except (ValueError, TypeError, RecursionError):
        handler.deny(400)
    except (OSError, ImportError):
        handler.deny(503)
    return True
