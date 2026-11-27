"""Disposable portable worker; no native PDF parser or runtime download."""
import importlib.metadata
from pathlib import Path
import runpy
import struct
import sys


def main():
    if importlib.metadata.version('wasmtime') != '51.0.0':
        raise ValueError('unsupported WASM runtime')
    module = runpy.run_path(str(Path(__file__).with_name('pdf_wasm.py')))
    with Path(__file__).with_name('pdfium.wasm').open('rb') as stream:
        wasm = stream.read(module['SIZE'] + 1)
    module['check_artifact'](wasm)
    if sys.argv[1:] == ['compile']:
        compiled = module['compile_pinned'](wasm)
        if not 1 <= len(compiled) <= module['MAX_COMPILED']:
            raise ValueError('compiled artifact size')
        sys.stdout.buffer.write(compiled)
        return
    page, zoom = map(int, sys.argv[1:3])
    compiled = None
    if sys.argv[3:] == ['compiled']:
        header = sys.stdin.buffer.read(4)
        size, = struct.unpack('>I', header)
        if not 1 <= size <= module['MAX_COMPILED']:
            raise ValueError('compiled artifact size')
        compiled = sys.stdin.buffer.read(size)
        if len(compiled) != size:
            raise ValueError('truncated compiled artifact')
    elif len(sys.argv) != 3:
        raise ValueError('invalid worker arguments')
    data = sys.stdin.buffer.read(module['MAX_PDF'] + 1)
    result = module['render_candidate'](wasm, data, page, zoom, trusted_compiled=compiled)
    sys.stdout.buffer.write(struct.pack('>II', result['pages'], result['page']) + result['png'])


if __name__ == '__main__':
    try:
        main()
    except Exception:
        raise SystemExit(1)
