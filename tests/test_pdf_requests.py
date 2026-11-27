import threading
import unittest
from desmou.api.pdf_requests import PDFRequests


class PDFRequestTests(unittest.TestCase):
    def test_active_cancel_and_tombstone(self):
        clock = [0]
        registry = PDFRequests(clock=lambda: clock[0])
        key = 'a'*32
        event = registry.start(key)
        self.assertIsNone(registry.start(key))
        self.assertTrue(registry.cancel(key))
        self.assertTrue(event.is_set())
        registry.finish(key, event)
        self.assertFalse(registry.cancel(key))
        self.assertIsNone(registry.start(key))
        clock[0] = 31
        self.assertFalse(registry.start(key).is_set())

    def test_cancel_before_start_and_capacity(self):
        registry = PDFRequests(capacity=2)
        self.assertFalse(registry.cancel('a'*32))
        self.assertIsNone(registry.start('a'*32))
        event = registry.start('b'*32)
        with self.assertRaises(OverflowError):
            registry.cancel('c'*32)
        with self.assertRaises(OverflowError):
            registry.start('c'*32)
        registry.finish('b'*32, event)
        self.assertIsNotNone(registry.start('c'*32))

    def test_validation(self):
        registry = PDFRequests()
        for key in (None, 1, 'a'*31, 'A'*32, 'a'*32+'\n'):
            with self.assertRaises(ValueError):
                registry.start(key)
            with self.assertRaises(ValueError):
                registry.cancel(key)

    def test_concurrent_start_cancel(self):
        registry = PDFRequests()
        for i in range(50):
            key = format(i, '032x')
            barrier = threading.Barrier(2)
            result = []
            def start():
                barrier.wait()
                result.append(registry.start(key))
            thread = threading.Thread(target=start)
            thread.start()
            barrier.wait()
            registry.cancel(key)
            thread.join()
            event = result[0]
            if event is not None:
                self.assertTrue(event.is_set())
                registry.finish(key, event)
            self.assertIsNone(registry.start(key))
