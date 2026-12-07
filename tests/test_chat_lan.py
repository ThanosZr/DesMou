"""D200/D202: the chat between DesMou copies on the same local network, and its signatures.

Two real nodes (UDP beacons, the read-only HTTP server, pull rounds) run here on 127.0.0.1 with
their own discovery ports; the threat model's checks are tested one by one."""
import hashlib
import json
import os
from pathlib import Path
import socket
import tempfile
import time
import unittest
from unittest import mock

from desmou import legacy
from desmou.api.chat import ChatAPI
from desmou.community import chat as model
from desmou.community import ed25519
from desmou.community import lan

# RFC 8032 section 7.1, TEST 1 and TEST 2 (secret key, public key, message, signature); checked
# against the `cryptography` library where it is installed (test_matches_cryptography).
VECTORS = (
    ('9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60', 'd75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a', '',
     'e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b'),
    ('4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb', '3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c', '72',
     '92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00'),
)


def free_udp_port():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def wait(condition, timeout=20):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.05)
    return False


class Signatures(unittest.TestCase):
    def test_rfc8032_vectors(self):
        for secret, public, message, signature in VECTORS:
            seed = bytes.fromhex(secret)
            self.assertEqual(ed25519.public_key(seed).hex(), public)
            self.assertEqual(ed25519.sign(seed, bytes.fromhex(message)).hex(), signature)
            self.assertTrue(ed25519.verify(bytes.fromhex(public), bytes.fromhex(message), bytes.fromhex(signature)))

    def test_rejects_what_it_must(self):
        seed = bytes(range(32))
        public, message = ed25519.public_key(seed), b'DesMou'
        sig = ed25519.sign(seed, message)
        self.assertTrue(ed25519.verify(public, message, sig))
        self.assertFalse(ed25519.verify(public, message + b'!', sig))
        for i in (0, 31, 32, 63):
            bad = bytearray(sig)
            bad[i] ^= 1
            self.assertFalse(ed25519.verify(public, message, bytes(bad)))
        # S >= L (a malleated signature) and points that are not on the curve.
        big_s = sig[:32] + (int.from_bytes(sig[32:], 'little') + ed25519.L).to_bytes(32, 'little')
        self.assertFalse(ed25519.verify(public, message, big_s))
        self.assertFalse(ed25519.verify(b'\xff' * 32, message, sig))
        self.assertFalse(ed25519.verify(public, message, sig[:63]))
        self.assertFalse(ed25519.verify(public, 'text', sig))
        with self.assertRaises(ValueError):
            ed25519.public_key(b'short')

    def test_matches_cryptography(self):
        try:
            from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
            from cryptography.hazmat.primitives import serialization
        except ImportError:
            self.skipTest('the cryptography library is not installed (it is not a DesMou dependency)')
        for i in range(40):
            seed, message = os.urandom(32), os.urandom(i * 7)
            key = Ed25519PrivateKey.from_private_bytes(seed)
            public = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
            self.assertEqual(ed25519.public_key(seed), public)
            self.assertEqual(ed25519.sign(seed, message), key.sign(message))


