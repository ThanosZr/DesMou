"""Real authenticated loopback HTTP and SQLite, no public network calls."""
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest

from desmou.api.server import Server


class PlannerHTTPTests(unittest.TestCase):
    def test_private_boundary_conflict_and_restart(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'local'
            for phase in range(2):
                s = Server(root)
                thread = threading.Thread(target=s.serve_forever, daemon=True)
                thread.start()
                try:
                    def request(method, body=None, auth=True, origin=True, raw=False):
                        conn = http.client.HTTPConnection('127.0.0.1', s.server_port, timeout=3)
                        headers = {}
                        if auth:
                            headers['X-DesMou-Session'] = s.secret
                        if origin:
                            headers['Origin'] = s.origin
                        if body is not None:
                            headers['Content-Type'] = 'application/json'
                            body = body if raw else json.dumps(body)
                        try:
                            conn.request(method, '/api/planner', body, headers)
                            r = conn.getresponse()
                            return r.status, json.loads(r.read())
                        finally:
                            conn.close()
                    self.assertEqual(request('GET', auth=False)[0], 403)
                    if phase == 0:
                        self.assertFalse((root / 'private').exists())
                        req = {'kind': 'note', 'action': 'save', 'id': 'note:1', 'expected': None,
                               'value': {'course_id': None, 'text': 'Synthetic note'}}
                        self.assertEqual(request('POST', req, origin=False)[0], 403)
                        self.assertEqual(request('POST', '{"kind":"note","kind":"task"}', raw=True)[0], 400)
                        self.assertEqual(request('POST', req)[0], 200)
                        self.assertEqual(request('POST', req)[0], 409)
                    status, body = request('GET')
                    self.assertEqual(status, 200)
                    self.assertEqual(body['records']['note'][0]['value']['text'], 'Synthetic note')
                    self.assertEqual(body['recommendations'], [])
                    self.assertFalse((root / 'community').exists())
                finally:
                    s.shutdown(); thread.join(); s.server_close(); s.scheduler.close()
