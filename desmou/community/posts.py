"""Profiles and posts for chosen friends: the model (D413, D414; slice S1 of docs/DESMOU_PEOPLE_POSTS_DESIGN.md).

Pure functions, no I/O, no network. The private scope's store and routes are desmou.api.posts; the envelopes travel through the private
chat's transports (desmou.community.pm_local, and the LAN private exchange of desmou.community.pm_lan) like any private message.

**The card** ``{v, rev, name, color, school, role, year, bio, links, avatar, gh}`` is the person's profile. Name and colour are the
public ones of the chat; every other field is shown to friends or kept to the person (``vis``), and a field kept to the person never
leaves the computer. School and role are **declared**, never verified. A card travels as the private payload ``pc`` sealed 1:1 to each
friend; a friend keeps the highest ``rev``.

**A post** ``{v, k:'post', id, by, at, text, share, media, course}`` is signed by its author's Ed25519 key. With its pictures it makes
one **container** (``len(head) || head || pictures``), sealed once under a random 32-byte **content key** K: cut into pieces of 16 380
bytes, each padded to 16 384, sealed with ChaCha20-Poly1305 under a key and nonce from HKDF(K, id, i, n), in an envelope of the private
chat's shape ``{v, mb, e, ct}`` (``e`` random) in a mailbox named by HKDF(K, id, i). Only holders of K can name or open a piece; a
transport cannot tell a piece from a long private message. K goes to each chosen friend in a sealed 1:1 payload ``pk {id, key, c, h}``
(``h`` the SHA-256 of the container). ``pd {id}`` asks the audience to delete; ``pl {id, on}`` is a ♥ to the author.

**Sharing** builds a card from what the person brings and fetches nothing: the site is read from the address, tracking parameters are
removed (and said), pictures are re-encoded by the page (canvas), and the backend takes out any metadata segment that is still there
(`strip_meta`: EXIF, XMP, IPTC, text); a picture received from a friend that carries one is refused. SVG is never a picture here.

Not constant-time (see x25519.py).
"""
import base64
import hashlib
import json
import re
import secrets
import struct
from urllib.parse import parse_qsl, quote, urlencode, urlsplit, urlunsplit

from desmou.community import aead, ed25519, pm
from desmou.community.chat import COLORS, MAX, _plain, canonical

VERSION = 1
SALT = pm.SALT + b'-post'  # pm.SALT never changes (D380), so neither does this
DOMAIN = pm.DOMAIN
PIECE = 16380  # plaintext bytes per piece: with the 4-byte length it fills the 16 384 bucket
BUCKET = 16384
MAX_PIECES = 64
MAX_CONTAINER = PIECE * MAX_PIECES  # «1 MiB per post» (D413 §11 (6)): 64 pieces
MAX_TEXT = MAX['text']  # 4 000
MAX_MEDIA = 4
IMAGE_TYPES = ('image/webp', 'image/jpeg', 'image/png')
MAX_AVATAR = 8192
MAX_AVATAR_PX = 128
SCHOOLS = ('arch', 'chem', 'civil', 'ece', 'mech', 'mining', 'naval', 'rural', 'semfe', 'other')  # the nine Schools of NTUA, and «other»
ROLES = ('student', 'teacher', 'alumnus', 'staff')
FIELDS = ('school', 'role', 'year', 'bio', 'links', 'avatar', 'gh')
VIS = ('friends', 'me')
MAX_BIO = 300
MAX_LINKS = 5
MAX_URL = 2000
MAX_TITLE = 200
MAX_NOTE = 500
MAX_NAME = 120
GH_LOGIN = re.compile(r'[A-Za-z0-9](?:[A-Za-z0-9]|-(?=[A-Za-z0-9])){0,38}')
HOST = re.compile(r'[a-z0-9](?:[a-z0-9.-]{0,251}[a-z0-9])?')
HEX = frozenset('0123456789abcdef')
# Parameters that only say where a link was shared from or who clicked it (D413 §4.3). A parameter is removed only when its whole name is
# one of these (or starts with utm_), so a page's own parameters stay.
TRACKING = re.compile(r'(?:utm_[a-z0-9_]+|fbclid|gclid|dclid|gbraid|wbraid|msclkid|yclid|twclid|ttclid|igsh|igshid|trk|trkinfo|trackingid|lipi|rcm'
                      r'|mc_cid|mc_eid|_hsenc|_hsmi|mkt_tok|si|ref_src|ref_url|spm|_ga|_gl|share_id|sharer_id)', re.I)
