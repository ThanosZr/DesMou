"""D201: the routes with the account's default data root, as a normal launch makes them.

`launch()` builds `Server(None)`; every other test passes an explicit folder, which hid that
the course folders called `PublicCache(None)` (`Path(None)`, a 400 for "Course folder"). Here
the default root is moved into a temporary folder through the environment that
`desmou.library.default_root` reads on each system (LOCALAPPDATA, HOME, XDG_DATA_HOME)."""
import http.client
import json
import os
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch


class DefaultRoot(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        base = Path(self.temp.name).resolve()
        self.env = patch.dict(os.environ, {'LOCALAPPDATA': str(base), 'HOME': str(base), 'USERPROFILE': str(base),
                                           'XDG_DATA_HOME': str(base)})
        self.env.start()
        from desmou.library import default_root
        self.root = default_root()
        self.assertTrue(str(self.root).startswith(str(base)), self.root)
        self.root.mkdir(parents=True)
        from tools.synthetic_cache import seed
        self.refs = seed(self.root)
        from desmou.api.server import Server
        self.server = Server(None)  # as launch() makes it
        self.opened = []
        self.server.inbox.revealer = self.opened.append
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()
        self.server.scheduler.close()
        self.env.stop()
        self.temp.cleanup()

    def call(self, method, path, body=None):
        host, port = self.server.server_address[:2]
        c = http.client.HTTPConnection(host, port, timeout=20)
        headers = {'X-DesMou-Session': self.server.secret, 'Host': '%s:%d' % (host, port), 'Origin': self.server.origin}
        if body is not None:
            headers['Content-Type'] = 'application/json'
        c.request(method, path, None if body is None else json.dumps(body).encode(), headers)
        r = c.getresponse()
        data = r.read()
        c.close()
        return r.status, (json.loads(data) if data and r.status == 200 else None)

    def test_course_folder_and_other_routes(self):
        status, catalogue = self.call('GET', '/api/catalogue')
        self.assertEqual(status, 200)
        course = next(a['course_id'] for a in catalogue['artifacts'] if a['path'] == self.refs[0]['path'])
        status, report = self.call('POST', '/api/course-folders/open', {'course': course})
        self.assertEqual(status, 200)
        self.assertEqual(self.opened, [Path(report['opened'])])
        self.assertTrue(Path(report['opened']).is_relative_to(self.root / 'Μαθήματα'))
        self.assertEqual(self.call('POST', '/api/course-folders/open', {'course': None})[0], 200)
        self.assertEqual(self.call('POST', '/api/course-folders/build', {'course': None})[0], 200)
        self.assertEqual(self.call('POST', '/api/course-folders/open', {'course': course, 'file': self.refs[0]['path']})[0], 200)
        for path in ('/api/organize', '/api/documents', '/api/inbox', '/api/attachments'):
            with self.subTest(path=path):
                self.assertEqual(self.call('GET', path)[0], 200)
        self.assertEqual(self.call('POST', '/api/chat/state', {})[0], 200)
        status, state = self.call('POST', '/api/chat/op', {'kind': 'profile.set', 'body': {'name': 'Νέο Όνομα', 'color': '#4f46e5'}})
        self.assertEqual(status, 200)
        self.assertEqual(state['state']['me']['name'], 'Νέο Όνομα')


if __name__ == '__main__':
    unittest.main()
