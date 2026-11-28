"""Local search index of one data root (T007 slice 2, USER D105, design D106).

One in-memory SQLite FTS5 table (never written to disk, temp_store=MEMORY) over:

- public scope: the courses, exam dates and files of the validated public snapshot (T005),
  rebuilt when the snapshot changes;
- private scope: the person's documents (every text file, with the line of a match), the
  files attached to courses, the files in the Inbox (names only, no new hashing), and the
  notes, tasks and plans of the private planner.

Each search first brings the index up to date by cheap signatures (snapshot id, record
revisions, file size and mtime), re-reading only what changed. Words are normalized and get
a Latin skeleton (``desmou.search``), so Greek, accent-free Greek and greeklish find the same
text. A query is tried with every word required, then with any word; results are ranked by
BM25 (title weighted over body). When a word is not in the vocabulary of the scopes searched,
the closest indexed word is suggested (difflib, bounded candidate set).

Nothing leaves the device: results go only to the session's own window, and the private
part of the index exists only in memory while DesMou runs. If this Python's SQLite lacks
FTS5, the same contract is served by a bounded linear scan.

T007 slice 6 (USER D129, design D131): the exam files are indexed under the person's own
names and places (the private organization record of D122: name, course, year, period),
with the repository's file name still searchable; a result says what the person changed.
The person's comments on PDF pages (D127) are a private kind of their own, one item per
comment, with its page; T007 slice 7 (D133): comments on images too (`media` 'image').
"""
from difflib import SequenceMatcher
import json
import os
from pathlib import Path
import re
import sqlite3
import threading
import time

from desmou.core import annotations as annotation_record
from desmou.core import organize as organize_record
from desmou.search import STOP, is_greek, latin, latin_variants, normalize, stem

MAX_QUERY = 500
MAX_WORDS = 8
MAX_LIMIT = 50
MAX_PRIVATE_TEXT = 32 * 1024 * 1024   # bytes of private text indexed in all
MAX_DOC_TEXT = 4 * 1024 * 1024        # bytes of one document's text files
MAX_VOCABULARY = 200000
SNIPPET = 160
SCOPES = ('public', 'private')
KINDS = ('course', 'exam', 'artifact', 'document', 'attachment', 'inbox', 'note', 'task', 'plan', 'comment')
WORD = re.compile(r'[^\W_]+')
# The exam repository's period folders and the snapshot's normalized periods (D122; the same
# table as ORG_PERIOD in web/organize.js). 'KΑΝ' with a Latin K occurs in the repository.
ORG_PERIODS = {'ΚΑΝ': 'regular-unspecified', 'ΕΠΑΝ': 'resit'}


def _raw_period(value):
    return 'ΚΑΝ' if value == 'KΑΝ' else value


def organized(artifact, item, known_course):
    """The snapshot artifact as the person placed it: {'name', 'course_id', 'year',
    'raw_period', 'period', 'changed', 'stale'}. `item` is the person's organization item for
    its path (or None); a course id not in the catalogue (`known_course`) is not applied, as
    in the interface (orgApplyOne). Nothing of the item is trusted beyond its validated fields."""
    base = artifact['path'].split('/')[-1]
    own = {'name': base, 'course_id': artifact.get('course_id'), 'year': artifact.get('year'),
           'raw_period': artifact.get('raw_period'), 'period': artifact.get('period'), 'changed': [], 'stale': False,
           'blob': artifact['blob']}
    if item is None:
        return own
    own['stale'] = item['blob'] != artifact['blob']
    if item['name'] is not None and item['name'] != base:
        own['name'] = item['name']
        own['changed'].append('name')
    if item['course_id'] is not None and item['course_id'] != artifact.get('course_id') and known_course(item['course_id']):
        own['course_id'] = item['course_id']
        own['changed'].append('course_id')
    if item['year'] is not None and item['year'] != artifact.get('year'):
        own['year'] = item['year']
        own['changed'].append('year')
    if item['period'] is not None and item['period'] != _raw_period(artifact.get('raw_period')):
        own['raw_period'], own['period'] = item['period'], ORG_PERIODS[item['period']]
        own['changed'].append('period')
    return own


