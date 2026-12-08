import os
import socket
import sys
import tempfile
import time
import unittest
from desmou.api.pdf_process import RenderCancelled, disconnected, supervise


class PDFProcess(unittest.TestCase):
    def test_disconnect_does_not_consume_data(self):
        left, right = socket.socketpair()
        with left, right:
            self.assertFalse(disconnected(left))
            right.sendall(b'x')
            self.assertFalse(disconnected(left))
            self.assertEqual(left.recv(1), b'x')
            right.close()
            self.assertTrue(disconnected(left))

    def test_running_child_cancelled_and_reaped(self):
        # Wait for a real child to emit a marker before cancelling it.
        with tempfile.TemporaryFile() as output:
            def cancelled():
                return os.fstat(output.fileno()).st_size > 0
            command = [sys.executable, '-I', '-c',
                       'import time; print("ready", flush=True); time.sleep(30)']
            start = time.monotonic()
            with self.assertRaises(RenderCancelled):
                supervise(command, b'', output, None, cancelled)
            self.assertLess(time.monotonic() - start, 5)

    def test_timeout_and_success(self):
        with tempfile.TemporaryFile() as output:
            command = [sys.executable, '-I', '-c',
                       'import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())']
            self.assertEqual(supervise(command, b'abc', output, None, lambda: False), 0)
            output.seek(0)
            self.assertEqual(output.read(), b'abc')
        with tempfile.TemporaryFile() as output:
            with self.assertRaisesRegex(OSError, 'timed out'):
                supervise([sys.executable, '-I', '-c', 'import time; time.sleep(30)'],
                          b'', output, None, lambda: False, timeout=.2)

    def test_input_larger_than_the_pipe_reaches_a_child_that_starts_late(self):
        # D398: on Python 3.12 `communicate(input=...)` called again after a timeout lost the unwritten rest,
        # so a PDF over the pipe's 64 KiB hung until the deadline when the worker read stdin late.
        data = bytes(range(256)) * 4096  # 1 MiB
        late = ('import sys, time; time.sleep(.3); d = sys.stdin.buffer.read(); '
                'sys.stdout.buffer.write(str(len(d)).encode() + b":" + str(sum(d) % 65521).encode())')
        with tempfile.TemporaryFile() as output:
            start = time.monotonic()
            self.assertEqual(supervise([sys.executable, '-I', '-c', late], data, output, None, lambda: False, timeout=10), 0)
            output.seek(0)
            self.assertEqual(output.read(), ('%d:%d' % (len(data), sum(data) % 65521)).encode())
            self.assertLess(time.monotonic() - start, 8)

    def test_a_child_that_never_reads_does_not_hang_the_writer(self):
        data = b'x' * (4 * 1024 * 1024)
        with tempfile.TemporaryFile() as output:
            self.assertEqual(supervise([sys.executable, '-I', '-c', 'pass'], data, output, None, lambda: False, timeout=10), 0)
        with tempfile.TemporaryFile() as output:
            start = time.monotonic()
            with self.assertRaisesRegex(OSError, 'timed out'):
                supervise([sys.executable, '-I', '-c', 'import time; time.sleep(30)'], data, output, None, lambda: False, timeout=.3)
            self.assertLess(time.monotonic() - start, 5)  # the killed child breaks the pipe, the writer ends

    def test_pre_cancel(self):
        with tempfile.TemporaryFile() as output:
            with self.assertRaises(RenderCancelled):
                supervise(['not-an-executable'], b'', output, None, lambda: True)

