"""Listen-backlog probe (informational): how the OS treats a burst of new connections.

A loopback DesMou server is created but its accept loop is not run, as when it is busy.
A burst of client connections is opened once with socketserver's default backlog (5)
and once with the server's backlog. Reports per backlog how many connected, how the rest
failed (exception class only: refused on Windows, timeout where SYNs are retried) and
the time taken. Synthetic, loopback only, no request bytes are sent.
"""
import json
import platform
import socket
import tempfile
import time
from pathlib import Path

from desmou.api.server import Server


def burst(backlog, count=32, timeout=1.0):
    previous = Server.request_queue_size
    Server.request_queue_size = backlog
    try:
        with tempfile.TemporaryDirectory() as root:
            server = Server(Path(root))
            sockets, outcomes, started = [], {}, time.perf_counter()
            try:
                for _ in range(count):
                    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    s.settimeout(timeout)
                    sockets.append(s)
                    try:
                        s.connect(('127.0.0.1', server.server_port))
                        key = 'connected'
                    except OSError as error:
                        key = type(error).__name__
                    outcomes[key] = outcomes.get(key, 0) + 1
                elapsed = time.perf_counter() - started
            finally:
                for s in sockets:
                    s.close()
                server.server_close()
    finally:
        Server.request_queue_size = previous
    return {'backlog': backlog, 'burst': count, 'outcomes': outcomes, 'elapsed_s': round(elapsed, 2)}


def main():
    print(json.dumps({'backlog_probe': [burst(5), burst(Server.request_queue_size)], 'platform': platform.platform()}))


if __name__ == '__main__':
    main()
