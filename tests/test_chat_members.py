"""D358 (plan C, step 1: the members' panel, with no change of protocol): `Chat.members`, `ChatAPI.members` and the route
`/api/chat/members`, against the real store and routes, with a second pseudonym, Elena, as a second DesMou copy and a third, Tesla (as in
D347's tests). It says who wrote, by role (a moderator, made by a root: D347) and by the number of messages; it is not a list of who is
online (no event says that), and it reads the fold in memory: no event, no file.
"""
import json
from pathlib import Path
import tempfile
import unittest
import urllib.error
import urllib.request

from desmou.api.chat import ChatAPI
from desmou.community import chat as model
from tests.test_chat_pins import sync


class Base(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.me = ChatAPI(Path(self.temp.name) / 'me')
        self.elena = ChatAPI(Path(self.temp.name) / 'elena')
        self.tesla = ChatAPI(Path(self.temp.name) / 'tesla')
        self.keys = {n: getattr(self, n).prefs()['author'] for n in ('me', 'elena', 'tesla')}
        self.elena.op({'kind': 'profile.set', 'body': {'name': 'Elena', 'color': model.COLORS[0]}})
        self.tesla.op({'kind': 'profile.set', 'body': {'name': 'Tesla', 'color': model.COLORS[2]}})

    def tearDown(self):
        for api in (self.me, self.elena, self.tesla):
            api.shutdown()
        self.temp.cleanup()

    def post(self, api, ch, text):
        return api.op({'kind': 'msg.post', 'body': {'ch': ch, 'text': text, 'reply': None}})['id']

    def who(self, api, ch=None):
        return [m['name'] for m in api.members({'ch': ch})['members']]

    def sync_all(self):
        sync(self.me, self.elena, self.tesla)

    def roots(self, *names):
        for api in (self.me, self.elena, self.tesla):  # before the log is folded: the roots are part of the fold
            api._chat = None
            api.roots = [self.keys[n] for n in names]


class WhoWrote(Base):
    def test_by_the_number_of_messages_then_by_name(self):
        self.post(self.elena, 'ch:general', 'a')
        self.post(self.tesla, 'ch:general', 'b')
        self.post(self.tesla, 'ch:general', 'c')
        self.post(self.me, 'ch:general', 'd')
        self.sync_all()
        got = self.me.members({'ch': None})['members']
        self.assertEqual([(m['name'], m['count'], m['me']) for m in got],
                         [('Tesla', 2, False)] + sorted([('Elena', 1, False), (self.me._profile(self.keys['me'])['name'], 1, True)], key=lambda x: x[0].casefold()))
        self.assertEqual(self.who(self.me, 'ch:general'), self.who(self.elena, 'ch:general'))  # every copy lists the same people

    def test_a_person_has_a_tag_a_colour_and_a_last_message_time(self):
        self.post(self.elena, 'ch:general', 'a')
        self.sync_all()
        elena = [m for m in self.me.members({'ch': None})['members'] if m['name'] == 'Elena'][0]
        self.assertEqual((elena['author'], elena['tag'], elena['color'], elena['mod']), (self.keys['elena'], model.default_profile(self.keys['elena'])['tag'], model.COLORS[0], False))
        self.assertGreater(elena['last_at'], 0)

    def test_the_moderators_come_first(self):
        self.roots('elena')
        self.post(self.me, 'ch:general', 'a')
        self.post(self.me, 'ch:general', 'b')
        self.post(self.tesla, 'ch:general', 'c')
        self.post(self.elena, 'ch:general', 'the root, with one message')
        self.sync_all()
        got = self.me.members({'ch': None})['members']
        self.assertEqual([(m['name'], m['mod']) for m in got][0], ('Elena', True))
        self.assertEqual([m['mod'] for m in got], [True, False, False])
        self.elena.op({'kind': 'role.set', 'body': {'user': self.keys['tesla'], 'role': 'mod', 'on': True}})
        self.sync_all()
        got = self.me.members({'ch': None})['members']
        self.assertEqual([(m['name'], m['mod']) for m in got][:2], [('Elena', True), ('Tesla', True)])  # both moderators with one message each: by name, then the rest
        self.assertEqual(got[-1]['mod'], False)

    def test_a_channel_lists_the_people_who_wrote_in_it(self):
        mine = self.me.op({'kind': 'channel.create', 'body': {'cat': model.GENERAL, 'name': 'projects', 'topic': None}})['id']
        self.sync_all()
        self.post(self.elena, mine, 'in projects')
        self.post(self.tesla, 'ch:general', 'in general')
        self.sync_all()
        self.assertEqual(self.who(self.me, mine), ['Elena'])
        self.assertEqual(self.who(self.me, 'ch:general'), ['Tesla'])
        self.assertEqual(self.who(self.me, 'ch:questions'), [])
        self.assertEqual(self.who(self.me, 'course:101'), [])
        with self.assertRaises(model.Inapplicable):
            self.me.members({'ch': 'ab' * 32})


class WhoIsLeftOut(Base):
    def test_a_blocked_pseudonym_deleted_messages_and_a_channel_it_made(self):
        self.sync_all()
        theirs = self.elena.op({'kind': 'channel.create', 'body': {'cat': model.GENERAL, 'name': 'elenas', 'topic': None}})['id']
        gone = self.post(self.tesla, 'ch:general', 'gone')
        self.post(self.elena, theirs, 'in her channel')
        self.post(self.elena, 'ch:general', 'in general')
        self.sync_all()
        self.tesla.op({'kind': 'msg.delete', 'body': {'msg': gone}})
        self.sync_all()
        self.assertEqual(self.who(self.me), ['Elena'])  # Tesla's only message is gone: nobody to list
        self.me.set_prefs({'blocked': [self.keys['elena']]})
        self.assertEqual(self.who(self.me), [])
        with self.assertRaises(model.Inapplicable):
            self.me.members({'ch': theirs})
        self.me.set_prefs({'blocked': []})
        self.assertEqual(self.who(self.me), ['Elena'])

    def test_a_question_makes_nothing(self):
        self.post(self.me, 'ch:general', 'a')
        events, seq, raw = self.me.state()['events'], self.me.state()['seq'], self.me.prefs_path.read_bytes()
        for _ in range(3):
            self.me.members({'ch': None})
        self.assertEqual((self.me.state()['events'], self.me.state()['seq'], self.me.prefs_path.read_bytes()), (events, seq, raw))


class Shape(Base):
    def test_bad_questions_are_refused(self):
        for bad in ({}, {'ch': 5}, {'ch': 'not a channel'}, {'ch': None, 'x': 1}, [], None, 'ch:general'):
            with self.assertRaises(ValueError, msg=str(bad)):
                self.me.members(bad)

    def test_a_copy_that_never_used_the_chat_gets_no_log_from_the_question(self):
        with tempfile.TemporaryDirectory() as root:
            api = ChatAPI(Path(root) / 'fresh')
            try:
                self.assertEqual(api.members({'ch': None}), {'members': []})
                self.assertFalse(api.db_path.exists() or api.prefs_path.exists())
            finally:
                api.shutdown()


class Routes(unittest.TestCase):
    def test_members_through_http(self):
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
                    self.assertEqual(call('/api/chat/members', {'ch': None}), {'members': []})
                    call('/api/chat/op', {'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'hello', 'reply': None}})
                    elena.op({'kind': 'profile.set', 'body': {'name': 'Elena', 'color': model.COLORS[0]}})
                    elena.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'hi', 'reply': None}})
                    sync(srv.chat, elena)
                    got = call('/api/chat/members', {'ch': 'ch:general'})['members']
                    self.assertEqual(sorted((m['name'] == 'Elena', m['me']) for m in got), [(False, True), (True, False)])
                    for body, code in (({}, 400), ({'ch': 7}, 400), ({'ch': 'ab' * 32}, 409)):
                        with self.assertRaises(urllib.error.HTTPError, msg=str(body)) as err:
                            call('/api/chat/members', body)
                        self.assertEqual(err.exception.code, code)
                finally:
                    elena.shutdown()


if __name__ == '__main__':
    unittest.main()
