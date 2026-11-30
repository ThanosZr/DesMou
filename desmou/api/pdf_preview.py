"""Offline, pinned public PDF preview; only raster output crosses the HTTP boundary."""
from contextlib import nullcontext
import errno
import json
import os
from pathlib import Path
import re
import struct
import sys
import tempfile
import time
from desmou.api.pdf_process import RenderCancelled, RenderTimeout, supervise

MAX_PDF = 32 * 1024 * 1024
MAX_PNG = 32 * 1024 * 1024
PNG = b'\x89PNG\r\n\x1a\n'
DIAGNOSTICS = 'DESMOU_PDF_DIAGNOSTICS'
MAX_RECORD = 512
STAGES = frozenset('runtime artifact arguments compiled_input input compile import engine instantiate guest png output'.split())
ERRORS = frozenset('Trap WasmtimeError ExitTrap ValueError MemoryError OSError TypeError KeyError IndexError '
                   'OverflowError RecursionError ImportError error other'.split())
FIELDS = {'reason': re.compile('[a-z_]{1,40}'), 'trap': re.compile('[A-Z_]{1,40}'), 'errno': re.compile('E[A-Z0-9]{1,15}')}


class RenderFailure(OSError):
    """The renderer exited without a valid raster. `diagnostic` holds redacted categories
    and codes only (never exception text, paths or document data); the message is the
    same fixed text as before, so HTTP callers are unaffected."""

    def __init__(self, message, diagnostic):
        super().__init__(message)
        self.diagnostic = diagnostic


def parse_record(raw):
    """Strictly validated one-line worker record; anything else is reported as invalid."""
    if not raw:
        return None
    try:
        record = json.loads(raw.decode('ascii'))
    except (UnicodeDecodeError, ValueError):
        return {'record': 'invalid'}
    if (not isinstance(record, dict) or not set(record) <= {'stage', 'error', 'reason', 'trap', 'errno', 'winerror'}
            or record.get('stage') not in STAGES or record.get('error') not in ERRORS):
        return {'record': 'invalid'}
    for key, pattern in FIELDS.items():
        if key in record and not (isinstance(record[key], str) and pattern.fullmatch(record[key])):
            return {'record': 'invalid'}
    if 'winerror' in record and not (type(record['winerror']) is int and 0 <= record['winerror'] < 2**32):
        return {'record': 'invalid'}
    return record


def read_record(errors):
    if errors is None:
        return None
    errors.seek(0)
    return parse_record(errors.read(MAX_RECORD + 1)[:MAX_RECORD].strip())


def describe_failure(error):
    """Redacted category of a render exception (types and codes only) for diagnostics."""
    if isinstance(error, RenderFailure):
        return error.diagnostic
    if isinstance(error, RenderCancelled):
        return {'category': 'cancelled'}
    if isinstance(error, RenderTimeout):
        return {'category': 'timeout'}
    if isinstance(error, OSError):
        out = {'category': 'host_os_error', 'errno': errno.errorcode.get(error.errno)}
        if type(getattr(error, 'winerror', None)) is int:
            out['winerror'] = error.winerror
        return out
    return {'category': 'other'}


