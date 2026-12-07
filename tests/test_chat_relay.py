"""D204/D205: the chat through the owner's Cloudflare Worker, without Cloudflare.

The Worker's own code (relay/desmou-chat/src/chat.js: the front door and every check) runs here in
Node with an in-memory store (relay/desmou-chat/dev/local.js); two DesMou copies with different
data roots and no local-network connection talk only through it. Skipped without Node."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock
from urllib.request import Request, urlopen

from desmou import legacy
from desmou.api.chat import ChatAPI
from desmou.community import chat as model
from desmou.community import ed25519
from desmou.community.relay import ENV, relay_url

ROOT = Path(__file__).resolve().parents[1]
RELAY = ROOT / 'relay' / 'desmou-chat'


def wait(condition, timeout=20):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.05)
    return False


class Address(unittest.TestCase):
    def test_https_only(self):
        self.assertEqual(relay_url({ENV: 'https://desmou-chat.example.workers.dev/'}), 'https://desmou-chat.example.workers.dev')
        self.assertEqual(relay_url({ENV: 'http://127.0.0.1:8787'}), 'http://127.0.0.1:8787')
        for bad in ('http://desmou-chat.example.workers.dev', 'http://localhost:8787', 'http://127.0.0.1', 'ftp://x.org',
                    'https://x.org/path', 'https://x.org/?a=1', 'https://user:pw' + chr(64) + 'x.org', 'https://', 'javascript:alert(1)', ' '):
            self.assertIsNone(relay_url({ENV: bad}), bad)
        with mock.patch('desmou.community.relay.DEFAULT_URL', ''):
            self.assertIsNone(relay_url({}))

    def test_not_offered_without_an_address(self):
        with tempfile.TemporaryDirectory() as root, mock.patch.dict(os.environ, {ENV: ''}), mock.patch('desmou.community.relay.DEFAULT_URL', ''):
            api = ChatAPI(root)
            self.assertEqual(api.state()['relay'], {'mode': 'internet', 'on': False, 'available': False, 'host': None})
            with self.assertRaises(ValueError):
                api.set_prefs({'relay': True})

    def test_the_owners_relay_is_built_in_and_not_contacted_until_turned_on(self):
        """D210: the deployed Worker's address; offered with nothing to set up, off by default.
        D333, D334: the Worker `desmou-chat` on the owner's account (its workers.dev subdomain `desmou-ntua`)."""
        from desmou.community import relay
        address = 'https://desmou-chat.desmou-ntua.workers.dev'
        self.assertEqual(relay.DEFAULT_URL, address)
        with mock.patch.dict(os.environ, {ENV: ''}):
            self.assertEqual(relay_url(), address)
        with tempfile.TemporaryDirectory() as root, mock.patch.dict(os.environ, {ENV: ''}):
            api = ChatAPI(root)
            self.assertEqual(api.state()['relay'], {'mode': 'internet', 'on': False, 'available': True, 'host': address[len('https://'):]})
            self.assertIsNone(api.relay)
            api.shutdown()


class Fixtures(unittest.TestCase):
    def test_worker_fixtures_are_desmou_events(self):
        """relay/desmou-chat/test/fixtures.json: signed by DesMou's code with a fixed test seed."""
        fixtures = json.loads((RELAY / 'test' / 'fixtures.json').read_text(encoding='utf-8'))
        seed = hashlib.sha256((legacy.PREV_LAN_APP + ' relay test fixture (not a secret)').encode()).digest()  # D381: the seed's text is what it was when the events were signed
        self.assertEqual(fixtures['author'], ed25519.public_key(seed).hex())
        for eid, text in fixtures['valid'].items():
            event = model.parse(eid, text.encode('utf-8'), verify=True)
            self.assertIsNotNone(event)
            again, raw = model.make_signed_event(event['kind'], seed, event['author'], event['lamport'], event['at'], event['body'])
            self.assertEqual((again, raw.decode('utf-8')), (eid, text))

    def test_thread_fixtures(self):
        """D340: the thread events of the Worker's tests are DesMou's (valid, and signed but outside the grammar)."""
        threads = json.loads((RELAY / 'test' / 'fixtures.json').read_text(encoding='utf-8'))['threads']
        ((eid, text),) = threads['valid'].items()
        event = model.parse(eid, text.encode('utf-8'), verify=True)
        self.assertEqual((event['kind'], event['body']['ch']), ('msg.post', 'exam:3008:2025:winter-degree'))
        for key in ('at_the_bound', 'too_long'):  # the Worker's bound is 80 characters; DesMou's own grammar is stricter than both
            ((eid, text),) = threads[key].items()
            self.assertIsNone(model.parse(eid, text.encode('utf-8'), verify=True), key)


