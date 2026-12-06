"""The DesMou chat (USER D186, D185): Discord-like categories and text channels, messages under a
pseudonym. Pure model: event validation and the fold of an event log into the chat's state. No
I/O and no network code (S004 P2: how the chat reaches other students is decided later, D185).

The chat is an append-only log of events, so that it can later be replicated between DesMou copies
as D184 proposes (every copy folds the same events to the same state). An event is canonical JSON

    {"v": 1, "kind": "...", "author": "<32 hex>", "lamport": n, "at": <ms since 1970>, "body": {...}}

and its id is the SHA-256 of those bytes. Objects created by an event (a category, a channel, a
message) take the event's id. The fold applies events in (lamport, author, id) order and skips an
event that does not apply to the state it meets (a channel deleted meanwhile, an edit of somebody
else's message): a replica that receives events in another order still reaches the same state.
Version 1 events (the first local slice) have a random 32-hex author id and stay on this
computer. Version 2 events (D202) are signed: the author is an Ed25519 public key (64 hex) and
``sig`` (128 hex) signs the canonical bytes of the event without it; only they are exchanged with
peers on the local network (desmou.community.lan), and the author-only rules of the fold then
hold between copies.

Some things exist without any event ("genesis"): the general category with three channels
(D185: a general chat) and one channel per course of the catalogue (``course:<code>``, D186:
"να υπάρχουν"). The client names and describes them in the person's language.

Threads (D340, D6): a thread per exam session of a course is a channel named by its anchor,
``exam:<course number>:<year>:<period>`` (the period is the catalogue's slug, ``winter-degree``).
Like a course channel it exists as soon as a message refers to it, belongs to nobody and is
reached from the course's page, not from the sidebar. It adds no event kind and no field: a
thread's message is a ``msg.post`` whose ``ch`` has this shape, so the relay carries it unchanged
and a copy from before D6, which does not know the shape, drops it as an invalid event.

Moderation (D211): a category or a channel belongs to the author of its create event (``by``);
only that author renames, describes, moves or deletes it. Genesis and course channels belong to
nobody, so nobody changes them. One author has at most ``channels_per_author`` live channels and
``categories_per_author`` live categories. These rules are part of the fold, so every copy applies
them to the same events; what they refuse is Inapplicable, skipped, and stays in the log.

Pins and moderators (D347, USER 14:57 «μέχρι το κονεκτορα να χτυπάνε σε δοκιμή στο backend»): two kinds more, both
additive. ``msg.pin {msg, on}`` pins a message of a live channel (at most ``pins_per_channel``); it applies when its
author made the channel or is a moderator, so General and the course channels, which belong to nobody, are pinned by
moderators only. ``role.set {user, role, on}`` makes ``user`` a moderator («mod»): it applies when its author is a ROOT.
The roots are the keys in ``ROOT_KEYS`` (empty until the owner names them: OPEN, DESMOU_CHAT.md); with none, nobody is a
moderator and the kinds change nothing. A copy from before D347 drops both kinds as invalid events, never stores or shows
them; the relay Worker needs the two kinds added (relay/desmou-chat/src/chat.js) and the owner's deploy. Mentions need no
kind: ``@name#tag`` is typed text, and ``Chat.stats`` counts the unread messages that name the person.
"""
import hashlib
import heapq
import json
import re
import unicodedata

VERSION = 1
SIGNED = 2
HEX32 = re.compile(r'[0-9a-f]{32}')
HEX64 = re.compile(r'[0-9a-f]{64}')
SIG = re.compile(r'[0-9a-f]{128}')
EVENT_ID = re.compile(r'[0-9a-f]{64}')
COURSE_CHANNEL = re.compile(r'course:[0-9]{1,12}')
APP_COURSE = re.compile(r'ntua-ece:course:([0-9]{1,12})')
THREAD_CHANNEL = re.compile(r'exam:([0-9]{1,12}):([0-9]{4}):(?=[a-z-]{1,24}\Z)([a-z]+(?:-[a-z]+)*)')  # D340: <= 47 characters
GENERAL = 'cat:general'
ROOT_KEYS = ()  # D347: public keys (64 hex) that make moderators; the owner's decision (OPEN), none until he names them
ROLES = ('mod',)
GENESIS_CHANNELS = (('ch:general', 'general'), ('ch:questions', 'questions'), ('ch:offtopic', 'offtopic'))
FIXED_CHANNELS = ('ch:general',)  # D185: there is always a general chat
REACTIONS = ('👍', '❤️', '😂', '🎉', '🤔', '✅', '👀', '🙏')
LIKE = REACTIONS[1]  # D360: the heart a double click sends (Instagram's «like»); the page's CHAT_LIKE
COLORS = ('#2888c7', '#1f9d74', '#c2410c', '#9333ea', '#d97706', '#db2777', '#0f766e', '#4f46e5', '#65a30d', '#be123c')
MAX = {'channel_name': 50, 'category_name': 40, 'topic': 300, 'text': 4000, 'profile_name': 32,
       'categories': 50, 'channels': 200, 'events': 100000, 'event_bytes': 16384,
       'channels_per_author': 10, 'categories_per_author': 3, 'pins_per_channel': 20, 'saved': 500,
       'search_query': 100, 'search_terms': 8, 'search_results': 100, 'notices': 20,
       'feed_rows': 200, 'feed_days': 30, 'feed_preview': 3}  # D211: one pseudonym cannot fill the totals; feed_*: plan D (D360)
