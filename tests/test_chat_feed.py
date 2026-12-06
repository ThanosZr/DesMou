"""D360–D362 (plan D, the «Τι νέο» feed; no change of the chat protocol, the relay untouched): `Chat.feed` / `ChatAPI.feed`, the files the last sync added
(`desmou.api.feed`), the private marks and the routes, against the real store and routes, with a second pseudonym, Elena, as a second DesMou copy whose
signed events reach the first as a transport carries them (as in D347's and D357's tests). The feed is a read of what this copy holds: it makes no event,
and its one write is the person's private mark.
"""
import json
import os
from pathlib import Path
import stat
import tempfile
import time
import unittest
from unittest import mock
import urllib.error
import urllib.request

from desmou.api import feed as feed_module
from desmou.api.chat import ChatAPI
from desmou.api.feed import FeedAPI, new_files
from desmou.community import chat as model
from desmou.sync import SOURCES, PublicCache
from tests.test_chat_pins import sync

DAY = 86400000
COURSE = 'course:3008'
THREAD = model.thread_channel('ntua-ece:course:3008', 2025, 'winter-degree')
OTHER = 'course:4001'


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

    def feed(self, courses=None, limit=100, seen=0, now=None):
        return self.me.feed(courses, limit, seen, now)

    def old_post(self, ch, text, days, reply=None):
        """A message of Elena's written `days` days ago, as the other copy's log would hold it."""
        lamport = self.elena.chat().lamport + 1
        eid, raw = model.make_signed_event('msg.post', bytes.fromhex(self.elena.prefs()['key']), self.elena_key, lamport,
                                           int(time.time() * 1000) - days * DAY, {'ch': ch, 'text': text, 'reply': reply})
        self.assertEqual(self.me.merge([(eid, raw)]), 1)
        return eid


