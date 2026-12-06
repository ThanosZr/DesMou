"""The «Τι νέο» feed (plan D, D360–D362; design in docs/DESMOU_PULL_DESIGN.md): what is new for the person, built only from what this
computer already holds, with two read-only questions and one private mark.

- ``POST /api/feed/state {courses, limit}``: the chat's part (what replies to the person or names them; the other unread messages of the
  followed courses and their exam threads, see ``Chat.feed``) and the catalogue's part (the files the last public sync added since the
  person last looked: the Git blob SHAs of the snapshot they saw against the current one, with no file read), and the marks.
- ``POST /api/feed/seen {seq, snap}``: the one write, a private mark in ``private/feed.json`` (0600, atomic): the position of the chat's log
  and the id of the public snapshot the person has seen. Never an event, never sent anywhere; the mark only moves forward.

No new event kind and no change to the chat protocol or the relay: the feed reads the fold in memory and the public cache's manifests.
Nothing is fetched for it beyond the syncs the person already runs; no account, no tracking, no ranking: the order is time.
"""
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import threading

from desmou.api import chat as chat_http
from desmou.community import chat as model
from desmou.library import WorkspacePaths, default_root, directory
from desmou.portable import pairs, reject
from desmou.sync import IntegrityError, PublicCache

POSTS = ('/api/feed/state', '/api/feed/seen')
COURSE_CHANNEL = re.compile(r'course:[0-9]{1,12}')
SNAPSHOT = re.compile(r'[0-9a-f]{64}')
MAX_COURSES = 500  # as the chat's `follow`
MAX_FILES = 500  # the paths of new files one answer carries (the count is exact)


SOURCE = 'mplas'  # the exam repository's tree: the papers and the solutions


def _no_files(**extra):
    return {'ok': True, 'snap': None, 'since': None, 'count': 0, 'added': [], 'more': False, **extra}


def new_files(old, current, limit=None):
    """The files `current` (a snapshot's manifest) holds that `old` did not: by the Git blob SHA, so a file only moved or renamed is not new
    and one whose content changed is (a copy of a known file's exact content under a new path is not new either: the difference is of contents); a hidden file (``.gitkeep``) is not a paper. Sorted by path. {'count', 'added': [{path, sha}], 'more'}."""
    limit = MAX_FILES if limit is None else limit

    def blobs(manifest):
        return [e for e in (manifest.get(SOURCE) or {}).get('entries', ()) if e.get('type') == 'blob' and not e['path'].rsplit('/', 1)[-1].startswith('.')]
    known = {e['sha'] for e in blobs(old)}
    added = sorted(({'path': e['path'], 'sha': e['sha']} for e in blobs(current) if e['sha'] not in known), key=lambda e: e['path'])
    return {'count': len(added), 'added': added[:limit], 'more': len(added) > limit}


def _valid_marks(value):
    return (type(value) is dict and set(value) == {'v', 'seen', 'snap'} and value['v'] == 1
            and type(value['seen']) is int and 0 <= value['seen'] < 2 ** 53
            and (value['snap'] is None or type(value['snap']) is str and SNAPSHOT.fullmatch(value['snap']) is not None))