class SignedEvents(unittest.TestCase):
    def setUp(self):
        self.seed = os.urandom(32)
        self.author = ed25519.public_key(self.seed).hex()

    def test_signed_event_round_trip(self):
        eid, raw = model.make_signed_event('msg.post', self.seed, self.author, 1, 5, {'ch': 'ch:general', 'text': 'Γεια', 'reply': None})
        self.assertEqual(eid, hashlib.sha256(raw).hexdigest())
        self.assertTrue(raw.endswith(b',"v":2}'))
        self.assertEqual(model.parse(eid, raw, verify=True)['body']['text'], 'Γεια')

    def test_forgeries_are_refused(self):
        other = os.urandom(32)
        # Signed by another key in this author's name.
        event = {'v': 2, 'kind': 'msg.delete', 'author': self.author, 'lamport': 3, 'at': 9, 'body': {'msg': 'a' * 64}}
        event['sig'] = ed25519.sign(other, model.unsigned(event)).hex()
        raw = model.canonical(event)
        eid = hashlib.sha256(raw).hexdigest()
        self.assertIsNotNone(model.parse(eid, raw))  # well-formed (a stored row)
        self.assertIsNone(model.parse(eid, raw, verify=True))  # but not from a peer
        # Text changed after signing (id recomputed by the forger).
        eid, raw = model.make_signed_event('msg.post', self.seed, self.author, 1, 5, {'ch': 'ch:general', 'text': 'α', 'reply': None})
        tampered = raw.replace('"α"'.encode(), '"β"'.encode())
        self.assertIsNone(model.parse(hashlib.sha256(tampered).hexdigest(), tampered, verify=True))
        self.assertIsNone(model.parse(eid, tampered, verify=True))
        # A v1 (unsigned) event never comes from a peer.
        eid, raw = model.make_event('msg.post', 'f' * 32, 1, 5, {'ch': 'ch:general', 'text': 'x', 'reply': None})
        self.assertIsNone(model.parse(eid, raw, verify=True))
        # Oversized bytes are not even hashed.
        self.assertIsNone(model.parse('0' * 64, b'{' * (model.MAX['event_bytes'] + 1), verify=True))


class Migration(unittest.TestCase):
    def test_v1_pseudonym_keeps_its_name(self):
        with tempfile.TemporaryDirectory() as root:
            root = Path(root)
            old = 'ab' * 16
            (root / 'private').mkdir(parents=True)
            (root / 'private' / 'chat.json').write_text(json.dumps({'v': 1, 'author': old, 'follow': [], 'unfollow': [], 'read': {}, 'collapsed': []}))
            api = ChatAPI(root)
            api._append('profile.set', {'name': 'Παλιό Όνομα', 'color': model.COLORS[2]}, old)  # as the v1 slice wrote it
            api.close()
            api = ChatAPI(root)
            me = api.state()['me']
            self.assertRegex(me['author'], '^[0-9a-f]{64}$')
            self.assertEqual((me['name'], me['color'], me['logged']), ('Παλιό Όνομα', model.COLORS[2], False))
            api.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'πρώτο υπογεγραμμένο', 'reply': None}})
            prefs = json.loads((root / 'private' / 'chat.json').read_text())
            self.assertEqual((prefs['v'], prefs['legacy'], prefs['author']), (2, old, me['author']))
            self.assertEqual(api.state()['profiles'][me['author']]['name'], 'Παλιό Όνομα')
            ids, _, _ = api.shared()
            self.assertEqual(len(ids), 2)  # the signed profile and message; the v1 profile stays here


