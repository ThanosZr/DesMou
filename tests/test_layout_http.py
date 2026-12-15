"""Real loopback private layout API acceptance."""
import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path
from desmou.api.server import Server
from desmou.core.docking import CURRENT_ID, default_layout


class LayoutHTTP(unittest.TestCase):
    def test_denial_arrives_before_the_request_body(self):
        # A stale session must get a rejection even if its POST body hasn't arrived.
        with tempfile.TemporaryDirectory() as root:
            server = Server(root)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=2)
                try:
                    conn.putrequest('POST', '/api/workflow/study/page')
                    conn.putheader('Origin', server.origin)
                    conn.putheader('Content-Type', 'application/json')
                    conn.putheader('Content-Length', '65536')
                    conn.endheaders()
                    response = conn.getresponse()
                    self.assertEqual(response.status, 403)
                    self.assertEqual(json.loads(response.read()), {'error': 'request rejected'})
                finally:
                    conn.close()
            finally:
                server.shutdown()
                thread.join()
                server.server_close()
                server.scheduler.close()

    def test_session_origin_validation_and_restart(self):
        with tempfile.TemporaryDirectory() as root:
            def run(first):
                server = Server(root)
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                thread.start()
                try:
                    def req(method='GET', body=None, headers=None):
                        conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=3)
                        try:
                            conn.request(method, '/api/layout', body=body, headers=headers or {})
                            response = conn.getresponse()
                            return response.status, json.loads(response.read())
                        finally:
                            conn.close()
                    auth = {'X-DesMou-Session': server.secret}
                    write = {**auth, 'Origin': server.origin, 'Content-Type': 'application/json'}
                    self.assertEqual(req()[0], 403)
                    self.assertEqual(req(headers={**auth, 'Origin': 'https://invalid.example'})[0], 403)
                    self.assertEqual(req(headers={**auth, 'Host': 'invalid.example'})[0], 403)
                    self.assertEqual(req('POST', '{}', {**auth, 'Content-Type': 'application/json'})[0], 403)
                    self.assertEqual(req('POST', '{"id":1,"id":2}', write)[0], 400)
                    status, current = req(headers=auth)
                    self.assertEqual(status, 200)
                    if first:
                        self.assertEqual(current['status'], 'default')
                        layout = default_layout()
                        layout['split'] = 67
                        body = json.dumps({'id': CURRENT_ID, 'expected': None, 'value': layout})
                        self.assertEqual(req('POST', body, write)[0], 200)
                        self.assertEqual(req('POST', body, write)[0], 409)
                    else:
                        self.assertEqual(current['current']['split'], 67)
                        self.assertEqual(current['status'], 'saved')
                    self.assertFalse((Path(root) / 'cache').exists())
                finally:
                    server.shutdown()
                    thread.join()
                    server.server_close()
                    server.scheduler.close()
            run(True)
            run(False)


if __name__ == '__main__':
    unittest.main()
