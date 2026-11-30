"""D211: moderation of the shared chat. A channel or a category belongs to the author of its
create event; only that author renames, describes, moves or deletes it; genesis and course
channels belong to nobody; one author has at most 10 live channels and 3 live categories; the
person's v1 id from before signing stays the person's; Block hides what a pseudonym made.

Two authors are real Ed25519 keys where the events travel between copies (forged changes, any
arrival order), as desmou.community.lan and .relay hand them to `ChatAPI.merge`; v1 events of a
second author are written into one copy's log where only the fold is under test.
"""
import json
import random
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from desmou.api.chat import ChatAPI
from desmou.community import chat as model
from desmou.community import ed25519

ME, OTHER, LEGACY = 'a' * 32, 'b' * 32, 'c' * 32
SEED_A, SEED_B = bytes(range(32)), bytes(range(32, 64))
A, B = ed25519.public_key(SEED_A).hex(), ed25519.public_key(SEED_B).hex()


def ev(kind, body, author=ME, lamport=1, at=1000):
    eid, raw = model.make_event(kind, author, lamport, at, body)
    return eid, model.parse(eid, raw)


def signed(kind, body, seed, lamport, at=1000):
    """(id, raw) of a v2 event signed by `seed`, as a peer or the relay would send it."""
    return model.make_signed_event(kind, seed, ed25519.public_key(seed).hex(), lamport, at, body)


def forged(kind, body, author, seed, lamport):
    """(id, raw) of an event that claims `author` but is signed by another key."""
    event = {'v': model.SIGNED, 'kind': kind, 'author': author, 'lamport': lamport, 'at': 1000, 'body': body}
    event['sig'] = ed25519.sign(seed, model.unsigned(event), ed25519.public_key(seed)).hex()
    raw = model.canonical(event)
    return __import__('hashlib').sha256(raw).hexdigest(), raw


def receive(api, events):
    """What lan.py and relay.py do with received bytes: verify, then merge."""
    return api.merge([(eid, raw) for eid, raw in events if model.parse(eid, raw, verify=True) is not None])


def fold(events, aliases=None):
    c, skipped = model.Chat(aliases), 0
    for eid, e in sorted(events, key=lambda x: model.order_key(*x)):
        try:
            c.apply(eid, e)
        except model.Inapplicable:
            skipped += 1
    return c, skipped


def view(structure):
    """A structure without the per-person `mine` flags (copies compare what everyone sees)."""
    return json.dumps({k: [{x: y for x, y in item.items() if x != 'mine'} for item in v] for k, v in structure.items()}, sort_keys=True)


