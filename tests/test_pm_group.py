"""Private groups, the pure part (D377, P4): the chain, the envelope and the fold of the control messages (desmou/community/pm_group.py).
No transport and no state here: what must hold whatever the order of arrival and whoever forges what."""
import itertools
import json
import unittest

from desmou.community import ed25519, pm, pm_group as g, x25519

NOW = 1_800_000_000_000
SEEDS = [bytes([i]) * 32 for i in range(1, 8)]
EDS = [ed25519.public_key(s).hex() for s in SEEDS]


def bundle(i, name):
    return pm.make_bundle(SEEDS[i], bytes([40 + i]) * 32, NOW, name, '#2888c7')


class Chain(unittest.TestCase):
    def test_a_receiver_follows_the_senders_chain_in_order_and_out_of_order(self):
        ck = g.new_chain()
        sender, rx = ck, {'ck': ck.hex(), 'n': 0, 'skipped': {}}
        keys = []
        for _ in range(5):
            mk, sender = g.step(sender)
            keys.append(mk)
        mk0, rx = g.take(rx, 0)
        self.assertEqual(mk0, keys[0])
        mk3, rx = g.take(rx, 3)  # 1 and 2 are on their way
        self.assertEqual(mk3, keys[3])
        self.assertEqual(sorted(rx['skipped']), ['1', '2'])
        mk1, rx = g.take(rx, 1)
        self.assertEqual(mk1, keys[1])
        mk2, rx = g.take(rx, 2)
        self.assertEqual(mk2, keys[2])
        self.assertEqual(g.take(rx, 4)[0], keys[4])
        self.assertEqual(rx['skipped'], {})

    def test_a_key_is_used_once_and_a_chain_does_not_run_away(self):
        rx = {'ck': g.new_chain().hex(), 'n': 0, 'skipped': {}}
        _, rx = g.take(rx, 0)
        with self.assertRaises(ValueError):
            g.take(rx, 0)  # a replay
        before = json.dumps(rx, sort_keys=True)
        with self.assertRaises(ValueError):
            g.take(rx, g.SKIP_MAX + 5)  # an envelope that asks for a thousand keys
        self.assertEqual(json.dumps(rx, sort_keys=True), before, 'a refused counter changes nothing')
        mk, moved = g.take(rx, 3)
        self.assertEqual(json.dumps(rx, sort_keys=True), before, 'take() does not move the chain it was given')
        self.assertEqual(moved['n'], 4)

    def test_a_later_key_does_not_open_earlier_messages(self):
        ck = g.new_chain()
        mk0, ck1 = g.step(ck)
        mk1, ck2 = g.step(ck1)
        self.assertNotEqual(mk0, mk1)
        # what a member who joins with ck2 has: nothing of the messages sealed with mk0 and mk1
        self.assertNotIn(mk0, (g.step(ck2)[0], ck2))


