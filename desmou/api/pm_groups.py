"""Private groups of the person's copy (D377, slice P4 of docs/DESMOU_CHAT_PRIVATE_DESIGN.md): the state, the transport and the routes' methods.

`PmAPI` (desmou/api/pm.py) inherits `GroupsMixin`. What has to be right cryptographically lives in desmou/community/pm_group.py (the chain, the envelope, the
fold of the control messages); this file keeps the groups in `private/pm.json` (``state['groups']``: secrets, chains, the control messages) and the messages in
`private/pm.sqlite3` (``gmsgs``, ``glikes``, ``gpend``), moves the envelopes through the same transport as the 1:1 conversations, and decides when to hand out keys.

Who learns what, and when:
- an invitation (``gi``, sealed 1:1 from a friend) hands the invited person the group's secret, its state at that moment and the inviter's chain from that point;
  nothing written before it opens for them. The person accepts or declines: until then they hold no chain of their own and send nothing;
- accepting sends ``sk`` (my chain, ``re``: please answer) to every member; a member answers with the chain it held from the moment the person was added;
- a member removed or leaving is not sent the next epoch: the first remaining admin makes a new secret and chain (``rk``) and every remaining member answers with
  a new chain (``sk``). What was written after is unreadable for the one who left; what they already had stays theirs, as with any messenger;
- a member who is not a friend is a **peer**: a hidden entry of ``state['friends']`` that is only a sealed 1:1 channel for keys. A peer never gets a conversation.
"""
from desmou.community import chat as model
from desmou.community import pm, pm_group as pg
from desmou.library import transaction

HEX64 = model.HEX64
MAX_GROUPS = 40
MAX_OPS = 500
MAX_PENDING = 200
PENDING_MS = 7 * 24 * 3600 * 1000
MAX_EARLY = 32
MAX_DONE = 256
PAGE = 100
SKEW_MS = 5 * 60 * 1000
ROUTES = ('create', 'send', 'thread', 'like', 'add', 'remove', 'leave', 'rename', 'channel', 'admin', 'accept', 'decline', 'forget', 'rehearsal')
HEX32 = frozenset('0123456789abcdef')

GROUP_TALK = {
    'el': {
        'name': 'Δοκιμαστική ομάδα',
        'elena': 'Γεια σε όλους! Είμαι η Δέσποινα, δοκιμαστικό αντίγραφο στον ίδιο υπολογιστή. Δεν είμαι άνθρωπος: η ομάδα είναι πρόβα. '
                 'Κάθε μήνυμα εδώ κρυπτογραφείται με κλειδί που έχει μόνο κάθε μέλος.',
        'petros': 'Κι εγώ η Ερμιόνη, το δεύτερο δοκιμαστικό αντίγραφο. Δοκίμασε να με αφαιρέσεις από την ομάδα: τα επόμενα μηνύματα δεν θα μπορώ να τα διαβάσω.',
        'echo': 'Το έλαβα στο «%s»: «%s». Δεν έφυγε τίποτα από τον υπολογιστή σου, γιατί το relay δεν είναι συνδεδεμένο.',
    },
    'en': {
        'name': 'Rehearsal group',
        'elena': 'Hi everyone! I am Despina, a rehearsal copy on this same computer. I am not a person: this group is a rehearsal. '
                 'Every message here is encrypted with a key that only each member holds.',
        'petros': 'And I am Ermioni, the second rehearsal copy. Try removing me from the group: I will not be able to read the messages that follow.',
        'echo': 'I received it in "%s": "%s". Nothing left your computer, because the relay is not connected.',
    },
}


# ----------------------------------------------------------------------------- small checks shared with desmou/api/pm.py
def _fields(data, required, optional=()):
    model.require(type(data) is dict and set(required) <= set(data) <= set(required) | set(optional), 'invalid private request')
    return data


def _id(value):
    model.require(type(value) is str and HEX64.fullmatch(value) is not None, 'invalid id')
    return value


def _gid(value):
    model.require(type(value) is str and len(value) == 32 and all(c in HEX32 for c in value), 'invalid group')
    return value


def _flag(value):
    model.require(type(value) is bool, 'invalid flag')
    return value


def _excerpt(text, n=60):
    text = ' '.join(text.split())
    return text if len(text) <= n else text[:n - 1] + '…'


