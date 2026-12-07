"""Private groups (D377, slice P4 of docs/DESMOU_CHAT_PRIVATE_DESIGN.md): sender keys, the names of a group's mailboxes and the fold of its control messages.
Pure functions, no I/O, no state: desmou/api/pm_groups.py keeps the state and the transport; this file is what has to be right.

A group has an id (16 random bytes), a secret (32 random bytes) and an **epoch** that only rises. The secret names the group's mailbox (a new name every 30 days,
as the 1:1 mailboxes) and is the only thing the relay would need to read a group's envelopes, which is why it travels only inside sealed 1:1 messages (kind
``gi`` to a new member, ``rk`` to the remaining members after somebody left or was removed). Each member has a **chain key** per epoch, handed to the others over
their 1:1 channels (kind ``sk``) and ratcheted per message: ``mk = HMAC(ck, 0x01)``, ``ck' = HMAC(ck, 0x02)``. A message is the payload signed by the sender's
Ed25519 identity key (over the group, the epoch and the sender), padded to a size class, and encrypted with a key derived from ``mk``; the envelope is
``{"v":1,"mb":<mailbox>,"s":<sender tag>,"n":<counter>,"ct":<ciphertext>}``. The sender tag is 8 bytes of ``HMAC(secret, sender ‖ epoch)``: stable for a member
within an epoch, so the relay can see that two envelopes have one writer and how many a writer wrote (it cannot see who; D377 says so in the threat model).

Forward secrecy within an epoch is the chain's: a message key is gone once used, and a later chain key does not open earlier messages. A member who leaves or is
removed holds the old secret and the old chains and reads nothing after the re-key (a new secret, a new epoch, new chains), and a member who joins is handed the
current chain only, so what was written before stays unreadable to them.

Not constant-time, like the rest of the plain-Python cryptography (docs/DESMOU_CHAT_PRIVATE_DESIGN.md §3)."""
import hashlib
import hmac
import json
import secrets
import struct

from desmou import legacy
from desmou.community import aead, ed25519, pm
from desmou.community.chat import COLORS, HEX64, MAX, _plain, canonical

VERSION = 1
SALT = legacy.PG_SALT  # never changes (D380, 2a)
DOMAIN = legacy.PG_DOMAIN
MAX_MEMBERS = 16  # a re-key is n·(n−1) envelopes; raised only by a measurement
MAX_CHANNELS = 20
SKIP_MAX = 256  # message keys kept for envelopes that arrive out of order
MAX_NAME = 60
OPS = ('add', 'remove', 'leave', 'rename', 'chan', 'admin')
SealError = pm.SealError


def require(condition, message='invalid group message'):
    if not condition:
        raise ValueError(message)


def new_gid():
    return secrets.token_hex(16)


def new_secret():
    return secrets.token_bytes(32)


def new_chain():
    return secrets.token_bytes(32)


# ----------------------------------------------------------------------------- names
def mailbox(secret, period):
    """The opaque name (32 hex) of a group's mailbox in a 30-day period."""
    return hmac.new(secret, b'gm' + struct.pack('>Q', period), hashlib.sha256).digest()[:16].hex()


def sender_tag(secret, ed_hex, epoch):
    """The 8-byte (16 hex) tag that tells the members whose chain an envelope is on, within an epoch."""
    return hmac.new(secret, b'sid' + bytes.fromhex(ed_hex) + struct.pack('>Q', epoch), hashlib.sha256).digest()[:8].hex()


def channel_id(by, lam, name):
    return 'c' + hashlib.sha256(('%s:%d:%s' % (by, lam, name)).encode('utf-8')).hexdigest()[:10]


# ----------------------------------------------------------------------------- the chain
def step(ck):
    """(message key, next chain key)."""
    return hmac.new(ck, b'\x01', hashlib.sha256).digest(), hmac.new(ck, b'\x02', hashlib.sha256).digest()


def _keys(mk):
    okm = aead.hkdf(mk, SALT, b'mk', 44)
    return okm[:32], okm[32:]


def take(rx, n):
    """(message key, new state) for counter `n` of a receiving chain `rx = {"ck", "n", "skipped"}` (ck is the key of counter rx["n"]), without changing `rx`:
    the caller keeps the new state only when the envelope proved good, so a forged envelope cannot move a chain."""
    require(type(n) is int and 0 <= n < 2 ** 53)
    skipped = dict(rx.get('skipped', {}))
    if str(n) in skipped:
        mk = bytes.fromhex(skipped.pop(str(n)))
        return mk, {'ck': rx['ck'], 'n': rx['n'], 'skipped': skipped}
    require(n >= rx['n'], 'a message key already used')
    require(n - rx['n'] <= SKIP_MAX, 'too many messages missing')
    ck, mk = bytes.fromhex(rx['ck']), None
    for i in range(rx['n'], n + 1):
        mk, ck = step(ck)
        if i < n:
            skipped[str(i)] = mk.hex()
    while len(skipped) > SKIP_MAX:
        skipped.pop(min(skipped, key=int))
    return mk, {'ck': ck.hex(), 'n': n + 1, 'skipped': skipped}