class Envelope(unittest.TestCase):
    def setUp(self):
        self.gid, self.secret, self.epoch = g.new_gid(), g.new_secret(), 3
        self.payload = {'k': 'gm', 'g': self.gid, 'e': self.epoch, 'ch': 'general', 't': 'a sentence only the members may read', 'r': None, 'lam': 1, 'at': NOW}
        self.mk, _ = g.step(g.new_chain())

    def seal(self, **kw):
        a = {'ed_seed': SEEDS[0], 'gid': self.gid, 'epoch': self.epoch, 'secret': self.secret, 'mk': self.mk, 'n': 0, 'payload': self.payload, 'now_ms': NOW}
        a.update(kw)
        return g.seal(a['ed_seed'], a['gid'], a['epoch'], a['secret'], a['mk'], a['n'], a['payload'], a['now_ms'])

    def test_the_member_opens_it_and_nobody_else(self):
        raw = self.seal()
        p, n = g.open_(self.gid, self.epoch, EDS[0], self.mk, raw)
        self.assertEqual((p, n), (self.payload, 0))
        self.assertNotIn(b'only the members', raw)
        self.assertNotIn(EDS[0].encode(), raw)
        with self.assertRaises(pm.SealError):
            g.open_(self.gid, self.epoch, EDS[0], g.step(g.new_chain())[0], raw)  # another key
        with self.assertRaises(pm.SealError):
            g.open_(self.gid, self.epoch, EDS[1], self.mk, raw)  # a member who did not write it
        with self.assertRaises(pm.SealError):
            g.open_(self.gid, self.epoch + 1, EDS[0], self.mk, raw)  # another epoch
        with self.assertRaises(pm.SealError):
            g.open_(g.new_gid(), self.epoch, EDS[0], self.mk, raw)  # another group

    def test_a_forged_or_changed_envelope_does_not_open(self):
        raw = self.seal()
        env = json.loads(raw)
        for field, value in (('n', 1), ('s', '0' * 16), ('mb', '1' * 32)):
            changed = dict(env, **{field: value})
            with self.assertRaises(pm.SealError, msg=field):
                g.open_(self.gid, self.epoch, EDS[0], self.mk, json.dumps(changed, sort_keys=True, separators=(',', ':')).encode())
        ct = bytearray(pm.unb64(env['ct']))
        ct[10] ^= 1
        with self.assertRaises(pm.SealError):
            g.open_(self.gid, self.epoch, EDS[0], self.mk, json.dumps(dict(env, ct=pm.b64(bytes(ct))), sort_keys=True, separators=(',', ':')).encode())
        with self.assertRaises(pm.SealError):  # sealed by a member with the key of the right chain but a signature of somebody else
            g.open_(self.gid, self.epoch, EDS[0], self.mk, self.seal(ed_seed=SEEDS[1]))
        for junk in (b'', b'{}', b'[]', b'not json', raw + b' ', raw[:-3]):
            self.assertFalse(g.is_group_envelope(junk))
        self.assertTrue(g.is_group_envelope(raw))
        self.assertFalse(g.is_group_envelope(pm.seal(SEEDS[0], bytes([40]) * 32, bundle(1, 'B'), {'k': 'dm', 't': 'x', 'r': None, 'at': NOW, 'n': 1}, NOW)))

    def test_the_size_class_hides_the_length_and_the_names_hide_the_members(self):
        short = self.seal(payload={**self.payload, 't': 'hi'})
        longer = self.seal(payload={**self.payload, 't': 'x' * 1500})  # the signature fills a good part of the smallest class: another class needs a longer text
        self.assertGreater(len(longer), len(short))
        self.assertEqual(len(self.seal(payload={**self.payload, 't': 'hello'})), len(short))
        tag = g.sender_tag(self.secret, EDS[0], self.epoch)
        self.assertEqual(tag, g.sender_tag(self.secret, EDS[0], self.epoch))
        self.assertEqual(len({tag, g.sender_tag(self.secret, EDS[1], self.epoch), g.sender_tag(self.secret, EDS[0], self.epoch + 1), g.sender_tag(g.new_secret(), EDS[0], self.epoch)}), 4)
        self.assertEqual(g.mailbox(self.secret, 5), g.mailbox(self.secret, 5))
        self.assertNotEqual(g.mailbox(self.secret, 5), g.mailbox(self.secret, 6))
        self.assertNotEqual(g.mailbox(self.secret, 5), g.mailbox(g.new_secret(), 5))
        self.assertEqual(json.loads(short)['mb'], g.mailbox(self.secret, pm.epoch_of(NOW)))

    def test_the_shape_of_what_a_member_may_write(self):
        gid, e = self.gid, self.epoch
        ok = [self.payload, {'k': 'gl', 'g': gid, 'e': e, 'm': 'a' * 64, 'on': True, 'lam': 2, 'at': NOW},
              {'k': 'gc', 'g': gid, 'e': e, 'op': 'add', 'b': bundle(1, 'Bea'), 'lam': 3, 'at': NOW},
              {'k': 'gc', 'g': gid, 'e': e, 'op': 'remove', 'to': EDS[1], 'lam': 3, 'at': NOW},
              {'k': 'gc', 'g': gid, 'e': e, 'op': 'leave', 'lam': 3, 'at': NOW},
              {'k': 'gc', 'g': gid, 'e': e, 'op': 'rename', 'name': 'Lab 3', 'lam': 3, 'at': NOW},
              {'k': 'gc', 'g': gid, 'e': e, 'op': 'chan', 'name': 'exams', 'lam': 3, 'at': NOW}]
        for p in ok:
            self.assertTrue(g.valid_payload(p, gid, e), p)
        bad = [{**self.payload, 'g': g.new_gid()}, {**self.payload, 'e': 9}, {**self.payload, 'extra': 1}, {**self.payload, 't': '   '}, {**self.payload, 'ch': ''},
               {**self.payload, 'lam': -1}, {**ok[1], 'm': 'short'}, {**ok[2], 'b': {'ed': EDS[1]}}, {**ok[3], 'to': 'zz'}, {**ok[5], 'name': ''},
               {**ok[0], 'k': 'zz'}, {'k': 'gc', 'g': gid, 'e': e, 'op': 'ban', 'lam': 1, 'at': NOW}, [], None]
        for p in bad:
            self.assertFalse(g.valid_payload(p, gid, e), p)


