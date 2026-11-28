"""Text normalization for DesMou's local search (T007 slice 2, USER D105).

The same rules run in the browser (`web/navigator.js`: navNorm, navLatin) and are checked
against one shared table (`fixtures/search_normalization.json`), so the Navigator and the
index agree on what a word is:

- ``normalize``: Unicode NFD, combining marks removed, lower case, final sigma as sigma,
  every run of characters that are not letters or digits becomes one space.
- ``latin``: a lossy Latin "skeleton" of one normalized word, the same for Greek script and
  for the usual ways of writing Greek in Latin letters (greeklish): ``γραμμική`` and
  ``grammiki``/``grammikh`` both give ``gramiki``; ``κυκλώματα`` and ``kuklwmata`` give
  ``kiklomata``. A Latin word may be written several ways (``h`` is η or χ, ``th`` is θ or
  τη), so a query word gets up to three skeletons (``latin_variants``); an indexed word gets
  one.
- ``stem``: the prefix searched for, so Greek endings do not matter (σήματα / σημάτων).

Concepts (FTS5 with BM25, accent-free prefix terms, AND before OR, spelling suggestions from
the indexed vocabulary) follow the ``discord-search-simple`` reference (D106); no code of it
is used and no dependency is added (difflib from the standard library instead of RapidFuzz).
"""
import unicodedata

__all__ = ['normalize', 'tokens', 'stem', 'latin', 'latin_variants', 'is_greek', 'STOP']

# Greek and English words that never carry the meaning of a request (= NAV_STOP in navigator.js).
STOP_WORDS = ('και η ο οι το τα τη της την τον των του τους τις στο στη στην στον στα στις στους σε για με απο από μου σου μας '
              'ενα ενας μια μιας ειναι θα να τι που πως πού πώς ποιο ποια ποιος οτι αν οχι ναι the a an of to in on '
              'for and or my me i is are do does with from at by it this that please what which how where can you')

_GREEK = {'α': 'a', 'β': 'v', 'γ': 'g', 'δ': 'd', 'ε': 'e', 'ζ': 'z', 'η': 'i', 'θ': '8', 'ι': 'i', 'κ': 'k',
          'λ': 'l', 'μ': 'm', 'ν': 'n', 'ξ': 'x', 'ο': 'o', 'π': 'p', 'ρ': 'r', 'σ': 's', 'τ': 't', 'υ': 'y',
          'φ': 'f', 'χ': 'x', 'ψ': 'ps', 'ω': 'o'}
# Applied in this order to a Latin string (from Greek letters or typed): vowel pairs, then
# consonant pairs, then single letters. 'U' is a placeholder for ου so that u→i leaves it.
_PAIRS = (('ks', 'x'), ('ou', 'U'), ('oy', 'U'), ('au', 'av'), ('ay', 'av'), ('af', 'av'), ('eu', 'ev'),
          ('ey', 'ev'), ('ef', 'ev'),
          ('ai', 'e'), ('ei', 'i'), ('oi', 'i'), ('mp', 'b'), ('nt', 'd'), ('gk', 'g'), ('gg', 'g'), ('ng', 'g'))
_SINGLE = str.maketrans({'y': 'i', 'u': 'i', 'w': 'o', 'b': 'v'})


def normalize(text):
    """Accent- and case-free text with single spaces between words (= navNorm)."""
    decomposed = unicodedata.normalize('NFD', str(text if text is not None else ''))
    stripped = ''.join(c for c in decomposed if not unicodedata.category(c).startswith('M')).lower().replace('ς', 'σ')
    out, space = [], False
    for c in stripped:
        if unicodedata.category(c)[0] in 'LN':
            out.append(c)
            space = False
        elif not space:
            out.append(' ')
            space = True
    return ''.join(out).strip()


def tokens(text, limit=None):
    words = normalize(text).split()
    return words if limit is None else words[:limit]


def stem(word):
    """Prefix searched for a word: words longer than five characters lose up to three final
    characters, never below five (= navStem)."""
    return word[:max(5, len(word) - 3)] if len(word) > 5 else word


def is_greek(word):
    return any('Ͱ' <= c <= 'Ͽ' or 'ἀ' <= c <= '῿' for c in word)


def _canonical(s, h):
    """Skeleton of a Latin string. h: how a typed 'h' reads, 'x' (χ) or 'i' (η); 'first'
    reads every h as η before th/ch are considered."""
    if h == 'first':
        s = s.replace('h', 'i')
    s = s.replace('th', '8').replace('ch', 'x')
    for a, b in _PAIRS:
        s = s.replace(a, b)
    s = s.replace('h', 'x' if h == 'x' else 'i').translate(_SINGLE)
    if any(c.isalpha() for c in s):
        s = s.replace('3', 'x')  # e3etaseis: 3 for ξ
    s = s.replace('U', 'u')
    out = []
    for c in s:
        if not out or out[-1] != c:
            out.append(c)
    return ''.join(out)


def latin(word):
    """The one skeleton of an indexed word (normalized, one token)."""
    if is_greek(word):
        return _canonical(''.join(_GREEK.get(c, c) for c in word), 'x')
    return _canonical(word, 'x')


def latin_variants(word):
    """The skeletons a typed query word may stand for: one for a Greek word, up to three for
    a Latin one (h as χ, h as η, and every h as η before th/ch)."""
    if is_greek(word):
        return [latin(word)]
    out = []
    for h in ('x', 'i', 'first'):
        v = _canonical(word, h)
        if v not in out:
            out.append(v)
    return out


STOP = frozenset(tokens(STOP_WORDS))
