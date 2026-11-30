"""`--package-check`: what a packaged build (or a source checkout) needs to start, offline.

No window, no network, no data root: it reads the bundled interface files the server serves,
SQLite (FTS5 for search), OpenSSL's certificate authorities and the fallback of desmou.tls, the
PDF renderer's state, and the DesMou modules present. tools/build_app.py runs it inside every
build; the report is redacted (counts, versions and booleans, no paths of the person)."""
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
    return {'version': sqlite3.sqlite_version, 'fts5': fts5}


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
                 and not out['child_library_path_is_bundle']
                 and (out['pdf_renderer_missing'] == 'package' or not out['packaged']))
    return out


def main():
    result = report()
    print(json.dumps(result, sort_keys=True), flush=True)
    return 0 if result['ok'] else 1