class Fold(unittest.TestCase):
    def setUp(self):
        self.names = ['Ana', 'Bea', 'Cleo', 'Dora', 'Eva']
        self.b = [bundle(i, n) for i, n in enumerate(self.names)]
        self.base = g.snapshot('Lab', '#2888c7', self.b[0])
        self.n = 0

    def op(self, by, lam, kind, **kw):
        self.n += 1
        return {'id': '%02d' % self.n, 'by': EDS[by], 'p': {'k': 'gc', 'g': 'g', 'e': 0, 'op': kind, 'lam': lam, 'at': NOW, **kw}}

    def test_an_admin_adds_renames_and_makes_channels(self):
        ops = [self.op(0, 1, 'add', b=self.b[1]), self.op(0, 2, 'add', b=self.b[2]), self.op(0, 3, 'rename', name='Lab 3'), self.op(0, 4, 'chan', name='exams'),
               self.op(0, 5, 'admin', to=EDS[1])]
        s, removed = g.fold(self.base, ops)
        self.assertEqual((s['name'], sorted(s['members']), s['admins'], [c['name'] for c in s['channels']], removed), ('Lab 3', sorted(EDS[:3]), [EDS[0], EDS[1]], ['general', 'exams'], []))

    def test_what_a_member_who_is_no_admin_writes_does_not_apply(self):
        ops = [self.op(0, 1, 'add', b=self.b[1]), self.op(1, 2, 'add', b=self.b[2]), self.op(1, 3, 'rename', name='mine'), self.op(1, 4, 'remove', to=EDS[0]),
               self.op(1, 5, 'chan', name='x'), self.op(1, 6, 'admin', to=EDS[1]), self.op(3, 7, 'add', b=self.b[4])]  # the last one is a stranger's
        s, removed = g.fold(self.base, ops)
        self.assertEqual((s['name'], sorted(s['members']), s['admins'], len(s['channels']), removed), ('Lab', sorted(EDS[:2]), [EDS[0]], 1, []))

    def test_removal_and_leaving_ask_for_a_rekey_and_the_last_admin_stays(self):
        ops = [self.op(0, 1, 'add', b=self.b[1]), self.op(0, 2, 'add', b=self.b[2]), self.op(0, 3, 'remove', to=EDS[1]), self.op(2, 4, 'leave')]
        s, removed = g.fold(self.base, ops)
        self.assertEqual((sorted(s['members']), removed), ([EDS[0]], ['03', '04']))
        alone = [self.op(0, 1, 'add', b=self.b[1]), self.op(0, 2, 'leave')]
        s, removed = g.fold(self.base, alone)
        self.assertEqual((sorted(s['members']), s['admins'], removed), (sorted(EDS[:2]), [EDS[0]], []), 'the only admin cannot leave a group with members in it')
        two = [self.op(0, 1, 'add', b=self.b[1]), self.op(0, 2, 'admin', to=EDS[1]), self.op(0, 3, 'leave')]
        s, removed = g.fold(self.base, two)
        self.assertEqual((sorted(s['members']), s['admins']), ([EDS[1]], [EDS[1]]))
        self.assertEqual(g.fold(self.base, [self.op(0, 1, 'remove', to=EDS[0])])[0]['members'].keys(), {EDS[0]}, 'an admin does not remove themselves that way')

    def test_the_order_of_arrival_does_not_matter(self):
        ops = [self.op(0, 1, 'add', b=self.b[1]), self.op(0, 2, 'add', b=self.b[2]), self.op(0, 3, 'admin', to=EDS[1]), self.op(1, 4, 'rename', name='second'),
               self.op(0, 4, 'rename', name='first'), self.op(1, 5, 'remove', to=EDS[2]), self.op(0, 6, 'chan', name='x'), self.op(1, 6, 'chan', name='y')]
        want = json.dumps(g.fold(self.base, ops), sort_keys=True)
        for perm in itertools.islice(itertools.permutations(ops), 0, 40320, 997):
            self.assertEqual(json.dumps(g.fold(self.base, list(perm)), sort_keys=True), want)

    def test_bounds(self):
        ops = [self.op(0, i + 1, 'add', b=pm.make_bundle(bytes([100 + i]) * 32, bytes([140 + i]) * 32, NOW, 'M%d' % i, '#2888c7')) for i in range(g.MAX_MEMBERS + 4)]
        s, _ = g.fold(self.base, ops)
        self.assertEqual(len(s['members']), g.MAX_MEMBERS)
        chans = [self.op(0, i + 1, 'chan', name='c%d' % i) for i in range(g.MAX_CHANNELS + 5)] + [self.op(0, 99, 'chan', name='c1')]
        s, _ = g.fold(self.base, chans)
        self.assertEqual(len(s['channels']), g.MAX_CHANNELS)
        self.assertEqual(len({c['id'] for c in s['channels']}), g.MAX_CHANNELS)
        self.assertEqual(g.fold(self.base, [])[0], self.base)


if __name__ == '__main__':
    unittest.main()
