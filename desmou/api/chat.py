"""Store and HTTP routes of the DesMou chat (USER D186, D185; model in desmou.community.chat).

The log is community data: ``<root>/community/chat.sqlite3`` holds the events, nothing else; it
is the part that a later transport would replicate (DESMOU_CHAT.md). The person's own side is
private: ``<root>/private/chat.json`` keeps the author key of the pseudonym and the view
preferences (followed courses, last read message per channel, collapsed categories). Nothing is
sent anywhere: there is no network code here (S004 P2).

Every route needs the session header and DesMou's exact Origin (checked by the server like every
private API), takes strict JSON (no floats, no duplicate keys) and exact fields.
"""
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

POSTS = ('/api/chat/state', '/api/chat/messages', '/api/chat/op', '/api/chat/prefs')
LIMIT = 32768
COURSE = re.compile(r'ntua-ece:course:[0-9]{1,12}')
SEMESTER = re.compile(r'sem:[0-9]{1,2}')
PREF_LIMITS = {'follow': 500, 'unfollow': 500, 'read': 2000, 'collapsed': 120}


def _valid_prefs(prefs):
    model.require(type(prefs) is dict and set(prefs) <= set(PREF_LIMITS), 'invalid chat preferences')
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


class ChatAPI:
    def __init__(self, root=None):
        self.paths = WorkspacePaths(default_root() if root is None else Path(root))
        self.lock = threading.RLock()
        self._chat = None
        self._prefs = None
        self.skipped = 0  # stored events that were damaged or did not apply on load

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
        """The folded state, built on first use (lazy: nothing at startup)."""
        if self._chat is None:
            db, chat, skipped, events = self._open(), model.Chat(), 0, []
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
            self._chat, self.skipped = chat, skipped
        return self._chat

    def prefs(self):
        if self._prefs is None:
            value = None
            try:
                raw = self.prefs_path.read_bytes() if self.prefs_path.is_file() and not self.prefs_path.is_symlink() else None
                if raw is not None:
                    value = json.loads(raw, object_pairs_hook=pairs, parse_float=reject, parse_constant=reject)
                    if not (type(value) is dict and set(value) == {'v', 'author', *PREF_LIMITS} and value['v'] == 1
                            and type(value['author']) is str and model.HEX32.fullmatch(value['author'])):
                        value = None
                    else:
                        _valid_prefs({k: value[k] for k in PREF_LIMITS})
            except (OSError, ValueError, UnicodeDecodeError, RecursionError):
                value = None
            if value is None:  # first use (or an unreadable file): a new pseudonym, nothing to set up (D185)
                value = {'v': 1, 'author': secrets.token_hex(16), 'follow': [], 'unfollow': [], 'read': {}, 'collapsed': []}
                self._write_prefs(value)
            self._prefs = value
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
        return eid, seq

    def op(self, request):
        """{kind, body}: one event by the person; the new state."""
        model.require(type(request) is dict and set(request) == {'kind', 'body'} and request['kind'] in model.KINDS)
        with self.lock:
            author = self.prefs()['author']
            model.validate_body(request['kind'], request['body'])
            if request['kind'] == 'msg.post' and author not in self.chat().profiles:
                p = model.default_profile(author)  # the pseudonym goes with the first message
                self._append('profile.set', {'name': p['name'], 'color': p['color']}, author)
            eid, seq = self._append(request['kind'], request['body'], author)
            return {'id': eid, 'seq': seq, 'state': self.state()}

    def set_prefs(self, request):
        """Some of {follow, unfollow, read, collapsed}, each replaced as a whole."""
        _valid_prefs(request)
        model.require(len(request) > 0, 'invalid chat preferences')
        with self.lock:
            value = {**self.prefs(), **request}
            self._write_prefs(value)
            self._prefs = value
            return {'prefs': {k: value[k] for k in PREF_LIMITS}}

    def messages(self, request):
        model.require(type(request) is dict and set(request) == {'ch', 'before', 'limit'} and model.channel_id(request['ch'])
                      and (request['before'] is None or model.object_id(request['before']))
                      and type(request['limit']) is int and 1 <= request['limit'] <= 200)
        with self.lock:
            return self.chat().page(request['ch'], request['before'], request['limit'])

    def state(self):
        with self.lock:
            chat, prefs = self.chat(), self.prefs()
            author = prefs['author']
            mine = chat.profiles.get(author)
            default = model.default_profile(author)
            return {'me': {'author': author, 'name': (mine or default)['name'], 'color': (mine or default)['color'], 'tag': default['tag'],
                           'logged': mine is not None},
                    **chat.structure(),
                    'stats': chat.stats(author, prefs['read']),
                    'profiles': {a: {**p, 'tag': model.default_profile(a)['tag']} for a, p in chat.profiles.items()},
                    'prefs': {k: prefs[k] for k in PREF_LIMITS},
                    'seq': chat.seq, 'events': chat.count, 'skipped': self.skipped,
                    'reactions': list(model.REACTIONS), 'colors': list(model.COLORS),
                    'limits': {k: model.MAX[k] for k in ('channel_name', 'category_name', 'topic', 'text', 'profile_name', 'categories', 'channels')},
                    'transport': None}  # nothing leaves this computer (D186)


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
        elif path == '/api/chat/messages':
            result = s.chat.messages(data)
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