def fts5_available():
    try:
        db = sqlite3.connect(':memory:')
        db.execute('CREATE VIRTUAL TABLE t USING fts5(a)')
        db.close()
        return True
    except sqlite3.Error:
        return False


def _skeleton(text):
    return ' '.join(latin(w) for w in text.split())


class Query:
    """A parsed request: its words (stop words removed unless nothing else is left), the
    prefix and skeleton terms of each word."""

    def __init__(self, raw):
        if type(raw) is not str or len(raw) > MAX_QUERY:
            raise ValueError('invalid query')
        words = normalize(raw).split()
        kept = [w for w in words if w not in STOP]
        self.words = list(dict.fromkeys(kept or words))[:MAX_WORDS]
        self.terms = []
        for w in self.words:
            if w.isdigit() or len(w) <= 2:
                self.terms.append({'word': w, 'exact': True, 'stem': w, 'latin': [], 'greek': is_greek(w)})
            else:
                # Skeleton prefixes: a typed Latin word loses its ending like a Greek one; a
                # Greek word (loose pass only) keeps more of its skeleton, which is coarser.
                cut = stem if not is_greek(w) else (lambda v: v[:max(5, len(v) - 2)] if len(v) > 5 else v)
                self.terms.append({'word': w, 'exact': False, 'stem': stem(w), 'greek': is_greek(w),
                                   'latin': list(dict.fromkeys(cut(v) for v in latin_variants(w) if len(v) > 2))})

    @property
    def greek(self):
        return any(t['greek'] and not t['exact'] for t in self.terms)

    def _skeletons(self, t, loose):
        # A Latin word always searches by skeleton (greeklish); a Greek word only when the
        # exact pass found nothing ("loose": η/ι/υ, ο/ω alike, so ιδιοτιμές ~ ιδιότητες).
        return t['latin'] if (loose or not t['greek']) else []

    def match(self, mode, loose=False):
        """FTS5 expression: every word ('and') or any word ('or')."""
        parts = []
        for t in self.terms:
            text = '"%s"' % t['stem'] if t['exact'] else '"%s"*' % t['stem']
            alts = ['{name body} : %s' % text] + ['{lname lbody} : "%s"*' % v for v in self._skeletons(t, loose)]
            parts.append('(' + ' OR '.join(alts) + ')')
        return (' AND ' if mode == 'and' else ' OR ').join(parts)

    def word_hits(self, word, loose=False):
        """Which query words a normalized text word matches (prefix stems / skeletons)."""
        hits = []
        skel = None
        for i, t in enumerate(self.terms):
            if t['exact']:
                ok = word == t['stem']
            else:
                ok = word.startswith(t['stem'])
                if not ok and self._skeletons(t, loose):
                    skel = skel if skel is not None else latin(word)
                    ok = any(skel.startswith(v) for v in t['latin'])
            if ok:
                hits.append(i)
        return hits


