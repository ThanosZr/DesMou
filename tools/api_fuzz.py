"""Developer-only adversarial check of DesMou's local HTTP routes (checks per piece, USER D093, D157).

Not part of DesMou or its CI. Two steps:

  python -m tools.api_fuzz record --out corpus.jsonl [--e2e search_e2e workflow_e2e ...]
      runs the unit tests (and, if named, browser checks) in this process with a wrapper on
      desmou.api.server.Handler.do_POST that keeps every request body and its status;
  python -m tools.api_fuzz run --corpus corpus.jsonl [--iterations 6000] [--seed 11] [--out r.json]
      starts the real Server on a throw-away data folder with every connection refused except to
      the server's own port (proxies cleared) and every opener stubbed, then sends mutated recorded
      bodies (a value of another type, a key removed or added, long or odd strings, names with ..,
      NUL, CON; raw malformed bodies; lying Content-Length; octet-stream routes with odd names and
      contents) to every route.

A defect is a request whose exception escapes the handler (server.handle_error: the connection
closes unanswered), a 5xx other than 503 and a 502 with a reason, no answer (except to a body
shorter than its Content-Length, or an oversize body refused before it was read), a request
slower than SLOW seconds, the process growing by more than 150 MiB in one request, the session
secret in a reply, or a file written outside the data folder. Strings made by the mutation are
capped at 1 MiB, so the harness itself never runs out of memory (it did without the cap).
"""
import argparse
import http.client
import io
import json
import os
import random
import re
import socket
import struct
import sys
import tempfile
import threading
import time
import traceback
import zlib
from pathlib import Path
from urllib.parse import urlsplit

SLOW = 10.0


ALLOWED_PORTS = set()


def refuse_network():
    for k in ('HTTPS_PROXY', 'https_proxy', 'HTTP_PROXY', 'http_proxy', 'ALL_PROXY', 'all_proxy'):
        os.environ.pop(k, None)
    real_connect = socket.socket.connect
    real_getaddrinfo = socket.getaddrinfo

    def local(address):  # only DesMou's own server: the session proxy listens on 127.0.0.1 too
        return isinstance(address, tuple) and address[0] in ('127.0.0.1', '::1') and address[1] in ALLOWED_PORTS

    def connect(self, address):
        if self.family in (socket.AF_INET, socket.AF_INET6) and not local(address):
            raise ConnectionRefusedError('fuzz: outbound network refused')
        return real_connect(self, address)

    def getaddrinfo(host, *a, **k):
        if host not in (None, '127.0.0.1', '::1', 'localhost'):
            raise socket.gaierror('fuzz: no outbound name resolution')
        return real_getaddrinfo(host, *a, **k)

    socket.socket.connect = connect
    socket.getaddrinfo = getaddrinfo


def png_bytes(w=4, h=3):
    raw = b''.join(b'\x00' + b'\xff\x00\x00' * w for _ in range(h))
    def chunk(t, d):
        return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(raw)) + chunk(b'IEND', b''))


def pdf_bytes():
    objs = [b'<< /Type /Catalog /Pages 2 0 R >>', b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
            b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 200 200] /Contents 4 0 R >>']
    stream = b'0 0 1 rg 20 20 100 100 re f'
    objs.append(b'<< /Length ' + str(len(stream)).encode() + b' >>\nstream\n' + stream + b'\nendstream')
    out = io.BytesIO(); out.write(b'%PDF-1.4\n'); offs = []
    for i, o in enumerate(objs, 1):
        offs.append(out.tell()); out.write(b'%d 0 obj\n' % i + o + b'\nendobj\n')
    x = out.tell(); out.write(b'xref\n0 %d\n0000000000 65535 f \n' % (len(objs) + 1))
    for o in offs: out.write(b'%010d 00000 n \n' % o)
    out.write(b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(objs) + 1, x))
    return out.getvalue()


