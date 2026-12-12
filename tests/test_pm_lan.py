"""D413, D414 (S1): the private exchange on the local network (desmou.community.pm_lan through desmou.community.lan), between two real
backends on loopback, each with its own folder, keys and local transport (so nothing reaches the other copy except through the LAN routes).

What is checked: friends made by an invitation link whose answer crosses the LAN; a post for a chosen friend, a ♥ back and its delivery
mark; a private message and a private group, unchanged; the tags reveal nothing of the names a copy reads (only the names the answering
copy wrote into, under the asker's salt); the rehearsal partners' mailboxes are never answered; junk, a browser page, a public address
and a flood are refused; an envelope of a name not asked is refused by the asker; nothing can be pushed; the switch is off by default and
off means 404. Not checked here: two computers on a real Wi-Fi (the owner's step), the relay (P6).
"""
import http.client
import json
import socket
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from desmou.api.chat import ChatAPI
from desmou.api.pm import PmAPI
from desmou.community import pm_lan


def written(api):
    db = api.outbox()._db()
    try:
        return {r[0] for r in db.execute('SELECT DISTINCT mb FROM out')}
    finally:
        db.close()


def udp_port():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


REAL_RATE = pm_lan.RATE


class TwoCopies(unittest.TestCase):
    def setUp(self):
        # D430: the rounds here run every 0.2 s, 50 times as often as in use (ROUND_EVERY, 10 s), from 127.0.0.1, the address the
        # test's own questions come from too. With the budget of use (RATE questions per address in RATE_WINDOW) a slow machine
        # fills it with the rounds alone: a round's poll is then refused after its tags (the post never crosses) and the test's own
        # question gets 429 (seen on Windows, Python 3.11, at adf62aa). So the budget is scaled with the rounds, 50 times as large;
        # the flood check asks under the budget of use.
        rate = mock.patch.object(pm_lan, 'RATE', REAL_RATE * 50)
        rate.start()
        self.addCleanup(rate.stop)
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        ports = udp_port(), udp_port()
        self.copies = []
        for i, (key, name) in enumerate((('a', 'Ruth Test'), ('b', 'Noor Test'))):
            chat = ChatAPI(root / key)
            api = PmAPI(root / key, chat, name=name, color='#2888c7')
            chat.pm_provider = api
            chat.lan_options = {'port': ports[i], 'targets': [('127.0.0.1', ports[1 - i])], 'interval': 0.2, 'round_every': 0.2, 'bind_host': '127.0.0.1'}
            self.copies.append((chat, api))
        (self.ca, self.a), (self.cb, self.b) = self.copies

    def tearDown(self):
        for chat, _ in self.copies:
            chat.shutdown()
            chat.close()
        self.temp.cleanup()

    def on(self):
        for chat, api in self.copies:
            chat._lan_set(True)
            api.posts_lan({'on': True})

    def until(self, check, seconds=20):
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            self.a.sync({})
            self.b.sync({})
            if check():
                return True
            time.sleep(0.1)
        return False

    def befriend(self):
        self.b.accept({'link': self.a.invite({})['invites'][0]['link']})
        self.assertTrue(self.until(lambda: any(f['id'] == self.bid for f in self.a.view()['friends'])), 'the invitation’s answer crossed the LAN')

    @property
    def aid(self):
        return self.a.keys()[1].hex()

    @property
    def bid(self):
        return self.b.keys()[1].hex()

    def ask(self, chat, name, body, headers=None, *, method='POST'):
        port = chat.lan.server.server_port
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        # A refusal can close the connection on headers alone. With separate sends the
        # body can arrive after that close on Windows (10053), hiding the HTTP status.
        fields = {'Host': f'127.0.0.1:{port}', 'Content-Type': 'application/json',
                  'Content-Length': str(len(data)), **(headers or {})}
        request = f'{method} {pm_lan.PREFIX}{name} HTTP/1.1\r\n'
        request += ''.join(f'{key}: {value}\r\n' for key, value in fields.items()) + '\r\n'
        with socket.create_connection(('127.0.0.1', port), timeout=5) as conn:
            conn.sendall(request.encode('ascii') + data)
            with http.client.HTTPResponse(conn) as response:
                response.begin()
                raw = response.read()
                return response.status, (json.loads(raw) if raw else None)

    def test_off_by_default_and_off_means_nothing_is_answered(self):
        self.assertFalse(self.a.posts_view()['lan']['on'])
        self.ca._lan_set(True)
        self.assertEqual(self.ask(self.ca, 'tags', {'salt': '00' * 16})[0], 404)
        self.a.posts_lan({'on': True})
        self.assertEqual(self.ask(self.ca, 'tags', {'salt': '00' * 16})[0], 200)

    def test_friends_posts_likes_messages_and_groups_cross_the_lan(self):
        self.on()
        self.befriend()
        post = self.a.posts_create({'text': 'πάνω από το τοπικό δίκτυο', 'share': None, 'media': [], 'audience': [self.bid]})['post']
        self.assertTrue(self.until(lambda: any(p['id'] == post['id'] for p in self.b.posts_list({'who': None})['posts'])), 'the post arrived')
        self.assertTrue(self.until(lambda: self.a.posts_list({'who': 'me'})['posts'][0]['audience']['delivered'] == 1), 'a key served is a key delivered')
        self.b.posts_like({'id': post['id'], 'on': True})
        self.assertTrue(self.until(lambda: len(self.a.posts_list({'who': 'me'})['posts'][0]['likes']) == 1), 'the ♥ came back')
        self.b.send({'to': self.aid, 'text': 'ένα ιδιωτικό μήνυμα'})
        self.assertTrue(self.until(lambda: any(m['text'] == 'ένα ιδιωτικό μήνυμα' for m in self.a.thread({'id': self.bid})['messages'])))
        gid = self.a.group_create({'name': 'Εργαστήριο', 'members': [self.bid]})['id']
        self.assertTrue(self.until(lambda: any(g['id'] == gid for g in self.b.view()['groups'])), 'the invitation to the group crossed')
        self.b.group_accept({'id': gid})
        self.assertTrue(self.until(lambda: any(not g.get('rekey') for g in self.a.view()['groups'])))
        self.b.group_send({'id': gid, 'ch': 'general', 'text': 'γεια στην ομάδα'})
        self.assertTrue(self.until(lambda: any(m['text'] == 'γεια στην ομάδα' for m in self.a.group_thread({'id': gid, 'ch': 'general'})['messages'])))
        self.assertGreater(self.a.posts_view()['lan']['fetched'], 0)
        self.assertGreater(self.b.posts_view()['lan']['served'], 0)

    def test_the_tags_reveal_nothing_of_what_a_copy_reads(self):
        self.on()
        self.befriend()
        self.a.posts_create({'text': 'x', 'share': None, 'media': [], 'audience': [self.bid]})
        self.assertTrue(self.until(lambda: bool(self.b.posts_list({'who': None})['posts'])))
        salt = bytes.fromhex('5a' * 16)
        status, answer = self.ask(self.cb, 'tags', {'salt': salt.hex()})
        self.assertEqual(status, 200)
        wrote = written(self.b)
        self.assertEqual(set(answer['tags']), {pm_lan.tag(salt, mb) for mb in wrote}, 'only the names Noor wrote into')
        received_only = self.b.lan_reading() - wrote
        self.assertTrue(received_only, 'Noor reads names she never wrote into (Ruth’s side of the conversation, the pieces)')
        self.assertFalse({pm_lan.tag(salt, mb) for mb in received_only} & set(answer['tags']), 'and those never appear in her answer')
        other = bytes.fromhex('a5' * 16)
        again = self.ask(self.cb, 'tags', {'salt': other.hex()})[1]['tags']
        self.assertFalse(set(again) & set(answer['tags']), 'a fresh salt: the answers cannot be matched with each other')
        # a name nobody wrote into: polling it gives nothing
        self.assertEqual(self.ask(self.cb, 'poll', {'mbs': ['0' * 32], 'after': 0})[1]['envs'], [])

    def test_the_rehearsal_partners_are_never_answered(self):
        self.on()
        self.a.posts_rehearsal({'on': True, 'lang': 'en'})
        salt = bytes(16)
        tags = set(self.ask(self.ca, 'tags', {'salt': salt.hex()})[1]['tags'])
        partner_written = set(self.a.lan_reading()) - written(self.a)  # the names Despina and Ermioni write into for the person
        self.assertTrue(partner_written)
        self.assertFalse({pm_lan.tag(salt, mb) for mb in partner_written} & tags, 'what Despina and Ermioni wrote is not served')

    def test_junk_a_page_a_flood_and_a_push_are_refused(self):
        self.on()
        for body, status in ((b'{"salt":"zz"}', 400), (b'[]', 400), (b'{"salt":"' + b'0' * 32 + b'","x":1}', 400), (b'x' * 20000, 400)):
            self.assertEqual(self.ask(self.ca, 'tags', body)[0], status, body[:20])
        for body in ({'mbs': [], 'after': 0}, {'mbs': ['0' * 32] * 2, 'after': 0}, {'mbs': ['0' * 31], 'after': 0}, {'mbs': ['0' * 32], 'after': -1},
                     {'mbs': ['%032x' % i for i in range(65)], 'after': 0}, {'mbs': ['0' * 32]}):
            self.assertEqual(self.ask(self.ca, 'poll', body)[0], 400, body)
        self.assertEqual(self.ask(self.ca, 'tags', {'salt': '00' * 16}, {'Origin': 'https://evil.example'})[0], 403, 'never a page of a browser')
        self.assertEqual(self.ask(self.ca, 'tags', {'salt': '00' * 16}, {'Content-Type': 'text/plain'})[0], 400)
        self.assertEqual(self.ask(self.ca, 'push', {'envs': []})[0], 405, 'nothing can be pushed')
        self.assertEqual(self.ask(self.ca, 'poll', {}, method='PUT')[0], 405)
        limiter = self.ca.lan.server.pm_limit
        with mock.patch.object(pm_lan, 'RATE', REAL_RATE):
            with limiter.lock:
                limiter.seen.pop('127.0.0.1', None)  # the flood starts from a fresh budget of use
            statuses = [self.ask(self.ca, 'tags', {'salt': '00' * 16})[0] for _ in range(REAL_RATE + 5)]
        self.assertIn(429, statuses, 'a flood is limited per address')

    def test_an_answer_off_the_protocol_stops_the_round(self):
        self.on()
        self.befriend()
        reading = sorted(self.a.lan_reading())

        class Provider:
            def lan_reading(self):
                return set(reading)

            def lan_take(self, envelopes):
                raise AssertionError('nothing is taken from a bad answer')

        def liar(name, body):
            if name == 'tags':
                return {'tags': [pm_lan.tag(bytes.fromhex(body['salt']), reading[0])]}
            return {'envs': [[1, json.dumps({'v': 1, 'mb': '1' * 32, 'e': '0' * 64, 'ct': 'AA'}, separators=(',', ':'))]], 'head': 1, 'more': False}
        with self.assertRaises(pm_lan.PeerError):
            pm_lan.exchange(liar, Provider(), {})
        for bad in ({'tags': 'x'}, {'tags': ['zz']}, {'tags': [], 'x': 1}):
            with self.assertRaises(pm_lan.PeerError):
                pm_lan.exchange(lambda n, b, bad=bad: bad, Provider(), {})


if __name__ == '__main__':
    unittest.main()
