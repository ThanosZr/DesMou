"""P1 (D375): X25519 (RFC 7748), ChaCha20-Poly1305 (RFC 8439) and HKDF-SHA256 (RFC 5869) in plain Python.

The RFC vectors always run; the cross-check against the `cryptography` library runs where it is
installed (it is not a DesMou dependency), as tests/test_chat_lan.py does for Ed25519.
"""
import os
import unittest

from desmou.community import aead, x25519

H = bytes.fromhex


class X25519Vectors(unittest.TestCase):
    def test_rfc7748_section_5_2(self):
        self.assertEqual(x25519.x25519(H('a546e36bf0527c9d3b16154b82465edd62144c0ac1fc5a18506a2244ba449ac4'),
                                       H('e6db6867583030db3594c1a424b15f7c726624ec26b3353b10a903a6d0ab1c4c')).hex(),
                         'c3da55379de9c6908e94ea4df28d084f32eccf03491c71f754b4075577a28552')
        self.assertEqual(x25519.x25519(H('4b66e9d4d1b4673c5ad22691957d6af5c11b6421e0ea01d42ca4169e7918ba0d'),
                                       H('e5210f12786811d3f4b7959d0538ae2c31dbe7106fc03c3efc4cd549c715a493')).hex(),
                         '95cbde9476e8907d7aade45cb4b873f88b595a68799fa152e6f8f7647aac7957')

    def test_rfc7748_iterated(self):
        k = u = x25519.BASE
        for i in range(1000):
            k, u = x25519.x25519(k, u), k
            if i == 0:
                self.assertEqual(k.hex(), '422c8e7a6227d7bca1350b3e2bb7279f7897b87bb6854b783c60e80311ae3079')
        self.assertEqual(k.hex(), '684cf59ba83309552800ef566f2f4d3c1c3887c49360e3875f2eb94d99532c51')

    def test_rfc7748_section_6_1_agreement(self):
        a = H('77076d0a7318a57d3c16c17251b26645df4c2f87ebc0992ab177fba51db92c2a')
        b = H('5dab087e624a8a4b79e17f8b83800ee66f3bb1292618b6fd1c2f8b27ff88e0eb')
        self.assertEqual(x25519.public_key(a).hex(), '8520f0098930a754748b7ddcb43ef75a0dbf3a0d26381af4eba4a98eaa9b4e6a')
        self.assertEqual(x25519.public_key(b).hex(), 'de9edb7d7b7dc1b4d35b61c2ece435373f8343c85b78674dadfc7e146f882b4f')
        want = '4a5d9d5ba4ce2de1728e3bf480350f25e07e21c947d19e3376f09b3c1e161742'
        self.assertEqual(x25519.shared(a, x25519.public_key(b)).hex(), want)
        self.assertEqual(x25519.shared(b, x25519.public_key(a)).hex(), want)

    def test_small_order_and_bad_input(self):
        secret = x25519.generate()
        with self.assertRaises(ValueError):
            x25519.shared(secret, bytes(32))  # the point of order 1 gives zero
        one = (1).to_bytes(32, 'little')
        with self.assertRaises(ValueError):
            x25519.shared(secret, one)  # u = 1 has order 4
        for scalar, point in ((b'x' * 31, x25519.BASE), (secret, b'y' * 33), ('a' * 32, x25519.BASE), (secret, bytearray(32))):
            with self.assertRaises(ValueError):
                x25519.x25519(scalar, point)

    def test_the_top_bit_of_the_point_is_ignored(self):
        secret = x25519.generate()
        point = bytearray(x25519.public_key(x25519.generate()))
        plain = x25519.x25519(secret, bytes(point))
        point[31] |= 0x80
        self.assertEqual(x25519.x25519(secret, bytes(point)), plain)

    def test_generated_keys_agree(self):
        for _ in range(5):
            a, b = x25519.generate(), x25519.generate()
            self.assertEqual(x25519.shared(a, x25519.public_key(b)), x25519.shared(b, x25519.public_key(a)))


