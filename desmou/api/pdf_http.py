"""Authenticated preview route adapter; no public serving of original PDF bytes."""
import json
import sqlite3
from functools import partial
from hashlib import sha256
from urllib.parse import quote
from desmou.api.pdf_external import file_name
from desmou.api.pdf_preview import cached_pdf, describe_failure, extract_text, render, renderer_missing
from desmou.api.pdf_process import RenderCancelled, disconnected
from desmou.api.pdf_requests import valid_id
from desmou.core.docking import document_ref
from desmou.library import default_root
from desmou.sync import PublicCache


def cancel_pdf(handler, payload):
    if set(payload) != {'request_id'} or not valid_id(payload['request_id']):
        return handler.deny(400)
    try:
        active = handler.server.pdf_requests.cancel(scoped_key(handler, payload['request_id']))
    except OverflowError:
        return handler.deny(429)
    # Acknowledges the signal, not completion of process teardown.
    return handler.reply(200, {'active': active})


def scoped_key(handler, key):
    record = getattr(handler, 'window_context', None)
    if record is None or key is None: return key
    return sha256((record['drag']+key).encode()).hexdigest()[:32]


def pdf_bytes(server, ref, *, main_session=False):
    """The checked bytes of a PDF view's ref (KeyError: unknown, ValueError: invalid)."""
    if type(ref) is dict and 'file' in ref:
        # R56: a private file (attached or in the Inbox), looked up by its SHA-256.
        document_ref(ref)
        if main_session:
            temporary = server.workflow.statement_bytes(ref['file'])
            if temporary is not None:
                return temporary
        # D401: a PDF opened from other people's published solutions is in a public, bounded cache. D404: that cache is asked
        # first, because a miss in the private store lists the whole Inbox; both are addressed by SHA-256 and check it on every
        # read, so whichever holds the file gives the same bytes.
        try:
            return server.community.pdf(ref['file'])
        except (KeyError, ValueError):
            return server.inbox.pdf(ref['file'])
    if type(ref) is dict and 'doc' in ref:
        # T007 (D099): the last successful PDF of a private LaTeX document.
        document_ref(ref)
        return server.documents.pdf(ref)
    cache = PublicCache(server.workspace_root if server.workspace_root is not None else default_root())
    # Always revalidate pinned manifest and cached bytes, including on a raster hit.
    return cached_pdf(cache, ref)


def external_pdf(handler, payload):
    """USER D231 (3): a ticket for Chromium's own viewer, only while DesMou's renderer is missing."""
    if set(payload) != {'ref'}:
        return handler.deny(400)
    record = getattr(handler, 'window_context', None)
    if record is not None and (record['view']['kind'] != 'document' or payload['ref'] != record['view']['ref']):
        return handler.deny(403)
    if renderer_missing() is None:
        return handler.deny(409)
    try:
        data = pdf_bytes(handler.server, payload['ref'], main_session=record is None)
    except KeyError:
        return handler.deny(404)
    except (ValueError, TypeError):
        return handler.deny(400)
    except (OSError, sqlite3.Error):
        return handler.deny(503)
    if not isinstance(data, bytes) or not data.startswith(b'%PDF-'):
        return handler.deny(400)
    ticket = handler.server.pdf_external.put(data, file_name(payload['ref']))
    return handler.reply(200, {'url': '/pdf-external/' + ticket})


def serve_external(handler, ticket):
    """The PDF of a ticket, for the window that Chromium's viewer shows (no session header)."""
    item = handler.server.pdf_external.get(ticket)
    if item is None:
        return handler.deny(404)
    data, name = item
    return handler.reply(200, data, 'application/pdf',
                         headers={'Content-Disposition': "inline; filename*=UTF-8''" + quote(name, safe='')})


TEXT_CACHE = 32
TEXT_CACHE_BYTES = 24 * 1024 * 1024


