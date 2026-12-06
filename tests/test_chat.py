"""USER D186: the DesMou chat (Discord-like categories and channels), its log and HTTP routes.

Local only: no network code exists to test (S004 P2). A second author is simulated by writing
signed-less events of another key straight into the log, as a later transport would.
"""
import hashlib
import http.client
import json
import random
import sqlite3
from contextlib import closing
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from desmou.api.chat import ChatAPI
from desmou.api.server import Server
from desmou.community import chat as model

ME, OTHER = 'a' * 32, 'b' * 32


def ev(kind, body, author=ME, lamport=1, at=1000):
    eid, raw = model.make_event(kind, author, lamport, at, body)
    return eid, model.parse(eid, raw)


class Model(unittest.TestCase):
    def test_genesis(self):
        """D185: a general category with three rooms exists without any event."""
        s = model.Chat().structure()
        self.assertEqual([c['id'] for c in s['categories']], ['cat:general'])
        self.assertEqual([(c['id'], c['key']) for c in s['channels']], [('ch:general', 'general'), ('ch:questions', 'questions'), ('ch:offtopic', 'offtopic')])
        self.assertEqual(s['courses'], [])

    def test_event_id_is_the_hash_of_canonical_bytes(self):
        eid, raw = model.make_event('msg.post', ME, 1, 5, {'ch': 'ch:general', 'text': 'Γεια', 'reply': None})
        self.assertEqual(eid, hashlib.sha256(raw).hexdigest())
        self.assertEqual(model.parse(eid, raw)['body']['text'], 'Γεια')
        self.assertIsNone(model.parse(eid, raw.replace('Γεια'.encode(), 'Αντίο'.encode())))  # tampered
        self.assertIsNone(model.parse(eid, b' ' + raw))
        spaced = json.dumps(json.loads(raw), ensure_ascii=False).encode()  # same event, not canonical
        self.assertIsNone(model.parse(hashlib.sha256(spaced).hexdigest(), spaced))

    def test_invalid_bodies(self):
        bad = [('msg.post', {'ch': 'ch:general', 'text': '', 'reply': None}), ('msg.post', {'ch': 'ch:general', 'text': '   ', 'reply': None}),
               ('msg.post', {'ch': 'ch:general', 'text': 'x' * 4001, 'reply': None}), ('msg.post', {'ch': 'ch:general', 'text': 'a\x00b', 'reply': None}),
               ('msg.post', {'ch': 'ch:nope', 'text': 'x', 'reply': None}), ('msg.post', {'ch': 'ch:general', 'text': 'x'}),
               ('msg.post', {'ch': 'ch:general', 'text': 'x', 'reply': None, 'extra': 1}),
               ('channel.create', {'cat': 'cat:general', 'name': 'Κεφαλαία', 'topic': None}), ('channel.create', {'cat': 'cat:general', 'name': 'a--b', 'topic': None}),
               ('channel.create', {'cat': 'cat:general', 'name': '-a', 'topic': None}), ('channel.create', {'cat': 'cat:general', 'name': 'a b', 'topic': None}),
               ('channel.create', {'cat': 'cat:general', 'name': 'x' * 51, 'topic': None}), ('channel.create', {'cat': 'sem:1', 'name': 'x', 'topic': None}),
               ('channel.create', {'cat': 'cat:general', 'name': 'x', 'topic': 't' * 301}), ('channel.rename', {'ch': 'course:3008', 'name': 'x'}),
               ('channel.delete', {'ch': 'course:3008'}), ('channel.move', {'ch': 'course:1', 'cat': 'cat:general', 'before': None}),
               ('category.create', {'name': 'a\nb'}), ('category.create', {'name': 'x' * 41}), ('msg.react', {'msg': 'f' * 64, 'emoji': '💩', 'on': True}),
               ('msg.react', {'msg': 'f' * 64, 'emoji': '👍', 'on': 1}), ('profile.set', {'name': 'x', 'color': '#000000'}),
               ('profile.set', {'name': 'x' * 33, 'color': model.COLORS[0]}), ('msg.edit', {'msg': 'short', 'text': 'x'}), ('nope', {})]
        for kind, body in bad:
            with self.assertRaises(ValueError, msg=repr((kind, body))[:120]):
                model.validate_body(kind, body)
        for name in ('γενικά', 'σήματα-και-συστήματα', 'lab_2', 'θέμα-3', '2025'):
            self.assertTrue(model.channel_name(name), name)
        with self.assertRaises(ValueError):
            model.make_event('msg.post', 'A' * 32, 1, 1, {'ch': 'ch:general', 'text': 'x', 'reply': None})  # author key: lower hex

    def test_structure_operations(self):
        c = model.Chat()
        cat, e = ev('category.create', {'name': 'Εργαστήρια'}, lamport=1)
        c.apply(cat, e)
        cat2, e = ev('category.create', {'name': 'Ομάδες'}, lamport=2)
        c.apply(cat2, e)
        ch, e = ev('channel.create', {'cat': cat, 'name': 'λογικά-κυκλώματα', 'topic': 'Εργαστήριο'}, lamport=3)
        c.apply(ch, e)
        ch2, e = ev('channel.create', {'cat': 'cat:general', 'name': 'ομάδα', 'topic': None}, lamport=4)
        c.apply(ch2, e)
        c.apply(*ev('channel.move', {'ch': ch2, 'cat': cat, 'before': ch}, lamport=5))
        c.apply(*ev('category.move', {'cat': cat2, 'before': cat}, lamport=6))
        c.apply(*ev('channel.rename', {'ch': ch2, 'name': 'απορίες'}, lamport=7))
        c.apply(*ev('channel.topic', {'ch': ch2, 'topic': 'Αριθμητική'}, lamport=8))
        s = c.structure(ME)
        self.assertEqual([x['id'] for x in s['categories']], ['cat:general', cat2, cat])
        self.assertEqual([x['mine'] for x in s['categories']], [False, True, True])
        self.assertEqual([(x['id'], x['cat']) for x in s['channels']], [('ch:general', 'cat:general'), ('ch:questions', 'cat:general'), ('ch:offtopic', 'cat:general'), (ch2, cat), (ch, cat)])
        self.assertEqual([x['mine'] for x in s['channels']], [False, False, False, True, True])
        self.assertEqual((s['channels'][3]['name'], s['channels'][3]['topic']), ('απορίες', 'Αριθμητική'))
        self.assertEqual(s['courses'], [])
        self.assertEqual(c.owned(ME), {'channels': 2, 'categories': 2})
        # Deleting a category moves its channels to the end of the general category.
        c.apply(*ev('category.delete', {'cat': cat}, lamport=9))
        self.assertEqual([(x['id'], x['cat']) for x in c.structure()['channels']][-2:], [(ch2, 'cat:general'), (ch, 'cat:general')])
        # What does not apply is refused before anything changes. Genesis and course channels and
        # the general category have no creator, so nobody renames, describes, moves or deletes them (D211).
        for kind, body in [('channel.delete', {'ch': 'ch:general'}), ('category.delete', {'cat': 'cat:general'}), ('category.move', {'cat': 'cat:general', 'before': None}),
                           ('category.move', {'cat': cat2, 'before': 'cat:general'}), ('channel.create', {'cat': cat, 'name': 'x', 'topic': None}),
                           ('channel.move', {'ch': ch, 'cat': 'cat:general', 'before': 'f' * 64}), ('category.rename', {'cat': cat, 'name': 'x'}),
                           ('channel.rename', {'ch': 'ch:questions', 'name': 'απορίες'}), ('channel.topic', {'ch': 'ch:questions', 'topic': 'x'}),
                           ('channel.move', {'ch': 'ch:offtopic', 'cat': cat2, 'before': None}), ('channel.delete', {'ch': 'ch:offtopic'}),
                           ('channel.topic', {'ch': 'course:3008', 'topic': 'Αριθμητική'}), ('category.rename', {'cat': 'cat:general', 'name': 'x'})]:
            before = json.dumps([c.structure(ME), c.owned(ME)], sort_keys=True)
            with self.assertRaises(model.Inapplicable, msg=kind):
                c.apply(*ev(kind, body, lamport=10))
            self.assertEqual(json.dumps([c.structure(ME), c.owned(ME)], sort_keys=True), before, kind)
        c.apply(*ev('channel.delete', {'ch': ch}, lamport=11))
        self.assertNotIn(ch, [x['id'] for x in c.structure()['channels']])
        with self.assertRaises(model.Inapplicable):
            c.apply(*ev('msg.post', {'ch': ch, 'text': 'x', 'reply': None}, lamport=12))

    def test_messages_and_permissions(self):
        c = model.Chat()
        m1, e = ev('msg.post', {'ch': 'ch:general', 'text': 'Πρώτο', 'reply': None}, lamport=1)
        c.apply(m1, e, seq=1)
        m2, e = ev('msg.post', {'ch': 'ch:general', 'text': 'Απάντηση', 'reply': m1}, author=OTHER, lamport=2)
        c.apply(m2, e, seq=2)
        c.apply(*ev('msg.react', {'msg': m1, 'emoji': '👍', 'on': True}, author=OTHER, lamport=3), seq=3)
        c.apply(*ev('msg.react', {'msg': m1, 'emoji': '👍', 'on': True}, lamport=4), seq=4)
        c.apply(*ev('msg.react', {'msg': m1, 'emoji': '🎉', 'on': True}, lamport=5), seq=5)
        c.apply(*ev('msg.react', {'msg': m1, 'emoji': '🎉', 'on': False}, lamport=6), seq=6)
        c.apply(*ev('msg.edit', {'msg': m1, 'text': 'Πρώτο (διόρθωση)'}, lamport=7, at=2000), seq=7)
        page = c.page('ch:general')
        self.assertEqual([(m['id'], m['text'], m['edited']) for m in page['messages']], [(m1, 'Πρώτο (διόρθωση)', 2000), (m2, 'Απάντηση', None)])
        self.assertEqual(page['messages'][0]['reactions'], [{'emoji': '👍', 'by': [OTHER, ME]}])
        self.assertEqual(page['messages'][1]['reply'], {'id': m1, 'author': ME, 'text': 'Πρώτο (διόρθωση)', 'deleted': False})
        # Only the author edits or deletes (moderation is a later design, DESMOU_CHAT.md).
        for kind, body in [('msg.edit', {'msg': m2, 'text': 'x'}), ('msg.delete', {'msg': m2})]:
            with self.assertRaises(model.Inapplicable):
                c.apply(*ev(kind, body, lamport=8))
        # A reply must be to a message of the same channel.
        with self.assertRaises(model.Inapplicable):
            c.apply(*ev('msg.post', {'ch': 'ch:offtopic', 'text': 'x', 'reply': m1}, lamport=8))
        # Unread: the other author's messages after the last read one.
        self.assertEqual(c.stats(ME, {})['ch:general']['unread'], 1)
        self.assertEqual(c.stats(ME, {'ch:general': 2})['ch:general']['unread'], 0)
        c.apply(*ev('msg.delete', {'msg': m1}, lamport=9), seq=9)
        page = c.page('ch:general')
        self.assertEqual([m['id'] for m in page['messages']], [m2])
        self.assertTrue(page['messages'][0]['reply']['deleted'])
        self.assertEqual(page['messages'][0]['reply']['text'], '')
        # A course channel exists before its first message and is not created by reading it.
        self.assertEqual(c.page('course:3008'), {'messages': [], 'more': False, 'pins': []})
        self.assertEqual(c.structure()['courses'], [])
        with self.assertRaises(model.Inapplicable):
            c.page('f' * 64)

    def test_pages(self):
        c = model.Chat()
        ids = []
        for i in range(130):
            eid, e = ev('msg.post', {'ch': 'ch:general', 'text': 'μήνυμα %d' % i, 'reply': None}, lamport=i + 1)
            c.apply(eid, e, seq=i + 1)
            ids.append(eid)
        last = c.page('ch:general', None, 50)
        self.assertEqual(([m['id'] for m in last['messages']], last['more']), (ids[80:], True))
        older = c.page('ch:general', ids[80], 50)
        self.assertEqual(([m['id'] for m in older['messages']], older['more']), (ids[30:80], True))
        first = c.page('ch:general', ids[30], 50)
        self.assertEqual(([m['id'] for m in first['messages']], first['more']), (ids[:30], False))

    def test_replicas_converge_whatever_the_arrival_order(self):
        """D184: every copy folds the same events to the same state (order by lamport, author, id)."""
        events = []
        cat, e = ev('category.create', {'name': 'Ομάδες'}, lamport=1)
        events.append((cat, e))
        ch, e = ev('channel.create', {'cat': cat, 'name': 'ομάδα-α', 'topic': None}, author=OTHER, lamport=2)
        events.append((ch, e))
        m, e = ev('msg.post', {'ch': ch, 'text': 'Γεια', 'reply': None}, lamport=3)
        events.append((m, e))
        # Concurrent: OTHER deletes the channel while ME answers in it (same lamport, different authors).
        events.append(ev('channel.delete', {'ch': ch}, author=OTHER, lamport=4))
        events.append(ev('msg.post', {'ch': ch, 'text': 'Απάντηση', 'reply': m}, lamport=4))
        events.append(ev('channel.move', {'ch': 'ch:questions', 'cat': cat, 'before': None}, author=OTHER, lamport=5))
        events.append(ev('msg.react', {'msg': m, 'emoji': '👀', 'on': True}, author=OTHER, lamport=6))
        results = set()
        for seed in range(20):
            shuffled = events[:]
            random.Random(seed).shuffle(shuffled)
            c = model.Chat()
            for eid, e in sorted(shuffled, key=lambda x: model.order_key(*x)):
                try:
                    c.apply(eid, e)
                except model.Inapplicable:
                    pass
            results.add(json.dumps([c.structure(), {k: [(x['id'], x['text'], x['deleted']) for x in v] for k, v in c.messages.items()}], sort_keys=True))
        self.assertEqual(len(results), 1)

    def test_default_pseudonym(self):
        p = model.default_profile('0123456789abcdef0123456789abcdef')
        self.assertIn(p['name'], model.NAMES)
        self.assertIn(p['color'], model.COLORS)
        self.assertRegex(p['tag'], r'^[0-9]{4}$')
        self.assertEqual(p, model.default_profile('0123456789abcdef0123456789abcdef'))


