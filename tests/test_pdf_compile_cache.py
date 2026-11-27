import threading
import time
import unittest
from unittest.mock import patch

from desmou.api.pdf_compile_cache import CompiledPDF
from desmou.api.pdf_process import RenderCancelled


class CompileCache(unittest.TestCase):
    def test_concurrent_requests_compile_once(self):
        cache = CompiledPDF()
        values = []
        def fake(command, data, output, *args, **kwargs):
            self.assertEqual(data, b'')
            self.assertEqual(command[-1], 'compile')
            time.sleep(.05)
            output.write(b'trusted synthetic result')
            return 0
        def get():
            values.append(cache.get('worker.py', {}, lambda: False, time.monotonic()+2))
        with patch('desmou.api.pdf_compile_cache.supervise', side_effect=fake) as run:
            threads = [threading.Thread(target=get) for _ in range(2)]
            for t in threads: t.start()
            for t in threads: t.join()
            self.assertEqual(run.call_count, 1)
        self.assertEqual(values, [b'trusted synthetic result']*2)

    def test_failure_and_cancel_do_not_publish(self):
        cache = CompiledPDF()
        with patch('desmou.api.pdf_compile_cache.supervise', return_value=1):
            with self.assertRaises(OSError): cache.get('worker.py', {}, lambda: False, time.monotonic()+2)
        with self.assertRaises(RenderCancelled): cache.get('worker.py', {}, lambda: True, time.monotonic()+2)
        self.assertIsNone(cache._value)