STRINGS = ['', 'a', 'x' * 3000, '../../../../etc/passwd', '..', '.', '/', '/etc/passwd', 'C:\\Windows\\win.ini',
           '\\\\server\\share', 'CON', 'nul.txt', 'a\x00b', '\ud800', '\U0001f642', 'Σ\u0301', '\u202eexe.pdf',
           'main.md', 'main.tex', '.desmou/x', 'Θέματα/2024/ΚΑΝ', 'doc-' + '0' * 32, '0' * 64, 'f' * 40, 'x' * 70000,
           'http://127.0.0.1:1/', 'https://evil.example/', 'javascript:alert(1)', 'file:///etc/passwd',
           'MVK1-0000-0000-0000-0000', 'Iv1.0000000000000000', 'ghp_' + 'a' * 36, 'el', 'en', 'xelatex',
           'pdflatex', 'markdown', 'latex', 'a/b', 'a\\b', ' trailing ', 'trailing.', '%2e%2e%2f', '\n\r\t']
NUMBERS = [0, 1, -1, 2, 7, 100, 10000, 10001, 2 ** 31, 2 ** 53 + 1, 2 ** 70, -2 ** 70, True, False]


def pool_value(rng, depth=0):
    r = rng.random()
    if r < 0.40: return rng.choice(STRINGS)
    if r < 0.70: return rng.choice(NUMBERS)
    if r < 0.78: return None
    if depth > 2: return rng.choice(STRINGS)
    if r < 0.88: return [pool_value(rng, depth + 1) for _ in range(rng.choice([0, 1, 2, 5]))]
    return {rng.choice(KEYS): pool_value(rng, depth + 1) for _ in range(rng.choice([0, 1, 3]))}


KEYS = []


def leaves(value, path=()):
    yield path
    if isinstance(value, dict):
        for k, v in value.items(): yield from leaves(v, path + (k,))
    elif isinstance(value, list):
        for i, v in enumerate(value): yield from leaves(v, path + (i,))


def get_at(value, path):
    for p in path: value = value[p]
    return value


def set_at(value, path, new):
    if not path: return new
    get_at(value, path[:-1])[path[-1]] = new
    return value


def mutate(rng, body):
    body = json.loads(json.dumps(body))
    for _ in range(rng.choice([1, 1, 1, 2, 3])):
        paths = list(leaves(body))
        path = rng.choice(paths)
        op = rng.random()
        target = get_at(body, path)
        if op < 0.55:
            body = set_at(body, path, pool_value(rng))
        elif op < 0.70 and path:
            parent = get_at(body, path[:-1])
            if isinstance(parent, dict): parent.pop(path[-1], None)
            else: parent.pop(path[-1])
        elif op < 0.82 and isinstance(target, dict):
            target[rng.choice(KEYS)] = pool_value(rng)
        elif op < 0.90:
            body = set_at(body, path, [target] if rng.random() < 0.5 else {'value': target})
        elif isinstance(target, str):
            body = set_at(body, path, (target * rng.choice([2, 50, 2000]))[:1 << 20] if target else '\x00')  # at most 1 MiB: the harness must not be the one that runs out of memory
        elif isinstance(target, int) and not isinstance(target, bool):
            body = set_at(body, path, rng.choice([target + 1, target - 1, -target, target * 1000, str(target)]))
    return body


RAW_BODIES = [b'', b'{', b'[]', b'"s"', b'1', b'null', b'{"a":1e400}', b'{"a":NaN}', b'{"a":1.5}',
              b'\xff\xfe\x00', b'{"id":1,"id":2}', b'[' * 4000 + b']' * 4000, b'{"a":' * 3000 + b'1' + b'}' * 3000,
              b'{"\\ud800":1}', '{"a":"\u0000"}'.encode()]


