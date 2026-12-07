"""D356 (plan C, step 1: the search in the chat, with no change of protocol): `Chat.search`, `ChatAPI.search` and the route
`/api/chat/search`, against the real store and routes, with a second pseudonym, Elena, as a second DesMou copy whose signed
events reach the first as a transport carries them (as in D347's tests). The search reads the fold in memory: it makes no
event and writes no file, and what the person may not see (a deleted message, a blocked pseudonym, a channel it made) is not
found.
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
        self.me_key, self.elena_key = self.me.prefs()['author'], self.elena.prefs()['author']
        # The search also reads the author's name, and a new pseudonym is a random scientist's (desmou.community.chat.NAMES, Laplace among them): fixed
        # names keep a message by Laplace from being found by «laplace» in the test of words (a 1 in 30 failure of the first CI run of D376).
        self.me.op({'kind': 'profile.set', 'body': {'name': 'Tester', 'color': model.COLORS[1]}})
        self.elena.op({'kind': 'profile.set', 'body': {'name': 'Partner', 'color': model.COLORS[2]}})

    def tearDown(self):
        self.me.shutdown()
        self.elena.shutdown()
        self.temp.cleanup()

    def post(self, api, ch, text, reply=None):
        return api.op({'kind': 'msg.post', 'body': {'ch': ch, 'text': text, 'reply': reply}})['id']

    def find(self, api, q, ch=None, limit=50):
        return api.search({'q': q, 'ch': ch, 'limit': limit})

    def texts(self, api, q, ch=None, limit=50):
        return [m['text'] for m in self.find(api, q, ch, limit)['messages']]


class WhatIsFound(Base):
    def test_accents_case_and_the_final_sigma_do_not_matter(self):
        self.post(self.me, 'ch:general', 'Η ΟΛΟΚΛΗΡΩΣΗ κατά μέρη είναι εύκολη')
        self.post(self.me, 'ch:general', 'Résumé of the Fourier transform')
        self.post(self.me, 'ch:general', 'ΑΣΤΕΡΟΣ και αστερος')
        for q in ('ολοκληρωση', 'ΟΛΟΚΛΉΡΩΣΗ', 'ολοκληρωσή ΜΕΡΗ'):
            self.assertEqual(self.texts(self.me, q), ['Η ΟΛΟΚΛΗΡΩΣΗ κατά μέρη είναι εύκολη'], q)
        self.assertEqual(self.texts(self.me, 'resume'), ['Résumé of the Fourier transform'])
        self.assertEqual(len(self.texts(self.me, 'αστερος')), 1)  # one message holds both spellings of the word
        self.assertEqual(self.texts(self.me, 'Αστεροσ'), ['ΑΣΤΕΡΟΣ και αστερος'])  # the word's final ς and a typed σ are one letter

    def test_every_word_must_be_there_in_any_order_and_a_part_of_a_word_is_enough(self):
        self.post(self.me, 'ch:general', 'laplace transform of a step')
        self.post(self.me, 'ch:general', 'the step response')
        self.assertEqual(self.texts(self.me, 'step laplace'), ['laplace transform of a step'])
        self.assertEqual(len(self.texts(self.me, 'step')), 2)
        self.assertEqual(self.texts(self.me, 'lapl trans'), ['laplace transform of a step'])
        self.assertEqual(self.texts(self.me, 'step nothingelse'), [])

    def test_newest_first_the_limit_and_more(self):
        for i in range(5):
            self.post(self.me, 'ch:general', 'note %d' % i)
        got = self.find(self.me, 'note', limit=3)
        self.assertEqual([m['text'] for m in got['messages']], ['note 4', 'note 3', 'note 2'])
        self.assertTrue(got['more'])
        got = self.find(self.me, 'note', limit=5)
        self.assertEqual((len(got['messages']), got['more']), (5, False))

    def test_the_channel_is_in_every_result_and_a_channel_limits_the_search(self):
        mine = self.me.op({'kind': 'channel.create', 'body': {'cat': model.GENERAL, 'name': 'projects', 'topic': None}})['id']
        a, b = self.post(self.me, 'ch:general', 'circuits in general'), self.post(self.me, mine, 'circuits in projects')
        self.post(self.me, 'course:101', 'circuits in the course')
        every = {m['id']: m['ch'] for m in self.find(self.me, 'circuits')['messages']}
        self.assertEqual((every[a], every[b]), ('ch:general', mine))
        self.assertEqual(len(every), 3)
        self.assertEqual(self.texts(self.me, 'circuits', mine), ['circuits in projects'])
        self.assertEqual(self.texts(self.me, 'circuits', 'course:101'), ['circuits in the course'])
        self.assertEqual(self.texts(self.me, 'circuits', 'exam:101:2024:winter-degree'), [])  # a thread that nobody wrote in yet
        with self.assertRaises(model.Inapplicable):
            self.find(self.me, 'circuits', 'ab' * 32)  # no such channel

    def test_a_result_is_the_message_as_the_page_shows_it(self):
        first = self.post(self.me, 'ch:general', 'the question')
        reply = self.post(self.me, 'ch:general', 'the answer', first)
        self.me.op({'kind': 'msg.react', 'body': {'msg': reply, 'emoji': '👍', 'on': True}})
        hit = self.find(self.me, 'answer')['messages'][0]
        page = [m for m in self.me.messages({'ch': 'ch:general', 'before': None, 'limit': 50})['messages'] if m['id'] == reply][0]
        self.assertEqual({k: v for k, v in hit.items() if k != 'ch'}, page)
        self.assertEqual(hit['reply']['id'], first)
        self.assertEqual(hit['reactions'][0]['emoji'], '👍')


class WhatIsLeftOut(Base):
    def test_an_edit_changes_what_is_found_and_a_deleted_message_is_not_found(self):
        keep, gone = self.post(self.me, 'ch:general', 'about integrals'), self.post(self.me, 'ch:general', 'secret integrals')
        self.me.op({'kind': 'msg.edit', 'body': {'msg': keep, 'text': 'about derivatives'}})
        self.me.op({'kind': 'msg.delete', 'body': {'msg': gone}})
        self.assertEqual(self.texts(self.me, 'integrals'), [])
        self.assertEqual(self.texts(self.me, 'derivatives'), ['about derivatives'])

    def test_a_blocked_pseudonym_and_a_channel_it_made_are_not_found(self):
        sync(self.me, self.elena)
        theirs = self.elena.op({'kind': 'channel.create', 'body': {'cat': model.GENERAL, 'name': 'elenas', 'topic': None}})['id']
        self.post(self.elena, 'ch:general', 'hello from Elena about filters')
        self.post(self.elena, theirs, 'filters in her channel')
        self.post(self.me, 'ch:general', 'my own filters')
        sync(self.me, self.elena)
        self.assertEqual(len(self.texts(self.me, 'filters')), 3)
        self.me.set_prefs({'blocked': [self.elena_key]})
        self.assertEqual(self.texts(self.me, 'filters'), ['my own filters'])
        with self.assertRaises(model.Inapplicable):
            self.find(self.me, 'filters', theirs)
        self.me.set_prefs({'blocked': []})
        self.assertEqual(len(self.texts(self.me, 'filters')), 3)

    def test_a_deleted_channel_is_not_searched(self):
        mine = self.me.op({'kind': 'channel.create', 'body': {'cat': model.GENERAL, 'name': 'temporary', 'topic': None}})['id']
        self.post(self.me, mine, 'transient words')
        self.assertEqual(len(self.texts(self.me, 'transient')), 1)
        self.me.op({'kind': 'channel.delete', 'body': {'ch': mine}})
        self.assertEqual(self.texts(self.me, 'transient'), [])


class WithElena(Base):
    def test_what_elena_wrote_is_found_by_the_text_and_by_her_name(self):
        self.elena.op({'kind': 'profile.set', 'body': {'name': 'Elena', 'color': model.COLORS[0]}})
        self.post(self.elena, 'ch:general', 'the Nyquist criterion, step by step')
        self.post(self.me, 'ch:general', 'thanks, the Nyquist criterion was missing')
        sync(self.me, self.elena)
        both = self.find(self.me, 'nyquist')['messages']
        self.assertEqual({m['author'] for m in both}, {self.me_key, self.elena_key})
        by_name = self.find(self.me, 'elena')['messages']  # her pseudonym is a word the search knows (Discord's «from:»)
        self.assertEqual([m['author'] for m in by_name], [self.elena_key])
        self.assertEqual([m['author'] for m in self.find(self.me, 'elena nyquist')['messages']], [self.elena_key])
        self.assertEqual(self.find(self.me, 'elena missing')['messages'], [])
        self.assertEqual(self.find(self.elena, 'missing')['messages'][0]['author'], self.me_key)  # and the other way

    def test_a_search_makes_nothing(self):
        self.post(self.me, 'ch:general', 'something to look for')
        events, seq, prefs = self.me.state()['events'], self.me.state()['seq'], dict(self.me.prefs())
        raw = self.me.prefs_path.read_bytes()
        for _ in range(3):
            self.find(self.me, 'look')
        state = self.me.state()
        self.assertEqual((state['events'], state['seq']), (events, seq))
        self.assertEqual((dict(self.me.prefs()), self.me.prefs_path.read_bytes()), (prefs, raw))


class ACopyThatNeverUsedTheChat(unittest.TestCase):
    def test_a_search_gives_it_no_log_and_no_pseudonym(self):
        with tempfile.TemporaryDirectory() as root:
            api = ChatAPI(Path(root) / 'fresh')
            try:
                self.assertEqual(api.search({'q': 'anything', 'ch': None, 'limit': 5}), {'messages': [], 'more': False})
                self.assertFalse(api.db_path.exists() or api.prefs_path.exists())
                with self.assertRaises(ValueError):  # the shape is checked before anything else
                    api.search({'q': '', 'ch': None, 'limit': 5})
                api.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'now it exists', 'reply': None}})
                self.assertEqual(len(api.search({'q': 'exists', 'ch': None, 'limit': 5})['messages']), 1)
            finally:
                api.shutdown()


class Shape(Base):
    def test_bad_requests_are_refused(self):
        self.post(self.me, 'ch:general', 'hello')
        good = {'q': 'hello', 'ch': None, 'limit': 10}
        self.assertEqual(len(self.me.search(good)['messages']), 1)
        for bad in ({}, {'q': 'hello'}, {**good, 'x': 1}, {**good, 'q': ''}, {**good, 'q': '   '}, {**good, 'q': 5}, {**good, 'q': None},
                    {**good, 'q': 'x' * (model.MAX['search_query'] + 1)}, {**good, 'ch': 5}, {**good, 'ch': 'not a channel'},
                    {**good, 'limit': 0}, {**good, 'limit': model.MAX['search_results'] + 1}, {**good, 'limit': True}, {**good, 'limit': 1.5},
                    {**good, 'limit': '10'}, [], None, 'hello'):
            with self.assertRaises(ValueError, msg=str(bad)[:50]):
                self.me.search(bad)

    def test_the_words_are_folded_once_and_at_most_eight(self):
        self.assertEqual(model.search_terms('  Ολοκλήρωση  ΟΛΟΚΛΗΡΩΣΗ  step '), ['ολοκληρωση', 'step'])
        self.assertEqual(len(model.search_terms(' '.join('w%d' % i for i in range(20)))), model.MAX['search_terms'])
        self.assertEqual(model.search_terms('   '), [])
        self.assertEqual(model.search_terms(7), [])
        self.assertEqual(model.fold_text('ΆέήίόύώΪϊΐ'), 'αεηιουωιιι')


class Routes(unittest.TestCase):
    """The route, with the session header and DesMou's own Origin like every private route."""

    def test_search_through_http(self):
        from tools.browser_e2e import running_server
        from tools.synthetic_cache import offline_public_sources, seed
        with tempfile.TemporaryDirectory() as root, offline_public_sources():
            seed(root)
            with running_server(root) as srv:
                def call(path, body):
                    request = urllib.request.Request(srv.origin + path, data=json.dumps(body).encode(), method='POST',
                                                     headers={'Content-Type': 'application/json', 'Origin': srv.origin, 'X-DesMou-Session': srv.secret})
                    with urllib.request.urlopen(request, timeout=10) as r:
                        return json.loads(r.read())
                made = call('/api/chat/op', {'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'Η ολοκλήρωση κατά παράγοντες', 'reply': None}})
                events = call('/api/chat/state', {})['events']
                got = call('/api/chat/search', {'q': 'ΟΛΟΚΛΗΡΩΣΗ', 'ch': None, 'limit': 20})
                self.assertEqual([(m['id'], m['ch']) for m in got['messages']], [(made['id'], 'ch:general')])
                self.assertFalse(got['more'])
                self.assertEqual(call('/api/chat/search', {'q': 'δεν υπάρχει', 'ch': None, 'limit': 20}), {'messages': [], 'more': False})
                self.assertEqual(call('/api/chat/state', {})['events'], events)
                for body, code in (({'q': 'x'}, 400), ({'q': ' ', 'ch': None, 'limit': 5}, 400), ({'q': 'x', 'ch': None, 'limit': 0}, 400),
                                   ({'q': 'x', 'ch': 'ab' * 32, 'limit': 5}, 409)):
                    with self.assertRaises(urllib.error.HTTPError, msg=str(body)) as err:
                        call('/api/chat/search', body)
                    self.assertEqual(err.exception.code, code, body)
                request = urllib.request.Request(srv.origin + '/api/chat/search', data=b'{"q":"x","ch":null,"limit":5}', method='POST',
                                                 headers={'Content-Type': 'application/json', 'Origin': 'http://evil.example', 'X-DesMou-Session': srv.secret})
                with self.assertRaises(urllib.error.HTTPError) as err:  # another Origin: refused like every private route
                    urllib.request.urlopen(request, timeout=10)
                self.assertIn(err.exception.code, (400, 403))


if __name__ == '__main__':
    unittest.main()
