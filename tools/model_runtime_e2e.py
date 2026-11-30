"""The models' runtime installed from inside DesMou, in a Python without it (USER D240).

REAL: a fresh virtual environment (only pip in it) runs desmou.model_runtime.install (pip with the
pinned hashes of requirements-models.txt into desmou/model-runtime), puts the folder on the path and
imports onnxruntime, tokenizers and numpy from there. Network: PyPI. CI: the Portable WASM workflow
on its three runners. The folder is removed afterwards unless --keep.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]


def child(keep):
    sys.path.insert(0, str(ROOT))
    from desmou import model_runtime
    for name in ('onnxruntime', 'tokenizers', 'numpy'):
        try:
            __import__(name)
            raise SystemExit(name + ' is importable: not a Python without the runtime')
        except ImportError:
            pass
    try:
        started = time.monotonic()
        tag = model_runtime.install()
        seconds = time.monotonic() - started
        import numpy
        import onnxruntime
        import tokenizers
        folder = model_runtime.folder()
        assert Path(onnxruntime.__file__).resolve().is_relative_to(folder.resolve()), onnxruntime.__file__
        size = sum(p.stat().st_size for p in folder.rglob('*') if p.is_file())
        print(json.dumps({'platform': sys.platform, 'python': sys.version.split()[0], 'install_s': round(seconds, 1),
                          'folder': tag, 'folder_mb': round(size / 1e6, 1), 'onnxruntime': onnxruntime.__version__,
                          'numpy': numpy.__version__, 'tokenizers': tokenizers.__version__,
                          'providers': onnxruntime.get_available_providers()}))
    finally:
        if not keep:
            shutil.rmtree(model_runtime.folder(), ignore_errors=True)
            try:
                model_runtime.folder().parent.rmdir()
            except OSError:
                pass


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--keep', action='store_true')
    parser.add_argument('--child', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.child:
        child(args.keep)
        return 0
    with tempfile.TemporaryDirectory() as directory:
        venv = Path(directory) / 'venv'
        subprocess.run([sys.executable, '-m', 'venv', str(venv)], check=True)
        python = venv / ('Scripts/python.exe' if sys.platform == 'win32' else 'bin/python')
        command = [str(python), str(Path(__file__).resolve()), '--child'] + (['--keep'] if args.keep else [])
        return subprocess.run(command, cwd=str(ROOT), timeout=300).returncode


if __name__ == '__main__':
    sys.exit(main())
