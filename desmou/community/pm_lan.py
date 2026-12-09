"""The private exchange on the local network (D413 §4.4, D414; slice S1 of docs/DESMOU_PEOPLE_POSTS_DESIGN.md).

An opt-in switch of its own, «Ιδιωτικά και posts στο τοπικό δίκτυο», off by default, that rides on the chat's local-network node
(desmou.community.lan: the same beacons, the same read-only server on private addresses only, never a page of a browser). While both
are on, the node's server answers two more questions, and its rounds ask them of every live peer:

- ``POST /desmou-pm/v1/tags {salt}``: ``HMAC(salt, mailbox)[:8]`` for each mailbox **this copy wrote into** (its outbox, kept in
  ``private/pm-lan.sqlite3``); never what it received, never the rehearsal partners' mailboxes.
- ``POST /desmou-pm/v1/poll {mbs, after}``: the envelopes of the outbox in those mailboxes after a position, at most 64 at a time.

A copy asks a peer for tags with a fresh random salt, matches them against the mailboxes **it reads** (its friends' mailboxes, the
answers to its invitations, its groups, the pieces of the posts whose keys it holds) and polls only the matches. So a peer learns
nothing of the names a copy reads unless it wrote into them itself, and a copy can only test names it already knows. **Pull only**:
nothing is pushed into a copy (D202). What comes back is put into the local transport, once (by its SHA-256), and the private chat's
own sync opens it as it opens anything else: a wrong envelope does not open and is counted, never shown.

Who learns what (the threat model is §5 of the design): the envelopes are sealed and the mailbox names are 128-bit secrets, but the
routes are plain HTTP on the local network, so a watcher of that network sees which address asks which for opaque names and when.
"""
import hashlib
import hmac
import http.client
import json
import secrets
import threading
import time

from desmou.community import pm
from desmou.library import connect, directory, new_file, transaction
from desmou.portable import pairs, reject

PREFIX = '/desmou-pm/v1/'
MAX_OUT = 4000  # envelopes kept in the outbox (the oldest goes first)
KEEP_MS = 30 * 24 * 3600 * 1000  # and at most 30 days, as a relay's retention would be
MAX_TAGS = 4096
MAX_POLL_NAMES = 64
MAX_POLL_ENVELOPES = 64
MAX_BODY = 16384
MAX_ANSWER = 4 * 1024 * 1024
RATE = 30  # questions a peer may ask in RATE_WINDOW seconds
RATE_WINDOW = 10.0
MAX_IN = 20000
HEX = frozenset('0123456789abcdef')


def _name(value):
    return type(value) is str and len(value) == 32 and all(c in HEX for c in value)


def tag(salt, mb):
    return hmac.new(salt, bytes.fromhex(mb), hashlib.sha256).hexdigest()[:16]


