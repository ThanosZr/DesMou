"""D377, P4: private groups between real copies (each with its own ChatAPI identity, folder and keys) through one local transport, as a relay would carry them.

The authors have names that are not in `chat.NAMES`. The local transport is not the relay: nothing here is the proof of design section 5 (D270 (3)).
"""
import http.client
import json
import tempfile
import threading
import unittest
from pathlib import Path

from desmou.api.chat import ChatAPI
from desmou.api.pm import PmAPI
from desmou.api.server import Server
from desmou.community import pm, pm_group as pg
from desmou.community.pm_local import LocalHub

NOW = 1_800_000_000_000
DAY = 24 * 3600


class Copies(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.time = [NOW / 1000]
        self.clock = lambda: self.time[0]
        self.hub = LocalHub(self.root / 'hub.sqlite3', self.clock)
        self.apis = []
        self.a, self.b, self.c, self.d = (self.copy(k, n) for k, n in (('a', 'Ruth Test'), ('b', 'Noor Test'), ('c', 'Mika Test'), ('d', 'Lena Test')))
        self.ed = {k: getattr(self, k).keys()[1].hex() for k in 'abcd'}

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
        b.accept({'link': a.invite({})['invites'][0]['link']})
        a.sync({})

    def sync_all(self, rounds=3, copies=None):
        for _ in range(rounds):
            for api in copies or (self.a, self.b, self.c, self.d):
                api.sync({})

    def group(self, api, gid):
        return next(g for g in api.view()['groups'] if g['id'] == gid)

    def texts(self, api, gid, ch='general'):
        return [m['text'] for m in api.group_thread({'id': gid, 'ch': ch})['messages']]

    def trio(self):
        """A is the creator, B and C accepted; B and C are not friends of each other."""
        self.befriend(self.a, self.b)
        self.befriend(self.a, self.c)
        gid = self.a.group_create({'name': 'Lab 3', 'members': [self.ed['b'], self.ed['c']]})['id']
        self.sync_all()
        self.b.group_accept({'id': gid})
        self.c.group_accept({'id': gid})
        self.sync_all(4)
        return gid


class Basics(Copies):
    def test_an_invitation_is_not_a_membership_until_it_is_accepted(self):
        self.befriend(self.a, self.b)
        gid = self.a.group_create({'name': 'Lab 3', 'members': [self.ed['b']]})['id']
        self.b.sync({})
        invited = self.group(self.b, gid)
        self.assertEqual((invited['joined'], invited['name'], invited['by'], [m['name'] for m in invited['members']]), (False, 'Lab 3', 'Ruth Test', ['Noor Test', 'Ruth Test']))
        with self.assertRaises(ValueError):
            self.b.group_send({'id': gid, 'ch': 'general', 'text': 'before accepting'})
        self.b.group_accept({'id': gid})
        self.b.group_send({'id': gid, 'ch': 'general', 'text': 'hello from Noor'})
        self.sync_all()
        self.assertEqual(self.texts(self.a, gid), ['hello from Noor'])

    def test_a_decline_leaves_nothing_and_the_group_goes_on_without_them(self):
        self.befriend(self.a, self.b)
        gid = self.a.group_create({'name': 'Lab 3', 'members': [self.ed['b']]})['id']
        self.b.sync({})
        self.b.group_decline({'id': gid})
        self.assertEqual(self.b.view()['groups'], [])
        self.a.group_send({'id': gid, 'ch': 'general', 'text': 'Noor has not accepted'})
        self.sync_all()
        self.assertEqual(self.b.view()['groups'], [])

    def test_three_members_talk_in_order_and_see_the_same_thing(self):
        gid = self.trio()
        self.a.group_send({'id': gid, 'ch': 'general', 'text': 'one from Ruth'})
        self.sync_all()
        self.b.group_send({'id': gid, 'ch': 'general', 'text': 'two from Noor'})
        self.sync_all()
        self.c.group_send({'id': gid, 'ch': 'general', 'text': 'three from Mika'})
        self.sync_all()
        for api in (self.a, self.b, self.c):
            self.assertEqual(self.texts(api, gid), ['one from Ruth', 'two from Noor', 'three from Mika'])
        view = self.group(self.c, gid)
        self.assertEqual(sorted(m['name'] for m in view['members']), ['Mika Test', 'Noor Test', 'Ruth Test'])
        self.assertEqual([m['name'] for m in self.b.group_thread({'id': gid, 'ch': 'general'})['messages']], ['Ruth Test', 'Noor Test', 'Mika Test'])

    def test_unread_counts_per_channel_and_a_reply_and_a_heart(self):
        gid = self.trio()
        self.a.group_channel({'id': gid, 'name': 'exams'})
        self.sync_all()
        chan = next(c['id'] for c in self.group(self.b, gid)['channels'] if c['name'] == 'exams')
        self.a.group_send({'id': gid, 'ch': 'general', 'text': 'in general'})
        self.a.group_send({'id': gid, 'ch': chan, 'text': 'in exams'})
        self.sync_all()
        view = self.group(self.b, gid)
        self.assertEqual(({c['name']: c['unread'] for c in view['channels']}, view['unread']), ({'general': 1, 'exams': 1}, 2))
        self.assertEqual(self.texts(self.b, gid, chan), ['in exams'])
        self.assertEqual(self.group(self.b, gid)['unread'], 1)  # reading one channel clears that channel only
        first = self.b.group_thread({'id': gid, 'ch': 'general'})['messages'][0]
        self.b.group_send({'id': gid, 'ch': 'general', 'text': 'a reply', 'reply': first['id']})
        self.c.sync({})
        self.a.sync({})
        self.a.group_like({'id': gid, 'msg': self.a.group_thread({'id': gid, 'ch': 'general'})['messages'][1]['id'], 'on': True})
        self.sync_all()
        got = self.c.group_thread({'id': gid, 'ch': 'general'})['messages']
        self.assertEqual((got[1]['text'], got[1]['reply']['text'], got[1]['likes'], got[1]['likers']), ('a reply', 'in general', 1, ['Ruth Test']))
        self.assertEqual(self.b.group_thread({'id': gid, 'ch': 'general'})['messages'][1]['likes'], 1)

    def test_the_relay_holds_no_name_no_text_and_no_group_id(self):
        gid = self.trio()
        self.a.group_send({'id': gid, 'ch': 'general', 'text': 'Only the members may read the word hippopotamus'})
        self.sync_all()
        blob = b'\n'.join(raw for _, _, raw in self.hub.poll([m for m in self._all_mailboxes()], 0, 5000))
        self.assertTrue(blob)
        for needle in (b'hippopotamus', b'Lab 3', b'Ruth Test', b'Noor Test', b'Mika Test', self.ed['a'].encode(), self.ed['b'].encode(), gid.encode()):
            self.assertNotIn(needle, blob)

    def _all_mailboxes(self):
        import sqlite3
        db = sqlite3.connect(str(self.root / 'hub.sqlite3'))
        try:
            return [r[0] for r in db.execute('SELECT DISTINCT mb FROM mail')]
        finally:
            db.close()

    def test_a_late_acceptance_reads_what_was_written_after_the_invitation_and_nothing_before(self):
        self.befriend(self.a, self.b)
        self.befriend(self.a, self.c)
        gid = self.a.group_create({'name': 'Lab 3', 'members': [self.ed['b']]})['id']
        self.b.sync({})
        self.b.group_accept({'id': gid})
        self.sync_all()
        self.a.group_send({'id': gid, 'ch': 'general', 'text': 'written before Mika was added'})
        self.sync_all()
        self.a.group_add({'id': gid, 'friend': self.ed['c']})
        self.a.group_send({'id': gid, 'ch': 'general', 'text': 'written after Mika was added'})
        self.sync_all()  # Noor has read that Mika was added: what he writes from here is for Mika too
        self.b.group_send({'id': gid, 'ch': 'general', 'text': 'Noor writes after Mika was added'})
        self.sync_all()
        self.c.group_accept({'id': gid})
        self.sync_all(4)
        self.assertEqual(sorted(self.texts(self.c, gid)), ['Noor writes after Mika was added', 'written after Mika was added'])
        self.assertEqual(len(self.texts(self.a, gid)), 3)
        self.assertEqual(sorted(m['name'] for m in self.group(self.a, gid)['members']), ['Mika Test', 'Noor Test', 'Ruth Test'])

    def test_what_comes_before_its_key_waits_and_opens_when_the_key_comes(self):
        self.befriend(self.a, self.b)
        self.befriend(self.a, self.c)
        gid = self.a.group_create({'name': 'Lab 3', 'members': [self.ed['b'], self.ed['c']]})['id']
        self.b.sync({})
        self.b.group_accept({'id': gid})
        self.a.sync({})
        self.b.sync({})
        self.b.group_send({'id': gid, 'ch': 'general', 'text': 'Noor wrote before Mika accepted'})
        self.c.sync({})
        self.c.group_accept({'id': gid})
        self.c.sync({})  # Mika asked for the chains, nobody has answered yet
        self.assertEqual(self.texts(self.c, gid), [])
        self.assertTrue(self._pending(self.c))
        self.sync_all(3)  # Noor and Ruth answer: the waiting envelope opens
        self.assertEqual(self.texts(self.c, gid), ['Noor wrote before Mika accepted'])
        self.assertFalse(self._pending(self.c))

    def _pending(self, api):
        db = api._db()
        try:
            return db.execute('SELECT COUNT(*) FROM gpend').fetchone()[0]
        finally:
            db.close()

    def test_a_copy_that_restarts_keeps_its_groups_and_its_chains(self):
        gid = self.trio()
        self.a.group_send({'id': gid, 'ch': 'general', 'text': 'before the restart'})
        self.sync_all()
        again = PmAPI(self.root / 'b', self.apis[1], self.hub, self.clock, name='Noor Test', color='#2888c7')
        self.assertEqual(self.texts(again, gid), ['before the restart'])
        again.group_send({'id': gid, 'ch': 'general', 'text': 'after the restart'})
        self.a.group_send({'id': gid, 'ch': 'general', 'text': 'and again'})
        self.a.sync({})
        again.sync({})
        self.c.sync({})
        self.assertEqual(self.texts(self.c, gid), ['before the restart', 'after the restart', 'and again'])
        self.assertEqual(self.texts(again, gid), ['before the restart', 'after the restart', 'and again'])

    def test_duplicates_and_replays_count_once(self):
        gid = self.trio()
        self.a.group_send({'id': gid, 'ch': 'general', 'text': 'only once'})
        self.sync_all()
        mb = pg.mailbox(bytes.fromhex(self.a._group(gid)['secret']), pm.epoch_of(NOW))
        raw = self.hub.peek(mb, 1)[0][2]
        self.hub.put(mb, raw)
        self.hub.put(mb, raw)
        self.b.state()['groups'][gid]['cursor'] = 0  # a copy that reads the mailbox from the start again
        self.sync_all()
        self.assertEqual(self.texts(self.b, gid), ['only once'])
        self.assertEqual(self.texts(self.c, gid), ['only once'])

    def test_the_mailbox_name_moves_every_thirty_days_and_nothing_is_lost(self):
        gid = self.trio()
        self.a.group_send({'id': gid, 'ch': 'general', 'text': 'this month'})
        self.time[0] += 31 * DAY
        self.a.group_send({'id': gid, 'ch': 'general', 'text': 'next month'})
        self.b.group_send({'id': gid, 'ch': 'general', 'text': 'also next month'})
        self.sync_all()
        self.assertEqual(sorted(self.texts(self.c, gid)), ['also next month', 'next month', 'this month'])


class Control(Copies):
    def test_only_admins_change_the_group_and_a_forged_control_message_does_nothing(self):
        gid = self.trio()
        for call, args in ((self.b.group_rename, {'name': 'Mine'}), (self.b.group_channel, {'name': 'mine'}), (self.b.group_remove, {'member': self.ed['c']}),
                           (self.b.group_admin, {'member': self.ed['b']}), (self.b.group_add, {'friend': self.ed['a']})):
            with self.assertRaises(ValueError):
                call({'id': gid, **args})
        # a member who is not an admin writes the control message by hand, signed and sealed like any other
        G = self.b._group(gid)
        self.b._gsend(G, {'k': 'gc', 'op': 'rename', 'name': 'Taken over'})
        self.b._gsend(G, {'k': 'gc', 'op': 'remove', 'to': self.ed['c']})
        self.b._write()
        self.sync_all()
        for api in (self.a, self.c):
            view = self.group(api, gid)
            self.assertEqual((view['name'], len(view['members'])), ('Lab 3', 3))

    def test_rename_channels_and_admins_reach_everybody(self):
        gid = self.trio()
        self.a.group_rename({'id': gid, 'name': 'Lab 4'})
        self.a.group_channel({'id': gid, 'name': 'exams'})
        self.a.group_admin({'id': gid, 'member': self.ed['b']})
        self.sync_all()
        for api in (self.b, self.c):
            view = self.group(api, gid)
            self.assertEqual((view['name'], [c['name'] for c in view['channels']], sorted(m['name'] for m in view['members'] if m['admin'])), ('Lab 4', ['general', 'exams'], ['Noor Test', 'Ruth Test']))
        self.assertTrue(self.group(self.b, gid)['admin'] and not self.group(self.c, gid)['admin'])
        self.b.group_rename({'id': gid, 'name': 'Lab 5'})
        self.sync_all()
        self.assertEqual(self.group(self.c, gid)['name'], 'Lab 5')

    def test_the_only_admin_cannot_leave_and_somebody_takes_over(self):
        gid = self.trio()
        with self.assertRaises(ValueError):
            self.a.group_leave({'id': gid})
        self.a.group_admin({'id': gid, 'member': self.ed['b']})
        self.a.group_leave({'id': gid})
        self.assertTrue(self.group(self.a, gid)['out'])
        self.sync_all()
        for api in (self.b, self.c):
            self.assertEqual(sorted(m['name'] for m in self.group(api, gid)['members']), ['Mika Test', 'Noor Test'])
        self.b.group_send({'id': gid, 'ch': 'general', 'text': 'after Ruth left'})
        self.sync_all()
        self.assertEqual(self.texts(self.c, gid)[-1], 'after Ruth left')
        self.assertNotIn('after Ruth left', self.texts(self.a, gid))

    def test_limits_of_names_members_and_channels(self):
        gid = self.trio()
        for bad in ({'name': ''}, {'name': ' '}, {'name': 'x' * 61}, {'name': 'a\nb'}):
            with self.assertRaises(ValueError):
                self.a.group_rename({'id': gid, **bad})
        with self.assertRaises(ValueError):
            self.a.group_channel({'id': gid, 'name': 'general'})
        for i in range(pg.MAX_CHANNELS - 1):
            self.a.group_channel({'id': gid, 'name': 'c%d' % i})
        with self.assertRaises(ValueError):
            self.a.group_channel({'id': gid, 'name': 'one too many'})
        with self.assertRaises(ValueError):
            self.a.group_send({'id': gid, 'ch': 'nope', 'text': 'x'})
        with self.assertRaises(ValueError):
            self.a.group_send({'id': gid, 'ch': 'general', 'text': '   '})
        with self.assertRaises(ValueError):
            self.a.group_send({'id': gid, 'ch': 'general', 'text': 'x', 'reply': 'f' * 64})
        with self.assertRaises(ValueError):
            self.a.group_thread({'id': 'zz', 'ch': 'general'})
        with self.assertRaises(ValueError):
            self.a.group_create({'name': 'Empty', 'members': []})
        with self.assertRaises(ValueError):
            self.a.group_create({'name': 'Stranger', 'members': [self.ed['d']]})

    def test_a_full_group_of_sixteen_is_invited_in_one_go(self):
        ids = []
        for i in range(pg.MAX_MEMBERS - 1):
            seed = bytes([60 + i]) * 32
            bundle = pm.make_bundle(seed, bytes([90 + i]) * 32, NOW, 'Member %d' % i, '#2888c7')
            self.a._add_friend(bundle)
            ids.append(bundle['ed'])
        self.a._write()
        gid = self.a.group_create({'name': 'Everyone', 'members': ids})['id']
        self.assertEqual(len(self.group(self.a, gid)['members']), pg.MAX_MEMBERS)
        self.befriend(self.a, self.b)
        with self.assertRaises(ValueError):
            self.a.group_add({'id': gid, 'friend': self.ed['b']})
        with self.assertRaises(ValueError):
            self.a.group_create({'name': 'Too many', 'members': ids + [self.ed['b']]})


class Rekey(Copies):
    def test_a_removed_member_reads_nothing_after_the_rekey(self):
        gid = self.trio()
        self.a.group_send({'id': gid, 'ch': 'general', 'text': 'while Mika is in'})
        self.sync_all()
        before = self.c._group(gid)
        old_secret, old_chains = before['secret'], json.loads(json.dumps(before['rx']))
        self.a.group_remove({'id': gid, 'member': self.ed['c']})
        self.assertEqual(self.group(self.a, gid)['epoch'], 1)
        self.sync_all(4)
        self.a.group_send({'id': gid, 'ch': 'general', 'text': 'after the re-key, a secret from Mika'})
        self.b.group_send({'id': gid, 'ch': 'general', 'text': 'Noor too'})
        self.sync_all(3)
        self.assertEqual(sorted(self.texts(self.b, gid)), ['Noor too', 'after the re-key, a secret from Mika', 'while Mika is in'])
        self.assertEqual(sorted(self.texts(self.a, gid)[-2:]), ['Noor too', 'after the re-key, a secret from Mika'])
        view = self.group(self.c, gid)
        self.assertTrue(view['out'])
        self.assertEqual(self.texts(self.c, gid), ['while Mika is in'])
        # not only because the copy stopped looking: the keys she held do not open the new envelopes either
        new_boxes = {pg.mailbox(bytes.fromhex(self.a._group(gid)['secret']), p) for p in (pm.epoch_of(NOW) - 1, pm.epoch_of(NOW), pm.epoch_of(NOW) + 1)}
        self.assertFalse(new_boxes & {pg.mailbox(bytes.fromhex(old_secret), p) for p in (pm.epoch_of(NOW) - 1, pm.epoch_of(NOW), pm.epoch_of(NOW) + 1)})
        envelopes = [raw for _, _, raw in self.hub.poll(list(new_boxes), 0, 100)]
        self.assertTrue(envelopes)
        ed_a, ed_b = self.ed['a'], self.ed['b']
        for raw in envelopes:
            tag = pg.parse(raw)[1]
            sender = ed_a if tag == pg.sender_tag(bytes.fromhex(self.a._group(gid)['secret']), ed_a, 1) else ed_b
            chain = old_chains[sender]
            for n in range(0, 6):
                try:
                    mk, _ = pg.take({'ck': chain['ck'], 'n': chain['n'], 'skipped': {}}, chain['n'] + n)
                except ValueError:
                    continue
                with self.assertRaises(pm.SealError):
                    pg.open_(gid, 1, sender, mk, raw)
                with self.assertRaises(pm.SealError):
                    pg.open_(gid, 0, sender, mk, raw)

    def test_a_member_who_leaves_is_re_keyed_out_by_the_first_remaining_admin(self):
        gid = self.trio()
        self.b.group_leave({'id': gid})
        self.assertTrue(self.group(self.b, gid)['out'])
        self.sync_all(4)
        self.assertEqual(self.group(self.a, gid)['epoch'], 1)
        self.assertEqual(self.group(self.c, gid)['epoch'], 1)
        self.assertFalse(self.group(self.a, gid)['rekey'])
        self.c.group_send({'id': gid, 'ch': 'general', 'text': 'Noor is gone'})
        self.sync_all()
        self.assertEqual(self.texts(self.a, gid), ['Noor is gone'])
        self.assertEqual(self.texts(self.b, gid), [])

    def test_a_removal_by_an_admin_who_is_not_first_waits_for_the_first(self):
        gid = self.trio()
        self.a.group_admin({'id': gid, 'member': self.ed['b']})
        self.sync_all()
        self.b.group_remove({'id': gid, 'member': self.ed['c']})
        self.assertEqual(self.group(self.b, gid)['epoch'], 0)  # Noor is not the first admin: Ruth makes the new keys
        self.assertTrue(self.group(self.b, gid)['rekey'])
        self.sync_all(4)
        self.assertEqual((self.group(self.a, gid)['epoch'], self.group(self.b, gid)['epoch']), (1, 1))
        self.assertFalse(self.group(self.b, gid)['rekey'])
        self.b.group_send({'id': gid, 'ch': 'general', 'text': 'new keys work'})
        self.sync_all()
        self.assertEqual(self.texts(self.a, gid), ['new keys work'])

    def test_the_messages_in_flight_during_a_rekey_are_not_lost(self):
        gid = self.trio()
        self.b.group_send({'id': gid, 'ch': 'general', 'text': 'sent just before'})  # not read by anybody yet
        self.a.group_remove({'id': gid, 'member': self.ed['c']})
        self.sync_all(4)
        self.assertEqual(self.texts(self.a, gid), ['sent just before'])
        self.assertEqual(self.texts(self.b, gid), ['sent just before'])

    def test_a_member_added_after_a_rekey_gets_the_new_epoch_only(self):
        gid = self.trio()
        self.a.group_remove({'id': gid, 'member': self.ed['c']})
        self.sync_all(4)
        self.a.group_send({'id': gid, 'ch': 'general', 'text': 'epoch one, before Lena'})
        self.befriend(self.a, self.d)
        self.a.group_add({'id': gid, 'friend': self.ed['d']})
        self.a.group_send({'id': gid, 'ch': 'general', 'text': 'epoch one, after Lena'})
        self.sync_all()
        self.d.group_accept({'id': gid})
        self.sync_all(4)
        self.assertEqual(self.texts(self.d, gid), ['epoch one, after Lena'])
        self.assertEqual(self.group(self.d, gid)['epoch'], 1)


class Peers(Copies):
    def test_members_who_are_not_friends_stay_out_of_the_inbox_and_cannot_message(self):
        gid = self.trio()
        self.assertEqual([f['name'] for f in self.b.view()['friends']], ['Ruth Test'])  # Mika is in the group, not in the inbox
        peer = self.b.state()['friends'][self.ed['c']]
        self.assertTrue(peer['peer'])
        before = self.c.sync({})['rejected']
        self.b._send(self.ed['c'], {'k': 'dm', 't': 'not allowed from a peer', 'r': None})
        self.assertGreater(self.c.sync({})['rejected'], before)
        self.assertEqual([f['name'] for f in self.c.view()['friends']], ['Ruth Test'])
        # once they become friends the peer is a friend with a conversation
        self.befriend(self.b, self.c)
        self.assertEqual(sorted(f['name'] for f in self.b.view()['friends']), ['Mika Test', 'Ruth Test'])

    def test_a_friend_who_is_removed_but_shares_a_group_stays_a_hidden_peer(self):
        gid = self.trio()
        self.befriend(self.a, self.b)
        self.a.remove({'id': self.ed['b']})
        self.assertEqual([f['name'] for f in self.a.view()['friends']], ['Mika Test'])
        self.a.group_send({'id': gid, 'ch': 'general', 'text': 'still in the group'})
        self.sync_all()
        self.assertEqual(self.texts(self.b, gid), ['still in the group'])

    def test_an_invitation_is_taken_from_friends_only_and_only_if_it_names_the_invited(self):
        self.befriend(self.a, self.b)
        gid = pg.new_gid()
        me_b, a_bundle = self.b.keys()[3], self.a.keys()[3]
        base = pg.snapshot('Not for Noor', '#2888c7', a_bundle)  # Noor is not in it
        self.a._send(self.ed['b'], {'k': 'gi', 'g': gid, 'e': 0, 'secret': pg.new_secret().hex(), 'base': base, 'ck': pg.new_chain().hex(), 'cn': 0})
        self.assertEqual(self.b.sync({})['rejected'], 1)
        self.assertEqual(self.b.view()['groups'], [])
        # from a peer: nothing
        self.befriend(self.a, self.c)
        trio = self.trio_ready()
        peer_gi = {'k': 'gi', 'g': pg.new_gid(), 'e': 0, 'secret': pg.new_secret().hex(),
                   'base': {**pg.snapshot('From a peer', '#2888c7', self.b.keys()[3]), 'members': {self.ed['b']: self.b.keys()[3], self.ed['c']: self.c.keys()[3]}},
                   'ck': pg.new_chain().hex(), 'cn': 0}
        self.b._send(self.ed['c'], peer_gi)
        self.c.sync({})
        self.assertEqual([g['name'] for g in self.c.view()['groups']], [trio['name']])

    def trio_ready(self):
        gid = self.trio()
        return self.group(self.c, gid)

    def test_a_chain_key_from_somebody_who_is_not_a_member_opens_nothing(self):
        gid = self.trio()
        self.befriend(self.a, self.d)
        self.d._send(self.ed['a'], {'k': 'sk', 'g': gid, 'e': 0, 'ck': pg.new_chain().hex(), 'cn': 0, 're': True})
        self.a.sync({})
        self.assertNotIn(self.ed['d'], self.a._group(gid)['rx'])


class Rehearsal(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.time = [NOW / 1000]
        self.chat = ChatAPI(self.root)
        self.pm = PmAPI(self.root, self.chat, clock=lambda: self.time[0], name='Ruth Test', color='#2888c7')

    def tearDown(self):
        self.chat.close()
        self.temp.cleanup()

    def texts(self, api, gid, ch='general'):
        return [(m['name'], m['text']) for m in api.group_thread({'id': gid, 'ch': ch})['messages']]

    def test_the_rehearsal_group_has_elena_and_petros_and_real_keys(self):
        view = self.pm.group_rehearsal({'lang': 'en'})
        self.assertEqual([f['name'] for f in view['friends']], ['Despina', 'Ermioni'] if view['friends'][0]['name'] == 'Despina' else ['Ermioni', 'Despina'])
        group = view['groups'][0]
        self.assertEqual((group['name'], group['rehearsal'], group['joined'], sorted(m['name'] for m in group['members'])), ('Rehearsal group', True, True, ['Despina', 'Ermioni', 'Ruth Test']))
        said = self.texts(self.pm, group['id'])
        self.assertEqual(sorted(n for n, _ in said), ['Despina', 'Ermioni'])
        self.assertEqual(group['unread'], 2)
        self.pm.group_send({'id': group['id'], 'ch': 'general', 'text': 'Hello both'})
        self.pm.sync({})
        got = self.texts(self.pm, group['id'])
        self.assertEqual(got[2], ('Ruth Test', 'Hello both'))
        self.assertTrue(got[3][0] == 'Despina' and 'Hello both' in got[3][1])
        mine = self.pm.group_thread({'id': group['id'], 'ch': 'general'})['messages'][2]
        self.assertEqual((mine['likes'], mine['likers']), (1, ['Ermioni']))

    def test_the_partners_are_named_in_the_language_of_the_rehearsal_and_renamed_in_place(self):  # D385
        view = self.pm.set_rehearsal({'on': True, 'lang': 'en'})
        self.assertEqual([f['name'] for f in view['friends'] if f['rehearsal']], ['Despina'])
        view = self.pm.group_rehearsal({'lang': 'el'})  # the same partners, their keys kept: only the name follows the language
        self.pm.sync({})
        names = sorted(f['name'] for f in self.pm.view()['friends'] if f['rehearsal'])
        self.assertEqual(names, ['Δέσποινα', 'Ερμιόνη'])
        self.assertEqual(sorted(f['verified'] for f in self.pm.view()['friends']), [False, False])  # a new name is not a key change
        self.assertFalse(any(f.get('changed') for f in self.pm.state()['friends'].values()))

    def test_removing_petros_blinds_his_copy(self):
        group = self.pm.group_rehearsal({'lang': 'el'})['groups'][0]
        self.assertEqual(group['name'], 'Δοκιμαστική ομάδα')
        gid = group['id']
        petros = next(m for m in group['members'] if m['name'] == 'Ερμιόνη')
        self.pm.group_remove({'id': gid, 'member': petros['id']})
        self.pm.sync({})
        self.pm.group_send({'id': gid, 'ch': 'general', 'text': 'Δεν πρέπει να το διαβάσει η Ερμιόνη'})
        self.pm.sync({})
        names = [n for n, t in self.texts(self.pm, gid) if 'Ερμιόνη' in t]
        self.assertEqual(self.pm.view()['groups'][0]['epoch'], 1)
        self.assertIn('Δέσποινα', [n for n, t in self.texts(self.pm, gid)])
        pg_petros = self.pm.petros()
        self.assertTrue(pg_petros.view()['groups'][0]['out'])
        self.assertNotIn('Δεν πρέπει να το διαβάσει η Ερμιόνη', [t for _, t in self.texts(pg_petros, gid)])
        self.assertTrue(any('Δεν πρέπει' in t for _, t in self.texts(self.pm.elena(), gid)))

    def test_turning_the_rehearsal_off_takes_the_group_with_it(self):
        self.pm.group_rehearsal({'lang': 'en'})
        view = self.pm.set_rehearsal({'on': False})
        self.assertEqual((view['friends'], view['groups'], view['rehearsal']['on']), ([], [], False))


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

    def post(self, path, body, headers=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=10)
        try:
            conn.request('POST', path, body=json.dumps(body).encode(), headers=self.write if headers is None else headers)
            r = conn.getresponse()
            raw = r.read()
            return r.status, (json.loads(raw) if r.getheader('Content-Type', '').startswith('application/json') else raw)
        finally:
            conn.close()

    def test_the_group_routes_work_and_refuse_what_is_wrong(self):
        status, view = self.post('/api/pm/group/rehearsal', {'lang': 'en'})
        self.assertEqual((status, view['groups'][0]['name']), (200, 'Rehearsal group'))
        gid = view['groups'][0]['id']
        self.assertEqual(self.post('/api/pm/group/send', {'id': gid, 'ch': 'general', 'text': 'over HTTP'})[0], 200)
        status, thread = self.post('/api/pm/group/thread', {'id': gid, 'ch': 'general'})
        self.assertEqual((status, thread['messages'][-1]['text']), (200, 'over HTTP'))
        for path, body in (('/api/pm/group/send', {'id': gid, 'ch': 'nope', 'text': 'x'}), ('/api/pm/group/send', {'id': gid}), ('/api/pm/group/thread', {'id': 'zz', 'ch': 'general'}),
                           ('/api/pm/group/rename', {'id': gid, 'name': ''}), ('/api/pm/group/create', {'name': 'x', 'members': ['ab' * 32]})):
            self.assertEqual(self.post(path, body)[0], 400, path)
        self.assertEqual(self.post('/api/pm/group/nothing', {})[0], 404)
        self.assertEqual(self.post('/api/pm/group/send', {'id': gid, 'ch': 'general', 'text': 'no session'}, {'Content-Type': 'application/json'})[0], 403)


if __name__ == '__main__':
    unittest.main()