KINDS = {
    'category.create': {'name'},
    'category.rename': {'cat', 'name'},
    'category.move': {'cat', 'before'},
    'category.delete': {'cat'},
    'channel.create': {'cat', 'name', 'topic'},
    'channel.rename': {'ch', 'name'},
    'channel.topic': {'ch', 'topic'},
    'channel.move': {'ch', 'cat', 'before'},
    'channel.delete': {'ch'},
    'msg.post': {'ch', 'text', 'reply'},
    'msg.edit': {'msg', 'text'},
    'msg.delete': {'msg'},
    'msg.react': {'msg', 'emoji', 'on'},
    'profile.set': {'name', 'color'},
    'msg.pin': {'msg', 'on'},  # D347
    'role.set': {'user', 'role', 'on'},  # D347
}


# Default pseudonyms (D186): engineers and scientists of the School's subjects, with a four-digit
# tag from the author key (as Discord's old tags) so that two people with one name differ.
NAMES = ('Ampère', 'Archimedes', 'Bode', 'Boole', 'Euclid', 'Euler', 'Faraday', 'Fourier', 'Gauss', 'Hamming', 'Heaviside',
         'Hertz', 'Hypatia', 'Kirchhoff', 'Laplace', 'Lovelace', 'Maxwell', 'Noether', 'Nyquist', 'Ohm', 'Shannon', 'Tesla',
         'Thales', 'Turing', 'Volta', 'Wiener', 'Eratosthenes', 'Hero', 'Carathéodory', 'Papoulis')


def default_profile(author):
    """{name, color, tag} of a new pseudonym, derived from the author key only."""
    return {'name': NAMES[int(author[:8], 16) % len(NAMES)], 'color': COLORS[int(author[8:10], 16) % len(COLORS)],
            'tag': '%04d' % (int(author[-6:], 16) % 10000)}


class Inapplicable(ValueError):
    """A valid event that does not apply to the current state (HTTP 409 when appended locally)."""


def require(condition, message='invalid chat event'):
    if not condition:
        raise ValueError(message)


def _plain(value, limit, lines=False):
    """A typed text: not blank, at most `limit` characters, no control character (newlines and
    tabs only where `lines`), no lone surrogate."""
    allowed = '\n\t' if lines else ''
    return (type(value) is str and 0 < len(value) <= limit and value.strip() != ''
            and all(c in allowed or (ord(c) >= 32 and ord(c) != 127 and not 0xD800 <= ord(c) <= 0xDFFF) for c in value))


def channel_name(value):
    """A Discord-style channel name: lower case letters (any script), digits, '-' and '_', no
    leading or trailing dash, at most 50 characters (the client makes it from what is typed)."""
    return (type(value) is str and 0 < len(value) <= MAX['channel_name'] and value == value.lower()
            and all(c.isalnum() or c in '-_' for c in value) and not value.startswith('-') and not value.endswith('-')
            and '--' not in value)


def object_id(value):
    return type(value) is str and (EVENT_ID.fullmatch(value) is not None)


def implicit_channel(value):
    """Whether `value` names a channel that exists without a create event: a course's or a thread's."""
    return type(value) is str and (COURSE_CHANNEL.fullmatch(value) is not None or THREAD_CHANNEL.fullmatch(value) is not None)


def thread_channel(course, year, period):
    """The channel id of the thread of an exam session (D340): `course` is the application's course id
    (``ntua-ece:course:<n>``). None when the session has no thread: no year (or one that is not four
    digits), no period (or one that is not a slug), a course that is not a number. The client's
    ``chatThreadChannel`` (web/chat.js) answers the same on the same list (fixtures/thread_ids.json)."""
    number = APP_COURSE.fullmatch(course) if type(course) is str else None
    if number and type(year) in (int, str) and type(period) is str:
        ch = 'exam:%s:%s:%s' % (number.group(1), year, period)
        if THREAD_CHANNEL.fullmatch(ch):
            return ch
    return None


def mentions(text, handle):
    """D347: whether `text` names `handle` (``@name#tag``) as a whole: not the start of a longer name or tag."""
    if not handle or type(text) is not str:
        return False
    at = text.find(handle)
    while at != -1:
        end = at + len(handle)
        if (at == 0 or not (text[at - 1].isalnum() or text[at - 1] == '_')) and (end == len(text) or not text[end].isdigit()):
            return True
        at = text.find(handle, at + 1)
    return False


def fold_text(value):
    """D356: a text as a search sees it: no accents (the Greek tonos, Latin diacritics) and no case (the final sigma is a sigma)."""
    return ''.join(c for c in unicodedata.normalize('NFD', value) if unicodedata.category(c) != 'Mn').casefold()


