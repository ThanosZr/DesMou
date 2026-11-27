"""Diagnostic mode of the portable PDF worker: redacted failure categories only.

Unit tests always run; the real-worker tests need wasmtime 51.0.0 and the explicitly
installed pinned asset (tools.install_pdf_wasm) and are skipped otherwise.
"""
import errno
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from desmou.api import pdf_preview
from desmou.api.pdf_preview import RenderFailure, describe_failure, parse_record, render
from desmou.api.pdf_process import RenderCancelled, RenderTimeout

API = Path(pdf_preview.__file__).parent
WORKER = API / 'pdf_wasm_worker.py'
spec = importlib.util.spec_from_file_location('desmou_test_wasm_worker', WORKER)
worker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(worker)  # defines functions only; main() runs under __main__


def portable_available():
    try:
        import importlib.metadata
        return importlib.metadata.version('wasmtime') == '51.0.0' and (API / 'pdfium.wasm').is_file()
    except Exception:
        return False


class Records(unittest.TestCase):
    def test_parse_accepts_only_the_redacted_shape(self):
        good = {'stage': 'guest', 'error': 'Trap', 'trap': 'OUT_OF_FUEL'}
        self.assertEqual(parse_record(json.dumps(good).encode()), good)
        self.assertEqual(parse_record(b'{"stage":"input","error":"OSError","errno":"ENOMEM","winerror":1455}'),
                         {'stage': 'input', 'error': 'OSError', 'errno': 'ENOMEM', 'winerror': 1455})
        self.assertIsNone(parse_record(b''))
        for bad in (b'not json', '{"stage":"guest","error":"Trap","x":"κ"}'.encode(),
                    b'{"stage":"guest","error":"Trap","message":"C:/secret/path"}',
                    b'{"stage":"elsewhere","error":"Trap"}', b'{"stage":"guest","error":"Secret"}',
                    b'{"stage":"guest","error":"ValueError","reason":"Has Text"}',
                    b'{"stage":"guest","error":"OSError","winerror":-1}', b'[1,2]', b'{"stage":"guest"}'):
            self.assertEqual(parse_record(bad), {'record': 'invalid'}, bad)

    def test_worker_record_has_no_exception_text(self):
        self.assertEqual(worker.record(ValueError('PDF rejected'), 'guest'),
                         {'stage': 'guest', 'error': 'ValueError', 'reason': 'pdf_rejected'})
        secret = worker.record(ValueError('D:/synthetic/private-notes.pdf'), 'guest')
        self.assertEqual(secret, {'stage': 'guest', 'error': 'ValueError'})
        self.assertNotIn('private', json.dumps(secret))
        self.assertEqual(worker.record(OSError(errno.ENOMEM, 'detail /tmp/x'), 'input'),
                         {'stage': 'input', 'error': 'OSError', 'errno': 'ENOMEM'})

        class Code:
            name = 'OUT_OF_FUEL'

        class Trap(Exception):
            trap_code = Code()
        self.assertEqual(worker.record(Trap('wasm backtrace ...'), 'guest'), {'stage': 'guest', 'error': 'Trap', 'trap': 'OUT_OF_FUEL'})
        self.assertEqual(worker.record(KeyboardInterrupt.__base__('x'), 'guest')['error'], 'other')
        for reason in worker.REASONS.values():  # every slug passes the parent's validation
            self.assertEqual(parse_record(json.dumps({'stage': 'guest', 'error': 'ValueError', 'reason': reason}).encode())['reason'], reason)

    def test_stage_follows_the_timing_markers(self):
        progress = worker.Progress()
        self.assertEqual(progress.current(), 'runtime')
        progress.stage = 'input'
        self.assertEqual(progress.current(), 'input')
        progress.profile = {}
        self.assertEqual(progress.current(), 'artifact')
        progress.profile.update(artifact_check_ms=1, import_ms=1)
        self.assertEqual(progress.current(), 'engine')
        progress.profile.update(engine_compile_ms=1, link_instantiate_ms=1)
        self.assertEqual(progress.current(), 'guest')
        progress.profile.update(guest_render_ms=1, png_encode_ms=1)
        self.assertEqual(progress.current(), 'output')

    def test_describe_failure_categories(self):
        self.assertEqual(describe_failure(RenderCancelled('x'))['category'], 'cancelled')
        self.assertEqual(describe_failure(RenderTimeout('x'))['category'], 'timeout')
        self.assertEqual(describe_failure(RenderFailure('x', {'category': 'worker_exit', 'returncode': 1, 'worker': None})),
                         {'category': 'worker_exit', 'returncode': 1, 'worker': None})
        self.assertEqual(describe_failure(FileNotFoundError(errno.ENOENT, 'no /secret'))['errno'], 'ENOENT')
        self.assertEqual(describe_failure(ValueError('x')), {'category': 'other'})

    def test_server_counts_redacted_failure_keys(self):
        import tempfile
        from desmou.api.server import Server
        with tempfile.TemporaryDirectory() as root:
            server = Server(Path(root))
            try:
                server.note_pdf_failure({'category': 'worker_exit', 'returncode': 1,
                                         'worker': {'stage': 'guest', 'error': 'Trap', 'trap': 'OUT_OF_FUEL'}})
                server.note_pdf_failure(describe_failure(RenderTimeout('x')))
                server.note_pdf_failure(describe_failure(RenderTimeout('x')))
                for n in range(40):  # bounded: unknown keys beyond 32 count as 'other'
                    server.note_pdf_failure({'category': 'worker_exit', 'returncode': 1000 + n, 'worker': None})
                self.assertEqual(server.pdf_failures['worker_exit rc=1 guest/Trap trap=OUT_OF_FUEL'], 1)
                self.assertEqual(server.pdf_failures['timeout'], 2)
                self.assertEqual(len(server.pdf_failures), 33)
                self.assertEqual(server.pdf_failures['other'], 10)
                self.assertEqual(server.shed_connections, 0)
            finally:
                server.server_close()

    def test_override_never_selects_native_parsing(self):
        with self.assertRaises(ValueError):
            render(b'%PDF-1.4\n', 1, 100, portable=False)


