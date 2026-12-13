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
from desmou.infra import store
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
        if code != 304:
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
        if self.path == infra.WELL_KNOWN:
            return self._file(self.server.discovery)
        if self.path == '/grades/v1/index.json':
            return self._file(self.server.files['index.json'])
        match = COURSE_PATH.fullmatch(self.path)
        if match:
            raw = self.server.files.get(match.group(1) + '.json')
            if raw is not None:
                return self._file(raw)
        return self._send(404, b'{}')

    do_HEAD = do_GET

    def do_POST(self):
        # Drain a small, declared body before closing. On Windows unread bytes
        # can reset the connection before the client receives the rejection.
        length = self.headers.get('Content-Length', '')
        if length.isascii() and length.isdecimal() and len(length) <= 4 and int(length) <= 4096:
            self.connection.settimeout(2)
            try:
                self.rfile.read(int(length))
            except OSError:
                return
        self._send(501, b'{}')


def make_server(data, host='127.0.0.1', port=8470):
    files = store.snapshot(data)
    discovery = store.dump(well_known(data))
    httpd = ThreadingHTTPServer((host, port), Handler)
    httpd.daemon_threads = True
    httpd.files = files
    httpd.discovery = discovery
    return httpd