@unittest.skipUnless(shutil.which('node'), 'Node.js runs the Worker code')
class ThroughTheWorker(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.node = subprocess.Popen([shutil.which('node'), str(RELAY / 'dev' / 'local.js')], stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True, cwd=str(RELAY))
        port = int(self.node.stdout.readline().strip())
        self.url = 'http://127.0.0.1:%d' % port
        self.env = mock.patch.dict(os.environ, {ENV: self.url})
        self.env.start()
        self.a, self.b = ChatAPI(Path(self.temp.name) / 'a'), ChatAPI(Path(self.temp.name) / 'b')
        for api in (self.a, self.b):
            api.relay_options = {'interval': 0.2}

    def tearDown(self):
        self.a.shutdown()
        self.b.shutdown()
        self.env.stop()
        self.node.kill()
        self.node.wait()
        self.node.stdout.close()
        self.node.stderr.close()
        self.temp.cleanup()

    def general(self, api):
        return [(m['author'], m['text']) for m in api.messages({'ch': 'ch:general', 'before': None, 'limit': 200})['messages']]

    def post(self, api, text):
        return api.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': text, 'reply': None}})['id']

    def test_two_copies_talk_through_the_worker(self):
        a_msg = self.post(self.a, 'Γεια από το σπίτι μου')
        self.a.op({'kind': 'profile.set', 'body': {'name': 'Απομακρυσμένη', 'color': model.COLORS[5]}})
        self.post(self.b, 'Γεια από άλλη πόλη')
        self.assertTrue(self.a.state()['relay']['available'])
        self.a.set_prefs({'relay': True})
        self.b.set_prefs({'relay': True})
        a_author = self.a.state()['me']['author']
        self.assertTrue(wait(lambda: len(self.general(self.a)) == 2 and len(self.general(self.b)) == 2), (self.general(self.a), self.general(self.b)))
        self.assertEqual(self.general(self.a), self.general(self.b))
        self.assertEqual(self.b.state()['profiles'][a_author]['name'], 'Απομακρυσμένη')
        self.a.op({'kind': 'profile.set', 'body': {'name': 'Νέο όνομα', 'color': model.COLORS[6]}})
        self.a.op({'kind': 'msg.delete', 'body': {'msg': a_msg}})
        self.assertTrue(wait(lambda: self.b.state()['profiles'][a_author]['name'] == 'Νέο όνομα'
                             and [t for _, t in self.general(self.b)] == ['Γεια από άλλη πόλη']))
        status = self.b.state()['relay']
        self.assertTrue(status['on'] and status['available'] and status['host'] == '127.0.0.1' and status['error'] is None, status)
        self.assertGreaterEqual(status['received'], 3)
        self.assertGreaterEqual(self.a.state()['relay']['sent'], 4)
        self.b.set_prefs({'relay': False})
        self.assertIsNone(self.b.relay)
        self.assertEqual(self.b.state()['relay'], {'mode': 'internet', 'on': False, 'available': True, 'host': '127.0.0.1'})

    def test_a_thread_crosses_the_unchanged_worker(self):
        """D340 (D6): a thread is a message to a channel id of a new shape; the Worker needs no change, and a message
        to a channel id of no grammar (the Worker keeps it, every copy drops it) does not stop the round."""
        thread = 'exam:3008:2025:winter-degree'
        first = self.a.op({'kind': 'msg.post', 'body': {'ch': thread, 'text': 'Θέμα 2;', 'reply': None}})['id']
        self.a.set_prefs({'relay': True})
        self.b.set_prefs({'relay': True})
        texts = lambda api: [m['text'] for m in api.messages({'ch': thread, 'before': None, 'limit': 50})['messages']]
        self.assertTrue(wait(lambda: texts(self.b) == ['Θέμα 2;']), texts(self.b))
        self.b.op({'kind': 'msg.post', 'body': {'ch': thread, 'text': 'Με Laplace.', 'reply': first}})
        self.assertTrue(wait(lambda: texts(self.a) == ['Θέμα 2;', 'Με Laplace.']), texts(self.a))
        for api in (self.a, self.b):
            self.assertEqual([(t['id'], t['count']) for t in api.state()['threads']], [(thread, 2)])
        self.assertEqual(self.a.messages({'ch': thread, 'before': None, 'limit': 50})['messages'][1]['reply']['id'], first)
        # A signed message to an id outside the grammar but inside the Worker's bound: kept by the Worker, dropped by both copies.
        fixtures = json.loads((RELAY / 'test' / 'fixtures.json').read_text(encoding='utf-8'))['threads']
        body = json.dumps({'events': fixtures['at_the_bound']}).encode()
        with urlopen(Request(self.url + '/v1/events', data=body, headers={'Content-Type': 'application/json'}, method='POST'), timeout=5) as r:
            self.assertEqual(json.loads(r.read()), {'accepted': 1, 'known': 0, 'rejected': 0, 'full': 0})
        self.a.op({'kind': 'msg.post', 'body': {'ch': 'ch:general', 'text': 'after the strange one', 'reply': None}})
        self.assertTrue(wait(lambda: self.general(self.b) == [(self.a.state()['me']['author'], 'after the strange one')]), self.general(self.b))
        self.assertEqual([self.b.state()['events'], self.b.state()['skipped']], [self.a.state()['events'], 0])

    def test_the_worker_refuses_a_forgery(self):
        self.a.set_prefs({'relay': True})
        seed, other = os.urandom(32), os.urandom(32)
        author = ed25519.public_key(seed).hex()
        event = {'v': 2, 'kind': 'msg.post', 'author': author, 'lamport': 1, 'at': 1, 'body': {'ch': 'ch:general', 'text': 'forged', 'reply': None}}
        event['sig'] = ed25519.sign(other, model.unsigned(event)).hex()
        raw = model.canonical(event)
        body = json.dumps({'events': {hashlib.sha256(raw).hexdigest(): raw.decode('utf-8')}}).encode()
        with urlopen(Request(self.url + '/v1/events', data=body, headers={'Content-Type': 'application/json'}, method='POST'), timeout=5) as r:
            self.assertEqual(json.loads(r.read()), {'accepted': 0, 'known': 0, 'rejected': 1, 'full': 0})
        self.post(self.b, 'real')
        self.b.set_prefs({'relay': True})
        self.assertTrue(wait(lambda: len(self.general(self.a)) == 1))
        time.sleep(0.5)
        self.assertEqual([t for _, t in self.general(self.a)], ['real'])

    def test_resume_after_restart(self):
        self.a.set_prefs({'relay': True})
        self.a.shutdown()
        again = ChatAPI(self.a.paths.root)
        again.relay_options = {'interval': 0.2}
        try:
            again.lan_resume()
            self.assertTrue(again.state()['relay']['on'])
            self.assertIsNone(again.lan)  # only what the person turned on
        finally:
            again.shutdown()


if __name__ == '__main__':
    unittest.main()