class Harness:
    def __init__(self, corpus, seed):
        refuse_network()
        self.base = Path(tempfile.mkdtemp(prefix='desmou-api-fuzz-'))
        self.ws = self.base / 'ws'; self.ws.mkdir()
        (self.base / 'canary').write_text('canary')
        from desmou.api.server import Server, Handler
        self.Handler = Handler
        self.local = threading.local()
        self.defects, self.slow, self.opened = [], [], []
        orig = Handler.do_POST
        harness = self
        def do_POST(handler):
            harness.local.current = (handler.command, handler.path)
            return orig(handler)
        Handler.do_POST = do_POST
        orig_get = Handler.do_GET
        def do_GET(handler):
            harness.local.current = (handler.command, handler.path)
            return orig_get(handler)
        Handler.do_GET = do_GET
        self.server = s = Server(self.ws)
        s.handle_error = self.handle_error
        s.opener = lambda url: self.opened.append(('opener', url))
        s.inbox.revealer = lambda folder: self.opened.append(('reveal', str(folder)))
        s.folders.revealer = lambda folder: self.opened.append(('reveal', str(folder)))
        s.workflow.open_link = lambda url: self.opened.append(('link', url))
        s.workflow.revealer = lambda folder: self.opened.append(('reveal', str(folder)))
        s.workflow.open_window = lambda url, keep: self.opened.append(('window', url))
        s.browser_exe = None
        ALLOWED_PORTS.add(s.server_port)
        threading.Thread(target=s.serve_forever, daemon=True).start()
        self.rng = random.Random(seed)
        self.corpus = []
        for line in open(corpus, encoding='utf-8'):
            e = json.loads(line)
            if e['path'] in ('/api/shutdown', '/api/session-claim', '/api/window-claim', '/api/bootstrap-ready', '/api/bootstrap-failed'):
                continue
            if 'json' in e:
                try: e['body'] = json.loads(e['json'])
                except ValueError: continue
            self.corpus.append(e)
        keys = set()
        for e in self.corpus:
            for p in leaves(e.get('body')):
                keys.update(k for k in p if isinstance(k, str))
        KEYS[:] = sorted(keys) or ['id']
        self.doc_ids = []

    def handle_error(self, request, client_address):
        cur = getattr(self.local, 'current', ('?', '?'))
        self.defects.append({'kind': 'exception', 'route': cur, 'trace': traceback.format_exc()})

    def rss(self):
        with open('/proc/self/statm') as f:
            return int(f.read().split()[1]) * os.sysconf('SC_PAGE_SIZE')

    def send(self, method, path, body=b'', ctype='application/json', extra=None, session=True, length=None):
        s = self.server
        before = self.rss()
        conn = http.client.HTTPConnection('127.0.0.1', s.server_port, timeout=SLOW + 20)
        start = time.monotonic()
        try:
            conn.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
            conn.putheader('Host', s.host)
            conn.putheader('Origin', s.origin)
            if session: conn.putheader('X-DesMou-Session', s.secret)
            if ctype: conn.putheader('Content-Type', ctype)
            for k, v in (extra or {}).items(): conn.putheader(k, v)
            if method == 'POST': conn.putheader('Content-Length', str(len(body) if length is None else length))
            conn.endheaders(body if method == 'POST' else None)
            resp = conn.getresponse()
            data = resp.read()
            status = resp.status
        except (http.client.RemoteDisconnected, ConnectionResetError, BrokenPipeError) as e:
            status, data = 'no-response', repr(e).encode()
        except socket.timeout:
            status, data = 'timeout', b''
        finally:
            conn.close()
        took = time.monotonic() - start
        grown = self.rss() - before
        if grown > 150 * 1024 * 1024:
            self.defects.append({'kind': 'memory+%d MiB' % (grown >> 20), 'route': (method, path), 'body': body[:400].decode('utf-8', 'replace'),
                                 'extra': extra, 'reply': data[:200].decode('utf-8', 'replace'), 'body_len': len(body)})
            print('MEMORY', grown >> 20, 'MiB', method, path, len(body), body[:200], flush=True)
        short = (length is not None and length > len(body)) or (status == 'no-response' and 'Broken pipe' in data.decode('utf-8', 'replace') and len(body) > 16384)  # the client lied, or the server refused an oversize body before reading it
        if (status in ('no-response', 'timeout') and not short) or (isinstance(status, int) and status >= 500 and status not in (503,)):
            self.defects.append({'kind': str(status), 'route': (method, path), 'body': body[:300].decode('utf-8', 'replace'),
                                 'extra': extra, 'reply': data[:300].decode('utf-8', 'replace')})
        if took > SLOW:
            self.slow.append({'route': (method, path), 'took': round(took, 1), 'body': body[:200].decode('utf-8', 'replace')})
        if s.secret.encode() in data:
            self.defects.append({'kind': 'secret-in-reply', 'route': (method, path)})
        return status, data

    def post_json(self, path, value, **kw):
        status, data = self.send('POST', path, json.dumps(value, ensure_ascii=False).encode('utf-8', 'surrogatepass'), **kw)
        try: return status, json.loads(data)
        except ValueError: return status, None

    def seed_state(self):
        made = 0
        for e in self.corpus:
            if e['path'] == '/api/documents/create' and e['status'] == 200 and isinstance(e.get('body'), dict):
                st, reply = self.post_json('/api/documents/create', e['body'])
                if st == 200 and isinstance(reply, dict):
                    doc = reply.get('document', reply)
                    if isinstance(doc, dict) and isinstance(doc.get('id'), str): self.doc_ids.append(doc['id']); made += 1
        for name, data in (('scan.png', png_bytes()), ('exam.pdf', pdf_bytes()), ('notes.txt', 'Σημειώσεις\n'.encode())):
            self.send('POST', '/api/inbox/import', data, 'application/octet-stream', {'X-DesMou-Name': name})
        return made

    def current(self, doc_id):
        st, reply = self.post_json('/api/documents/files', {'id': doc_id})
        return reply if st == 200 and isinstance(reply, dict) else {}

    def substitute(self, body):
        text = json.dumps(body, ensure_ascii=False)
        if self.doc_ids:
            text = re.sub(r'doc-[0-9a-f]{32}', lambda m: self.rng.choice(self.doc_ids), text)
        return json.loads(text)

    def round(self, only=None):
        e = self.rng.choice(self.corpus)
        path = e['path']
        if only and not path.startswith(only): return
        if 'body' not in e:
            self.fuzz_stream(e); return
        r = self.rng.random()
        if r < 0.08:
            self.send('POST', path, self.rng.choice(RAW_BODIES))
        elif r < 0.10:
            self.send('POST', path, b'{}', length=self.rng.choice([10, 999999999, 0]))
        else:
            body = self.substitute(e['body'])
            if isinstance(body, dict) and 'id' in body and isinstance(body['id'], str) and body['id'] in self.doc_ids and self.rng.random() < 0.6:
                cur = self.current(body['id'])
                doc = cur.get('document', cur)
                for key in ('expected', 'base'):
                    if key in body and isinstance(doc, dict) and key == 'expected' and 'revision' in doc: body[key] = doc['revision']
            self.post_json(path, mutate(self.rng, body) if self.rng.random() < 0.9 else body)

    def fuzz_stream(self, e):
        path = e['path']
        headers = dict(e['headers'])
        ctype = headers.pop('Content-Type', 'application/octet-stream')
        for k in list(headers):
            if self.rng.random() < 0.6:
                headers[k] = self.rng.choice(['../../x.pdf', '%2e%2e%2fx', '%zz', 'CON', 'a' * 3000, '%00.pdf', 'x.exe',
                                              '.hidden', 'ok.pdf', '%CE%A3.png', 'doc-' + '0' * 32] + self.doc_ids[:3])
        data = self.rng.choice([b'', pdf_bytes(), png_bytes(), b'MZ\x90\x00' + os.urandom(64), os.urandom(2048), b'%PDF-1.4\n' + os.urandom(512)])
        if self.rng.random() < 0.2: ctype = self.rng.choice(['application/json', 'text/plain', 'application/pdf', 'application/octet-stream'])
        self.send('POST', path, data, ctype, headers)

    def fuzz_claims(self, n):
        """The launch claims (D080) that the corpus rounds skip: odd X-DesMou-Session values on
        /api/session-claim and /api/window-claim, while a launch ticket is outstanding and
        never sent. Each must be refused (400/403/404) without stopping the service (a stop is only
        for the replay of a consumed ticket). Last, the real ticket: one claim, then a replay
        must stop the service (checks per piece part 2, D162)."""
        s, rng = self.server, self.rng
        ticket = s.issue_launch_ticket(ttl=3600)
        def token():
            r = rng.random()
            if r < 0.3: return ''.join(rng.choice('0123456789abcdef') for _ in range(rng.choice([31, 32, 33, 63, 64, 65, 128])))
            if r < 0.4: return ticket.upper()
            if r < 0.5: return ticket[:-1] + ('0' if ticket[-1] != '0' else '1')
            if r < 0.6: return ticket + ' '  # (a leading space is not part of a header value: that is the ticket)
            if r < 0.7: return ticket + '\t'
            if r < 0.8: return bytes(rng.randrange(256) for _ in range(rng.randrange(1, 80)))
            if r < 0.9: return (rng.choice(['é', 'ā', 'ﬀ', '\x00']) * rng.randrange(1, 70))
            return s.secret if rng.random() < 0.5 else ''
        refused = 0
        for _ in range(n):
            path = rng.choice(['/api/session-claim', '/api/window-claim'])
            value = token()
            raw = (value if isinstance(value, bytes) else value.encode('latin-1', 'replace')).replace(b'\r', b'').replace(b'\n', b'')  # http.client refuses line breaks
            headers = {'X-DesMou-Session': raw} if rng.random() < 0.9 else {}
            if rng.random() < 0.1:
                headers = {'X-DesMou-Session': raw, 'x-desmou-session': ticket.encode()}  # a second copy: refused (one())
            body = b'{}' if rng.random() < 0.8 else rng.choice([b'', b'{"a":1}', b'[', b'null'])  # a claim's body is {}
            status, _ = self.send('POST', path, body, extra=headers, session=False)
            if status in (400, 403, 404):  # 404: a body other than {}, or the session itself on window-claim
                refused += 1
            else:
                self.defects.append({'kind': 'claim-%s' % status, 'route': ('POST', path), 'body': repr(raw[:80])})
            if s.stop.is_set() or s.launch_replayed:
                self.defects.append({'kind': 'claim-stopped-service', 'route': ('POST', path), 'body': repr(raw[:80])})
                return {'claims': n, 'refused': refused, 'stopped_early': True}
        kept = len(self.defects)
        status, data = self.send('POST', '/api/session-claim', b'{}', extra={'X-DesMou-Session': ticket.encode()}, session=False)
        self.defects[kept:] = [d for d in self.defects[kept:] if d['kind'] != 'secret-in-reply']  # the one legitimate claim answers the secret
        first = status == 200 and json.loads(data).get('session') == s.secret
        status2, _ = self.send('POST', '/api/session-claim', b'{}', extra={'X-DesMou-Session': ticket.encode()}, session=False)
        replay_stops = status2 == 403 and s.stop.is_set() and s.launch_replayed
        if not (first and replay_stops):
            self.defects.append({'kind': 'claim-ticket', 'route': ('POST', '/api/session-claim'), 'body': 'first=%s replay_stops=%s' % (first, replay_stops)})
        return {'claims': n, 'refused': refused, 'ticket_once': first, 'replay_stops': replay_stops}

    def fuzz_get(self):
        for p in ['/', '/vendor/katex/../../desmou/api/server.py', '/vendor/katex/%2e%2e/%2e%2e/run.py', '/vendor/katex/katex.min.js',
                  '/vendor/katex//etc/passwd', '/api/documents', '/api/organize', '/api/inbox', '/api/attachments', '/api/tex',
                  '/api/jobs/' + '0' * 32, '/api/jobs/../../x', '/api/../api/status', '/web/../run.py', '/%00', '/api/window-self']:
            self.send('GET', p, ctype=None)

    def outside_writes(self):
        found = []
        for p in self.base.rglob('*'):
            if p == self.base / 'canary' or self.ws in p.parents or p == self.ws: continue
            found.append(str(p))
        return found