class ForYou(Base):
    def test_replies_and_mentions_of_others_newest_first_with_what_they_are(self):
        mine = self.post(self.me, 'ch:general', 'my question')
        sync(self.me, self.elena)
        reply = self.post(self.elena, 'ch:general', 'the answer', mine)
        self.post(self.elena, 'ch:general', 'something else entirely')  # a plain message is not for the person
        mention = self.post(self.elena, COURSE, 'see this, ' + self.handle)
        self.post(self.me, COURSE, 'my own words, ' + self.handle)  # one's own message is never news
        sync(self.me, self.elena)
        got = self.feed()
        self.assertEqual([(r['id'], r['kind']) for r in got['for_you']], [(mention, 'mention'), (reply, 'reply')])  # newest first
        r = got['for_you'][1]
        self.assertEqual((r['ch'], r['author'], r['name'], r['text'], r['reply']), ('ch:general', self.elena_key, 'Elena', 'the answer',
                                                                                  {'id': mine, 'text': 'my question'}))
        self.assertIsNone(got['for_you'][0]['reply'])
        self.assertFalse(got['more'])
        self.assertFalse(r['liked'])
        self.me.op({'kind': 'msg.react', 'body': {'msg': reply, 'emoji': model.LIKE, 'on': True}})  # the person's own heart shows as theirs
        self.me.op({'kind': 'msg.react', 'body': {'msg': mention, 'emoji': model.REACTIONS[0], 'on': True}})  # another reaction does not
        self.assertEqual([r['liked'] for r in self.feed()['for_you']], [False, True])

    def test_a_reply_that_also_names_the_person_is_one_row_and_other_names_are_not_the_person(self):
        mine = self.post(self.me, 'ch:general', 'my question')
        sync(self.me, self.elena)
        both = self.post(self.elena, 'ch:general', 'yes, ' + self.handle, mine)
        self.post(self.elena, 'ch:general', 'hello @Somebody#0000 and @x%s#0000' % self.me._profile(self.me_key)['name'])
        self.post(self.elena, 'ch:general', self.handle + '9')  # the start of a longer tag
        sync(self.me, self.elena)
        self.assertEqual([(r['id'], r['kind']) for r in self.feed()['for_you']], [(both, 'reply')])

    def test_new_follows_the_position_the_person_last_looked_at_and_unread_the_read_mark(self):
        a = self.post(self.elena, COURSE, 'one ' + self.handle)
        b = self.post(self.elena, COURSE, 'two ' + self.handle)
        sync(self.me, self.elena)
        rows = {r['id']: r for r in self.feed()['for_you']}
        self.assertTrue(rows[a]['new'] and rows[b]['new'] and rows[a]['unread'] and rows[b]['unread'])  # nothing seen, nothing read
        # «new» is about arrival at this copy (the log's own position), not about when somebody wrote: the two arrived in some order
        low, high = sorted((rows[a]['seq'], rows[b]['seq']))
        late = a if rows[a]['seq'] == high else b
        early = b if late == a else a
        rows = {r['id']: r for r in self.feed(seen=low)['for_you']}
        self.assertEqual((rows[early]['new'], rows[late]['new']), (False, True))
        self.assertEqual(self.feed(seen=high)['for_you'][0]['new'], False)
        self.me.set_prefs({'read': {COURSE: rows[b]['seq']}})  # reading the channel clears «unread» and nothing else
        rows = {r['id']: r for r in self.feed(seen=low)['for_you']}
        self.assertEqual((rows[b]['unread'], rows[b]['new']), (False, b == late))

    def test_at_most_limit_the_newest_and_more_says_so(self):
        ids = [self.post(self.elena, 'ch:general', 'n%d %s' % (i, self.handle)) for i in range(7)]
        sync(self.me, self.elena)
        got = self.feed(limit=5)
        self.assertEqual([r['id'] for r in got['for_you']], ids[:1:-1])
        self.assertTrue(got['more'])
        self.assertFalse(self.feed(limit=7)['more'])

    def test_nothing_older_than_thirty_days(self):
        old = self.old_post('ch:general', 'late ' + self.handle, 31)
        fresh = self.old_post('ch:general', 'fresh ' + self.handle, 29)
        self.assertEqual([r['id'] for r in self.feed()['for_you']], [fresh])
        self.assertNotIn(old, [r['id'] for r in self.feed()['for_you']])

    def test_a_blocked_pseudonym_a_deleted_message_and_a_channel_it_made_are_left_out(self):
        mine = self.post(self.me, 'ch:general', 'my question')
        sync(self.me, self.elena)
        gone = self.post(self.elena, 'ch:general', 'gone ' + self.handle, mine)
        self.elena.op({'kind': 'msg.delete', 'body': {'msg': gone}})
        theirs = self.elena.op({'kind': 'channel.create', 'body': {'cat': model.GENERAL, 'name': 'elenas', 'topic': None}})['id']
        hidden = self.post(self.elena, theirs, 'in her channel ' + self.handle)
        shown = self.post(self.elena, 'ch:general', 'plain mention ' + self.handle)
        sync(self.me, self.elena)
        self.me.set_prefs({'blocked': [self.elena_key]})
        self.assertEqual((self.feed()['for_you'], self.feed()['groups']), ([], []))  # blocked: nothing at all
        self.me.set_prefs({'blocked': []})
        got = [r['id'] for r in self.feed()['for_you']]
        self.assertEqual(got, [shown, hidden])  # the deleted one never; the others once she is not blocked
        self.assertNotIn(gone, got)


