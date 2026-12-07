"""Private conversations: the model (D375, P2; design and threat model in docs/DESMOU_CHAT_PRIVATE_DESIGN.md).

Pure functions, no I/O, no network: keys, signed key bundles, safety numbers, mailbox names and the
sealed message. The private scope's store and routes are desmou.api.pm; a transport only moves the
opaque envelopes.

A person has the chat's Ed25519 identity (desmou.community.ed25519) and a static X25519 key. A
**bundle** {v, ed, x, at, name, color, sig} is signed by the identity key, so a key cannot be attached
to somebody else's identity.

**A sealed message** from A to B (phase 1: static keys, no forward secrecy is claimed): a fresh
ephemeral key e; dh1 = X25519(e, xB), dh2 = X25519(xA, xB); HKDF-SHA256(dh1 || dh2, info = e_pub ||
xA_pub || xB_pub) gives a key and a nonce used once; the plaintext is A's signed payload, padded to a
bucket; ChaCha20-Poly1305 with the mailbox and e_pub as additional data. The envelope
{"v":1,"mb","e","ct"} names nobody. **A hello** (the answer to an invitation link) is sealed to the
inviter with the ephemeral key only, because the inviter does not know the sender's static key yet; the
signed bundle inside says who it is.

Not constant-time (see x25519.py); the keys never leave the private scope.
"""
import base64
import hashlib
import hmac
import json
import secrets
import struct

from desmou import legacy
from desmou.community import aead, ed25519, x25519
from desmou.community.chat import COLORS, MAX, _plain, canonical

VERSION = 1
SALT = legacy.PM_SALT  # never changes (D380, 2a): a new label would make every existing key and mailbox unreadable
DOMAIN = legacy.PM_DOMAIN
BUCKETS = (256, 1024, 4096, 16384)  # the plaintext's size classes: the relay sees the class, not the length
EPOCH_MS = 30 * 24 * 3600 * 1000  # the mailbox names change every 30 days
MAX_ENVELOPE = 32768
MAX_TEXT = MAX['text']
HEX32 = '0123456789abcdef'


class SealError(ValueError):
    """An envelope that does not open: not for this key, damaged, forged or not from that friend."""


def require(condition, message='invalid private message'):
    if not condition:
        raise ValueError(message)


def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode('ascii')


def unb64(text):
    require(type(text) is str and text.isascii() and len(text) <= 2 * MAX_ENVELOPE)
    data = base64.urlsafe_b64decode(text + '=' * (-len(text) % 4))
    require(b64(data) == text, 'not canonical base64')
    return data


def hex_of(value, size):
    require(type(value) is str and len(value) == 2 * size and all(c in HEX32 for c in value))
    return bytes.fromhex(value)


# ----------------------------------------------------------------------------- keys and bundles
def new_x_secret():
    return x25519.generate()


def make_bundle(ed_seed, x_secret, at, name, color):
    """The signed key bundle of the person (public: it goes into an invitation link)."""
    require(type(at) is int and 0 <= at < 2 ** 53 and _plain(name, MAX['profile_name']) and color in COLORS)
    ed = ed25519.public_key(ed_seed)
    body = {'v': VERSION, 'ed': ed.hex(), 'x': x25519.public_key(x_secret).hex(), 'at': at, 'name': name, 'color': color}
    return {**body, 'sig': ed25519.sign(ed_seed, DOMAIN + b'bundle' + canonical(body), ed).hex()}


def check_bundle(bundle):
    """The bundle if it is well formed and signed by its own identity key; ValueError otherwise."""
    require(type(bundle) is dict and set(bundle) == {'v', 'ed', 'x', 'at', 'name', 'color', 'sig'} and bundle['v'] == VERSION)
    ed, _ = hex_of(bundle['ed'], 32), hex_of(bundle['x'], 32)
    require(type(bundle['at']) is int and 0 <= bundle['at'] < 2 ** 53 and _plain(bundle['name'], MAX['profile_name']) and bundle['color'] in COLORS)
    body = {k: v for k, v in bundle.items() if k != 'sig'}
    require(ed25519.verify(ed, DOMAIN + b'bundle' + canonical(body), hex_of(bundle['sig'], 64)), 'the bundle is not signed by its key')
    return bundle