# ----------------------------------------------------------------------------- the envelope
def _context(gid, epoch, ed):
    return bytes.fromhex(gid) + struct.pack('>Q', epoch) + bytes.fromhex(ed)


def seal(ed_seed, gid, epoch, secret, mk, n, payload, now_ms):
    """The canonical envelope bytes of `payload` (a dict with a 'k' kind) written by this member with message key `mk`, counter `n`."""
    ed = ed25519.public_key(ed_seed).hex()
    mb, tag = mailbox(secret, pm.epoch_of(now_ms)), sender_tag(secret, ed, epoch)
    body = canonical(payload)
    inner = canonical({'p': payload, 's': ed25519.sign(ed_seed, DOMAIN + b'msg' + _context(gid, epoch, ed) + body).hex()})
    key, nonce = _keys(mk)
    sealed = aead.seal(key, nonce, pm._pad(inner), SALT + bytes.fromhex(mb) + bytes.fromhex(tag) + struct.pack('>Q', n))
    raw = canonical({'v': VERSION, 'mb': mb, 's': tag, 'n': n, 'ct': pm.b64(sealed)})
    pm.require(len(raw) <= pm.MAX_ENVELOPE, 'group message too large')
    return raw


def parse(raw):
    """(mailbox, tag, n, sealed) of canonical group envelope bytes; ValueError for anything else."""
    require(type(raw) is bytes and len(raw) <= pm.MAX_ENVELOPE)
    env = json.loads(raw)
    require(type(env) is dict and set(env) == {'v', 'mb', 's', 'n', 'ct'} and env['v'] == VERSION and canonical(env) == raw)
    require(type(env['n']) is int and 0 <= env['n'] < 2 ** 53)
    pm.hex_of(env['mb'], 16)
    pm.hex_of(env['s'], 8)
    return env['mb'], env['s'], env['n'], pm.unb64(env['ct'])


def is_group_envelope(raw):
    try:
        parse(raw)
        return True
    except (ValueError, TypeError, KeyError, UnicodeDecodeError, struct.error, RecursionError):
        return False


def open_(gid, epoch, from_ed, mk, raw):
    """The payload of a group envelope written by `from_ed` (hex) with message key `mk`, or SealError: the encryption, the padding and the member's signature."""
    try:
        mb, tag, n, sealed = parse(raw)
        key, nonce = _keys(mk)
        inner = json.loads(pm._unpad(aead.open_(key, nonce, sealed, SALT + bytes.fromhex(mb) + bytes.fromhex(tag) + struct.pack('>Q', n))))
        require(type(inner) is dict and set(inner) == {'p', 's'} and type(inner['p']) is dict)
        ed = bytes.fromhex(from_ed)
        require(ed25519.verify(ed, DOMAIN + b'msg' + _context(gid, epoch, from_ed) + canonical(inner['p']), pm.hex_of(inner['s'], 64)), 'forged')
        return inner['p'], n
    except (ValueError, TypeError, KeyError, UnicodeDecodeError, struct.error, RecursionError, aead.AuthError) as e:
        raise SealError(str(e) or 'does not open')


# ----------------------------------------------------------------------------- what a payload may be
def _int(v, lo=0):
    return type(v) is int and lo <= v < 2 ** 53


def _name(v):
    return type(v) is str and _plain(v, MAX_NAME, lines=False)


def valid_payload(p, gid, epoch):
    """The shape of a group payload (the signature is checked by `open_`, the rules of who may do what by `fold`)."""
    if type(p) is not dict or p.get('g') != gid or p.get('e') != epoch or not _int(p.get('at')) or not _int(p.get('lam')):
        return False
    k = p.get('k')
    if k == 'gm':
        return (set(p) == {'k', 'g', 'e', 'ch', 't', 'r', 'lam', 'at'} and pm.plain_text(p['t']) and (type(p['ch']) is str and 1 <= len(p['ch']) <= 12)
                and (p['r'] is None or type(p['r']) is str and len(p['r']) == 64))
    if k == 'gl':
        return set(p) == {'k', 'g', 'e', 'm', 'on', 'lam', 'at'} and type(p['m']) is str and len(p['m']) == 64 and type(p['on']) is bool
    if k == 'gc':
        op = p.get('op')
        base = {'k', 'g', 'e', 'op', 'lam', 'at'}
        if op == 'add':
            return set(p) == base | {'b'} and _bundle_ok(p['b'])
        if op in ('remove', 'admin'):
            return set(p) == base | {'to'} and type(p['to']) is str and HEX64.fullmatch(p['to']) is not None
        if op == 'leave':
            return set(p) == base
        if op in ('rename', 'chan'):
            return set(p) == base | {'name'} and _name(p['name'])
    return False


def _bundle_ok(b):
    try:
        pm.check_bundle(b)
        return True
    except (ValueError, TypeError, KeyError):
        return False


