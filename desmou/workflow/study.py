"""Private revision-specific study notes. Never a publication/review record."""
import hashlib
import heapq
import re
import unicodedata

from desmou.workflow.github import REPO
from desmou.workflow.package import MAX_FILES, valid_file_part

SHA = re.compile(r'[0-9a-f]{40}')
ID = re.compile(r'study-[0-9a-f]{64}')


def key(repo, path, sha):
    return 'study-' + hashlib.sha256((repo.lower() + '\0' + path + '\0' + sha).encode()).hexdigest()


def figure_set(items):
    """Fixed-width, sorted slot and blob pairs from one listing, independent of order."""
    return hashlib.sha256(''.join(k + items[k] for k in sorted(items)).encode('ascii')).hexdigest()


def variant_key(original, fingerprint):
    return 'study-' + hashlib.sha256((original + '\0' + fingerprint).encode('ascii')).hexdigest()


def bookmark_key(ident, digest):
    return hashlib.sha256((ident + ':' + digest).encode()).hexdigest()


def valid_text(text, limit):
    return (type(text) is str and len(text) <= limit
            and all(c in '\n\t' or (ord(c) >= 32 and ord(c) != 127 and not 0xD800 <= ord(c) <= 0xDFFF) for c in text))


def validate(ident, value):
    def need(ok):
        if not ok:
            raise ValueError('invalid study record')
    need(type(value) is dict and set(value) - {'done', 'attempt', 'figure_set'} == {'repo', 'path', 'sha', 'title', 'lines', 'seen', 'notes'})
    need(type(value['repo']) is str and REPO.fullmatch(value['repo']) is not None)
    need(valid_text(value['path'], 1000) and value['path'].endswith('.md')
         and all(p not in ('', '.', '..') for p in value['path'].split('/')) and '\\' not in value['path'])
    need(type(value['sha']) is str and SHA.fullmatch(value['sha']) is not None)
    original = key(value['repo'], value['path'], value['sha'])
    if 'figure_set' in value:
        fingerprint = value['figure_set']
        need(type(fingerprint) is str and re.fullmatch('[0-9a-f]{64}', fingerprint))
        need(ident == variant_key(original, fingerprint))
    else:
        need(ident == original)
    need(valid_text(value['title'], 255))
    need(type(value['lines']) is int and 1 <= value['lines'] <= 1048577)
    need(type(value['seen']) is int and 0 <= value['seen'] < 2**40)
    need(type(value['notes']) is list and len(value['notes']) <= 100)
    if 'attempt' in value:
        need(valid_text(value['attempt'], 12000) and bool(value['attempt'].strip()))
    done = value.get('done', [])
    need(type(done) is list and len(done) <= min(4096, value['lines']))
    need(all(type(n) is int and 1 <= n <= value['lines'] for n in done))
    need(done == sorted(set(done)))
    used = set()
    for note in value['notes']:
        need(type(note) is dict and set(note) == {'line', 'text', 'updated'})
        need(type(note['line']) is int and 1 <= note['line'] <= value['lines'] and note['line'] not in used)
        used.add(note['line'])
        need(valid_text(note['text'], 4000) and bool(note['text'].strip()))
        need(type(note['updated']) is int and 0 <= note['updated'] < 2**40)
    return value


def figure_slot(ident, relative):
    """The browser derives this same key from an exact, case-sensitive Markdown target."""
    return hashlib.sha256((ident + '\0' + relative).encode()).hexdigest()


def validate_figures(ident, items):
    if (not ID.fullmatch(ident) or type(items) is not dict or not 1 <= len(items) <= MAX_FILES
            or any(type(slot) is not str or not re.fullmatch('[0-9a-f]{64}', slot)
                   or type(blob) is not str or not SHA.fullmatch(blob) for slot, blob in items.items())):
        raise ValueError('invalid study figures')


