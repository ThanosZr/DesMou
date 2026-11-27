"""Authenticated preview route adapter; no public serving of original PDF bytes."""
import sqlite3
from desmou.api.pdf_preview import cached_pdf, render
from desmou.api.pdf_process import RenderCancelled, disconnected
from desmou.library import default_root
from desmou.sync import PublicCache


def serve_pdf(handler, payload):
    if set(payload) != {'ref', 'page', 'zoom'}:
        return handler.deny(400)
    server = handler.server
    if not server.pdf_slot.acquire(blocking=False):
        return handler.deny(429)
    try:
        cache = PublicCache(server.workspace_root if server.workspace_root is not None else default_root())
        result = render(cached_pdf(cache, payload['ref']), payload['page'], payload['zoom'],
                        cancelled=lambda: server.stop.is_set() or disconnected(handler.connection))
        return handler.reply(200, result['png'], 'image/png',
                             pdf_meta=(result['page'], result['pages']))
    except RenderCancelled:
        # No response can be delivered to a closed connection.
        return
    except KeyError:
        return handler.deny(404)
    except (ValueError, TypeError):
        return handler.deny(400)
    except (OSError, sqlite3.Error):
        return handler.deny(503)
    finally:
        server.pdf_slot.release()