class Outbox:
    """What this copy wrote into the transport, kept for its peers on the local network: (mailbox, envelope) by position."""

    def __init__(self, path, clock=time.time):
        self.path, self.clock = path, clock
        self.lock = threading.RLock()

    def _db(self):
        directory(self.path.parent)
        if not self.path.exists():
            new_file(self.path)
        db = connect(self.path)
        db.execute('CREATE TABLE IF NOT EXISTS out (seq INTEGER PRIMARY KEY AUTOINCREMENT, mb TEXT NOT NULL, eid TEXT NOT NULL UNIQUE, raw BLOB NOT NULL, at INTEGER NOT NULL)')
        db.execute('CREATE INDEX IF NOT EXISTS out_mb ON out (mb, seq)')
        db.execute('CREATE TABLE IF NOT EXISTS got (eid TEXT PRIMARY KEY, at INTEGER NOT NULL)')
        return db

    def record(self, mb, raw):
        now = int(self.clock() * 1000)
        with self.lock:
            db = self._db()
            try:
                with transaction(db):
                    db.execute('INSERT OR IGNORE INTO out (mb, eid, raw, at) VALUES (?, ?, ?, ?)', (mb, pm.envelope_id(raw), raw, now))
                    db.execute('DELETE FROM out WHERE at < ?', (now - KEEP_MS,))
                    db.execute('DELETE FROM out WHERE seq NOT IN (SELECT seq FROM out ORDER BY seq DESC LIMIT ?)', (MAX_OUT,))
            finally:
                db.close()

    def drop(self, mb, raw=None):
        """Withdraws what is not fetched yet: one envelope, or every envelope of a mailbox."""
        with self.lock:
            db = self._db()
            try:
                if raw is None:
                    db.execute('DELETE FROM out WHERE mb = ?', (mb,))
                else:
                    db.execute('DELETE FROM out WHERE eid = ?', (pm.envelope_id(raw),))
            finally:
                db.close()

    def tags(self, salt):
        with self.lock:
            db = self._db()
            try:
                names = [r[0] for r in db.execute('SELECT DISTINCT mb FROM out ORDER BY mb LIMIT ?', (MAX_TAGS,))]
            finally:
                db.close()
        return sorted({tag(salt, mb) for mb in names})

    def poll(self, mbs, after):
        """([(seq, eid, raw)], head, more): the envelopes in `mbs` after `after`, oldest first; `head` the newest position when asked."""
        with self.lock:
            db = self._db()
            try:
                head = db.execute('SELECT COALESCE(MAX(seq), 0) FROM out').fetchone()[0]
                rows = db.execute('SELECT seq, eid, raw FROM out WHERE seq > ? AND seq <= ? AND mb IN (%s) ORDER BY seq LIMIT ?' % ','.join('?' * len(mbs)),
                                  (int(after), head, *mbs, MAX_POLL_ENVELOPES + 1)).fetchall()
            finally:
                db.close()
        more = len(rows) > MAX_POLL_ENVELOPES
        rows = rows[:MAX_POLL_ENVELOPES]
        return [(r[0], r[1], bytes(r[2])) for r in rows], (rows[-1][0] if more else head), more

    def mine(self, eid):
        with self.lock:
            db = self._db()
            try:
                return db.execute('SELECT 1 FROM out WHERE eid = ?', (eid,)).fetchone() is not None
            finally:
                db.close()

    def took(self, eid):
        """True the first time an envelope fetched from a peer is seen (then it is remembered, bounded)."""
        with self.lock:
            db = self._db()
            try:
                with transaction(db):
                    if db.execute('SELECT 1 FROM got WHERE eid = ?', (eid,)).fetchone():
                        return False
                    db.execute('INSERT INTO got (eid, at) VALUES (?, ?)', (eid, int(self.clock() * 1000)))
                    db.execute('DELETE FROM got WHERE eid NOT IN (SELECT eid FROM got ORDER BY at DESC LIMIT ?)', (MAX_IN,))
                return True
            finally:
                db.close()


# ----------------------------------------------------------------------------- the server's side (desmou.community.lan.Handler.do_POST)
class Limiter:
    def __init__(self):
        self.lock = threading.Lock()
        self.seen = {}

    def allow(self, ip):
        now = time.monotonic()
        with self.lock:
            times = [t for t in self.seen.get(ip, ()) if now - t < RATE_WINDOW]
            if len(times) >= RATE:
                self.seen[ip] = times
                return False
            times.append(now)
            self.seen[ip] = times
            if len(self.seen) > 256:
                for k in [k for k, v in self.seen.items() if not v or now - v[-1] >= RATE_WINDOW]:
                    del self.seen[k]
            return True


def read_json(handler):
    length = handler.headers.get('Content-Length')
    if (handler.headers.get_all('Transfer-Encoding') or not length or not length.isascii() or not length.isdecimal() or len(length) > 6
            or not 0 < int(length) <= MAX_BODY or handler.headers.get('Content-Type') != 'application/json'):
        raise ValueError('invalid body')
    raw = handler.rfile.read(int(length))
    if len(raw) != int(length):
        raise ValueError('short body')
    value = json.loads(raw, object_pairs_hook=pairs, parse_float=reject, parse_constant=reject)
    if type(value) is not dict:
        raise ValueError('invalid body')
    return value


def serve(handler, provider, path):
    """One question of a peer; `provider` is the person's desmou.api.pm.PmAPI with the switch on. Answers 200 or refuses."""
    name = path[len(PREFIX):]
    if name == 'tags':
        data = read_json(handler)
        if set(data) != {'salt'} or not _name(data['salt']):
            return handler.deny(400)
        return handler.reply(200, {'tags': provider.lan_tags(bytes.fromhex(data['salt']))})
    if name == 'poll':
        data = read_json(handler)
        mbs, after = data.get('mbs'), data.get('after')
        if (set(data) != {'mbs', 'after'} or type(mbs) is not list or not 0 < len(mbs) <= MAX_POLL_NAMES or len(set(mbs)) != len(mbs)
                or not all(_name(m) for m in mbs) or type(after) is not int or not 0 <= after < 2 ** 53):
            return handler.deny(400)
        rows, head, more = provider.lan_poll(mbs, after)
        return handler.reply(200, {'envs': [[seq, raw.decode('ascii')] for seq, _, raw in rows], 'head': head, 'more': more})
    return handler.deny(404)