def figure_manifest(ident, files):
    """Take a bounded set from one listing. Ambiguity disables recovery, never guess."""
    items = {}
    for relative, blob in files:
        name = relative.removeprefix('figures/')
        if (len(items) >= MAX_FILES or not relative.startswith('figures/') or not valid_file_part(name)
                or not name.lower().endswith(('.png', '.jpeg', '.jpg'))
                or type(blob) is not str or not SHA.fullmatch(blob)):
            return {}
        slot = figure_slot(ident, relative)
        if slot in items:
            return {}
        items[slot] = blob
    return items


def snapshot(library, repo, path, sha, title, text, now, *, figures=()):
    ident = key(repo, path, sha)
    row = library.get('study', ident)
    if row is None or row.value is None:
        value = {'repo': repo, 'path': path, 'sha': sha, 'title': title[:255],
                 'lines': text.replace('\r\n', '\n').replace('\r', '\n').count('\n') + 1, 'seen': now, 'notes': []}
        # Markdown may stay byte-identical across a figure-only update. No
        # backfill on reopen, on legacy snapshots or after a deletion.
        items = figure_manifest(ident, figures) if row is None else {}
        if items:
            from desmou.library import Change
            row, _ = library.apply([Change('study', ident, value),
                                    Change('study_figures', ident, {'items': items})])
        else:
            row = library.save('study', ident, value, row.revision if row else None)
    return {'id': ident, 'revision': row.revision, 'value': row.value}


def variant(library, source, items, now):
    """Open or create the independent study explicitly requested for this figure set."""
    from desmou.library import Change, RevisionConflict
    original = key(source['repo'], source['path'], source['sha'])
    validate_figures(original, items)
    fingerprint = figure_set(items)
    ident = variant_key(original, fingerprint)
    row = library.get('study', ident)
    if row is None:
        value = {k: source[k] for k in ('repo', 'path', 'sha', 'title', 'lines')}
        value.update(figure_set=fingerprint, seen=now, notes=[])
        row, _ = library.apply([Change('study', ident, value),
                                Change('study_figures', ident, {'items': items})])
    else:
        pins = library.get('study_figures', ident)
        if not row.value or not pins or not pins.value or pins.value['items'] != items:
            raise RevisionConflict('study variant changed')
    return {'id': ident, 'revision': row.revision, 'value': row.value}


def matches_statement(ident, original, saved, required, current):
    """The entire saved manifest must authenticate its own ID, even for a subset match."""
    if not saved or any(saved.get(slot) != blob for slot, blob in required.items()):
        return False
    fingerprint = figure_set(saved)
    return fingerprint != current and variant_key(original, fingerprint) == ident


def statement_matches(library, original, required, current, before):
    """Most recently edited first. One extra summary signals another page."""
    def eligible(rows):
        for row, saved in rows:
            if matches_statement(row['entity_id'], original, saved, required, current):
                yield dict(seq=row['seq'], revision=row['revision'], updated=row['created_at'],
                           fingerprint=figure_set(saved))

    with library.study_manifests(before) as rows:
        recent = heapq.nlargest(7, eligible(rows), key=lambda item: item['seq'])
    cursor = recent[5]['seq'] if len(recent) > 6 else None
    return {'items': [{k: item[k] for k in ('revision', 'updated', 'fingerprint')} for item in recent[:6]],
            'next': cursor}


def history(library, value, *, before=None, details=False):
    """Current heads of the same solution, ordered by first opening then stable ID."""
    cursor = None
    if before is not None:
        if (type(before) is not dict or set(before) != {'seen', 'id'}
                or type(before['seen']) is not int or not 0 <= before['seen'] < 2**40
                or type(before['id']) is not str or not ID.fullmatch(before['id'])):
            raise ValueError('invalid history cursor')
        cursor = (-before['seen'], before['id'])

    def summaries(source, rows):
        repo = source['repo'].lower()
        for data in rows:
            if data['repo'].lower() != repo or data['path'] != source['path']:
                continue
            if cursor is not None and (-data['seen'], data['entity_id']) <= cursor:
                continue
            item = dict(id=data['entity_id'], sha=data['sha'], seen=data['seen'], notes=data['notes'])
            if details:
                item.update(revision=data['revision'], draft=bool(data['draft']), done=data['done'])
                if data['figure_set']:
                    item['figure_set'] = data['figure_set']
            yield item

    with library.study_summaries(value) as (source, rows):
        recent = heapq.nsmallest(25, summaries(source, rows), key=lambda v: (-v['seen'], v['id']))
    if details:
        next_page = {k: recent[23][k] for k in ('seen', 'id')} if len(recent) > 24 else None
        return {'versions': recent[:24], 'next': next_page}
    return {'versions': recent[:24], 'more': len(recent) > 24}