class Groups(Base):
    def test_the_other_unread_messages_of_a_course_and_its_threads_under_one_row(self):
        a = self.post(self.elena, COURSE, 'in the channel')
        b = self.post(self.elena, THREAD, 'in the thread')
        c = self.post(self.elena, COURSE, 'again, ' + self.handle)  # a mention is for the person: it is not counted a second time here
        self.post(self.me, COURSE, 'my own message is not news')
        sync(self.me, self.elena)
        got = self.feed()
        self.assertEqual([r['id'] for r in got['for_you']], [c])
        self.assertEqual(len(got['groups']), 1)
        g = got['groups'][0]
        self.assertEqual((g['course'], g['unread'], g['mentions'], g['new']), (COURSE, 2, 0, True))
        self.assertEqual(g['max_seq'], max(i['seq'] for i in g['items']))  # the newest arrival, which is what «new» is about
        self.assertEqual(self.feed(seen=g['max_seq'])['groups'][0]['new'], False)
        self.assertEqual([i['id'] for i in g['items']], [b, a])  # newest first
        self.assertEqual(g['channels'], [{'ch': COURSE, 'unread': 1}, {'ch': THREAD, 'unread': 1}])
        self.assertEqual(g['last_at'], g['items'][0]['at'])
        self.assertTrue(all(i['unread'] for i in g['items']))

    def test_at_most_three_previews_and_the_count_is_all_of_them(self):
        ids = [self.post(self.elena, COURSE, 'm%d' % i) for i in range(5)]
        sync(self.me, self.elena)
        g = self.feed()['groups'][0]
        self.assertEqual((g['unread'], [i['id'] for i in g['items']]), (5, ids[:1:-1]))

    def test_a_message_beyond_the_limit_of_for_you_is_counted_in_its_group(self):
        ids = [self.post(self.elena, COURSE, 'n%d %s' % (i, self.handle)) for i in range(3)]
        sync(self.me, self.elena)
        got = self.feed(limit=2)
        self.assertEqual([r['id'] for r in got['for_you']], ids[:0:-1])
        self.assertEqual((got['groups'][0]['unread'], [i['id'] for i in got['groups'][0]['items']], got['groups'][0]['mentions']), (1, [ids[0]], 1))

    def test_reading_the_channel_clears_it_and_the_marks_of_each_channel_are_its_own(self):
        a = self.post(self.elena, COURSE, 'a')
        b = self.post(self.elena, THREAD, 'b')
        sync(self.me, self.elena)
        seq_a = self.me.chat().index[a]['seq']
        self.me.set_prefs({'read': {COURSE: seq_a}})
        g = self.feed()['groups'][0]
        self.assertEqual((g['unread'], g['channels'], [i['id'] for i in g['items']]), (1, [{'ch': THREAD, 'unread': 1}], [b]))
        self.me.set_prefs({'read': {COURSE: seq_a, THREAD: self.me.chat().index[b]['seq']}})
        self.assertEqual(self.feed()['groups'], [])

    def test_only_the_followed_courses_and_only_courses_not_the_other_channels(self):
        self.post(self.elena, COURSE, 'in 3008')
        self.post(self.elena, OTHER, 'in 4001')
        self.post(self.elena, 'ch:general', 'in the general room')  # a room of the chat has its own badge: not a row here
        sync(self.me, self.elena)
        self.assertEqual(sorted(g['course'] for g in self.feed()['groups']), [COURSE, OTHER])
        self.assertEqual([g['course'] for g in self.feed([OTHER])['groups']], [OTHER])
        self.assertEqual(self.feed([])['groups'], [])
        self.assertEqual(self.feed(['course:9'])['groups'], [])

    def test_the_follows_made_in_the_chat_count_without_the_page_saying_so(self):
        self.post(self.elena, COURSE, 'in 3008')
        self.post(self.elena, OTHER, 'in 4001')
        sync(self.me, self.elena)
        self.assertEqual(self.feed([])['groups'], [])
        self.me.set_prefs({'follow': ['ntua-ece:course:3008']})  # a follow made in the chat: this copy's own
        self.assertEqual([g['course'] for g in self.feed([])['groups']], [COURSE])
        self.assertEqual(sorted(g['course'] for g in self.feed([OTHER])['groups']), sorted([OTHER, COURSE]))  # with the page's favourites
        self.me.set_prefs({'follow': [], 'unfollow': ['ntua-ece:course:4001']})  # an unfollow takes a favourite out
        self.assertEqual(self.feed([OTHER])['groups'], [])
        self.assertEqual(sorted(g['course'] for g in self.feed()['groups']), sorted([COURSE, OTHER]))  # None is every course: the person asked for all

    def test_newest_first_and_never_more_than_the_bound(self):
        self.post(self.elena, COURSE, 'first')
        self.post(self.elena, OTHER, 'second')
        self.post(self.elena, 'course:5', 'third')
        sync(self.me, self.elena)
        self.assertEqual([g['course'] for g in self.feed()['groups']], ['course:5', OTHER, COURSE])
        with mock.patch.dict(model.MAX, {'feed_rows': 2}):
            got = self.feed()
            self.assertEqual(([g['course'] for g in got['groups']], got['more']), (['course:5', OTHER], True))

    def test_mentions_are_counted_and_new_follows_the_mark(self):
        self.post(self.elena, COURSE, 'plain')
        sync(self.me, self.elena)
        g = self.feed()['groups'][0]
        self.assertTrue(g['new'])
        self.assertFalse(self.feed(seen=g['last_seq'])['groups'][0]['new'])
        self.post(self.elena, COURSE, 'later')
        sync(self.me, self.elena)
        self.assertTrue(self.feed(seen=g['last_seq'])['groups'][0]['new'])

    def test_nothing_older_than_thirty_days_and_nothing_deleted_or_blocked(self):
        self.old_post(COURSE, 'ancient', 40)
        kept = self.old_post(OTHER, 'recent', 3)
        gone = self.post(self.elena, 'course:5', 'gone')
        self.elena.op({'kind': 'msg.delete', 'body': {'msg': gone}})
        sync(self.me, self.elena)
        got = self.feed()['groups']
        self.assertEqual([(g['course'], [i['id'] for i in g['items']]) for g in got], [(OTHER, [kept])])
        self.me.set_prefs({'blocked': [self.elena_key]})
        self.assertEqual(self.feed()['groups'], [])


