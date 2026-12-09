"""Store and HTTP routes of the private conversations (D375, P2; design and threat model in docs/DESMOU_CHAT_PRIVATE_DESIGN.md).

Everything here is the **private scope**: ``<root>/private/pm.json`` (0600, atomic) keeps the person's
X25519 secret, the friends (their signed key bundles), the open invitations and the transport's
cursor; ``<root>/private/pm.sqlite3`` keeps the decrypted conversations and the ids of the envelopes
already opened (a replay is not shown twice). Nothing of it is an event of the public chat log, and
nothing of it leaves the computer except sealed envelopes (desmou.community.pm) handed to a
transport. The transport of this slice is the local one (desmou.community.pm_local): the relay is not
connected, and the page says so.

The person's identity is the chat's Ed25519 key (desmou.api.chat.ChatAPI.prefs). **Elena** is a
rehearsal partner: a second copy of this API with her own keys and folder, on this computer, that
answers with a few fixed sentences; she makes a conversation visible before there is anyone to talk to.
She is a test partner, not a person, and says so in her first message.

Every route needs the session header and DesMou's exact Origin (checked by the server like every
private API), takes strict JSON and exact fields.
"""
import hashlib
import json
import os
import re
import secrets
import sqlite3
import threading
import time

from desmou.api import chat as chat_http
from desmou.api.pm_groups import GroupsMixin, ROUTES as GROUP_ROUTES, _excerpt, _fields, _flag, _id
from desmou.api.posts import PostsMixin
from desmou.community import chat as model
from desmou.community import pm, pm_group as pg, posts as P, x25519
from desmou.community.pm_local import LocalHub
from desmou.library import connect, directory, new_file, transaction
from desmou.portable import pairs, reject

POSTS = ('/api/pm/state', '/api/pm/thread', '/api/pm/send', '/api/pm/like', '/api/pm/sync', '/api/pm/verify', '/api/pm/block', '/api/pm/trust',
         '/api/pm/invite', '/api/pm/revoke', '/api/pm/accept', '/api/pm/remove', '/api/pm/rehearsal', '/api/pm/relay',
         *('/api/pm/group/' + name for name in GROUP_ROUTES))
MAX_FRIENDS = 200
MAX_INVITES = 20
PAGE = 100
LIKE = model.LIKE
SKEW_MS = 5 * 60 * 1000
ELENA_COLOR = '#db2777'
# D385 (USER 07/12/2026 13:28, and «Ναι κάντο τώρα» at 20:17): the rehearsal partners are Despina and Ermioni, named in the language the rehearsal was
# started in, so a name is the same in the list, the header and the text. The keys and the folders keep their first names: they hold the partners'
# keys, and a rehearsal already on goes on with them (the name follows at the next sync, desmou.api.pm.PmAPI.sync).
PARTNERS = {'elena': ({'el': 'Δέσποινα', 'en': 'Despina'}, ELENA_COLOR, 'pm-elena'), 'petros': ({'el': 'Ερμιόνη', 'en': 'Ermioni'}, '#0f766e', 'pm-petros')}
HEX64 = model.HEX64
GREEK = re.compile('[Ͱ-Ͽἀ-῿]')

ELENA = {
    'el': {
        'hello': 'Γεια! Είμαι η Δέσποινα, ένα δοκιμαστικό αντίγραφο του DesMou στον ίδιο υπολογιστή με εσένα. Δεν είμαι άνθρωπος: μιλάμε για πρόβα. '
                 'Κάθε μήνυμα που ανταλλάσσουμε κρυπτογραφείται με το δικό μου κλειδί και ανοίγει μόνο με το δικό σου.',
        'echo': 'Το έλαβα κρυπτογραφημένο: «%s». Δεν έφυγε τίποτα από τον υπολογιστή σου, γιατί το relay δεν είναι συνδεδεμένο.',
        'more': 'Δες το λουκέτο και τον αριθμό ασφαλείας στην κορυφή: είναι οι ίδιοι και στις δύο πλευρές.',
    },
    'en': {
        'hello': 'Hi! I am Despina, a rehearsal copy of DesMou on this same computer. I am not a person: this is a rehearsal. '
                 'Every message we exchange is encrypted with my key and opens only with yours.',
        'echo': 'I received it encrypted: "%s". Nothing left your computer, because the relay is not connected.',
        'more': 'Look at the lock and the safety number at the top: they are the same on both sides.',
    },
}