class FeedAPI:
    def __init__(self, root, chat):
        self.paths = WorkspacePaths(default_root() if root is None else Path(root))
        self.chat = chat  # desmou.api.chat.ChatAPI: the fold and the read marks
        self.lock = threading.RLock()
        self._marks = None
        self._diff = None  # ((old, current), result): the last difference, kept while neither snapshot changes

    @property
    def marks_path(self):
        return self.paths.private / 'feed.json'

    # ------------------------------------------------------------------ the private marks
    def marks(self):
        """{'v', 'seen', 'snap'}: where the person last looked. A missing or damaged file is a person who never looked (nothing is lost:
        the next look is the first)."""
        if self._marks is None:
            value = None
            try:
                if self.marks_path.is_file() and not self.marks_path.is_symlink():
                    value = json.loads(self.marks_path.read_bytes(), object_pairs_hook=pairs, parse_float=reject, parse_constant=reject)
            except (OSError, ValueError, UnicodeDecodeError, RecursionError):
                value = None
            self._marks = value if _valid_marks(value) else {'v': 1, 'seen': 0, 'snap': None}
        return self._marks

    def _write(self, value):
        directory(self.paths.root)
        directory(self.paths.private)
        tmp = self.marks_path.with_name('.feed.json.%s.tmp' % secrets.token_hex(4))
        fd = os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        try:
            with os.fdopen(fd, 'wb') as f:
                f.write(json.dumps(value, sort_keys=True).encode('utf-8'))
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.marks_path)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise

    def seen(self, request):
        """{seq, snap}: the person has looked at the feed as it stood at the position `seq` of the chat's log and the public snapshot `snap`
        (None: the chat's only). The marks only move forward in `seq`; a `snap` replaces the earlier one. Written only when something changes."""
        model.require(type(request) is dict and set(request) == {'seq', 'snap'} and type(request['seq']) is int and 0 <= request['seq'] < 2 ** 53
                      and (request['snap'] is None or type(request['snap']) is str and SNAPSHOT.fullmatch(request['snap']) is not None))
        with self.lock:
            old = self.marks()
            value = {'v': 1, 'seen': max(old['seen'], request['seq']), 'snap': old['snap'] if request['snap'] is None else request['snap']}
            if value != old:
                self._write(value)
                self._marks = value
            return {'marks': {k: value[k] for k in ('seen', 'snap')}}

    # ------------------------------------------------------------------ the catalogue's part
    def files(self, since):
        """What the last syncs added to the exam files since the snapshot `since` the person saw (None: they never looked: nothing old is
        news, so only the id of the snapshot is said). Reads two manifests of the public cache, never a file; a cache that does not exist is
        not made by the question. A damaged or unknown snapshot says nothing new and the next mark repairs it."""
        cache_file = self.paths.public_cache / 'public-v1.sqlite3'
        if not cache_file.is_file() or cache_file.is_symlink():
            return _no_files()
        try:
            cache = PublicCache(self.paths.root)
            with cache.db() as db:
                row = db.execute('SELECT id FROM current').fetchone()
            current = row[0] if row else None
            if current is None or since is None or since == current:
                return _no_files(snap=current, since=since)
            key = (since, current)
            if self._diff is None or self._diff[0] != key:
                self._diff = (key, new_files(cache.snapshot(since), cache.snapshot(current)))
            return {'ok': True, 'snap': current, 'since': since, **self._diff[1]}
        except (KeyError, IntegrityError, ValueError, TypeError, OSError, sqlite3.Error):
            return _no_files(ok=False)

    # ------------------------------------------------------------------ the feed
    def state(self, request):
        """{courses, limit}: `courses` are the ``course:<n>`` channels of the courses the person follows (None: all; the page knows the
        favourites), `limit` the replies and mentions asked for (at most 200). A read: the only write is `seen`, made by the page when it shows the feed."""
        model.require(type(request) is dict and set(request) == {'courses', 'limit'} and type(request['limit']) is int and 1 <= request['limit'] <= model.MAX['feed_rows']
                      and (request['courses'] is None or type(request['courses']) is list and len(request['courses']) <= MAX_COURSES
                           and len(set(request['courses'])) == len(request['courses'])
                           and all(type(c) is str and COURSE_CHANNEL.fullmatch(c) for c in request['courses'])))
        with self.lock:
            marks = self.marks()
            return {'marks': {k: marks[k] for k in ('seen', 'snap')},
                    'chat': self.chat.feed(request['courses'], request['limit'], marks['seen']),
                    'files': self.files(marks['snap'])}


def handle(handler, method):
    """Serve one feed route; True if the path was one of them."""
    s, path = handler.server, handler.path
    if method != 'POST' or path not in POSTS:
        return False
    if not s.feed_slot.acquire(timeout=2):
        handler.deny(429)
        return True
    try:
        data = chat_http._body(handler)
        result = s.feed.state(data) if path == '/api/feed/state' else s.feed.seen(data)
        return handler.reply(200, result) or True
    except model.Inapplicable:
        handler.deny(409)
    except (ValueError, TypeError, RecursionError):
        handler.deny(400)
    except (OSError, sqlite3.Error):
        handler.deny(503)
    finally:
        s.feed_slot.release()
    return True