def valid_snapshot(b):
    """The shape of a group's state as an invitation hands it over (every bundle signed by its own key, the admins members, the names plain)."""
    if type(b) is not dict or set(b) != {'name', 'color', 'admins', 'members', 'channels', 'lam'}:
        return False
    members, admins, channels = b['members'], b['admins'], b['channels']
    if not (_name(b['name']) and b['color'] in COLORS and _int(b['lam']) and type(members) is dict and 1 <= len(members) <= MAX_MEMBERS
            and type(admins) is list and 1 <= len(admins) <= len(members) and len(set(admins)) == len(admins) and all(a in members for a in admins)
            and type(channels) is list and 1 <= len(channels) <= MAX_CHANNELS):
        return False
    if not all(type(ed) is str and HEX64.fullmatch(ed) and _bundle_ok(m) and m['ed'] == ed for ed, m in members.items()):
        return False
    ids = set()
    for c in channels:
        if type(c) is not dict or set(c) != {'id', 'name'} or not (type(c['id']) is str and 1 <= len(c['id']) <= 12 and _name(c['name'])) or c['id'] in ids:
            return False
        ids.add(c['id'])
    return True


def valid_keys(p):
    """The shape of the three sealed 1:1 messages that carry a group's keys (the 1:1 envelope's own fields 'at' and 'n' are checked by the caller).
    ``gi`` an invitation (the group's secret and state, and the inviter's chain), ``sk`` a member's chain (``re``: please send me yours), ``rk`` a re-key
    (the new secret and epoch, the sender's new chain, the ids of the removals it covers)."""
    if type(p) is not dict:
        return False
    k, gid, chain = p.get('k'), p.get('g'), p.get('ck')
    common = (type(gid) is str and len(gid) == 32 and all(c in '0123456789abcdef' for c in gid) and _int(p.get('e')) and type(chain) is str and len(chain) == 64
              and all(c in '0123456789abcdef' for c in chain) and _int(p.get('cn')))
    if not common:
        return False
    if k == 'sk':
        return set(p) == {'k', 'g', 'e', 'ck', 'cn', 're', 'at', 'n'} and type(p['re']) is bool
    secret = p.get('secret')
    if not (type(secret) is str and len(secret) == 64 and all(c in '0123456789abcdef' for c in secret)):
        return False
    if k == 'gi':
        return set(p) == {'k', 'g', 'e', 'secret', 'base', 'ck', 'cn', 'at', 'n'} and valid_snapshot(p['base'])
    if k == 'rk':
        done = p.get('done')
        return (set(p) == {'k', 'g', 'e', 'secret', 'done', 'ck', 'cn', 'at', 'n'} and type(done) is list and len(done) <= 64
                and all(type(d) is str and HEX64.fullmatch(d) for d in done))
    return False


# ----------------------------------------------------------------------------- the fold of the control messages
def snapshot(name, color, creator_bundle, lam=0):
    return {'name': name, 'color': color, 'admins': [creator_bundle['ed']], 'members': {creator_bundle['ed']: creator_bundle}, 'channels': [{'id': 'general', 'name': 'general'}], 'lam': lam}


def fold(base, ops):
    """The group as the control messages left it: `base` (what a member was handed on joining) and `ops`, each `{id, by, lam, p}` (p: the verified payload of a
    ``gc`` message), applied in the order (lam, by, id) whatever the order they arrived in. A rule that does not apply is skipped. Returns (state, removed): the
    state `{name, admins, members, channels}` and the ids of the ops that took a member away (they ask for a re-key)."""
    s = json.loads(json.dumps(base))
    removed = []
    for op in sorted(ops, key=lambda o: (o['p']['lam'], o['by'], o['id'])):
        p, by = op['p'], op['by']
        if by not in s['members']:
            continue
        kind, admin = p['op'], by in s['admins']
        if kind == 'add' and admin and p['b']['ed'] not in s['members'] and len(s['members']) < MAX_MEMBERS:
            s['members'][p['b']['ed']] = p['b']
        elif kind == 'remove' and admin and p['to'] in s['members'] and p['to'] != by and not (p['to'] in s['admins'] and len(s['admins']) == 1):
            del s['members'][p['to']]
            s['admins'] = [a for a in s['admins'] if a != p['to']]
            removed.append(op['id'])
        elif kind == 'leave' and not (by in s['admins'] and len(s['admins']) == 1 and len(s['members']) > 1):
            del s['members'][by]
            s['admins'] = [a for a in s['admins'] if a != by]
            removed.append(op['id'])
        elif kind == 'rename' and admin:
            s['name'] = p['name']
        elif kind == 'chan' and admin and len(s['channels']) < MAX_CHANNELS and not any(c['name'] == p['name'] for c in s['channels']):
            s['channels'].append({'id': channel_id(by, p['lam'], p['name']), 'name': p['name']})
        elif kind == 'admin' and admin and p['to'] in s['members'] and p['to'] not in s['admins']:
            s['admins'].append(p['to'])
    return s, removed