class Threads(unittest.TestCase):
    """D340 (D6): a thread per exam session is a channel named by its anchor, made by its first message."""
    T, U = 'exam:3008:2025:winter-degree', 'exam:3008:2024:resit'

    def test_the_grammar(self):
        corpus = json.loads((Path(__file__).resolve().parents[1] / 'fixtures' / 'thread_ids.json').read_text(encoding='utf-8'))  # the client reads the same list
        for ch in corpus['valid']:
            self.assertTrue(model.channel_id(ch) and model.implicit_channel(ch), ch)
            self.assertLessEqual(len(ch), 47)  # the relay's own bound is 80 (relay/desmou-chat/src/chat.js)
            model.validate_body('msg.post', {'ch': ch, 'text': 'x', 'reply': None})
        for ch in corpus['invalid']:
            self.assertFalse(model.THREAD_CHANNEL.fullmatch(ch), repr(ch))
            self.assertFalse(model.channel_id(ch) and ch.startswith('exam'), repr(ch))
            if ch.startswith('exam'):
                with self.assertRaises(ValueError):
                    model.validate_body('msg.post', {'ch': ch, 'text': 'x', 'reply': None})
        for a in corpus['anchors']:
            self.assertEqual(model.thread_channel(a['course'], a['year'], a['period']), a['id'], a)
        for kind, body in [('channel.rename', {'ch': self.T, 'name': 'x'}), ('channel.delete', {'ch': self.T}),
                           ('channel.move', {'ch': self.T, 'cat': 'cat:general', 'before': None})]:
            with self.assertRaises(ValueError):  # a thread is named by its exam session; channel.topic is refused by the fold (no creator)
                model.validate_body(kind, body)

    def test_it_exists_with_its_first_message_and_belongs_to_nobody(self):
        c = model.Chat()
        self.assertEqual(c.page(self.T), {'messages': [], 'more': False, 'pins': []})  # reading creates nothing
        self.assertEqual((c.threads(c.stats(ME, {})), self.T in c.channels), ([], False))
        m1, e = ev('msg.post', {'ch': self.T, 'text': 'Θέμα 2;', 'reply': None}, lamport=1, at=5000)
        c.apply(m1, e, seq=1)
        m2, e = ev('msg.post', {'ch': self.T, 'text': 'Με Fourier.', 'reply': m1}, author=OTHER, lamport=2, at=6000)
        c.apply(m2, e, seq=2)
        c.apply(*ev('msg.react', {'msg': m1, 'emoji': '👀', 'on': True}, author=OTHER, lamport=3), seq=3)
        c.apply(*ev('msg.edit', {'msg': m1, 'text': 'Θέμα 2; (διόρθωση)'}, lamport=4), seq=4)
        self.assertEqual([m['text'] for m in c.page(self.T)['messages']], ['Θέμα 2; (διόρθωση)', 'Με Fourier.'])
        self.assertEqual(c.page(self.T)['messages'][1]['reply']['id'], m1)
        self.assertEqual(c.page(self.T)['messages'][0]['reactions'], [{'emoji': '👀', 'by': [OTHER]}])
        thread = c.channels[self.T]
        self.assertEqual((thread['kind'], thread['by'], thread['cat'], thread['course'], thread['year'], thread['period']),
                         ('thread', None, None, 'course:3008', 2025, 'winter-degree'))
        # Nobody renames, describes, moves or deletes it, and only the author edits a message.
        for kind, body in [('channel.topic', {'ch': self.T, 'topic': 'x'}), ('msg.edit', {'msg': m2, 'text': 'x'}), ('msg.delete', {'msg': m2})]:
            with self.assertRaises(model.Inapplicable):
                c.apply(*ev(kind, body, lamport=9))
        # Not a channel of the sidebar, not a course channel, not counted among the person's channels.
        s = c.structure()
        self.assertNotIn(self.T, [x['id'] for x in s['channels']])
        self.assertEqual(s['courses'], [])
        self.assertEqual(c.owned(ME), {'channels': 0, 'categories': 0})
        stats = c.stats(ME, {})
        self.assertEqual((stats[self.T]['count'], stats[self.T]['unread'], stats[self.T]['last_at']), (2, 1, 6000))
        self.assertEqual(c.threads(stats), [{'id': self.T, 'course': 'course:3008', 'year': 2025, 'period': 'winter-degree', **stats[self.T]}])

    def test_a_reply_does_not_cross_a_thread(self):
        c = model.Chat()
        a, e = ev('msg.post', {'ch': self.T, 'text': 'α', 'reply': None}, lamport=1)
        c.apply(a, e, seq=1)
        g, e = ev('msg.post', {'ch': 'course:3008', 'text': 'γ', 'reply': None}, lamport=2)
        c.apply(g, e, seq=2)
        for ch, reply in [('course:3008', a), (self.U, a), (self.T, g)]:
            with self.assertRaises(model.Inapplicable):
                c.apply(*ev('msg.post', {'ch': ch, 'text': 'x', 'reply': reply}, lamport=3), seq=3)
        self.assertEqual(sorted(c.stats(ME, {})), ['course:3008', self.T])  # nothing was left behind by the refused replies
        self.assertEqual([t['id'] for t in c.threads(c.stats(ME, {}))], [self.T])

    def test_the_threads_list_is_ordered_and_counts_live_messages(self):
        c = model.Chat()
        posts = [('exam:3008:2024:resit', 1), ('exam:3008:2025:winter', 2), ('exam:3008:2025:spring', 3), ('exam:1001:2025:winter', 4)]
        ids = {}
        for ch, i in posts:
            ids[ch], e = ev('msg.post', {'ch': ch, 'text': 'μήνυμα', 'reply': None}, lamport=i)
            c.apply(ids[ch], e, seq=i)
        c.apply(*ev('msg.delete', {'msg': ids['exam:3008:2024:resit']}, lamport=5), seq=5)  # its only message is gone: no thread to show
        listed = c.threads(c.stats(ME, {}))
        self.assertEqual([t['id'] for t in listed], ['exam:1001:2025:winter', 'exam:3008:2025:spring', 'exam:3008:2025:winter'])
        self.assertEqual([t['count'] for t in listed], [1, 1, 1])
        c.hidden.add(OTHER)  # a blocked pseudonym's thread messages are hidden as anywhere
        c.apply(*ev('msg.post', {'ch': 'exam:7:2020:winter', 'text': 'x', 'reply': None}, author=OTHER, lamport=6), seq=6)
        self.assertNotIn('exam:7:2020:winter', [t['id'] for t in c.threads(c.stats(ME, {}))])

    def test_replicas_converge_with_threads(self):
        events = []
        a, e = ev('msg.post', {'ch': self.T, 'text': 'α', 'reply': None}, lamport=1)
        events.append((a, e))
        events.append(ev('msg.post', {'ch': self.T, 'text': 'β', 'reply': a}, author=OTHER, lamport=2))
        events.append(ev('msg.post', {'ch': self.U, 'text': 'γ', 'reply': None}, author=OTHER, lamport=2))
        events.append(ev('msg.react', {'msg': a, 'emoji': '✅', 'on': True}, author=OTHER, lamport=3))
        events.append(ev('msg.delete', {'msg': a}, lamport=4))
        results = set()
        for seed in range(20):
            shuffled = events[:]
            random.Random(seed).shuffle(shuffled)
            c = model.Chat()
            for eid, e in sorted(shuffled, key=lambda x: model.order_key(*x)):
                try:
                    c.apply(eid, e)
                except model.Inapplicable:
                    pass
            results.add(json.dumps([c.structure(), c.stats(None, {}), c.threads(c.stats(None, {}))], sort_keys=True))
        self.assertEqual(len(results), 1)

    def test_a_log_from_before_threads_folds_to_the_same_state(self):
        """Nothing a copy had stored changes meaning: a log with no thread event has no thread, and a
        thread event is invalid for the shape rules of a copy that predates the grammar."""
        c = model.Chat()
        for i, ch in enumerate(['ch:general', 'course:3008', 'ch:questions']):
            c.apply(*ev('msg.post', {'ch': ch, 'text': 'μήνυμα', 'reply': None}, lamport=i + 1), seq=i + 1)
        self.assertEqual(c.threads(c.stats(ME, {})), [])
        self.assertEqual(sorted(c.stats(ME, {})), ['ch:general', 'ch:questions', 'course:3008'])
        old = model.THREAD_CHANNEL
        try:
            model.THREAD_CHANNEL = type('Never', (), {'fullmatch': staticmethod(lambda value: None)})()  # a copy that does not know the shape
            event = {'v': 1, 'kind': 'msg.post', 'author': ME, 'lamport': 1, 'at': 1, 'body': {'ch': self.T, 'text': 'x', 'reply': None}}
            raw = model.canonical(event)
            self.assertIsNone(model.parse(hashlib.sha256(raw).hexdigest(), raw))  # dropped: damaged rows are skipped, never trusted
        finally:
            model.THREAD_CHANNEL = old
        self.assertIsNotNone(model.parse(hashlib.sha256(raw).hexdigest(), raw))  # and a copy that knows it keeps it


