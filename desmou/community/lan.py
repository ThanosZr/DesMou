"""The chat between DesMou copies on the same local network (USER D200; threat model D202,
DESMOU_CHAT.md "Peer-to-peer on the same network"). Started only when the person turns it on.

Discovery: a UDP beacon of at most 300 bytes every few seconds to the multicast group
239.255.77.77 (TTL 1) and to the IPv4 broadcast address, port 47647. Replication: a separate,
read-only HTTP server on an ephemeral TCP port serves the signed community events
(`GET /desmou-chat/v1/summary`, `/bucket/<xx>`, `/events?ids=`); a copy pulls what it lacks from a
peer whose digest differs. Nothing is pushed into a copy; nothing but signed chat events is
served; every received event is checked (size, canonical JSON, SHA-256 id, signature) before
`ChatAPI.merge` stores it and folds again.

D413/D414 (S1): while the person also has the private exchange on («Ιδιωτικά και posts στο τοπικό δίκτυο», off by default), the same
server answers ``POST /desmou-pm/v1/tags`` and ``/poll`` and the rounds ask them of every live peer (desmou.community.pm_lan): sealed
envelopes only, pull only, and only the mailboxes the asking copy can already name.
"""
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
import re
import secrets
import socket
import sqlite3
import struct
import threading
import time
from urllib.parse import parse_qs, urlsplit

from desmou import legacy
from desmou.community import chat as model
from desmou.community import pm_lan
from desmou.portable import pairs, reject

APP = 'desmou-chat'
VERSION = 1
PORT = 47647
GROUP = '239.255.77.77'
BEACON_EVERY = 5.0
PEER_TTL = 30.0
MAX_PEERS = 32
ROUND_EVERY = 10.0
TIMEOUT = 5.0
MAX_BEACON = 300
MAX_RESPONSE = 2 * 1024 * 1024
BATCH = 64
MAX_ROUND = 2000
MAX_BUCKET_IDS = 8192
BUCKET = re.compile(r'[0-9a-f]{2}')
HEX16 = re.compile(r'[0-9a-f]{16}')
PREFIX = '/desmou-chat/v1/'
# D381: a copy of the version before the rename beacons and answers under the earlier name; it is understood, not spoken (a copy of this
# version beacons under the new name only, so the older copy is pulled from, and pulls from this one after it is updated).
APPS = {APP: PREFIX, legacy.PREV_LAN_APP: legacy.PREV_LAN_PREFIX}


def private_address(host):
    """Loopback, private (RFC 1918, fc00::/7) or link-local: the only peers served (D202)."""
    try:
        ip = ipaddress.ip_address(host.split('%', 1)[0])
    except ValueError:
        return False
    if getattr(ip, 'ipv4_mapped', None):
        ip = ip.ipv4_mapped
    return ip.is_loopback or ip.is_link_local or (ip.is_private and not ip.is_unspecified and not ip.is_multicast)


def beacon(peer, port, events, digest):
    data = json.dumps({'app': APP, 'v': VERSION, 'peer': peer, 'port': port, 'events': events, 'digest': digest},
                      separators=(',', ':'), sort_keys=True).encode('ascii')
    assert len(data) <= MAX_BEACON
    return data


def parse_beacon(data):
    """The beacon's fields, or None for anything that is not exactly a DesMou chat beacon."""
    if len(data) > MAX_BEACON:
        return None
    try:
        value = json.loads(data.decode('ascii'), object_pairs_hook=pairs, parse_float=reject, parse_constant=reject)
    except (ValueError, UnicodeDecodeError, RecursionError):
        return None
    if (type(value) is not dict or set(value) != {'app', 'v', 'peer', 'port', 'events', 'digest'} or value['app'] not in APPS
            or value['v'] != VERSION or type(value['peer']) is not str or not HEX16.fullmatch(value['peer'])
            or type(value['port']) is not int or not 1 <= value['port'] <= 65535
            or type(value['events']) is not int or not 0 <= value['events'] <= model.MAX['events']
            or type(value['digest']) is not str or not HEX16.fullmatch(value['digest'])):
        return None
    return value