class PmAPI(GroupsMixin, PostsMixin):
    def __init__(self, root, chat, hub=None, clock=None, name=None, color=None, partner=True):
        """`chat` is the person's desmou.api.chat.ChatAPI (the identity and the workspace paths: `root` is the same one, kept for the callers' symmetry
        with FeedAPI); `partner` False for Elena's own copy."""
        self.chat = chat
        self.paths = chat.paths
        self.clock = clock or time.time
        self.hub = hub or LocalHub(self.paths.private / 'pm-local.sqlite3', self.clock)
        self.name, self.color, self.partner = name, color, partner
        self.partner_key = None  # 'elena' or 'petros' on a partner's own copy (D385)
        self.lock = threading.RLock()
        self._state = None
        self._dh = {}
        self._partners = {}

    # ------------------------------------------------------------------ storage
    @property
    def state_path(self):
        return self.paths.private / 'pm.json'

    @property
    def db_path(self):
        return self.paths.private / 'pm.sqlite3'

    def now(self):
        return int(self.clock() * 1000)

    def _db(self):
        directory(self.paths.private)
        if not self.db_path.exists():
            new_file(self.db_path)
        db = connect(self.db_path)
        db.execute('CREATE TABLE IF NOT EXISTS msgs (seq INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT NOT NULL UNIQUE, conv TEXT NOT NULL, '
                   'mine INTEGER NOT NULL, at INTEGER NOT NULL, n INTEGER NOT NULL, text TEXT NOT NULL, reply TEXT, like_me INTEGER NOT NULL DEFAULT 0, '
                   'like_them INTEGER NOT NULL DEFAULT 0)')
        db.execute('CREATE INDEX IF NOT EXISTS msgs_conv ON msgs (conv, seq)')
        db.execute('CREATE TABLE IF NOT EXISTS seen (id TEXT PRIMARY KEY)')
        self._group_tables(db)
        return db

    def _fresh(self):
        return {'v': 1, 'x': x25519.generate().hex(), 'at': self.now(), 'friends': {}, 'invites': {}, 'cursor': 0, 'rehearsal': False, 'groups': {}}

    def state(self):
        """The private state; on first use a new X25519 key, nothing to set up. A damaged file is kept aside, never overwritten."""
        if self._state is None:
            value = None
            try:
                if self.state_path.is_file() and not self.state_path.is_symlink():
                    value = json.loads(self.state_path.read_bytes(), object_pairs_hook=pairs, parse_float=reject, parse_constant=reject)
                    model.require(type(value) is dict and value.get('v') == 1 and type(value.get('x')) is str and HEX64.fullmatch(value['x'])
                                  and type(value.get('friends')) is dict and type(value.get('invites')) is dict and type(value.get('cursor')) is int
                                  and type(value.get('at')) is int and type(value.get('rehearsal')) is bool and type(value.get('groups', {})) is dict)
            except (OSError, ValueError, UnicodeDecodeError, RecursionError):
                try:
                    self.state_path.replace(self.state_path.with_name('pm.json.damaged-%d' % int(time.time())))
                except OSError:
                    pass
                value = None
            if value is None:
                value = self._fresh()
                self._write(value)
            self._state = value
        return self._state

    def _write(self, value=None):
        value = self._state if value is None else value
        directory(self.paths.root)
        directory(self.paths.private)
        tmp = self.state_path.with_name('.pm.json.%s.tmp' % secrets.token_hex(4))
        fd = os.open(tmp, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        try:
            with os.fdopen(fd, 'wb') as f:
                f.write(json.dumps(value, ensure_ascii=False, sort_keys=True).encode('utf-8'))
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, self.state_path)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise

    # ------------------------------------------------------------------ identity
    def keys(self):
        """(ed seed, ed public, x secret, bundle): the person's keys and their signed bundle (made again only when the name or colour changes)."""
        prefs, state = self.chat.prefs(), self.state()
        if self.name is not None:
            name, color = self.name, self.color
        else:
            shown = self.chat._profile(prefs['author'])
            name, color = shown['name'], shown['color']
        cached = getattr(self, '_keys', None)
        if cached is None or cached[0] != (name, color):
            seed, x = bytes.fromhex(prefs['key']), bytes.fromhex(state['x'])
            self._keys = cached = ((name, color), (seed, bytes.fromhex(prefs['author']), x, pm.make_bundle(seed, x, state['at'], name, color)))
        return cached[1]

    def _friend(self, fid):
        friend = self.state()['friends'].get(_id(fid))
        model.require(friend is not None, 'not a friend')
        return friend

    def _dh2(self, friend):
        x = friend['bundle']['x']
        if x not in self._dh:
            self._dh[x] = x25519.shared(self.keys()[2], bytes.fromhex(x))
        return self._dh[x]

    def _add_friend(self, bundle, rehearsal=False, peer=False):
        """Adds `bundle`'s owner; an existing friend whose key changed gets the new bundle as a candidate (never silently trusted)."""
        state = self.state()
        ed = bundle['ed']
        if ed == self.chat.prefs()['author']:
            raise ValueError('this is your own key')
        friend = state['friends'].get(ed)
        if friend is None:
            model.require(len(state['friends']) < MAX_FRIENDS, 'too many friends')
            state['friends'][ed] = {'bundle': bundle, 'verified': False, 'blocked': False, 'added': self.now(), 'out': 0, 'last_in': 0, 'gaps': 0,
                                    'read': 0, 'changed': None, 'rehearsal': rehearsal, 'peer': peer, 'fresh': True}
            return True
        if friend.get('peer') and not peer and friend['bundle']['x'] == bundle['x']:
            friend['peer'], friend['added'] = False, self.now()  # somebody from a group the person now knows as a friend
            return True
        if friend['bundle']['x'] != bundle['x'] and friend.get('changed') != bundle:
            friend['changed'] = bundle
            return True
        if friend['bundle']['x'] == bundle['x'] and (friend['bundle']['name'], friend['bundle']['color']) != (bundle['name'], bundle['color']) and bundle['at'] >= friend['bundle']['at']:
            friend['bundle'] = bundle  # the same keys with a new name: not a key change
            return True
        return False

    # ------------------------------------------------------------------ sending
    def _put(self, mb, raw):
        """An envelope into the transport; the person's own copy also keeps it for the LAN private exchange (desmou.community.pm_lan)."""
        self.hub.put(mb, raw)
        if self.partner:
            self.outbox().record(mb, raw)

    def _send(self, fid, payload):
        """Seals `payload` to a friend, puts the envelope in the transport; returns (envelope id, raw)."""
        friend = self._friend(fid)
        if friend['blocked']:
            raise model.Inapplicable('blocked')
        seed, _, x, _ = self.keys()
        payload = {**payload, 'at': self.now(), 'n': friend['out'] + 1}
        raw = pm.seal(seed, x, friend['bundle'], payload, self.now())
        self._put(pm.parse_envelope(raw)[0], raw)
        friend['out'] += 1
        return pm.envelope_id(raw), raw, payload

    def send(self, data):
        _fields(data, ('to', 'text'), ('reply',))
        text, reply = data['text'], data.get('reply')
        model.require(pm.plain_text(text), 'invalid text')
        with self.lock:
            self._friend(data['to'])
            db = self._db()
            try:
                if reply is not None:
                    model.require(type(reply) is str and db.execute('SELECT 1 FROM msgs WHERE id = ? AND conv = ?', (reply, data['to'])).fetchone() is not None, 'no such message')
                eid, raw, payload = self._send(data['to'], {'k': 'dm', 't': text, 'r': reply})
                with transaction(db):
                    db.execute('INSERT INTO msgs (id, conv, mine, at, n, text, reply) VALUES (?, ?, 1, ?, ?, ?, ?)',
                               (eid, data['to'], payload['at'], payload['n'], text, reply))
                self._write()
                return {'message': self._message(db, eid)}
            finally:
                db.close()

    def like(self, data):
        """A ♥ on a message of the conversation (the double click): a sealed message of its own, as a reaction is in the public chat."""
        _fields(data, ('to', 'msg', 'on'))
        _flag(data['on'])
        with self.lock:
            self._friend(data['to'])
            db = self._db()
            try:
                model.require(type(data['msg']) is str and db.execute('SELECT 1 FROM msgs WHERE id = ? AND conv = ?', (data['msg'], data['to'])).fetchone() is not None, 'no such message')
                self._send(data['to'], {'k': 'like', 'm': data['msg'], 'on': data['on']})
                db.execute('UPDATE msgs SET like_me = ? WHERE id = ?', (1 if data['on'] else 0, data['msg']))
                self._write()
                return {'message': self._message(db, data['msg'])}
            finally:
                db.close()

    # ------------------------------------------------------------------ receiving
    def _mailboxes(self):
        """{mailbox: friend id} the friends write to us in (this epoch and its neighbours), {mailbox: secret} of the open invitations."""
        state, epoch = self.state(), pm.epoch_of(self.now())
        mine = x25519.public_key(self.keys()[2])
        inbox = {}
        for fid, friend in state['friends'].items():
            if friend['blocked']:
                continue
            for e in (epoch - 1, epoch, epoch + 1):
                inbox[pm.mailbox(self._dh2(friend), bytes.fromhex(friend['bundle']['x']), mine, e)] = fid
        invites = {pm.invite_mailbox(bytes.fromhex(s)): s for s in state['invites']}
        return inbox, invites

    @staticmethod
    def _valid_payload(p):
        ok = type(p) is dict and type(p.get('n')) is int and 1 <= p['n'] < 2 ** 53 and type(p.get('at')) is int and 0 <= p['at'] < 2 ** 53
        if not ok:
            return False
        if p['k'] == 'dm':
            return set(p) == {'k', 't', 'r', 'at', 'n'} and pm.plain_text(p['t']) and (p['r'] is None or type(p['r']) is str and len(p['r']) == 64)
        if p['k'] == 'like':
            return set(p) == {'k', 'm', 'on', 'at', 'n'} and type(p['m']) is str and len(p['m']) == 64 and type(p['on']) is bool
        if p['k'] in ('gi', 'sk', 'rk'):
            return pg.valid_keys(p)
        if p['k'] in P.KINDS:  # D413 (S1): a card, a post's key, a deletion, a ♥ (desmou.community.posts)
            return P.valid_payload(p)
        return False

    def _poll(self, mailboxes, start):
        """[(seq, mailbox, raw)] in `mailboxes` after `start`, oldest first; the transport answers for at most 192 names at a time."""
        names, rows = list(mailboxes), []
        for i in range(0, len(names), 192):
            rows += self.hub.poll(names[i:i + 192], start, 2000)
        return sorted(rows, key=lambda r: r[0])

    def _sync_once(self):
        state = self.state()
        out = {'received': 0, 'rejected': 0, 'added': [], 'new': [], 'gnew': [], 'invited': [], 'dirty': False, 'pnew': []}
        seed, ed_pub, x, bundle = self.keys()
        start, top, db = state['cursor'], state['cursor'], self._db()
        try:
            for _ in range(3):
                inbox, invites = self._mailboxes()
                rows = self._poll([*inbox, *invites], start)
                # somebody added since the last turn is read from the start of the transport: what they wrote is older than the cursor
                fresh = [fid for fid in set(inbox.values()) if state['friends'][fid].get('fresh')]
                if fresh:
                    rows = sorted({r[0]: r for r in rows + self._poll([mb for mb, fid in inbox.items() if fid in fresh], 0)}.values(), key=lambda r: r[0])
                    for fid in fresh:
                        state['friends'][fid]['fresh'] = False
                    out['dirty'] = True
                grew = False
                for seq, mb, raw in rows:
                    top = max(top, seq)
                    eid = pm.envelope_id(raw)
                    if db.execute('SELECT 1 FROM seen WHERE id = ?', (eid,)).fetchone():
                        continue
                    if mb in invites:
                        try:
                            other = pm.open_hello(x, ed_pub, raw)
                        except pm.SealError:
                            out['rejected'] += 1
                            continue
                        db.execute('INSERT OR IGNORE INTO seen (id) VALUES (?)', (eid,))
                        if self._add_friend(other):
                            out['added'].append(other['ed'])
                            grew = True
                        state['invites'].pop(invites[mb], None)
                        continue
                    fid = inbox[mb]
                    friend = state['friends'].get(fid)
                    if friend is None or friend['blocked']:
                        continue
                    try:
                        p = pm.open_(x, friend['bundle'], ed_pub, raw)
                    except pm.SealError:
                        out['rejected'] += 1
                        continue
                    if not self._valid_payload(p) or (friend.get('peer') and p['k'] in ('dm', 'like', *P.KINDS)):
                        out['rejected'] += 1
                        continue
                    db.execute('INSERT OR IGNORE INTO seen (id) VALUES (?)', (eid,))
                    if p['n'] > friend['last_in'] + 1:
                        friend['gaps'] += p['n'] - friend['last_in'] - 1
                    friend['last_in'] = max(friend['last_in'], p['n'])
                    out['received'] += 1
                    if p['k'] == 'dm':
                        at = min(p['at'], self.now() + SKEW_MS)
                        reply = p['r'] if p['r'] and db.execute('SELECT 1 FROM msgs WHERE id = ? AND conv = ?', (p['r'], fid)).fetchone() else None
                        db.execute('INSERT OR IGNORE INTO msgs (id, conv, mine, at, n, text, reply) VALUES (?, ?, 0, ?, ?, ?, ?)', (eid, fid, at, p['n'], p['t'], reply))
                        out['new'].append((fid, p['t']))
                    elif p['k'] == 'like':
                        db.execute('UPDATE msgs SET like_them = ? WHERE id = ? AND conv = ?', (1 if p['on'] else 0, p['m'], fid))
                    elif p['k'] in P.KINDS:
                        self._posts_in(fid, p, out)
                    else:
                        self._group_keys(fid, friend, p, out)
                for G in list(self._groups().values()):
                    self._group_sync(G, db, out)
                self._posts_fetch(out)  # D413 (S1): the pieces of posts whose keys are here
                if not grew and not any(f.get('fresh') for f in state['friends'].values()):
                    break
        finally:
            db.close()
        if top != state['cursor'] or out['received'] or out['added'] or out['rejected'] or out['dirty']:
            state['cursor'] = top
            self._write()
        self._posts_cards_out()  # D413 (S1): my card to a friend who has not got this revision (a new friend, a changed card)
        return out

    def sync(self, data=None):
        _fields(data if data is not None else {}, ())
        with self.lock:
            out = self._sync_once()
            if self.partner and self.state()['rehearsal']:
                me = self.keys()[1].hex()
                for partner in self._partners_on():  # D385: a partner's new name reaches the person's list (the same keys, a newer bundle)
                    if self._add_friend(partner.keys()[3]):
                        self._write()
                for _ in range(4):  # keys and answers take a few turns between the copies; four are enough for a group of three
                    moved = False
                    for partner in self._partners_on():
                        moved = partner._rehearse(me) or moved
                    again = self._sync_once()
                    out = {**out, 'received': out['received'] + again['received'], 'rejected': out['rejected'] + again['rejected'],
                           'added': out['added'] + again['added'], 'new': out['new'] + again['new'], 'invited': out['invited'] + again['invited']}
                    if not moved and not again['received'] and not again['dirty']:
                        break
                self._posts_partner_delivery()
            return {'received': out['received'], 'rejected': out['rejected'], 'added': out['added'], 'invited': out['invited']}

    # ------------------------------------------------------------------ Elena and Petros, the rehearsal partners
    def _partner(self, key):
        """A partner's own copy (its key, its folder under this person's private scope), made on first use."""
        if key not in self._partners:
            from desmou.api.chat import ChatAPI
            names, color, folder = PARTNERS[key]
            root = self.paths.private / folder
            directory(root)
            self._partners[key] = PmAPI(root, ChatAPI(root), self.hub, self.clock, name=names['el'], color=color, partner=False)
            self._partners[key].partner_key = key
        partner = self._partners[key]
        partner.name = PARTNERS[key][0][self.state().get('rlang', 'el')]  # keys() signs a new bundle when the name changes
        return partner

    def elena(self):
        return self._partner('elena')

    def petros(self):
        return self._partner('petros')

    def _partners_on(self):
        """The partner copies that are friends of the person right now (Elena always, Petros once there is a rehearsal group)."""
        keys = {'elena' if f['rehearsal'] is True else f['rehearsal'] for f in self.state()['friends'].values() if f.get('rehearsal')}
        return [self._partner(k) for k in ('elena', 'petros') if k in keys]

    def _rehearse(self, me):
        """A partner's turn: open what the person sent and answer (Elena each message, Petros with a ♥ in the group); True if it wrote or received anything."""
        got = self._sync_once()
        wrote = bool(got['received'] or got['dirty'])
        if self.partner_key == 'elena':
            for fid, text in got['new']:
                if fid == me:
                    lang = ELENA['el'] if GREEK.search(text) else ELENA['en']
                    seen = self._db()
                    try:
                        count = seen.execute('SELECT COUNT(*) FROM msgs WHERE conv = ? AND mine = 1', (fid,)).fetchone()[0]
                    finally:
                        seen.close()
                    self.send({'to': fid, 'text': lang['echo'] % _excerpt(text) + ('' if count % 3 else ' ' + lang['more'])})
                    wrote = True
        if self._rehearse_groups(me, got):
            wrote = True
        if self._rehearse_posts(me, got):
            wrote = True
        if wrote:
            self._write()
        return wrote

    def set_rehearsal(self, data):
        _fields(data, ('on',), ('lang',))
        _flag(data['on'])
        model.require(data.get('lang', 'el') in ELENA)
        with self.lock:
            state = self.state()
            me = self.keys()
            if data['on']:
                state['rlang'] = data.get('lang', 'el')  # D385: the partners are named in this language
                elena = self.elena()
                theirs = elena.keys()
                self._add_friend(theirs[3], rehearsal=True)
                elena._add_friend(me[3])
                state['rehearsal'] = True
                self._write()
                elena._write()
                if elena.state()['friends'][me[1].hex()]['out'] == 0:
                    elena.send({'to': me[1].hex(), 'text': ELENA[data.get('lang', 'el')]['hello']})
                self._sync_once()
            else:
                for eid in [k for k, f in state['friends'].items() if f.get('rehearsal')]:
                    self._forget(eid)
                for G in [G for G in self._groups().values() if G['rehearsal']]:
                    self._group_delete(G)
                state['rehearsal'] = False
                self._write()
            return self.view()

    # ------------------------------------------------------------------ friends
    def _forget(self, fid):
        state = self.state()
        self._posts_forget_friend(fid)  # D413 (S1): what they sent goes with them; my keys to them that nobody fetched are withdrawn
        state['friends'].pop(fid, None)
        db = self._db()
        try:
            db.execute('DELETE FROM msgs WHERE conv = ?', (fid,))
        finally:
            db.close()

    def set_flag(self, data, key):
        _fields(data, ('id', 'on'))
        _flag(data['on'])
        with self.lock:
            friend = self._friend(data['id'])
            friend[key] = data['on']
            self._write()
            return self.view()

    def trust(self, data):
        """Accepts the new key of a friend whose key changed (it was never used before this): the friend is not verified any more."""
        _fields(data, ('id',))
        with self.lock:
            friend = self._friend(data['id'])
            model.require(friend.get('changed') is not None, 'no changed key')
            friend['bundle'], friend['changed'], friend['verified'] = friend['changed'], None, False
            self._dh = {}
            self._write()
            return self.view()

    def remove(self, data):
        _fields(data, ('id',))
        with self.lock:
            friend = self._friend(data['id'])
            if any(data['id'] in self._gfold(G)[0]['members'] for G in self._groups().values() if G['joined'] and not G['out']):
                # still in a group together: the conversation goes, the sealed channel for the group's keys stays (a hidden peer)
                friend['peer'], friend['rehearsal'] = True, False
                self._posts_forget_friend(data['id'])
                db = self._db()
                try:
                    db.execute('DELETE FROM msgs WHERE conv = ?', (data['id'],))
                finally:
                    db.close()
            else:
                self._forget(data['id'])
            self._write()
            return self.view()

    # ------------------------------------------------------------------ invitations
    def invite(self, data):
        _fields(data, ())
        with self.lock:
            state = self.state()
            model.require(len(state['invites']) < MAX_INVITES, 'too many open invitations')
            secret = pm.seal_secret()
            state['invites'][secret.hex()] = {'created': self.now()}
            self._write()
            return self.view()

    def revoke(self, data):
        _fields(data, ('id',))
        with self.lock:
            state = self.state()
            found = next((s for s in state['invites'] if hashlib.sha256(bytes.fromhex(s)).hexdigest()[:16] == data['id']), None)
            model.require(found is not None, 'no such invitation')
            del state['invites'][found]
            self._write()
            return self.view()

    def accept(self, data):
        """Opens an invitation link: adds its owner as a friend and answers with our bundle in the link's mailbox."""
        _fields(data, ('link',))
        with self.lock:
            bundle, secret = pm.parse_link(data['link'].strip() if type(data['link']) is str else data['link'])
            seed, ed_pub, x, mine = self.keys()
            model.require(bundle['ed'] != ed_pub.hex(), 'this is your own invitation')
            self._add_friend(bundle)
            raw = pm.seal_hello(seed, mine, bundle, secret, self.now())
            self._put(pm.parse_envelope(raw)[0], raw)
            self._write()
            return {'id': bundle['ed'], **self.view()}

    # ------------------------------------------------------------------ reading
    def _message(self, db, eid):
        row = db.execute('SELECT seq, id, conv, mine, at, n, text, reply, like_me, like_them FROM msgs WHERE id = ?', (eid,)).fetchone()
        quote = db.execute('SELECT id, mine, text FROM msgs WHERE id = ?', (row['reply'],)).fetchone() if row['reply'] else None
        return {'seq': row['seq'], 'id': row['id'], 'mine': bool(row['mine']), 'at': row['at'], 'text': row['text'],
                'like_me': bool(row['like_me']), 'like_them': bool(row['like_them']),
                'reply': {'id': quote['id'], 'mine': bool(quote['mine']), 'text': _excerpt(quote['text'], 140)} if quote else None}

    def thread(self, data):
        _fields(data, ('id',), ('before', 'limit'))
        before, limit = data.get('before'), data.get('limit', PAGE)
        model.require((before is None or type(before) is int and before > 0) and type(limit) is int and 0 < limit <= PAGE)
        with self.lock:
            friend = self._friend(data['id'])
            db = self._db()
            try:
                rows = db.execute('SELECT id FROM msgs WHERE conv = ?%s ORDER BY seq DESC LIMIT ?' % (' AND seq < ?' if before else ''),
                                  (data['id'], *((before,) if before else ()), limit + 1)).fetchall()
                more = len(rows) > limit
                messages = [self._message(db, r['id']) for r in reversed(rows[:limit])]
                top = db.execute('SELECT COALESCE(MAX(seq), 0) FROM msgs WHERE conv = ?', (data['id'],)).fetchone()[0]
            finally:
                db.close()
            if not before and top > friend['read']:
                friend['read'] = top
                self._write()
            return {'messages': messages, 'more': more}

    def view(self):
        """What the page draws: the person, the friends (last message, unread), the open invitations, the transport."""
        with self.lock:
            state = self.state()
            seed, ed_pub, x, mine = self.keys()
            db = self._db()
            friends = []
            try:
                for fid, f in state['friends'].items():
                    if f.get('peer'):
                        continue
                    b = f['bundle']
                    last = db.execute('SELECT text, at, mine FROM msgs WHERE conv = ? ORDER BY seq DESC LIMIT 1', (fid,)).fetchone()
                    unread = db.execute('SELECT COUNT(*) FROM msgs WHERE conv = ? AND mine = 0 AND seq > ?', (fid, f['read'])).fetchone()[0]
                    friends.append({'id': fid, 'name': b['name'], 'color': b['color'], 'tag': model.default_profile(fid)['tag'], 'verified': f['verified'],
                                    'blocked': f['blocked'], 'changed': f.get('changed') is not None, 'rehearsal': bool(f.get('rehearsal')),
                                    'added': f['added'], 'unread': unread, 'gaps': f['gaps'], 'safety': pm.safety_number(mine, b),
                                    'last': {'text': _excerpt(last['text'], 90), 'at': last['at'], 'mine': bool(last['mine'])} if last else None})
                groups = self.groups_view(db)
            finally:
                db.close()
            friends.sort(key=lambda f: (-(f['last']['at'] if f['last'] else f['added']), f['name']))
            invites = [{'id': hashlib.sha256(bytes.fromhex(s)).hexdigest()[:16], 'created': v['created'], 'link': pm.make_link(mine, bytes.fromhex(s))}
                       for s, v in sorted(state['invites'].items(), key=lambda kv: -kv[1]['created'])]
            return {'me': {'author': ed_pub.hex(), 'name': mine['name'], 'color': mine['color'], 'tag': model.default_profile(ed_pub.hex())['tag']},
                    'friends': friends, 'groups': groups, 'invites': invites, 'rehearsal': {'on': state['rehearsal']},
                    'transport': {**self.hub.status(), 'label': 'local'},
                    'limits': {'text': model.MAX['text'], 'friends': MAX_FRIENDS, 'invites': MAX_INVITES, 'members': pg.MAX_MEMBERS, 'channels': pg.MAX_CHANNELS}}

    def relay(self, data):
        """«What the relay keeps»: the newest envelopes in the mailboxes of one conversation, exactly as the transport holds them."""
        _fields(data, ('id',))
        with self.lock:
            friend = self._friend(data['id'])
            _, _, x, _ = self.keys()
            mine, theirs = x25519.public_key(x), bytes.fromhex(friend['bundle']['x'])
            epoch = pm.epoch_of(self.now())
            boxes = {'out': pm.mailbox(self._dh2(friend), mine, theirs, epoch), 'in': pm.mailbox(self._dh2(friend), theirs, mine, epoch)}
            kept = []
            for direction, mb in boxes.items():
                for seq, at, raw in self.hub.peek(mb, 3):
                    kept.append({'direction': direction, 'mailbox': mb, 'seq': seq, 'at': at, 'size': len(raw), 'envelope': raw.decode('ascii')[:720]})
            return {'transport': self.hub.status(), 'kept': kept}


def handle(handler, method):
    """Serve one private-conversation route; True if the path was one of them."""
    s, path = handler.server, handler.path
    if method != 'POST' or path not in POSTS:
        return False
    group = path.startswith('/api/pm/group/')
    if not s.pm_slot.acquire(timeout=2):
        handler.deny(429)
        return True
    try:
        data, pm_api, name = chat_http._body(handler), s.pm, path.rsplit('/', 1)[1]
        if group:
            result = getattr(pm_api, 'group_' + name)(data)
        elif name == 'state':
            _fields(data, ())
            result = pm_api.view()
        elif name in ('send', 'thread', 'sync', 'trust', 'invite', 'revoke', 'accept', 'remove', 'relay', 'like', 'rehearsal'):
            result = {'send': pm_api.send, 'thread': pm_api.thread, 'sync': pm_api.sync, 'trust': pm_api.trust, 'invite': pm_api.invite, 'revoke': pm_api.revoke,
                      'accept': pm_api.accept, 'remove': pm_api.remove, 'relay': pm_api.relay, 'like': pm_api.like, 'rehearsal': pm_api.set_rehearsal}[name](data)
        else:
            result = pm_api.set_flag(data, 'verified' if name == 'verify' else 'blocked')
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