class LocalIndex:
    """The search index of one data root. `documents` and `inbox` are the server's objects;
    `catalogue_head()` returns the id of the current public snapshot (or None) cheaply and
    `catalogue_read()` its projection (desmou.api.workspace.read_catalogue). `organize()`,
    if given, returns the person's organization record {'value', 'revision'}
    (desmou.api.organize.OrganizeAPI.read); without it the files keep the repository's names."""

    def __init__(self, documents, inbox, catalogue_head, catalogue_read, library=None, organize=None):
        self.documents, self.inbox = documents, inbox
        self.catalogue_head, self.catalogue_read = catalogue_head, catalogue_read
        self._library = library
        self.organize = organize
        self._catalogue = None   # the projection of self.snapshot, kept to re-apply the organization
        self._organization = (None, {})  # (signature, {path: item}) applied to the catalogue items
        self.placed = {}         # artifact path -> organized() of the current snapshot (for the comments)
        self.lock = threading.RLock()
        self.fts = fts5_available()
        self.db = sqlite3.connect(':memory:', check_same_thread=False)
        self.db.execute('PRAGMA temp_store=MEMORY')
        self.db.execute('CREATE TABLE items(id INTEGER PRIMARY KEY, key TEXT UNIQUE NOT NULL, source TEXT NOT NULL, '
                        'scope TEXT NOT NULL, kind TEXT NOT NULL, sig TEXT NOT NULL, title TEXT NOT NULL, detail TEXT NOT NULL, '
                        'ref TEXT NOT NULL, raw TEXT NOT NULL, norm TEXT NOT NULL, size INTEGER NOT NULL)')
        self.db.execute('CREATE INDEX items_source ON items(source)')
        if self.fts:
            self.db.execute("CREATE VIRTUAL TABLE fts USING fts5(name, body, lname, lbody, tokenize='unicode61 remove_diacritics 0')")
        self.snapshot = None
        self.private_bytes = 0
        self.truncated = 0
        self.vocabulary = {'public': {}, 'private': {}}  # word -> count of items
        self._skeletons = {}  # word -> latin(word), for the suggestions

    @property
    def library(self):
        return self._library if self._library is not None else self.documents.library

    # ------------------------------------------------------------ maintenance
    def _remove(self, keys):
        for key in keys:
            row = self.db.execute('SELECT id, scope, norm, size FROM items WHERE key=?', (key,)).fetchone()
            if row is None:
                continue
            if self.fts:
                self.db.execute('DELETE FROM fts WHERE rowid=?', (row[0],))
            self.db.execute('DELETE FROM items WHERE id=?', (row[0],))
            if row[1] == 'private':
                self.private_bytes -= row[3]
            self._vocab(row[1], row[2], -1)

    def _vocab(self, scope, norm, delta):
        vocab = self.vocabulary[scope]
        for w in set(norm.split()):
            if len(w) < 3 or w.isdigit():
                continue
            n = vocab.get(w, 0) + delta
            if n > 0:
                if w in vocab or len(vocab) < MAX_VOCABULARY:
                    vocab[w] = n
            else:
                vocab.pop(w, None)
                if w not in self.vocabulary['public'] and w not in self.vocabulary['private']:
                    self._skeletons.pop(w, None)

    def _put(self, key, source, scope, kind, sig, title, detail, ref, raw=''):
        """Add or replace one item. title/detail are shown; raw is the searchable body (the
        text of a document file); ref is what the client needs to open it."""
        self._remove([key])
        size = len(raw.encode('utf-8')) if scope == 'private' else 0
        if size and self.private_bytes + size > MAX_PRIVATE_TEXT:
            self.truncated += 1
            raw, size = '', 0
        name, body = normalize(title), normalize(detail + ' ' + raw)
        norm = name + ' ' + body
        cur = self.db.execute('INSERT INTO items(key, source, scope, kind, sig, title, detail, ref, raw, norm, size) '
                              'VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                              (key, source, scope, kind, sig, title, detail, json.dumps(ref, ensure_ascii=False), raw, norm, size))
        if self.fts:
            self.db.execute('INSERT INTO fts(rowid, name, body, lname, lbody) VALUES (?,?,?,?,?)',
                            (cur.lastrowid, name, body, _skeleton(name), _skeleton(body)))
        self.private_bytes += size
        self._vocab(scope, norm, 1)

    def _sync(self, source, wanted):
        """Make the items of `source` equal to `wanted`: {key: (sig, make)} where make()
        returns the _put arguments after key/source; unchanged signatures are kept."""
        have = dict(self.db.execute('SELECT key, sig FROM items WHERE source=?', (source,)).fetchall())
        self._remove([k for k in have if k not in wanted])
        changed = 0
        for key, (sig, make) in wanted.items():
            if have.get(key) == sig:
                continue
            args = make()
            if args is None:
                self._remove([key])
                continue
            self._put(key, source, args[0], args[1], sig, *args[2:])
            changed += 1
        return changed

    def refresh(self):
        """Bring every source up to date; returns {source: items changed}."""
        out = {}
        with self.lock, self.db:
            self.truncated = 0
            out['catalogue'] = self._refresh_catalogue()
            out['documents'] = self._refresh_documents()
            out['attachments'] = self._refresh_attachments()
            out['inbox'] = self._refresh_inbox()
            out['planner'] = self._refresh_planner()
            out['comments'] = self._refresh_comments()
        return out

    def _read_organization(self):
        """(signature, {path: item}) of the person's organization record; an unreadable or
        invalid record counts as no organization (the repository's names are shown)."""
        if self.organize is None:
            return None, {}
        try:
            current = self.organize()
            value = organize_record.validate(current['value'])
        except (OSError, sqlite3.Error, ValueError, KeyError, TypeError):
            return 'unreadable', {}
        return current['revision'], {i['path']: i for i in value['items']}

    def _refresh_catalogue(self):
        try:
            sid = self.catalogue_head()
        except (OSError, sqlite3.Error, ValueError):
            sid = None
        organization = self._read_organization()
        if sid == self.snapshot and organization[0] == self._organization[0]:
            return 0
        data = self._catalogue if sid == self.snapshot else None
        if sid is not None and data is None:
            try:
                data = self.catalogue_read()
                sid = data['snapshot']
            except (OSError, sqlite3.Error, ValueError, KeyError, StopIteration):
                data, sid = None, None
        items = organization[1]
        wanted, placed = {}, {}
        if data:
            titles = {c['id']: c['title'] for c in data['courses']}
            for c in data['courses']:
                sem = ' '.join(str(s) for s in c.get('semesters') or [])
                aliases = ' · '.join(t for t in c.get('titles') or [] if t != c['title'])
                wanted['course:' + c['id']] = (sid, lambda c=c, sem=sem, aliases=aliases: (
                    'public', 'course', c['title'], ' · '.join(x for x in (aliases, sem) if x), {'id': c['id']}))
            for e in data['exams']:
                course = titles.get(e.get('course_id'), '')
                if not course:
                    continue
                label = ' '.join(str(x) for x in (e.get('raw_period') or e.get('period'), e.get('year'), e.get('date')) if x)
                wanted['exam:' + e['observation_id']] = (sid, lambda e=e, course=course, label=label: (
                    'public', 'exam', course, label, {'course_id': e['course_id'], 'year': e.get('year'), 'period': e.get('period') or '',
                                                      'id': e['observation_id']}))
            for a in data['artifacts']:
                item = items.get(a['path'])
                own = placed[a['path']] = organized(a, item, titles.__contains__)
                # An item changes only its own file's entry: its signature is the item itself.
                sig = sid if item is None else '%s:%s' % (sid, json.dumps(item, sort_keys=True, ensure_ascii=False))
                wanted['artifact:' + a['artifact_id']] = (sig, lambda a=a, own=own, titles=titles: self._artifact_item(a, own, titles))
        changed = self._sync('catalogue', wanted)
        self.snapshot, self._catalogue, self._organization, self.placed = sid, data, organization, placed
        return changed

    @staticmethod
    def _artifact_item(a, own, titles):
        """A file of the snapshot under the person's name and place. Its repository name stays
        searchable (body) when the person renamed it; the repository folder is shown only for
        a file still in its repository place."""
        parts = a['path'].split('/')
        moved = bool({'course_id', 'year', 'period'} & set(own['changed']))
        where = '' if moved else '/'.join(parts[:-1])
        detail = ' · '.join(str(x) for x in (titles.get(own['course_id'], ''), own['raw_period'] or own['period'], own['year'], where) if x)
        ref = {'course_id': own['course_id'], 'path': a['path'], 'blob': a['blob'], 'snapshot': None, 'id': a['artifact_id'],
               'year': own['year'], 'period': own['period']}
        if own['changed'] or own['stale']:
            ref['org'] = {'changed': own['changed'], 'stale': own['stale'],
                          'from': {'name': parts[-1], 'course_id': a.get('course_id'), 'year': a.get('year'),
                                   'period': _raw_period(a.get('raw_period')) or a.get('period')}}
        return ('public', 'artifact', own['name'], detail, ref, parts[-1] if 'name' in own['changed'] else '')

    def _refresh_documents(self):
        docs = self.documents
        wanted = {}
        with docs.lock:
            try:
                rows = docs.library.list('document')
            except sqlite3.Error:
                rows = []
            for row in rows:
                v = row.value
                folder = docs.folder / row.entity_id
                if folder.is_symlink() or not folder.is_dir():
                    continue
                entries, _ = docs.entries(folder)
                budget = MAX_DOC_TEXT
                for e in entries:
                    if e['kind'] != 'text' or e['size'] > budget:
                        continue
                    budget -= e['size']
                    path = folder.joinpath(*e['path'].split('/'))
                    try:
                        st = path.lstat()
                    except OSError:
                        continue
                    sig = '%s:%d:%d' % (row.revision, st.st_size, st.st_mtime_ns)
                    wanted['doc:%s:%s' % (row.entity_id, e['path'])] = (sig, lambda path=path, v=v, e=e, doc=row.entity_id: self._doc_item(path, v, e, doc))
        return self._sync('documents', wanted)

    def _doc_item(self, path, value, entry, doc_id):
        try:
            data = path.read_bytes()[:MAX_DOC_TEXT + 1]
            text = data.decode('utf-8')
        except (OSError, UnicodeDecodeError):
            return None
        detail = ' · '.join(x for x in (entry['path'], value.get('problem') or '', ' '.join(x for x in (value.get('period') or '', value.get('year') or '') if x)) if x)
        return ('private', 'document', value['title'], detail,
                {'id': doc_id, 'path': entry['path'], 'format': value['format'], 'course_id': value.get('course_id')}, text)

    def _refresh_attachments(self):
        wanted = {}
        try:
            rows = self.library.list('attachment')
        except sqlite3.Error:
            rows = []
        for row in rows:
            v = row.value
            detail = ' · '.join(x for x in (v['year'], v['period'], v['problem']) if x)
            wanted['attachment:' + row.entity_id] = (row.revision, lambda row=row, v=v, detail=detail: (
                'private', 'attachment', v['name'], detail, {'id': row.entity_id, 'sha256': v['sha256'], 'name': v['name'], 'media': v['media'],
                                                             'course_id': v['course_id']}))
        return self._sync('attachments', wanted)

    def _refresh_inbox(self):
        wanted = {}
        try:
            entries = self.inbox.peek()
        except OSError:
            entries = []
        for e in entries:
            sig = '%s:%s' % (e['size'], e['sha256'] or '')
            wanted['inbox:' + e['name']] = (sig, lambda e=e: (
                'private', 'inbox', e['name'], '', {'name': e['name'], 'sha256': e['sha256'], 'media': e['media']}))
        return self._sync('inbox', wanted)

    def _refresh_planner(self):
        wanted = {}
        for kind, field in (('note', 'text'), ('task', 'title'), ('plan', 'title')):
            try:
                rows = self.library.list(kind)
            except sqlite3.Error:
                rows = []
            for row in rows:
                text = str(row.value.get(field) or '')
                if not text:
                    continue
                title = ' '.join(text.split())[:120]
                wanted['%s:%s' % (kind, row.entity_id)] = (row.revision, lambda kind=kind, row=row, title=title, text=text: (
                    'private', kind, title, '', {'id': row.entity_id, 'course_id': row.value.get('course_id')},
                    text if len(text) > len(title) else ''))
        return self._sync('planner', wanted)

    def _refresh_comments(self):
        """One private item per comment on a PDF page (D127) or an image (D133): the file's name
        as the person sees it (an exam file under its organized name, D122), the course, the
        text; the reference opens the file at the comment's page (`media` says which viewer)."""
        try:
            rows = self.library.list('annotation')
        except sqlite3.Error:
            rows = []
        titles = {c['id']: c['title'] for c in (self._catalogue or {}).get('courses', [])}
        wanted = {}
        for row in rows:
            try:
                value = annotation_record.validate(row.entity_id, row.value)
            except ValueError:
                continue
            pdf = value['ref']
            own = self.placed.get(pdf.get('path')) if 'path' in pdf else None
            if own is not None and own['blob'] != pdf.get('blob'):
                own = None  # the repository file changed since: the comments keep their own name
            name = own['name'] if own else value['name']
            course = own['course_id'] if own else value['course_id']
            media = annotation_record.media_of(row.entity_id)
            sig = '%s:%s:%s:%s' % (row.revision, self.snapshot, name, course)
            for n in value['notes']:
                wanted['comment:%s:%s' % (row.entity_id, n['id'])] = (sig, lambda n=n, key=row.entity_id, pdf=pdf, name=name, course=course, media=media: (
                    'private', 'comment', name, titles.get(course, ''),
                    {'key': key, 'note': n['id'], 'page': n['page'], 'pdf': pdf, 'media': media, 'name': name, 'course_id': course}, n['text']))
        return self._sync('comments', wanted)

    # ------------------------------------------------------------ searching
    def search(self, raw, scopes=SCOPES, kinds=None, limit=20):
        started = time.perf_counter()
        q = Query(raw)
        if type(scopes) not in (list, tuple) or not scopes or any(s not in SCOPES for s in scopes) or len(set(scopes)) != len(scopes):
            raise ValueError('invalid scopes')
        if kinds is not None and (type(kinds) not in (list, tuple) or not kinds or any(k not in KINDS for k in kinds)):
            raise ValueError('invalid kinds')
        if type(limit) is not int or not 1 <= limit <= MAX_LIMIT:
            raise ValueError('invalid limit')
        with self.lock:
            refresh = self.refresh()
            rows, mode, loose = [], 'and', False
            attempts = [('and', False)] + ([('and', True)] if q.greek else [])
            if len(q.terms) > 1:
                attempts += [('or', False)] + ([('or', True)] if q.greek else [])
            for mode, loose in attempts if q.terms else []:
                rows = self._find(q, mode, loose, scopes, kinds, limit)
                if rows:
                    break
            results = [self._result(q, r, mode, loose) for r in rows]
            suggestions = self._suggest(q, scopes) if len(results) < 3 else []
        corrected = None
        if suggestions:
            fix = {s['from']: s['to'] for s in suggestions}
            corrected = ' '.join(fix.get(w, w) for w in q.words)
        return {'query': q.words, 'mode': mode, 'loose': loose, 'results': results, 'suggestions': suggestions, 'corrected': corrected,
                'snapshot': self.snapshot, 'fts5': self.fts, 'truncated': self.truncated,
                'refreshed': refresh, 'ms': round((time.perf_counter() - started) * 1000, 1)}

    def _find(self, q, mode, loose, scopes, kinds, limit):
        marks = ','.join('?' * len(scopes))
        where, args = 'i.scope IN (%s)' % marks, list(scopes)
        if kinds:
            where += ' AND i.kind IN (%s)' % ','.join('?' * len(kinds))
            args += list(kinds)
        if self.fts:
            sql = ('SELECT i.*, bm25(fts, 10.0, 1.0, 6.0, 0.8) AS rank FROM fts JOIN items i ON i.id = fts.rowid '
                   'WHERE fts MATCH ? AND %s ORDER BY rank, i.kind, i.title LIMIT ?' % where)
            return self.db.execute(sql, [q.match(mode, loose), *args, limit]).fetchall()
        # Fallback without FTS5: score = words matched, title words counting more; bounded scan.
        found = []
        for row in self.db.execute('SELECT i.*, 0 FROM items i WHERE %s' % where, args):
            hit_name = {h for w in normalize(row[6]).split() for h in q.word_hits(w, loose)}
            hit_body = {h for w in normalize(row[7] + ' ' + row[9]).split()[:200000] for h in q.word_hits(w, loose)}
            hits = hit_name | hit_body
            if not hits or (mode == 'and' and len(hits) < len(q.terms)):
                continue
            found.append((len(hits) * 10 + len(hit_name) * 5, row))
        found.sort(key=lambda x: (-x[0], x[1][4], x[1][6]))
        return [row[:-1] + (-score,) for score, row in found[:limit]]

    def _result(self, q, row, mode, loose):
        rid, key, source, scope, kind, sig, title, detail, ref, raw, norm, size, rank = row
        out = {'kind': kind, 'scope': scope, 'title': title, 'detail': detail, 'ref': json.loads(ref), 'score': round(-rank, 3)}
        hits = set()
        if kind == 'artifact':
            out['ref']['snapshot'] = self.snapshot
            # The body of a renamed file is its repository name: no line or snippet of it.
            hits = {h for w in normalize(raw).split() for h in q.word_hits(w, loose)}
        elif raw:
            line, snippet, marks, hits = self._snippet(q, raw, loose)
            if snippet:
                out.update(line=line, snippet=snippet, marks=marks)
        if mode == 'and':
            out['why'] = [t['word'] for t in q.terms]
        else:
            hits |= {h for w in normalize(title + ' ' + detail).split() for h in q.word_hits(w, loose)}
            out['why'] = [t['word'] for i, t in enumerate(q.terms) if i in hits]
        return out

    def _snippet(self, q, raw, loose=False):
        """(line number, text around the first match, [[start, end]] of the matched words in
        that text, query words found) of the line of `raw` that matches the most words."""
        best = (0, None, None, None)
        for number, line in enumerate(raw.split('\n'), 1):
            spans, hit = [], set()
            for m in WORD.finditer(line):
                for part in normalize(m.group()).split():
                    h = q.word_hits(part, loose)
                    if h:
                        hit.update(h)
                        spans.append((m.start(), m.end()))
                        break
            if len(hit) > best[0]:
                best = (len(hit), number, line, spans)
                if len(hit) == len(q.terms):
                    break
            if number >= 100000:
                break
        count, number, line, spans = best
        if number is None:
            return None, None, None, set()
        start = max(0, spans[0][0] - 40)
        if start:
            space = line.find(' ', start)
            if 0 <= space < spans[0][0]:
                start = space + 1
        prefix, suffix = ('…' if start else ''), ('…' if start + SNIPPET < len(line) else '')
        text = prefix + line[start:start + SNIPPET].rstrip() + suffix
        marks = [[a - start + len(prefix), b - start + len(prefix)] for a, b in spans if a >= start and b <= start + SNIPPET]
        hits = {h for a, b in spans for part in normalize(line[a:b]).split() for h in q.word_hits(part, loose)}
        return number, text, marks[:20], hits

    def _skeleton_of(self, word):
        skel = self._skeletons.get(word)
        if skel is None:
            skel = self._skeletons[word] = latin(word)
        return skel

    def _suggest(self, q, scopes):
        """Closest indexed word for each query word that matches nothing in `scopes`."""
        vocab = {}
        for s in scopes:
            for w, n in self.vocabulary[s].items():
                vocab[w] = vocab.get(w, 0) + n
        out = []
        for t in q.terms:
            w = t['word']
            if t['exact'] or len(w) < 4:
                continue
            if any(k.startswith(t['stem']) for k in vocab):
                continue
            if t['latin'] and any(self._skeleton_of(k).startswith(v) for k in vocab for v in t['latin']):
                continue
            skel, greek = latin(w), is_greek(w)
            best, score = None, 0.0
            for cand, count in vocab.items():
                if abs(len(cand) - len(w)) > 3:
                    continue
                if is_greek(cand) == greek:
                    if cand[0] != w[0]:
                        continue
                    ratio = SequenceMatcher(None, w, cand).ratio()
                else:
                    other = self._skeleton_of(cand)
                    if other[:1] != skel[:1]:
                        continue
                    ratio = SequenceMatcher(None, skel, other).ratio()
                if ratio > score or (ratio == score and best is not None and vocab[best] < count):
                    best, score = cand, ratio
            if best and score >= 0.75:
                out.append({'from': w, 'to': best, 'score': round(score, 3)})
        return out[:3]
