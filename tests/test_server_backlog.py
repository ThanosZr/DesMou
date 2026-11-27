"""Loopback server accepts a burst of new connections while its accept loop is busy.

Each reply closes its connection, so concurrent browser requests arrive as a burst of
connections. With the socketserver default backlog (5) the extra connections are refused
on Windows and delayed by SYN retries elsewhere; this test fails with that default.
"""
import socket
import tempfile
import time
import unittest
from pathlib import Path

from desmou.api.server import Server

BURST = 32  # more than a window load plus rasters from two Chromium socket groups


class Backlog(unittest.TestCase):
    def test_burst_of_connections_is_queued_not_refused(self):
        self.assertGreaterEqual(Server.request_queue_size, BURST)
        with tempfile.TemporaryDirectory() as root:
            server = Server(Path(root))  # listening; nothing accepts during the burst
            sockets, connected, started = [], 0, time.perf_counter()
            try:
                for _ in range(BURST):
                    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    s.settimeout(2)
                    sockets.append(s)
                    try:
                        s.connect(('127.0.0.1', server.server_port))
                        connected += 1
                    except OSError:
                        pass
                elapsed = time.perf_counter() - started
            finally:
                for s in sockets:
                    s.close()
                server.server_close()
        self.assertEqual(connected, BURST)
        self.assertLess(elapsed, 2, 'connections waited for SYN retries')


if __name__ == '__main__':
    unittest.main()
