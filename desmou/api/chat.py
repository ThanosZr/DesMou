"""Store and HTTP routes of the DesMou chat (USER D186, D185; model in desmou.community.chat).

The log is community data: ``<root>/community/chat.sqlite3`` holds the events, nothing else; it
is the part that a later transport would replicate (DESMOU_CHAT.md). The person's own side is
private: ``<root>/private/chat.json`` keeps the author key of the pseudonym and the view
preferences (followed courses, last read message per channel, collapsed categories) and, since
D202, the Ed25519 seed of the person's signing key, the blocked pseudonyms and whether the chat
connects with peers on the local network (`lan`, off until the person turns it on). The network
code is in desmou.community.lan; this module only stores, folds and serves events to it.

Every route needs the session header and DesMou's exact Origin (checked by the server like every
private API), takes strict JSON (no floats, no duplicate keys) and exact fields.
"""
import hashlib
import json
import os
import re
import secrets
import sqlite3
import threading
import time
from pathlib import Path

from desmou.community import chat as model
from desmou.library import WorkspacePaths, connect, default_root, directory, new_file, transaction
from desmou.portable import pairs, reject

POSTS = ('/api/chat/state', '/api/chat/messages', '/api/chat/op', '/api/chat/prefs', '/api/chat/threads', '/api/chat/saved', '/api/chat/search', '/api/chat/notices', '/api/chat/members')
LIMIT = 32768
COURSE = re.compile(r'ntua-ece:course:[0-9]{1,12}')
SEMESTER = re.compile(r'sem:[0-9]{1,2}')
PREF_LIMITS = {'follow': 500, 'unfollow': 500, 'read': 2000, 'collapsed': 120, 'blocked': 500, 'saved': model.MAX['saved']}
NOTICE_MAX_AGE_MS = 24 * 60 * 60 * 1000  # D357: a message older than a day is not news, whenever it reached this copy
ROOTS_ENV = 'DESMOU_CHAT_ROOTS'  # D347, tests and development: public keys (64 hex, comma separated) the copy folds as roots; the built-in ROOT_KEYS otherwise
PREF_KEYS = set(PREF_LIMITS) | {'lan', 'relay'}
PRIVATE_KEYS = {'v', 'author', 'key', 'legacy'}


def _valid_prefs(prefs):
    model.require(type(prefs) is dict and set(prefs) <= PREF_KEYS, 'invalid chat preferences')
    for key in ('lan', 'relay'):
        if key in prefs:
            model.require(type(prefs[key]) is bool, 'invalid chat preferences')
    if 'blocked' in prefs:
        v = prefs['blocked']
        model.require(type(v) is list and len(v) <= PREF_LIMITS['blocked'] and len(set(v)) == len(v)
                      and all(type(a) is str and (model.HEX64.fullmatch(a) or model.HEX32.fullmatch(a)) for a in v),
                      'invalid chat preferences')
    if 'saved' in prefs:  # D347: the person's saved messages (Instagram's «Saved»), private, newest last
        v = prefs['saved']
        model.require(type(v) is list and len(v) <= PREF_LIMITS['saved'] and len(set(v)) == len(v) and all(model.object_id(i) for i in v),
                      'invalid chat preferences')
    for key in ('follow', 'unfollow'):
        if key in prefs:
            v = prefs[key]
            model.require(type(v) is list and len(v) <= PREF_LIMITS[key] and len(set(v)) == len(v)
                          and all(type(c) is str and COURSE.fullmatch(c) for c in v), 'invalid chat preferences')
    if 'read' in prefs:
        v = prefs['read']
        model.require(type(v) is dict and len(v) <= PREF_LIMITS['read']
                      and all(model.channel_id(k) and type(n) is int and 0 <= n < 2 ** 53 for k, n in v.items()), 'invalid chat preferences')
    if 'collapsed' in prefs:
        v = prefs['collapsed']
        model.require(type(v) is list and len(v) <= PREF_LIMITS['collapsed'] and len(set(v)) == len(v)
                      and all(type(c) is str and (model.category_id(c) or SEMESTER.fullmatch(c)) for c in v), 'invalid chat preferences')