class Handler(BaseHTTPRequestHandler):
    server_version = 'DesMou-chat'
    sys_version = ''
    timeout = TIMEOUT

    def log_message(self, *args):
        pass

    def reply(self, status, value=None):
        body = b'' if value is None else json.dumps(value, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Connection', 'close')
        self.end_headers()
        self.wfile.write(body)

    def deny(self, status):
        self.reply(status)

    def do_GET(self):
        # D202: peers on the local network only; never a browser page (every cross-origin
        # fetch carries Origin); a bounded number of requests at a time.
        if not private_address(self.client_address[0]) or self.headers.get('Origin') is not None or len(self.path) > 6000:
            return self.deny(403)
        if not self.server.slots.acquire(blocking=False):
            return self.deny(503)
        try:
            url = urlsplit(self.path)
            path = url.path
            if path.startswith(legacy.PREV_LAN_PREFIX):  # D381: the earlier name's path answers as the new one
                path = PREFIX + path[len(legacy.PREV_LAN_PREFIX):]
            store = self.server.store
            if path == PREFIX + 'summary' and not url.query:
                ids, _, digests = store.shared()
                return self.reply(200, {'events': len(ids), 'buckets': digests})
            if path.startswith(PREFIX + 'bucket/') and not url.query and BUCKET.fullmatch(path[len(PREFIX) + 7:]):
                _, buckets, _ = store.shared()
                return self.reply(200, {'ids': buckets.get(path[len(PREFIX) + 7:], [])[:MAX_BUCKET_IDS]})
            if path == PREFIX + 'events':
                query = parse_qs(url.query, strict_parsing=True)
                ids = query.get('ids', [''])[0].split(',') if set(query) == {'ids'} and len(query['ids']) == 1 else []
                if not 1 <= len(ids) <= BATCH or not all(model.EVENT_ID.fullmatch(i) for i in ids):
                    return self.deny(400)
                raw = store.raw_events(ids)
                return self.reply(200, {'events': {eid: data.decode('utf-8') for eid, data in raw.items()}})
            return self.deny(404)
        except (ValueError, OSError):
            return self.deny(500)
        finally:
            self.server.slots.release()

    def do_POST(self):
        # D413 §4.4: the private exchange; the same gate as the chat's routes (a private address, never a page of a browser).
        if not private_address(self.client_address[0]) or self.headers.get('Origin') is not None or len(self.path) > 200:
            return self.deny(403)
        if self.path not in (pm_lan.PREFIX + 'tags', pm_lan.PREFIX + 'poll'):
            return self.deny(405)
        provider = getattr(self.server.store, 'pm_provider', None)
        if provider is None or not provider.lan_on():
            return self.deny(404)
        if not self.server.pm_limit.allow(self.client_address[0]):
            return self.deny(429)
        if not self.server.slots.acquire(blocking=False):
            return self.deny(503)
        try:
            return pm_lan.serve(self, provider, self.path)
        except (ValueError, TypeError, KeyError, RecursionError):
            return self.deny(400)
        except (OSError, sqlite3.Error):
            return self.deny(500)
        finally:
            self.server.slots.release()

    def do_PUT(self):
        self.deny(405)

    do_DELETE = do_PATCH = do_HEAD = do_OPTIONS = do_PUT


class LanServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False
    request_queue_size = 16

    def __init__(self, store, host):
        self.store = store
        self.slots = threading.BoundedSemaphore(4)
        self.pm_limit = pm_lan.Limiter()
        super().__init__((host, 0), Handler)

    def server_bind(self):
        # No reverse DNS lookup (D197).
        import socketserver
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


class PeerError(Exception):
    """A peer's answer that was not what the protocol allows (the round stops)."""


class LanNode:
    def __init__(self, store, port=PORT, group=GROUP, targets=None, interval=BEACON_EVERY, round_every=ROUND_EVERY,
                 bind_host='0.0.0.0'):
        self.store, self.port, self.group = store, port, group
        self.targets = targets if targets is not None else [(group, port), ('255.255.255.255', port)]
        self.interval, self.round_every, self.bind_host = interval, round_every, bind_host
        self.peer_id = secrets.token_hex(8)
        self.peers = {}  # (ip, tcp port) -> {peer, digest, events, seen, round}
        self.lock = threading.Lock()
        self.stop_event = threading.Event()
        self.threads = []
        self.server = self.receiver = self.sender = None
        self.received = 0
        self.synced_at = None
        self.error = None
        self.wake = threading.Event()
        self.pm_cursors = {}  # peer id -> {'at', 'names'}: where the private exchange stands with each peer (desmou.community.pm_lan)
        self.pm_taken = 0

    # ------------------------------------------------------------------ lifecycle
    def start(self):
        self.server = LanServer(self.store, self.bind_host)
        self.sender = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sender.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        try:
            self.sender.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 1)
            self.sender.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_LOOP, 1)
        except OSError:
            pass
        try:
            self.receiver = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.receiver.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            if hasattr(socket, 'SO_REUSEPORT'):
                try:
                    self.receiver.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
                except OSError:
                    pass
            self.receiver.bind(('', self.port))
            try:
                mreq = struct.pack('4s4s', socket.inet_aton(self.group), socket.inet_aton('0.0.0.0'))
                self.receiver.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
            except OSError:
                pass  # broadcast beacons still arrive
            self.receiver.settimeout(0.5)
        except OSError:
            self.error = 'discovery'
            if self.receiver is not None:
                self.receiver.close()
            self.receiver = None
        for target in (self.server.serve_forever, self._beacons, self._listen, self._rounds):
            if target is self._listen and self.receiver is None:
                continue
            thread = threading.Thread(target=target, daemon=True, name='desmou-lan')
            thread.start()
            self.threads.append(thread)

    def stop(self):
        self.stop_event.set()
        self.wake.set()
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()
        for sock in (self.sender, self.receiver):
            if sock is not None:
                sock.close()
        for thread in self.threads:
            thread.join(timeout=TIMEOUT + 1)

    def status(self):
        now = time.monotonic()
        with self.lock:
            peers = sum(1 for p in self.peers.values() if now - p['seen'] <= PEER_TTL)
        return {'mode': 'lan', 'on': True, 'peers': peers, 'received': self.received,
                'synced_at': self.synced_at, 'error': self.error}

    # ------------------------------------------------------------------ discovery
    def _beacons(self):
        while not self.stop_event.is_set():
            try:
                events, digest = self.store.digest()
                data = beacon(self.peer_id, self.server.server_port, events, digest)
                for target in self.targets:
                    try:
                        self.sender.sendto(data, target)
                    except OSError:
                        pass  # no network now: try again at the next beacon
            except (OSError, ValueError):
                pass
            self.stop_event.wait(self.interval)

    def _listen(self):
        while not self.stop_event.is_set():
            try:
                data, (ip, _) = self.receiver.recvfrom(MAX_BEACON + 1)
            except socket.timeout:
                continue
            except OSError:
                return
            self.seen(ip, parse_beacon(data))

    def seen(self, ip, value):
        """A beacon from `ip` (its parsed fields, or None): the peer table, then a round if due."""
        if value is None or value['peer'] == self.peer_id or not private_address(ip):
            return
        now = time.monotonic()
        with self.lock:
            key = (ip, value['port'])
            known = self.peers.get(key)
            if known is None and len(self.peers) >= MAX_PEERS:
                for k in [k for k, p in self.peers.items() if now - p['seen'] > PEER_TTL]:
                    del self.peers[k]
                if len(self.peers) >= MAX_PEERS:
                    return
            self.peers[key] = {'peer': value['peer'], 'digest': value['digest'], 'events': value['events'], 'seen': now,
                               'round': known['round'] if known else None, 'prefix': APPS[value['app']]}
        self.wake.set()

    # ------------------------------------------------------------------ replication
    def _rounds(self):
        while not self.stop_event.is_set():
            self.wake.wait(self.interval)
            self.wake.clear()
            if self.stop_event.is_set():
                return
            for key in self.due():
                if self.stop_event.is_set():
                    return
                try:
                    self.pull(*key)
                except (OSError, PeerError, ValueError, http.client.HTTPException):
                    pass  # a peer that went away or answered badly: the next beacon tries again
            self.pm_round()

    def due(self):
        now = time.monotonic()
        try:
            _, mine = self.store.digest()
        except (OSError, ValueError):
            return []
        with self.lock:
            out = []
            for key, p in self.peers.items():
                if now - p['seen'] <= PEER_TTL and p['digest'] != mine and (p['round'] is None or now - p['round'] >= self.round_every):
                    p['round'] = now
                    out.append(key)
            return out

    def get(self, ip, port, path):
        conn = http.client.HTTPConnection(ip, port, timeout=TIMEOUT)
        try:
            conn.request('GET', path, headers={'Accept': 'application/json'})
            response = conn.getresponse()
            if response.status != 200 or not (response.getheader('Content-Type') or '').startswith('application/json'):
                raise PeerError('status %d' % response.status)
            data = response.read(MAX_RESPONSE + 1)
            if len(data) > MAX_RESPONSE:
                raise PeerError('response too large')
        finally:
            conn.close()
        try:
            value = json.loads(data.decode('utf-8'), object_pairs_hook=pairs, parse_float=reject, parse_constant=reject)
        except (ValueError, UnicodeDecodeError, RecursionError):
            raise PeerError('not JSON')
        if type(value) is not dict:
            raise PeerError('not an object')
        return value

    # ------------------------------------------------------------------ the private exchange (D413 §4.4; desmou.community.pm_lan)
    def pm_provider(self):
        provider = getattr(self.store, 'pm_provider', None)
        try:
            return provider if provider is not None and provider.lan_on() else None
        except (OSError, ValueError):
            return None

    def pm_due(self):
        now = time.monotonic()
        with self.lock:
            out = []
            for key, p in self.peers.items():
                if p.get('prefix') == PREFIX and now - p['seen'] <= PEER_TTL and (p.get('pm') is None or now - p['pm'] >= self.round_every):
                    p['pm'] = now
                    out.append((key, p['peer']))
            return out

    def pm_round(self):
        provider = self.pm_provider()
        if provider is None:
            return
        for (ip, port), peer in self.pm_due():
            if self.stop_event.is_set():
                return
            try:
                taken = pm_lan.exchange(lambda name, body: pm_lan.post(ip, port, name, body, TIMEOUT), provider, self.pm_cursors.setdefault(peer, {}))
                self.pm_taken += taken
                provider.lan_round(taken)
            except (OSError, sqlite3.Error, pm_lan.PeerError, ValueError, UnicodeError, http.client.HTTPException):
                pass  # a peer without the switch on (404), gone, or answering badly: the next round tries again

    def pull(self, ip, port):
        """One round with a peer: what it has and this copy lacks, checked, then merged. The path is the one the peer beaconed under."""
        with self.lock:
            prefix = self.peers.get((ip, port), {}).get('prefix', PREFIX)
        added, _ = exchange(lambda name: self.get(ip, port, prefix + name), self.store)
        self.received += added
        self.synced_at = int(time.time() * 1000)
        return added