class Creator(unittest.TestCase):
    def test_only_the_creator_changes_a_channel_or_a_category(self):
        c = model.Chat()
        cat, e = ev('category.create', {'name': 'Ομάδες'}, author=OTHER, lamport=1)
        c.apply(cat, e)
        theirs, e = ev('channel.create', {'cat': cat, 'name': 'ομάδα-α', 'topic': 'Της ομάδας'}, author=OTHER, lamport=2)
        c.apply(theirs, e)
        # Anyone still creates a channel in somebody else's category (D211 (3)).
        mine, e = ev('channel.create', {'cat': cat, 'name': 'δική-μου', 'topic': None}, lamport=3)
        c.apply(mine, e)
        refused = [('channel.rename', {'ch': theirs, 'name': 'x'}), ('channel.topic', {'ch': theirs, 'topic': 'x'}),
                   ('channel.move', {'ch': theirs, 'cat': 'cat:general', 'before': None}), ('channel.delete', {'ch': theirs}),
                   ('category.rename', {'cat': cat, 'name': 'x'}), ('category.move', {'cat': cat, 'before': None}), ('category.delete', {'cat': cat})]
        for kind, body in refused:
            before = json.dumps(c.structure(), sort_keys=True)
            with self.assertRaises(model.Inapplicable, msg=kind):
                c.apply(*ev(kind, body, lamport=4))
            self.assertEqual(json.dumps(c.structure(), sort_keys=True), before, kind)
        # The other way round: OTHER cannot change my channel, even inside OTHER's category.
        for kind, body in [('channel.rename', {'ch': mine, 'name': 'x'}), ('channel.topic', {'ch': mine, 'topic': 'x'}),
                           ('channel.move', {'ch': mine, 'cat': 'cat:general', 'before': None}), ('channel.delete', {'ch': mine})]:
            with self.assertRaises(model.Inapplicable, msg=kind):
                c.apply(*ev(kind, body, author=OTHER, lamport=5))
        # Each one changes their own.
        c.apply(*ev('channel.rename', {'ch': theirs, 'name': 'ομάδα-β'}, author=OTHER, lamport=6))
        c.apply(*ev('channel.topic', {'ch': mine, 'topic': 'Σημειώσεις'}, lamport=6))
        c.apply(*ev('channel.move', {'ch': mine, 'cat': cat, 'before': theirs}, lamport=7))
        s = c.structure(ME)
        self.assertEqual([(x['id'], x['name'], x['mine']) for x in s['channels'] if x['cat'] == cat], [(mine, 'δική-μου', True), (theirs, 'ομάδα-β', False)])
        self.assertEqual([(x['id'], x['mine']) for x in s['categories']], [('cat:general', False), (cat, False)])
        # OTHER deletes OTHER's category: my channel goes to the end of General, still mine.
        c.apply(*ev('category.delete', {'cat': cat}, author=OTHER, lamport=8))
        self.assertEqual([(x['id'], x['cat']) for x in c.structure(ME)['channels']][-2:], [(mine, 'cat:general'), (theirs, 'cat:general')])
        c.apply(*ev('channel.delete', {'ch': mine}, lamport=9))
        self.assertNotIn(mine, [x['id'] for x in c.structure()['channels']])

    def test_forged_changes_and_any_arrival_order(self):
        """Two copies receive the same signed events in different batches and orders: the same
        state, A's channel untouched by B, forgeries never stored."""
        log = []
        cat = signed('category.create', {'name': 'Εργαστήρια'}, SEED_A, 2)
        log.append(cat)
        ch = signed('channel.create', {'cat': cat[0], 'name': 'λογική', 'topic': 'Του Α'}, SEED_A, 3)
        log.append(ch)
        log.append(signed('msg.post', {'ch': ch[0], 'text': 'Γεια', 'reply': None}, SEED_A, 4))
        # B, validly signed by B, tries everything on A's objects and on ownerless ones, with low
        # and high lamports (a low one sorts before the creation: no such channel yet).
        for lamport in (1, 5, 50):
            log += [signed('channel.rename', {'ch': ch[0], 'name': 'κλεμμένο'}, SEED_B, lamport),
                    signed('channel.topic', {'ch': ch[0], 'topic': 'spam'}, SEED_B, lamport),
                    signed('channel.move', {'ch': ch[0], 'cat': 'cat:general', 'before': None}, SEED_B, lamport),
                    signed('channel.delete', {'ch': ch[0]}, SEED_B, lamport),
                    signed('category.rename', {'cat': cat[0], 'name': 'spam'}, SEED_B, lamport),
                    signed('category.move', {'cat': cat[0], 'before': None}, SEED_B, lamport),
                    signed('category.delete', {'cat': cat[0]}, SEED_B, lamport)]
        log += [signed('channel.rename', {'ch': 'ch:questions', 'name': 'spam'}, SEED_B, 6), signed('channel.delete', {'ch': 'ch:offtopic'}, SEED_B, 6),
                signed('channel.topic', {'ch': 'course:3008', 'topic': 'spam'}, SEED_B, 6), signed('category.rename', {'cat': 'cat:general', 'name': 'spam'}, SEED_B, 6)]
        # B's own channel in A's category is fine; A cannot delete it; A deletes A's category.
        bch = signed('channel.create', {'cat': cat[0], 'name': 'του-β', 'topic': None}, SEED_B, 7)
        log += [bch, signed('channel.delete', {'ch': bch[0]}, SEED_A, 8), signed('category.delete', {'cat': cat[0]}, SEED_A, 9)]
        # Forgeries: claims A, signed by B. Never verified, never stored.
        forgeries = [forged('channel.rename', {'ch': ch[0], 'name': 'πλαστό'}, A, SEED_B, 10), forged('channel.delete', {'ch': ch[0]}, A, SEED_B, 11)]
        self.assertEqual([model.parse(eid, raw, verify=True) for eid, raw in forgeries], [None, None])
        states, skipped = set(), set()
        for seed in range(6):
            items = log + forgeries
            random.Random(seed).shuffle(items)
            with tempfile.TemporaryDirectory() as root:
                api = ChatAPI(root)
                cut = random.Random(100 + seed).randrange(1, len(items))
                receive(api, items[:cut])  # two rounds: the second refolds from the disk
                receive(api, items[cut:])
                s = api.state()
                states.add(view({k: s[k] for k in ('categories', 'channels', 'courses')}))
                skipped.add(s['skipped'])
                self.assertEqual(s['events'], 5)  # cat, channel, message, B's channel, A's category deletion
                with closing(sqlite3.connect(Path(root) / 'community' / 'chat.sqlite3')) as db:
                    self.assertEqual(db.execute('SELECT count(*) FROM events').fetchone()[0], len(log))  # refused ones stay
                api.shutdown()
        self.assertEqual(len(states), 1)
        self.assertEqual(skipped, {len(log) - 5})
        s = json.loads(states.pop())
        self.assertEqual([x['id'] for x in s['categories']], ['cat:general'])
        named = {x['id']: (x['name'], x['topic'], x['cat']) for x in s['channels']}
        self.assertEqual(named[ch[0]], ('λογική', 'Του Α', 'cat:general'))
        self.assertEqual(named[bch[0]], ('του-β', None, 'cat:general'))
        self.assertEqual([named[k][0] for k in ('ch:general', 'ch:questions', 'ch:offtopic')], [None, None, None])
        self.assertEqual(s['courses'], [])
        # The same as a plain fold of the stored events, whatever their order (D184).
        parsed = [(eid, model.parse(eid, raw)) for eid, raw in log]
        for seed in range(5):
            random.Random(seed).shuffle(parsed)
            self.assertEqual(view(fold(parsed)[0].structure()), view({k: s[k] for k in s}))


