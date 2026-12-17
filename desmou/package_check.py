"""`--package-check`: what a packaged build (or a source checkout) needs to start, offline.

No window, no network and no user workspace: it reads the bundled interface files the server serves,
SQLite (FTS5 for search), OpenSSL's certificate authorities and the fallback of desmou.tls, the
PDF renderer's state, and the DesMou modules present. tools/build_app.py runs it inside every
build; the report is redacted (counts, versions and booleans, no paths of the person)."""
import hashlib
import importlib
import json
from pathlib import Path
import platform
import pkgutil
import sqlite3
import ssl
import sys
import tempfile
import time

from desmou import __version__, packaged


def web_files():
    from desmou.api import server
    missing = [name for name, _ in server.ASSETS.values() if not (server.ROOT / name).is_file()]
    return {'root_present': server.ROOT.is_dir(), 'assets': len(server.ASSETS), 'missing': sorted(missing)}


def study_roundtrip():
    """Exercise the shipped SQLite and study modules in a disposable profile only."""
    from desmou.library import Library
    from desmou.workflow import study
    from desmou.api.workflow import WorkflowAPI
    from desmou.workflow.auth import Credentials, MemoryStore
    from desmou.workflow.key import git_blob_sha
    with tempfile.TemporaryDirectory(prefix='desmou-study-') as tmp:
        db = Library(Path(tmp) / 'first profile')
        target = 'figures/plot.png'
        image = git_blob_sha(b'synthetic identity')
        row = study.snapshot(db, 'Org/Sandbox', 'course/θέμα.md', git_blob_sha(b'x'), 'Example', 'x', 1,
                             figures=[(target, image)])
        value = dict(row['value'], attempt='example', done=[1],
                     notes=[dict(line=1, text='example note', updated=2)])
        saved = db.save('study', row['id'], value, row['revision'])
        # Header-only sample for the identity check. No renderer is required or invoked here.
        sample = b'%PDF-1.4\n%%EOF'
        digest = hashlib.sha256(sample).hexdigest()
        mark = db.save('study_page', study.bookmark_key(row['id'], digest), dict(page=768, zoom=115))
        # Keep a cleared draft and a removed bookmark in the shipped rehearsal.
        other = study.snapshot(db, value['repo'], value['path'], 'c'*40, 'Earlier', 'x', 0)
        first = db.save('study', other['id'], dict(other['value'], attempt='cleared'), other['revision'])
        db.save('study', other['id'], other['value'], first.revision)
        old = db.save('study_page', 'd'*64, dict(page=2, zoom=90))
        removed = db.save('study_page', old.entity_id, None, old.revision)
        items = study.figure_manifest(row['id'], [(target, git_blob_sha(b'other image'))])
        variant = study.variant(db, value, items, 3)
        restored = Library.restore(db.backup(), Path(tmp) / 'new profile')
        recent = study.history(restored, value, details=True)
        if (restored.get('study', row['id']) != saved or restored.get('study_page', mark.entity_id) != mark
                or restored.get('study_page', old.entity_id) != removed
                or len(recent['versions']) != 3 or not recent['versions'][1]['draft']
                or recent['versions'][2]['draft'] or len(study.drafts(restored)['items']) != 1
                or recent['versions'][1]['notes'] != 1 or recent['versions'][1]['done'] != 1
                or recent['versions'][0]['id'] != variant['id'] or recent['versions'][0]['draft']
                or recent['versions'][0]['notes'] or recent['versions'][0]['done']
                or study.variant(restored, value, items, 4) != variant):
            return False
        edited = restored.save('study', row['id'], dict(value, attempt='after'), saved.revision)
        reopened = Library(restored.paths.root)
        page = reopened.recent_studies()
        api = WorkflowAPI(reopened.paths.root, credentials=Credentials(MemoryStore()))
        local = api.study_reconnect(dict(id=row['id'], expected=edited.revision, sha=value['sha'], mode='file'))
        if local['figurePins'] != {study.figure_slot(row['id'], target): image}:
            return False
        separate = api.study_reconnect(dict(id=variant['id'], expected=variant['revision'], sha=value['sha'], mode='file'))
        if separate['figurePins'] != items or separate['figureBase'] != row['id']:
            return False
        pinned = api.study_statement(dict(id=row['id'], expected=edited.revision), sample, mark.revision)
        if pinned['mark']['value'] != mark.value or pinned['file'] != digest or api.statement_bytes(digest) != sample:
            return False
        api.study_release({'lease': pinned['lease']})
        return (api.statement_bytes(digest) is None and local['study']['value'] == edited.value and local['text'] is None and local['figures'] == {}
                and reopened.get('study', row['id']) == edited and db.get('study', row['id']) == saved
                and page['next'] is None and [r['id'] for r in page['items']] == [row['id'], variant['id'], other['id']]
                and page['items'][0]['revision'] == edited.revision and not page['items'][1]['draft'])