@unittest.skipUnless(portable_available(), 'wasmtime 51.0.0 and the installed pinned asset are required')
class RealWorker(unittest.TestCase):
    CORRUPT = b'%PDF-1.4\n% synthetic, deliberately not a valid document\n' + b'0' * 64

    def run_worker(self, diagnostics):
        env = {k: os.environ[k] for k in ('SYSTEMROOT', 'WINDIR') if k in os.environ}
        env['PYTHONUTF8'] = '1'
        if diagnostics:
            env['DESMOU_PDF_DIAGNOSTICS'] = '1'
        return subprocess.run([sys.executable, '-I', str(WORKER), '1', '100'], input=self.CORRUPT,
                              capture_output=True, env=env, timeout=120)

    def test_silent_by_default_redacted_record_in_diagnostic_mode(self):
        quiet = self.run_worker(False)
        self.assertEqual((quiet.returncode, quiet.stdout, quiet.stderr), (1, b'', b''))
        loud = self.run_worker(True)
        self.assertEqual((loud.returncode, loud.stdout), (1, b''))
        self.assertEqual(parse_record(loud.stderr.strip()), {'stage': 'guest', 'error': 'ValueError', 'reason': 'pdf_rejected'})

    def test_render_failure_carries_the_category(self):
        from desmou.api.pdf_compile_cache import CompiledPDF
        cache = CompiledPDF()
        with self.assertRaises(RenderFailure) as caught:
            render(self.CORRUPT, 1, 100, compiled_cache=cache, diagnostics=True, portable=True)
        self.assertEqual(str(caught.exception), 'PDF renderer unavailable or rejected document')
        self.assertEqual(caught.exception.diagnostic, {'category': 'worker_exit', 'returncode': 1,
                                                       'worker': {'stage': 'guest', 'error': 'ValueError', 'reason': 'pdf_rejected'}})
        with self.assertRaises(RenderFailure) as plain:  # default: no record, same category
            render(self.CORRUPT, 1, 100, compiled_cache=cache, diagnostics=False, portable=True)
        self.assertEqual(plain.exception.diagnostic, {'category': 'worker_exit', 'returncode': 1, 'worker': None})


if __name__ == '__main__':
    unittest.main()