class Marks(Base):
    def api(self):
        return FeedAPI(Path(self.temp.name) / 'me', self.me)

    def test_a_copy_that_never_used_the_chat_gets_nothing_made_by_the_question(self):
        with tempfile.TemporaryDirectory() as root:
            chat = ChatAPI(Path(root) / 'fresh')
            api = FeedAPI(Path(root) / 'fresh', chat)
            try:
                got = api.state({'courses': None, 'limit': 50})
                self.assertEqual(got['chat'], {'seq': 0, 'for_you': [], 'groups': [], 'more': False})
                self.assertEqual((got['marks'], got['files']['count'], got['files']['snap']), ({'seen': 0, 'snap': None}, 0, None))
                self.assertEqual(list(Path(root).rglob('*')) and [p for p in Path(root).rglob('*') if p.is_file()], [])  # no log, no pseudonym, no mark, no cache
                self.assertFalse(chat.db_path.exists() or chat.prefs_path.exists() or api.marks_path.exists())
            finally:
                chat.shutdown()

    def test_the_state_makes_no_event_and_no_mark_and_the_seen_mark_only_moves_forward(self):
        self.post(self.elena, COURSE, 'hello ' + self.handle)
        sync(self.me, self.elena)
        api = self.api()
        before = self.me.state()
        got = api.state({'courses': None, 'limit': 50})
        after = self.me.state()
        self.assertEqual((before['events'], before['seq']), (after['events'], after['seq']))
        self.assertFalse(api.marks_path.exists())  # looking writes nothing
        self.assertEqual(got['chat']['for_you'][0]['new'], True)
        seq = got['chat']['seq']
        self.assertEqual(api.seen({'seq': seq, 'snap': None}), {'marks': {'seen': seq, 'snap': None}})
        self.assertEqual(api.seen({'seq': 1, 'snap': None})['marks']['seen'], seq)  # never backwards
        self.assertEqual(api.state({'courses': None, 'limit': 50})['chat']['for_you'][0]['new'], False)
        if hasattr(os, 'getuid'):  # POSIX only: a file's mode bits mean nothing on Windows (D362: the first CI attempt read 0o66 there)
            self.assertEqual(stat.S_IMODE(os.stat(api.marks_path).st_mode) & 0o077, 0)  # private
        self.assertEqual(json.loads(api.marks_path.read_bytes()), {'seen': seq, 'snap': None, 'v': 1})
        again = FeedAPI(Path(self.temp.name) / 'me', self.me)  # kept across a restart
        self.assertEqual(again.marks()['seen'], seq)

    def test_a_damaged_or_foreign_mark_file_is_a_person_who_never_looked(self):
        api = self.api()
        directory = api.marks_path.parent
        directory.mkdir(parents=True, exist_ok=True)
        for raw in (b'{', b'[]', b'{"v":2,"seen":1,"snap":null}', b'{"v":1,"seen":-1,"snap":null}', b'{"v":1,"seen":1,"snap":"xyz"}',
                    b'{"v":1,"seen":1,"snap":null,"extra":1}', b'{"v":1,"seen":1.5,"snap":null}'):
            api.marks_path.write_bytes(raw)
            self.assertEqual(FeedAPI(Path(self.temp.name) / 'me', self.me).marks(), {'v': 1, 'seen': 0, 'snap': None}, raw)

    def test_bad_questions_are_refused(self):
        api = self.api()
        for bad in ({}, {'courses': None}, {'limit': 5}, {'courses': None, 'limit': 0}, {'courses': None, 'limit': 201}, {'courses': None, 'limit': True},
                    {'courses': 'course:1', 'limit': 5}, {'courses': ['x'], 'limit': 5}, {'courses': ['course:1', 'course:1'], 'limit': 5},
                    {'courses': ['course:1'] * 2, 'limit': 5}, {'courses': ['course:%d' % i for i in range(501)], 'limit': 5},
                    {'courses': None, 'limit': 5, 'x': 1}, [], None, 5):
            with self.assertRaises(ValueError, msg=str(bad)):
                api.state(bad)
        for bad in ({}, {'seq': 1}, {'snap': None}, {'seq': -1, 'snap': None}, {'seq': True, 'snap': None}, {'seq': 1.5, 'snap': None}, {'seq': 2 ** 53, 'snap': None},
                    {'seq': 1, 'snap': 'abc'}, {'seq': 1, 'snap': 'A' * 64}, {'seq': 1, 'snap': None, 'x': 1}, [], None):
            with self.assertRaises(ValueError, msg=str(bad)):
                api.seen(bad)
        self.assertFalse(api.marks_path.exists())