def exchange(get, store, post=None, max_round=MAX_ROUND):
    """One exchange with a peer (or, with `post`, the internet relay, D204): pull what this copy
    lacks, every event checked (`model.parse(.., verify=True)`) before `store.merge`, and with
    `post` push the signed events the other side lacks. `get(name)` answers 'summary',
    'bucket/<xx>' and 'events?ids=…' with a dict; anything off-protocol raises PeerError.
    Returns (events merged, events sent)."""
    summary = get('summary')
    buckets = summary.get('buckets') if type(summary) is dict else None
    if (type(buckets) is not dict or set(summary) != {'events', 'buckets'} or len(buckets) > 256
            or not all(type(b) is str and BUCKET.fullmatch(b) and type(d) is str and HEX16.fullmatch(d) for b, d in buckets.items())):
        raise PeerError('bad summary')
    _, my_ids, mine = store.shared()
    blocked = set(store.prefs()['blocked'])
    missing, outgoing = [], []
    for b in sorted(set(buckets) | (set(mine) if post else set())):
        if buckets.get(b) == mine.get(b):
            continue
        theirs = []
        if b in buckets:
            listing = get('bucket/' + b)
            theirs = listing.get('ids') if type(listing) is dict else None
            if (set(listing) != {'ids'} or type(theirs) is not list or len(theirs) > MAX_BUCKET_IDS
                    or not all(type(i) is str and model.EVENT_ID.fullmatch(i) and i[:2] == b for i in theirs)):
                raise PeerError('bad bucket')
            missing.extend(i for i in theirs if not store.known(i))
        if post:
            known = set(theirs)
            outgoing.extend(i for i in my_ids.get(b, []) if i not in known)
        if len(missing) >= max_round and (not post or len(outgoing) >= max_round):
            break
    valid = []
    missing = missing[:max_round]
    for start in range(0, len(missing), BATCH):
        chunk = missing[start:start + BATCH]
        answer = get('events?ids=' + ','.join(chunk))
        events = answer.get('events') if type(answer) is dict else None
        if set(answer) != {'events'} or type(events) is not dict or not set(events) <= set(chunk):
            raise PeerError('bad events')
        for eid, text in events.items():
            if type(text) is not str:
                raise PeerError('bad event')
            event = model.parse(eid, text.encode('utf-8'), verify=True)
            if event is not None and event['author'] not in blocked:
                valid.append((eid, text.encode('utf-8')))
    added = store.merge(valid) if valid else 0
    sent = 0
    outgoing = outgoing[:max_round]
    for start in range(0, len(outgoing), BATCH):
        raw = store.raw_events(outgoing[start:start + BATCH])
        if not raw:
            continue
        answer = post({'events': {eid: data.decode('utf-8') for eid, data in raw.items()}})
        if (type(answer) is not dict or set(answer) != {'accepted', 'known', 'rejected', 'full'}
                or not all(type(v) is int and v >= 0 for v in answer.values())):
            raise PeerError('bad push answer')
        sent += answer['accepted']
    return added, sent