class AeadVectors(unittest.TestCase):
    KEY = bytes(range(0x80, 0xA0))
    NONCE = H('070000004041424344454647')
    AAD = H('50515253c0c1c2c3c4c5c6c7')
    TEXT = b"Ladies and Gentlemen of the class of '99: If I could offer you only one tip for the future, sunscreen would be it."

    def test_chacha20_block_rfc8439_2_3_2(self):
        key = bytes(range(32))
        nonce = H('000000090000004a00000000')
        block = aead._block(aead._words(key, nonce)[0], 1, aead._words(key, nonce)[1])
        self.assertEqual(block.hex()[:64], '10f1e7e4d13b5915500fdd1fa32071c4c7d1f4c733c068030422aa9ac3d46c4e')

    def test_poly1305_rfc8439_2_5_2(self):
        key = H('85d6be7857556d337f4452fe42d506a80103808afb0db2fd4abff6af4149f51b')
        self.assertEqual(aead.poly1305(key, b'Cryptographic Forum Research Group').hex(), 'a8061dc1305136c6c22b8baf0c0127a9')

    def test_aead_rfc8439_2_8_2(self):
        sealed = aead.seal(self.KEY, self.NONCE, self.TEXT, self.AAD)
        self.assertEqual(sealed[:16].hex(), 'd31a8d34648e60db7b86afbc53ef7ec2')
        self.assertEqual(sealed[-16:].hex(), '1ae10b594f09e26a7e902ecbd0600691')
        self.assertEqual(aead.open_(self.KEY, self.NONCE, sealed, self.AAD), self.TEXT)

    def test_tampering_is_refused(self):
        sealed = aead.seal(self.KEY, self.NONCE, self.TEXT, self.AAD)
        for i in (0, 50, len(sealed) - 1):  # a ciphertext byte, another, a tag byte
            bad = bytearray(sealed)
            bad[i] ^= 1
            with self.assertRaises(aead.AuthError):
                aead.open_(self.KEY, self.NONCE, bytes(bad), self.AAD)
        with self.assertRaises(aead.AuthError):
            aead.open_(self.KEY, self.NONCE, sealed, self.AAD + b'x')  # other additional data
        with self.assertRaises(aead.AuthError):
            aead.open_(bytes(32), self.NONCE, sealed, self.AAD)  # another key
        with self.assertRaises(aead.AuthError):
            aead.open_(self.KEY, bytes(12), sealed, self.AAD)  # another nonce
        with self.assertRaises(aead.AuthError):
            aead.open_(self.KEY, self.NONCE, sealed[:-1], self.AAD)  # truncated
        with self.assertRaises(aead.AuthError):
            aead.open_(self.KEY, self.NONCE, b'short', self.AAD)

    def test_edge_lengths_round_trip(self):
        for n in (0, 1, 15, 16, 17, 63, 64, 65, 127, 128, 129, 1000):
            data = os.urandom(n)
            sealed = aead.seal(self.KEY, self.NONCE, data, b'')
            self.assertEqual(len(sealed), n + aead.TAG)
            self.assertEqual(aead.open_(self.KEY, self.NONCE, sealed, b''), data)

    def test_bad_key_and_nonce_sizes(self):
        for key, nonce in ((b'k' * 31, self.NONCE), (self.KEY, b'n' * 11), ('k' * 32, self.NONCE), (self.KEY, bytearray(12))):
            with self.assertRaises(ValueError):
                aead.seal(key, nonce, b'x')


class HkdfVectors(unittest.TestCase):
    def test_rfc5869_case_1(self):
        okm = aead.hkdf(H('0b' * 22), H('000102030405060708090a0b0c'), H('f0f1f2f3f4f5f6f7f8f9'), 42)
        self.assertEqual(okm.hex(), '3cb25f25faacd57a90434f64d0362f2a2d2d0a90cf1a5a4c5db02d56ecc4c5bf34007208d5b887185865')

    def test_rfc5869_case_3_no_salt_no_info(self):
        okm = aead.hkdf(H('0b' * 22), b'', b'', 42)
        self.assertEqual(okm.hex(), '8da4e775a563c18f715f802a063c5a31b8a11f5c5ee1879ec3454e5f3c738d2d9d201395faa4b61a96c8')

    def test_lengths(self):
        self.assertEqual(len(aead.hkdf(b'k', b's', b'i', 44)), 44)
        self.assertEqual(aead.hkdf(b'k', b's', b'i', 100)[:44], aead.hkdf(b'k', b's', b'i', 44))
        for bad in (0, -1, 255 * 32 + 1):
            with self.assertRaises(ValueError):
                aead.hkdf(b'k', b's', b'i', bad)


class AgainstTheLibrary(unittest.TestCase):
    """Random inputs through both implementations: identical bytes."""

    def setUp(self):
        try:
            import cryptography  # noqa: F401
        except ImportError:
            self.skipTest('the cryptography library is not installed (it is not a DesMou dependency)')

    def test_x25519(self):
        from cryptography.hazmat.primitives.asymmetric.x25519 import X25519PrivateKey, X25519PublicKey
        from cryptography.hazmat.primitives import serialization
        raw = serialization.Encoding.Raw
        for _ in range(8):
            a, b = x25519.generate(), x25519.generate()
            ours = x25519.public_key(a)
            lib_a = X25519PrivateKey.from_private_bytes(a)
            self.assertEqual(ours, lib_a.public_key().public_bytes(raw, serialization.PublicFormat.Raw))
            theirs = lib_a.exchange(X25519PublicKey.from_public_bytes(x25519.public_key(b)))
            self.assertEqual(x25519.shared(a, x25519.public_key(b)), theirs)

    def test_chacha20poly1305(self):
        from cryptography.hazmat.primitives.ciphers.aead import ChaCha20Poly1305
        for n in (0, 1, 16, 63, 64, 65, 200, 4096):
            key, nonce, aad, data = os.urandom(32), os.urandom(12), os.urandom(n % 40), os.urandom(n)
            sealed = aead.seal(key, nonce, data, aad)
            self.assertEqual(sealed, ChaCha20Poly1305(key).encrypt(nonce, data, aad))
            self.assertEqual(aead.open_(key, nonce, ChaCha20Poly1305(key).encrypt(nonce, data, aad), aad), data)

    def test_hkdf(self):
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.kdf.hkdf import HKDF
        for length in (1, 32, 44, 100):
            ikm, salt, info = os.urandom(64), os.urandom(16), os.urandom(20)
            self.assertEqual(aead.hkdf(ikm, salt, info, length), HKDF(algorithm=hashes.SHA256(), length=length, salt=salt, info=info).derive(ikm))


if __name__ == '__main__':
    unittest.main()