def publish(root, entries, kinds=None):
    """Publish a manifest of the public cache whose tree of the exam repository holds `entries` ([(path, sha)]); returns the snapshot's id."""
    class Ctx:
        def checkpoint(self, progress=None):
            pass

        def commit(self, action):
            action()
    cache = PublicCache(root)
    manifest = {kind: {'commit': 'a' * 40, 'tree': 'b' * 40, 'etag': None, 'entries': []} for kind in SOURCES}
    manifest['mplas']['entries'] = [{'path': p, 'type': 'blob', 'mode': '100644', 'sha': s, 'size': 10} for p, s in entries]
    manifest['mplas']['entries'].append({'path': '1ο_Εξάμηνο', 'type': 'tree', 'mode': '040000', 'sha': 'f' * 40, 'size': 0})
    return cache.publish(cache.head()[0], manifest, Ctx())


def sha(n):
    return '%040x' % n


class NewFiles(Base):
    def api(self):
        return FeedAPI(Path(self.temp.name) / 'me', self.me)

    def root(self):
        return Path(self.temp.name) / 'me'

    def test_what_the_syncs_added_since_the_snapshot_the_person_saw(self):
        first = publish(self.root(), [('1ο_Εξάμηνο/Α/2024/ΚΑΝ/a.pdf', sha(1)), ('1ο_Εξάμηνο/Α/2024/ΚΑΝ/b.pdf', sha(2)), ('1ο_Εξάμηνο/Α/2024/ΚΑΝ/.gitkeep', sha(9))])
        api = self.api()
        got = api.state({'courses': None, 'limit': 10})['files']
        self.assertEqual((got['snap'], got['since'], got['count']), (first, None, 0))  # a first look: nothing old is news
        api.seen({'seq': 0, 'snap': got['snap']})
        self.assertEqual(api.state({'courses': None, 'limit': 10})['files']['count'], 0)  # nothing changed since
        second = publish(self.root(), [('1ο_Εξάμηνο/Α/2024/ΚΑΝ/a.pdf', sha(1)),  # as it was
                                       ('1ο_Εξάμηνο/Α/2024/ΚΑΝ/b.pdf', sha(22)),  # its content changed: new
                                       ('1ο_Εξάμηνο/Α/2025/ΚΑΝ/c.pdf', sha(3)),  # a new paper
                                       ('2ο_Εξάμηνο/Β/2025/ΕΠΑΝ/d.pdf', sha(4)),  # a new paper in another course
                                       ('1ο_Εξάμηνο/Α/2024/ΚΑΝ/moved.pdf', sha(1)),  # the same content under another name: not new
                                       ('1ο_Εξάμηνο/Α/2025/ΚΑΝ/.gitkeep', sha(10))])  # a hidden placeholder: not a paper
        got = api.state({'courses': None, 'limit': 10})['files']
        self.assertEqual((got['ok'], got['snap'], got['since'], got['count'], got['more']), (True, second, first, 3, False))
        self.assertEqual(got['added'], [{'path': '1ο_Εξάμηνο/Α/2024/ΚΑΝ/b.pdf', 'sha': sha(22)}, {'path': '1ο_Εξάμηνο/Α/2025/ΚΑΝ/c.pdf', 'sha': sha(3)},
                                         {'path': '2ο_Εξάμηνο/Β/2025/ΕΠΑΝ/d.pdf', 'sha': sha(4)}])
        api.seen({'seq': 0, 'snap': got['snap']})  # looked: the difference is gone
        self.assertEqual(api.state({'courses': None, 'limit': 10})['files']['count'], 0)

    def test_the_difference_is_between_the_two_snapshots_not_every_one_in_between(self):
        first = publish(self.root(), [('1ο_Εξάμηνο/Α/2024/ΚΑΝ/a.pdf', sha(1))])
        api = self.api()
        api.seen({'seq': 0, 'snap': first})
        publish(self.root(), [('1ο_Εξάμηνο/Α/2024/ΚΑΝ/a.pdf', sha(1)), ('1ο_Εξάμηνο/Α/2025/ΚΑΝ/x.pdf', sha(5))])
        last = publish(self.root(), [('1ο_Εξάμηνο/Α/2024/ΚΑΝ/a.pdf', sha(1)), ('1ο_Εξάμηνο/Α/2025/ΚΑΝ/y.pdf', sha(6))])  # x was removed again
        got = api.state({'courses': None, 'limit': 10})['files']
        self.assertEqual((got['snap'], [e['path'] for e in got['added']]), (last, ['1ο_Εξάμηνο/Α/2025/ΚΑΝ/y.pdf']))

    def test_the_paths_are_bounded_and_the_count_is_not(self):
        first = publish(self.root(), [])
        api = self.api()
        api.seen({'seq': 0, 'snap': first})
        publish(self.root(), [('1ο_Εξάμηνο/Α/2025/ΚΑΝ/f%03d.pdf' % i, sha(100 + i)) for i in range(12)])
        with mock.patch.object(feed_module, 'MAX_FILES', 5):
            got = FeedAPI(self.root(), self.me).state({'courses': None, 'limit': 10})['files']
        self.assertEqual((got['count'], len(got['added']), got['more']), (12, 5, True))

    def test_an_unknown_snapshot_says_nothing_new_and_is_not_an_error_of_the_chat(self):
        publish(self.root(), [('1ο_Εξάμηνο/Α/2024/ΚΑΝ/a.pdf', sha(1))])
        api = self.api()
        api.seen({'seq': 0, 'snap': '0' * 64})  # a mark whose snapshot this cache does not hold
        got = api.state({'courses': None, 'limit': 10})
        self.assertEqual((got['files']['ok'], got['files']['count']), (False, 0))
        self.assertIn('for_you', got['chat'])
        current = PublicCache(self.root()).head()[0]
        api.seen({'seq': 0, 'snap': current})  # the next mark repairs it
        self.assertEqual(api.state({'courses': None, 'limit': 10})['files']['ok'], True)

    def test_a_manifest_without_the_exam_repository_has_no_new_files(self):
        self.assertEqual(new_files({}, {}), {'count': 0, 'added': [], 'more': False})
        self.assertEqual(new_files({'mplas': None}, {'mplas': {'entries': [{'path': 'a/b.pdf', 'type': 'blob', 'sha': sha(1)}]}})['count'], 1)

    def test_a_question_does_not_make_the_cache(self):
        api = self.api()
        api.state({'courses': None, 'limit': 10})
        self.assertFalse((self.root() / 'cache').exists())


