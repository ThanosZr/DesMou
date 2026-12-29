"""Routes of image → LaTeX (USER D240; desmou.ocr_model): session only, 403 in child windows,
strict JSON, one recognition at a time (429 when busy).

GET  /api/ocr-model             the model, its runtime, whether installed, the install job
POST /api/ocr-model/install     {}: the runtime's pinned wheels and the model's pinned files
POST /api/ocr-model/cancel      {}
POST /api/ocr-line              {width, rgb, install} → {text} or {missing: true}
POST /api/ocr-model/recognize   {pixels: base64 RGB bytes, width, height} → {latex, tokens, ms, review}
"""
import base64
import binascii
import json

from desmou.portable import pairs, reject

LIMIT = 1024 * 1024  # 384 × 384 × 3 bytes as base64, with room
POSTS = ('/api/ocr-line', '/api/ocr-model/install', '/api/ocr-model/cancel', '/api/ocr-model/recognize')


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
    s, path = handler.server, handler.path
    if not ((method == 'GET' and path == '/api/ocr-model') or (method == 'POST' and path in POSTS)):
        return False
    if getattr(handler, 'window_context', None) is not None:
        handler.deny(403)
        return True
    models = s.ocr_models
    try:
        if method == 'GET':
            return handler.reply(200, models.state()) or True
        data = _body(handler)
        if path == '/api/ocr-line':
            from desmou import ocr_line
            if s.solutions:
                return handler.deny(403) or True
            if not models.busy.acquire(blocking=False):
                raise BlockingIOError('busy')
            try:
                existing = ocr_line.pcl_file() if s.workspace_root is None else getattr(s, 'pcl_ocr', None)
                result = ocr_line.read_line(data, models.root, existing)
            except (ValueError, TypeError, binascii.Error):
                raise ValueError('invalid line')
            except Exception:
                return handler.deny(503) or True
            finally:
                models.busy.release()
            return handler.reply(200, result) or True
        if path == '/api/ocr-model/install' and not data:
            return handler.reply(202, models.start_install()) or True
        if path == '/api/ocr-model/cancel' and not data:
            return handler.reply(200, {'job': models.cancel_install()}) or True
        if path == '/api/ocr-model/recognize' and set(data) == {'pixels', 'width', 'height'}:
            w, h = data['width'], data['height']
            if not (type(w) is int and type(h) is int and 32 <= w <= 1024 and 32 <= h <= 1024 and isinstance(data['pixels'], str)):
                raise ValueError('invalid image')
            pixels = base64.b64decode(data['pixels'], validate=True)
            if len(pixels) != w * h * 3:
                raise ValueError('invalid image')
            return handler.reply(200, models.recognize(pixels, w, h)) or True
        return handler.deny(400) or True
    except PermissionError:
        handler.deny(409)
    except RuntimeError:
        handler.deny(409)
    except BlockingIOError:
        handler.deny(429)
    except LookupError:
        handler.reply(503, {'error': 'request rejected', 'state': models.state()})
    except (ValueError, TypeError, binascii.Error, RecursionError):
        handler.deny(400)
    except OSError:
        handler.deny(503)
    return True
