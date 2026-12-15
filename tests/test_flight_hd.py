"""D515. No live network, downloads or copyrighted fixtures."""
import hashlib
import http.client
import io
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from desmou.api import flight_http as hd
from tools.browser_e2e import running_server


class Master(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.data = bytes(range(251)) * 2200
        pins = patch.multiple(hd, SIZE=len(self.data), SHA256=hashlib.sha256(self.data).hexdigest())
        pins.start()
        self.addCleanup(pins.stop)

    def test_strict_pin_atomic_replace_and_cache_recheck(self):
        cache = hd.FlightCache(self.root)
        self.assertFalse(cache.installed())
        self.assertTrue(cache.install(io.BytesIO(self.data)))
        self.assertTrue(cache.installed())
        for bad in (self.data[:-1], self.data + b'x', self.data[::-1]):
            with patch.object(cache, 'download', return_value=io.BytesIO(bad)), self.assertRaises(ValueError):
                cache.install()
            self.assertEqual(list(cache.path.parent.iterdir()), [cache.path])
            self.assertEqual(cache.path.read_bytes(), self.data)
        with cache.install_lock:
            self.assertFalse(cache.install(io.BytesIO(self.data)))
            self.assertTrue(cache.installed())
        cache.path.write_bytes(b'changed')
        self.assertFalse(cache.installed())
        cache.path.write_bytes(self.data[::-1])
        self.assertFalse(hd.FlightCache(self.root).installed())

    def test_release_host(self):
        self.assertEqual(hd.URL, 'https://github.com/ThanosZr/DesMou/releases/download/sirtaki-video-v1/DesMou-Sirtaki-Final.mp4')
        for host in ('http://release-assets.githubusercontent.com', 'https://example.org',
                     'https://objects.githubusercontent.com@localhost'):
            with self.assertRaises(ValueError):
                hd.ReleaseRedirect().redirect_request(None, None, 302, '', {}, host)

    def test_authenticated_actions_offline_playback_and_ranges(self):
        with running_server(self.root) as server, patch.object(server.hd_flight, 'download') as fetch:
            def call(path, body=None, auth=True, **headers):
                conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
                try:
                    if auth:
                        headers.update({'Origin': server.origin, 'X-DesMou-Session': server.secret})
                    if body is not None:
                        headers.setdefault('Content-Type', 'application/json')
                    conn.request('GET' if body is None else 'POST', path, body, headers)
                    response = conn.getresponse()
                    return response.status, response.read(), response.getheader('Content-Range')
                finally:
                    conn.close()

            base = '/api/flight-hd'
            url, upload = base + '/install', base + '/import'
            self.assertEqual(call(hd.MEDIA, auth=False)[0], 404)
            self.assertEqual(call(base, auth=False)[0], 403)
            self.assertEqual(call(base)[1], b'{"installed": false}')
            self.assertEqual(call(url, b'{}', False)[0], 403)
            self.assertEqual(call(url, b'{"extra":1}')[0], 400)
            self.assertEqual(call(upload, b'bad', **{'Content-Type': 'video/mp4'})[0], 400)
            fetch.assert_not_called()
            fetch.return_value = io.BytesIO(self.data)
            self.assertEqual(call(url, b'{}')[0], 200)
            fetch.assert_called_once_with()
            self.assertEqual(server.hd_flight.path.read_bytes(), self.data)
            # A range response may reach the client before its handler closes the file.
            # Exercise deletion and local import before any concurrent media readers.
            server.hd_flight.path.unlink()
            self.assertEqual(call(upload, self.data, **{'Content-Type': 'video/mp4'})[0], 200)
            self.assertEqual(call(hd.MEDIA, auth=False)[:2], (200, self.data))
            self.assertEqual(call(hd.MEDIA, Range='bytes=20-49'),
                             (206, self.data[20:50], f'bytes 20-49/{len(self.data)}'))
            self.assertEqual(call(hd.MEDIA, Range='bytes=-7')[1], self.data[-7:])
            self.assertEqual(call(hd.MEDIA, Range='bytes=99-2')[0], 416)
            self.assertEqual(call(hd.MEDIA)[1], self.data)
            fetch.assert_called_once_with()