def renderer_missing(platform=None, version=None, find=None, library=None, asset=None, frozen=None, runtime=None):
    """What must be installed before PDFs render on this computer, or None (USER D173, D176).

    'package' in an executable built by tools/build_app.py (T014-A): it has no renderer and no
    Python to run one, and nothing can be installed into it. Otherwise it reads package
    metadata and checks files only; it imports and runs nothing. Windows and
    macOS: 'runtime' (wasmtime 51.0.0, `pip install ".[pdf]"`), 'asset' (the pinned
    pdfium.wasm, `python -m tools.install_pdf_wasm`) or 'runtime_asset'. Linux: 'runtime'
    (pypdfium2 and Pillow) or 'seccomp' (the system libseccomp). Elsewhere: 'platform'.
    A render that fails with everything installed is the document's or the renderer's limit.
    `runtime` (USER D230): whether DesMou's own folder holds the pinned packages, installed by the
    viewer's button (desmou.api.pdf_runtime); either place counts."""
    import importlib.metadata
    import importlib.util
    from desmou import packaged
    from desmou.api import pdf_runtime
    if packaged() if frozen is None else frozen:
        return 'package'
    platform = sys.platform if platform is None else platform
    runtime = runtime or (lambda: pdf_runtime.ready(platform))
    if platform in ('win32', 'darwin'):
        def installed():
            try:
                return (version or importlib.metadata.version)('wasmtime') == '51.0.0'
            except importlib.metadata.PackageNotFoundError:
                return False
        runtime = installed() or runtime()
        present = (asset or Path(__file__).with_name('pdfium.wasm')).is_file()
        return None if runtime and present else 'asset' if runtime else 'runtime' if present else 'runtime_asset'
    if platform == 'linux':
        find = find or importlib.util.find_spec
        if (find('pypdfium2') is None or find('PIL') is None) and not runtime():
            return 'runtime'
        if library is None:
            import ctypes.util
            library = ctypes.util.find_library
        return None if library('seccomp') else 'seccomp'
    return 'platform'


def diagnostics_enabled(value=None):
    return os.environ.get(DIAGNOSTICS) == '1' if value is None else bool(value)


def cached_pdf(cache, ref):
    from desmou.core.docking import document_ref
    document_ref(ref)
    if 'file' in ref:
        raise ValueError('a private file is not in the public cache')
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


def render(data, page, zoom, cancelled=lambda: False, compiled_cache=None, diagnostics=None, portable=None):
    """`diagnostics` (default: DESMOU_PDF_DIAGNOSTICS=1) adds redacted failure categories.
    `portable=True` is a developer override that runs the portable worker on Linux for
    local reproduction; production callers never pass it."""
    validate_parameters(data, page, zoom)
    out = _run_worker([str(page), str(zoom)], data, cancelled, compiled_cache, diagnostics, portable, MAX_PNG + 9)
    if not 16 <= len(out) <= MAX_PNG + 8 or out[8:16] != PNG:
        raise RenderFailure('PDF renderer unavailable or rejected document', {'category': 'invalid_output', 'returncode': 0,
                                                                              'output_bytes': len(out)})
    count, actual = struct.unpack('>II', out[:8])
    if not 1 <= actual <= count <= 100000 or actual != min(page, count):
        raise RenderFailure('invalid PDF renderer response', {'category': 'invalid_output', 'returncode': 0,
                                                              'output_bytes': len(out)})
    return {'pages': count, 'page': actual, 'png': out[8:]}


MAX_TEXT_OUTPUT = 8 * 1024 * 1024
TEXT_RANGE = 25


def extract_text(data, first, last=None, cancelled=lambda: False, compiled_cache=None, diagnostics=None, portable=None):
    """USER D231 (4): with `last` None, page `first`'s text and a box per character
    ({pages, page, text, boxes}: 4 integers per character, left/top/right/bottom in 1/10000 of the
    shown page, 0 0 0 0 for a character without a box); otherwise the texts of pages
    first..last, at most 25 ({pages, first, texts}). The same sandboxed workers as the raster;
    only checked JSON crosses back."""
    boxes = last is None
    last = first if boxes else last
    if (type(first) is not int or type(last) is not int or not 1 <= first <= last <= 100000
            or last - first >= TEXT_RANGE or not isinstance(data, bytes) or len(data) > MAX_PDF):
        raise ValueError('invalid text parameters')
    args = ['text', str(first)] if boxes else ['texts', str(first), str(last)]
    out = _run_worker(args, data, cancelled, compiled_cache, diagnostics, portable, MAX_TEXT_OUTPUT + 1)
    try:
        return check_text(json.loads(out.decode('ascii')), first, last, boxes)
    except (UnicodeDecodeError, ValueError, TypeError, KeyError):
        raise RenderFailure('invalid PDF text response', {'category': 'invalid_output', 'returncode': 0,
                                                          'output_bytes': len(out)}) from None