def sqlite_state():
    db = sqlite3.connect(':memory:')
    try:
        try:
            db.execute('CREATE VIRTUAL TABLE t USING fts5(x)')
            fts5 = True
        except sqlite3.OperationalError:
            fts5 = False
    finally:
        db.close()
    try:
        recovered = study_roundtrip()
    except (OSError, sqlite3.Error, ValueError, ImportError):
        recovered = False
    return {'version': sqlite3.sqlite_version, 'fts5': fts5, 'study_roundtrip': recovered}


def tls_state():
    from desmou import tls
    state = {'openssl': ssl.OPENSSL_VERSION, 'default_ca_certs': ssl.create_default_context().cert_store_stats()['x509_ca'],
             'default_usable': tls.default_usable()}
    # The fallback is computed and loaded into a separate context, whatever the defaults say,
    # so every build shows whether it would work; the process environment is not changed.
    start = time.perf_counter()
    found = tls.candidate(sys.platform)
    fallback = {'source': None, 'ca_certs': 0}
    if found is not None:
        kind, value = found
        if kind == 'file':
            fallback = {'source': 'file', 'ca_certs': tls.loaded(value)}
        else:
            with tempfile.TemporaryDirectory(prefix='desmou-tls-check-') as directory:
                fallback = {'source': kind, 'ca_certs': tls.loaded(tls.write_pem(Path(directory), value))}
    fallback['ms'] = round((time.perf_counter()-start)*1000, 1)
    state['fallback'] = fallback
    state['usable'] = state['default_usable'] or fallback['ca_certs'] > 0
    return state


# Standard-library modules whose native library may be built into CPython rather than a file
# of its own (tools/build_app.py names these libraries in the notices from this answer).
RUNTIME = ('ssl', 'sqlite3', 'ctypes', 'lzma', 'bz2', 'zlib', 'pyexpat', '_decimal', '_uuid')


def runtime():
    out = {}
    for name in RUNTIME:
        try:
            importlib.import_module(name)
            out[name] = True
        except ImportError:
            out[name] = False
    return out


def modules():
    import desmou
    names = sorted(m.name for m in pkgutil.walk_packages(desmou.__path__, 'desmou.'))
    for name in ('desmou.api.server', 'desmou.api.launcher'):
        importlib.import_module(name)
    return {'count': len(names), 'server_and_launcher_import': True}


def bundle_library_path():
    """Whether programs DesMou starts would get the bundle's libraries (must be False)."""
    import os
    bundle = getattr(sys, '_MEIPASS', None)
    return bool(bundle) and any(os.environ.get(n, '').split(os.pathsep)[0] == bundle for n in ('LD_LIBRARY_PATH', 'DYLD_LIBRARY_PATH'))


def report():
    from desmou.api.pdf_preview import renderer_missing
    out = {'desmou': __version__, 'packaged': packaged(), 'platform': sys.platform, 'machine': platform.machine(),
           'python': platform.python_version(), 'web': web_files(), 'sqlite': sqlite_state(), 'tls': tls_state(),
           'pdf_renderer_missing': renderer_missing(), 'modules': modules(), 'runtime': runtime(),
           'child_library_path_is_bundle': bundle_library_path()}
    out['ok'] = (out['web']['root_present'] and not out['web']['missing'] and out['tls']['usable']
                 and out['sqlite']['study_roundtrip'] and not out['child_library_path_is_bundle']
                 and (out['pdf_renderer_missing'] == 'package' or not out['packaged']))
    return out


def main():
    result = report()
    print(json.dumps(result, sort_keys=True), flush=True)
    return 0 if result['ok'] else 1