class Compatibility(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def write(self, events):
        (self.root / 'community').mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.root / 'community' / 'chat.sqlite3')) as db:
            db.execute('CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY AUTOINCREMENT, id TEXT NOT NULL UNIQUE, raw BLOB NOT NULL)')
            for eid, raw in events:
                db.execute('INSERT INTO events (id, raw) VALUES (?, ?)', (eid, raw))
            db.commit()

    def test_the_persons_channels_from_before_signing_stay_theirs(self):
        """D211 (4): a v1 pseudonym (before D202) gets a key; its id is `legacy`, and what it made stays the person's."""
        (self.root / 'private').mkdir(parents=True)
        (self.root / 'private' / 'chat.json').write_text(json.dumps({'v': 1, 'author': LEGACY, 'follow': [], 'unfollow': [], 'read': {}, 'collapsed': []}))
        cat = model.make_event('category.create', LEGACY, 1, 1, {'name': 'Παλιά'})
        ch = model.make_event('channel.create', LEGACY, 2, 2, {'cat': cat[0], 'name': 'παλιό', 'topic': None})
        theirs = model.make_event('channel.create', OTHER, 3, 3, {'cat': 'cat:general', 'name': 'άλλου', 'topic': None})
        self.write([cat, ch, theirs])
        api = ChatAPI(self.root)
        s = api.state()
        self.assertEqual(api.prefs()['legacy'], LEGACY)
        self.assertEqual({x['id']: x['mine'] for x in s['channels'] if x['by']}, {ch[0]: True, theirs[0]: False})
        self.assertEqual({x['id']: x['mine'] for x in s['categories']}, {'cat:general': False, cat[0]: True})
        self.assertEqual(s['owned'], {'channels': 1, 'categories': 1})
        # The new signed key changes them; another author's channel stays refused.
        api.op({'kind': 'channel.rename', 'body': {'ch': ch[0], 'name': 'ανανεωμένο'}})
        api.op({'kind': 'channel.move', 'body': {'ch': ch[0], 'cat': 'cat:general', 'before': None}})
        api.op({'kind': 'category.rename', 'body': {'cat': cat[0], 'name': 'Νέα'}})
        with self.assertRaises(model.Inapplicable):
            api.op({'kind': 'channel.rename', 'body': {'ch': theirs[0], 'name': 'x'}})
        again = ChatAPI(self.root).state()  # the same after a restart (the alias is in the fold)
        self.assertEqual({x['id']: x['name'] for x in again['channels'] if x['by']}, {ch[0]: 'ανανεωμένο', theirs[0]: 'άλλου'})
        self.assertEqual([x['name'] for x in again['categories']], [None, 'Νέα'])
        self.assertEqual(again['skipped'], 0)
        # v1 events never go to others (D202): the alias changes nothing for any other copy.
        shared, _, _ = api.shared()
        self.assertTrue(set(shared).isdisjoint({cat[0], ch[0], theirs[0]}))

    def test_existing_logs_fold_again_alike(self):
        """D211 (5): events the rules now refuse are skipped by every copy, and stay in the log."""
        old = [signed('category.create', {'name': 'Ομάδες'}, SEED_A, 1), signed('channel.rename', {'ch': 'ch:questions', 'name': 'απορίες'}, SEED_A, 2),
               signed('channel.topic', {'ch': 'course:3008', 'topic': 'Αριθμητική'}, SEED_B, 3), signed('channel.move', {'ch': 'ch:offtopic', 'cat': 'cat:general', 'before': None}, SEED_B, 4)]
        old.append(signed('category.rename', {'cat': old[0][0], 'name': 'Του Β'}, SEED_B, 5))
        old.append(signed('msg.post', {'ch': 'ch:questions', 'text': 'Μένει', 'reply': None}, SEED_B, 6))
        self.write(old)
        api = ChatAPI(self.root)
        s = api.state()
        self.assertEqual((s['events'], s['skipped']), (2, 4))
        self.assertEqual([x['name'] for x in s['categories']], [None, 'Ομάδες'])
        self.assertEqual(s['courses'], [])
        self.assertEqual([m['text'] for m in api.messages({'ch': 'ch:questions', 'before': None, 'limit': 10})['messages']], ['Μένει'])
        shared, _, _ = api.shared()
        self.assertEqual(set(shared), {eid for eid, _ in old})  # still served to peers: they skip them too