def search_terms(query):
    """D356: the words of a search, folded, each once, in the order typed (at most 8); [] if there is none."""
    if type(query) is not str:
        return []
    out = []
    for word in fold_text(query).split():
        if word not in out:
            out.append(word)
    return out[:MAX['search_terms']]


def channel_id(value):
    return type(value) is str and (object_id(value) or value in dict(GENESIS_CHANNELS) or implicit_channel(value))


def category_id(value):
    return type(value) is str and (value == GENERAL or object_id(value))


def validate_body(kind, body):
    """Shape of an event body; raises ValueError."""
    require(kind in KINDS and type(body) is dict and set(body) == KINDS[kind])
    if 'name' in body:
        if kind.startswith('channel.'):
            require(channel_name(body['name']))
        elif kind.startswith('category.'):
            require(_plain(body['name'], MAX['category_name']))
        else:
            require(_plain(body['name'], MAX['profile_name']))
    if 'topic' in body:
        require(body['topic'] is None or _plain(body['topic'], MAX['topic']))
    if 'cat' in body:
        require(category_id(body['cat']))
    if 'ch' in body:
        require(channel_id(body['ch']))
    if 'before' in body:
        require(body['before'] is None or (category_id(body['before']) if kind == 'category.move' else channel_id(body['before'])))
    if 'text' in body:
        require(_plain(body['text'], MAX['text'], lines=True))
    for key in ('msg', 'reply'):
        if key in body:
            require((body[key] is None and key == 'reply') or object_id(body[key]))
    if kind == 'msg.react':
        require(body['emoji'] in REACTIONS and type(body['on']) is bool)
    if kind == 'msg.pin':
        require(type(body['on']) is bool)
    if kind == 'role.set':
        require(type(body['user']) is str and HEX64.fullmatch(body['user']) is not None and body['role'] in ROLES and type(body['on']) is bool)
    if kind == 'profile.set':
        require(body['color'] in COLORS)
    if kind in ('channel.create', 'channel.move'):
        require(body['cat'] in (GENERAL,) or object_id(body['cat']))
    if kind in ('channel.rename', 'channel.move', 'channel.delete'):
        require(not implicit_channel(body['ch']), 'a course channel is named by the catalogue, a thread by its exam session')


