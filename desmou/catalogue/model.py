"""Read-only catalogue identities and evidence reconciliation (stdlib only)."""
from collections import defaultdict
from dataclasses import dataclass
import re
import unicodedata as ud
import uuid

from desmou import legacy


def title_key(value):
    return ' '.join(ud.normalize('NFC', value).casefold().split())


def search_key(value):
    return ''.join(c for c in ud.normalize('NFD', title_key(value)) if not ud.combining(c))


def mixed_script(value):
    scripts = {ud.name(c, '').split(' ')[0] for c in value if c.isalpha()}
    return {'LATIN', 'GREEK'} <= scripts


def stable_id(kind, *parts):
    # Length-framed components, no delimiter ambiguity; never based on a search key.
    return kind + ':' + str(uuid.uuid5(uuid.NAMESPACE_URL, legacy.NAMESPACE + ''.join(f'{len(p)}:{p}' for p in map(str, parts))))


def course_id(code):
    if not re.fullmatch(r'(?:[0-9]+\.)+[0-9]{4}\.[1-9]', code):
        raise ValueError('invalid course code')
    return 'ntua-ece:course:' + code.split('.')[-2]


@dataclass(frozen=True, order=True)
class Source:
    kind: str
    url: str
    revision: str
    locator: str
    year: str = ''

    def __post_init__(self):
        if self.kind not in {'guide', 'flow', 'atlas', 'mplas', 'synthetic'} or not self.url.startswith('https://') or not self.revision or not self.locator:
            raise ValueError('invalid source evidence')


@dataclass(frozen=True)
class Course:
    source: Source
    key: str
    title: str
    semester: int | None = None
    code: str | None = None
    category: str | None = None
    taught: bool | None = None
    flow: str | None = None

    def __post_init__(self):
        if not self.key or not self.title.strip() or (self.semester is not None and (type(self.semester) is not int or not 1 <= self.semester <= 10)):
            raise ValueError('invalid course observation')
        if self.code is not None:
            course_id(self.code)
            if self.semester != int(self.code.split('.')[-1]):
                raise ValueError('code/semester mismatch')


@dataclass(frozen=True)
class Alias:
    kind: str
    key: str
    target: str
    evidence: Source


@dataclass(frozen=True)
class Conflict:
    kind: str
    key: str
    candidates: tuple[str, ...]


class Catalogue:
    """Keep observations, not an overwritten winner. Aliases are source-key scoped."""
    def __init__(self, observations, aliases=()):
        aliases = tuple(aliases)
        self.courses = defaultdict(list)
        self.mapping = {}
        self.conflicts = []
        names = defaultdict(set)
        source_names = defaultdict(set)
        alias_map = defaultdict(set)
        rows = sorted(set(observations), key=lambda x: (x.source, x.key, x.title, repr(x)))
        for a in aliases:
            alias_map[a.kind, a.key].add(a.target)
        coded = defaultdict(list)
        for row in rows:
            if row.code:
                coded[course_id(row.code)].append(row)
        quarantined = {
            cid for cid, records in coded.items()
            if len({r.code for r in records}) > 1 and len({title_key(r.title) for r in records}) > 1
        }
        def coded_id(row):
            cid = course_id(row.code)
            return stable_id('unresolved', 'code-conflict', row.code) if cid in quarantined else cid
        for cid in sorted(quarantined):
            self.conflicts.append(Conflict('ambiguous-code-reuse', cid, tuple(sorted({r.code for r in coded[cid]}))))
        for row in rows:
            source_names[row.source.kind, title_key(row.title)].add(row.key)
            if row.code:
                cid = coded_id(row)
                self.courses[cid].append(row)
                if not cid.startswith('unresolved:'):
                    names[title_key(row.title)].add(cid)
        known_ids = {cid for cid in self.courses if not cid.startswith('unresolved:')}
        for row in rows:
            key = (row.source.kind, row.key)
            explicit = alias_map.get(key, set())
            if row.code:
                cid = coded_id(row)
                if explicit and explicit != {cid}:
                    self.conflicts.append(Conflict('code-alias', str(key), tuple(sorted(explicit | {cid}))))
            else:
                candidates = names.get(title_key(row.title), set())
                compatible = {c for c in candidates if row.semester is None or any(x.semester == row.semester for x in self.courses[c] if x.code)}
                duplicate = len(source_names[row.source.kind, title_key(row.title)]) > 1
                if len(explicit) == 1 and next(iter(explicit)) in known_ids:
                    cid = next(iter(explicit))
                elif not explicit and len(candidates) == 1 and compatible == candidates and not duplicate:
                    cid = next(iter(candidates))
                else:
                    cid = stable_id('unresolved', *key)
                    self.conflicts.append(Conflict('ambiguous-or-unmapped', str(key), tuple(sorted(explicit or candidates))))
                self.courses[cid].append(row)
            self.mapping.setdefault(key, set()).add(cid)
        for key, ids in sorted(self.mapping.items()):
            if len(ids) > 1:
                self.conflicts.append(Conflict('source-key', str(key), tuple(sorted(ids))))
                # A source key can occur with inconsistent semester metadata across
                # sittings. Never split it between confirmed and unresolved identities.
                records = [r for cid in sorted(ids) for r in self.courses[cid]
                           if (r.source.kind, r.key) == key]
                if records and all(r.code is None for r in records):
                    target = stable_id('unresolved', *key)
                    for cid in sorted(ids):
                        remaining = [r for r in self.courses[cid]
                                     if (r.source.kind, r.key) != key]
                        if remaining:
                            self.courses[cid] = remaining
                        else:
                            del self.courses[cid]
                    self.courses[target].extend(records)
                    self.mapping[key] = {target}
        for cid, records in sorted(self.courses.items()):
            for field in ('semester', 'title', 'taught', 'code', 'flow'):
                values = {title_key(v) if isinstance(v, str) else str(v) for r in records if (v := getattr(r, field)) is not None}
                if len(values) > 1:
                    self.conflicts.append(Conflict('field-' + field, cid, tuple(sorted(values))))
        # Search-only collisions (including diacritics) never create identity links.
        self.index = defaultdict(set)
        confusables = defaultdict(set)
        glyphs = str.maketrans("αβεικνορτυχ", "abeikvoptyx")
        for cid, records in self.courses.items():
            for row in records:
                self.index[search_key(row.title)].add(cid)
                confusables[search_key(row.title).translate(glyphs)].add(cid)
        for key, ids in sorted(self.index.items()):
            if len(ids) > 1:
                self.conflicts.append(Conflict('search-collision', key, tuple(sorted(ids))))
        for key, ids in sorted(confusables.items()):
            if len(ids) > 1:
                self.conflicts.append(Conflict("possible-script-collision", key, tuple(sorted(ids))))
        self.conflicts = tuple(sorted(set(self.conflicts), key=lambda x: (x.kind, x.key, x.candidates)))
        self.aliases = tuple(sorted(set(aliases), key=lambda a: (a.kind, a.key, a.target, a.evidence)))

    def resolve(self, kind, key):
        ids = self.mapping.get((kind, key), set())
        return next(iter(ids)) if len(ids) == 1 else None

    def search(self, query):
        q = search_key(query)
        return sorted({cid for key, ids in self.index.items() if q in key for cid in ids})


def exam_id(cid, year, period):
    if not cid or type(year) is not int or not 1900 <= year <= 2200 or not period:
        raise ValueError('invalid exam identity')
    return stable_id('exam', cid, year, period)
