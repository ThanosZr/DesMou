"""Modes and external dispatch. Never contacts GitHub or launches a browser."""
import http.client
import json
import tempfile
import unittest

from desmou.api.forum_window import DiscordWindow
from desmou.workflow.auth import Credentials, MemoryStore
from tools.browser_e2e import running_server


def post(server, path, body=None):
    connection = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
    try:
        connection.request('POST', path, body=json.dumps(body or {}), headers={
            'Origin': server.origin, 'Content-Type': 'application/json', 'X-DesMou-Session': server.secret})
        response = connection.getresponse()
        data = response.read()
        return response.status, json.loads(data) if response.status == 200 else None
    finally:
        connection.close()


class BrowserAccess(unittest.TestCase):
    def test_demo_cannot_start_login_or_accept_tokens(self):
        with tempfile.TemporaryDirectory() as root, running_server(root) as s:
            s.solutions_reader(demo=True)
            self.assertTrue(post(s, '/api/github/status')[1]['demo'])
            self.assertIn(b'data-demo="true"', s.document_for(s.assets['/'][0]))
            for path in ('login/start', 'login/state', 'token', 'config', 'open'):
                self.assertEqual(post(s, '/api/github/' + path)[0], 403)
            self.assertIsNone(s.workflow.login)

    def test_open_failure_and_retry_use_only_the_fixed_pages(self):
        with tempfile.TemporaryDirectory() as root, running_server(root) as s:
            s.workflow.credentials = Credentials(MemoryStore())
            self.assertFalse(post(s, '/api/github/status')[1]['demo'])
            requests = [('/api/discord/open', {'keep': False}), ('/api/github/open', {'what': 'device'})]
            s.opener = lambda url: False
            for path, body in requests:
                self.assertEqual(post(s, path, body)[0], 503)
            opened = []
            s.opener = opened.append
            for path, body in requests:
                self.assertEqual(post(s, path, body)[1]['where'], 'browser')
            self.assertEqual(opened, [DiscordWindow.URL, 'https://github.com/login/device'])

    def test_web_search_assets_without_account_in_reader(self):
        with tempfile.TemporaryDirectory() as root, running_server(root, solutions=True) as s:
            self.assertIn('/online.js', s.assets)
            self.assertIn('/online.css', s.assets)
            self.assertIn(b'id="web"', s.assets['/solutions.html'][0])
            self.assertEqual(post(s, '/api/github/login/start')[0], 403)