def safety_number(a, b):
    """60 digits in twelve groups of five, the same for both people: from the two identity keys and the
    two X25519 keys (a changed key of either changes it). Read aloud or compare as a QR."""
    keys = sorted(bytes.fromhex(x['ed']) + bytes.fromhex(x['x']) for x in (a, b))
    digest = hashlib.sha512(legacy.PM_SAFETY + keys[0] + keys[1]).digest()
    return ' '.join('%05d' % (int.from_bytes(digest[i * 5:i * 5 + 5], 'big') % 100000) for i in range(12))


def epoch_of(now_ms):
    return int(now_ms) // EPOCH_MS


def mailbox(dh2, sender_x, recipient_x, epoch):
    """The opaque 16-byte name (32 hex) of the mailbox where `sender_x` writes to `recipient_x` in an epoch."""
    return aead.hkdf(dh2, SALT, b'mb' + sender_x + recipient_x + struct.pack('>Q', epoch), 16).hex()


def invite_mailbox(secret):
    """The mailbox where the answer to an invitation link goes: only holders of the link's secret know it."""
    return hmac.new(secret, legacy.PM_INVITE, hashlib.sha256).digest()[:16].hex()


# ----------------------------------------------------------------------------- the sealed message
def _pad(inner):
    need = 4 + len(inner)
    size = next((s for s in BUCKETS if need <= s), None)
    require(size is not None, 'private message too large')
    return struct.pack('>I', len(inner)) + inner + bytes(size - need)


def _unpad(data):
    require(len(data) in BUCKETS and len(data) >= 4)
    (n,) = struct.unpack('>I', data[:4])
    require(4 + n <= len(data) and not any(data[4 + n:]), 'bad padding')
    return data[4:4 + n]


def _envelope(mb, e_pub, sealed):
    raw = canonical({'v': VERSION, 'mb': mb, 'e': e_pub.hex(), 'ct': b64(sealed)})
    require(len(raw) <= MAX_ENVELOPE, 'private message too large')
    return raw


def envelope_id(raw):
    return hashlib.sha256(raw).hexdigest()


def parse_envelope(raw):
    """(mb, e_pub, sealed) of canonical envelope bytes; ValueError for anything else."""
    require(type(raw) is bytes and len(raw) <= MAX_ENVELOPE)
    env = json.loads(raw)
    require(type(env) is dict and set(env) == {'v', 'mb', 'e', 'ct'} and env['v'] == VERSION and canonical(env) == raw)
    hex_of(env['mb'], 16)
    return env['mb'], hex_of(env['e'], 32), unb64(env['ct'])


def _payload_bytes(payload):
    require(type(payload) is dict and type(payload.get('k')) is str)
    return canonical(payload)


def _signed(payload, ed_seed, tag, context):
    body = _payload_bytes(payload)
    sig = ed25519.sign(ed_seed, DOMAIN + tag + context + body)
    return canonical({'p': payload, 's': sig.hex()})


def seal(ed_seed, x_secret, to_bundle, payload, now_ms, ephemeral=None):
    """The canonical envelope bytes of `payload` (a dict with a 'k' kind) sealed to `to_bundle`."""
    xa, xb = x25519.public_key(x_secret), bytes.fromhex(to_bundle['x'])
    ea = ed25519.public_key(ed_seed)
    e_secret = ephemeral or x25519.generate()
    e_pub = x25519.public_key(e_secret)
    dh2 = x25519.shared(x_secret, xb)
    mb = mailbox(dh2, xa, xb, epoch_of(now_ms))
    okm = aead.hkdf(x25519.shared(e_secret, xb) + dh2, SALT, e_pub + xa + xb, 44)
    inner = _signed(payload, ed_seed, b'msg', ea + xa + bytes.fromhex(to_bundle['ed']) + xb)
    sealed = aead.seal(okm[:32], okm[32:], _pad(inner), SALT + bytes.fromhex(mb) + e_pub)
    return _envelope(mb, e_pub, sealed)


