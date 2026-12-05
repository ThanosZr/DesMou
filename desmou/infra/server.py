"""The infrastructure's HTTP service (G2): static, read-only JSON with ETags; nothing else.

GET  /.well-known/desmou-infra.json   the infrastructure's name, version and services
GET  /grades/v1/index.json             the courses with statistics
GET  /grades/v1/courses/<n>.json       one course's statistics
Anything else is 404; only GET and HEAD; no cookies, no query strings, no logging of addresses.
Behind the School's own HTTPS front (a reverse proxy) in production; plain HTTP on loopback for tests.
"""
import hashlib
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from desmou import __version__
from desmou.core import gradestats, infra

COURSE_PATH = re.compile(r'/grades/v1/courses/([0-9]{3,5})\.json')


def well_known(data):
    meta = {}
    p = Path(data) / 'infra.json'
    if p.exists():
        meta = json.loads(p.read_text('utf-8'))
    value = {'format': infra.FORMAT, 'name': str(meta.get('name') or 'DesMou')[:80], 'version': str(meta.get('version') or __version__)[:40],
             'services': {'grades': {'path': '/grades/v1/', 'format': gradestats.FORMAT}}}
    infra.parse_well_known(value)  # the service checks what it publishes as clients will
    return value


class Handler(BaseHTTPRequestHandler):
    server_version = 'DesMou-infra'
    sys_version = ''

    def log_message(self, *args):  # no request log with people's addresses
        pass

    def _send(self, code, raw=b'', etag=None):
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cache-Control', 'public, max-age=300')
        if etag:
            self.send_header('ETag', etag)
        self.send_header('Content-Length', str(len(raw)))
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(raw)

    def _file(self, raw):
        etag = '"' + hashlib.sha256(raw).hexdigest() + '"'
        if self.headers.get('If-None-Match') == etag:
            return self._send(304, etag=etag)
        return self._send(200, raw, etag)

    def do_GET(self):
        data = self.server.data
        try:
            if self.path == infra.WELL_KNOWN:
                return self._file(json.dumps(well_known(data), ensure_ascii=False).encode('utf-8'))
            if self.path == '/grades/v1/index.json':
                p = Path(data) / 'grades' / 'index.json'
                return self._file(p.read_bytes()) if p.exists() else self._send(404, b'{}')
            m = COURSE_PATH.fullmatch(self.path)
            if m:
                p = Path(data) / 'grades' / 'courses' / (m.group(1) + '.json')
                return self._file(p.read_bytes()) if p.exists() else self._send(404, b'{}')
        except (OSError, ValueError):
            return self._send(500, b'{}')
        return self._send(404, b'{}')

    do_HEAD = do_GET


def make_server(data, host='127.0.0.1', port=8470):
    httpd = ThreadingHTTPServer((host, port), Handler)
    httpd.daemon_threads = True
    httpd.data = str(data)
    return httpd
