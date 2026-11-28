"""Private organization of the exam files of the public repository (T007 slice 4, D122).

The exam repository (`ece-ntua-exam-solutions/Problems-Solutions`, R001) is read-only for
DesMou: nothing here changes it. A person can still rename a file and place it under another
course, year or period for themselves; each such change is one item of this private record,
keyed by the file's path in the repository and its Git blob, and applied over the public
snapshot in the interface. The same items give the proposal a maintainer could apply in the
repository (`git mv`), shown and copied only on the person's request. Pure validation, no I/O.

Item: ``path`` (repository path of the file, as in the snapshot), ``blob`` (its Git blob SHA,
so a changed file is recognised), and what changes, each None for "unchanged":
``name`` (file name), ``course_id`` (catalogue course id), ``year`` (exam year) and
``period`` (the repository's period folder: ΚΑΝ regular, ΕΠΑΝ resit).
"""
import re

CURRENT_ID = 'current'
SCHEMA_VERSION = 1
MAX_ITEMS = 5000
PERIODS = ('ΚΑΝ', 'ΕΠΑΝ')  # period folders of the exam repository (desmou.catalogue.adapters.MPLAS_PERIODS)
ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,127}')
BLOB = re.compile(r'[0-9a-f]{40}')
# Characters Windows refuses in a file name, and its reserved device names.
BAD_NAME = re.compile(r'[<>:"/\\|?*\x00-\x1f\x7f]')
RESERVED = re.compile(r'(?i)(?:con|prn|aux|nul|com[0-9]|lpt[0-9])(?:\..*)?')


def require(condition):
    if not condition:
        raise ValueError('invalid organization record')


def default_value():
    return {'schema_version': SCHEMA_VERSION, 'items': []}


def valid_name(name):
    """A file name that is valid on Windows, macOS and Linux and is not hidden."""
    return (type(name) is str and 0 < len(name) <= 200 and name == name.strip() and not name.startswith('.')
            and not name.endswith('.') and BAD_NAME.search(name) is None and RESERVED.fullmatch(name) is None
            and not any(0xD800 <= ord(c) <= 0xDFFF for c in name))


def valid_repo_path(path):
    parts = path.split('/') if type(path) is str else []
    return (0 < len(path) <= 2048 and len(parts) >= 2 and all(p not in ('', '.', '..') for p in parts)
            and '\\' not in path and all(ord(c) >= 32 and ord(c) != 127 for c in path))


def validate(value):
    """Return `value` if it is a complete, valid record, else raise ValueError."""
    require(type(value) is dict and set(value) == {'schema_version', 'items'})
    require(type(value['schema_version']) is int and value['schema_version'] == SCHEMA_VERSION)
    items = value['items']
    require(type(items) is list and len(items) <= MAX_ITEMS)
    seen = set()
    for item in items:
        require(type(item) is dict and set(item) == {'path', 'blob', 'name', 'course_id', 'year', 'period'})
        require(valid_repo_path(item['path']) and item['path'] not in seen)
        seen.add(item['path'])
        require(type(item['blob']) is str and BLOB.fullmatch(item['blob']) is not None)
        require(item['name'] is None or valid_name(item['name']))
        require(item['course_id'] is None or (type(item['course_id']) is str and ID.fullmatch(item['course_id']) is not None))
        require(item['year'] is None or (type(item['year']) is int and 1900 <= item['year'] <= 2200))
        require(item['period'] is None or item['period'] in PERIODS)
        require(any(item[k] is not None for k in ('name', 'course_id', 'year', 'period')))  # an item changes something
    return value