class Limits(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_per_author_limits(self):
        api = ChatAPI(self.root)
        made = [api.op({'kind': 'channel.create', 'body': {'cat': 'cat:general', 'name': 'κανάλι-%d' % i, 'topic': None}})['id'] for i in range(10)]
        with self.assertRaises(model.Inapplicable):
            api.op({'kind': 'channel.create', 'body': {'cat': 'cat:general', 'name': 'ενδέκατο', 'topic': None}})
        self.assertEqual(api.state()['owned']['channels'], 10)
        # Others are not affected, and a deletion frees a place.
        api._append('channel.create', {'cat': 'cat:general', 'name': 'άλλου', 'topic': None}, OTHER)
        api.op({'kind': 'channel.delete', 'body': {'ch': made[0]}})
        api.op({'kind': 'channel.create', 'body': {'cat': 'cat:general', 'name': 'ενδέκατο', 'topic': None}})
        for i in range(3):
            api.op({'kind': 'category.create', 'body': {'name': 'Κατηγορία %d' % i}})
        with self.assertRaises(model.Inapplicable):
            api.op({'kind': 'category.create', 'body': {'name': 'Τέταρτη'}})
        api._append('category.create', {'name': 'Του άλλου'}, OTHER)
        self.assertEqual(api.state()['owned'], {'channels': 10, 'categories': 3})

    def test_the_limit_is_the_same_in_every_arrival_order(self):
        events = [signed('channel.create', {'cat': 'cat:general', 'name': 'κ-%d' % i, 'topic': None}, SEED_B, random.Random(i).randrange(1, 9), at=i) for i in range(13)]
        parsed = [(eid, model.parse(eid, raw)) for eid, raw in events]
        kept = set()
        for seed in range(10):
            random.Random(seed).shuffle(parsed)
            c, skipped = fold(parsed)
            kept.add(tuple(sorted(x['id'] for x in c.structure()['channels'] if x['by'])))
            self.assertEqual(skipped, 3)
        self.assertEqual(len(kept), 1)
        first = sorted(parsed, key=lambda x: model.order_key(*x))[:10]
        self.assertEqual(kept.pop(), tuple(sorted(eid for eid, _ in first)))


class Block(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_what_a_blocked_pseudonym_made_is_hidden_here(self):
        api = ChatAPI(self.root)
        cat, _ = api._append('category.create', {'name': 'Spam'}, OTHER)
        theirs, _ = api._append('channel.create', {'cat': cat, 'name': 'spam', 'topic': None}, OTHER)
        api._append('msg.post', {'ch': theirs, 'text': 'spam', 'reply': None}, OTHER)
        mine = api.op({'kind': 'channel.create', 'body': {'cat': cat, 'name': 'δικό-μου', 'topic': None}})['id']
        api.op({'kind': 'msg.post', 'body': {'ch': mine, 'text': 'Γεια', 'reply': None}})
        before = api.state()
        self.assertIn(theirs, before['stats'])
        api.set_prefs({'blocked': [OTHER]})
        s = api.state()
        self.assertEqual([x['id'] for x in s['categories']], ['cat:general'])
        self.assertNotIn(theirs, [x['id'] for x in s['channels']])
        self.assertEqual((s['channels'][-1]['id'], s['channels'][-1]['cat'], s['channels'][-1]['mine']), (mine, 'cat:general', True))
        self.assertNotIn(theirs, s['stats'])
        with self.assertRaises(model.Inapplicable):
            api.messages({'ch': theirs, 'before': None, 'limit': 10})
        self.assertEqual([m['text'] for m in api.messages({'ch': mine, 'before': None, 'limit': 10})['messages']], ['Γεια'])
        self.assertEqual((s['events'], s['skipped']), (before['events'], before['skipped']))  # a view rule: the fold is the same
        api.set_prefs({'blocked': []})
        s = api.state()
        self.assertEqual([x['id'] for x in s['categories']], ['cat:general', cat])
        self.assertEqual({x['id']: x['cat'] for x in s['channels'] if x['by']}, {mine: cat, theirs: cat})


if __name__ == '__main__':
    unittest.main()
