"""ChaCha20-Poly1305 (RFC 8439) and HKDF-SHA256 (RFC 5869) for the private conversations (D375, P1).

Plain Python again (the standard library has neither the cipher nor the authenticator; HKDF is a
dozen lines over `hmac`). Written from the RFCs and checked against their vectors and against the
`cryptography` library in tests/test_chat_crypto.py. Not constant-time (see x25519.py); the tag is
compared with `hmac.compare_digest`.

`seal(key, nonce, plaintext, aad)` returns ciphertext || 16-byte tag; `open_(key, nonce, sealed, aad)`
returns the plaintext or raises `AuthError` (never a partial plaintext). A key must not be used with
one nonce twice: the private chat derives a fresh key and nonce for every message (HKDF of a fresh
ephemeral agreement), see docs/DESMOU_CHAT_PRIVATE_DESIGN.md, section 3.
"""
import hashlib
import hmac
import struct

M32 = 0xFFFFFFFF
SIGMA = (0x61707865, 0x3320646E, 0x79622D32, 0x6B206574)  # "expand 32-byte k"
TAG = 16


class AuthError(ValueError):
    """The tag does not match: the key, the nonce, the additional data or the ciphertext is not the one sealed."""


def _block(key_words, counter, nonce_words):
    state = [*SIGMA, *key_words, counter & M32, *nonce_words]
    x = list(state)
    for _ in range(10):
        for a, b, c, d in ((0, 4, 8, 12), (1, 5, 9, 13), (2, 6, 10, 14), (3, 7, 11, 15),
                           (0, 5, 10, 15), (1, 6, 11, 12), (2, 7, 8, 13), (3, 4, 9, 14)):
            xa, xb, xc, xd = x[a], x[b], x[c], x[d]
            xa = (xa + xb) & M32
            xd ^= xa
            xd = ((xd << 16) | (xd >> 16)) & M32
            xc = (xc + xd) & M32
            xb ^= xc
            xb = ((xb << 12) | (xb >> 20)) & M32
            xa = (xa + xb) & M32
            xd ^= xa
            xd = ((xd << 8) | (xd >> 24)) & M32
            xc = (xc + xd) & M32
            xb ^= xc
            xb = ((xb << 7) | (xb >> 25)) & M32
            x[a], x[b], x[c], x[d] = xa, xb, xc, xd
    return struct.pack('<16I', *((x[i] + state[i]) & M32 for i in range(16)))


def _words(key, nonce):
    if type(key) is not bytes or len(key) != 32 or type(nonce) is not bytes or len(nonce) != 12:
        raise ValueError('ChaCha20-Poly1305 takes a 32-byte key and a 12-byte nonce')
    return struct.unpack('<8I', key), struct.unpack('<3I', nonce)


def chacha20(key, counter, nonce, data):
    """ChaCha20 (RFC 8439 section 2.4) of `data`, starting at block `counter`."""
    key_words, nonce_words = _words(key, nonce)
    out = bytearray(len(data))
    for i in range(0, len(data), 64):
        stream = _block(key_words, counter + i // 64, nonce_words)
        chunk = data[i:i + 64]
        out[i:i + len(chunk)] = (int.from_bytes(chunk, 'little') ^ int.from_bytes(stream[:len(chunk)], 'little')).to_bytes(len(chunk), 'little')
    return bytes(out)


def poly1305(one_time_key, message):
    """The 16-byte Poly1305 tag (RFC 8439 section 2.5) of `message` under a 32-byte one-time key."""
    r = int.from_bytes(one_time_key[:16], 'little') & 0x0FFFFFFC0FFFFFFC0FFFFFFC0FFFFFFF
    s = int.from_bytes(one_time_key[16:32], 'little')
    p = (1 << 130) - 5
    acc = 0
    for i in range(0, len(message), 16):
        block = message[i:i + 16]
        acc = (acc + int.from_bytes(block + b'\x01', 'little')) * r % p
    return ((acc + s) & ((1 << 128) - 1)).to_bytes(16, 'little')


def _mac_data(aad, ciphertext):
    pad = lambda data: bytes(-len(data) % 16)
    return aad + pad(aad) + ciphertext + pad(ciphertext) + struct.pack('<QQ', len(aad), len(ciphertext))


def seal(key, nonce, plaintext, aad=b''):
    """ciphertext || tag (RFC 8439 section 2.8)."""
    one_time = chacha20(key, 0, nonce, bytes(32))
    ciphertext = chacha20(key, 1, nonce, plaintext)
    return ciphertext + poly1305(one_time, _mac_data(aad, ciphertext))


def open_(key, nonce, sealed, aad=b''):
    """The plaintext of `seal`'s output, or AuthError."""
    if type(sealed) is not bytes or len(sealed) < TAG:
        raise AuthError('too short')
    ciphertext, tag = sealed[:-TAG], sealed[-TAG:]
    one_time = chacha20(key, 0, nonce, bytes(32))
    if not hmac.compare_digest(tag, poly1305(one_time, _mac_data(aad, ciphertext))):
        raise AuthError('authentication failed')
    return chacha20(key, 1, nonce, ciphertext)


def hkdf(ikm, salt, info, length):
    """HKDF-SHA256 (RFC 5869) extract-and-expand; `length` at most 255 * 32 bytes."""
    if not 0 < length <= 255 * 32:
        raise ValueError('bad HKDF length')
    prk = hmac.new(salt or bytes(32), ikm, hashlib.sha256).digest()
    out, block = b'', b''
    for counter in range(1, -(-length // 32) + 1):
        block = hmac.new(prk, block + info + bytes([counter]), hashlib.sha256).digest()
        out += block
    return out[:length]
