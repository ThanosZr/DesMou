"""Disposable portable worker; no native PDF parser or runtime download.

Diagnostic mode (DESMOU_PDF_DIAGNOSTICS=1 in the environment the parent builds): a failure
writes one redacted JSON line to stderr before exiting with code 1. It names the stage,
the exception class (allowlisted), a wasmtime trap code, an OS error code, and a slug only
for the fixed messages of trusted host code. It never contains exception text, paths,
document bytes or guest output. Without the variable the worker stays silent as before.
"""
import importlib.metadata
import json
import os
from pathlib import Path
import runpy
import struct
import sys

# Fixed messages raised by trusted host code (this file and pdf_wasm.py); anything else
# is reported without a reason.
REASONS = {
    'unsupported WASM runtime': 'runtime_version', 'compiled artifact size': 'compiled_size',
    'truncated compiled artifact': 'compiled_truncated', 'invalid worker arguments': 'arguments',
    'PDFium artifact does not match pinned source': 'artifact_identity', 'PDFium SHA-256 mismatch': 'artifact_digest',
    'invalid compiled artifact size': 'compiled_size', 'unexpected WASM import': 'import_shape',
    'unrecognized WASM host import': 'import_name', 'invalid preview parameters': 'parameters',
    'PDF rejected': 'pdf_rejected', 'page count limit': 'page_count', 'page rejected': 'page_rejected',
    'nonfinite dimensions': 'dimensions', 'pixel limit': 'pixel_limit', 'allocation failed': 'guest_allocation',
    'bitmap allocation failed': 'bitmap_allocation', 'bitmap rejected': 'bitmap_rejected',
    'guest aborted': 'guest_abort', 'invalid guest pointer': 'guest_pointer', 'invalid bitmap': 'bitmap_invalid',
    'PNG output limit': 'png_limit', 'text limit': 'text_limit',
}
ERRORS = frozenset('Trap WasmtimeError ExitTrap ValueError MemoryError OSError TypeError KeyError IndexError '
                   'OverflowError RecursionError ImportError error'.split())
# render_candidate fills these timing markers in order; the first missing one is the stage.
PHASES = (('artifact_check_ms', 'artifact'), ('import_ms', 'import'), ('engine_compile_ms', 'engine'),
          ('link_instantiate_ms', 'instantiate'), ('guest_render_ms', 'guest'), ('png_encode_ms', 'png'))


class Progress:
    stage = 'runtime'
    profile = None

    def current(self):
        if self.profile is None:
            return self.stage
        return next((name for key, name in PHASES if key not in self.profile), 'output')


def use_path():
    # USER D230: `python -I` ignores the user's site-packages; the host names the folders of the
    # renderer's packages (DesMou's own pdf-runtime folder or a user install) in DESMOU_PDF_PATH.
    for entry in reversed([p for p in os.environ.get('DESMOU_PDF_PATH', '').split(os.pathsep) if p and os.path.isabs(p)]):
        if entry not in sys.path:
            sys.path.insert(1, entry)


def main(progress):
    use_path()
    if importlib.metadata.version('wasmtime') != '51.0.0':
        raise ValueError('unsupported WASM runtime')
    progress.stage = 'artifact'
    module = runpy.run_path(str(Path(__file__).with_name('pdf_wasm.py')))
    with Path(__file__).with_name('pdfium.wasm').open('rb') as stream:
        wasm = stream.read(module['SIZE'] + 1)
    module['check_artifact'](wasm)
    if sys.argv[1:] == ['compile']:
        progress.stage = 'compile'
        compiled = module['compile_pinned'](wasm)
        if not 1 <= len(compiled) <= module['MAX_COMPILED']:
            raise ValueError('compiled artifact size')
        progress.stage = 'output'
        sys.stdout.buffer.write(compiled)
        return
    progress.stage = 'arguments'
    # USER D231 (4): `text PAGE` (a page's text and boxes) and `texts FIRST LAST` (texts only).
    mode = sys.argv[1] if sys.argv[1:2] in (['text'], ['texts']) else None
    numbers = sys.argv[2:4] if mode == 'texts' else sys.argv[2:3] if mode else sys.argv[1:3]
    rest = sys.argv[1 + (mode is not None) + len(numbers):]
    if len(numbers) != (2 if mode != 'text' else 1) or rest not in ([], ['compiled']):
        raise ValueError('invalid worker arguments')
    page, zoom = (int(numbers[0]), int(numbers[-1])) if mode != 'text' else (int(numbers[0]), int(numbers[0]))
    compiled = None
    if rest == ['compiled']:
        progress.stage = 'compiled_input'
        header = sys.stdin.buffer.read(4)
        size, = struct.unpack('>I', header)
        if not 1 <= size <= module['MAX_COMPILED']:
            raise ValueError('compiled artifact size')
        compiled = sys.stdin.buffer.read(size)
        if len(compiled) != size:
            raise ValueError('truncated compiled artifact')
    progress.stage = 'input'
    data = sys.stdin.buffer.read(module['MAX_PDF'] + 1)
    progress.profile = {}
    if mode is not None:
        result = module['text_candidate'](wasm, data, page, zoom, mode == 'text', profile=progress.profile, trusted_compiled=compiled)
        progress.profile = None
        progress.stage = 'output'
        sys.stdout.buffer.write(json.dumps(result, ensure_ascii=True, separators=(',', ':')).encode('ascii'))
        return
    result = module['render_candidate'](wasm, data, page, zoom, profile=progress.profile, trusted_compiled=compiled)
    progress.profile = None
    progress.stage = 'output'
    sys.stdout.buffer.write(struct.pack('>II', result['pages'], result['page']) + result['png'])


def record(error, stage):
    """Redacted failure record: categories and codes only."""
    name = type(error).__name__
    out = {'stage': stage, 'error': name if name in ERRORS else 'other'}
    if isinstance(error, ValueError) and str(error) in REASONS:
        out['reason'] = REASONS[str(error)]
    code = getattr(error, 'trap_code', None)  # wasmtime.Trap
    if code is not None and getattr(code, 'name', '').isupper():
        out['trap'] = code.name
    if isinstance(error, OSError):
        import errno
        if errno.errorcode.get(error.errno):
            out['errno'] = errno.errorcode[error.errno]
        if type(getattr(error, 'winerror', None)) is int:
            out['winerror'] = error.winerror
    return out


if __name__ == '__main__':
    progress = Progress()
    try:
        main(progress)
    except Exception as error:
        if os.environ.get('DESMOU_PDF_DIAGNOSTICS') == '1':
            try:
                sys.stderr.write(json.dumps(record(error, progress.current()), separators=(',', ':')) + '\n')
                sys.stderr.flush()
            except Exception:
                pass
        raise SystemExit(1)
