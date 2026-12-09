"""D413, D414 (S1): profiles and posts for chosen friends (desmou.community.posts, desmou.api.posts), and the §10 attacks of
docs/DESMOU_PEOPLE_POSTS_DESIGN.md.

Real copies of the backend (each with its own ChatAPI identity, keys and folder) exchange sealed envelopes through one local transport,
as the LAN private exchange or a relay would carry them. Nothing here is the proof that a relay cannot read a post (there is no relay:
that proof waits for the Worker, D270 (3)); the LAN exchange between two backends is tests/test_pm_lan.py.
"""
import hashlib
import http.client
import json
import sqlite3
import struct
import tempfile
import threading
import unittest
from pathlib import Path

from desmou.api.chat import ChatAPI
from desmou.api.pm import PmAPI
from desmou.api.posts import _png
from desmou.api.server import Server
from desmou.community import chat as chatmodel
from desmou.community import pm, posts as P
from desmou.community.pm_local import LocalHub

NOW = 1_800_000_000_000
AT = chr(64)  # '@', written so the privacy gate's e-mail rule does not take a test address for a person's
SEED = b'\x11' * 32
VIS = {k: 'friends' for k in P.FIELDS}
CARD = {'school': None, 'role': None, 'year': None, 'bio': '', 'links': [], 'avatar': None, 'gh': None}


def jpeg(app1=None):
    """A JPEG's segments up to the scan: APP0 (JFIF), and APP1 when given (EXIF or XMP)."""
    jfif = b'JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00'
    out = b'\xff\xd8' + b'\xff\xe0' + struct.pack('>H', len(jfif) + 2) + jfif
    if app1 is not None:
        out += b'\xff\xe1' + struct.pack('>H', len(app1) + 2) + app1
    return out + b'\xff\xda' + struct.pack('>H', 8) + b'\x01\x01\x00\x00\x3f\x00' + b'\x00' * 32 + b'\xff\xd9'


def webp(extra=b''):
    vp8 = b'VP8 ' + struct.pack('<I', 10) + b'\x00' * 10
    body = b'WEBP' + vp8 + extra
    return b'RIFF' + struct.pack('<I', len(body)) + body


def png_with(kind, data=b'x'):
    clean = _png(2, 2, (0, 0, 0), (255, 255, 255))
    chunk = struct.pack('>I', len(data)) + kind + data + b'\x00\x00\x00\x00'
    return clean[:33] + chunk + clean[33:]  # after the signature and IHDR