SITES = {'linkedin.com': 'LinkedIn', 'lnkd.in': 'LinkedIn', 'instagram.com': 'Instagram', 'instagr.am': 'Instagram', 'github.com': 'GitHub',
         'youtube.com': 'YouTube', 'youtu.be': 'YouTube', 'facebook.com': 'Facebook', 'fb.com': 'Facebook', 'x.com': 'X', 'twitter.com': 'X'}


def require(condition, message='invalid post'):
    if not condition:
        raise ValueError(message)


def hex_id(value, size=16):
    require(type(value) is str and len(value) == 2 * size and all(c in HEX for c in value), 'invalid id')
    return value


def new_id():
    return secrets.token_hex(16)


# ----------------------------------------------------------------------------- links
def clean_url(url):
    """(the address without tracking parameters, [the names removed]) of an http(s) address; ValueError for anything else.
    Nothing is fetched: only the text of the address is read."""
    require(type(url) is str and 0 < len(url) <= MAX_URL and url.isprintable() and not any(c.isspace() for c in url), 'invalid address')
    parts = urlsplit(url)
    require(parts.scheme in ('https', 'http') and parts.netloc and '@' not in parts.netloc and '\\' not in url, 'invalid address')
    host = (parts.hostname or '')
    require(HOST.fullmatch(host) is not None and '..' not in host, 'invalid address')
    try:
        parts.port
    except ValueError:
        raise ValueError('invalid address')
    pairs = parse_qsl(parts.query, keep_blank_values=True)
    removed = [k for k, _ in pairs if TRACKING.fullmatch(k)]
    if not removed:
        return url, []
    kept = [(k, v) for k, v in pairs if not TRACKING.fullmatch(k)]
    query = urlencode(kept, quote_via=quote, safe='/:@!$\'()*,;~')
    seen, unique = set(), []
    for k in removed:
        if k.lower() not in seen:
            seen.add(k.lower())
            unique.append(k)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, query, parts.fragment)), unique


def site_of(url):
    """The name a share card shows for an address: LinkedIn, Instagram, GitHub… or the host itself."""
    host = (urlsplit(url).hostname or '').lower()
    for prefix in ('www.', 'm.', 'mobile.'):
        if host.startswith(prefix):
            host = host[len(prefix):]
            break
    for domain, name in SITES.items():
        if host == domain or host.endswith('.' + domain):
            return name
    return host


def check_url(url, https_only=False):
    require(clean_url(url) == (url, []), 'tracking parameters must be removed first')
    if https_only:
        require(urlsplit(url).scheme == 'https', 'only https addresses')
    return url


# ----------------------------------------------------------------------------- pictures
def image_type(data):
    """The type of a picture by its first bytes (JPEG, PNG, WebP), or None (SVG and anything else are not pictures here)."""
    if type(data) is not bytes:
        return None
    if data[:3] == b'\xff\xd8\xff':
        return 'image/jpeg'
    if data[:8] == b'\x89PNG\r\n\x1a\n':
        return 'image/png'
    if len(data) >= 12 and data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        return 'image/webp'
    return None


def _jpeg_clean(data):
    i = 2
    while i + 4 <= len(data):
        if data[i] != 0xFF:
            return False
        marker = data[i + 1]
        if marker == 0xFF:
            i += 1
            continue
        if marker in (0xD9, 0xDA):  # the end, or the start of the scan: no metadata segment after it
            return True
        if marker == 0x01 or 0xD0 <= marker <= 0xD7:
            i += 2
            continue
        (size,) = struct.unpack('>H', data[i + 2:i + 4])
        if size < 2:
            return False
        payload = data[i + 4:i + 2 + size]
        if marker == 0xE1 and (payload.startswith(b'Exif\0') or payload.startswith(b'http://ns.adobe.com/')):
            return False  # EXIF (camera, time, GPS) or XMP
        if marker == 0xED:
            return False  # APP13: Photoshop's IPTC, which can hold a place
        i += 2 + size
    return False


def _png_clean(data):
    i = 8
    while i + 12 <= len(data):
        (size,) = struct.unpack('>I', data[i:i + 4])
        kind = data[i + 4:i + 8]
        if kind in (b'eXIf', b'tEXt', b'zTXt', b'iTXt', b'tIME'):
            return False  # EXIF, or text that can carry XMP or a place
        if kind == b'IEND':
            return True
        i += 12 + size
    return False


def _webp_clean(data):
    i = 12
    while i + 8 <= len(data):
        kind = data[i:i + 4]
        (size,) = struct.unpack('<I', data[i + 4:i + 8])
        if kind in (b'EXIF', b'XMP '):
            return False
        i += 8 + size + (size & 1)
    return i == len(data)


