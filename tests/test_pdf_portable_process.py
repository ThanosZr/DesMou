"""Cross-platform supervisor regression; no external assets required."""
import sys
import tempfile
import time
import unittest
from desmou.api.pdf_process import RenderCancelled, supervise


class PortableProcess(unittest.TestCase):
    def test_large_input_and_output(self):
        data = b'x' * (2 * 1024 * 1024)
        with tempfile.TemporaryFile() as out:
            self.assertEqual(supervise([sys.executable, '-I', '-c',
                'import sys; sys.stdout.buffer.write(sys.stdin.buffer.read())'],
                data, out, None, lambda: False, buffered_input=True), 0)
            out.seek(0)
            self.assertEqual(out.read(), data)

    def test_cancel_with_unread_large_input(self):
        start = time.monotonic()
        with tempfile.TemporaryFile() as out:
            with self.assertRaises(RenderCancelled):
                supervise([sys.executable, '-I', '-c', 'import time; time.sleep(30)'],
                    b'x' * (4 * 1024 * 1024), out, None,
                    lambda: time.monotonic()-start > .2, buffered_input=True)
        self.assertLess(time.monotonic()-start, 5)


if __name__ == '__main__': unittest.main()