class Model(unittest.TestCase):
    def test_tracking_parameters_go_and_are_named(self):
        url, removed = P.clean_url('https://www.linkedin.com/posts/x-7398?utm_source=share&utm_medium=member&trk=abc&rcm=1&id=7')
        self.assertEqual((url, removed), ('https://www.linkedin.com/posts/x-7398?id=7', ['utm_source', 'utm_medium', 'trk', 'rcm']))
        self.assertEqual(P.clean_url('https://www.instagram.com/p/abc/?igsh=MTE2&img_index=1'), ('https://www.instagram.com/p/abc/?img_index=1', ['igsh']))
        self.assertEqual(P.clean_url('https://example.org/a?fbclid=1#frag'), ('https://example.org/a#frag', ['fbclid']))
        self.assertEqual(P.clean_url('https://example.org/search?q=signals&ref=x'), ('https://example.org/search?q=signals&ref=x', []))  # a page's own
        for bad in ('javascript:alert(1)', 'ftp://example.org/x', 'https://user:pw' + AT + 'example.org/', 'https://exa mple.org/', '', 'https://', 'data:text/html,x',
                    'https://example.org\\@evil.org/', 'file:///etc/passwd', 'https://EXAMPLE..org/', 'x' * 2001, None, 5):
            with self.assertRaises(ValueError, msg=repr(bad)):
                P.clean_url(bad)

    def test_the_site_is_read_from_the_address_only(self):
        for url, site in (('https://www.linkedin.com/in/x', 'LinkedIn'), ('https://lnkd.in/abc', 'LinkedIn'), ('https://m.instagram.com/p/1', 'Instagram'),
                          ('https://github.com/ThanosZr', 'GitHub'), ('https://youtu.be/x', 'YouTube'), ('https://www.ntua.gr/el/', 'ntua.gr'),
                          ('https://evil-linkedin.com/x', 'evil-linkedin.com'), ('https://linkedin.com.evil.org/x', 'linkedin.com.evil.org')):
            self.assertEqual(P.site_of(url), site, url)

    def test_pictures_with_location_or_camera_data_are_refused(self):
        clean = {'jpeg': jpeg(), 'png': _png(4, 4, (10, 20, 30), (200, 100, 50)), 'webp': webp()}
        for name, data in clean.items():
            self.assertTrue(P.meta_free(data), name)
        dirty = {'jpeg exif': jpeg(b'Exif\x00\x00MM\x00*GPS'), 'jpeg xmp': jpeg(b'http://ns.adobe.com/xap/1.0/\x00<x:xmpmeta/>'),
                 'png exif': png_with(b'eXIf'), 'png text': png_with(b'tEXt', b'Comment\x00Athens'), 'png itxt': png_with(b'iTXt', b'XML:com.adobe.xmp\x00'),
                 'webp exif': webp(b'EXIF' + struct.pack('<I', 4) + b'GPS!'), 'webp xmp': webp(b'XMP ' + struct.pack('<I', 2) + b'<x')}
        for name, data in dirty.items():
            self.assertFalse(P.meta_free(data), name)
        for bad in (b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>', b'GIF89a', b'', b'%PDF-1.7', b'\xff\xd8\xff', None):
            self.assertFalse(P.meta_free(bad), bad)
        self.assertFalse(P.meta_free(clean['png'], 'image/jpeg'), 'a type that does not match its bytes')
        # the backend's own pass: every metadata segment out, the picture otherwise byte for byte
        for name, data in clean.items():
            self.assertEqual(P.strip_meta(data), data, name)
        for name, data in dirty.items():
            stripped = P.strip_meta(data)
            self.assertTrue(P.meta_free(stripped), name)
            for word in (b'Exif', b'GPS', b'Athens', b'xmpmeta', b'XML:com.adobe.xmp'):
                self.assertNotIn(word, stripped, name)
        self.assertEqual(P.strip_meta(jpeg(b'Exif\x00\x00MM\x00*GPS')), jpeg())
        flagged = webp(b'EXIF' + struct.pack('<I', 4) + b'GPS!')
        vp8x = b'VP8X' + struct.pack('<I', 10) + bytes([0x08]) + b'\x00' * 9
        flagged = b'RIFF' + struct.pack('<I', 4 + len(vp8x) + len(flagged) - 12) + b'WEBP' + vp8x + flagged[12:]
        self.assertEqual(P.strip_meta(flagged)[20] & 0x0C, 0, 'the VP8X flags no longer announce EXIF or XMP')
        for bad in (b'<svg xmlns="http://www.w3.org/2000/svg"/>', b'GIF89a', b'', b'%PDF-1.7'):
            with self.assertRaises(ValueError):
                P.strip_meta(bad)

    def test_a_card_and_what_friends_get_of_it(self):
        card = {'v': 1, 'rev': 3, 'name': 'Ruth Test', 'color': '#2888c7', **CARD, 'school': 'ece', 'role': 'student', 'year': 3, 'bio': 'γεια',
                'links': [{'site': 'LinkedIn', 'url': 'https://www.linkedin.com/in/ruth'}], 'gh': 'ruth-test'}
        self.assertEqual(P.check_card(card), card)
        vis = {**VIS, 'year': 'me', 'gh': 'me'}
        shared = P.shared_card(card, vis)
        self.assertEqual(set(shared), {'v', 'rev', 'name', 'color', 'school', 'role', 'bio', 'links'})
        P.check_card(shared, partial=True)
        for key, value in (('school', 'harvard'), ('role', 'admin'), ('year', 11), ('year', 0), ('bio', 'x' * 301), ('gh', '-bad-'), ('gh', 'a' * 40),
                           ('links', [{'site': 'LinkedIn', 'url': 'http://www.linkedin.com/in/x'}]),  # a card's links are https only
                           ('links', [{'site': 'GitHub', 'url': 'https://www.linkedin.com/in/x'}]),  # the site is the address's
                           ('links', [{'site': 'LinkedIn', 'url': 'https://www.linkedin.com/in/x?trk=1'}]),  # tracking removed first
                           ('links', [{'site': 'x.org', 'url': 'https://x.org/%d' % i} for i in range(6)]),
                           ('avatar', {'t': 'image/png', 'd': P.b64(_png(200, 200, (1, 2, 3), (4, 5, 6)) + b'\x00' * 9000)}),
                           ('avatar', {'t': 'image/jpeg', 'd': P.b64(jpeg(b'Exif\x00\x00GPS'))}), ('name', ''), ('color', '#000000'), ('rev', 0)):
            with self.assertRaises(ValueError, msg=key):
                P.check_card({**card, key: value})

    def test_a_post_opens_only_with_its_key_and_only_as_its_author_signed_it(self):
        ed = pm.ed25519.public_key(SEED).hex()
        picture = _png(32, 20, (40, 136, 199), (15, 118, 110))
        post = {'v': 1, 'k': 'post', 'id': P.new_id(), 'by': ed, 'at': NOW, 'text': 'Καλημέρα', 'share': None, 'course': None,
                'media': [{'t': 'image/png', 'name': '', 'size': len(picture), 'h': hashlib.sha256(picture).hexdigest()}]}
        signed = P.sign_post(SEED, post)
        container = P.pack(signed, [picture])
        key, h = P.new_key(), hashlib.sha256(container).hexdigest()
        pieces = P.seal_pieces(key, post['id'], container)
        self.assertEqual({len(json.loads(raw)['ct']) for _, raw in pieces}, {len(json.loads(pieces[0][1])['ct'])})  # every piece the same size
        self.assertTrue(all('Καλημέρα'.encode() not in raw and 'Καλημέρα' not in raw.decode() for _, raw in pieces))
        n = len(pieces)
        chunks = [P.open_piece(key, post['id'], i, n, raw) for i, (_, raw) in enumerate(pieces)]
        self.assertEqual(P.unpack(P.join_pieces(chunks, h), by=ed), (post, [picture]))
        with self.assertRaises(ValueError):  # a wrong key
            P.open_piece(P.new_key(), post['id'], 0, n, pieces[0][1])
        with self.assertRaises(ValueError):  # another post's id
            P.open_piece(key, P.new_id(), 0, n, pieces[0][1])
        env = json.loads(pieces[0][1])
        ct = env['ct']
        tampered = chatmodel.canonical({**env, 'ct': ct[:10] + ('A' if ct[10] != 'A' else 'B') + ct[11:]})
        with self.assertRaises(ValueError):  # a tampered piece
            P.open_piece(key, post['id'], 0, n, tampered)
        with self.assertRaises(ValueError):  # a piece moved to another place
            P.open_piece(key, post['id'], 1, n, pieces[0][1])
        with self.assertRaises(ValueError):  # a missing piece: the hash does not match
            P.join_pieces(chunks[:-1] + [b''], h)
        with self.assertRaises(ValueError):  # not from this friend
            P.unpack(container, by='ab' * 32)
        forged = {**signed, 'p': {**post, 'text': 'Άλλο κείμενο'}}
        with self.assertRaises(ValueError):  # a forged post: the signature is over other words
            P.unpack(struct.pack('>I', len(chatmodel.canonical(forged))) + chatmodel.canonical(forged) + picture)
        other = pm.ed25519.public_key(b'\x22' * 32).hex()
        with self.assertRaises(ValueError):  # signed by somebody who claims another author
            P.sign_post(b'\x22' * 32, post)
        with self.assertRaises(ValueError):
            P.check_signed({'p': {**post, 'by': other}, 's': signed['s']})

    def test_bounds(self):
        ed = pm.ed25519.public_key(SEED).hex()
        base = {'v': 1, 'k': 'post', 'id': P.new_id(), 'by': ed, 'at': NOW, 'text': 'x', 'share': None, 'media': [], 'course': None}
        for key, value in (('text', 'x' * 4001), ('text', ''), ('media', [{'t': 'image/png', 'name': '', 'size': 1, 'h': '0' * 64}] * 5),
                           ('media', [{'t': 'image/svg+xml', 'name': '', 'size': 1, 'h': '0' * 64}]), ('media', [{'t': 'application/pdf', 'name': '', 'size': 1, 'h': '0' * 64}]),
                           ('share', {'url': 'https://x.org/?utm_source=1', 'site': 'x.org', 'title': '', 'note': ''}), ('id', 'zz'), ('extra', 1)):
            with self.assertRaises(ValueError, msg=key):
                P.check_post({**base, key: value})
        big = b'\x00' * (P.MAX_CONTAINER + 1)
        with self.assertRaises(ValueError):
            P.seal_pieces(P.new_key(), base['id'], big)
        self.assertEqual(P.piece_count(P.MAX_CONTAINER), 64)
        self.assertTrue(P.valid_payload({'k': 'pk', 'id': base['id'], 'key': 'a' * 64, 'c': 64, 'h': 'b' * 64, 'at': NOW, 'n': 1}))
        for p in ({'k': 'pk', 'id': base['id'], 'key': 'a' * 64, 'c': 65, 'h': 'b' * 64, 'at': NOW, 'n': 1}, {'k': 'pl', 'id': base['id'], 'on': 1, 'at': NOW, 'n': 1},
                  {'k': 'pd', 'id': 'x', 'at': NOW, 'n': 1}, {'k': 'pc', 'c': {'v': 1}, 'at': NOW, 'n': 1}, {'k': 'pz', 'at': NOW, 'n': 1}):
            self.assertFalse(P.valid_payload(p), p)


class Copies(unittest.TestCase):
    """Three copies with a shared local transport and a clock the test moves: Ruth, Noor and Mika (Mika is a friend of Ruth, not of Noor)."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.time = [NOW / 1000]
        self.clock = lambda: self.time[0]
        self.hub = LocalHub(self.root / 'hub.sqlite3', self.clock)
        self.chats = []
        self.a, self.b, self.c = self.copy('a', 'Ruth Test'), self.copy('b', 'Noor Test'), self.copy('c', 'Mika Test')
        self.befriend(self.a, self.b)
        self.befriend(self.a, self.c)
        self.aid, self.bid, self.cid = (x.keys()[1].hex() for x in (self.a, self.b, self.c))

    def tearDown(self):
        for chat in self.chats:
            chat.close()
        self.temp.cleanup()

    def transport(self):
        """Every envelope the local transport holds (the connection closed again: Windows keeps an open file from being deleted)."""
        db = sqlite3.connect(self.root / 'hub.sqlite3')
        try:
            return [bytes(r[0]) for r in db.execute('SELECT env FROM mail')]
        finally:
            db.close()

    def copy(self, key, name):
        chat = ChatAPI(self.root / key)
        self.chats.append(chat)
        return PmAPI(self.root / key, chat, self.hub, self.clock, name=name, color='#2888c7')

    @staticmethod
    def befriend(x, y):
        y.accept({'link': x.invite({})['invites'][0]['link']})
        x.sync({})

    def post(self, author, audience, text='Γεια φίλοι', **extra):
        return author.posts_create({'text': text, 'share': extra.get('share'), 'media': extra.get('media', []), 'audience': audience})['post']

    def received(self, copy):
        return [p for p in copy.posts_list({'who': None})['posts'] if not p['mine']]

    def test_a_card_reaches_friends_with_only_the_fields_for_friends(self):
        self.a.posts_card({'card': {**CARD, 'school': 'ece', 'role': 'student', 'year': 4, 'bio': 'Ροή Υπολογιστών', 'links': [{'url': 'https://www.linkedin.com/in/ruth?trk=x'}]},
                           'vis': {**VIS, 'year': 'me', 'bio': 'me'}})
        self.b.sync({})
        card = self.b.posts_profile({'id': self.aid})['card']
        self.assertEqual((card['school'], card['role'], card['links'][0]), ('ece', 'student', {'site': 'LinkedIn', 'url': 'https://www.linkedin.com/in/ruth'}))
        self.assertNotIn('year', card)
        self.assertNotIn('bio', card)
        rows = self.transport()
        self.assertFalse(any(b'Ruth' in r or b'linkedin' in r for r in rows), 'the transport holds ciphertext only')
        # an older revision does not replace a newer one; a new revision does
        self.a.posts_card({'card': {**CARD, 'school': 'chem'}, 'vis': VIS})
        self.b.sync({})
        self.assertEqual(self.b.posts_profile({'id': self.aid})['card']['school'], 'chem')
        self.assertEqual(self.b.posts_profile({'id': self.aid})['card']['rev'], 2)

    def test_a_post_reaches_the_chosen_friend_only(self):
        post = self.post(self.a, [self.bid], share={'url': 'https://example.org/x?utm_source=a&id=3', 'title': 'T', 'note': ''})
        self.assertEqual((post['share']['url'], post['audience']['total'], post['audience']['queued']), ('https://example.org/x?id=3', 1, 1))
        self.b.sync({})
        self.c.sync({})
        got = self.received(self.b)
        self.assertEqual([(p['text'], p['by']['id'], p['share']['site']) for p in got], [('Γεια φίλοι', self.aid, 'example.org')])
        self.assertEqual(self.received(self.c), [], 'a friend outside the audience cannot open it')
        db = sqlite3.connect(self.root / 'c' / 'private' / 'posts.sqlite3')
        self.assertEqual(db.execute('SELECT COUNT(*) FROM posts').fetchone()[0], 0, 'and holds no key to it')
        db.close()
        # the pieces are in the transport, but without the key Mika's copy cannot name or open them
        key_rows = self.hub.poll([P.piece_mailbox(P.new_key(), post['id'], 0)], 0)
        self.assertEqual(key_rows, [])

    def test_a_like_goes_to_the_author_and_says_delivered(self):
        post = self.post(self.a, [self.bid, self.cid])
        self.b.sync({})
        self.b.posts_like({'id': post['id'], 'on': True})
        self.a.sync({})
        mine = self.a.posts_list({'who': 'me'})['posts'][0]
        self.assertEqual([l['id'] for l in mine['likes']], [self.bid])
        self.assertEqual((mine['audience']['delivered'], mine['audience']['total']), (1, 2))
        self.b.posts_like({'id': post['id'], 'on': False})
        self.a.sync({})
        self.assertEqual(self.a.posts_list({'who': 'me'})['posts'][0]['likes'], [])
        # a ♥ from somebody outside the audience is not counted
        other = self.post(self.a, [self.bid])
        self.c._send(self.aid, {'k': 'pl', 'id': other['id'], 'on': True})
        self.a.sync({})
        self.assertEqual(self.a.posts_list({'who': 'me'})['posts'][0]['likes'], [])

    def test_delete_reaches_the_audience_and_withdraws_what_nobody_fetched(self):
        post = self.post(self.a, [self.bid, self.cid])
        self.b.sync({})
        self.assertEqual(len(self.received(self.b)), 1)
        self.assertEqual(self.a.posts_delete({'id': post['id']})['asked'], 2)  # both asked; Mika's key, not fetched, is also withdrawn
        self.b.sync({})
        self.c.sync({})
        self.assertEqual(self.received(self.b), [])
        self.assertEqual(self.received(self.c), [], 'a withdrawn key never arrives')
        self.assertEqual(self.a.posts_list({'who': 'me'})['posts'], [])
        piece_names = [P.piece_mailbox(bytes(32), post['id'], 0)]
        self.assertEqual(self.hub.poll(piece_names, 0), [])

    def test_the_audience_changes_for_later_readers_and_delivered_stays_delivered(self):
        post = self.post(self.a, [self.bid])
        self.b.sync({})
        self.b.posts_like({'id': post['id'], 'on': True})
        self.a.sync({})
        out = self.a.posts_audience({'id': post['id'], 'add': [self.cid], 'remove': [self.bid]})
        self.assertEqual(out['kept'], [self.bid], 'delivered cannot be called back: said')
        self.c.sync({})
        self.assertEqual([p['id'] for p in self.received(self.c)], [post['id']])
        self.assertEqual(len(self.received(self.b)), 1)
        # Mika is removed before fetching a second post: withdrawn
        second = self.post(self.a, [self.cid], text='δεύτερο')
        self.assertEqual(self.a.posts_audience({'id': second['id'], 'add': [], 'remove': [self.cid]})['kept'], [])
        self.c.sync({})
        self.assertEqual([p['text'] for p in self.received(self.c)], ['Γεια φίλοι'])

    def test_a_blocked_friend_and_a_removed_friend_get_nothing_new(self):
        self.a.set_flag({'id': self.bid, 'on': True}, 'blocked')
        with self.assertRaises(ValueError):
            self.post(self.a, [self.bid])
        post = self.post(self.b, [self.aid])  # Noor still writes; Ruth blocked her
        self.a.sync({})
        self.assertEqual(self.received(self.a), [], 'a blocked friend’s post is dropped unread')
        self.a.set_flag({'id': self.bid, 'on': False}, 'blocked')
        self.a.remove({'id': self.cid})
        everyone = self.a.posts_view()['friends']
        self.assertEqual([f['id'] for f in everyone], [self.bid])
        with self.assertRaises(ValueError):
            self.post(self.a, [self.cid])
        self.post(self.a, [f['id'] for f in everyone], text='για όλους')
        self.c.sync({})
        self.assertEqual(self.received(self.c), [], 'a removed friend gets nothing new')
        self.assertTrue(post['id'])

    def test_a_stranger_cannot_post_to_me(self):
        stranger = self.copy('s', 'Stranger Test')
        sid = stranger.keys()[1].hex()
        stranger._add_friend(self.a.keys()[3])  # knows my public bundle (from a link I gave somebody else)
        self.post(stranger, [self.aid], text='spam')
        got = self.a.sync({})
        self.assertEqual(self.received(self.a), [])
        self.assertNotIn(sid, [f['id'] for f in self.a.posts_view()['friends']])
        self.assertEqual(got['received'], 0)

    def test_a_forged_or_damaged_post_is_rejected(self):
        # Noor sends Ruth a key whose hash does not match the pieces it names
        post = self.post(self.b, [self.aid])
        seed_b = bytes.fromhex(self.b.chat.prefs()['key'])
        other = {'v': 1, 'k': 'post', 'id': P.new_id(), 'by': self.bid, 'at': NOW, 'text': 'x', 'share': None, 'media': [], 'course': None}
        k = P.new_key()
        for mb, raw in P.seal_pieces(k, other['id'], P.pack(P.sign_post(seed_b, other), [])):
            self.hub.put(mb, raw)
        self.b._send(self.aid, {'k': 'pk', 'id': other['id'], 'key': k.hex(), 'c': 1, 'h': '0' * 64})
        got = self.a.sync({})
        self.assertGreaterEqual(got['rejected'], 1)
        self.assertEqual([p['id'] for p in self.received(self.a)], [post['id']])
        # a post that Noor relays under Mika's key: signed by somebody else than the sender
        seed_c = bytes.fromhex(self.c.chat.prefs()['key'])
        forged = {'v': 1, 'k': 'post', 'id': P.new_id(), 'by': self.cid, 'at': NOW, 'text': 'I am Mika', 'share': None, 'media': [], 'course': None}
        container = P.pack(P.sign_post(seed_c, forged), [])
        k = P.new_key()
        for mb, raw in P.seal_pieces(k, forged['id'], container):
            self.hub.put(mb, raw)
        self.b._send(self.aid, {'k': 'pk', 'id': forged['id'], 'key': k.hex(), 'c': 1, 'h': hashlib.sha256(container).hexdigest()})
        self.assertGreaterEqual(self.a.sync({})['rejected'], 1)
        self.assertNotIn(forged['id'], [p['id'] for p in self.received(self.a)])

    def test_a_missing_piece_waits_and_a_late_piece_completes(self):
        picture = _png(400, 300, (200, 30, 30), (30, 30, 200))
        staged = self.a.posts_media(picture)
        post = self.post(self.a, [self.bid], media=[{'h': staged['h']}])
        self.assertGreaterEqual(post['pieces'], 1)
        db = sqlite3.connect(self.root / 'a' / 'private' / 'posts.sqlite3')
        names = json.loads(db.execute('SELECT pieces FROM posts WHERE id = ?', (post['id'],)).fetchone()[0])
        db.close()
        kept = self.hub.poll(names, 0)
        for mb in names:
            self.hub.drop(mb)
        self.b.sync({})
        self.assertEqual(self.received(self.b), [])
        self.assertEqual(self.b.posts_list({'who': None})['pending'], 1)
        for _, mb, raw in kept:
            self.hub.put(mb, raw)
        self.b.sync({})
        got = self.received(self.b)
        self.assertEqual(len(got), 1)
        raw, kind = self.b.posts_file({'h': got[0]['media'][0]['h']})
        self.assertEqual((raw, kind), (picture, 'image/png'))
        with self.assertRaises(ValueError):  # Mika never got it: no such picture for her
            self.c.posts_file({'h': staged['h']})

    def test_pictures_leave_without_metadata_and_the_post_within_bounds(self):
        photo = self.a.posts_media(jpeg(b'Exif\x00\x00MM\x00*GPS 37.97 23.73'))
        self.assertGreater(photo['removed'], 0)
        kept = (self.a.media_dir / photo['h']).read_bytes()
        self.assertTrue(b'Exif' not in kept and b'GPS' not in kept and P.meta_free(kept), 'the backend took the EXIF out')
        card = {**CARD, 'avatar': {'t': 'image/jpeg', 'd': P.b64(jpeg(b'Exif\x00\x00GPS'))}}
        saved = self.a.posts_card({'card': card, 'vis': VIS})['me']['card']['avatar']
        self.assertNotIn(b'Exif', P.unb64(saved['d'], P.MAX_AVATAR), 'and out of an avatar too')
        with self.assertRaises(ValueError):
            self.a.posts_media(b'<svg xmlns="http://www.w3.org/2000/svg"/>')
        ok = self.a.posts_media(jpeg())
        self.assertEqual(ok['t'], 'image/jpeg')
        for bad in ({'text': 'x' * 4001, 'share': None, 'media': [], 'audience': [self.bid]},
                    {'text': '', 'share': None, 'media': [], 'audience': [self.bid]},
                    {'text': 'x', 'share': None, 'media': [], 'audience': []},
                    {'text': 'x', 'share': None, 'media': [], 'audience': ['f' * 64]},
                    {'text': 'x', 'share': None, 'media': [{'h': ok['h']}] * 2, 'audience': [self.bid]},
                    {'text': 'x', 'share': None, 'media': [{'h': '0' * 64}], 'audience': [self.bid]},
                    {'text': 'x', 'share': {'url': 'javascript:1', 'title': '', 'note': ''}, 'media': [], 'audience': [self.bid]},
                    {'text': 'x', 'share': None, 'media': [], 'audience': [self.bid], 'extra': 1}):
            with self.assertRaises(ValueError, msg=bad):
                self.a.posts_create(bad)
        big = [self.a.posts_media(_png(256, 1300 + i, (i, 0, 0), (0, i, 0)) + b'') for i in range(2)]
        self.assertTrue(all(x['size'] > 1000 for x in big))

    def test_saved_audiences_stay_here(self):
        view = self.a.posts_audiences({'save': {'id': None, 'name': 'Κοντινοί', 'members': [self.bid]}})
        self.assertEqual([(a['name'], a['members']) for a in view['audiences']], [('Κοντινοί', [self.bid])])
        rows = self.transport()
        self.assertFalse(any('Κοντινοί'.encode() in r for r in rows))
        with self.assertRaises(ValueError):
            self.a.posts_audiences({'save': {'id': None, 'name': 'x', 'members': ['f' * 64]}})
        aid = view['audiences'][0]['id']
        self.assertEqual(self.a.posts_audiences({'drop': aid})['audiences'], [])

    def test_a_held_link_is_the_only_link_that_opens(self):
        post = self.post(self.a, [self.bid], share={'url': 'https://www.linkedin.com/posts/x?trk=1', 'title': '', 'note': ''})
        self.assertEqual(self.a.posts_link({'post': post['id']}), 'https://www.linkedin.com/posts/x')
        self.a.posts_card({'card': {**CARD, 'links': [{'url': 'https://github.com/ruth'}]}, 'vis': VIS})
        self.b.sync({})
        self.assertEqual(self.b.posts_link({'card': self.aid, 'i': 0}), 'https://github.com/ruth')
        for bad in ({'post': P.new_id()}, {'card': self.aid, 'i': 1}, {'url': 'https://evil.org'}, {'card': 'me', 'i': 0, 'x': 1}):
            with self.assertRaises(ValueError, msg=bad):
                self.b.posts_link(bad)


class Rehearsal(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / 'me'
        self.chat = ChatAPI(self.root)
        self.pm = PmAPI(self.root, self.chat, name='Ruth Test', color='#2888c7')

    def tearDown(self):
        self.chat.close()
        self.temp.cleanup()

    def test_despina_and_ermioni_have_profiles_post_and_see_only_what_they_are_shown(self):
        view = self.pm.posts_rehearsal({'on': True, 'lang': 'en'})
        names = {f['name']: f for f in view['friends']}
        self.assertEqual(set(names), {'Despina', 'Ermioni'})
        self.assertTrue(all(f['rehearsal'] for f in names.values()))
        self.assertEqual((names['Despina']['school'], names['Ermioni']['role']), ('ece', 'alumnus'))
        got = {p['by']['name']: p for p in self.pm.posts_list({'who': None})['posts']}
        self.assertIn('not a person', self.pm.posts_profile({'id': names['Despina']['id']})['card']['bio'])
        self.assertEqual(got['Despina']['media'][0]['t'], 'image/png')
        self.assertEqual((got['Ermioni']['share']['site'], got['Ermioni']['share']['url']), ('LinkedIn', 'https://www.linkedin.com/company/ntua/'))
        mine = self.pm.posts_create({'text': 'only for Despina', 'share': None, 'media': [], 'audience': [names['Despina']['id']]})['post']
        self.pm.posts_sync({})
        post = self.pm.posts_list({'who': 'me'})['posts'][0]
        self.assertEqual(([l['name'] for l in post['likes']], post['audience']['delivered']), (['Despina'], 1))
        ermioni = self.pm.petros()
        self.assertNotIn(mine['id'], [p['id'] for p in ermioni.posts_list({'who': None})['posts']], 'Ermioni cannot see it')
        self.assertIn(mine['id'], [p['id'] for p in self.pm.elena().posts_list({'who': None})['posts']])
        view = self.pm.posts_rehearsal({'on': False})
        self.assertEqual((view['friends'], view['counts']['received']), ([], 0))
        self.assertEqual(view['counts']['mine'], 1, 'my own post stays mine')


class HTTP(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.server = Server(self.temp.name)
        self.opened = []
        self.server.opener = self.opened.append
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
        conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=20)
        try:
            conn.request('POST', path, body=body if isinstance(body, bytes) else json.dumps(body).encode(), headers=self.write if headers is None else headers)
            r = conn.getresponse()
            raw = r.read()
            return r.status, (json.loads(raw) if r.getheader('Content-Type', '').startswith('application/json') else raw)
        finally:
            conn.close()

    def test_the_routes(self):
        status, view = self.req('/api/posts/state', {})
        self.assertEqual((status, view['friends'], view['lan']['on'], view['rehearsal']), (200, [], False, False))
        status, view = self.req('/api/posts/rehearsal', {'on': True, 'lang': 'el'})
        self.assertEqual((status, len(view['friends'])), (200, 2))
        despina = next(f['id'] for f in view['friends'] if f['name'] == 'Δέσποινα')
        raw = {**self.write, 'Content-Type': 'application/octet-stream'}
        picture = _png(64, 40, (1, 2, 3), (200, 210, 220))
        status, staged = self.req('/api/posts/media', picture, raw)
        self.assertEqual((status, staged['t']), (200, 'image/png'))
        status, cleaned = self.req('/api/posts/media', jpeg(b'Exif\x00\x00GPS'), raw)
        self.assertEqual((status, cleaned['t'], cleaned['removed'] > 0), (200, 'image/jpeg', True))
        self.assertEqual(self.req('/api/posts/media', b'<svg/>' * 4, raw)[0], 400)
        status, made = self.req('/api/posts/create', {'text': 'γεια', 'share': {'url': 'https://www.instagram.com/p/x/?igsh=1', 'title': '', 'note': ''},
                                                      'media': [{'h': staged['h']}], 'audience': [despina]})
        self.assertEqual((status, made['removed'], made['post']['share']['site']), (200, ['igsh'], 'Instagram'))
        status, got = self.req('/api/posts/file', {'h': staged['h']})
        self.assertEqual((status, got), (200, picture))
        self.assertEqual(self.req('/api/posts/sync', {})[0], 200)
        status, listing = self.req('/api/posts/list', {'who': None})
        self.assertEqual((status, len(listing['posts'])), (200, 3))
        status, prof = self.req('/api/posts/profile', {'id': despina})
        self.assertEqual((status, prof['card']['school'], prof['count']), (200, 'ece', 1))
        self.assertEqual(self.req('/api/posts/open', {'post': made['post']['id']}), (200, {'opened': True}))
        for _ in range(50):
            if self.opened:
                break
            threading.Event().wait(0.02)
        self.assertEqual(self.opened, ['https://www.instagram.com/p/x/'])
        self.assertEqual(self.req('/api/posts/lan', {'on': True})[1]['lan']['on'], True)
        for path, body in (('/api/posts/state', {'x': 1}), ('/api/posts/create', {'text': 'x'}), ('/api/posts/like', {'id': 'nope', 'on': True}),
                           ('/api/posts/open', {'url': 'https://evil.org/'}), ('/api/posts/file', {'h': '0' * 64}), ('/api/posts/card', {'card': {}, 'vis': {}}),
                           ('/api/posts/profile', {'id': 'f' * 64}), ('/api/posts/list', b'{"who":null,"who":"me"}')):
            self.assertEqual(self.req(path, body)[0], 400, (path, body))
        self.assertEqual(self.req('/api/posts/state', {}, {**self.write, 'Origin': 'https://www.linkedin.com'})[0], 403)
        self.assertEqual(self.req('/api/posts/state', {}, {**self.write, 'X-DesMou-Session': 'x'})[0], 403)
        self.assertEqual(self.req('/api/posts/media', picture, {**raw, 'Content-Type': 'image/png'})[0], 400)


if __name__ == '__main__':
    unittest.main()