class TwoCopies(unittest.TestCase):
    """Two DesMou copies on one computer, each with its own discovery port, beacons to the other."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        pa, pb = free_udp_port(), free_udp_port()
        self.a, self.b = ChatAPI(Path(self.temp.name) / 'a'), ChatAPI(Path(self.temp.name) / 'b')
        common = {'interval': 0.1, 'round_every': 0.1, 'bind_host': '127.0.0.1'}
        self.a.lan_options = dict(common, port=pa, targets=[('127.0.0.1', pb)])
        self.b.lan_options = dict(common, port=pb, targets=[('127.0.0.1', pa)])

    def tearDown(self):
        self.a.shutdown()
        self.b.shutdown()
        self.temp.cleanup()

    def general(self, api):
        return [(m['author'], m['text']) for m in api.messages({'ch': 'ch:general', 'before': None, 'limit': 200})['messages']]

    def post(self, api, text):
        return api.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': text, 'reply': None}})['id']

    def test_messages_names_and_deletions_reach_the_other_copy(self):
        a_id = self.post(self.a, 'Γεια από το Α')
        self.a.op({'kind': 'profile.set', 'body': {'name': 'Άλφα', 'color': model.COLORS[1]}})
        self.post(self.b, 'Καλημέρα από το Β')
        self.assertEqual(self.a.state()['transport'], {'mode': 'lan', 'on': False})
        self.a.set_prefs({'lan': True})
        self.b.set_prefs({'lan': True})
        a_author, b_author = self.a.state()['me']['author'], self.b.state()['me']['author']
        self.assertTrue(wait(lambda: len(self.general(self.a)) == 2 and len(self.general(self.b)) == 2), (self.general(self.a), self.general(self.b)))
        self.assertEqual(self.general(self.a), self.general(self.b))  # the same order on both copies
        self.assertEqual(self.b.state()['profiles'][a_author]['name'], 'Άλφα')
        # The name change and a deletion travel as signed events too.
        self.a.op({'kind': 'profile.set', 'body': {'name': 'Άλφα Νέο', 'color': model.COLORS[3]}})
        self.a.op({'kind': 'msg.delete', 'body': {'msg': a_id}})
        self.assertTrue(wait(lambda: self.b.state()['profiles'][a_author]['name'] == 'Άλφα Νέο'
                             and [t for _, t in self.general(self.b)] == ['Καλημέρα από το Β']))
        for key in ('categories', 'channels', 'courses'):
            self.assertEqual(self.a.state()[key], self.b.state()[key])
        status = self.b.state()['transport']
        self.assertTrue(status['on'] and status['peers'] >= 1 and status['received'] >= 3 and status['synced_at'], status)
        self.assertEqual(self.a.digest(), self.b.digest())
        # Off again: nothing listens any more.
        port = self.a.lan.server.server_port
        self.a.set_prefs({'lan': False})
        self.assertIsNone(self.a.lan)
        with self.assertRaises(OSError):
            socket.create_connection(('127.0.0.1', port), timeout=1)
        self.assertEqual(self.a.state()['transport'], {'mode': 'lan', 'on': False})
        self.assertNotEqual(a_author, b_author)

    def test_blocked_pseudonym_is_hidden_and_not_exchanged(self):
        self.post(self.a, 'spam')
        a_author = self.a.state()['me']['author']
        self.b.set_prefs({'blocked': [a_author]})
        with self.assertRaises(ValueError):
            self.b.set_prefs({'blocked': [self.b.state()['me']['author']]})  # not oneself
        self.post(self.b, 'from B')
        self.a.set_prefs({'lan': True})
        self.b.set_prefs({'lan': True})
        self.assertTrue(wait(lambda: len(self.general(self.a)) == 2))
        time.sleep(1)  # rounds keep going: B must still not take A's events
        self.assertEqual(self.general(self.b), [(self.b.state()['me']['author'], 'from B')])
        self.assertNotIn(a_author, {a for a in self.b.shared()[0].values()})
        self.b.set_prefs({'blocked': []})
        self.assertTrue(wait(lambda: len(self.general(self.b)) == 2))

    def test_resume_after_restart(self):
        self.a.set_prefs({'lan': True})
        options = self.a.lan_options
        self.a.shutdown()
        again = ChatAPI(self.a.paths.root)
        again.lan_options = options
        try:
            again.lan_resume()
            self.assertTrue(again.state()['transport']['on'])
        finally:
            again.shutdown()
        never = ChatAPI(Path(self.temp.name) / 'never')  # no preferences file: nothing starts
        never.lan_resume()
        self.assertIsNone(never.lan)
        self.assertFalse((Path(self.temp.name) / 'never' / 'private' / 'chat.json').exists())


class ServerChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.api = ChatAPI(self.temp.name)
        self.api.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'hello', 'reply': None}})
        self.api.lan_options = {'port': free_udp_port(), 'targets': [], 'bind_host': '127.0.0.1'}
        self.api.set_prefs({'lan': True})
        self.port = self.api.lan.server.server_port

    def tearDown(self):
        self.api.shutdown()
        self.temp.cleanup()

    def request(self, method, path, headers=None):
        import http.client
        c = http.client.HTTPConnection('127.0.0.1', self.port, timeout=5)
        c.request(method, path, headers=headers or {})
        r = c.getresponse()
        data = r.read()
        c.close()
        return r.status, (json.loads(data) if data else None)

    def test_routes_and_refusals(self):
        status, summary = self.request('GET', '/desmou-chat/v1/summary')
        self.assertEqual((status, summary['events']), (200, 2))  # the profile and the message
        bucket = next(iter(summary['buckets']))
        status, listing = self.request('GET', '/desmou-chat/v1/bucket/' + bucket)
        self.assertEqual(status, 200)
        ids = listing['ids']
        status, events = self.request('GET', '/desmou-chat/v1/events?ids=' + ','.join(ids))
        self.assertEqual(status, 200)
        for eid, text in events['events'].items():
            self.assertIsNotNone(model.parse(eid, text.encode('utf-8'), verify=True))
        self.assertEqual(self.request('GET', '/desmou-chat/v1/summary', {'Origin': 'http://example.org'})[0], 403)
        self.assertEqual(self.request('POST', '/desmou-chat/v1/summary')[0], 405)
        for path in ('/', '/api/chat/state', '/desmou-chat/v1/bucket/zz', '/desmou-chat/v1/summary?x=1', '/desmou-chat/v1/private'):
            self.assertEqual(self.request('GET', path)[0], 404, path)
        self.assertEqual(self.request('GET', '/desmou-chat/v1/events?ids=' + ','.join(['a' * 64] * 65))[0], 400)
        self.assertEqual(self.request('GET', '/desmou-chat/v1/events?ids=../etc')[0], 400)
        self.assertEqual(self.request('GET', '/desmou-chat/v1/events?ids=%s&ids=%s' % ('a' * 64, 'b' * 64))[0], 400)

    def test_the_earlier_name_still_answers(self):
        """D381: a copy of the version before the rename asks under the earlier path and gets what the new path gives."""
        for tail in ('summary', 'bucket/zz'):
            self.assertEqual(self.request('GET', legacy.PREV_LAN_PREFIX + tail), self.request('GET', lan.PREFIX + tail), tail)
        status, summary = self.request('GET', legacy.PREV_LAN_PREFIX + 'summary')
        self.assertEqual((status, summary['events']), (200, 2))
        bucket = next(iter(summary['buckets']))
        self.assertEqual(self.request('GET', legacy.PREV_LAN_PREFIX + 'bucket/' + bucket)[0], 200)
        self.assertEqual(self.request('GET', legacy.PREV_LAN_PREFIX + 'private')[0], 404)
        self.assertEqual(self.request('POST', legacy.PREV_LAN_PREFIX + 'summary')[0], 405)
        self.assertEqual(self.request('GET', legacy.PREV_LAN_PREFIX + 'summary', {'Origin': 'http://example.org'})[0], 403)

    def test_only_private_addresses(self):
        for ip in ('127.0.0.1', '10.0.0.7', '172.16.5.4', '192.168.1.20', '169.254.3.3', '::1', 'fe80::1%eth0', 'fd00::5', '::ffff:192.168.1.2'):
            self.assertTrue(lan.private_address(ip), ip)
        for ip in ('8.8.8.8', '100.64.0.1', '2001:4860::8888', '0.0.0.0', '239.255.77.77', 'example.org', ''):
            self.assertFalse(lan.private_address(ip), ip)
        handler = lan.Handler.__new__(lan.Handler)
        replies = []
        handler.client_address, handler.headers, handler.path = ('8.8.8.8', 4000), {}, '/desmou-chat/v1/summary'
        handler.server = self.api.lan.server
        handler.reply = lambda status, value=None: replies.append(status)
        handler.do_GET()
        self.assertEqual(replies, [403])

    def test_beacons(self):
        good = lan.beacon('0123456789abcdef', 4000, 3, 'f' * 16)
        self.assertEqual(lan.parse_beacon(good)['port'], 4000)
        value = json.loads(good)
        for change in ({'app': 'other'}, {'v': 2}, {'port': 0}, {'port': 4000.0}, {'events': -1}, {'digest': 'x'}, {'extra': 1}):
            self.assertIsNone(lan.parse_beacon(json.dumps(dict(value, **change)).encode()), change)
        self.assertIsNone(lan.parse_beacon(b'x' * 400))
        self.assertIsNone(lan.parse_beacon(b'\xff\xfe'))
        # D381: a beacon under the earlier name is understood (and its path remembered); the new copy itself speaks the new name only
        earlier = lan.parse_beacon(json.dumps(dict(value, app=legacy.PREV_LAN_APP, peer='fedcba9876543210')).encode())
        self.assertEqual(earlier['port'], 4000)
        self.assertEqual(value['app'], lan.APP)
        node = self.api.lan
        node.seen('127.0.0.1', earlier)
        node.seen('127.0.0.2', dict(value, peer='0011223344556677'))
        self.assertEqual({k[0]: p['prefix'] for k, p in node.peers.items()}, {'127.0.0.1': legacy.PREV_LAN_PREFIX, '127.0.0.2': lan.PREFIX})
        used = {}  # by the peer's address: the node's own rounds thread pulls from the table too while this runs

        def record(ip, port, path):
            used.setdefault(ip, set()).add(path.rsplit('/v1/', 1)[0] + '/v1/')
            return {'events': 0, 'buckets': {}}
        with mock.patch.object(node, 'get', side_effect=record):
            for host in ('127.0.0.1', '127.0.0.2', '127.0.0.9'):  # the last one is not in the table: the new path
                node.pull(host, 4000)
        self.assertEqual(used, {'127.0.0.1': {legacy.PREV_LAN_PREFIX}, '127.0.0.2': {lan.PREFIX}, '127.0.0.9': {lan.PREFIX}})
        node.peers.clear()
        node.seen('8.8.8.8', lan.parse_beacon(good))  # not a local-network address
        node.seen('127.0.0.1', dict(value, peer=node.peer_id))  # its own beacon
        self.assertEqual(node.peers, {})

    def test_a_bad_peer_merges_nothing(self):
        node = self.api.lan
        before = self.api.digest()
        while True:  # the two ids sit in buckets named by their first byte: a random seed made them the same bucket one time in 256 (CI 47707098101, Windows)
            seed = os.urandom(32)
            author = ed25519.public_key(seed).hex()
            eid, raw = model.make_signed_event('msg.post', seed, author, 9, 9, {'ch': 'ch:general', 'text': 'good', 'reply': None})
            forged = json.loads(raw)
            forged['body']['text'] = 'forged'
            forged_raw = model.canonical(forged)
            forged_id = hashlib.sha256(forged_raw).hexdigest()
            if eid[:2] != forged_id[:2]:
                break
        answers = {'summary': {'events': 2, 'buckets': {eid[:2]: '0' * 16, forged_id[:2]: '1' * 16}},
                   'buckets': {eid[:2]: [eid], forged_id[:2]: [forged_id]},
                   'events': {eid: raw.decode(), forged_id: forged_raw.decode()}}

        def get(ip, port, path):
            if path.endswith('summary'):
                return answers['summary']
            if '/bucket/' in path:
                b = path[-2:]
                return {'ids': answers['buckets'].get(b, [])}
            ids = path.split('ids=')[1].split(',')
            return {'events': {i: answers['events'][i] for i in ids if i in answers['events']}}
        with mock.patch.object(node, 'get', side_effect=get):
            self.assertEqual(node.pull('127.0.0.1', 1), 1)  # the good event only
        texts = [m['text'] for m in self.api.messages({'ch': 'ch:general', 'before': None, 'limit': 200})['messages']]
        self.assertIn('good', texts)
        self.assertNotIn('forged', texts)
        self.assertNotEqual(self.api.digest(), before)
        for bad in ({'events': 1}, {'events': 1, 'buckets': {'zz': '0' * 16}}, {'events': 1, 'buckets': []}, []):
            with mock.patch.object(node, 'get', return_value=bad), self.assertRaises(lan.PeerError):
                node.pull('127.0.0.1', 1)


if __name__ == '__main__':
    unittest.main()
