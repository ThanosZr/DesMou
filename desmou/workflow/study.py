"""Private revision-specific study notes. Never a publication/review record."""
import hashlib
import re

from desmou.workflow.github import REPO

SHA = re.compile(r'[0-9a-f]{40}')
ID = re.compile(r'study-[0-9a-f]{64}')


def key(repo, path, sha):
    return 'study-' + hashlib.sha256((repo.lower() + '\0' + path + '\0' + sha).encode()).hexdigest()


def valid_text(text, limit):
    return (type(text) is str and len(text) <= limit
            and all(c in '\n\t' or (ord(c) >= 32 and ord(c) != 127 and not 0xD800 <= ord(c) <= 0xDFFF) for c in text))


def validate(ident, value):
    def need(ok):
        if not ok:
            raise ValueError('invalid study record')
    need(type(value) is dict and set(value) - {'done', 'attempt'} == {'repo', 'path', 'sha', 'title', 'lines', 'seen', 'notes'})
    need(type(value['repo']) is str and REPO.fullmatch(value['repo']) is not None)
    need(valid_text(value['path'], 1000) and value['path'].endswith('.md')
         and all(p not in ('', '.', '..') for p in value['path'].split('/')) and '\\' not in value['path'])
    need(type(value['sha']) is str and SHA.fullmatch(value['sha']) is not None)
    need(ident == key(value['repo'], value['path'], value['sha']))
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


def snapshot(library, repo, path, sha, title, text, now):
    ident = key(repo, path, sha)
    row = library.get('study', ident)
    if row is None or row.value is None:
        value = {'repo': repo, 'path': path, 'sha': sha, 'title': title[:255],
                 'lines': text.replace('\r\n', '\n').replace('\r', '\n').count('\n') + 1, 'seen': now, 'notes': []}
        row = library.save('study', ident, value, row.revision if row else None)
    return {'id': ident, 'revision': row.revision, 'value': row.value}


def history(library, value):
    rows = [r for r in library.list('study') if r.value and r.value['repo'].lower() == value['repo'].lower()
            and r.value['path'] == value['path']]
    ordered = sorted(rows, key=lambda r: r.value['seen'], reverse=True)
    return {'versions': [{'id': r.entity_id, 'sha': r.value['sha'], 'seen': r.value['seen'],
                          'notes': len(r.value['notes'])} for r in ordered[:24]], 'more': len(ordered) > 24}
