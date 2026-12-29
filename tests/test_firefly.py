"""Exercise the public media paths against a real loopback Full server."""
import hashlib
import http.client
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from desmou.api.server import Server, FIREFLY_PARTS, FIREFLY_URL


class Firefly(unittest.TestCase):
    def test_exact_film(self):
        digest = hashlib.sha256()
        for part in FIREFLY_PARTS:
            digest.update(part.read_bytes())
        self.assertEqual(digest.hexdigest(), 'bc95ed3683dd0d15a7c02155db40a28bb5b599362dbcda27144d6ed4392aff5f')

    def test_seek_and_local_opt_in(self):
        with tempfile.TemporaryDirectory() as work, Server(Path(work)) as server:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()

            def get(path, span=None):
                conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                try:
                    conn.request('GET', path, headers={'Range': 'bytes=' + span} if span else {})
                    response = conn.getresponse()
                    return response.status, response.getheader('Content-Range'), response.read()
                finally:
                    conn.close()

            try:
                server.legacy_ibiza = False
                self.assertNotIn(b'data-legacy-ibiza', get('/')[2])
                server.legacy_ibiza = True
                self.assertIn(b'data-legacy-ibiza="on"', get('/')[2])
                self.assertEqual(get(FIREFLY_URL, '4-7'), (206, 'bytes 4-7/90404723', b'ftyp'))
                middle = FIREFLY_PARTS[0].read_bytes()[-3:] + FIREFLY_PARTS[1].read_bytes()[:3]
                self.assertEqual(get(FIREFLY_URL, '8999997-9000002'), (206, 'bytes 8999997-9000002/90404723', middle))
                self.assertEqual(get(FIREFLY_URL, '-8')[2], FIREFLY_PARTS[-1].read_bytes()[-8:])
                self.assertEqual(get(FIREFLY_URL, '90404723-')[0], 416)
                self.assertNotEqual(get(FIREFLY_URL + '.00')[0], 200)
                with patch('desmou.api.server.FIREFLY_PARTS', (Path(work) / 'missing',)):
                    self.assertEqual(get(FIREFLY_URL, '0-1')[0], 404)
            finally:
                server.shutdown()
                thread.join(5)

