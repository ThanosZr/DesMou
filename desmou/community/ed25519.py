"""Ed25519 signatures (RFC 8032, "PureEdDSA" on edwards25519) in plain Python, for the chat (D202).

The standard library has no Ed25519 and DesMou adds no dependency for it: the chat signs a few
small events per minute and verifies what peers send, a few milliseconds each (OPT-049). Written
from the curve's definition: -x^2 + y^2 = 1 + d x^2 y^2 over GF(2^255 - 19), extended coordinates
(X, Y, Z, T) with x = X/Z, y = Y/Z, T = XY/Z, the unified addition of Hisil et al. Checked
against OpenSSL in tests/test_chat_lan.py (identical keys and signatures: Ed25519 is
deterministic). Not constant-time: Python's integers are not, so a process that can time this one
on the same computer could learn about the key. The key only signs public chat events.

Verification is strict: a 32-byte public key that decodes to a point of the curve, R likewise,
S < L, and [S]B == R + [k]A compared as encodings (cofactorless), k = SHA-512(R || A || M) mod L.
"""
import hashlib

P = 2 ** 255 - 19
L = 2 ** 252 + 27742317777372353535851937790883648493
D = -121665 * pow(121666, P - 2, P) % P
D2 = 2 * D % P
SQRT_M1 = pow(2, (P - 1) // 4, P)
_BY = 4 * pow(5, P - 2, P) % P


def _recover_x(y, sign):
    if y >= P:
        return None
    x2 = (y * y - 1) * pow(D * y * y + 1, P - 2, P) % P
    if x2 == 0:
        return None if sign else 0
    x = pow(x2, (P + 3) // 8, P)
    if (x * x - x2) % P:
        x = x * SQRT_M1 % P
    if (x * x - x2) % P:
        return None
    if x & 1 != sign:
        x = P - x
    return x


_BX = _recover_x(_BY, 0)
BASE = (_BX, _BY, 1, _BX * _BY % P)
IDENTITY = (0, 1, 1, 0)


def _add(p, q):
    x1, y1, z1, t1 = p
    x2, y2, z2, t2 = q
    a = (y1 - x1) * (y2 - x2) % P
    b = (y1 + x1) * (y2 + x2) % P
    c = t1 * D2 * t2 % P
    d = z1 * 2 * z2 % P
    e, f, g, h = b - a, d - c, d + c, b + a
    return (e * f % P, g * h % P, f * g % P, e * h % P)


def _double(p):
    x1, y1, z1, _ = p
    a = x1 * x1 % P
    b = y1 * y1 % P
    c = 2 * z1 * z1 % P
    h = a + b
    e = h - (x1 + y1) * (x1 + y1)
    g = a - b
    f = c + g
    return (e * f % P, g * h % P, f * g % P, e * h % P)


def _multiply(scalar, point):
    q = IDENTITY
    for bit in bin(scalar)[2:]:
        q = _double(q)
        if bit == '1':
            q = _add(q, point)
    return q


# 2^i * B for i < 256: [s]B is then one addition per set bit of s, no doubling (signing and
# half of every verification).
_BASE_TABLE = []
_p = BASE
for _ in range(256):
    _BASE_TABLE.append(_p)
    _p = _double(_p)
del _p


def _base_multiply(scalar):
    q, i = IDENTITY, 0
    while scalar:
        if scalar & 1:
            q = _add(q, _BASE_TABLE[i])
        scalar >>= 1
        i += 1
    return q


def _encode(point):
    x, y, z, _ = point
    zi = pow(z, P - 2, P)
    x, y = x * zi % P, y * zi % P
    return (y | ((x & 1) << 255)).to_bytes(32, 'little')


def _decode(data):
    if len(data) != 32:
        return None
    value = int.from_bytes(data, 'little')
    y, sign = value & ((1 << 255) - 1), value >> 255
    x = _recover_x(y, sign)
    if x is None:
        return None
    return (x, y, 1, x * y % P)


def _expand(seed):
    if type(seed) is not bytes or len(seed) != 32:
        raise ValueError('an Ed25519 seed is 32 bytes')
    h = hashlib.sha512(seed).digest()
    a = int.from_bytes(h[:32], 'little')
    a &= (1 << 254) - 8
    a |= 1 << 254
    return a, h[32:]


def public_key(seed):
    """The 32-byte public key of a 32-byte seed (the private key of RFC 8032)."""
    a, _ = _expand(seed)
    return _encode(_base_multiply(a))


def sign(seed, message, public=None):
    """The 64-byte signature of `message` (bytes) by `seed`."""
    a, prefix = _expand(seed)
    public = public or _encode(_base_multiply(a))
    r = int.from_bytes(hashlib.sha512(prefix + message).digest(), 'little') % L
    big_r = _encode(_base_multiply(r))
    k = int.from_bytes(hashlib.sha512(big_r + public + message).digest(), 'little') % L
    return big_r + ((r + k * a) % L).to_bytes(32, 'little')


def verify(public, message, signature):
    """True only for a valid signature of `message` by `public` (both bytes)."""
    if type(public) is not bytes or type(signature) is not bytes or type(message) is not bytes or len(signature) != 64:
        return False
    point_a = _decode(public)
    if point_a is None or _decode(signature[:32]) is None:
        return False
    s = int.from_bytes(signature[32:], 'little')
    if s >= L:
        return False
    k = int.from_bytes(hashlib.sha512(signature[:32] + public + message).digest(), 'little') % L
    # [S]B - [k]A must encode as R.
    neg_a = ((P - point_a[0]) % P, point_a[1], point_a[2], (P - point_a[3]) % P)
    return _encode(_add(_base_multiply(s), _multiply(k, neg_a))) == signature[:32]
