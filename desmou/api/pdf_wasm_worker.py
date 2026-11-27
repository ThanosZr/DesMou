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
    page, zoom = map(int, sys.argv[1:])
    with Path(__file__).with_name('pdfium.wasm').open('rb') as stream:
        wasm = stream.read(module['SIZE'] + 1)
    module['check_artifact'](wasm)
    data = sys.stdin.buffer.read(module['MAX_PDF'] + 1)
    result = module['render_candidate'](wasm, data, page, zoom)
    sys.stdout.buffer.write(struct.pack('>II', result['pages'], result['page']) + result['png'])


if __name__ == '__main__':
    try:
        main()
    except Exception:
        raise SystemExit(1)
