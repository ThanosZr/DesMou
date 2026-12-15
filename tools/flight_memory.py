"""OPT-085. Peak Python allocations for a loopback video response, including the streaming reader."""
import gc
import hashlib
import http.client
from pathlib import Path
import tempfile
import tracemalloc

from tools.browser_e2e import running_server


def run():
    path = '/ocean-drive/media/ibiza-flight.mp4'
    with (Path(__file__).resolve().parents[1] / 'web' / path[1:]).open('rb') as f:
        expected = hashlib.file_digest(f, 'sha256').digest()
    with tempfile.TemporaryDirectory() as tmp, running_server(Path(tmp)) as server:
        for i in range(4):
            gc.collect()
            tracemalloc.start()
            conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=15)
            try:
                conn.request('GET', path, headers={'Range': 'bytes=0-'})
                response = conn.getresponse()
                assert response.status == 206 and response.getheader('Content-Range') == 'bytes 0-9087112/9087113'
                digest = hashlib.sha256()
                while block := response.read(64 * 1024):
                    digest.update(block)
                assert digest.digest() == expected
            finally:
                conn.close()
            peak = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            if i:
                print(peak)


if __name__ == '__main__':
    run()
