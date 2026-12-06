"""D347 (USER 14:57: «μέχρι να στηθούν οι κονέκτωρες» — the features that need infrastructure reach the backend's
tests): pins, moderators, mentions and the person's saved messages, against the real store and routes, with a second
pseudonym, Elena, as a second DesMou copy whose signed events travel to the first as a transport carries them
(`raw_events` there, `model.parse(verify=True)`, `merge` here). No relay and no network: the owner's Worker is not
changed in this slice, and one test shows what it does with the two new kinds today (it refuses them, one by one).
"""
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import time
import unittest
from unittest import mock

from desmou.api.chat import ChatAPI, ROOTS_ENV
from desmou.community import chat as model
from desmou.community.relay import ENV

RELAY = Path(__file__).resolve().parents[1] / 'relay' / 'desmou-chat'


def sync(*copies):
    """What a transport does, both ways between every two copies: what a copy lacks is read from the other, checked
    (`parse(verify=True)`) and merged; a few rounds make every copy equal."""
    for _ in range(2):
        for a in copies:
            for b in copies:
                if a is not b:
                    raw = b.raw_events(list(b.shared()[0]))
                    a.merge([(i, r) for i, r in raw.items() if model.parse(i, r, verify=True) is not None])


class Base(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.me = ChatAPI(Path(self.temp.name) / 'me')
        self.elena = ChatAPI(Path(self.temp.name) / 'elena')
        self.me_key, self.elena_key = self.me.prefs()['author'], self.elena.prefs()['author']

    def tearDown(self):
        self.me.shutdown()
        self.elena.shutdown()
        self.temp.cleanup()

    def roots(self, *keys):
        for api in (self.me, self.elena):  # before the log is folded: the roots are part of the fold
            api._chat = None
            api.roots = list(keys)

    def post(self, api, ch, text, reply=None):
        return api.op({'kind': 'msg.post', 'body': {'ch': ch, 'text': text, 'reply': reply}})['id']

    def channel(self, api, name='projects'):
        return api.op({'kind': 'channel.create', 'body': {'cat': model.GENERAL, 'name': name, 'topic': None}})['id']

    def pin(self, api, msg, on=True):
        return api.op({'kind': 'msg.pin', 'body': {'msg': msg, 'on': on}})

    def pins(self, api, ch):
        return [m['id'] for m in api.messages({'ch': ch, 'before': None, 'limit': 50})['pins']]


class Shapes(unittest.TestCase):
    def test_the_two_kinds_and_their_fields(self):
        self.assertEqual(model.KINDS['msg.pin'], {'msg', 'on'})
        self.assertEqual(model.KINDS['role.set'], {'user', 'role', 'on'})
        key, msg = 'ab' * 32, 'cd' * 32
        model.validate_body('msg.pin', {'msg': msg, 'on': True})
        model.validate_body('role.set', {'user': key, 'role': 'mod', 'on': False})
        for kind, body in (('msg.pin', {'msg': msg, 'on': 1}), ('msg.pin', {'msg': 'x', 'on': True}), ('msg.pin', {'msg': msg}),
                           ('msg.pin', {'msg': msg, 'on': True, 'x': 1}), ('role.set', {'user': key, 'role': 'admin', 'on': True}),
                           ('role.set', {'user': 'ab' * 16, 'role': 'mod', 'on': True}), ('role.set', {'user': key, 'role': 'mod', 'on': None}),
                           ('role.set', {'user': key.upper(), 'role': 'mod', 'on': True})):
            with self.assertRaises(ValueError, msg=str(body)):
                model.validate_body(kind, body)

    def test_a_copy_from_before_d347_drops_them_and_keeps_the_rest(self):
        seed = hashlib.sha256(b'old copy').digest()
        from desmou.community import ed25519
        author = ed25519.public_key(seed).hex()
        post = model.make_signed_event('msg.post', seed, author, 1, 1, {'ch': 'ch:general', 'text': 'hi', 'reply': None})
        pin = model.make_signed_event('msg.pin', seed, author, 2, 2, {'msg': post[0], 'on': True})
        known = {k: v for k, v in model.KINDS.items() if k not in ('msg.pin', 'role.set')}
        with mock.patch.dict(model.KINDS, known, clear=True):
            self.assertIsNone(model.parse(pin[0], pin[1], verify=True))
            self.assertIsNotNone(model.parse(post[0], post[1], verify=True))
        self.assertIsNotNone(model.parse(pin[0], pin[1], verify=True))


class Mentions(unittest.TestCase):
    def test_a_name_as_a_whole(self):
        h = '@Bode#1234'
        for text in ('@Bode#1234', 'hi @Bode#1234!', '(@Bode#1234)', 'x @Bode#1234, y', '@Bode#1234\n@Bode#1234'):
            self.assertTrue(model.mentions(text, h), text)
        for text in ('', 'Bode#1234', 'a@Bode#1234', '@Bode#12345', '@Bode#123', '@Bodes#1234', '@bode#1234'):
            self.assertFalse(model.mentions(text, h), text)
        self.assertFalse(model.mentions('@Bode#1234', None))
        self.assertFalse(model.mentions('@Bode#1234', ''))
        self.assertFalse(model.mentions(None, h))
        self.assertTrue(model.mentions('x@Bode#12 and @Bode#1234', h))  # the second one counts

    def test_the_unread_ones_that_name_me_are_counted_and_reading_clears_them(self):
        with tempfile.TemporaryDirectory() as temp:
            me, elena = ChatAPI(Path(temp) / 'me'), ChatAPI(Path(temp) / 'elena')
            try:
                st = me.state()['me']
                handle = '@%s#%s' % (st['name'], st['tag'])
                elena.op({'kind': 'profile.set', 'body': {'name': 'Elena', 'color': model.COLORS[0]}})
                for text in ('hello ' + handle, 'nothing', handle + ' again', 'x' + handle, handle[:-1]):
                    elena.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': text, 'reply': None}})
                sync(me, elena)
                stats = me.state()['stats']['ch:general']
                self.assertEqual((stats['unread'], stats['mentions']), (5, 2))
                self.assertEqual(elena.state()['stats']['ch:general']['mentions'], 0)  # the author's own messages never count
                me.set_prefs({'read': {'ch:general': me.state()['seq']}})
                stats = me.state()['stats']['ch:general']
                self.assertEqual((stats['unread'], stats['mentions']), (0, 0))
                elena.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': handle, 'reply': None}})
                sync(me, elena)
                self.assertEqual(me.state()['stats']['ch:general']['mentions'], 1)
                me.op({'kind': 'profile.set', 'body': {'name': 'Nikos', 'color': model.COLORS[1]}})  # a new name: the old handle names nobody
                self.assertEqual(me.state()['stats']['ch:general']['mentions'], 0)
                elena.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': '@Nikos#%s' % st['tag'], 'reply': None}})
                sync(me, elena)
                self.assertEqual(me.state()['stats']['ch:general']['mentions'], 1)
            finally:
                me.shutdown()
                elena.shutdown()


class Pins(Base):
    def test_the_creator_of_a_channel_pins_and_everybody_sees_it(self):
        ch = self.channel(self.me)
        sync(self.me, self.elena)
        first = self.post(self.elena, ch, 'the schedule is in the pad')
        sync(self.me, self.elena)
        self.assertEqual(self.pins(self.me, ch), [])
        self.pin(self.me, first)
        sync(self.me, self.elena)
        for api in (self.me, self.elena):
            page = api.messages({'ch': ch, 'before': None, 'limit': 50})
            self.assertEqual([m['id'] for m in page['pins']], [first])
            self.assertEqual(page['pins'][0]['pinned']['by'], self.me_key)
            self.assertEqual([m['pinned'] is not None for m in page['messages']], [True])
        self.pin(self.me, first)  # twice is once
        self.assertEqual(self.pins(self.me, ch), [first])
        self.pin(self.me, first, False)
        sync(self.me, self.elena)
        self.assertEqual((self.pins(self.me, ch), self.pins(self.elena, ch)), ([], []))

    def test_others_do_not_pin_in_somebody_elses_channel_nor_in_general(self):
        ch = self.channel(self.me)
        sync(self.me, self.elena)
        theirs = self.post(self.elena, ch, 'mine')
        general = self.post(self.elena, 'ch:general', 'hello')
        for msg in (theirs, general):  # not even her own message, not in a channel she did not make
            with self.assertRaises(model.Inapplicable):
                self.pin(self.elena, msg)
        with self.assertRaises(model.Inapplicable):
            self.pin(self.me, general)  # General belongs to nobody: moderators only
        self.assertEqual(self.pins(self.elena, ch), [])

    def test_the_creator_of_a_channel_pins_in_it_only(self):
        mine, hers = self.channel(self.me, 'mine'), self.channel(self.elena, 'hers')
        sync(self.me, self.elena)
        a, b = self.post(self.me, mine, 'a'), self.post(self.me, hers, 'b')
        self.pin(self.me, a)
        with self.assertRaises(model.Inapplicable):
            self.pin(self.me, b)
        self.assertEqual((self.pins(self.me, mine), self.pins(self.me, hers)), ([a], []))

    def test_at_most_twenty_and_a_deleted_message_leaves_the_pins(self):
        ch = self.channel(self.me)
        ids = [self.post(self.me, ch, 'm%d' % i) for i in range(21)]
        for i in ids[:20]:
            self.pin(self.me, i)
        with self.assertRaises(model.Inapplicable):
            self.pin(self.me, ids[20])
        self.assertEqual(len(self.pins(self.me, ch)), 20)
        self.assertEqual(self.pins(self.me, ch)[0], ids[19])  # the latest pin first
        self.me.op({'kind': 'msg.delete', 'body': {'msg': ids[19]}})
        self.assertNotIn(ids[19], self.pins(self.me, ch))
        self.pin(self.me, ids[20])  # a place is free again
        self.assertEqual(len(self.pins(self.me, ch)), 20)

    def test_what_does_not_exist_is_refused(self):
        ch = self.channel(self.me)
        with self.assertRaises(model.Inapplicable):
            self.pin(self.me, 'ab' * 32)
        gone = self.post(self.me, ch, 'x')
        self.me.op({'kind': 'msg.delete', 'body': {'msg': gone}})
        with self.assertRaises(model.Inapplicable):
            self.pin(self.me, gone)
        self.me.op({'kind': 'channel.delete', 'body': {'ch': ch}})
        with self.assertRaises(model.Inapplicable):
            self.pin(self.me, self.post(self.me, 'ch:general', 'y'))  # not a creator of General

    def test_a_blocked_author_is_not_pinned_for_the_person(self):
        ch = self.channel(self.me)
        sync(self.me, self.elena)
        msg = self.post(self.elena, ch, 'hello')
        sync(self.me, self.elena)
        self.pin(self.me, msg)
        self.assertEqual(self.pins(self.me, ch), [msg])
        self.me.set_prefs({'blocked': [self.elena_key]})
        self.assertEqual(self.pins(self.me, ch), [])


class Moderators(Base):
    def test_without_roots_nobody_is_a_moderator(self):
        self.assertEqual(model.ROOT_KEYS, ())
        state = self.me.state()
        self.assertEqual((state['me']['mod'], state['moderators']), (False, {'roots': [], 'mods': []}))
        with self.assertRaises(model.Inapplicable):
            self.me.op({'kind': 'role.set', 'body': {'user': self.elena_key, 'role': 'mod', 'on': True}})

    def test_a_root_makes_elena_a_moderator_and_she_pins_in_general(self):
        self.roots(self.me_key)
        state = self.me.state()
        self.assertEqual((state['me']['mod'], state['moderators']['roots']), (True, [self.me_key]))
        general = self.post(self.elena, 'ch:general', 'welcome')
        sync(self.me, self.elena)
        with self.assertRaises(model.Inapplicable):
            self.pin(self.elena, general)
        self.me.op({'kind': 'role.set', 'body': {'user': self.elena_key, 'role': 'mod', 'on': True}})
        sync(self.me, self.elena)
        self.assertEqual(self.elena.state()['me']['mod'], True)
        self.assertEqual(self.elena.state()['moderators']['mods'], sorted([self.me_key, self.elena_key]))
        self.pin(self.elena, general)  # a moderator pins where nobody did
        sync(self.me, self.elena)
        self.assertEqual((self.pins(self.me, 'ch:general'), self.pins(self.elena, 'ch:general')), ([general], [general]))
        mine = self.channel(self.me)
        post = self.post(self.me, mine, 'x')
        sync(self.me, self.elena)
        self.pin(self.elena, post)  # and in a channel somebody else made
        self.pin(self.elena, post, False)
        self.me.op({'kind': 'role.set', 'body': {'user': self.elena_key, 'role': 'mod', 'on': False}})
        sync(self.me, self.elena)
        self.assertEqual(self.elena.state()['me']['mod'], False)
        with self.assertRaises(model.Inapplicable):
            self.pin(self.elena, post)
        self.assertEqual(self.pins(self.elena, 'ch:general'), [general])  # what she pinned stays until a moderator takes it back

    def test_only_a_root_makes_moderators_and_a_root_is_always_one(self):
        self.roots(self.me_key)
        with self.assertRaises(model.Inapplicable):
            self.elena.op({'kind': 'role.set', 'body': {'user': self.elena_key, 'role': 'mod', 'on': True}})
        self.me.op({'kind': 'role.set', 'body': {'user': self.elena_key, 'role': 'mod', 'on': True}})
        sync(self.me, self.elena)
        with self.assertRaises(model.Inapplicable):  # a moderator is not a root
            self.elena.op({'kind': 'role.set', 'body': {'user': self.me_key, 'role': 'mod', 'on': False}})
        self.me.op({'kind': 'role.set', 'body': {'user': self.me_key, 'role': 'mod', 'on': False}})
        self.assertTrue(self.me.state()['me']['mod'])  # taking the role from a root changes nothing

    def test_the_environment_names_roots_for_tests_and_development(self):
        with mock.patch.dict(os.environ, {ROOTS_ENV: ' %s , nonsense, %s ' % (self.me_key, 'AB' * 32)}):
            api = ChatAPI(Path(self.temp.name) / 'env')
            try:
                self.assertEqual(api.state()['moderators']['roots'], [self.me_key])
            finally:
                api.shutdown()
        with mock.patch.dict(os.environ, {ROOTS_ENV: ''}):
            api = ChatAPI(Path(self.temp.name) / 'env2')
            try:
                self.assertEqual(api.state()['moderators'], {'roots': [], 'mods': []})
            finally:
                api.shutdown()

    def test_the_fold_gives_one_state_in_any_order(self):
        """Copies that receive the events in another order reach the same pins and moderators (the fold's order is (lamport, author, id))."""
        self.roots(self.me_key)
        ch = self.channel(self.me)
        sync(self.me, self.elena)
        a, b = self.post(self.me, ch, 'a'), self.post(self.elena, ch, 'b')
        general = self.post(self.elena, 'ch:general', 'c')
        sync(self.me, self.elena)
        self.me.op({'kind': 'role.set', 'body': {'user': self.elena_key, 'role': 'mod', 'on': True}})
        sync(self.me, self.elena)
        self.pin(self.elena, general)
        self.pin(self.me, a)
        self.pin(self.me, b)
        self.pin(self.me, a, False)
        self.pin(self.me, a)
        sync(self.me, self.elena)
        db = self.me._open()
        rows = db.execute('SELECT id, raw FROM events').fetchall()
        db.close()
        events = [(eid, model.parse(eid, bytes(raw))) for eid, raw in rows]
        results = set()
        for seed in range(12):
            shuffled = events[:]
            random.Random(seed).shuffle(shuffled)
            chat = model.Chat(roots={self.me_key})
            for eid, event in sorted(shuffled, key=lambda e: model.order_key(*e)):
                try:
                    chat.apply(eid, event)
                except model.Inapplicable:
                    pass
            results.add(json.dumps([chat.pins(ch), chat.pins('ch:general'), chat.moderators()], sort_keys=True))
        self.assertEqual(len(results), 1)
        pins = json.loads(results.pop())
        self.assertEqual(([m['id'] for m in pins[0]], [m['id'] for m in pins[1]]), ([a, b], [general]))  # a was pinned again after b: the latest pin first


class Saved(Base):
    def test_save_read_back_and_forget(self):
        ch = self.channel(self.me)
        sync(self.me, self.elena)
        first, second = self.post(self.elena, ch, 'first'), self.post(self.elena, ch, 'second')
        sync(self.me, self.elena)
        self.assertEqual((self.me.state()['saved'], self.me.saved()), ([], {'messages': []}))
        self.me.set_prefs({'saved': [first, second]})
        state = self.me.state()
        self.assertEqual((state['saved'], state['prefs']['saved']), ([first, second], [first, second]))
        saved = self.me.saved()['messages']
        self.assertEqual([m['id'] for m in saved], [second, first])  # the latest first
        self.assertEqual({m['ch'] for m in saved}, {ch})
        self.assertEqual(saved[0]['text'], 'second')
        self.assertEqual(self.elena.state()['saved'], [])  # private: it is nobody else's business
        self.me.set_prefs({'saved': [second]})
        self.assertEqual([m['id'] for m in self.me.saved()['messages']], [second])
        self.me.set_prefs({'blocked': [self.elena_key]})  # a blocked author's messages are not shown
        self.assertEqual(self.me.saved(), {'messages': []})
        self.assertEqual(self.me.state()['saved'], [second])  # the list itself is kept

    def test_a_deleted_message_and_a_vanished_one_are_left_out(self):
        ch = self.channel(self.me)
        gone, kept = self.post(self.me, ch, 'a'), self.post(self.me, ch, 'b')
        self.me.set_prefs({'saved': [gone, kept, 'ab' * 32]})
        self.me.op({'kind': 'msg.delete', 'body': {'msg': gone}})
        self.assertEqual([m['id'] for m in self.me.saved()['messages']], [kept])

    def test_bounds_and_shape(self):
        msg = 'ab' * 32
        self.me.set_prefs({'saved': [msg]})
        for bad in ([msg, msg], ['x'], [1], 'ab' * 32, None, {msg: 1}, [msg.upper()], ['%064x' % i for i in range(model.MAX['saved'] + 1)]):
            with self.assertRaises(ValueError, msg=str(bad)[:40]):
                self.me.set_prefs({'saved': bad})
        self.me.set_prefs({'saved': ['%064x' % i for i in range(model.MAX['saved'])]})
        self.assertEqual(len(self.me.state()['saved']), model.MAX['saved'])

    def test_a_private_file_from_before_d347_reads_with_nothing_saved(self):
        api = ChatAPI(Path(self.temp.name) / 'old')
        try:
            value = dict(api.prefs())
            del value['saved']
            api.prefs_path.write_text(json.dumps(value), encoding='utf-8')
            api._prefs = None
            self.assertEqual(api.prefs()['saved'], [])
            self.assertEqual(api.state()['saved'], [])
        finally:
            api.shutdown()


class Routes(unittest.TestCase):
    """The same, through the server's HTTP routes (the session header and DesMou's own Origin, like every private route)."""

    def test_saved_and_the_state_through_http(self):
        from tools.browser_e2e import running_server
        from tools.synthetic_cache import offline_public_sources, seed
        import urllib.request
        with tempfile.TemporaryDirectory() as root, offline_public_sources():
            seed(root)
            with running_server(root) as srv:
                def call(path, body):
                    request = urllib.request.Request(srv.origin + path, data=json.dumps(body).encode(), method='POST',
                                                     headers={'Content-Type': 'application/json', 'Origin': srv.origin, 'X-DesMou-Session': srv.secret})
                    with urllib.request.urlopen(request, timeout=10) as r:
                        return json.loads(r.read())
                state = call('/api/chat/state', {})
                self.assertEqual((state['saved'], state['moderators'], state['me']['mod']), ([], {'roots': [], 'mods': []}, False))
                self.assertEqual(call('/api/chat/saved', {}), {'messages': []})
                made = call('/api/chat/op', {'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'hello', 'reply': None}})
                call('/api/chat/prefs', {'saved': [made['id']]})
                self.assertEqual([m['text'] for m in call('/api/chat/saved', {})['messages']], ['hello'])
                with self.assertRaises(urllib.error.HTTPError) as err:
                    call('/api/chat/saved', {'x': 1})
                self.assertEqual(err.exception.code, 400)
                with self.assertRaises(urllib.error.HTTPError) as err:  # General belongs to nobody: no moderator, no pin: 409
                    call('/api/chat/op', {'kind': 'msg.pin', 'body': {'msg': made['id'], 'on': True}})
                self.assertEqual(err.exception.code, 409)


@unittest.skipUnless(shutil.which('node'), 'Node.js runs the Worker code')
class TheWorkerAsItIsToday(unittest.TestCase):
    """The owner's Worker is not changed in this slice (his decision and his deploy). Its checks refuse the two new kinds,
    one by one: a pin or a role does not travel through it yet, and nothing else is held back by them."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.node = subprocess.Popen([shutil.which('node'), str(RELAY / 'dev' / 'local.js')], stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True, cwd=str(RELAY))
        self.url = 'http://127.0.0.1:%d' % int(self.node.stdout.readline().strip())
        self.env = mock.patch.dict(os.environ, {ENV: self.url})
        self.env.start()
        self.a, self.b = ChatAPI(Path(self.temp.name) / 'a'), ChatAPI(Path(self.temp.name) / 'b')

    def tearDown(self):
        self.a.shutdown()
        self.b.shutdown()
        self.env.stop()
        self.node.kill()
        self.node.wait()
        self.temp.cleanup()

    def test_a_pin_is_refused_and_the_messages_around_it_arrive(self):
        from desmou.community.relay import RelayClient
        ch = self.a.op({'kind': 'channel.create', 'body': {'cat': model.GENERAL, 'name': 'pins', 'topic': None}})['id']
        msg = self.a.op({'kind': 'msg.post', 'body': {'ch': ch, 'text': 'one', 'reply': None}})['id']
        self.a.op({'kind': 'msg.pin', 'body': {'msg': msg, 'on': True}})
        later = self.a.op({'kind': 'msg.post', 'body': {'ch': ch, 'text': 'two', 'reply': None}})['id']
        ca, cb = RelayClient(self.a, self.url), RelayClient(self.b, self.url)
        ca.round()
        self.assertIsNone(ca.error)
        self.assertEqual(ca.sent, 4)  # the channel, two messages and the pseudonym; the pin is not among them
        cb.round()
        self.assertIsNone(cb.error)
        page = self.b.messages({'ch': ch, 'before': None, 'limit': 50})
        self.assertEqual([m['id'] for m in page['messages']], [msg, later])
        self.assertEqual(page['pins'], [])
        self.assertEqual(len(self.a.messages({'ch': ch, 'before': None, 'limit': 50})['pins']), 1)  # on the person's own copy it stays
        ca.round()  # the pin is offered again and refused again; nothing else is lost by it
        self.assertIsNone(ca.error)
        self.assertEqual(ca.sent, 4)


if __name__ == '__main__':
    unittest.main()
