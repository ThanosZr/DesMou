"""Offline, pinned public PDF preview; only raster output crosses the HTTP boundary."""
import os
from pathlib import Path
import re
import struct
import sys
import tempfile
import time
from desmou.api.pdf_process import supervise

MAX_PDF = 32 * 1024 * 1024
MAX_PNG = 32 * 1024 * 1024
PNG = b'\x89PNG\r\n\x1a\n'


def cached_pdf(cache, ref):
    from desmou.core.docking import document_ref
    document_ref(ref)
    if not ref['path'].lower().endswith('.pdf'):
        raise ValueError('not a PDF')
    manifest = cache.snapshot(ref['snapshot'])
    entries = [e for e in manifest['mplas']['entries'] if e['path'] == ref['path']]
    if len(entries) != 1:
        raise KeyError('unknown PDF locator')
    entry = entries[0]
    if (entry['type'] != 'blob' or entry['mode'] not in ('100644', '100755')
            or entry['sha'] != ref['blob'] or type(entry['size']) is not int
            or not 1 <= entry['size'] <= MAX_PDF):
        raise ValueError('invalid PDF reference')
    data = cache.get(ref['blob'])
    if data is None:
        raise KeyError('PDF not cached')
    if len(data) != entry['size'] or not re.match(br'%PDF-[12]\.[0-9]', data):
        raise ValueError('invalid cached PDF')
    return data


def validate_parameters(data, page, zoom):
    if (type(page) is not int or not 1 <= page <= 100000
            or type(zoom) is not int or not 10 <= zoom <= 1000
            or not isinstance(data, bytes) or len(data) > MAX_PDF):
        raise ValueError('invalid preview parameters')


def render(data, page, zoom, cancelled=lambda: False, compiled_cache=None):
    validate_parameters(data, page, zoom)
    portable = sys.platform in ('win32', 'darwin')
    if sys.platform != 'linux' and not portable:
        raise OSError('bounded PDF renderer unavailable on this platform')
    worker = Path(__file__).with_name('pdf_wasm_worker.py' if portable else 'pdf_worker.py')
    if portable and not worker.with_name('pdfium.wasm').is_file():
        raise OSError('pinned WASM renderer asset unavailable')
    env = {k: os.environ[k] for k in ('SYSTEMROOT', 'WINDIR', 'LANG', 'LC_ALL') if k in os.environ}
    env['PYTHONUTF8'] = '1'
    # WASM output is bounded by trusted host code; Linux also has RLIMIT_FSIZE.
    with tempfile.TemporaryFile() as output:
        command = [sys.executable, '-I', str(worker), str(page), str(zoom)]
        if portable:
            deadline = time.monotonic() + 25
            if compiled_cache is not None:
                compiled = compiled_cache.get(worker, env, cancelled, deadline)
                command.append('compiled')
                data = struct.pack('>I', len(compiled)) + compiled + data
            returncode = supervise(command, data, output, env, cancelled, timeout=deadline-time.monotonic(), buffered_input=True)
        else:
            returncode = supervise(command, data, output, env, cancelled)
        output.seek(0)
        out = output.read(MAX_PNG + 9)
    if returncode or not 16 <= len(out) <= MAX_PNG + 8 or out[8:16] != PNG:
        raise OSError('PDF renderer unavailable or rejected document')
    count, actual = struct.unpack('>II', out[:8])
    if not 1 <= actual <= count <= 100000 or actual != min(page, count):
        raise OSError('invalid PDF renderer response')
    return {'pages': count, 'page': actual, 'png': out[8:]}