def _clean(text):
    return isinstance(text, str) and len(text) <= 100_000 and not any(0xD800 <= ord(c) <= 0xDFFF for c in text)


def check_text(value, first, last, boxes):
    """The worker's JSON, checked field by field (a renderer bug or a hostile PDF cannot
    put anything else on the page)."""
    if type(value) is not dict:
        raise ValueError('text response')
    count = value.get('pages')
    if type(count) is not int or not 1 <= count <= 100000:
        raise ValueError('text response')
    if boxes:
        if set(value) != {'pages', 'page', 'text', 'boxes'} or value['page'] != min(first, count) or not _clean(value['text']):
            raise ValueError('text response')
        numbers = value['boxes']
        if (type(numbers) is not list or len(numbers) != 4 * len(value['text'])
                or not all(type(n) is int and 0 <= n <= 10000 for n in numbers)):
            raise ValueError('text response')
        return value
    texts = value.get('texts')
    if (set(value) != {'pages', 'first', 'texts'} or value['first'] != first or type(texts) is not list
            or len(texts) > max(0, min(last, count) - first + 1) or not all(_clean(t) for t in texts)
            or sum(len(t) for t in texts) > 400_000):
        raise ValueError('text response')
    return value


def _run_worker(args, data, cancelled, compiled_cache, diagnostics, portable, limit):
    """Run one sandboxed worker with `args` on `data`; its stdout (at most `limit` bytes)."""
    from desmou import packaged
    if packaged():
        # sys.executable is DesMou itself there: never spawn it as a worker (T014-A).
        raise OSError('no PDF renderer in this packaged build')
    if portable not in (None, True):
        raise ValueError('the override can only select the portable worker')
    platform_portable = sys.platform in ('win32', 'darwin')
    if sys.platform != 'linux' and not platform_portable:
        raise OSError('bounded PDF renderer unavailable on this platform')
    # Never native parsing outside the Linux seccomp worker: the override only adds WASM.
    portable = platform_portable or portable is True
    diagnostics = diagnostics_enabled(diagnostics)
    worker = Path(__file__).with_name('pdf_wasm_worker.py' if portable else 'pdf_worker.py')
    if portable and not worker.with_name('pdfium.wasm').is_file():
        raise OSError('pinned WASM renderer asset unavailable')
    env = {k: os.environ[k] for k in ('SYSTEMROOT', 'WINDIR', 'LANG', 'LC_ALL') if k in os.environ}
    env['PYTHONUTF8'] = '1'
    # USER D230: the worker runs with -I; tell it where the renderer's packages are.
    from desmou.api.pdf_runtime import worker_env
    worker_env(env)
    if diagnostics and portable:
        env[DIAGNOSTICS] = '1'  # the portable worker then writes one redacted record on failure
    # WASM output is bounded by trusted host code; Linux also has RLIMIT_FSIZE.
    with tempfile.TemporaryFile() as output, (tempfile.TemporaryFile() if diagnostics and portable else nullcontext()) as errors:
        command = [sys.executable, '-I', str(worker), *args]
        if portable:
            deadline = time.monotonic() + 25
            if compiled_cache is not None:
                compiled = compiled_cache.get(worker, env, cancelled, deadline, diagnostics=diagnostics)
                command.append('compiled')
                data = struct.pack('>I', len(compiled)) + compiled + data
            returncode = supervise(command, data, output, env, cancelled, timeout=deadline-time.monotonic(),
                                   buffered_input=True, errors=errors)
        else:
            returncode = supervise(command, data, output, env, cancelled)
        output.seek(0)
        out = output.read(limit)
        record = read_record(errors) if returncode else None
    if returncode:
        raise RenderFailure('PDF renderer unavailable or rejected document',
                            {'category': 'worker_exit', 'returncode': returncode, 'worker': record})
    return out
