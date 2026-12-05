"""The chat through the internet: DesMou and the owner's Cloudflare Worker (USER D204, threat
model D205, DESMOU_CHAT.md "Through the internet"). Started only when the person turns it on.

The relay is `relay/desmou-chat/` deployed on the owner's account (D210, by
`.github/workflows/relay-chat-deploy.yml`); its address is built in as DEFAULT_URL, so the option
is offered with nothing to set up. A developer can point DesMou at another deployment, or at the
local stand-in of the tests, with DESMOU_CHAT_RELAY (an empty DEFAULT_URL hides the option). HTTPS only (plain http is accepted for 127.0.0.1 only, for tests).

Every round is `desmou.community.lan.exchange` with push: what this copy lacks is pulled and
checked before it is stored; the person's signed events that the relay lacks are pushed. Nothing
else is ever sent.
"""
import http.client
import json
import os
import threading
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from desmou import __version__, legacy
from desmou.community.lan import MAX_RESPONSE, PeerError, exchange
from desmou.portable import pairs, reject

DEFAULT_URL = legacy.RELAY_URL  # the owner's Worker (D204, deployed D210); the new name's address once deployed (D330)
ENV = 'DESMOU_CHAT_RELAY'
INTERVAL = 20.0
TIMEOUT = 10.0


def relay_url(env=None):
    """The relay's base address (no trailing slash), or None when there is none or it is not
    an https address (http://127.0.0.1:<port> only for tests)."""
    env = os.environ if env is None else env
    value = (env.get(ENV) or DEFAULT_URL or '').strip()
    if not value or len(value) > 200:
        return None
    try:
        parts = urlsplit(value)
        port = parts.port
    except ValueError:
        return None
    if parts.query or parts.fragment or parts.username or parts.password or parts.path not in ('', '/'):
        return None
    if parts.scheme == 'https' and parts.hostname:
        return 'https://' + parts.netloc
    if parts.scheme == 'http' and parts.hostname == '127.0.0.1' and port:
        return 'http://127.0.0.1:%d' % port
    return None


class RelayClient:
    def __init__(self, store, url, interval=INTERVAL, timeout=TIMEOUT):
        self.store, self.url, self.interval, self.timeout = store, url, interval, timeout
        self.stop_event, self.wake_event = threading.Event(), threading.Event()
        self.thread = None
        self.received = self.sent = 0
        self.synced_at = None
        self.error = None

    def start(self):
        self.thread = threading.Thread(target=self._loop, daemon=True, name='desmou-relay')
        self.thread.start()

    def stop(self):
        self.stop_event.set()
        self.wake_event.set()
        if self.thread is not None:
            self.thread.join(timeout=self.timeout + 2)

    def wake(self):
        """Soon after the person writes: the next round now, not in up to 20 s."""
        self.wake_event.set()

    def status(self):
        return {'mode': 'internet', 'on': True, 'host': urlsplit(self.url).hostname, 'received': self.received,
                'sent': self.sent, 'synced_at': self.synced_at, 'error': self.error}

    def _loop(self):
        while not self.stop_event.is_set():
            self.round()
            self.wake_event.wait(self.interval)
            self.wake_event.clear()

    def request(self, method, path, body=None):
        data = None if body is None else json.dumps(body, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        headers = {'Accept': 'application/json', 'User-Agent': 'DesMou/' + __version__}
        if data is not None:
            headers['Content-Type'] = 'application/json'
        with urlopen(Request(self.url + path, data=data, headers=headers, method=method), timeout=self.timeout) as response:
            if response.status != 200 or not (response.headers.get('Content-Type') or '').startswith('application/json'):
                raise PeerError('status %d' % response.status)
            raw = response.read(MAX_RESPONSE + 1)
        if len(raw) > MAX_RESPONSE:
            raise PeerError('response too large')
        try:
            value = json.loads(raw.decode('utf-8'), object_pairs_hook=pairs, parse_float=reject, parse_constant=reject)
        except (ValueError, UnicodeDecodeError, RecursionError):
            raise PeerError('not JSON')
        if type(value) is not dict:
            raise PeerError('not an object')
        return value

    def round(self):
        """One exchange with the relay; the outcome is in status() (never raises)."""
        try:
            added, sent = exchange(lambda name: self.request('GET', '/v1/' + name), self.store,
                                   post=lambda payload: self.request('POST', '/v1/events', payload))
        except HTTPError as error:
            self.error = 'busy' if error.code in (429, 503) else 'refused'
            return None
        except (URLError, OSError, http.client.HTTPException):
            self.error = 'offline'
            return None
        except (PeerError, ValueError):
            self.error = 'protocol'
            return None
        self.received += added
        self.sent += sent
        self.synced_at = int(time.time() * 1000)
        self.error = None
        return added, sent
