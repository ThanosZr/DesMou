"""Authenticated preview route adapter; no public serving of original PDF bytes."""
import sqlite3
from functools import partial
from hashlib import sha256
from desmou.api.pdf_preview import cached_pdf, describe_failure, render, renderer_missing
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
        ref = payload['ref']
        if type(ref) is dict and 'file' in ref:
            # R56: a private file (attached or in the Inbox), looked up by its SHA-256.
            document_ref(ref)
            data = server.inbox.pdf(ref['file'])
        elif type(ref) is dict and 'doc' in ref:
            # T007 (D099): the last successful PDF of a private LaTeX document.
            document_ref(ref)
            data = server.documents.pdf(ref)
        else:
            cache = PublicCache(server.workspace_root if server.workspace_root is not None else default_root())
            # Always revalidate pinned manifest and cached bytes, including on a raster hit.
            data = cached_pdf(cache, ref)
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
