"""Session-only trusted compilation; no persistent executable-code cache.

The compiler child sees the pinned bundled WASM, never a PDF or HTTP payload.
Its output travels over parent-owned temporary handles; only the parent keeps
the resulting immutable bytes. Render children remain disposable, with fresh
engines/stores and the same restricted imports and limits.
"""
from pathlib import Path
import sys
import tempfile
import threading
import time

from .pdf_process import RenderCancelled, supervise
from .pdf_wasm import MAX_COMPILED


class CompiledPDF:
    def __init__(self):
        self._lock = threading.Lock()
        self._value = None

    def get(self, worker, env, cancelled, deadline, diagnostics=False):
        while not self._lock.acquire(timeout=.05):
            self._check(cancelled, deadline)
        try:
            self._check(cancelled, deadline)
            if self._value is None:
                from .pdf_preview import RenderFailure, read_record
                with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as errors:
                    result = supervise([sys.executable, '-I', str(Path(worker)), 'compile'],
                                       b'', out, env, cancelled,
                                       timeout=deadline-time.monotonic(), buffered_input=True,
                                       errors=errors if diagnostics else None)
                    out.seek(0)
                    compiled = out.read(MAX_COMPILED+1)
                    record = read_record(errors) if diagnostics and result else None
                self._check(cancelled, deadline)
                if result or not 1 <= len(compiled) <= MAX_COMPILED:
                    raise RenderFailure('portable compilation unavailable',
                                        {'category': 'compile_exit' if result else 'compile_output',
                                         'returncode': result, 'worker': record})
                self._value = compiled
            return self._value
        finally:
            self._lock.release()

    @staticmethod
    def _check(cancelled, deadline):
        if cancelled():
            raise RenderCancelled('PDF compilation cancelled')
        if time.monotonic() >= deadline:
            raise OSError('PDF compilation timed out')
