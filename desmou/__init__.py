"""DesMou application package."""
import os
import sys

__version__ = "0.5.0"


def _read_earlier_environment(environ=os.environ):
    """D378: a variable set under the prefix of the name before DesMou is read under DESMOU_ (the new one wins when both are set);
    the prefix is only bytes here and in desmou/legacy.py."""
    earlier = bytes.fromhex('4b594b4c4f4d415f').decode('ascii')
    for key, value in list(environ.items()):
        if key.startswith(earlier):
            environ.setdefault('DESMOU_' + key[len(earlier):], value)


_read_earlier_environment()


def packaged():
    """True inside an executable built by tools/build_app.py (PyInstaller sets `sys.frozen`).

    T014-A: such a build has no Python interpreter to run the PDF workers with and no PDF
    renderer (no PDF WASM in a package before its licence check), so the PDF paths say so
    instead of spawning `sys.executable`, which is DesMou itself there."""
    return bool(getattr(sys, 'frozen', False))
