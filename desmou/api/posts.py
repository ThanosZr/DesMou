"""Profiles and posts for chosen friends: the store and the routes (D413, D414; slice S1 of docs/DESMOU_PEOPLE_POSTS_DESIGN.md).

`PmAPI` (desmou/api/pm.py) inherits `PostsMixin`: a post travels as the private conversations' envelopes, between the same friends,
through the same transports (the local one, and the LAN private exchange of desmou.community.pm_lan when its own switch is on). What has
to be right cryptographically is desmou.community.posts (the card, the signed post, the pieces under a content key).

Everything here is the **private scope**:
- ``private/posts.json`` (0600, atomic): my card and the visibility of each field, its revision and to whom it was sent, the saved
  audiences (their names are never sent), the switch of the LAN private exchange;
- ``private/posts.sqlite3``: my posts with their content keys and their audience (who got the key, who was withdrawn), the posts and cards
  my friends sent me, the ♥ on my posts, the pieces of a post still arriving;
- ``private/posts-media/``: the pictures, by their SHA-256 (0600).
Never an event of the public log, never in a shared copy or an export.

Routes, all POST, session and Origin checked like every private API: ``/api/posts/state``, ``card``, ``media`` (the bytes of one picture,
re-encoded by the page), ``file``, ``create``, ``audience``, ``delete``, ``like``, ``list``, ``profile``, ``audiences``, ``lan``,
``rehearsal``, ``sync``, ``open`` (a link a post or a card here holds, in the person's own browser: never fetched by DesMou, never in
a frame of it).
"""
import hashlib
import json
import os
import secrets
import sqlite3
import struct
import threading
import time
import zlib

from desmou.api.pm_groups import _fields, _flag, _id
from desmou.community import chat as model
from desmou.community import pm, posts as P
from desmou.community.pm_lan import Outbox
from desmou.library import connect, directory, new_file, transaction
from desmou.portable import pairs, reject

ROUTES = ('state', 'card', 'media', 'file', 'create', 'audience', 'delete', 'like', 'list', 'profile', 'audiences', 'lan', 'rehearsal', 'sync', 'open')
POSTS = tuple('/api/posts/' + r for r in ROUTES)
MAX_MINE = 1000
MAX_RECEIVED = 2000
MAX_PENDING = 200
PENDING_MS = 30 * 24 * 3600 * 1000
MAX_AUDIENCES = 20
MAX_AUDIENCE_NAME = 40
MAX_STAGED_MS = 3600 * 1000
PAGE = 30
SKEW_MS = 5 * 60 * 1000
DEFAULT_VIS = {k: 'friends' for k in P.FIELDS}
EMPTY_CARD = {'school': None, 'role': None, 'year': None, 'bio': '', 'links': [], 'avatar': None, 'gh': None}

# The rehearsal partners' profiles and first posts (D385 names; honest: each says it is a rehearsal copy, D413 §4.4).
PARTNER_CARDS = {
    'elena': {'school': 'ece', 'role': 'student', 'year': 3, 'gh': None,
              'bio': {'el': 'Δοκιμαστικό αντίγραφο του DesMou σε αυτόν τον υπολογιστή: δεν είμαι άνθρωπος. Βλέπω μόνο ό,τι μου δείχνεις.',
                      'en': 'A rehearsal copy of DesMou on this computer: not a person. I see only what you show me.'}},
    'petros': {'school': 'chem', 'role': 'alumnus', 'year': None, 'gh': None,
               'bio': {'el': 'Το δεύτερο δοκιμαστικό αντίγραφο. Αν δεν με διαλέξεις σε ένα post, δεν μπορώ να το ανοίξω.',
                       'en': 'The second rehearsal copy. If you do not choose me for a post, I cannot open it.'}},
}
PARTNER_POSTS = {
    'elena': {'el': 'Πρώτο post της πρόβας: το έστειλα μόνο σε σένα, κρυπτογραφημένο με δικό του κλειδί. Η εικόνα φτιάχτηκε εδώ, χωρίς τοποθεσία.',
              'en': 'The rehearsal’s first post: sent only to you, encrypted under a key of its own. The picture was made here, with no location.'},
    'petros': {'el': 'Μοιράζομαι έναν σύνδεσμο χωρίς να διαβαστεί η σελίδα του: τα tracking της διεύθυνσης αφαιρέθηκαν.',
               'en': 'Sharing a link without its page being read: the address’s tracking parameters were removed.'},
}
PARTNER_SHARE = {'url': 'https://www.linkedin.com/company/ntua/?utm_source=share&utm_medium=member_desktop&trk=public_profile',
                 'title': {'el': 'ΕΜΠ στο LinkedIn (παράδειγμα της πρόβας)', 'en': 'NTUA on LinkedIn (a rehearsal example)'}}


def _png(width, height, top, bottom):
    """A small gradient picture made here (no file, no location): the rehearsal's first post."""
    rows = []
    for y in range(height):
        t = y / max(1, height - 1)
        r, g, b = (round(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        rows.append(b'\x00' + bytes((r, g, b)) * width)

    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data) & 0xFFFFFFFF)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', width, height, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(b''.join(rows), 9)) + chunk(b'IEND', b''))


