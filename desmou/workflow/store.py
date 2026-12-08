"""Private records of the workflow (T009): the GitHub configuration and the outbox. Pure validation.

- ``github`` (id ``current``): the sandbox repository ``owner/name`` and the GitHub App's client
  ID (both public values the owner gives; no secret is ever stored here), and whether GitHub
  pages open in the system browser or the DesMou GitHub window (R56 pattern, own profile,
  temporary unless the person keeps the sign-in).
- ``outbox`` (id ``sub-<12 hex>``): one prepared submission of a document: where it goes, the
  fingerprint of the exact files the person consented to (revision guard before sending), the
  file list (paths, sizes, SHA-256) and, once sent, its pull request. The bytes stay in the
  document's folder; nothing of this record is sent.
"""
import re

from desmou.workflow import package
from desmou.workflow.auth import valid_client_id
from desmou.workflow.github import BRANCH, REPO

OUTBOX_ID = re.compile(r'sub-[0-9a-f]{12}')
DOC_ID = re.compile(r'doc-[0-9a-f]{32}')
SHA256 = re.compile(r'[0-9a-f]{64}')
SHA1 = re.compile(r'[0-9a-f]{40}')
APP_SLUG = re.compile(r'[a-z0-9](?:[a-z0-9-]{0,62})')  # the App's name in github.com/apps/<name> (public, given by the owner)
WINDOWS = ('browser', 'app')
STATES = ('prepared', 'sent')


def require(condition):
    if not condition:
        raise ValueError('invalid workflow record')


def validate_config(entity_id, v):
    require(entity_id == 'current' and type(v) is dict and {'repo', 'client_id', 'window', 'keep_signin'} <= set(v) <= {'repo', 'client_id', 'app', 'window', 'keep_signin'})
    require(v.get('app', '') == '' or (type(v['app']) is str and APP_SLUG.fullmatch(v['app']) is not None))
    require(v['repo'] == '' or (type(v['repo']) is str and REPO.fullmatch(v['repo']) is not None))
    require(v['client_id'] == '' or valid_client_id(v['client_id']))
    require(v['window'] in WINDOWS and type(v['keep_signin']) is bool)
    return v


def validate_outbox(entity_id, v):
    require(OUTBOX_ID.fullmatch(entity_id) is not None and type(v) is dict)
    require(set(v) == {'doc_id', 'repo', 'folder', 'base', 'branch', 'license', 'title', 'fingerprint', 'files', 'created', 'state',
                       'pull', 'sent_at', 'previous'})
    require(type(v['doc_id']) is str and DOC_ID.fullmatch(v['doc_id']) is not None)
    require(type(v['repo']) is str and REPO.fullmatch(v['repo']) is not None)
    require(package.valid_folder(v['folder']) and type(v['base']) is str and re.fullmatch(r'lysi(?:_[\w-]{1,40})?', v['base']))
    require(type(v['branch']) is str and BRANCH.fullmatch(v['branch']) is not None and v['branch'] == 'submissions/' + entity_id[4:])
    require(v['license'] in package.LICENSES and type(v['title']) is str and 0 < len(v['title']) <= 300)
    require(type(v['fingerprint']) is str and SHA256.fullmatch(v['fingerprint']) is not None)
    files = v['files']
    require(type(files) is list and 0 < len(files) <= package.MAX_FILES)
    for f in files:
        require(type(f) is dict and set(f) == {'path', 'size', 'sha256'} and type(f['path']) is str and 0 < len(f['path']) <= 1000
                and type(f['size']) is int and 0 <= f['size'] <= package.MAX_FILE and SHA256.fullmatch(f['sha256']) is not None)
    previous = v['previous']
    require(type(previous) is list and len(previous) <= package.MAX_FILES and all(type(p) is str and 0 < len(p) <= 1000 for p in previous))
    require(type(v['created']) is int and v['state'] in STATES)
    pull = v['pull']
    # prepared: not sent yet, or an update of a sent submission waiting to be sent (pull kept).
    require(v['state'] == 'prepared' or pull is not None)
    require((pull is None) == (v['sent_at'] is None))
    if pull is not None:
        require(type(pull) is dict and {'number', 'url', 'commit'} <= set(pull) <= {'number', 'url', 'commit', 'fork'} and type(pull['number']) is int and 0 < pull['number'] < 10 ** 9
                and type(pull['url']) is str and pull['url'].startswith(('https://github.com/', 'http://127.0.0.1:'))
                and len(pull['url']) <= 300 and SHA1.fullmatch(pull['commit']) is not None and type(v['sent_at']) is int)
        require(pull.get('fork') is None or (type(pull['fork']) is str and REPO.fullmatch(pull['fork']) is not None))
    return v
