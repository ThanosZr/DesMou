"""D375, P2: the private conversations (model, store, transport, Elena, routes).

Two or three real copies (each with its own ChatAPI identity, folder and keys) exchange sealed envelopes
through one local transport, as a relay would carry them. The authors have names that are not in
`chat.NAMES`. The local transport is not the relay: these tests are not the proof of design section 5
(D270 (3)), which runs the Worker's own code and waits for its change.
"""
import http.client
import json
import os
import sqlite3
import tempfile
import threading
import unittest
from pathlib import Path

from desmou import legacy
from desmou.api.chat import ChatAPI
from desmou.api.pm import PmAPI
from desmou.api.server import Server
from desmou.community import chat as chatmodel
from desmou.community import pm, x25519
from desmou.community.pm_local import LocalHub

NOW = 1_800_000_000_000
SEEDS = (b'\x11' * 32, b'\x22' * 32, b'\x33' * 32)


class Model(unittest.TestCase):
    def setUp(self):
        self.xa, self.xb, self.xc = (x25519.generate() for _ in range(3))
        self.a = pm.make_bundle(SEEDS[0], self.xa, NOW, 'Ruth Test', '#2888c7')
        self.b = pm.make_bundle(SEEDS[1], self.xb, NOW, 'Noor Test', '#1f9d74')
        self.c = pm.make_bundle(SEEDS[2], self.xc, NOW, 'Mika Test', '#c2410c')
        self.ed = {k: bytes.fromhex(v['ed']) for k, v in (('a', self.a), ('b', self.b), ('c', self.c))}

    def test_a_bundle_is_signed_by_its_own_key(self):
        self.assertEqual(pm.check_bundle(self.a), self.a)
        for key, value in (('name', 'Somebody Else'), ('x', self.b['x']), ('at', NOW + 1), ('color', '#9333ea'), ('ed', self.b['ed'])):
            with self.assertRaises(ValueError, msg=key):
                pm.check_bundle({**self.a, key: value})
        for bad in ({**self.a, 'extra': 1}, {k: v for k, v in self.a.items() if k != 'sig'}, {**self.a, 'sig': '0' * 128}, None, [], {**self.a, 'x': 'zz'}):
            with self.assertRaises(ValueError):
                pm.check_bundle(bad)

    def test_a_message_opens_for_its_recipient_only(self):
        raw = pm.seal(SEEDS[0], self.xa, self.b, {'k': 'dm', 't': 'γεια σου', 'r': None, 'at': NOW, 'n': 1}, NOW)
        self.assertEqual(pm.open_(self.xb, self.a, self.ed['b'], raw)['t'], 'γεια σου')
        with self.assertRaises(pm.SealError):  # another recipient
            pm.open_(self.xc, self.a, self.ed['b'], raw)
        with self.assertRaises(pm.SealError):  # claimed to be from somebody else
            pm.open_(self.xb, self.c, self.ed['b'], raw)
        with self.assertRaises(pm.SealError):  # opened as if addressed to another identity
            pm.open_(self.xb, self.a, self.ed['c'], raw)

    def test_a_stranger_cannot_forge_a_friend(self):
        # C knows B's public bundle and even A's, and signs as C: B opens it only as C's.
        forged = pm.seal(SEEDS[2], self.xc, self.b, {'k': 'dm', 't': 'I am Ruth', 'r': None, 'at': NOW, 'n': 1}, NOW)
        with self.assertRaises(pm.SealError):
            pm.open_(self.xb, self.a, self.ed['b'], forged)
        self.assertEqual(pm.open_(self.xb, self.c, self.ed['b'], forged)['t'], 'I am Ruth')

    def test_any_change_to_an_envelope_is_refused(self):
        raw = pm.seal(SEEDS[0], self.xa, self.b, {'k': 'dm', 't': 'x', 'r': None, 'at': NOW, 'n': 1}, NOW)
        env = json.loads(raw)
        for key, value in (('ct', env['ct'][:-2] + ('AA' if env['ct'][-2:] != 'AA' else 'BB')), ('mb', '0' * 32), ('e', x25519.public_key(x25519.generate()).hex()), ('v', 2)):
            with self.assertRaises(pm.SealError, msg=key):
                pm.open_(self.xb, self.a, self.ed['b'], chatmodel.canonical({**env, key: value}))
        for bad in (b'', b'{}', raw + b' ', raw[:-1], b'[]', b'\xff'):
            with self.assertRaises(pm.SealError):
                pm.open_(self.xb, self.a, self.ed['b'], bad)

    def test_the_envelope_holds_no_plaintext_and_hides_the_length_in_a_bucket(self):
        short = pm.seal(SEEDS[0], self.xa, self.b, {'k': 'dm', 't': 'ok', 'r': None, 'at': NOW, 'n': 1}, NOW)
        mid = pm.seal(SEEDS[0], self.xa, self.b, {'k': 'dm', 't': 'a' * 100, 'r': None, 'at': NOW, 'n': 2}, NOW)
        longer = pm.seal(SEEDS[0], self.xa, self.b, {'k': 'dm', 't': 'a' * 300, 'r': None, 'at': NOW, 'n': 2}, NOW)
        self.assertEqual(len(mid), len(longer))  # one bucket: the relay sees the class, not the length
        self.assertLess(len(short), len(mid))
        big = pm.seal(SEEDS[0], self.xa, self.b, {'k': 'dm', 't': 'b' * 3000, 'r': None, 'at': NOW, 'n': 3}, NOW)
        self.assertGreater(len(big), len(short))
        for raw in (short, mid, longer, big):
            # a name is looked for whole: four letters are in a few kilobytes of base64 by chance now and then (a 1 in 400 failure of the first CI run of D376)
            for secret in (b'Ruth Test', b'Noor Test', self.xa.hex().encode(), bytes.fromhex(self.a['ed']).hex().encode(), b'aaaaaaaaaa', b'bbbbbbbbbb'):
                self.assertNotIn(secret, raw)
            self.assertLess(len(raw), pm.MAX_ENVELOPE)
        with self.assertRaises(ValueError):
            pm.seal(SEEDS[0], self.xa, self.b, {'k': 'dm', 't': 'c' * 20000, 'r': None, 'at': NOW, 'n': 4}, NOW)

    def test_two_messages_share_nothing_but_the_mailbox(self):
        one = json.loads(pm.seal(SEEDS[0], self.xa, self.b, {'k': 'dm', 't': 'same', 'r': None, 'at': NOW, 'n': 1}, NOW))
        two = json.loads(pm.seal(SEEDS[0], self.xa, self.b, {'k': 'dm', 't': 'same', 'r': None, 'at': NOW, 'n': 1}, NOW))
        self.assertEqual(one['mb'], two['mb'])
        self.assertNotEqual((one['e'], one['ct']), (two['e'], two['ct']))

    def test_mailbox_names_are_per_direction_and_per_epoch_and_the_same_on_both_sides(self):
        dh_a, dh_b = x25519.shared(self.xa, bytes.fromhex(self.b['x'])), x25519.shared(self.xb, bytes.fromhex(self.a['x']))
        pa, pb = x25519.public_key(self.xa), x25519.public_key(self.xb)
        self.assertEqual(pm.mailbox(dh_a, pa, pb, 7), pm.mailbox(dh_b, pa, pb, 7))
        self.assertNotEqual(pm.mailbox(dh_a, pa, pb, 7), pm.mailbox(dh_a, pb, pa, 7))
        self.assertNotEqual(pm.mailbox(dh_a, pa, pb, 7), pm.mailbox(dh_a, pa, pb, 8))
        dh_c = x25519.shared(self.xc, bytes.fromhex(self.b['x']))
        self.assertNotEqual(pm.mailbox(dh_a, pa, pb, 7), pm.mailbox(dh_c, pa, pb, 7))
        self.assertEqual(len(pm.mailbox(dh_a, pa, pb, 7)), 32)

    def test_the_safety_number(self):
        n = pm.safety_number(self.a, self.b)
        self.assertEqual(n, pm.safety_number(self.b, self.a))
        self.assertRegex(n, r'^(\d{5} ){11}\d{5}$')
        self.assertNotEqual(n, pm.safety_number(self.a, self.c))
        changed = pm.make_bundle(SEEDS[1], x25519.generate(), NOW, 'Noor Test', '#1f9d74')  # same identity, a new X25519 key
        self.assertNotEqual(n, pm.safety_number(self.a, changed))

    def test_the_answer_to_an_invitation(self):
        secret = pm.seal_secret()
        raw = pm.seal_hello(SEEDS[1], self.b, self.a, secret, NOW)
        self.assertEqual(pm.parse_envelope(raw)[0], pm.invite_mailbox(secret))
        self.assertEqual(pm.open_hello(self.xa, self.ed['a'], raw), self.b)
        with self.assertRaises(pm.SealError):
            pm.open_hello(self.xc, self.ed['a'], raw)
        with self.assertRaises(pm.SealError):  # the bundle inside must be signed by the key that signed the hello
            pm.open_hello(self.xa, self.ed['c'], raw)

    def test_the_link(self):
        secret = pm.seal_secret()
        link = pm.make_link(self.a, secret)
        self.assertEqual(pm.parse_link(link), (self.a, secret))
        self.assertTrue(link.startswith('desmou://invite/'))  # written under the new name
        self.assertEqual(pm.parse_link(legacy.PREV_INVITE_PREFIX + link[len(pm.LINK_PREFIX):]), (self.a, secret))  # a link sent before D380 still opens
        for bad in (link + 'x', link[:-4], 'http://x', pm.LINK_PREFIX + 'eyJ', '', None, pm.LINK_PREFIX + pm.b64(json.dumps({'b': {**self.a, 'name': 'X Y'}, 's': secret.hex()}, separators=(',', ':')).encode())):
            with self.assertRaises(ValueError):
                pm.parse_link(bad)