class PostsMixin:
    # ------------------------------------------------------------------ storage
    @property
    def posts_path(self):
        return self.paths.private / 'posts.json'

    @property
    def posts_db_path(self):
        return self.paths.private / 'posts.sqlite3'

    @property
    def media_dir(self):
        return self.paths.private / 'posts-media'

    def outbox(self):
        """The envelopes this copy wrote, kept for the LAN private exchange (only the person's own copy keeps them)."""
        if getattr(self, '_outbox', None) is None:
            self._outbox = Outbox(self.paths.private / 'pm-lan.sqlite3', self.clock)
        return self._outbox

    def _pfresh(self):
        return {'v': 1, 'card': dict(EMPTY_CARD), 'vis': dict(DEFAULT_VIS), 'rev': 0, 'sent': {}, 'audiences': {}, 'lan': False, 'greeted': False}

    def pstate(self):
        if getattr(self, '_pstate', None) is None:
            value = None
            try:
                if self.posts_path.is_file() and not self.posts_path.is_symlink():
                    value = json.loads(self.posts_path.read_bytes(), object_pairs_hook=pairs, parse_float=reject, parse_constant=reject)
                    model.require(type(value) is dict and value.get('v') == 1 and set(value) == set(self._pfresh()))
                    P.check_vis(value['vis'])
                    P.check_card({'v': 1, 'rev': max(1, value['rev']), 'name': 'x', 'color': model.COLORS[0], **value['card']})
                    model.require(type(value['rev']) is int and value['rev'] >= 0 and type(value['sent']) is dict and type(value['audiences']) is dict
                                  and type(value['lan']) is bool and type(value['greeted']) is bool)
            except (OSError, ValueError, UnicodeDecodeError, RecursionError, TypeError, KeyError):
                if self.posts_path.exists():
                    try:
                        self.posts_path.replace(self.posts_path.with_name('posts.json.damaged-%d' % int(time.time())))
                    except OSError:
                        pass
                value = None
            if value is None:
                value = self._pfresh()
                self._pwrite(value)
            self._pstate = value
        return self._pstate

    def _pwrite(self, value=None):
        value = self._pstate if value is None else value
        directory(self.paths.root)
        directory(self.paths.private)
        tmp = self.posts_path.with_name('.posts.json.%s.tmp' % secrets.token_hex(4))
        fd = os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        try:
            with os.fdopen(fd, 'wb') as f:
                f.write(json.dumps(value, ensure_ascii=False, sort_keys=True).encode('utf-8'))
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.posts_path)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise

    def _pdb(self):
        directory(self.paths.private)
        if not self.posts_db_path.exists():
            new_file(self.posts_db_path)
        db = connect(self.posts_db_path)
        db.execute('CREATE TABLE IF NOT EXISTS posts (id TEXT PRIMARY KEY, by TEXT NOT NULL, mine INTEGER NOT NULL, at INTEGER NOT NULL, got INTEGER NOT NULL, '
                   'text TEXT NOT NULL, share TEXT, media TEXT NOT NULL, course TEXT, key TEXT NOT NULL, c INTEGER NOT NULL, h TEXT NOT NULL, '
                   'state TEXT NOT NULL, liked INTEGER NOT NULL DEFAULT 0, pieces TEXT NOT NULL DEFAULT \'[]\')')
        db.execute('CREATE INDEX IF NOT EXISTS posts_by ON posts (by, at)')
        db.execute('CREATE TABLE IF NOT EXISTS audience (post TEXT NOT NULL, fid TEXT NOT NULL, eid TEXT NOT NULL, raw BLOB NOT NULL, status TEXT NOT NULL, '
                   'at INTEGER NOT NULL, PRIMARY KEY (post, fid))')
        db.execute('CREATE INDEX IF NOT EXISTS audience_eid ON audience (eid)')
        db.execute('CREATE TABLE IF NOT EXISTS plikes (post TEXT NOT NULL, fid TEXT NOT NULL, PRIMARY KEY (post, fid))')
        db.execute('CREATE TABLE IF NOT EXISTS pieces (post TEXT NOT NULL, i INTEGER NOT NULL, data BLOB NOT NULL, PRIMARY KEY (post, i))')
        db.execute('CREATE TABLE IF NOT EXISTS cards (fid TEXT PRIMARY KEY, rev INTEGER NOT NULL, card TEXT NOT NULL, at INTEGER NOT NULL)')
        return db

    # ------------------------------------------------------------------ pictures on disk (content-addressed)
    def _media_path(self, h):
        P.hex_id(h, 32)
        return self.media_dir / h

    def _media_put(self, data):
        h = hashlib.sha256(data).hexdigest()
        path = self._media_path(h)
        if not path.exists():
            directory(self.media_dir)
            tmp = self.media_dir / ('.%s.%s.tmp' % (h, secrets.token_hex(4)))
            fd = os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            try:
                with os.fdopen(fd, 'wb') as f:
                    f.write(data)
                os.replace(tmp, path)
            except BaseException:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
                raise
        return h

    def _media_get(self, h):
        path = self._media_path(h)
        model.require(path.is_file() and not path.is_symlink(), 'no such picture')
        data = path.read_bytes()
        model.require(hashlib.sha256(data).hexdigest() == h, 'a damaged picture')
        return data

    def _media_gc(self, db):
        """Pictures no post holds any more (a deleted post; a picture staged more than an hour ago and never posted)."""
        if not self.media_dir.is_dir():
            return
        used = set()
        for row in db.execute('SELECT media FROM posts'):
            used.update(m['h'] for m in json.loads(row['media']))
        staged = getattr(self, '_staged', {})
        for path in self.media_dir.iterdir():
            if path.name.startswith('.') or path.name in used or self.now() - staged.get(path.name, -MAX_STAGED_MS) < MAX_STAGED_MS:
                continue
            try:
                path.unlink()
            except OSError:
                pass

    # ------------------------------------------------------------------ the card
    def _bundle_name(self):
        _, _, _, bundle = self.keys()
        return bundle['name'], bundle['color']

    def _my_card(self):
        s = self.pstate()
        name, color = self._bundle_name()
        return {'v': 1, 'rev': max(1, s['rev']), 'name': name, 'color': color, **s['card']}

    def _friends_for_posts(self):
        """The friends a post or a card can go to: not a hidden group peer, not blocked."""
        return {fid: f for fid, f in self.state()['friends'].items() if not f.get('peer') and not f['blocked']}

    def _posts_cards_out(self):
        """My card to every friend who has an older one (or none): only the fields marked «Φίλοι»."""
        s = self.pstate()
        if s['rev'] == 0:
            return False
        sent = False
        card = P.shared_card(self._my_card(), s['vis'])
        for fid in self._friends_for_posts():
            if s['sent'].get(fid, 0) >= s['rev']:
                continue
            try:
                self._send(fid, {'k': 'pc', 'c': card})
            except (model.Inapplicable, ValueError):
                continue
            s['sent'][fid] = s['rev']
            sent = True
        if sent:
            self._pwrite()
            self._write()
        return sent

    def posts_card(self, data):
        """{card, vis}: my profile. Name and colour are the chat's (public); the other fields go to friends or stay here, field by field."""
        _fields(data, ('card', 'vis'))
        card, vis = data['card'], data['vis']
        model.require(type(card) is dict and set(card) == set(EMPTY_CARD), 'invalid card')
        model.require(type(card['links']) is list and len(card['links']) <= P.MAX_LINKS, 'invalid links')
        links = []
        for link in card['links']:
            model.require(type(link) is dict and set(link) == {'url'}, 'invalid link')
            url, _ = P.clean_url(link['url'].strip() if type(link['url']) is str else link['url'])
            links.append({'site': P.site_of(url), 'url': url})
        card = {**card, 'links': links, 'bio': card['bio'].strip() if type(card['bio']) is str else card['bio']}
        avatar = card['avatar']
        if type(avatar) is dict and set(avatar) == {'t', 'd'} and type(avatar['d']) is str:  # the same pass as a post's pictures
            data = P.strip_meta(P.unb64(avatar['d'], P.MAX_AVATAR * 2))
            card['avatar'] = {'t': P.image_type(data), 'd': P.b64(data)}
        with self.lock:
            s = self.pstate()
            P.check_vis(vis)
            P.check_card({'v': 1, 'rev': s['rev'] + 1, 'name': self._bundle_name()[0], 'color': self._bundle_name()[1], **card})
            if card != s['card'] or vis != s['vis'] or s['rev'] == 0:
                s['card'], s['vis'], s['rev'] = card, vis, s['rev'] + 1
                self._pwrite()
                self._posts_cards_out()
            return self.posts_view()

    # ------------------------------------------------------------------ pictures from the page
    def posts_media(self, raw):
        """The bytes of one picture the page re-encoded (canvas): a JPEG, PNG or WebP; any metadata segment still in it (some encoders write
        EXIF of their own) is taken out here, so no place or camera is kept or sent. Kept until posted."""
        kind = P.image_type(raw)
        model.require(kind is not None and len(raw) <= P.MAX_CONTAINER, 'not a picture')
        stripped = P.strip_meta(raw)
        raw, removed = stripped, len(raw) - len(stripped)
        with self.lock:
            h = self._media_put(raw)
            self._staged = {k: v for k, v in getattr(self, '_staged', {}).items() if self.now() - v < MAX_STAGED_MS}
            self._staged[h] = self.now()
            return {'h': h, 't': kind, 'size': len(raw), 'removed': removed}

    def posts_file(self, data):
        """(bytes, type) of a picture a post here holds (mine or received), or one staged for the composer."""
        _fields(data, ('h',))
        with self.lock:
            h = P.hex_id(data['h'], 32)
            db = self._pdb()
            try:
                held = any(m['h'] == h for row in db.execute('SELECT media FROM posts WHERE state = ?', ('ok',)) for m in json.loads(row['media']))
            finally:
                db.close()
            model.require(held or h in getattr(self, '_staged', {}), 'no such picture')
            raw = self._media_get(h)
            return raw, P.image_type(raw)

    # ------------------------------------------------------------------ a post for chosen friends
    def _audience_ids(self, audience):
        friends = self._friends_for_posts()
        model.require(type(audience) is list and 0 < len(audience) <= len(friends) and len(set(audience)) == len(audience), 'choose who sees it')
        for fid in audience:
            model.require(_id(fid) in friends, 'not a friend')
        return audience

    def _key_to(self, db, pid, key, c, h, fid):
        """The content key, sealed 1:1 to one friend (``pk``); the envelope is kept so it can be withdrawn while nobody fetched it."""
        eid, raw, _ = self._send(fid, {'k': 'pk', 'id': pid, 'key': key, 'c': c, 'h': h})
        db.execute('INSERT OR REPLACE INTO audience (post, fid, eid, raw, status, at) VALUES (?, ?, ?, ?, ?, ?)', (pid, fid, eid, raw, 'queued', self.now()))

    def posts_create(self, data):
        """{text, share, media, audience}: a post sealed once under its own key; the key to each chosen friend. ``share`` {url, title, note}
        is built from what the person brought (nothing fetched; tracking parameters removed); ``media`` the pictures staged by ``media``."""
        _fields(data, ('text', 'share', 'media', 'audience'))
        text, share, media = data['text'], data['share'], data['media']
        model.require(type(text) is str and len(text) <= P.MAX_TEXT, 'invalid text')
        text = text.strip()
        model.require(type(media) is list and len(media) <= P.MAX_MEDIA and all(type(m) is dict and set(m) == {'h'} for m in media), 'invalid pictures')
        model.require(len({m['h'] for m in media}) == len(media), 'the same picture twice')
        removed = []
        if share is not None:
            model.require(type(share) is dict and set(share) == {'url', 'title', 'note'} and type(share['title']) is str and type(share['note']) is str, 'invalid share')
            url, removed = P.clean_url(share['url'].strip() if type(share['url']) is str else share['url'])
            share = {'url': url, 'site': P.site_of(url), 'title': share['title'].strip(), 'note': share['note'].strip()}
        with self.lock:
            audience = self._audience_ids(data['audience'])
            seed, ed_pub, _, _ = self.keys()
            pictures = [self._media_get(P.hex_id(m['h'], 32)) for m in media]
            items = [{'t': P.image_type(d), 'name': '', 'size': len(d), 'h': m['h']} for m, d in zip(media, pictures)]
            pid = P.new_id()
            post = {'v': 1, 'k': 'post', 'id': pid, 'by': ed_pub.hex(), 'at': self.now(), 'text': text, 'share': share, 'media': items, 'course': None}
            container = P.pack(P.sign_post(seed, post), pictures)
            key, h = P.new_key(), hashlib.sha256(container).hexdigest()
            pieces = P.seal_pieces(key, pid, container)
            db = self._pdb()
            try:
                model.require(db.execute('SELECT COUNT(*) FROM posts WHERE mine = 1').fetchone()[0] < MAX_MINE, 'too many posts')
                for mb, raw in pieces:
                    self._put(mb, raw)
                with transaction(db):
                    db.execute('INSERT INTO posts (id, by, mine, at, got, text, share, media, course, key, c, h, state, pieces) VALUES (?, ?, 1, ?, ?, ?, ?, ?, NULL, ?, ?, ?, ?, ?)',
                               (pid, post['by'], post['at'], post['at'], text, json.dumps(share, ensure_ascii=False) if share else None,
                                json.dumps(items), key.hex(), len(pieces), h, 'ok', json.dumps([mb for mb, _ in pieces])))
                    for fid in audience:
                        self._key_to(db, pid, key.hex(), len(pieces), h, fid)
                self._write()
                for m in media:
                    getattr(self, '_staged', {}).pop(m['h'], None)
                return {'post': self._post_view(db, pid), 'removed': removed}
            finally:
                db.close()

    def _withdraw(self, db, row):
        """A key nobody fetched yet leaves the transport and the outbox (local and LAN only, D413 §4.2)."""
        raw = bytes(row['raw'])
        mb = pm.parse_envelope(raw)[0]
        dropped = self.hub.drop(mb, raw) if hasattr(self.hub, 'drop') else False
        self.outbox().drop(mb, raw)
        db.execute('DELETE FROM audience WHERE post = ? AND fid = ?', (row['post'], row['fid']))
        return dropped

    def posts_audience(self, data):
        """{id, add, remove}: who sees one of my posts, for later readers. A friend added gets the key; a friend removed before fetching it
        is withdrawn; **what was delivered cannot be called back** (the friend keeps it, and the answer says so)."""
        _fields(data, ('id', 'add', 'remove'))
        with self.lock:
            pid = P.hex_id(data['id'])
            db = self._pdb()
            try:
                row = db.execute('SELECT * FROM posts WHERE id = ? AND mine = 1', (pid,)).fetchone()
                model.require(row is not None, 'not your post')
                current = {r['fid']: r for r in db.execute('SELECT * FROM audience WHERE post = ?', (pid,))}
                add = [f for f in self._ids(data['add']) if f not in current or current[f]['status'] == 'removed']
                remove = [f for f in self._ids(data['remove']) if f in current]
                friends = self._friends_for_posts()
                kept = []
                with transaction(db):
                    for fid in add:
                        model.require(fid in friends, 'not a friend')
                        if fid in current and current[fid]['status'] == 'removed':
                            db.execute('UPDATE audience SET status = ? WHERE post = ? AND fid = ?', ('delivered', pid, fid))
                        else:
                            self._key_to(db, pid, row['key'], row['c'], row['h'], fid)
                    for fid in remove:
                        r = current[fid]
                        if r['status'] == 'queued':
                            self._withdraw(db, r)
                            try:  # a copy on this same computer may have read it already: it is asked to delete it
                                self._send(fid, {'k': 'pd', 'id': pid})
                            except (model.Inapplicable, ValueError):
                                pass
                        elif r['status'] == 'delivered':
                            db.execute('UPDATE audience SET status = ? WHERE post = ? AND fid = ?', ('removed', pid, fid))
                            kept.append(fid)
                self._write()
                return {'post': self._post_view(db, pid), 'kept': kept}
            finally:
                db.close()

    @staticmethod
    def _ids(value):
        model.require(type(value) is list and len(value) <= 400 and len(set(value)) == len(value))
        return [_id(v) for v in value]

    def posts_delete(self, data):
        """{id}: my post: ``pd`` to whoever may hold it, withdrawn where nobody fetched it, its pieces out of the transport; a friend's post:
        removed from this computer only."""
        _fields(data, ('id',))
        with self.lock:
            pid = P.hex_id(data['id'])
            db = self._pdb()
            try:
                row = db.execute('SELECT * FROM posts WHERE id = ?', (pid,)).fetchone()
                model.require(row is not None, 'no such post')
                asked = 0
                if row['mine']:
                    for r in db.execute('SELECT * FROM audience WHERE post = ?', (pid,)).fetchall():
                        if r['status'] == 'queued':
                            self._withdraw(db, r)  # not fetched as far as this copy knows; a copy on this computer may have read it, so it is asked too
                        try:
                            self._send(r['fid'], {'k': 'pd', 'id': pid})
                            asked += 1
                        except (model.Inapplicable, ValueError):
                            pass
                    for mb in json.loads(row['pieces']):
                        if hasattr(self.hub, 'drop'):
                            self.hub.drop(mb)
                        self.outbox().drop(mb)
                self._post_forget(db, pid)
                self._write()
                return {'deleted': pid, 'asked': asked}
            finally:
                db.close()

    def _post_forget(self, db, pid):
        with transaction(db):
            for table, column in (('posts', 'id'), ('audience', 'post'), ('plikes', 'post'), ('pieces', 'post')):
                db.execute('DELETE FROM %s WHERE %s = ?' % (table, column), (pid,))
        self._media_gc(db)

    def posts_like(self, data):
        """{id, on}: a ♥ on a friend's post, to its author only (``pl``)."""
        _fields(data, ('id', 'on'))
        _flag(data['on'])
        with self.lock:
            pid = P.hex_id(data['id'])
            db = self._pdb()
            try:
                row = db.execute('SELECT by, liked FROM posts WHERE id = ? AND mine = 0 AND state = ?', (pid, 'ok')).fetchone()
                model.require(row is not None, 'no such post')
                if bool(row['liked']) != data['on']:
                    self._send(row['by'], {'k': 'pl', 'id': pid, 'on': data['on']})
                    db.execute('UPDATE posts SET liked = ? WHERE id = ?', (1 if data['on'] else 0, pid))
                    self._write()
                return {'post': self._post_view(db, pid)}
            finally:
                db.close()

    # ------------------------------------------------------------------ receiving (called by PmAPI._sync_once for pc, pk, pd, pl)
    def _posts_in(self, fid, p, out):
        db = self._pdb()
        try:
            if p['k'] == 'pc':
                card = p['c']
                old = db.execute('SELECT rev FROM cards WHERE fid = ?', (fid,)).fetchone()
                if old is None or card['rev'] > old['rev']:
                    db.execute('INSERT OR REPLACE INTO cards (fid, rev, card, at) VALUES (?, ?, ?, ?)', (fid, card['rev'], json.dumps(card, ensure_ascii=False), self.now()))
            elif p['k'] == 'pk':
                if db.execute('SELECT 1 FROM posts WHERE id = ?', (p['id'],)).fetchone() is None:
                    if db.execute('SELECT COUNT(*) FROM posts WHERE state = ?', ('pending',)).fetchone()[0] >= MAX_PENDING:
                        out['rejected'] += 1
                        return
                    at = min(p['at'], self.now() + SKEW_MS)
                    db.execute('INSERT INTO posts (id, by, mine, at, got, text, share, media, course, key, c, h, state) VALUES (?, ?, 0, ?, ?, ?, NULL, ?, NULL, ?, ?, ?, ?)',
                               (p['id'], fid, at, self.now(), '', '[]', p['key'], p['c'], p['h'], 'pending'))
            elif p['k'] == 'pd':
                row = db.execute('SELECT mine FROM posts WHERE id = ? AND by = ?', (p['id'], fid)).fetchone()
                if row is not None and not row['mine']:
                    self._post_forget(db, p['id'])
            elif p['k'] == 'pl':
                held = db.execute('SELECT 1 FROM audience a JOIN posts p ON p.id = a.post WHERE a.post = ? AND a.fid = ? AND p.mine = 1', (p['id'], fid)).fetchone()
                if held is not None:
                    if p['on']:
                        db.execute('INSERT OR IGNORE INTO plikes (post, fid) VALUES (?, ?)', (p['id'], fid))
                        db.execute('UPDATE audience SET status = ? WHERE post = ? AND fid = ? AND status = ?', ('delivered', p['id'], fid, 'queued'))
                    else:
                        db.execute('DELETE FROM plikes WHERE post = ? AND fid = ?', (p['id'], fid))
        finally:
            db.close()

    def _posts_fetch(self, out):
        """The pieces of the posts whose keys arrived: opened, joined, checked against the hash and the author's signature, then kept."""
        db = self._pdb()
        try:
            db.execute('DELETE FROM posts WHERE state = ? AND got < ?', ('pending', self.now() - PENDING_MS))
            friends = self.state()['friends']
            for row in db.execute('SELECT id, by, key, c, h FROM posts WHERE state = ?', ('pending',)).fetchall():
                friend = friends.get(row['by'])
                if friend is None or friend['blocked']:
                    continue
                key, pid, n = bytes.fromhex(row['key']), row['id'], row['c']
                names = {P.piece_mailbox(key, pid, i): i for i in range(n)}
                have = {r['i'] for r in db.execute('SELECT i FROM pieces WHERE post = ?', (pid,))}
                wanted = [mb for mb, i in names.items() if i not in have]
                rows = []
                for start in range(0, len(wanted), 192):
                    rows += self.hub.poll(wanted[start:start + 192], 0, 2000)
                for _, mb, raw in rows:
                    i = names.get(mb)
                    if i is None or i in have:
                        continue
                    try:
                        chunk = P.open_piece(key, pid, i, n, raw)
                    except ValueError:
                        out['rejected'] += 1
                        continue
                    db.execute('INSERT OR IGNORE INTO pieces (post, i, data) VALUES (?, ?, ?)', (pid, i, chunk))
                    have.add(i)
                if len(have) < n:
                    continue
                chunks = [bytes(r['data']) for r in db.execute('SELECT data FROM pieces WHERE post = ? ORDER BY i', (pid,))]
                try:
                    post, pictures = P.unpack(P.join_pieces(chunks, row['h']), by=row['by'])
                    P.require(post['id'] == pid, 'another post')
                except ValueError:
                    out['rejected'] += 1
                    with transaction(db):
                        db.execute('DELETE FROM pieces WHERE post = ?', (pid,))
                        db.execute('DELETE FROM posts WHERE id = ?', (pid,))
                    continue
                for data in pictures:
                    self._media_put(data)
                at = min(post['at'], self.now() + SKEW_MS)
                with transaction(db):
                    db.execute('UPDATE posts SET at = ?, text = ?, share = ?, media = ?, course = ?, state = ? WHERE id = ?',
                               (at, post['text'], json.dumps(post['share'], ensure_ascii=False) if post['share'] else None, json.dumps(post['media']),
                                post['course'], 'ok', pid))
                    db.execute('DELETE FROM pieces WHERE post = ?', (pid,))
                out.setdefault('pnew', []).append((row['by'], pid))
                out['received'] += 1
            extra = db.execute('SELECT COUNT(*) FROM posts WHERE mine = 0').fetchone()[0] - MAX_RECEIVED
            if extra > 0:
                for r in db.execute('SELECT id FROM posts WHERE mine = 0 ORDER BY at LIMIT ?', (extra,)).fetchall():
                    self._post_forget(db, r['id'])
        finally:
            db.close()

    def _posts_forget_friend(self, fid):
        """A friend removed (or the rehearsal turned off): their posts and card go; my keys to them that nobody fetched are withdrawn."""
        db = self._pdb()
        try:
            for r in db.execute('SELECT id FROM posts WHERE by = ? AND mine = 0', (fid,)).fetchall():
                self._post_forget(db, r['id'])
            for r in db.execute('SELECT * FROM audience WHERE fid = ? AND status = ?', (fid, 'queued')).fetchall():
                self._withdraw(db, r)
            db.execute('DELETE FROM audience WHERE fid = ?', (fid,))
            db.execute('DELETE FROM plikes WHERE fid = ?', (fid,))
            db.execute('DELETE FROM cards WHERE fid = ?', (fid,))
        finally:
            db.close()
        s = self.pstate()
        if s['sent'].pop(fid, None) is not None:
            self._pwrite()
        for a in s['audiences'].values():
            if fid in a['members']:
                a['members'].remove(fid)
                self._pwrite()

    def lan_served(self, eids):
        """Keys fetched over the LAN: only the friend can name the mailbox of a key sealed to them, so a key served is a key delivered."""
        if not eids:
            return
        db = self._pdb()
        try:
            db.executemany('UPDATE audience SET status = ? WHERE eid = ? AND status = ?', [('delivered', e, 'queued') for e in eids])
        finally:
            db.close()

    # ------------------------------------------------------------------ reading
    def _post_view(self, db, pid):
        row = db.execute('SELECT * FROM posts WHERE id = ?', (pid,)).fetchone()
        if row is None:
            return None
        friends = self.state()['friends']

        def who(fid):
            f = friends.get(fid)
            b = f['bundle'] if f else None
            return {'id': fid, 'name': b['name'] if b else model.default_profile(fid)['tag'], 'color': b['color'] if b else model.COLORS[0],
                    'tag': model.default_profile(fid)['tag'], 'rehearsal': bool(f and f.get('rehearsal'))}
        view = {'id': row['id'], 'mine': bool(row['mine']), 'by': who(row['by']) if not row['mine'] else None, 'at': row['at'], 'state': row['state'],
                'text': row['text'], 'share': json.loads(row['share']) if row['share'] else None,
                'media': [{'h': m['h'], 't': m['t'], 'size': m['size']} for m in json.loads(row['media'])], 'course': row['course'],
                'liked': bool(row['liked']), 'pieces': row['c']}
        if row['mine']:
            aud = db.execute('SELECT fid, status FROM audience WHERE post = ?', (pid,)).fetchall()
            likes = [r['fid'] for r in db.execute('SELECT fid FROM plikes WHERE post = ?', (pid,))]
            view['audience'] = {'total': len(aud), 'delivered': sum(1 for r in aud if r['status'] in ('delivered', 'removed')),
                                'queued': sum(1 for r in aud if r['status'] == 'queued'), 'removed': sum(1 for r in aud if r['status'] == 'removed'),
                                'people': [{**who(r['fid']), 'status': r['status']} for r in aud]}
            view['likes'] = [who(f) for f in likes]
        return view

    def posts_list(self, data):
        """{who, before, limit}: 'me' (my posts), a friend's id (what they sent me), or None (everything here: the feed «Από φίλους»)."""
        _fields(data, ('who',), ('before', 'limit'))
        who, before, limit = data['who'], data.get('before'), data.get('limit', PAGE)
        model.require(type(limit) is int and 0 < limit <= 100 and (before is None or type(before) is int and before > 0))
        with self.lock:
            blocked = {fid for fid, f in self.state()['friends'].items() if f['blocked']}
            db = self._pdb()
            try:
                if who == 'me':
                    where, args = 'mine = 1', ()
                elif who is None:
                    where, args = "(mine = 1 OR state = 'ok')", ()
                else:
                    where, args = 'by = ? AND mine = 0 AND state = ?', (_id(who), 'ok')
                rows = db.execute('SELECT id, by, mine FROM posts WHERE %s%s ORDER BY at DESC, id LIMIT ?' % (where, ' AND at < ?' if before else ''),
                                  (*args, *((before,) if before else ()), limit + 1)).fetchall()
                rows = [r for r in rows if r['mine'] or r['by'] not in blocked]
                more = len(rows) > limit
                posts = [self._post_view(db, r['id']) for r in rows[:limit]]
                pending = db.execute("SELECT COUNT(*) FROM posts WHERE state = 'pending'").fetchone()[0]
            finally:
                db.close()
            return {'posts': posts, 'more': more, 'pending': pending}

    def _card_of(self, db, fid):
        row = db.execute('SELECT card FROM cards WHERE fid = ?', (fid,)).fetchone()
        return json.loads(row['card']) if row else None

    def posts_profile(self, data):
        """{id}: a friend's profile as they shared it with me (only their fields marked «Φίλοι») and the posts they sent me."""
        _fields(data, ('id',))
        with self.lock:
            fid = _id(data['id'])
            friend = self._friend(fid)
            model.require(not friend.get('peer'), 'not a friend')
            db = self._pdb()
            try:
                card = self._card_of(db, fid)
                count = db.execute("SELECT COUNT(*) FROM posts WHERE by = ? AND mine = 0 AND state = 'ok'", (fid,)).fetchone()[0]
            finally:
                db.close()
            b = friend['bundle']
            return {'friend': {'id': fid, 'name': b['name'], 'color': b['color'], 'tag': model.default_profile(fid)['tag'], 'rehearsal': bool(friend.get('rehearsal')),
                               'blocked': friend['blocked'], 'verified': friend['verified']},
                    'card': card, 'count': count, **({'posts': [], 'more': False, 'pending': 0} if friend['blocked'] else self.posts_list({'who': fid}))}

    def posts_link(self, data):
        """{post} or {card, i}: the address a post here shares, or link `i` of my card or of a friend's card as they sent it; never any other."""
        model.require(type(data) is dict and (set(data) == {'post'} or set(data) == {'card', 'i'}), 'invalid link')
        with self.lock:
            db = self._pdb()
            try:
                if 'post' in data:
                    row = db.execute("SELECT share FROM posts WHERE id = ? AND state = 'ok'", (P.hex_id(data['post']),)).fetchone()
                    model.require(row is not None and row['share'], 'no such link')
                    url = json.loads(row['share'])['url']
                else:
                    model.require(type(data['i']) is int and 0 <= data['i'] < P.MAX_LINKS, 'no such link')
                    card = self.pstate()['card'] if data['card'] == 'me' else self._card_of(db, _id(data['card']))
                    links = (card or {}).get('links') or []
                    model.require(data['i'] < len(links), 'no such link')
                    url = links[data['i']]['url']
            finally:
                db.close()
            return P.check_url(url)

    def posts_audiences(self, data):
        """{save: {id|null, name, members}} or {drop: id}: saved audiences («Κοντινοί»); their names stay on this computer."""
        model.require(type(data) is dict and len(data) == 1 and set(data) <= {'save', 'drop'})
        with self.lock:
            s = self.pstate()
            if 'drop' in data:
                model.require(data['drop'] in s['audiences'], 'no such list')
                del s['audiences'][data['drop']]
            else:
                a = data['save']
                model.require(type(a) is dict and set(a) == {'id', 'name', 'members'})
                model.require(type(a['name']) is str and model._plain(a['name'].strip(), MAX_AUDIENCE_NAME), 'invalid name')
                members = self._ids(a['members'])
                friends = self._friends_for_posts()
                model.require(0 < len(members) and all(m in friends for m in members), 'not a friend')
                aid = a['id']
                if aid is None:
                    model.require(len(s['audiences']) < MAX_AUDIENCES, 'too many lists')
                    aid = secrets.token_hex(8)
                model.require(type(aid) is str and len(aid) == 16 and all(c in P.HEX for c in aid))
                s['audiences'][aid] = {'name': a['name'].strip(), 'members': members}
            self._pwrite()
            return self.posts_view()

    def posts_lan(self, data):
        """{on}: the LAN private exchange (off by default, D414 (a)); it works while the chat's own local network is on too."""
        _fields(data, ('on',))
        _flag(data['on'])
        with self.lock:
            s = self.pstate()
            s['lan'] = data['on']
            self._pwrite()
            return self.posts_view()

    # the provider the LAN node asks (desmou.community.lan.LanNode, desmou.community.pm_lan)
    def lan_on(self):
        return bool(self.partner and self.pstate()['lan'])

    def lan_tags(self, salt):
        return self.outbox().tags(salt)

    def lan_poll(self, mbs, after):
        rows, head, more = self.outbox().poll(mbs, after)
        with self.lock:
            self.lan_served([eid for _, eid, _ in rows])
            stats = self._lan_stats()
            stats['served'] += len(rows)
        return rows, head, more

    def lan_reading(self):
        """Every mailbox this copy reads: its friends' (this epoch and its neighbours), its invitations' answers, its groups', the pieces of
        the posts whose keys it holds."""
        with self.lock:
            inbox, invites = self._mailboxes()
            names = set(inbox) | set(invites)
            for G in self._groups().values():
                if G['joined'] and not G['out']:
                    names.update(self._group_boxes(G))
            db = self._pdb()
            try:
                for row in db.execute("SELECT id, key, c FROM posts WHERE state = 'pending'"):
                    key = bytes.fromhex(row['key'])
                    names.update(P.piece_mailbox(key, row['id'], i) for i in range(row['c']))
            finally:
                db.close()
            return names

    def lan_take(self, envelopes):
        """Envelopes fetched from a peer: into the local transport, once each; the private chat's sync opens them like any other."""
        n = 0
        with self.lock:
            box = self.outbox()
            for mb, raw in envelopes:
                eid = pm.envelope_id(raw)
                if box.mine(eid) or not box.took(eid):
                    continue
                self.hub.put(mb, raw)
                n += 1
        return n

    def _lan_stats(self):
        if getattr(self, '_lanstats', None) is None:
            self._lanstats = {'fetched': 0, 'served': 0, 'at': None}
        return self._lanstats

    def lan_round(self, taken):
        stats = self._lan_stats()
        stats['fetched'] += taken
        stats['at'] = self.now()

    def _lan_view(self):
        node = getattr(self.chat, 'lan', None)
        stats = self._lan_stats()
        peers = node.status()['peers'] if node is not None else 0
        return {'on': self.pstate()['lan'], 'chat': node is not None, 'peers': peers, 'fetched': stats['fetched'], 'served': stats['served'], 'at': stats['at']}

    # ------------------------------------------------------------------ the page's state
    def posts_view(self):
        with self.lock:
            s = self.pstate()
            _, ed_pub, _, bundle = self.keys()
            friends = []
            db = self._pdb()
            try:
                for fid, f in self._friends_for_posts().items():
                    b = f['bundle']
                    card = self._card_of(db, fid)
                    friends.append({'id': fid, 'name': b['name'], 'color': b['color'], 'tag': model.default_profile(fid)['tag'],
                                    'rehearsal': bool(f.get('rehearsal')), 'school': (card or {}).get('school'), 'role': (card or {}).get('role'),
                                    'avatar': (card or {}).get('avatar')})
                counts = {'mine': db.execute('SELECT COUNT(*) FROM posts WHERE mine = 1').fetchone()[0],
                          'received': db.execute("SELECT COUNT(*) FROM posts WHERE mine = 0 AND state = 'ok'").fetchone()[0],
                          'pending': db.execute("SELECT COUNT(*) FROM posts WHERE state = 'pending'").fetchone()[0]}
            finally:
                db.close()
            friends.sort(key=lambda f: (not f['rehearsal'], f['name'].lower()))
            return {'me': {'id': ed_pub.hex(), 'name': bundle['name'], 'color': bundle['color'], 'tag': model.default_profile(ed_pub.hex())['tag'],
                           'card': s['card'], 'vis': s['vis'], 'rev': s['rev']},
                    'friends': friends, 'audiences': [{'id': k, **v} for k, v in sorted(s['audiences'].items(), key=lambda kv: kv[1]['name'].lower())],
                    'counts': counts, 'lan': self._lan_view(), 'rehearsal': self.state()['rehearsal'],
                    'transport': {**self.hub.status(), 'label': 'local'},
                    'limits': {'text': P.MAX_TEXT, 'media': P.MAX_MEDIA, 'bytes': P.MAX_CONTAINER, 'bio': P.MAX_BIO, 'links': P.MAX_LINKS, 'avatar': P.MAX_AVATAR,
                               'avatar_px': P.MAX_AVATAR_PX},
                    'schools': list(P.SCHOOLS), 'roles': list(P.ROLES)}

    def posts_sync(self, data):
        _fields(data, ())
        with self.lock:
            out = self.sync({})
            view = self.posts_view()
            return {**out, 'counts': view['counts'], 'lan': view['lan']}

    # ------------------------------------------------------------------ the rehearsal: Despina and Ermioni
    def _partner_setup(self, key, lang, me):
        """A partner's own card and first post to the person (once): honest, a rehearsal copy."""
        s = self.pstate()
        base = PARTNER_CARDS[key]
        card = {**EMPTY_CARD, 'school': base['school'], 'role': base['role'], 'year': base['year'], 'bio': base['bio'][lang]}
        if s['card'] != card or s['rev'] == 0:
            s['card'], s['vis'], s['rev'] = card, dict(DEFAULT_VIS), s['rev'] + 1
            self._pwrite()
        self._posts_cards_out()
        if not s['greeted']:
            if key == 'elena':
                picture = _png(320, 200, (40, 136, 199), (15, 118, 110))
                staged = self.posts_media(picture)
                self.posts_create({'text': PARTNER_POSTS[key][lang], 'share': None, 'media': [{'h': staged['h']}], 'audience': [me]})
            else:
                self.posts_create({'text': PARTNER_POSTS[key][lang], 'share': {'url': PARTNER_SHARE['url'], 'title': PARTNER_SHARE['title'][lang], 'note': ''},
                                   'media': [], 'audience': [me]})
            s['greeted'] = True
            self._pwrite()

    def posts_rehearsal(self, data):
        """{on, lang}: Despina and Ermioni as friends with profiles, a first post from each; off forgets both and what they sent."""
        _fields(data, ('on',), ('lang',))
        _flag(data['on'])
        lang = data.get('lang', 'el')
        model.require(lang in ('el', 'en'))
        with self.lock:
            if not data['on']:
                self.set_rehearsal({'on': False})
                return self.posts_view()
            if not self.state()['rehearsal']:
                self.set_rehearsal({'on': True, 'lang': lang})
            state = self.state()
            state['rlang'] = lang
            elena, petros = self.elena(), self.petros()
            me, e, p = self.keys(), elena.keys(), petros.keys()
            self._add_friend(p[3], rehearsal='petros')
            petros._add_friend(me[3])
            petros._add_friend(e[3], peer=True)
            elena._add_friend(p[3], peer=True)
            for api in (self, elena, petros):
                api._write()
            for key, partner in (('elena', elena), ('petros', petros)):
                partner._partner_setup(key, lang, me[1].hex())
            self.sync({})
            return self.posts_view()

    def _rehearse_posts(self, me, got):
        """A partner's turn: a ♥ on each post the person sent it (so the person sees that it arrived and opened)."""
        wrote = False
        for fid, pid in got.get('pnew', []):
            if fid == me:
                try:
                    self.posts_like({'id': pid, 'on': True})
                    wrote = True
                except ValueError:
                    pass
        return wrote

    def _posts_partner_delivery(self):
        """In the rehearsal the partners are copies in this process: a key they hold is a key delivered."""
        db = self._pdb()
        try:
            rows = db.execute("SELECT post, fid FROM audience WHERE status = 'queued'").fetchall()
            if not rows:
                return
            partners = {p.keys()[1].hex(): p for p in self._partners_on()}
            for r in rows:
                partner = partners.get(r['fid'])
                if partner is None:
                    continue
                pdb = partner._pdb()
                try:
                    held = pdb.execute('SELECT 1 FROM posts WHERE id = ?', (r['post'],)).fetchone() is not None
                finally:
                    pdb.close()
                if held:
                    db.execute('UPDATE audience SET status = ? WHERE post = ? AND fid = ? AND status = ?', ('delivered', r['post'], r['fid'], 'queued'))
        finally:
            db.close()