def serve_text(handler, payload):
    """USER D231 (4): {ref, page} → a page's text and a box per character (find, select, copy);
    {ref, first, last} → the texts of up to 25 pages (find). The sandboxed workers of the raster;
    a small cache by the PDF's SHA-256, so stepping through matches does not start a worker each time."""
    if set(payload) not in ({'ref', 'page'}, {'ref', 'first', 'last'}):
        return handler.deny(400)
    record = getattr(handler, 'window_context', None)
    if record is not None and (record['view']['kind'] != 'document' or payload.get('ref') != record['view']['ref']):
        return handler.deny(403)
    numbers = [payload[k] for k in ('page', 'first', 'last') if k in payload]
    if not all(type(n) is int and 1 <= n <= 100000 for n in numbers) or (len(numbers) == 2 and not 0 <= numbers[1] - numbers[0] < 25):
        return handler.deny(400)
    server = handler.server
    if not server.pdf_slot.acquire(blocking=False):
        return handler.deny(429)
    try:
        data = pdf_bytes(server, payload['ref'], main_session=record is None)
        key = (sha256(data).hexdigest(), *numbers)
        with server.pdf_text_lock:
            hit = server.pdf_texts.get(key)
            if hit is not None:
                server.pdf_texts.move_to_end(key)
        if hit is None:
            cancelled = lambda: server.stop.is_set() or disconnected(handler.connection)  # noqa: E731
            value = extract_text(data, numbers[0], numbers[1] if len(numbers) == 2 else None, cancelled,
                                 compiled_cache=server.pdf_compiler)
            hit = json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
            with server.pdf_text_lock:
                server.pdf_texts[key] = hit
                while len(server.pdf_texts) > TEXT_CACHE or sum(map(len, server.pdf_texts.values())) > TEXT_CACHE_BYTES:
                    server.pdf_texts.popitem(last=False)
        return handler.reply(200, hit)
    except RenderCancelled:
        return
    except KeyError:
        return handler.deny(404)
    except (ValueError, TypeError):
        return handler.deny(400)
    except ConnectionError:
        return
    except OSError as error:
        server.note_pdf_failure(describe_failure(error))
        missing = renderer_missing()
        if missing is not None:
            return handler.reply(503, {'error': 'request rejected', 'renderer': missing})
        return handler.deny(503)
    except sqlite3.Error:
        return handler.deny(503)
    finally:
        server.pdf_slot.release()


def serve_pdf(handler, payload):
    if set(payload) not in ({'ref', 'page', 'zoom'}, {'ref', 'page', 'zoom', 'request_id'}):
        return handler.deny(400)
    key = payload.get('request_id')
    if 'request_id' in payload and not valid_id(key):
        return handler.deny(400)
    record = getattr(handler, 'window_context', None)
    if record is not None and (record['view']['kind'] != 'document' or payload.get('ref') != record['view']['ref']):
        return handler.deny(403)
    key = scoped_key(handler, key)
    server = handler.server
    if not server.pdf_slot.acquire(blocking=False):
        return handler.deny(429)
    event = None
    try:
        if key is not None:
            event = server.pdf_requests.start(key)
            if event is None:
                return handler.deny(409)
        def cancelled():
            return (event is not None and event.is_set()) or server.stop.is_set() or (record is not None and not server.native_windows.active(record)) or disconnected(handler.connection)
        data = pdf_bytes(server, payload['ref'], main_session=record is None)
        renderer = partial(render, compiled_cache=server.pdf_compiler)
        result = server.pdf_rasters.get_or_render(data, payload['page'], payload['zoom'], renderer, cancelled)
        if cancelled():
            raise RenderCancelled('PDF request cancelled')
        return handler.reply(200, result['png'], 'image/png',
                             pdf_meta=(result['page'], result['pages']))
    except RenderCancelled:
        if not disconnected(handler.connection):
            return handler.deny(409)
        return
    except OverflowError:
        return handler.deny(429)
    except KeyError:
        return handler.deny(404)
    except (ValueError, TypeError):
        return handler.deny(400)
    except ConnectionError:
        return  # the browser closed the connection (cancelled or moved view): nothing to send
    except OSError as error:
        server.note_pdf_failure(describe_failure(error))
        # USER D173 (D176): say what is missing, so the page can say what to install.
        missing = renderer_missing()
        if missing is not None:
            return handler.reply(503, {'error': 'request rejected', 'renderer': missing})
        return handler.deny(503)
    except sqlite3.Error:
        return handler.deny(503)
    finally:
        if event is not None:
            server.pdf_requests.finish(key, event)
        server.pdf_slot.release()