def meta_free(data, kind=None):
    """True if `data` is a JPEG, PNG or WebP picture (of the type `kind`, when given) with no EXIF, XMP, IPTC or text metadata: what the
    page's re-encoding (canvas) makes. A picture that still carries a location or a camera is refused, never sent."""
    found = image_type(data)
    if found is None or (kind is not None and kind != found):
        return False
    try:
        return {'image/jpeg': _jpeg_clean, 'image/png': _png_clean, 'image/webp': _webp_clean}[found](data)
    except struct.error:
        return False


def _jpeg_strip(data):
    out, i = [data[:2]], 2
    while i + 4 <= len(data):
        require(data[i] == 0xFF, 'invalid picture')
        marker = data[i + 1]
        if marker == 0xFF:
            i += 1
            continue
        if marker in (0xD9, 0xDA):
            out.append(data[i:])
            return b''.join(out)
        if marker == 0x01 or 0xD0 <= marker <= 0xD7:
            out.append(data[i:i + 2])
            i += 2
            continue
        (size,) = struct.unpack('>H', data[i + 2:i + 4])
        require(size >= 2, 'invalid picture')
        if marker not in (0xE1, 0xED, 0xFE):  # APP1 (EXIF, XMP), APP13 (IPTC) and comments go; the rest is the picture
            out.append(data[i:i + 2 + size])
        i += 2 + size
    raise ValueError('invalid picture')


def _png_strip(data):
    out, i = [data[:8]], 8
    while i + 12 <= len(data):
        (size,) = struct.unpack('>I', data[i:i + 4])
        kind = data[i + 4:i + 8]
        if kind not in (b'eXIf', b'tEXt', b'zTXt', b'iTXt', b'tIME'):
            out.append(data[i:i + 12 + size])
        if kind == b'IEND':
            return b''.join(out)
        i += 12 + size
    raise ValueError('invalid picture')


def _webp_strip(data):
    out, i = [], 12
    while i + 8 <= len(data):
        kind = data[i:i + 4]
        (size,) = struct.unpack('<I', data[i + 4:i + 8])
        whole = data[i:i + 8 + size + (size & 1)]
        if kind == b'VP8X' and size >= 1:
            whole = whole[:8] + bytes([whole[8] & ~0x0C & 0xFF]) + whole[9:]  # the EXIF and XMP flags
        if kind not in (b'EXIF', b'XMP '):
            out.append(whole)
        i += 8 + size + (size & 1)
    require(i == len(data), 'invalid picture')
    body = b'WEBP' + b''.join(out)
    return b'RIFF' + struct.pack('<I', len(body)) + body


def strip_meta(data):
    """The same picture without its metadata segments (EXIF, XMP, IPTC, comments, text chunks), byte for byte otherwise: the backend's own
    pass after the page's re-encoding, so that whatever an encoder wrote (some write EXIF of their own) or a page that did not re-encode
    never takes a place or a camera along. ValueError for anything that is not a JPEG, PNG or WebP."""
    kind = image_type(data)
    require(kind is not None, 'not a picture')
    try:
        clean = {'image/jpeg': _jpeg_strip, 'image/png': _png_strip, 'image/webp': _webp_strip}[kind](data)
    except struct.error:
        raise ValueError('invalid picture')
    require(meta_free(clean, kind), 'invalid picture')
    return clean


def b64(data):
    return base64.b64encode(data).decode('ascii')


