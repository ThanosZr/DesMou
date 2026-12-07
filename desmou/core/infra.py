"""DesMou's infrastructure, found or not (track G, G0; USER D322).

What needs a server (first the grade statistics of D320) runs as DesMou's own service on the
School's machine (``python -m desmou.infra``). A person's DesMou looks for it at the address set in
Settings → «Υποδομή» (empty by default) or in ``DESMOU_INFRA_URL``; without one, or when it cannot
be reached, every feature that needs it says «Δεν βρέθηκε υποδομή» and everything else works.

Only that address is contacted, by the Python backend (the page never is), with no personal data:
GET ``/.well-known/desmou-infra.json`` (its name, version and services) and, for a course page's
statistics, GET ``/grades/v1/courses/<n>.json``. HTTPS, or plain HTTP to this computer only (a local
test infrastructure); no redirect is followed; short timeouts; size limits. A course file read once
is kept in the cache folder and shown offline, marked as such.
"""
import hashlib
import json
import os
import re
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

from desmou import legacy
from desmou.core import gradestats
from desmou.portable import pairs, reject

FORMAT = 'desmou-infra-v1'
FORMATS = (FORMAT, legacy.PREV_INFRA_FORMAT)  # an infrastructure that still runs the earlier version reads the same
WELL_KNOWN = '/.well-known/desmou-infra.json'
WELL_KNOWNS = (WELL_KNOWN, legacy.PREV_WELL_KNOWN)  # tried in this order
ENV = 'DESMOU_INFRA_URL'
SERVICES = ('grades',)  # the services this DesMou knows; others an infrastructure lists are ignored
STATUS_TTL = 60.0
TIMEOUT = 4.0
MAX_WELL_KNOWN = 64 * 1024
MAX_COURSE = 2 * 1024 * 1024
HOST = re.compile(r'(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}')
LOOPBACK = ('127.0.0.1', 'localhost', '::1')
PATH = re.compile(r'/(?:[A-Za-z0-9._~-]+/)*')


def valid_base(url):
    """An infrastructure's address: https to a named host, or http to this computer (tests, a local
    infrastructure); a port if explicit, an optional path, no credentials, query or fragment."""
    if type(url) is not str or not url or len(url) > 300 or any(c.isspace() for c in url):
        return False
    try:
        p = urlsplit(url)
        port = p.port
    except ValueError:
        return False
    if p.username or p.password or p.query or p.fragment or '#' in url or '?' in url:
        return False
    host = p.hostname or ''
    if p.scheme == 'https':
        ok = HOST.fullmatch(host) is not None or host in LOOPBACK
    elif p.scheme == 'http':
        ok = host in LOOPBACK and port is not None
    else:
        return False
    if p.path not in ('', '/') and (PATH.fullmatch(p.path if p.path.endswith('/') else p.path + '/') is None or {'.', '..'} & set(p.path.split('/'))):
        return False
    return ok


def base_url(setting, env=None):
    """The address in use: the person's setting, else the environment's, else none."""
    env = os.environ if env is None else env
    for candidate in (setting, env.get(ENV, '')):
        if candidate:
            return candidate.rstrip('/') if valid_base(candidate) else None
    return ''


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, 'redirect refused', headers, fp)


def _opener(url):
    # No proxy for this computer's own address; the system's proxy settings for the others.
    if (urlsplit(url).hostname or '') in LOOPBACK:
        return urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
    return urllib.request.build_opener(_NoRedirect())


def _read(url, limit, etag=None, opener=None):
    """GET with a timeout and a size limit; (status, bytes, etag)."""
    req = urllib.request.Request(url, headers={'Accept': 'application/json', 'User-Agent': 'DesMou'})
    if etag:
        req.add_header('If-None-Match', etag)
    try:
        with (opener or _opener(url)).open(req, timeout=TIMEOUT) as r:
            raw = r.read(limit + 1)
            if len(raw) > limit:
                raise ValueError('too large')
            return r.status, raw, r.headers.get('ETag')
    except urllib.error.HTTPError as e:
        if e.code == 304:
            return 304, b'', etag
        raise


def _json(raw):
    value = json.loads(raw.decode('utf-8'), object_pairs_hook=pairs, parse_constant=reject)
    if type(value) is not dict:
        raise ValueError('not an object')
    return value