def event_v2(raw):
    """Whether canonical bytes are a v2 event ("v" is the last key of sorted canonical JSON)."""
    return raw.endswith(b',"v":2}')


def _new_key():
    from desmou.community import ed25519
    seed = secrets.token_bytes(32)
    return seed.hex(), ed25519.public_key(seed).hex()


class ChatAPI:
    def __init__(self, root=None, roots=None):
        self.roots = roots  # D347: None = the built-in ROOT_KEYS (and ROOTS_ENV in a test)
        self.paths = WorkspacePaths(default_root() if root is None else Path(root))
        self.lock = threading.RLock()
        self._chat = None
        self._prefs = None
        self.skipped = 0  # stored events that were damaged or did not apply on load
        self._shared = None  # (seq, {id: author}, bucket digests) of the signed events, for peers
        self.lan = None  # desmou.community.lan.LanNode while the person has it on (D202)
        self.lan_options = {}  # tests: discovery port and beacon targets
        self.pm_provider = None  # D413 (S1): the person's desmou.api.pm.PmAPI, asked by the LAN node for the private exchange when its switch is on
        self.relay = None  # desmou.community.relay.RelayClient while the person has it on (D204)
        self.relay_options = {}  # tests: interval

    # ------------------------------------------------------------------ storage
    @property
    def db_path(self):
        return self.paths.community / 'chat.sqlite3'

    @property
    def prefs_path(self):
        return self.paths.private / 'chat.json'

    def _open(self):
        """A new connection (sqlite3 connections stay in their thread; each request has one).
        Reads come from the folded state in memory, so only the first load and appends open it."""
        directory(self.paths.root)
        directory(self.paths.community)
        if not self.db_path.exists():
            new_file(self.db_path)
        db = connect(self.db_path)
        db.execute('CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT NOT NULL UNIQUE, raw BLOB NOT NULL)')
        return db

    def close(self):
        with self.lock:
            self._chat = None

    def chat(self):
        """The folded state, built on first use (lazy: nothing at startup). The person's v1 id
        from before signing folds as the person's key (D211 (4): their old channels stay theirs)."""
        if self._chat is None:
            prefs = self.prefs()
            aliases = {prefs['legacy']: prefs['author']} if prefs.get('legacy') else {}
            db, chat, skipped, events = self._open(), model.Chat(aliases, self._roots()), 0, []
            try:
                rows = db.execute('SELECT seq, id, raw FROM events ORDER BY seq').fetchall()
            finally:
                db.close()
            for seq, eid, raw in rows:
                event = model.parse(eid, bytes(raw)) if isinstance(raw, (bytes, memoryview)) and type(eid) is str else None
                if event is None:
                    skipped += 1
                    continue
                events.append((model.order_key(eid, event), seq, eid, event))
            for _, seq, eid, event in sorted(events, key=lambda e: e[0]):
                try:
                    chat.apply(eid, event, seq)
                except model.Inapplicable:
                    skipped += 1
            chat.hidden = set(prefs['blocked'])
            self._chat, self.skipped = chat, skipped
            self._shared = None
            self._authors = {eid: event['author'] for _, _, eid, event in events if event['v'] == model.SIGNED}
        return self._chat

    def _roots(self):
        if self.roots is not None:
            return self.roots
        keys = [k.strip() for k in os.environ.get(ROOTS_ENV, '').split(',') if k.strip()]
        return [k for k in keys if model.HEX64.fullmatch(k)] if keys else None

    def prefs(self):
        """The private preferences; on first use a new signed pseudonym, nothing to set up (D185).
        A v1 file (random author id, before D202) gets a signing key; its id becomes `legacy`,
        whose name and colour the new key takes over."""
        if self._prefs is None:
            value, raw = None, None
            try:
                raw = self.prefs_path.read_bytes() if self.prefs_path.is_file() and not self.prefs_path.is_symlink() else None
                if raw is not None:
                    value = json.loads(raw, object_pairs_hook=pairs, parse_float=reject, parse_constant=reject)
                    old = {'follow', 'unfollow', 'read', 'collapsed'}
                    if (type(value) is dict and set(value) == {'v', 'author', *old} and value['v'] == 1
                            and type(value['author']) is str and model.HEX32.fullmatch(value['author'])):
                        _valid_prefs({k: value[k] for k in old})
                        key, author = _new_key()
                        value = {**value, 'v': 2, 'author': author, 'key': key, 'legacy': value['author'], 'blocked': [], 'lan': False,
                                 'relay': False, 'saved': []}
                        self._write_prefs(value)
                    elif (type(value) is dict and set(value) | {'relay', 'saved'} == PRIVATE_KEYS | PREF_KEYS and value['v'] == 2
                            and type(value['key']) is str and model.HEX64.fullmatch(value['key'])
                            and type(value['author']) is str and model.HEX64.fullmatch(value['author'])
                            and (value['legacy'] is None or type(value['legacy']) is str and model.HEX32.fullmatch(value['legacy']))):
                        value.setdefault('relay', False)  # a v2 file written before D204
                        value.setdefault('saved', [])  # and before D347
                        _valid_prefs({k: value[k] for k in PREF_KEYS})
                    else:
                        value = None
            except (OSError, ValueError, UnicodeDecodeError, RecursionError):
                value = None
            if value is None:
                key, author = _new_key()
                value = {'v': 2, 'author': author, 'key': key, 'legacy': None, 'follow': [], 'unfollow': [], 'read': {},
                         'collapsed': [], 'blocked': [], 'lan': False, 'relay': False, 'saved': []}
                self._write_prefs(value)
            self._prefs = value
            if self._chat is not None:
                self._chat.hidden = set(value['blocked'])
        return self._prefs

    def _write_prefs(self, value):
        directory(self.paths.root)
        directory(self.paths.private)
        tmp = self.prefs_path.with_name('.chat.json.%s.tmp' % secrets.token_hex(4))
        fd = os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        try:
            with os.fdopen(fd, 'wb') as f:
                f.write(json.dumps(value, ensure_ascii=False, sort_keys=True).encode('utf-8'))
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.prefs_path)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise

    # ------------------------------------------------------------------ operations
    def _append(self, kind, body, author):
        chat = self.chat()
        if chat.count >= model.MAX['events']:
            raise OverflowError('the chat log is full')
        prefs = self.prefs()
        if author == prefs['author']:  # the person's events are signed (D202)
            eid, raw = model.make_signed_event(kind, bytes.fromhex(prefs['key']), author, chat.lamport + 1, int(time.time() * 1000), body)
        else:  # tests write another author's v1 event as before
            eid, raw = model.make_event(kind, author, chat.lamport + 1, int(time.time() * 1000), body)
        db = self._open()
        try:
            with transaction(db):
                seq = db.execute('INSERT INTO events (id, raw) VALUES (?, ?)', (eid, raw)).lastrowid
                chat.apply(eid, model.parse(eid, raw), seq)  # raises Inapplicable before changing anything
        except model.Inapplicable:
            raise
        except BaseException:
            self._chat = None  # applied but maybe not written: fold again from the disk next time
            raise
        finally:
            db.close()
        if event_v2(raw):
            self._authors[eid] = author
            self._shared = None
            if self.relay is not None:
                self.relay.wake()
        return eid, seq

    # ------------------------------------------------------------------ peers (desmou.community.lan)
    def merge(self, events):
        """Store events received from peers, already checked by `model.parse(.., verify=True)`
        ([(id, raw)]), then fold again so that every copy reaches the same state. Returns the
        number of new events."""
        with self.lock:
            chat = self.chat()
            blocked = set(self.prefs()['blocked'])
            room = max(0, model.MAX['events'] - chat.count)
            fresh = [(eid, raw) for eid, raw in events if eid not in self._authors][:room]
            if not fresh:
                return 0
            db = self._open()
            try:
                with transaction(db):
                    added = 0
                    for eid, raw in fresh:
                        event = model.parse(eid, raw)
                        if event is None or event['v'] != model.SIGNED or event['author'] in blocked:
                            continue
                        added += db.execute('INSERT OR IGNORE INTO events (id, raw) VALUES (?, ?)', (eid, raw)).rowcount
            finally:
                db.close()
            self._chat = None  # fold again from the disk: arrival order must not matter
            self.chat()
            return added

    def shared(self):
        """(ids of the signed events peers may have, {bucket: digest}): blocked authors left out."""
        with self.lock:
            chat = self.chat()
            if self._shared is None or self._shared[0] != (chat.seq, chat.count, tuple(sorted(chat.hidden))):
                ids = {eid: a for eid, a in self._authors.items() if a not in chat.hidden}
                buckets = {}
                for eid in sorted(ids):
                    buckets.setdefault(eid[:2], []).append(eid)
                digests = {b: hashlib.sha256(''.join(v).encode()).hexdigest()[:16] for b, v in buckets.items()}
                self._shared = ((chat.seq, chat.count, tuple(sorted(chat.hidden))), ids, buckets, digests)
            return self._shared[1:]

    def digest(self):
        """16 hex of all shared ids, for the beacon (equal digests: nothing to exchange)."""
        ids, _, digests = self.shared()
        return len(ids), hashlib.sha256(''.join('%s%s' % kv for kv in sorted(digests.items())).encode()).hexdigest()[:16]

    def raw_events(self, ids):
        """{id: raw bytes} of shared signed events among `ids`."""
        shared, _, _ = self.shared()
        wanted = [i for i in ids if i in shared]
        if not wanted:
            return {}
        db = self._open()
        try:
            rows = db.execute('SELECT id, raw FROM events WHERE id IN (%s)' % ','.join('?' * len(wanted)), wanted).fetchall()
        finally:
            db.close()
        return {eid: bytes(raw) for eid, raw in rows}

    def known(self, eid):
        with self.lock:
            self.chat()
            return eid in self._authors

    def lan_resume(self):
        """At startup: the local-network and internet connections again, if the person left them on."""
        try:
            if self.prefs_path.is_file():
                prefs = self.prefs()
                if prefs.get('lan'):
                    self._lan_set(True)
                if prefs.get('relay') and self.relay_url():
                    self._relay_set(True)
        except (OSError, ValueError):
            pass

    def _relay_off(self):
        from urllib.parse import urlsplit
        url = self.relay_url()
        return {'mode': 'internet', 'on': False, 'available': bool(url), 'host': urlsplit(url).hostname if url else None}

    def relay_url(self):
        from desmou.community.relay import relay_url
        return relay_url()

    def _relay_set(self, on):
        from desmou.community.relay import RelayClient
        if on and self.relay is None:
            client = RelayClient(self, self.relay_url(), **self.relay_options)
            client.start()
            self.relay = client
        elif not on and self.relay is not None:
            client, self.relay = self.relay, None
            client.stop()

    def _lan_set(self, on):
        from desmou.community.lan import LanNode
        if on and self.lan is None:
            node = LanNode(self, **self.lan_options)
            node.start()
            self.lan = node
        elif not on and self.lan is not None:
            node, self.lan = self.lan, None
            node.stop()

    def shutdown(self):
        if self.lan is not None:
            self._lan_set(False)
        if self.relay is not None:
            self._relay_set(False)

    def op(self, request):
        """{kind, body}: one event by the person; the new state."""
        model.require(type(request) is dict and set(request) == {'kind', 'body'} and request['kind'] in model.KINDS)
        with self.lock:
            author = self.prefs()['author']
            model.validate_body(request['kind'], request['body'])
            if request['kind'] == 'msg.post' and author not in self.chat().profiles:
                p = self._profile(author)  # the pseudonym goes with the first message
                self._append('profile.set', {'name': p['name'], 'color': p['color']}, author)
            eid, seq = self._append(request['kind'], request['body'], author)
            return {'id': eid, 'seq': seq, 'state': self.state()}

    def _handle(self, author):
        """``@name#tag``: how the others name `author` in a message (D347); a new name makes the old handle name nobody."""
        return '@%s#%s' % (self._profile(author)['name'], model.default_profile(author)['tag'])

    def _profile(self, author):
        """The name and colour `author` has, else those of the person's legacy (v1) id, else the default."""
        chat, prefs = self.chat(), self.prefs()
        mine = chat.profiles.get(author)
        if mine is None and author == prefs['author'] and prefs['legacy']:
            mine = chat.profiles.get(prefs['legacy'])
        return mine or model.default_profile(author)

    def set_prefs(self, request):
        """Some of {follow, unfollow, read, collapsed, blocked, lan}, each replaced as a whole."""
        _valid_prefs(request)
        model.require(len(request) > 0, 'invalid chat preferences')
        with self.lock:
            prefs = self.prefs()
            model.require(prefs['author'] not in request.get('blocked', ()), 'one does not block oneself')
            model.require(not request.get('relay') or self.relay_url(), 'no relay address in this DesMou')
            value = {**prefs, **request}
            self._write_prefs(value)
            self._prefs = value
            if self._chat is not None:
                self._chat.hidden = set(value['blocked'])
            if 'lan' in request:
                self._lan_set(request['lan'])
            if 'relay' in request:
                self._relay_set(request['relay'])
            return {'prefs': {k: value[k] for k in PREF_KEYS}}

    def messages(self, request):
        model.require(type(request) is dict and set(request) == {'ch', 'before', 'limit'} and model.channel_id(request['ch'])
                      and (request['before'] is None or model.object_id(request['before']))
                      and type(request['limit']) is int and 1 <= request['limit'] <= 200)
        with self.lock:
            return self.chat().page(request['ch'], request['before'], request['limit'])

    def search(self, request):
        """D356: {q, ch, limit}: the live messages that hold every word of `q` (accents and case ignored), in their text or
        their author's name, newest first, with their channel; `ch` limits it to one channel. Reads the fold in memory:
        no event, no change to a file, nothing that leaves the computer (the plan's C5, with no change of protocol)."""
        model.require(type(request) is dict and set(request) == {'q', 'ch', 'limit'} and type(request['q']) is str
                      and 1 <= len(request['q']) <= model.MAX['search_query']
                      and (request['ch'] is None or model.channel_id(request['ch']))
                      and type(request['limit']) is int and 1 <= request['limit'] <= model.MAX['search_results'])
        terms = model.search_terms(request['q'])
        model.require(terms, 'a search needs a word')
        with self.lock:
            if self._chat is None and not (self.db_path.exists() and self.prefs_path.exists()):
                return {'messages': [], 'more': False}  # looking makes nothing: a copy that never used the chat gets no log and no pseudonym from a search
            return self.chat().search(terms, request['ch'], request['limit'])

    def notices(self, request):
        """D357 (plan C, step 1): {after}: what arrived for the person since `after` (a position of the log; None for the first
        question, which only says where the log is now, so that nothing old is ever news): the messages of other people that reply to
        theirs or name them, each once, the newest at most 20 and none older than a day; and `seq`, the position to ask from next
        time. A read of the log: no event, no file; a copy that never used the chat has nothing and gets no log from the question."""
        model.require(type(request) is dict and set(request) == {'after'}
                      and (request['after'] is None or type(request['after']) is int and 0 <= request['after'] < 2 ** 53))
        with self.lock:
            if self._chat is None and not (self.db_path.exists() and self.prefs_path.exists()):
                return {'seq': 0, 'notices': []}
            chat, prefs = self.chat(), self.prefs()
            db = self._open()
            try:
                top = db.execute('SELECT COALESCE(MAX(seq), 0) FROM events').fetchone()[0]
                rows = [] if request['after'] is None else db.execute(
                    'SELECT seq, id FROM events WHERE seq > ? ORDER BY seq LIMIT 500', (request['after'],)).fetchall()
            finally:
                db.close()
            if request['after'] is None:
                return {'seq': top, 'notices': []}
            me, handle, cutoff, out = prefs['author'], self._handle(prefs['author']), int(time.time() * 1000) - NOTICE_MAX_AGE_MS, []
            for _, eid in rows:
                kind = chat.notice(eid, me, handle)
                m = chat.index.get(eid)
                if kind is not None and m['at'] >= cutoff:
                    out.append((m['n'], {'id': eid, 'ch': m['ch'], 'kind': kind, 'at': m['at'], 'author': m['author'],
                                'name': chat.profiles.get(m['author'], model.default_profile(m['author']))['name'], 'text': m['text'][:200]}))
            seq = rows[-1][0] if len(rows) == 500 else top  # a backlog of more than 500 is read on the next question
            out.sort(key=lambda pair: pair[0])  # the order the messages were written in (the fold's), not the order they reached this copy
            return {'seq': seq, 'notices': [n for _, n in out][-model.MAX['notices']:]}

    def members(self, request):
        """D358: {ch}: who wrote in the channel `ch` (everywhere if None), moderators first (see `Chat.members`); `me` marks the person.
        A read of the fold: no event, no file; a copy that never used the chat has nobody and gets no log from the question."""
        model.require(type(request) is dict and set(request) == {'ch'} and (request['ch'] is None or model.channel_id(request['ch'])))
        with self.lock:
            if self._chat is None and not (self.db_path.exists() and self.prefs_path.exists()):
                return {'members': []}
            me = self.prefs()['author']
            return {'members': [{**m, 'me': self.chat()._who(m['author']) == self.chat()._who(me)} for m in self.chat().members(request['ch'])]}

    def feed(self, courses, limit, seen, now=None):
        """D360 (plan D): the chat's part of the «Τι νέο» feed (see `Chat.feed`), for desmou.api.feed: what replies to the person or names them,
        and the other unread messages of the `courses` (``course:<n>`` channel ids; None = all) and their threads. The courses are the page's favourites
        plus the follows, minus the unfollows, that the person made in the chat (the page may not have loaded the chat). A read of the fold: no event,
        no file; a copy that never used the chat has nothing and gets no log and no pseudonym from the question."""
        with self.lock:
            if self._chat is None and not (self.db_path.exists() and self.prefs_path.exists()):
                return {'seq': 0, 'for_you': [], 'groups': [], 'more': False}
            chat, prefs = self.chat(), self.prefs()
            if courses is not None:  # the page sends its favourites; the follows and unfollows made in the chat are this copy's own, so they count too
                channel = lambda c: 'course:' + c.rsplit(':', 1)[1]
                courses = (set(courses) | {channel(c) for c in prefs['follow']}) - {channel(c) for c in prefs['unfollow']}
            return chat.feed(prefs['author'], self._handle(prefs['author']), prefs['read'], None if courses is None else set(courses), seen,
                             int(time.time() * 1000) if now is None else now, limit)

    def saved(self):
        """D347: the person's saved messages, the latest first (the list is private: `prefs.saved`)."""
        with self.lock:
            chat, prefs = self.chat(), self.prefs()
            return {'messages': chat.saved(prefs['saved'])}

    def threads(self):
        """D340 (D6): the threads with live messages, for a course's page. Looking makes nothing: a copy
        that never used the chat has no log and no pseudonym file, and gets none here."""
        with self.lock:
            if self._chat is None and not (self.db_path.exists() and self.prefs_path.exists()):
                return {'threads': []}
            chat, prefs = self.chat(), self.prefs()
            return {'threads': chat.threads(chat.stats(prefs['author'], prefs['read']))}

    def state(self):
        with self.lock:
            chat, prefs = self.chat(), self.prefs()
            author = prefs['author']
            mine = chat.profiles.get(author)
            shown = self._profile(author)
            tag = model.default_profile(author)['tag']
            stats = chat.stats(author, prefs['read'], self._handle(author))  # D347: mentions
            return {'me': {'author': author, 'name': shown['name'], 'color': shown['color'], 'tag': tag, 'mod': chat.is_mod(author),
                           'logged': mine is not None, 'fingerprint': ' '.join(author[i:i + 4] for i in range(0, 16, 4))},
                    **chat.structure(author),
                    'owned': chat.owned(author),
                    'stats': stats,
                    'threads': chat.threads(stats),  # D340: the exam sessions' threads with messages
                    'profiles': {a: {**p, 'tag': model.default_profile(a)['tag']} for a, p in chat.profiles.items()},
                    'moderators': chat.moderators(),  # D347
                    'saved': prefs['saved'],
                    'prefs': {k: prefs[k] for k in PREF_KEYS},
                    'seq': chat.seq, 'events': chat.count, 'skipped': self.skipped,
                    'reactions': list(model.REACTIONS), 'colors': list(model.COLORS),
                    'limits': {k: model.MAX[k] for k in ('channel_name', 'category_name', 'topic', 'text', 'profile_name', 'categories', 'channels',
                                                         'channels_per_author', 'categories_per_author')},
                    'transport': self.lan.status() if self.lan is not None else {'mode': 'lan', 'on': False},
                    'relay': ({**self.relay.status(), 'available': True} if self.relay is not None
                              else self._relay_off())}


