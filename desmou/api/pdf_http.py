"""Authenticated preview route adapter; no public serving of original PDF bytes."""
import sqlite3
from desmou.api.pdf_preview import cached_pdf, render
from desmou.api.pdf_process import RenderCancelled, disconnected
from desmou.api.pdf_requests import valid_id
from desmou.library import default_root
from desmou.sync import PublicCache


def cancel_pdf(handler, payload):
    if set(payload) != {'request_id'} or not valid_id(payload['request_id']):
        return handler.deny(400)
    try:
        active = handler.server.pdf_requests.cancel(payload['request_id'])
    except OverflowError:
        return handler.deny(429)
    # Acknowledges the signal, not completion of process teardown.
    return handler.reply(200, {'active': active})


def serve_pdf(handler, payload):
    if set(payload) not in ({'ref', 'page', 'zoom'}, {'ref', 'page', 'zoom', 'request_id'}):
        return handler.deny(400)
    key = payload.get('request_id')
    if 'request_id' in payload and not valid_id(key):
        return handler.deny(400)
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
            return (event is not None and event.is_set()) or server.stop.is_set() or disconnected(handler.connection)
        cache = PublicCache(server.workspace_root if server.workspace_root is not None else default_root())
        # Always revalidate pinned manifest and cached bytes, including on a raster hit.
        data = cached_pdf(cache, payload['ref'])
        result = server.pdf_rasters.get_or_render(data, payload['page'], payload['zoom'], render, cancelled)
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
    except (OSError, sqlite3.Error):
        return handler.deny(503)
    finally:
        if event is not None:
            server.pdf_requests.finish(key, event)
        server.pdf_slot.release()