def parse_well_known(value):
    """The infrastructure's own description, reduced to what this DesMou knows."""
    if value.get('format') not in FORMATS:
        raise ValueError('unknown format')
    name, version, services = value.get('name'), value.get('version'), value.get('services')
    if not (type(name) is str and 0 < len(name) <= 80 and type(version) is str and 0 < len(version) <= 40 and type(services) is dict):
        raise ValueError('invalid infrastructure')
    known = {}
    for key in SERVICES:
        s = services.get(key)
        if s is None:
            continue
        if not (type(s) is dict and type(s.get('path')) is str and PATH.fullmatch(s['path']) and s.get('format') in gradestats.FORMATS):
            raise ValueError('invalid service')
        known[key] = {'path': s['path'], 'format': s['format']}
    return {'name': name, 'version': version, 'services': known}


class Infra:
    """The infrastructure as this DesMou sees it; thread-safe, one check at a time."""

    def __init__(self, setting, cache_dir=None, env=None, opener=None, clock=time.monotonic):
        self._setting = setting  # a callable: the address in the person's settings ('' when unset)
        self._cache = Path(cache_dir) / 'infra' if cache_dir else None
        self._env, self._opener, self._clock = env, opener, clock
        self._lock = threading.Lock()
        self._status, self._checked, self._for = None, 0.0, None

    def base(self):
        try:
            setting = self._setting() or ''
        except Exception:
            setting = ''
        return base_url(setting, self._env)

    def status(self, fresh=False):
        base = self.base()
        if not base:
            return {'state': 'not-configured' if base == '' else 'invalid-address', 'url': ''}
        with self._lock:
            if not fresh and self._status and self._for == base and self._clock() - self._checked < STATUS_TTL:
                return self._status
            try:
                for address in WELL_KNOWNS:
                    try:
                        code, raw, _ = _read(base + address, MAX_WELL_KNOWN, opener=self._opener)
                    except urllib.error.HTTPError:
                        if address == WELL_KNOWNS[-1]:
                            raise
                        continue  # the infrastructure still runs the earlier version: its address is tried next
                    if code == 200:
                        break
                else:
                    raise ValueError('unexpected status')
                info = parse_well_known(_json(raw))
                result = {'state': 'found', 'url': base, **info}
            except ValueError:
                result = {'state': 'invalid', 'url': base}
            except (OSError, urllib.error.URLError):
                result = {'state': 'unreachable', 'url': base}
            self._status, self._checked, self._for = result, self._clock(), base
            return result

    def _cached(self, number):
        if not self._cache:
            return None
        try:
            entry = json.loads((self._cache / 'grades' / (number + '.json')).read_text('utf-8'))
            return entry if type(entry) is dict and type(entry.get('value')) is dict else None
        except (OSError, ValueError):
            return None

    def _keep(self, number, value, etag, fetched):
        if not self._cache:
            return
        folder = self._cache / 'grades'
        folder.mkdir(parents=True, exist_ok=True)
        tmp = folder / (number + '.json.tmp')
        tmp.write_text(json.dumps({'value': value, 'etag': etag, 'fetched': fetched}, ensure_ascii=False), 'utf-8')
        os.replace(tmp, folder / (number + '.json'))

    def grades(self, course_id):
        """The statistics of a course: from the infrastructure, else the copy read before (offline)."""
        number = gradestats.course_number(course_id)
        if number is None:
            raise ValueError('invalid course')
        status = self.status()
        cached = self._cached(number)
        def from_cache(state):
            if cached:
                try:
                    return {'state': state, 'offline': True, 'fetched': cached.get('fetched'), **gradestats.course_stats(cached['value'])}
                except ValueError:
                    pass
            return {'state': state, 'offline': False, 'course': number, 'exams': []}
        if status['state'] != 'found':
            return from_cache(status['state'])
        service = status['services'].get('grades')
        if not service:
            return from_cache('no-service')
        url = status['url'] + service['path'] + 'courses/' + number + '.json'
        try:
            code, raw, etag = _read(url, MAX_COURSE, etag=(cached or {}).get('etag'), opener=self._opener)
            if code == 304 and cached:
                value, fetched = cached['value'], time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
                self._keep(number, value, cached.get('etag'), fetched)
            elif code == 200:
                value, fetched = gradestats.validate(_json(raw)), time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())
                if value['course'] != number:
                    raise ValueError('another course')
                self._keep(number, value, etag or '"' + hashlib.sha256(raw).hexdigest() + '"', fetched)
            else:
                raise ValueError('unexpected status')
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return {'state': 'found', 'offline': False, 'course': number, 'exams': [], 'none': True}
            return from_cache('unreachable')
        except ValueError:
            return from_cache('invalid')
        except (OSError, urllib.error.URLError):
            return from_cache('unreachable')
        return {'state': 'found', 'offline': False, 'fetched': fetched, **gradestats.course_stats(value)}