class GroupsMixin:
    # ------------------------------------------------------------------ storage
    def _group_tables(self, db):
        db.execute('CREATE TABLE IF NOT EXISTS gmsgs (seq INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT NOT NULL UNIQUE, gid TEXT NOT NULL, ch TEXT NOT NULL, '
                   'author TEXT NOT NULL, mine INTEGER NOT NULL, at INTEGER NOT NULL, lam INTEGER NOT NULL, text TEXT NOT NULL, reply TEXT)')
        db.execute('CREATE INDEX IF NOT EXISTS gmsgs_ch ON gmsgs (gid, ch, seq)')
        db.execute('CREATE TABLE IF NOT EXISTS glikes (msg TEXT NOT NULL, ed TEXT NOT NULL, PRIMARY KEY (msg, ed))')
        db.execute('CREATE TABLE IF NOT EXISTS gpend (id TEXT PRIMARY KEY, gid TEXT NOT NULL, raw BLOB NOT NULL, at INTEGER NOT NULL)')
        db.execute('CREATE INDEX IF NOT EXISTS gpend_gid ON gpend (gid, at)')

    def _groups(self):
        return self.state().setdefault('groups', {})

    def _group(self, gid, joined=False):
        G = self._groups().get(_gid(gid))
        model.require(G is not None, 'not a group')
        if joined:
            model.require(G['joined'] and not G['out'], 'not in this group')
        return G

    def _me(self):
        return self.keys()[1].hex()

    def _gfold(self, G):
        return pg.fold(G['base'], G['ops'])

    def _gknown(self, G):
        """Every bundle the group has shown, also of the members who left: {ed: bundle}."""
        known = dict(G['base']['members'])
        for op in G['ops']:
            if op['p']['op'] == 'add':
                known.setdefault(op['p']['b']['ed'], op['p']['b'])
        return known

    def _new_group(self, gid, epoch, secret, base, joined, invited_by, rehearsal=False):
        return {'id': gid, 'epoch': epoch, 'secret': secret, 'base': base, 'ops': [], 'lam': base['lam'], 'joined': joined, 'out': False, 'by': invited_by,
                'at': self.now(), 'tx': None, 'rx': {}, 'prev': None, 'cursor': 0, 'read': {}, 'hold': {}, 'early': [], 'early_rk': {}, 'rk_done': [],
                'rehearsal': rehearsal, 'greeted': False, 'known': sorted(base['members'])}

    # ------------------------------------------------------------------ sending
    def _gsend(self, G, payload):
        """Seals `payload` with my chain in the group's mailbox; returns (envelope id, payload)."""
        model.require(G['joined'] and not G['out'] and G['tx'] is not None, 'not in this group')
        seed = self.keys()[0]
        G['lam'] += 1
        payload = {**payload, 'g': G['id'], 'e': G['epoch'], 'lam': G['lam'], 'at': self.now()}
        mk, ck = pg.step(bytes.fromhex(G['tx']['ck']))
        n = G['tx']['n']
        raw = pg.seal(seed, G['id'], G['epoch'], bytes.fromhex(G['secret']), mk, n, payload, self.now())
        self.hub.put(pg.parse(raw)[0], raw)
        G['tx'] = {'ck': ck.hex(), 'n': n + 1}
        return pm.envelope_id(raw), payload

    def _gcontrol(self, G, fields):
        eid, payload = self._gsend(G, {'k': 'gc', **fields})
        G['ops'].append({'id': eid, 'by': self._me(), 'p': payload})
        model.require(len(G['ops']) <= MAX_OPS, 'too many changes in this group')
        self._group_after(G)
        return eid

    def _gkeys(self, fid, payload):
        """A sealed 1:1 key message to a member (a friend or a peer); False if the channel is closed (blocked), which only means they get no keys."""
        try:
            self._send(fid, payload)
            return True
        except (model.Inapplicable, ValueError):
            return False

    def _sk(self, G, fid, chain, re):
        return self._gkeys(fid, {'k': 'sk', 'g': G['id'], 'e': G['epoch'], 'ck': chain['ck'], 'cn': chain['n'], 're': re})

    def _peers(self, G):
        """Makes sure every member can be sealed to (a member who is not a friend becomes a hidden peer)."""
        me = self._me()
        for ed, bundle in self._gfold(G)[0]['members'].items():
            if ed != me:
                try:
                    self._add_friend(bundle, peer=True)
                except ValueError:
                    pass

    # ------------------------------------------------------------------ after the control messages changed
    def _group_out(self, G):
        G['out'], G['tx'], G['rx'], G['prev'], G['hold'], G['early'], G['early_rk'], G['secret'] = True, None, {}, None, {}, [], {}, ''

    def _group_after(self, G):
        """The group as the control messages left it: am I still in, who is new (their hold), is a re-key due and is it mine to make, the keys that came early."""
        st, removed = self._gfold(G)
        me = self._me()
        if G['joined'] and not G['out'] and me not in st['members']:
            self._group_out(G)
            return
        for ed in st['members']:
            if ed != me and ed not in G['known']:
                G['known'].append(ed)
                if G['tx'] is not None:
                    G['hold'][ed] = dict(G['tx'])  # what I will hand them when they accept: everything I write from now on
        if not G['joined'] or G['out']:
            return
        self._peers(G)
        due = [r for r in removed if r not in G['rk_done']]
        if due and st['admins'] and st['admins'][0] == me:
            self._group_rekey(G, st, removed)
        self._group_drain(G)

    def _group_rekey(self, G, st, removed):
        me = self._me()
        G['prev'] = {'epoch': G['epoch'], 'secret': G['secret'], 'rx': G['rx']}
        G['epoch'] += 1
        G['secret'] = pg.new_secret().hex()
        G['tx'] = {'ck': pg.new_chain().hex(), 'n': 0}
        G['rx'], G['hold'], G['early'] = {}, {}, [e for e in G['early'] if e['e'] > G['epoch']]
        G['rk_done'] = (G['rk_done'] + [r for r in removed if r not in G['rk_done']])[-MAX_DONE:]
        for ed in st['members']:
            if ed != me:
                self._gkeys(ed, {'k': 'rk', 'g': G['id'], 'e': G['epoch'], 'secret': G['secret'], 'ck': G['tx']['ck'], 'cn': 0, 'done': G['rk_done'][-64:]})

    def _group_apply_rk(self, G, fid, p):
        joined = G['joined'] and not G['out']
        G['prev'] = {'epoch': G['epoch'], 'secret': G['secret'], 'rx': G['rx']} if joined else None
        G['epoch'], G['secret'] = p['e'], p['secret']
        G['rx'] = {fid: {'ck': p['ck'], 'n': p['cn'], 'skipped': {}}}
        G['hold'] = {}
        G['rk_done'] = (G['rk_done'] + [d for d in p['done'] if d not in G['rk_done']])[-MAX_DONE:]
        if joined:
            G['tx'] = {'ck': pg.new_chain().hex(), 'n': 0}
            for ed in self._gfold(G)[0]['members']:
                if ed != self._me():
                    self._sk(G, ed, G['tx'], False)
        self._group_drain(G)

    def _group_sk(self, G, fid, p):
        if fid not in G['rx']:
            G['rx'][fid] = {'ck': p['ck'], 'n': p['cn'], 'skipped': {}}
        if p['re']:
            self._sk(G, fid, G['hold'].pop(fid, None) or G['tx'], False)
        else:
            G['hold'].pop(fid, None)  # an answer: they have accepted and hold my chain already

    def _group_drain(self, G):
        """Keys that came before what they depend on (a chain of the next epoch, a chain of somebody whose addition I had not read yet)."""
        members = self._gfold(G)[0]['members']
        again = True
        while again:
            again = False
            keep = []
            for e in G['early']:
                if e['e'] < G['epoch']:
                    continue
                if e['e'] == G['epoch'] and G['joined'] and e['from'] in members:
                    self._group_sk(G, e['from'], e)
                else:
                    keep.append(e)
            G['early'] = keep
            nxt = G['early_rk'].get(str(G['epoch'] + 1))
            if nxt is not None and nxt['from'] in self._gfold(G)[0]['admins']:
                del G['early_rk'][str(G['epoch'] + 1)]
                self._group_apply_rk(G, nxt['from'], nxt['p'])
                again = True
                members = self._gfold(G)[0]['members']
            for e in [e for e in G['early_rk'] if int(e) <= G['epoch']]:
                del G['early_rk'][e]

    # ------------------------------------------------------------------ the 1:1 key messages
    def _group_keys(self, fid, friend, p, out):
        groups, gid = self._groups(), p['g']
        G = groups.get(gid)
        if p['k'] == 'gi':
            if friend.get('peer') or friend['blocked'] or (G is not None and not G['out']) or (G is None and len(groups) >= MAX_GROUPS):
                return
            base, me = p['base'], self._me()
            if fid not in base['members'] or me not in base['members']:
                out['rejected'] += 1
                return
            G = groups[gid] = self._new_group(gid, p['e'], p['secret'], base, False, fid, rehearsal=not self.partner)
            G['rx'] = {fid: {'ck': p['ck'], 'n': p['cn'], 'skipped': {}}}
            out['invited'].append(gid)
            out['dirty'] = True
            if not self.partner:
                self._group_join(G)
            return
        if G is None or G['out']:
            return
        out['dirty'] = True
        if p['k'] == 'rk':
            if p['e'] == G['epoch'] + 1 and fid in self._gfold(G)[0]['admins']:
                self._group_apply_rk(G, fid, p)
            elif p['e'] > G['epoch'] and len(G['early_rk']) < 4:
                G['early_rk'][str(p['e'])] = {'from': fid, 'p': p}  # before the control message that makes the sender an admin, or before the epoch it follows
            return
        if not G['joined']:
            return  # an invited person holds no chain before accepting: they ask for them (re) when they do
        if p['e'] < G['epoch']:
            return
        if p['e'] == G['epoch'] and fid in self._gfold(G)[0]['members']:
            self._group_sk(G, fid, p)
        elif len(G['early']) < MAX_EARLY and not any(e['from'] == fid and e['e'] == p['e'] for e in G['early']):
            G['early'].append({'from': fid, 'e': p['e'], 'ck': p['ck'], 'cn': p['cn'], 're': p['re']})

    def _group_join(self, G):
        """Accepting an invitation: my own chain, handed to every member, with the request for theirs."""
        G['joined'], G['tx'] = True, {'ck': pg.new_chain().hex(), 'n': 0}
        me = self._me()
        self._peers(G)
        for ed in self._gfold(G)[0]['members']:
            if ed != me:
                self._sk(G, ed, G['tx'], True)
                G['hold'][ed] = dict(G['tx'])  # a member who has not accepted yet gets everything I write from here
        self._group_after(G)

    # ------------------------------------------------------------------ receiving the group's envelopes
    def _group_boxes(self, G):
        period, boxes = pm.epoch_of(self.now()), {}
        for which, secret in (('cur', G['secret']), ('prev', G['prev']['secret'] if G['prev'] else '')):
            if secret:
                for e in (period - 1, period, period + 1):
                    boxes.setdefault(pg.mailbox(bytes.fromhex(secret), e), which)
        return boxes

    def _group_sync(self, G, db, out):
        if not G['joined'] or G['out']:
            return
        boxes = self._group_boxes(G)
        top = G['cursor']
        for seq, mb, raw in self.hub.poll(list(boxes), G['cursor'], 500):
            top = max(top, seq)
            if self._group_envelope(G, db, out, boxes[mb], raw) == 'pending':
                self._group_park(G, db, raw)
        if top != G['cursor']:
            G['cursor'] = top
            out['dirty'] = True
        self._group_retry(G, db, out, boxes)

    def _group_park(self, G, db, raw):
        db.execute('INSERT OR IGNORE INTO gpend (id, gid, raw, at) VALUES (?, ?, ?, ?)', (pm.envelope_id(raw), G['id'], raw, self.now()))
        db.execute('DELETE FROM gpend WHERE gid = ? AND id NOT IN (SELECT id FROM gpend WHERE gid = ? ORDER BY at DESC, rowid DESC LIMIT ?)', (G['id'], G['id'], MAX_PENDING))

    def _group_retry(self, G, db, out, boxes):
        db.execute('DELETE FROM gpend WHERE gid = ? AND at < ?', (G['id'], self.now() - PENDING_MS))
        for row in db.execute('SELECT id, raw FROM gpend WHERE gid = ? ORDER BY at', (G['id'],)).fetchall():
            raw = bytes(row['raw'])
            mb = pg.parse(raw)[0]
            if mb not in boxes:
                db.execute('DELETE FROM gpend WHERE id = ?', (row['id'],))
            elif self._group_envelope(G, db, out, boxes[mb], raw) != 'pending':
                db.execute('DELETE FROM gpend WHERE id = ?', (row['id'],))

    def _group_envelope(self, G, db, out, which, raw):
        """'done', 'rejected', 'old' (a key that was used or comes from before I joined) or 'pending' (the chain it needs has not come yet)."""
        eid = pm.envelope_id(raw)
        if db.execute('SELECT 1 FROM seen WHERE id = ?', (eid,)).fetchone():
            return 'done'
        try:
            _, tag, n, _ = pg.parse(raw)
        except ValueError:
            out['rejected'] += 1
            return 'rejected'
        cur, me = which == 'cur', self._me()
        epoch, secret, rx = (G['epoch'], G['secret'], G['rx']) if cur else (G['prev']['epoch'], G['prev']['secret'], G['prev']['rx'])
        members = self._gfold(G)[0]['members']
        eligible = members if cur else self._gknown(G)
        by_tag = {pg.sender_tag(bytes.fromhex(secret), ed, epoch): ed for ed in eligible}
        ed = by_tag.get(tag)
        if ed == me:
            db.execute('INSERT OR IGNORE INTO seen (id) VALUES (?)', (eid,))
            return 'done'
        if ed is None or ed not in rx:
            return 'pending'
        try:
            mk, moved = pg.take(rx[ed], n)
        except ValueError:
            return 'old' if n < rx[ed]['n'] else 'rejected'
        try:
            p, _ = pg.open_(G['id'], epoch, ed, mk, raw)
        except pm.SealError:
            out['rejected'] += 1
            return 'rejected'
        rx[ed] = moved
        db.execute('INSERT OR IGNORE INTO seen (id) VALUES (?)', (eid,))
        out['dirty'] = True
        if not pg.valid_payload(p, G['id'], epoch):
            out['rejected'] += 1
            return 'rejected'
        out['received'] += 1
        G['lam'] = max(G['lam'], p['lam'])
        if p['k'] == 'gc':
            if len(G['ops']) < MAX_OPS and not any(o['id'] == eid for o in G['ops']):
                G['ops'].append({'id': eid, 'by': ed, 'p': p})
                self._group_after(G)
        elif p['k'] == 'gm':
            channels = {c['id'] for c in self._gfold(G)[0]['channels']}
            reply = p['r'] if p['r'] and db.execute('SELECT 1 FROM gmsgs WHERE id = ? AND gid = ?', (p['r'], G['id'])).fetchone() else None
            db.execute('INSERT OR IGNORE INTO gmsgs (id, gid, ch, author, mine, at, lam, text, reply) VALUES (?, ?, ?, ?, 0, ?, ?, ?, ?)',
                       (eid, G['id'], p['ch'] if p['ch'] in channels else 'general', ed, min(p['at'], self.now() + SKEW_MS), p['lam'], p['t'], reply))
            out['gnew'].append((G['id'], p['ch'], ed, p['t']))
        elif db.execute('SELECT 1 FROM gmsgs WHERE id = ? AND gid = ?', (p['m'], G['id'])).fetchone():
            if p['on']:
                db.execute('INSERT OR IGNORE INTO glikes (msg, ed) VALUES (?, ?)', (p['m'], ed))
            else:
                db.execute('DELETE FROM glikes WHERE msg = ? AND ed = ?', (p['m'], ed))
        return 'done'

    # ------------------------------------------------------------------ the person's actions
    def _check_text(self, text):
        model.require(pm.plain_text(text), 'invalid text')

    def _check_name(self, name):
        model.require(pg._name(name), 'invalid name')
        return name

    def group_create(self, data):
        _fields(data, ('name', 'members'), ('color', 'rehearsal'))
        name, members = self._check_name(data['name']), data['members']
        model.require(type(members) is list and 1 <= len(members) < pg.MAX_MEMBERS and len(set(members)) == len(members), 'invalid members')
        with self.lock:
            groups = self._groups()
            model.require(len(groups) < MAX_GROUPS, 'too many groups')
            for fid in members:
                friend = self._friend(fid)
                model.require(not friend['blocked'], 'blocked')
            mine = self.keys()[3]
            color = data.get('color', mine['color'])
            model.require(color in model.COLORS, 'invalid colour')
            gid = pg.new_gid()
            G = groups[gid] = self._new_group(gid, 0, pg.new_secret().hex(), pg.snapshot(name, color, mine), True, mine['ed'], rehearsal=bool(data.get('rehearsal')))
            G['tx'] = {'ck': pg.new_chain().hex(), 'n': 0}
            for fid in members:
                self._group_invite(G, fid)
            self._write()
            return {'id': gid, **self.view()}

    def _group_invite(self, G, fid):
        """An admin adds a friend: the control message to the group, and the invitation (the state with them in it, the secret, my chain after it) to them."""
        friend = self._friend(fid)
        st = self._gfold(G)[0]
        model.require(self._me() in st['admins'], 'only an admin adds')
        model.require(fid not in st['members'] and len(st['members']) < pg.MAX_MEMBERS, 'cannot add')
        self._gcontrol(G, {'op': 'add', 'b': friend['bundle']})
        base = {**self._gfold(G)[0], 'lam': G['lam']}
        if not self._gkeys(fid, {'k': 'gi', 'g': G['id'], 'e': G['epoch'], 'secret': G['secret'], 'base': base, 'ck': G['tx']['ck'], 'cn': G['tx']['n']}):
            raise model.Inapplicable('blocked')

    def group_add(self, data):
        _fields(data, ('id', 'friend'))
        with self.lock:
            G = self._group(data['id'], True)
            self._friend(data['friend'])
            self._group_invite(G, data['friend'])
            self._write()
            return self.view()

    def _admin_op(self, data, fields, check):
        with self.lock:
            G = self._group(data['id'], True)
            st = self._gfold(G)[0]
            model.require(self._me() in st['admins'], 'only an admin does this')
            model.require(check(st), 'cannot do this')
            self._gcontrol(G, fields(st))
            self._write()
            return self.view()

    def group_remove(self, data):
        _fields(data, ('id', 'member'))
        who = _id(data['member'])
        return self._admin_op(data, lambda st: {'op': 'remove', 'to': who},
                              lambda st: who in st['members'] and who != self._me() and not (who in st['admins'] and len(st['admins']) == 1))

    def group_rename(self, data):
        _fields(data, ('id', 'name'))
        name = self._check_name(data['name'])
        return self._admin_op(data, lambda st: {'op': 'rename', 'name': name}, lambda st: name != st['name'])

    def group_channel(self, data):
        _fields(data, ('id', 'name'))
        name = self._check_name(data['name'])
        model.require(len(name) <= pg.MAX_NAME)
        return self._admin_op(data, lambda st: {'op': 'chan', 'name': name}, lambda st: len(st['channels']) < pg.MAX_CHANNELS and all(c['name'] != name for c in st['channels']))

    def group_admin(self, data):
        _fields(data, ('id', 'member'))
        who = _id(data['member'])
        return self._admin_op(data, lambda st: {'op': 'admin', 'to': who}, lambda st: who in st['members'] and who not in st['admins'])

    def group_leave(self, data):
        _fields(data, ('id',))
        with self.lock:
            G = self._group(data['id'], True)
            st, me = self._gfold(G)[0], self._me()
            model.require(not (me in st['admins'] and len(st['admins']) == 1 and len(st['members']) > 1), 'make somebody else an admin first')
            self._gcontrol(G, {'op': 'leave'})
            self._write()
            return self.view()

    def group_accept(self, data):
        _fields(data, ('id',))
        with self.lock:
            G = self._group(data['id'])
            model.require(not G['joined'] and not G['out'], 'not an invitation')
            self._group_join(G)
            self._write()
            return self.view()

    def group_decline(self, data):
        _fields(data, ('id',))
        with self.lock:
            G = self._group(data['id'])
            model.require(not G['joined'], 'not an invitation')
            self._group_delete(G)
            self._write()
            return self.view()

    def group_forget(self, data):
        """Deletes the copy of a group I am out of (or an invitation): its messages go with it."""
        _fields(data, ('id',))
        with self.lock:
            G = self._group(data['id'])
            model.require(G['out'] or not G['joined'], 'leave the group first')
            self._group_delete(G)
            self._write()
            return self.view()

    def _group_delete(self, G):
        self._groups().pop(G['id'], None)
        db = self._db()
        try:
            with transaction(db):
                db.execute('DELETE FROM glikes WHERE msg IN (SELECT id FROM gmsgs WHERE gid = ?)', (G['id'],))
                db.execute('DELETE FROM gmsgs WHERE gid = ?', (G['id'],))
                db.execute('DELETE FROM gpend WHERE gid = ?', (G['id'],))
        finally:
            db.close()

    def group_send(self, data):
        _fields(data, ('id', 'ch', 'text'), ('reply',))
        self._check_text(data['text'])
        with self.lock:
            G = self._group(data['id'], True)
            model.require(any(c['id'] == data['ch'] for c in self._gfold(G)[0]['channels']), 'no such channel')
            db = self._db()
            try:
                reply = data.get('reply')
                if reply is not None:
                    model.require(type(reply) is str and db.execute('SELECT 1 FROM gmsgs WHERE id = ? AND gid = ?', (reply, G['id'])).fetchone() is not None, 'no such message')
                eid, payload = self._gsend(G, {'k': 'gm', 'ch': data['ch'], 't': data['text'], 'r': reply})
                with transaction(db):
                    db.execute('INSERT INTO gmsgs (id, gid, ch, author, mine, at, lam, text, reply) VALUES (?, ?, ?, ?, 1, ?, ?, ?, ?)',
                               (eid, G['id'], data['ch'], self._me(), payload['at'], payload['lam'], data['text'], reply))
                self._write()
                return {'message': self._gmessage(db, G, eid)}
            finally:
                db.close()

    def group_like(self, data):
        _fields(data, ('id', 'msg', 'on'))
        _flag(data['on'])
        with self.lock:
            G = self._group(data['id'], True)
            db = self._db()
            try:
                model.require(type(data['msg']) is str and db.execute('SELECT 1 FROM gmsgs WHERE id = ? AND gid = ?', (data['msg'], G['id'])).fetchone() is not None, 'no such message')
                self._gsend(G, {'k': 'gl', 'm': data['msg'], 'on': data['on']})
                if data['on']:
                    db.execute('INSERT OR IGNORE INTO glikes (msg, ed) VALUES (?, ?)', (data['msg'], self._me()))
                else:
                    db.execute('DELETE FROM glikes WHERE msg = ? AND ed = ?', (data['msg'], self._me()))
                self._write()
                return {'message': self._gmessage(db, G, data['msg'])}
            finally:
                db.close()

    # ------------------------------------------------------------------ reading
    def _gmessage(self, db, G, eid, known=None):
        known = known if known is not None else self._gknown(G)
        row = db.execute('SELECT seq, id, ch, author, mine, at, text, reply FROM gmsgs WHERE id = ?', (eid,)).fetchone()
        quote = db.execute('SELECT id, author, text FROM gmsgs WHERE id = ?', (row['reply'],)).fetchone() if row['reply'] else None
        likers = [r['ed'] for r in db.execute('SELECT ed FROM glikes WHERE msg = ?', (eid,)).fetchall()]
        me = self._me()
        name = lambda ed: known[ed]['name'] if ed in known else '?'
        return {'seq': row['seq'], 'id': row['id'], 'ch': row['ch'], 'mine': bool(row['mine']), 'author': row['author'], 'name': name(row['author']),
                'color': known[row['author']]['color'] if row['author'] in known else '#2888c7', 'at': row['at'], 'text': row['text'],
                'likes': len(likers), 'like_me': me in likers, 'likers': [name(ed) for ed in likers if ed != me][:8],
                'reply': {'id': quote['id'], 'mine': quote['author'] == me, 'name': name(quote['author']), 'text': _excerpt(quote['text'], 140)} if quote else None}

    def group_thread(self, data):
        _fields(data, ('id', 'ch'), ('before', 'limit'))
        before, limit = data.get('before'), data.get('limit', PAGE)
        model.require((before is None or type(before) is int and before > 0) and type(limit) is int and 0 < limit <= PAGE and type(data['ch']) is str)
        with self.lock:
            G = self._group(data['id'])
            db = self._db()
            try:
                known = self._gknown(G)
                rows = db.execute('SELECT id FROM gmsgs WHERE gid = ? AND ch = ?%s ORDER BY seq DESC LIMIT ?' % (' AND seq < ?' if before else ''),
                                  (G['id'], data['ch'], *((before,) if before else ()), limit + 1)).fetchall()
                more = len(rows) > limit
                messages = [self._gmessage(db, G, r['id'], known) for r in reversed(rows[:limit])]
                top = db.execute('SELECT COALESCE(MAX(seq), 0) FROM gmsgs WHERE gid = ? AND ch = ?', (G['id'], data['ch'])).fetchone()[0]
            finally:
                db.close()
            if not before and top > G['read'].get(data['ch'], 0):
                G['read'][data['ch']] = top
                self._write()
            return {'messages': messages, 'more': more}

    def _group_view(self, db, G, friends):
        st, removed = self._gfold(G)
        me, known = self._me(), self._gknown(G)
        by = known.get(G['by'], {}).get('name', '?')
        read = G['read']
        channels, total = [], 0
        for c in st['channels']:
            unread = db.execute('SELECT COUNT(*) FROM gmsgs WHERE gid = ? AND ch = ? AND mine = 0 AND seq > ?', (G['id'], c['id'], read.get(c['id'], 0))).fetchone()[0]
            channels.append({'id': c['id'], 'name': c['name'], 'unread': unread})
            total += unread
        last = db.execute('SELECT text, at, mine, author, ch FROM gmsgs WHERE gid = ? ORDER BY seq DESC LIMIT 1', (G['id'],)).fetchone()
        members = [{'id': ed, 'name': b['name'], 'color': b['color'], 'admin': ed in st['admins'], 'me': ed == me, 'friend': ed in friends, 'tag': model.default_profile(ed)['tag']}
                   for ed, b in st['members'].items()]
        members.sort(key=lambda m: (not m['me'], not m['admin'], m['name']))
        return {'id': G['id'], 'name': st['name'], 'color': st['color'], 'epoch': G['epoch'], 'joined': G['joined'], 'out': G['out'], 'by': by, 'at': G['at'],
                'rehearsal': G['rehearsal'], 'admin': me in st['admins'], 'members': members, 'channels': channels, 'unread': total,
                'rekey': bool([r for r in removed if r not in G['rk_done']]) and G['joined'] and not G['out'],
                'last': {'text': _excerpt(last['text'], 90), 'at': last['at'], 'mine': bool(last['mine']), 'ch': last['ch'],
                         'name': known.get(last['author'], {}).get('name', '?')} if last else None}

    def groups_view(self, db):
        friends = {fid for fid, f in self.state()['friends'].items() if not f.get('peer')}
        out = [self._group_view(db, G, friends) for G in self._groups().values()]
        out.sort(key=lambda g: (-(g['last']['at'] if g['last'] else g['at']), g['name']))
        return out

    # ------------------------------------------------------------------ rehearsal: a group with two partner copies
    def group_rehearsal(self, data):
        _fields(data, (), ('lang',))
        lang = data.get('lang', 'el')
        model.require(lang in GROUP_TALK)
        with self.lock:
            state = self.state()
            if not state['rehearsal']:
                self.set_rehearsal({'on': True, 'lang': lang})
            state['rlang'] = lang  # D385: the partners' names in the language of the page
            elena, petros = self.elena(), self.petros()
            me, e, p = self.keys(), elena.keys(), petros.keys()
            self._add_friend(p[3], rehearsal='petros')
            petros._add_friend(me[3])
            petros._add_friend(e[3], peer=True)
            elena._add_friend(p[3], peer=True)
            for api in (self, elena, petros):
                api._write()
            existing = next((G for G in self._groups().values() if G['rehearsal'] and G['joined'] and not G['out']), None)
            if existing is None:
                self.group_create({'name': GROUP_TALK[lang]['name'], 'members': [e[1].hex(), p[1].hex()], 'rehearsal': True})
            self.sync({})
            return self.view()

    def _rehearse_groups(self, me, got):
        """A partner's turn in the groups: answer what the person wrote (Despina says it came in encrypted, Ermioni puts a ♥), and greet once."""
        wrote = False
        groups = self._groups()
        for gid, ch, author, text in got['gnew']:
            G = groups.get(gid)
            if G is None or author != me or not G['joined'] or G['out']:
                continue
            talk = GROUP_TALK['el' if pg_greek(text) else 'en']
            if self.partner_key == 'elena':
                names = {c['id']: c['name'] for c in self._gfold(G)[0]['channels']}
                self.group_send({'id': gid, 'ch': ch if ch in names else 'general', 'text': talk['echo'] % (names.get(ch, ch), _excerpt(text))})
            else:
                db = self._db()
                try:
                    mid = db.execute('SELECT id FROM gmsgs WHERE gid = ? AND author = ? AND text = ? ORDER BY seq DESC LIMIT 1', (gid, me, text)).fetchone()
                finally:
                    db.close()
                if mid:
                    self.group_like({'id': gid, 'msg': mid['id'], 'on': True})
            wrote = True
        for G in list(groups.values()):
            if G['joined'] and not G['out'] and not G['greeted']:
                talk = GROUP_TALK['el' if pg_greek(G['base']['name']) else 'en']
                G['greeted'] = True
                self.group_send({'id': G['id'], 'ch': 'general', 'text': talk['elena' if self.partner_key == 'elena' else 'petros']})
                wrote = True
        return wrote


def pg_greek(text):
    return any('Ͱ' <= c <= 'Ͽ' or 'ἀ' <= c <= '῿' for c in text)