class Store(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_first_use_needs_nothing(self):
        """D185: no setting before the first message; the pseudonym goes with it."""
        api = ChatAPI(self.root)
        s = api.state()
        self.assertRegex(s['me']['author'], r'^[0-9a-f]{64}$')  # D202: an Ed25519 public key
        self.assertFalse(s['me']['logged'])
        self.assertEqual(s['transport'], {'mode': 'lan', 'on': False})  # off until the person turns it on
        self.assertEqual(s['events'], 0)
        prefs = json.loads((self.root / 'private' / 'chat.json').read_text())
        self.assertEqual(set(prefs), {'v', 'author', 'key', 'legacy', 'follow', 'unfollow', 'read', 'collapsed', 'blocked', 'lan', 'relay', 'saved'})
        self.assertEqual((prefs['v'], prefs['lan'], prefs['legacy']), (2, False, None))
        if hasattr(__import__('os'), 'getuid'):
            self.assertEqual((self.root / 'private' / 'chat.json').stat().st_mode & 0o777, 0o600)
        r = api.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'Γεια σας', 'reply': None}})
        self.assertEqual(r['state']['events'], 2)  # profile.set, then the message
        self.assertTrue(r['state']['me']['logged'])
        self.assertIn(r['state']['me']['author'], r['state']['profiles'])
        # Community and private data are apart: the log has no preferences, chat.json no messages.
        with closing(sqlite3.connect(self.root / 'community' / 'chat.sqlite3')) as db:  # closed: Windows locks open files
            rows = db.execute('SELECT raw FROM events').fetchall()
        self.assertTrue(all(isinstance(r[0], bytes) and b'collapsed' not in r[0] and b'follow' not in r[0] for r in rows))
        self.assertNotIn('Γεια', (self.root / 'private' / 'chat.json').read_text())

    def test_persistence_and_damaged_rows(self):
        api = ChatAPI(self.root)
        cat = api.op({'kind': 'category.create', 'body': {'name': 'Εργαστήρια'}})['id']
        ch = api.op({'kind': 'channel.create', 'body': {'cat': cat, 'name': 'λογική', 'topic': None}})['id']
        api.op({'kind': 'msg.post', 'body': {'ch': ch, 'text': 'ένα', 'reply': None}})
        api.op({'kind': 'msg.post', 'body': {'ch': ch, 'text': 'δύο', 'reply': None}})
        again = ChatAPI(self.root)
        self.assertEqual(again.state()['channels'], api.state()['channels'])
        self.assertEqual([m['text'] for m in again.messages({'ch': ch, 'before': None, 'limit': 50})['messages']], ['ένα', 'δύο'])
        self.assertEqual(again.state()['me']['author'], api.state()['me']['author'])
        # A damaged row (bytes that are not its id) is skipped, never trusted.
        # (Bytes changed in Python: SQLite's own replace()/LIKE on BLOBs differ between versions.)
        db = sqlite3.connect(self.root / 'community' / 'chat.sqlite3')
        for seq, raw in db.execute('SELECT seq, raw FROM events').fetchall():
            if 'δύο'.encode() in raw:
                db.execute('UPDATE events SET raw = ? WHERE seq = ?', (raw.replace('δύο'.encode(), 'τρία'.encode()), seq))
        eid, raw = model.make_event('msg.post', ME, 99, 1, {'ch': ch, 'text': 'κείμενο', 'reply': None})
        db.execute('INSERT INTO events (id, raw) VALUES (?, ?)', (eid, raw.decode('utf-8')))  # a TEXT row, not bytes
        db.commit()
        db.close()
        third = ChatAPI(self.root)
        self.assertEqual([m['text'] for m in third.messages({'ch': ch, 'before': None, 'limit': 50})['messages']], ['ένα'])
        self.assertEqual(third.state()['skipped'], 2)

    def test_another_author_through_the_log(self):
        """What a transport would bring: another key's events fold in, unread and profile shown."""
        api = ChatAPI(self.root)
        api.state()
        db = sqlite3.connect(self.root / 'community' / 'chat.sqlite3')
        for i, (kind, body) in enumerate([('profile.set', {'name': 'Nyquist', 'color': model.COLORS[1]}),
                                          ('msg.post', {'ch': 'course:3008', 'text': 'Ερώτηση;', 'reply': None})]):
            eid, raw = model.make_event(kind, OTHER, i + 1, 1000 + i, body)
            db.execute('INSERT INTO events (id, raw) VALUES (?, ?)', (eid, raw))
        db.commit()
        db.close()
        api = ChatAPI(self.root)
        s = api.state()
        self.assertEqual(s['profiles'][OTHER]['name'], 'Nyquist')
        self.assertEqual(s['stats']['course:3008']['unread'], 1)
        last = s['stats']['course:3008']['last_seq']
        api.set_prefs({'read': {'course:3008': last}})
        self.assertEqual(api.state()['stats']['course:3008']['unread'], 0)
        # My next event is after theirs (lamport), so every copy orders it the same way.
        r = api.op({'kind': 'msg.post', 'body': {'ch': 'course:3008', 'text': 'Απάντηση', 'reply': None}})
        self.assertEqual([m['text'] for m in api.messages({'ch': 'course:3008', 'before': None, 'limit': 10})['messages']], ['Ερώτηση;', 'Απάντηση'])
        self.assertGreater(api.chat().lamport, 2)
        self.assertEqual(r['state']['stats']['course:3008']['count'], 2)

    def test_looking_at_threads_makes_nothing(self):
        """D340: a course page asks for the threads; a copy that never used the chat gets none and no file."""
        api = ChatAPI(self.root)
        self.assertEqual(api.threads(), {'threads': []})
        self.assertFalse((self.root / 'private' / 'chat.json').exists())
        self.assertFalse((self.root / 'community' / 'chat.sqlite3').exists())
        api.op({'kind': 'msg.post', 'body': {'ch': 'exam:3008:2025:spring', 'text': 'α', 'reply': None}})
        again = ChatAPI(self.root)
        self.assertEqual([(t['id'], t['count']) for t in again.threads()['threads']], [('exam:3008:2025:spring', 1)])
        self.assertEqual(again.threads(), {'threads': again.state()['threads']})

    def test_threads_through_the_api(self):
        """D340: a thread is made by its first message, listed in the state, counted as unread, written beside a course's channel."""
        thread = 'exam:3008:2025:winter-degree'
        api = ChatAPI(self.root)
        self.assertEqual(api.state()['threads'], [])
        api.state()
        db = sqlite3.connect(self.root / 'community' / 'chat.sqlite3')
        for i, (kind, body) in enumerate([('profile.set', {'name': 'Nyquist', 'color': model.COLORS[1]}),
                                          ('msg.post', {'ch': thread, 'text': 'Θέμα 3;', 'reply': None})]):
            eid, raw = model.make_event(kind, OTHER, i + 1, 1000 + i, body)
            db.execute('INSERT INTO events (id, raw) VALUES (?, ?)', (eid, raw))
        db.commit()
        db.close()
        api = ChatAPI(self.root)
        s = api.state()
        self.assertEqual([(t['id'], t['course'], t['year'], t['period'], t['count'], t['unread']) for t in s['threads']],
                         [(thread, 'course:3008', 2025, 'winter-degree', 1, 1)])
        self.assertEqual(s['stats'][thread], {k: s['threads'][0][k] for k in ('count', 'last_seq', 'last_at', 'unread', 'mentions')})
        self.assertNotIn(thread, [c['id'] for c in s['channels']])
        api.set_prefs({'read': {thread: s['threads'][0]['last_seq']}})
        self.assertEqual(api.state()['threads'][0]['unread'], 0)
        r = api.op({'kind': 'msg.post', 'body': {'ch': thread, 'text': 'Με Laplace.', 'reply': None}})
        self.assertEqual([t['count'] for t in r['state']['threads']], [2])
        self.assertEqual([m['text'] for m in api.messages({'ch': thread, 'before': None, 'limit': 10})['messages']], ['Θέμα 3;', 'Με Laplace.'])
        self.assertEqual(api.messages({'ch': 'exam:3008:2020:winter', 'before': None, 'limit': 10}), {'messages': [], 'more': False, 'pins': []})  # none yet, not an error
        for body in [{'ch': 'exam:3008:2025:Winter', 'text': 'x', 'reply': None}, {'ch': 'exam:3008:2025:', 'text': 'x', 'reply': None}]:
            with self.assertRaises(ValueError):
                api.op({'kind': 'msg.post', 'body': body})
        with self.assertRaises(ValueError):
            api.op({'kind': 'channel.rename', 'body': {'ch': thread, 'name': 'x'}})
        with self.assertRaises(model.Inapplicable):
            api.op({'kind': 'channel.topic', 'body': {'ch': thread, 'topic': 'x'}})
        again = ChatAPI(self.root)  # what is stored folds again to the same threads
        self.assertEqual(again.state()['threads'], api.state()['threads'])
        self.assertEqual(again.state()['skipped'], 0)

    def test_preferences(self):
        api = ChatAPI(self.root)
        self.assertEqual(api.set_prefs({'follow': ['ntua-ece:course:3008'], 'collapsed': ['cat:general', 'sem:4']})['prefs']['follow'], ['ntua-ece:course:3008'])
        self.assertEqual(ChatAPI(self.root).state()['prefs']['collapsed'], ['cat:general', 'sem:4'])
        for bad in [{}, {'follow': ['x']}, {'follow': ['ntua-ece:course:1', 'ntua-ece:course:1']}, {'read': {'ch:general': -1}}, {'read': {'nope': 1}},
                    {'collapsed': ['sem:x']}, {'author': 'f' * 32}, {'read': {'ch:general': 1.5}}, {'follow': ['ntua-ece:course:%d' % i for i in range(501)]}]:
            with self.assertRaises(ValueError, msg=repr(bad)[:80]):
                api.set_prefs(bad)
        # An unreadable preferences file is replaced by a new pseudonym (never a crash).
        (self.root / 'private' / 'chat.json').write_text('{"v": 1, "author": "zz"}')
        self.assertRegex(ChatAPI(self.root).state()['me']['author'], r'^[0-9a-f]{64}$')

    def test_limits(self):
        api = ChatAPI(self.root)
        with mock.patch.dict(model.MAX, {'events': 3}):
            api.op({'kind': 'category.create', 'body': {'name': 'α'}})
            api.op({'kind': 'category.create', 'body': {'name': 'β'}})
            api.op({'kind': 'category.create', 'body': {'name': 'γ'}})
            with self.assertRaises(OverflowError):
                api.op({'kind': 'category.create', 'body': {'name': 'δ'}})
        with mock.patch.dict(model.MAX, {'categories': 3}):
            with self.assertRaises(model.Inapplicable):
                api.op({'kind': 'category.create', 'body': {'name': 'δ'}})
        self.assertEqual(api.state()['events'], 3)

    def test_fold_benchmark_bound(self):
        """OPT-047: folding 20 000 messages stays well under a second here (measured in DESMOU_OPTIMIZATION.md)."""
        import time
        c = model.Chat()
        events = [ev('msg.post', {'ch': 'ch:general', 'text': 'μήνυμα αριθμός %d με λίγο κείμενο' % i, 'reply': None}, lamport=i + 1, at=i) for i in range(20000)]
        start = time.perf_counter()
        for i, (eid, e) in enumerate(events):
            c.apply(eid, e, seq=i + 1)
        c.stats(ME, {})
        self.assertLess(time.perf_counter() - start, 5.0)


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
        conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        try:
            conn.request('POST', path, body=body if isinstance(body, bytes) else json.dumps(body).encode(), headers=self.write if headers is None else headers)
            r = conn.getresponse()
            raw = r.read()
            return r.status, (json.loads(raw) if r.getheader('Content-Type', '').startswith('application/json') else raw)
        finally:
            conn.close()

    def test_routes(self):
        status, state = self.req('/api/chat/state', {})
        self.assertEqual(status, 200)
        self.assertEqual(state['channels'][0]['id'], 'ch:general')
        status, r = self.req('/api/chat/op', {'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'Καλησπέρα **όλοι**', 'reply': None}})
        self.assertEqual(status, 200)
        status, page = self.req('/api/chat/messages', {'ch': 'ch:general', 'before': None, 'limit': 50})
        self.assertEqual((status, [m['text'] for m in page['messages']]), (200, ['Καλησπέρα **όλοι**']))
        self.assertEqual(self.req('/api/chat/prefs', {'collapsed': ['cat:general']})[0], 200)
        # D340: the threads of the course pages: a list of what has messages, strict like the state.
        thread = 'exam:3008:2025:winter-degree'
        self.assertEqual(self.req('/api/chat/threads', {}), (200, {'threads': []}))
        self.assertEqual(self.req('/api/chat/op', {'kind': 'msg.post', 'body': {'ch': thread, 'text': 'Θέμα 1;', 'reply': None}})[0], 200)
        status, listed = self.req('/api/chat/threads', {})
        self.assertEqual((status, [(t['id'], t['course'], t['year'], t['period'], t['count'], t['unread']) for t in listed['threads']]),
                         (200, [(thread, 'course:3008', 2025, 'winter-degree', 1, 0)]))
        self.assertEqual(self.req('/api/chat/threads', {'x': 1})[0], 400)
        self.assertEqual(self.req('/api/chat/op', {'kind': 'msg.post', 'body': {'ch': 'exam:3008:2025:Winter', 'text': 'x', 'reply': None}})[0], 400)
        # Strict requests.
        for path, body in [('/api/chat/state', {'x': 1}), ('/api/chat/op', {'kind': 'msg.post'}), ('/api/chat/op', {'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': '', 'reply': None}}),
                           ('/api/chat/messages', {'ch': 'ch:general', 'before': None, 'limit': 0}), ('/api/chat/messages', {'ch': 'ch:general', 'before': None, 'limit': 1.0}),
                           ('/api/chat/prefs', {'nope': 1}), ('/api/chat/state', b'{"a":1,"a":2}'), ('/api/chat/op', b'[]')]:
            self.assertEqual(self.req(path, body)[0], 400, (path, body))
        self.assertEqual(self.req('/api/chat/op', {'kind': 'channel.delete', 'body': {'ch': 'ch:general'}})[0], 409)
        # D211: a genesis channel has no creator, a course channel no editable topic.
        self.assertEqual(self.req('/api/chat/op', {'kind': 'channel.rename', 'body': {'ch': 'ch:questions', 'name': 'x'}})[0], 409)
        self.assertEqual(self.req('/api/chat/op', {'kind': 'channel.topic', 'body': {'ch': 'course:3008', 'topic': 'x'}})[0], 409)
        status, state = self.req('/api/chat/state', {})
        self.assertEqual((state['owned'], state['limits']['channels_per_author'], state['limits']['categories_per_author']), ({'channels': 0, 'categories': 0}, 10, 3))
        self.assertEqual({c['mine'] for c in state['channels'] + state['categories']}, {False})
        self.assertEqual(self.req('/api/chat/messages', {'ch': 'f' * 64, 'before': None, 'limit': 5})[0], 409)
        # Session and Origin like every private route; GET is not a chat route.
        self.assertEqual(self.req('/api/chat/state', {}, {**self.write, 'Origin': 'https://discord.com'})[0], 403)
        self.assertEqual(self.req('/api/chat/state', {}, {**self.write, 'X-DesMou-Session': 'x'})[0], 403)
        conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
        conn.request('GET', '/api/chat/state', headers={'X-DesMou-Session': self.server.secret})
        self.assertEqual(conn.getresponse().status, 404)
        conn.close()
        self.assertEqual(self.req('/api/chat/op', b'{"kind":"msg.post","body":{"ch":"ch:general","text":"' + b'x' * 40000 + b'","reply":null}}')[0], 400)

    def test_assets_served(self):
        for path in ('/chat.js', '/chat.css'):
            conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=5)
            conn.request('GET', path)
            r = conn.getresponse()
            self.assertEqual(r.status, 200, path)
            self.assertGreater(len(r.read()), 1000)
            conn.close()


if __name__ == '__main__':
    unittest.main()
