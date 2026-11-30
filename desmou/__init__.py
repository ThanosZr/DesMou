"""DesMou application package."""
import sys

__version__ = "0.5.0"


def packaged():
    """True inside an executable built by tools/build_app.py (PyInstaller sets `sys.frozen`).

    T014-A: such a build has no Python interpreter to run the PDF workers with and no PDF
    renderer (no PDF WASM in a package before its licence check), so the PDF paths say so
    instead of spawning `sys.executable`, which is DesMou itself there."""
    return bool(getattr(sys, 'frozen', False))
