"""Deterministic synthetic public snapshot and a controlled offline transport.

Browser UI acceptance must not depend on the live GitHub API (shared runner IPs are
rate limited and the old failure reason was never printed). UI tests seed the real
PublicCache with this synthetic snapshot through the production validation path and
replace the public transport with one that refuses every request, so an explicit
"Refresh public sources" deterministically exercises the offline-fallback UI. The live
accountless read stays a separate check (tools/live_sync.py) that prints its reason.
Synthetic data only: no upstream bytes, no personal data, no network.
"""
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from desmou.sync import SOURCES, PublicCache, PublicTransport, Unavailable, git_hash


class _Context:
    def checkpoint(self, progress=None):
        pass

    def commit(self, action):
        action()


FLOW = 'const RAW = `\n#A|Demo\n3.4.1234.6|Demo\n`;'
ATLAS = ('period_id,source_year,date,time,course,source_title,semester,category,flow,note,source_id,source_page,'
         'source_cell_id,source_date,source_time,date_status\n'
         'winter,2027,18/01/2027,08:30,Demo,Demo,6,A,A,,demo,1,c1,,,inferred-year\n')


def seed_catalogue(root):
    """Publish the synthetic catalogue snapshot (flow, atlas, empty Mplas tree)."""
    ctx = _Context()
    cache = PublicCache(root)
    manifest = {kind: {'commit': 'a' * 40, 'tree': 'b' * 40, 'etag': None, 'entries': []} for kind in SOURCES}
    for kind, value in [('flow', FLOW), ('atlas', ATLAS)]:
        data = value.encode()
        sha = git_hash(data)
        cache.put(sha, data, ctx)
        manifest[kind]['entries'] = [{'path': SOURCES[kind][1], 'type': 'blob', 'mode': '100644',
                                      'sha': sha, 'size': len(data)}]
    return cache.publish(cache.head()[0], manifest, ctx)


def seed(root, courses_panel='pinned'):
    """Synthetic catalogue plus the pinned synthetic PDFs used by viewer tests.

    D426: DesMou hides the course list by default (its «Εμφάνιση» tab opens it); the browser checks written before D426 pick courses
    from the list beside the rail, so the seed keeps it pinned there unless `courses_panel` says 'popup' (tools/shell_e2e.py checks the
    default), and None stores no settings at all."""
    from tools.pdf_e2e import seed_pdf
    # macOS: the temporary folder is reached through a link (/var -> /private/var), which
    # DesMou's cache refuses; the folder's real path is the same folder (USER D257, WebKit on macOS).
    root = Path(root).resolve(strict=True)
    seed_catalogue(root)
    if courses_panel is not None and courses_panel != 'popup':
        pin_courses(root, courses_panel)
    return seed_pdf(root)


def pin_courses(root, courses_panel='pinned'):
    """D426: store settings that keep the course list beside the rail (the layout the checks before D426 were written for)."""
    from desmou.api.settings import SettingsAPI
    from desmou.core.settings import default_settings
    value = default_settings()
    value['workspace']['courses_panel'] = courses_panel
    SettingsAPI(root).write({'expected': None, 'value': value})


class OfflineTransport(PublicTransport):
    """Refuses every public read, counting attempts; never opens a socket."""
    attempts_seen = 0

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.failure = 'controlled_offline'

    def _get(self, url, ctx, etag=None, limit=None):
        type(self).attempts_seen += 1
        raise Unavailable('controlled offline acceptance')


@contextmanager
def offline_public_sources():
    OfflineTransport.attempts_seen = 0
    with patch('desmou.sync.PublicTransport', OfflineTransport):
        yield OfflineTransport
