"""D357 (plan C, step 1: the local notifications, with no change of protocol): `Chat.notice`, `ChatAPI.notices` and the route
`/api/chat/notices`, against the real store and routes, with a second pseudonym, Elena, as a second DesMou copy whose signed events
reach the first as a transport carries them (as in D347's tests). The question is a read of the log: it makes no event and writes no
file. It says what arrived since the last question for the person (a reply to a message of theirs, or their handle in a text), once,
and nothing that is old, theirs, blocked or deleted.
"""
import json
from pathlib import Path
import tempfile
import time
import unittest
import urllib.error
import urllib.request

from desmou.api.chat import ChatAPI, NOTICE_MAX_AGE_MS
from desmou.community import chat as model
from tests.test_chat_pins import sync


class Base(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.me = ChatAPI(Path(self.temp.name) / 'me')
        self.elena = ChatAPI(Path(self.temp.name) / 'elena')
        self.me_key, self.elena_key = self.me.prefs()['author'], self.elena.prefs()['author']
        self.elena.op({'kind': 'profile.set', 'body': {'name': 'Elena', 'color': model.COLORS[0]}})
        self.handle = self.me._handle(self.me_key)

    def tearDown(self):
        self.me.shutdown()
        self.elena.shutdown()
        self.temp.cleanup()

    def post(self, api, ch, text, reply=None):
        return api.op({'kind': 'msg.post', 'body': {'ch': ch, 'text': text, 'reply': reply}})['id']

    def ask(self, after):
        return self.me.notices({'after': after})

    def baseline(self):
        return self.ask(None)['seq']


class WhatIsNews(Base):
    def test_the_first_question_only_says_where_the_log_is(self):
        mine = self.post(self.me, 'ch:general', 'my question')
        sync(self.me, self.elena)
        self.post(self.elena, 'ch:general', 'old ' + self.handle, mine)
        sync(self.me, self.elena)
        first = self.ask(None)
        self.assertEqual(first['notices'], [])
        self.assertGreater(first['seq'], 0)
        self.assertEqual(self.ask(first['seq']), {'seq': first['seq'], 'notices': []})  # and nothing is news after it

    def test_a_reply_and_a_mention_each_once_and_a_plain_message_not_at_all(self):
        mine = self.post(self.me, 'ch:general', 'my question')
        sync(self.me, self.elena)
        after = self.baseline()
        reply = self.post(self.elena, 'ch:general', 'the answer', mine)
        mention = self.post(self.elena, 'ch:general', 'see this, ' + self.handle)
        self.post(self.elena, 'ch:general', 'something else entirely')
        self.post(self.me, 'ch:general', 'my own words, ' + self.handle)  # one's own message is never news
        sync(self.me, self.elena)
        got = self.ask(after)
        self.assertEqual([(n['id'], n['kind']) for n in got['notices']], [(reply, 'reply'), (mention, 'mention')])
        n = got['notices'][1]
        self.assertEqual((n['ch'], n['author'], n['name'], n['text']), ('ch:general', self.elena_key, 'Elena', 'see this, ' + self.handle))
        self.assertEqual(self.ask(got['seq']), {'seq': got['seq'], 'notices': []})  # each once: the next question starts from `seq`
        self.assertEqual([x['id'] for x in self.ask(after)['notices']], [reply, mention])  # the same position gives the same answer

    def test_a_reply_that_also_names_the_person_is_one_notice(self):
        mine = self.post(self.me, 'ch:general', 'my question')
        sync(self.me, self.elena)
        after = self.baseline()
        both = self.post(self.elena, 'ch:general', 'yes, ' + self.handle, mine)
        sync(self.me, self.elena)
        self.assertEqual([(n['id'], n['kind']) for n in self.ask(after)['notices']], [(both, 'reply')])

    def test_another_persons_handle_and_a_longer_name_are_not_the_person(self):
        sync(self.me, self.elena)
        after = self.baseline()
        self.post(self.elena, 'ch:general', 'hello @Somebody#0000 and @%s#%s' % ('x' + self.me._profile(self.me_key)['name'], '0000'))
        self.post(self.elena, 'ch:general', self.handle + '9')  # the start of a longer tag
        sync(self.me, self.elena)
        self.assertEqual(self.ask(after)['notices'], [])

    def test_a_new_name_makes_the_old_handle_name_nobody(self):
        old = self.handle
        self.post(self.me, 'ch:general', 'hello')
        self.me.op({'kind': 'profile.set', 'body': {'name': 'Renamed', 'color': model.COLORS[1]}})
        new = self.me._handle(self.me_key)
        self.assertNotEqual(old, new)
        sync(self.me, self.elena)
        after = self.baseline()
        self.post(self.elena, 'ch:general', 'to the old one ' + old)
        named = self.post(self.elena, 'ch:general', 'to the new one ' + new)
        sync(self.me, self.elena)
        self.assertEqual([n['id'] for n in self.ask(after)['notices']], [named])


class WhatIsLeftOut(Base):
    def test_a_blocked_pseudonym_a_deleted_message_and_a_channel_it_made(self):
        mine = self.post(self.me, 'ch:general', 'my question')
        sync(self.me, self.elena)
        after = self.baseline()
        gone = self.post(self.elena, 'ch:general', 'gone ' + self.handle, mine)
        self.elena.op({'kind': 'msg.delete', 'body': {'msg': gone}})
        theirs = self.elena.op({'kind': 'channel.create', 'body': {'cat': model.GENERAL, 'name': 'elenas', 'topic': None}})['id']
        hidden = self.post(self.elena, theirs, 'in her channel ' + self.handle)
        shown = self.post(self.elena, 'ch:general', 'plain mention ' + self.handle)
        sync(self.me, self.elena)
        self.me.set_prefs({'blocked': [self.elena_key]})
        self.assertEqual(self.ask(after)['notices'], [])  # blocked: nothing at all
        self.me.set_prefs({'blocked': []})
        got = [n['id'] for n in self.ask(after)['notices']]
        self.assertEqual(got, [hidden, shown])  # the deleted one never; the others once she is not blocked
        self.assertNotIn(gone, got)

    def test_a_message_older_than_a_day_is_not_news_whenever_it_reached_this_copy(self):
        mine = self.post(self.me, 'ch:general', 'my question')
        sync(self.me, self.elena)
        after = self.baseline()
        now = int(time.time() * 1000)
        lamport = self.elena.chat().lamport + 1
        old_id, old_raw = model.make_signed_event('msg.post', bytes.fromhex(self.elena.prefs()['key']), self.elena_key, lamport,
                                                  now - NOTICE_MAX_AGE_MS - 60000, {'ch': 'ch:general', 'text': 'late ' + self.handle, 'reply': None})
        fresh_id, fresh_raw = model.make_signed_event('msg.post', bytes.fromhex(self.elena.prefs()['key']), self.elena_key, lamport + 1,
                                                      now - 1000, {'ch': 'ch:general', 'text': 'fresh ' + self.handle, 'reply': None})
        self.assertEqual(self.me.merge([(old_id, old_raw), (fresh_id, fresh_raw)]), 2)
        self.assertEqual([n['id'] for n in self.ask(after)['notices']], [fresh_id])
        self.assertTrue(mine)

    def test_at_most_twenty_the_newest(self):
        sync(self.me, self.elena)
        after = self.baseline()
        ids = [self.post(self.elena, 'ch:general', 'n%d %s' % (i, self.handle)) for i in range(25)]
        sync(self.me, self.elena)
        got = self.ask(after)
        self.assertEqual([n['id'] for n in got['notices']], ids[-model.MAX['notices']:])
        self.assertEqual(self.ask(got['seq'])['notices'], [])

    def test_a_question_makes_nothing(self):
        mine = self.post(self.me, 'ch:general', 'my question')
        sync(self.me, self.elena)
        after = self.baseline()
        self.post(self.elena, 'ch:general', 'x ' + self.handle, mine)
        sync(self.me, self.elena)
        state, raw = self.me.state(), self.me.prefs_path.read_bytes()
        for _ in range(3):
            self.ask(after)
        again = self.me.state()
        self.assertEqual((again['events'], again['seq']), (state['events'], state['seq']))
        self.assertEqual(self.me.prefs_path.read_bytes(), raw)


class Shape(Base):
    def test_bad_questions_are_refused(self):
        for bad in ({}, {'after': -1}, {'after': True}, {'after': 1.5}, {'after': '3'}, {'after': 2 ** 53}, {'after': None, 'x': 1}, [], None, 5):
            with self.assertRaises(ValueError, msg=str(bad)):
                self.me.notices(bad)

    def test_a_copy_that_never_used_the_chat_gets_no_log_from_the_question(self):
        with tempfile.TemporaryDirectory() as root:
            api = ChatAPI(Path(root) / 'fresh')
            try:
                for after in (None, 0, 7):
                    self.assertEqual(api.notices({'after': after}), {'seq': 0, 'notices': []})
                self.assertFalse(api.db_path.exists() or api.prefs_path.exists())
            finally:
                api.shutdown()

    def test_the_handle_of_the_state_is_the_one_the_question_uses(self):
        state = self.me.state()
        self.assertEqual(self.handle, '@%s#%s' % (state['me']['name'], state['me']['tag']))


class Routes(unittest.TestCase):
    def test_notices_through_http(self):
        from tools.browser_e2e import running_server
        from tools.synthetic_cache import offline_public_sources, seed
        with tempfile.TemporaryDirectory() as root, tempfile.TemporaryDirectory() as other, offline_public_sources():
            seed(root)
            elena = ChatAPI(Path(other) / 'elena')
            with running_server(root) as srv:
                def call(path, body):
                    request = urllib.request.Request(srv.origin + path, data=json.dumps(body).encode(), method='POST',
                                                     headers={'Content-Type': 'application/json', 'Origin': srv.origin, 'X-DesMou-Session': srv.secret})
                    with urllib.request.urlopen(request, timeout=10) as r:
                        return json.loads(r.read())
                try:
                    me = call('/api/chat/state', {})['me']
                    mine = call('/api/chat/op', {'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'my question', 'reply': None}})['id']
                    sync(srv.chat, elena)
                    first = call('/api/chat/notices', {'after': None})
                    self.assertEqual(first['notices'], [])
                    reply = elena.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'the answer', 'reply': mine}})['id']
                    sync(srv.chat, elena)
                    got = call('/api/chat/notices', {'after': first['seq']})
                    self.assertEqual([(n['id'], n['kind']) for n in got['notices']], [(reply, 'reply')])
                    self.assertEqual(call('/api/chat/notices', {'after': got['seq']})['notices'], [])
                    for body in ({}, {'after': -3}, {'after': 'x'}):
                        with self.assertRaises(urllib.error.HTTPError, msg=str(body)) as err:
                            call('/api/chat/notices', body)
                        self.assertEqual(err.exception.code, 400)
                    self.assertTrue(me['author'])
                finally:
                    elena.shutdown()


if __name__ == '__main__':
    unittest.main()