def _body(handler):
    length = handler.one('Content-Length')
    if (handler.headers.get_all('Transfer-Encoding') or not length or not length.isascii() or not length.isdecimal()
            or len(length) > len(str(LIMIT)) or int(length) > LIMIT or handler.one('Content-Type') != 'application/json'):
        raise ValueError('invalid body')
    raw = handler.rfile.read(int(length))
    if len(raw) != int(length):
        raise ValueError('short body')
    data = json.loads(raw, object_pairs_hook=pairs, parse_float=reject, parse_constant=reject)
    if type(data) is not dict:
        raise ValueError('invalid body')
    return data


def handle(handler, method):
    """Serve one chat route; True if the path was one of them."""
    s, path = handler.server, handler.path
    if method != 'POST' or path not in POSTS:
        return False
    if not s.chat_slot.acquire(timeout=2):
        handler.deny(429)
        return True
    try:
        data = _body(handler)
        if path == '/api/chat/state':
            if data:
                return handler.deny(400) or True
            result = s.chat.state()
        elif path == '/api/chat/threads':
            if data:
                return handler.deny(400) or True
            result = s.chat.threads()
        elif path == '/api/chat/saved':
            if data:
                return handler.deny(400) or True
            result = s.chat.saved()
        elif path == '/api/chat/messages':
            result = s.chat.messages(data)
        elif path == '/api/chat/search':
            result = s.chat.search(data)
        elif path == '/api/chat/notices':
            result = s.chat.notices(data)
        elif path == '/api/chat/members':
            result = s.chat.members(data)
        elif path == '/api/chat/op':
            result = s.chat.op(data)
        else:
            result = s.chat.set_prefs(data)
        return handler.reply(200, result) or True
    except model.Inapplicable:
        handler.deny(409)
    except OverflowError:
        handler.deny(413)
    except (ValueError, TypeError, RecursionError):
        handler.deny(400)
    except (OSError, sqlite3.Error):
        handler.deny(503)
    finally:
        s.chat_slot.release()
    return True