def open_(x_secret, from_bundle, my_ed, raw):
    """The payload of an envelope that `from_bundle`'s owner sealed to this key, or SealError.
    Checks: the encryption, the padding, the signature of the friend's identity key over the payload and
    both X25519 keys, and the shape of the payload."""
    try:
        mb, e_pub, sealed = parse_envelope(raw)
        xb, xa = x25519.public_key(x_secret), bytes.fromhex(from_bundle['x'])
        dh2 = x25519.shared(x_secret, xa)
        okm = aead.hkdf(x25519.shared(x_secret, e_pub) + dh2, SALT, e_pub + xa + xb, 44)
        inner = json.loads(_unpad(aead.open_(okm[:32], okm[32:], sealed, SALT + bytes.fromhex(mb) + e_pub)))
        require(type(inner) is dict and set(inner) == {'p', 's'} and type(inner['p']) is dict)
        ed_from = bytes.fromhex(from_bundle['ed'])
        require(ed25519.verify(ed_from, DOMAIN + b'msg' + ed_from + xa + my_ed + xb + _payload_bytes(inner['p']), hex_of(inner['s'], 64)),
                'forged')
        return inner['p']
    except (ValueError, TypeError, KeyError, UnicodeDecodeError, struct.error, RecursionError) as e:
        raise SealError(str(e) or 'does not open')


def seal_hello(ed_seed, my_bundle, inviter_bundle, secret, now_ms, ephemeral=None):
    """The envelope that answers an invitation link: our signed bundle, sealed to the inviter in the
    mailbox named by the link's secret (the inviter does not know our static key yet, so only the
    ephemeral key is used)."""
    xi = bytes.fromhex(inviter_bundle['x'])
    e_secret = ephemeral or x25519.generate()
    e_pub = x25519.public_key(e_secret)
    okm = aead.hkdf(x25519.shared(e_secret, xi), SALT + b'-hello', e_pub + xi, 44)
    mb = invite_mailbox(secret)
    inner = _signed({'k': 'hello', 'b': my_bundle, 'at': now_ms}, ed_seed, b'hello', bytes.fromhex(inviter_bundle['ed']) + xi)
    return _envelope(mb, e_pub, aead.seal(okm[:32], okm[32:], _pad(inner), SALT + b'-hello' + bytes.fromhex(mb) + e_pub))


def open_hello(x_secret, my_ed, raw):
    """The (verified) bundle of whoever answered our invitation, or SealError."""
    try:
        mb, e_pub, sealed = parse_envelope(raw)
        xi = x25519.public_key(x_secret)
        okm = aead.hkdf(x25519.shared(x_secret, e_pub), SALT + b'-hello', e_pub + xi, 44)
        inner = json.loads(_unpad(aead.open_(okm[:32], okm[32:], sealed, SALT + b'-hello' + bytes.fromhex(mb) + e_pub)))
        require(type(inner) is dict and set(inner) == {'p', 's'} and set(inner['p']) == {'k', 'b', 'at'} and inner['p']['k'] == 'hello')
        bundle = check_bundle(inner['p']['b'])
        ed = bytes.fromhex(bundle['ed'])
        require(ed25519.verify(ed, DOMAIN + b'hello' + my_ed + xi + _payload_bytes(inner['p']), hex_of(inner['s'], 64)), 'forged')
        return bundle
    except (ValueError, TypeError, KeyError, UnicodeDecodeError, struct.error, RecursionError) as e:
        raise SealError(str(e) or 'does not open')


def seal_secret():
    return secrets.token_bytes(32)


# ----------------------------------------------------------------------------- invitation links
LINK_PREFIX = 'desmou://invite/'  # written; links already sent under the earlier name are read too (D380)


def make_link(bundle, secret):
    return LINK_PREFIX + b64(canonical({'b': bundle, 's': secret.hex()}))


def parse_link(link):
    """(bundle, secret) of an invitation link whose bundle is signed by its own key; ValueError otherwise."""
    require(type(link) is str and len(link) <= 4096)
    prefix = next((p for p in (LINK_PREFIX, legacy.PREV_INVITE_PREFIX) if link.startswith(p)), None)
    require(prefix is not None)
    body = json.loads(unb64(link[len(prefix):]))
    require(type(body) is dict and set(body) == {'b', 's'})
    return check_bundle(body['b']), hex_of(body['s'], 32)


def plain_text(text):
    """A private message's text: the chat's rule (not blank, at most 4 000 characters, newlines allowed)."""
    return _plain(text, MAX_TEXT, lines=True)

