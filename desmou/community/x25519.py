"""X25519 key agreement (RFC 7748) in plain Python, for the private conversations (D375, P1).

The standard library has no X25519 and DesMou adds no dependency for it: the private chat does a
few agreements per message (two on sealing, two on opening). Written from RFC 7748 section 5, the
Montgomery ladder over GF(2^255 - 19). Checked against the RFC's vectors and against the
`cryptography` library in tests/test_chat_crypto.py. Not constant-time: Python's integers are not, so
a process that can time this one on the same computer could learn about a secret scalar (stated in
docs/DESMOU_CHAT_PRIVATE_DESIGN.md, section 3).

`shared` refuses an all-zero result (a peer key of small order): it is never a secret.
"""
import secrets

P = 2 ** 255 - 19
A24 = 121665
BASE = (9).to_bytes(32, 'little')


def _clamp(scalar):
    k = bytearray(scalar)
    k[0] &= 248
    k[31] &= 127
    k[31] |= 64
    return int.from_bytes(k, 'little')


def x25519(scalar, point):
    """The RFC 7748 function X25519(k, u): 32 bytes in, 32 bytes out (bytes only)."""
    if type(scalar) is not bytes or type(point) is not bytes or len(scalar) != 32 or len(point) != 32:
        raise ValueError('X25519 takes a 32-byte scalar and a 32-byte point')
    k = _clamp(scalar)
    x1 = (int.from_bytes(point, 'little') & ((1 << 255) - 1)) % P  # the top bit is masked, a value >= P is reduced
    x2, z2, x3, z3 = 1, 0, x1, 1
    swap = 0
    for t in range(254, -1, -1):
        bit = (k >> t) & 1
        swap ^= bit
        if swap:
            x2, x3, z2, z3 = x3, x2, z3, z2
        swap = bit
        a = (x2 + z2) % P
        aa = a * a % P
        b = (x2 - z2) % P
        bb = b * b % P
        e = (aa - bb) % P
        c = (x3 + z3) % P
        d = (x3 - z3) % P
        da = d * a % P
        cb = c * b % P
        s = da + cb
        x3 = s * s % P
        s = da - cb
        z3 = x1 * (s * s % P) % P
        x2 = aa * bb % P
        z2 = e * (aa + A24 * e) % P
    if swap:
        x2, z2 = x3, z3
    return (x2 * pow(z2, P - 2, P) % P).to_bytes(32, 'little')


def generate():
    """A new secret key: 32 random bytes (clamped by every use)."""
    return secrets.token_bytes(32)


def public_key(secret):
    """The 32-byte public key of a 32-byte secret key."""
    return x25519(secret, BASE)


def shared(secret, peer_public):
    """The 32-byte shared secret of `secret` and `peer_public`; ValueError for a key of small order
    (the result would be all zero and known to everybody)."""
    out = x25519(secret, peer_public)
    if out == bytes(32):
        raise ValueError('the peer key has a small order')
    return out
