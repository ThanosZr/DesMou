"""Real loopback empty-cache boundary; no network or personal data."""
import http.client
import json
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest
from desmou.api.server import Server


class WorkspaceIntegration(unittest.TestCase):
    def test_cache_api_auth_and_empty(self):
        with tempfile.TemporaryDirectory() as root:
            server = Server(root)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                def request(headers):
                    conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=3)
                    try:
                        conn.request('GET', '/api/catalogue', headers=headers)
                        response = conn.getresponse()
                        return response.status, json.loads(response.read())
                    finally:
                        conn.close()
                self.assertEqual(request({})[0], 403)
                self.assertEqual(request({'X-DesMou-Session':server.secret,'Origin':'https://invalid.example'})[0], 403)
                status, data = request({'X-DesMou-Session':server.secret})
                self.assertEqual(status, 200)
                self.assertIsNone(data['snapshot'])
                self.assertEqual(data['courses'], [])
                self.assertFalse((Path(root)/'private').exists())
            finally:
                server.shutdown(); thread.join(); server.server_close(); server.scheduler.close()

    def test_javascript_contract(self):
        root = Path(__file__).resolve().parents[1]
        subprocess.run(['node', str(root/'tests/test_workspace_js.js')], cwd=root, check=True, timeout=10)


if __name__ == '__main__': unittest.main()