def unb64(text, limit):
    require(type(text) is str and text.isascii() and len(text) <= 4 * (limit // 3 + 2))
    data = base64.b64decode(text, validate=True)
    require(b64(data) == text, 'not canonical base64')
    return data


# ----------------------------------------------------------------------------- the card
def _year(value):
    return type(value) is int and 1 <= value <= 10


def check_link(link):
    require(type(link) is dict and set(link) == {'site', 'url'})
    check_url(link['url'], https_only=True)
    require(len(link['url']) <= 500 and link['site'] == site_of(link['url']))
    return link


def check_avatar(avatar):
    require(type(avatar) is dict and set(avatar) == {'t', 'd'} and avatar['t'] in IMAGE_TYPES)
    data = unb64(avatar['d'], MAX_AVATAR)
    require(0 < len(data) <= MAX_AVATAR and meta_free(data, avatar['t']), 'invalid picture')
    return avatar


def check_card(card, partial=False):
    """A profile card: name and colour (the public ones), a revision, and the fields that are there. `partial`: a friend's copy, where the
    fields they keep to themselves are absent."""
    require(type(card) is dict and {'v', 'rev', 'name', 'color'} <= set(card) <= {'v', 'rev', 'name', 'color', *FIELDS} and card['v'] == VERSION)
    require(type(card['rev']) is int and 1 <= card['rev'] < 2 ** 53 and _plain(card['name'], MAX['profile_name']) and card['color'] in COLORS)
    if not partial:
        require(set(FIELDS) <= set(card))
    checks = {'school': lambda v: v in SCHOOLS, 'role': lambda v: v in ROLES, 'year': _year,
              'bio': lambda v: type(v) is str and len(v) <= MAX_BIO and (v == '' or _plain(v, MAX_BIO, lines=True)),
              'links': lambda v: type(v) is list and len(v) <= MAX_LINKS and all(check_link(x) for x in v) and len({x['url'] for x in v}) == len(v),
              'avatar': lambda v: check_avatar(v) is not None,
              'gh': lambda v: type(v) is str and GH_LOGIN.fullmatch(v) is not None}
    for key in FIELDS:
        if key in card and card[key] is not None:
            require(checks[key](card[key]), 'invalid ' + key)
    return card


def check_vis(vis):
    require(type(vis) is dict and set(vis) == set(FIELDS) and all(v in VIS for v in vis.values()), 'invalid visibility')
    return vis


def shared_card(card, vis):
    """What friends get of the card: name, colour, revision and the fields marked «Φίλοι» that have a value."""
    out = {k: card[k] for k in ('v', 'rev', 'name', 'color')}
    for key in FIELDS:
        if vis.get(key) == 'friends' and card.get(key) not in (None, '', []):
            out[key] = card[key]
    return out


# ----------------------------------------------------------------------------- the post
def check_share(share):
    if share is None:
        return None
    require(type(share) is dict and set(share) == {'url', 'site', 'title', 'note'})
    check_url(share['url'])
    require(share['site'] == site_of(share['url']))
    require(type(share['title']) is str and (share['title'] == '' or _plain(share['title'], MAX_TITLE)))
    require(type(share['note']) is str and (share['note'] == '' or _plain(share['note'], MAX_NOTE, lines=True)))
    return share


def check_media_item(item):
    require(type(item) is dict and set(item) == {'t', 'name', 'size', 'h'} and item['t'] in IMAGE_TYPES)
    require(type(item['name']) is str and (item['name'] == '' or _plain(item['name'], MAX_NAME)) and '/' not in item['name'] and '\\' not in item['name'])
    require(type(item['size']) is int and 0 < item['size'] <= MAX_CONTAINER)
    hex_id(item['h'], 32)
    return item


def check_post(post):
    """The shape of a post (not its signature)."""
    require(type(post) is dict and set(post) == {'v', 'k', 'id', 'by', 'at', 'text', 'share', 'media', 'course'} and post['v'] == VERSION and post['k'] == 'post')
    hex_id(post['id'])
    hex_id(post['by'], 32)
    require(type(post['at']) is int and 0 <= post['at'] < 2 ** 53)
    require(type(post['text']) is str and (post['text'] == '' or _plain(post['text'], MAX_TEXT, lines=True)), 'invalid text')
    check_share(post['share'])
    require(type(post['media']) is list and len(post['media']) <= MAX_MEDIA and all(check_media_item(m) for m in post['media']), 'invalid pictures')
    require(post['course'] is None or type(post['course']) is str and re.fullmatch(r'[A-Za-z0-9._-]{1,40}', post['course']) is not None)
    require(post['text'] != '' or post['share'] is not None or post['media'], 'an empty post')
    return post


def sign_post(ed_seed, post):
    check_post(post)
    public = ed25519.public_key(ed_seed)
    require(post['by'] == public.hex(), 'not the author')
    return {'p': post, 's': ed25519.sign(ed_seed, DOMAIN + b'post' + canonical(post), public).hex()}


def check_signed(signed):
    require(type(signed) is dict and set(signed) == {'p', 's'})
    post = check_post(signed['p'])
    sig = pm.hex_of(signed['s'], 64)
    require(ed25519.verify(bytes.fromhex(post['by']), DOMAIN + b'post' + canonical(post), sig), 'the post is not signed by its author')
    return post


def pack(signed, pictures):
    """The container: the signed post, then its pictures in the order of `media`."""
    post = signed['p']
    require(len(pictures) == len(post['media']))
    for item, data in zip(post['media'], pictures):
        require(len(data) == item['size'] and hashlib.sha256(data).hexdigest() == item['h'] and meta_free(data, item['t']), 'invalid picture')
    head = canonical(signed)
    data = struct.pack('>I', len(head)) + head + b''.join(pictures)
    require(len(data) <= MAX_CONTAINER, 'post too large')
    return data


def unpack(data, by=None):
    """(post, [pictures]) of a container whose post is signed by its author (`by`, when given) and whose pictures match their hashes."""
    require(type(data) is bytes and 4 <= len(data) <= MAX_CONTAINER)
    (n,) = struct.unpack('>I', data[:4])
    require(4 + n <= len(data))
    head = data[4:4 + n]
    try:
        signed = json.loads(head)
    except (ValueError, UnicodeDecodeError, RecursionError):
        raise ValueError('invalid post')
    require(canonical(signed) == head)
    post = check_signed(signed)
    require(by is None or post['by'] == by, 'not from this friend')
    pictures, at = [], 4 + n
    for item in post['media']:
        piece = data[at:at + item['size']]
        require(len(piece) == item['size'] and hashlib.sha256(piece).hexdigest() == item['h'] and meta_free(piece, item['t']), 'invalid picture')
        pictures.append(piece)
        at += item['size']
    require(at == len(data), 'trailing bytes')
    return post, pictures


# ----------------------------------------------------------------------------- pieces under the content key
def new_key():
    return secrets.token_bytes(32)


def piece_count(size):
    return max(1, -(-size // PIECE))


def piece_mailbox(key, pid, i):
    return aead.hkdf(key, SALT, b'mb' + bytes.fromhex(pid) + struct.pack('>I', i), 16).hex()


def _piece_okm(key, pid, i, n):
    return aead.hkdf(key, SALT, b'k' + bytes.fromhex(pid) + struct.pack('>II', i, n), 44)


def _pad_full(chunk):
    require(len(chunk) <= PIECE)
    return struct.pack('>I', len(chunk)) + chunk + bytes(BUCKET - 4 - len(chunk))


def seal_pieces(key, pid, data):
    """[(mailbox, envelope bytes)] of the container under the content key: every piece padded to 16 384 bytes."""
    n = piece_count(len(data))
    require(n <= MAX_PIECES, 'post too large')
    out = []
    for i in range(n):
        okm, mb, e = _piece_okm(key, pid, i, n), piece_mailbox(key, pid, i), secrets.token_bytes(32)
        sealed = aead.seal(okm[:32], okm[32:], _pad_full(data[i * PIECE:(i + 1) * PIECE]), SALT + bytes.fromhex(mb) + e)
        out.append((mb, pm._envelope(mb, e, sealed)))
    return out


def open_piece(key, pid, i, n, raw):
    """The plaintext of piece `i` of `n`, or ValueError (a wrong key, another post's piece, a damaged or moved envelope)."""
    mb, e, sealed = pm.parse_envelope(raw)
    require(mb == piece_mailbox(key, pid, i), 'not this piece')
    okm = _piece_okm(key, pid, i, n)
    chunk = pm._unpad(aead.open_(okm[:32], okm[32:], sealed, SALT + bytes.fromhex(mb) + e))
    require(len(chunk) == PIECE or i == n - 1, 'a short piece in the middle')
    return chunk


def join_pieces(chunks, h):
    data = b''.join(chunks)
    require(hashlib.sha256(data).hexdigest() == h, 'the post does not match its hash')
    return data


# ----------------------------------------------------------------------------- the private payloads
KINDS = ('pc', 'pk', 'pd', 'pl')


def valid_payload(p):
    """True for a well-formed ``pc`` / ``pk`` / ``pd`` / ``pl`` (with the counter and time every private payload carries)."""
    try:
        if p['k'] == 'pc':
            return set(p) == {'k', 'c', 'at', 'n'} and check_card(p['c'], partial=True) is not None
        if p['k'] == 'pk':
            return (set(p) == {'k', 'id', 'key', 'c', 'h', 'at', 'n'} and hex_id(p['id']) and hex_id(p['key'], 32) and hex_id(p['h'], 32)
                    and type(p['c']) is int and 1 <= p['c'] <= MAX_PIECES)
        if p['k'] == 'pd':
            return set(p) == {'k', 'id', 'at', 'n'} and bool(hex_id(p['id']))
        if p['k'] == 'pl':
            return set(p) == {'k', 'id', 'on', 'at', 'n'} and bool(hex_id(p['id'])) and type(p['on']) is bool
    except (ValueError, TypeError, KeyError):
        return False
    return False