def drafts(library, before=None):
    """Page current studies, including attempts with no notes. Never inspect historical text."""
    page = library.recent_studies(before)
    fields = ('id', 'revision', 'updated', 'repo', 'path', 'title', 'sha')
    return {'items': [{k: item[k] for k in (*fields, 'figure_set') if k in item} for item in page['items'] if item['draft']],
            'next': page['next']}


def normalized(text):
    return ''.join(c for c in unicodedata.normalize('NFD', text.casefold()) if unicodedata.category(c) != 'Mn')


def search(library, query, before=None):
    """Local notes/progress across problems and exact source revisions. No source fetch."""
    if not valid_text(query, 160):
        raise ValueError('invalid study query')
    terms = normalized(query).split()
    result = []

    def collect(row):
        # Keep only the first 25 result summaries. No answer or full note survives the page.
        value = row.value
        if len(result) == 25 or not (value['notes'] or value.get('done')):
            return
        metadata = normalized(' '.join(value[k] for k in ('title', 'path', 'repo', 'sha')))
        missing = [term for term in terms if term not in metadata]
        matches = []
        for note in value['notes']:
            text = normalized(note['text']) if missing else ''
            if all(term in text for term in missing):
                matches.append(note)
                if len(matches) == 3:
                    break
        if matches or not missing:
            result.append({'id': row.entity_id, 'revision': row.revision, 'title': value['title'],
                           'repo': value['repo'], 'path': value['path'], 'sha': value['sha'],
                           'notes': len(value['notes']), 'done': len(value.get('done', [])),
                           **({'figure_set': value['figure_set']} if 'figure_set' in value else {}),
                           'snippets': [{'line': note['line'], 'text': note['text'][:240],
                                         'truncated': len(note['text']) > 240} for note in matches[:3]]})
            return len(result) == 25

    rows, more = library.page('study', before, project=collect)
    cursor = rows[-1][0] if more else None
    for seq, full in rows[:-1]:
        if full:
            cursor = seq
            break
    return {'items': result, 'next': cursor}


def document_text(value, lang):
    """Copy only the person's saved notes, with literal text and immutable provenance."""
    el = lang == 'el'
    title = 'Προσωπικές σημειώσεις μελέτης' if el else 'Private study notes'
    def literal(text):
        fence = '`' * max(3, 1 + max((len(x) for x in re.findall(r'`+', text)), default=0))
        return fence + 'text\n' + text + '\n' + fence
    parts = ['# ' + title, ('Ιδιωτικό αντίγραφο αποθηκευμένων σημειώσεων. Δεν αποτελεί ελεγμένη λύση.' if el else
                            'Private copy of saved notes. This is not a reviewed solution.'),
             '## ' + ('Πηγή και έκδοση' if el else 'Source and revision'),
             literal('\n'.join(value[k] for k in ('title', 'repo', 'path', 'sha')))]
    if 'figure_set' in value:
        parts.append(('Εικόνες' if el else 'Images') + ' · ' + value['figure_set'])
    for note in sorted(value['notes'], key=lambda n: n['line']):
        parts += ['## ' + ('Γραμμή πηγής ' if el else 'Source line ') + str(note['line']), literal(note['text'])]
    return title, '\n\n'.join(parts) + '\n'