class Copies(unittest.TestCase):
    """Real copies of the backend with a shared local transport and a clock the test moves."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.time = [NOW / 1000]
        self.clock = lambda: self.time[0]
        self.hub = LocalHub(self.root / 'hub.sqlite3', self.clock)
        self.apis = []
        self.a = self.copy('a', 'Ruth Test')
        self.b = self.copy('b', 'Noor Test')

    def tearDown(self):
        for chat in self.apis:
            chat.close()
        self.temp.cleanup()

    def copy(self, key, name, color='#2888c7'):
        root = self.root / key
        chat = ChatAPI(root)
        self.apis.append(chat)
        return PmAPI(root, chat, self.hub, self.clock, name=name, color=color)

    def befriend(self, a, b):
        link = a.invite({})['invites'][0]['link']
        b.accept({'link': link})
        a.sync({})
        return a.keys()[1].hex(), b.keys()[1].hex()

    def ids(self):
        return self.a.keys()[1].hex(), self.b.keys()[1].hex()

    def test_an_invitation_makes_two_friends(self):
        a_id, b_id = self.ids()
        link = self.a.invite({})['invites'][0]['link']
        view = self.b.accept({'link': link})
        self.assertEqual((view['id'], [f['id'] for f in view['friends']]), (a_id, [a_id]))
        self.assertEqual(self.a.view()['friends'], [])  # not before it has read the answer
        self.assertEqual(self.a.sync({})['added'], [b_id])
        view = self.a.view()
        self.assertEqual(([f['id'] for f in view['friends']], view['invites']), ([b_id], []))  # the link is spent
        self.assertEqual(self.a.view()['friends'][0]['safety'], self.b.view()['friends'][0]['safety'])
        self.assertEqual((view['friends'][0]['name'], view['friends'][0]['verified']), ('Noor Test', False))

    def test_messages_both_ways_with_unread_and_read(self):
        a_id, b_id = self.befriend(self.a, self.b)
        self.a.send({'to': b_id, 'text': 'γεια σου Noor'})
        self.a.send({'to': b_id, 'text': 'second\nline'})
        self.assertEqual(self.b.sync({})['received'], 2)
        friend = self.b.view()['friends'][0]
        self.assertEqual((friend['unread'], friend['last']['text'], friend['last']['mine']), (2, 'second line', False))
        page = self.b.thread({'id': a_id})
        self.assertEqual([(m['mine'], m['text']) for m in page['messages']], [(False, 'γεια σου Noor'), (False, 'second\nline')])
        self.assertEqual(self.b.view()['friends'][0]['unread'], 0)  # reading marks them read
        self.b.send({'to': a_id, 'text': 'hello Ruth', 'reply': page['messages'][0]['id']})
        self.a.sync({})
        mine = self.a.thread({'id': b_id})['messages']
        self.assertEqual([(m['mine'], m['text']) for m in mine], [(True, 'γεια σου Noor'), (True, 'second\nline'), (False, 'hello Ruth')])
        self.assertEqual(mine[2]['reply'], {'id': mine[0]['id'], 'mine': True, 'text': 'γεια σου Noor'})
        self.assertEqual(self.a.sync({})['received'], 0)  # nothing twice

    def test_the_transport_holds_ciphertext_only(self):
        a_id, b_id = self.befriend(self.a, self.b)
        self.a.send({'to': b_id, 'text': 'a very private sentence'})
        self.b.send({'to': a_id, 'text': 'another secret'})
        db = sqlite3.connect(self.root / 'hub.sqlite3')
        rows = [bytes(r[0]) for r in db.execute('SELECT env FROM mail')]
        db.close()
        self.assertGreaterEqual(len(rows), 3)  # the hello and the two messages
        for raw in rows:
            for needle in (b'private sentence', b'another secret', b'Ruth Test', b'Noor Test', a_id.encode(), b_id.encode(), self.a.state()['x'].encode(), self.b.state()['x'].encode()):
                self.assertNotIn(needle, raw)

    def test_a_replayed_envelope_is_not_shown_twice(self):
        a_id, b_id = self.befriend(self.a, self.b)
        self.a.send({'to': b_id, 'text': 'once'})
        self.b.sync({})
        inbox, _ = self.b._mailboxes()
        mb = next(m for m, f in inbox.items() if f == a_id and self.hub.peek(m, 1))
        raw = self.hub.peek(mb, 1)[0][2]
        for _ in range(3):
            self.hub.put(mb, raw)
        self.assertEqual(self.b.sync({})['received'], 0)
        self.assertEqual(len(self.b.thread({'id': a_id})['messages']), 1)

    def test_an_outsider_who_knows_the_mailbox_still_cannot_write(self):
        a_id, b_id = self.befriend(self.a, self.b)
        mb = next(m for m, f in self.a._mailboxes()[0].items() if f == b_id)  # any of the three epochs the copy reads
        outsider = pm.make_bundle(SEEDS[2], x25519.generate(), NOW, 'Mika Test', '#c2410c')
        mine = self.a.keys()[3]
        forged = pm.seal(SEEDS[2], x25519.generate(), mine, {'k': 'dm', 't': 'I am Noor', 'r': None, 'at': NOW, 'n': 1}, NOW)
        self.hub.put(mb, forged)  # the attacker even learned the name of the mailbox
        got = self.a.sync({})
        self.assertEqual((got['received'], got['rejected']), (0, 1))
        self.assertEqual(self.a.thread({'id': b_id})['messages'], [])
        self.assertTrue(outsider)

    def test_a_blocked_friend_is_not_read_and_not_written_to(self):
        a_id, b_id = self.befriend(self.a, self.b)
        self.a.set_flag({'id': b_id, 'on': True}, 'blocked')
        self.b.send({'to': a_id, 'text': 'are you there?'})
        self.assertEqual(self.a.sync({})['received'], 0)
        self.assertEqual(self.a.thread({'id': b_id})['messages'], [])
        with self.assertRaises(chatmodel.Inapplicable):
            self.a.send({'to': b_id, 'text': 'hello'})
        self.assertTrue(self.a.view()['friends'][0]['blocked'])

    def test_a_changed_key_is_not_trusted_without_the_person(self):
        a_id, b_id = self.befriend(self.a, self.b)
        self.a.thread({'id': b_id})
        self.a.set_flag({'id': b_id, 'on': True}, 'verified')
        # Noor reinstalls: same identity, new X25519 key and no friends.
        (self.root / 'b' / 'private' / 'pm.json').unlink()
        reborn = PmAPI(self.root / 'b', self.apis[1], self.hub, self.clock, name='Noor Test', color='#2888c7')
        self.assertNotEqual(reborn.keys()[3]['x'], self.b.keys()[3]['x'])
        reborn.accept({'link': self.a.invite({})['invites'][0]['link']})
        self.assertEqual(self.a.sync({})['added'], [b_id])
        friend = self.a.view()['friends'][0]
        self.assertEqual((friend['changed'], friend['verified']), (True, True))  # warned; still the old key, still marked verified until accepted
        old_safety = friend['safety']
        self.assertEqual(self.a.state()['friends'][b_id]['bundle']['x'], self.b.keys()[3]['x'])
        reborn.send({'to': a_id, 'text': 'new phone'})
        self.assertEqual(self.a.sync({})['received'], 0)  # sealed with keys A has not accepted: not shown
        self.a.trust({'id': b_id})
        friend = self.a.view()['friends'][0]
        self.assertEqual((friend['changed'], friend['verified']), (False, False))  # accepted, and no longer verified
        self.assertNotEqual(friend['safety'], old_safety)
        reborn.send({'to': a_id, 'text': 'new phone, again'})
        self.assertEqual(self.a.sync({})['received'], 2)  # what waited in the new mailbox is read once the key is accepted
        self.assertEqual([m['text'] for m in self.a.thread({'id': b_id})['messages']], ['new phone', 'new phone, again'])

    def test_verification_is_remembered(self):
        _, b_id = self.befriend(self.a, self.b)
        self.assertEqual(self.a.set_flag({'id': b_id, 'on': True}, 'verified')['friends'][0]['verified'], True)
        again = PmAPI(self.root / 'a', self.apis[0], self.hub, self.clock, name='Ruth Test', color='#2888c7')
        self.assertTrue(again.view()['friends'][0]['verified'])
        self.assertEqual(again.set_flag({'id': b_id, 'on': False}, 'verified')['friends'][0]['verified'], False)

    def test_a_heart_and_a_reply(self):
        a_id, b_id = self.befriend(self.a, self.b)
        sent = self.a.send({'to': b_id, 'text': 'like me'})['message']
        self.b.sync({})
        got = self.b.thread({'id': a_id})['messages'][0]
        self.assertEqual((got['like_me'], got['like_them']), (False, False))
        self.b.like({'to': a_id, 'msg': got['id'], 'on': True})
        self.assertTrue(self.b.thread({'id': a_id})['messages'][0]['like_me'])
        self.a.sync({})
        self.assertTrue(self.a.thread({'id': b_id})['messages'][0]['like_them'])
        self.b.like({'to': a_id, 'msg': got['id'], 'on': False})
        self.a.sync({})
        self.assertFalse(self.a.thread({'id': b_id})['messages'][0]['like_them'])
        self.assertEqual(sent['id'], got['id'])  # one envelope, one id on both sides
        with self.assertRaises(ValueError):
            self.a.like({'to': b_id, 'msg': 'f' * 64, 'on': True})
        with self.assertRaises(ValueError):
            self.a.send({'to': b_id, 'text': 'x', 'reply': 'f' * 64})

    def test_a_missing_message_is_counted_as_a_gap(self):
        a_id, b_id = self.befriend(self.a, self.b)
        self.a.send({'to': b_id, 'text': 'one'})
        self.a.send({'to': b_id, 'text': 'two (lost)'})
        self.a.send({'to': b_id, 'text': 'three'})
        db = sqlite3.connect(self.root / 'hub.sqlite3')
        db.execute('DELETE FROM mail WHERE seq = (SELECT MAX(seq) - 1 FROM mail)')
        db.commit()
        db.close()
        self.b.sync({})
        self.assertEqual([m['text'] for m in self.b.thread({'id': a_id})['messages']], ['one', 'three'])
        self.assertEqual(self.b.view()['friends'][0]['gaps'], 1)

    def test_what_the_relay_would_keep(self):
        a_id, b_id = self.befriend(self.a, self.b)
        self.a.send({'to': b_id, 'text': 'visible only to Noor'})
        kept = self.a.relay({'id': b_id})
        self.assertEqual(kept['transport'], {'kind': 'local', 'relay': False})
        self.assertEqual([k['direction'] for k in kept['kept']], ['out'])
        self.assertNotIn('visible only', kept['kept'][0]['envelope'])
        self.assertTrue(kept['kept'][0]['envelope'].startswith('{"ct":'))
        self.assertEqual(self.b.relay({'id': a_id})['kept'][0]['mailbox'], kept['kept'][0]['mailbox'])  # the same mailbox, seen from the other side

    def test_looking_makes_no_public_chat_and_the_private_files_are_closed(self):
        self.befriend(self.a, self.b)
        self.assertFalse((self.root / 'a' / 'community' / 'chat.sqlite3').exists())
        for name in ('pm.json', 'pm.sqlite3'):
            path = self.root / 'a' / 'private' / name
            self.assertTrue(path.is_file(), name)
            if os.name != 'nt':
                self.assertEqual(path.stat().st_mode & 0o777, 0o600, name)

    def test_a_damaged_state_is_kept_aside_not_overwritten(self):
        self.befriend(self.a, self.b)
        path = self.root / 'a' / 'private' / 'pm.json'
        path.write_bytes(b'{"v":1,"broken')
        again = PmAPI(self.root / 'a', self.apis[0], self.hub, self.clock, name='Ruth Test', color='#2888c7')
        self.assertEqual(again.view()['friends'], [])
        self.assertEqual(len(list(path.parent.glob('pm.json.damaged-*'))), 1)

    def test_bad_requests(self):
        _, b_id = self.befriend(self.a, self.b)
        for call, body in ((self.a.send, {'to': b_id}), (self.a.send, {'to': b_id, 'text': ''}), (self.a.send, {'to': b_id, 'text': ' '}),
                           (self.a.send, {'to': b_id, 'text': 'x' * 4001}), (self.a.send, {'to': 'f' * 64, 'text': 'x'}), (self.a.send, {'to': 'nope', 'text': 'x'}),
                           (self.a.send, {'to': b_id, 'text': 'x', 'extra': 1}), (self.a.thread, {'id': b_id, 'limit': 0}), (self.a.thread, {'id': b_id, 'limit': 101}),
                           (self.a.thread, {'id': b_id, 'before': 0}), (self.a.thread, {'id': 'f' * 64}), (self.a.set_rehearsal, {'on': 1}),
                           (self.a.accept, {'link': 'desmou://invite/x'}), (self.a.accept, {'link': 5}), (self.a.revoke, {'id': 'nope'}), (self.a.trust, {'id': b_id}),
                           (self.a.sync, {'x': 1}), (self.a.invite, {'x': 1})):
            with self.assertRaises((ValueError, TypeError), msg=(call.__name__, body)):
                call(body)
        with self.assertRaises(ValueError):  # one's own invitation
            self.a.accept({'link': self.a.invite({})['invites'][0]['link']})

    def test_an_invitation_can_be_revoked_and_they_are_bounded(self):
        view = self.a.invite({})
        link = view['invites'][0]['link']
        self.assertEqual(len(self.a.revoke({'id': view['invites'][0]['id']})['invites']), 0)
        self.b.accept({'link': link})
        self.assertEqual(self.a.sync({})['added'], [])  # a revoked link opens nothing
        for _ in range(20):
            self.a.invite({})
        with self.assertRaises(ValueError):
            self.a.invite({})

    def test_a_friend_can_be_removed_with_the_conversation(self):
        a_id, b_id = self.befriend(self.a, self.b)
        self.a.send({'to': b_id, 'text': 'bye'})
        self.assertEqual(self.a.remove({'id': b_id})['friends'], [])
        with self.assertRaises(ValueError):
            self.a.thread({'id': b_id})


class Elena(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / 'me'
        self.chat = ChatAPI(self.root)
        self.pm = PmAPI(self.root, self.chat, name='Ruth Test', color='#2888c7')

    def tearDown(self):
        self.chat.close()
        self.temp.cleanup()

    def test_elena_says_what_she_is_and_answers_through_the_real_envelopes(self):
        view = self.pm.set_rehearsal({'on': True, 'lang': 'en'})
        elena = view['friends'][0]
        self.assertEqual((elena['name'], elena['rehearsal'], view['rehearsal']['on']), ('Despina', True, True))  # D385: Elena became Despina
        first = self.pm.thread({'id': elena['id']})['messages'][0]['text']
        self.assertIn('rehearsal', first)
        self.assertIn('not a person', first)
        self.pm.send({'to': elena['id'], 'text': 'Where is the library?'})
        got = self.pm.sync({})
        self.assertEqual(got['received'], 1)
        texts = [(m['mine'], m['text']) for m in self.pm.thread({'id': elena['id']})['messages']]
        self.assertEqual(texts[1][0:1], (True,))
        self.assertIn('Where is the library?', texts[2][1])
        self.assertIn('Nothing left your computer', texts[2][1])
        # Her copy is a real second one: her own keys, and what is in the transport is ciphertext.
        self.assertNotEqual(self.pm.elena().keys()[1], self.pm.keys()[1])
        db = sqlite3.connect(self.root / 'private' / 'pm-local.sqlite3')
        rows = [bytes(r[0]) for r in db.execute('SELECT env FROM mail')]
        db.close()
        self.assertTrue(rows and not any(b'library' in r or b'Elena' in r for r in rows))

    def test_greek_answers_greek_and_she_can_be_sent_away(self):
        self.pm.set_rehearsal({'on': True, 'lang': 'el'})
        eid = self.pm.view()['friends'][0]['id']
        self.pm.send({'to': eid, 'text': 'Καλημέρα'})
        self.pm.sync({})
        self.assertIn('Το έλαβα κρυπτογραφημένο', self.pm.thread({'id': eid})['messages'][-1]['text'])
        self.assertEqual(self.pm.set_rehearsal({'on': False})['friends'], [])
        self.assertFalse(self.pm.view()['rehearsal']['on'])
        self.assertEqual(self.pm.sync({})['received'], 0)

    def test_she_survives_a_restart(self):
        self.pm.set_rehearsal({'on': True})
        eid = self.pm.view()['friends'][0]['id']
        again = PmAPI(self.root, self.chat, name='Ruth Test', color='#2888c7')
        again.send({'to': eid, 'text': 'still there?'})
        again.sync({})
        self.assertEqual(len(again.thread({'id': eid})['messages']), 3)


class HTTP(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.server = Server(self.temp.name)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.write = {'X-DesMou-Session': self.server.secret, 'Origin': self.server.origin, 'Content-Type': 'application/json'}

    def tearDown(self):
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()
        self.server.scheduler.close()
        self.temp.cleanup()

    def req(self, path, body, headers=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=10)
        try:
            conn.request('POST', path, body=body if isinstance(body, bytes) else json.dumps(body).encode(), headers=self.write if headers is None else headers)
            r = conn.getresponse()
            raw = r.read()
            return r.status, (json.loads(raw) if r.getheader('Content-Type', '').startswith('application/json') else raw)
        finally:
            conn.close()

    def test_the_routes(self):
        status, view = self.req('/api/pm/state', {})
        self.assertEqual((status, view['friends'], view['transport']), (200, [], {'kind': 'local', 'relay': False, 'label': 'local'}))
        status, view = self.req('/api/pm/rehearsal', {'on': True, 'lang': 'en'})
        self.assertEqual(status, 200)
        eid = view['friends'][0]['id']
        self.assertEqual(self.req('/api/pm/send', {'to': eid, 'text': 'hello Elena'})[0], 200)
        status, got = self.req('/api/pm/sync', {})
        self.assertEqual((status, got['received']), (200, 1))
        status, page = self.req('/api/pm/thread', {'id': eid})
        self.assertEqual((status, len(page['messages']), page['more']), (200, 3, False))
        self.assertEqual(self.req('/api/pm/verify', {'id': eid, 'on': True})[1]['friends'][0]['verified'], True)
        status, kept = self.req('/api/pm/relay', {'id': eid})
        self.assertEqual((status, kept['transport']['relay']), (200, False))
        status, view = self.req('/api/pm/invite', {})
        self.assertTrue(view['invites'][0]['link'].startswith('desmou://invite/'))
        for path, body in (('/api/pm/state', {'x': 1}), ('/api/pm/send', {'to': eid}), ('/api/pm/send', {'to': eid, 'text': 5}), ('/api/pm/thread', {'id': 'nope'}),
                           ('/api/pm/like', {'to': eid, 'msg': 'f' * 64, 'on': True}), ('/api/pm/verify', {'id': eid}), ('/api/pm/accept', {'link': 'x'}),
                           ('/api/pm/send', b'{"a":1,"a":2}'), ('/api/pm/send', b'[]')):
            self.assertEqual(self.req(path, body)[0], 400, (path, body))
        self.assertEqual(self.req('/api/pm/send', {'to': 'f' * 64, 'text': 'x'})[0], 400)
        self.req('/api/pm/block', {'id': eid, 'on': True})
        self.assertEqual(self.req('/api/pm/send', {'to': eid, 'text': 'x'})[0], 409)
        # Session and Origin like every private route; GET is not one.
        self.assertEqual(self.req('/api/pm/state', {}, {**self.write, 'Origin': 'https://discord.com'})[0], 403)
        self.assertEqual(self.req('/api/pm/state', {}, {**self.write, 'X-DesMou-Session': 'x'})[0], 403)
        conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        conn.request('GET', '/api/pm/state', headers={'X-DesMou-Session': self.server.secret})
        self.assertEqual(conn.getresponse().status, 404)
        conn.close()


if __name__ == '__main__':
    unittest.main()