# ----------------------------------------------------------------------------- the asking side (desmou.community.lan.LanNode rounds)
class PeerError(Exception):
    pass


def post(ip, port, name, body, timeout=5.0):
    data = json.dumps(body, separators=(',', ':')).encode('ascii')
    conn = http.client.HTTPConnection(ip, port, timeout=timeout)
    try:
        conn.request('POST', PREFIX + name, body=data, headers={'Content-Type': 'application/json', 'Accept': 'application/json'})
        response = conn.getresponse()
        if response.status != 200 or not (response.getheader('Content-Type') or '').startswith('application/json'):
            raise PeerError('status %d' % response.status)
        raw = response.read(MAX_ANSWER + 1)
        if len(raw) > MAX_ANSWER:
            raise PeerError('answer too large')
    finally:
        conn.close()
    try:
        value = json.loads(raw.decode('utf-8'), object_pairs_hook=pairs, parse_float=reject, parse_constant=reject)
    except (ValueError, UnicodeDecodeError, RecursionError):
        raise PeerError('not JSON')
    if type(value) is not dict:
        raise PeerError('not an object')
    return value


def exchange(ask, provider, cursor):
    """One round with a peer: tags under a fresh salt, the matches polled (new names from the start, known ones after `cursor['at']`),
    every envelope checked for its shape and its mailbox, then handed to `provider.lan_take`. `ask(name, body)` answers a dict.
    Returns the number of new envelopes; `cursor` ({'at', 'names'}) is updated in place."""
    salt = secrets.token_bytes(16)
    answer = ask('tags', {'salt': salt.hex()})
    tags = answer.get('tags')
    if set(answer) != {'tags'} or type(tags) is not list or len(tags) > MAX_TAGS or not all(type(t) is str and len(t) == 16 and set(t) <= HEX for t in tags):
        raise PeerError('bad tags')
    wanted = set(tags)
    reading = provider.lan_reading()
    matched = sorted(mb for mb in reading if tag(salt, mb) in wanted)
    known = cursor.setdefault('names', set())
    fresh, old = [m for m in matched if m not in known], [m for m in matched if m in known]
    taken, top = 0, cursor.get('at', 0)
    for names, start in ((fresh, 0), (old, cursor.get('at', 0))):
        for i in range(0, len(names), MAX_POLL_NAMES):
            chunk, after = names[i:i + MAX_POLL_NAMES], start
            for _ in range(64):  # a bound on one round: at most 4 096 envelopes per chunk
                got = ask('poll', {'mbs': chunk, 'after': after})
                envs, head, more = got.get('envs'), got.get('head'), got.get('more')
                if (set(got) != {'envs', 'head', 'more'} or type(envs) is not list or len(envs) > MAX_POLL_ENVELOPES or type(head) is not int
                        or type(more) is not bool or head < after):
                    raise PeerError('bad poll')
                good = []
                for item in envs:
                    if type(item) is not list or len(item) != 2 or type(item[0]) is not int or not after < item[0] <= head or type(item[1]) is not str:
                        raise PeerError('bad envelope')
                    raw = item[1].encode('ascii', 'strict') if item[1].isascii() else None
                    if raw is None or len(raw) > pm.MAX_ENVELOPE:
                        raise PeerError('bad envelope')
                    mb = _mailbox_of(raw)
                    if mb not in chunk:
                        raise PeerError('an envelope of a name not asked for')
                    good.append((mb, raw))
                taken += provider.lan_take(good)
                after = head
                if not more:
                    break
            top = max(top, after)  # the fresh names are asked first, so the known ones' answer reaches the newest head
    known.update(fresh)
    if len(known) > 50000:
        known.clear()
    cursor['at'] = top
    return taken


def _mailbox_of(raw):
    try:
        env = json.loads(raw)
        mb = env.get('mb') if type(env) is dict else None
    except (ValueError, UnicodeDecodeError, RecursionError):
        return None
    return mb if _name(mb) else None