class Routes(unittest.TestCase):
    def test_the_feed_through_http(self):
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
                    first = call('/api/feed/state', {'courses': None, 'limit': 20})
                    self.assertEqual((first['chat']['for_you'], first['chat']['groups']), ([], []))
                    me = call('/api/chat/state', {})['me']
                    mine = call('/api/chat/op', {'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'my question', 'reply': None}})['id']
                    sync(srv.chat, elena)
                    reply = elena.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'the answer', 'reply': mine}})['id']
                    other_msg = elena.op({'kind': 'msg.post', 'body': {'ch': COURSE, 'text': 'in the course', 'reply': None}})['id']
                    sync(srv.chat, elena)
                    got = call('/api/feed/state', {'courses': [COURSE], 'limit': 20})
                    self.assertEqual([(r['id'], r['kind'], r['new']) for r in got['chat']['for_you']], [(reply, 'reply', True)])
                    self.assertEqual([(g['course'], [i['id'] for i in g['items']]) for g in got['chat']['groups']], [(COURSE, [other_msg])])
                    self.assertIsNotNone(got['files']['snap'])  # the synthetic snapshot
                    seen = call('/api/feed/seen', {'seq': got['chat']['seq'], 'snap': got['files']['snap']})
                    self.assertEqual(seen['marks'], {'seen': got['chat']['seq'], 'snap': got['files']['snap']})
                    again = call('/api/feed/state', {'courses': [COURSE], 'limit': 20})
                    self.assertEqual((again['marks'], [r['new'] for r in again['chat']['for_you']]), (seen['marks'], [False]))
                    for path, body in (('/api/feed/state', {}), ('/api/feed/state', {'courses': ['x'], 'limit': 5}), ('/api/feed/seen', {'seq': -1, 'snap': None}),
                                       ('/api/feed/seen', {})):
                        with self.assertRaises(urllib.error.HTTPError, msg=path + str(body)) as err:
                            call(path, body)
                        self.assertEqual(err.exception.code, 400)
                    self.assertTrue(me['author'])
                finally:
                    elena.shutdown()


if __name__ == '__main__':
    unittest.main()
