"""The local transport of the private conversations (D375, P2; design section 7).

A transport only moves opaque envelopes into mailboxes and out again: `put(mb, raw)`, `poll(mbs, after)`
and `peek(mb)`. This one keeps them in one SQLite file of the private scope, shared by the person's copy
and the rehearsal partner (Elena) on the same computer. **Nothing leaves the computer**: it is not the
relay, and a conversation through it is not a proof that the relay cannot read a message (that proof
waits for the Worker, D270 (3)). The relay's client will implement the same three calls.

Bounds, as the relay's will be: an envelope at most 32 KiB, at most 500 per mailbox (the oldest is
dropped), at most 20 000 in all.
"""
import sqlite3
import threading
import time

from desmou.library import connect, directory, new_file, transaction

MAX_ENVELOPE = 32768
MAX_PER_MAILBOX = 500
MAX_TOTAL = 20000


class LocalHub:
    kind = 'local'

    def __init__(self, path, clock=None):
        self.path = path
        self.clock = clock or time.time
        self.lock = threading.RLock()

    def _db(self):
        directory(self.path.parent)
        if not self.path.exists():
            new_file(self.path)
        db = connect(self.path)
        db.execute('CREATE TABLE IF NOT EXISTS mail (seq INTEGER PRIMARY KEY AUTOINCREMENT, mb TEXT NOT NULL, env BLOB NOT NULL, at INTEGER NOT NULL)')
        db.execute('CREATE INDEX IF NOT EXISTS mail_mb ON mail (mb, seq)')
        return db

    def put(self, mb, raw):
        if type(mb) is not str or len(mb) != 32 or type(raw) is not bytes or not 0 < len(raw) <= MAX_ENVELOPE:
            raise ValueError('invalid envelope')
        with self.lock:
            db = self._db()
            try:
                with transaction(db):
                    db.execute('INSERT INTO mail (mb, env, at) VALUES (?, ?, ?)', (mb, raw, int(self.clock() * 1000)))
                    db.execute('DELETE FROM mail WHERE mb = ? AND seq NOT IN (SELECT seq FROM mail WHERE mb = ? ORDER BY seq DESC LIMIT ?)', (mb, mb, MAX_PER_MAILBOX))
                    db.execute('DELETE FROM mail WHERE seq NOT IN (SELECT seq FROM mail ORDER BY seq DESC LIMIT ?)', (MAX_TOTAL,))
            finally:
                db.close()

    def poll(self, mbs, after=0, limit=500):
        """[(seq, mb, raw)] of the envelopes in `mbs` (at most 192 names) newer than `after`, oldest first."""
        mbs = list(mbs)[:192]
        if not mbs:
            return []
        with self.lock:
            db = self._db()
            try:
                rows = db.execute('SELECT seq, mb, env FROM mail WHERE seq > ? AND mb IN (%s) ORDER BY seq LIMIT ?' % ','.join('?' * len(mbs)),
                                  (int(after), *mbs, int(limit))).fetchall()
            finally:
                db.close()
        return [(seq, mb, bytes(raw)) for seq, mb, raw in rows]

    def peek(self, mb, limit=3):
        """What the transport holds in one mailbox, newest first: [(seq, at, raw)]; for «what the relay keeps»."""
        with self.lock:
            db = self._db()
            try:
                rows = db.execute('SELECT seq, at, env FROM mail WHERE mb = ? ORDER BY seq DESC LIMIT ?', (mb, int(limit))).fetchall()
            finally:
                db.close()
        return [(seq, at, bytes(raw)) for seq, at, raw in rows]

    def drop(self, mb, raw=None):
        """Withdraws what nobody fetched yet (D413 §4.2): one envelope (`raw`) or every envelope of a mailbox; True if anything went."""
        with self.lock:
            db = self._db()
            try:
                if raw is None:
                    gone = db.execute('DELETE FROM mail WHERE mb = ?', (mb,)).rowcount
                else:
                    gone = db.execute('DELETE FROM mail WHERE mb = ? AND env = ?', (mb, raw)).rowcount
            finally:
                db.close()
        return gone > 0

    def status(self):
        return {'kind': self.kind, 'relay': False}