RECORD_KEEP = ('Content-Type', 'X-DesMou-Name', 'X-DesMou-Document', 'X-DesMou-Doc')


def record(out, e2e):
    """Run the unit tests (and the named browser checks) with every POST body kept."""
    import runpy
    import unittest
    from desmou.api import server as srv
    lock, stream = threading.Lock(), open(out, 'a', encoding='utf-8')
    orig_post, orig_send = srv.Handler.do_POST, srv.Handler.send_response

    def send_response(self, code, message=None):
        self._rec_status = code
        return orig_send(self, code, message)

    def do_POST(self):
        length = self.headers.get('Content-Length')
        body = b''
        if length and length.isdecimal() and int(length) <= 64 * 1024 * 1024:
            body = self.rfile.read(int(length))
            self.rfile = io.BufferedReader(io.BytesIO(body))
        self._rec_status = None
        try:
            return orig_post(self)
        finally:
            entry = {'path': self.path, 'status': self._rec_status,
                     'headers': {k: self.headers.get(k) for k in RECORD_KEEP if self.headers.get(k) is not None}}
            if self.headers.get('Content-Type') == 'application/json':
                entry['json'] = body.decode('utf-8', 'surrogatepass')
            else:
                entry['bytes'] = len(body)
            with lock:
                stream.write(json.dumps(entry, ensure_ascii=False) + '\n')
                stream.flush()
    srv.Handler.do_POST, srv.Handler.send_response = do_POST, send_response
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / 'tests'))
    result = unittest.TextTestRunner(verbosity=0).run(unittest.defaultTestLoader.discover(str(root / 'tests')))
    ok = result.wasSuccessful()
    for name in e2e:
        try:  # a browser check ends with sys.exit; without this the first one ended the recording
            runpy.run_module('tools.' + name, run_name='__main__')
        except SystemExit as end:
            ok = ok and end.code in (None, 0)
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('record'); r.add_argument('--out', required=True); r.add_argument('--e2e', nargs='*', default=[])
    f = sub.add_parser('run'); f.add_argument('--corpus', required=True)
    f.add_argument('--iterations', type=int, default=3000); f.add_argument('--seed', type=int, default=1)
    f.add_argument('--only'); f.add_argument('--out')
    f.add_argument('--claims', type=int, default=0, help='after the rounds: odd launch claims, then the real ticket once and its replay (stops the service)')
    a = ap.parse_args()
    if a.cmd == 'record':
        sys.exit(0 if record(a.out, a.e2e) else 1)
    h = Harness(a.corpus, a.seed)
    made = h.seed_state()
    h.fuzz_get()
    start = time.monotonic()
    for i in range(a.iterations):
        h.round(a.only)
    claims = h.fuzz_claims(a.claims) if a.claims else None
    summary = {'iterations': a.iterations, 'seed': a.seed, 'docs_seeded': made, 'seconds': round(time.monotonic() - start, 1), 'claims': claims,
               'defects': 0, 'slow': h.slow[:20], 'outside_writes': h.outside_writes(),
               'opened': sorted({k for k, _ in h.opened}),
               # where the system browser would have gone: the configured Forum host or a fixed guide address
               'opened_hosts': sorted({urlsplit(u).netloc for k, u in h.opened if k in ('opener', 'link')})}
    by_route = {}
    h.defects = [d for d in h.defects if not (d['kind'] == '502' and '"error"' in (d.get('reply') or ''))]  # a reason for the page (GitHub unreachable here)
    for d in h.defects:
        key = (d['kind'], d['route'][1].split('?')[0], (d.get('trace') or '').strip().splitlines()[-1:] and d['trace'].strip().splitlines()[-1])
        by_route.setdefault(str(key), d)
    summary['distinct'] = list(by_route.values())
    summary['defects'] = len(h.defects)
    text = json.dumps(summary, ensure_ascii=False, indent=1)
    if a.out: Path(a.out).write_text(text, encoding='utf-8')
    print(json.dumps({k: summary[k] for k in ('iterations', 'seed', 'docs_seeded', 'seconds', 'claims', 'defects', 'outside_writes', 'opened', 'opened_hosts')}, ensure_ascii=False))
    if summary['defects'] or summary['outside_writes'] or h.slow:
        exit_code = 1
    else:
        exit_code = 0
    for d in summary['distinct']:
        print('---', d['kind'], d['route'])
        print((d.get('trace') or json.dumps({k: d.get(k) for k in ('body', 'extra', 'reply')}, ensure_ascii=False))[-1500:])

    sys.exit(exit_code)


if __name__ == '__main__':
    main()