def canonical(event):
    return json.dumps(event, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')


def make_event(kind, author, lamport, at, body):
    """(id, canonical bytes) of a new v1 (unsigned, local) event; raises ValueError for an invalid one."""
    event = {'v': VERSION, 'kind': kind, 'author': author, 'lamport': lamport, 'at': at, 'body': body}
    validate_event(event)
    raw = canonical(event)
    require(len(raw) <= MAX['event_bytes'], 'chat event too large')
    return hashlib.sha256(raw).hexdigest(), raw


def unsigned(event):
    """The canonical bytes that a v2 event's signature signs (the event without `sig`)."""
    return canonical({k: v for k, v in event.items() if k != 'sig'})


def make_signed_event(kind, seed, author, lamport, at, body):
    """(id, canonical bytes) of a new v2 event signed by the Ed25519 `seed` of `author`."""
    from desmou.community import ed25519
    event = {'v': SIGNED, 'kind': kind, 'author': author, 'lamport': lamport, 'at': at, 'body': body}
    event['sig'] = ed25519.sign(seed, unsigned(event), bytes.fromhex(author)).hex()
    validate_event(event)
    raw = canonical(event)
    require(len(raw) <= MAX['event_bytes'], 'chat event too large')
    return hashlib.sha256(raw).hexdigest(), raw


def validate_event(event):
    require(type(event) is dict and event.get('v') in (VERSION, SIGNED))
    if event['v'] == VERSION:
        require(set(event) == {'v', 'kind', 'author', 'lamport', 'at', 'body'})
        require(type(event['author']) is str and HEX32.fullmatch(event['author']) is not None)
    else:
        require(set(event) == {'v', 'kind', 'author', 'lamport', 'at', 'body', 'sig'})
        require(type(event['author']) is str and HEX64.fullmatch(event['author']) is not None)
        require(type(event['sig']) is str and SIG.fullmatch(event['sig']) is not None)
    require(type(event['lamport']) is int and 1 <= event['lamport'] < 2 ** 53)
    require(type(event['at']) is int and 0 <= event['at'] < 2 ** 53)
    validate_body(event['kind'], event['body'])


def signature_valid(event):
    """True for a v2 event whose signature its author made (a v1 event is never valid here)."""
    from desmou.community import ed25519
    return (event.get('v') == SIGNED
            and ed25519.verify(bytes.fromhex(event['author']), unsigned(event), bytes.fromhex(event['sig'])))


def parse(event_id, raw, verify=False):
    """The event of stored or received bytes, or None when the bytes are not that event (id =
    SHA-256 of the canonical bytes) or not a valid event: a damaged row is skipped, never trusted.
    `verify` (bytes from a peer): also a v2 event with a valid signature."""
    try:
        if len(raw) > MAX['event_bytes'] or hashlib.sha256(raw).hexdigest() != event_id:
            return None
        event = json.loads(raw.decode('utf-8'))
        validate_event(event)
        if canonical(event) != raw:
            return None
        if verify and not signature_valid(event):
            return None
        return event
    except (ValueError, TypeError, UnicodeDecodeError, RecursionError):
        return None


def order_key(event_id, event):
    return (event['lamport'], event['author'], event_id)


class Chat:
    """The folded state. `apply` raises Inapplicable for an event that does not apply (the log
    keeps only events that applied when they were written; a replica's fold skips them).

    `aliases` ({id: key}, D211 (4)): the person's v1 id from before signing counts as the
    person's key, so their local channels from then stay theirs. v1 events never leave the
    computer, so this changes nothing for other copies."""

    def __init__(self, aliases=None, roots=None):
        self.aliases = dict(aliases or {})
        self.roots = frozenset(ROOT_KEYS if roots is None else roots)  # D347: who may make moderators
        self.mods = {}  # moderator key -> the root that made them
        self.categories = {GENERAL: {'id': GENERAL, 'name': None, 'key': 'general', 'kind': 'general', 'by': None, 'at': 0}}
        self.category_order = []  # user categories, in order (general is always first)
        self.channels = {}
        self.channel_order = {GENERAL: []}
        for ch, key in GENESIS_CHANNELS:
            self.channels[ch] = {'id': ch, 'cat': GENERAL, 'name': None, 'key': key, 'topic': None, 'kind': 'text', 'by': None, 'at': 0}
            self.channel_order[GENERAL].append(ch)
        self.messages = {}  # channel -> [message], in fold order
        self.index = {}  # message id -> message
        self.profiles = {}  # author -> {name, color}
        self.lamport = 0
        self.count = 0
        self.seq = 0
        self.hidden = set()  # authors the person blocked: their messages are not shown (D202)

    # ------------------------------------------------------------------ helpers
    def _who(self, author):
        return self.aliases.get(author, author)

    def is_mod(self, author):
        """D347: a root, or a key a root made a moderator."""
        return author in self.roots or author in self.mods

    def _owns(self, obj, author):
        """D211 (1)-(2): `author` made `obj` (genesis and course objects belong to nobody)."""
        return obj['by'] is not None and self._who(obj['by']) == self._who(author)

    def _made_by(self, author, items):
        who = self._who(author)
        return sum(1 for c in items if c['by'] is not None and self._who(c['by']) == who)

    def _shown(self, obj):
        """Not made by a pseudonym the person blocked (D211 (7), a view-only rule)."""
        return obj['by'] is None or obj['by'] not in self.hidden

    def _channel(self, ch, create_course=False):
        """The live channel `ch`; a course channel or a thread (D340) exists as soon as something refers to it."""
        if ch in self.channels:
            c = self.channels[ch]
            return c if not c.get('deleted') else None
        if create_course and COURSE_CHANNEL.fullmatch(ch):
            c = {'id': ch, 'cat': None, 'name': None, 'key': None, 'topic': None, 'kind': 'course', 'by': None, 'at': 0}
            self.channels[ch] = c
            return c
        thread = THREAD_CHANNEL.fullmatch(ch) if create_course else None
        if thread:
            c = {'id': ch, 'cat': None, 'name': None, 'key': None, 'topic': None, 'kind': 'thread', 'by': None, 'at': 0,
                 'course': 'course:' + thread.group(1), 'year': int(thread.group(2)), 'period': thread.group(3)}
            self.channels[ch] = c
            return c
        return None

    def _category(self, cat):
        c = self.categories.get(cat)
        return c if c and not c.get('deleted') else None

    def _live_categories(self):
        return [c for c in self.category_order if not self.categories[c].get('deleted')]

    def _live_channels(self):
        return [c for c in self.channels.values() if not c.get('deleted') and c['kind'] == 'text']

    @staticmethod
    def _place(order, item, before):
        """`order` without `item`, then `item` before `before` (or at the end)."""
        rest = [x for x in order if x != item]
        at = rest.index(before) if before in rest else len(rest)
        rest.insert(at, item)
        return rest

    # ------------------------------------------------------------------ fold
    def apply(self, event_id, event, seq=0):
        kind, body, author = event['kind'], event['body'], event['author']
        handler = getattr(self, '_' + kind.replace('.', '_'))
        handler(event_id, body, author, event, seq)
        self.lamport = max(self.lamport, event['lamport'])
        self.count += 1
        self.seq = max(self.seq, seq)

    def _category_create(self, eid, b, author, e, seq):
        if len(self._live_categories()) >= MAX['categories'] or eid in self.categories:
            raise Inapplicable('too many categories')
        if self._made_by(author, (self.categories[c] for c in self._live_categories())) >= MAX['categories_per_author']:
            raise Inapplicable('too many categories of this pseudonym')
        self.categories[eid] = {'id': eid, 'name': b['name'], 'key': None, 'kind': 'user', 'by': author, 'at': e['at']}
        self.category_order.append(eid)
        self.channel_order[eid] = []

    def _category_rename(self, eid, b, author, e, seq):
        c = self._category(b['cat'])
        if c is None or not self._owns(c, author):
            raise Inapplicable('no such category of this author')
        c['name'] = b['name']

    def _category_move(self, eid, b, author, e, seq):
        c = self._category(b['cat'])
        if c is None or b['cat'] == GENERAL or (b['before'] is not None and (b['before'] == GENERAL or self._category(b['before']) is None)):
            raise Inapplicable('the general category stays first')
        if not self._owns(c, author):
            raise Inapplicable('only the creator moves a category')
        self.category_order = self._place(self.category_order, b['cat'], b['before'])

    def _category_delete(self, eid, b, author, e, seq):
        c = self._category(b['cat'])
        if c is None or b['cat'] == GENERAL or not self._owns(c, author):
            raise Inapplicable('the general category stays; only the creator deletes a category')
        c['deleted'] = True
        for ch in self.channel_order.pop(b['cat'], []):  # its channels go to the end of the general category
            self.channels[ch]['cat'] = GENERAL
            self.channel_order[GENERAL].append(ch)
        self.channel_order[b['cat']] = []

    def _channel_create(self, eid, b, author, e, seq):
        if self._category(b['cat']) is None:
            raise Inapplicable('no such category')
        if len(self._live_channels()) - len(GENESIS_CHANNELS) >= MAX['channels'] or eid in self.channels:
            raise Inapplicable('too many channels')
        if self._made_by(author, self._live_channels()) >= MAX['channels_per_author']:
            raise Inapplicable('too many channels of this pseudonym')
        self.channels[eid] = {'id': eid, 'cat': b['cat'], 'name': b['name'], 'key': None, 'topic': b['topic'], 'kind': 'text', 'by': author, 'at': e['at']}
        self.channel_order.setdefault(b['cat'], []).append(eid)

    def _channel_rename(self, eid, b, author, e, seq):
        c = self._channel(b['ch'])
        if c is None or not self._owns(c, author):
            raise Inapplicable('no such channel of this author')
        c['name'] = b['name']

    def _channel_topic(self, eid, b, author, e, seq):
        c = self._channel(b['ch'])  # D211 (2): a course channel has no creator, so no event describes it
        if c is None or not self._owns(c, author):
            raise Inapplicable('no such channel of this author')
        c['topic'] = b['topic']

    def _channel_move(self, eid, b, author, e, seq):
        c = self._channel(b['ch'])
        if c is None or self._category(b['cat']) is None or not self._owns(c, author):
            raise Inapplicable('no such channel of this author or no such category')
        if b['before'] is not None and (b['before'] == b['ch'] or b['before'] not in self.channel_order.get(b['cat'], [])):
            raise Inapplicable('no such place')
        self.channel_order[c['cat']] = [x for x in self.channel_order.get(c['cat'], []) if x != b['ch']]
        c['cat'] = b['cat']
        self.channel_order[b['cat']] = self._place(self.channel_order.get(b['cat'], []), b['ch'], b['before'])

    def _channel_delete(self, eid, b, author, e, seq):
        c = self._channel(b['ch'])
        if c is None or b['ch'] in FIXED_CHANNELS or not self._owns(c, author):
            raise Inapplicable('this channel stays; only the creator deletes a channel')
        c['deleted'] = True
        self.channel_order[c['cat']] = [x for x in self.channel_order.get(c['cat'], []) if x != b['ch']]

    def _msg_post(self, eid, b, author, e, seq):
        if self._channel(b['ch'], create_course=True) is None or eid in self.index:
            raise Inapplicable('no such channel')
        if b['reply'] is not None:
            r = self.index.get(b['reply'])
            if r is None or r['ch'] != b['ch']:
                raise Inapplicable('the reply is not to a message of this channel')
        m = {'id': eid, 'ch': b['ch'], 'author': author, 'text': b['text'], 'at': e['at'], 'seq': seq, 'edited': None,
             'reply': b['reply'], 'reactions': {}, 'deleted': False, 'pinned': None, 'n': self.count}
        self.messages.setdefault(b['ch'], []).append(m)
        self.index[eid] = m

    def _own(self, b, author):
        m = self.index.get(b['msg'])
        if m is None or m['deleted'] or self._channel(m['ch']) is None:
            raise Inapplicable('no such message')
        if m['author'] != author:
            raise Inapplicable('only the author changes a message')  # moderation: DESMOU_CHAT.md
        return m

    def _msg_edit(self, eid, b, author, e, seq):
        m = self._own(b, author)
        m['text'], m['edited'] = b['text'], e['at']
        m.pop('fold', None)  # D356: the folded text a search keeps

    def _msg_delete(self, eid, b, author, e, seq):
        m = self._own(b, author)
        m['deleted'], m['text'], m['pinned'] = True, '', None

    def _msg_react(self, eid, b, author, e, seq):
        m = self.index.get(b['msg'])
        if m is None or m['deleted'] or self._channel(m['ch']) is None:
            raise Inapplicable('no such message')
        who = m['reactions'].setdefault(b['emoji'], [])
        if b['on'] and author not in who:
            who.append(author)
        elif not b['on'] and author in who:
            who.remove(author)
        if not who:
            del m['reactions'][b['emoji']]

    def _msg_pin(self, eid, b, author, e, seq):
        """D347: the creator of the channel or a moderator pins or unpins; twice is the same as once."""
        m = self.index.get(b['msg'])
        c = self._channel(m['ch']) if m is not None else None
        if m is None or m['deleted'] or c is None:
            raise Inapplicable('no such message')
        if not (self.is_mod(author) or self._owns(c, author)):
            raise Inapplicable('only the creator of the channel or a moderator pins')
        if not b['on']:
            m['pinned'] = None
        elif m['pinned'] is None:
            if sum(1 for x in self.messages.get(m['ch'], []) if x['pinned'] is not None) >= MAX['pins_per_channel']:
                raise Inapplicable('too many pins in this channel')
            m['pinned'] = {'by': author, 'at': e['at'], 'n': self.count}

    def _role_set(self, eid, b, author, e, seq):
        """D347: a root makes a moderator or takes the role back; a root is always one."""
        if author not in self.roots:
            raise Inapplicable('only a root makes moderators')
        if b['on']:
            self.mods.setdefault(b['user'], author)
        else:
            self.mods.pop(b['user'], None)

    def _profile_set(self, eid, b, author, e, seq):
        self.profiles[author] = {'name': b['name'], 'color': b['color']}

    # ------------------------------------------------------------------ views
    def structure(self, me=None):
        """Categories and channels as the person sees them: `mine` where `me` made them (D211 (8));
        what a blocked pseudonym made is left out, and other people's channels in a category
        left out show at the end of General (D211 (7))."""
        live = self._live_categories()
        cats = [self.categories[GENERAL]] + [self.categories[c] for c in live if self._shown(self.categories[c])]
        out_cats = [{**{k: c[k] for k in ('id', 'name', 'key', 'kind')}, 'mine': me is not None and self._owns(c, me)} for c in cats]
        placed, moved = [], []
        for cat in [GENERAL] + live:
            for ch in self.channel_order.get(cat, []):
                c = self.channels[ch]
                if not self._shown(c):
                    continue
                item = {**{k: c[k] for k in ('id', 'cat', 'name', 'key', 'topic', 'kind', 'by', 'at')}, 'mine': me is not None and self._owns(c, me)}
                if cat != GENERAL and not self._shown(self.categories[cat]):
                    moved.append({**item, 'cat': GENERAL})
                else:
                    placed.append(item)
        general = [c for c in placed if c['cat'] == GENERAL]
        channels = general + moved + [c for c in placed if c['cat'] != GENERAL]
        courses = [{k: c[k] for k in ('id', 'topic')} for c in self.channels.values() if c['kind'] == 'course' and not c.get('deleted')]
        return {'categories': out_cats, 'channels': channels, 'courses': sorted(courses, key=lambda c: c['id'])}

    def owned(self, me):
        """{channels, categories}: how many live ones `me` made (D211 (6))."""
        return {'channels': self._made_by(me, self._live_channels()),
                'categories': self._made_by(me, (self.categories[c] for c in self._live_categories()))}

    def _visible(self, ch):
        """The live channel `ch` unless a blocked pseudonym made it."""
        c = self._channel(ch)
        return c if c is not None and self._shown(c) else None

    def stats(self, me=None, read=None, handle=None):
        """{channel: {count, last_seq, last_at, unread, mentions}} of the channels with live messages;
        `unread` counts other authors' messages after the person's last read one (`read`), `mentions`
        those of them that name the person: their `handle` (``@name#tag``, D347) is in the text."""
        out, read = {}, read or {}
        for ch, items in self.messages.items():
            live = [m for m in items if not m['deleted'] and m['author'] not in self.hidden]
            if live and self._visible(ch) is not None:
                last, seen = live[-1], read.get(ch, 0)
                fresh = [m for m in live if m['seq'] > seen and m['author'] != me]
                out[ch] = {'count': len(live), 'last_seq': last['seq'], 'last_at': last['at'], 'unread': len(fresh),
                           'mentions': sum(1 for m in fresh if mentions(m['text'], handle)) if handle else 0}
        return out

    def threads(self, stats):
        """The threads with live messages (D340), [{id, course, year, period, count, last_seq, last_at,
        unread}] by course, year (newest first) and period: what a course's page, its cards and the
        map of connections show. `stats` is `self.stats(me, read)` (the same counts, computed once)."""
        out = [{'id': ch, 'course': c['course'], 'year': c['year'], 'period': c['period'], **stats[ch]}
               for ch, c in self.channels.items() if c['kind'] == 'thread' and ch in stats]
        return sorted(out, key=lambda t: (t['course'], -t['year'], t['period']))

    def page(self, ch, before=None, limit=50):
        """The live messages of `ch` (oldest first), at most `limit` before the message `before`."""
        if self._visible(ch) is None and not (implicit_channel(ch) and ch not in self.channels):
            raise Inapplicable('no such channel')  # a course channel or a thread exists before its first message
        live = [m for m in self.messages.get(ch, []) if not m['deleted'] and m['author'] not in self.hidden]
        end = len(live)
        if before is not None:
            ids = [m['id'] for m in live]
            if before not in ids:
                raise Inapplicable('no such message')
            end = ids.index(before)
        start = max(0, end - limit)
        return {'messages': [self.public(m) for m in live[start:end]], 'more': start > 0, 'pins': self.pins(ch)}

    def pins(self, ch):
        """D347: the pinned live messages of `ch`, the latest pin first."""
        pinned = [m for m in self.messages.get(ch, []) if m['pinned'] is not None and not m['deleted'] and m['author'] not in self.hidden]
        return [self.public(m) for m in sorted(pinned, key=lambda m: -m['pinned']['n'])]

    def search(self, terms, ch=None, limit=50):
        """D356 (plan C, step 1): the live messages that hold every one of `terms` (folded words, see `search_terms`),
        in the message's text or in its author's name, newest first, at most `limit`, each with its channel; `more`
        says there were others. Only what the person may see: a channel a blocked pseudonym made, a deleted message
        and a blocked author's message are left out, as in `page`. `ch` limits the search to one channel."""
        if ch is not None and self._visible(ch) is None and not (implicit_channel(ch) and ch not in self.channels):
            raise Inapplicable('no such channel')
        lists = [self.messages.get(ch, [])] if ch is not None else [items for c, items in self.messages.items() if items and self._visible(c) is not None]
        names = {}  # an author's folded pseudonym, once per search (a name can change: it is not kept)

        def name(author):
            if author not in names:
                names[author] = fold_text((self.profiles.get(author) or default_profile(author))['name'])
            return names[author]

        found, more = [], False
        # newest first across the channels (every channel's list is in fold order, `n` rising): stop after one more than `limit`
        for m in heapq.merge(*(reversed(items) for items in lists), key=lambda m: -m['n']):
            if m['deleted'] or m['author'] in self.hidden:
                continue
            text = m.get('fold')
            if text is None:  # kept on the message after the first search; an edit drops it (`_msg_edit`)
                text = m['fold'] = fold_text(m['text'])
            if all(w in text or w in name(m['author']) for w in terms):
                if len(found) == limit:
                    more = True
                    break
                found.append(m)
        return {'messages': [{**self.public(m), 'ch': m['ch']} for m in found], 'more': more}

    def members(self, ch=None):
        """D358 (plan C, step 1): the people who wrote live messages in the channel `ch` (all the channels the person sees if None), moderators
        first, then by the number of their messages (most first) and name: [{author, name, color, tag, mod, count, last_at}]. Only what `page`
        would show counts: a deleted message, a blocked author, a channel a blocked pseudonym made are left out, so a person all of whose messages
        are gone is not listed. Presence is not a thing of this chat (no event says who is here): this is who wrote, not who is online."""
        if ch is not None and self._visible(ch) is None and not (implicit_channel(ch) and ch not in self.channels):
            raise Inapplicable('no such channel')
        lists = [self.messages.get(ch, [])] if ch is not None else [items for c, items in self.messages.items() if items and self._visible(c) is not None]
        seen = {}
        for items in lists:
            for m in items:
                if m['deleted'] or m['author'] in self.hidden:
                    continue
                n, last = seen.get(m['author'], (0, 0))
                seen[m['author']] = (n + 1, max(last, m['at']))
        out = []
        for author, (count, last) in seen.items():
            p = self.profiles.get(author) or default_profile(author)
            out.append({'author': author, 'name': p['name'], 'color': p['color'], 'tag': default_profile(author)['tag'], 'mod': self.is_mod(author),
                        'count': count, 'last_at': last})
        return sorted(out, key=lambda x: (not x['mod'], -x['count'], x['name'].casefold(), x['author']))

    def notice(self, eid, me, handle):
        """D357 (plan C, step 1): what the live message `eid` is to the person `me`: ``'reply'`` (it answers a message of theirs),
        ``'mention'`` (its text names their `handle`, ``@name#tag``), else None; None too for their own messages, a deleted one, a
        blocked author's and a channel a blocked pseudonym made. A reply wins over a mention (one notice for one message)."""
        m = self.index.get(eid)
        if m is None or m['deleted'] or m['author'] in self.hidden or self._who(m['author']) == self._who(me) or self._visible(m['ch']) is None:
            return None
        return self._news(m, self._who(me), handle)

    def _news(self, m, who, handle):
        """``'reply'`` / ``'mention'`` / None: what the live message `m` of somebody else is to the person `who` (already `_who`-resolved).
        The caller has checked that `m` is live, not blocked and in a channel the person sees. One rule for `notice` and `feed`."""
        if self._who(m['author']) == who:
            return None
        if m['reply'] is not None and self._who(self.index[m['reply']]['author']) == who:
            return 'reply'
        return 'mention' if mentions(m['text'], handle) else None

    def feed(self, me, handle, read, courses=None, seen=0, now=0, limit=100):
        """D360 (plan D, «Τι νέο»): what is new for the person, from what this copy already holds: no event, no file, nothing fetched.
        ``for_you``: the messages of other people that reply to a message of the person or name their `handle` (``@name#tag``), in any
        channel, from the last 30 days, newest first, at most `limit`. ``groups``: per course, the **other** unread messages (after the
        channel's read mark in `read`, not the person's own) of the course's channel and of its exam threads, from the last 30 days; `courses`
        limits them to those channels' courses (``course:<n>``; None = all); at most 200 groups, newest first, each with its counts, its
        channels with something unread and the newest three messages. A message shown in ``for_you`` is not counted again in a group. `new` says the
        message arrived after the position `seen` of the log (the feed's own private mark: see desmou.api.feed); `unread` says the channel's
        read mark has not reached it. Only what `page` would show counts (a deleted message, a blocked author, a channel a blocked pseudonym made)."""
        who, cutoff = self._who(me), now - MAX['feed_days'] * 86400000
        chans = [c for c, items in self.messages.items() if items and self._visible(c) is not None]

        def row(m, **extra):
            p = self.profiles.get(m['author']) or default_profile(m['author'])
            return {'id': m['id'], 'ch': m['ch'], 'at': m['at'], 'seq': m['seq'], 'author': m['author'], 'name': p['name'], 'color': p['color'],
                    'tag': default_profile(m['author'])['tag'], 'text': m['text'][:200], 'new': m['seq'] > seen,
                    'liked': any(self._who(a) == who for a in m['reactions'].get(LIKE, ())), **extra}

        for_you, more = [], False
        for m in heapq.merge(*(reversed(self.messages[c]) for c in chans), key=lambda m: -m['n']):  # newest first across the channels
            if m['deleted'] or m['author'] in self.hidden or m['at'] < cutoff or (m['reply'] is None and '@' not in m['text']):
                continue
            kind = self._news(m, who, handle)
            if kind is None:
                continue
            if len(for_you) == limit:
                more = True
                break
            quoted = self.index[m['reply']] if m['reply'] is not None else None
            for_you.append(row(m, kind=kind, unread=m['seq'] > read.get(m['ch'], 0),
                               reply=None if quoted is None else {'id': quoted['id'], 'text': quoted['text'][:120]}))
        shown = {r['id'] for r in for_you}
        by_course = {}
        for ch in chans:
            c = self.channels.get(ch)
            if c is None or c['kind'] not in ('course', 'thread'):
                continue  # the plan: the courses' channels and their exam threads; the other channels have their badges in the chat
            key = ch if c['kind'] == 'course' else c['course']
            if courses is not None and key not in courses:
                continue
            mark = read.get(ch, 0)
            fresh = [m for m in self.messages[ch] if not m['deleted'] and m['author'] not in self.hidden and m['seq'] > mark and m['at'] >= cutoff
                     and self._who(m['author']) != who and m['id'] not in shown]
            if fresh:
                by_course.setdefault(key, []).append((ch, fresh))
        groups = []
        for key, parts in by_course.items():
            every = sorted((m for _, fresh in parts for m in fresh), key=lambda m: -m['n'])
            groups.append({'course': key, 'unread': len(every), 'mentions': sum(1 for m in every if mentions(m['text'], handle)),
                           'last_at': every[0]['at'], 'last_seq': every[0]['seq'], 'max_seq': max(m['seq'] for m in every), 'new': any(m['seq'] > seen for m in every),
                           'channels': sorted(({'ch': ch, 'unread': len(fresh)} for ch, fresh in parts), key=lambda x: x['ch']),
                           'items': [row(m, unread=True) for m in every[:MAX['feed_preview']]]})
        groups.sort(key=lambda g: (-g['last_at'], g['course']))
        return {'seq': self.seq, 'for_you': for_you, 'groups': groups[:MAX['feed_rows']], 'more': more or len(groups) > MAX['feed_rows']}

    def saved(self, ids):
        """D347: the live messages of the person's saved list (private: `ids` come from the prefs), the latest first (in fold order), each with its channel."""
        out = []
        for i in ids:
            m = self.index.get(i)
            if m is not None and not m['deleted'] and m['author'] not in self.hidden and self._visible(m['ch']) is not None:
                out.append({**self.public(m), 'ch': m['ch']})
        return [m for _, m in sorted(((self.index[m['id']]['n'], m) for m in out), key=lambda p: -p[0])]

    def moderators(self):
        """D347: {roots, mods} as sorted lists of keys; a root is always a moderator."""
        return {'roots': sorted(self.roots), 'mods': sorted(set(self.mods) | self.roots)}

    def public(self, m):
        out = {k: m[k] for k in ('id', 'author', 'text', 'at', 'seq', 'edited')}
        out['pinned'] = None if m['pinned'] is None else {'by': m['pinned']['by'], 'at': m['pinned']['at']}
        out['reactions'] = [{'emoji': e, 'by': list(who)} for e, who in sorted(m['reactions'].items(), key=lambda kv: REACTIONS.index(kv[0]))]
        out['reply'] = None
        if m['reply'] is not None:
            r = self.index[m['reply']]
            out['reply'] = {'id': r['id'], 'author': r['author'], 'text': r['text'][:200], 'deleted': r['deleted']}
        return out
