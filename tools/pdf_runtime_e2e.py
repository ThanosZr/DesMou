"""The PDF viewer's install button in a Python that has no PDF renderer (USER D230, D231).

REAL: a fresh virtual environment (only pip in it) runs DesMou's server; the test presses the
button's route (POST /api/pdf-renderer/install), which runs pip with the pinned hashes into
desmou/api/pdf-runtime and, on Windows/macOS, the pinned pdfium.wasm; then a page is rendered by
the sandboxed worker of that same Python (`python -I`, DESMOU_PDF_PATH). This is the owner's
Windows case of D230 (1): wasmtime not in the Python that runs DesMou. Network: PyPI and
raw.githubusercontent.com. CI: the Portable WASM workflow, on its three runners.

    python -m tools.pdf_runtime_e2e           # removes the installed folder afterwards
    python -m tools.pdf_runtime_e2e --keep    # leaves it
"""
import argparse
import http.client
import json
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import threading
import time

ROOT = Path(__file__).resolve().parents[1]


def child(workspace, keep):
    sys.path.insert(0, str(ROOT))
    from desmou.api import pdf_runtime
    from desmou.api.pdf_preview import render, renderer_missing
    from desmou.api.server import Server
    for name in pdf_runtime.pins():
        try:
            __import__({'pillow': 'PIL'}.get(name, name))
            raise SystemExit(f'{name} is importable: not a Python without the renderer')
        except ImportError:
            pass
    if pdf_runtime.ready():
        raise SystemExit('desmou/api/pdf-runtime already holds the packages; remove it first')
    before = renderer_missing()
    if before not in ('runtime', 'runtime_asset'):
        raise SystemExit(f'expected the renderer to be missing, got {before!r}')
    server = Server(workspace)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    auth = {'X-DesMou-Session': server.secret, 'Origin': server.origin, 'Content-Type': 'application/json'}

    def req(path, method='GET', body=None):
        connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=10)
        try:
            connection.request(method, path, body, auth)
            response = connection.getresponse()
            return response.status, response.read()
        finally:
            connection.close()
    try:
        assert req('/api/ready', 'POST', '{}')[0] == 200
        started = time.monotonic()
        status, body = req('/api/pdf-renderer/install', 'POST', '{}')
        assert status == 202, status
        key = json.loads(body)['id']
        while True:
            job = json.loads(req('/api/jobs/' + key)[1])
            if job['state'] in ('succeeded', 'failed', 'cancelled', 'timed_out', 'stale'):
                break
            if time.monotonic() - started > 90:
                raise SystemExit('the install job did not end')
            time.sleep(0.2)
        seconds = time.monotonic() - started
        assert job['state'] == 'succeeded' and 'error' not in (job['result'] or {}), job
        after = renderer_missing()
        assert after is None, after
        fixture = runpy.run_path(str(ROOT / 'tests/test_pdf_preview.py'))['fixture']
        drawn = time.monotonic()
        out = render(fixture(), 1, 100)
        assert out['pages'] >= 1 and out['png'][:8] == b'\x89PNG\r\n\x1a\n', 'no raster'
        folder = pdf_runtime.folder()
        size = sum(p.stat().st_size for p in folder.rglob('*') if p.is_file())
        print(json.dumps({'platform': sys.platform, 'python': sys.version.split()[0], 'before': before,
                          'job': job['state'], 'result_keys': sorted(job['result']), 'install_s': round(seconds, 1),
                          'folder': folder.name, 'folder_mb': round(size / 1e6, 1),
                          'worker_path': [Path(p).name for p in pdf_runtime.worker_path()],
                          'first_render_s': round(time.monotonic() - drawn, 2), 'pages': out['pages'],
                          'png_bytes': len(out['png']), 'renderer_missing_after': after}))
    finally:
        server.shutdown()
        server.server_close()
        server.scheduler.close()
        if not keep:
            shutil.rmtree(pdf_runtime.folder(), ignore_errors=True)
            try:
                pdf_runtime.folder().parent.rmdir()
            except OSError:
                pass


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--keep', action='store_true')
    parser.add_argument('--child', help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.child:
        child(args.child, args.keep)
        return 0
    with tempfile.TemporaryDirectory() as directory:
        venv = Path(directory) / 'venv'
        subprocess.run([sys.executable, '-m', 'venv', str(venv)], check=True)
        python = venv / ('Scripts/python.exe' if sys.platform == 'win32' else 'bin/python')
        workspace = Path(directory) / 'workspace'
        workspace.mkdir()
        command = [str(python), str(Path(__file__).resolve()), '--child', str(workspace)] + (['--keep'] if args.keep else [])
        return subprocess.run(command, cwd=str(ROOT), timeout=240).returncode


if __name__ == '__main__':
    sys.exit(main())