def handle(handler, method):
    """Serve one route of the profiles and posts; True if the path was one of them."""
    from desmou.api import chat as chat_http
    s, path = handler.server, handler.path
    if method != 'POST' or path not in POSTS:
        return False
    name = path.rsplit('/', 1)[1]
    if name == 'media':
        length = handler.one('Content-Length')
        if (handler.headers.get_all('Transfer-Encoding') or not length or not length.isascii() or not length.isdecimal()
                or len(length) > len(str(P.MAX_CONTAINER)) or not 16 <= int(length) <= P.MAX_CONTAINER
                or handler.one('Content-Type') != 'application/octet-stream'):
            handler.deny(400)
            return True
    if not s.pm_slot.acquire(timeout=2):
        handler.deny(429)
        return True
    try:
        api = s.pm
        if name == 'media':
            raw = handler.rfile.read(int(handler.one('Content-Length')))
            model.require(len(raw) == int(handler.one('Content-Length')), 'short body')
            return handler.reply(200, api.posts_media(raw)) or True
        data = chat_http._body(handler)
        if name == 'file':
            raw, kind = api.posts_file(data)
            return handler.reply(200, raw, kind, cache='private, no-store') or True
        if name == 'open':
            url = api.posts_link(data)
            threading.Thread(target=s.opener, args=(url,), daemon=True).start()
            return handler.reply(200, {'opened': True}) or True
        if name == 'state':
            _fields(data, ())
            result = api.posts_view()
        else:
            result = getattr(api, 'posts_' + name)(data)
        return handler.reply(200, result) or True
    except model.Inapplicable:
        handler.deny(409)
    except (ValueError, TypeError, KeyError, RecursionError):
        handler.deny(400)
    except (OSError, sqlite3.Error):
        handler.deny(503)
    finally:
        s.pm_slot.release()
    return True

